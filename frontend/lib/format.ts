// Number, currency and date formatting helpers (locale-stable for SSR/CSR parity).

const nf = (min: number, max: number) =>
  new Intl.NumberFormat("en-US", { minimumFractionDigits: min, maximumFractionDigits: max });

const price2 = nf(2, 2);
const int0 = nf(0, 0);

export function isNum(value: number | null | undefined): value is number {
  return typeof value === "number" && Number.isFinite(value);
}

export function formatPrice(value: number | null | undefined, digits = 2): string {
  if (!isNum(value)) return "—";
  return digits === 2 ? price2.format(value) : nf(digits, digits).format(value);
}

export function formatSigned(value: number | null | undefined, digits = 2): string {
  if (!isNum(value)) return "—";
  const sign = value > 0 ? "+" : value < 0 ? "−" : "";
  return `${sign}${nf(digits, digits).format(Math.abs(value))}`;
}

export function formatPct(value: number | null | undefined, digits = 2): string {
  if (!isNum(value)) return "—";
  return `${formatSigned(value, digits)}%`;
}

export function formatCompact(value: number | null | undefined): string {
  if (!isNum(value)) return "—";
  const abs = Math.abs(value);
  const units: [number, string][] = [
    [1e12, "T"],
    [1e9, "B"],
    [1e6, "M"],
    [1e3, "K"],
  ];
  for (const [size, suffix] of units) {
    if (abs >= size) return `${(value / size).toFixed(abs / size >= 100 ? 0 : 2)}${suffix}`;
  }
  return int0.format(value);
}

export function formatMarketCap(value: number | null | undefined, currency = "SAR"): string {
  return isNum(value) ? `${formatCompact(value)} ${currency}` : "—";
}

export function formatRatio(value: number | null | undefined): string {
  return isNum(value) ? `${value.toFixed(1)}x` : "—";
}

export function formatDividendYield(value: number | null | undefined): string {
  if (!isNum(value)) return "—";
  // yfinance reports either a fraction (0.058) or a percentage (5.8) depending on version.
  const pct = value < 1 ? value * 100 : value;
  return `${pct.toFixed(2)}%`;
}

export function tickerCode(ticker: string): string {
  return ticker.replace(/\.SR$/i, "");
}

export function formatRelativeTime(iso: string, now: Date = new Date()): string {
  const then = new Date(iso);
  const seconds = Math.round((now.getTime() - then.getTime()) / 1000);
  if (seconds < 45) return "just now";
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.round(hours / 24);
  if (days < 30) return `${days}d ago`;
  return then.toISOString().slice(0, 10);
}

export function formatDate(isoDate: string): string {
  const d = new Date(`${isoDate.slice(0, 10)}T00:00:00Z`);
  return new Intl.DateTimeFormat("en-GB", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  }).format(d);
}
