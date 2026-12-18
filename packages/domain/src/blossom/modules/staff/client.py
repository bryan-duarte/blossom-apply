from typing import Protocol

from blossom.core.actor import Actor
from blossom.modules.staff.contract import StaffMember, StaffRole


# Inbound: the use cases the API may call. The container exposes the module as this type.
class StaffAdmin(Protocol):
    async def all(self) -> list[StaffMember]: ...

    async def change_role(self, actor: Actor, staff_id: str, role: StaffRole) -> StaffMember: ...

    async def find(self, staff_id: str) -> StaffMember | None: ...
