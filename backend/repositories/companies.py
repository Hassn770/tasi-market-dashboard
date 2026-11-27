"""Data access for companies."""

from collections.abc import Sequence
from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.exceptions import CompanyNotFoundError
from models import Company

if TYPE_CHECKING:
    from seed.companies import CompanySeed


def normalize_ticker(raw: str) -> str:
    """Accept '2222', '2222.sr' or '2222.SR' and return '2222.SR'. Index tickers pass through."""
    cleaned = raw.strip().upper()
    if cleaned.startswith("^") or cleaned.endswith(".SR"):
        return cleaned
    return f"{cleaned}.SR"


class CompanyRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list(
        self,
        *,
        watchlist_only: bool = False,
        sector: str | None = None,
        include_index: bool = False,
    ) -> Sequence[Company]:
        stmt = select(Company).order_by(Company.sector_en, Company.ticker)
        if not include_index:
            stmt = stmt.where(Company.is_index.is_(False))
        if watchlist_only:
            stmt = stmt.where(Company.is_watchlist.is_(True))
        if sector:
            stmt = stmt.where(Company.sector_en == sector)
        return (await self._session.scalars(stmt)).all()

    async def get(self, ticker: str) -> Company | None:
        return await self._session.get(Company, normalize_ticker(ticker))

    async def get_or_raise(self, ticker: str) -> Company:
        company = await self.get(ticker)
        if company is None:
            raise CompanyNotFoundError(normalize_ticker(ticker))
        return company

    async def get_index(self) -> Company | None:
        stmt = select(Company).where(Company.is_index.is_(True)).limit(1)
        return await self._session.scalar(stmt)

    async def set_watchlist(self, ticker: str, is_watchlist: bool) -> Company:
        company = await self.get_or_raise(ticker)
        company.is_watchlist = is_watchlist
        await self._session.flush()
        return company

    async def upsert_from_seed(self, seed: "CompanySeed") -> bool:
        """Create the company if missing, else refresh its names and sector. True if created."""
        existing = await self._session.get(Company, seed["ticker"])
        if existing is None:
            self._session.add(Company(**seed))
            await self._session.flush()
            return True
        existing.name_en = seed["name_en"]
        existing.name_ar = seed["name_ar"]
        existing.sector_en = seed["sector_en"]
        existing.sector_ar = seed["sector_ar"]
        existing.is_index = seed["is_index"]
        return False

    async def count(self) -> int:
        return len((await self._session.scalars(select(Company.ticker))).all())
