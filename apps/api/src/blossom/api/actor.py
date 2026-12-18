import re
from typing import Annotated

from fastapi import Depends, Header, Query, Request

from blossom.api.deps import container_of
from blossom.core.actor import HEADER_ROLES, Actor, ActorRole
from blossom.core.errors import Forbidden, Unauthorized
from blossom.modules.staff.contract import StaffRole

MEMBER_ID_PATTERN = re.compile(r"^\d{1,9}$")
STAFF_ID_PATTERN = re.compile(r"^S\d{1,6}$")


def parse_actor(role: str | None, actor_id: str | None) -> Actor:
    known_roles = {role.value for role in HEADER_ROLES}
    if role is None or role not in known_roles or actor_id is None:
        raise Unauthorized("unknown_actor")
    actor_role = ActorRole(role)
    id_pattern = MEMBER_ID_PATTERN if actor_role is ActorRole.MEMBER else STAFF_ID_PATTERN
    if not id_pattern.fullmatch(actor_id):
        raise Unauthorized("unknown_actor")
    return Actor(role=actor_role, id=actor_id)


async def with_staff_role(request: Request, actor: Actor) -> Actor:
    """Staff roles live in the database, so an admin can change them."""
    if not actor.is_staff:
        return actor
    staff = await container_of(request).staff.find(actor.id)
    if staff is None:
        raise Unauthorized("unknown_actor")
    if staff.role is StaffRole.NO_ACCESS:
        raise Forbidden("no_access")
    return Actor(role=ActorRole(staff.role), id=actor.id)


async def current_actor(
    request: Request,
    x_actor_role: Annotated[str | None, Header()] = None,
    x_actor_id: Annotated[str | None, Header()] = None,
) -> Actor:
    actor = await with_staff_role(request, parse_actor(x_actor_role, x_actor_id))
    request.state.actor = actor
    return actor


async def stream_actor(
    request: Request,
    role: Annotated[str | None, Query()] = None,
    actor_id: Annotated[str | None, Query(alias="id")] = None,
) -> Actor:
    return await with_staff_role(request, parse_actor(role, actor_id))


async def require_member(actor: Annotated[Actor, Depends(current_actor)]) -> Actor:
    if actor.role is not ActorRole.MEMBER:
        raise Forbidden("member_only")
    return actor


async def require_staff(actor: Annotated[Actor, Depends(current_actor)]) -> Actor:
    if not actor.is_staff:
        raise Forbidden("staff_only")
    return actor


async def require_staff_stream(actor: Annotated[Actor, Depends(stream_actor)]) -> Actor:
    if not actor.is_staff:
        raise Forbidden("staff_only")
    return actor


async def require_supervisor(actor: Annotated[Actor, Depends(current_actor)]) -> Actor:
    if actor.role is not ActorRole.SUPERVISOR:
        raise Forbidden("supervisor_only")
    return actor


MemberActor = Annotated[Actor, Depends(require_member)]
StaffActor = Annotated[Actor, Depends(require_staff)]
SupervisorActor = Annotated[Actor, Depends(require_supervisor)]
