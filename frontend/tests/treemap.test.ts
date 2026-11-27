import { describe, expect, it } from "vitest";

import { heatColor } from "@/lib/heat";
import { inset, squarify } from "@/lib/treemap";

const bounds = { x: 0, y: 0, w: 600, h: 400 };

describe("squarify", () => {
  it("keeps tile areas proportional to their values and fills the bounds", () => {
    const items = [6, 6, 4, 3, 2, 2, 1].map((value, i) => ({ value, item: `s${i}` }));
    const tiles = squarify(items, bounds);
    const total = items.reduce((a, d) => a + d.value, 0);

    expect(tiles).toHaveLength(items.length);
    const area = tiles.reduce((a, t) => a + t.w * t.h, 0);
    expect(area).toBeCloseTo(bounds.w * bounds.h, 4);
    for (const tile of tiles) {
      const value = items.find((d) => d.item === tile.item)!.value;
      expect(tile.w * tile.h).toBeCloseTo((value / total) * bounds.w * bounds.h, 4);
    }
  });

  it("keeps every tile inside the bounds", () => {
    const tiles = squarify(
      Array.from({ length: 20 }, (_, i) => ({ value: (i % 5) + 1, item: i })),
      bounds,
    );
    for (const t of tiles) {
      expect(t.x).toBeGreaterThanOrEqual(-1e-9);
      expect(t.y).toBeGreaterThanOrEqual(-1e-9);
      expect(t.x + t.w).toBeLessThanOrEqual(bounds.w + 1e-9);
      expect(t.y + t.h).toBeLessThanOrEqual(bounds.h + 1e-9);
    }
  });

  it("drops zero and negative weights and handles empty input", () => {
    expect(squarify([], bounds)).toEqual([]);
    expect(squarify([{ value: 0, item: "a" }, { value: 5, item: "b" }], bounds)).toHaveLength(1);
  });

  it("insets rects without going negative", () => {
    expect(inset({ x: 0, y: 0, w: 3, h: 10 }, 2)).toEqual({ x: 2, y: 2, w: 0, h: 6 });
  });
});

describe("heatColor", () => {
  it("is neutral for flat or missing changes and diverges by sign", () => {
    expect(heatColor(0)).toBe(heatColor(null));
    expect(heatColor(2)).not.toBe(heatColor(-2));
    expect(heatColor(10)).toBe(heatColor(3)); // saturates at the cap
  });
});
