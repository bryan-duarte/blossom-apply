import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from blossom.api import cases, health, member, policies, runs
from blossom.api.errors import install_error_handlers
from blossom.api.rate_limit import limiter, too_many_requests
from blossom.container import build_container
from blossom.core.logging import configure_logging
from blossom.core.settings import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    container = await build_container(get_settings())
    app.state.container = container
    waiting_intake = asyncio.create_task(container.intake.process_waiting())
    try:
        yield
    finally:
        waiting_intake.cancel()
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
    )
    install_error_handlers(app)
    app.add_exception_handler(RateLimitExceeded, too_many_requests)
    app.include_router(health.router)
    app.include_router(member.router)
    app.include_router(cases.router)
    app.include_router(policies.router)
    app.include_router(runs.router)
    return app


app = create_app()
