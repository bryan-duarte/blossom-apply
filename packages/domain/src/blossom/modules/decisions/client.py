from typing import Protocol
from uuid import UUID

from blossom.core.actor import Actor
from blossom.modules.decisions.contract import DecisionCommand, DecisionResult, DecisionView


class DecisionViews(Protocol):
    async def list_for_case(self, case_id: UUID) -> list[DecisionView]: ...


# Inbound: the use cases the API may call. The container exposes the module as this type.
class DecisionCommands(Protocol):
    async def decide(
        self, actor: Actor, case_id: UUID, key: str, command: DecisionCommand
    ) -> DecisionResult: ...
