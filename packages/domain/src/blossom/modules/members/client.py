from typing import Protocol
from uuid import UUID

from blossom.modules.members.contract import MemberProfile, RefundCommand, RefundReceipt


class MembersClient(Protocol):
    async def profile(self, member_id: int) -> MemberProfile: ...

    async def execute_refund(self, command: RefundCommand) -> RefundReceipt: ...

    async def find_refund(self, idem_key: UUID) -> RefundReceipt | None: ...
