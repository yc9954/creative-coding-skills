#!/usr/bin/env node
// Headless ShaderToy-style fragment shader renderer (stack.gl headless-gl = WebGL1 / GLSL ES 1.00).
// Usage:
//   node render.mjs shader.frag --out out.png [--size 800x800] [--time 0] [--frames 1] [--fps 30] [--mouse x,y]
//                  [--bufA bufferA.frag] [--image input.png]
// --bufA: ShaderToy-style feedback buffer. bufferA.frag reads its own previous frame as iChannel0;
//   the main shader reads Buffer A's latest output as iChannel0. Buffer A is simulated from frame 0
//   at --fps up to --time (so the feedback has time to develop) and then once per output frame.
//   Buffers are RGBA8 (headless-gl has no float render targets), linear filtering, clamp-to-edge.
// --image: an image file (PNG/JPEG) resized to WxH and bound as iChannel0 of the main shader, with NEAREST
//   filtering and clamp-to-edge, so texture(iChannel0, (fragCoord + offset) / iResolution.xy) reads whole
//   texels (image filters: blur, Kuwahara, edge detection). Row 0 of the file is the top of the picture.
//   Not combined with --bufA.
// Shaders may sample with texture(iChannel0, uv): under ES 1.00 the renderer adds #define texture texture2D.
// The shader may define either
//   void mainImage(out vec4 fragColor, in vec2 fragCoord)   (ShaderToy style, preferred)
// or its own void main() writing gl_FragColor.
// Uniforms provided (declared for you unless the file declares them):
//   vec3 iResolution; float iTime; float iTimeDelta; int iFrame; vec4 iMouse;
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
const { createCanvas, loadImage } = require('@napi-rs/canvas');

const args = process.argv.slice(2);
if (!args.length || args[0].startsWith('-')) {
  console.log('usage: node render.mjs shader.frag --out out.png [--size WxH] [--time T] [--frames N] [--fps F] [--mouse x,y]');
  process.exit(1);
}
const opt = (n, d) => { const i = args.indexOf('--' + n); return i >= 0 ? args[i + 1] : d; };
const file = path.resolve(args[0]);
const out = path.resolve(opt('out', file.replace(/\.(frag|glsl)$/, '') + '.png'));
const [W, H] = opt('size', '800x800').split('x').map(Number);
const t0 = Number(opt('time', 0));
const frames = Number(opt('frames', 1));
const fps = Number(opt('fps', 30));
const [mx, my] = opt('mouse', `${W / 2},${H / 2}`).split(',').map(Number);

