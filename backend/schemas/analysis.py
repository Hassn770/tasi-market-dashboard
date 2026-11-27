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


class FundamentalsOut(BaseModel):
    market_cap: float | None
    pe_ratio: float | None
    forward_pe: float | None
    price_to_book: float | None
    dividend_yield: float | None
    eps: float | None
    beta: float | None
    currency: str | None
    previous_close: float | None = None
    fifty_two_week_high: float | None
    fifty_two_week_low: float | None
    pct_from_52w_high: float | None


class StockDetailOut(AnalysisOut):
    fundamentals: FundamentalsOut


class MoverOut(BaseModel):
    company: CompanyOut
    quote: QuoteOut
    score: int


class MarketSummaryOut(BaseModel):
    index: AnalysisOut | None
    market_open: bool
    server_time: str
    top_gainer: MoverOut | None
    top_loser: MoverOut | None
    most_active: MoverOut | None
    advancers: int
    decliners: int
    rating_distribution: dict[str, int]
    tracked: int
