from fastapi import APIRouter, Depends
from sqlalchemy import text

from api.deps import get_container
from core.container import Container
from schemas.system import HealthOut
from services.market_hours import is_market_open

router = APIRouter(tags=["system"])


@router.get("/ping", summary="Liveness only (no database or cache calls)")
async def ping() -> dict[str, str]:
    """Cheap liveness probe for platform health checks and keep-alive pings.

    It deliberately touches nothing else, so frequent probes never wake a serverless
    database (Neon suspends after 5 idle minutes and bills the time it is awake).
    """
    return {"status": "ok"}


@router.get("/health", response_model=HealthOut, summary="Service and dependency health")
async def health(container: Container = Depends(get_container)) -> HealthOut:
    try:
        async with container.engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        db_status = "ok"
    except Exception:
        db_status = "error"
    redis_ok = await container.cache.ping()
    return HealthOut(
        status="ok" if db_status == "ok" else "degraded",
        database=db_status,
        database_backend=container.engine.dialect.name,
        redis="ok" if redis_ok else "unavailable",
        market_open=is_market_open(),
        cache_ttl_seconds=container.cache.current_ttl(),
        provider_rate_limited=container.market_data.rate_limited,
        telegram_enabled=container.notifier.enabled,
    )
