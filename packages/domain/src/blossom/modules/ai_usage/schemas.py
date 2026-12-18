from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from blossom.modules.ai_usage.contract import AiProvider, AiStep


class UsageGroup(BaseModel):
    model_config = ConfigDict(frozen=True)

    step: AiStep
    provider: AiProvider
    model: str
    calls: int
    input_tokens: int
    output_tokens: int
    cache_read_tokens: int
    cache_write_tokens: int
    latency_ms: int
    cost_usd: Decimal | None
    has_unknown_cost: bool
    fallback_used: bool
