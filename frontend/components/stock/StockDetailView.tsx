"use client";

import clsx from "clsx";
import { ArrowLeft, Database } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import useSWR from "swr";

import { AlertsFeed } from "@/components/alerts/AlertsFeed";
import { ScoreBadge } from "@/components/stocks/ScoreBadge";
import { ScoreBreakdown } from "@/components/stocks/ScoreBreakdown";
import { WatchlistStar } from "@/components/stocks/WatchlistStar";
import { Card } from "@/components/ui/Card";
import { ChangeText } from "@/components/ui/ChangeText";
import { CompanyName } from "@/components/ui/CompanyName";
import { ErrorState } from "@/components/ui/ErrorState";
import { Skeleton } from "@/components/ui/Skeleton";
import { useWatchlist } from "@/hooks/useWatchlist";
import { ApiError, api, keys } from "@/lib/api";
import { CHART_COLORS } from "@/lib/chart-data";
import { formatCompact, formatDate, formatPrice, formatRatio } from "@/lib/format";
import type { History, StockDetail } from "@/lib/types";

import { FundamentalsCard } from "./FundamentalsCard";
import { StockChart } from "./StockChart";

const RANGES = [
  { label: "3M", days: 63 },
  { label: "6M", days: 126 },
  { label: "1Y", days: 252 },
] as const;

const SOURCE_LABEL = { live: "Live", cache: "Cached", database: "Stored (offline)" } as const;

