import asyncio
from collections.abc import AsyncIterator

import fakeredis
import pandas as pd
import pytest
from httpx import ASGITransport, AsyncClient

from core.config import Settings
from core.container import Container, build_container
from core.exceptions import ProviderRateLimitedError
from main import create_app
from tests.factories import uptrend


class FakeProvider:
    """In-memory price provider; per-ticker frames or errors can be injected."""

    def __init__(self, default: pd.DataFrame | None = None) -> None:
        self.frames: dict[str, pd.DataFrame] = {}
        self.default = default if default is not None else uptrend()
        self.fail: set[str] = set()
        self.rate_limited = False
        self.calls: list[str] = []
        self.previous_close: dict[str, float] = {}

    async def fetch_history(self, ticker: str, period: str) -> pd.DataFrame:
        self.calls.append(ticker)
        await asyncio.sleep(0)
        if self.rate_limited:
            raise ProviderRateLimitedError("Too Many Requests")
        if ticker in self.fail:
            raise ConnectionError("network down")
        return self.frames.get(ticker, self.default).copy()

    async def fetch_fundamentals(self, ticker: str) -> dict:
        self.calls.append(f"fundamentals:{ticker}")
        if self.rate_limited:
            raise ProviderRateLimitedError("Too Many Requests")
        if ticker in self.fail:
            raise ConnectionError("network down")
        return {
            "market_cap": 1.5e12,
            "pe_ratio": 16.4,
            "forward_pe": float("nan"),
            "price_to_book": 4.1,
            "dividend_yield": 5.8,
            "eps": 1.75,
            "beta": None,
            "currency": "SAR",
            "previous_close": self.previous_close.get(ticker),
            "provider_52w_high": 13949.13 if ticker.startswith("^") else None,
            "provider_52w_low": 9903.61 if ticker.startswith("^") else None,
        }


class RecordingNotifier:
    enabled = True

    def __init__(self) -> None:
        self.messages: list[str] = []

    async def send(self, text: str) -> bool:
        self.messages.append(text)
        return True


# Tests run on a 20-company slice of the real universe so each case stays fast.
TEST_TICKERS = frozenset(
    {
        "2222.SR",
        "2380.SR",
        "1120.SR",
        "1180.SR",
        "1010.SR",
        "1060.SR",
        "1150.SR",
        "7010.SR",
        "7020.SR",
        "7030.SR",
        "2010.SR",
        "1211.SR",
        "2020.SR",
        "4013.SR",
        "4002.SR",
        "4190.SR",
        "4003.SR",
        "2082.SR",
        "5110.SR",
        "2280.SR",
    }
)


@pytest.fixture(autouse=True)
def small_universe(monkeypatch):
    import seed.seed as seed_module
    from seed.companies import ALL_SEEDS

    subset = tuple(s for s in ALL_SEEDS if s["is_index"] or s["ticker"] in TEST_TICKERS)
    monkeypatch.setattr(seed_module, "ALL_SEEDS", subset)
    return subset


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(
        environment="test",
        database_url="",
        sqlite_url=f"sqlite+aiosqlite:///{tmp_path / 'test.db'}",
        scanner_enabled=False,
        seed_on_startup=True,
        log_level="WARNING",
    )


@pytest.fixture
def provider() -> FakeProvider:
    return FakeProvider()


@pytest.fixture
def notifier() -> RecordingNotifier:
    return RecordingNotifier()


@pytest.fixture
def redis_client():
    return fakeredis.FakeAsyncRedis()


@pytest.fixture
async def app_and_container(settings, provider, notifier, redis_client):
    holder: dict[str, Container] = {}

    async def factory(s: Settings) -> Container:
        container = await build_container(
            s, provider=provider, redis_client=redis_client, notifier=notifier
        )
        holder["c"] = container
        return container

    app = create_app(settings, container_factory=factory)
    async with app.router.lifespan_context(app):
        yield app, holder["c"]


@pytest.fixture
async def client(app_and_container) -> AsyncIterator[AsyncClient]:
    app, _ = app_and_container
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac


@pytest.fixture
def container(app_and_container) -> Container:
    return app_and_container[1]
