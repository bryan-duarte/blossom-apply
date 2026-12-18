from collections.abc import AsyncIterator
from typing import Protocol
from uuid import UUID

from blossom.modules.run_events.contract import NewRunEvent, RunEvent


class RunEventsClient(Protocol):
    async def append(self, run_id: UUID, event: NewRunEvent) -> RunEvent: ...

    async def history(self, run_id: UUID) -> list[RunEvent]: ...

    def follow(self, run_id: UUID, after_id: int) -> AsyncIterator[RunEvent]: ...
