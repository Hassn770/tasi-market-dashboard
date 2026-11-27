from fastapi import APIRouter, Depends, Query

from api.deps import get_container
from core.container import Container
from schemas.analysis import AnalysisOut, MarketSummaryOut, OverviewOut, SyncOut

router = APIRouter(prefix="/market", tags=["market"])


@router.get("/summary", response_model=MarketSummaryOut, summary="Index, status and top movers")
async def market_summary(container: Container = Depends(get_container)) -> dict:
    return await container.analytics.market_summary()


@router.get("/index", response_model=AnalysisOut, summary="TASI index snapshot")
async def market_index(container: Container = Depends(get_container)) -> dict:
    return await container.analytics.index_summary()


@router.get("/overview", response_model=OverviewOut, summary="Scored overview of all stocks")
async def market_overview(
    watchlist: bool = Query(False, description="Only watchlist companies"),
    container: Container = Depends(get_container),
) -> dict:
    return await container.analytics.overview(watchlist_only=watchlist)


@router.post("/sync", response_model=SyncOut, summary="Force-refresh all price history")
async def market_sync(container: Container = Depends(get_container)) -> SyncOut:
    synced = await container.market_data.sync_all()
    return SyncOut(
        synced=synced,
        succeeded=sum(1 for v in synced.values() if v > 0),
        failed=[t for t, v in synced.items() if v == 0],
    )
