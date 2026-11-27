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
  up: "#2dd4bf",
  down: "#f97362",
  upVolume: "rgba(45, 212, 191, 0.40)",
  downVolume: "rgba(249, 115, 98, 0.40)",
  sma20: "#e8b04b",
  sma50: "#8fb8ff",
  rsi: "#d9c08f",
  grid: "#171a17",
  border: "#262a26",
  text: "#a9b0a6",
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
