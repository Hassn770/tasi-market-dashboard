"""Alert engine: unusual volume, SMA crossovers and RSI extremes.

Rules are evaluated on the latest session only, and persisted alerts are unique
per (ticker, type, trading date), so repeated scans never create duplicates.
"""

import asyncio
import logging
import math
from dataclasses import dataclass
from datetime import date, timedelta

import pandas as pd
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from core.config import Settings
from core.exceptions import MarketDataUnavailableError
from models import Alert, AlertType, Company
from repositories.alerts import AlertRepository
from repositories.companies import CompanyRepository
from repositories.prices import PriceRepository
from services.analytics import AnalyticsService
from services.indicators import CrossType, detect_crossover
from services.market_data import MarketDataService
from services.market_hours import now_riyadh
from services.notifier import Notifier

logger = logging.getLogger(__name__)

# Calendar days of bars the rules need (50-session SMA plus the crossover lookback).
SCAN_LOOKBACK_DAYS = 120


@dataclass(frozen=True, slots=True)
class AlertCandidate:
    ticker: str
    alert_type: AlertType
    message: str
    trade_date: date
    price: float
    volume_ratio: float | None


def _finite(value: object) -> float | None:
    try:
        f = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    return None if math.isnan(f) or math.isinf(f) else f


def evaluate_rules(
    company: Company, enriched: pd.DataFrame, settings: Settings
) -> list[AlertCandidate]:
    """Pure rule evaluation on an indicator-enriched frame."""
    if len(enriched) < 2:
        return []
    last, prev = enriched.iloc[-1], enriched.iloc[-2]
    trade_date = pd.Timestamp(enriched.index[-1]).date()
    price = round(float(last["close"]), 4)
    ratio = _finite(last.get("volume_ratio"))
    change = _finite(last.get("change_pct")) or 0.0
    name = f"{company.name_en} ({company.ticker})"
    out: list[AlertCandidate] = []

    if ratio is not None and ratio >= settings.volume_spike_ratio:
        direction = "up" if change >= 0 else "down"
        out.append(
            AlertCandidate(
                company.ticker,
                AlertType.VOLUME_SPIKE,
                f"Unusual volume on {name}: {ratio:.1f}x the 30-day average, "
                f"price {direction} {abs(change):.2f}% to {price:.2f} SAR",
                trade_date,
                price,
                round(ratio, 2),
            )
        )

    cross = detect_crossover(enriched, lookback=1)
    if cross is CrossType.GOLDEN:
        out.append(
            AlertCandidate(
                company.ticker,
                AlertType.GOLDEN_CROSS,
                f"Golden Cross on {name}: SMA 20 crossed above SMA 50 at {price:.2f} SAR",
                trade_date,
                price,
                ratio,
            )
        )
    elif cross is CrossType.DEATH:
        out.append(
            AlertCandidate(
                company.ticker,
                AlertType.DEATH_CROSS,
                f"Death Cross on {name}: SMA 20 crossed below SMA 50 at {price:.2f} SAR",
                trade_date,
                price,
                ratio,
            )
        )

    rsi_now, rsi_prev = _finite(last.get("rsi")), _finite(prev.get("rsi"))
    if rsi_now is not None and rsi_prev is not None:
        if rsi_prev <= settings.rsi_overbought < rsi_now:
            out.append(
                AlertCandidate(
                    company.ticker,
                    AlertType.RSI_OVERBOUGHT,
                    f"{name} entered overbought territory: RSI {rsi_now:.1f}",
                    trade_date,
                    price,
                    ratio,
                )
            )
        elif rsi_prev >= settings.rsi_oversold > rsi_now:
            out.append(
                AlertCandidate(
                    company.ticker,
                    AlertType.RSI_OVERSOLD,
                    f"{name} entered oversold territory: RSI {rsi_now:.1f}",
                    trade_date,
                    price,
                    ratio,
                )
            )
    return out


def format_notification(company: Company, alert: Alert) -> str:
    icons = {
        AlertType.VOLUME_SPIKE: "📊",
        AlertType.GOLDEN_CROSS: "🟢",
        AlertType.DEATH_CROSS: "🔴",
        AlertType.RSI_OVERBOUGHT: "🔥",
        AlertType.RSI_OVERSOLD: "🧊",
    }
    icon = icons.get(AlertType(alert.alert_type), "🔔")
    return f"{icon} TASI Alert | {company.name_ar}\n{alert.message}\nSession: {alert.trade_date}"


class AlertService:
    def __init__(
        self,
        settings: Settings,
        market_data: MarketDataService,
        analytics: AnalyticsService,
        notifier: Notifier,
        session_factory: async_sessionmaker[AsyncSession],
    ) -> None:
        self._settings = settings
        self._market_data = market_data
        self._analytics = analytics
        self._notifier = notifier
        self._session_factory = session_factory
        self._lock = asyncio.Lock()

    async def scan(self, *, force_refresh: bool = False) -> list[Alert]:
        """Evaluate every tracked company and persist + notify only new alerts."""
        async with self._lock:
            async with self._session_factory() as session:
                companies = await CompanyRepository(session).list()

            if force_refresh:
                # One batched sync instead of a live request per ticker.
                await self._market_data.sync_all()

            async with self._session_factory() as session:
                frames = await PriceRepository(session).load_frames(
                    [c.ticker for c in companies],
                    since=(now_riyadh() - timedelta(days=SCAN_LOOKBACK_DAYS)).date(),
                )

            new_alerts: list[tuple[Company, Alert]] = []
            for company in companies:
                frame = frames.get(company.ticker)
                if frame is None or frame.empty:
                    try:
                        frame = (await self._market_data.get_history(company.ticker)).frame
                    except MarketDataUnavailableError as exc:
                        logger.warning("Alert scan skipped %s: %s", company.ticker, exc)
                        continue
                enriched = self._analytics.enrich(frame)
                for candidate in evaluate_rules(company, enriched, self._settings):
                    stored = await self._persist(candidate)
                    if stored is not None:
                        new_alerts.append((company, stored))
                await asyncio.sleep(0)  # keep the event loop responsive on small instances

            if new_alerts:
                await self._analytics.invalidate()
            for company, alert in new_alerts:
                if self._notifier.enabled:
                    await self._notifier.send(format_notification(company, alert))
            logger.info("Alert scan finished: %d new alert(s)", len(new_alerts))
            return [alert for _, alert in new_alerts]

    async def _persist(self, candidate: AlertCandidate) -> Alert | None:
        async with self._session_factory() as session:
            repo = AlertRepository(session)
            if await repo.exists(
                candidate.ticker, candidate.alert_type.value, candidate.trade_date
            ):
                return None
            alert = Alert(
                ticker=candidate.ticker,
                alert_type=candidate.alert_type.value,
                message=candidate.message,
                volume_ratio=candidate.volume_ratio,
                price=candidate.price,
                trade_date=candidate.trade_date,
            )
            try:
                await repo.add(alert)
                await session.commit()
            except IntegrityError:  # concurrent scan inserted it first
                await session.rollback()
                return None
            return alert
