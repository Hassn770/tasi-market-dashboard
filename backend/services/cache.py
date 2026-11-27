"""Redis cache with market-hours-aware TTLs and graceful degradation.

If Redis is down the application keeps serving (slower) instead of failing:
every cache error is logged and treated as a cache miss.
"""

import json
import logging
from collections.abc import Awaitable, Callable
from datetime import datetime
from io import StringIO
from typing import Any, Protocol

import pandas as pd
from redis.asyncio import Redis
from redis.exceptions import RedisError

from services.market_hours import cache_ttl

logger = logging.getLogger(__name__)

KEY_PREFIX = "tasi:"


class Cache(Protocol):
    async def get_json(self, key: str) -> Any | None: ...
    async def set_json(self, key: str, value: Any, ttl: int | None = None) -> None: ...
    async def get_frame(self, key: str) -> pd.DataFrame | None: ...
    async def set_frame(self, key: str, frame: pd.DataFrame, ttl: int | None = None) -> None: ...
    async def delete_pattern(self, pattern: str) -> int: ...
    async def ping(self) -> bool: ...
    def current_ttl(self) -> int: ...


def _json_default(value: Any) -> Any:
    if isinstance(value, datetime | pd.Timestamp):
        return value.isoformat()
    if hasattr(value, "isoformat"):
        return value.isoformat()
    if hasattr(value, "item"):  # numpy scalars
        return value.item()
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


class RedisCache:
    def __init__(
        self,
        client: Redis,
        trading_ttl: int,
        off_hours_ttl: int,
        clock: Callable[[], datetime | None] = lambda: None,
    ) -> None:
        self._client = client
        self._trading_ttl = trading_ttl
        self._off_hours_ttl = off_hours_ttl
        self._clock = clock

    def current_ttl(self) -> int:
        return cache_ttl(self._trading_ttl, self._off_hours_ttl, self._clock())

    async def _safe(self, op: Callable[[], Awaitable[Any]], default: Any) -> Any:
        try:
            return await op()
        except (RedisError, OSError) as exc:
            logger.warning("Redis unavailable, bypassing cache: %s", exc)
            return default

    async def get_json(self, key: str) -> Any | None:
        raw = await self._safe(lambda: self._client.get(KEY_PREFIX + key), None)
        return None if raw is None else json.loads(raw)

    async def set_json(self, key: str, value: Any, ttl: int | None = None) -> None:
        payload = json.dumps(value, default=_json_default)
        await self._safe(
            lambda: self._client.set(KEY_PREFIX + key, payload, ex=ttl or self.current_ttl()), None
        )

    async def get_frame(self, key: str) -> pd.DataFrame | None:
        raw = await self._safe(lambda: self._client.get(KEY_PREFIX + key), None)
        if raw is None:
            return None
        text = raw.decode() if isinstance(raw, bytes) else raw
        frame = pd.read_json(StringIO(text), orient="split")
        frame.index = pd.DatetimeIndex(frame.index, name="date")
        return frame

    async def set_frame(self, key: str, frame: pd.DataFrame, ttl: int | None = None) -> None:
        payload = frame.to_json(orient="split", date_format="iso")
        await self._safe(
            lambda: self._client.set(KEY_PREFIX + key, payload, ex=ttl or self.current_ttl()), None
        )

    async def delete_pattern(self, pattern: str) -> int:
        async def _delete() -> int:
            deleted = 0
            async for key in self._client.scan_iter(match=KEY_PREFIX + pattern):
                deleted += await self._client.delete(key)
            return deleted

        return await self._safe(_delete, 0)

    async def ping(self) -> bool:
        return bool(await self._safe(self._client.ping, False))

    async def close(self) -> None:
        await self._safe(self._client.aclose, None)


class NullCache:
    """No-op cache used by scripts and when caching is intentionally disabled."""

    def current_ttl(self) -> int:
        return 0

    async def get_json(self, key: str) -> Any | None:
        return None

    async def set_json(self, key: str, value: Any, ttl: int | None = None) -> None:
        return None

    async def get_frame(self, key: str) -> pd.DataFrame | None:
        return None

    async def set_frame(self, key: str, frame: pd.DataFrame, ttl: int | None = None) -> None:
        return None

    async def delete_pattern(self, pattern: str) -> int:
        return 0

    async def ping(self) -> bool:
        return False
