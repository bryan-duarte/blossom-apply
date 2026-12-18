from typing import Protocol

from blossom.contracts.policies import PolicyHit, RuleSet


class PoliciesClient(Protocol):
    async def active_rule_set(self) -> RuleSet: ...

    async def search(self, query: str, top: int = ...) -> list[PolicyHit]: ...