export function StockDetailView({ ticker }: { ticker: string }) {
  const [days, setDays] = useState<number>(126);
  const [showSma20, setShowSma20] = useState(true);
  const [showSma50, setShowSma50] = useState(true);
  const { toggle, pending } = useWatchlist();

  const detail = useSWR<StockDetail>(keys.stock(ticker), () => api.stock(ticker));
  const history = useSWR<History>(keys.history(ticker, days), () => api.history(ticker, days));

  if (detail.error && !detail.data) {
    const err = detail.error as Error;
    const notFound = err instanceof ApiError && err.status === 404;
    return (
      <div className="space-y-4">
        <BackLink />
        <div className="panel">
          <ErrorState
            message={notFound ? `${ticker} is not a tracked TASI stock.` : err.message}
            onRetry={notFound ? undefined : () => detail.mutate()}
          />
        </div>
      </div>
    );
  }

  const d = detail.data;

  return (
    <div className="space-y-4">
      <BackLink />

      {/* Header */}
      <div className="panel animate-rise relative flex flex-wrap items-end justify-between gap-4 overflow-hidden p-6 sm:p-7">
        <div className="najd-pattern pointer-events-none absolute inset-0 opacity-[0.06] [mask-image:linear-gradient(270deg,black,transparent_60%)]" />
        {d ? (
          <>
            <div className="flex items-start gap-3">
              {!d.company.is_index && (
                <WatchlistStar
                  active={d.company.is_watchlist}
                  busy={pending.has(d.company.ticker)}
                  onToggle={() => void toggle(d.company)}
                  label={d.company.name_en}
                />
              )}
              <div>
                <CompanyName company={d.company} size="lg" />
                <p className="mt-1 text-sm text-stone-700">
                  {d.company.sector_en} · <span lang="ar">{d.company.sector_ar}</span>
                </p>
              </div>
            </div>
            <div className="flex flex-col items-end">
              <div className="flex items-baseline justify-end gap-3">
                <span className="font-display text-5xl font-bold tracking-tight sm:text-6xl">{formatPrice(d.quote.price)}</span>
                {!d.company.is_index && <span className="text-sm text-stone-700">SAR</span>}
              </div>
              <ChangeText
                pct={d.quote.change_pct}
                points={d.quote.change}
                withIcon
                className="text-base font-semibold"
              />
              <p className="mt-1 flex items-center gap-1.5 text-[11px] text-stone-700">
                <Database className="size-3" aria-hidden />
                {SOURCE_LABEL[d.data_source]} · Session {formatDate(d.quote.as_of)}
              </p>
            </div>
          </>
        ) : (
          <div className="flex w-full justify-between">
            <div className="space-y-2">
              <Skeleton className="h-8 w-64" />
              <Skeleton className="h-4 w-40" />
            </div>
            <div className="space-y-2">
              <Skeleton className="h-10 w-40" />
              <Skeleton className="h-4 w-28" />
            </div>
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-[minmax(0,1fr)_24rem]">
        <div className="space-y-4">
          <Card
            title="Price, Volume & RSI (14)"
            action={
              <div className="flex flex-wrap items-center gap-2">
                <Toggle on={showSma20} onClick={() => setShowSma20((v) => !v)} color={CHART_COLORS.sma20}>
                  SMA 20
                </Toggle>
                <Toggle on={showSma50} onClick={() => setShowSma50((v) => !v)} color={CHART_COLORS.sma50}>
                  SMA 50
                </Toggle>
                <div className="ml-1 flex rounded-md border border-stone-300 p-0.5" role="group" aria-label="Range">
                  {RANGES.map((r) => (
                    <button
                      key={r.label}
                      type="button"
                      onClick={() => setDays(r.days)}
                      aria-pressed={days === r.days}
                      className={clsx(
                        "rounded px-2 py-0.5 text-xs",
                        days === r.days ? "bg-stone-300 text-stone-900" : "text-stone-700 hover:text-stone-900",
                      )}
                    >
                      {r.label}
                    </button>
                  ))}
                </div>
              </div>
            }
          >
            <div className="p-2">
              {history.error && !history.data ? (
                <ErrorState message={(history.error as Error).message} onRetry={() => history.mutate()} />
              ) : history.data ? (
                <StockChart points={history.data.points} showSma20={showSma20} showSma50={showSma50} />
              ) : (
                <Skeleton className="h-[34rem] w-full" />
              )}
            </div>
          </Card>

          {d && (
            <Card title="Technical Indicators" subtitle="Latest session">
              <dl className="grid grid-cols-2 gap-px overflow-hidden rounded-b-xl bg-stone-200 sm:grid-cols-3 lg:grid-cols-6">
                {[
                  ["SMA 20", formatPrice(d.indicators.sma_20)],
                  ["SMA 50", formatPrice(d.indicators.sma_50)],
                  ["RSI 14", formatPrice(d.indicators.rsi_14, 1)],
                  ["Avg Vol (30D)", formatCompact(d.indicators.avg_volume_30)],
                  ["Rel. Volume", formatRatio(d.indicators.volume_ratio)],
                  ["Day Range", `${formatPrice(d.quote.low)} – ${formatPrice(d.quote.high)}`],
                ].map(([label, value]) => (
                  <div key={label} className="bg-stone-50 px-4 py-3">
                    <dt className="text-[11px] text-stone-700">{label}</dt>
                    <dd className="tabular mt-0.5 text-sm font-semibold">{value}</dd>
                  </div>
                ))}
              </dl>
            </Card>
          )}
        </div>

        <div className="space-y-4">
          <Card title="Opportunity Score" subtitle="Transparent 1–10 technical score">
            {d ? (
              <div className="p-4">
                <div className="mb-5 flex items-center gap-4">
                  <ScoreBadge score={d.score.score} size="lg" />
                  <div>
                    <p className="text-lg font-semibold">{d.score.rating}</p>
                    <p className="text-xs text-stone-700">{d.score.raw_points.toFixed(1)} / 10 points</p>
                  </div>
                </div>
                <ScoreBreakdown score={d.score} />
              </div>
            ) : (
              <div className="space-y-3 p-4">
                <Skeleton className="h-16 w-full" />
                <Skeleton className="h-40 w-full" />
              </div>
            )}
          </Card>

          {d ? (
            <FundamentalsCard f={d.fundamentals} price={d.quote.price} isIndex={d.company.is_index} />
          ) : (
            <Skeleton className="h-64 w-full rounded-xl" />
          )}

          {d && !d.company.is_index && <AlertsFeed ticker={d.company.ticker} limit={10} defaultFilter="all" />}
        </div>
      </div>
    </div>
  );
}

function BackLink() {
  return (
    <Link href="/" className="inline-flex items-center gap-1.5 text-sm text-stone-700 hover:text-stone-900">
      <ArrowLeft className="size-4" aria-hidden /> Dashboard
    </Link>
  );
}

function Toggle({
  on,
  onClick,
  color,
  children,
}: {
  on: boolean;
  onClick: () => void;
  color: string;
  children: React.ReactNode;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={on}
      className={clsx(
        "inline-flex items-center gap-1.5 rounded-md border px-2 py-0.5 text-xs",
        on ? "border-stone-400 text-stone-900" : "border-stone-200 text-stone-700",
      )}
    >
      <span className="h-0.5 w-3 rounded" style={{ backgroundColor: on ? color : "#c1bdb5" }} />
      {children}
    </button>
  );
}
