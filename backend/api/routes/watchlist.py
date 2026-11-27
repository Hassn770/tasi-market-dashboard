from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import get_container, get_session
from core.container import Container
from repositories.companies import CompanyRepository
from schemas.company import CompanyOut

router = APIRouter(prefix="/watchlist", tags=["watchlist"])


async def _set(ticker: str, value: bool, session: AsyncSession, container: Container) -> CompanyOut:
    company = await CompanyRepository(session).set_watchlist(ticker, value)
    await session.commit()
    await container.cache.delete_pattern("overview*")
    return CompanyOut.model_validate(company)


@router.get("", response_model=list[CompanyOut], summary="Watchlist companies")
async def get_watchlist(session: AsyncSession = Depends(get_session)) -> list[CompanyOut]:
    companies = await CompanyRepository(session).list(watchlist_only=True)
    return [CompanyOut.model_validate(c) for c in companies]


@router.post("/{ticker}", response_model=CompanyOut, summary="Add to watchlist (idempotent)")
async def add_to_watchlist(
    ticker: str,
    session: AsyncSession = Depends(get_session),
    container: Container = Depends(get_container),
) -> CompanyOut:
    return await _set(ticker, True, session, container)


@router.delete("/{ticker}", response_model=CompanyOut, summary="Remove from watchlist")
async def remove_from_watchlist(
    ticker: str,
    session: AsyncSession = Depends(get_session),
    container: Container = Depends(get_container),
) -> CompanyOut:
    return await _set(ticker, False, session, container)
