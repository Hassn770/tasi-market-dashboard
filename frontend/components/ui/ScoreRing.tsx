import clsx from "clsx";

import { scoreTone, type ScoreTone } from "@/lib/stocks";

const toneColor: Record<ScoreTone, string> = {
  strong: "#2dd4bf",
  positive: "#7dd3a8",
  neutral: "#e8b04b",
  weak: "#f2a36b",
  "very-weak": "#f97362",
};

interface ScoreRingProps {
  score: number;
  size?: number;
  stroke?: number;
  className?: string;
  showMax?: boolean;
}

/** Circular 1-10 gauge. The number is always printed, so colour is never the only cue. */
export function ScoreRing({ score, size = 40, stroke = 3.5, className, showMax = false }: ScoreRingProps) {
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const filled = Math.min(1, Math.max(0, score / 10)) * c;
  const color = toneColor[scoreTone(score)];
  return (
    <span
      className={clsx("relative inline-grid shrink-0 place-items-center", className)}
      style={{ width: size, height: size }}
      role="img"
      aria-label={`Opportunity score ${score} out of 10`}
    >
      <svg width={size} height={size} className="-rotate-90" aria-hidden>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="rgb(255 255 255 / 0.08)" strokeWidth={stroke} />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={`${filled} ${c}`}
          style={{ filter: `drop-shadow(0 0 4px ${color}66)` }}
        />
      </svg>
      <span
        className="font-display absolute font-bold leading-none"
        style={{ fontSize: size * 0.36, color }}
      >
        {score}
        {showMax && <span className="text-[0.45em] font-medium text-ink-400">/10</span>}
      </span>
    </span>
  );
}
