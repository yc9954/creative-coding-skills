#!/usr/bin/env node
// Mount the React ShaderBackdrop (OGL) in jsdom with a real WebGL1 context from headless-gl, render a
// still (fixedTime) and compare its pixels with a direct GL render of the same shader. Then check the
// animated path (frames change), the reduced-motion path (no rAF loop) and cleanup (canvas removed).
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { ensureDisplay, createContext, readTopDown, savePng } from './gl-util.mjs';
import { setupDom } from './dom-env.mjs';
ensureDisplay();

const here = path.dirname(fileURLToPath(import.meta.url));
const out = process.argv[2] ? path.resolve(process.argv[2]) : null;
const W = 320, H = 200;
const env = setupDom();
const w = env.window;
w.devicePixelRatio = 1;
for (const k of ['clientWidth', 'clientHeight']) Object.defineProperty(w.HTMLElement.prototype, k, { get: () => (k === 'clientWidth' ? W : H), configurable: true });
const gl = createContext(W, H);
let contexts = 0;
w.HTMLCanvasElement.prototype.getContext = function (type) {
  if (type !== 'webgl' && type !== 'experimental-webgl') return null;    // no WebGL2 -> OGL falls back to WebGL1
  contexts++; Object.defineProperty(gl, 'canvas', { value: this, configurable: true }); return gl;
};
const React = await import('react');
const { createRoot } = await import('react-dom/client');
const { wrapFragment, FULLSCREEN_VERTEX } = await import('./.build/lib/shader-wrap.mjs');
const ShaderBackdrop = (await import('./.build/react/shader-backdrop.mjs')).default;
const frag = fs.readFileSync(path.join(here, '..', 'examples', 'shaders', 'plasma.frag'), 'utf8');

async function mount(props) {
  const host = w.document.createElement('div'); w.document.body.appendChild(host);
  const root = createRoot(host);
  await React.act(async () => root.render(React.createElement(ShaderBackdrop, props)));
  return { host, unmount: async () => React.act(async () => root.unmount()) };
}

// 1. still frame through OGL vs direct GL
const m = await mount({ fragment: frag, fixedTime: 1.5, maxDpr: 1 });
assert.ok(m.host.querySelector('canvas'), 'canvas appended on the client');
const viaOgl = readTopDown(gl, W, H);
// direct render, same wrapper
const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); return o; };
const p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, FULLSCREEN_VERTEX)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, wrapFragment(frag)));
gl.bindAttribLocation(p, 0, 'position'); gl.linkProgram(p); gl.useProgram(p);
const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); gl.viewport(0, 0, W, H);
gl.uniform1f(gl.getUniformLocation(p, 'iTime'), 1.5); gl.uniform3f(gl.getUniformLocation(p, 'iResolution'), W, H, 1); gl.uniform4f(gl.getUniformLocation(p, 'iMouse'), 0, 0, 0, 0);
gl.drawArrays(gl.TRIANGLES, 0, 3);
const direct = readTopDown(gl, W, H);
let maxDiff = 0; for (let i = 0; i < direct.length; i++) maxDiff = Math.max(maxDiff, Math.abs(direct[i] - viaOgl[i]));
console.log(`  ogl: ShaderBackdrop still (plasma, t=1.5, ${W}x${H}) vs direct GL render: max channel diff = ${maxDiff}`);
assert.ok(maxDiff <= 1, 'OGL path renders the same image');
if (out) savePng(viaOgl, W, H, path.join(out, 'ogl-shader-backdrop.png'));
await m.unmount();
assert.equal(w.document.querySelectorAll('canvas').length, 0, 'cleanup removed the canvas');

// 2. animated: the rAF loop advances iTime with the frame clock
const a = await mount({ fragment: frag, maxDpr: 1 });
await React.act(async () => env.frames(1)); const f1 = readTopDown(gl, W, H);
await React.act(async () => env.frames(30)); const f31 = readTopDown(gl, W, H);
let moved = 0; for (let i = 0; i < f1.length; i += 4) if (f1[i] !== f31[i]) moved++;
console.log(`  ogl: animated loop, ${(100 * moved / (W * H)).toFixed(1)}% of pixels changed between frame 1 and 31`);
assert.ok(moved > W * H * 0.1);
// off-screen: IntersectionObserver reports not visible -> loop stops (no new frames rendered)
await React.act(async () => env.intersect(false)); await React.act(async () => env.frames(2));
const off1 = readTopDown(gl, W, H); await React.act(async () => env.frames(20)); const off2 = readTopDown(gl, W, H);
assert.ok(Buffer.compare(Buffer.from(off1), Buffer.from(off2)) === 0, 'paused while off-screen');
await a.unmount();

// 3. reduced motion: one still, no loop
env.mq.reduce = true;
const r = await mount({ fragment: frag, maxDpr: 1 });
const s1 = readTopDown(gl, W, H); await React.act(async () => env.frames(30)); const s2 = readTopDown(gl, W, H);
assert.ok(Buffer.compare(Buffer.from(s1), Buffer.from(s2)) === 0, 'reduced motion renders a still');
await r.unmount();
console.log(`  ogl: off-screen pause OK, reduced-motion still OK, ${contexts} WebGL contexts requested, canvases left in DOM: ${w.document.querySelectorAll('canvas').length}`);
console.log('ogl: PASSED');
process.exit(0);
