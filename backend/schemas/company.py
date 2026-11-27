from pydantic import BaseModel, ConfigDict


class CompanyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    ticker: str
    name_en: str
    name_ar: str
    sector_en: str
    sector_ar: str
    is_watchlist: bool
    is_index: bool


class WatchlistUpdate(BaseModel):
    is_watchlist: bool
