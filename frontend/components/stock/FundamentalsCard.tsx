import { Card } from "@/components/ui/Card";
import {
  formatDividendYield,
  formatMarketCap,
  formatPct,
  formatPrice,
  isNum,
} from "@/lib/format";
import type { Fundamentals } from "@/lib/types";

function Stat({ label, labelAr, value }: { label: string; labelAr: string; value: string }) {
  return (
    <div className="rounded-lg bg-stone-100 px-3 py-2.5">
      <dt className="text-[11px] text-stone-700">
        {label} <span lang="ar">· {labelAr}</span>
      </dt>
      <dd className="tabular mt-0.5 text-sm font-semibold text-stone-900">{value}</dd>
    </div>
  );
}

export function FundamentalsCard({ f, price, isIndex }: { f: Fundamentals; price: number; isIndex: boolean }) {
  const low = f.fifty_two_week_low;
  const high = f.fifty_two_week_high;
  const position = isNum(low) && isNum(high) && high > low ? ((price - low) / (high - low)) * 100 : null;
  const currency = f.currency ?? "SAR";

  return (
    <Card title="Fundamentals" subtitle="Valuation & 52-week range">
      <div className="p-4">
        <dl className="grid grid-cols-2 gap-2">
          {!isIndex && (
            <>
              <Stat label="Market Cap" labelAr="القيمة السوقية" value={formatMarketCap(f.market_cap, currency)} />
              <Stat label="P/E (TTM)" labelAr="مكرر الربحية" value={formatPrice(f.pe_ratio)} />
              <Stat label="Forward P/E" labelAr="المكرر المتوقع" value={formatPrice(f.forward_pe)} />
              <Stat label="Price / Book" labelAr="السعر للقيمة الدفترية" value={formatPrice(f.price_to_book)} />
              <Stat label="Dividend Yield" labelAr="عائد التوزيعات" value={formatDividendYield(f.dividend_yield)} />
              <Stat label="EPS (TTM)" labelAr="ربحية السهم" value={formatPrice(f.eps)} />
            </>
          )}
          <Stat label="52W High" labelAr="أعلى ٥٢ أسبوع" value={formatPrice(high)} />
          <Stat label="52W Low" labelAr="أدنى ٥٢ أسبوع" value={formatPrice(low)} />
        </dl>

        {position !== null && (
          <div className="mt-4">
            <div className="relative h-1.5 rounded-full bg-gradient-to-r from-down/60 via-accent/60 to-up/60">
              <span
                className="absolute top-1/2 size-3 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-stone-50 bg-stone-900"
                style={{ left: `${Math.min(100, Math.max(0, position))}%` }}
                aria-hidden
              />
            </div>
            <div className="tabular mt-1.5 flex justify-between text-[11px] text-stone-700">
              <span>{formatPrice(low)}</span>
              <span>
                {formatPct(f.pct_from_52w_high)} from high
              </span>
              <span>{formatPrice(high)}</span>
            </div>
          </div>
        )}
        {!isIndex && f.market_cap === null && f.pe_ratio === null && (
          <p className="mt-3 text-[11px] text-stone-700">
            Valuation data is temporarily unavailable from the provider.
          </p>
        )}
      </div>
    </Card>
  );
}
