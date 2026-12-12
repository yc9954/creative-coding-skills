// Headless WebGL1 helpers for OGL / regl / twgl.js examples: stack.gl `gl` (headless-gl) under xvfb,
// a fake <canvas> so libraries that call canvas.getContext() work, and a dependency-free PNG writer.
// headless-gl is WebGL 1 only: libraries must fall back from WebGL2 (OGL does; twgl/regl are WebGL1-native).
import { createRequire } from 'node:module';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
const require = createRequire(import.meta.url);

/** On Linux without $DISPLAY, re-run this process under `xvfb-run -a` (headless-gl needs an X display). */
export function ensureDisplay() {
  if (process.platform !== 'linux' || process.env.DISPLAY || process.env.CC_NO_XVFB) return;
  const r = spawnSync('xvfb-run', ['-a', '-s', '-screen 0 1280x1024x24', process.execPath, ...process.argv.slice(1)],
    { stdio: 'inherit', env: { ...process.env, CC_NO_XVFB: '1' } });
  if (r.error) { console.log('SKIPPED: no X display and no xvfb-run (install xvfb)'); process.exit(4); }
  process.exit(r.status ?? 1);
}

/** Create a WebGL1 context plus a fake canvas whose getContext('webgl') returns it. */
export function createContext(width, height) {
  const gl = require('gl')(width, height, { preserveDrawingBuffer: true, antialias: false });
  if (!gl) { console.log('SKIPPED: headless-gl could not create a context'); process.exit(4); }
  const canvas = {
    width, height, clientWidth: width, clientHeight: height, style: {},
    getContext: (type) => (type === 'webgl' || type === 'experimental-webgl' ? gl : null), // no webgl2
    addEventListener() {}, removeEventListener() {}, getBoundingClientRect: () => ({ left: 0, top: 0, width, height }),
  };
  Object.defineProperty(gl, 'canvas', { value: canvas, configurable: true });
  // Browser globals some libraries test with instanceof (twgl: WebGLBuffer, WebGLTexture, ...).
  const probe = { WebGLBuffer: gl.createBuffer(), WebGLTexture: gl.createTexture(), WebGLFramebuffer: gl.createFramebuffer(),
    WebGLRenderbuffer: gl.createRenderbuffer(), WebGLProgram: gl.createProgram(), WebGLShader: gl.createShader(gl.VERTEX_SHADER) };
  for (const [name, obj] of Object.entries(probe)) {
    globalThis[name] ??= obj.constructor;
    // twgl identifies objects via Object.prototype.toString ("[object WebGLTexture]"); headless-gl's
    // classes print "[object Object]", so give their prototypes the browser's toStringTag.
    if (!(Symbol.toStringTag in obj.constructor.prototype))
      Object.defineProperty(obj.constructor.prototype, Symbol.toStringTag, { value: name });
  }
  globalThis.WebGLRenderingContext ??= gl.constructor;
  return { gl, canvas };
}

/** Read the default framebuffer (bottom-up rows) into top-down RGBA bytes. */
export function readPixels(gl, w, h) {
  const px = new Uint8Array(w * h * 4);
  gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
  const out = new Uint8Array(w * h * 4);
  for (let y = 0; y < h; y++) out.set(px.subarray((h - 1 - y) * w * 4, (h - y) * w * 4), y * w * 4);
  return out;
}

const crcTable = new Int32Array(256).map((_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c; });
const crc32 = (b) => { let c = -1; for (const x of b) c = crcTable[(c ^ x) & 255] ^ (c >>> 8); return (c ^ -1) >>> 0; };
export function writePNG(file, w, h, rgba) {
  const raw = Buffer.alloc((w * 4 + 1) * h);
  for (let y = 0; y < h; y++) Buffer.from(rgba.buffer, rgba.byteOffset + y * w * 4, w * 4).copy(raw, y * (w * 4 + 1) + 1);
  const chunk = (type, data) => {
    const td = Buffer.concat([Buffer.from(type), data]);
    const len = Buffer.alloc(4); len.writeUInt32BE(data.length);
    const crc = Buffer.alloc(4); crc.writeUInt32BE(crc32(td));
    return Buffer.concat([len, td, crc]);
  };
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = 6;
  fs.mkdirSync(path.dirname(path.resolve(file)), { recursive: true });
  fs.writeFileSync(file, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]),
    chunk('IHDR', ihdr), chunk('IDAT', zlib.deflateSync(raw)), chunk('IEND', Buffer.alloc(0))]));
}

/** Throw if the GL error flag is set (headless-gl reports errors here, not as exceptions). */
export function checkGL(gl, where) {
  const e = gl.getError();
  if (e !== gl.NO_ERROR) throw new Error(`GL error 0x${e.toString(16)} at ${where}`);
}

export const argv = process.argv.slice(2);
export const opt = (n, d) => { const i = argv.indexOf('--' + n); return i >= 0 ? argv[i + 1] : d; };
export function rng(seed) {             // mulberry32
  return () => { seed |= 0; seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

/** import() a package installed in scripts/node_modules (examples live elsewhere, so bare imports
 *  from their own files would not resolve). Usage: const { Renderer } = await load('ogl'); */
export const load = (name) => import(name);
export const loadCJS = (name) => require(name);
