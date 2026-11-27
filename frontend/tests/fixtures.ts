import type { Analysis } from "@/lib/types";

export function makeAnalysis(overrides: {
  ticker: string;
  name_en?: string;
  name_ar?: string;
  sector_en?: string;
  sector_ar?: string;
  is_watchlist?: boolean;
  price?: number;
  change_pct?: number | null;
  volume?: number;
  rsi?: number | null;
  score?: number;
  raw?: number;
}): Analysis {
  return {
    company: {
      ticker: overrides.ticker,
      name_en: overrides.name_en ?? overrides.ticker,
      name_ar: overrides.name_ar ?? "شركة",
      sector_en: overrides.sector_en ?? "Banks",
      sector_ar: overrides.sector_ar ?? "البنوك",
      is_watchlist: overrides.is_watchlist ?? false,
      is_index: false,
    },
    quote: {
      price: overrides.price ?? 10,
      previous_close: 10,
      change: 0,
      change_pct: overrides.change_pct === undefined ? 0 : overrides.change_pct,
      open: 10,
      high: 10,
      low: 10,
      volume: overrides.volume ?? 1000,
      as_of: "2026-11-26",
    },
    indicators: {
      sma_20: 9,
      sma_50: 8,
      rsi_14: overrides.rsi === undefined ? 55 : overrides.rsi,
      avg_volume_30: 1000,
      volume_ratio: 1,
      crossover: null,
    },
    score: {
      score: overrides.score ?? 5,
      raw_points: overrides.raw ?? (overrides.score ?? 5),
      rating: "Neutral",
      breakdown: {},
      reasons: [],
    },
    data_source: "live",
  };
}
