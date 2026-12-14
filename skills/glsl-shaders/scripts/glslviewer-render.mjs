#!/usr/bin/env node
// Headless stand-in for glslViewer's one-file multipass convention (headless-gl, GLSL ES 1.00).
// It is NOT glslViewer: it lets an agent write and check a glslViewer-style .frag where glslViewer
// itself can't be installed, then run the same file in glslViewer for real.
//
//   node glslviewer-render.mjs sketch.frag --out out.png [--size 600x600] [--time 3] [--frames 1]
//        [--fps 30] [--mouse x,y] [-DNAME[=VALUE] ...]
//
// Follows the glslViewer wiki (UNIFORMS, DEFINES, Multiple render passes and Buffers pages):
//  - uniforms the shader declares are fed: float u_time, float u_delta, int u_frame, vec2 u_resolution,
//    vec2 u_mouse, vec4 u_date (year, month, day, seconds of the day).
//  - declaring `uniform sampler2D u_bufferN;` adds an extra pass of the same source compiled with
//    `#define BUFFER_N`; the main pass (and later passes) read its output as u_bufferN.
//  - declaring `uniform sampler2D u_doubleBufferN;` adds a ping-pong pass compiled with
//    `#define DOUBLE_BUFFER_N` that reads its own previous frame as u_doubleBufferN.
//  - -DNAME adds `#define NAME` like glslViewer's -D flag; GLSLVIEWER is defined (value 1 here).
// Choices the wiki doesn't state, made here and worth knowing when results differ from the real app:
//  - pass order per frame: BUFFER_0..N (ascending), then DOUBLE_BUFFER_0..N, then the main pass;
//    a pass reads double buffers from the previous frame and plain buffers as last written.
//  - buffers are window-sized RGBA8 (headless-gl has no float targets), linear filter, clamp to edge,
//    cleared to transparent black. Feedback is simulated from frame 0 at --fps up to --time.
//  - no #include, no textures from files, no 3D geometry (BACKGROUND / POSTPROCESSING / u_scene).
// On Linux without $DISPLAY the script re-runs itself under `xvfb-run -a`.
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
  console.log('usage: node glslviewer-render.mjs sketch.frag --out out.png [--size WxH] [--time T] [--frames N] [--fps F] [--mouse x,y] [-DNAME]');
  process.exit(1);
}
const opt = (n, d) => { const i = args.indexOf('--' + n); return i >= 0 ? args[i + 1] : d; };
const file = path.resolve(args[0]);
const out = path.resolve(opt('out', file.replace(/\.(frag|glsl|fs)$/, '') + '.png'));
const [W, H] = opt('size', '600x600').split('x').map(Number);
const t0 = Number(opt('time', 0)), frames = Number(opt('frames', 1)), fps = Number(opt('fps', 30));
const [mx, my] = opt('mouse', `${W / 2},${H / 2}`).split(',').map(Number);
const userDefines = args.filter((a) => /^-D\w/.test(a)).map((a) => a.slice(2).split('='))
  .map(([k, v]) => `#define ${k}${v !== undefined ? ' ' + v : ''}\n`).join('');

const raw = fs.readFileSync(file, 'utf8');
const code = raw.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/.*$/gm, '');
const ids = (re) => [...new Set([...code.matchAll(re)].map((m) => Number(m[1])))].sort((a, b) => a - b);
const bufferIds = ids(/uniform\s+sampler2D\s+u_buffer(\d+)\b/g);
const doubleIds = ids(/uniform\s+sampler2D\s+u_doubleBuffer(\d+)\b/g);
if (/#\s*include/.test(code)) { console.error('#include is not supported by this stand-in; inline the file.'); process.exit(2); }

function source(define) {
  const body = raw.replace(/^\s*#\s*version\b.*$/m, '').replace(/^\s*precision\s+\w+\s+float\s*;\s*$/gm, '');
  return '#ifdef GL_FRAGMENT_PRECISION_HIGH\nprecision highp float;\n#else\nprecision mediump float;\n#endif\n'
    + '#define GLSLVIEWER 1\n' + userDefines + (define ? `#define ${define}\n` : '') + '#line 1\n' + body;
}

const gl = createGL(W, H, { preserveDrawingBuffer: true });
if (!gl) { console.error('Could not create a WebGL context (headless-gl).'); process.exit(5); }
const compile = (type, s, label) => {
  const sh = gl.createShader(type); gl.shaderSource(sh, s); gl.compileShader(sh);
  if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) { console.error(`Compile error (${label}):\n` + gl.getShaderInfoLog(sh)); process.exit(2); }
  return sh;
};
const vs = compile(gl.VERTEX_SHADER, 'attribute vec2 p; void main(){ gl_Position = vec4(p,0.0,1.0); }', 'vertex');
function program(define) {
  const prog = gl.createProgram();
  gl.attachShader(prog, vs); gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, source(define), define || 'main pass'));
  gl.bindAttribLocation(prog, 0, 'p'); gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) { console.error('Link error:\n' + gl.getProgramInfoLog(prog)); process.exit(2); }
  return prog;
}
function target() {
  const tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, W, H, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR],
    [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  const fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
  gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
  return { tex, fb };
}
const passes = [
  ...bufferIds.map((n) => ({ kind: 'buffer', n, prog: program(`BUFFER_${n}`), t: [target()] })),
  ...doubleIds.map((n) => ({ kind: 'double', n, prog: program(`DOUBLE_BUFFER_${n}`), t: [target(), target()], read: 0 })),
];
const mainProg = program(null);
gl.bindFramebuffer(gl.FRAMEBUFFER, null);
const vbo = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1]), gl.STATIC_DRAW);
gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
gl.viewport(0, 0, W, H);

