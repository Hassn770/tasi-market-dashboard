import clsx from "clsx";

import { scoreTone, type ScoreTone } from "@/lib/stocks";

const toneStyles: Record<ScoreTone, string> = {
  strong: "bg-up/20 text-up ring-up/50",
  positive: "bg-emerald-500/10 text-emerald-300 ring-emerald-400/30",
  neutral: "bg-accent/10 text-accent ring-accent/30",
  weak: "bg-orange-500/10 text-orange-300 ring-orange-400/30",
  "very-weak": "bg-down/15 text-down ring-down/40",
};

interface ScoreBadgeProps {
  score: number;
  size?: "sm" | "md" | "lg";
  className?: string;
}

export function ScoreBadge({ score, size = "md", className }: ScoreBadgeProps) {
  return (
    <span
      className={clsx(
        "tabular inline-grid place-items-center rounded-full font-bold ring-1",
        toneStyles[scoreTone(score)],
        size === "sm" && "size-7 text-xs",
        size === "md" && "size-9 text-sm",
        size === "lg" && "size-16 text-2xl",
        className,
      )}
      aria-label={`Opportunity score ${score} out of 10`}
    >
      {score}
    </span>
  );
}
