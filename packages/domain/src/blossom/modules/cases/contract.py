from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from blossom.modules.guardrails.contract import PiiFinding
from blossom.modules.screening.contract import RiskLevel, RiskReason, Topic


class CaseStatus(StrEnum):
    SCREENING = "screening"
    BLOCKED = "blocked"
    NEEDS_TRIAGE = "needs_triage"
    OUT_OF_SCOPE = "out_of_scope"
    READY = "ready"
    INVESTIGATING = "investigating"
    AWAITING_DECISION = "awaiting_decision"
    AWAITING_SUPERVISOR = "awaiting_supervisor"
    REFUND_PENDING = "refund_pending"
    MANUAL_REVIEW = "manual_review"
    RESOLVED = "resolved"


FOLLOW_UP_STATUSES = frozenset(
    {
        CaseStatus.AWAITING_DECISION,
        CaseStatus.MANUAL_REVIEW,
        CaseStatus.NEEDS_TRIAGE,
        CaseStatus.BLOCKED,
    }
)
CLOSED_FOR_NEW_REQUESTS = frozenset(
    {CaseStatus.AWAITING_SUPERVISOR, CaseStatus.REFUND_PENDING, CaseStatus.RESOLVED}
)


class NewCase(BaseModel):
    model_config = ConfigDict(frozen=True)

    conversation_id: int
    member_id: int
    subject: str
    account_last4: str | None
    status: CaseStatus
    topic: Topic | None = None
    topic_probability: float = 0.0
    injection_detected: bool = False
    risk_level: RiskLevel = RiskLevel.REVIEW
    risk_reasons: list[RiskReason] = []
    masked_body: str | None = None
    language: str | None = None
    pii_findings: list[PiiFinding] = []
    attention_reason_code: str | None = None
    jev_model: str | None = None


class CaseRecord(NewCase):
    id: UUID
    intake_completed_at: datetime | None = None
    version: int
    created_at: datetime
    updated_at: datetime


class ReasonView(BaseModel):
    model_config = ConfigDict(frozen=True)

    code: str
    message: str


class ScreeningView(BaseModel):
    model_config = ConfigDict(frozen=True)

    topic: Topic | None
    topic_probability: float
    risk_level: RiskLevel
    injection_detected: bool
    reasons: list[ReasonView]
    personal_data_masked: list[str]


class CaseSummary(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID
    member_label: str
    subject: str
    status: CaseStatus
    risk_level: RiskLevel
    amount_in_question: Decimal | None = None
    waiting_since: datetime


class QueueCursor(BaseModel):
    """Where the last page ended, in queue order: priority, then age, then id."""

    model_config = ConfigDict(frozen=True)

    rank: int
    created_at: datetime
    id: UUID


class CasePage(BaseModel):
    model_config = ConfigDict(frozen=True)

    items: list[CaseSummary]
    next_cursor: str | None = Field(
        description="Pass it as ?cursor= for the next page. Null on the last page."
    )
    counts: dict[CaseStatus, int] = Field(
        description="How many cases each status has, resolved cases left out."
    )
