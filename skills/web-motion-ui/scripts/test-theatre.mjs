#!/usr/bin/env node
// Theatre.js keyframes, headless: load a hand-written saved state into @theatre/core (no studio),
// step sequence.position and compare every prop with an independent cubic-bezier evaluation, play
// the sequence on a manual rafDriver, run two negative controls, and render a frame strip.
// Usage: node test-theatre.mjs <outdir>
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { createCanvas } from '@napi-rs/canvas';
import { TRACKS, LENGTH, buildState, createScene, expectedAt, drawScene } from './.build/vanilla/theatre-sequence.mjs';

const core = createRequire(import.meta.url)('@theatre/core');   // CommonJS package
const out = path.resolve(process.argv[2] || 'out');
fs.mkdirSync(path.join(out, 'seq'), { recursive: true });

// 1. the state is plain JSON: it survives a stringify/parse round trip (what a .json file stores)
const state = JSON.parse(JSON.stringify(buildState()));
assert.equal(state.definitionVersion, '0.4.0');
const scene = createScene(core, state, 'Theatre keyframe check');
const { sheet, obj } = scene;
assert.equal(sheet.sequence.pointer && core.val(sheet.sequence.pointer.length), LENGTH, 'sequence length from state');

// 2. scrub: 121 positions (30 per second) and three props against the reference curves
let maxErr = 0, worst = '';
for (let f = 0; f <= LENGTH * 30; f++) {
  const t = f / 30;
  sheet.sequence.position = t;
  for (const prop of Object.keys(TRACKS)) {
    const e = Math.abs(obj.value[prop] - expectedAt(TRACKS[prop], t));
    if (e > maxErr) { maxErr = e; worst = `${prop}@${t.toFixed(3)}`; }
  }
}
console.log(`  scrub: 121 positions x 3 props, max |theatre - reference| = ${maxErr.toExponential(2)} (${worst || 'none'})`);
assert.ok(maxErr < 1e-3, 'keyframe values match the reference bezier/linear/hold curves');
sheet.sequence.position = 1.5; assert.equal(obj.value.size, 26, 'hold key takes effect exactly at its position');
sheet.sequence.position = 1.4999; assert.equal(obj.value.size, 14, 'hold keeps the left value until the next key');

// 3. onValuesChange fires when the position moves
let calls = 0; const unsub = obj.onValuesChange(() => { calls++; });
sheet.sequence.position = 0.25; sheet.sequence.position = 0.75; unsub();
console.log(`  onValuesChange: ${calls} calls for 2 position changes (first call is immediate)`);
assert.ok(calls >= 2);

// 4. play() on a manual rafDriver: positions follow the ticks, the promise resolves at the end
{
  await scene.project.ready;                                       // play() refuses before this resolves
  const driver = core.createRafDriver({ name: 'manual ticks' });
  sheet.sequence.position = 0;
  // play() stamps its start with performance.now() (dataverse Ticker.time when not mid-tick),
  // so manual tick times must be on that same clock, not a counter starting at 0.
  const done = sheet.sequence.play({ rafDriver: driver, iterationCount: 1, rate: 2 });
  const t0 = performance.now();
  const seen = [];
  for (let ms = 0; ms <= 2200; ms += 100) { driver.tick(t0 + ms); seen.push(sheet.sequence.position); }
  const finished = await Promise.race([done, new Promise((r) => setTimeout(() => r('timeout'), 500))]);
  const at1s = seen[10];
  console.log(`  play: rate 2 -> position ${at1s.toFixed(3)} after 1.0 s of ticks, end ${seen.at(-1)}, promise ${finished}`);
  assert.ok(Math.abs(at1s - 2) < 0.15, 'rate 2 doubles the clock');
  assert.equal(seen.at(-1), LENGTH); assert.equal(finished, true);
}

// 5a. negative control: prop path not JSON-encoded -> Theatre finds no track, value stays at default
{
  const bad = buildState();
  const tr = bad.sheetsById.Main.sequence.tracksByObject.Dot;
  tr.trackIdByPropPath = { x: tr.trackIdByPropPath['["x"]'] };
  const s = createScene(core, bad, 'Theatre negative control one');
  const xs = new Set(); for (const t of [0, 1, 2, 3]) { s.sheet.sequence.position = t; xs.add(s.obj.value.x); }
  console.log(`  control (path 'x' instead of '["x"]'): x takes ${[...xs].join(', ')} over 4 positions`);
  assert.deepEqual([...xs], [240]);
}
// 5b. negative control: handles written in CSS order [x1,y1,x2,y2] instead of [in, out] -> wrong curve
{
  const bad = buildState();
  for (const kf of bad.sheetsById.Main.sequence.tracksByObject.Dot.trackData['track-y'].keyframes) {
    const [a, b, c, d] = kf.handles; kf.handles = [c, d, a, b];
  }
  const s = createScene(core, bad, 'Theatre negative control two');
  let e = 0; for (let f = 0; f <= 120; f++) { s.sheet.sequence.position = f / 30; e = Math.max(e, Math.abs(s.obj.value.y - expectedAt(TRACKS.y, f / 30))); }
  console.log(`  control (handle order swapped): max y error ${e.toFixed(2)} px`);
  assert.ok(e > 5, 'swapped handles must be caught by the reference check');
}

// 6. render: 8 frames + a strip; two runs are byte-identical
function render() {
  const W = 480, H = 260, frames = [], trail = [];
  for (let f = 0; f <= LENGTH * 30; f++) {
    sheet.sequence.position = f / 30;
    trail.push({ x: obj.value.x, y: obj.value.y });
    if (f % 15 === 0 && f < LENGTH * 30) {
      const c = createCanvas(W, H); drawScene(c.getContext('2d'), obj.value, W, H, trail); frames.push(c);
    }
  }
  const strip = createCanvas(W * 2, H * 4), g = strip.getContext('2d');
  frames.forEach((c, i) => {
    g.drawImage(c, (i % 2) * W, Math.floor(i / 2) * H);
    g.fillStyle = '#e2e8f0'; g.font = '16px sans-serif'; g.fillText(`t = ${(i * 0.5).toFixed(1)} s`, (i % 2) * W + 12, Math.floor(i / 2) * H + 24);
  });
  return { frames: frames.map((c) => c.toBuffer('image/png')), strip: strip.toBuffer('image/png') };
}
const r1 = render(), r2 = render();
assert.equal(Buffer.compare(r1.strip, r2.strip), 0, 'render deterministic');
r1.frames.forEach((b, i) => fs.writeFileSync(path.join(out, 'seq', `theatre-sequence_${String(i + 1).padStart(4, '0')}.png`), b));
fs.writeFileSync(path.join(out, 'theatre-sequence.png'), r1.strip);
console.log(`  render: ${r1.frames.length} frames + strip, deterministic across 2 runs`);
