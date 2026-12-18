from uuid import UUID

from sqlalchemy import insert, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from blossom.modules.run_events.contract import NewRunEvent, RunEvent
from blossom.modules.run_events.models import RunEventRow

CHANNEL = "run_events"
REPLAY_LIMIT = 500


def _event(row: RunEventRow) -> RunEvent:
    return RunEvent.model_validate(row, from_attributes=True)


class RunEventsStore:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = sessions

    async def append(self, run_id: UUID, event: NewRunEvent) -> RunEvent:
        async with self._sessions.begin() as session:
            row = await session.scalar(
                insert(RunEventRow)
                .values(run_id=run_id, **event.model_dump(mode="json"))
                .returning(RunEventRow)
            )
            assert row is not None
            await session.execute(
                text("SELECT pg_notify(:channel, :payload)"),
                {"channel": CHANNEL, "payload": f"{run_id}:{row.id}"},
            )
            return _event(row)

    async def since(self, run_id: UUID, after_id: int) -> list[RunEvent]:
        async with self._sessions() as session:
            rows = await session.scalars(
                select(RunEventRow)
                .where(RunEventRow.run_id == run_id, RunEventRow.id > after_id)
                .order_by(RunEventRow.id)
                .limit(REPLAY_LIMIT)
            )
            return [_event(row) for row in rows]
