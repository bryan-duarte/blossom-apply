from fastapi import Request
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.util import get_remote_address

from blossom.core.messages import message_for
from blossom.core.settings import get_settings

HTTP_TOO_MANY_REQUESTS = 429

SENSITIVE_RATE = get_settings().limits.sensitive_rate


def actor_or_address(request: Request) -> str:
    actor_id = request.headers.get("x-actor-id") or request.query_params.get("id")
    if actor_id:
        return f"actor:{actor_id}"
    return f"address:{get_remote_address(request)}"


limiter = Limiter(key_func=actor_or_address, default_limits=[get_settings().limits.default_rate])


async def too_many_requests(_: Request, __: Exception) -> JSONResponse:
    body = {"code": "too_many_requests", "message": message_for("too_many_requests")}
    return JSONResponse(body, HTTP_TOO_MANY_REQUESTS)
