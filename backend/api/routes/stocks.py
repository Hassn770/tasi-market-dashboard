from fastapi import APIRouter, Depends, Query

from api.deps import get_container
from core.container import Container
from schemas.analysis import AnalysisOut, HistoryOut, StockDetailOut

router = APIRouter(prefix="/stocks", tags=["stocks"])


@router.get("", response_model=list[AnalysisOut], summary="All scored stocks, best first")
async def list_stocks(
    watchlist: bool = Query(False, description="Only watchlist companies"),
    sector: str | None = Query(None, description="Filter by English sector name"),
    container: Container = Depends(get_container),
) -> list[dict]:
    overview = await container.analytics.overview(watchlist_only=watchlist)
    items = overview["items"]
    if sector:
        items = [i for i in items if i["company"]["sector_en"].lower() == sector.lower()]
    return items


@router.get("/{ticker}", response_model=StockDetailOut, summary="Analysis + fundamentals")
async def stock_detail(ticker: str, container: Container = Depends(get_container)) -> dict:
    return await container.analytics.stock_detail(ticker)


@router.get("/{ticker}/analysis", response_model=AnalysisOut, summary="Indicators + score")
async def stock_analysis(ticker: str, container: Container = Depends(get_container)) -> dict:
    return await container.analytics.analyze(ticker)


@router.get("/{ticker}/history", response_model=HistoryOut, summary="Chart series")
async def stock_history(
    ticker: str,
    days: int = Query(180, ge=5, le=400, description="Number of trading sessions"),
    container: Container = Depends(get_container),
) -> dict:
    return await container.analytics.history_series(ticker, days)
