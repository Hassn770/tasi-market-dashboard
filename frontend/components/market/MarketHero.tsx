"use client";

import clsx from "clsx";
import { ArrowDownRight, ArrowUpRight, Flame } from "lucide-react";
import Link from "next/link";
import { useMemo } from "react";
import useSWR from "swr";

import { AreaSpark } from "@/components/charts/AreaSpark";
import { ErrorState } from "@/components/ui/ErrorState";
import { ScoreRing } from "@/components/ui/ScoreRing";
import { Skeleton } from "@/components/ui/Skeleton";
import { api, keys } from "@/lib/api";
import { formatCompact, formatDate, formatPct, formatPrice, formatSigned, isNum, tickerCode } from "@/lib/format";
import type { History, MarketSummary, Mover, Overview } from "@/lib/types";

const INDEX = "^TASI.SR";

export function MarketHero() {
  const summary = useSWR<MarketSummary>(keys.summary, api.marketSummary);
  const overview = useSWR<Overview>(keys.overview, () => api.marketOverview(), {
    refreshInterval: 60_000,
  });

  if (summary.error && !summary.data) {
    return (
      <div className="panel">
        <ErrorState message={(summary.error as Error).message} onRetry={() => summary.mutate()} />
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-[minmax(0,1.65fr)_minmax(0,1fr)]">
      <IndexPanel summary={summary.data} />
      <PulsePanel summary={summary.data} overview={overview.data} />
    </div>
  );
}

function IndexPanel({ summary }: { summary?: MarketSummary }) {
  const index = summary?.index;
  const { data: history } = useSWR<History>(keys.history(INDEX, 252), () => api.history(INDEX, 252));
  const points = useMemo(
    () =>
      (history?.points ?? [])
        .filter((p) => isNum(p.close))
        .map((p) => ({ date: p.date, value: p.close as number })),
    [history],
  );
  const yearChange =
    points.length > 1
      ? ((points[points.length - 1]!.value - points[0]!.value) / points[0]!.value) * 100
      : null;
  const color = (yearChange ?? index?.quote.change_pct ?? 0) >= 0 ? "#008571" : "#c2412f";

  return (
    <section className="panel animate-rise relative overflow-hidden">
      <div className="najd-pattern pointer-events-none absolute inset-0 opacity-[0.07] [mask-image:linear-gradient(90deg,black,transparent_70%)]" />
      <div className="pointer-events-none absolute -right-24 -top-24 size-72 rounded-full bg-accent/10 blur-3xl" />

      <div className="relative p-6 sm:p-7">
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className="rounded-full border border-accent/30 bg-accent/10 px-2.5 py-1 font-semibold uppercase tracking-[0.18em] text-accent">
            Tadawul All Share
          </span>
          <span lang="ar" className="text-stone-700">
            مؤشر السوق الرئيسية ·تاسي
          </span>
          {index && (
            <span className="ml-auto text-stone-700">Session {formatDate(index.quote.as_of)}</span>
          )}
        </div>

        {!summary ? (
          <div className="mt-6 space-y-3">
            <Skeleton className="h-16 w-80" />
            <Skeleton className="h-5 w-48" />
          </div>
        ) : index ? (
          <Link href={`/stocks/${encodeURIComponent(INDEX)}`} className="group mt-4 block w-fit">
            <p className="font-display text-6xl font-bold leading-none tracking-tight text-stone-900 group-hover:text-accent sm:text-7xl">
              {formatPrice(index.quote.price)}
            </p>
            <div className="mt-3 flex flex-wrap items-center gap-3">
              <span
                className={clsx(
                  "inline-flex items-center gap-1 rounded-full px-3 py-1 text-sm font-semibold",
                  (index.quote.change_pct ?? 0) >= 0 ? "bg-up/15 text-up" : "bg-down/15 text-down",
                )}
              >
                {(index.quote.change_pct ?? 0) >= 0 ? (
                  <ArrowUpRight className="size-4" aria-hidden />
                ) : (
                  <ArrowDownRight className="size-4" aria-hidden />
                )}
                <span className="tabular">
                  {formatSigned(index.quote.change)} ({formatPct(index.quote.change_pct)})
                </span>
              </span>
              {isNum(yearChange) && (
                <span className="text-sm text-stone-700">
                  1Y <span className={yearChange >= 0 ? "text-up" : "text-down"}>{formatPct(yearChange)}</span>
                </span>
              )}
              {isNum(index.indicators.rsi_14) && (
                <span className="text-sm text-stone-700">
                  RSI <span className="tabular text-stone-900">{formatPrice(index.indicators.rsi_14, 1)}</span>
                </span>
              )}
            </div>
          </Link>
        ) : (
          <p className="mt-6 text-sm text-stone-700">Index data is not available right now.</p>
        )}
      </div>

      <div className="relative px-2 pb-2">
        {points.length > 1 ? (
          <AreaSpark points={points} color={color} height={150} label="TASI closing level, last 12 months" />
        ) : (
          <div className="mx-4 mb-4 grid h-[110px] place-items-center rounded-xl border border-dashed border-stone-300 text-xs text-stone-700">
            The index chart fills in as daily history accumulates.
          </div>
        )}
      </div>
    </section>
  );
}

function PulsePanel({ summary, overview }: { summary?: MarketSummary; overview?: Overview }) {
  const items = overview?.items ?? [];
  const avgScore = items.length
    ? Math.round((items.reduce((a, d) => a + d.score.score, 0) / items.length) * 10) / 10
    : null;
  const adv = summary?.advancers ?? 0;
  const dec = summary?.decliners ?? 0;
  const flat = Math.max(0, (summary?.tracked ?? 0) - adv - dec);
  const total = adv + dec + flat || 1;
  const mood =
    avgScore === null ? "" : avgScore >= 7 ? "Bullish" : avgScore >= 5 ? "Balanced" : avgScore >= 3.5 ? "Cautious" : "Bearish";
  const moodAr =
    avgScore === null ? "" : avgScore >= 7 ? "متفائل" : avgScore >= 5 ? "متوازن" : avgScore >= 3.5 ? "حذر" : "متشائم";

  return (
    <section className="panel animate-rise flex flex-col gap-5 p-6 [animation-delay:80ms]">
      <div className="flex items-center gap-5">
        {avgScore !== null ? (
          <ScoreRing score={avgScore} size={92} stroke={7} showMax />
        ) : (
          <Skeleton className="size-[92px] rounded-full" />
        )}
        <div>
          <p className="text-xs uppercase tracking-[0.18em] text-stone-700">Market pulse</p>
          <p className="font-display mt-1 text-3xl font-bold">{mood || "…"}</p>
          <p lang="ar" className="text-sm text-accent">
            مزاج السوق: {moodAr}
          </p>
          <p className="mt-1 text-xs text-stone-700">Average opportunity score of {items.length || "…"} stocks</p>
        </div>
      </div>

      <div>
        <div className="mb-2 flex justify-between text-xs">
          <span className="text-up">▲ {adv} advancing</span>
          <span className="text-stone-700">{flat} flat</span>
          <span className="text-down">{dec} declining ▼</span>
        </div>
        <div className="flex h-2.5 gap-0.5 overflow-hidden rounded-full" role="img" aria-label={`${adv} advancing, ${flat} flat, ${dec} declining`}>
          <span className="rounded-l-full bg-up-mark" style={{ width: `${(adv / total) * 100}%` }} />
          <span className="bg-stone-400" style={{ width: `${(flat / total) * 100}%` }} />
          <span className="rounded-r-full bg-down-mark" style={{ width: `${(dec / total) * 100}%` }} />
        </div>
      </div>

      <ul className="space-y-1">
        <MoverRow label="Top gainer" mover={summary?.top_gainer} metric={(m) => formatPct(m.quote.change_pct)} tone="up" />
        <MoverRow label="Top loser" mover={summary?.top_loser} metric={(m) => formatPct(m.quote.change_pct)} tone="down" />
        <MoverRow
          label="Most active"
          mover={summary?.most_active}
          metric={(m) => `${formatCompact(m.quote.volume)} shares`}
          tone="accent"
          icon
        />
      </ul>
    </section>
  );
}

function MoverRow({
  label,
  mover,
  metric,
  tone,
  icon = false,
}: {
  label: string;
  mover: Mover | null | undefined;
  metric: (m: Mover) => string;
  tone: "up" | "down" | "accent";
  icon?: boolean;
}) {
  if (!mover) return <Skeleton className="h-11 w-full rounded-xl" />;
  return (
    <li>
      <Link
        href={`/stocks/${encodeURIComponent(mover.company.ticker)}`}
        className="flex items-center gap-3 rounded-xl px-2 py-2 transition-colors hover:bg-stone-200"
      >
        <span
          className={clsx(
            "h-8 w-1 rounded-full",
            tone === "up" && "bg-up-mark",
            tone === "down" && "bg-down-mark",
            tone === "accent" && "bg-accent",
          )}
        />
        <div className="min-w-0 flex-1">
          <p className="text-[11px] uppercase tracking-wider text-stone-700">{label}</p>
          <p className="truncate text-sm font-semibold">
            {mover.company.name_en} <span className="tabular text-xs font-normal text-stone-700">{tickerCode(mover.company.ticker)}</span>
          </p>
        </div>
        <span
          className={clsx(
            "tabular flex items-center gap-1 text-sm font-semibold",
            tone === "up" && "text-up",
            tone === "down" && "text-down",
            tone === "accent" && "text-accent",
          )}
        >
          {icon && <Flame className="size-3.5" aria-hidden />}
          {metric(mover)}
        </span>
      </Link>
    </li>
  );
}
