import numpy as np
import pandas as pd
import pytest

from core.config import Settings
from models import AlertType, Company
from services.alerts import evaluate_rules
from services.indicators import (
    CrossType,
    Rating,
    average_volume,
    compute_score,
    detect_crossover,
    enrich,
    rsi,
    sma,
    snapshot_from,
)
from tests.factories import make_ohlcv, uptrend


def _reference_rsi(closes: list[float], period: int) -> float:
    """Textbook Wilder RSI computed with plain loops."""
    deltas = np.diff(closes)
    gains = np.where(deltas > 0, deltas, 0.0)
    losses = np.where(deltas < 0, -deltas, 0.0)
    avg_gain = gains[0]
    avg_loss = losses[0]
    for g, loss in zip(gains[1:], losses[1:], strict=True):
        avg_gain = (avg_gain * (period - 1) + g) / period
        avg_loss = (avg_loss * (period - 1) + loss) / period
    return 100 - 100 / (1 + avg_gain / avg_loss)


def test_sma_matches_manual_mean():
    s = pd.Series([1.0, 2, 3, 4, 5, 6])
    result = sma(s, 3)
    assert result.iloc[:2].isna().all()
    assert result.iloc[2] == pytest.approx(2.0)
    assert result.iloc[-1] == pytest.approx(5.0)


@pytest.mark.parametrize("window", [0, -1])
def test_sma_rejects_invalid_window(window):
    with pytest.raises(ValueError):
        sma(pd.Series([1.0, 2.0]), window)


def test_rsi_matches_wilder_reference():
    rng = np.random.default_rng(42)
    closes = list(50 + np.cumsum(rng.normal(0, 1, 200)))
    ours = rsi(pd.Series(closes), 14).iloc[-1]
    assert ours == pytest.approx(_reference_rsi(closes, 14), rel=1e-6)


def test_rsi_edge_cases_and_bounds():
    assert rsi(pd.Series(np.arange(1.0, 40.0)), 14).iloc[-1] == 100.0
    assert rsi(pd.Series(np.arange(40.0, 1.0, -1)), 14).iloc[-1] == pytest.approx(0.0)
    assert rsi(pd.Series([10.0] * 30), 14).iloc[-1] == 50.0
    noisy = rsi(pd.Series(np.random.default_rng(1).normal(100, 5, 300)), 14).dropna()
    assert noisy.between(0, 100).all()


def test_rsi_warmup_is_nan():
    values = rsi(pd.Series(np.arange(1.0, 30.0)), 14)
    assert values.iloc[:14].isna().all()
    assert not np.isnan(values.iloc[14])


def test_average_volume_excludes_current_bar():
    vol = pd.Series([100] * 30 + [1000])
    avg = average_volume(vol, 30)
    assert avg.iloc[-1] == pytest.approx(100.0)  # spike not in its own baseline
    assert avg.iloc[:30].isna().all()


def test_enrich_adds_all_columns():
    frame = make_ohlcv(np.linspace(10, 20, 80))
    out = enrich(frame)
    for col in ("sma_20", "sma_50", "rsi", "avg_volume_30", "volume_ratio", "change_pct"):
        assert col in out.columns
    assert out["volume_ratio"].iloc[-1] == pytest.approx(1.0)
    assert out["sma_20"].iloc[-1] > out["sma_50"].iloc[-1]


def test_enrich_requires_ohlcv_columns():
    with pytest.raises(ValueError, match="missing"):
        enrich(pd.DataFrame({"close": [1.0, 2.0]}))


def _cross_frame(direction: str) -> pd.DataFrame:
    # Long flat/declining base, then a sharp reversal so SMA20 crosses SMA50 at the end.
    if direction == "up":
        closes = np.concatenate([np.linspace(50, 40, 60), np.linspace(40, 60, 25)])
    else:
        closes = np.concatenate([np.linspace(40, 50, 60), np.linspace(50, 30, 25)])
    frame = enrich(make_ohlcv(closes))
    spread = (frame["sma_20"] - frame["sma_50"]).dropna()
    flip = int(np.where(np.diff(np.sign(spread.to_numpy())) != 0)[0][-1]) + 1
    return frame.loc[: spread.index[flip]]


