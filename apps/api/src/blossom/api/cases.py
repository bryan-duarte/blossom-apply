from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from blossom.api.actor import require_staff
from blossom.api.deps import container_of
from blossom.container import Container
from blossom.contracts.case_detail import CaseDetail
from blossom.contracts.cases import CaseSummary

router = APIRouter(prefix="/cases", tags=["cases"], dependencies=[Depends(require_staff)])

AppContainer = Annotated[Container, Depends(container_of)]


@router.get("")
async def list_cases(container: AppContainer) -> list[CaseSummary]:
    return await container.cases.queue()


@router.get("/{case_id}")
async def get_case(case_id: UUID, container: AppContainer) -> CaseDetail:
    return await container.cases.detail(case_id)
