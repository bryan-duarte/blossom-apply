from uuid import UUID

from sqlalchemy import case, func, or_, select, text, tuple_, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from blossom.modules.cases.contract import CaseRecord, CaseStatus, NewCase, QueueCursor
from blossom.modules.cases.models import Case
from blossom.modules.screening.contract import Topic

QUEUE_PRIORITY = (
    CaseStatus.AWAITING_DECISION,
    CaseStatus.AWAITING_SUPERVISOR,
    CaseStatus.MANUAL_REVIEW,
    CaseStatus.BLOCKED,
    CaseStatus.NEEDS_TRIAGE,
    CaseStatus.INVESTIGATING,
    CaseStatus.READY,
    CaseStatus.SCREENING,
    CaseStatus.REFUND_PENDING,
    CaseStatus.RESOLVED,
)
is_in_review_scope = or_(Case.topic == Topic.FEE_REFUND, Case.topic.is_(None)) & (
    Case.status != CaseStatus.OUT_OF_SCOPE
)
queue_rank = case(
    {status.value: rank for rank, status in enumerate(QUEUE_PRIORITY)},
    value=Case.status,
    else_=len(QUEUE_PRIORITY),
)


def _record(row: Case) -> CaseRecord:
    return CaseRecord.model_validate(row, from_attributes=True)


class CasesRepository:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = sessions

    async def insert_once(self, new_case: NewCase) -> tuple[CaseRecord, bool]:
        async with self._sessions.begin() as session:
            created_id = await session.scalar(
                insert(Case)
                .values(**new_case.model_dump(mode="json"))
                .on_conflict_do_nothing(index_elements=["conversation_id"])
                .returning(Case.id)
            )
            row = await session.scalar(
                select(Case).where(Case.conversation_id == new_case.conversation_id)
            )
            assert row is not None
            return _record(row), created_id is not None

    async def conversation_ids_with_finished_intake(self, conversation_ids: list[int]) -> set[int]:
        async with self._sessions() as session:
            rows = await session.scalars(
                select(Case.conversation_id).where(
                    Case.conversation_id.in_(conversation_ids),
                    Case.intake_completed_at.is_not(None),
                )
            )
            return set(rows)

    async def find_by_conversation(self, conversation_id: int) -> CaseRecord | None:
        async with self._sessions() as session:
            row = await session.scalar(select(Case).where(Case.conversation_id == conversation_id))
            return _record(row) if row else None

    async def mark_intake_completed(self, case_id: UUID) -> None:
        async with self._sessions.begin() as session:
            await session.execute(
                update(Case)
                .where(Case.id == case_id, Case.intake_completed_at.is_(None))
                .values(intake_completed_at=func.now())
            )

    async def find(self, case_id: UUID) -> CaseRecord | None:
        async with self._sessions() as session:
            row = await session.get(Case, case_id)
            return _record(row) if row else None

    async def queue(
        self, include_resolved: bool, after: QueueCursor | None, limit: int
    ) -> list[tuple[CaseRecord, int]]:
        """One page of the queue in priority order, each case with its rank (for the cursor)."""
        query = select(Case, queue_rank).where(is_in_review_scope)
        if not include_resolved:
            query = query.where(Case.status != CaseStatus.RESOLVED)
        if after is not None:
            query = query.where(
                tuple_(queue_rank, Case.created_at, Case.id)
                > tuple_(after.rank, after.created_at, after.id)
            )
        async with self._sessions() as session:
            rows = await session.execute(
                query.order_by(queue_rank, Case.created_at, Case.id).limit(limit)
            )
            return [(_record(row[0]), row[1]) for row in rows]

    async def open_counts(self) -> dict[CaseStatus, int]:
        async with self._sessions() as session:
            rows = await session.execute(
                select(Case.status, func.count())
                .where(is_in_review_scope, Case.status != CaseStatus.RESOLVED)
                .group_by(Case.status)
            )
            return {CaseStatus(status): count for status, count in rows}

    async def find_in_scope(self, case_id: UUID) -> CaseRecord | None:
        async with self._sessions() as session:
            row = await session.scalar(select(Case).where(Case.id == case_id, is_in_review_scope))
            return _record(row) if row else None

    async def hold(self, session: AsyncSession, case_id: UUID) -> CaseRecord | None:
        """Serialize work on one case until the transaction ends, without a row lock: a row
        lock needs UPDATE rights, which the agent role does not have."""
        await session.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:case_id, 0))"),
            {"case_id": str(case_id)},
        )
        row = await session.scalar(select(Case).where(Case.id == case_id))
        return _record(row) if row else None

    async def lock(self, session: AsyncSession, case_id: UUID) -> CaseRecord | None:
        row = await session.scalar(select(Case).where(Case.id == case_id).with_for_update())
        return _record(row) if row else None

    async def set_attention(
        self, session: AsyncSession, case_id: UUID, attention_reason_code: str
    ) -> None:
        await session.execute(
            update(Case)
            .where(Case.id == case_id)
            .values(attention_reason_code=attention_reason_code, updated_at=func.now())
        )
