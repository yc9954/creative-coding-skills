// tixy.land-style 16x16 dot grid in Node: one function f(t, i, x, y) -> value; |value| (clamped to 1)
// is the dot radius, negative values draw red, positive white. Renders a sheet of classic one-liners
// at three times t (deterministic), and checks the sign counts of f = x - y against the analytic
// 120 negative / 16 zero / 120 positive.
// Here x, y run 0..15 and i = y * 16 + x (0..255); write-ups differ on 0- vs 1-based indices, so
// check against tixy.land itself before porting a formula that depends on the exact offset.
// Usage: node tixy.cjs --out tixy.png
const path = require('node:path');
const fs = require('node:fs');
const req = require('node:module').createRequire(path.join(__dirname, '../scripts/package.json'));
const { createCanvas } = req('@napi-rs/canvas');

const { sin, cos, hypot, atan2, floor } = Math;
const SKETCHES = [
  ['sin(t - hypot(x - 7.5, y - 7.5))', (t, i, x, y) => sin(t - hypot(x - 7.5, y - 7.5))],
  ['sin(y / 8 + t)', (t, i, x, y) => sin(y / 8 + t)],
  ['(x - y) / 15', (t, i, x, y) => (x - y) / 15],
  ['sin(i ** 2 + t)  (pseudo-random)', (t, i) => sin(i ** 2 + t)],
  ['cos(t + i + x * y)', (t, i, x, y) => cos(t + i + x * y)],
  ['sin(atan2(y-7.5, x-7.5) * 3 + t)', (t, i, x, y) => sin(atan2(y - 7.5, x - 7.5) * 3 + t)],
  ['(x ^ y) % 3 - 1 + sin(t) / 4', (t, i, x, y) => ((x ^ y) % 3) - 1 + sin(t) / 4],
  ['y - t * 4 % 16 > 0 ? 1 : -0.4', (t, i, x, y) => (y - ((t * 4) % 16) > 0 ? 1 : -0.4)],
];
const TIMES = [0, 1.3, 2.6];

function grid(f, t) {
  const v = [];
  for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) {
    let a = Number(f(t, y * 16 + x, x, y));
    if (!Number.isFinite(a)) a = 0;
    v.push(Math.max(-1, Math.min(1, a)));
  }
  return v;
}

const CELL = 14, PANEL = 16 * CELL, GAP = 22, LABEL = 26;
const cols = 4 * TIMES.length;
const canvas = createCanvas(GAP + cols * (PANEL + GAP), 2 * (PANEL + GAP + LABEL) + GAP);
const ctx = canvas.getContext('2d');
ctx.fillStyle = '#000'; ctx.fillRect(0, 0, canvas.width, canvas.height);
SKETCHES.forEach(([label, f], s) => {
  const row = floor(s / 4), col0 = (s % 4) * TIMES.length;
  TIMES.forEach((t, k) => {
    const ox = GAP + (col0 + k) * (PANEL + GAP), oy = GAP + row * (PANEL + GAP + LABEL);
    grid(f, t).forEach((a, i) => {
      const x = i % 16, y = floor(i / 16);
      if (a === 0) return;
      ctx.fillStyle = a < 0 ? '#f24' : '#fff';
      ctx.beginPath();
      ctx.arc(ox + x * CELL + CELL / 2, oy + y * CELL + CELL / 2, (Math.abs(a) * CELL) / 2 * 0.95, 0, 2 * Math.PI);
      ctx.fill();
    });
    ctx.fillStyle = '#888'; ctx.font = '12px monospace';
    ctx.fillText(k === 0 ? label : `t=${t}`, ox, oy + PANEL + 16);
  });
});

const g = grid((t, i, x, y) => x - y, 0);
const neg = g.filter((a) => a < 0).length, zero = g.filter((a) => a === 0).length, pos = g.filter((a) => a > 0).length;
const outIdx = process.argv.indexOf('--out');
const out = outIdx > 0 ? process.argv[outIdx + 1] : 'tixy.png';
fs.writeFileSync(out, canvas.toBuffer('image/png'));
console.log(`tixy: ${SKETCHES.length} formulas x ${TIMES.length} times, ${canvas.width}x${canvas.height} -> ${out}`);
console.log(`  f = x - y: ${neg} red / ${zero} empty / ${pos} white (expected 120 / 16 / 120)`);
process.exit(neg === 120 && zero === 16 && pos === 120 ? 0 : 1);
