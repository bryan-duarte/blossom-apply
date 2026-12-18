"""Refund facts and rule sets for the rule tests. The defaults describe a case every rule passes."""

from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from blossom.modules.policies.contract import RuleSet, RuleValues
from blossom.modules.refund_rules.contract import RefundFacts, TransactionView
from blossom.modules.screening.contract import RiskLevel

FEE_DAY = date(2026, 12, 14)
RULES_CREATED_AT = datetime(2026, 12, 1, tzinfo=UTC)


def fee(amount: str = "-35.00", day: date = FEE_DAY) -> TransactionView:
    return TransactionView(
        id=1,
        sub_account_id=10,
        date=day,
        description="Fee Withdrawal ; Courtesy Pay fee",
        amount=Decimal(amount),
        balance_after=Decimal("-75.00"),
        posting_ref=f"{day:%Y%m%d}-0005",
        kind="fee",
    )


def past_refund(day: date) -> TransactionView:
    return TransactionView(
        id=2,
        sub_account_id=10,
        date=day,
        description="Courtesy Pay fee refund",
        amount=Decimal("35.00"),
        balance_after=Decimal("100.00"),
        posting_ref=f"{day:%Y%m%d}-0500",
        kind="refund",
    )


def refund_facts(**changes: Any) -> RefundFacts:
    facts = RefundFacts(
        member_id=330,
        message_date=FEE_DAY,
        fee_day=FEE_DAY,
        fees=[fee()],
        fee_days_in_window=1,
        day_timeline=[],
        payments_before_fee_total=Decimal("60.00"),
        balance_before_payments=Decimal("20.00"),
        same_day_deposits_total=Decimal("1400.00"),
        refund_history=[],
        unpaid_debts=Decimal("0"),
        fraud_flag=False,
        risk_level=RiskLevel.LOW,
        agent_confidence=0.92,
    )
    return facts.model_copy(update=changes)


def rule_set(**changes: Any) -> RuleSet:
    return RuleSet(
        version=1,
        values=RuleValues(**changes),
        created_by="S02",
        created_at=RULES_CREATED_AT,
    )
