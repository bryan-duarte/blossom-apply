from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class ActorRole(StrEnum):
    MEMBER = "member"
    LUIS = "luis"
    SUPERVISOR = "supervisor"
    SYSTEM = "system"


STAFF_ROLES = frozenset({ActorRole.LUIS, ActorRole.SUPERVISOR})
HEADER_ROLES = frozenset({ActorRole.MEMBER, ActorRole.LUIS, ActorRole.SUPERVISOR})


class Actor(BaseModel):
    model_config = ConfigDict(frozen=True)

    role: ActorRole
    id: str

    @property
    def is_staff(self) -> bool:
        return self.role in STAFF_ROLES

    @property
    def principal(self) -> str:
        return f"{self.role}:{self.id}"


SYSTEM_ACTOR = Actor(role=ActorRole.SYSTEM, id="system")
