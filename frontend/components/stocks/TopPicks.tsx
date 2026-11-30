"use client";

import { Sparkles } from "lucide-react";
import Link from "next/link";
import useSWR from "swr";

import { Card } from "@/components/ui/Card";
import { ScoreRing } from "@/components/ui/ScoreRing";
import { Skeleton } from "@/components/ui/Skeleton";
import { api, keys } from "@/lib/api";
import { formatPct, formatPrice, isNum, tickerCode } from "@/lib/format";
import { sortStocks } from "@/lib/stocks";
import type { Overview } from "@/lib/types";

/** The three highest-scoring stocks, each with the reasons behind its score. */
export function TopPicks() {
  const { data } = useSWR<Overview>(keys.overview, () => api.marketOverview(), {
    refreshInterval: 60_000,
  });
  const picks = data ? sortStocks(data.items, "score", "desc").slice(0, 3) : [];

  return (
    <Card
      title={
        <span className="flex items-center gap-2">
          <Sparkles className="size-4 text-accent" aria-hidden /> Top Setups
          <span lang="ar" className="text-sm font-normal text-stone-700">
            · أقوى الفرص
          </span>
        </span>
      }
      subtitle="Highest scores right now, with the reasons"
    >
      <ol className="divide-y divide-stone-200">
        {!data &&
          [0, 1, 2].map((i) => (
            <li key={i} className="p-4">
              <Skeleton className="h-20 w-full rounded-xl" />
            </li>
          ))}
        {picks.map((item, rank) => {
          const pct = item.quote.change_pct;
          const reasons = item.score.reasons.filter((r) => r.impact === "positive").slice(0, 2);
          return (
            <li key={item.company.ticker}>
              <Link
                href={`/stocks/${encodeURIComponent(item.company.ticker)}`}
                className="group flex gap-4 p-4 transition-colors hover:bg-stone-100"
              >
                <div className="flex flex-col items-center gap-1">
                  <span className="font-display text-xs font-bold text-stone-700">#{rank + 1}</span>
                  <ScoreRing score={item.score.score} size={50} stroke={4} />
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex items-baseline justify-between gap-2">
                    <p className="truncate font-semibold group-hover:text-accent">
                      {item.company.name_en}{" "}
                      <span className="tabular text-xs font-normal text-stone-700">{tickerCode(item.company.ticker)}</span>
                    </p>
                    <span className={`tabular shrink-0 text-sm ${isNum(pct) && pct < 0 ? "text-down" : "text-up"}`}>
                      {formatPct(pct)}
                    </span>
                  </div>
                  <p className="text-xs text-stone-700">
                    <span lang="ar">{item.company.name_ar}</span> · {formatPrice(item.quote.price)} SAR ·{" "}
                    <span className="text-accent">{item.score.rating}</span>
                  </p>
                  <ul className="mt-2 space-y-1">
                    {reasons.map((r) => (
                      <li key={r.text} className="flex gap-1.5 text-xs text-stone-800">
                        <span className="text-up" aria-hidden>
                          ✦
                        </span>
                        <span className="line-clamp-1">{r.text}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </Link>
            </li>
          );
        })}
      </ol>
    </Card>
  );
}
