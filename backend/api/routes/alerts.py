from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import get_container, get_session
from core.container import Container
from models import AlertType
from repositories.alerts import AlertRepository
from repositories.companies import normalize_ticker
from schemas.alert import AlertOut, ScanOut

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertOut], summary="Recent alerts, newest first")
async def list_alerts(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    ticker: str | None = Query(None),
    alert_type: AlertType | None = Query(None),
    session: AsyncSession = Depends(get_session),
) -> list[AlertOut]:
    alerts = await AlertRepository(session).list(
        limit=limit,
        offset=offset,
        ticker=normalize_ticker(ticker) if ticker else None,
        alert_type=alert_type.value if alert_type else None,
    )
    return [AlertOut.model_validate(a) for a in alerts]


@router.post("/scan", response_model=ScanOut, summary="Run the alert engine now")
async def scan_alerts(
    refresh: bool = Query(False, description="Bypass cache and pull fresh prices"),
    container: Container = Depends(get_container),
) -> ScanOut:
    created = await container.alerts.scan(force_refresh=refresh)
    return ScanOut(new_alerts=[AlertOut.model_validate(a) for a in created], count=len(created))
