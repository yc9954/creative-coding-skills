#!/usr/bin/env node
// Unit tests for the pure motion math (examples/lib/motion-math.js) with fixed seeds; prints the numbers.
import assert from 'node:assert/strict';
import { spring } from 'motion';
import * as M from './.build/lib/motion-math.mjs';
import { smoothStep } from './.build/vanilla/smooth-scroll.mjs';

const log = (...a) => console.log('  ', ...a);
let checks = 0; const ok = (c, msg) => { assert.ok(c, msg); checks++; };

// rng determinism
const a = M.rng(42), b = M.rng(42);
const seqA = Array.from({ length: 5 }, a), seqB = Array.from({ length: 5 }, b);
ok(JSON.stringify(seqA) === JSON.stringify(seqB), 'rng not deterministic');
log('rng(42) first 3:', seqA.slice(0, 3).map((v) => v.toFixed(6)).join(' '));

// easing endpoints and monotonicity
for (const [name, f] of Object.entries(M.ease)) {
  ok(Math.abs(f(0)) < 1e-9 && Math.abs(f(1) - 1) < 1e-9, `${name} endpoints`);
}
const samples = Array.from({ length: 101 }, (_, i) => M.ease.outExpo(i / 100));
ok(samples.every((v, i) => i === 0 || v >= samples[i - 1]), 'outExpo monotone');
log('outExpo at t=.1/.25/.5:', [0.1, 0.25, 0.5].map((t) => M.ease.outExpo(t).toFixed(4)).join(' '), '| outBack max overshoot:',
  Math.max(...Array.from({ length: 1001 }, (_, i) => M.ease.outBack(i / 1000))).toFixed(4));

// count-up
const cu = [0, 0.1, 0.25, 0.5, 1].map((t) => M.countUpAt(t, 0, 12840));
log('countUp 0->12840 at t=0,.1,.25,.5,1:', cu.join(' '));
ok(cu[0] === 0 && cu[4] === 12840 && cu.every((v, i) => i === 0 || v >= cu[i - 1]), 'count-up monotone to target');
ok(M.countUpAt(0.5, 0, 9.99, 2) === Math.round(9.99 * M.ease.outExpo(0.5) * 100) / 100, 'decimals rounding');

// stagger
log('stagger(5, .1, center):', M.staggerDelays(5, 0.1, 'center').map((v) => v.toFixed(2)).join(' '));
ok(JSON.stringify(M.staggerDelays(5, 0.1, 'center').map((v) => +v.toFixed(2))) === JSON.stringify([0.2, 0.1, 0, 0.1, 0.2]), 'center stagger');

// scramble
const T = 'DECRYPTING THE INTERFACE';
const f0 = M.scrambleAt(T, 0, { seed: 7 }), f10 = M.scrambleAt(T, 10, { seed: 7 }), fEnd = M.scrambleAt(T, M.scrambleFrames(T), { seed: 7 });
log(`scramble seed 7: f0="${f0}" f10="${f10}" end="${fEnd}"`);
ok(fEnd === T, 'scramble ends on target');
ok(f10.startsWith(T.slice(0, 5)) && f10.length === T.length, 'scramble reveal front at frame 10 = 5 chars');
ok(f0 === M.scrambleAt(T, 0, { seed: 7 }) && f0 !== M.scrambleAt(T, 0, { seed: 8 }), 'scramble seeded');
ok([...f0].every((c, i) => (T[i] === ' ') === (c === ' ')), 'spaces preserved');

// typewriter
const P = ['landing pages', 'micro interactions'];
const tw = [0, 3, 12 * 3, 13 * 3 + 29, 13 * 3 + 30 + 5].map((f) => M.typewriterAt(P, f));
log('typewriter frames 0,3,36,68,74:', JSON.stringify(tw));
ok(tw[0] === 'l' && tw[1] === 'la' && tw[2] === 'landing pages' && tw[3] === 'landing pages' && tw[4] === 'landing', 'typewriter type/hold/delete');

