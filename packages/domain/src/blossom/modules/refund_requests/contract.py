from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from blossom.modules.refund_rules.contract import RuleEffect, TransactionView

MAX_CITATIONS = 5


class Recommendation(StrEnum):
    REFUND = "refund"
    DECLINE = "decline"


class RequestStatus(StrEnum):
    PENDING_REVIEW = "pending_review"
    AWAITING_SUPERVISOR = "awaiting_supervisor"
    APPROVED = "approved"
    REJECTED = "rejected"
    SUPERSEDED = "superseded"


OPEN_STATUSES = frozenset({RequestStatus.PENDING_REVIEW, RequestStatus.AWAITING_SUPERVISOR})

CheckSource = Literal["rule", "evidence_check", "citation"]
CheckEffect = Literal["pass", "review", "block", "not_run"]


class Citation(BaseModel):
    model_config = ConfigDict(frozen=True)

    chunk_id: int
    quote: str = Field(min_length=1, max_length=400)


class RefundProposal(BaseModel):
    model_config = ConfigDict(frozen=True)

    case_id: UUID
    run_id: UUID
    recommendation: Recommendation
    fee_transaction_ids: list[int] = Field(min_length=1, max_length=5)
    summary: str = Field(min_length=1, max_length=800)
    agent_confidence: float = Field(ge=0, le=1)
    citations: list[Citation] = Field(min_length=1, max_length=MAX_CITATIONS)
    draft_reply: str = Field(min_length=1, max_length=1200)


class CitationView(BaseModel):
    model_config = ConfigDict(frozen=True)

    chunk_id: int
    document_title: str
    heading: str
    quote: str


class CheckView(BaseModel):
    model_config = ConfigDict(frozen=True)

    source: CheckSource
    check_id: str
    effect: CheckEffect
    reason_code: str | None = None
    requires_supervisor: bool = False
    message: str | None = None


class StandingView(BaseModel):
    model_config = ConfigDict(frozen=True)

    has_unpaid_debts: bool
    fraud_flag: bool
    refunds_last_12_months: int


class RefundRequestView(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID
    case_id: UUID
    status: RequestStatus
    recommendation: Recommendation
    amount: Decimal
    fees: list[TransactionView]
    timeline: list[TransactionView]
    refund_history: list[TransactionView]
    standing: StandingView
    rule_verdict: RuleEffect
    rule_results: list[CheckView]
    rules_version: int
    rules_changed_since: bool
    citations: list[CitationView]
    checks: list[CheckView]
    summary: str
    draft_reply: str
    final_reply: str | None
    requires_supervisor: bool
    agent_confidence: float
    version: int
    created_at: datetime


class LockedRequest(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID
    case_id: UUID
    status: RequestStatus
    recommendation: Recommendation
    amount: Decimal
    sub_account_id: int | None
    fee_transaction_ids: list[int]
    requires_supervisor: bool
    rules_version: int
    draft_reply: str
    final_reply: str | None = None
    version: int

    @property
    def current_reply(self) -> str:
        """The reply as the last approver left it, or the draft of the agent."""
        return self.final_reply or self.draft_reply


class ProposalOutcome(BaseModel):
    model_config = ConfigDict(frozen=True)

    request: RefundRequestView | None = None
    rejection_code: str | None = None
