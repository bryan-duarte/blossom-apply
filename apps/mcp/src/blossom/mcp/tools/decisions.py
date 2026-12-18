import hashlib
import json
import re
from typing import Annotated, Literal
from uuid import UUID, uuid5

from fastmcp import Context, FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.server.elicitation import AcceptedElicitation
from mcp_types.version import MODERN_PROTOCOL_VERSIONS
from pydantic import Field, ValidationError

from blossom.core.actor import Actor
from blossom.mcp.auth import app_container, staff_actor
from blossom.mcp.errors import domain_errors
from blossom.mcp.schemas import ConfirmAnswer, DecisionOutcome, DecisionPreview
from blossom.modules.cases.detail import CaseDetail
from blossom.modules.decisions.contract import (
    NOTE_MAX_CHARS,
    REPLY_MAX_CHARS,
    DecisionAction,
    DecisionCommand,
    DecisionResult,
    RejectReason,
)
from blossom.modules.refund_requests.contract import (
    OPEN_STATUSES,
    Recommendation,
    RefundRequestView,
    RequestStatus,
)
from mcp.types import (
    ElicitRequest,
    ElicitRequestFormParams,
    ElicitResult,
    InputRequiredResult,
    ToolAnnotations,
)

CONFIRM_KEY = "confirm"
CONFIRM_SCHEMA = {
    "type": "object",
    "properties": {"confirm": {"type": "boolean", "title": "Do it now"}},
    "required": ["confirm"],
}
ACCEPT = "accept"
# Fixed, so a retried confirmation of the same request version replays the same decision.
DECISION_NAMESPACE = UUID("6f0f3a52-1d2b-4c69-9a55-2f4f0f7c1d11")
SENSITIVE = ToolAnnotations(
    title="Decide a refund case",
    destructiveHint=True,
    idempotentHint=True,
    openWorldHint=True,
)
CANCELLED = DecisionOutcome(status="cancelled", message="Cancelled; nothing changed.")
CASE_CHANGED = "The case changed. Call get_case and review it again."
DECISION_CHANGED = "The decision is not the one the person confirmed. Call decide_case again."
SHOWN_TEXT_MAX_CHARS = 300
CONTROL_CHARACTERS = re.compile(r"[\x00-\x1f\x7f]+")


async def decide_case(
    ctx: Context,
    case_id: UUID,
    action: Literal["approve", "reject"],
    final_reply: Annotated[str | None, Field(max_length=REPLY_MAX_CHARS)] = None,
    reason_code: RejectReason | None = None,
    note: Annotated[str | None, Field(max_length=NOTE_MAX_CHARS)] = None,
    eval_note: Annotated[str | None, Field(max_length=NOTE_MAX_CHARS)] = None,
    acknowledged_rule_change: bool = False,
) -> DecisionOutcome | InputRequiredResult:
    """Approve or reject the open refund request of a case. Sensitive: an approval can move
    money, so the person confirms first. Call get_case before. Leave final_reply empty to send
    the draft reply of the agent unchanged. A reject needs a reason_code. An approval over the
    limit of a team member goes to an admin by itself."""
    actor = await staff_actor(ctx)
    with domain_errors():
        case = await app_container(ctx).cases.detail(case_id)
    request = open_request(case)
    command = decision_command(
        request, action, final_reply, reason_code, note, eval_note, acknowledged_rule_change
    )
    message = confirmation_text(case, request, command)
    preview = DecisionPreview(
        request_id=request.id,
        version=request.version,
        command_digest=digest(actor, case_id, command),
    )
    if not uses_input_required(ctx):
        answer = await ctx.elicit(message, response_type=ConfirmAnswer)
        accepted = isinstance(answer, AcceptedElicitation) and answer.data.confirm
        return await commit(ctx, actor, case_id, command) if accepted else CANCELLED
    if ctx.input_responses is None:
        return confirmation_request(message, preview)
    if not was_confirmed(ctx):
        return CANCELLED
    if ctx.request_state is None:
        raise ToolError(DECISION_CHANGED)
    confirmed = DecisionPreview.model_validate_json(ctx.request_state)
    if (confirmed.request_id, confirmed.version) != (request.id, request.version):
        raise ToolError(CASE_CHANGED)
    if confirmed.command_digest != preview.command_digest:
        raise ToolError(DECISION_CHANGED)
    return await commit(ctx, actor, case_id, command)


def digest(actor: Actor, case_id: UUID, command: DecisionCommand) -> str:
    confirmed = {"actor": actor.principal, **command.fingerprint(case_id)}
    return hashlib.sha256(json.dumps(confirmed, sort_keys=True).encode()).hexdigest()


