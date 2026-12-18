from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from blossom.core.actor import Actor
from blossom.core.db.engines import UnitOfWork
from blossom.core.errors import Forbidden, NotFound
from blossom.core.messages import message_for
from blossom.modules.audit.client import AuditClient
from blossom.modules.audit.contract import AuditEntry
from blossom.modules.cases.client import CasesClient
from blossom.modules.decisions.contract import (
    DecisionAction,
    DecisionCommand,
    DecisionResult,
    DecisionStep,
    DecisionView,
)
from blossom.modules.decisions.errors import (
    FeeAlreadyRefunded,
    RequestChanged,
    RuleChangeNotAcknowledged,
)
from blossom.modules.decisions.policy import next_step
from blossom.modules.decisions.repository import DecisionsRepository
from blossom.modules.eval_feedback.client import EvalCandidatesClient
from blossom.modules.eval_feedback.contract import CandidateKind, NewCandidate
from blossom.modules.idempotency.client import IdempotencyClient
from blossom.modules.idempotency.contract import StoredResponse
from blossom.modules.policies.client import PoliciesClient
from blossom.modules.refund_requests.client import RefundRequestDecisions
from blossom.modules.refund_requests.contract import LockedRequest, Recommendation
from blossom.modules.refunds.client import RefundOutboxClient
from blossom.modules.refunds.contract import RefundOrder, ReplyOrder

HTTP_OK = 200
REJECTED_BY_STAFF = "rejected_by_staff"


def result_message(step: DecisionStep) -> str:
    if step.creates_refund:
        return message_for("decision_refund_approved")
    if step.sends_reply:
        return message_for("decision_decline_sent")
    if not step.is_final:
        return message_for("decision_sent_to_supervisor")
    return message_for("decision_rejected")


class DecisionsService:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        idempotency: IdempotencyClient,
        requests: RefundRequestDecisions,
        policies: PoliciesClient,
        cases: CasesClient,
        audit: AuditClient,
        repository: DecisionsRepository,
        outbox: RefundOutboxClient,
        eval_candidates: EvalCandidatesClient,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._idempotency = idempotency
        self._requests = requests
        self._policies = policies
        self._cases = cases
        self._audit = audit
        self._repository = repository
        self._outbox = outbox
        self._eval_candidates = eval_candidates

    async def decide(
        self, actor: Actor, case_id: UUID, key: str, command: DecisionCommand
    ) -> DecisionResult:
        body_hash = self._idempotency.hash_body(command.fingerprint(case_id))
        active_rules = await self._policies.active_rule_set()
        async with self._unit_of_work.transaction() as session:
            claim = await self._idempotency.claim(session, actor.principal, key, body_hash)
            if claim.stored is not None:
                return DecisionResult.model_validate(claim.stored.body)
            # Case first, then request: the same order as the request creation of the agent,
            # which holds the same case lock.
            await self._cases.hold(session, case_id)
            if await self._cases.lock(session, case_id) is None:
                raise NotFound("case_not_found")
            request = await self._requests.lock_latest(session, case_id)
            if request is None:
                raise NotFound("refund_request_not_found")
            prior_approvers = await self._repository.approvers(session, request.id)
            over_limit = (
                request.recommendation is Recommendation.REFUND
                and request.amount > active_rules.values.luis_approval_limit
            )
            step = next_step(
                request,
                actor,
                command,
                prior_approvers,
                needs_supervisor=request.requires_supervisor or over_limit,
            )
            _check_view_is_current(request, command, active_rules.version)
            if (
                step.creates_refund
                and request.amount > active_rules.values.supervisor_approval_limit
            ):
                raise Forbidden("over_supervisor_limit")
            changed = await self._requests.set_status(
                session,
                request.id,
                command.expected_version,
                step.request_status,
                command.final_reply,
            )
            if not changed:
                raise RequestChanged()
            decision_id = await self._repository.insert(session, request, actor, command)
            await self._apply_side_effects(session, step, request, actor, command)
            await self._queue_eval_candidate(session, request, actor, command, decision_id)
            await self._audit.record(
                session,
                AuditEntry(
                    actor=actor,
                    action=f"decision.{command.action}",
                    entity_type="refund_request",
                    entity_id=str(request.id),
                    reason_code=command.reason_code,
                    data={"decision_id": str(decision_id), "case_id": str(case_id)},
                ),
            )
            result = DecisionResult(
                decision_id=decision_id,
                request_status=step.request_status,
                case_status=step.case_status,
                message=result_message(step),
            )
            stored = StoredResponse(code=HTTP_OK, body=result.model_dump(mode="json"))
            await self._idempotency.complete(session, actor.principal, key, stored)
        return result

    async def list_for_case(self, case_id: UUID) -> list[DecisionView]:
        return await self._repository.list_for_case(case_id)

    async def _queue_eval_candidate(
        self,
        session: AsyncSession,
        request: LockedRequest,
        actor: Actor,
        command: DecisionCommand,
        decision_id: UUID,
    ) -> None:
        """A reject or an edited reply corrects the agent, so it becomes an eval case."""
        is_reject = command.action is DecisionAction.REJECT
        reply_edited = command.final_reply.strip() != request.current_reply.strip()
        if not is_reject and not reply_edited:
            return
        await self._eval_candidates.enqueue(
            session,
            NewCandidate(
                decision_id=decision_id,
                case_id=request.case_id,
                refund_request_id=request.id,
                kind=CandidateKind.REJECT if is_reject else CandidateKind.EDIT,
                actor_id=actor.id,
                reason_code=command.reason_code,
                note=command.note,
                eval_note=command.eval_note,
                draft_reply=request.draft_reply,
                final_reply=command.final_reply,
            ),
        )

    async def _apply_side_effects(
        self,
        session: AsyncSession,
        step: DecisionStep,
        request: LockedRequest,
        actor: Actor,
        command: DecisionCommand,
    ) -> None:
        attention = REJECTED_BY_STAFF if command.action is DecisionAction.REJECT else None
        case = await self._cases.move(session, request.case_id, step.case_status, attention)
        if step.creates_refund and request.sub_account_id is not None:
            fees_claimed = await self._outbox.enqueue_refund(
                session,
                RefundOrder(
                    case_id=request.case_id,
                    refund_request_id=request.id,
                    sub_account_id=request.sub_account_id,
                    fee_transaction_ids=request.fee_transaction_ids,
                    amount=request.amount,
                    final_reply=command.final_reply,
                ),
            )
            if not fees_claimed:
                raise FeeAlreadyRefunded()
        if step.sends_reply:
            await self._outbox.enqueue_reply(
                session,
                ReplyOrder(
                    case_id=request.case_id,
                    conversation_id=case.conversation_id,
                    author_id=actor.id,
                    body=command.final_reply,
                ),
            )


def _check_view_is_current(
    request: LockedRequest, command: DecisionCommand, active_rules_version: int
) -> None:
    is_same_request = request.id == command.request_id
    if not is_same_request or request.version != command.expected_version:
        raise RequestChanged()
    rules_changed = active_rules_version > request.rules_version
    approves = command.action is DecisionAction.APPROVE
    if rules_changed and approves and not command.acknowledged_rule_change:
        raise RuleChangeNotAcknowledged()
