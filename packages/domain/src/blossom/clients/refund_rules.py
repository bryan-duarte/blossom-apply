from typing import Protocol
from uuid import UUID

from blossom.contracts.policies import RuleSet
from blossom.contracts.refund_rules import RefundFacts, RuleEvaluation


class RefundRulesClient(Protocol):
    async def build_facts(
        self, case_id: UUID, agent_confidence: float, rule_set: RuleSet
    ) -> RefundFacts: ...

    def evaluate(self, facts: RefundFacts, rule_set: RuleSet) -> RuleEvaluation: ...
