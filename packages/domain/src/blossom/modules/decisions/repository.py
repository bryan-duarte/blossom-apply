from uuid import UUID, uuid4

from sqlalchemy import insert, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from blossom.core.actor import Actor
from blossom.modules.decisions.contract import DecisionAction, DecisionCommand, DecisionView
from blossom.modules.decisions.models import Decision
from blossom.modules.refund_requests.contract import LockedRequest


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

    async def approvers(self, session: AsyncSession, request_id: UUID) -> set[str]:
        rows = await session.scalars(
            select(Decision.actor_id).where(
                Decision.refund_request_id == request_id,
                Decision.action == DecisionAction.APPROVE,
            )
        )
        return set(rows)

    async def list_for_case(self, case_id: UUID) -> list[DecisionView]:
        async with self._sessions() as session:
            rows = await session.scalars(
                select(Decision).where(Decision.case_id == case_id).order_by(Decision.created_at)
            )
            return [DecisionView.model_validate(row, from_attributes=True) for row in rows]
