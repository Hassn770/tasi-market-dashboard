import pytest

from services.indicators import (
    CrossType,
    Impact,
    Rating,
    Snapshot,
    compute_score,
    enrich,
    rating_for,
    snapshot_from,
)
from tests.factories import downtrend, uptrend, with_volume_spike


def _texts(result):
    return [r.text for r in result.reasons]


def test_bullish_setup_scores_high_with_reasons():
    snap = Snapshot(
        close=110,
        sma_20=105,
        sma_50=100,
        rsi=58,
        volume=2_400_000,
        avg_volume_30=1_000_000,
        change_pct=1.8,
        crossover=CrossType.GOLDEN,
    )
    result = compute_score(snap)
    assert result.score == 10
    assert result.rating is Rating.STRONG_BUY
    assert "Golden Cross momentum" in _texts(result)
    assert any(t.startswith("Volume 2.4x above 30D avg") for t in _texts(result))
    assert result.breakdown["trend"] == 4.0


def test_bearish_setup_scores_low():
    snap = Snapshot(
        close=90,
        sma_20=95,
        sma_50=100,
        rsi=82,
        volume=3_000_000,
        avg_volume_30=1_000_000,
        change_pct=-3.0,
        crossover=CrossType.DEATH,
    )
    result = compute_score(snap)
    assert result.score == 1
    assert result.rating is Rating.STRONG_SELL
    assert all(r.impact is not Impact.POSITIVE for r in result.reasons)


def test_missing_history_is_neutral():
    snap = Snapshot(
        close=10,
        sma_20=None,
        sma_50=None,
        rsi=None,
        volume=100,
        avg_volume_30=None,
        change_pct=None,
    )
    result = compute_score(snap)
    assert result.score == 5
    assert result.rating is Rating.HOLD


def test_score_breakdown_sums_to_raw_points():
    result = compute_score(snapshot_from(enrich(uptrend())))
    b = result.breakdown
    assert b["trend"] + b["momentum"] + b["volume"] == pytest.approx(result.raw_points)
    assert 1 <= result.score <= 10


def test_uptrend_beats_downtrend():
    up = compute_score(snapshot_from(enrich(uptrend())))
    down = compute_score(snapshot_from(enrich(downtrend())))
    assert up.score > down.score


def test_selling_volume_lowers_score():
    base = uptrend()
    buying = compute_score(snapshot_from(enrich(with_volume_spike(base, 3, 2.0))))
    selling = compute_score(snapshot_from(enrich(with_volume_spike(base, 3, -2.0))))
    assert buying.breakdown["volume"] > selling.breakdown["volume"]


@pytest.mark.parametrize(
    ("score", "rating"),
    [
        (10, Rating.STRONG_BUY),
        (7, Rating.BUY),
        (5, Rating.HOLD),
        (3, Rating.SELL),
        (1, Rating.STRONG_SELL),
    ],
)
def test_rating_bands(score, rating):
    assert rating_for(score) is rating


def test_to_dict_is_json_ready():
    data = compute_score(snapshot_from(enrich(uptrend()))).to_dict()
    assert isinstance(data["rating"], str)
    assert all(isinstance(r["impact"], str) for r in data["reasons"])
