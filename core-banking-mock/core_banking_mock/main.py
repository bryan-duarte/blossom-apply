from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from core_banking_mock.errors import CoreBankingError, MemberNotFound
from core_banking_mock.profiles import masked_profile
from core_banking_mock.schemas import ErrorBody, MemberProfile

app = FastAPI(title="Core banking mock")

ERROR_STATUS: dict[type[CoreBankingError], int] = {MemberNotFound: 404}


@app.exception_handler(CoreBankingError)
async def core_banking_error(_: Request, exc: CoreBankingError) -> JSONResponse:
    body = ErrorBody(code=exc.code).model_dump()
    return JSONResponse(body, status_code=ERROR_STATUS.get(type(exc), 500))


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/members/{member_id}/profile")
async def member_profile(member_id: int) -> MemberProfile:
    return masked_profile(member_id)
