"""The demo has one shared sign-in. A signed token proves it, so the API keeps no session table."""

import hashlib
import hmac
import time
from typing import Annotated

from fastapi import APIRouter, Header, Query, Request
from pydantic import BaseModel, Field

from blossom.api.rate_limit import SENSITIVE_RATE, limiter
from blossom.core.errors import Unauthorized
from blossom.core.settings import DemoSettings, get_demo_settings

BEARER_PREFIX = "Bearer "
SECONDS_PER_HOUR = 3600
EMAIL_MAX_CHARS = 254
PASSWORD_MAX_CHARS = 200


class SignInCommand(BaseModel):
    email: str = Field(max_length=EMAIL_MAX_CHARS)
    password: str = Field(max_length=PASSWORD_MAX_CHARS)


class DemoSession(BaseModel):
    token: str
    expires_at: int = Field(description="When the session ends, in Unix seconds.")


router = APIRouter(tags=["session"])


def _same(given: str, expected: str) -> bool:
    return hmac.compare_digest(given.encode(), expected.encode())


def _signature(expires_at: int, settings: DemoSettings) -> str:
    # The random secret signs; the password digest is mixed in, so a new password still ends
    # every open session. Without the secret, a token tells nothing about the password.
    secret = settings.session_secret.get_secret_value().encode()
    password_digest = hashlib.sha256(settings.password.get_secret_value().encode()).digest()
    key = hmac.new(secret, b"blossom-demo-session:" + password_digest, hashlib.sha256).digest()
    return hmac.new(key, str(expires_at).encode(), hashlib.sha256).hexdigest()


def issue_session(settings: DemoSettings, now: float) -> DemoSession:
    expires_at = int(now) + settings.session_hours * SECONDS_PER_HOUR
    return DemoSession(
        token=f"{expires_at}.{_signature(expires_at, settings)}", expires_at=expires_at
    )


def session_is_valid(token: str, settings: DemoSettings, now: float) -> bool:
    expires_raw, _, signature = token.partition(".")
    if not expires_raw.isdigit():
        return False
    expires_at = int(expires_raw)
    return expires_at > now and _same(signature, _signature(expires_at, settings))


@router.post("/session")
@limiter.limit(SENSITIVE_RATE)
async def sign_in(request: Request, command: SignInCommand) -> DemoSession:
    settings = get_demo_settings()
    email_matches = _same(command.email.strip().lower(), settings.email.strip().lower())
    password_matches = _same(command.password, settings.password.get_secret_value())
    if not (email_matches and password_matches):
        raise Unauthorized("demo_sign_in_failed")
    return issue_session(settings, time.time())


async def require_demo_session(
    authorization: Annotated[str | None, Header(include_in_schema=False)] = None,
    session: Annotated[str | None, Query(include_in_schema=False)] = None,
) -> None:
    """Event streams cannot send headers, so they pass the token as ?session=."""
    token = session
    if authorization is not None and authorization.startswith(BEARER_PREFIX):
        token = authorization.removeprefix(BEARER_PREFIX)
    if token is None or not session_is_valid(token, get_demo_settings(), time.time()):
        raise Unauthorized("demo_session_required")
