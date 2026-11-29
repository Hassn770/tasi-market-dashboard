"""Analytics orchestration: history -> indicators -> score, with Redis caching."""

import asyncio
import logging
from dataclasses import replace
from datetime import timedelta
from typing import Any

import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from core.config import Settings
from core.exceptions import InsufficientHistoryError, MarketDataUnavailableError
from models import Company
from repositories.companies import CompanyRepository, normalize_ticker
from repositories.prices import PriceRepository
from services.cache import Cache
from services.indicators import compute_score, enrich, snapshot_from
from services.market_data import (
    DataSource,
    MarketDataService,
    Quote,
    fifty_two_week_range,
    quote_from_frame,
)
from services.market_hours import is_market_open, now_riyadh

logger = logging.getLogger(__name__)

MIN_SESSIONS = 1
FULL_YEAR_SESSIONS = 200
# Enough calendar days for the 50-session SMA and the 52-week range.
OVERVIEW_LOOKBACK_DAYS = 400


def with_previous_close(quote: Quote, previous_close: float | None) -> Quote:
    """Fill change fields from an externally supplied previous close."""
    if previous_close is None or previous_close <= 0:
        return quote
    change = quote.price - previous_close
    return replace(
        quote,
        previous_close=round(previous_close, 4),
        change=round(change, 4),
        change_pct=round(change / previous_close * 100.0, 4),
    )


def _round(value: Any, digits: int = 4) -> float | None:
    if value is None:
        return None
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    if f != f:  # NaN
        return None
    return round(f, digits)


def company_to_dict(company: Company) -> dict[str, Any]:
    return {
        "ticker": company.ticker,
        "name_en": company.name_en,
        "name_ar": company.name_ar,
        "sector_en": company.sector_en,
        "sector_ar": company.sector_ar,
        "is_watchlist": company.is_watchlist,
        "is_index": company.is_index,
    }


