// Small headless-gl helpers (adapted for this skill; WebGL1 / GLSL ES 1.00 under xvfb).
import { createRequire } from 'node:module';
import { spawnSync } from 'node:child_process';
const require = createRequire(import.meta.url);

/** On Linux without $DISPLAY, re-run the current script under xvfb-run and exit with its status. */
export function ensureDisplay() {
  if (process.platform !== 'linux' || process.env.DISPLAY || process.env.CC_NO_XVFB) return;
  const r = spawnSync('xvfb-run', ['-a', '-s', '-screen 0 1280x1024x24', process.execPath, ...process.argv.slice(1)],
    { stdio: 'inherit', env: { ...process.env, CC_NO_XVFB: '1' } });
  if (r.error) { console.error('Need an X display: install xvfb or set DISPLAY.'); process.exit(5); }
  process.exit(r.status ?? 1);
}

export function createContext(w, h) {
  const gl = require('gl')(w, h, { preserveDrawingBuffer: true, antialias: false });
  if (!gl) throw new Error('headless-gl could not create a context');
  return gl;
}

/** Read the framebuffer (bottom-up) into a top-down RGBA buffer. */
export function readTopDown(gl, w, h) {
  const px = new Uint8Array(w * h * 4); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
  const out = new Uint8ClampedArray(w * h * 4);
  for (let y = 0; y < h; y++) out.set(px.subarray((h - 1 - y) * w * 4, (h - y) * w * 4), y * w * 4);
  return out;
}

export function savePng(rgba, w, h, file) {
  const { createCanvas } = require('@napi-rs/canvas');
  const fs = require('node:fs'); const path = require('node:path');
  const c = createCanvas(w, h), ctx = c.getContext('2d'); const img = ctx.createImageData(w, h);
  img.data.set(rgba); ctx.putImageData(img, 0, 0);
  fs.mkdirSync(path.dirname(file), { recursive: true }); fs.writeFileSync(file, c.toBuffer('image/png'));
}
