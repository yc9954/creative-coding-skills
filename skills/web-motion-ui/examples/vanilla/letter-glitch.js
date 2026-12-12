// Letter glitch background: a monospace grid of glyphs; a seeded fraction re-rolls each tick and
// colors ease between palette entries. Canvas 2D, frame-driven.
import { rng } from '../lib/motion-math.js';

const GLYPHS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789$#@%&*+=<>/';
const COLORS = [[43, 74, 203], [97, 220, 163], [97, 179, 220]];

export function createGlitch(cols, rows, seed = 1) {
  const r = rng(seed);
  const cells = Array.from({ length: cols * rows }, () => ({ g: GLYPHS[Math.floor(r() * GLYPHS.length)], c: Math.floor(r() * COLORS.length), mix: 1 }));
  return { cols, rows, cells, r };
}

export function stepGlitch(s, rate = 0.04) {
  for (const cell of s.cells) {
    if (s.r() < rate) { cell.g = GLYPHS[Math.floor(s.r() * GLYPHS.length)]; cell.prev = cell.c; cell.c = Math.floor(s.r() * COLORS.length); cell.mix = 0; }
    cell.mix = Math.min(1, cell.mix + 0.1);
  }
}

export function drawGlitch(ctx, s, w, h) {
  const cw = w / s.cols, ch = h / s.rows;
  ctx.fillStyle = '#000'; ctx.fillRect(0, 0, w, h);
  ctx.font = `${Math.floor(ch * 0.8)}px monospace`; ctx.textBaseline = 'top';
  s.cells.forEach((cell, i) => {
    const a = COLORS[cell.prev ?? cell.c], b = COLORS[cell.c], m = cell.mix;
    ctx.fillStyle = `rgb(${a.map((v, k) => Math.round(v + (b[k] - v) * m)).join(',')})`;
    ctx.fillText(cell.g, (i % s.cols) * cw, Math.floor(i / s.cols) * ch);
  });
  const vg = ctx.createRadialGradient(w / 2, h / 2, Math.min(w, h) * 0.2, w / 2, h / 2, Math.max(w, h) * 0.7);
  vg.addColorStop(0, 'rgba(0,0,0,0)'); vg.addColorStop(1, 'rgba(0,0,0,0.85)');   // vignette keeps text on top readable
  ctx.fillStyle = vg; ctx.fillRect(0, 0, w, h);
}
