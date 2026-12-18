"""Signed tokens of the demo: the session token and the short event-stream ticket.

The API keeps no session table: the signature proves the token.
"""

import hashlib
import hmac
from uuid import UUID

from pydantic import BaseModel, Field

from blossom.core.actor import HEADER_ROLES, Actor, ActorRole
from blossom.core.errors import Unauthorized
from blossom.core.settings import DemoSettings

BEARER_PREFIX = "Bearer "
SECONDS_PER_HOUR = 3600
EVENTS_TICKET_SECONDS = 60
TICKET_PARTS = 4
SUBJECT_CHARS = 32


class DemoSession(BaseModel):
    token: str
    expires_at: int = Field(description="When the session ends, in Unix seconds.")


class EventsTicket(BaseModel):
    ticket: str
    expires_at: int = Field(description="When the ticket ends, in Unix seconds.")


def same(given: str, expected: str) -> bool:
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
    if expires_at <= now or not same(signature, expected):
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
    return expires_at > now and same(signature, _signature(expires_at, settings))


def bearer_token(authorization: str | None) -> str | None:
    if authorization is None or not authorization.startswith(BEARER_PREFIX):
        return None
    return authorization.removeprefix(BEARER_PREFIX)


def session_subject(token: str | None, settings: DemoSettings, now: float) -> str | None:
    """A stable id of a valid session, for rate limits. None when the token is not valid."""
    if token is None or not session_is_valid(token, settings, now):
        return None
    return hashlib.sha256(token.encode()).hexdigest()[:SUBJECT_CHARS]
