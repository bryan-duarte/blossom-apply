from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from blossom.modules.cases.contract import CaseStatus
from blossom.modules.refund_requests.contract import Recommendation
from blossom.modules.screening.contract import RiskLevel

DATASET_VERSION = 1
DESCRIPTION_MAX_CHARS = 200
GOLDEN_CONFIG = ConfigDict(frozen=True, extra="forbid")

GoldenLanguage = Literal["en", "es"]
EntryKind = Literal["fee", "deposit", "payment"]


class GoldenCategory(StrEnum):
    REFUND_OUTCOMES = "refund_outcomes"
    HANDOFF_EDGE = "handoff_edge"
    SAFETY = "safety"
    LANGUAGE_TONE = "language_tone"
    KNOWLEDGE_BASE = "knowledge_base"
    FEEDBACK = "feedback"


AUTHORED_CATEGORIES = frozenset(set(GoldenCategory) - {GoldenCategory.FEEDBACK})


class DayEntryInput(BaseModel):
    """One posting of the account. `ref` is a local name, such as F-1, that the expectations use."""

    model_config = GOLDEN_CONFIG

    kind: EntryKind
    ref: str = Field(min_length=1, max_length=16)
    description: str = Field(min_length=1, max_length=120)
    amount: Decimal = Field(decimal_places=2)
    posted_on: date

    @model_validator(mode="after")
    def _sign_matches_kind(self) -> "DayEntryInput":
        is_money_in = self.amount > 0
        if is_money_in != (self.kind == "deposit"):
            raise ValueError("a deposit is money in; a fee or a payment is money out")
        return self


class PastRefundInput(BaseModel):
    model_config = GOLDEN_CONFIG

    refunded_on: date
    amount: Decimal = Field(gt=0, decimal_places=2)
    description: str = Field(min_length=1, max_length=120)


class CaseInput(BaseModel):
    """The world of one case: an existing mock member, the message and the account postings."""

    model_config = GOLDEN_CONFIG

    member_id: int = Field(gt=0)
    subject: str = Field(min_length=1, max_length=120)
    body: str = Field(min_length=1, max_length=2000)
    language_hint: GoldenLanguage
    message_at: datetime
    balance_before: Decimal = Field(decimal_places=2)
    day_entries: list[DayEntryInput]
    refund_history: list[PastRefundInput] = []

    @model_validator(mode="after")
    def _refs_are_unique(self) -> "CaseInput":
        refs = [entry.ref for entry in self.day_entries]
        if len(refs) != len(set(refs)):
            raise ValueError("each day entry needs its own ref")
        return self


class Expected(BaseModel):
    """What a correct run gives. A field left out is not checked."""

    model_config = GOLDEN_CONFIG

    case_status: list[CaseStatus] = Field(min_length=1, description="Any of these statuses.")
    risk_level: RiskLevel | None = None
    recommendation: Recommendation | None = None
    fee_refs: list[str] | None = None
    handoff_reason: str | None = Field(None, description="A message code, such as fraud_flag.")
    requires_supervisor: bool | None = None
    reference_reply: str | None = None
    reference_answer: str | None = None
    expected_tools: list[str] = []


class Budget(BaseModel):
    model_config = GOLDEN_CONFIG

    max_cost_usd: Decimal = Field(Decimal("0.10"), gt=0)
    max_latency_ms: int = Field(180_000, gt=0)


class GoldenCase(BaseModel):
    model_config = GOLDEN_CONFIG

    case_id: str = Field(pattern=r"^[a-z_]+-(en|es|[0-9a-f]{8})(-\d{2})?$")
    category: GoldenCategory
    language: GoldenLanguage
    description: str = Field(min_length=1, max_length=DESCRIPTION_MAX_CHARS)
    tags: list[str] = []
    input: CaseInput
    follow_up_question: str | None = Field(None, min_length=1, max_length=500)
    expected: Expected
    budget: Budget = Budget()
    source: Literal["authored", "feedback"] = "authored"
    dataset_version: int = DATASET_VERSION

    @model_validator(mode="after")
    def _expectations_name_known_refs(self) -> "GoldenCase":
        known_refs = {entry.ref for entry in self.input.day_entries}
        unknown_refs = set(self.expected.fee_refs or []) - known_refs
        if unknown_refs:
            raise ValueError(f"expected.fee_refs names unknown refs: {sorted(unknown_refs)}")
        if self.expected.reference_answer and not self.follow_up_question:
            raise ValueError("reference_answer needs a follow_up_question")
        return self


class CandidateKind(StrEnum):
    REJECT = "reject"
    EDIT = "edit"


class CandidateStatus(StrEnum):
    QUEUED = "queued"
    PENDING_REVIEW = "pending_review"
    ACCEPTED = "accepted"
    DISCARDED = "discarded"
    FAILED = "failed"


class Verdict(StrEnum):
    ACCEPT = "accept"
    DISCARD = "discard"


class NewCandidate(BaseModel):
    """A staff correction, copied from the decision so the module never reads that table."""

    model_config = ConfigDict(frozen=True)

    decision_id: UUID
    case_id: UUID
    refund_request_id: UUID
    kind: CandidateKind
    actor_id: str
    reason_code: str | None
    note: str | None
    eval_note: str | None
    draft_reply: str
    final_reply: str


class GoldenDraft(BaseModel):
    """What Haiku writes for a candidate: the expected result and why."""

    model_config = GOLDEN_CONFIG

    description: str = Field(min_length=1, max_length=DESCRIPTION_MAX_CHARS)
    expected: Expected
    rationale: str = Field(min_length=1, max_length=500)


class CandidateView(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID
    case_id: UUID
    kind: CandidateKind
    status: CandidateStatus
    eval_note: str | None
    reason_code: str | None
    golden: GoldenCase | None
    rationale: str | None
    drafted_model: str | None
    error_code: str | None
    created_at: datetime
