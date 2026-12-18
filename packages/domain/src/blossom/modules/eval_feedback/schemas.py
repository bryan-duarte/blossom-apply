from uuid import UUID

from pydantic import BaseModel, ConfigDict

from blossom.modules.eval_feedback.contract import CandidateKind, GoldenDraft


class DraftJob(BaseModel):
    """A queued candidate that this process leased for drafting."""

    model_config = ConfigDict(frozen=True)

    id: UUID
    case_id: UUID
    refund_request_id: UUID
    kind: CandidateKind
    actor_id: str
    reason_code: str | None
    note: str | None
    eval_note: str | None
    draft_reply: str
    final_reply: str
    attempts: int


class DraftOutcome(BaseModel):
    """One drafting call. `draft` is None when the model gave fields that do not validate."""

    model_config = ConfigDict(frozen=True)

    draft: GoldenDraft | None
    model: str
    uncached_input_tokens: int
    cache_read_tokens: int
    cache_write_tokens: int
    output_tokens: int
    latency_ms: int
