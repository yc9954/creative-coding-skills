#!/usr/bin/env node
// Headless renderer for this skill's three.js sketches (no browser).
//   node render.mjs ../examples/x.html --out out.png [--size 800x600] [--time 2] [--frames 1] [--fps 30] [--ss 2]
// --ss N: supersample (renderer pixelRatio = N, image downscaled to --size) for anti-aliased stills.
//
// How it works:
//  - Extracts the inline <script type="module"> from the HTML file, rewrites the imports of
//    'three' and 'three/addons/...' to the locally installed three r162 (the last release that
//    still supports WebGL1), sets globalThis.HEADLESS = true (so the page's browser-only start()
//    does not run), imports the module and calls its exported sketch({ renderer, width, height }).
//  - The renderer is a real THREE.WebGLRenderer on a headless-gl (WebGL1) context under xvfb.
//  - The sketch returns { camera, render(t, dt) }. If it sets `stateful: true` (feedback, simulations)
//    every frame from t=0 is rendered at --fps up to --time, otherwise it renders directly at --time.
// Limits: WebGL1 only, so WebGL2-only features (MSAA render targets, 3D textures, GLSL3 materials,
// float render targets beyond OES_texture_float) cannot be tested here. Half-float texture requests
// (EffectComposer / UnrealBloomPass defaults) are served with 32-bit float textures in this harness.
import { createRequire } from 'node:module';
import { spawnSync } from 'node:child_process';
import { pathToFileURL } from 'node:url';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

if (process.platform === 'linux' && !process.env.DISPLAY && !process.env.CC_NO_XVFB) {
  const r = spawnSync('xvfb-run', ['-a', '-s', '-screen 0 1280x1024x24', process.execPath, ...process.argv.slice(1)],
    { stdio: 'inherit', env: { ...process.env, CC_NO_XVFB: '1' } });
  if (r.error) { console.error('Need an X display: install xvfb (apt-get install xvfb) or set DISPLAY.'); process.exit(5); }
  process.exit(r.status ?? 1);
}

const here = path.dirname(new URL(import.meta.url).pathname);
const require = createRequire(path.join(here, 'package.json'));
const createGL = require('gl');
const { createCanvas } = require('@napi-rs/canvas');
const threeDir = path.join(here, 'node_modules', 'three');
const threeURL = pathToFileURL(path.join(threeDir, 'build', 'three.module.js')).href;
const addonsURL = pathToFileURL(path.join(threeDir, 'examples', 'jsm')).href + '/';

const args = process.argv.slice(2);
if (!args.length || args[0].startsWith('-')) {
  console.log('usage: node render.mjs sketch.html --out out.png [--size WxH] [--time T] [--frames N] [--fps F] [--ss N]');
  process.exit(1);
}
const opt = (n, d) => { const i = args.indexOf('--' + n); return i >= 0 ? args[i + 1] : d; };
const file = path.resolve(args[0]);
const out = path.resolve(opt('out', file.replace(/\.html?$/, '') + '.png'));
const [W, H] = opt('size', '800x600').split('x').map(Number);
const t0 = Number(opt('time', 0));
const frames = Number(opt('frames', 1));
const fps = Number(opt('fps', 30));
const SS = Math.max(1, Math.round(Number(opt('ss', 1))));
const BW = W * SS, BH = H * SS;              // drawing-buffer size

