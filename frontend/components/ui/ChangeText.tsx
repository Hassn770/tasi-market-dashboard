import clsx from "clsx";
import { TrendingDown, TrendingUp } from "lucide-react";

import { formatPct, formatSigned, isNum } from "@/lib/format";

interface ChangeTextProps {
  pct: number | null | undefined;
  points?: number | null;
  withIcon?: boolean;
  className?: string;
}

export function changeColor(value: number | null | undefined): string {
  if (!isNum(value) || value === 0) return "text-stone-800";
  return value > 0 ? "text-up" : "text-down";
}

export function ChangeText({ pct, points, withIcon = false, className }: ChangeTextProps) {
  const Icon = isNum(pct) && pct < 0 ? TrendingDown : TrendingUp;
  return (
    <span className={clsx("tabular inline-flex items-center gap-1", changeColor(pct), className)}>
      {withIcon && isNum(pct) && pct !== 0 && <Icon className="size-3.5" aria-hidden />}
      {points !== undefined && <span>{formatSigned(points)}</span>}
      <span>{points !== undefined ? `(${formatPct(pct)})` : formatPct(pct)}</span>
    </span>
  );
}
