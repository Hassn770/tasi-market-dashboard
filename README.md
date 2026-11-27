# TASI Tracker: Saudi Stock Market Analytics & Alert Platform

A production-style analytics backend for the Saudi Exchange (Tadawul All Share Index, **TASI**).
It pulls daily market data for 20 major TASI companies, computes technical indicators,
ranks every stock with a transparent **1-10 Opportunity Score**, and raises **unusual-volume,
crossover and RSI alerts**, with optional Telegram push notifications.

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-async-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-7-DC382D?logo=redis&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Tests](https://img.shields.io/badge/tests-61%20passing-brightgreen)

---

## Highlights

| Area | What it does |
| --- | --- |
| **Indicators** | SMA 20, SMA 50, RSI 14 (Wilder smoothing), 30-day average volume and relative volume, all vectorised with pandas/numpy |
| **Opportunity Score** | Explainable 1-10 score from trend alignment, RSI momentum zones and volume surge, returned with human-readable reasons such as `"Golden Cross momentum"` or `"Volume 2.4x above 30D avg"` |
| **Alerts** | Volume spike (≥ 2x the 30D average), Golden/Death Cross, RSI entering overbought/oversold. Idempotent per ticker, type and session |
| **Resilient data pipeline** | yfinance → PostgreSQL → Redis. When Yahoo fails or rate-limits, the API serves stored history and pauses live calls for a cool-down |
| **Market-aware caching** | Redis TTL of 5 minutes during Tadawul hours (Sun-Thu 10:00-15:00 AST) and 1 hour off-hours. Redis outages degrade to cache misses, never errors |
| **Zero-setup local mode** | If PostgreSQL is not configured or unreachable, the app falls back to SQLite automatically |
| **Notifications** | Optional Telegram bot alerts (bilingual company names) |
| **Quality** | 61 pytest tests (unit + API integration), Ruff lint/format, GitHub Actions CI, Dockerised services with health checks |

## Architecture

```mermaid
flowchart LR
    YF[(Yahoo Finance<br/>yfinance)] -->|daily OHLCV| MD[MarketDataService]
    MD <-->|5 min / 1 h TTL| R[(Redis)]
    MD <-->|upsert & fallback| PG[(PostgreSQL<br/>or SQLite)]
    MD --> AN[AnalyticsService<br/>indicators + score]
    MD --> AL[AlertService<br/>rule engine]
    AN --> API[FastAPI REST API]
    AL --> PG
    AL --> TG[Telegram Bot]
    SCH[AlertScheduler<br/>every 15 min] --> AL
    API --> UI[Next.js dashboard]
```

The backend follows a layered, dependency-injected design:

- **`api/`**: thin HTTP layer (routing, validation, response models)
- **`services/`**: business logic. `indicators.py` is pure functions with no I/O, so it is trivially testable
- **`repositories/`**: all SQL lives here (dialect-aware upserts for PostgreSQL and SQLite)
- **`models/`**: SQLAlchemy 2.0 typed ORM models
- **`core/`**: configuration, database engine with fallback, and the composition root (`container.py`) that wires everything together, so tests can swap in fakes for yfinance, Redis and Telegram

## Project structure

```
tasi-tracker/
├── docker-compose.yml          # PostgreSQL, Redis, backend
├── .env.example                # every setting, documented
├── .github/workflows/ci.yml    # lint + tests + Docker build
└── backend/
    ├── main.py                 # FastAPI app factory + lifespan (seed, scheduler)
    ├── requirements.txt
    ├── Dockerfile
    ├── core/
    │   ├── config.py           # typed settings (Postgres/SQLite, Redis, Telegram)
    │   ├── database.py         # async engine with automatic SQLite fallback
    │   ├── container.py        # dependency wiring
    │   ├── exceptions.py
    │   └── logging.py
    ├── models/                 # Company, PriceHistory, Alert
    ├── repositories/           # companies, prices, alerts
    ├── services/
    │   ├── indicators.py       # SMA, RSI, avg volume, crossovers, 1-10 score
    │   ├── market_data.py      # yfinance provider, DB fallback, rate-limit cool-down
    │   ├── cache.py            # Redis cache with market-hours TTL
    │   ├── market_hours.py     # Tadawul session calendar (Asia/Riyadh)
    │   ├── analytics.py        # analysis, overview, chart series
    │   ├── alerts.py           # alert rules, dedupe, notifications
    │   └── notifier.py         # Telegram Bot API client
    ├── schemas/                # Pydantic response models
    ├── api/routes/             # system, companies, market, alerts
    ├── seed/                   # 20 TASI companies + ^TASI.SR index, seed CLI
    ├── workers/scheduler.py    # periodic alert scan
    └── tests/                  # 61 tests
```

## The 1-10 Opportunity Score

Each stock earns up to **10 points** across three pillars. Every point awarded or withheld
comes with a reason, so the score is fully auditable.

| Pillar | Max | Rules |
| --- | --- | --- |
| **Trend alignment** | 4 | +1 price > SMA 20 · +1 price > SMA 50 · +1 SMA 20 > SMA 50 · +1 Golden Cross in the last 5 sessions (or +0.5 for an established uptrend) |
| **RSI momentum** | 3 | 50-65 healthy bullish = 3 · 65-70 strong = 2 · 40-50 neutral = 1.5 · <30 oversold rebound = 1.5 · 30-40 weak = 1 · 70-80 overbought = 0.5 · >80 = 0 |
| **Volume surge** | 3 | Relative volume vs. the 30-session average, read in the direction of the move: ≥2x on an up day = 3 … ≥2x on a down day = 0 |

`score = clamp(round(total), 1, 10)` and maps to a rating: 9-10 *Strong Opportunity*,
7-8 *Positive*, 5-6 *Neutral*, 3-4 *Weak*, 1-2 *Very Weak*.

Example response fragment:

```json
"score": {
  "score": 9,
  "rating": "Strong Opportunity",
  "breakdown": { "trend": 4.0, "momentum": 3.0, "volume": 2.5 },
  "reasons": [
    { "pillar": "trend", "text": "Golden Cross momentum", "impact": "positive", "points": 1.0 },
    { "pillar": "momentum", "text": "RSI 58.2: healthy bullish zone", "impact": "positive", "points": 3.0 },
    { "pillar": "volume", "text": "Volume 1.8x above 30D avg, buyers active", "impact": "positive", "points": 2.5 }
  ]
}
```

## Alert rules

| Type | Trigger (latest session) |
| --- | --- |
| `volume_spike` | volume ≥ `VOLUME_SPIKE_RATIO` (default 2.0) × average of the previous 30 sessions |
| `golden_cross` / `death_cross` | SMA 20 crosses above / below SMA 50 |
| `rsi_overbought` / `rsi_oversold` | RSI crosses above 70 / below 30 |

The baseline average **excludes the current bar**, so a spike never dilutes its own baseline.
A unique constraint on `(ticker, alert_type, trade_date)` makes scans idempotent: the background
scheduler can run every 15 minutes without duplicate alerts or duplicate Telegram messages.

## Quick start

### Docker (recommended)

```bash
cp .env.example .env
docker compose up -d --build
```

- API: http://localhost:8000
- Interactive docs (Swagger): http://localhost:8000/docs

On first start the API creates the tables, seeds the 20 companies and the TASI index, and
starts the alert scanner. To load a full year of history right away:

```bash
docker compose exec backend python -m seed.seed --with-history
```

### Local, without Docker

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn main:app --reload
```

With `DATABASE_URL` empty the app uses `backend/tasi.db` (SQLite). If Redis isn't running,
caching is skipped and everything else keeps working.

## API reference

All endpoints are prefixed with `/api/v1`. Tickers accept `2222`, `2222.sr` or `2222.SR`.

| Method | Endpoint | Description |
| --- | --- | --- |
| GET | `/health` | Database backend, Redis status, market open/closed, current cache TTL, rate-limit state |
| GET | `/companies?watchlist=&sector=` | Tracked companies (Arabic + English names and sectors) |
| GET | `/companies/{ticker}` | One company |
| PATCH | `/companies/{ticker}/watchlist` | `{"is_watchlist": true}` |
| GET | `/market/index` | TASI index (`^TASI.SR`) quote, indicators and score |
| GET | `/market/overview?watchlist=` | Every stock analysed and sorted by score |
| POST | `/market/sync` | Force-refresh price history for all tickers from yfinance |
| GET | `/stocks/{ticker}/analysis` | Quote, SMA 20/50, RSI 14, 30D avg volume, score + reasons, data source |
| GET | `/stocks/{ticker}/history?days=180` | Chart-ready OHLCV + indicator series |
| GET | `/alerts?ticker=&alert_type=&limit=&offset=` | Alert feed, newest first |
| POST | `/alerts/scan?refresh=` | Run the alert engine now |

Every analysis includes `data_source` (`live`, `cache` or `database`) so clients can show
whether they are looking at fresh or fallback data.

## Tracked universe

| Sector | Companies |
| --- | --- |
| Energy | Saudi Aramco (2222), Petro Rabigh (2380) |
| Banks | Al Rajhi (1120), SNB (1180), Riyad Bank (1010), SAB (1060), Alinma (1150) |
| Telecommunication | stc (7010), Mobily (7020), Zain KSA (7030) |
| Materials | SABIC (2010), Ma'aden (1211), SABIC Agri-Nutrients (2020) |
| Health Care | Dr. Sulaiman Al Habib (4013), Mouwasat (4002) |
| Retail | Jarir (4190), eXtra (4003) |
| Utilities | ACWA Power (2082), Saudi Electricity (5110) |
| Food & Beverages | Almarai (2280) |
| Index | TASI (`^TASI.SR`) |

The universe lives in `backend/seed/companies.py`. Add a line there and restart to track more.

## Configuration

Every setting is an environment variable, documented in [`.env.example`](.env.example).
The most useful ones:

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | *(empty → SQLite)* | `postgresql+asyncpg://user:pass@host/db` |
| `REDIS_URL` | `redis://localhost:6379/0` | Cache |
| `CACHE_TTL_TRADING_SECONDS` / `CACHE_TTL_OFF_HOURS_SECONDS` | 300 / 3600 | Market-aware TTLs |
| `VOLUME_SPIKE_RATIO` | 2.0 | Unusual-volume threshold |
| `SCANNER_INTERVAL_SECONDS` | 900 | Background alert scan period |
| `RATE_LIMIT_COOLDOWN_SECONDS` | 300 | Pause after a yfinance rate limit |
| `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` | *(empty)* | Enable Telegram push alerts |

### Telegram alerts (optional)

1. Create a bot with [@BotFather](https://t.me/BotFather) and copy the token.
2. Send any message to your bot, then open `https://api.telegram.org/bot<TOKEN>/getUpdates` to find your `chat.id`.
3. Put both values in `.env` and restart. `/api/v1/health` will show `"telegram_enabled": true`.

## Testing

```bash
cd backend
pytest -q          # 61 tests
ruff check . && ruff format --check .
```

The suite runs fully offline: yfinance, Redis and Telegram are replaced by in-memory fakes
(`FakeProvider`, `fakeredis`, `RecordingNotifier`) through the dependency container. It covers:

- RSI checked against a loop-based Wilder reference implementation, plus edge cases (all gains, all losses, flat)
- SMA, 30D average volume (excluding the current bar), golden/death cross detection
- Score bands, reasons and breakdown consistency
- Tadawul session calendar and TTL switching
- Live → cache → database fallback, rate-limit cool-down
- Alert rules, deduplication and notifications
- Every API endpoint, including 404/422/503 paths
- PostgreSQL → SQLite automatic fallback

## Design decisions

- **Async end to end.** FastAPI, SQLAlchemy 2.0 async and `redis.asyncio`. The blocking yfinance client runs in a worker thread behind a concurrency semaphore to stay polite to Yahoo.
- **Store everything you fetch.** Every successful download is upserted into `price_history`, so the platform keeps working during provider outages and builds its own dataset over time.
- **Explainability over black boxes.** The score is a small set of documented rules, and each response explains itself, which matters for anything finance-related.
- **Fail soft.** Redis down → no cache. Postgres down → SQLite. Yahoo down → database. A single bad ticker never breaks the overview; it is listed under `unavailable`.

## Roadmap

- Next.js (TypeScript + Tailwind) dashboard: market overview, stock detail charts, alert feed
- Alembic migrations
- Intraday (15-minute) data during trading hours

## Disclaimer

For educational and portfolio purposes only. Not investment advice. Market data comes from
Yahoo Finance via the unofficial `yfinance` library and may be delayed or incomplete.
