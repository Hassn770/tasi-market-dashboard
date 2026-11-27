import { describe, expect, it } from "vitest";

import {
  formatCompact,
  formatDividendYield,
  formatMarketCap,
  formatPct,
  formatPrice,
  formatRatio,
  formatRelativeTime,
  tickerCode,
} from "@/lib/format";

describe("format", () => {
  it("formats prices and missing values", () => {
    expect(formatPrice(1234.5)).toBe("1,234.50");
    expect(formatPrice(null)).toBe("—");
    expect(formatPrice(Number.NaN)).toBe("—");
  });

  it("formats signed percentages", () => {
    expect(formatPct(1.234)).toBe("+1.23%");
    expect(formatPct(-0.5)).toBe("−0.50%");
    expect(formatPct(0)).toBe("0.00%");
  });

  it("formats compact numbers and market caps", () => {
    expect(formatCompact(1_500_000)).toBe("1.50M");
    expect(formatCompact(6.6e12)).toBe("6.60T");
    expect(formatCompact(950)).toBe("950");
    expect(formatMarketCap(2.5e11)).toBe("250B SAR");
  });

  it("handles both yfinance dividend yield conventions", () => {
    expect(formatDividendYield(0.058)).toBe("5.80%");
    expect(formatDividendYield(5.8)).toBe("5.80%");
  });

  it("formats ratios and tickers", () => {
    expect(formatRatio(2.44)).toBe("2.4x");
    expect(tickerCode("2222.SR")).toBe("2222");
    expect(tickerCode("^TASI.SR")).toBe("^TASI");
  });

  it("formats relative time", () => {
    const now = new Date("2026-11-27T12:00:00Z");
    expect(formatRelativeTime("2026-11-27T11:59:50Z", now)).toBe("just now");
    expect(formatRelativeTime("2026-11-27T11:30:00Z", now)).toBe("30m ago");
    expect(formatRelativeTime("2026-11-27T07:00:00Z", now)).toBe("5h ago");
    expect(formatRelativeTime("2026-11-24T12:00:00Z", now)).toBe("3d ago");
  });
});
