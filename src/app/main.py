"""Application entry point: `uvicorn app.main:create_app --factory`."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import config, health
from app.api.errors import register_error_handlers
from app.api.middleware import RequestMiddleware
from app.config import Settings, load_settings
from app.db import Database
from app.logs import configure_logging


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    configure_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
        if settings.database_url is None:
            yield
            return
        database = Database(
            settings.database_url.get_secret_value(),
            max_size=settings.database_pool_max_size,
        )
        database.open()  # blocking is fine: nothing is being served yet
        app.state.database = database
        try:
            yield
        finally:
            database.close()

    app = FastAPI(title="OpenSite Assist", lifespan=lifespan)
    app.add_middleware(RequestMiddleware)
    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(config.router)
    return app
