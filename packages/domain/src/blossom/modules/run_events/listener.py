import asyncio
from collections import defaultdict
from uuid import UUID

import asyncpg

from blossom.core.logging import get_logger
from blossom.modules.run_events.store import CHANNEL

logger = get_logger(__name__)


class RunEventsListener:
    def __init__(self, dsn: str) -> None:
        self._dsn = dsn
        self._connection: asyncpg.Connection | None = None
        self._wakeups: dict[UUID, set[asyncio.Event]] = defaultdict(set)

    async def start(self) -> None:
        try:
            self._connection = await asyncpg.connect(self._dsn)
            await self._connection.add_listener(CHANNEL, self._on_notification)
        except (OSError, asyncpg.PostgresError):
            logger.warning("run_events_listener_unavailable")

    async def stop(self) -> None:
        if self._connection is not None:
            await self._connection.close()

    def subscribe(self, run_id: UUID) -> asyncio.Event:
        wakeup = asyncio.Event()
        self._wakeups[run_id].add(wakeup)
        return wakeup

    def unsubscribe(self, run_id: UUID, wakeup: asyncio.Event) -> None:
        self._wakeups[run_id].discard(wakeup)
        if not self._wakeups[run_id]:
            del self._wakeups[run_id]

    def _on_notification(
        self, connection: asyncpg.Connection, pid: int, channel: str, payload: str
    ) -> None:
        run_id_text, _, _ = payload.partition(":")
        try:
            run_id = UUID(run_id_text)
        except ValueError:
            return
        for wakeup in self._wakeups.get(run_id, ()):
            wakeup.set()
