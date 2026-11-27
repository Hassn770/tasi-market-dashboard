"""Deterministic synthetic market data for tests."""

import numpy as np
import pandas as pd


def make_ohlcv(
    closes: list[float] | np.ndarray,
    volumes: list[int] | np.ndarray | None = None,
    end: str = "2026-11-26",
) -> pd.DataFrame:
    closes = np.asarray(closes, dtype=float)
    n = len(closes)
    index = pd.bdate_range(end=end, periods=n, name="date")
    if volumes is None:
        volumes = np.full(n, 1_000_000)
    return pd.DataFrame(
        {
            "open": closes * 0.995,
            "high": closes * 1.01,
            "low": closes * 0.99,
            "close": closes,
            "volume": np.asarray(volumes, dtype="int64"),
        },
        index=index,
    )


def uptrend(n: int = 120, start: float = 30.0, step: float = 0.1) -> pd.DataFrame:
    """Steady uptrend with mild noise, normal volume."""
    rng = np.random.default_rng(7)
    closes = start + np.arange(n) * step + rng.normal(0, 0.05, n)
    return make_ohlcv(closes)


def downtrend(n: int = 120, start: float = 60.0, step: float = 0.15) -> pd.DataFrame:
    rng = np.random.default_rng(11)
    closes = start - np.arange(n) * step + rng.normal(0, 0.05, n)
    return make_ohlcv(closes)


def with_volume_spike(frame: pd.DataFrame, multiple: float, price_move_pct: float) -> pd.DataFrame:
    """Return a copy whose last bar has `multiple` x the prior volume and a given move."""
    out = frame.copy()
    out.iloc[-1, out.columns.get_loc("volume")] = int(out["volume"].iloc[-31:-1].mean() * multiple)
    prev_close = out["close"].iloc[-2]
    out.iloc[-1, out.columns.get_loc("close")] = prev_close * (1 + price_move_pct / 100)
    return out