def shown(untrusted_text: str) -> str:
    """Member and agent text, on one line, cut, and quoted so it cannot pose as the action."""
    one_line = CONTROL_CHARACTERS.sub(" ", untrusted_text).strip()
    is_cut = len(one_line) > SHOWN_TEXT_MAX_CHARS
    return json.dumps(one_line[:SHOWN_TEXT_MAX_CHARS] + ("..." if is_cut else ""))


def open_request(case: CaseDetail) -> RefundRequestView:
    request = case.refund_request
    if request is None:
        raise ToolError("This case has no request to decide. Call rerun_investigation first.")
    if request.status not in OPEN_STATUSES:
        raise ToolError("Someone already decided this case. Call get_case to see the result.")
    return request


def decision_command(
    request: RefundRequestView,
    action: Literal["approve", "reject"],
    final_reply: str | None,
    reason_code: RejectReason | None,
    note: str | None,
    eval_note: str | None,
    acknowledged_rule_change: bool,
) -> DecisionCommand:
    """The version comes from the case just read: the agent never sends one."""
    try:
        return DecisionCommand(
            action=DecisionAction(action),
            request_id=request.id,
            expected_version=request.version,
            final_reply=final_reply or request.final_reply or request.draft_reply,
            reason_code=reason_code,
            note=note,
            eval_note=eval_note,
            acknowledged_rule_change=acknowledged_rule_change,
        )
    except ValidationError as exc:
        reasons = "; ".join(str(error["msg"]) for error in exc.errors())
        raise ToolError(f"The decision is not complete: {reasons}.") from exc


def confirmation_text(
    case: CaseDetail, request: RefundRequestView, command: DecisionCommand
) -> str:
    """The action comes first in a fixed sentence; the text of others follows as fields."""
    if command.action is DecisionAction.REJECT:
        action = (
            f"REJECT the request ({command.reason_code}). No money moves, and the case goes back "
            "to the list."
        )
    elif request.recommendation is Recommendation.DECLINE:
        action = "SEND THE DECLINE to the member. No money moves."
    elif request.requires_supervisor and request.status is RequestStatus.PENDING_REVIEW:
        action = (
            f"APPROVE A ${request.amount} REFUND AND SEND IT TO AN ADMIN. No money moves until "
            "an admin approves it too."
        )
    else:
        action = f"APPROVE A ${request.amount} REFUND. This sends money through core banking."
    return (
        f"{action}\nCase: {case.id}\nCase subject: {shown(case.subject)}\n"
        f"Reply to the member: {shown(command.final_reply)}"
    )


def uses_input_required(ctx: Context) -> bool:
    """Clients on 2026-07-28 or later confirm through InputRequiredResult; older ones through
    an elicitation request."""
    request_context = ctx.request_context
    return request_context is not None and request_context.protocol_version in (
        MODERN_PROTOCOL_VERSIONS
    )


def confirmation_request(message: str, preview: DecisionPreview) -> InputRequiredResult:
    return InputRequiredResult(
        input_requests={
            CONFIRM_KEY: ElicitRequest(
                params=ElicitRequestFormParams(message=message, requested_schema=CONFIRM_SCHEMA)
            )
        },
        request_state=preview.model_dump_json(),
    )


def was_confirmed(ctx: Context) -> bool:
    answer = (ctx.input_responses or {}).get(CONFIRM_KEY)
    return (
        isinstance(answer, ElicitResult)
        and answer.action == ACCEPT
        and (answer.content or {}).get(CONFIRM_KEY) is True
    )


async def commit(
    ctx: Context, actor: Actor, case_id: UUID, command: DecisionCommand
) -> DecisionOutcome:
    key = uuid5(
        DECISION_NAMESPACE,
        f"{case_id}:{command.request_id}:{command.expected_version}:{command.action}",
    )
    with domain_errors():
        result = await app_container(ctx).decisions.decide(actor, case_id, str(key), command)
    return outcome_of(result)


def outcome_of(result: DecisionResult) -> DecisionOutcome:
    sent_on = result.request_status is RequestStatus.AWAITING_SUPERVISOR
    return DecisionOutcome(
        status="sent_to_supervisor" if sent_on else "done",
        request_status=result.request_status,
        case_status=result.case_status,
        message=result.message,
    )


def register_decision_tools(mcp: FastMCP) -> None:
    mcp.tool(annotations=SENSITIVE, tags={"sensitive", "write"}, meta={"sensitive": True})(
        decide_case
    )
