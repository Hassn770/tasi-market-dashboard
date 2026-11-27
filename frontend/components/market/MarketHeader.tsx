"use client";

import clsx from "clsx";
import { ArrowDownRight, ArrowUpRight, BarChart3, type LucideIcon } from "lucide-react";
import Link from "next/link";
import useSWR from "swr";

import { ScoreBadge } from "@/components/stocks/ScoreBadge";
import { ChangeText } from "@/components/ui/ChangeText";
import { ErrorState } from "@/components/ui/ErrorState";
import { Skeleton } from "@/components/ui/Skeleton";
import { api, keys } from "@/lib/api";
import { formatCompact, formatDate, formatPrice, tickerCode } from "@/lib/format";
import type { MarketSummary, Mover } from "@/lib/types";

export function MarketHeader() {
  const { data, error, isLoading, mutate } = useSWR<MarketSummary>(keys.summary, api.marketSummary);

  if (error && !data) {
    return (
      <div className="rounded-xl border border-ink-700 bg-ink-900">
        <ErrorState message={(error as Error).message} onRetry={() => mutate()} />
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-[minmax(0,1.3fr)_repeat(3,minmax(0,1fr))]">
      <IndexCard summary={data} loading={isLoading && !data} />
      <MoverCard
        label="Top Gainer"
        labelAr="الأكثر ارتفاعًا"
        icon={ArrowUpRight}
        tone="up"
        mover={data?.top_gainer}
        loading={isLoading && !data}
        metric={(m) => <ChangeText pct={m.quote.change_pct} className="text-lg font-semibold" />}
      />
      <MoverCard
        label="Top Loser"
        labelAr="الأكثر انخفاضًا"
        icon={ArrowDownRight}
        tone="down"
        mover={data?.top_loser}
        loading={isLoading && !data}
        metric={(m) => <ChangeText pct={m.quote.change_pct} className="text-lg font-semibold" />}
      />
      <MoverCard
        label="Highest Volume"
        labelAr="الأعلى تداولًا"
        icon={BarChart3}
        tone="info"
        mover={data?.most_active}
        loading={isLoading && !data}
        metric={(m) => (
          <span className="tabular text-lg font-semibold text-info">
            {formatCompact(m.quote.volume)}
          </span>
        )}
      />
    </div>
  );
}

function IndexCard({ summary, loading }: { summary?: MarketSummary; loading: boolean }) {
  const index = summary?.index;
  return (
    <div className="relative overflow-hidden rounded-xl border border-ink-700 bg-gradient-to-br from-ink-850 to-ink-900 p-4 sm:col-span-2 lg:col-span-1">
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className="text-xs font-medium uppercase tracking-widest text-ink-400">
            Tadawul All Share Index
          </p>
          <p lang="ar" className="text-xs text-ink-400">
            مؤشر السوق الرئيسية (تاسي)
          </p>
        </div>
        {index && (
          <Link
            href={`/stocks/${encodeURIComponent(index.company.ticker)}`}
            className="rounded-md border border-ink-600 px-2 py-0.5 text-[11px] text-ink-300 hover:bg-ink-800"
          >
            ^TASI.SR
          </Link>
        )}
      </div>

      {loading ? (
        <div className="mt-4 space-y-2">
          <Skeleton className="h-9 w-48" />
          <Skeleton className="h-4 w-32" />
        </div>
      ) : index ? (
        <>
          <div className="mt-3 flex flex-wrap items-baseline gap-x-4 gap-y-1">
            <span className="tabular text-4xl font-bold tracking-tight">
              {formatPrice(index.quote.price)}
            </span>
            <ChangeText
              pct={index.quote.change_pct}
              points={index.quote.change}
              withIcon
              className="text-base font-semibold"
            />
          </div>
          <div className="mt-3 flex flex-wrap gap-x-5 gap-y-1 text-xs text-ink-400">
            <span>
              Session <span className="text-ink-300">{formatDate(index.quote.as_of)}</span>
            </span>
            <span>
              RSI <span className="tabular text-ink-300">{formatPrice(index.indicators.rsi_14, 1)}</span>
            </span>
            {summary && (
              <span>
                <span className="text-up">{summary.advancers}▲</span>{" "}
                <span className="text-down">{summary.decliners}▼</span> of {summary.tracked}
              </span>
            )}
          </div>
        </>
      ) : (
        <p className="mt-4 text-sm text-ink-400">Index data is not available right now.</p>
      )}
    </div>
  );
}

const toneClasses = {
  up: "bg-up/10 text-up",
  down: "bg-down/10 text-down",
  info: "bg-info/10 text-info",
} as const;

interface MoverCardProps {
  label: string;
  labelAr: string;
  icon: LucideIcon;
  tone: keyof typeof toneClasses;
  mover: Mover | null | undefined;
  loading: boolean;
  metric: (mover: Mover) => React.ReactNode;
}

function MoverCard({ label, labelAr, icon: Icon, tone, mover, loading, metric }: MoverCardProps) {
  return (
    <div className="rounded-xl border border-ink-700 bg-ink-900 p-4">
      <div className="flex items-center gap-2">
        <span className={clsx("grid size-7 place-items-center rounded-md", toneClasses[tone])}>
          <Icon className="size-4" aria-hidden />
        </span>
        <div className="leading-tight">
          <p className="text-xs font-medium text-ink-300">{label}</p>
          <p lang="ar" className="text-[11px] text-ink-400">
            {labelAr}
          </p>
        </div>
      </div>
      {loading ? (
        <div className="mt-4 space-y-2">
          <Skeleton className="h-4 w-32" />
          <Skeleton className="h-6 w-20" />
        </div>
      ) : mover ? (
        <Link
          href={`/stocks/${encodeURIComponent(mover.company.ticker)}`}
          className="group mt-3 block"
        >
          <div className="flex items-center justify-between gap-2">
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold group-hover:text-accent">
                {mover.company.name_en}{" "}
                <span className="tabular text-xs font-normal text-ink-400">
                  {tickerCode(mover.company.ticker)}
                </span>
              </p>
              <p lang="ar" className="truncate text-xs text-ink-400">
                {mover.company.name_ar}
              </p>
            </div>
            <ScoreBadge score={mover.score} size="sm" />
          </div>
          <div className="mt-2 flex items-baseline justify-between">
            {metric(mover)}
            <span className="tabular text-xs text-ink-400">{formatPrice(mover.quote.price)} SAR</span>
          </div>
        </Link>
      ) : (
        <p className="mt-4 text-sm text-ink-400">No data</p>
      )}
    </div>
  );
}
