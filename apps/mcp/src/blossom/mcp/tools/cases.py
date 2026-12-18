import base64
import binascii
from typing import Annotated
from uuid import UUID

from fastmcp import Context, FastMCP
from fastmcp.exceptions import ToolError
from pydantic import Field

from blossom.mcp.auth import app_container, staff_actor
from blossom.mcp.errors import domain_errors
from blossom.mcp.schemas import (
    CaseCard,
    CaseDetailLevel,
    CasePage,
    CaseReview,
    QueueView,
    RequestBrief,
)
from blossom.modules.cases.contract import CaseStatus, CaseSummary
from blossom.modules.cases.detail import CaseDetail
from blossom.modules.screening.contract import RiskLevel
from mcp.types import ToolAnnotations

MAX_PAGE_SIZE = 50
QUEUE_BATCH = 100
MAX_CASES_SCANNED = 1000
READ_ONLY = ToolAnnotations(readOnlyHint=True, openWorldHint=False)

# The same groups as the queue of the web app (case-review/labels.ts).
VIEW_OF_STATUS: dict[CaseStatus, QueueView | None] = {
    CaseStatus.AWAITING_DECISION: "decide",
    CaseStatus.AWAITING_SUPERVISOR: "supervisor",
    CaseStatus.MANUAL_REVIEW: "person",
    CaseStatus.BLOCKED: "person",
    CaseStatus.NEEDS_TRIAGE: "person",
    CaseStatus.INVESTIGATING: "working",
    CaseStatus.READY: "working",
    CaseStatus.SCREENING: "working",
    CaseStatus.REFUND_PENDING: "done",
    CaseStatus.RESOLVED: "done",
    CaseStatus.OUT_OF_SCOPE: None,
}


def in_view(status: CaseStatus, view: QueueView) -> bool:
    group = VIEW_OF_STATUS[status]
    if group is None:
        return False
    return group != "done" if view == "open" else group == view


def matches(summary: CaseSummary, view: QueueView, risk: RiskLevel | None, text: str) -> bool:
    has_risk = risk is None or summary.risk_level is risk
    has_text = not text or text in f"{summary.subject} {summary.member_label}".lower()
    return in_view(summary.status, view) and has_risk and has_text


def encode_offset(offset: int) -> str:
    return base64.urlsafe_b64encode(str(offset).encode()).decode()


def decode_offset(cursor: str | None) -> int:
    if cursor is None:
        return 0
    try:
        return int(base64.urlsafe_b64decode(cursor.encode()).decode())
    except (binascii.Error, ValueError) as exc:
        raise ToolError("This cursor is not valid. Call find_cases without a cursor.") from exc


async def find_cases(
    ctx: Context,
    view: QueueView = "decide",
    risk: RiskLevel | None = None,
    search: Annotated[str | None, Field(max_length=100)] = None,
    limit: Annotated[int, Field(ge=1, le=MAX_PAGE_SIZE)] = 10,
    cursor: str | None = None,
) -> CasePage:
    """List the cases in a queue view, oldest wait first. view=decide holds the cases that wait
    for your decision; view=supervisor the second approvals; view=person the hand-offs."""
    await staff_actor(ctx)
    cases = app_container(ctx).cases
    text = (search or "").strip().lower()
    found: list[CaseCard] = []
    queue_cursor: str | None = None
    scanned = 0
    while scanned < MAX_CASES_SCANNED:
        page = await cases.queue(view == "done", queue_cursor, QUEUE_BATCH)
        scanned += len(page.items)
        found.extend(CaseCard.of(case) for case in page.items if matches(case, view, risk, text))
        queue_cursor = page.next_cursor
        if queue_cursor is None:
            break
    offset = decode_offset(cursor)
    page_items = found[offset : offset + limit]
    has_more = offset + limit < len(found)
    return CasePage(
        items=page_items, next_cursor=encode_offset(offset + limit) if has_more else None
    )


async def get_case(ctx: Context, case_id: UUID, detail: CaseDetailLevel = "summary") -> CaseReview:
    """Read one case: the screening reason, the open request of the agent and its draft reply.
    detail=full adds the fee day timeline, the rule results, the citations, the decisions and
    the AI cost."""
    await staff_actor(ctx)
    with domain_errors():
        case = await app_container(ctx).cases.detail(case_id)
    return review_of(case, include_detail=detail == "full")


def review_of(case: CaseDetail, include_detail: bool) -> CaseReview:
    request = case.refund_request
    brief = (
        RequestBrief(
            id=request.id,
            status=request.status,
            recommendation=request.recommendation,
            amount=request.amount,
            rule_verdict=request.rule_verdict,
            requires_supervisor=request.requires_supervisor,
            rules_changed_since=request.rules_changed_since,
            summary=request.summary,
            draft_reply=request.draft_reply,
            version=request.version,
        )
        if request
        else None
    )
    return CaseReview(
        case=CaseCard.of(case),
        attention_reason=case.attention_reason,
        request=brief,
        detail=case if include_detail else None,
    )


def register_case_tools(mcp: FastMCP) -> None:
    mcp.tool(annotations=READ_ONLY, tags={"read"})(find_cases)
    mcp.tool(annotations=READ_ONLY, tags={"read"})(get_case)
