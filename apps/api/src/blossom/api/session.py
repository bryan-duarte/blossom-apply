"""The demo has one shared sign-in. A signed token proves it, so the API keeps no session table."""

import hashlib
import hmac
import time
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, Request
from pydantic import BaseModel, Field

from blossom.api.rate_limit import SENSITIVE_RATE, limiter
from blossom.core.actor import HEADER_ROLES, Actor, ActorRole
from blossom.core.errors import Unauthorized
from blossom.core.settings import DemoSettings, get_demo_settings

BEARER_PREFIX = "Bearer "
SECONDS_PER_HOUR = 3600
EVENTS_TICKET_SECONDS = 60
TICKET_PARTS = 4
EMAIL_MAX_CHARS = 254
PASSWORD_MAX_CHARS = 200


class SignInCommand(BaseModel):
    email: str = Field(max_length=EMAIL_MAX_CHARS)
    password: str = Field(max_length=PASSWORD_MAX_CHARS)


class DemoSession(BaseModel):
    token: str
    expires_at: int = Field(description="When the session ends, in Unix seconds.")


class EventsTicket(BaseModel):
    ticket: str
    expires_at: int = Field(description="When the ticket ends, in Unix seconds.")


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


def _ticket_signature(
    run_id: UUID, role: str, actor_id: str, expires_at: int, settings: DemoSettings
) -> str:
    message = f"events:{run_id}:{role}:{actor_id}:{expires_at}".encode()
    return hmac.new(_ticket_key(settings), message, hashlib.sha256).hexdigest()


def _ticket_key(settings: DemoSettings) -> bytes:
    secret = settings.session_secret.get_secret_value().encode()
    return hmac.new(secret, b"blossom-events-ticket", hashlib.sha256).digest()


def issue_events_ticket(
    run_id: UUID, actor: Actor, settings: DemoSettings, now: float
) -> EventsTicket:
    """An event stream cannot send headers, so it gets a short ticket for one run and actor,
    never the session token, which then stays out of URLs, access logs and history."""
    expires_at = int(now) + EVENTS_TICKET_SECONDS
    signature = _ticket_signature(run_id, actor.role, actor.id, expires_at, settings)
    return EventsTicket(
        ticket=f"{expires_at}.{actor.role}.{actor.id}.{signature}", expires_at=expires_at
    )


def actor_of_ticket(ticket: str, run_id: UUID, settings: DemoSettings, now: float) -> Actor:
    parts = ticket.split(".")
    if len(parts) != TICKET_PARTS:
        raise Unauthorized("events_ticket_invalid")
    expires_raw, role, actor_id, signature = parts
    known_roles = {known.value for known in HEADER_ROLES}
    if not expires_raw.isdigit() or role not in known_roles or not actor_id:
        raise Unauthorized("events_ticket_invalid")
    expires_at = int(expires_raw)
    expected = _ticket_signature(run_id, role, actor_id, expires_at, settings)
    if expires_at <= now or not _same(signature, expected):
        raise Unauthorized("events_ticket_invalid")
    return Actor(role=ActorRole(role), id=actor_id)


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
) -> None:
    """The token comes only in the Authorization header. Event streams use a ticket instead."""
    token = None
    if authorization is not None and authorization.startswith(BEARER_PREFIX):
        token = authorization.removeprefix(BEARER_PREFIX)
    if token is None or not session_is_valid(token, get_demo_settings(), time.time()):
        raise Unauthorized("demo_session_required")
