// Diverging colour scale for daily change: coral (down) -> neutral slate -> teal (up).
// Text and arrows always carry the sign too, so colour is never the only cue.

type RGB = [number, number, number];

const NEUTRAL: RGB = [42, 48, 52];
const UP: RGB = [20, 160, 140];
const DOWN: RGB = [214, 84, 66];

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
