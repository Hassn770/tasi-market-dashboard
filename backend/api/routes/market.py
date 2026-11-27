from fastapi import APIRouter, Depends, Query

from api.deps import get_container
from core.container import Container
from schemas.analysis import AnalysisOut, HistoryOut, OverviewOut, SyncOut

router = APIRouter(tags=["market"])


@router.get("/market/index", response_model=AnalysisOut, summary="TASI index snapshot")
async def market_index(container: Container = Depends(get_container)) -> dict:
    return await container.analytics.index_summary()


@router.get("/market/overview", response_model=OverviewOut, summary="Scored overview of all stocks")
async def market_overview(
    watchlist: bool = Query(False, description="Only watchlist companies"),
    container: Container = Depends(get_container),
) -> dict:
    return await container.analytics.overview(watchlist_only=watchlist)


@router.post("/market/sync", response_model=SyncOut, summary="Force-refresh all price history")
async def market_sync(container: Container = Depends(get_container)) -> SyncOut:
    synced = await container.market_data.sync_all()
    return SyncOut(
        synced=synced,
        succeeded=sum(1 for v in synced.values() if v > 0),
        failed=[t for t, v in synced.items() if v == 0],
    )


@router.get("/stocks/{ticker}/analysis", response_model=AnalysisOut, summary="Indicators + score")
async def stock_analysis(ticker: str, container: Container = Depends(get_container)) -> dict:
    return await container.analytics.analyze(ticker)


@router.get("/stocks/{ticker}/history", response_model=HistoryOut, summary="Chart series")
async def stock_history(
    ticker: str,
    days: int = Query(180, ge=5, le=400, description="Number of trading sessions"),
    container: Container = Depends(get_container),
) -> dict:
    return await container.analytics.history_series(ticker, days)
