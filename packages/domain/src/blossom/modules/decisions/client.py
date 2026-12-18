from typing import Protocol
from uuid import UUID

from blossom.modules.decisions.contract import DecisionView


class DecisionViews(Protocol):
    async def list_for_case(self, case_id: UUID) -> list[DecisionView]: ...
