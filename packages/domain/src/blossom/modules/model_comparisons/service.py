from blossom.modules.model_comparisons.contract import ModelComparison, NewModelComparison
from blossom.modules.model_comparisons.repository import ModelComparisonsRepository


class ModelComparisonsService:
    def __init__(self, repository: ModelComparisonsRepository) -> None:
        self._repository = repository

    async def record(self, comparison: NewModelComparison) -> ModelComparison:
        return await self._repository.insert(comparison)

    async def history(self, limit: int) -> list[ModelComparison]:
        return await self._repository.latest(limit)
