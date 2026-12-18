from typing import Annotated

from fastapi import APIRouter, Depends, Query

from blossom.api.actor import SupervisorActor
from blossom.api.deps import container_of
from blossom.container import Container
from blossom.modules.model_comparisons.contract import ModelComparison

router = APIRouter(prefix="/advanced", tags=["advanced"])

AppContainer = Annotated[Container, Depends(container_of)]

COMPARISON_PAGE_SIZE = 10
COMPARISON_MAX_PAGE_SIZE = 50


@router.get("/model-comparisons")
async def model_comparisons(
    _: SupervisorActor,
    container: AppContainer,
    limit: Annotated[int, Query(ge=1, le=COMPARISON_MAX_PAGE_SIZE)] = COMPARISON_PAGE_SIZE,
) -> list[ModelComparison]:
    """The latest measured runs of the model mix against Sonnet only, newest first."""
    return await container.model_comparisons.history(limit)
