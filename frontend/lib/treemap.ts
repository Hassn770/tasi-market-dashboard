// Squarified treemap layout (Bruls, Huizing & van Wijk) with no dependencies.
// Used by the Market Map: sectors are laid out first, then stocks inside each sector.

export interface Rect {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface Weighted<T> {
  value: number;
  item: T;
}

export interface Tile<T> extends Rect {
  item: T;
}

function worstRatio(row: number[], side: number): number {
  const sum = row.reduce((a, b) => a + b, 0);
  const max = Math.max(...row);
  const min = Math.min(...row);
  const s2 = side * side;
  const sum2 = sum * sum;
  return Math.max((s2 * max) / sum2, sum2 / (s2 * min));
}

/** Lays weighted items into `bounds`; tile areas are proportional to `value`. */
export function squarify<T>(items: Weighted<T>[], bounds: Rect): Tile<T>[] {
  const valid = items.filter((d) => d.value > 0).sort((a, b) => b.value - a.value);
  const total = valid.reduce((a, d) => a + d.value, 0);
  if (!valid.length || total <= 0 || bounds.w <= 0 || bounds.h <= 0) return [];

  const scale = (bounds.w * bounds.h) / total;
  const areas = valid.map((d) => d.value * scale);
  const tiles: Tile<T>[] = [];
  let free: Rect = { ...bounds };
  let i = 0;

  while (i < areas.length) {
    const side = Math.min(free.w, free.h);
    const row = [areas[i]!];
    let j = i + 1;
    while (j < areas.length && worstRatio([...row, areas[j]!], side) <= worstRatio(row, side)) {
      row.push(areas[j]!);
      j += 1;
    }

    const rowArea = row.reduce((a, b) => a + b, 0);
    const horizontal = free.w >= free.h; // lay the row along the short side
    const thickness = rowArea / side;
    let offset = 0;
    row.forEach((area, k) => {
      const length = area / thickness;
      tiles.push({
        item: valid[i + k]!.item,
        ...(horizontal
          ? { x: free.x, y: free.y + offset, w: thickness, h: length }
          : { x: free.x + offset, y: free.y, w: length, h: thickness }),
      });
      offset += length;
    });

    free = horizontal
      ? { x: free.x + thickness, y: free.y, w: free.w - thickness, h: free.h }
      : { x: free.x, y: free.y + thickness, w: free.w, h: free.h - thickness };
    i = j;
  }
  return tiles;
}

/** Shrinks a rect on every side, never below zero size. */
export function inset(rect: Rect, by: number): Rect {
  return {
    x: rect.x + by,
    y: rect.y + by,
    w: Math.max(0, rect.w - by * 2),
    h: Math.max(0, rect.h - by * 2),
  };
}
