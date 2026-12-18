import hmac

from fastmcp import Context
from fastmcp.exceptions import ToolError
from fastmcp.server.auth import AccessToken, TokenVerifier
from fastmcp.server.dependencies import get_access_token

from blossom.container import Container
from blossom.core.actor import Actor, ActorRole
from blossom.core.settings import McpSettings
from blossom.modules.staff.contract import StaffRole

ANALYST_SCOPE = "analyst"
CONTAINER_KEY = "container"


class StaffTokenVerifier(TokenVerifier):
    """A bearer token names one staff member. Compared in constant time, and never logged."""

    def __init__(self, staff_by_token: dict[str, str]) -> None:
        super().__init__(required_scopes=[ANALYST_SCOPE])
        self._staff_by_token = staff_by_token

    async def verify_token(self, token: str) -> AccessToken | None:
        staff_id = next(
            (
                staff_id
                for known_token, staff_id in self._staff_by_token.items()
                if hmac.compare_digest(known_token.encode(), token.encode())
            ),
            None,
        )
        if staff_id is None:
            return None
        return AccessToken(token=token, client_id=staff_id, scopes=[ANALYST_SCOPE])


def staff_token_verifier(settings: McpSettings) -> StaffTokenVerifier:
    return StaffTokenVerifier(settings.staff_tokens)


def app_container(ctx: Context) -> Container:
    container: Container = ctx.lifespan_context[CONTAINER_KEY]
    return container


async def staff_actor(ctx: Context) -> Actor:
    """The role comes from the staff table on each call, so a removed access stops at once."""
    access = get_access_token()
    if access is None:
        raise ToolError("Sign in with a staff token to use this server.")
    staff = await app_container(ctx).staff.find(access.client_id)
    if staff is None:
        raise ToolError("This token names no known team member. Ask an admin for a new one.")
    if staff.role is StaffRole.NO_ACCESS:
        raise ToolError("Your access was removed. Ask an admin to give it back.")
    return Actor(role=ActorRole(staff.role), id=staff.id)
