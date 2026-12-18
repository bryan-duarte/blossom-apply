from typing import Protocol
from uuid import UUID

from blossom.contracts.refund_requests import RefundProposal, RefundRequestView


class RefundRequestsClient(Protocol):
    async def create(self, proposal: RefundProposal) -> RefundRequestView: ...

    async def view(self, case_id: UUID) -> RefundRequestView | None: ...

    async def supersede_open(self, case_id: UUID) -> None: ...
