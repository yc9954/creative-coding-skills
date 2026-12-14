#!/usr/bin/env node
// Headless renderer for "vertex shader art" (the vertexshaderart.com idea): there is no geometry, only
// a vertex count. The vertex shader gets each vertex's index and must place it (gl_Position), size it
// (gl_PointSize, for POINTS) and colour it (v_color); a fixed fragment shader just outputs v_color.
// WebGL1 has no gl_VertexID, so vertexId is a float attribute filled with 0..count-1 (the technique in
// webglfundamentals' "drawing without data" lesson).
// Usage:
//   node vsa-render.mjs art.vert --out out.png [--count 20000] [--mode POINTS] [--size 800x800]
//        [--time 0] [--frames 1] [--fps 30] [--bg r,g,b,a] [--mouse x,y] [--glsl-out full.vert]
// Modes: POINTS LINES LINE_STRIP LINE_LOOP TRIANGLES TRI_STRIP TRI_FAN.
// Provided (declared for you unless the file declares them):
//   attribute float vertexId;  uniform float vertexCount;  uniform float time;
//   uniform vec2 resolution;   uniform vec2 mouse (clip space, -1..1);  uniform vec4 background;
//   varying vec4 v_color;
// A file may start with a // MODE: <mode> COUNT: <n> line; command-line flags win over it.
// Blending: SRC_ALPHA, ONE_MINUS_SRC_ALPHA over the background. No sound/touch textures (untested here).
// On Linux without $DISPLAY the script re-runs itself under `xvfb-run -a` (install xvfb).
import { createRequire } from 'node:module';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

if (process.platform === 'linux' && !process.env.DISPLAY && !process.env.CC_NO_XVFB) {
  const r = spawnSync('xvfb-run', ['-a', '-s', '-screen 0 1280x1024x24', process.execPath, ...process.argv.slice(1)],
    { stdio: 'inherit', env: { ...process.env, CC_NO_XVFB: '1' } });
  if (r.error) { console.error('Need an X display: install xvfb (apt-get install xvfb) or set DISPLAY.'); process.exit(5); }
  process.exit(r.status ?? 1);
}
const require = createRequire(import.meta.url);
const createGL = require('gl');
const { createCanvas } = require('@napi-rs/canvas');

const args = process.argv.slice(2);
if (!args.length || args[0].startsWith('-')) {
  console.log('usage: node vsa-render.mjs art.vert --out out.png [--count N] [--mode POINTS] [--size WxH] [--time T] [--frames N] [--fps F] [--bg r,g,b,a]');
  process.exit(1);
}
const opt = (n, d) => { const i = args.indexOf('--' + n); return i >= 0 ? args[i + 1] : d; };
const file = path.resolve(args[0]);
const src = fs.readFileSync(file, 'utf8');
const hdr = src.match(/\/\/\s*MODE:\s*(\w+)(?:\s+COUNT:\s*(\d+))?/);
const mode = String(opt('mode', hdr ? hdr[1] : 'POINTS')).toUpperCase();
const count = Number(opt('count', hdr && hdr[2] ? hdr[2] : 10000));
const out = path.resolve(opt('out', file.replace(/\.(vert|glsl)$/, '') + '.png'));
const [W, H] = opt('size', '800x800').split('x').map(Number);
const t0 = Number(opt('time', 0)), frames = Number(opt('frames', 1)), fps = Number(opt('fps', 30));
const bg = opt('bg', '0,0,0,1').split(',').map(Number);
const [mx, my] = opt('mouse', '0,0').split(',').map(Number);
if (!(count >= 1 && count <= 2e6)) { console.error('--count must be 1..2000000'); process.exit(1); }

const gl = createGL(W, H, { preserveDrawingBuffer: true, antialias: false });
if (!gl) { console.error('Could not create a WebGL context (headless-gl). Is an X display / xvfb available?'); process.exit(5); }
const MODES = { POINTS: gl.POINTS, LINES: gl.LINES, LINE_STRIP: gl.LINE_STRIP, LINE_LOOP: gl.LINE_LOOP,
  TRIANGLES: gl.TRIANGLES, TRI_STRIP: gl.TRIANGLE_STRIP, TRI_FAN: gl.TRIANGLE_FAN };
