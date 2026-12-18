from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from blossom.api.actor import require_staff
from blossom.api.deps import container_of
from blossom.container import Container
from blossom.modules.cases.contract import CasePage
from blossom.modules.cases.detail import CaseDetail

router = APIRouter(prefix="/cases", tags=["cases"], dependencies=[Depends(require_staff)])

AppContainer = Annotated[Container, Depends(container_of)]


QUEUE_PAGE_SIZE = 50
QUEUE_MAX_PAGE_SIZE = 100
CURSOR_MAX_CHARS = 300


@router.get("")
async def list_cases(
    container: AppContainer,
    include_resolved: bool = False,
    cursor: Annotated[str | None, Query(max_length=CURSOR_MAX_CHARS)] = None,
    limit: Annotated[int, Query(ge=1, le=QUEUE_MAX_PAGE_SIZE)] = QUEUE_PAGE_SIZE,
) -> CasePage:
    return await container.cases.queue(include_resolved, cursor, limit)


@router.get("/{case_id}")
async def get_case(case_id: UUID, container: AppContainer) -> CaseDetail:
    return await container.cases.detail(case_id)
