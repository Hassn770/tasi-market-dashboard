import { AlertsFeed } from "@/components/alerts/AlertsFeed";
import { MarketHero } from "@/components/market/MarketHero";
import { MarketMap } from "@/components/market/MarketMap";
import { SectorStrength } from "@/components/market/SectorStrength";
import { StocksTable } from "@/components/stocks/StocksTable";
import { TopPicks } from "@/components/stocks/TopPicks";

export default function DashboardPage() {
  return (
    <div className="space-y-5">
      <MarketHero />
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-[minmax(0,1fr)_24rem]">
        <MarketMap />
        <div className="flex flex-col gap-5">
          <TopPicks />
          <SectorStrength />
        </div>
      </div>
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-[minmax(0,1fr)_24rem]">
        <StocksTable />
        <AlertsFeed className="xl:sticky xl:top-28 xl:self-start" />
      </div>
    </div>
  );
}
