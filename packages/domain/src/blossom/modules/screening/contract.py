from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from blossom.core.decision_questions import DecisionAnswers


class Topic(StrEnum):
    FEE_REFUND = "fee_refund"
    CARD_ISSUE = "card_issue"
    ADDRESS_CHANGE = "address_change"
    STATEMENT_QUESTION = "statement_question"
    OTHER = "other"


class RiskLevel(StrEnum):
    LOW = "low"
    REVIEW = "review"
    HIGH = "high"


RISK_ORDER = (RiskLevel.LOW, RiskLevel.REVIEW, RiskLevel.HIGH)


class RiskReason(BaseModel):
    model_config = ConfigDict(frozen=True)

    rule_id: str
    level: RiskLevel
    reason_code: str


class ScreeningInput(BaseModel):
    model_config = ConfigDict(frozen=True)

    injection_detected: bool
    answers: DecisionAnswers


class ScreeningResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    topic: Topic | None
    topic_probability: float
    risk_level: RiskLevel
    reasons: list[RiskReason]
    language: str | None = None
    jev_model: str | None = None
    cost_usd: Decimal | None = None
    latency_ms: int = 0
