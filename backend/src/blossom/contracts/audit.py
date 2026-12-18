from typing import Any

from pydantic import BaseModel, ConfigDict

from blossom.contracts.actor import Actor


class AuditEntry(BaseModel):
    model_config = ConfigDict(frozen=True)

    actor: Actor
    action: str
    entity_type: str
    entity_id: str
    reason_code: str | None = None
    data: dict[str, Any] = {}
