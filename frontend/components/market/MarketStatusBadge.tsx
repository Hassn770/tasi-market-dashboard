"use client";

import clsx from "clsx";

import { useNow } from "@/hooks/useNow";
import { isMarketOpen, riyadhTime } from "@/lib/market-hours";

export function MarketStatusBadge({ compact = false }: { compact?: boolean }) {
  const now = useNow();
  if (now === null) {
    return <span className="skeleton inline-block h-6 w-28 rounded-full" aria-hidden />;
  }
  const open = isMarketOpen(now);
  return (
    <span
      className={clsx(
        "inline-flex items-center gap-2 rounded-full border px-2.5 py-1 text-xs font-medium",
        open
          ? "border-up/40 bg-up/10 text-up"
          : "border-stone-400 bg-stone-200 text-stone-800",
      )}
      title="Tadawul trades Sunday to Thursday, 10:00-15:00 AST"
    >
      <span className="relative flex size-2">
        {open && (
          <span className="absolute inline-flex size-full animate-ping rounded-full bg-up-mark opacity-60" />
        )}
        <span className={clsx("relative inline-flex size-2 rounded-full", open ? "bg-up-mark" : "bg-stone-500")} />
      </span>
      {open ? "Market Open" : "Market Closed"}
      {!compact && <span className="tabular text-stone-700">{riyadhTime(now)} AST</span>}
    </span>
  );
}
