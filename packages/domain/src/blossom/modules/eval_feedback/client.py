from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncSession

from blossom.modules.eval_feedback.contract import NewCandidate


class EvalCandidatesClient(Protocol):
    async def enqueue(self, session: AsyncSession, candidate: NewCandidate) -> None: ...
