from datetime import datetime

import services.refresh as refresh
from services.market_hours import RIYADH_TZ


async def test_ping_is_cheap(client):
    r = await client.get("/api/v1/ping")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


class _Counter:
    def __init__(self, sync_result=None):
        self.calls = 0
        self._sync_result = sync_result or {}

    async def sync_all(self):
        self.calls += 1
        return self._sync_result

    async def overview(self):
        self.calls += 1

    async def scan(self):
        self.calls += 1


class _MemCache:
    def __init__(self):
        self.data = {}

    async def get_json(self, key):
        return self.data.get(key)

    async def set_json(self, key, value, ttl=None):
        self.data[key] = value


async def test_idle_pass_skips_database_after_warmup(monkeypatch):
    # Friday evening: market closed and the last close is already synced.
    moment = datetime(2026, 11, 27, 20, 0, tzinfo=RIYADH_TZ)
    monkeypatch.setattr(refresh, "now_riyadh", lambda: moment)
    cache = _MemCache()
    cache.data[refresh.LAST_SYNC_KEY] = moment.isoformat()
    md, analytics, alerts = _Counter(), _Counter(), _Counter()
    r = refresh.MarketRefresher(md, analytics, alerts, cache, interval_seconds=1800)

    assert await r.run_once() is True  # first pass warms the cache
    assert (analytics.calls, alerts.calls) == (1, 1)
    assert await r.run_once() is False  # nothing new: no DB work
    assert (md.calls, analytics.calls, alerts.calls) == (0, 1, 1)


async def test_new_data_recomputes(monkeypatch):
    moment = datetime(2026, 11, 30, 11, 0, tzinfo=RIYADH_TZ)  # Monday, market open
    monkeypatch.setattr(refresh, "now_riyadh", lambda: moment)
    md = _Counter({"2222.SR": 3})
    analytics, alerts = _Counter(), _Counter()
    r = refresh.MarketRefresher(md, analytics, alerts, _MemCache(), interval_seconds=1800)
    r._warmed = True
    assert await r.run_once() is True
    assert (md.calls, analytics.calls, alerts.calls) == (1, 1, 1)
