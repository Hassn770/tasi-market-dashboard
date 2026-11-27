"""Tadawul trading-session helpers (Sun-Thu, 10:00-15:00 Asia/Riyadh)."""

from datetime import UTC, datetime, time
from zoneinfo import ZoneInfo

RIYADH_TZ = ZoneInfo("Asia/Riyadh")
SESSION_OPEN = time(10, 0)
SESSION_CLOSE = time(15, 0)
# Python weekday(): Monday=0 ... Sunday=6. Tadawul trades Sunday to Thursday.
TRADING_WEEKDAYS = frozenset({6, 0, 1, 2, 3})


def now_riyadh() -> datetime:
    return datetime.now(UTC).astimezone(RIYADH_TZ)


def is_market_open(moment: datetime | None = None) -> bool:
    """True when `moment` (default: now) falls inside the Tadawul continuous session."""
    current = (moment or datetime.now(UTC)).astimezone(RIYADH_TZ)
    if current.weekday() not in TRADING_WEEKDAYS:
        return False
    return SESSION_OPEN <= current.time() < SESSION_CLOSE


def cache_ttl(trading_ttl: int, off_hours_ttl: int, moment: datetime | None = None) -> int:
    """Short TTL while prices move, long TTL when the market is closed."""
    return trading_ttl if is_market_open(moment) else off_hours_ttl
