import time

from fastapi import Request
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.util import get_remote_address

from blossom.api.tokens import bearer_token, session_subject
from blossom.core.messages import message_for
from blossom.core.settings import get_demo_settings, get_settings

HTTP_TOO_MANY_REQUESTS = 429

SENSITIVE_RATE = get_settings().limits.sensitive_rate


def session_or_address(request: Request) -> str:
    """A signed-in request counts against its verified session; any other request, sign-in
    included, against the client address. A header the client chooses never picks the bucket.

    The address is the real client: uvicorn reads X-Forwarded-For only from the proxies in
    FORWARDED_ALLOW_IPS. The buckets live in memory, so each API replica counts alone.
    """
    token = bearer_token(request.headers.get("authorization"))
    subject = session_subject(token, get_demo_settings(), time.time())
    if subject is not None:
        return f"session:{subject}"
    return f"address:{get_remote_address(request)}"


limiter = Limiter(key_func=session_or_address, default_limits=[get_settings().limits.default_rate])


async def too_many_requests(_: Request, __: Exception) -> JSONResponse:
    body = {"code": "too_many_requests", "message": message_for("too_many_requests")}
    return JSONResponse(body, HTTP_TOO_MANY_REQUESTS)
