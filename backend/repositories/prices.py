"""Data access for daily OHLCV bars."""

from datetime import date

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from models import PriceHistory
from services.indicators import OHLCV_COLUMNS


class PriceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def upsert_frame(self, ticker: str, frame: pd.DataFrame) -> int:
        """Insert or update every bar of an OHLCV frame (indexed by date). Returns row count."""
        if frame.empty:
            return 0
        rows = [
            {
                "ticker": ticker,
                "date": pd.Timestamp(idx).date(),
                "open": float(row.open),
                "high": float(row.high),
                "low": float(row.low),
                "close": float(row.close),
                "volume": int(row.volume),
            }
            for idx, row in frame.iterrows()
        ]
        dialect = self._session.bind.dialect.name
        insert_fn = pg_insert if dialect == "postgresql" else sqlite_insert
        stmt = insert_fn(PriceHistory)
        stmt = stmt.on_conflict_do_update(
            index_elements=["ticker", "date"],
            set_={col: getattr(stmt.excluded, col) for col in OHLCV_COLUMNS},
        )
        # Chunk to stay below parameter limits of SQLite / asyncpg.
        chunk = 500
        for start in range(0, len(rows), chunk):
            await self._session.execute(stmt, rows[start : start + chunk])
        return len(rows)

    async def load_frame(self, ticker: str, since: date | None = None) -> pd.DataFrame:
        """Load stored bars as an OHLCV frame indexed by date (ascending)."""
        stmt = select(PriceHistory).where(PriceHistory.ticker == ticker)
        if since is not None:
            stmt = stmt.where(PriceHistory.date >= since)
        stmt = stmt.order_by(PriceHistory.date)
        records = (await self._session.scalars(stmt)).all()
        if not records:
            return pd.DataFrame(
                columns=list(OHLCV_COLUMNS), index=pd.DatetimeIndex([], name="date")
            )
        frame = pd.DataFrame(
            {
                "open": [r.open for r in records],
                "high": [r.high for r in records],
                "low": [r.low for r in records],
                "close": [r.close for r in records],
                "volume": [r.volume for r in records],
            },
            index=pd.DatetimeIndex([pd.Timestamp(r.date) for r in records], name="date"),
        )
        return frame

    async def counts_by_ticker(self) -> dict[str, int]:
        """Stored bar count per ticker, in one query."""
        stmt = select(PriceHistory.ticker, func.count()).group_by(PriceHistory.ticker)
        return {ticker: int(count) for ticker, count in (await self._session.execute(stmt)).all()}

    async def load_frames(
        self, tickers: list[str], since: date | None = None
    ) -> dict[str, pd.DataFrame]:
        """Load many tickers' bars in one query (used to build the overview in one pass)."""
        if not tickers:
            return {}
        stmt = select(
            PriceHistory.ticker,
            PriceHistory.date,
            PriceHistory.open,
            PriceHistory.high,
            PriceHistory.low,
            PriceHistory.close,
            PriceHistory.volume,
        ).where(PriceHistory.ticker.in_(tickers))
        if since is not None:
            stmt = stmt.where(PriceHistory.date >= since)
        rows = (await self._session.execute(stmt)).all()
        if not rows:
            return {}
        table = pd.DataFrame(rows, columns=["ticker", "date", *OHLCV_COLUMNS])
        table["date"] = pd.to_datetime(table["date"])
        out: dict[str, pd.DataFrame] = {}
        for ticker, part in table.groupby("ticker", sort=False):
            frame = part.drop(columns="ticker").set_index("date").sort_index()
            frame.index.name = "date"
            out[str(ticker)] = frame.astype(
                {"open": float, "high": float, "low": float, "close": float, "volume": "int64"}
            )
        return out

    async def latest_date(self, ticker: str) -> date | None:
        stmt = select(func.max(PriceHistory.date)).where(PriceHistory.ticker == ticker)
        return await self._session.scalar(stmt)
