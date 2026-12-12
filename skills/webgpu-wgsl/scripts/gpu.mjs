// Headless WebGPU helpers for Node, built on the `webgpu` npm package (Dawn's dawn.node bindings).
// Adapter search order: native default backend (Vulkan / Metal / D3D12, core features) ->
// Dawn's OpenGL backend in compatibility mode (works on Mesa llvmpipe: CPU only, no GPU needed) ->
// OpenGL ES backend. Force one with CC_WEBGPU_BACKEND=vulkan|metal|d3d12|opengl|opengles|null.
// On Linux, Dawn dlopens "libEGL.so" (unversioned) for the GL backends; distros ship only libEGL.so.1
// unless the -dev package is installed, so we re-exec once with a temp dir on LD_LIBRARY_PATH holding
// a libEGL.so -> libEGL.so.1 symlink and EGL_PLATFORM=surfaceless (no X server needed).
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import zlib from 'node:zlib';
import { spawnSync } from 'node:child_process';

const quiet = (s) => !/vkCreateInstance|CheckVkSuccess|artificially reduced|^\s*$/.test(s);

export function ensureEnv() {
  if (process.platform !== 'linux' || process.env.CC_WEBGPU_ENV) return;
  const env = { ...process.env, CC_WEBGPU_ENV: '1' };
  env.EGL_PLATFORM ??= 'surfaceless';
  const libdirs = ['/lib/x86_64-linux-gnu', '/usr/lib/x86_64-linux-gnu', '/lib/aarch64-linux-gnu',
    '/usr/lib/aarch64-linux-gnu', '/usr/lib64', '/usr/lib'];
  const has = (n) => libdirs.some((d) => fs.existsSync(path.join(d, n)));
  if (!has('libEGL.so')) {
    const so1 = libdirs.map((d) => path.join(d, 'libEGL.so.1')).find((p) => fs.existsSync(p));
    if (so1) {
      const dir = path.join(os.tmpdir(), 'cc-webgpu-egl');
      fs.mkdirSync(dir, { recursive: true });
      const link = path.join(dir, 'libEGL.so');
      try { fs.unlinkSync(link); } catch {}
      fs.symlinkSync(so1, link);
      env.LD_LIBRARY_PATH = dir + (env.LD_LIBRARY_PATH ? ':' + env.LD_LIBRARY_PATH : '');
    }
  }
  // Dawn's native probing warnings (no Vulkan driver, limit clamps) go straight to fd 2; filter them.
  const r = spawnSync(process.execPath, process.argv.slice(1), { stdio: ['inherit', 'inherit', 'pipe'], env, maxBuffer: 1 << 26 });
  const err = String(r.stderr || '').split('\n').filter(quiet).join('\n');
  if (err.trim()) process.stderr.write(err + '\n');
  process.exit(r.status ?? 1);
}


// dawn.node: if the GPU instance (navigator.gpu equivalent) is garbage-collected while its device is
// still in use, the process can die with "futex facility returned an unexpected error code" or a glibc
// mutex assertion (reproduced here with Dawn's GL backend). Keep every instance alive for the process.
const keepAlive = [];

/** Returns { device, adapter, label, featureLevel } or null when no adapter exists.
 *  opts.allowNull: also accept Dawn's "null" backend (Tint validation only, nothing executes). */
