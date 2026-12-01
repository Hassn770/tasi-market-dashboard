"use client";

import Link from "next/link";
import useSWR from "swr";

import { changeColor } from "@/components/ui/ChangeText";
import { api, keys } from "@/lib/api";
import { formatPct, formatPrice, isNum, tickerCode } from "@/lib/format";
import type { Analysis, Overview } from "@/lib/types";

const TAPE_SIZE = 30;

/** Scrolling quote strip under the navbar. Pauses on hover; static for reduced motion. */
export function TickerTape() {
  const { data } = useSWR<Overview>(keys.overview, () => api.marketOverview(), {
    refreshInterval: 60_000,
  });
  // The 30 most traded names keep the strip readable with the whole market loaded.
  const items = [...(data?.items ?? [])]
    .sort((a, b) => b.quote.price * b.quote.volume - a.quote.price * a.quote.volume)
    .slice(0, TAPE_SIZE);
  if (!items.length) return <div className="h-8 border-t border-stone-200/80" aria-hidden />;

  return (
    <div className="relative h-8 overflow-hidden border-t border-stone-200/80 text-xs" aria-label="Live quotes">
      <div className="pointer-events-none absolute inset-y-0 left-0 z-10 w-16 bg-gradient-to-r from-stone-200 to-transparent" />
      <div className="pointer-events-none absolute inset-y-0 right-0 z-10 w-16 bg-gradient-to-l from-stone-200 to-transparent" />
      <div className="marquee-track flex h-full w-max animate-marquee items-center">
        {[0, 1].map((copy) => (
          <ul key={copy} className="flex items-center" aria-hidden={copy === 1}>
            {items.map((item) => (
              <TapeItem key={`${copy}-${item.company.ticker}`} item={item} />
            ))}
          </ul>
        ))}
      </div>
    </div>
  );
}

function TapeItem({ item }: { item: Analysis }) {
  const pct = item.quote.change_pct;
  return (
    <li className="flex items-center">
      <Link
        href={`/stocks/${encodeURIComponent(item.company.ticker)}`}
        className="flex items-center gap-2 px-4 hover:text-accent"
      >
        <span className="font-semibold text-stone-900">{item.company.name_en}</span>
        <span className="tabular text-stone-700">{tickerCode(item.company.ticker)}</span>
        <span className="tabular text-stone-800">{formatPrice(item.quote.price)}</span>
        <span className={`tabular ${changeColor(pct)}`}>
          {isNum(pct) && pct > 0 ? "▲" : isNum(pct) && pct < 0 ? "▼" : "•"} {formatPct(pct)}
        </span>
      </Link>
      <span className="text-stone-500" aria-hidden>
        ✦
      </span>
    </li>
  );
}
