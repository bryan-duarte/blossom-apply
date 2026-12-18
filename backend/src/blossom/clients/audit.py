from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncSession

from blossom.contracts.audit import AuditEntry


class AuditClient(Protocol):
    async def record(self, session: AsyncSession, entry: AuditEntry) -> None: ...
