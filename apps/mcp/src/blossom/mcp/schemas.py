"""What the tools return to the agent: short, typed objects, never bare lists."""

from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from blossom.modules.cases.contract import CaseStatus, CaseSummary
from blossom.modules.cases.detail import CaseDetail
from blossom.modules.eval_feedback.contract import CandidateView
from blossom.modules.policies.contract import PolicyHit
from blossom.modules.refund_requests.contract import Recommendation, RequestStatus
from blossom.modules.refund_rules.contract import RuleEffect
from blossom.modules.screening.contract import RiskLevel

QueueView = Literal["open", "decide", "supervisor", "person", "working", "done"]
CaseDetailLevel = Literal["summary", "full"]


class CaseCard(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID
    subject: str
    member: str
    status: CaseStatus
    risk_level: RiskLevel
    amount: Decimal | None
    waiting_since: datetime

    @classmethod
    def of(cls, summary: CaseSummary) -> "CaseCard":
        return cls(
            id=summary.id,
            subject=summary.subject,
            member=summary.member_label,
            status=summary.status,
            risk_level=summary.risk_level,
            amount=summary.amount_in_question,
            waiting_since=summary.waiting_since,
        )


class CasePage(BaseModel):
    model_config = ConfigDict(frozen=True)

    items: list[CaseCard]
    next_cursor: str | None = Field(description="Pass it as cursor for the next page.")


class RequestBrief(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID
    status: RequestStatus
    recommendation: Recommendation
    amount: Decimal
    rule_verdict: RuleEffect
    requires_supervisor: bool
    rules_changed_since: bool
    summary: str
    draft_reply: str
    version: int


class CaseReview(BaseModel):
    """`detail` holds the timeline, rule results, citations, decisions and cost on detail=full."""

    model_config = ConfigDict(frozen=True)

    case: CaseCard
    attention_reason: str | None
    request: RequestBrief | None
    detail: CaseDetail | None = None


class PolicySearchResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    items: list[PolicyHit]


class DecisionOutcome(BaseModel):
    model_config = ConfigDict(frozen=True)

    status: Literal["done", "sent_to_supervisor", "cancelled"]
    request_status: RequestStatus | None = None
    case_status: CaseStatus | None = None
    message: str


class DecisionPreview(BaseModel):
    """What the person confirmed. It travels sealed in the request state, so a change of the
    case, or other arguments on the answer round, shows before anything is saved."""

    model_config = ConfigDict(frozen=True)

    request_id: UUID
    version: int
    command_digest: str = Field(description="SHA-256 of the confirmed command and actor.")


class ConfirmAnswer(BaseModel):
    confirm: bool = Field(description="True to do it now.")


class AgentRunResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    run_id: UUID
    finished: bool
    case_status: CaseStatus | None = None
    recommendation: Recommendation | None = None
    summary: str | None = None
    draft_reply: str | None = None
    answer: str | None = None
    message: str


class CandidateList(BaseModel):
    model_config = ConfigDict(frozen=True)

    items: list[CandidateView]
