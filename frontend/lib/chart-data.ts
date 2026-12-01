// Transform API history points into lightweight-charts series data.
import type { HistoryPoint } from "./types";

export interface TimeValue {
  time: string;
  value?: number;
  color?: string;
}

export interface Candle {
  time: string;
  open: number;
  high: number;
  low: number;
  close: number;
}

export const CHART_COLORS = {
  up: "#008571",
  down: "#c2412f",
  upVolume: "rgba(0, 133, 113, 0.35)",
  downVolume: "rgba(194, 65, 47, 0.35)",
  sma20: "#8a5a0c",
  sma50: "#2f5fb3",
  rsi: "#6f6b63",
  grid: "#efebe2",
  border: "#c1bdb5",
  text: "#56524b",
} as const;

export function toCandles(points: HistoryPoint[]): Candle[] {
  return points
    .filter((p) => p.open !== null && p.high !== null && p.low !== null && p.close !== null)
    .map((p) => ({
      time: p.date,
      open: p.open as number,
      high: p.high as number,
      low: p.low as number,
      close: p.close as number,
    }));
}

/** Line data; null values become whitespace points so the time axis stays aligned. */
export function toLine(points: HistoryPoint[], field: "sma_20" | "sma_50" | "rsi_14"): TimeValue[] {
  return points.map((p) => {
    const value = p[field];
    return value === null ? { time: p.date } : { time: p.date, value };
  });
}

export function toVolume(points: HistoryPoint[]): TimeValue[] {
  return points.map((p, i) => {
    const prevClose = i > 0 ? points[i - 1]?.close ?? null : p.open;
    const up = p.close !== null && prevClose !== null ? p.close >= prevClose : true;
    return { time: p.date, value: p.volume, color: up ? CHART_COLORS.upVolume : CHART_COLORS.downVolume };
  });
}
