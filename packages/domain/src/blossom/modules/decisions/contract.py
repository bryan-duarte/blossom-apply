from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from blossom.core.actor import ActorRole
from blossom.modules.cases.contract import CaseStatus
from blossom.modules.refund_requests.contract import RequestStatus

REPLY_MAX_CHARS = 1200
NOTE_MAX_CHARS = 500


class DecisionAction(StrEnum):
    APPROVE = "approve"
    REJECT = "reject"


class RejectReason(StrEnum):
    WRONG_FEE_IDENTIFIED = "wrong_fee_identified"
    POLICY_MISAPPLIED = "policy_misapplied"
    EVIDENCE_INSUFFICIENT = "evidence_insufficient"
    MEMBER_NOT_ELIGIBLE = "member_not_eligible"
    SUSPECTED_FRAUD = "suspected_fraud"
    OTHER = "other"


class DecisionCommand(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True)

    action: DecisionAction
    request_id: UUID
    expected_version: int = Field(ge=1)
    final_reply: str = Field(min_length=1, max_length=REPLY_MAX_CHARS)
    reason_code: RejectReason | None = None
    note: str | None = Field(None, max_length=NOTE_MAX_CHARS)
    eval_note: str | None = Field(
        None,
        max_length=NOTE_MAX_CHARS,
        description="What the agent should have done. It turns the decision into an eval case.",
    )
    acknowledged_rule_change: bool = False

    @model_validator(mode="after")
    def _reject_needs_reason(self) -> "DecisionCommand":
        if self.action is DecisionAction.REJECT and self.reason_code is None:
            raise ValueError("reason_code is required to reject")
        if self.reason_code is RejectReason.OTHER and not self.note:
            raise ValueError("note is required when the reason is other")
        return self

    def fingerprint(self, case_id: UUID) -> dict[str, Any]:
        return {"case_id": str(case_id), **self.model_dump(mode="json")}


class DecisionStep(BaseModel):
    model_config = ConfigDict(frozen=True)

    request_status: RequestStatus
    case_status: CaseStatus
    creates_refund: bool = False
    sends_reply: bool = False
    is_final: bool = True


class DecisionView(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID
    actor_role: ActorRole
    action: DecisionAction
    reason_code: RejectReason | None
    note: str | None
    reply_edited: bool
    created_at: datetime


class DecisionResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    decision_id: UUID
    request_status: RequestStatus
    case_status: CaseStatus
    message: str
