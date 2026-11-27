import { AlertsFeed } from "@/components/alerts/AlertsFeed";
import { MarketHeader } from "@/components/market/MarketHeader";
import { StocksTable } from "@/components/stocks/StocksTable";

export default function DashboardPage() {
  return (
    <div className="space-y-4">
      <MarketHeader />
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-[minmax(0,1fr)_24rem]">
        <StocksTable />
        <AlertsFeed className="xl:sticky xl:top-18 xl:self-start" />
      </div>
    </div>
  );
}
