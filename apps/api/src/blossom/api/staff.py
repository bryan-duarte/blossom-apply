from typing import Annotated

from fastapi import APIRouter, Depends, Request

from blossom.api.actor import StaffActor, SupervisorActor
from blossom.api.deps import container_of
from blossom.api.rate_limit import SENSITIVE_RATE, limiter
from blossom.container import Container
from blossom.core.errors import NotFound
from blossom.modules.staff.contract import ChangeRole, StaffMember

router = APIRouter(prefix="/staff", tags=["staff"])

AppContainer = Annotated[Container, Depends(container_of)]


@router.get("/me")
async def who_am_i(actor: StaffActor, container: AppContainer) -> StaffMember:
    me = await container.staff.find(actor.id)
    if me is None:
        raise NotFound("staff_not_found")
    return me


@router.get("")
async def list_staff(_: SupervisorActor, container: AppContainer) -> list[StaffMember]:
    return await container.staff.all()


@router.put("/{staff_id}/role")
@limiter.limit(SENSITIVE_RATE)
async def change_role(
    request: Request,
    staff_id: str,
    command: ChangeRole,
    actor: SupervisorActor,
    container: AppContainer,
) -> StaffMember:
    return await container.staff.change_role(actor, staff_id, command.role)
