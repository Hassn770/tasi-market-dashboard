"use client";

import { X } from "lucide-react";
import Link from "next/link";
import { useEffect, useRef } from "react";

import { CompanyName } from "@/components/ui/CompanyName";
import type { Analysis } from "@/lib/types";

import { ScoreBadge } from "./ScoreBadge";
import { ScoreBreakdown } from "./ScoreBreakdown";

interface ScoreDialogProps {
  analysis: Analysis | null;
  onClose: () => void;
}

export function ScoreDialog({ analysis, onClose }: ScoreDialogProps) {
  const ref = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (analysis && !dialog.open) dialog.showModal();
    if (!analysis && dialog.open) dialog.close();
  }, [analysis]);

  return (
    <dialog
      ref={ref}
      onClose={onClose}
      onClick={(e) => {
        if (e.target === ref.current) onClose();
      }}
      className="m-auto w-[min(32rem,calc(100vw-2rem))] rounded-xl border border-stone-400 bg-stone-50 p-0 text-stone-900 shadow-2xl backdrop:bg-stone-900/40 backdrop:backdrop-blur-sm"
      aria-labelledby="score-dialog-title"
    >
      {analysis && (
        <div className="p-5">
          <div className="flex items-start justify-between gap-4">
            <CompanyName company={analysis.company} showSector />
            <button
              type="button"
              onClick={onClose}
              className="rounded-md p-1 text-stone-700 hover:bg-stone-200 hover:text-stone-900"
              aria-label="Close"
            >
              <X className="size-4" />
            </button>
          </div>
          <div className="mt-4 flex items-center gap-4 rounded-lg bg-stone-100 p-3">
            <ScoreBadge score={analysis.score.score} size="lg" />
            <div>
              <p id="score-dialog-title" className="text-lg font-semibold">
                {analysis.score.rating}
              </p>
              <p className="text-xs text-stone-700">
                {analysis.score.raw_points.toFixed(1)} of 10 points · Opportunity Score
              </p>
            </div>
          </div>
          <div className="mt-5">
            <ScoreBreakdown score={analysis.score} />
          </div>
          <Link
            href={`/stocks/${encodeURIComponent(analysis.company.ticker)}`}
            className="mt-5 block rounded-md bg-accent/15 px-3 py-2 text-center text-sm font-medium text-accent hover:bg-accent/25"
          >
            Open chart & details
          </Link>
        </div>
      )}
    </dialog>
  );
}
