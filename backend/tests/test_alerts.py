import numpy as np

from core.config import Settings
from models import AlertType, Company
from services.alerts import evaluate_rules
from services.indicators import enrich
from tests.factories import make_ohlcv, uptrend, with_volume_spike

COMPANY = Company(
    ticker="2222.SR",
    name_en="Saudi Aramco",
    name_ar="أرامكو السعودية",
    sector_en="Energy",
    sector_ar="الطاقة",
    is_watchlist=True,
    is_index=False,
)
SETTINGS = Settings(database_url="", scanner_enabled=False)


def _types(candidates):
    return {c.alert_type for c in candidates}


def test_volume_spike_detected_with_ratio():
    frame = enrich(with_volume_spike(uptrend(), 2.4, 1.5))
    candidates = evaluate_rules(COMPANY, frame, SETTINGS)
    spike = next(c for c in candidates if c.alert_type is AlertType.VOLUME_SPIKE)
    assert spike.volume_ratio == 2.4
    assert "2.4x the 30-day average" in spike.message
    assert "up 1.50%" in spike.message


def test_normal_volume_no_spike():
    frame = enrich(with_volume_spike(uptrend(), 1.5, 1.0))
    assert AlertType.VOLUME_SPIKE not in _types(evaluate_rules(COMPANY, frame, SETTINGS))


def test_rsi_overbought_crossing():
    closes = np.concatenate([np.full(40, 50.0) + np.tile([0.5, -0.5], 20), np.linspace(50, 58, 8)])
    frame = enrich(make_ohlcv(closes))
    crossed = frame.index[(frame["rsi"].shift(1) <= 70) & (frame["rsi"] > 70)][0]
    candidates = evaluate_rules(COMPANY, frame.loc[:crossed], SETTINGS)
    assert AlertType.RSI_OVERBOUGHT in _types(candidates)


def test_golden_cross_alert():
    closes = np.concatenate([np.linspace(50, 40, 60), np.linspace(40, 60, 25)])
    frame = enrich(make_ohlcv(closes))
    spread = frame["sma_20"] - frame["sma_50"]
    crossed = frame.index[(spread.shift(1) <= 0) & (spread > 0)][0]
    assert AlertType.GOLDEN_CROSS in _types(evaluate_rules(COMPANY, frame.loc[:crossed], SETTINGS))


async def test_scan_persists_dedupes_and_notifies(container, provider, notifier):
    provider.frames["2222.SR"] = with_volume_spike(uptrend(), 3.2, 2.0)
    first = await container.alerts.scan(force_refresh=True)
    spikes = [a for a in first if a.alert_type == AlertType.VOLUME_SPIKE]
    assert [a.ticker for a in spikes] == ["2222.SR"]
    assert any("أرامكو" in m for m in notifier.messages)

    sent = len(notifier.messages)
    second = await container.alerts.scan(force_refresh=True)
    assert second == []
    assert len(notifier.messages) == sent
