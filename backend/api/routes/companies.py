from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import get_container, get_session
from core.container import Container
from repositories.companies import CompanyRepository
from schemas.company import CompanyOut, WatchlistUpdate

router = APIRouter(prefix="/companies", tags=["companies"])


@router.get("", response_model=list[CompanyOut], summary="List tracked companies")
async def list_companies(
    watchlist: bool = Query(False, description="Only watchlist companies"),
    sector: str | None = Query(None, description="Filter by English sector name"),
    session: AsyncSession = Depends(get_session),
) -> list[CompanyOut]:
    companies = await CompanyRepository(session).list(watchlist_only=watchlist, sector=sector)
    return [CompanyOut.model_validate(c) for c in companies]


@router.get("/{ticker}", response_model=CompanyOut, summary="Get one company")
async def get_company(ticker: str, session: AsyncSession = Depends(get_session)) -> CompanyOut:
    return CompanyOut.model_validate(await CompanyRepository(session).get_or_raise(ticker))


@router.patch("/{ticker}/watchlist", response_model=CompanyOut, summary="Add/remove from watchlist")
async def update_watchlist(
    ticker: str,
    body: WatchlistUpdate,
    session: AsyncSession = Depends(get_session),
    container: Container = Depends(get_container),
) -> CompanyOut:
    company = await CompanyRepository(session).set_watchlist(ticker, body.is_watchlist)
    await session.commit()
    await container.cache.delete_pattern("overview*")
    return CompanyOut.model_validate(company)
