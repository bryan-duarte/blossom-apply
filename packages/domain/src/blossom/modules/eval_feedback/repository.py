from datetime import timedelta
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from blossom.modules.eval_feedback.contract import (
    CandidateStatus,
    CandidateView,
    NewCandidate,
    Verdict,
)
from blossom.modules.eval_feedback.models import EvalCandidate
from blossom.modules.eval_feedback.schemas import DraftJob

LEASE = timedelta(seconds=120)
RESOLVED_STATUS = {
    Verdict.ACCEPT: CandidateStatus.ACCEPTED,
    Verdict.DISCARD: CandidateStatus.DISCARDED,
}


def _view(row: EvalCandidate) -> CandidateView:
    return CandidateView.model_validate(row, from_attributes=True)


class EvalCandidatesRepository:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = sessions

    async def enqueue(self, session: AsyncSession, candidate: NewCandidate) -> None:
        """One candidate per decision: a replayed decision adds nothing."""
        await session.execute(
            insert(EvalCandidate)
            .values(id=uuid4(), status=CandidateStatus.QUEUED, **candidate.model_dump())
            .on_conflict_do_nothing(index_elements=[EvalCandidate.decision_id])
        )

    async def lease_next(self, max_attempts: int) -> DraftJob | None:
        """A candidate that used its attempts is never leased again, also after a crash."""
        is_due = (
            (EvalCandidate.status == CandidateStatus.QUEUED)
            & (EvalCandidate.next_attempt_at <= func.now())
            & (EvalCandidate.attempts < max_attempts)
        )
        is_free = or_(
            EvalCandidate.lease_expires_at.is_(None), EvalCandidate.lease_expires_at < func.now()
        )
        async with self._sessions.begin() as session:
            next_id = (
                select(EvalCandidate.id)
                .where(is_due, is_free)
                .order_by(EvalCandidate.next_attempt_at)
                .limit(1)
                .with_for_update(skip_locked=True)
            )
            row = await session.scalar(
                update(EvalCandidate)
                .where(EvalCandidate.id == next_id.scalar_subquery())
                .values(
                    lease_expires_at=func.now() + LEASE,
                    attempts=EvalCandidate.attempts + 1,
                    updated_at=func.now(),
                )
                .returning(EvalCandidate)
            )
            return DraftJob.model_validate(row, from_attributes=True) if row else None

    async def save_draft(
        self, candidate_id: UUID, golden: dict[str, Any], rationale: str, model: str
    ) -> None:
        async with self._sessions.begin() as session:
            await session.execute(
                update(EvalCandidate)
                .where(EvalCandidate.id == candidate_id)
                .values(
                    status=CandidateStatus.PENDING_REVIEW,
                    golden=golden,
                    rationale=rationale,
                    drafted_model=model,
                    error_code=None,
                    lease_expires_at=None,
                    updated_at=func.now(),
                )
            )

    async def retry_later(self, candidate_id: UUID, error_code: str, delay: timedelta) -> None:
        await self._finish_attempt(
            candidate_id,
            CandidateStatus.QUEUED,
            error_code,
            next_attempt_at=func.now() + delay,
        )

    async def give_up(self, candidate_id: UUID, error_code: str) -> None:
        await self._finish_attempt(candidate_id, CandidateStatus.FAILED, error_code)

    async def _finish_attempt(
        self, candidate_id: UUID, status: CandidateStatus, error_code: str, **values: Any
    ) -> None:
        async with self._sessions.begin() as session:
            await session.execute(
                update(EvalCandidate)
                .where(EvalCandidate.id == candidate_id)
                .values(
                    status=status,
                    error_code=error_code,
                    lease_expires_at=None,
                    updated_at=func.now(),
                    **values,
                )
            )

    async def with_status(self, status: CandidateStatus) -> list[CandidateView]:
        async with self._sessions() as session:
            rows = await session.scalars(
                select(EvalCandidate)
                .where(EvalCandidate.status == status)
                .order_by(EvalCandidate.created_at)
            )
            return [_view(row) for row in rows]

    async def resolve(
        self, candidate_id: UUID, verdict: Verdict, reviewer_id: str
    ) -> CandidateView | None:
        """None when the candidate does not wait for a review."""
        async with self._sessions.begin() as session:
            row = await session.scalar(
                update(EvalCandidate)
                .where(
                    EvalCandidate.id == candidate_id,
                    EvalCandidate.status == CandidateStatus.PENDING_REVIEW,
                )
                .values(
                    status=RESOLVED_STATUS[verdict],
                    reviewed_by=reviewer_id,
                    reviewed_at=func.now(),
                    updated_at=func.now(),
                )
                .returning(EvalCandidate)
            )
            return _view(row) if row else None

    async def find(self, candidate_id: UUID) -> CandidateView | None:
        async with self._sessions() as session:
            row = await session.get(EvalCandidate, candidate_id)
            return _view(row) if row else None

    async def accepted_not_exported(self) -> list[CandidateView]:
        async with self._sessions() as session:
            rows = await session.scalars(
                select(EvalCandidate)
                .where(
                    EvalCandidate.status == CandidateStatus.ACCEPTED,
                    EvalCandidate.exported_at.is_(None),
                )
                .order_by(EvalCandidate.reviewed_at)
            )
            return [_view(row) for row in rows]

    async def mark_exported(self, candidate_ids: list[UUID]) -> None:
        async with self._sessions.begin() as session:
            await session.execute(
                update(EvalCandidate)
                .where(EvalCandidate.id.in_(candidate_ids), EvalCandidate.exported_at.is_(None))
                .values(exported_at=func.now(), updated_at=func.now())
            )
