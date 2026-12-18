import asyncio
import contextlib
from collections.abc import AsyncIterator
from uuid import UUID

from blossom.modules.run_events.contract import NewRunEvent, RunEvent, RunEventType
from blossom.modules.run_events.listener import RunEventsListener
from blossom.modules.run_events.store import RunEventsStore

POLL_FALLBACK_S = 15.0
MAX_IDLE_POLLS = 40


class RunEventsService:
    def __init__(self, store: RunEventsStore, listener: RunEventsListener) -> None:
        self._store = store
        self._listener = listener

    async def append(self, run_id: UUID, event: NewRunEvent) -> RunEvent:
        return await self._store.append(run_id, event)

    async def history(self, run_id: UUID) -> list[RunEvent]:
        return await self._store.since(run_id, 0)

    async def follow(self, run_id: UUID, after_id: int) -> AsyncIterator[RunEvent]:
        wakeup = self._listener.subscribe(run_id)
        last_id = after_id
        idle_polls = 0
        try:
            while idle_polls < MAX_IDLE_POLLS:
                events = await self._store.since(run_id, last_id)
                idle_polls = 0 if events else idle_polls + 1
                for event in events:
                    yield event
                    last_id = event.id
                    if event.type is RunEventType.RUN_FINISHED:
                        return
                with contextlib.suppress(TimeoutError):
                    await asyncio.wait_for(wakeup.wait(), POLL_FALLBACK_S)
                wakeup.clear()
        finally:
            self._listener.unsubscribe(run_id, wakeup)
