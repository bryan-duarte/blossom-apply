from decimal import Decimal
from uuid import UUID

from blossom.core.logging import get_logger
from blossom.modules.ai_usage.catalog import model_info
from blossom.modules.ai_usage.contract import AiUsageLine, AiUsageSummary, NewAiUsage
from blossom.modules.ai_usage.repository import AiUsageRepository
from blossom.modules.ai_usage.schemas import UsageGroup

logger = get_logger(__name__)


def _line(group: UsageGroup) -> AiUsageLine:
    info = model_info(group.model)
    return AiUsageLine(
        step=group.step,
        provider=group.provider,
        model_label=info.label if info else group.model,
        role=info.role if info else "",
        calls=group.calls,
        input_tokens=group.input_tokens,
        output_tokens=group.output_tokens,
        cache_read_tokens=group.cache_read_tokens,
        cache_write_tokens=group.cache_write_tokens,
        latency_ms=group.latency_ms,
        cost_usd=group.cost_usd,
        fallback_used=group.fallback_used,
    )


class AiUsageService:
    def __init__(self, repository: AiUsageRepository) -> None:
        self._repository = repository

    async def record(self, usage: NewAiUsage) -> None:
        try:
            await self._repository.insert(usage)
        except Exception:
            logger.warning(
                "ai_usage_not_recorded", extra={"step": usage.step, "model": usage.model}
            )

    async def summary_for_case(self, case_id: UUID) -> AiUsageSummary:
        try:
            groups = await self._repository.groups_for_case(case_id)
        except Exception:
            logger.warning("ai_usage_summary_unavailable", extra={"case_id": str(case_id)})
            return AiUsageSummary.empty()
        known_costs = [group.cost_usd for group in groups if group.cost_usd is not None]
        return AiUsageSummary(
            total_cost_usd=sum(known_costs, Decimal(0)) if known_costs else None,
            has_unknown_cost=any(group.has_unknown_cost for group in groups),
            calls=sum(group.calls for group in groups),
            latency_ms=sum(group.latency_ms for group in groups),
            lines=[_line(group) for group in groups],
        )
