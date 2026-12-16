// Render hydra-synth 1.4.0 itself in Node: its regl pipeline on headless-gl (WebGL 1), no browser.
// Written here. hydra-synth is AGPL and is only installed as a dependency, none of its code is copied.
// Checks what the real renderer writes into pixels:
//   1. solid() reaches the canvas exactly
//   2. osc() matches its documented formula on every pixel, at a time advanced by tick(dt) (and by speed)
//   3. setFunction 'src' with _st: on the canvas _st.y grows downward (the final pass flips the output)
//   4. blend / add / mult / diff arithmetic, and a custom setFunction 'combine'
//   5. feedback through 8-bit outputs: src(o0).mult(0.9) stalls above black, predicted by rounding each frame
//   6. render() with no argument: which quadrant shows o0..o3
//   7. a feedback + modulate sketch renders twice to identical pixels (gallery PNG)
// Usage: xvfb-run -a node hydra_render.mjs <depsDir> <outDir>   (depsDir holds node_modules/hydra-synth and gl)
import path from 'path'; import fs from 'fs'; import { createRequire } from 'module'; import { pathToFileURL } from 'url';
const [DEPS, OUT] = process.argv.slice(2);
const require = createRequire(path.resolve(DEPS, 'package.json'));
const createGL = require('gl');

// hydra-synth reads window/document at import (mouse listener) and builds a canvas if none is given:
// give it a window stub for listeners and our own canvas object whose getContext returns headless-gl.
globalThis.window = { addEventListener() {}, removeEventListener() {} };
const { default: Hydra } = await import(pathToFileURL(path.resolve(DEPS, 'node_modules/hydra-synth/src/hydra-synth.js')).href);

function makeHydra(W, H, opts = {}) {
  let ctx = null;
  const canvas = { width: W, height: H, style: {}, addEventListener() {}, removeEventListener() {},
    getContext: (type, attrs) => (type === 'webgl' || type === 'experimental-webgl')
      ? (ctx ??= createGL(W, H, { ...attrs, preserveDrawingBuffer: true })) : null };
  const hydra = new Hydra({ canvas, makeGlobal: false, autoLoop: false, detectAudio: false, enableStreamCapture: false, ...opts });
  const read = () => {                                   // top-left origin RGBA, like an image
    const raw = hydra.regl.read(), out = new Uint8Array(W * H * 4);
    for (let y = 0; y < H; y++) out.set(raw.subarray((H - 1 - y) * W * 4, (H - y) * W * 4), y * W * 4);
    return { px: out, at: (x, y) => Array.from(out.subarray((y * W + x) * 4, (y * W + x) * 4 + 4)) };
  };
  return { hydra, h: hydra.synth, read, gl: () => ctx };
}

let fails = 0;
const ok = (c, m) => { console.log((c ? 'OK   ' : 'FAIL ') + m); if (!c) fails++; };
const q = (v) => Math.round(Math.min(1, Math.max(0, v)) * 255);
const W = 128, H = 96;

// 1. solid ---------------------------------------------------------------------------------------
{
  const { hydra, h, read, gl } = makeHydra(W, H);
  h.solid(0.2, 0.6, 1).out(); hydra.tick(16);
  const p = read().at(10, 10);
  ok(gl() && p.join() === '51,153,255,255', `solid(0.2, 0.6, 1) on headless-gl (WebGL ${gl().getParameter(gl().VERSION).match(/WebGL [\d.]+/)?.[0]}, precision ${hydra.precision}): pixel ${p}`);
}

