import { Activity, BookOpen } from "lucide-react";
import Link from "next/link";

import { MarketStatusBadge } from "@/components/market/MarketStatusBadge";
import { API_BASE_URL } from "@/lib/api";

export function Navbar() {
  return (
    <header className="sticky top-0 z-30 border-b border-ink-800 bg-ink-950/85 backdrop-blur">
      <div className="mx-auto flex h-14 max-w-[1600px] items-center justify-between gap-4 px-4 sm:px-6">
        <Link href="/" className="flex items-center gap-2.5" aria-label="TASI Tracker home">
          <span className="grid size-8 place-items-center rounded-lg bg-accent/15 text-accent">
            <Activity className="size-4.5" aria-hidden />
          </span>
          <span className="leading-tight">
            <span className="block text-sm font-bold tracking-wide">TASI Tracker</span>
            <span lang="ar" className="block text-[11px] text-ink-400">
              متتبع السوق السعودي
            </span>
          </span>
        </Link>
        <div className="flex items-center gap-3">
          <MarketStatusBadge />
          <a
            href={`${API_BASE_URL}/docs`}
            target="_blank"
            rel="noreferrer"
            className="hidden items-center gap-1.5 rounded-md px-2 py-1 text-xs text-ink-300 hover:bg-ink-800 hover:text-ink-100 sm:inline-flex"
          >
            <BookOpen className="size-3.5" aria-hidden /> API Docs
          </a>
        </div>
      </div>
    </header>
  );
}
