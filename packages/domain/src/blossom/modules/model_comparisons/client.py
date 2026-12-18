from typing import Protocol

from blossom.modules.model_comparisons.contract import ModelComparison, NewModelComparison


# Inbound: the use cases the API and the evals may call.
class ModelComparisonsAdmin(Protocol):
    async def record(self, comparison: NewModelComparison) -> ModelComparison: ...

    async def history(self, limit: int) -> list[ModelComparison]: ...
