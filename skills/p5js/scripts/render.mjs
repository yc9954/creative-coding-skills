#!/usr/bin/env node
// Headless renderer for p5.js 2.x GLOBAL-MODE sketches (2D renderer only).
// Usage:
//   node render.mjs <sketch.js> --out out.png [--seed 42] [--frames 1] [--every 1] [--timeout 20000]
//   --frames N  : render N frames; if N>1, --out is treated as a pattern, e.g. frames/f_%04d.png
//   --every K   : with --frames, save only every K-th frame
// The sketch gets window.CC_SEED (number) and window.CC_HEADLESS = true.
// requestAnimationFrame is disabled, so frames advance only when this script calls redraw():
// animate with frameCount (not millis()) so output is deterministic.
import { JSDOM } from 'jsdom';
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const require = createRequire(import.meta.url);
const napi = require('@napi-rs/canvas');

const args = process.argv.slice(2);
if (!args.length || args.includes('-h') || args.includes('--help')) {
  console.log('usage: node render.mjs <sketch.js> --out out.png [--seed N] [--frames N] [--every K]');
  process.exit(args.length ? 0 : 1);
}
const sketchPath = path.resolve(args[0]);
const opt = (name, def) => { const i = args.indexOf('--' + name); return i >= 0 ? args[i + 1] : def; };
const out = path.resolve(opt('out', sketchPath.replace(/\.js$/, '.png')));
const seed = Number(opt('seed', 42));
const frames = Number(opt('frames', 1));
const every = Number(opt('every', 1));
const timeout = Number(opt('timeout', 20000));

const p5src = fs.readFileSync(path.resolve(path.dirname(require.resolve('p5')), '../lib/p5.min.js'), 'utf8');
const sketchSrc = fs.readFileSync(sketchPath, 'utf8');

const dom = new JSDOM('<!doctype html><html><head></head><body></body></html>', {
  url: pathToFileURL(sketchPath).href,
  pretendToBeVisual: true,
  runScripts: 'dangerously',
  resources: 'usable',
});
const w = dom.window;
w.Path2D = napi.Path2D;
if (!w.ImageData) w.ImageData = napi.ImageData;
w.CC_SEED = seed;
w.CC_HEADLESS = true;
w.requestAnimationFrame = () => 0;      // we drive frames manually
w.cancelAnimationFrame = () => {};
const errors = [];
w.addEventListener('error', (e) => errors.push(e.error?.stack || e.message));
dom.virtualConsole.on('jsdomError', (e) => errors.push(String(e.stack || e)));
dom.virtualConsole.on('error', (...a) => errors.push(a.join(' ')));

const add = (code) => { const s = w.document.createElement('script'); s.textContent = code; w.document.body.appendChild(s); };
add(p5src);
add(sketchSrc);

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const t0 = Date.now();
let inst;
while (!(inst = w.p5?.instance) || !inst._setupDone) {
  if (errors.length) { console.error('Sketch error:\n' + errors.join('\n')); process.exit(2); }
  if (Date.now() - t0 > timeout) { console.error('Timed out waiting for setup()'); process.exit(3); }
  await sleep(20);
}
const canvas = w.document.querySelector('canvas');
if (!canvas) { console.error('No canvas was created'); process.exit(4); }
const save = (file) => {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, Buffer.from(canvas.toDataURL('image/png').split(',')[1], 'base64'));
};
const fmt = (pattern, n) => pattern.replace(/%0(\d)d/, (_, d) => String(n).padStart(Number(d), '0'));
let saved = 0;
for (let f = 1; f <= frames; f++) {
  if (typeof w.draw === 'function') await inst.redraw();
  if (errors.length) { console.error('Sketch error at frame ' + f + ':\n' + errors.join('\n')); process.exit(2); }
  if (frames === 1) { save(out); saved++; }
  else if (f % every === 0) { save(out.includes('%0') ? fmt(out, f) : out.replace(/\.png$/, `_${String(f).padStart(4, '0')}.png`)); saved++; }
}
console.log(`rendered ${saved} image(s) ${canvas.width}x${canvas.height} seed=${seed} -> ${out}`);
process.exit(0);
