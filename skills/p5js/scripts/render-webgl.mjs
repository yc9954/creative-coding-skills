#!/usr/bin/env node
// Headless renderer for p5.js 2.x GLOBAL-MODE sketches that use createCanvas(w, h, WEBGL).
// Usage:
//   node render-webgl.mjs <sketch.js> --out out.png [--seed 42] [--frames 1] [--every 1] [--timeout 30000]
// Same contract as render.mjs (window.CC_SEED, window.CC_HEADLESS, frames advanced by redraw()), but the
// canvas's "webgl" context is a real headless-gl (stackgl `gl`) context under xvfb.
// headless-gl is WebGL 1 only, so getContext('webgl2') returns null here and p5 falls back to WebGL 1 by itself
// (p5 2.4 _initContext: try webgl2 unless setAttributes({version: 1}), else webgl / experimental-webgl).
// The sketch can read window.webglVersion after setup; this script prints it.
import { JSDOM } from 'jsdom';
import { createRequire } from 'node:module';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

if (process.platform === 'linux' && !process.env.DISPLAY && !process.env.CC_NO_XVFB) {
  const r = spawnSync('xvfb-run', ['-a', '-s', '-screen 0 1280x1024x24', process.execPath, ...process.argv.slice(1)],
    { stdio: 'inherit', env: { ...process.env, CC_NO_XVFB: '1' } });
  if (r.error) { console.error('Need an X display: install xvfb (apt-get install xvfb) or set DISPLAY.'); process.exit(5); }
  process.exit(r.status ?? 1);
}

const require = createRequire(import.meta.url);
const napi = require('@napi-rs/canvas');
const createGL = require('gl');

const args = process.argv.slice(2);
if (!args.length || args.includes('-h') || args.includes('--help')) {
  console.log('usage: node render-webgl.mjs <sketch.js> --out out.png [--seed N] [--frames N] [--every K]');
  process.exit(args.length ? 0 : 1);
}
const sketchPath = path.resolve(args[0]);
const opt = (name, def) => { const i = args.indexOf('--' + name); return i >= 0 ? args[i + 1] : def; };
const out = path.resolve(opt('out', sketchPath.replace(/\.js$/, '.png')));
const seed = Number(opt('seed', 42));
const frames = Number(opt('frames', 1));
const every = Number(opt('every', 1));
const timeout = Number(opt('timeout', 30000));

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
if (!w.structuredClone) w.structuredClone = (v) => globalThis.structuredClone(v);   // missing in jsdom; p5's WEBGL background() uses it
w.CC_SEED = seed;
w.CC_HEADLESS = true;
w.requestAnimationFrame = () => 0;
w.cancelAnimationFrame = () => {};

// jsdom runs the sketch in its own JS realm, so its Float32Array / Uint16Array are not the Node classes that
// headless-gl checks with instanceof (bufferData then fails with INVALID_VALUE and nothing is drawn). Copy such
// views into Node-realm arrays on the way in, and copy readPixels results back out.
// A texture upload whose source is the WEBGL canvas itself (filter() reads the canvas as tex0) is turned into
// pixels read back from that canvas's drawing buffer, top row first like a browser's canvas upload.
function canvasPixels(src) {
  const sgl = glOf.get(src);
  const o = origOf.get(sgl);
  const W = sgl.drawingBufferWidth, H = sgl.drawingBufferHeight;
  const prev = o.getParameter(sgl.FRAMEBUFFER_BINDING);
  o.bindFramebuffer(sgl.FRAMEBUFFER, null);
  const px = new Uint8Array(W * H * 4);
  o.readPixels(0, 0, W, H, sgl.RGBA, sgl.UNSIGNED_BYTE, px);
  o.bindFramebuffer(sgl.FRAMEBUFFER, prev);
  const out = new Uint8Array(W * H * 4);
  for (let y = 0; y < H; y++) out.set(px.subarray((H - 1 - y) * W * 4, (H - y) * W * 4), y * W * 4);
  return { W, H, out };
}

const origOf = new WeakMap();
function bridgeRealms(gl) {
  const proto = Object.getPrototypeOf(gl);
  const names = [...new Set([...Object.getOwnPropertyNames(proto), ...Object.getOwnPropertyNames(Object.getPrototypeOf(proto))])]
    .filter((k) => k !== 'constructor' && typeof gl[k] === 'function');
  const o = {};
  for (const k of names) o[k] = gl[k].bind(gl);
  origOf.set(gl, o);
  for (const k of names) {
    if (k === 'texImage2D' || k === 'texSubImage2D') {
      gl[k] = (...a) => {
        const src = a[a.length - 1];
        if (src && typeof src === 'object' && glOf.has(src)) {
          const { W, H, out } = canvasPixels(src);
          return k === 'texImage2D'
            ? o[k](a[0], a[1], a[2], W, H, 0, a[3], a[4], out)
            : o[k](a[0], a[1], a[2], a[3], W, H, a[4], a[5], out);
        }
        return wrapCall(o[k], k, a);
      };
    } else {
      gl[k] = (...a) => wrapCall(o[k], k, a);
    }
  }
}

