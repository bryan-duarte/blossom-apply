import time
from uuid import UUID, uuid4

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from blossom.core.logging import get_logger
from blossom.core.observability import bind, elapsed_ms, emit_metric

REQUEST_ID_HEADER = b"x-request-id"
UNMATCHED_ROUTE = "unmatched"
STATUS_WHEN_NO_RESPONSE = 500
STATUS_CLASS_DIVISOR = 100

logger = get_logger(__name__)


def _header(scope: Scope, name: bytes) -> str | None:
    for header_name, header_value in scope.get("headers", []):
        if header_name.lower() == name:
            return str(header_value.decode("latin-1"))
    return None


def _valid_request_id(raw_request_id: str | None) -> str | None:
    if raw_request_id is None:
        return None
    try:
        return str(UUID(raw_request_id))
    except ValueError:
        return None


def _route_template(scope: Scope) -> str:
    route = scope.get("route")
    template = getattr(route, "path", None)
    return template if isinstance(template, str) else UNMATCHED_ROUTE


class _ResponseWithRequestId:
    def __init__(self, send: Send, request_id: str) -> None:
        self._send = send
        self._request_id = request_id.encode()
        self.status = STATUS_WHEN_NO_RESPONSE

    async def __call__(self, message: Message) -> None:
        if message["type"] == "http.response.start":
            self.status = message["status"]
            message["headers"] = [
                *message.get("headers", []),
                (REQUEST_ID_HEADER, self._request_id),
            ]
        await self._send(message)


class RequestContextMiddleware:
    """Pure ASGI, so the SSE streams pass through with no buffering."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        request_id = _valid_request_id(_header(scope, REQUEST_ID_HEADER)) or str(uuid4())
        bind(request_id=request_id)
        started_at = time.monotonic()
        response = _ResponseWithRequestId(send, request_id)
        try:
            await self.app(scope, receive, response)
        finally:
            _record_request(scope, response.status, elapsed_ms(started_at))


def _record_request(scope: Scope, status: int, latency_ms: int) -> None:
    route = _route_template(scope)
    method = str(scope["method"])
    logger.info(
        "http_request",
        extra={"method": method, "route": route, "status": status, "latency_ms": latency_ms},
    )
    emit_metric(
        "api_request",
        {
            "route": route,
            "method": method,
            "status_class": f"{status // STATUS_CLASS_DIVISOR}xx",
        },
        {"latency_ms": (latency_ms, "Milliseconds"), "requests": (1, "Count")},
    )
