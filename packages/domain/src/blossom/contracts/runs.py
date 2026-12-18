from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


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


class RunStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    HANDED_OFF = "handed_off"
    FAILED = "failed"


ACTIVE_RUN_STATUSES = frozenset({RunStatus.QUEUED, RunStatus.RUNNING})


class RunKind(StrEnum):
    INVESTIGATION = "investigation"
    FOLLOW_UP = "follow_up"


class RunRecord(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID
    case_id: UUID
    kind: RunKind
    status: RunStatus
    actor_id: str
    question: str | None
    outcome_reason_code: str | None
    created_at: datetime
    finished_at: datetime | None


class RunSummary(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID
    kind: RunKind
    status: RunStatus
    is_active: bool
    question: str | None
    outcome_reason: str | None
    started_at: datetime
    finished_at: datetime | None


class RunAccepted(BaseModel):
    model_config = ConfigDict(frozen=True)

    run_id: UUID
    status: RunStatus


class RunOutcome(BaseModel):
    model_config = ConfigDict(frozen=True)

    status: RunStatus
    reason_code: str | None = None
    refund_request_id: UUID | None = None


QUESTION_MAX_CHARS = 500


class AgentQuestion(BaseModel):
    model_config = ConfigDict(frozen=True, str_strip_whitespace=True)

    text: str = Field(min_length=1, max_length=QUESTION_MAX_CHARS)


class AgentExchange(BaseModel):
    model_config = ConfigDict(frozen=True)

    run_id: UUID
    question: str
    answer: str | None
    status: RunStatus
    asked_at: datetime
