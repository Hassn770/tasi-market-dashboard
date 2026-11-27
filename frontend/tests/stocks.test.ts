import { describe, expect, it } from "vitest";

import {
  ALL_SECTORS,
  filterStocks,
  scoreTone,
  sectorsOf,
  setWatchlistFlag,
  sortStocks,
} from "@/lib/stocks";

import { makeAnalysis } from "./fixtures";

const items = [
  makeAnalysis({ ticker: "2222.SR", name_en: "Saudi Aramco", name_ar: "أرامكو السعودية", sector_en: "Energy", sector_ar: "الطاقة", score: 8, price: 27, change_pct: 1.2, volume: 9e6, rsi: 61, is_watchlist: true }),
  makeAnalysis({ ticker: "1120.SR", name_en: "Al Rajhi Bank", name_ar: "مصرف الراجحي", score: 6, price: 95, change_pct: -0.5, volume: 4e6, rsi: null }),
  makeAnalysis({ ticker: "7010.SR", name_en: "stc", name_ar: "الاتصالات السعودية", sector_en: "Telecommunication", sector_ar: "الاتصالات", score: 9, price: 42, change_pct: null, volume: 2e6, rsi: 72 }),
];

const noFilter = { query: "", sector: ALL_SECTORS, watchlistOnly: false };

describe("filterStocks", () => {
  it("matches ticker, English and Arabic names", () => {
    expect(filterStocks(items, { ...noFilter, query: "2222" }).map((i) => i.company.ticker)).toEqual(["2222.SR"]);
    expect(filterStocks(items, { ...noFilter, query: "RAJHI" })).toHaveLength(1);
    expect(filterStocks(items, { ...noFilter, query: "الراجحي" })).toHaveLength(1);
  });

  it("normalises Arabic hamza forms", () => {
    expect(filterStocks(items, { ...noFilter, query: "ارامكو" })).toHaveLength(1);
  });

  it("filters by sector and watchlist", () => {
    expect(filterStocks(items, { ...noFilter, sector: "Banks" })).toHaveLength(1);
    expect(filterStocks(items, { ...noFilter, watchlistOnly: true }).map((i) => i.company.ticker)).toEqual(["2222.SR"]);
  });
});

describe("sortStocks", () => {
  it("sorts by score descending by default semantics", () => {
    expect(sortStocks(items, "score", "desc").map((i) => i.company.ticker)).toEqual(["7010.SR", "2222.SR", "1120.SR"]);
  });

  it("sorts numerically ascending", () => {
    expect(sortStocks(items, "price", "asc").map((i) => i.quote.price)).toEqual([27, 42, 95]);
  });

  it("keeps nulls last in both directions", () => {
    expect(sortStocks(items, "rsi", "asc").at(-1)?.company.ticker).toBe("1120.SR");
    expect(sortStocks(items, "rsi", "desc").at(-1)?.company.ticker).toBe("1120.SR");
    expect(sortStocks(items, "change_pct", "desc").at(-1)?.company.ticker).toBe("7010.SR");
  });

  it("does not mutate its input", () => {
    const before = items.map((i) => i.company.ticker);
    sortStocks(items, "volume", "asc");
    expect(items.map((i) => i.company.ticker)).toEqual(before);
  });
});

describe("helpers", () => {
  it("lists unique sectors with Arabic names", () => {
    expect(sectorsOf(items)).toEqual([
      { en: "Banks", ar: "البنوك" },
      { en: "Energy", ar: "الطاقة" },
      { en: "Telecommunication", ar: "الاتصالات" },
    ]);
  });

  it("maps scores to tones", () => {
    expect([10, 7, 5, 3, 1].map(scoreTone)).toEqual(["strong", "positive", "neutral", "weak", "very-weak"]);
  });

  it("sets the watchlist flag immutably", () => {
    const data = { items, count: 3, unavailable: [] };
    const next = setWatchlistFlag(data, "1120.SR", true);
    expect(next.items[1]?.company.is_watchlist).toBe(true);
    expect(items[1]?.company.is_watchlist).toBe(false);
    expect(next.items[0]).toBe(items[0]);
  });
});
