from typing import Protocol
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from blossom.core.actor import Actor
from blossom.modules.eval_feedback.contract import CandidateView, NewCandidate, Verdict


class EvalCandidatesClient(Protocol):
    async def enqueue(self, session: AsyncSession, candidate: NewCandidate) -> None: ...


# Inbound: the use cases the API, the MCP and the evals may call.
class EvalFeedbackCommands(Protocol):
    async def draft_next(self) -> bool: ...

    async def pending(self) -> list[CandidateView]: ...

    async def resolve(
        self, actor: Actor, candidate_id: UUID, verdict: Verdict
    ) -> CandidateView: ...

    async def accepted_for_export(self) -> list[CandidateView]: ...

    async def mark_exported(self, candidate_ids: list[UUID]) -> None: ...
