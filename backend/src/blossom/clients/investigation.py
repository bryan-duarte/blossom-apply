from typing import Protocol
from uuid import UUID


class InvestigationClient(Protocol):
    async def start_run(self, case_id: UUID, actor_id: str) -> object: ...


class InvestigationNotReady:
    async def start_run(self, case_id: UUID, actor_id: str) -> None:
        return None
