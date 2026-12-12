#!/usr/bin/env node
// Render the Canvas-2D examples headless with @napi-rs/canvas: cursor trail + sparks (frame sequence),
// matter-js ballpit, pixel dissolve (asserts exact flipped-cell counts) and letter glitch.
// Usage: node render-canvas.mjs <outdir>
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { createCanvas } from '@napi-rs/canvas';
import Matter from 'matter-js';
import { createTrail, stepTrail, burst, drawTrail } from './.build/vanilla/cursor-trail.mjs';
import { createBallpit, stepBallpit, drawBallpit } from './.build/vanilla/ballpit.mjs';
import { makeDissolve, drawDissolve } from './.build/vanilla/pixel-dissolve.mjs';
import { createGlitch, stepGlitch, drawGlitch } from './.build/vanilla/letter-glitch.mjs';

const out = path.resolve(process.argv[2] || 'out');
fs.mkdirSync(path.join(out, 'seq'), { recursive: true });
const save = (c, name) => fs.writeFileSync(path.join(out, name), c.toBuffer('image/png'));

// 1. cursor trail: pointer follows a Lissajous path at 60 fps; a click burst at frame 40
function trailRun(frames, keep = []) {
  const W = 480, H = 300, c = createCanvas(W, H), ctx = c.getContext('2d');
  const s = createTrail({ seed: 3, length: 28 });
  const shots = {};
  for (let f = 0; f <= frames; f++) {
    const t = f / 60;
    const p = { x: W / 2 + 180 * Math.sin(t * 2.1), y: H / 2 + 100 * Math.sin(t * 3.3 + 0.6) };
    if (f === 40) burst(s, p.x, p.y, 16);
    stepTrail(s, p, 1 / 60);
    if (keep.includes(f)) {
      ctx.fillStyle = '#0b0b10'; ctx.fillRect(0, 0, W, H); drawTrail(ctx, s); shots[f] = Buffer.from(c.toBuffer('image/png'));
    }
  }
  return { shots, s };
}
const keep = [10, 30, 45, 60, 75, 90];
const run1 = trailRun(90, keep), run2 = trailRun(90, keep);
keep.forEach((f, i) => fs.writeFileSync(path.join(out, 'seq', `cursor-trail_${String(i + 1).padStart(4, '0')}.png`), run1.shots[f]));
fs.writeFileSync(path.join(out, 'cursor-trail.png'), run1.shots[45]);
assert.ok(keep.every((f) => Buffer.compare(run1.shots[f], run2.shots[f]) === 0), 'trail deterministic');
assert.ok(Buffer.compare(run1.shots[30], run1.shots[60]) !== 0, 'trail frames differ');
console.log(`  cursor-trail: ${keep.length} frames, deterministic across 2 runs, ${run1.s.points.length} trail points, sparks alive at f90: ${run1.s.sparks.length}`);

// 2. ballpit: 70 balls, 300 fixed steps; all balls end inside the box and nearly at rest
{
  const pit = createBallpit(Matter, { width: 800, height: 500, count: 70, seed: 3 });
  for (let i = 0; i < 300; i++) stepBallpit(pit, i > 200 && i < 230 ? { x: 400, y: 420 } : null);
  for (let i = 0; i < 200; i++) stepBallpit(pit);
  const inside = pit.balls.filter((b) => b.position.x > 0 && b.position.x < 800 && b.position.y < 500 && b.position.y > -50).length;
  const meanSpeed = pit.balls.reduce((a, b) => a + b.speed, 0) / pit.balls.length;
  const c = createCanvas(800, 500); drawBallpit(c.getContext('2d'), pit); save(c, 'ballpit.png');
  console.log(`  ballpit: ${inside}/70 balls inside the box after 500 steps, mean speed ${meanSpeed.toFixed(3)} px/step`);
  assert.equal(inside, 70); assert.ok(meanSpeed < 1);
}

// 3. pixel dissolve: exact number of flipped cells at t = 0, .25, .5, 1
{
  const W = 480, H = 300, c = createCanvas(W, H), ctx = c.getContext('2d');
  const d = makeDissolve(24, 15, 9);
  const A = (g) => { const gr = g.createLinearGradient(0, 0, W, H); gr.addColorStop(0, '#1e1b4b'); gr.addColorStop(1, '#0ea5e9'); g.fillStyle = gr; g.fillRect(0, 0, W, H); };
  const B = (g) => { const gr = g.createRadialGradient(W / 2, H / 2, 10, W / 2, H / 2, 300); gr.addColorStop(0, '#fde68a'); gr.addColorStop(1, '#be123c'); g.fillStyle = gr; g.fillRect(0, 0, W, H); };
  const counts = [0, 0.25, 0.5, 1].map((t) => drawDissolve(ctx, d, t, A, B, W, H));
  drawDissolve(ctx, d, 0.5, A, B, W, H); save(c, 'pixel-dissolve.png');
  console.log(`  pixel-dissolve: 360 cells, flipped at t=0/.25/.5/1 -> ${counts.join('/')}`);
  assert.deepEqual(counts, [0, 90, 180, 360]);
}

// 4. letter glitch: 40 ticks, roughly rate*cells glyphs change per tick
{
  const W = 480, H = 300, c = createCanvas(W, H), ctx = c.getContext('2d');
  const s = createGlitch(40, 20, 4);
  const before = s.cells.map((x) => x.g).join('');
  for (let i = 0; i < 40; i++) stepGlitch(s, 0.04);
  const after = s.cells.map((x) => x.g).join('');
  let changed = 0; for (let i = 0; i < before.length; i++) changed += before[i] !== after[i];
  drawGlitch(ctx, s, W, H); save(c, 'letter-glitch.png');
  const expect = 800 * (1 - Math.pow(0.96, 40));   // P(re-rolled at least once) * cells (minus same-glyph rerolls)
  console.log(`  letter-glitch: ${changed}/800 glyphs changed after 40 ticks (expected ~${expect.toFixed(0)} incl. same-glyph rerolls)`);
  assert.ok(Math.abs(changed - expect) < 80);
}
console.log('canvas: 4 canvas examples rendered');
