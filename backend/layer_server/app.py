"""Application factory: the layer server API at ``/api`` plus Terracotta at ``/tc``."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

import httpx
from a2wsgi import WSGIMiddleware
from fastapi import FastAPI
from starlette.concurrency import run_in_threadpool
from terracotta.server.flask_api import create_app as create_terracotta_app

from . import __version__, catalog, netguard, seeding, terracotta_store
from .api import router
from .config import Settings, get_settings
from .db import make_engine, make_sessionmaker
from .tiles import TileService

log = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    driver = terracotta_store.configure(settings.terracotta_db, settings.terracotta_keys)
    engine = make_engine(settings.catalog_url)
    sessions = make_sessionmaker(engine)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        transport = netguard.GuardedTransport() if settings.block_private_networks else None
        async with httpx.AsyncClient(
            headers={"User-Agent": f"layer-server/{__version__}"}, transport=transport
        ) as http:
            app.state.http = http
            app.state.tiles = TileService(settings, http)
            if settings.load_seeds:
                report = await seeding.load_seeds(
                    settings.seeds_file,
                    sessions,
                    driver,
                    http,
                    timeout=settings.http_timeout,
                    max_shape=settings.metadata_max_shape,
                )
                log.info(
                    "Seeds: loaded %s, already present %s, failed %s",
                    report.loaded,
                    report.skipped,
                    list(report.failed),
                )
            else:

                def _sync() -> None:
                    with sessions.begin() as session:
                        catalog.sync_terracotta(session, driver)

                await run_in_threadpool(_sync)
            try:
                yield
            finally:
                app.state.tiles.close()

    app = FastAPI(
        title="Layer Studio layer server",
        version=__version__,
        lifespan=lifespan,
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
    )
    app.state.settings = settings
    app.state.sessions = sessions
    app.state.terracotta = driver
    app.include_router(router, prefix="/api")
    # Terracotta's own Flask app, unmodified, for its native endpoints (/tc/datasets, tiles, ...).
    app.mount("/tc", WSGIMiddleware(create_terracotta_app()))
    return app
