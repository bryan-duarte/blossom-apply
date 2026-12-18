from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from blossom.modules.ai_usage.contract import AiProvider, AiStep


class ComparisonVariant(StrEnum):
    MIXED = "mixed"
    SONNET_ONLY = "sonnet_only"


class StepCost(BaseModel):
    model_config = ConfigDict(frozen=True)

    step: AiStep
    provider: AiProvider
    model: str
    calls: int
    input_tokens: int
    output_tokens: int
    cost_usd: Decimal | None
    latency_ms: int


class VariantSummary(BaseModel):
    model_config = ConfigDict(frozen=True)

    variant: ComparisonVariant
    agent_models: list[str]
    pass_rate: float
    by_category: dict[str, float]
    total_cost_usd: Decimal
    latency_ms_p50: int
    steps: list[StepCost]


class NewModelComparison(BaseModel):
    model_config = ConfigDict(frozen=True)

    dataset_version: int
    case_count: int
    judge_model: str
    variants: list[VariantSummary]


class ModelComparison(NewModelComparison):
    id: UUID
    created_at: datetime
