from decimal import Decimal
from typing import Protocol
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from blossom.modules.policies.contract import RuleSet
from blossom.modules.refund_requests.contract import (
    LockedRequest,
    ProposalOutcome,
    RefundProposal,
    RefundRequestView,
    RequestStatus,
)
from blossom.modules.refund_rules.contract import RefundFacts


class RefundRequestsClient(Protocol):
    async def create(
        self, proposal: RefundProposal, prepared: tuple[RefundFacts, RuleSet] | None = None
    ) -> ProposalOutcome: ...


class RefundRequestReader(Protocol):
    async def view(self, case_id: UUID) -> RefundRequestView | None: ...

    async def view_by_id(self, request_id: UUID) -> RefundRequestView | None: ...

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
