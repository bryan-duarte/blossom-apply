from typing import Protocol

from blossom.contracts.policies import RuleSet


class PoliciesClient(Protocol):
    async def active_rule_set(self) -> RuleSet: ...
