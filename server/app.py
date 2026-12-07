"""FastAPI application factory."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.staticfiles import StaticFiles

from server import config, readiness
from server.routes import api, frontend


@asynccontextmanager
async def _lifespan(_app):
    if config.WARMUP_ON_START:
        readiness.start_warm_up_thread()
    yield


def create_app():
    application = FastAPI(title=config.APP_NAME, version=config.APP_VERSION, lifespan=_lifespan)
    application.include_router(api)
    if (config.DIST / "assets").is_dir():
        application.mount("/assets", StaticFiles(directory=str(config.DIST / "assets")), name="assets")
    application.include_router(frontend)
    return application


app = create_app()
