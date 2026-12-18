from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from blossom.api import health
from blossom.api.errors import install_error_handlers
from blossom.core.logging import configure_logging
from blossom.core.settings import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    app = FastAPI(title="Blossom refund review")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    install_error_handlers(app)
    app.include_router(health.router)
    return app


app = create_app()
