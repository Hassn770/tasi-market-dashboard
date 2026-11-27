"""Technical indicators and the transparent 1-10 Stock Opportunity Score.

Everything in this module is a pure function over pandas objects, so it can be
unit-tested in isolation and reused by the API, the alert scanner and scripts.

Scoring model (10 points total, each pillar fully explained via `reasons`):

* Trend alignment  - up to 4 pts: price vs SMA 20, price vs SMA 50,
                     SMA 20 vs SMA 50 (golden/death cross), and a fresh crossover.
* RSI momentum     - up to 3 pts: rewards the 50-65 "healthy uptrend" zone,
                     gives partial credit to oversold rebounds, penalises overbought.
* Volume surge     - up to 3 pts: relative volume vs the 30-session average,
                     interpreted in the direction of the day's price move.

The raw total is rounded and clamped to the integer range 1-10.
"""

import math
from dataclasses import asdict, dataclass, field
from enum import StrEnum

import numpy as np
import pandas as pd

OHLCV_COLUMNS: tuple[str, ...] = ("open", "high", "low", "close", "volume")

TREND_MAX = 4.0
MOMENTUM_MAX = 3.0
VOLUME_MAX = 3.0
FRESH_CROSS_LOOKBACK = 5


# ---------------------------------------------------------------------------
# Indicators
# ---------------------------------------------------------------------------


def sma(series: pd.Series, window: int) -> pd.Series:
    """Simple moving average; NaN until `window` observations are available."""
    if window <= 0:
        raise ValueError("window must be a positive integer")
    return series.rolling(window=window, min_periods=window).mean()


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    """Relative Strength Index with Wilder's smoothing, bounded to [0, 100]."""
    if period <= 0:
        raise ValueError("period must be a positive integer")

    delta = close.diff()
    gains = delta.clip(lower=0.0)
    losses = -delta.clip(upper=0.0)
    avg_gain = gains.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
    avg_loss = losses.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()

    with np.errstate(divide="ignore", invalid="ignore"):
        rs = avg_gain / avg_loss
        values = 100.0 - (100.0 / (1.0 + rs))

    values = values.where(avg_loss != 0, 100.0)  # only gains -> 100
    values = values.where(~((avg_gain == 0) & (avg_loss == 0)), 50.0)  # flat -> neutral
    values[avg_gain.isna() | avg_loss.isna()] = np.nan
    return values


def average_volume(volume: pd.Series, window: int = 30) -> pd.Series:
    """Average volume of the `window` sessions *before* each bar (excludes the bar itself),
    so a spike is always compared against an uncontaminated baseline."""
    if window <= 1:
        raise ValueError("window must be greater than 1")
    return volume.shift(1).rolling(window=window, min_periods=window).mean()


def enrich(
    frame: pd.DataFrame,
    *,
    sma_short: int = 20,
    sma_long: int = 50,
    rsi_period: int = 14,
    volume_window: int = 30,
) -> pd.DataFrame:
    """Return a copy of an OHLCV frame with all indicator columns appended."""
    missing = [c for c in OHLCV_COLUMNS if c not in frame.columns]
    if missing:
        raise ValueError(f"frame is missing required columns: {missing}")

    out = frame.sort_index().copy()
    out["sma_20"] = sma(out["close"], sma_short)
    out["sma_50"] = sma(out["close"], sma_long)
    out["rsi"] = rsi(out["close"], rsi_period)
    out["avg_volume_30"] = average_volume(out["volume"], volume_window)
    out["volume_ratio"] = out["volume"] / out["avg_volume_30"].replace(0, np.nan)
    out["change_pct"] = out["close"].pct_change() * 100.0
    return out


class CrossType(StrEnum):
    GOLDEN = "golden_cross"
    DEATH = "death_cross"


