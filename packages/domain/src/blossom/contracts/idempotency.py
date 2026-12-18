from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict


class KeyStatus(StrEnum):
    PROCESSING = "processing"
    COMPLETED = "completed"


class StoredResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    code: int
    body: dict[str, Any]


class ClaimResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    claimed: bool
    stored: StoredResponse | None = None
