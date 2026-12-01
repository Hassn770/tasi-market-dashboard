"use client";

import { Layers } from "lucide-react";
import useSWR from "swr";

import { Card } from "@/components/ui/Card";
import { api, keys } from "@/lib/api";
import { formatPct, isNum } from "@/lib/format";
import type { Overview } from "@/lib/types";

/** Average daily change per sector as a diverging bar list around zero. */
export function SectorStrength() {
  const { data } = useSWR<Overview>(keys.overview, () => api.marketOverview(), {
    refreshInterval: 60_000,
  });
  const map = new Map<string, { en: string; ar: string; sum: number; n: number }>();
  for (const { company, quote } of data?.items ?? []) {
    if (!isNum(quote.change_pct)) continue;
    const row = map.get(company.sector_en) ?? { en: company.sector_en, ar: company.sector_ar, sum: 0, n: 0 };
    row.sum += quote.change_pct;
    row.n += 1;
    map.set(company.sector_en, row);
  }
  const rows = [...map.values()].map((r) => ({ ...r, avg: r.sum / r.n })).sort((a, b) => b.avg - a.avg);
  const maxAbs = Math.max(0.5, ...rows.map((r) => Math.abs(r.avg)));

  return (
    <Card
      title={
        <span className="flex items-center gap-2">
          <Layers className="size-4 text-accent" aria-hidden /> Sector Strength
          <span lang="ar" className="text-sm font-normal text-stone-700">
            · أداء القطاعات
          </span>
        </span>
      }
      subtitle="Average move of each sector's stocks today"
    >
      <ul className="space-y-2.5 p-5">
        {rows.map((r) => {
          const width = (Math.abs(r.avg) / maxAbs) * 50;
          return (
            <li key={r.en} className="grid grid-cols-[7.5rem_1fr_3.5rem] items-center gap-3 text-xs">
              <span className="truncate text-stone-800" title={`${r.en} / ${r.ar}`}>
                {r.en}
              </span>
              <span className="relative h-2 rounded-full bg-stone-200" aria-hidden>
                <span className="absolute inset-y-[-3px] left-1/2 w-px bg-stone-400" />
                <span
                  className={`absolute inset-y-0 rounded-full ${r.avg >= 0 ? "bg-up-mark" : "bg-down-mark"}`}
                  style={r.avg >= 0 ? { left: "50%", width: `${width}%` } : { right: "50%", width: `${width}%` }}
                />
              </span>
              <span className={`tabular text-right ${r.avg >= 0 ? "text-up" : "text-down"}`}>{formatPct(r.avg)}</span>
            </li>
          );
        })}
      </ul>
    </Card>
  );
}
