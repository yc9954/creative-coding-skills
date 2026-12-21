#!/usr/bin/env node
// Checks for examples/progressive-accumulation.html (running-mean accumulation of a path tracer) on
// three r162 + headless-gl (WebGL1, float render targets through OES_texture_float), plus a CPU model of
// half-float accumulation (this harness serves half-float textures as 32-bit float, so fp16 cannot be
// measured on the GPU here).
//   node scripts/check_accum.mjs            (re-runs itself under xvfb-run when there is no DISPLAY)
import { createRequire } from 'node:module';
import { spawnSync } from 'node:child_process';
import { pathToFileURL } from 'node:url';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

if (process.platform === 'linux' && !process.env.DISPLAY && !process.env.CC_NO_XVFB) {
  const r = spawnSync('xvfb-run', ['-a', '-s', '-screen 0 1280x1024x24', process.execPath, ...process.argv.slice(1)],
    { stdio: 'inherit', env: { ...process.env, CC_NO_XVFB: '1' } });
  process.exit(r.status ?? 1);
}
const here = path.dirname(new URL(import.meta.url).pathname);
const require = createRequire(path.join(here, 'package.json'));
const createGL = require('gl');
const threeURL = pathToFileURL(path.join(here, 'node_modules', 'three', 'build', 'three.module.js')).href;
const THREE = await import(threeURL);

