from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from blossom.modules.audit.contract import AuditEntry
from blossom.modules.audit.models import AuditEvent


class AuditService:
    async def record(self, session: AsyncSession, entry: AuditEntry) -> None:
        await session.execute(
            insert(AuditEvent).values(
                actor_role=entry.actor.role,
                actor_id=entry.actor.id,
                action=entry.action,
                entity_type=entry.entity_type,
                entity_id=entry.entity_id,
                reason_code=entry.reason_code,
                data=entry.data,
            )
        )
