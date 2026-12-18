from typing import Protocol
from uuid import UUID

from blossom.contracts.ai_usage import AiUsageSummary, NewAiUsage


class AiUsageClient(Protocol):
    async def record(self, usage: NewAiUsage) -> None: ...

    async def summary_for_case(self, case_id: UUID) -> AiUsageSummary: ...
