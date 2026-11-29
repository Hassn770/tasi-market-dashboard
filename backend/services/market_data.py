"""Market data pipeline: yfinance -> PostgreSQL/SQLite -> Redis.

Read path for a ticker's daily history:

1. Redis (TTL 5 min during Tadawul hours, 1 h otherwise)
2. yfinance live download, persisted to the database on success
3. Database fallback when yfinance fails, returns nothing, or is rate limited
   (after a rate-limit response, live calls are paused for a cool-down period)
"""

import asyncio
import logging
import time
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import Any, Protocol

import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from core.config import Settings
from core.exceptions import MarketDataUnavailableError, ProviderRateLimitedError
from repositories.companies import CompanyRepository
from repositories.prices import PriceRepository
from services.cache import Cache
from services.indicators import OHLCV_COLUMNS

logger = logging.getLogger(__name__)


class DataSource(StrEnum):
    CACHE = "cache"
    LIVE = "live"
    DATABASE = "database"


@dataclass(frozen=True, slots=True)
class HistoryResult:
    ticker: str
    frame: pd.DataFrame
    source: DataSource


@dataclass(frozen=True, slots=True)
class Quote:
    ticker: str
    price: float
    previous_close: float | None
    change: float | None
    change_pct: float | None
    open: float
    high: float
    low: float
    volume: int
    as_of: date


class PriceProvider(Protocol):
    async def fetch_history(self, ticker: str, period: str) -> pd.DataFrame:
        """Return a daily OHLCV frame (lower-case columns, DatetimeIndex) or raise."""
        ...

    async def fetch_fundamentals(self, ticker: str) -> dict[str, Any]:
        """Return valuation fields (see `FUNDAMENTAL_FIELDS`) or raise."""
        ...


# Normalised fundamentals key -> yfinance `Ticker.info` key.
FUNDAMENTAL_FIELDS: dict[str, str] = {
    "market_cap": "marketCap",
    "pe_ratio": "trailingPE",
    "forward_pe": "forwardPE",
    "price_to_book": "priceToBook",
    "dividend_yield": "dividendYield",
    "eps": "trailingEps",
    "beta": "beta",
    "currency": "currency",
    "previous_close": "regularMarketPreviousClose",
    "provider_52w_high": "fiftyTwoWeekHigh",
    "provider_52w_low": "fiftyTwoWeekLow",
}

TRADING_DAYS_PER_YEAR = 252


def normalize_ohlcv(raw: pd.DataFrame) -> pd.DataFrame:
    """Normalise a provider frame to lower-case OHLCV columns on a tz-naive date index."""
    if raw is None or raw.empty:
        return pd.DataFrame(columns=list(OHLCV_COLUMNS), index=pd.DatetimeIndex([], name="date"))
    frame = raw.copy()
    if isinstance(frame.columns, pd.MultiIndex):
        frame.columns = frame.columns.get_level_values(0)
    frame.columns = [str(c).strip().lower() for c in frame.columns]
    frame = frame[list(OHLCV_COLUMNS)]
    index = pd.DatetimeIndex(frame.index)
    if index.tz is not None:
        index = index.tz_localize(None)
    frame.index = index.normalize().rename("date")
    frame = frame[~frame.index.duplicated(keep="last")].sort_index()
    frame = frame.dropna(subset=["close"])
    frame["volume"] = frame["volume"].fillna(0).astype("int64")
    for col in ("open", "high", "low"):
        frame[col] = frame[col].fillna(frame["close"])
    return frame.astype({"open": float, "high": float, "low": float, "close": float})


