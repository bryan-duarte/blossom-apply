from blossom.core.actor import Actor
from blossom.core.db.engines import UnitOfWork
from blossom.modules.audit.client import AuditClient
from blossom.modules.audit.contract import AuditEntry
from blossom.modules.staff.contract import StaffMember, StaffRole
from blossom.modules.staff.errors import OwnRoleLocked, StaffNotFound
from blossom.modules.staff.repository import StaffRepository


class StaffService:
    def __init__(
        self, unit_of_work: UnitOfWork, repository: StaffRepository, audit: AuditClient
    ) -> None:
        self._unit_of_work = unit_of_work
        self._repository = repository
        self._audit = audit

    async def all(self) -> list[StaffMember]:
        return await self._repository.all()

    async def find(self, staff_id: str) -> StaffMember | None:
        return await self._repository.find(staff_id)

    async def change_role(self, actor: Actor, staff_id: str, role: StaffRole) -> StaffMember:
        if staff_id == actor.id:
            raise OwnRoleLocked()
        current = await self._repository.find(staff_id)
        if current is None:
            raise StaffNotFound()
        async with self._unit_of_work.transaction() as session:
            changed = await self._repository.set_role(session, staff_id, role)
            await self._audit.record(
                session,
                AuditEntry(
                    actor=actor,
                    action="staff.role_changed",
                    entity_type="staff",
                    entity_id=staff_id,
                    data={"from": current.role, "to": role},
                ),
            )
        return changed
