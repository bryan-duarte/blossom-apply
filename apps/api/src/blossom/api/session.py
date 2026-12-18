"""The demo has one shared sign-in. A signed token proves it, so the API keeps no session table."""

import time
from typing import Annotated

from fastapi import APIRouter, Header, Request
from pydantic import BaseModel, Field

from blossom.api.rate_limit import SENSITIVE_RATE, limiter
from blossom.api.tokens import DemoSession, bearer_token, issue_session, same, session_is_valid
from blossom.core.errors import Unauthorized
from blossom.core.settings import get_demo_settings

EMAIL_MAX_CHARS = 254
PASSWORD_MAX_CHARS = 200


class SignInCommand(BaseModel):
    email: str = Field(max_length=EMAIL_MAX_CHARS)
    password: str = Field(max_length=PASSWORD_MAX_CHARS)


router = APIRouter(tags=["session"])


@router.post("/session")
@limiter.limit(SENSITIVE_RATE)
async def sign_in(request: Request, command: SignInCommand) -> DemoSession:
    settings = get_demo_settings()
    email_matches = same(command.email.strip().lower(), settings.email.strip().lower())
    password_matches = same(command.password, settings.password.get_secret_value())
    if not (email_matches and password_matches):
        raise Unauthorized("demo_sign_in_failed")
    return issue_session(settings, time.time())


async def require_demo_session(
    authorization: Annotated[str | None, Header(include_in_schema=False)] = None,
) -> None:
    """The token comes only in the Authorization header. Event streams use a ticket instead."""
    token = bearer_token(authorization)
    if token is None or not session_is_valid(token, get_demo_settings(), time.time()):
        raise Unauthorized("demo_session_required")
