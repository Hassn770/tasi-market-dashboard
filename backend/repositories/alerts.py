"""Data access for alerts."""

from collections.abc import Sequence
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models import Alert


class AlertRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def exists(self, ticker: str, alert_type: str, trade_date: date) -> bool:
        stmt = select(Alert.id).where(
            Alert.ticker == ticker, Alert.alert_type == alert_type, Alert.trade_date == trade_date
        )
        return (await self._session.scalar(stmt.limit(1))) is not None

    async def add(self, alert: Alert) -> Alert:
        self._session.add(alert)
        await self._session.flush()
        return alert

    async def list(
        self,
        *,
        limit: int = 50,
        offset: int = 0,
        ticker: str | None = None,
        alert_type: str | None = None,
    ) -> Sequence[Alert]:
        stmt = select(Alert).order_by(Alert.created_at.desc(), Alert.id.desc())
        if ticker:
            stmt = stmt.where(Alert.ticker == ticker)
        if alert_type:
            stmt = stmt.where(Alert.alert_type == alert_type)
        return (await self._session.scalars(stmt.limit(limit).offset(offset))).all()
