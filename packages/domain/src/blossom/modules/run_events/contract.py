from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class RunEventType(StrEnum):
    RUN_STARTED = "run_started"
    STEP = "step"
    TOOL_CALLED = "tool_called"
    TOOL_FINISHED = "tool_finished"
    MODEL_CALLED = "model_called"
    AGENT_MESSAGE = "agent_message"
    RUN_FINISHED = "run_finished"


class NewRunEvent(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: RunEventType
    title: str
    payload: dict[str, Any] = {}


class RunEvent(NewRunEvent):
    id: int
    run_id: UUID
    created_at: datetime
