"use client";

import { useId, useMemo, useRef, useState } from "react";

import { formatDate, formatPrice } from "@/lib/format";

interface Point {
  date: string;
  value: number;
}

interface AreaSparkProps {
  points: Point[];
  height?: number;
  color: string;
  label: string;
}

const W = 800;

/** Responsive area chart with a crosshair + tooltip. Draws in a fixed viewBox, scales to width. */
export function AreaSpark({ points, height = 140, color, label }: AreaSparkProps) {
  const gradientId = useId();
  const svgRef = useRef<SVGSVGElement>(null);
  const [hover, setHover] = useState<number | null>(null);

  const geometry = useMemo(() => {
    if (points.length < 2) return null;
    const values = points.map((p) => p.value);
    const min = Math.min(...values);
    const max = Math.max(...values);
    const pad = (max - min) * 0.12 || 1;
    const lo = min - pad;
    const hi = max + pad;
    const x = (i: number) => (i / (points.length - 1)) * W;
    const y = (v: number) => height - ((v - lo) / (hi - lo)) * height;
    const line = points.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(p.value).toFixed(1)}`).join("");
    return { x, y, line, area: `${line}L${W},${height}L0,${height}Z` };
  }, [points, height]);

  if (!geometry) return null;

  const onMove = (event: React.PointerEvent<SVGSVGElement>) => {
    const rect = svgRef.current?.getBoundingClientRect();
    if (!rect) return;
    const ratio = Math.min(1, Math.max(0, (event.clientX - rect.left) / rect.width));
    setHover(Math.round(ratio * (points.length - 1)));
  };

  const active = hover !== null ? points[hover] : null;
  const leftPct = hover !== null ? (hover / (points.length - 1)) * 100 : 0;

  return (
    <div className="relative">
      <svg
        ref={svgRef}
        viewBox={`0 0 ${W} ${height}`}
        preserveAspectRatio="none"
        className="block h-[var(--h)] w-full touch-none"
        style={{ "--h": `${height}px` } as React.CSSProperties}
        role="img"
        aria-label={label}
        onPointerMove={onMove}
        onPointerLeave={() => setHover(null)}
      >
        <defs>
          <linearGradient id={gradientId} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor={color} stopOpacity="0.35" />
            <stop offset="1" stopColor={color} stopOpacity="0" />
          </linearGradient>
        </defs>
        <path d={geometry.area} fill={`url(#${gradientId})`} />
        <path d={geometry.line} fill="none" stroke={color} strokeWidth="2" vectorEffect="non-scaling-stroke" />
        {hover !== null && (
          <line
            x1={geometry.x(hover)}
            x2={geometry.x(hover)}
            y1="0"
            y2={height}
            stroke="rgb(39 36 29 / 0.3)"
            strokeDasharray="3 3"
            vectorEffect="non-scaling-stroke"
          />
        )}
      </svg>
      {active && (
        <>
          <span
            className="pointer-events-none absolute size-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full ring-2 ring-stone-50"
            style={{
              left: `${leftPct}%`,
              top: geometry.y(active.value),
              backgroundColor: color,
            }}
          />
          <div
            className="pointer-events-none absolute -top-2 z-10 -translate-y-full rounded-lg border border-stone-400 bg-stone-100/95 px-2.5 py-1.5 text-xs shadow-xl backdrop-blur"
            style={{ left: `clamp(0px, calc(${leftPct}% - 60px), calc(100% - 130px))` }}
          >
            <p className="text-stone-700">{formatDate(active.date)}</p>
            <p className="tabular font-semibold text-stone-900">{formatPrice(active.value)}</p>
          </div>
        </>
      )}
    </div>
  );
}
