from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from blossom.modules.members.contract import MAX_REFUND_AMOUNT

FeeDescription = Annotated[str, Field(min_length=1, max_length=80)]


class RuleValues(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    max_refunds_per_12_months: int = Field(2, ge=0, le=12)
    luis_approval_limit: Decimal = Field(Decimal("50.00"), ge=0, le=1000, decimal_places=2)
    # Core banking refuses a refund over MAX_REFUND_AMOUNT, so no approval may go above it.
    supervisor_approval_limit: Decimal = Field(
        MAX_REFUND_AMOUNT, ge=0, le=MAX_REFUND_AMOUNT, decimal_places=2
    )
    min_agent_confidence: float = Field(0.75, ge=0.5, le=1.0)
    refundable_fee_descriptions: list[FeeDescription] = Field(
        ["Courtesy Pay fee"], min_length=1, max_length=10
    )
    same_day_deposit_window_days: int = Field(0, ge=0, le=2)

    @model_validator(mode="after")
    def _limits_in_order(self) -> "RuleValues":
        if self.supervisor_approval_limit < self.luis_approval_limit:
            raise ValueError("supervisor_approval_limit must be at least luis_approval_limit")
        return self


class RuleSet(BaseModel):
    model_config = ConfigDict(frozen=True)

    version: int
    values: RuleValues
    created_by: str
    created_at: datetime


class RuleSetsView(BaseModel):
    model_config = ConfigDict(frozen=True)

    active: RuleSet
    history: list[RuleSet]


class SaveRuleSet(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    values: RuleValues
    based_on_version: int = Field(ge=1)


class DocumentStatus(StrEnum):
    PROCESSING = "processing"
    # Text is saved, but the agent cannot search it until a different supervisor approves it.
    PENDING_REVIEW = "pending_review"
    READY = "ready"
    # Searchable, but some chunks have no vector yet. The backfill completes them.
    READY_PARTIAL = "ready_partial"
    FAILED = "failed"


class DocumentType(StrEnum):
    MARKDOWN = "md"
    TEXT = "txt"
    PDF = "pdf"


class PolicyDocumentView(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID
    title: str
    file_type: DocumentType
    status: DocumentStatus
    error: str | None
    chunk_count: int
    created_by: str
    created_at: datetime
    approved_by: str | None = None
    approved_at: datetime | None = None


class DocumentSection(BaseModel):
    model_config = ConfigDict(frozen=True)

    heading: str
    content: str


class EmbeddedSection(DocumentSection):
    embedding: list[float] | None


class PolicyHit(BaseModel):
    model_config = ConfigDict(frozen=True)

    chunk_id: int
    document_id: UUID
    document_title: str
    heading: str
    content: str
    score: float


class PolicyChunkView(BaseModel):
    model_config = ConfigDict(frozen=True)

    chunk_id: int
    document_title: str
    heading: str
    content: str