def test_detect_golden_and_death_cross():
    assert detect_crossover(_cross_frame("up")) is CrossType.GOLDEN
    assert detect_crossover(_cross_frame("down")) is CrossType.DEATH


def test_detect_crossover_none_in_steady_trend():
    frame = enrich(make_ohlcv(np.linspace(10, 30, 120)))
    assert detect_crossover(frame, lookback=5) is None


# ---------------------------------------------------------------------------
# SMA 20 / SMA 50 on a realistic series
# ---------------------------------------------------------------------------


def test_sma_20_and_50_match_window_means():
    closes = 30 + np.cumsum(np.random.default_rng(9).normal(0, 0.5, 120))
    out = enrich(make_ohlcv(closes))
    assert out["sma_20"].iloc[-1] == pytest.approx(closes[-20:].mean())
    assert out["sma_50"].iloc[-1] == pytest.approx(closes[-50:].mean())
    assert out["sma_20"].iloc[:19].isna().all()
    assert out["sma_50"].iloc[:49].isna().all()


# ---------------------------------------------------------------------------
# End-to-end: OHLCV -> indicators -> 1-10 Opportunity Score
# ---------------------------------------------------------------------------


def _golden_cross_frame():
    closes = np.concatenate([np.linspace(50, 40, 60), np.linspace(40, 52, 25)])
    frame = enrich(make_ohlcv(closes))
    spread = frame["sma_20"] - frame["sma_50"]
    crossed = frame.index[(spread.shift(1) <= 0) & (spread > 0)][0]
    return frame.loc[:crossed]


def test_score_pipeline_flags_golden_cross():
    result = compute_score(snapshot_from(_golden_cross_frame()))
    texts = [r.text for r in result.reasons]
    assert "Golden Cross momentum" in texts
    assert result.breakdown["trend"] == 4.0
    assert 1 <= result.score <= 10


def test_score_is_bounded_and_rated_for_any_series():
    rng = np.random.default_rng(123)
    for _ in range(25):
        closes = 50 * np.exp(np.cumsum(rng.normal(0, 0.02, 90)))
        volumes = rng.integers(1e5, 5e6, 90)
        result = compute_score(snapshot_from(enrich(make_ohlcv(closes, volumes))))
        assert 1 <= result.score <= 10
        assert isinstance(result.rating, Rating)
        assert result.reasons


# ---------------------------------------------------------------------------
# Unusual volume: the >= 2.0x 30-day-average threshold
# ---------------------------------------------------------------------------

_COMPANY = Company(
    ticker="1120.SR",
    name_en="Al Rajhi Bank",
    name_ar="مصرف الراجحي",
    sector_en="Banks",
    sector_ar="البنوك",
    is_watchlist=False,
    is_index=False,
)


def _with_last_volume(multiple: float):
    frame = uptrend(80)
    frame["volume"] = 1_000_000  # flat baseline => 30D average is exactly 1,000,000
    frame.iloc[-1, frame.columns.get_loc("volume")] = int(1_000_000 * multiple)
    return enrich(frame)


@pytest.mark.parametrize(
    ("multiple", "expected"),
    [(1.0, False), (1.99, False), (2.0, True), (2.4, True), (6.0, True)],
)
def test_volume_spike_threshold(multiple, expected):
    enriched = _with_last_volume(multiple)
    assert enriched["avg_volume_30"].iloc[-1] == pytest.approx(1_000_000)
    assert enriched["volume_ratio"].iloc[-1] == pytest.approx(multiple)
    types = {c.alert_type for c in evaluate_rules(_COMPANY, enriched, Settings(database_url=""))}
    assert (AlertType.VOLUME_SPIKE in types) is expected


def test_volume_spike_reason_in_score():
    result = compute_score(snapshot_from(_with_last_volume(2.4)))
    assert any(r.text.startswith("Volume 2.4x above 30D avg") for r in result.reasons)
