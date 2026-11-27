from tests.factories import downtrend, uptrend, with_volume_spike


async def test_health(client):
    r = await client.get("/api/v1/health")
    assert r.status_code == 200
    body = r.json()
    assert body["database"] == "ok"
    assert body["database_backend"] == "sqlite"
    assert body["redis"] == "ok"
    assert body["cache_ttl_seconds"] in (300, 3600)


async def test_companies_seeded(client):
    r = await client.get("/api/v1/companies")
    tickers = {c["ticker"] for c in r.json()}
    assert len(tickers) == 20
    assert {"2222.SR", "1120.SR", "7010.SR", "2010.SR"} <= tickers
    assert "^TASI.SR" not in tickers

    sectors = {c["sector_en"] for c in r.json()}
    assert {"Energy", "Banks", "Telecommunication", "Materials", "Health Care", "Retail"} <= sectors

    watch = await client.get("/api/v1/companies", params={"watchlist": True})
    assert {c["ticker"] for c in watch.json()} == {"2222.SR", "1120.SR", "7010.SR", "2010.SR"}


async def test_watchlist_toggle_and_ticker_normalization(client):
    r = await client.patch("/api/v1/companies/4013/watchlist", json={"is_watchlist": True})
    assert r.status_code == 200
    assert r.json()["ticker"] == "4013.SR"
    assert r.json()["is_watchlist"] is True


async def test_unknown_company_404(client):
    assert (await client.get("/api/v1/stocks/9999.SR/analysis")).status_code == 404
    assert (await client.get("/api/v1/companies/9999")).status_code == 404


async def test_analysis_shape(client, provider):
    provider.frames["2222.SR"] = with_volume_spike(uptrend(), 2.4, 1.0)
    r = await client.get("/api/v1/stocks/2222.SR/analysis")
    assert r.status_code == 200
    body = r.json()
    assert body["company"]["name_ar"] == "أرامكو السعودية"
    assert 1 <= body["score"]["score"] <= 10
    assert body["indicators"]["volume_ratio"] == 2.4
    assert any("Volume 2.4x above 30D avg" in reason["text"] for reason in body["score"]["reasons"])
    assert body["data_source"] == "live"

    again = await client.get("/api/v1/stocks/2222.SR/analysis")
    assert again.json()["score"] == body["score"]


async def test_overview_sorted_by_score(client, provider):
    provider.frames["1120.SR"] = downtrend()
    r = await client.get("/api/v1/market/overview")
    body = r.json()
    assert body["count"] == 20
    scores = [item["score"]["score"] for item in body["items"]]
    assert scores == sorted(scores, reverse=True)
    assert body["items"][-1]["company"]["ticker"] == "1120.SR"


async def test_overview_reports_unavailable(client, provider):
    provider.fail.add("4003.SR")
    body = (await client.get("/api/v1/market/overview")).json()
    assert body["unavailable"] == ["4003.SR"]
    assert body["count"] == 19


async def test_history_series(client):
    r = await client.get("/api/v1/stocks/7010.SR/history", params={"days": 60})
    points = r.json()["points"]
    assert len(points) == 60
    assert {"sma_20", "sma_50", "rsi_14", "avg_volume_30"} <= points[-1].keys()
    assert points[-1]["sma_50"] is not None


async def test_market_index(client):
    r = await client.get("/api/v1/market/index")
    assert r.status_code == 200
    assert r.json()["company"]["ticker"] == "^TASI.SR"


async def test_sync_endpoint(client, provider):
    provider.fail.add("4002.SR")
    body = (await client.post("/api/v1/market/sync")).json()
    assert body["failed"] == ["4002.SR"]
    assert body["succeeded"] == 20


async def test_scan_and_list_alerts(client, provider):
    provider.frames["1211.SR"] = with_volume_spike(uptrend(), 4.0, -2.5)
    scan = (await client.post("/api/v1/alerts/scan", params={"refresh": True})).json()
    assert any(
        a["ticker"] == "1211.SR" and a["alert_type"] == "volume_spike" for a in scan["new_alerts"]
    )

    listed = (await client.get("/api/v1/alerts", params={"ticker": "1211"})).json()
    assert listed and listed[0]["volume_ratio"] == 4.0
    assert "down 2.50%" in listed[0]["message"]

    filtered = await client.get("/api/v1/alerts", params={"alert_type": "golden_cross"})
    assert filtered.status_code == 200
    assert (await client.get("/api/v1/alerts", params={"alert_type": "bogus"})).status_code == 422


async def test_no_data_anywhere_returns_503(client, provider):
    provider.fail.add("5110.SR")
    r = await client.get("/api/v1/stocks/5110.SR/analysis")
    assert r.status_code == 503