// magnet, tilt, dock, proximity
const m = M.magnetOffset(160, 100, 100, 100, 120, 0.35);
log('magnet offset 60px right of centre:', JSON.stringify(m));
ok(Math.abs(m.x - 60 * 0.35 * 0.5) < 1e-9 && m.y === 0 && M.magnetOffset(300, 100, 100, 100).x === 0, 'magnet falloff');
const tl = M.tiltFromPointer(300, 0, { left: 0, top: 0, width: 300, height: 400 }, 12);
log('tilt at top-right corner:', JSON.stringify(tl));
ok(tl.rotateX === 12 && tl.rotateY === 12 && tl.glareX === 100 && tl.glareY === 0, 'tilt corners');
const dock = [0, 35, 70, 140].map((d) => M.dockScale(d, 1.8, 140).toFixed(3));
log('dock scale at 0/35/70/140px:', dock.join(' '));
ok(dock[0] === '1.800' && dock[2] === '1.400' && dock[3] === '1.000', 'dock scale curve');
log('variable weight at 0/80/200px:', [0, 80, 200].map((d) => M.proximityWeight(d)).join(' '));
ok(M.proximityWeight(0) === 900 && M.proximityWeight(80) === 600 && M.proximityWeight(500) === 300, 'proximity weight');

// spring stepper vs Motion's own spring generator (stiffness 300, damping 20, mass 1)
const gen = spring({ keyframes: [0, 1], stiffness: 300, damping: 20, mass: 1 });
let s = { x: 0, v: 0 }; let maxErr = 0, peak = 0; const dt = 1 / 2000;
for (let i = 1; i <= 2000; i++) {
  s = M.springStep(s, 1, dt, 300, 20, 1); peak = Math.max(peak, s.x);
  if (i % 100 === 0) maxErr = Math.max(maxErr, Math.abs(s.x - gen.next(i * dt * 1000).value));
}
log(`springStep vs motion.spring over 1s (dt=0.5ms): max |diff| = ${maxErr.toExponential(2)}, overshoot peak = ${peak.toFixed(4)}`);
ok(maxErr < 5e-3, 'spring matches motion');
ok(Math.abs(s.x - 1) < 1e-3, 'spring settles');

// damp: frame-rate independence (60 fps vs 144 fps reach the same value after 0.5 s)
let c60 = 0, c144 = 0;
for (let i = 0; i < 30; i++) c60 = M.damp(c60, 100, 10, 1 / 60);
for (let i = 0; i < 72; i++) c144 = M.damp(c144, 100, 10, 1 / 144);
log(`damp after 0.5s: 60fps=${c60.toFixed(4)} 144fps=${c144.toFixed(4)} analytic=${(100 * (1 - Math.exp(-5))).toFixed(4)}`);
ok(Math.abs(c60 - c144) < 1e-9, 'damp frame-rate independent');

// smooth scroll: frames to settle 1000px at 60 fps
let cur = 0, frames = 0; while (cur !== 1000 && frames < 1000) { cur = smoothStep(cur, 1000, 1 / 60, 10); frames++; }
log(`smoothStep 0->1000px settles in ${frames} frames (${(frames / 60).toFixed(2)} s) at lambda=10`);
ok(frames > 30 && frames < 90, 'smooth scroll settle time');

// masonry
const lay = M.masonryLayout([200, 120, 300, 150, 180, 90, 240], 3, 720, 16);
const colW = (720 - 32) / 3;
log(`masonry 7 tiles/3 cols: height=${lay.height}, ys=${lay.boxes.map((b) => b.y).join(',')}`);
ok(lay.boxes.every((b) => Math.abs(b.w - colW) < 1e-9), 'column widths');
for (let i = 0; i < lay.boxes.length; i++) for (let j = i + 1; j < lay.boxes.length; j++) {
  const p = lay.boxes[i], q = lay.boxes[j];
  ok(p.x + p.w <= q.x || q.x + q.w <= p.x || p.y + p.h <= q.y || q.y + q.h <= p.y, `masonry overlap ${i},${j}`);
}

// dissolve order is a permutation
const ord = M.dissolveOrder(16, 10, 5);
ok(new Set(ord).size === 160 && Math.min(...ord) === 0 && Math.max(...ord) === 159, 'dissolve permutation');
log('dissolve order seed 5 first 6:', ord.slice(0, 6).join(' '));
console.log(`math: ${checks} checks passed`);
