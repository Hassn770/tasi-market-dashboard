import { describe, expect, it } from "vitest";

import { isMarketOpen, riyadhTime } from "@/lib/market-hours";

// Riyadh is UTC+3 all year.
const at = (iso: string) => new Date(iso);

describe("Tadawul market hours", () => {
  it.each([
    ["2026-11-29T07:00:00Z", true], // Sunday 10:00 AST
    ["2026-11-26T11:59:00Z", true], // Thursday 14:59 AST
    ["2026-11-26T12:00:00Z", false], // Thursday 15:00 AST (closed)
    ["2026-11-29T06:59:00Z", false], // Sunday 09:59 AST
    ["2026-11-27T08:00:00Z", false], // Friday
    ["2026-11-28T08:00:00Z", false], // Saturday
  ])("%s -> open=%s", (iso, expected) => {
    expect(isMarketOpen(at(iso))).toBe(expected);
  });

  it("renders Riyadh wall-clock time", () => {
    expect(riyadhTime(at("2026-11-27T16:05:00Z"))).toBe("19:05");
  });
});