export async function getDevice(opts = {}) {
  const { create, globals } = await import('webgpu');
  Object.assign(globalThis, globals);
  const forced = process.env.CC_WEBGPU_BACKEND;
  const tries = forced ? [[forced, forced.startsWith('opengl') ? 'compatibility' : 'core']]
    : [[null, 'core'], ['opengl', 'compatibility'], ['opengles', 'compatibility']];
  if (opts.allowNull && !forced) tries.push(['null', 'core']);
  // Dawn prints probing warnings to stderr; hide the expected ones while we search.
  const write = process.stderr.write.bind(process.stderr);
  process.stderr.write = (c, ...a) => (quiet(String(c)) ? write(c, ...a) : true);
  try {
    for (const [backend, featureLevel] of tries) {
      if (backend === 'null' && !opts.allowNull) continue;   // null backend executes nothing
      const gpu = create(backend ? [`backend=${backend}`] : []);
      keepAlive.push(gpu);
      const adapter = await gpu.requestAdapter({ featureLevel }).catch(() => null);
      if (!adapter) continue;
      keepAlive.push(adapter);
      const device = await adapter.requestDevice();
      device.addEventListener('uncapturederror', (e) => { console.error('WebGPU error:', e.error.message); process.exitCode = 3; });
      const i = adapter.info || {};
      const label = `${backend || 'default'}/${featureLevel}: ${i.device || i.description || 'adapter'} (${i.description || ''})`;
      return { gpu, device, adapter, label, featureLevel, backend: backend || 'default', isNull: backend === 'null' };
    }
    return null;
  } finally { process.stderr.write = write; }
}

/** Compile WGSL; throw with Tint's messages (line:col) on any error. */
export async function shader(device, code, label = 'shader') {
  device.pushErrorScope('validation');
  const module = device.createShaderModule({ code, label });
  const info = await module.getCompilationInfo();
  const err = await device.popErrorScope();
  const errs = info.messages.filter((m) => m.type === 'error');
  if (errs.length || err) {
    throw new Error(`${label}: ` + (errs.map((m) => `${m.lineNum}:${m.linePos} ${m.message}`).join('\n') || err.message));
  }
  return module;
}

/** Run fn() inside a validation error scope; throw if WebGPU reported a validation error. */
export async function checked(device, what, fn) {
  device.pushErrorScope('validation');
  const r = await fn();
  const e = await device.popErrorScope();
  if (e) throw new Error(`${what}: ${e.message}`);
  return r;
}

export async function readBuffer(device, src, size = src.size, offset = 0) {
  const rb = device.createBuffer({ size, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
  const enc = device.createCommandEncoder();
  enc.copyBufferToBuffer(src, offset, rb, 0, size);
  device.queue.submit([enc.finish()]);
  await rb.mapAsync(GPUMapMode.READ);
  const out = rb.getMappedRange().slice(0); // copy before unmap
  rb.unmap(); rb.destroy();
  return out;
}

/** Copy an rgba8unorm texture to a buffer (bytesPerRow must be a multiple of 256) and return tight RGBA bytes. */
export async function readTextureRGBA8(device, texture, w, h) {
  const bpr = Math.ceil((w * 4) / 256) * 256;
  const buf = device.createBuffer({ size: bpr * h, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
  const enc = device.createCommandEncoder();
  enc.copyTextureToBuffer({ texture }, { buffer: buf, bytesPerRow: bpr }, [w, h]);
  device.queue.submit([enc.finish()]);
  await buf.mapAsync(GPUMapMode.READ);
  const padded = new Uint8Array(buf.getMappedRange());
  const px = new Uint8Array(w * h * 4);
  for (let y = 0; y < h; y++) px.set(padded.subarray(y * bpr, y * bpr + w * 4), y * w * 4);
  buf.unmap(); buf.destroy();
  return px;
}

const crcTable = new Int32Array(256).map((_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c; });
const crc32 = (b) => { let c = -1; for (const x of b) c = crcTable[(c ^ x) & 255] ^ (c >>> 8); return (c ^ -1) >>> 0; };
/** Minimal RGBA8 PNG writer (no dependencies). Row 0 = top of image (WebGPU texture origin). */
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

/** Tiny CLI arg helper: opt('size', '512x512'). */
export const argv = process.argv.slice(2);
export const opt = (n, d) => { const i = argv.indexOf('--' + n); return i >= 0 ? argv[i + 1] : d; };

/** Deterministic PRNG (mulberry32) for seeding simulations. */
export function rng(seed) {
  return () => { seed |= 0; seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

/** Independent WGSL parser/reflection (wgsl_reflect): bindings, entry points, struct offsets/sizes. */
export async function reflectWGSL(code) {
  const { WgslReflect } = await import('wgsl_reflect/wgsl_reflect.module.js'); // package 'main' is CJS in a type:module package
  return new WgslReflect(code);
}