def detect_crossover(enriched: pd.DataFrame, lookback: int = 1) -> CrossType | None:
    """Return the SMA 20 / SMA 50 crossover that happened within the last `lookback` bars."""
    spread = (enriched["sma_20"] - enriched["sma_50"]).dropna()
    if len(spread) < 2:
        return None
    sign = np.sign(spread.to_numpy())
    first = max(1, len(sign) - lookback)
    for i in range(len(sign) - 1, first - 1, -1):  # most recent crossover wins
        prev, curr = sign[i - 1], sign[i]
        if prev <= 0 < curr:
            return CrossType.GOLDEN
        if prev >= 0 > curr:
            return CrossType.DEATH
    return None


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------


class Impact(StrEnum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"


class Rating(StrEnum):
    STRONG_BUY = "Strong Opportunity"
    BUY = "Positive"
    HOLD = "Neutral"
    SELL = "Weak"
    STRONG_SELL = "Very Weak"


@dataclass(frozen=True, slots=True)
class Reason:
    pillar: str
    text: str
    impact: Impact
    points: float


@dataclass(frozen=True, slots=True)
class Snapshot:
    """Latest-bar indicator values needed by the scoring model."""

    close: float
    sma_20: float | None
    sma_50: float | None
    rsi: float | None
    volume: float
    avg_volume_30: float | None
    change_pct: float | None
    crossover: CrossType | None = None


@dataclass(frozen=True, slots=True)
class ScoreResult:
    score: int
    raw_points: float
    rating: Rating
    breakdown: dict[str, float]
    reasons: list[Reason] = field(default_factory=list)

    def to_dict(self) -> dict:
        data = asdict(self)
        data["rating"] = self.rating.value
        data["reasons"] = [{**asdict(r), "impact": r.impact.value} for r in self.reasons]
        return data


def _num(value: float | None) -> float | None:
    if value is None:
        return None
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(f) else f


def snapshot_from(enriched: pd.DataFrame) -> Snapshot:
    """Build a scoring snapshot from the last row of an enriched frame."""
    if enriched.empty:
        raise ValueError("cannot snapshot an empty frame")
    last = enriched.iloc[-1]
    return Snapshot(
        close=float(last["close"]),
        sma_20=_num(last.get("sma_20")),
        sma_50=_num(last.get("sma_50")),
        rsi=_num(last.get("rsi")),
        volume=float(last["volume"]),
        avg_volume_30=_num(last.get("avg_volume_30")),
        change_pct=_num(last.get("change_pct")),
        crossover=detect_crossover(enriched, FRESH_CROSS_LOOKBACK),
    )


def _trend(s: Snapshot) -> tuple[float, list[Reason]]:
    points = 0.0
    reasons: list[Reason] = []
    if s.sma_20 is None or s.sma_50 is None:
        reasons.append(Reason("trend", "Not enough history for SMA 20/50", Impact.NEUTRAL, 2.0))
        return 2.0, reasons

    if s.close > s.sma_20:
        points += 1
        reasons.append(Reason("trend", "Price above SMA 20", Impact.POSITIVE, 1.0))
    else:
        reasons.append(Reason("trend", "Price below SMA 20", Impact.NEGATIVE, 0.0))

    if s.close > s.sma_50:
        points += 1
        reasons.append(Reason("trend", "Price above SMA 50", Impact.POSITIVE, 1.0))
    else:
        reasons.append(Reason("trend", "Price below SMA 50", Impact.NEGATIVE, 0.0))

    if s.sma_20 > s.sma_50:
        points += 1
        reasons.append(Reason("trend", "Bullish alignment (SMA 20 > SMA 50)", Impact.POSITIVE, 1.0))
    else:
        reasons.append(Reason("trend", "Bearish alignment (SMA 20 < SMA 50)", Impact.NEGATIVE, 0.0))

    if s.crossover is CrossType.GOLDEN:
        points += 1
        reasons.append(Reason("trend", "Golden Cross momentum", Impact.POSITIVE, 1.0))
    elif s.crossover is CrossType.DEATH:
        reasons.append(Reason("trend", "Recent Death Cross", Impact.NEGATIVE, 0.0))
    elif s.sma_20 > s.sma_50 and s.close > s.sma_20:
        points += 0.5
        reasons.append(Reason("trend", "Established uptrend", Impact.POSITIVE, 0.5))
    return min(points, TREND_MAX), reasons


def _momentum(s: Snapshot) -> tuple[float, list[Reason]]:
    if s.rsi is None:
        return 1.5, [Reason("momentum", "RSI unavailable", Impact.NEUTRAL, 1.5)]
    r = s.rsi
    label = f"RSI {r:.1f}"
    if r > 80:
        return 0.0, [Reason("momentum", f"{label}: extremely overbought", Impact.NEGATIVE, 0.0)]
    if r > 70:
        return 0.5, [
            Reason("momentum", f"{label}: overbought, pullback risk", Impact.NEGATIVE, 0.5)
        ]
    if r > 65:
        return 2.0, [Reason("momentum", f"{label}: strong momentum", Impact.POSITIVE, 2.0)]
    if r >= 50:
        return 3.0, [Reason("momentum", f"{label}: healthy bullish zone", Impact.POSITIVE, 3.0)]
    if r >= 40:
        return 1.5, [Reason("momentum", f"{label}: neutral momentum", Impact.NEUTRAL, 1.5)]
    if r >= 30:
        return 1.0, [Reason("momentum", f"{label}: weak momentum", Impact.NEGATIVE, 1.0)]
    return 1.5, [Reason("momentum", f"{label}: oversold, rebound potential", Impact.POSITIVE, 1.5)]


def _volume(s: Snapshot) -> tuple[float, list[Reason]]:
    if s.avg_volume_30 is None or s.avg_volume_30 <= 0:
        return 1.5, [Reason("volume", "Not enough history for 30D volume", Impact.NEUTRAL, 1.5)]
    ratio = s.volume / s.avg_volume_30
    change = s.change_pct or 0.0
    text = f"Volume {ratio:.1f}x {'above' if ratio >= 1 else 'of'} 30D avg"

    if change >= 0:
        if ratio >= 2.0:
            return 3.0, [Reason("volume", f"{text} on an up move", Impact.POSITIVE, 3.0)]
        if ratio >= 1.5:
            return 2.5, [Reason("volume", f"{text}, buyers active", Impact.POSITIVE, 2.5)]
        if ratio >= 1.0:
            return 2.0, [Reason("volume", f"{text}, normal participation", Impact.NEUTRAL, 2.0)]
        return 1.0, [Reason("volume", f"{text}, light participation", Impact.NEUTRAL, 1.0)]

    if ratio >= 2.0:
        return 0.0, [
            Reason("volume", f"{text} on a down move, heavy selling", Impact.NEGATIVE, 0.0)
        ]
    if ratio >= 1.5:
        return 0.5, [Reason("volume", f"{text}, sellers active", Impact.NEGATIVE, 0.5)]
    return 1.5, [Reason("volume", f"{text}, low-conviction dip", Impact.NEUTRAL, 1.5)]


def rating_for(score: int) -> Rating:
    if score >= 9:
        return Rating.STRONG_BUY
    if score >= 7:
        return Rating.BUY
    if score >= 5:
        return Rating.HOLD
    if score >= 3:
        return Rating.SELL
    return Rating.STRONG_SELL


def compute_score(snapshot: Snapshot) -> ScoreResult:
    """Score a snapshot from 1 to 10 and explain every point awarded or withheld."""
    trend_pts, trend_reasons = _trend(snapshot)
    momentum_pts, momentum_reasons = _momentum(snapshot)
    volume_pts, volume_reasons = _volume(snapshot)

    raw = trend_pts + momentum_pts + volume_pts
    score = int(min(10, max(1, math.floor(raw + 0.5))))
    return ScoreResult(
        score=score,
        raw_points=round(raw, 2),
        rating=rating_for(score),
        breakdown={
            "trend": round(trend_pts, 2),
            "trend_max": TREND_MAX,
            "momentum": round(momentum_pts, 2),
            "momentum_max": MOMENTUM_MAX,
            "volume": round(volume_pts, 2),
            "volume_max": VOLUME_MAX,
        },
        reasons=[*trend_reasons, *momentum_reasons, *volume_reasons],
    )
