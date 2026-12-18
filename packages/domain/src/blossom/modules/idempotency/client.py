from typing import Any, Protocol

from sqlalchemy.ext.asyncio import AsyncSession

from blossom.modules.idempotency.contract import ClaimResult, StoredResponse


class IdempotencyClient(Protocol):
    def hash_body(self, body: dict[str, Any]) -> str: ...

    async def claim(
        self, session: AsyncSession, principal: str, key: str, body_hash: str
    ) -> ClaimResult: ...

    async def complete(
        self, session: AsyncSession, principal: str, key: str, response: StoredResponse
    ) -> None: ...