const latest = (p) => (p.kind === 'buffer' ? p.t[0].tex : p.t[p.read].tex);
function draw(prog, frame, t) {
  gl.useProgram(prog);
  const U = (n) => gl.getUniformLocation(prog, n);
  gl.uniform1f(U('u_time'), t); gl.uniform1f(U('u_delta'), 1 / fps); gl.uniform1i(U('u_frame'), frame);
  gl.uniform2f(U('u_resolution'), W, H); gl.uniform2f(U('u_mouse'), mx, my);
  gl.uniform4f(U('u_date'), 2026, 12, 14, t);          // fixed date so renders are reproducible
  let unit = 0;
  for (const p of passes) {
    const loc = U(p.kind === 'buffer' ? `u_buffer${p.n}` : `u_doubleBuffer${p.n}`);
    if (!loc) continue;
    gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, latest(p)); gl.uniform1i(loc, unit++);
    gl.uniform2f(U(`${p.kind === 'buffer' ? 'u_buffer' : 'u_doubleBuffer'}${p.n}Resolution`), W, H);
  }
  gl.drawArrays(gl.TRIANGLES, 0, 6);
}
function step(frame, t) {                   // all off-screen passes for one frame
  for (const p of passes) {
    if (p.kind === 'buffer') { gl.bindFramebuffer(gl.FRAMEBUFFER, p.t[0].fb); draw(p.prog, frame, t); continue; }
    const write = 1 - p.read;
    gl.bindFramebuffer(gl.FRAMEBUFFER, p.t[write].fb); draw(p.prog, frame, t);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    p.read = write;                        // later passes this frame see the new double-buffer frame
  }
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
}
let frame = 0;
const warm = passes.length ? Math.round(t0 * fps) : 0;
for (; frame < warm; frame++) step(frame, frame / fps);

const canvas = createCanvas(W, H); const ctx = canvas.getContext('2d');
const px = new Uint8Array(W * H * 4);
const name = (n) => (frames === 1 ? out : out.replace(/\.png$/, `_${String(n).padStart(4, '0')}.png`));
for (let f = 0; f < frames; f++, frame++) {
  const t = passes.length ? frame / fps : t0 + f / fps;
  if (passes.length) step(frame, t);
  draw(mainProg, frame, t);
  gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, px);
  const img = ctx.createImageData(W, H);
  for (let y = 0; y < H; y++) img.data.set(px.subarray((H - 1 - y) * W * 4, (H - y) * W * 4), y * W * 4);
  for (let i = 3; i < img.data.length; i += 4) img.data[i] = 255;   // opaque like a window
  ctx.putImageData(img, 0, 0);
  fs.mkdirSync(path.dirname(name(f + 1)), { recursive: true });
  fs.writeFileSync(name(f + 1), canvas.toBuffer('image/png'));
}
const passList = passes.map((p) => (p.kind === 'buffer' ? `BUFFER_${p.n}` : `DOUBLE_BUFFER_${p.n}`)).join(', ') || 'none';
console.log(`glslViewer-style render ${W}x${H}, extra passes: ${passList}, ${frame} frame(s) simulated -> ${out}`);
