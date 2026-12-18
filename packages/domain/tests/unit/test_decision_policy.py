from decimal import Decimal
from uuid import UUID

import pytest

from blossom.core.actor import Actor, ActorRole
from blossom.core.errors import Forbidden
from blossom.modules.cases.contract import CaseStatus
from blossom.modules.decisions.contract import DecisionAction, DecisionCommand, RejectReason
from blossom.modules.decisions.errors import AlreadyDecided
from blossom.modules.decisions.policy import next_step
from blossom.modules.refund_requests.contract import LockedRequest, Recommendation, RequestStatus

REQUEST_ID = UUID("00000000-0000-4000-8000-000000000001")
CASE_ID = UUID("00000000-0000-4000-8000-000000000002")
ANALYST = Actor(role=ActorRole.LUIS, id="S14")
SUPERVISOR = Actor(role=ActorRole.SUPERVISOR, id="S02")
OTHER_SUPERVISOR = Actor(role=ActorRole.SUPERVISOR, id="S03")
MEMBER = Actor(role=ActorRole.MEMBER, id="330")


def locked_request(
    status: RequestStatus = RequestStatus.PENDING_REVIEW,
    recommendation: Recommendation = Recommendation.REFUND,
) -> LockedRequest:
    return LockedRequest(
        id=REQUEST_ID,
        case_id=CASE_ID,
        status=status,
        recommendation=recommendation,
        amount=Decimal("35.00"),
        sub_account_id=10,
        fee_transaction_ids=[1],
        requires_supervisor=False,
        rules_version=1,
        draft_reply="The fee is refunded.",
        version=1,
    )


def command(action: DecisionAction) -> DecisionCommand:
    reason = RejectReason.EVIDENCE_INSUFFICIENT if action is DecisionAction.REJECT else None
    return DecisionCommand(
        action=action,
        request_id=REQUEST_ID,
        expected_version=1,
        final_reply="The fee is refunded.",
        reason_code=reason,
    )


APPROVE = command(DecisionAction.APPROVE)
REJECT = command(DecisionAction.REJECT)


def test_an_analyst_approval_under_the_limit_creates_the_refund() -> None:
    step = next_step(locked_request(), ANALYST, APPROVE, set(), needs_supervisor=False)

    assert step.request_status is RequestStatus.APPROVED
    assert step.case_status is CaseStatus.REFUND_PENDING
    assert step.creates_refund is True


def test_an_approved_decline_sends_the_reply_and_creates_no_refund() -> None:
    request = locked_request(recommendation=Recommendation.DECLINE)

    step = next_step(request, ANALYST, APPROVE, set(), needs_supervisor=True)

    assert step.case_status is CaseStatus.RESOLVED
    assert step.sends_reply is True
    assert step.creates_refund is False


def test_a_rejection_sends_the_case_back_to_manual_review() -> None:
    step = next_step(locked_request(), ANALYST, REJECT, set(), needs_supervisor=False)

    assert step.request_status is RequestStatus.REJECTED
    assert step.case_status is CaseStatus.MANUAL_REVIEW
    assert step.creates_refund is False


def test_the_first_approval_over_the_limit_only_sends_the_request_to_a_supervisor() -> None:
    step = next_step(locked_request(), ANALYST, APPROVE, set(), needs_supervisor=True)

    assert step.request_status is RequestStatus.AWAITING_SUPERVISOR
    assert step.creates_refund is False
    assert step.is_final is False


def test_a_second_supervisor_approval_creates_the_refund() -> None:
    request = locked_request(status=RequestStatus.AWAITING_SUPERVISOR)

    step = next_step(request, OTHER_SUPERVISOR, APPROVE, {"S02"}, needs_supervisor=True)

    assert step.case_status is CaseStatus.REFUND_PENDING
    assert step.creates_refund is True


def test_the_first_approver_cannot_give_the_second_approval() -> None:
    request = locked_request(status=RequestStatus.AWAITING_SUPERVISOR)

    with pytest.raises(Forbidden, match="same_approver"):
        next_step(request, SUPERVISOR, APPROVE, {"S02"}, needs_supervisor=True)


def test_an_analyst_cannot_decide_a_request_that_waits_for_a_supervisor() -> None:
    request = locked_request(status=RequestStatus.AWAITING_SUPERVISOR)

    with pytest.raises(Forbidden, match="supervisor_only"):
        next_step(request, ANALYST, APPROVE, {"S02"}, needs_supervisor=True)


def test_a_member_cannot_decide_a_request() -> None:
    with pytest.raises(Forbidden, match="staff_only"):
        next_step(locked_request(), MEMBER, APPROVE, set(), needs_supervisor=False)


@pytest.mark.parametrize(
    "status",
    [RequestStatus.APPROVED, RequestStatus.REJECTED, RequestStatus.SUPERSEDED],
)
def test_a_closed_request_cannot_be_decided_again(status: RequestStatus) -> None:
    with pytest.raises(AlreadyDecided):
        next_step(locked_request(status=status), ANALYST, APPROVE, set(), needs_supervisor=False)
