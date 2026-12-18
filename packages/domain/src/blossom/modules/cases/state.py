from uuid import UUID

from sqlalchemy import func, update
from sqlalchemy.ext.asyncio import AsyncSession

from blossom.core.errors import Conflict
from blossom.modules.cases.contract import CaseStatus
from blossom.modules.cases.models import Case

ALLOWED: dict[CaseStatus, frozenset[CaseStatus]] = {
    CaseStatus.SCREENING: frozenset(
        {CaseStatus.BLOCKED, CaseStatus.NEEDS_TRIAGE, CaseStatus.READY, CaseStatus.OUT_OF_SCOPE}
    ),
    CaseStatus.READY: frozenset({CaseStatus.INVESTIGATING}),
    CaseStatus.NEEDS_TRIAGE: frozenset({CaseStatus.INVESTIGATING, CaseStatus.RESOLVED}),
    CaseStatus.BLOCKED: frozenset({CaseStatus.INVESTIGATING, CaseStatus.RESOLVED}),
    CaseStatus.INVESTIGATING: frozenset({CaseStatus.AWAITING_DECISION, CaseStatus.MANUAL_REVIEW}),
    CaseStatus.MANUAL_REVIEW: frozenset(
        {
            CaseStatus.INVESTIGATING,
            CaseStatus.RESOLVED,
            CaseStatus.AWAITING_SUPERVISOR,
            CaseStatus.REFUND_PENDING,
        }
    ),
    CaseStatus.AWAITING_DECISION: frozenset(
        {
            CaseStatus.AWAITING_SUPERVISOR,
            CaseStatus.REFUND_PENDING,
            CaseStatus.RESOLVED,
            CaseStatus.INVESTIGATING,
            CaseStatus.MANUAL_REVIEW,
        }
    ),
    CaseStatus.AWAITING_SUPERVISOR: frozenset(
        {CaseStatus.REFUND_PENDING, CaseStatus.RESOLVED, CaseStatus.MANUAL_REVIEW}
    ),
    CaseStatus.REFUND_PENDING: frozenset({CaseStatus.RESOLVED, CaseStatus.MANUAL_REVIEW}),
    CaseStatus.RESOLVED: frozenset({CaseStatus.INVESTIGATING}),
}


def can_move(current: CaseStatus, target: CaseStatus) -> bool:
    return target in ALLOWED.get(current, frozenset())


async def transition(
    session: AsyncSession,
    case_id: UUID,
    expected: CaseStatus,
    target: CaseStatus,
    version: int,
    attention_reason_code: str | None = None,
) -> int:
    if not can_move(expected, target):
        raise Conflict("case_transition_not_allowed")
    new_version = await session.scalar(
        update(Case)
        .where(Case.id == case_id, Case.status == expected, Case.version == version)
        .values(
            status=target,
            version=Case.version + 1,
            attention_reason_code=attention_reason_code,
            updated_at=func.now(),
        )
        .returning(Case.version)
    )
    if new_version is None:
        raise Conflict("case_state_changed")
    return int(new_version)
