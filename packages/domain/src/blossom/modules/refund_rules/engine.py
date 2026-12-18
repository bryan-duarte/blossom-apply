from blossom.core.logging import get_logger
from blossom.modules.policies.contract import RuleSet
from blossom.modules.refund_rules.contract import (
    RefundFacts,
    RuleEffect,
    RuleEvaluation,
    RuleResult,
)
from blossom.modules.refund_rules.rules import RULES, Rule

logger = get_logger(__name__)


def _run_safely(rule_id: str, rule: Rule, facts: RefundFacts, rule_set: RuleSet) -> RuleResult:
    try:
        return rule(facts, rule_set.values)
    except Exception:
        logger.exception("rule_failed", extra={"rule_id": rule_id})
        return RuleResult(rule_id=rule_id, effect=RuleEffect.REVIEW, reason_code="rule_error")


def _verdict(rule_results: list[RuleResult]) -> RuleEffect:
    effects = {rule_result.effect for rule_result in rule_results}
    if RuleEffect.BLOCK in effects:
        return RuleEffect.BLOCK
    if RuleEffect.REVIEW in effects:
        return RuleEffect.REVIEW
    return RuleEffect.PASS


def evaluate(facts: RefundFacts, rule_set: RuleSet) -> RuleEvaluation:
    rule_results = [_run_safely(rule_id, rule, facts, rule_set) for rule_id, rule in RULES]
    return RuleEvaluation(
        verdict=_verdict(rule_results),
        results=rule_results,
        rules_version=rule_set.version,
        requires_supervisor=any(rule_result.requires_supervisor for rule_result in rule_results),
    )
