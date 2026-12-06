/*
 * Whether a figure's ink is inside the drawing it declares.
 *
 * A figure is an SVG with a `viewBox`: the box is the drawing, and anything outside it
 * is not drawn. An element outside the box is painted, contrast-checked and announced
 * correctly, and the reader sees an empty frame; the other checks cover what a figure
 * *says* and how it is *painted*, and this covers where it puts the ink.
 *
 * The decision lives here rather than in the page so it can be tested under plain
 * `node` — see `canvas --cases` — and because the two rules are the whole subject:
 *
 *   * **a text element must be inside.** A label is a thing to read, and half a
 *     clipped word is not a label;
 *   * **a mark may cross the edge, but must have ink inside.** A ray drawn to an
 *     instant centre 1,295 units off the canvas is intentional: the `viewBox` is the
 *     crop. `wishbone-hero` does exactly that, and a single rule for both would either
 *     fail it or miss a row of labels drawn below the frame.
 */

export type Box = { x: number; y: number; width: number; height: number };

export type Ink = "text" | "mark";

export const TEXT_SLACK = 0.5;

/**
 * The slack for a mark, and why it is larger.
 *
 * A stroke is centred on its path, so half of it lies on the far side of that path by
 * construction: a 3-unit axis line drawn exactly on the frame's edge has 1.5 units
 * outside it and none of that is a defect. 1.6 is half the widest stroke in the
 * collection, with a tenth of a unit of arithmetic.
 */
export const STROKE_TOLERANCE = 1.6;

export function overflow(inner: Box, outer: Box): number {
  return Math.max(
    outer.x - inner.x,
    outer.y - inner.y,
    inner.x + inner.width - (outer.x + outer.width),
    inner.y + inner.height - (outer.y + outer.height),
  );
}

/** Do the two boxes overlap at all, allowing `tolerance` at the edges? */
export function overlaps(a: Box, b: Box, tolerance = STROKE_TOLERANCE): boolean {
  return (
    a.x < b.x + b.width + tolerance &&
    b.x < a.x + a.width + tolerance &&
    a.y < b.y + b.height + tolerance &&
    b.y < a.y + a.height + tolerance
  );
}

export function outside(
  ink: Ink,
  box: Box,
  canvas: Box,
  tolerance: number,
): { outside: boolean; over: number } {
  const over = overflow(box, canvas);
  if (ink === "text") return { outside: over > tolerance, over };
  // its own stroke is allowed for: see `STROKE_TOLERANCE`.
  return { outside: !overlaps(box, canvas, STROKE_TOLERANCE), over };
}

/** The element's own space into the SVG's, as `page.evaluate` reports it: `[a,b,c,d,e,f]`. */
export type Matrix = [number, number, number, number, number, number];

export function transformBox(box: Box, m: Matrix): Box {
  const [a, b, c, d, e, f] = m;
  const points = [
    [box.x, box.y],
    [box.x + box.width, box.y],
    [box.x, box.y + box.height],
    [box.x + box.width, box.y + box.height],
  ].map(([x, y]) => ({ x: a * x + c * y + e, y: b * x + d * y + f }));
  const xs = points.map((p) => p.x);
  const ys = points.map((p) => p.y);
  const x = Math.min(...xs);
  const y = Math.min(...ys);
  return { x, y, width: Math.max(...xs) - x, height: Math.max(...ys) - y };
}
