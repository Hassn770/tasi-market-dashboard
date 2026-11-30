"use client";

import {
  CandlestickSeries,
  ColorType,
  CrosshairMode,
  HistogramSeries,
  LineSeries,
  LineStyle,
  createChart,
  type IChartApi,
  type ISeriesApi,
  type MouseEventParams,
  type Time,
} from "lightweight-charts";
import { useEffect, useRef, useState } from "react";

import { CHART_COLORS, toCandles, toLine, toVolume } from "@/lib/chart-data";
import { formatCompact, formatPrice } from "@/lib/format";
import type { HistoryPoint } from "@/lib/types";

interface StockChartProps {
  points: HistoryPoint[];
  showSma20: boolean;
  showSma50: boolean;
}

interface SeriesRefs {
  candles: ISeriesApi<"Candlestick">;
  sma20: ISeriesApi<"Line">;
  sma50: ISeriesApi<"Line">;
  volume: ISeriesApi<"Histogram">;
  rsi: ISeriesApi<"Line">;
}

/** Candlesticks + SMA overlays, volume and RSI(14) in three synchronised panes. */
export function StockChart({ points, showSma20, showSma50 }: StockChartProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const seriesRef = useRef<SeriesRefs | null>(null);
  const [hover, setHover] = useState<HistoryPoint | null>(null);
  const byDate = useRef(new Map<string, HistoryPoint>());

  // Create the chart once.
  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const chart = createChart(container, {
      autoSize: true,
      layout: {
        background: { type: ColorType.Solid, color: "transparent" },
        textColor: CHART_COLORS.text,
        fontSize: 11,
        panes: { separatorColor: CHART_COLORS.border, enableResize: true },
      },
      grid: {
        vertLines: { color: CHART_COLORS.grid },
        horzLines: { color: CHART_COLORS.grid },
      },
      crosshair: { mode: CrosshairMode.Normal },
      rightPriceScale: { borderColor: CHART_COLORS.border },
      timeScale: { borderColor: CHART_COLORS.border, rightOffset: 3 },
    });

    const candles = chart.addSeries(CandlestickSeries, {
      upColor: CHART_COLORS.up,
      downColor: CHART_COLORS.down,
      wickUpColor: CHART_COLORS.up,
      wickDownColor: CHART_COLORS.down,
      borderVisible: false,
    });
    const lineOpts = { lineWidth: 2 as const, priceLineVisible: false, lastValueVisible: false };
    const sma20 = chart.addSeries(LineSeries, { ...lineOpts, color: CHART_COLORS.sma20 });
    const sma50 = chart.addSeries(LineSeries, { ...lineOpts, color: CHART_COLORS.sma50 });
    const volume = chart.addSeries(
      HistogramSeries,
      { priceFormat: { type: "volume" }, priceLineVisible: false, lastValueVisible: false },
      1,
    );
    const rsi = chart.addSeries(
      LineSeries,
      { color: CHART_COLORS.rsi, lineWidth: 2, priceLineVisible: false, autoscaleInfoProvider: () => ({ priceRange: { minValue: 0, maxValue: 100 } }) },
      2,
    );
    for (const [price, color] of [
      [70, CHART_COLORS.down],
      [30, CHART_COLORS.up],
    ] as const) {
      rsi.createPriceLine({
        price,
        color,
        lineWidth: 1,
        lineStyle: LineStyle.Dashed,
        axisLabelVisible: true,
        title: String(price),
      });
    }

    rsi.priceScale().applyOptions({ scaleMargins: { top: 0.08, bottom: 0.08 } });
    volume.priceScale().applyOptions({ scaleMargins: { top: 0.15, bottom: 0 } });

    const panes = chart.panes();
    panes[0]?.setStretchFactor(0.62);
    panes[1]?.setStretchFactor(0.16);
    panes[2]?.setStretchFactor(0.22);

    const onMove = (param: MouseEventParams<Time>) => {
      const key = typeof param.time === "string" ? param.time : null;
      setHover(key ? (byDate.current.get(key) ?? null) : null);
    };
    chart.subscribeCrosshairMove(onMove);

    chartRef.current = chart;
    seriesRef.current = { candles, sma20, sma50, volume, rsi };
    return () => {
      chart.unsubscribeCrosshairMove(onMove);
      chart.remove();
      chartRef.current = null;
      seriesRef.current = null;
    };
  }, []);

  // Push data whenever the history changes.
  useEffect(() => {
    const s = seriesRef.current;
    if (!s) return;
    byDate.current = new Map(points.map((p) => [p.date, p]));
    s.candles.setData(toCandles(points));
    s.sma20.setData(toLine(points, "sma_20"));
    s.sma50.setData(toLine(points, "sma_50"));
    s.volume.setData(toVolume(points));
    s.rsi.setData(toLine(points, "rsi_14"));
    chartRef.current?.timeScale().fitContent();
  }, [points]);

  // Toggle SMA overlays.
  useEffect(() => {
    seriesRef.current?.sma20.applyOptions({ visible: showSma20 });
    seriesRef.current?.sma50.applyOptions({ visible: showSma50 });
  }, [showSma20, showSma50]);

  const legend = hover ?? points.at(-1) ?? null;

  return (
    <div className="relative h-[34rem] w-full">
      <div ref={containerRef} className="absolute inset-0" />
      {legend && (
        <div className="tabular pointer-events-none absolute left-2 top-1 z-10 flex flex-wrap gap-x-3 text-[11px] text-stone-800">
          <span className="text-stone-700">{legend.date}</span>
          <span>O {formatPrice(legend.open)}</span>
          <span>H {formatPrice(legend.high)}</span>
          <span>L {formatPrice(legend.low)}</span>
          <span>C {formatPrice(legend.close)}</span>
          {showSma20 && <span style={{ color: CHART_COLORS.sma20 }}>SMA20 {formatPrice(legend.sma_20)}</span>}
          {showSma50 && <span style={{ color: CHART_COLORS.sma50 }}>SMA50 {formatPrice(legend.sma_50)}</span>}
          <span>Vol {formatCompact(legend.volume)}</span>
          <span style={{ color: CHART_COLORS.rsi }}>RSI {formatPrice(legend.rsi_14, 1)}</span>
        </div>
      )}
    </div>
  );
}
