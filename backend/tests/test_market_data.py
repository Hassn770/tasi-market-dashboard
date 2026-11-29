import pytest

from core.exceptions import MarketDataUnavailableError
from services.market_data import DataSource, normalize_ohlcv, quote_from_frame
from tests.factories import uptrend


async def test_live_fetch_persists_and_caches(container, provider):
    md = container.market_data
    first = await md.get_history("2222.SR", force_refresh=True)
    assert first.source is DataSource.LIVE
    second = await md.get_history("2222.SR")
    assert second.source is DataSource.CACHE
    assert provider.calls.count("2222.SR") == 1


async def test_falls_back_to_database_when_provider_fails(container, provider):
    md = container.market_data
    await md.get_history("1120.SR", force_refresh=True)  # stores history in DB
    provider.fail.add("1120.SR")
    result = await md.get_history("1120.SR", force_refresh=True)
    assert result.source is DataSource.DATABASE
    assert len(result.frame) == len(provider.default)


async def test_rate_limit_triggers_cooldown(container, provider):
    md = container.market_data
    await md.get_history("7010.SR", force_refresh=True)
    provider.rate_limited = True
    result = await md.get_history("7010.SR", force_refresh=True)
    assert result.source is DataSource.DATABASE
    assert md.rate_limited
    calls_before = len(provider.calls)
    with pytest.raises(MarketDataUnavailableError):
        await md.get_history("2010.SR", force_refresh=True)  # no DB data, provider paused
    assert len(provider.calls) == calls_before  # provider not called during cooldown


async def test_unavailable_when_no_source_has_data(container, provider):
    provider.fail.add("4190.SR")
    with pytest.raises(MarketDataUnavailableError):
        await container.market_data.get_history("4190.SR", force_refresh=True)


async def test_sync_all_covers_index_and_companies(container, provider, small_universe):
    synced = await container.market_data.sync_all()
    assert "^TASI.SR" in synced
    assert len(synced) == len(small_universe)
    assert all(v > 0 for v in synced.values())


def test_normalize_handles_yfinance_shape():
    raw = uptrend(10).rename(columns=str.title)
    raw.index = raw.index.tz_localize("Asia/Riyadh")
    raw["Dividends"] = 0.0
    out = normalize_ohlcv(raw)
    assert list(out.columns) == ["open", "high", "low", "close", "volume"]
    assert out.index.tz is None


def test_quote_from_frame():
    frame = uptrend(5)
    q = quote_from_frame("X", frame)
    assert q.price == pytest.approx(frame["close"].iloc[-1], abs=1e-4)
    expected = (frame["close"].iloc[-1] / frame["close"].iloc[-2] - 1) * 100
    assert q.change_pct == pytest.approx(expected, abs=1e-3)


async def test_short_live_response_is_merged_with_stored_history(container, provider):
    md = container.market_data
    full = await md.get_history("^TASI.SR", force_refresh=True)
    provider.frames["^TASI.SR"] = provider.default.tail(1)  # provider returns 1 session only
    result = await md.get_history("^TASI.SR", force_refresh=True)
    assert result.source is DataSource.LIVE
    assert len(result.frame) == len(full.frame)


async def test_single_session_still_produces_a_quote(client, provider):
    provider.frames["^TASI.SR"] = uptrend(1)
    body = (await client.get("/api/v1/market/index")).json()
    assert body["quote"]["price"] > 0
    assert body["quote"]["change_pct"] is None
    assert 1 <= body["score"]["score"] <= 10


async def test_single_session_uses_provider_previous_close(client, provider):
    frame = uptrend(1)
    frame["close"] = 9923.65
    provider.frames["^TASI.SR"] = frame
    provider.previous_close["^TASI.SR"] = 9913.98
    body = (await client.get("/api/v1/stocks/%5ETASI.SR")).json()
    assert body["quote"]["previous_close"] == 9913.98
    assert body["quote"]["change"] == 9.67
    assert body["quote"]["change_pct"] == round(9.67 / 9913.98 * 100, 4)
    assert body["fundamentals"]["fifty_two_week_high"] == 13949.13
    assert body["fundamentals"]["fifty_two_week_low"] == 9903.61
