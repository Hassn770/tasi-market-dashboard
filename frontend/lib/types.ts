// Types mirroring the FastAPI response models (backend/schemas).

export type Impact = "positive" | "negative" | "neutral";
export type DataSource = "live" | "cache" | "database";
export type AlertType =
  | "volume_spike"
  | "golden_cross"
  | "death_cross"
  | "rsi_overbought"
  | "rsi_oversold";

export interface Company {
  ticker: string;
  name_en: string;
  name_ar: string;
  sector_en: string;
  sector_ar: string;
  is_watchlist: boolean;
  is_index: boolean;
}

export interface Quote {
  price: number;
  previous_close: number | null;
  change: number | null;
  change_pct: number | null;
  open: number;
  high: number;
  low: number;
  volume: number;
  as_of: string;
}

export interface Indicators {
  sma_20: number | null;
  sma_50: number | null;
  rsi_14: number | null;
  avg_volume_30: number | null;
  volume_ratio: number | null;
  crossover: "golden_cross" | "death_cross" | null;
}

export interface Reason {
  pillar: "trend" | "momentum" | "volume";
  text: string;
  impact: Impact;
  points: number;
}

export interface Score {
  score: number;
  raw_points: number;
  rating: string;
  breakdown: Record<string, number>;
  reasons: Reason[];
}

export interface Analysis {
  company: Company;
  quote: Quote;
  indicators: Indicators;
  score: Score;
  data_source: DataSource;
}

export interface Overview {
  items: Analysis[];
  unavailable: string[];
  count: number;
}

export interface Fundamentals {
  market_cap: number | null;
  pe_ratio: number | null;
  forward_pe: number | null;
  price_to_book: number | null;
  dividend_yield: number | null;
  eps: number | null;
  beta: number | null;
  currency: string | null;
  fifty_two_week_high: number | null;
  fifty_two_week_low: number | null;
  pct_from_52w_high: number | null;
}

export interface StockDetail extends Analysis {
  fundamentals: Fundamentals;
}

export interface HistoryPoint {
  date: string;
  open: number | null;
  high: number | null;
  low: number | null;
  close: number | null;
  volume: number;
  sma_20: number | null;
  sma_50: number | null;
  rsi_14: number | null;
  avg_volume_30: number | null;
}

export interface History {
  ticker: string;
  data_source: DataSource;
  points: HistoryPoint[];
}

export interface Mover {
  company: Company;
  quote: Quote;
  score: number;
}

export interface MarketSummary {
  index: Analysis | null;
  market_open: boolean;
  server_time: string;
  top_gainer: Mover | null;
  top_loser: Mover | null;
  most_active: Mover | null;
  advancers: number;
  decliners: number;
  rating_distribution: Record<string, number>;
  tracked: number;
}

export interface Alert {
  id: number;
  ticker: string;
  alert_type: AlertType;
  message: string;
  volume_ratio: number | null;
  price: number | null;
  trade_date: string;
  created_at: string;
}

export interface ScanResult {
  new_alerts: Alert[];
  count: number;
}

export interface Health {
  status: "ok" | "degraded";
  database: string;
  database_backend: string;
  redis: string;
  market_open: boolean;
  cache_ttl_seconds: number;
  provider_rate_limited: boolean;
  telegram_enabled: boolean;
}