class AnalyticsService:
    def __init__(
        self,
        settings: Settings,
        market_data: MarketDataService,
        cache: Cache,
        session_factory: async_sessionmaker[AsyncSession],
    ) -> None:
        self._settings = settings
        self._market_data = market_data
        self._cache = cache
        self._session_factory = session_factory
        self._overview_lock = asyncio.Lock()

    def enrich(self, frame):  # type: ignore[no-untyped-def]
        s = self._settings
        return enrich(
            frame,
            sma_short=s.sma_short_window,
            sma_long=s.sma_long_window,
            rsi_period=s.rsi_period,
            volume_window=s.volume_avg_window,
        )

    async def _company(self, ticker: str) -> Company:
        async with self._session_factory() as session:
            return await CompanyRepository(session).get_or_raise(ticker)

    async def _build(
        self, company: Company, frame: pd.DataFrame, source: DataSource
    ) -> dict[str, Any]:
        """Analysis payload for one company from its daily bars."""
        if len(frame) < MIN_SESSIONS:
            raise InsufficientHistoryError(company.ticker, MIN_SESSIONS, len(frame))

        enriched = self.enrich(frame)
        snapshot = snapshot_from(enriched)
        score = compute_score(snapshot)
        quote = quote_from_frame(company.ticker, frame)
        if quote.previous_close is None:
            # Yahoo serves only the latest session for some symbols (e.g. ^TASI.SR);
            # its quote endpoint still knows the previous close.
            fundamentals = await self._market_data.get_fundamentals(company.ticker)
            quote = with_previous_close(quote, fundamentals.get("previous_close"))
        last = enriched.iloc[-1]

        payload: dict[str, Any] = {
            "company": company_to_dict(company),
            "quote": {
                "price": quote.price,
                "previous_close": quote.previous_close,
                "change": quote.change,
                "change_pct": quote.change_pct,
                "open": quote.open,
                "high": quote.high,
                "low": quote.low,
                "volume": quote.volume,
                "as_of": quote.as_of.isoformat(),
            },
            "indicators": {
                "sma_20": _round(last["sma_20"]),
                "sma_50": _round(last["sma_50"]),
                "rsi_14": _round(last["rsi"], 2),
                "avg_volume_30": _round(last["avg_volume_30"], 0),
                "volume_ratio": _round(last["volume_ratio"], 2),
                "crossover": snapshot.crossover.value if snapshot.crossover else None,
            },
            "score": score.to_dict(),
            "data_source": source.value,
        }
        return payload

    async def analyze(self, ticker: str, *, use_cache: bool = True) -> dict[str, Any]:
        """Full analysis of one ticker: quote, indicators and explained 1-10 score."""
        company = await self._company(ticker)
        key = f"analysis:{company.ticker}"
        if use_cache:
            cached = await self._cache.get_json(key)
            if cached is not None:
                cached["company"]["is_watchlist"] = company.is_watchlist
                return cached

        history = await self._market_data.get_history(company.ticker)
        payload = await self._build(company, history.frame, history.source)
        await self._cache.set_json(key, payload)
        return payload

    async def overview(self, *, watchlist_only: bool = False) -> dict[str, Any]:
        """Analysis for every tracked company, sorted by score (best first)."""
        key = "overview:watchlist" if watchlist_only else "overview:all"
        cached = await self._cache.get_json(key)
        if cached is not None:
            return cached
        # One computation at a time: concurrent callers wait, then read the fresh cache.
        async with self._overview_lock:
            cached = await self._cache.get_json(key)
            if cached is not None:
                return cached
            return await self._compute_overview(key, watchlist_only=watchlist_only)

    async def _compute_overview(self, key: str, *, watchlist_only: bool) -> dict[str, Any]:

        async with self._session_factory() as session:
            companies = await CompanyRepository(session).list(watchlist_only=watchlist_only)
            since = (now_riyadh() - timedelta(days=OVERVIEW_LOOKBACK_DAYS)).date()
            frames = await PriceRepository(session).load_frames(
                [c.ticker for c in companies], since=since
            )

        results: list[dict[str, Any] | str] = []
        for company in companies:
            frame = frames.get(company.ticker)
            try:
                if frame is None or frame.empty:
                    # Nothing stored yet: fall back to the per-ticker path (may fetch live).
                    item = await self.analyze(company.ticker)
                else:
                    item = await self._build(company, frame, DataSource.DATABASE)
                    await self._cache.set_json(f"analysis:{company.ticker}", item)
            except (MarketDataUnavailableError, InsufficientHistoryError) as exc:
                logger.warning("Skipping %s in overview: %s", company.ticker, exc)
                results.append(company.ticker)
                continue
            results.append(item)
            # Hand the event loop back between stocks so health checks stay responsive
            # while a few hundred analyses are computed on a small instance.
            await asyncio.sleep(0)

        items = [r for r in results if isinstance(r, dict)]
        unavailable = [r for r in results if isinstance(r, str)]
        items.sort(key=lambda a: (a["score"]["score"], a["score"]["raw_points"]), reverse=True)
        payload = {"items": items, "unavailable": unavailable, "count": len(items)}
        if items:
            await self._cache.set_json(key, payload)
        return payload

    async def history_series(self, ticker: str, days: int) -> dict[str, Any]:
        """Chart-ready OHLCV + indicator series for the last `days` sessions."""
        company = await self._company(ticker)
        history = await self._market_data.get_history(company.ticker)
        enriched = self.enrich(history.frame).tail(days)
        points = [
            {
                "date": idx.date().isoformat(),
                "open": _round(row["open"]),
                "high": _round(row["high"]),
                "low": _round(row["low"]),
                "close": _round(row["close"]),
                "volume": int(row["volume"]),
                "sma_20": _round(row["sma_20"]),
                "sma_50": _round(row["sma_50"]),
                "rsi_14": _round(row["rsi"], 2),
                "avg_volume_30": _round(row["avg_volume_30"], 0),
            }
            for idx, row in enriched.iterrows()
        ]
        return {
            "ticker": company.ticker,
            "data_source": history.source.value,
            "points": points,
        }

    async def index_summary(self) -> dict[str, Any]:
        """TASI index analysis (same shape as a stock analysis)."""
        async with self._session_factory() as session:
            index = await CompanyRepository(session).get_index()
        if index is None:
            raise MarketDataUnavailableError(normalize_ticker("^TASI.SR"), "index not seeded")
        return await self.analyze(index.ticker)

    async def stock_detail(self, ticker: str) -> dict[str, Any]:
        """Analysis plus fundamentals (P/E, market cap, 52-week range) for the detail page."""
        analysis, fundamentals = await asyncio.gather(
            self.analyze(ticker), self._market_data.get_fundamentals(normalize_ticker(ticker))
        )
        history = await self._market_data.get_history(analysis["company"]["ticker"])
        high_52w, low_52w = fifty_two_week_range(history.frame)
        if len(history.frame) < FULL_YEAR_SESSIONS:
            high_52w = fundamentals.get("provider_52w_high") or high_52w
            low_52w = fundamentals.get("provider_52w_low") or low_52w
        price = analysis["quote"]["price"]
        return {
            **analysis,
            "fundamentals": {
                **fundamentals,
                "fifty_two_week_high": high_52w,
                "fifty_two_week_low": low_52w,
                "pct_from_52w_high": _round((price / high_52w - 1) * 100, 2) if high_52w else None,
            },
        }

    async def market_summary(self) -> dict[str, Any]:
        """Header data: TASI index, market status, movers and rating distribution."""
        overview = await self.overview()
        try:
            index: dict[str, Any] | None = await self.index_summary()
        except (MarketDataUnavailableError, InsufficientHistoryError) as exc:
            logger.warning("Index unavailable for summary: %s", exc)
            index = None

        items = overview["items"]
        with_change = [i for i in items if i["quote"]["change_pct"] is not None]

        def _mover(item: dict[str, Any] | None) -> dict[str, Any] | None:
            if item is None:
                return None
            return {
                "company": item["company"],
                "quote": item["quote"],
                "score": item["score"]["score"],
            }

        gainer = max(with_change, key=lambda i: i["quote"]["change_pct"], default=None)
        loser = min(with_change, key=lambda i: i["quote"]["change_pct"], default=None)
        active = max(items, key=lambda i: i["quote"]["volume"], default=None)
        ratings: dict[str, int] = {}
        for item in items:
            ratings[item["score"]["rating"]] = ratings.get(item["score"]["rating"], 0) + 1

        return {
            "index": index,
            "market_open": is_market_open(),
            "server_time": now_riyadh().isoformat(),
            "top_gainer": _mover(gainer),
            "top_loser": _mover(loser),
            "most_active": _mover(active),
            "advancers": sum(1 for i in with_change if i["quote"]["change_pct"] > 0),
            "decliners": sum(1 for i in with_change if i["quote"]["change_pct"] < 0),
            "rating_distribution": ratings,
            "tracked": overview["count"],
        }

    async def invalidate(self, ticker: str | None = None) -> None:
        if ticker:
            await self._cache.delete_pattern(f"analysis:{ticker}")
        else:
            await self._cache.delete_pattern("analysis:*")
        await self._cache.delete_pattern("overview*")
