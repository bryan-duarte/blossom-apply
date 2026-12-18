from typing import Protocol
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from blossom.modules.cases.contract import CasePage, CaseRecord, CaseStatus, NewCase
from blossom.modules.cases.detail import CaseDetail


class CasesClient(Protocol):
    async def open(self, new_case: NewCase) -> tuple[CaseRecord, bool]: ...

    async def conversations_with_finished_intake(self, conversation_ids: list[int]) -> set[int]: ...

    async def find_by_conversation(self, conversation_id: int) -> CaseRecord | None: ...

    async def mark_intake_completed(self, case_id: UUID) -> None: ...

    async def find(self, case_id: UUID) -> CaseRecord | None: ...

    async def hold(self, session: AsyncSession, case_id: UUID) -> CaseRecord | None: ...

    async def lock(self, session: AsyncSession, case_id: UUID) -> CaseRecord | None: ...

    async def move(
        self,
        session: AsyncSession,
        case_id: UUID,
        target: CaseStatus,
        attention_reason_code: str | None = None,
    ) -> CaseRecord: ...


# Inbound: the use cases the API may call. The container exposes the module as this type.
class CaseQueries(Protocol):
    async def queue(self, include_resolved: bool, cursor: str | None, limit: int) -> CasePage: ...

    async def detail(self, case_id: UUID, include_out_of_scope: bool = False) -> CaseDetail: ...

    async def find_by_conversation(self, conversation_id: int) -> CaseRecord | None: ...
