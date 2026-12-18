import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from blossom.api import (
    advanced,
    cases,
    decisions,
    health,
    member,
    policies,
    runs,
    session,
    staff,
)
from blossom.api.errors import install_error_handlers
from blossom.api.rate_limit import limiter, too_many_requests
from blossom.api.request_context import RequestContextMiddleware
from blossom.container import Container, build_container
from blossom.core.logging import configure_logging, get_logger
from blossom.core.settings import get_demo_settings, get_settings

REAPER_INTERVAL_S = 30
# Every JSON body is small; the document upload sets its own, larger limit.
MAX_BODY_BYTES = 256 * 1024
EMBEDDING_BACKFILL_INTERVAL_S = 300
EVAL_DRAFT_IDLE_INTERVAL_S = 5

logger = get_logger(__name__)


async def reap_stale_runs_forever(container: Container) -> None:
    while True:
        try:
            await container.investigation.reap_stale_runs()
        except Exception:
            logger.exception("reaper_failed")
        await asyncio.sleep(REAPER_INTERVAL_S)


async def backfill_embeddings_forever(container: Container) -> None:
    while True:
        try:
            completed = await container.policies.backfill_embeddings()
            if completed:
                logger.info("embeddings_backfilled", extra={"chunks": completed})
        except Exception:
            logger.exception("embedding_backfill_failed")
        await asyncio.sleep(EMBEDDING_BACKFILL_INTERVAL_S)


async def draft_eval_candidates_forever(container: Container) -> None:
    """A queued eval candidate gets its golden fields here, so staff never wait on the model."""
    while True:
        drafted = False
        try:
            drafted = await container.eval_feedback.draft_next()
        except Exception:
            logger.exception("eval_draft_cycle_failed")
        if not drafted:
            await asyncio.sleep(EVAL_DRAFT_IDLE_INTERVAL_S)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    container = await build_container(get_settings())
    app.state.container = container
    background_tasks = [
        asyncio.create_task(container.intake.process_waiting()),
        asyncio.create_task(reap_stale_runs_forever(container)),
        asyncio.create_task(backfill_embeddings_forever(container)),
        asyncio.create_task(draft_eval_candidates_forever(container)),
    ]
    try:
        yield
    finally:
        for task in background_tasks:
            task.cancel()
        await container.close()


def create_app() -> FastAPI:
    settings = get_settings()
    get_demo_settings()  # Stop at start when the demo sign-in is not set up.
    configure_logging(settings.log_level)
    app = FastAPI(title="Blossom refund review", lifespan=lifespan, max_body_size=MAX_BODY_BYTES)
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
    app.include_router(session.router)
    app.include_router(runs.stream_router)
    signed_in = [Depends(session.require_demo_session)]
    for router in (
        member.router,
        cases.router,
        policies.router,
        runs.router,
        decisions.router,
        staff.router,
        advanced.router,
    ):
        app.include_router(router, dependencies=signed_in)
    return app


app = create_app()
