// Headless stand-in for Fragment's 2d runtime (not the real tool: no GUI, no hot reload, no video
// export, no p5/three/fragment renderers). It follows the documented sketch lifecycle:
// load -> init (return value spread into later hooks) -> resize -> update, `props.x.value`,
// `fps = 0` = update once, and `duration` -> playhead (0..1), playcount, frame.
// Usage: node fragment_shim.mjs <sketch.js> --out strip.png [--size 360] [--frames 4]
//        [--set key=value ...] [--selftest]
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';
const here = path.dirname(fileURLToPath(import.meta.url));
const req = createRequire(path.join(here, '../scripts/package.json'));
const { createCanvas } = req('@napi-rs/canvas');

const argv = process.argv.slice(2);
const arg = (k, d) => (argv.includes(k) ? argv[argv.indexOf(k) + 1] : d);
const sets = argv.flatMap((a, i) => (a === '--set' ? [argv[i + 1]] : []));

async function loadSketch(file, overrides = []) {
  // fresh module instance per run, so props edits don't leak between runs
  const mod = await import(pathToFileURL(path.resolve(file)).href + `?v=${Math.random()}`);
  for (const kv of overrides) {
    const [k, v] = kv.split('=');
    const cur = mod.props[k];
    if (!cur) throw new Error(`unknown prop ${k}`);
    cur.value = typeof cur.value === 'number' ? Number(v) : v;
    const pr = cur.params || {};
    if (typeof cur.value === 'number' && pr.min !== undefined) cur.value = Math.min(pr.max, Math.max(pr.min, cur.value));
    if (pr.options && !pr.options.includes(cur.value)) throw new Error(`${k} must be one of ${pr.options}`);
  }
  return mod;
}

// Render `times` (seconds) and return one canvas per time, plus a log of hook calls.
async function run(file, { size, times, overrides }) {
  const s = await loadSketch(file, overrides);
  if ((s.rendering || '2d') !== '2d') throw new Error(`shim only does rendering='2d', got ${s.rendering}`);
  const log = [];
  const canvas = createCanvas(size, size);
  const context = canvas.getContext('2d');
  const base = { canvas, context, width: size, height: size, pixelRatio: 1 };
  let extra = {};
  if (s.load) { log.push('load'); await s.load({ ...base }); }
  if (s.init) { log.push('init'); extra = (await s.init({ ...base })) || {}; }
  if (s.resize) { log.push('resize'); s.resize({ ...base, ...extra }); }
  const frames = [];
  const list = s.fps === 0 ? [0] : times;
  let prev = 0;
  for (const t of list) {
    const params = { ...base, ...extra, time: t * 1000, deltaTime: (t - prev) * 1000 };
    if (s.duration) {
      const fpsv = s.fps || 60;
      params.playhead = (t % s.duration) / s.duration;
      params.playcount = Math.floor(t / s.duration);
      params.frame = Math.round(t * fpsv);
    }
    log.push('update'); s.update(params); prev = t;
    const c = createCanvas(size, size); c.getContext('2d').drawImage(canvas, 0, 0); frames.push(c);
  }
  const name = s.filenamePattern
    ? s.filenamePattern({ filename: path.basename(file, '.js'), timestamp: 0, props: s.props })
    : path.basename(file, '.js');
  return { s, frames, log, name };
}

const px = (c) => c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
function diff(a, b) {
  const x = px(a), y = px(b); let d = 0;
  for (let i = 0; i < x.length; i += 4) d += Math.abs(x[i] - y[i]) + Math.abs(x[i + 1] - y[i + 1]) + Math.abs(x[i + 2] - y[i + 2]);
  return d / (x.length / 4) / 3;
}
function stddev(c) {
  const x = px(c); let s = 0, s2 = 0, n = x.length / 4;
  for (let i = 0; i < x.length; i += 4) { const g = 0.299 * x[i] + 0.587 * x[i + 1] + 0.114 * x[i + 2]; s += g; s2 += g * g; }
  return Math.sqrt(s2 / n - (s / n) ** 2);
}

const file = argv.find((a) => a.endsWith('.js'));
const size = Number(arg('--size', 360));
if (argv.includes('--selftest')) {
  let ok = true;
  const check = (name, cond, info = '') => { ok &&= !!cond; console.log(`${cond ? 'ok  ' : 'FAIL'} ${name} ${info}`); };
  const sk = await loadSketch(file);
  const D = sk.duration;
  const dt = 1 / (sk.fps || 60);
  const a = await run(file, { size, times: [0, D / 2, dt, D - dt], overrides: [] });
  check('lifecycle order load/init -> resize -> update', a.log.slice(0, 2).join() === 'init,resize' && a.log[2] === 'update', a.log.join(' '));
  check('not blank', stddev(a.frames[0]) >= 3, `(stddev ${stddev(a.frames[0]).toFixed(1)})`);
  check('animates: mid-loop differs from start', diff(a.frames[0], a.frames[1]) > 2, `(mean diff ${diff(a.frames[0], a.frames[1]).toFixed(1)})`);
  // seamless loop: the step from the last frame back to frame 0 is no bigger than an ordinary step
  const step = diff(a.frames[0], a.frames[2]), wrap = diff(a.frames[3], a.frames[0]);
  check('seamless loop: wrap step ~ normal step', wrap <= 1.5 * step + 0.2, `(wrap ${wrap.toFixed(2)}, step ${step.toFixed(2)})`);
  const b = await run(file, { size, times: [0], overrides: ['shape=circle', 'count=9'] });
  check('props change the picture', diff(a.frames[0], b.frames[0]) > 2, `(mean diff ${diff(a.frames[0], b.frames[0]).toFixed(1)})`);
  check('filenamePattern uses props', b.name.endsWith('circle-9'), b.name);
  const c = await run(file, { size, times: [0], overrides: ['count=999'] });
  check('number props clamp to params.max', c.name.endsWith('-48'), c.name);
  let threw = false; try { await loadSketch(file, ['shape=star']); } catch { threw = true; }
  check('options props reject unknown values', threw);
  const a2 = await run(file, { size, times: [0, D / 2], overrides: [] });
  check('deterministic: same time gives same pixels', diff(a.frames[1], a2.frames[1]) === 0);
  console.log(ok ? 'SELFTEST PASSED' : 'SELFTEST FAILED');
  process.exit(ok ? 0 : 1);
}

// Default: a strip of N frames across one loop.
const N = Number(arg('--frames', 4));
const sk = await loadSketch(file);
const D = sk.duration || 1;
const r = await run(file, { size, times: Array.from({ length: N }, (_, i) => (i / N) * D), overrides: sets });
const strip = createCanvas(N * size + (N + 1) * 12, size + 24);
const g = strip.getContext('2d'); g.fillStyle = '#222'; g.fillRect(0, 0, strip.width, strip.height);
r.frames.forEach((f, i) => g.drawImage(f, 12 + i * (size + 12), 12));
const out = arg('--out', `${r.name}.png`);
fs.writeFileSync(out, strip.toBuffer('image/png'));
console.log(`fragment shim: ${r.s.name} ${N} frames over ${D}s (${r.log.join(' ')}) -> ${out}`);
