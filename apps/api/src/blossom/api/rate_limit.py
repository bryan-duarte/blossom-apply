from fastapi import Request
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.util import get_remote_address

from blossom.core.messages import message_for
from blossom.core.settings import get_settings

HTTP_TOO_MANY_REQUESTS = 429

SENSITIVE_RATE = get_settings().limits.sensitive_rate


def client_address(request: Request) -> str:
    """Every request counts against the real client address, sign-in included. A header the
    client chooses never picks the bucket, and a new sign-in does not give a new bucket.

    uvicorn reads X-Forwarded-For only from the proxies in FORWARDED_ALLOW_IPS. The buckets
    live in memory, so each API replica counts alone.
    """
    return f"address:{get_remote_address(request)}"


limiter = Limiter(key_func=client_address, default_limits=[get_settings().limits.default_rate])


async def too_many_requests(_: Request, __: Exception) -> JSONResponse:
    body = {"code": "too_many_requests", "message": message_for("too_many_requests")}
    return JSONResponse(body, HTTP_TOO_MANY_REQUESTS)
