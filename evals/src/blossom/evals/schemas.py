from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from blossom.modules.ai_usage.contract import AiUsageLine, AiUsageSummary
from blossom.modules.cases.detail import CaseDetail
from blossom.modules.eval_feedback.contract import GoldenCategory


class InsertedFixture(BaseModel):
    """Where the fixture of one case landed. `transaction_ids` maps a golden ref to its row id."""

    model_config = ConfigDict(frozen=True)

    conversation_id: int
    member_id: int
    transaction_ids: dict[str, int]


class Observation(BaseModel):
    """What one golden case produced. `error_code` is set when the case could not finish."""

    model_config = ConfigDict(frozen=True)

    case_id: str
    detail: CaseDetail | None
    follow_up_answer: str | None
    tools: list[str]
    usage: AiUsageSummary
    latency_ms: int
    transaction_ids: dict[str, int]
    error_code: str | None = None


class MetricOutcome(BaseModel):
    model_config = ConfigDict(frozen=True)

    passed: bool
    score: float | None = None
    reason: str | None = None


class CaseResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    case_id: str
    category: GoldenCategory
    language: str
    passed: bool
    metrics: dict[str, MetricOutcome]
    cost_usd: Decimal | None
    latency_ms: int


class RunReport(BaseModel):
    model_config = ConfigDict(frozen=True)

    created_at: datetime
    variant: str
    dataset_version: int
    judge_model: str
    prompt_versions: dict[str, int]
    agent_models: list[str]
    cases: list[CaseResult]
    pass_rate: float
    by_category: dict[str, float]
    cost_by_step: list[AiUsageLine]
    total_cost_usd: Decimal
    latency_ms_p50: int
