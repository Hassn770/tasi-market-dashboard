"use client";

import clsx from "clsx";
import {
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  ChevronLeft,
  ChevronRight,
  Flame,
  Search,
  Star,
  X,
} from "lucide-react";
import Link from "next/link";
import { useMemo, useState } from "react";
import useSWR from "swr";

import { Card } from "@/components/ui/Card";
import { ChangeText } from "@/components/ui/ChangeText";
import { CompanyName } from "@/components/ui/CompanyName";
import { ErrorState } from "@/components/ui/ErrorState";
import { TableSkeleton } from "@/components/ui/Skeleton";
import { useWatchlist } from "@/hooks/useWatchlist";
import { api, keys } from "@/lib/api";
import { formatCompact, formatPrice, formatRatio, isNum } from "@/lib/format";
import {
  ALL_SECTORS,
  filterStocks,
  sectorsOf,
  sortStocks,
  type SortDir,
  type SortKey,
} from "@/lib/stocks";
import type { Analysis, Overview } from "@/lib/types";

import { ScoreBadge } from "./ScoreBadge";
import { ScoreDialog } from "./ScoreDialog";
import { WatchlistStar } from "./WatchlistStar";

const PAGE_SIZE = 25;

const COLUMNS: { key: SortKey; label: string; className?: string }[] = [
  { key: "price", label: "Price", className: "text-right" },
  { key: "change_pct", label: "Change", className: "text-right" },
  { key: "volume", label: "Volume", className: "text-right hidden md:table-cell" },
  { key: "rsi", label: "RSI 14", className: "text-right hidden sm:table-cell" },
];

function rsiClass(rsi: number | null): string {
  if (!isNum(rsi)) return "text-stone-700";
  if (rsi >= 70) return "text-down";
  if (rsi <= 30) return "text-info";
  if (rsi >= 50) return "text-up";
  return "text-stone-800";
}

function TrendChips({ item }: { item: Analysis }) {
  const { price } = item.quote;
  const { sma_20, sma_50 } = item.indicators;
  const chip = (label: string, above: boolean | null) => (
    <span
      className={clsx(
        "inline-flex items-center gap-0.5 rounded-full border px-1.5 py-px text-[10px] font-semibold",
        above === null
          ? "border-stone-300 text-stone-700"
          : above
            ? "border-up/30 bg-up/10 text-up"
            : "border-down/30 bg-down/10 text-down",
      )}
      title={above === null ? `${label}: not enough data` : `Price ${above ? "above" : "below"} ${label}`}
    >
      {label.replace("SMA", "")}
      <span aria-hidden>{above === null ? "·" : above ? "▲" : "▼"}</span>
      <span className="sr-only">{above === null ? "no data" : above ? "above" : "below"}</span>
    </span>
  );
  return (
    <div className="flex gap-1">
      {chip("SMA20", isNum(sma_20) ? price > sma_20 : null)}
      {chip("SMA50", isNum(sma_50) ? price > sma_50 : null)}
    </div>
  );
}

function RsiMeter({ rsi }: { rsi: number | null }) {
  return (
    <div className="ml-auto w-16">
      <div className={clsx("tabular text-right", rsiClass(rsi))}>{formatPrice(rsi, 1)}</div>
      <div className="relative mt-1 h-1 rounded-full bg-stone-300" aria-hidden>
        <span className="absolute inset-y-0 left-[30%] right-[30%] bg-stone-400" />
        {isNum(rsi) && (
          <span
            className="absolute top-1/2 size-2 -translate-x-1/2 -translate-y-1/2 rounded-full bg-stone-900 ring-2 ring-stone-50"
            style={{ left: `${Math.min(100, Math.max(0, rsi))}%` }}
          />
        )}
      </div>
    </div>
  );
}

interface SortHeaderProps {
  k: SortKey;
  label: string;
  className?: string;
  sortKey: SortKey;
  sortDir: SortDir;
  onSort: (key: SortKey) => void;
}

function SortHeader({ k, label, className, sortKey, sortDir, onSort }: SortHeaderProps) {
  const active = sortKey === k;
  const Icon = !active ? ArrowUpDown : sortDir === "desc" ? ArrowDown : ArrowUp;
  return (
    <th
      scope="col"
      className={clsx("px-3 py-2.5 font-medium", className)}
      aria-sort={active ? (sortDir === "asc" ? "ascending" : "descending") : "none"}
    >
      <button
        type="button"
        onClick={() => onSort(k)}
        className={clsx(
          "inline-flex items-center gap-1 hover:text-stone-900",
          active ? "text-accent" : "text-stone-700",
        )}
      >
        {label}
        <Icon className="size-3" aria-hidden />
      </button>
    </th>
  );
}

