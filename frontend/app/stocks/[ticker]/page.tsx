import type { Metadata } from "next";

import { StockDetailView } from "@/components/stock/StockDetailView";

interface PageProps {
  params: Promise<{ ticker: string }>;
}

function normalizeTicker(raw: string): string {
  const t = decodeURIComponent(raw).trim().toUpperCase();
  return t.startsWith("^") || t.endsWith(".SR") ? t : `${t}.SR`;
}

export async function generateMetadata({ params }: PageProps): Promise<Metadata> {
  const { ticker } = await params;
  return { title: normalizeTicker(ticker) };
}

export default async function StockPage({ params }: PageProps) {
  const { ticker } = await params;
  return <StockDetailView ticker={normalizeTicker(ticker)} />;
}
