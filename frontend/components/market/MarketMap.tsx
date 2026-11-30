"use client";

import { LayoutGrid } from "lucide-react";
import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import useSWR from "swr";

import { Card } from "@/components/ui/Card";
import { Skeleton } from "@/components/ui/Skeleton";
import { api, keys } from "@/lib/api";
import { formatCompact, formatPct, formatPrice, isNum, tickerCode } from "@/lib/format";
import { heatColor } from "@/lib/heat";
import { inset, squarify, type Tile } from "@/lib/treemap";
import type { Analysis, Overview } from "@/lib/types";

type SizeBy = "value" | "volume";

interface SectorGroup {
  en: string;
  ar: string;
  items: Analysis[];
}

const HEADER = 22;

function weight(item: Analysis, by: SizeBy): number {
  return by === "value" ? item.quote.price * item.quote.volume : item.quote.volume;
}

function useWidth<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  const [width, setWidth] = useState(0);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const observer = new ResizeObserver(([entry]) => setWidth(entry?.contentRect.width ?? 0));
    observer.observe(el);
    return () => observer.disconnect();
  }, []);
  return [ref, width] as const;
}

/** Sector-grouped heat map: tile area = traded value (or volume), colour = today's change. */
export function MarketMap() {
  const { data, isLoading } = useSWR<Overview>(keys.overview, () => api.marketOverview(), {
    refreshInterval: 60_000,
  });
  const [sizeBy, setSizeBy] = useState<SizeBy>("value");
  const [ref, width] = useWidth<HTMLDivElement>();
  const height = width < 640 ? 560 : 760;
  const [hover, setHover] = useState<{ item: Analysis; x: number; y: number } | null>(null);

  const layout = useMemo(() => {
    const items = data?.items ?? [];
    if (!items.length || !width) return { sectors: [], tiles: [] };
    const groups = new Map<string, SectorGroup>();
    for (const item of items) {
      const g = groups.get(item.company.sector_en) ?? {
        en: item.company.sector_en,
        ar: item.company.sector_ar,
        items: [],
      };
      g.items.push(item);
      groups.set(g.en, g);
    }
    const sectors = squarify(
      [...groups.values()].map((g) => ({ item: g, value: g.items.reduce((a, d) => a + weight(d, sizeBy), 0) })),
      { x: 0, y: 0, w: width, h: height },
    );
    const tiles: Tile<Analysis>[] = sectors.flatMap((sector) => {
      const body = inset(sector, 2);
      const showHeader = body.h > HEADER * 2.5 && body.w > 70;
      const area = showHeader ? { ...body, y: body.y + HEADER, h: body.h - HEADER } : body;
      return squarify(
        sector.item.items.map((item) => ({ item, value: weight(item, sizeBy) })),
        area,
      ).map((t) => ({ ...t, ...inset(t, 1.5) }));
    });
    return { sectors, tiles };
  }, [data, width, height, sizeBy]);

  return (
    <Card
      title={
        <span className="flex items-center gap-2">
          <LayoutGrid className="size-4 text-accent" aria-hidden /> Market Map
          <span lang="ar" className="text-sm font-normal text-stone-700">
            · خريطة السوق
          </span>
        </span>
      }
      subtitle="Tile size is today's traded value, colour is today's move"
      action={
        <div className="flex rounded-full border border-stone-300 bg-stone-100 p-0.5 text-xs" role="group" aria-label="Size tiles by">
          {(["value", "volume"] as const).map((key) => (
            <button
              key={key}
              type="button"
              onClick={() => setSizeBy(key)}
              aria-pressed={sizeBy === key}
              className={`rounded-full px-3 py-1 transition-colors ${sizeBy === key ? "bg-accent text-stone-50" : "text-stone-800 hover:text-stone-900"}`}
            >
              {key === "value" ? "Value" : "Volume"}
            </button>
          ))}
        </div>
      }
    >
      <div className="p-3">
        <div ref={ref} className="relative w-full" style={{ height }} onPointerLeave={() => setHover(null)}>
          {isLoading && !data && <Skeleton className="absolute inset-0 rounded-xl" />}

          {layout.sectors.map((s) => {
            const body = inset(s, 2);
            if (body.h <= HEADER * 2.5 || body.w <= 70) return null;
            return (
              <div
                key={s.item.en}
                className="absolute flex items-center gap-1.5 overflow-hidden px-1.5 text-[11px] font-semibold uppercase tracking-wider text-stone-800"
                style={{ left: body.x, top: body.y, width: body.w, height: HEADER }}
              >
                <span className="truncate">{s.item.en}</span>
                <span lang="ar" className="truncate font-normal normal-case tracking-normal text-stone-700">
                  {s.item.ar}
                </span>
              </div>
            );
          })}

          {layout.tiles.map((t) => (
            <MapTile
              key={t.item.company.ticker}
              tile={t}
              onHover={(x, y) => setHover({ item: t.item, x, y })}
            />
          ))}

          {hover && <MapTooltip {...hover} width={width} />}
        </div>

        <Legend />
      </div>
    </Card>
  );
}

