#!/usr/bin/env node
// Render every examples/shaders/*.frag to PNG with headless-gl, using the SAME wrapFragment() the
// React ShaderBackdrop and demo page use. Usage: node render-shaders.mjs <outdir> [--size 480x300] [--time 1.5]
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { ensureDisplay, createContext, readTopDown, savePng } from './gl-util.mjs';
import { wrapFragment, FULLSCREEN_VERTEX } from './.build/lib/shader-wrap.mjs';
ensureDisplay();

const here = path.dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf('--' + n); return i >= 0 ? args[i + 1] : d; };
const out = path.resolve(args[0] && !args[0].startsWith('--') ? args[0] : 'out');
const [W, H] = opt('size', '480x300').split('x').map(Number);
const T = Number(opt('time', 1.5));
const gl = createContext(W, H);
const compile = (type, src, name) => {
  const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(`${name}: ${gl.getShaderInfoLog(s)}`);
  return s;
};
const vs = compile(gl.VERTEX_SHADER, FULLSCREEN_VERTEX, 'vertex');
const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
gl.viewport(0, 0, W, H);

export function renderFrag(file, t, mouse = [W * 0.3, H * 0.6]) {
  const p = gl.createProgram();
  gl.attachShader(p, vs); gl.attachShader(p, compile(gl.FRAGMENT_SHADER, wrapFragment(fs.readFileSync(file, 'utf8')), path.basename(file)));
  gl.bindAttribLocation(p, 0, 'position'); gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  gl.useProgram(p); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  gl.uniform1f(gl.getUniformLocation(p, 'iTime'), t);
  gl.uniform3f(gl.getUniformLocation(p, 'iResolution'), W, H, 1);
  gl.uniform4f(gl.getUniformLocation(p, 'iMouse'), mouse[0], mouse[1], 0, 0);
  gl.drawArrays(gl.TRIANGLES, 0, 3);
  const px = readTopDown(gl, W, H); gl.deleteProgram(p); return px;
}

const dir = path.join(here, '..', 'examples', 'shaders');
const files = fs.readdirSync(dir).filter((f) => f.endsWith('.frag')).sort();
let changed = 0;
for (const f of files) {
  const a = renderFrag(path.join(dir, f), T);
  savePng(a, W, H, path.join(out, 'bg-' + f.replace('.frag', '.png')));
  const b = renderFrag(path.join(dir, f), T + 0.5, [W * 0.7, H * 0.3]);      // later time + moved pointer
  let diff = 0; for (let i = 0; i < a.length; i += 4) if (Math.abs(a[i] - b[i]) + Math.abs(a[i + 1] - b[i + 1]) + Math.abs(a[i + 2] - b[i + 2]) > 6) diff++;
  const pct = (100 * diff / (W * H)).toFixed(1);
  console.log(`  ${f.padEnd(22)} compiled + rendered ${W}x${H} t=${T}; ${pct}% pixels change by t+0.5s`);
  if (diff > 0) changed++; else throw new Error(`${f}: frame does not animate`);
}
console.log(`shaders: ${files.length} fragment shaders rendered, ${changed}/${files.length} animate`);
