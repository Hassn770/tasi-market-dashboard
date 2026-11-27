import { describe, expect, it } from "vitest";

import { CHART_COLORS, toCandles, toLine, toVolume } from "@/lib/chart-data";
import type { HistoryPoint } from "@/lib/types";

const point = (date: string, close: number | null, extra: Partial<HistoryPoint> = {}): HistoryPoint => ({
  date,
  open: close,
  high: close,
  low: close,
  close,
  volume: 100,
  sma_20: null,
  sma_50: null,
  rsi_14: null,
  avg_volume_30: null,
  ...extra,
});

describe("chart data", () => {
  const points = [point("2026-11-24", 10), point("2026-11-25", 9, { sma_20: 9.5 }), point("2026-11-26", null)];

  it("drops incomplete candles", () => {
    expect(toCandles(points)).toHaveLength(2);
  });

  it("keeps whitespace points for null indicator values", () => {
    expect(toLine(points, "sma_20")).toEqual([
      { time: "2026-11-24" },
      { time: "2026-11-25", value: 9.5 },
      { time: "2026-11-26" },
    ]);
  });

  it("colours volume by direction", () => {
    const vol = toVolume(points);
    expect(vol[0]?.color).toBe(CHART_COLORS.upVolume);
    expect(vol[1]?.color).toBe(CHART_COLORS.downVolume);
  });
});