if (!(mode in MODES)) { console.error('unknown --mode ' + mode + ' (' + Object.keys(MODES).join(' ') + ')'); process.exit(1); }

const noComments = src.replace(/\/\/.*$/gm, '').replace(/\/\*[\s\S]*?\*\//g, '');
const has = (re) => re.test(noComments);
let header = '#ifdef GL_FRAGMENT_PRECISION_HIGH\nprecision highp float;\n#else\nprecision mediump float;\n#endif\n';
for (const [name, decl] of [['vertexId', 'attribute float vertexId;'], ['vertexCount', 'uniform float vertexCount;'],
  ['time', 'uniform float time;'], ['resolution', 'uniform vec2 resolution;'], ['mouse', 'uniform vec2 mouse;'],
  ['background', 'uniform vec4 background;'], ['v_color', 'varying vec4 v_color;']]) {
  if (!has(new RegExp('(attribute|uniform|varying)\\s+\\w+\\s+' + name + '\\b'))) header += decl + '\n';
}
const vsSrc = header + '#line 1\n' + src.replace(/^\s*precision\s+\w+\s+float\s*;\s*$/m, '');
const fsSrc = 'precision mediump float;\nvarying vec4 v_color;\nvoid main(){ gl_FragColor = v_color; }\n';
const glslOut = opt('glsl-out', null);
if (glslOut) fs.writeFileSync(glslOut, vsSrc);

const compile = (type, s, label) => {
  const sh = gl.createShader(type); gl.shaderSource(sh, s); gl.compileShader(sh);
  if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) { console.error(`Compile error (${label}):\n` + gl.getShaderInfoLog(sh)); process.exit(2); }
  return sh;
};
const prog = gl.createProgram();
gl.attachShader(prog, compile(gl.VERTEX_SHADER, vsSrc, path.basename(file)));
gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, fsSrc, 'fixed fragment'));
gl.bindAttribLocation(prog, 0, 'vertexId');
gl.linkProgram(prog);
if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) { console.error('Link error:\n' + gl.getProgramInfoLog(prog)); process.exit(2); }
gl.useProgram(prog);

const ids = new Float32Array(count); for (let i = 0; i < count; i++) ids[i] = i;   // exact in float32 below 2^24
const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
gl.bufferData(gl.ARRAY_BUFFER, ids, gl.STATIC_DRAW);
gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 1, gl.FLOAT, false, 0, 0);
gl.viewport(0, 0, W, H);
gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
const U = (n) => gl.getUniformLocation(prog, n);
gl.uniform1f(U('vertexCount'), count); gl.uniform2f(U('resolution'), W, H);
gl.uniform2f(U('mouse'), mx, my); gl.uniform4f(U('background'), ...bg);

const canvas = createCanvas(W, H); const ctx = canvas.getContext('2d');
const pixels = new Uint8Array(W * H * 4);
const fmt = (p, n) => p.includes('%0') ? p.replace(/%0(\d)d/, (_, d) => String(n).padStart(+d, '0')) : p.replace(/\.png$/, `_${String(n).padStart(4, '0')}.png`);
for (let f = 0; f < frames; f++) {
  gl.clearColor(...bg); gl.clear(gl.COLOR_BUFFER_BIT);
  gl.uniform1f(U('time'), t0 + f / fps);
  gl.drawArrays(MODES[mode], 0, count);
  gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
  const img = ctx.createImageData(W, H);
  for (let y = 0; y < H; y++) img.data.set(pixels.subarray((H - 1 - y) * W * 4, (H - y) * W * 4), y * W * 4);
  for (let i = 3; i < img.data.length; i += 4) img.data[i] = 255;                    // opaque PNG
  ctx.putImageData(img, 0, 0);
  const o = frames === 1 ? out : fmt(out, f + 1);
  fs.mkdirSync(path.dirname(o), { recursive: true });
  fs.writeFileSync(o, canvas.toBuffer('image/png'));
}
const err = gl.getError();
if (err) { console.error('GL error 0x' + err.toString(16)); process.exit(3); }
console.log(`vsa: ${frames} frame(s) ${W}x${H} ${mode} x ${count} vertices t0=${t0} -> ${out}`);
