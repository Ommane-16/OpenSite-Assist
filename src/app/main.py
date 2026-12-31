"""Application entry point: `uvicorn app.main:create_app --factory`."""

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import health
from app.config import Settings, load_settings
from app.db import Database


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    logging.basicConfig(format="%(asctime)s %(levelname)s %(name)s %(message)s")
    logging.getLogger("app").setLevel(settings.log_level)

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
    app.include_router(health.router)
    return app
