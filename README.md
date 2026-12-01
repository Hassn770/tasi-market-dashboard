# TASI Tracker: Saudi Stock Market Analytics & Alert Dashboard

A full-stack analytics platform for the Saudi Exchange (Tadawul All Share Index, **TASI**).
It pulls daily market data for every company on the Tadawul Main Market (254 stocks), computes technical indicators, ranks every
stock with a transparent **1-10 Opportunity Score**, and raises **unusual-volume, crossover and RSI
alerts**. Everything is shown in a bilingual (Arabic/English), warm Stone-palette financial dashboard.

![CI](https://github.com/Hassn770/tasi-market-dashboard/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-async-009688?logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-strict-3178C6?logo=typescript&logoColor=white)
![Tailwind](https://img.shields.io/badge/Tailwind_CSS-4-06B6D4?logo=tailwindcss&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-7-DC382D?logo=redis&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Tests](https://img.shields.io/badge/tests-129%20passing-brightgreen)

![Dashboard](docs/screenshots/dashboard.png)

<sub>Screenshot rendered with synthetic demo data.</sub>

![Stock detail](docs/screenshots/stock-detail.png)

---

## Key engineering highlights

| Area | What it does |
| --- | --- |
| **Async FastAPI backend** | Fully async stack (FastAPI, SQLAlchemy 2.0 async, `redis.asyncio`). The blocking yfinance client runs in worker threads behind a concurrency semaphore |
| **Automated technical scoring** | SMA 20/50, RSI 14 (Wilder), 30-day average volume and relative volume, combined into an explainable 1-10 score with human-readable reasons such as `"Golden Cross momentum"` or `"Volume 2.4x above 30D avg"` |
| **Market-aware Redis caching** | 5-minute TTL during Tadawul hours (Sun-Thu 10:00-15:00 AST), 1 hour off-hours, 6 hours for fundamentals. A Redis outage degrades to cache misses, never to errors |
| **Resilient data pipeline** | yfinance → PostgreSQL → Redis. When Yahoo fails or rate-limits, the API serves stored history and pauses live calls for a cool-down |
| **Alert engine** | Volume spikes (≥ 2x the 30D average), Golden/Death Cross, RSI overbought/oversold. Idempotent per ticker, type and session, with optional Telegram push |
| **"Najd Stone" dashboard** | Next.js App Router + TypeScript + Tailwind with its own visual identity (Stone neutral scale with `--stone-200` as the surface, desert-gold accent, Najdi star pattern, colour-blind-checked teal/brick for gains and losses, all text at WCAG AA contrast): scrolling quote tape, index hero with an interactive 12-month area chart, market-pulse gauge and breadth bar, a sector-grouped market heat map built on a hand-written squarified treemap, top setups with score reasons, sector strength bars, sortable/filterable stocks table with RSI meters, optimistic watchlist, alerts feed, candlestick chart with SMA overlays, volume and a synchronised RSI pane |
| **Zero-setup local mode** | PostgreSQL unreachable or not configured → automatic SQLite fallback |
| **Quality** | 93 pytest + 36 Vitest tests, Ruff, ESLint, strict TypeScript, GitHub Actions CI, multi-stage Docker images with health checks, non-root containers |

## System architecture

```mermaid
flowchart LR
    subgraph Client
        UI["Next.js dashboard<br/>(App Router, SWR, lightweight-charts)"]
    end

    subgraph Backend["FastAPI backend (async)"]
        API["REST API /api/v1"]
        AN["AnalyticsService<br/>indicators + 1-10 score"]
        MD["MarketDataService<br/>fetch, persist, fallback"]
        AL["AlertService<br/>rule engine"]
        SCH["MarketRefresher<br/>batch sync + alerts, every 15 min"]
    end

    YF[("Yahoo Finance<br/>yfinance")]
    PG[("PostgreSQL<br/>SQLite fallback")]
    R[("Redis<br/>market-hours TTL")]
    TG["Telegram Bot"]

    UI -- "HTTP / JSON" --> API
    API --> AN
    API --> AL
    AN --> MD
    AL --> MD
    SCH --> AL
    MD -- "daily OHLCV + fundamentals" --> YF
    MD <-- "cache-aside" --> R
    AN <-- "analysis cache" --> R
    MD <-- "upsert / fallback reads" --> PG
    AL -- "deduplicated alerts" --> PG
    AL -- "push (optional)" --> TG
```

**Read path for a stock:** Redis hit → return. On a miss, fetch from yfinance, upsert into
PostgreSQL, cache and return. If yfinance errors or rate-limits, serve the stored history from
PostgreSQL. Every response carries `data_source` (`live`, `cache` or `database`), and the UI shows it.

### Backend layers

- **`api/`**: thin HTTP layer (routing, validation, Pydantic response models)
- **`services/`**: business logic. `indicators.py` is pure functions with no I/O
- **`repositories/`**: all SQL, with dialect-aware upserts for PostgreSQL and SQLite
- **`models/`**: typed SQLAlchemy 2.0 ORM models
- **`core/`**: settings, DB engine with fallback, and `container.py`, the composition root that
  lets tests swap yfinance, Redis and Telegram for in-memory fakes

### Frontend structure

- **`lib/api.ts`**: typed fetch client for every endpoint, plus `ApiError` and shared SWR cache keys
- **`lib/stocks.ts`, `lib/format.ts`, `lib/market-hours.ts`, `lib/chart-data.ts`**: pure, unit-tested logic
- **`hooks/useWatchlist.ts`**: optimistic watchlist toggling with rollback on failure
- **`components/`**: `market/` (index + KPI header), `stocks/` (table, score badge and breakdown
  dialog), `alerts/` (liquidity feed), `stock/` (chart, fundamentals, detail view), `ui/` (primitives)

## Features

### Dashboard (`/`)
- **TASI index header**: value, daily point and % change, advancers/decliners, RSI, plus a live
  **Market Open/Closed** badge computed from Tadawul hours in Asia/Riyadh time
- **KPI cards**: Top Gainer, Top Loser and Highest Volume stock, each with its score
- **Stocks table**: search by ticker or Arabic/English name (Arabic hamza-insensitive), filter by
  sector or watchlist only, and sort by price, change %, volume, RSI or score. Color-coded score
  badges open a dialog with the full scoring breakdown
- **Watchlist stars**: `POST`/`DELETE /watchlist/{ticker}` with optimistic UI and automatic rollback
- **Liquidity Alerts feed**: volume spikes with ratio badges and relative timestamps, an "All signals"
  tab and an on-demand **Scan** button
- Loading skeletons everywhere, error states with retry, and a responsive layout from mobile to wide screens

### Stock detail (`/stocks/[ticker]`)
- **Candlestick chart** (TradingView lightweight-charts) with toggleable **SMA 20** and **SMA 50**
  overlays, a **volume** pane and a synchronised **RSI (14)** pane with 30/70 threshold lines. It has a
  crosshair OHLC legend and 3M/6M/1Y ranges
- **Opportunity Score card**: per-pillar progress bars and every reason behind the score
- **Fundamentals**: market cap, P/E (TTM), forward P/E, P/B, dividend yield, EPS, 52-week high/low
  with a range bar showing the current position
- **Technical indicators** strip and the stock's own alert history

## The 1-10 Opportunity Score

| Pillar | Max | Rules |
| --- | --- | --- |
| **Trend alignment** | 4 | +1 price > SMA 20 · +1 price > SMA 50 · +1 SMA 20 > SMA 50 · +1 Golden Cross in the last 5 sessions (or +0.5 for an established uptrend) |
| **RSI momentum** | 3 | 50-65 healthy bullish = 3 · 65-70 strong = 2 · 40-50 neutral = 1.5 · <30 oversold rebound = 1.5 · 30-40 weak = 1 · 70-80 overbought = 0.5 · >80 = 0 |
| **Volume surge** | 3 | Relative volume vs. the 30-session average, read in the direction of the move: ≥2x on an up day = 3 … ≥2x on a down day = 0 |

`score = clamp(round(total), 1, 10)` and maps to a rating: 9-10 *Strong Opportunity*, 7-8 *Positive*,
5-6 *Neutral*, 3-4 *Weak*, 1-2 *Very Weak*.

## Alert rules

| Type | Trigger (latest session) |
| --- | --- |
| `volume_spike` | volume ≥ `VOLUME_SPIKE_RATIO` (default 2.0) × average of the previous 30 sessions |
| `golden_cross` / `death_cross` | SMA 20 crosses above / below SMA 50 |
| `rsi_overbought` / `rsi_oversold` | RSI crosses above 70 / below 30 |

The baseline average **excludes the current bar**, so a spike never dilutes its own baseline.
A unique constraint on `(ticker, alert_type, trade_date)` keeps scans idempotent.

## Getting started

### Option A: Docker (recommended)

Requirements: Docker Desktop (or Docker Engine + Compose v2).

```bash
git clone https://github.com/Hassn770/tasi-market-dashboard.git
cd tasi-market-dashboard
cp .env.example .env          # optional: every value has a sensible default
docker compose up -d --build
```

| Service | URL |
| --- | --- |
| Dashboard | http://localhost:3000 |
| API | http://localhost:8000 |
| Swagger docs | http://localhost:8000/docs |

On first start the backend creates the tables, seeds the 254 companies and the TASI index, and
starts the market refresher, which downloads the first year of prices in batches of 40 tickers per
Yahoo request (seven requests for the whole market). To force a full refresh:

```bash
curl -X POST http://localhost:8000/api/v1/market/sync
```

Useful commands:

```bash
docker compose ps                 # health status of all 4 services
docker compose logs -f backend    # follow API logs
docker compose down               # stop (data persists in named volumes)
docker compose down -v            # stop and wipe PostgreSQL/Redis data
```

### Option B: Local development

Requirements: Python 3.12+, Node.js 20.9+. Redis and PostgreSQL are optional.

**Backend**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn main:app --reload          # http://localhost:8000
```

With `DATABASE_URL` empty the API uses `backend/tasi.db` (SQLite). Without Redis, caching is simply
skipped. To run only the data stores in Docker: `docker compose up -d postgres redis`, then set
`DATABASE_URL=postgresql+asyncpg://tasi:tasi@localhost:5432/tasi` in `.env`.

**Frontend**

```bash
cd frontend
npm install
cp .env.example .env.local          # NEXT_PUBLIC_API_URL=http://localhost:8000
npm run dev                         # http://localhost:3000
```


### Option C: Deploy online (Vercel + Render + Neon)

The frontend deploys to Vercel, PostgreSQL runs on Neon, and the API and Redis deploy to Render from the included [`render.yaml`](render.yaml) Blueprint. Step-by-step guide: [docs/DEPLOY.md](docs/DEPLOY.md).

## API reference

All endpoints are prefixed with `/api/v1`. Tickers accept `2222`, `2222.sr` or `2222.SR`.
Full interactive docs live at `/docs`.

| Method | Endpoint | Description |
| --- | --- | --- |
| GET | `/ping` | Liveness only, touches no database or cache (used by health checks and keep-alive) |
| GET | `/health` | DB backend, Redis status, market open/closed, current cache TTL, rate-limit state |
| GET | `/market/summary` | TASI index, market status, top gainer/loser, most active, advancers/decliners |
| GET | `/market/overview?watchlist=` | Every stock analysed and sorted by score, plus unavailable tickers |
| GET | `/market/index` | TASI index (`^TASI.SR`) quote, indicators and score |
| POST | `/market/sync` | Force-refresh price history for all tickers |
| GET | `/stocks?watchlist=&sector=` | Scored stock list |
| GET | `/stocks/{ticker}` | Quote, indicators, score + reasons, fundamentals (P/E, market cap, 52W range) |
| GET | `/stocks/{ticker}/analysis` | Quote, indicators and score (no fundamentals) |
| GET | `/stocks/{ticker}/history?days=180` | Chart-ready OHLCV + SMA 20/50 + RSI 14 + 30D avg volume |
| GET | `/watchlist` | Watchlist companies |
| POST | `/watchlist/{ticker}` | Add to watchlist (idempotent) |
| DELETE | `/watchlist/{ticker}` | Remove from watchlist |
| GET | `/companies?watchlist=&sector=` | Tracked companies with Arabic/English names and sectors |
| GET | `/companies/{ticker}` | One company |
| PATCH | `/companies/{ticker}/watchlist` | `{"is_watchlist": true}` |
| GET | `/alerts?ticker=&alert_type=&limit=&offset=` | Alert feed, newest first |
| POST | `/alerts/scan?refresh=` | Run the alert engine now |

## Tracked universe

Every company listed on the Tadawul **Main Market**, plus the TASI index (`^TASI.SR`). Nomu (the
parallel market), REITs and ETFs are excluded. The list lives in
[`backend/seed/universe.json`](backend/seed/universe.json) with English and Arabic trading names
and the Tadawul sector classification, compiled from public company listings, so adding a new listing is a one-line JSON change.

| Sector | Companies |
| --- | --- |
| Materials | 49 |
| Insurance | 25 |
| Food & Beverages | 22 |
| Consumer Services | 19 |
| Capital Goods | 18 |
| Real Estate | 16 |
| Health Care | 12 |
| Discretionary Retail | 12 |
| Banks | 10 |
| Financial Services | 10 |
| Transportation | 9 |
| Staples Retail | 8 |
| Software & Services | 8 |
| Commercial Services | 7 |
| Energy | 6 |
| Utilities | 6 |
| Consumer Durables | 5 |
| Media | 4 |
| Telecom | 4 |
| Pharma | 3 |
| Household Products | 1 |
| **Total** | **254** |

### How the data stays fresh without hammering Yahoo

- **Batch sync.** `MarketRefresher` downloads 40 tickers per Yahoo request with a short pause
  between requests. Tickers that already hold a year of history only fetch the last month.
- **Schedule.** Every 30 minutes while Tadawul is open (yfinance still makes one HTTP call per
  ticker inside a batch, so about 255 calls per sync), and once after each close (with a 30-minute
  settle so the closing auction is in the bar).
- **Reads never call Yahoo.** Page requests read Redis, then PostgreSQL. The full-market overview is
  built from one bulk query, computed once, cached, and served gzipped (about 340 KB raw).
- **Load test** (254 stocks, one year each, local): batch sync 6 s, cold overview 2 s, warm overview
  under 5 ms, 164 MB peak memory.

### Running on free tiers

The live demo runs on Render Free (API and Redis), Neon Free (PostgreSQL) and Vercel Hobby.
A few choices keep it inside those limits:

- **Keep-alive.** A GitHub Actions cron ([`keep-alive.yml`](.github/workflows/keep-alive.yml))
  pings `/api/v1/ping` every 10 minutes from 07:00 to 23:59 Riyadh time, so the API is warm
  during the day without spending all of Render's 750 free monthly hours. Overnight it sleeps,
  and the first visit then shows a "server is starting" banner for about a minute.
- **Let the database sleep.** Platform health checks hit `/ping`, which never touches the
  database. Outside market hours the refresher skips recomputing once the cache is warm, so
  Neon can scale to zero instead of waking every 15 minutes.

## Configuration

Every setting is an environment variable, documented in [`.env.example`](.env.example).

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | *(empty → SQLite)* | `postgresql+asyncpg://user:pass@host/db` |
| `REDIS_URL` | `redis://localhost:6379/0` | Cache |
| `CACHE_TTL_TRADING_SECONDS` / `CACHE_TTL_OFF_HOURS_SECONDS` | 300 / 3600 | Market-aware TTLs |
| `FUNDAMENTALS_TTL_SECONDS` | 21600 | Cache for P/E, market cap and similar fields |
| `VOLUME_SPIKE_RATIO` | 2.0 | Unusual-volume threshold |
| `SCANNER_INTERVAL_SECONDS` | 900 | Background alert scan period |
| `RATE_LIMIT_COOLDOWN_SECONDS` | 300 | Pause after a yfinance rate limit |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | API URL as seen by the browser (frontend build arg) |
| `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` | *(empty)* | Enable Telegram push alerts |

### Telegram alerts (optional)

1. Create a bot with [@BotFather](https://t.me/BotFather) and copy the token.
2. Send any message to your bot, then open `https://api.telegram.org/bot<TOKEN>/getUpdates` to find your `chat.id`.
3. Put both values in `.env` and run `docker compose up -d`. `/api/v1/health` will report `"telegram_enabled": true`.

## Power BI report

`powerbi/` holds a Power BI project (PBIP, TMDL + PBIR, so it diffs cleanly in Git) built on the same REST API, with no database credentials:

- **Data:** `/companies`, `/stocks`, `/stocks/{ticker}/history`, `/alerts` and `/market/index` loaded through Power Query `Web.Contents` against an `ApiBase` parameter (default `http://localhost:8000`).
- **Page "TASI Overview":** KPI row (TASI level and change, advancers/decliners, average score, alert count), score ranking, market table, price vs SMA 20/50 chart and unusual-volume alerts. The company slicer only drives the price chart, so market-wide KPIs stay market-wide.

To open it: start the stack with `docker compose up -d`, open `powerbi/TASI.pbip` in Power BI Desktop, choose **Anonymous** for `localhost:8000` and click **Refresh**.

## Testing & quality

```bash
# Backend: 82 tests, fully offline (fake yfinance, fakeredis, recording notifier)
cd backend && pytest -q && ruff check . && ruff format --check .

# Frontend: 36 tests + lint + strict type-check + production build
cd frontend && npm test && npm run lint && npm run typecheck && npm run build
```

Backend coverage includes RSI checked against a loop-based Wilder reference, SMA and 30D volume
baselines, crossover detection, score bands and reasons, the Tadawul calendar and TTL switching,
live → cache → database fallback, rate-limit cool-down, alert dedupe and notifications, every API
endpoint (including 404/422/503 paths), and the PostgreSQL → SQLite fallback.

Frontend coverage includes search (bilingual, hamza-insensitive), sorting with nulls last,
immutable watchlist updates, number/currency formatting, market hours, chart data transforms and
the API client's URL building and error handling.

CI (GitHub Actions) runs both suites, lint and type checks, then builds both Docker images.

## Design decisions

- **Store everything you fetch.** Each successful download is upserted into `price_history`, so the
  platform keeps working through provider outages and builds its own dataset over time.
- **Explainability over black boxes.** The score is a small set of documented rules, and every
  response explains itself, which matters for anything finance-related.
- **Fail soft.** Redis down → no cache. Postgres down → SQLite. Yahoo down → database. One bad ticker
  never breaks the overview; it is listed under `unavailable`.
- **Optimistic UI.** Watchlist changes render instantly and roll back if the API call fails.
- **Small production images.** Multi-stage builds: a Python venv copied into a slim runtime, and the
  Next.js `standalone` output on Alpine. Both run as non-root users with health checks.

## Disclaimer

For educational and portfolio purposes only. Not investment advice. Market data comes from Yahoo
Finance via the unofficial `yfinance` library and may be delayed or incomplete.
