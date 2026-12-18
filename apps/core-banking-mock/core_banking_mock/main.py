from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from core_banking_mock.db import check_refund_table, create_engine, session_factory
from core_banking_mock.errors import (
    CoreBankingError,
    MemberNotFound,
    RefundNotFound,
    SimulatedOutage,
    SubAccountNotFound,
)
from core_banking_mock.profiles import masked_profile
from core_banking_mock.refunds import execute_refund, find_refund
from core_banking_mock.schemas import ErrorBody, MemberProfile, RefundCommand, RefundReceipt
from core_banking_mock.settings import get_settings

ERROR_STATUS: dict[type[CoreBankingError], int] = {
    MemberNotFound: 404,
    SubAccountNotFound: 404,
    RefundNotFound: 404,
    SimulatedOutage: 503,
}


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    engine = create_engine(get_settings())
    await check_refund_table(engine)
    app.state.sessions = session_factory(engine)
    yield
    await engine.dispose()


app = FastAPI(title="Core banking mock", lifespan=lifespan)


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


@app.post("/refunds")
async def post_refund(request: Request, command: RefundCommand) -> RefundReceipt:
    return await execute_refund(request.app.state.sessions, command, get_settings().failure_rate)


@app.get("/refunds/{idem_key}")
async def get_refund(request: Request, idem_key: UUID) -> RefundReceipt:
    async with request.app.state.sessions() as session:
        receipt = await find_refund(session, idem_key)
    if receipt is None:
        raise RefundNotFound()
    return receipt
