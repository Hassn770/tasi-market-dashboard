"""FastAPI application entry point.

Run locally:   uvicorn main:app --reload
"""

import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse

from api.router import api_router
from core.config import Settings, get_settings
from core.container import Container, build_container
from core.exceptions import (
    CompanyNotFoundError,
    InsufficientHistoryError,
    MarketDataUnavailableError,
)
from core.logging import configure_logging
from seed.seed import seed_companies
from services.refresh import MarketRefresher
from workers.scheduler import PeriodicScheduler

logger = logging.getLogger(__name__)

ContainerFactory = Callable[[Settings], Awaitable[Container]]


def create_app(
    settings: Settings | None = None,
    container_factory: ContainerFactory | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)
    factory = container_factory or build_container

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        container = await factory(settings)
        app.state.container = container
        if settings.seed_on_startup:
            async with container.session_factory() as session:
                await seed_companies(session)
        refresher = MarketRefresher(
            container.market_data,
            container.analytics,
            container.alerts,
            container.cache,
            settings.intraday_sync_seconds,
        )
        scheduler = PeriodicScheduler(refresher.run_once, settings.scanner_interval_seconds)
        if settings.scanner_enabled:
            scheduler.start()
        logger.info("%s ready (db=%s)", settings.app_name, container.engine.dialect.name)
        try:
            yield
        finally:
            await scheduler.stop()
            await container.close()

    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description="Analytics, scoring and volume alerts for the Saudi stock market (TASI).",
        lifespan=lifespan,
    )
    # The full-market overview is a few hundred KB of JSON; gzip cuts it by ~85%.
    app.add_middleware(GZipMiddleware, minimum_size=1024)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["*"],
    )
    app.include_router(api_router, prefix=settings.api_prefix)

    @app.exception_handler(CompanyNotFoundError)
    async def _not_found(_: Request, exc: CompanyNotFoundError) -> JSONResponse:
        return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)})

    @app.exception_handler(MarketDataUnavailableError)
    async def _unavailable(_: Request, exc: MarketDataUnavailableError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, content={"detail": str(exc)}
        )

    @app.exception_handler(InsufficientHistoryError)
    async def _insufficient(_: Request, exc: InsufficientHistoryError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, content={"detail": str(exc)}
        )

    @app.get("/", include_in_schema=False)
    async def root() -> dict[str, str]:
        return {"name": settings.app_name, "docs": "/docs", "api": settings.api_prefix}

    return app


app = create_app()
