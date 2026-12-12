// Pixel transition: a grid of cells flips from scene A to scene B in a seeded random order.
// At progress t exactly floor(t * cells) cells show B, so the effect is scrubbable (ScrollTrigger, hover).
import { dissolveOrder } from '../lib/motion-math.js';

export function makeDissolve(cols, rows, seed = 1) {
  const order = dissolveOrder(cols, rows, seed);
  const rank = new Int32Array(cols * rows);
  order.forEach((cell, i) => { rank[cell] = i; });             // cell -> when it flips
  return { cols, rows, rank };
}

/** drawA / drawB paint the full canvas; cells are composited with clip rects. Returns #cells showing B. */
export function drawDissolve(ctx, d, t, drawA, drawB, w, h) {
  const n = d.cols * d.rows, flipped = Math.floor(Math.min(1, Math.max(0, t)) * n);
  const cw = w / d.cols, ch = h / d.rows;
  drawA(ctx);
  ctx.save(); ctx.beginPath();
  for (let i = 0; i < n; i++) if (d.rank[i] < flipped) ctx.rect((i % d.cols) * cw, Math.floor(i / d.cols) * ch, cw + 0.5, ch + 0.5);
  ctx.clip(); drawB(ctx); ctx.restore();
  return flipped;
}