export function StocksTable() {
  const { data, error, isLoading, mutate } = useSWR<Overview>(keys.overview, () => api.marketOverview());
  const { toggle, pending, error: watchError, clearError } = useWatchlist();

  const [query, setQuery] = useState("");
  const [sector, setSector] = useState(ALL_SECTORS);
  const [watchlistOnly, setWatchlistOnly] = useState(false);
  const [sortKey, setSortKey] = useState<SortKey>("score");
  const [sortDir, setSortDir] = useState<SortDir>("desc");
  const [selected, setSelected] = useState<string | null>(null);
  const [page, setPage] = useState(0);

  const items = useMemo(() => data?.items ?? [], [data]);
  const sectors = useMemo(() => sectorsOf(items), [items]);
  const rows = useMemo(
    () => sortStocks(filterStocks(items, { query, sector, watchlistOnly }), sortKey, sortDir),
    [items, query, sector, watchlistOnly, sortKey, sortDir],
  );
  const pageCount = Math.max(1, Math.ceil(rows.length / PAGE_SIZE));
  const currentPage = Math.min(page, pageCount - 1);
  const pageRows = rows.slice(currentPage * PAGE_SIZE, (currentPage + 1) * PAGE_SIZE);
  const selectedAnalysis = items.find((i) => i.company.ticker === selected) ?? null;
  const watchCount = items.filter((i) => i.company.is_watchlist).length;

  function onSort(key: SortKey) {
    setPage(0);
    if (key === sortKey) setSortDir((d) => (d === "desc" ? "asc" : "desc"));
    else {
      setSortKey(key);
      setSortDir(key === "ticker" ? "asc" : "desc");
    }
  }

  const sortProps = { sortKey, sortDir, onSort };

  return (
    <Card
      title={
        <span>
          Stocks <span lang="ar" className="font-normal text-stone-700">· الأسهم</span>
        </span>
      }
      subtitle={data ? `${rows.length} of ${data.count} stocks · auto-refresh every minute` : undefined}
    >
      <div className="flex flex-wrap items-center gap-2 border-b border-stone-300 px-4 py-3">
        <label className="relative min-w-[14rem] flex-1">
          <span className="sr-only">Search stocks</span>
          <Search className="pointer-events-none absolute left-2.5 top-1/2 size-4 -translate-y-1/2 text-stone-700" />
          <input
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setPage(0);
            }}
            placeholder="Search ticker, name or الاسم…"
            className="w-full rounded-md border border-stone-300 bg-stone-100 py-1.5 pl-8 pr-8 text-sm placeholder:text-stone-700 focus:border-accent/60 focus:outline-none"
          />
          {query && (
            <button
              type="button"
              onClick={() => {
                setQuery("");
                setPage(0);
              }}
              className="absolute right-2 top-1/2 -translate-y-1/2 text-stone-700 hover:text-stone-900"
              aria-label="Clear search"
            >
              <X className="size-3.5" />
            </button>
          )}
        </label>
        <label>
          <span className="sr-only">Sector</span>
          <select
            value={sector}
            onChange={(e) => {
              setSector(e.target.value);
              setPage(0);
            }}
            className="rounded-md border border-stone-300 bg-stone-100 py-1.5 pl-2 pr-7 text-sm focus:border-accent/60 focus:outline-none"
          >
            <option value={ALL_SECTORS}>All sectors · كل القطاعات</option>
            {sectors.map((s) => (
              <option key={s.en} value={s.en}>
                {s.en} · {s.ar}
              </option>
            ))}
          </select>
        </label>
        <button
          type="button"
          onClick={() => {
            setWatchlistOnly((v) => !v);
            setPage(0);
          }}
          aria-pressed={watchlistOnly}
          className={clsx(
            "inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1.5 text-sm",
            watchlistOnly
              ? "border-accent/50 bg-accent/10 text-accent"
              : "border-stone-300 text-stone-800 hover:bg-stone-200",
          )}
        >
          <Star className={clsx("size-3.5", watchlistOnly && "fill-current")} aria-hidden />
          Watchlist
          <span className="tabular rounded bg-stone-200 px-1 text-[11px] text-stone-800">{watchCount}</span>
        </button>
      </div>

      {watchError && (
        <div className="flex items-center justify-between gap-3 border-b border-down/30 bg-down/10 px-4 py-2 text-xs text-down">
          <span>{watchError}</span>
          <button type="button" onClick={clearError} aria-label="Dismiss">
            <X className="size-3.5" />
          </button>
        </div>
      )}

      {error && !data ? (
        <ErrorState message={(error as Error).message} onRetry={() => mutate()} />
      ) : isLoading && !data ? (
        <TableSkeleton />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="border-b border-stone-300 text-left text-xs uppercase tracking-wider">
              <tr>
                <th scope="col" className="w-10 px-3 py-2.5">
                  <span className="sr-only">Watchlist</span>
                </th>
                <SortHeader k="ticker" label="Company" {...sortProps} />
                {COLUMNS.map((c) => (
                  <SortHeader key={c.key} k={c.key} label={c.label} className={c.className} {...sortProps} />
                ))}
                <th scope="col" className="hidden px-3 py-2.5 font-medium text-stone-700 lg:table-cell">
                  Trend
                </th>
                <SortHeader k="score" label="Score" className="text-center" {...sortProps} />
              </tr>
            </thead>
            <tbody className="divide-y divide-stone-200">
              {pageRows.map((item) => {
                const { company, quote, indicators, score } = item;
                const spike = isNum(indicators.volume_ratio) && indicators.volume_ratio >= 2;
                return (
                  <tr key={company.ticker} className="group transition hover:bg-stone-100">
                    <td className="px-3 py-2.5">
                      <WatchlistStar
                        active={company.is_watchlist}
                        busy={pending.has(company.ticker)}
                        onToggle={() => void toggle(company)}
                        label={company.name_en}
                      />
                    </td>
                    <td className="max-w-[18rem] px-3 py-2.5">
                      <Link
                        href={`/stocks/${encodeURIComponent(company.ticker)}`}
                        className="block hover:[&_span:first-child]:text-accent"
                      >
                        <CompanyName company={company} />
                      </Link>
                    </td>
                    <td className="tabular px-3 py-2.5 text-right">{formatPrice(quote.price)}</td>
                    <td className="px-3 py-2.5 text-right">
                      <ChangeText
                        pct={quote.change_pct}
                        className={clsx(
                          "rounded-full px-2 py-0.5 text-xs font-semibold",
                          isNum(quote.change_pct) && quote.change_pct > 0 && "bg-up/10",
                          isNum(quote.change_pct) && quote.change_pct < 0 && "bg-down/10",
                        )}
                      />
                    </td>
                    <td className="hidden px-3 py-2.5 text-right md:table-cell">
                      <div className="tabular">{formatCompact(quote.volume)}</div>
                      <div
                        className={clsx(
                          "tabular text-[11px]",
                          spike ? "font-semibold text-accent" : "text-stone-700",
                        )}
                        title="Volume vs 30-day average"
                      >
                        {spike && <Flame className="mr-0.5 inline size-3" aria-hidden />}
                        {formatRatio(indicators.volume_ratio)} avg
                      </div>
                    </td>
                    <td className="hidden px-3 py-2.5 text-right sm:table-cell">
                      <RsiMeter rsi={indicators.rsi_14} />
                    </td>
                    <td className="hidden px-3 py-2.5 lg:table-cell">
                      <TrendChips item={item} />
                    </td>
                    <td className="px-3 py-2.5 text-center">
                      <button
                        type="button"
                        onClick={() => setSelected(company.ticker)}
                        className="rounded-full transition hover:scale-110 focus-visible:outline focus-visible:outline-accent"
                        title={`${score.rating}: ${score.reasons.map((r) => r.text).join(" · ")}`}
                      >
                        <ScoreBadge score={score.score} />
                      </button>
                    </td>
                  </tr>
                );
              })}
              {rows.length === 0 && (
                <tr>
                  <td colSpan={8} className="px-4 py-10 text-center text-sm text-stone-700">
                    {watchlistOnly && watchCount === 0
                      ? "Your watchlist is empty. Tap ☆ on any stock to add it."
                      : "No stocks match your filters."}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
          {pageCount > 1 && (
            <nav
              aria-label="Stocks pages"
              className="flex items-center justify-between gap-3 border-t border-stone-200 px-4 py-2.5 text-xs text-stone-700"
            >
              <span className="tabular">
                {currentPage * PAGE_SIZE + 1}–{Math.min((currentPage + 1) * PAGE_SIZE, rows.length)} of{" "}
                {rows.length}
              </span>
              <div className="flex items-center gap-1">
                <button
                  type="button"
                  onClick={() => setPage(currentPage - 1)}
                  disabled={currentPage === 0}
                  className="inline-flex items-center rounded-md border border-stone-300 px-2 py-1 hover:bg-stone-200 disabled:opacity-40"
                  aria-label="Previous page"
                >
                  <ChevronLeft className="size-3.5" aria-hidden />
                </button>
                <span className="tabular px-2 text-stone-800">
                  {currentPage + 1} / {pageCount}
                </span>
                <button
                  type="button"
                  onClick={() => setPage(currentPage + 1)}
                  disabled={currentPage >= pageCount - 1}
                  className="inline-flex items-center rounded-md border border-stone-300 px-2 py-1 hover:bg-stone-200 disabled:opacity-40"
                  aria-label="Next page"
                >
                  <ChevronRight className="size-3.5" aria-hidden />
                </button>
              </div>
            </nav>
          )}
          {data && data.unavailable.length > 0 && (
            <p className="border-t border-stone-200 px-4 py-2 text-xs text-stone-700">
              Data temporarily unavailable for {data.unavailable.length} stock
              {data.unavailable.length === 1 ? "" : "s"}: {data.unavailable.slice(0, 12).join(", ")}
              {data.unavailable.length > 12 ? "…" : ""}
            </p>
          )}
        </div>
      )}
      <ScoreDialog analysis={selectedAnalysis} onClose={() => setSelected(null)} />
    </Card>
  );
}
