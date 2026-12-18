from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from blossom.core.errors import DomainError
from blossom.core.logging import get_logger
from blossom.core.messages import message_for

HTTP_UNPROCESSABLE = 422
HTTP_SERVER_ERROR = 500

logger = get_logger(__name__)


async def domain_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, DomainError)
    body: dict[str, object] = {"code": exc.code, "message": message_for(exc.code)}
    if exc.details:
        body["details"] = exc.details
    return JSONResponse(body, exc.status)


async def invalid_input(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    fields = [".".join(str(part) for part in error["loc"][1:]) for error in exc.errors()]
    body = {"code": "invalid_input", "message": message_for("invalid_input"), "fields": fields}
    return JSONResponse(body, HTTP_UNPROCESSABLE)


async def unexpected(_: Request, exc: Exception) -> JSONResponse:
    logger.error("unexpected_error", extra={"error_type": type(exc).__name__})
    return JSONResponse(
        {"code": "unexpected", "message": message_for("unexpected")}, HTTP_SERVER_ERROR
    )


def install_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(DomainError, domain_error)
    app.add_exception_handler(RequestValidationError, invalid_input)
    app.add_exception_handler(Exception, unexpected)
