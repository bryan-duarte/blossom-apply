from decimal import Decimal
from typing import Protocol
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from blossom.contracts.refund_requests import (
    LockedRequest,
    ProposalOutcome,
    RefundProposal,
    RefundRequestView,
    RequestStatus,
)


class RefundRequestsClient(Protocol):
    async def create(self, proposal: RefundProposal) -> ProposalOutcome: ...

    async def supersede_open(self, case_id: UUID) -> None: ...


class RefundRequestReader(Protocol):
    async def view(self, case_id: UUID) -> RefundRequestView | None: ...

    async def open_amounts(self, case_ids: list[UUID]) -> dict[UUID, Decimal]: ...


class RefundRequestDecisions(Protocol):
    async def lock_latest(self, session: AsyncSession, case_id: UUID) -> LockedRequest | None: ...

    async def set_status(
        self,
        session: AsyncSession,
        request_id: UUID,
        expected_version: int,
        status: RequestStatus,
        final_reply: str,
    ) -> bool: ...
