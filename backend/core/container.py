"""Composition root: builds and owns every long-lived service."""

from dataclasses import dataclass

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from core.config import Settings
from core.database import create_engine_with_fallback, init_models, make_session_factory
from services.alerts import AlertService
from services.analytics import AnalyticsService
from services.cache import RedisCache
from services.market_data import MarketDataService, PriceProvider, YFinanceProvider
from services.notifier import Notifier, NullNotifier, TelegramNotifier


@dataclass
class Container:
    settings: Settings
    engine: AsyncEngine
    session_factory: async_sessionmaker[AsyncSession]
    cache: RedisCache
    market_data: MarketDataService
    analytics: AnalyticsService
    alerts: AlertService
    notifier: Notifier

    async def close(self) -> None:
        await self.cache.close()
        close = getattr(self.notifier, "close", None)
        if close is not None:
            await close()
        await self.engine.dispose()


async def build_container(
    settings: Settings,
    *,
    provider: PriceProvider | None = None,
    redis_client: Redis | None = None,
    notifier: Notifier | None = None,
) -> Container:
    engine = await create_engine_with_fallback(settings)
    await init_models(engine)
    session_factory = make_session_factory(engine)

    cache = RedisCache(
        redis_client
        or Redis.from_url(settings.redis_url, socket_connect_timeout=2, socket_timeout=2),
        trading_ttl=settings.cache_ttl_trading_seconds,
        off_hours_ttl=settings.cache_ttl_off_hours_seconds,
    )
    if notifier is None:
        notifier = (
            TelegramNotifier(settings.telegram_bot_token, settings.telegram_chat_id)  # type: ignore[arg-type]
            if settings.telegram_enabled
            else NullNotifier()
        )

    market_data = MarketDataService(
        settings, provider or YFinanceProvider(), cache, session_factory
    )
    analytics = AnalyticsService(settings, market_data, cache, session_factory)
    alerts = AlertService(settings, market_data, analytics, notifier, session_factory)
    return Container(
        settings, engine, session_factory, cache, market_data, analytics, alerts, notifier
    )
