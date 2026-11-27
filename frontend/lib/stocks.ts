// Pure filtering / sorting logic for the stocks table.
import type { Analysis } from "./types";

export type SortKey = "score" | "price" | "change_pct" | "volume" | "rsi" | "ticker";
export type SortDir = "asc" | "desc";

export interface StockFilters {
  query: string;
  sector: string;
  watchlistOnly: boolean;
}

export const ALL_SECTORS = "all";

function normalize(text: string): string {
  // Lower-case and strip Arabic diacritics/tatweel so searches are forgiving.
  return text
    .toLowerCase()
    .normalize("NFKD")
    .replace(/[ً-ٰٟـ]/g, "")
    .replace(/[أإآ]/g, "ا")
    .trim();
}

export function filterStocks(items: Analysis[], filters: StockFilters): Analysis[] {
  const q = normalize(filters.query);
  return items.filter(({ company }) => {
    if (filters.watchlistOnly && !company.is_watchlist) return false;
    if (filters.sector !== ALL_SECTORS && company.sector_en !== filters.sector) return false;
    if (!q) return true;
    return [company.ticker, company.name_en, company.name_ar].some((field) =>
      normalize(field).includes(q),
    );
  });
}

function sortValue(item: Analysis, key: SortKey): number | string | null {
  switch (key) {
    case "score":
      return item.score.score + item.score.raw_points / 100;
    case "price":
      return item.quote.price;
    case "change_pct":
      return item.quote.change_pct;
    case "volume":
      return item.quote.volume;
    case "rsi":
      return item.indicators.rsi_14;
    case "ticker":
      return item.company.ticker;
  }
}

export function sortStocks(items: Analysis[], key: SortKey, dir: SortDir): Analysis[] {
  const factor = dir === "asc" ? 1 : -1;
  return [...items].sort((a, b) => {
    const va = sortValue(a, key);
    const vb = sortValue(b, key);
    if (va === null && vb === null) return 0;
    if (va === null) return 1; // nulls always last
    if (vb === null) return -1;
    if (typeof va === "string" && typeof vb === "string") return va.localeCompare(vb) * factor;
    return ((va as number) - (vb as number)) * factor;
  });
}

export interface SectorOption {
  en: string;
  ar: string;
}

export function sectorsOf(items: Analysis[]): SectorOption[] {
  const map = new Map<string, string>();
  for (const { company } of items) map.set(company.sector_en, company.sector_ar);
  return [...map.entries()]
    .map(([en, ar]) => ({ en, ar }))
    .sort((a, b) => a.en.localeCompare(b.en));
}

export type ScoreTone = "strong" | "positive" | "neutral" | "weak" | "very-weak";

export function scoreTone(score: number): ScoreTone {
  if (score >= 9) return "strong";
  if (score >= 7) return "positive";
  if (score >= 5) return "neutral";
  if (score >= 3) return "weak";
  return "very-weak";
}

export function setWatchlistFlag<T extends { items: Analysis[] }>(
  data: T,
  ticker: string,
  value: boolean,
): T {
  return {
    ...data,
    items: data.items.map((item) =>
      item.company.ticker === ticker
        ? { ...item, company: { ...item.company, is_watchlist: value } }
        : item,
    ),
  };
}
