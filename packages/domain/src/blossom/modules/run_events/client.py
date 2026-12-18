from collections.abc import AsyncIterator
from typing import Protocol
from uuid import UUID

from blossom.modules.run_events.contract import NewRunEvent, RunEvent


class RunEventsClient(Protocol):
    async def append(self, run_id: UUID, event: NewRunEvent) -> RunEvent: ...

    async def history(self, run_id: UUID) -> list[RunEvent]: ...

    def follow(self, run_id: UUID, after_id: int) -> AsyncIterator[RunEvent]: ...


# Inbound: the use cases the API may call. The container exposes the module as this type.
class RunEventsFeed(Protocol):
    def follow(self, run_id: UUID, after_id: int) -> AsyncIterator[RunEvent]: ...

    async def history(self, run_id: UUID) -> list[RunEvent]: ...
