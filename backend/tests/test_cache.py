from datetime import datetime

import fakeredis
import pandas as pd

from services.cache import RedisCache
from services.market_hours import RIYADH_TZ
from tests.factories import uptrend


async def test_frame_roundtrip_and_ttl():
    client = fakeredis.FakeAsyncRedis()
    trading = datetime(2026, 11, 30, 11, 0, tzinfo=RIYADH_TZ)
    cache = RedisCache(client, trading_ttl=300, off_hours_ttl=3600, clock=lambda: trading)
    frame = uptrend(60)
    await cache.set_frame("ohlcv:TEST", frame)
    loaded = await cache.get_frame("ohlcv:TEST")
    pd.testing.assert_frame_equal(loaded, frame, check_freq=False, check_dtype=False)
    assert 0 < await client.ttl("tasi:ohlcv:TEST") <= 300


async def test_off_hours_ttl():
    client = fakeredis.FakeAsyncRedis()
    friday = datetime(2026, 11, 27, 11, 0, tzinfo=RIYADH_TZ)
    cache = RedisCache(client, trading_ttl=300, off_hours_ttl=3600, clock=lambda: friday)
    await cache.set_json("k", {"a": 1})
    assert await cache.get_json("k") == {"a": 1}
    assert 300 < await client.ttl("tasi:k") <= 3600


async def test_delete_pattern():
    cache = RedisCache(fakeredis.FakeAsyncRedis(), 300, 3600)
    await cache.set_json("analysis:A", 1)
    await cache.set_json("analysis:B", 2)
    await cache.set_json("other", 3)
    assert await cache.delete_pattern("analysis:*") == 2
    assert await cache.get_json("other") == 3


async def test_redis_outage_degrades_to_miss():
    class Broken(fakeredis.FakeAsyncRedis):
        async def get(self, *a, **k):
            raise ConnectionError("down")

        async def set(self, *a, **k):
            raise ConnectionError("down")

    cache = RedisCache(Broken(), 300, 3600)
    await cache.set_json("k", 1)
    assert await cache.get_json("k") is None