class YFinanceProvider:
    """Thin async adapter over the blocking yfinance client."""

    async def fetch_history(self, ticker: str, period: str) -> pd.DataFrame:
        return await asyncio.to_thread(self._fetch_sync, ticker, period)

    @staticmethod
    def _fetch_sync(ticker: str, period: str) -> pd.DataFrame:
        import yfinance as yf
        from yfinance.exceptions import YFRateLimitError

        try:
            raw = yf.Ticker(ticker).history(
                period=period, interval="1d", auto_adjust=False, actions=False, raise_errors=True
            )
        except YFRateLimitError as exc:
            raise ProviderRateLimitedError(str(exc)) from exc
        return normalize_ohlcv(raw)

    async def fetch_history_batch(self, tickers: list[str], period: str) -> dict[str, pd.DataFrame]:
        """Download many tickers in one Yahoo request (far fewer calls than one per ticker)."""
        return await asyncio.to_thread(self._fetch_batch_sync, tickers, period)

    @staticmethod
    def _fetch_batch_sync(tickers: list[str], period: str) -> dict[str, pd.DataFrame]:
        import yfinance as yf
        from yfinance.exceptions import YFRateLimitError

        try:
            raw = yf.download(
                tickers,
                period=period,
                interval="1d",
                group_by="ticker",
                auto_adjust=False,
                actions=False,
                threads=False,
                progress=False,
            )
        except YFRateLimitError as exc:
            raise ProviderRateLimitedError(str(exc)) from exc
        return split_batch_frame(raw, tickers)

    async def fetch_fundamentals(self, ticker: str) -> dict[str, Any]:
        return await asyncio.to_thread(self._fundamentals_sync, ticker)

    @staticmethod
    def _fundamentals_sync(ticker: str) -> dict[str, Any]:
        import yfinance as yf
        from yfinance.exceptions import YFRateLimitError

        try:
            info = yf.Ticker(ticker).info or {}
        except YFRateLimitError as exc:
            raise ProviderRateLimitedError(str(exc)) from exc
        return {key: info.get(source) for key, source in FUNDAMENTAL_FIELDS.items()}


def split_batch_frame(raw: pd.DataFrame | None, tickers: list[str]) -> dict[str, pd.DataFrame]:
    """Split a `yf.download(group_by="ticker")` frame into one normalised frame per ticker.

    Tickers Yahoo could not serve come back as all-NaN columns; they map to an empty frame.
    """
    out: dict[str, pd.DataFrame] = {}
    if raw is None or raw.empty:
        return {t: normalize_ohlcv(pd.DataFrame()) for t in tickers}
    multi = isinstance(raw.columns, pd.MultiIndex)
    available = set(raw.columns.get_level_values(0)) if multi else set()
    for ticker in tickers:
        if multi:
            part = raw[ticker] if ticker in available else pd.DataFrame()
        else:
            part = raw if len(tickers) == 1 else pd.DataFrame()
        try:
            out[ticker] = normalize_ohlcv(part)
        except KeyError:
            out[ticker] = normalize_ohlcv(pd.DataFrame())
    return out


