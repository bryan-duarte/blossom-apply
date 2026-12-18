from typing import Protocol
from uuid import UUID

from blossom.modules.investigation.contract import RunAccepted, RunSummary


class InvestigationClient(Protocol):
    async def start_run(self, case_id: UUID, actor_id: str) -> RunAccepted: ...


class RunSummaries(Protocol):
    async def latest_for_case(self, case_id: UUID) -> RunSummary | None: ...
