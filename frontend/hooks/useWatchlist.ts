"use client";

import { useCallback, useState } from "react";
import { useSWRConfig } from "swr";

import { api, keys } from "@/lib/api";
import { setWatchlistFlag } from "@/lib/stocks";
import type { Company, Overview, StockDetail } from "@/lib/types";

/** Optimistic watchlist toggling shared by the table and the detail page. */
export function useWatchlist() {
  const { mutate } = useSWRConfig();
  const [pending, setPending] = useState<ReadonlySet<string>>(new Set());
  const [error, setError] = useState<string | null>(null);

  const apply = useCallback(
    (ticker: string, value: boolean) => {
      void mutate<Overview>(
        keys.overview,
        (current) => (current ? setWatchlistFlag(current, ticker, value) : current),
        { revalidate: false },
      );
      void mutate<StockDetail>(
        keys.stock(ticker),
        (current) =>
          current ? { ...current, company: { ...current.company, is_watchlist: value } } : current,
        { revalidate: false },
      );
    },
    [mutate],
  );

  const toggle = useCallback(
    async (company: Company) => {
      const { ticker } = company;
      if (pending.has(ticker)) return;
      const next = !company.is_watchlist;
      setError(null);
      setPending((s) => new Set(s).add(ticker));
      apply(ticker, next); // optimistic
      try {
        await (next ? api.addToWatchlist(ticker) : api.removeFromWatchlist(ticker));
      } catch (e) {
        apply(ticker, !next); // roll back
        setError(`Could not update watchlist for ${company.name_en}: ${(e as Error).message}`);
      } finally {
        setPending((s) => {
          const copy = new Set(s);
          copy.delete(ticker);
          return copy;
        });
      }
    },
    [apply, pending],
  );

  return { toggle, pending, error, clearError: () => setError(null) };
}
