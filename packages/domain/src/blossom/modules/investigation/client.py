from typing import Protocol
from uuid import UUID

from blossom.modules.investigation.contract import (
    AgentExchange,
    PipelineProgress,
    RunAccepted,
    RunSummary,
)


class InvestigationClient(Protocol):
    async def start_run(self, case_id: UUID, actor_id: str) -> RunAccepted: ...


class RunSummaries(Protocol):
    async def latest_for_case(self, case_id: UUID) -> RunSummary | None: ...


# Inbound: the use cases the API may call. The container exposes the module as this type.
class InvestigationCommands(Protocol):
    async def start_run(self, case_id: UUID, actor_id: str) -> RunAccepted: ...

    async def send_message(self, case_id: UUID, question: str, actor_id: str) -> RunAccepted: ...

    async def exchanges(self, case_id: UUID) -> list[AgentExchange]: ...

    async def pipeline_progress(self, conversation_id: int) -> PipelineProgress: ...

    async def reap_stale_runs(self) -> None: ...
