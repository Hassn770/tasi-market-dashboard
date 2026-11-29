# Deploying TASI Tracker

The production layout splits the app across two hosts:

| Part | Host | Why |
| --- | --- | --- |
| Next.js frontend | **Vercel** | First-class Next.js hosting, global CDN, free Hobby plan |
| FastAPI backend + alert scanner | **Render** (Docker web service) | Long-running process, so the 15-minute background scanner keeps working |
| PostgreSQL | **Render Postgres** (or Neon) | Managed Postgres, wired automatically by the Blueprint |
| Redis cache | **Render Key Value** (or Upstash) | Redis-compatible, wired automatically by the Blueprint |

Everything is defined in [`render.yaml`](../render.yaml), so the backend side is one click.

## 1. Backend on Render

1. Sign in to [Render](https://render.com) with GitHub.
2. **New → Blueprint**, pick the `tasi-market-dashboard` repository and keep `render.yaml`.
3. Render asks for the values marked `sync: false`:
   - `CORS_ORIGINS`: leave a placeholder for now (for example `http://localhost:3000`); you set the Vercel URL in step 3.
   - `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID`: optional, leave empty to disable.
4. Click **Apply**. Render creates `tasi-api`, `tasi-db` and `tasi-cache` and builds the backend image.
5. When the deploy is live, open `https://<your-service>.onrender.com/api/v1/health`. It should return `"status": "ok"`.
6. Load the first year of prices once:
   ```bash
   curl -X POST https://<your-service>.onrender.com/api/v1/market/sync
   ```

## 2. Frontend on Vercel

1. Sign in to [Vercel](https://vercel.com) with GitHub, **Add New → Project**, import `tasi-market-dashboard`.
2. Set **Root Directory** to `frontend`. The framework is detected as Next.js.
3. Add the environment variable
   `NEXT_PUBLIC_API_URL = https://<your-service>.onrender.com`
   (no trailing slash; it is baked in at build time).
4. **Deploy**. Note the URL, for example `https://tasi-market-dashboard.vercel.app`.

## 3. Connect the two

On Render, open `tasi-api → Environment`, set
`CORS_ORIGINS = https://tasi-market-dashboard.vercel.app` (comma-separate several origins, or use a JSON list) and save. Render redeploys, and the dashboard can now call the API.

## Free-tier caveats

- **Cold starts:** free Render web services sleep after about 15 minutes without traffic and take about a minute to wake. The first page load after a pause is slow, and the background scanner does not run while the service sleeps.
- **Free Postgres expires** 30 days after creation. For a longer-lived demo, create a free [Neon](https://neon.tech) database and paste its connection string into `DATABASE_URL` on Render. Plain `postgres://` / `postgresql://` URLs and `sslmode=require` are converted to the asyncpg format automatically.
- **Yahoo Finance and cloud IPs:** Yahoo sometimes rate-limits or blocks datacenter IP ranges. The API then serves the last prices stored in Postgres and retries after a cool-down, so the site stays up but data can be stale.
- **Power BI:** the report reads the `ApiBase` parameter (default `http://localhost:8000`). Point it at the Render URL under *Transform data → Edit parameters* to use the hosted API.