const html = fs.readFileSync(path.join(here, '..', 'examples', 'progressive-accumulation.html'), 'utf8');
const code = [...html.matchAll(/<script\s+type=["']module["'][^>]*>([\s\S]*?)<\/script>/g)].map((m) => m[1]).join('\n')
  .replace(/from\s+(['"])three\1/g, `from '${threeURL}'`);
const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'accum-'));
fs.writeFileSync(path.join(tmpDir, 'm.mjs'), code);
globalThis.HEADLESS = true;
const { sketch } = await import(pathToFileURL(path.join(tmpDir, 'm.mjs')).href);
fs.rmSync(tmpDir, { recursive: true, force: true });

const W = 64, H = 48;
const gl = createGL(W, H, { preserveDrawingBuffer: true, antialias: false });
if (!gl) { console.error('no WebGL context'); process.exit(5); }
const canvas = { width: W, height: H, style: {}, addEventListener() {}, removeEventListener() {}, getContext: () => gl };
const renderer = new THREE.WebGLRenderer({ canvas, context: gl, antialias: false });
renderer.setSize(W, H, false);
const errs = [];
renderer.debug.onShaderError = (g, p, vs, fs2) => errs.push((g.getShaderInfoLog(fs2) || '') + (g.getProgramInfoLog(p) || ''));
const origErr = console.error; console.error = (...a) => { errs.push(a.join(' ')); origErr(...a); };

const make = (opts = {}) => sketch({ renderer, width: W, height: H }, opts);
const readF = (app) => { const b = new Float32Array(W * H * 4); renderer.readRenderTargetPixels(app.target, 0, 0, W, H, b); return rgb(b); };
const readB = (app) => { const b = new Uint8Array(W * H * 4); renderer.readRenderTargetPixels(app.target, 0, 0, W, H, b); return rgb(Float32Array.from(b, (v) => v / 255)); };
const rgb = (b) => { const o = new Float64Array(W * H * 3); for (let i = 0, j = 0; i < b.length; i += 4) { o[j++] = b[i]; o[j++] = b[i + 1]; o[j++] = b[i + 2]; } return o; };
const run = (app, k) => { for (let i = 0; i < k; i++) app.sample(); };
const rms = (a, b, f = (x) => x) => { let s = 0; for (let i = 0; i < a.length; i++) { const d = f(a[i]) - f(b[i]); s += d * d; } return Math.sqrt(s / a.length); };
const maxAbs = (a, b) => { let m = 0; for (let i = 0; i < a.length; i++) m = Math.max(m, Math.abs(a[i] - b[i])); return m; };
const mean = (a) => a.reduce((s, x) => s + x, 0) / a.length;
const clamp01 = (x) => Math.min(1, Math.max(0, x));
const fx = (x, d = 3) => x.toFixed(d);

let failed = 0; let no = 0;
const check = (ok, msg) => { no++; console.log(`${ok ? 'PASS' : 'FAIL'} ${no}. ${msg}`); if (!ok) failed++; };
const t0 = Date.now();

// 1. the running mean equals the arithmetic mean of the separate samples
{
  const app = make(); const K = 8, raws = [];
  for (let k = 0; k < K; k++) { app.reset(); app.setSeedBase(k); app.sample(); raws.push(readF(app)); }  // seed k+1, n = 1
  app.reset(); app.setSeedBase(0); run(app, K);                                                          // seeds 1..8
  const acc = readF(app); const avg = acc.map((_, i) => raws.reduce((s, r) => s + r[i], 0) / K);
  const d = maxAbs(acc, avg), scale = Math.max(...avg);
  const allSame = raws.every((r) => maxAbs(r, raws[0]) === 0);
  check(d < 1e-5 * scale && !allSame,
    `running mean after ${K} samples = arithmetic mean of the ${K} single samples: max |diff| ${d.toExponential(1)} (values up to ${fx(scale, 1)}); samples differ from each other: ${!allSame}`);
}

// 2. noise falls as 1/sqrt(N) against a 4096-sample reference traced with other seeds
const ref = (() => { const a = make({ seedBase: 1e6 }); run(a, 4096); return readF(a); })();
let rmsByN = {};
{
  const app = make(); let done = 0;
  for (const N of [1, 4, 16, 64, 256]) { run(app, N - done); done = N; rmsByN[N] = rms(readF(app), ref); }
  const r = [1, 4, 16, 64].map((N) => rmsByN[N] / rmsByN[N * 4]);
  check(r.every((x) => x > 1.75 && x < 2.3),
    `RMS error vs reference at 1/4/16/64/256 spp: ${[1, 4, 16, 64, 256].map((N) => fx(rmsByN[N])).join(' / ')}; ratio per 4x samples ${r.map((x) => fx(x, 2)).join(' ')} (1/sqrt(N) predicts 2)`);
}

// 3. the classic bug: the same seed every frame. The mean never moves, so the noise stays at 1 spp
{
  const app = make({ sameSeed: true }); app.sample(); const one = readF(app); run(app, 63); const acc = readF(app);
  const e = rms(acc, ref);
  check(maxAbs(acc, one) === 0 && Math.abs(e / rmsByN[1] - 1) < 0.2,
    `same seed every sample: 64 spp equals 1 spp exactly (max |diff| ${maxAbs(acc, one)}), error ${fx(e)} vs ${fx(rmsByN[1])} at 1 spp and ${fx(rmsByN[64])} with new seeds`);
}

// 4. 8-bit accumulation: an update moves a pixel only when |sample - mean| / n >= 0.5/255. Dark samples
//    (pulling down by mean/n) stop counting first, while bright HDR samples (pulling up by up to 12/n) keep
//    counting, so the mean does not just freeze: it drifts upward.
{
  const app8 = make({ type: THREE.UnsignedByteType }), appF = make();
  const refC = ref.map(clamp01); const e8 = {}, eF = {}; let done = 0, before, changed;
  for (const N of [16, 64, 256, 1024]) {
    if (N === 1024) before = readB(app8);
    run(app8, N - done); run(appF, N - done); done = N;
    const b = readB(app8); e8[N] = rms(b, refC); eF[N] = rms(readF(appF), refC, clamp01);
    if (N === 1024) changed = b.filter((v, i) => v !== before[i]).length / b.length;
  }
  const bias8 = mean(readB(app8)) - mean(refC), biasF = mean(readF(appF).map(clamp01)) - mean(refC);
  check(e8[1024] > e8[256] && e8[1024] > 3 * eF[1024] && bias8 > 0.1 && Math.abs(biasF) < 0.01,
    `8-bit target (vs reference clamped to 1): RMS at 16/64/256/1024 spp ${[16, 64, 256, 1024].map((N) => fx(e8[N])).join(' / ')} vs float ${[16, 64, 256, 1024].map((N) => fx(eF[N])).join(' / ')}; ` +
    `${fx(100 * changed, 1)}% of 8-bit values changed in samples 257-1024; mean bias 8-bit ${fx(bias8, 4)}, float ${fx(biasF, 4)}`);
}

// 5. moving the view resets the mean: the first sample after the move overwrites everything
{
  const app = make(); run(app, 32); const old = readF(app);
  app.setView(0.4); app.sample(); const after = readF(app);
  const fresh = make({ view: 0.4 }); fresh.sample(); const raw = readF(fresh);
  const ghost = make({ noReset: true }); run(ghost, 32); const gOld = readF(ghost); ghost.setView(0.4); ghost.sample();
  const g = readF(ghost);
  const s33 = make({ view: 0.4, seedBase: 32 }); s33.sample(); const raw33 = readF(s33);           // the 33rd sample
  const pred = gOld.map((v, i) => v + (raw33[i] - v) / 33), gd = maxAbs(g, pred);
  const newRef = (() => { const a = make({ view: 0.4, seedBase: 5e5 }); run(a, 256); return readF(a); })();
  check(app.samples === 1 && maxAbs(after, raw) === 0 && gd < 1e-5 * Math.max(...raw33) && rms(g, old) < 0.1 * rms(newRef, old),
    `view change resets n to ${app.samples}: the image equals a fresh 1-spp render at the new view (max |diff| ${maxAbs(after, raw)}); ` +
    `without the reset it is 32/33 old view + 1/33 new sample (model max |diff| ${gd.toExponential(1)}), so it still shows the old view: RMS ${fx(rms(g, old))} from the old image, while the two views differ by ${fx(rms(newRef, old))}`);
}

// 6. CPU model: running mean of a light-like sample stream (3 with p = 0.1, else 0; mean 0.3) in fp16 vs fp32
{
  const f16 = (x) => { if (x === 0) return 0; const e = Math.floor(Math.log2(Math.abs(x))); const q = 2 ** (e - 10); return Math.round(x / q) * q; };
  let s = 12345; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
  const T = 40, Nmax = 60000, marks = [1000, 4000, 16000, 60000];
  const err16 = Object.fromEntries(marks.map((m) => [m, []])), err32 = Object.fromEntries(marks.map((m) => [m, []]));
  for (let t = 0; t < T; t++) {
    let a16 = 0, a32 = 0, sum = 0;
    for (let n = 1; n <= Nmax; n++) {
      const x = rnd() < 0.1 ? 3 : 0; sum += x;
      a16 = f16(a16 + f16((x - a16) / n)); a32 = Math.fround(a32 + Math.fround((x - a32) / n));
      if (marks.includes(n)) { err16[n].push(a16 - sum / n); err32[n].push(a32 - sum / n); }
    }
  }
  const m16 = marks.map((m) => mean(err16[m])), m32 = marks.map((m) => Math.max(...err32[m].map(Math.abs)));
  // zeros stop pulling the mean down once 0.3/n < half an ulp at 0.3 (2^-13): n > 0.3 * 2^13 = 2458
  check(m16[3] > 0.05 && Math.abs(m16[0]) < 0.01 && Math.max(...m32) < 1e-4,
    `fp16 running mean of a 0/3 stream (true mean 0.3), bias vs the exact mean of the same samples after ${marks.join(' / ')}: ` +
    `${m16.map((x) => fx(x, 4)).join(' / ')} (zeros stall past n = 2458, so it drifts up); fp32 max |error| ${Math.max(...m32).toExponential(1)}`);
}

// 7. speed: samples per second at 64x48 (llvmpipe here; a GPU is far faster)
{
  const app = make(); const t = Date.now(); run(app, 200); readF(app); const ms = (Date.now() - t) / 200;
  check(ms < 50 && !errs.length, `${fx(ms, 2)} ms per sample at ${W}x${H} on this software GL; shader/GL errors: ${errs.length}`);
}
console.log(`${failed ? 'FAILED' : 'ALL PASSED'} (${no - failed}/${no}) in ${((Date.now() - t0) / 1000).toFixed(1)} s`);
process.exit(failed ? 1 : 0);
