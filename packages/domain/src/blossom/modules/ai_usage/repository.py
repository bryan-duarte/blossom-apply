from uuid import UUID

from sqlalchemy import func, insert, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from blossom.modules.ai_usage.contract import CostSource, NewAiUsage
from blossom.modules.ai_usage.models import AiUsageRow
from blossom.modules.ai_usage.schemas import UsageGroup


class AiUsageRepository:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = sessions

    async def insert(self, usage: NewAiUsage) -> None:
        async with self._sessions.begin() as session:
            await session.execute(insert(AiUsageRow).values(**usage.model_dump(mode="json")))

    async def groups_for_case(self, case_id: UUID) -> list[UsageGroup]:
        query = (
            select(
                AiUsageRow.step,
                AiUsageRow.provider,
                AiUsageRow.model,
                func.count().label("calls"),
                func.sum(AiUsageRow.input_tokens).label("input_tokens"),
                func.sum(AiUsageRow.output_tokens).label("output_tokens"),
                func.sum(AiUsageRow.cache_read_tokens).label("cache_read_tokens"),
                func.sum(AiUsageRow.cache_write_tokens).label("cache_write_tokens"),
                func.sum(AiUsageRow.latency_ms).label("latency_ms"),
                func.sum(AiUsageRow.cost_usd).label("cost_usd"),
                func.bool_or(AiUsageRow.cost_source == CostSource.UNKNOWN).label(
                    "has_unknown_cost"
                ),
                func.bool_or(AiUsageRow.fallback_used).label("fallback_used"),
            )
            .where(AiUsageRow.case_id == case_id)
            .group_by(AiUsageRow.step, AiUsageRow.provider, AiUsageRow.model)
            .order_by(func.min(AiUsageRow.created_at))
        )
        async with self._sessions() as session:
            rows = await session.execute(query)
            return [UsageGroup.model_validate(row, from_attributes=True) for row in rows]
