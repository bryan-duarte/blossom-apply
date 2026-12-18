from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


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
    thread_id: UUID
    kind: RunKind
    status: RunStatus
    actor_id: str
    question: str | None
    outcome_reason_code: str | None
    outcome_note: str | None = None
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
    outcome_note: str | None = Field(
        default=None, description="The note of the assistant for the team member on a hand-off."
    )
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
    note: str | None = None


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


class PipelineStage(StrEnum):
    SCREENING = "screening"
    INVESTIGATING = "investigating"
    WITH_TEAM = "with_team"
    CLOSED = "closed"


class PipelineProgress(BaseModel):
    """Where a member's request is in the pipeline, for the member's own live status."""

    model_config = ConfigDict(frozen=True)

    stage: PipelineStage
    current_tool: str | None = Field(
        default=None, description="The assistant tool that runs now, when one runs."
    )
    finished_tools: list[str] = Field(
        default=[], description="The assistant tools that finished, in order, each once."
    )
