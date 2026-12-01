"use client";

import clsx from "clsx";
import { Star } from "lucide-react";

interface WatchlistStarProps {
  active: boolean;
  busy?: boolean;
  onToggle: () => void;
  label: string;
}

export function WatchlistStar({ active, busy = false, onToggle, label }: WatchlistStarProps) {
  return (
    <button
      type="button"
      onClick={(e) => {
        e.stopPropagation();
        onToggle();
      }}
      disabled={busy}
      aria-pressed={active}
      aria-label={active ? `Remove ${label} from watchlist` : `Add ${label} to watchlist`}
      title={active ? "Remove from watchlist" : "Add to watchlist"}
      className={clsx(
        "rounded-md p-1 transition hover:bg-stone-200 disabled:opacity-60",
        active ? "text-accent" : "text-stone-500 hover:text-stone-800",
      )}
    >
      <Star className={clsx("size-4", active && "fill-current")} aria-hidden />
    </button>
  );
}
