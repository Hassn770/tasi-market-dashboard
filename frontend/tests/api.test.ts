import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError, api, buildUrl } from "@/lib/api";

afterEach(() => vi.unstubAllGlobals());

describe("api client", () => {
  it("builds URLs and skips empty params", () => {
    expect(buildUrl("/alerts", { limit: 5, ticker: undefined, alert_type: "" })).toBe(
      "http://localhost:8000/api/v1/alerts?limit=5",
    );
  });

  it("encodes index tickers in paths", async () => {
    const fetchMock = vi.fn().mockImplementation(async () => new Response("{}", { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    await api.stock("^TASI.SR");
    expect(fetchMock.mock.calls[0]?.[0]).toBe("http://localhost:8000/api/v1/stocks/%5ETASI.SR");
  });

  it("uses POST/DELETE for watchlist", async () => {
    const fetchMock = vi.fn().mockImplementation(async () => new Response("{}", { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    await api.addToWatchlist("2222.SR");
    await api.removeFromWatchlist("2222.SR");
    expect(fetchMock.mock.calls.map((c) => (c[1] as RequestInit).method)).toEqual(["POST", "DELETE"]);
  });

  it("surfaces backend error details", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: "Company '9999.SR' is not tracked" }), { status: 404 }),
      ),
    );
    const err = await api.stock("9999").catch((e: unknown) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect((err as ApiError).status).toBe(404);
    expect((err as ApiError).message).toContain("not tracked");
  });

  it("reports network failures clearly", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("fetch failed")));
    await expect(api.health()).rejects.toMatchObject({ status: 0 });
  });
});
