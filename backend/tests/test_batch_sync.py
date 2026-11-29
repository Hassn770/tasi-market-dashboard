from datetime import datetime

import numpy as np
import pandas as pd

from repositories.prices import PriceRepository
from services.market_data import DataSource, split_batch_frame
from services.market_hours import RIYADH_TZ
from services.refresh import latest_settled_close, sync_due
from tests.factories import uptrend


class BatchProvider:
    """Wraps the fake provider with a batch endpoint that records each request."""

    def __init__(self, inner) -> None:
        self.inner = inner
        self.batches: list[list[str]] = []

    async def fetch_history(self, ticker, period):
        return await self.inner.fetch_history(ticker, period)

    async def fetch_fundamentals(self, ticker):
        return await self.inner.fetch_fundamentals(ticker)

    async def fetch_history_batch(self, tickers, period):
        self.batches.append(list(tickers))
        return {t: self.inner.default.copy() for t in tickers if t not in self.inner.fail}


def _yf_download_shape(frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    parts = {t: f.rename(columns=str.title) for t, f in frames.items()}
    return pd.concat(parts, axis=1)


def test_split_batch_frame_maps_each_ticker_and_drops_missing():
    good = uptrend(10)
    missing = good.astype(float) * np.nan
    raw = _yf_download_shape({"2222.SR": good, "9999.SR": missing})
    out = split_batch_frame(raw, ["2222.SR", "9999.SR", "1111.SR"])
    assert len(out["2222.SR"]) == 10
    assert list(out["2222.SR"].columns) == ["open", "high", "low", "close", "volume"]
    assert out["9999.SR"].empty
    assert out["1111.SR"].empty


async def test_sync_all_batches_requests(container, provider):
    md = container.market_data
    batch = BatchProvider(provider)
    md._provider = batch
    md._settings.sync_batch_size = 8
    md._settings.sync_batch_pause_seconds = 0
    provider.fail.add("2222.SR")
    synced = await md.sync_all()
    assert all(len(b) <= 8 for b in batch.batches)
    assert len(batch.batches) == -(-len(synced) // 8)
    assert synced["2222.SR"] == 0
    assert sum(1 for v in synced.values() if v > 0) == len(synced) - 1
    assert provider.calls == []  # no per-ticker requests


async def test_cache_miss_reads_database_not_provider(container, provider):
    md = container.market_data
    await md.get_history("1120.SR", force_refresh=True)
    await container.cache.delete_pattern("ohlcv:*")
    calls = len(provider.calls)
    result = await md.get_history("1120.SR")
    assert result.source is DataSource.DATABASE
    assert len(provider.calls) == calls


async def test_load_frames_returns_one_frame_per_ticker(container):
    await container.market_data.sync_all()
    async with container.session_factory() as session:
        frames = await PriceRepository(session).load_frames(["2222.SR", "1120.SR", "0000.SR"])
    assert set(frames) == {"2222.SR", "1120.SR"}
    assert frames["2222.SR"].index.is_monotonic_increasing
    assert frames["2222.SR"]["volume"].dtype == "int64"


async def test_overview_is_built_from_stored_history(container, provider):
    await container.market_data.sync_all()
    await container.cache.delete_pattern("*")
    calls = len(provider.calls)
    overview = await container.analytics.overview()
    assert overview["count"] > 0
    assert all(i["data_source"] == "database" for i in overview["items"])
    assert len([c for c in provider.calls[calls:] if not c.startswith("fundamentals:")]) == 0


def _riyadh(*args: int) -> datetime:
    return datetime(*args, tzinfo=RIYADH_TZ)


def test_latest_settled_close_skips_weekend():
    # Saturday 2026-11-28 -> Thursday 2026-11-26 close + settle
    assert latest_settled_close(_riyadh(2026, 11, 28, 12)) == _riyadh(2026, 11, 26, 15, 30)
    # Sunday before the close -> still Thursday
    assert latest_settled_close(_riyadh(2026, 11, 29, 11)) == _riyadh(2026, 11, 26, 15, 30)
    # Sunday evening -> Sunday close
    assert latest_settled_close(_riyadh(2026, 11, 29, 21)) == _riyadh(2026, 11, 29, 15, 30)


def test_sync_due_rules():
    assert sync_due(None, _riyadh(2026, 11, 28, 12), 900)
    # off hours: synced after the last close -> not due
    assert not sync_due(_riyadh(2026, 11, 29, 16), _riyadh(2026, 11, 29, 21), 900)
    # off hours: last sync before today's close -> due
    assert sync_due(_riyadh(2026, 11, 29, 14), _riyadh(2026, 11, 29, 21), 900)
    # market open: due once the interval has passed
    assert not sync_due(_riyadh(2026, 11, 30, 11, 0), _riyadh(2026, 11, 30, 11, 5), 900)
    assert sync_due(_riyadh(2026, 11, 30, 11, 0), _riyadh(2026, 11, 30, 11, 15), 900)


def test_universe_file_is_valid():
    from seed.companies import COMPANIES, SECTORS, load_universe

    assert load_universe() == COMPANIES
    assert all(c["ticker"].endswith(".SR") and c["ticker"][:4].isdigit() for c in COMPANIES)
    assert all(c["sector_en"] in SECTORS and c["name_ar"] and c["name_en"] for c in COMPANIES)
