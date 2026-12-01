"""Periodic market refresh: batch price sync, warm the overview cache, then scan alerts.

Yahoo is only called from here (and from the manual sync endpoint). Page requests read
the cache or the database, so traffic never turns into per-ticker provider calls.
"""

import logging
from datetime import datetime, timedelta

from services.alerts import AlertService
from services.analytics import AnalyticsService
from services.cache import Cache
from services.market_data import MarketDataService
from services.market_hours import (
    RIYADH_TZ,
    SESSION_CLOSE,
    TRADING_WEEKDAYS,
    is_market_open,
    now_riyadh,
)

logger = logging.getLogger(__name__)

LAST_SYNC_KEY = "sync:last"
# Yahoo publishes the closing bar a little after the 15:00 close (plus the closing auction).
CLOSE_SETTLE = timedelta(minutes=30)


def latest_settled_close(moment: datetime) -> datetime:
    """Most recent trading-day close (plus settle time) at or before `moment`."""
    current = moment.astimezone(RIYADH_TZ)
    for back in range(8):
        day = (current - timedelta(days=back)).date()
        close = datetime.combine(day, SESSION_CLOSE, tzinfo=RIYADH_TZ) + CLOSE_SETTLE
        if close.weekday() in TRADING_WEEKDAYS and close <= current:
            return close
    return current - timedelta(days=7)


def sync_due(last: datetime | None, moment: datetime, interval_seconds: int) -> bool:
    """Sync on first run, every interval while the market is open, and once after each close."""
    if last is None:
        return True
    if is_market_open(moment):
        return moment - last >= timedelta(seconds=max(interval_seconds - 30, 0))
    return last < latest_settled_close(moment)


class MarketRefresher:
    def __init__(
        self,
        market_data: MarketDataService,
        analytics: AnalyticsService,
        alerts: AlertService,
        cache: Cache,
        interval_seconds: int,
    ) -> None:
        self._market_data = market_data
        self._analytics = analytics
        self._alerts = alerts
        self._cache = cache
        self._interval = interval_seconds
        self._last_sync: datetime | None = None
        self._warmed = False

    async def _get_last_sync(self) -> datetime | None:
        stored = await self._cache.get_json(LAST_SYNC_KEY)
        if isinstance(stored, str):
            try:
                return datetime.fromisoformat(stored)
            except ValueError:
                pass
        return self._last_sync

    async def run_once(self) -> bool:
        """Run one refresh pass. Returns True when the overview and alerts were recomputed.

        Outside market hours there is usually nothing new to sync. Once the cache has been
        warmed in this process, those idle passes skip the database entirely so Neon can
        scale to zero instead of waking every 15 minutes.
        """
        moment = now_riyadh()
        synced = False
        if sync_due(await self._get_last_sync(), moment, self._interval):
            results = await self._market_data.sync_all()
            if any(v > 0 for v in results.values()):
                synced = True
                self._last_sync = moment
                await self._cache.set_json(LAST_SYNC_KEY, moment.isoformat(), ttl=7 * 24 * 3600)
        if not synced and self._warmed:
            return False
        await self._analytics.overview()  # recompute once so visitors hit a warm cache
        await self._alerts.scan()
        self._warmed = True
        return True
