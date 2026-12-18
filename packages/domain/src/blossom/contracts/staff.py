from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class StaffRole(StrEnum):
    LUIS = "luis"
    SUPERVISOR = "supervisor"
    NO_ACCESS = "no_access"


class StaffMember(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    role: StaffRole
    updated_at: datetime


class ChangeRole(BaseModel):
    model_config = ConfigDict(frozen=True)

    role: StaffRole
