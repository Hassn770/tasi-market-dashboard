import { BookOpen, CodeXml } from "lucide-react";
import Link from "next/link";

import { Logo } from "@/components/brand/Logo";
import { MarketStatusBadge } from "@/components/market/MarketStatusBadge";
import { TickerTape } from "@/components/market/TickerTape";
import { API_BASE_URL } from "@/lib/api";

export function Navbar() {
  return (
    <header className="sticky top-0 z-30 border-b border-stone-300/60 bg-stone-200/80 backdrop-blur-xl">
      <div className="mx-auto flex h-16 max-w-[1600px] items-center justify-between gap-4 px-4 sm:px-6">
        <Link href="/" className="group flex items-center gap-3" aria-label="TASI Tracker home">
          <Logo className="size-9 transition-transform duration-500 group-hover:rotate-45" />
          <span className="leading-tight">
            <span className="font-display block text-lg font-bold">
              TASI <span className="sand-text">Tracker</span>
            </span>
            <span lang="ar" className="block text-[11px] text-stone-700">
              نبض السوق السعودي
            </span>
          </span>
        </Link>
        <div className="flex items-center gap-2">
          <MarketStatusBadge />
          <a
            href={`${API_BASE_URL}/docs`}
            target="_blank"
            rel="noreferrer"
            className="hidden items-center gap-1.5 rounded-full px-3 py-1.5 text-xs text-stone-800 hover:bg-stone-200 hover:text-stone-900 sm:inline-flex"
          >
            <BookOpen className="size-3.5" aria-hidden /> API
          </a>
          <a
            href="https://github.com/Hassn770/tasi-market-dashboard"
            target="_blank"
            rel="noreferrer"
            aria-label="Source code on GitHub"
            className="hidden rounded-full p-2 text-stone-800 hover:bg-stone-200 hover:text-stone-900 sm:inline-flex"
          >
            <CodeXml className="size-4" aria-hidden />
          </a>
        </div>
      </div>
      <TickerTape />
    </header>
  );
}
