from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from blossom.contracts.cases import CaseRecord, NewCase
from blossom.modules.cases.models import Case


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

    async def conversation_ids(self, conversation_ids: list[int]) -> set[int]:
        async with self._sessions() as session:
            rows = await session.scalars(
                select(Case.conversation_id).where(Case.conversation_id.in_(conversation_ids))
            )
            return set(rows)

    async def find(self, case_id: UUID) -> CaseRecord | None:
        async with self._sessions() as session:
            row = await session.get(Case, case_id)
            return _record(row) if row else None
