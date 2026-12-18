from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from blossom.contracts.guardrails import PiiFinding
from blossom.contracts.screening import RiskLevel, RiskReason, Topic


class CaseStatus(StrEnum):
    SCREENING = "screening"
    BLOCKED = "blocked"
    NEEDS_TRIAGE = "needs_triage"
    OUT_OF_SCOPE = "out_of_scope"
    READY = "ready"
    INVESTIGATING = "investigating"
    AWAITING_DECISION = "awaiting_decision"
    AWAITING_SUPERVISOR = "awaiting_supervisor"
    MANUAL_REVIEW = "manual_review"
    RESOLVED = "resolved"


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
    version: int
    created_at: datetime
    updated_at: datetime
