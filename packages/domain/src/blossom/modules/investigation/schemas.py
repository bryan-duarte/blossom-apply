from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict

from blossom.modules.ai_usage.contract import AiStep
from blossom.modules.refund_rules.contract import TransactionKind

HandoffReason = Literal[
    "fee_not_found",
    "fee_ambiguous",
    "fraud_flag",
    "rules_need_a_person",
    "tool_unavailable",
    "member_unclear",
    "other",
]


class CaseForAgent(BaseModel):
    model_config = ConfigDict(frozen=True)

    masked_message: str | None
    topic: str | None
    language: str | None
    risk_reasons: list[str]


class DayEntry(BaseModel):
    model_config = ConfigDict(frozen=True)

    transaction_id: int
    kind: TransactionKind
    description: str
    amount: Decimal
    balance_after: Decimal
    posting_order: str


class FeeDay(BaseModel):
    model_config = ConfigDict(frozen=True)

    fee_day: date | None
    fee_transaction_ids: list[int]
    days_with_fees_in_last_30_days: int
    posting_order: list[DayEntry]
    payments_before_fees: Decimal
    balance_before_payments: Decimal
    deposits_that_day: Decimal


class PastRefund(BaseModel):
    model_config = ConfigDict(frozen=True)

    posted_on: date
    amount: Decimal
    description: str


class MemberStanding(BaseModel):
    model_config = ConfigDict(frozen=True)

    in_good_standing: bool
    has_unpaid_debts: bool
    fraud_flag: bool
    member_since_year: int


class ModelCallPayload(BaseModel):
    model_config = ConfigDict(frozen=True)

    model: str
    step: AiStep
    input_tokens: int
    uncached_input_tokens: int
    output_tokens: int
    cache_read_tokens: int
    cache_write_tokens: int
    latency_ms: int
    cost_usd: Decimal | None
    fallback_used: bool


class ToolCallPayload(BaseModel):
    model_config = ConfigDict(frozen=True)

    tool: str
    status: str
    latency_ms: int
