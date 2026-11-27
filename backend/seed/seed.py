"""Seed the database with the TASI universe and (optionally) price history.

Usage:
    python -m seed.seed                 # companies only (idempotent)
    python -m seed.seed --with-history  # also download and store OHLCV from yfinance
"""

import argparse
import asyncio
import logging

from sqlalchemy.ext.asyncio import AsyncSession

from core.config import get_settings
from core.database import create_engine_with_fallback, init_models, make_session_factory
from core.logging import configure_logging
from repositories.companies import CompanyRepository
from seed.companies import ALL_SEEDS

logger = logging.getLogger(__name__)


async def seed_companies(session: AsyncSession) -> int:
    """Insert or refresh every seed company. Existing watchlist flags are preserved."""
    repo = CompanyRepository(session)
    created = 0
    for seed in ALL_SEEDS:
        if await repo.upsert_from_seed(seed):
            created += 1
    await session.commit()
    logger.info("Seeded companies: %d new, %d total", created, len(ALL_SEEDS))
    return created


async def _run(with_history: bool) -> None:
    from services.cache import NullCache
    from services.market_data import MarketDataService, YFinanceProvider

    settings = get_settings()
    configure_logging(settings.log_level)
    engine = await create_engine_with_fallback(settings)
    await init_models(engine)
    factory = make_session_factory(engine)
    try:
        async with factory() as session:
            await seed_companies(session)
        if with_history:
            service = MarketDataService(settings, YFinanceProvider(), NullCache(), factory)
            results = await service.sync_all()
            ok = sum(1 for count in results.values() if count > 0)
            logger.info("Synced price history for %d/%d tickers", ok, len(results))
    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--with-history", action="store_true", help="download OHLCV history")
    args = parser.parse_args()
    asyncio.run(_run(args.with_history))


if __name__ == "__main__":
    main()
