from uuid import UUID, uuid4

from sqlalchemy import insert, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from blossom.contracts.actor import Actor
from blossom.contracts.decisions_api import DecisionCommand, DecisionView
from blossom.contracts.refund_requests import LockedRequest
from blossom.modules.decisions.models import Decision


class DecisionsRepository:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = sessions

    async def insert(
        self,
        session: AsyncSession,
        request: LockedRequest,
        actor: Actor,
        command: DecisionCommand,
    ) -> UUID:
        decision_id = uuid4()
        await session.execute(
            insert(Decision).values(
                id=decision_id,
                refund_request_id=request.id,
                case_id=request.case_id,
                actor_role=actor.role,
                actor_id=actor.id,
                action=command.action,
                reason_code=command.reason_code,
                note=command.note,
                draft_reply=request.draft_reply,
                final_reply=command.final_reply,
                reply_edited=command.final_reply.strip() != request.draft_reply.strip(),
                rules_version=request.rules_version,
            )
        )
        return decision_id

    async def list_for_case(self, case_id: UUID) -> list[DecisionView]:
        async with self._sessions() as session:
            rows = await session.scalars(
                select(Decision).where(Decision.case_id == case_id).order_by(Decision.created_at)
            )
            return [DecisionView.model_validate(row, from_attributes=True) for row in rows]
