"""Analytics orchestration: history -> indicators -> score, with Redis caching."""

import asyncio
import logging
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from core.config import Settings
from core.exceptions import InsufficientHistoryError, MarketDataUnavailableError
from models import Company
from repositories.companies import CompanyRepository, normalize_ticker
from services.cache import Cache
from services.indicators import compute_score, enrich, snapshot_from
from services.market_data import MarketDataService, quote_from_frame

logger = logging.getLogger(__name__)

MIN_SESSIONS = 2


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
        if len(history.frame) < MIN_SESSIONS:
            raise InsufficientHistoryError(company.ticker, MIN_SESSIONS, len(history.frame))

        enriched = self.enrich(history.frame)
        snapshot = snapshot_from(enriched)
        score = compute_score(snapshot)
        quote = quote_from_frame(company.ticker, history.frame)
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
            "data_source": history.source.value,
        }
        await self._cache.set_json(key, payload)
        return payload

    async def overview(self, *, watchlist_only: bool = False) -> dict[str, Any]:
        """Analysis for every tracked company, sorted by score (best first)."""
        key = "overview:watchlist" if watchlist_only else "overview:all"
        cached = await self._cache.get_json(key)
        if cached is not None:
            return cached

        async with self._session_factory() as session:
            companies = await CompanyRepository(session).list(watchlist_only=watchlist_only)

        async def _safe(ticker: str) -> dict[str, Any] | str:
            try:
                return await self.analyze(ticker)
            except (MarketDataUnavailableError, InsufficientHistoryError) as exc:
                logger.warning("Skipping %s in overview: %s", ticker, exc)
                return ticker

        results = await asyncio.gather(*(_safe(c.ticker) for c in companies))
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

    async def invalidate(self, ticker: str | None = None) -> None:
        if ticker:
            await self._cache.delete_pattern(f"analysis:{ticker}")
        else:
            await self._cache.delete_pattern("analysis:*")
        await self._cache.delete_pattern("overview*")