// 2. osc formula, time from tick(dt) and speed --------------------------------------------------
function oscErr(read, t, f, sync, off) {
  const { at } = read(); let max = 0;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const sx = (x + 0.5) / W, c = at(x, y);
    const want = [sin(sx - off / f + t * sync), sin(sx + t * sync), sin(sx + off / f + t * sync)].map(q);
    for (let k = 0; k < 3; k++) max = Math.max(max, Math.abs(c[k] - want[k]));
  }
  return max;
  function sin(u) { return Math.sin(u * f) * 0.5 + 0.5; }
}
{
  const { hydra, h, read } = makeHydra(W, H);
  h.osc(20, 0.3, 0.8).out();
  for (let i = 0; i < 25; i++) hydra.tick(40);         // 25 x 40 ms = 1.0 s
  const t = h.time, e = oscErr(read, t, 20, 0.3, 0.8), eWrong = oscErr(read, 0, 20, 0.3, 0.8);
  const s2 = makeHydra(W, H); s2.h.speed = 2; s2.h.osc(20, 0.3, 0.8).out();
  for (let i = 0; i < 25; i++) s2.hydra.tick(40);
  const e2 = oscErr(s2.read, 2.0, 20, 0.3, 0.8);
  ok(Math.abs(t - 1.0) < 1e-9 && e <= 2 && eWrong > 20 && Math.abs(s2.h.time - 2.0) < 1e-9 && e2 <= 2,
    `osc(20, 0.3, 0.8): 25 ticks of 40 ms -> time ${t.toFixed(3)} s, every pixel within ${e}/255 of ` +
    `sin((x -+ offset/f + time*sync)*f)*0.5+0.5 (time 0 instead: off by ${eWrong}); speed 2 -> time ${s2.h.time.toFixed(3)}, within ${e2}`);
}

// 3. orientation via setFunction src ----------------------------------------------------------
{
  const { hydra, h, read } = makeHydra(W, H);
  h.setFunction({ name: 'stRamp', type: 'src', inputs: [], glsl: 'return vec4(_st.x, _st.y, 0.0, 1.0);' });
  h.stRamp().out(); hydra.tick(16);
  const { at } = read(), tl = at(0, 0), br = at(W - 1, H - 1);
  ok(tl[0] < 3 && tl[1] < 3 && br[0] > 250 && br[1] > 250,
    `setFunction src: _st is (0,0) at the top-left pixel of the canvas (${tl.slice(0, 2)}) and (1,1) at the bottom-right ` +
    `(${br.slice(0, 2)}): the final pass flips the output, so on screen _st.y grows downward`);
}

// 4. combine arithmetic -------------------------------------------------------------------------
{
  const A = [0.8, 0.4, 0.2], B = [0.2, 0.6, 0.4];
  const cases = [
    ['blend 0.25', (h) => h.solid(...A).blend(h.solid(...B), 0.25), (a, b) => a * 0.75 + b * 0.25],
    ['add 0.5', (h) => h.solid(...A).add(h.solid(...B), 0.5), (a, b) => (a + b) * 0.5 + a * 0.5],
    ['mult 1', (h) => h.solid(...A).mult(h.solid(...B), 1), (a, b) => a * b],
    ['diff', (h) => h.solid(...A).diff(h.solid(...B)), (a, b) => Math.abs(a - b)],
    ['setFunction screen', (h) => h.solid(...A).screen(h.solid(...B)), (a, b) => 1 - (1 - a) * (1 - b)],
  ];
  const rows = [];
  let worst = 0;
  for (const [name, build, fn] of cases) {
    const { hydra, h, read } = makeHydra(16, 16);
    h.setFunction({ name: 'screen', type: 'combine', inputs: [], glsl: 'return vec4(1.0 - (1.0 - _c0.rgb) * (1.0 - _c1.rgb), 1.0);' });
    build(h).out(); hydra.tick(16);
    const got = read().at(8, 8).slice(0, 3), want = A.map((a, i) => q(fn(a, B[i])));
    const d = Math.max(...got.map((v, i) => Math.abs(v - want[i]))); worst = Math.max(worst, d);
    rows.push(`${name} ${got}`);
  }
  ok(worst <= 1, `combine on (0.8,0.4,0.2) and (0.2,0.6,0.4), each within ${worst}/255 of its formula: ${rows.join('; ')}`);
}

