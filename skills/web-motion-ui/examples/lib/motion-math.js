// Plain ES module (no build step, works in the demo page and in TSX via import).
// Pure, deterministic helpers shared by the examples. No DOM, no time source: every function takes
// the frame / progress / pointer it needs, so it can be unit-tested and rendered headless.

/** Seeded PRNG (mulberry32). Same seed -> same sequence. Never use Math.random in effects you test. */
export function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export const clamp = (v, lo = 0, hi = 1) => Math.min(hi, Math.max(lo, v));
export const lerp = (a, b, t) => a + (b - a) * t;

/** Easing curves on t in [0,1]. outExpo/outCubic for entrances, inOutCubic for moves between states. */
export const ease = {
  linear: (t) => t,
  outCubic: (t) => 1 - Math.pow(1 - t, 3),
  inOutCubic: (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2),
  outExpo: (t) => (t >= 1 ? 1 : 1 - Math.pow(2, -10 * t)),
  outBack: (t, s = 1.70158) => 1 + (s + 1) * Math.pow(t - 1, 3) + s * Math.pow(t - 1, 2),
};

/** Count-up value at progress t (0..1). Rounds to `decimals` so the text does not jitter. */
export function countUpAt(t, from, to, decimals = 0, curve = ease.outExpo) {
  const v = lerp(from, to, curve(clamp(t)));
  const k = Math.pow(10, decimals);
  return Math.round(v * k) / k;
}

/** Stagger delays for n items (seconds). from: 'start' | 'center' | 'end' | index. */
export function staggerDelays(n, each, from = 'start') {
  const origin = from === 'start' ? 0 : from === 'end' ? n - 1 : from === 'center' ? (n - 1) / 2 : from;
  return Array.from({ length: n }, (_, i) => Math.abs(i - origin) * each);
}

const GLYPHS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789#%&*+=?';

/** Scramble/decrypt text at a given frame: chars left of the reveal front are final, the rest are
 *  seeded random glyphs that change every `churn` frames. Spaces stay spaces (keeps line breaks stable). */
export function scrambleAt(target, frame, opts = {}) {
  const { seed = 1, framesPerChar = 2, churn = 3, glyphs = GLYPHS } = opts;
  const revealed = Math.floor(frame / framesPerChar);
  const tick = Math.floor(frame / churn);
  let out = '';
  for (let i = 0; i < target.length; i++) {
    const c = target[i];
    if (i < revealed || c === ' ') { out += c; continue; }
    const r = rng(seed * 7919 + i * 131 + tick * 17)();
    out += glyphs[Math.floor(r * glyphs.length)];
  }
  return out;
}
export const scrambleFrames = (target, framesPerChar = 2) => target.length * framesPerChar;

/** Typewriter over a list of phrases: type, hold, delete, next. Returns the visible text at `frame`. */
export function typewriterAt(phrases, frame, typeF = 3, holdF = 30, delF = 1) {
  const spans = phrases.map((p) => p.length * typeF + holdF + p.length * delF);
  const total = spans.reduce((a, b) => a + b, 0);
  let f = ((frame % total) + total) % total;
  let i = 0;
  while (f >= spans[i]) { f -= spans[i]; i++; }
  const p = phrases[i];
  if (f < p.length * typeF) return p.slice(0, Math.floor(f / typeF) + 1);
  f -= p.length * typeF;
  if (f < holdF) return p;
  f -= holdF;
  return p.slice(0, Math.max(0, p.length - Math.floor(f / delF) - 1));
}

/** Magnet: offset toward the pointer, falling off to 0 at `radius` px from the element centre. */
export function magnetOffset(px, py, cx, cy, radius = 120, strength = 0.35) {
  const dx = px - cx, dy = py - cy;
  const d = Math.hypot(dx, dy);
  if (d >= radius) return { x: 0, y: 0 };
  const fall = 1 - d / radius;
  return { x: dx * strength * fall, y: dy * strength * fall };
}

/** Tilt card: pointer position inside a rect -> rotateX/rotateY in degrees and a glare position in %. */
export function tiltFromPointer(px, py, rect, maxDeg = 12) {
  const u = clamp((px - rect.left) / rect.width), v = clamp((py - rect.top) / rect.height);
  return { rotateX: (0.5 - v) * 2 * maxDeg, rotateY: (u - 0.5) * 2 * maxDeg, glareX: u * 100, glareY: v * 100 };
}

/** Dock magnification: scale from horizontal distance to the pointer (cosine bump, 1 outside range). */
export function dockScale(distance, max = 1.8, range = 140) {
  const d = Math.abs(distance);
  if (d >= range) return 1;
  return 1 + (max - 1) * 0.5 * (1 + Math.cos((Math.PI * d) / range));
}

/** Variable-font proximity: weight 300..900 by distance to the pointer (linear falloff). */
export function proximityWeight(distance, radius = 160, min = 300, max = 900) {
  return Math.round(lerp(max, min, clamp(distance / radius)));
}

/** One semi-implicit Euler step of a damped spring (stiffness k, damping c, mass m). dt in seconds. */
export function springStep(s, target, dt, k = 300, c = 20, m = 1) {
  const a = (-k * (s.x - target) - c * s.v) / m;
  const v = s.v + a * dt;
  return { x: s.x + v * dt, v };
}

/** Frame-rate independent exponential smoothing (smooth scroll, cursor followers). lambda ~ 1/time-constant. */
export const damp = (current, target, lambda, dt) =>
  lerp(current, target, 1 - Math.exp(-lambda * dt));

/** Masonry: put each item in the currently shortest column. Returns absolute boxes + container height. */
export function masonryLayout(heights, columns, width, gap = 16) {
  const colW = (width - gap * (columns - 1)) / columns;
  const colH = new Array(columns).fill(0);
  const boxes = heights.map((h) => {
    const c = colH.indexOf(Math.min(...colH));
    const box = { x: c * (colW + gap), y: colH[c], w: colW, h };
    colH[c] += h + gap;
    return box;
  });
  return { boxes, height: Math.max(0, Math.max(...colH) - gap) };
}

/** Seeded order in which grid cells flip during a pixel/dissolve transition. */
export function dissolveOrder(cols, rows, seed = 1) {
  const r = rng(seed);
  const idx = Array.from({ length: cols * rows }, (_, i) => i);
  for (let i = idx.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [idx[i], idx[j]] = [idx[j], idx[i]]; }
  return idx;
}
