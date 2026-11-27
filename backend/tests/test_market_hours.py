from datetime import datetime

import pytest

from services.market_hours import RIYADH_TZ, cache_ttl, is_market_open


def riyadh(*args) -> datetime:
    return datetime(*args, tzinfo=RIYADH_TZ)


@pytest.mark.parametrize(
    ("moment", "expected"),
    [
        (riyadh(2026, 11, 29, 10, 0), True),  # Sunday open
        (riyadh(2026, 11, 26, 14, 59), True),  # Thursday before close
        (riyadh(2026, 11, 26, 15, 0), False),  # Thursday at close
        (riyadh(2026, 11, 29, 9, 59), False),  # Sunday pre-open
        (riyadh(2026, 11, 27, 11, 0), False),  # Friday
        (riyadh(2026, 11, 28, 11, 0), False),  # Saturday
    ],
)
def test_is_market_open(moment, expected):
    assert is_market_open(moment) is expected


def test_cache_ttl_switches_with_session():
    assert cache_ttl(300, 3600, riyadh(2026, 11, 30, 12, 0)) == 300
    assert cache_ttl(300, 3600, riyadh(2026, 11, 27, 12, 0)) == 3600
