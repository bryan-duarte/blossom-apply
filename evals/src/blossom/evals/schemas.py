from pydantic import BaseModel, ConfigDict

from blossom.modules.ai_usage.contract import AiUsageSummary
from blossom.modules.cases.detail import CaseDetail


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
