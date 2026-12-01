"use client";

import clsx from "clsx";
import {
  BarChart3,
  Bell,
  Flame,
  RefreshCw,
  Snowflake,
  TrendingDown,
  TrendingUp,
  type LucideIcon,
} from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import useSWR, { useSWRConfig } from "swr";

import { Card } from "@/components/ui/Card";
import { ErrorState } from "@/components/ui/ErrorState";
import { Skeleton } from "@/components/ui/Skeleton";
import { useNow } from "@/hooks/useNow";
import { api, keys } from "@/lib/api";
import { formatDate, formatRatio, formatRelativeTime, tickerCode } from "@/lib/format";
import type { Alert, AlertType, Overview } from "@/lib/types";

const META: Record<AlertType, { icon: LucideIcon; label: string; tone: string }> = {
  volume_spike: { icon: BarChart3, label: "Volume spike", tone: "text-accent bg-accent/10" },
  golden_cross: { icon: TrendingUp, label: "Golden cross", tone: "text-up bg-up/10" },
  death_cross: { icon: TrendingDown, label: "Death cross", tone: "text-down bg-down/10" },
  rsi_overbought: { icon: Flame, label: "RSI overbought", tone: "text-orange-300 bg-orange-500/10" },
  rsi_oversold: { icon: Snowflake, label: "RSI oversold", tone: "text-info bg-info/10" },
};

type Filter = "volume_spike" | "all";

interface AlertsFeedProps {
  ticker?: string;
  limit?: number;
  defaultFilter?: Filter;
  className?: string;
}

export function AlertsFeed({ ticker, limit = 30, defaultFilter = "volume_spike", className }: AlertsFeedProps) {
  const [filter, setFilter] = useState<Filter>(defaultFilter);
  const [scanning, setScanning] = useState(false);
  const [scanMessage, setScanMessage] = useState<string | null>(null);
  const { mutate: globalMutate } = useSWRConfig();
  const now = useNow();

  const { data, error, isLoading, mutate } = useSWR<Alert[]>(keys.alerts(filter, ticker), () =>
    api.alerts({ limit, ticker, alert_type: filter === "all" ? undefined : filter }),
  );
  const { data: overview } = useSWR<Overview>(keys.overview, () => api.marketOverview());
  const names = new Map(overview?.items.map((i) => [i.company.ticker, i.company]) ?? []);

  async function runScan() {
    setScanning(true);
    setScanMessage(null);
    try {
      const result = await api.scanAlerts(false);
      setScanMessage(result.count === 0 ? "No new alerts" : `${result.count} new alert(s)`);
      await Promise.all([mutate(), globalMutate(keys.overview), globalMutate(keys.summary)]);
    } catch (e) {
      setScanMessage((e as Error).message);
    } finally {
      setScanning(false);
    }
  }

  return (
    <Card
      className={className}
      title={
        <span className="inline-flex items-center gap-2">
          <Bell className="size-4 text-accent" aria-hidden />
          Liquidity Alerts <span lang="ar" className="font-normal text-stone-700">· تنبيهات السيولة</span>
        </span>
      }
      subtitle="Volume ≥ 2.0x the 30-day average, crossovers and RSI extremes"
      action={
        <button
          type="button"
          onClick={runScan}
          disabled={scanning}
          className="inline-flex items-center gap-1.5 rounded-md border border-stone-400 px-2 py-1 text-xs text-stone-800 hover:bg-stone-200 disabled:opacity-60"
        >
          <RefreshCw className={clsx("size-3.5", scanning && "animate-spin")} aria-hidden />
          Scan
        </button>
      }
    >
      <div className="flex items-center gap-1 border-b border-stone-300 px-3 py-2" role="tablist">
        {(["volume_spike", "all"] as const).map((f) => (
          <button
            key={f}
            type="button"
            role="tab"
            aria-selected={filter === f}
            onClick={() => setFilter(f)}
            className={clsx(
              "rounded-md px-2.5 py-1 text-xs font-medium",
              filter === f ? "bg-stone-200 text-stone-900" : "text-stone-700 hover:text-stone-900",
            )}
          >
            {f === "all" ? "All signals" : "Volume spikes"}
          </button>
        ))}
        {scanMessage && <span className="ml-auto text-[11px] text-stone-700">{scanMessage}</span>}
      </div>

      {error && !data ? (
        <ErrorState message={(error as Error).message} onRetry={() => mutate()} />
      ) : isLoading && !data ? (
        <div className="space-y-3 p-4">
          {Array.from({ length: 5 }, (_, i) => (
            <Skeleton key={i} className="h-14 w-full" />
          ))}
        </div>
      ) : data && data.length === 0 ? (
        <p className="px-4 py-10 text-center text-sm text-stone-700">
          No alerts yet. The scanner runs every 15 minutes.
        </p>
      ) : (
        <ul className="max-h-[38rem] divide-y divide-stone-200 overflow-y-auto">
          {data?.map((alert) => {
            const meta = META[alert.alert_type];
            const Icon = meta.icon;
            const company = names.get(alert.ticker);
            return (
              <li key={alert.id} className="flex gap-3 px-4 py-3">
                <span className={clsx("mt-0.5 grid size-8 shrink-0 place-items-center rounded-md", meta.tone)}>
                  <Icon className="size-4" aria-hidden />
                </span>
                <div className="min-w-0 flex-1">
                  <div className="flex items-center justify-between gap-2">
                    <Link
                      href={`/stocks/${encodeURIComponent(alert.ticker)}`}
                      className="truncate text-sm font-semibold hover:text-accent"
                    >
                      {company?.name_en ?? alert.ticker}{" "}
                      <span className="tabular text-xs font-normal text-stone-700">
                        {tickerCode(alert.ticker)}
                      </span>
                    </Link>
                    {alert.volume_ratio !== null && (
                      <span
                        className={clsx(
                          "tabular shrink-0 rounded-full px-2 py-0.5 text-[11px] font-semibold",
                          alert.volume_ratio >= 3 ? "bg-down/15 text-down" : "bg-accent/15 text-accent",
                        )}
                      >
                        {formatRatio(alert.volume_ratio)}
                      </span>
                    )}
                  </div>
                  {company && (
                    <p lang="ar" className="text-xs text-stone-700">
                      {company.name_ar}
                    </p>
                  )}
                  <p className="mt-1 text-xs leading-relaxed text-stone-800">{alert.message}</p>
                  <p className="mt-1 text-[11px] text-stone-700">
                    {meta.label} · Session {formatDate(alert.trade_date)}
                    {now && <> · {formatRelativeTime(alert.created_at, now)}</>}
                  </p>
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </Card>
  );
}
