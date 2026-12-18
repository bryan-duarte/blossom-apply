from blossom.core.actor import Actor, ActorRole
from blossom.core.errors import Forbidden
from blossom.modules.cases.contract import CaseStatus
from blossom.modules.decisions.contract import DecisionAction, DecisionCommand, DecisionStep
from blossom.modules.decisions.errors import AlreadyDecided
from blossom.modules.refund_requests.contract import OPEN_STATUSES, LockedRequest, Recommendation
from blossom.modules.refund_requests.contract import RequestStatus as Request

REJECTED = DecisionStep(request_status=Request.REJECTED, case_status=CaseStatus.MANUAL_REVIEW)
DECLINE_APPROVED = DecisionStep(
    request_status=Request.APPROVED, case_status=CaseStatus.RESOLVED, sends_reply=True
)
REFUND_APPROVED = DecisionStep(
    request_status=Request.APPROVED, case_status=CaseStatus.REFUND_PENDING, creates_refund=True
)
SENT_TO_SUPERVISOR = DecisionStep(
    request_status=Request.AWAITING_SUPERVISOR,
    case_status=CaseStatus.AWAITING_SUPERVISOR,
    is_final=False,
)


def _approval(
    request: LockedRequest, actor: Actor, prior_approvers: set[str], needs_supervisor: bool
) -> DecisionStep:
    if request.recommendation is Recommendation.DECLINE:
        return DECLINE_APPROVED
    # Over the limit, two different people approve: the first one only sends it on.
    if needs_supervisor and request.status is Request.PENDING_REVIEW:
        return SENT_TO_SUPERVISOR
    if actor.id in prior_approvers:
        raise Forbidden("same_approver")
    return REFUND_APPROVED


def next_step(
    request: LockedRequest,
    actor: Actor,
    command: DecisionCommand,
    prior_approvers: set[str],
    needs_supervisor: bool,
) -> DecisionStep:
    """needs_supervisor is the stored flag OR the limit of the active rules, so a lower limit
    also applies to requests that were open when the rules changed."""
    if request.status not in OPEN_STATUSES:
        raise AlreadyDecided()
    if not actor.is_staff:
        raise Forbidden("staff_only")
    waits_for_supervisor = request.status is Request.AWAITING_SUPERVISOR
    if waits_for_supervisor and actor.role is not ActorRole.SUPERVISOR:
        raise Forbidden("supervisor_only")
    if command.action is DecisionAction.REJECT:
        return REJECTED
    return _approval(request, actor, prior_approvers, needs_supervisor)
