"""Application entry point: `uvicorn app.main:create_app --factory`."""

import logging

from fastapi import FastAPI

from app.api import health
from app.config import Settings, load_settings


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    logging.basicConfig(format="%(asctime)s %(levelname)s %(name)s %(message)s")
    logging.getLogger("app").setLevel(settings.log_level)

    app = FastAPI(title="OpenSite Assist")
    app.include_router(health.router)
    return app
