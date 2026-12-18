from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AiProvider(StrEnum):
    ANTHROPIC = "anthropic"
    OPENROUTER = "openrouter"
    AWS_BEDROCK = "aws_bedrock"


class AiStep(StrEnum):
    INPUT_CHECK = "input_check"
    SCREENING = "screening"
    INVESTIGATION = "investigation"
    POLICY_RESEARCH = "policy_research"
    POLICY_SEARCH = "policy_search"
    EVIDENCE_CHECK = "evidence_check"
    QUESTION_CHECK = "question_check"
    EVAL_DRAFTING = "eval_drafting"


class CostSource(StrEnum):
    PRICE_TABLE = "price_table"
    PROVIDER_REPORTED = "provider_reported"
    UNKNOWN = "unknown"


class NewAiUsage(BaseModel):
    model_config = ConfigDict(frozen=True)

    case_id: UUID
    run_id: UUID | None = None
    step: AiStep
    provider: AiProvider
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    billed_units: int = 0
    latency_ms: int
    cost_usd: Decimal | None
    cost_source: CostSource
    fallback_used: bool = False


class AiUsageLine(BaseModel):
    model_config = ConfigDict(frozen=True)

    step: AiStep
    provider: AiProvider
    model_label: str
    role: str
    calls: int
    input_tokens: int
    output_tokens: int
    cache_read_tokens: int
    cache_write_tokens: int
    latency_ms: int
    cost_usd: Decimal | None
    fallback_used: bool


class AiUsageSummary(BaseModel):
    model_config = ConfigDict(frozen=True)

    total_cost_usd: Decimal | None
    has_unknown_cost: bool
    calls: int
    latency_ms: int
    lines: list[AiUsageLine]

    @classmethod
    def empty(cls) -> "AiUsageSummary":
        return cls(total_cost_usd=None, has_unknown_cost=False, calls=0, latency_ms=0, lines=[])