function buildFragSrc(srcPath, keepAlpha) {
  let src = fs.readFileSync(srcPath, 'utf8');
  const has = (re) => re.test(src.replace(/\/\/.*$/gm, ''));
  let header = '#ifdef GL_FRAGMENT_PRECISION_HIGH\nprecision highp float;\n#else\nprecision mediump float;\n#endif\n';
  for (const [name, decl] of [['iResolution', 'uniform vec3 iResolution;'], ['iTime', 'uniform float iTime;'],
    ['iTimeDelta', 'uniform float iTimeDelta;'], ['iFrame', 'uniform int iFrame;'], ['iMouse', 'uniform vec4 iMouse;'],
    ['iChannel0', 'uniform sampler2D iChannel0;']]) {
    if (!has(new RegExp('uniform\\s+\\w+\\s+' + name + '\\b'))) header += decl + '\n';
  }
  if (!has(/#\s*define\s+texture\b/)) header += '#define texture texture2D\n';
  src = src.replace(/^\s*precision\s+\w+\s+float\s*;\s*$/m, '');
  let footer = '';
  if (!has(/void\s+main\s*\(/)) {
    if (!has(/void\s+mainImage\s*\(/)) { console.error(srcPath + ': shader needs mainImage() or main()'); process.exit(2); }
    footer = '\nvoid main(){ vec4 c = vec4(0.0,0.0,0.0,1.0); mainImage(c, gl_FragCoord.xy); gl_FragColor = ' + (keepAlpha ? 'c' : 'vec4(c.rgb, 1.0)') + '; }\n';
  }
  return header + '#line 1\n' + src + footer;
}

const gl = createGL(W, H, { preserveDrawingBuffer: true });
if (!gl) { console.error('Could not create a WebGL context (headless-gl). Is an X display / xvfb available?'); process.exit(5); }
const compile = (type, s, label) => {
  const sh = gl.createShader(type); gl.shaderSource(sh, s); gl.compileShader(sh);
  if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) { console.error(`Compile error (${label}):\n` + gl.getShaderInfoLog(sh)); process.exit(2); }
  return sh;
};
const vs = compile(gl.VERTEX_SHADER, 'attribute vec2 p; void main(){ gl_Position = vec4(p,0.0,1.0); }', 'vertex');
function makeProgram(srcPath, keepAlpha = false) {
  const prog = gl.createProgram();
  gl.attachShader(prog, vs);
  gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, buildFragSrc(srcPath, keepAlpha), path.basename(srcPath)));
  gl.bindAttribLocation(prog, 0, 'p');
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) { console.error('Link error:\n' + gl.getProgramInfoLog(prog)); process.exit(2); }
  return prog;
}
const prog = makeProgram(file);
const bufAPath = opt('bufA', null);
const imagePath = opt('image', null);
if (imagePath && bufAPath) { console.error('--image and --bufA cannot be combined'); process.exit(1); }
let imageTex = null;
if (imagePath) {
  const img = await loadImage(fs.readFileSync(path.resolve(imagePath)));
  const c = createCanvas(W, H); const cx = c.getContext('2d');
  cx.imageSmoothingEnabled = true; cx.imageSmoothingQuality = 'high';
  cx.drawImage(img, 0, 0, W, H);
  const d = cx.getImageData(0, 0, W, H).data;
  const flipped = new Uint8Array(W * H * 4);                 // GL row 0 is the bottom
  for (let y = 0; y < H; y++) flipped.set(d.subarray((H - 1 - y) * W * 4, (H - y) * W * 4), y * W * 4);
  imageTex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, imageTex);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, W, H, 0, gl.RGBA, gl.UNSIGNED_BYTE, flipped);
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
}
const progA = bufAPath ? makeProgram(path.resolve(bufAPath), true) : null;
const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1]), gl.STATIC_DRAW);
gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
gl.viewport(0, 0, W, H);
function draw(program, frame, t, channelTex) {
  gl.useProgram(program);
  const U = (n) => gl.getUniformLocation(program, n);
  gl.uniform3f(U('iResolution'), W, H, 1); gl.uniform1f(U('iTime'), t); gl.uniform1f(U('iTimeDelta'), 1 / fps);
  gl.uniform1i(U('iFrame'), frame); gl.uniform4f(U('iMouse'), mx, my, 0, 0);
  if (channelTex) { gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, channelTex); gl.uniform1i(U('iChannel0'), 0); }
  gl.drawArrays(gl.TRIANGLES, 0, 6);
}
// ping-pong targets for Buffer A
const targets = [];
if (progA) for (let i = 0; i < 2; i++) {
  const tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, W, H, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  const fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
  gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
  targets.push({ tex, fb });
}
gl.bindFramebuffer(gl.FRAMEBUFFER, null);
let simFrame = 0, read = 0;
function stepBufferA() {            // render Buffer A once: read targets[read], write the other one
  const write = 1 - read;
  gl.bindFramebuffer(gl.FRAMEBUFFER, targets[write].fb);
  draw(progA, simFrame, simFrame / fps, targets[read].tex);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  read = write; simFrame++;
}
if (progA) { const warm = Math.round(t0 * fps); for (let i = 0; i < warm; i++) stepBufferA(); }

const canvas = createCanvas(W, H); const ctx = canvas.getContext('2d');
const pixels = new Uint8Array(W * H * 4);
const fmt = (p, n) => p.includes('%0') ? p.replace(/%0(\d)d/, (_, d) => String(n).padStart(+d, '0')) : p.replace(/\.png$/, `_${String(n).padStart(4, '0')}.png`);
for (let f = 0; f < frames; f++) {
  const t = t0 + f / fps;
  if (progA) stepBufferA();
  draw(prog, progA ? simFrame - 1 : f, t, progA ? targets[read].tex : imageTex);
  gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
  const img = ctx.createImageData(W, H);
  for (let y = 0; y < H; y++) img.data.set(pixels.subarray((H - 1 - y) * W * 4, (H - y) * W * 4), y * W * 4); // flip Y
  ctx.putImageData(img, 0, 0);
  const file = frames === 1 ? out : fmt(out, f + 1);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, canvas.toBuffer('image/png'));
}
console.log(`rendered ${frames} frame(s) ${W}x${H} t0=${t0}${progA ? ` (Buffer A: ${simFrame} frames simulated)` : ''}${imagePath ? ` (iChannel0: ${path.basename(imagePath)})` : ''} -> ${out}`);
