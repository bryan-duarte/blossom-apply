from uuid import UUID

from blossom.contracts.cases import CaseRecord, NewCase
from blossom.modules.cases.repository import CasesRepository


class CasesService:
    def __init__(self, repository: CasesRepository) -> None:
        self._repository = repository

    async def open(self, new_case: NewCase) -> tuple[CaseRecord, bool]:
        return await self._repository.insert_once(new_case)

    async def conversations_with_case(self, conversation_ids: list[int]) -> set[int]:
        if not conversation_ids:
            return set()
        return await self._repository.conversation_ids(conversation_ids)

    async def find(self, case_id: UUID) -> CaseRecord | None:
        return await self._repository.find(case_id)
