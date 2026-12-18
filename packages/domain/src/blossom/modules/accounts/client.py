from typing import Protocol

from blossom.modules.accounts.contract import MemberAccount


# Inbound: the use cases the API may call. The container exposes the module as this type.
class AccountQueries(Protocol):
    async def checking(self, member_id: int) -> MemberAccount: ...
