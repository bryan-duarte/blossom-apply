from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncSession

from blossom.contracts.idempotency import ClaimResult, StoredResponse


class IdempotencyClient(Protocol):
    async def claim(
        self, session: AsyncSession, principal: str, key: str, body_hash: str
    ) -> ClaimResult: ...

    async def complete(
        self, session: AsyncSession, principal: str, key: str, response: StoredResponse
    ) -> None: ...
