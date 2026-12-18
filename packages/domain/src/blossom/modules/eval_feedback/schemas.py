from uuid import UUID

from pydantic import BaseModel, ConfigDict

from blossom.modules.eval_feedback.contract import CandidateKind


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