def _clean_number(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return None if number != number or number in (float("inf"), float("-inf")) else number


def fifty_two_week_range(frame: pd.DataFrame) -> tuple[float | None, float | None]:
    """52-week high/low from stored daily bars (independent of the fundamentals provider)."""
    if frame.empty:
        return None, None
    window = frame.tail(TRADING_DAYS_PER_YEAR)
    return round(float(window["high"].max()), 4), round(float(window["low"].min()), 4)


class MarketDataService:
    def __init__(
        self,
        settings: Settings,
        provider: PriceProvider,
        cache: Cache,
        session_factory: async_sessionmaker[AsyncSession],
    ) -> None:
        self._settings = settings
        self._provider = provider
        self._cache = cache
        self._session_factory = session_factory
        self._cooldown_until = 0.0
        self._semaphore = asyncio.Semaphore(settings.fetch_concurrency)

    @staticmethod
    def _cache_key(ticker: str) -> str:
        return f"ohlcv:{ticker}"

    @property
    def rate_limited(self) -> bool:
        return time.monotonic() < self._cooldown_until

    async def get_history(self, ticker: str, *, force_refresh: bool = False) -> HistoryResult:
        key = self._cache_key(ticker)
        if not force_refresh:
            cached = await self._cache.get_frame(key)
            if cached is not None and not cached.empty:
                return HistoryResult(ticker, cached, DataSource.CACHE)

            # Prices only change when the scheduled batch sync writes them, so a cache
            # miss reads the database instead of calling Yahoo once per ticker.
            stored = await self._load_stored(ticker)
            if not stored.empty:
                await self._cache.set_frame(key, stored)
                return HistoryResult(ticker, stored, DataSource.DATABASE)

        live = await self._fetch_live(ticker)
        if live is not None:
            await self._persist(ticker, live)
            # Some symbols (notably ^TASI.SR) sometimes come back with only the latest
            # session; merging with stored bars keeps the full history available.
            merged = merge_history(await self._load_stored(ticker), live)
            await self._cache.set_frame(key, merged)
            return HistoryResult(ticker, merged, DataSource.LIVE)

        stored = await self._load_stored(ticker)
        if stored.empty:
            raise MarketDataUnavailableError(ticker)
        # Cache the fallback briefly so a provider outage doesn't hammer the database.
        await self._cache.set_frame(key, stored, ttl=self._settings.cache_ttl_trading_seconds)
        return HistoryResult(ticker, stored, DataSource.DATABASE)

    async def _fetch_live(self, ticker: str) -> pd.DataFrame | None:
        if self.rate_limited:
            logger.info("Provider cooling down, serving %s from database", ticker)
            return None
        async with self._semaphore:
            try:
                frame = await self._provider.fetch_history(ticker, self._settings.history_period)
            except ProviderRateLimitedError:
                self._start_cooldown()
                return None
            except Exception as exc:
                logger.warning("Live fetch failed for %s: %s", ticker, exc)
                return None
        if frame is None or frame.empty:
            logger.warning("Provider returned no rows for %s", ticker)
            return None
        return normalize_ohlcv(frame)

    async def _persist(self, ticker: str, frame: pd.DataFrame) -> None:
        try:
            async with self._session_factory() as session:
                if await CompanyRepository(session).get(ticker) is None:
                    return
                await PriceRepository(session).upsert_frame(ticker, frame)
                await session.commit()
        except Exception:
            logger.exception("Failed to persist price history for %s", ticker)

    async def _load_stored(self, ticker: str) -> pd.DataFrame:
        async with self._session_factory() as session:
            return await PriceRepository(session).load_frame(ticker)

    async def get_fundamentals(self, ticker: str) -> dict[str, Any]:
        """Valuation metrics from the provider (cached 6 h); every field may be null."""
        key = f"fundamentals:{ticker}"
        cached = await self._cache.get_json(key)
        if cached is not None:
            return cached

        empty: dict[str, Any] = dict.fromkeys(FUNDAMENTAL_FIELDS)
        if self.rate_limited:
            return empty
        try:
            raw = await self._provider.fetch_fundamentals(ticker)
        except ProviderRateLimitedError:
            self._cooldown_until = time.monotonic() + self._settings.rate_limit_cooldown_seconds
            return empty
        except Exception as exc:
            logger.warning("Fundamentals fetch failed for %s: %s", ticker, exc)
            return empty

        result: dict[str, Any] = {}
        for field in FUNDAMENTAL_FIELDS:
            value = raw.get(field)
            result[field] = value if field == "currency" else _clean_number(value)
        if any(v is not None for v in result.values()):
            await self._cache.set_json(key, result, ttl=self._settings.fundamentals_ttl_seconds)
        return result

    async def get_quote(self, ticker: str) -> tuple[Quote, DataSource]:
        result = await self.get_history(ticker)
        return quote_from_frame(ticker, result.frame), result.source

    async def sync_all(self) -> dict[str, int]:
        """Refresh every tracked ticker (index included). Returns fresh rows per ticker.

        Tickers are downloaded in batches (`sync_batch_size` per Yahoo request) with a short
        pause between batches. Tickers that already have a year of stored history only
        fetch the recent window, which keeps each sync small.
        """
        async with self._session_factory() as session:
            companies = await CompanyRepository(session).list(include_index=True)
            counts = await PriceRepository(session).counts_by_ticker()
        tickers = [c.ticker for c in companies]
        full = [t for t in tickers if counts.get(t, 0) < self._settings.full_history_min_rows]
        recent = [t for t in tickers if t not in set(full)]

        results: dict[str, int] = dict.fromkeys(tickers, 0)
        for group, period in (
            (full, self._settings.history_period),
            (recent, self._settings.incremental_period),
        ):
            size = max(1, self._settings.sync_batch_size)
            for start in range(0, len(group), size):
                if self.rate_limited:
                    logger.warning("Sync stopped early: provider is cooling down")
                    break
                chunk = group[start : start + size]
                frames = await self._fetch_many(chunk, period)
                for ticker, frame in frames.items():
                    results[ticker] = await self._store_fresh(ticker, frame)
                if start + size < len(group):
                    await asyncio.sleep(self._settings.sync_batch_pause_seconds)

        await self._cache.delete_pattern("analysis:*")
        await self._cache.delete_pattern("overview*")
        ok = sum(1 for v in results.values() if v > 0)
        logger.info("Market sync finished: %d/%d tickers refreshed", ok, len(results))
        return results

    async def _fetch_many(self, tickers: list[str], period: str) -> dict[str, pd.DataFrame]:
        batch = getattr(self._provider, "fetch_history_batch", None)
        if batch is None:
            pairs = await asyncio.gather(*(self._fetch_one(t, period) for t in tickers))
            return dict(pairs)
        try:
            return await batch(tickers, period)
        except ProviderRateLimitedError:
            self._start_cooldown()
        except Exception as exc:
            logger.warning("Batch fetch failed for %d tickers: %s", len(tickers), exc)
        return {}

    async def _fetch_one(self, ticker: str, period: str) -> tuple[str, pd.DataFrame]:
        async with self._semaphore:
            try:
                frame = await self._provider.fetch_history(ticker, period)
            except ProviderRateLimitedError:
                self._start_cooldown()
                frame = None
            except Exception as exc:
                logger.warning("Live fetch failed for %s: %s", ticker, exc)
                frame = None
        return ticker, normalize_ohlcv(frame) if frame is not None else normalize_ohlcv(
            pd.DataFrame()
        )

    def _start_cooldown(self) -> None:
        self._cooldown_until = time.monotonic() + self._settings.rate_limit_cooldown_seconds
        logger.warning(
            "yfinance rate limit hit; pausing live fetches for %ss",
            self._settings.rate_limit_cooldown_seconds,
        )

    async def _store_fresh(self, ticker: str, frame: pd.DataFrame) -> int:
        if frame.empty:
            return 0
        await self._persist(ticker, frame)
        await self._cache.delete_pattern(self._cache_key(ticker))
        return len(frame)


def merge_history(stored: pd.DataFrame, live: pd.DataFrame) -> pd.DataFrame:
    """Union of stored and freshly fetched bars; fresh values win on overlapping dates."""
    if stored.empty:
        return live
    if live.empty:
        return stored
    combined = pd.concat([stored, live])
    combined = combined[~combined.index.duplicated(keep="last")].sort_index()
    combined.index.name = "date"
    return combined.astype({"open": float, "high": float, "low": float, "close": float})


def quote_from_frame(ticker: str, frame: pd.DataFrame) -> Quote:
    """Build a quote from the latest bar (and the previous close for change)."""
    if frame.empty:
        raise MarketDataUnavailableError(ticker, "empty history")
    last = frame.iloc[-1]
    prev_close = float(frame["close"].iloc[-2]) if len(frame) > 1 else None
    price = float(last["close"])
    change = price - prev_close if prev_close is not None else None
    change_pct = (change / prev_close * 100.0) if change is not None and prev_close else None
    return Quote(
        ticker=ticker,
        price=round(price, 4),
        previous_close=round(prev_close, 4) if prev_close is not None else None,
        change=round(change, 4) if change is not None else None,
        change_pct=round(change_pct, 4) if change_pct is not None else None,
        open=round(float(last["open"]), 4),
        high=round(float(last["high"]), 4),
        low=round(float(last["low"]), 4),
        volume=int(last["volume"]),
        as_of=pd.Timestamp(frame.index[-1]).date(),
    )