// 5. feedback through 8-bit outputs -------------------------------------------------------------
{
  const { hydra, h, read } = makeHydra(16, 16);
  h.solid(1, 1, 1).out(h.o0); hydra.tick(16);
  h.src(h.o0).mult(h.solid(0.9, 0.9, 0.9, 1)).out(h.o0);
  const seen = [];
  for (let i = 0; i < 80; i++) { hydra.tick(16); seen.push(read().at(8, 8)[0]); }
  let v = 255; const model = []; for (let i = 0; i < 80; i++) { v = Math.round(v * 0.9); model.push(v); }
  const ideal = 255 * 0.9 ** 80, match = seen.every((s, i) => Math.abs(s - model[i]) <= 1);
  ok(seen.at(-1) > 0 && match,
    `src(o0).mult(0.9) feedback from white: after 80 frames the pixel is ${seen.at(-1)}/255, not ${ideal.toFixed(3)}; ` +
    `rounding to 8 bits each frame predicts every frame within 1 (stalls at ${model.at(-1)}), frames 1-6 ${seen.slice(0, 6)}`);
}

// 6. render() quadrants -------------------------------------------------------------------------
{
  const { hydra, h, read } = makeHydra(W, H);
  const cols = [[1, 0, 0], [0, 1, 0], [0, 0, 1], [1, 1, 0]];
  cols.forEach((c, i) => h.solid(...c).out(h['o' + i]));
  h.render(); hydra.tick(16);
  const { at } = read(), name = (p) => ['o0', 'o1', 'o2', 'o3'][cols.findIndex((c) => c.every((v, k) => q(v) === p[k]))] ?? '?';
  const layout = { 'top-left': name(at(W / 4, H / 4)), 'top-right': name(at(3 * W / 4, H / 4)), 'bottom-left': name(at(W / 4, 3 * H / 4)), 'bottom-right': name(at(3 * W / 4, 3 * H / 4)) };
  ok(new Set(Object.values(layout)).size === 4 && !Object.values(layout).includes('?'),
    `render() shows all four outputs: ${Object.entries(layout).map(([k, v]) => `${k} ${v}`).join(', ')}`);
}

// 7. gallery sketch: feedback + modulate, rendered twice -----------------------------------------
function sketch() {
  const GW = 640, GH = 360, { hydra, h, read } = makeHydra(GW, GH, { precision: 'highp' });
  h.osc(40, 0.03, 1.4).kaleid(6).color(0.9, 0.5, 1.0).mult(h.shape(6, 0.55, 0.25))
    .modulate(h.noise(3, 0.1), 0.06)
    .blend(h.src(h.o0).scale(1.03).rotate(0.02), 0.7)
    .out(h.o0);
  for (let i = 0; i < 90; i++) hydra.tick(1000 / 30);
  return { ...read(), GW, GH };
}
const g1 = sketch(), g2 = sketch();
let lit = 0, vals = new Set();
for (let i = 0; i < g1.GW * g1.GH; i++) { const s = g1.px[i * 4] + g1.px[i * 4 + 1] + g1.px[i * 4 + 2]; if (s > 30) lit++; vals.add(s >> 3); }
ok(Buffer.compare(Buffer.from(g1.px), Buffer.from(g2.px)) === 0 && lit > g1.GW * g1.GH * 0.3 && vals.size > 40,
  `sketch (osc.kaleid.mult(shape).modulate(noise) blended with src(o0) feedback, 90 frames at 30 fps): ${(100 * lit / (g1.GW * g1.GH)).toFixed(1)} % lit, ` +
  `${vals.size} brightness levels; second run identical`);
const { createCanvas } = require('canvas');
const cv = createCanvas(g1.GW, g1.GH), cx = cv.getContext('2d'), img = cx.createImageData(g1.GW, g1.GH);
img.data.set(g1.px); for (let i = 3; i < img.data.length; i += 4) img.data[i] = 255; cx.putImageData(img, 0, 0);
fs.writeFileSync(path.join(OUT, 'hydra_render.png'), cv.toBuffer('image/png'));
console.log('wrote', path.join(OUT, 'hydra_render.png'));
console.log(fails ? `${fails} HYDRA RENDER CHECKS FAILED` : 'ALL HYDRA RENDER CHECKS PASSED');
process.exit(fails ? 1 : 0);
