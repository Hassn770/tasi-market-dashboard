from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticker: str
    alert_type: str
    message: str
    volume_ratio: float | None
    price: float | None
    trade_date: date
    created_at: datetime


class ScanOut(BaseModel):
    new_alerts: list[AlertOut]
    count: int