function wrapCall(orig, k, a) {
  const back = [];
  const b = a.map((x) => {
    if (ArrayBuffer.isView(x) && !(x instanceof (globalThis[x.constructor.name] || Object))) {
      const y = new globalThis[x.constructor.name](x);
      back.push([x, y]);
      return y;
    }
    return x;
  });
  const r = orig(...b);
  if (k === 'readPixels') for (const [x, y] of back) x.set(y);
  return r;
}

// --- WebGL: hand p5 a headless-gl context for 'webgl', nothing for 'webgl2' ---
const glOf = new WeakMap();
const origGetContext = w.HTMLCanvasElement.prototype.getContext;
w.HTMLCanvasElement.prototype.getContext = function (type, attrs) {
  if (type === 'webgl2') return null;
  if (type === 'webgl' || type === 'experimental-webgl') {
    let gl = glOf.get(this);
    if (!gl) {
      gl = createGL(Math.max(1, this.width), Math.max(1, this.height),
        { ...(attrs || {}), preserveDrawingBuffer: true });
      if (!gl) return null;
      gl.canvas = this;
      bridgeRealms(gl);
      glOf.set(this, gl);
    }
    const ext = gl.getExtension('STACKGL_resize_drawingbuffer');
    if (ext && (gl.drawingBufferWidth !== this.width || gl.drawingBufferHeight !== this.height)) ext.resize(this.width, this.height);
    return gl;
  }
  return origGetContext.call(this, type, attrs);
};

// p5 sizes the canvas after asking for the context: keep the drawing buffer in step with width/height.
for (const dim of ['width', 'height']) {
  const desc = Object.getOwnPropertyDescriptor(w.HTMLCanvasElement.prototype, dim);
  Object.defineProperty(w.HTMLCanvasElement.prototype, dim, {
    configurable: true,
    get() { return desc.get.call(this); },
    set(v) {
      desc.set.call(this, v);
      const gl = glOf.get(this);
      const ext = gl && gl.getExtension('STACKGL_resize_drawingbuffer');
      if (ext) ext.resize(Math.max(1, this.width), Math.max(1, this.height));
    },
  });
}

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
const canvas = [...w.document.querySelectorAll('canvas')].find((c) => glOf.has(c));
if (!canvas) { console.error('No WEBGL canvas was created (use createCanvas(w, h, WEBGL))'); process.exit(4); }
const gl = glOf.get(canvas);

const save = (file) => {
  const W = gl.drawingBufferWidth, H = gl.drawingBufferHeight;
  const px = new Uint8Array(W * H * 4);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, px);
  const img = new Uint8ClampedArray(W * H * 4);
  for (let y = 0; y < H; y++) {                      // GL rows start at the bottom
    img.set(px.subarray((H - 1 - y) * W * 4, (H - y) * W * 4), y * W * 4);
  }
  for (let i = 3; i < img.length; i += 4) img[i] = 255;   // opaque PNG
  const c = napi.createCanvas(W, H);
  c.getContext('2d').putImageData(new napi.ImageData(img, W, H), 0, 0);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, c.toBuffer('image/png'));
};
const fmt = (pattern, n) => pattern.replace(/%0(\d)d/, (_, d) => String(n).padStart(Number(d), '0'));
let saved = 0;
for (let f = 1; f <= frames; f++) {
  if (typeof w.draw === 'function') await inst.redraw();
  if (errors.length) { console.error('Sketch error at frame ' + f + ':\n' + errors.join('\n')); process.exit(2); }
  if (frames === 1) { save(out); saved++; }
  else if (f % every === 0) { save(out.includes('%0') ? fmt(out, f) : out.replace(/\.png$/, `_${String(f).padStart(4, '0')}.png`)); saved++; }
}
console.log(`rendered ${saved} image(s) ${gl.drawingBufferWidth}x${gl.drawingBufferHeight} webglVersion=${w.webglVersion} seed=${seed} -> ${out}`);
await new Promise((r) => process.stdout.write('', r));   // a pipe drops unflushed output on exit (long console.log dumps)
process.exit(0);
