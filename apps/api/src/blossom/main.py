import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from blossom.api import cases, decisions, health, member, policies, runs, staff
from blossom.api.errors import install_error_handlers
from blossom.api.rate_limit import limiter, too_many_requests
from blossom.api.request_context import RequestContextMiddleware
from blossom.container import Container, build_container
from blossom.core.logging import configure_logging, get_logger
from blossom.core.settings import get_settings

REAPER_INTERVAL_S = 30

logger = get_logger(__name__)


async def reap_stale_runs_forever(container: Container) -> None:
    while True:
        try:
            await container.investigation.reap_stale_runs()
        except Exception:
            logger.exception("reaper_failed")
        await asyncio.sleep(REAPER_INTERVAL_S)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    container = await build_container(get_settings())
    app.state.container = container
    background_tasks = [
        asyncio.create_task(container.intake.process_waiting()),
        asyncio.create_task(reap_stale_runs_forever(container)),
    ]
    try:
        yield
    finally:
        for task in background_tasks:
            task.cancel()
        await container.close()


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    app = FastAPI(title="Blossom refund review", lifespan=lifespan)
    app.state.limiter = limiter
    app.add_middleware(SlowAPIMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )
    app.add_middleware(RequestContextMiddleware)
    install_error_handlers(app)
    app.add_exception_handler(RateLimitExceeded, too_many_requests)
    app.include_router(health.router)
    app.include_router(member.router)
    app.include_router(cases.router)
    app.include_router(policies.router)
    app.include_router(runs.router)
    app.include_router(decisions.router)
    app.include_router(staff.router)
    return app


app = create_app()
