from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from blossom.modules.staff.contract import StaffMember, StaffRole
from blossom.modules.staff.models import Staff


def _member(row: Staff) -> StaffMember:
    return StaffMember.model_validate(row, from_attributes=True)


class StaffRepository:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = sessions

    async def all(self) -> list[StaffMember]:
        async with self._sessions() as session:
            return [
                _member(row) for row in await session.scalars(select(Staff).order_by(Staff.name))
            ]

    async def find(self, staff_id: str) -> StaffMember | None:
        async with self._sessions() as session:
            row = await session.get(Staff, staff_id)
            return _member(row) if row else None

    async def set_role(self, session: AsyncSession, staff_id: str, role: StaffRole) -> StaffMember:
        row = await session.scalar(
            update(Staff)
            .where(Staff.id == staff_id)
            .values(role=role, updated_at=func.now())
            .returning(Staff)
        )
        assert row is not None
        return _member(row)
