// Typed client for the TASI Tracker FastAPI backend.
import type {
  Alert,
  AlertType,
  Analysis,
  Company,
  Health,
  History,
  MarketSummary,
  Overview,
  ScanResult,
  StockDetail,
} from "./types";

export const API_BASE_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(
  /\/+$/,
  "",
);
export const API_PREFIX = "/api/v1";

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

type Query = Record<string, string | number | boolean | null | undefined>;

export function buildUrl(path: string, query?: Query): string {
  const url = new URL(`${API_BASE_URL}${API_PREFIX}${path}`);
  if (query) {
    for (const [key, value] of Object.entries(query)) {
      if (value !== undefined && value !== null && value !== "") {
        url.searchParams.set(key, String(value));
      }
    }
  }
  return url.toString();
}

async function request<T>(
  path: string,
  init: RequestInit & { query?: Query } = {},
): Promise<T> {
  const { query, ...rest } = init;
  let response: Response;
  try {
    response = await fetch(buildUrl(path, query), {
      ...rest,
      headers: { Accept: "application/json", ...rest.headers },
      cache: "no-store",
    });
  } catch {
    throw new ApiError(0, `Cannot reach the API at ${API_BASE_URL}. Is the backend running?`);
  }
  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = (await response.json()) as { detail?: unknown };
      if (typeof body.detail === "string") detail = body.detail;
    } catch {
      // Non-JSON error body: keep the HTTP status text.
    }
    throw new ApiError(response.status, detail || `Request failed (${response.status})`);
  }
  return (await response.json()) as T;
}

const enc = encodeURIComponent;

export const api = {
  health: () => request<Health>("/health"),

  marketSummary: () => request<MarketSummary>("/market/summary"),
  marketOverview: (watchlist = false) =>
    request<Overview>("/market/overview", { query: { watchlist } }),

  stocks: (params: { watchlist?: boolean; sector?: string } = {}) =>
    request<Analysis[]>("/stocks", { query: params }),
  stock: (ticker: string) => request<StockDetail>(`/stocks/${enc(ticker)}`),
  history: (ticker: string, days: number) =>
    request<History>(`/stocks/${enc(ticker)}/history`, { query: { days } }),

  companies: () => request<Company[]>("/companies"),
  watchlist: () => request<Company[]>("/watchlist"),
  addToWatchlist: (ticker: string) =>
    request<Company>(`/watchlist/${enc(ticker)}`, { method: "POST" }),
  removeFromWatchlist: (ticker: string) =>
    request<Company>(`/watchlist/${enc(ticker)}`, { method: "DELETE" }),

  alerts: (params: { limit?: number; ticker?: string; alert_type?: AlertType } = {}) =>
    request<Alert[]>("/alerts", { query: params }),
  scanAlerts: (refresh = false) =>
    request<ScanResult>("/alerts/scan", { method: "POST", query: { refresh } }),
};

// SWR cache keys, shared so mutations can target them.
export const keys = {
  summary: "market/summary",
  overview: "market/overview",
  stock: (ticker: string) => `stocks/${ticker}`,
  history: (ticker: string, days: number) => `stocks/${ticker}/history?days=${days}`,
  alerts: (type: AlertType | "all", ticker?: string) => `alerts?type=${type}&ticker=${ticker ?? ""}`,
} as const;
