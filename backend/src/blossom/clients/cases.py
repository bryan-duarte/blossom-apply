from typing import Protocol
from uuid import UUID

from blossom.contracts.cases import CaseRecord, NewCase


class CasesClient(Protocol):
    async def open(self, new_case: NewCase) -> tuple[CaseRecord, bool]: ...

    async def conversations_with_case(self, conversation_ids: list[int]) -> set[int]: ...

    async def find(self, case_id: UUID) -> CaseRecord | None: ...
