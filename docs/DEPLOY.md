# Deploying TASI Tracker

The production layout splits the app across two hosts:

| Part | Host | Why |
| --- | --- | --- |
| Next.js frontend | **Vercel** | First-class Next.js hosting, global CDN, free Hobby plan |
| FastAPI backend + alert scanner | **Render** (Docker web service) | Long-running process, so the 15-minute background scanner keeps working |
| PostgreSQL | **Neon** | Serverless Postgres with a free tier that does not expire |
| Redis cache | **Render Key Value** (or Upstash) | Redis-compatible, wired automatically by the Blueprint |

The backend side is defined in [`render.yaml`](../render.yaml), so it is one click once the database exists.

## 1. Database on Neon

1. Sign in to [Neon](https://neon.tech) with GitHub and create a project (for example `tasi`), region **AWS Europe (Frankfurt)** to sit next to the Render service.
2. On the project dashboard click **Connect** and copy the connection string. It looks like
   `postgresql://neondb_owner:<password>@ep-xxx.eu-central-1.aws.neon.tech/neondb?sslmode=require`.
   Keep it private: it contains the database password.
3. Nothing else is needed. The API creates its tables and seeds the companies on first start, and the
   `postgresql://` scheme plus `sslmode` / `channel_binding` options are converted to the asyncpg format automatically.

## 2. Backend on Render

1. Sign in to [Render](https://render.com) with GitHub.
2. **New → Blueprint**, pick the `tasi-market-dashboard` repository and keep `render.yaml`.
3. Render asks for the values marked `sync: false`:
   - `DATABASE_URL`: paste the Neon connection string from step 1.
   - `CORS_ORIGINS`: leave a placeholder for now (for example `http://localhost:3000`); you set the Vercel URL in step 4.
   - `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID`: optional, leave empty to disable.
4. Click **Apply**. Render creates `tasi-api` and `tasi-cache` and builds the backend image.
5. When the deploy is live, open `https://<your-service>.onrender.com/api/v1/health`. It should return `"status": "ok"`.
6. Load the first year of prices once:
   ```bash
   curl -X POST https://<your-service>.onrender.com/api/v1/market/sync
   ```

## 3. Frontend on Vercel

1. Sign in to [Vercel](https://vercel.com) with GitHub, **Add New → Project**, import `tasi-market-dashboard`.
2. Set **Root Directory** to `frontend`. The framework is detected as Next.js.
3. Add the environment variable
   `NEXT_PUBLIC_API_URL = https://<your-service>.onrender.com`
   (no trailing slash; it is baked in at build time).
4. **Deploy**. Note the URL, for example `https://tasi-market-dashboard.vercel.app`.

## 4. Connect the two

On Render, open `tasi-api → Environment`, set
`CORS_ORIGINS = https://tasi-market-dashboard.vercel.app` (comma-separate several origins, or use a JSON list) and save. Render redeploys, and the dashboard can now call the API.

## Free-tier caveats

- **Cold starts:** free Render web services sleep after about 15 minutes without traffic and take about a minute to wake. The first page load after a pause is slow, and the background scanner does not run while the service sleeps.
- **Neon free tier:** the database scales to zero when idle and wakes in under a second on the next query, so it adds almost nothing to the Render cold start. Storage on the free plan (0.5 GB) is far more than a year of prices for these tickers needs.
- **Yahoo Finance and cloud IPs:** Yahoo sometimes rate-limits or blocks datacenter IP ranges. The API then serves the last prices stored in Postgres and retries after a cool-down, so the site stays up but data can be stale.
- **Power BI:** the report reads the `ApiBase` parameter (default `http://localhost:8000`). Point it at the Render URL under *Transform data → Edit parameters* to use the hosted API.
