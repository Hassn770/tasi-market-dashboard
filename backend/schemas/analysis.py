from pydantic import BaseModel

from schemas.company import CompanyOut


class QuoteOut(BaseModel):
    price: float
    previous_close: float | None
    change: float | None
    change_pct: float | None
    open: float
    high: float
    low: float
    volume: int
    as_of: str


class IndicatorsOut(BaseModel):
    sma_20: float | None
    sma_50: float | None
    rsi_14: float | None
    avg_volume_30: float | None
    volume_ratio: float | None
    crossover: str | None


class ReasonOut(BaseModel):
    pillar: str
    text: str
    impact: str
    points: float


class ScoreOut(BaseModel):
    score: int
    raw_points: float
    rating: str
    breakdown: dict[str, float]
    reasons: list[ReasonOut]


class AnalysisOut(BaseModel):
    company: CompanyOut
    quote: QuoteOut
    indicators: IndicatorsOut
    score: ScoreOut
    data_source: str


class OverviewOut(BaseModel):
    items: list[AnalysisOut]
    unavailable: list[str]
    count: int


class HistoryPoint(BaseModel):
    date: str
    open: float | None
    high: float | None
    low: float | None
    close: float | None
    volume: int
    sma_20: float | None
    sma_50: float | None
    rsi_14: float | None
    avg_volume_30: float | None


class HistoryOut(BaseModel):
    ticker: str
    data_source: str
    points: list[HistoryPoint]


class SyncOut(BaseModel):
    synced: dict[str, int]
    succeeded: int
    failed: list[str]
