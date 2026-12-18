from uuid import uuid4

from sqlalchemy import insert, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from blossom.modules.model_comparisons.contract import (
    ModelComparison,
    NewModelComparison,
    VariantSummary,
)
from blossom.modules.model_comparisons.models import ModelComparisonRow

VARIANTS_KEY = "variants"


def _comparison(row: ModelComparisonRow) -> ModelComparison:
    return ModelComparison(
        id=row.id,
        created_at=row.created_at,
        dataset_version=row.dataset_version,
        case_count=row.case_count,
        judge_model=row.judge_model,
        variants=[VariantSummary.model_validate(variant) for variant in row.summary[VARIANTS_KEY]],
    )


class ModelComparisonsRepository:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = sessions

    async def insert(self, comparison: NewModelComparison) -> ModelComparison:
        async with self._sessions.begin() as session:
            row = await session.scalar(
                insert(ModelComparisonRow)
                .values(
                    id=uuid4(),
                    dataset_version=comparison.dataset_version,
                    case_count=comparison.case_count,
                    judge_model=comparison.judge_model,
                    summary=comparison.model_dump(mode="json", include={VARIANTS_KEY}),
                )
                .returning(ModelComparisonRow)
            )
            assert row is not None
            return _comparison(row)

    async def latest(self, limit: int) -> list[ModelComparison]:
        async with self._sessions() as session:
            rows = await session.scalars(
                select(ModelComparisonRow)
                .order_by(ModelComparisonRow.created_at.desc())
                .limit(limit)
            )
            return [_comparison(row) for row in rows]
