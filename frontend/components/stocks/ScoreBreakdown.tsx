import clsx from "clsx";
import { CircleMinus, CirclePlus, CircleDot } from "lucide-react";

import type { Reason, Score } from "@/lib/types";

const PILLARS = [
  { key: "trend", label: "Trend alignment", labelAr: "اتجاه السعر" },
  { key: "momentum", label: "RSI momentum", labelAr: "الزخم" },
  { key: "volume", label: "Volume surge", labelAr: "حجم التداول" },
] as const;

const impactIcon = {
  positive: <CirclePlus className="size-4 shrink-0 text-up" aria-label="positive" />,
  negative: <CircleMinus className="size-4 shrink-0 text-down" aria-label="negative" />,
  neutral: <CircleDot className="size-4 shrink-0 text-stone-700" aria-label="neutral" />,
};

/** Per-pillar bars plus the human-readable reasons behind a 1-10 score. */
export function ScoreBreakdown({ score }: { score: Score }) {
  return (
    <div className="space-y-4">
      {PILLARS.map(({ key, label, labelAr }) => {
        const points = score.breakdown[key] ?? 0;
        const max = score.breakdown[`${key}_max`] ?? 1;
        const reasons = score.reasons.filter((r: Reason) => r.pillar === key);
        return (
          <div key={key}>
            <div className="mb-1.5 flex items-baseline justify-between text-xs">
              <span className="font-medium text-stone-900">
                {label} <span lang="ar" className="text-stone-700">· {labelAr}</span>
              </span>
              <span className="tabular text-stone-800">
                {points.toFixed(1)} / {max.toFixed(0)}
              </span>
            </div>
            <div className="h-1.5 overflow-hidden rounded-full bg-stone-200">
              <div
                className={clsx(
                  "h-full rounded-full",
                  points / max >= 0.66 ? "bg-up-mark" : points / max >= 0.34 ? "bg-accent" : "bg-down-mark",
                )}
                style={{ width: `${Math.min(100, (points / max) * 100)}%` }}
              />
            </div>
            <ul className="mt-2 space-y-1">
              {reasons.map((reason) => (
                <li key={reason.text} className="flex items-start gap-2 text-xs text-stone-800">
                  {impactIcon[reason.impact]}
                  <span>{reason.text}</span>
                </li>
              ))}
            </ul>
          </div>
        );
      })}
    </div>
  );
}
