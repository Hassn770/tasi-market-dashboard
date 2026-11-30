// Diverging colour scale for daily change: brick (down) -> stone-600 neutral -> teal (up).
// Text and arrows always carry the sign too, so colour is never the only cue.

type RGB = [number, number, number];

// Endpoints keep white tile labels above 4.5:1 at every step of the blend.
const NEUTRAL: RGB = [111, 107, 99]; // stone-600
const UP: RGB = [0, 114, 95]; // up
const DOWN: RGB = [176, 58, 43]; // down

function mix(a: RGB, b: RGB, t: number): RGB {
  return [0, 1, 2].map((i) => Math.round(a[i]! + (b[i]! - a[i]!) * t)) as RGB;
}

/** Maps a % change to a fill colour. `cap` is the % at which colour saturates. */
export function heatColor(changePct: number | null | undefined, cap = 3): string {
  if (typeof changePct !== "number" || !Number.isFinite(changePct) || changePct === 0) {
    return `rgb(${NEUTRAL.join(" ")})`;
  }
  const t = Math.min(1, Math.abs(changePct) / cap);
  // Ease so small moves are still visibly tinted.
  const eased = 0.25 + 0.75 * Math.sqrt(t);
  return `rgb(${mix(NEUTRAL, changePct > 0 ? UP : DOWN, eased).join(" ")})`;
}
