from collections.abc import Callable

from blossom.modules.policies.contract import RuleValues
from blossom.modules.refund_rules.contract import RefundFacts, RuleEffect, RuleResult
from blossom.modules.screening.contract import RiskLevel

Rule = Callable[[RefundFacts, RuleValues], RuleResult]


def _passed(rule_id: str, requires_supervisor: bool = False) -> RuleResult:
    return RuleResult(
        rule_id=rule_id, effect=RuleEffect.PASS, requires_supervisor=requires_supervisor
    )


def _review(rule_id: str, reason_code: str) -> RuleResult:
    return RuleResult(rule_id=rule_id, effect=RuleEffect.REVIEW, reason_code=reason_code)


def _block(rule_id: str, reason_code: str) -> RuleResult:
    return RuleResult(rule_id=rule_id, effect=RuleEffect.BLOCK, reason_code=reason_code)


def r01_fee_found(facts: RefundFacts, rules: RuleValues) -> RuleResult:
    if not facts.fees:
        return _block("R01", "fee_not_found")
    if facts.fee_days_in_window > 1:
        return _review("R01", "fee_ambiguous")
    return _passed("R01")


def r02_same_day_deposit(facts: RefundFacts, rules: RuleValues) -> RuleResult:
    money_that_day = facts.balance_before_payments + facts.same_day_deposits_total
    deposit_covered_payments = money_that_day >= facts.payments_before_fee_total
    if not deposit_covered_payments:
        return _block("R02", "deposit_did_not_cover")
    return _passed("R02")


def r03_refund_limit(facts: RefundFacts, rules: RuleValues) -> RuleResult:
    if facts.refunds_last_12_months >= rules.max_refunds_per_12_months:
        return _block("R03", "refund_limit_reached")
    return _passed("R03")


def r04_no_unpaid_debts(facts: RefundFacts, rules: RuleValues) -> RuleResult:
    if facts.unpaid_debts > 0:
        return _block("R04", "unpaid_debts")
    return _passed("R04")


def r05_no_fraud_flag(facts: RefundFacts, rules: RuleValues) -> RuleResult:
    if facts.fraud_flag:
        return _review("R05", "fraud_flag")
    return _passed("R05")


def r06_approval_limit(facts: RefundFacts, rules: RuleValues) -> RuleResult:
    if facts.refund_amount > rules.supervisor_approval_limit:
        return _review("R06", "over_supervisor_limit")
    over_luis_limit = facts.refund_amount > rules.luis_approval_limit
    return _passed("R06", requires_supervisor=over_luis_limit)


def r07_low_screening_risk(facts: RefundFacts, rules: RuleValues) -> RuleResult:
    if facts.risk_level is not RiskLevel.LOW:
        return _review("R07", "screening_risk")
    return _passed("R07")


def r08_agent_confidence(facts: RefundFacts, rules: RuleValues) -> RuleResult:
    if facts.agent_confidence < rules.min_agent_confidence:
        return _review("R08", "low_agent_confidence")
    return _passed("R08")


RULES: tuple[tuple[str, Rule], ...] = (
    ("R01", r01_fee_found),
    ("R02", r02_same_day_deposit),
    ("R03", r03_refund_limit),
    ("R04", r04_no_unpaid_debts),
    ("R05", r05_no_fraud_flag),
    ("R06", r06_approval_limit),
    ("R07", r07_low_screening_risk),
    ("R08", r08_agent_confidence),
)
