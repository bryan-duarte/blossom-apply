from datetime import date
from decimal import Decimal
from typing import Any

import pytest

from blossom.modules.refund_rules.contract import RuleEffect, RuleResult
from blossom.modules.refund_rules.engine import evaluate
from blossom.modules.screening.contract import RiskLevel
from blossom_testkit.facts import fee, past_refund, refund_facts, rule_set


def result_of(rule_id: str, results: list[RuleResult]) -> RuleResult:
    return next(result for result in results if result.rule_id == rule_id)


def test_a_clean_case_passes_every_rule_without_a_supervisor() -> None:
    evaluation = evaluate(refund_facts(), rule_set())

    assert evaluation.verdict is RuleEffect.PASS
    assert [result.rule_id for result in evaluation.results] == [
        "R01",
        "R02",
        "R03",
        "R04",
        "R05",
        "R06",
        "R07",
        "R08",
    ]
    assert {result.effect for result in evaluation.results} == {RuleEffect.PASS}
    assert evaluation.requires_supervisor is False
    assert evaluation.rules_version == 1


@pytest.mark.parametrize(
    ("changes", "rule_id", "reason_code"),
    [
        pytest.param({"fees": [], "fee_day": None}, "R01", "fee_not_found", id="no fee"),
        pytest.param(
            {"balance_before_payments": Decimal("-1340.01")},
            "R02",
            "deposit_did_not_cover",
            id="deposit one cent short",
        ),
        pytest.param(
            {"refund_history": [past_refund(date(2026, 3, 1)), past_refund(date(2026, 8, 1))]},
            "R03",
            "refund_limit_reached",
            id="second refund in 12 months",
        ),
        pytest.param(
            {"unpaid_debts": Decimal("0.01")}, "R04", "unpaid_debts", id="one cent of debt"
        ),
    ],
)
def test_a_hard_rule_failure_blocks_the_refund(
    changes: dict[str, Any], rule_id: str, reason_code: str
) -> None:
    evaluation = evaluate(refund_facts(**changes), rule_set())

    assert evaluation.verdict is RuleEffect.BLOCK
    assert result_of(rule_id, evaluation.results) == RuleResult(
        rule_id=rule_id, effect=RuleEffect.BLOCK, reason_code=reason_code
    )


@pytest.mark.parametrize(
    ("changes", "rule_id", "reason_code"),
    [
        pytest.param({"fee_days_in_window": 2}, "R01", "fee_ambiguous", id="fees on two days"),
        pytest.param({"fraud_flag": True}, "R05", "fraud_flag", id="fraud flag"),
        pytest.param(
            {"fees": [fee("-300.00"), fee("-200.01")]},
            "R06",
            "over_supervisor_limit",
            id="one cent over the supervisor limit",
        ),
        pytest.param({"risk_level": RiskLevel.REVIEW}, "R07", "screening_risk", id="risky message"),
        pytest.param({"agent_confidence": 0.74}, "R08", "low_agent_confidence", id="agent unsure"),
    ],
)
def test_a_soft_rule_failure_sends_the_refund_to_review(
    changes: dict[str, Any], rule_id: str, reason_code: str
) -> None:
    evaluation = evaluate(refund_facts(**changes), rule_set())

    assert evaluation.verdict is RuleEffect.REVIEW
    assert result_of(rule_id, evaluation.results) == RuleResult(
        rule_id=rule_id, effect=RuleEffect.REVIEW, reason_code=reason_code
    )


@pytest.mark.parametrize(
    "changes",
    [
        pytest.param(
            {"balance_before_payments": Decimal("-1340.00")}, id="deposit covers to the cent"
        ),
        pytest.param({"refund_history": [past_refund(date(2026, 8, 1))]}, id="one past refund"),
        pytest.param({"fees": [fee("-250.00"), fee("-250.00")]}, id="exactly the supervisor limit"),
        pytest.param({"agent_confidence": 0.75}, id="exactly the minimum confidence"),
    ],
)
def test_a_value_exactly_at_a_limit_still_passes(changes: dict[str, Any]) -> None:
    evaluation = evaluate(refund_facts(**changes), rule_set())

    assert evaluation.verdict is RuleEffect.PASS


@pytest.mark.parametrize(
    ("fee_amount", "requires_supervisor"),
    [
        pytest.param("-50.00", False, id="exactly the analyst limit"),
        pytest.param("-50.01", True, id="one cent over the analyst limit"),
    ],
)
def test_a_refund_over_the_analyst_limit_needs_a_supervisor(
    fee_amount: str, requires_supervisor: bool
) -> None:
    evaluation = evaluate(refund_facts(fees=[fee(fee_amount)]), rule_set())

    assert evaluation.verdict is RuleEffect.PASS
    assert evaluation.requires_supervisor is requires_supervisor


def test_a_block_wins_over_a_review() -> None:
    facts = refund_facts(fraud_flag=True, unpaid_debts=Decimal("20.00"))

    evaluation = evaluate(facts, rule_set())

    assert evaluation.verdict is RuleEffect.BLOCK


def test_the_active_rule_set_moves_the_limits() -> None:
    facts = refund_facts(refund_history=[past_refund(date(2026, 8, 1))])

    evaluation = evaluate(facts, rule_set(max_refunds_per_12_months=1))

    assert result_of("R03", evaluation.results).effect is RuleEffect.BLOCK
