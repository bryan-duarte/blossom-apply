"""The public face of ai_usage: the ledger Protocol, and the helpers that price an AI call
and build its ledger row. Other modules import these from here, never from core."""

from typing import Protocol
from uuid import UUID

from blossom.modules.ai_usage.catalog import GUARDRAIL_MODEL, model_info
from blossom.modules.ai_usage.contract import AiUsageSummary, NewAiUsage
from blossom.modules.ai_usage.pricing import TokenCounts, price_call, price_units
from blossom.modules.ai_usage.usage_rows import (
    anthropic_usage,
    embedding_usage,
    guardrail_usage,
    jev_usage,
)

__all__ = [
    "GUARDRAIL_MODEL",
    "AiUsageClient",
    "TokenCounts",
    "anthropic_usage",
    "embedding_usage",
    "guardrail_usage",
    "jev_usage",
    "model_info",
    "price_call",
    "price_units",
]


class AiUsageClient(Protocol):
    async def record(self, usage: NewAiUsage) -> None: ...

    async def summary_for_case(self, case_id: UUID) -> AiUsageSummary: ...
