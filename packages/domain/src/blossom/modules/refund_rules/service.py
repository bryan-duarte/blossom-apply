from uuid import UUID

from blossom.modules.policies.contract import RuleSet
from blossom.modules.refund_rules.contract import RefundFacts, RuleEvaluation
from blossom.modules.refund_rules.engine import evaluate
from blossom.modules.refund_rules.facts import RefundFactsBuilder


class RefundRulesService:
    def __init__(self, facts: RefundFactsBuilder) -> None:
        self._facts = facts

    async def build_facts(
        self, case_id: UUID, agent_confidence: float, rule_set: RuleSet
    ) -> RefundFacts:
        return await self._facts.build(case_id, agent_confidence, rule_set.values)

    def evaluate(self, facts: RefundFacts, rule_set: RuleSet) -> RuleEvaluation:
        return evaluate(facts, rule_set)