function MapTile({ tile, onHover }: { tile: Tile<Analysis>; onHover: (x: number, y: number) => void }) {
  const { item } = tile;
  const pct = item.quote.change_pct;
  const big = tile.w >= 140 && tile.h >= 84;
  const medium = tile.w > 54 && tile.h > 34;
  return (
    <Link
      href={`/stocks/${encodeURIComponent(item.company.ticker)}`}
      className="group absolute overflow-hidden rounded-lg outline-none ring-accent transition-[filter,box-shadow] duration-200 hover:z-10 hover:brightness-125 hover:ring-2 focus-visible:ring-2"
      style={{ left: tile.x, top: tile.y, width: tile.w, height: tile.h, backgroundColor: heatColor(pct) }}
      onPointerMove={(e) => {
        const box = e.currentTarget.parentElement!.getBoundingClientRect();
        onHover(e.clientX - box.left, e.clientY - box.top);
      }}
      aria-label={`${item.company.name_en}, ${formatPct(pct)} today`}
    >
      <span className="absolute inset-0 bg-gradient-to-br from-white/10 to-transparent" />
      {medium && (
        <span className="relative flex h-full flex-col items-center justify-center p-1 text-center leading-tight text-white">
          <span className={`max-w-full ${big ? "font-display line-clamp-2 text-lg font-bold" : "truncate text-xs font-bold"}`}>
            {big ? item.company.name_en : tickerCode(item.company.ticker)}
          </span>
          <span className={`tabular ${big ? "text-sm" : "text-[11px]"} font-medium text-white/90`}>
            {isNum(pct) && pct > 0 ? "▲ " : isNum(pct) && pct < 0 ? "▼ " : ""}
            {formatPct(pct)}
          </span>
          {big && (
            <span lang="ar" className="mt-0.5 text-[11px] text-white/70">
              {item.company.name_ar}
            </span>
          )}
        </span>
      )}
    </Link>
  );
}

function MapTooltip({ item, x, y, width }: { item: Analysis; x: number; y: number; width: number }) {
  const flip = x > width - 230;
  return (
    <div
      className="pointer-events-none absolute z-20 w-52 rounded-xl border border-stone-400 bg-stone-100/95 p-3 text-xs shadow-2xl backdrop-blur"
      style={{ left: flip ? x - 220 : x + 14, top: Math.max(0, y - 20) }}
    >
      <p className="font-display text-sm font-semibold text-stone-900">{item.company.name_en}</p>
      <p lang="ar" className="text-stone-700">
        {item.company.name_ar} · {tickerCode(item.company.ticker)}
      </p>
      <dl className="mt-2 grid grid-cols-2 gap-y-1">
        <dt className="text-stone-700">Price</dt>
        <dd className="tabular text-right text-stone-900">{formatPrice(item.quote.price)}</dd>
        <dt className="text-stone-700">Change</dt>
        <dd className="tabular text-right text-stone-900">{formatPct(item.quote.change_pct)}</dd>
        <dt className="text-stone-700">Traded value</dt>
        <dd className="tabular text-right text-stone-900">{formatCompact(item.quote.price * item.quote.volume)}</dd>
        <dt className="text-stone-700">Score</dt>
        <dd className="tabular text-right text-stone-900">{item.score.score}/10</dd>
      </dl>
    </div>
  );
}

function Legend() {
  const stops = [-3, -2, -1, 0, 1, 2, 3];
  return (
    <div className="mt-3 flex items-center justify-end gap-2 text-[11px] text-stone-700">
      <span>Daily change</span>
      <div className="flex gap-0.5">
        {stops.map((s) => (
          <span key={s} className="flex flex-col items-center gap-0.5">
            <span className="h-2.5 w-7 rounded-sm" style={{ backgroundColor: heatColor(s) }} />
            <span className="tabular">{s > 0 ? `+${s}` : s}%</span>
          </span>
        ))}
      </div>
    </div>
  );
}