// ---- 1. extract and rewrite the module script --------------------------------------------
const html = fs.readFileSync(file, 'utf8');
const mods = [...html.matchAll(/<script\s+type=["']module["'][^>]*>([\s\S]*?)<\/script>/g)].map((m) => m[1]);
if (!mods.length) { console.error('No <script type="module"> found in ' + file); process.exit(2); }
const code = mods.join('\n')
  .replace(/from\s+(['"])three\1/g, `from '${threeURL}'`)
  .replace(/from\s+(['"])three\/addons\/([^'"]+)\1/g, (_, q, p) => `from '${addonsURL}${p}'`);
const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'three-sketch-'));
const tmpFile = path.join(tmpDir, path.basename(file).replace(/\.html?$/, '') + '.mjs');
fs.writeFileSync(tmpFile, code);

// ---- 2. headless WebGL1 context + three.js renderer ----------------------------------------
const THREE = await import(threeURL);
const gl = createGL(BW, BH, { preserveDrawingBuffer: true, antialias: false });
if (!gl) { console.error('Could not create a WebGL context (headless-gl). Is xvfb available?'); process.exit(5); }
const getExt = gl.getExtension.bind(gl);
gl.getExtension = (name) => {            // serve half-float requests with float textures (headless only)
  if (name === 'OES_texture_half_float') { getExt('OES_texture_float'); return { HALF_FLOAT_OES: gl.FLOAT }; }
  if (name === 'OES_texture_half_float_linear') return getExt('OES_texture_float_linear');
  return getExt(name);
};
const canvas = { width: BW, height: BH, style: {}, addEventListener() {}, removeEventListener() {}, getContext: () => gl };
const renderer = new THREE.WebGLRenderer({ canvas, context: gl, antialias: false });
renderer.setPixelRatio(SS);
renderer.setSize(W, H, false);              // CSS size W x H, buffer W*SS x H*SS
const shaderErrors = [];
renderer.debug.onShaderError = (g, prog, vs, fs2) => {
  shaderErrors.push((g.getShaderInfoLog(vs) || '') + (g.getShaderInfoLog(fs2) || '') + (g.getProgramInfoLog(prog) || ''));
};

globalThis.HEADLESS = true;
const mod = await import(pathToFileURL(tmpFile).href);
fs.rmSync(tmpDir, { recursive: true, force: true });
if (typeof mod.sketch !== 'function') { console.error('The module must `export function sketch({ renderer, width, height })`'); process.exit(2); }
const app = await mod.sketch({ renderer, width: W, height: H, pixelRatio: SS });

// ---- 3. render and save ------------------------------------------------------------------
const big = createCanvas(BW, BH); const bctx = big.getContext('2d');
const cv = createCanvas(W, H); const ctx = cv.getContext('2d');
ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'high';
const px = new Uint8Array(BW * BH * 4);
const name = (n) => out.includes('%0') ? out.replace(/%0(\d)d/, (_, d) => String(n).padStart(+d, '0')) : out.replace(/\.png$/, `_${String(n).padStart(4, '0')}.png`);
let frameNo = 0;
if (app.stateful) { const warm = Math.round(t0 * fps); for (; frameNo < warm; frameNo++) app.render(frameNo / fps, 1 / fps); }
for (let f = 0; f < frames; f++) {
  const t = app.stateful ? frameNo / fps : t0 + f / fps;
  app.render(t, 1 / fps); frameNo++;
  if (shaderErrors.length) { console.error('Shader error:\n' + shaderErrors.join('\n')); process.exit(2); }
  const err = gl.getError(); if (err) { console.error('GL error 0x' + err.toString(16)); process.exit(3); }
  renderer.setRenderTarget(null);
  gl.readPixels(0, 0, BW, BH, gl.RGBA, gl.UNSIGNED_BYTE, px);
  const img = bctx.createImageData(BW, BH);
  for (let y = 0; y < BH; y++) img.data.set(px.subarray((BH - 1 - y) * BW * 4, (BH - y) * BW * 4), y * BW * 4); // flip Y
  for (let i = 3; i < img.data.length; i += 4) img.data[i] = 255;   // opaque PNG
  bctx.putImageData(img, 0, 0);
  ctx.drawImage(big, 0, 0, W, H);                                    // downscale (box-like for SS=2)
  const target = frames === 1 ? out : name(f + 1);
  fs.mkdirSync(path.dirname(target), { recursive: true });
  fs.writeFileSync(target, cv.toBuffer('image/png'));
}
const info = renderer.info.render;
console.log(`rendered ${frames} frame(s) ${W}x${H} (ss ${SS}) t=${t0} three r${THREE.REVISION} WebGL1 calls=${info.calls} tris=${info.triangles} points=${info.points} -> ${out}`);
process.exit(0);
