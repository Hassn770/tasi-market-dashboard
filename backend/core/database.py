"""Async SQLAlchemy engine with automatic PostgreSQL -> SQLite fallback."""

import asyncio
import logging
from collections.abc import AsyncIterator

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from core.config import Settings
from models.base import Base

logger = logging.getLogger(__name__)


def _build_engine(url: str) -> AsyncEngine:
    if url.startswith("sqlite"):
        engine = create_async_engine(url, connect_args={"check_same_thread": False})

        @event.listens_for(engine.sync_engine, "connect")
        def _sqlite_pragmas(dbapi_connection, _record) -> None:  # type: ignore[no-untyped-def]
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        return engine
    return create_async_engine(url, pool_pre_ping=True, pool_size=10, max_overflow=10)


async def _can_connect(engine: AsyncEngine, wait_seconds: float) -> bool:
    try:
        async with asyncio.timeout(wait_seconds):
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
        return True
    except Exception as exc:
        logger.warning("Primary database unreachable (%s)", exc.__class__.__name__)
        return False


async def create_engine_with_fallback(settings: Settings) -> AsyncEngine:
    """Use PostgreSQL when configured and reachable, otherwise fall back to SQLite."""
    if settings.uses_postgres:
        engine = _build_engine(settings.database_url)
        if await _can_connect(engine, settings.database_connect_timeout_seconds):
            logger.info("Connected to PostgreSQL")
            return engine
        await engine.dispose()
        logger.warning("Falling back to SQLite at %s", settings.sqlite_url)
    elif settings.database_url:
        engine = _build_engine(settings.database_url)
        logger.info("Using database %s", engine.url.render_as_string(hide_password=True))
        return engine

    return _build_engine(settings.sqlite_url)


async def init_models(engine: AsyncEngine) -> None:
    """Create all tables if they do not yet exist."""
    import models  # noqa: F401 - registers every model on Base.metadata

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


def make_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False, autoflush=False)


async def session_scope(factory: async_sessionmaker[AsyncSession]) -> AsyncIterator[AsyncSession]:
    """Yield a session that commits on success and rolls back on error."""
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
