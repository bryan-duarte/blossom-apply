from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict

from blossom.modules.screening.contract import RiskLevel

TransactionKind = Literal["fee", "payment", "deposit", "refund"]


class TransactionView(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: int
    sub_account_id: int
    date: date
    description: str
    amount: Decimal
    balance_after: Decimal
    posting_ref: str
    kind: TransactionKind


class RefundFacts(BaseModel):
    model_config = ConfigDict(frozen=True)

    member_id: int
    message_date: date
    fee_day: date | None
    fees: list[TransactionView]
    fee_days_in_window: int
    day_timeline: list[TransactionView]
    payments_before_fee_total: Decimal
    balance_before_payments: Decimal
    same_day_deposits_total: Decimal
    refund_history: list[TransactionView]
    unpaid_debts: Decimal
    fraud_flag: bool
    risk_level: RiskLevel
    agent_confidence: float

    @property
    def refunds_last_12_months(self) -> int:
        return len(self.refund_history)

    @property
    def refund_amount(self) -> Decimal:
        return sum((-fee.amount for fee in self.fees), Decimal("0"))

    @property
    def sub_account_id(self) -> int | None:
        return self.fees[0].sub_account_id if self.fees else None


class RuleEffect(StrEnum):
    PASS = "pass"
    REVIEW = "review"
    BLOCK = "block"


class RuleResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    rule_id: str
    effect: RuleEffect
    reason_code: str | None = None
    requires_supervisor: bool = False


class RuleEvaluation(BaseModel):
    model_config = ConfigDict(frozen=True)

    verdict: RuleEffect
    results: list[RuleResult]
    rules_version: int
    requires_supervisor: bool
