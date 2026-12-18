from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncSession

from blossom.modules.eval_feedback.contract import NewCandidate


class EvalCandidatesClient(Protocol):
    async def enqueue(self, session: AsyncSession, candidate: NewCandidate) -> None: ...


# Inbound: the use cases the API, the MCP and the evals may call.
class EvalFeedbackCommands(Protocol):
    async def draft_next(self) -> bool: ...
