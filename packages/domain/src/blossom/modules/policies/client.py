from typing import Protocol

from blossom.modules.policies.contract import PolicyChunkView, PolicyHit, RuleSet


class PoliciesClient(Protocol):
    async def active_rule_set(self) -> RuleSet: ...

    async def search(self, query: str, top: int = ...) -> list[PolicyHit]: ...

    async def chunks(self, chunk_ids: list[int]) -> dict[int, PolicyChunkView]: ...
