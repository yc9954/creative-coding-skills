// Turtletoy-style turtle graphics in plain Node -> SVG (plotter-friendly polylines).
// The Turtle class mirrors the Turtletoy API (forward/back/right/left/penup/pendown/goto/jump/
// setheading, canvas -100..100, y down) and the walk(i) loop, so a sketch can be pasted into
// turtletoy.net unchanged (Canvas.setpenopacity is a no-op here). Draws a Hilbert curve of order 6
// built by L-system rewriting and checks the segment count 4^n - 1 and the total length.
// Usage: node turtle_hilbert.cjs --out hilbert.svg
const fs = require('node:fs');

class Turtle {
  constructor(x = 0, y = 0) { this.x = x; this.y = y; this.h = 0; this.down = true; this.paths = [[[x, y]]]; }
  pendown() { if (!this.down) { this.down = true; this.paths.push([[this.x, this.y]]); } }
  penup() { this.down = false; }
  isdown() { return this.down; }
  setheading(a) { this.h = a; }
  right(a) { this.h += a; }
  left(a) { this.h -= a; }
  forward(d) {
    const r = (this.h * Math.PI) / 180;
    this.goto(this.x + d * Math.cos(r), this.y + d * Math.sin(r));
  }
  back(d) { this.forward(-d); }
  goto(x, y) {
    this.x = x; this.y = y;
    if (this.down) this.paths[this.paths.length - 1].push([x, y]);
  }
  jump(x, y) { this.penup(); this.goto(x, y); this.pendown(); }
}
const Canvas = { setpenopacity() {} };

// ---- the "Turtletoy" sketch -------------------------------------------------------------------
const ORDER = 6;
Canvas.setpenopacity(1);
const turtle = new Turtle();
let prog = 'A';
for (let k = 0; k < ORDER; k++)       // Hilbert L-system: A -> +BF-AFA-FB+, B -> -AF+BFB+FA-
  prog = prog.replace(/[AB]/g, (c) => (c === 'A' ? '+BF-AFA-FB+' : '-AF+BFB+FA-'));
prog = prog.replace(/[AB]/g, '');
const STEP = 190 / (2 ** ORDER - 1);
turtle.jump(-95, 95);
turtle.setheading(0);
function walk(i) {                    // Turtletoy calls walk(i) until it returns false
  const c = prog[i];
  if (c === 'F') turtle.forward(STEP);
  else if (c === '+') turtle.left(90);
  else if (c === '-') turtle.right(90);
  return i < prog.length - 1;
}
// -----------------------------------------------------------------------------------------------

let i = 0;
while (walk(i++));
const pts = turtle.paths.flat();
let segs = 0, len = 0;
for (const p of turtle.paths)
  for (let k = 1; k < p.length; k++) { segs++; len += Math.hypot(p[k][0] - p[k - 1][0], p[k][1] - p[k - 1][1]); }
const expectSegs = 4 ** ORDER - 1;
const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);

// SVG: split the single polyline into colour bands (still continuous, ends shared)
const S = 4, OFF = 110, band = 256, parts = [];
function hsl(h, sat, l) {               // cairosvg (used for the PNG preview) ignores hsl(): emit hex
  const f = (n) => { const k = (n + h / 30) % 12, a = sat * Math.min(l, 1 - l);
    return Math.round(255 * (l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1)))).toString(16).padStart(2, '0'); };
  return `#${f(0)}${f(8)}${f(4)}`;
}
const flat = turtle.paths.reduce((a, b) => (b.length > a.length ? b : a));   // the one pen-down run
for (let k = 0; k < flat.length - 1; k += band) {
  const chunk = flat.slice(k, Math.min(k + band + 1, flat.length));
  const t = k / flat.length;
  const hue = Math.round(200 + 160 * t) % 360;
  parts.push(`<polyline fill="none" stroke="${hsl(hue, 0.7, 0.45)}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round" points="${chunk.map((p) => `${((p[0] + OFF) * S).toFixed(2)},${((p[1] + OFF) * S).toFixed(2)}`).join(' ')}"/>`);
}
const size = 2 * OFF * S;
const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 ${size} ${size}"><rect width="${size}" height="${size}" fill="#f6f3ec"/>${parts.join('')}</svg>`;
const outIdx = process.argv.indexOf('--out');
const out = outIdx > 0 ? process.argv[outIdx + 1] : 'hilbert.svg';
fs.writeFileSync(out, svg);
const ok = segs === expectSegs && Math.abs(len - expectSegs * STEP) < 1e-9 * len &&
  Math.min(...xs) > -95.000001 && Math.max(...ys) < 95.000001;
console.log(`hilbert order ${ORDER}: ${segs} segments (expected 4^n-1 = ${expectSegs}), length ${len.toFixed(3)} ` +
  `(expected ${(expectSegs * STEP).toFixed(3)}), bbox x[${Math.min(...xs).toFixed(2)},${Math.max(...xs).toFixed(2)}] ` +
  `y[${Math.min(...ys).toFixed(2)},${Math.max(...ys).toFixed(2)}] -> ${out}`);
process.exit(ok ? 0 : 1);
