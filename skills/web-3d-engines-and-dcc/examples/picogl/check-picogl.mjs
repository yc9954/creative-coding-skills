// Checks for the picogl.js example without a WebGL2 implementation (none exists headless here):
//   1. glslangValidator compiles the four GLSL ES 3.00 shaders (SKIPPED if the tool is missing)
//   2. picogl 0.17.9's own JS runs against a recording WebGL2 stub (scripts/fake-webgl2.mjs), and the
//      recorded calls show: transform-feedback varyings, rasterizer discard around the update, POINTS
//      update draw of N, ping-pong feedback buffers, instanced draw of 6 vertices x N, divisors 1 on the
//      instance attributes, uniform-block bytes in std140 order, and uniform1f for the sim uniforms
//   3. same seed -> identical initial particle data, other seed differs
//   4. a known picogl packing rule: a FLOAT after a FLOAT_VEC3 lands at float offset 4, while GLSL
//      std140 puts it at offset 3 (checked against an independent std140 calculation)
// Nothing is drawn: pixels were never checked here. Exit 1 on failure.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fakeWebGL2 } from '../../scripts/fake-webgl2.mjs';
import { createParticles, UPDATE_VS, UPDATE_FS, RENDER_VS, RENDER_FS } from './picogl-particles.mjs';
const { PicoGL } = await import('../../scripts/node_modules/picogl/build/module/picogl.js');

let fail = 0;
const check = (ok, msg) => { console.log(`${ok ? 'OK  ' : 'FAIL'} ${msg}`); if (!ok) fail = 1; };

// 1. shaders
const glslang = spawnSync('glslangValidator', ['--version'], { encoding: 'utf8' });
if (glslang.status !== 0) console.log('SKIPPED shader compile (glslangValidator not installed)');
else {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'picogl-'));
  for (const [name, src] of [['update.vert', UPDATE_VS], ['update.frag', UPDATE_FS], ['render.vert', RENDER_VS], ['render.frag', RENDER_FS]]) {
    const f = path.join(dir, name); fs.writeFileSync(f, src);
    const r = spawnSync('glslangValidator', [f], { encoding: 'utf8' });
    check(r.status === 0, `glslangValidator ${name} (GLSL ES 3.00)` + (r.status ? '\n' + r.stdout : ''));
  }
  fs.rmSync(dir, { recursive: true, force: true });
}

// 2. recorded calls
const N = 1000, W = 640, H = 480;
const run = async (seed, frames) => {
  const fake = fakeWebGL2(W, H, PicoGL);
  const sim = await createParticles(PicoGL, fake.canvas, { count: N, seed });
  const setupEnd = fake.calls.length;
  for (let f = 0; f < frames; f++) sim.frame(f / 60);
  return { ...fake, sim, setupEnd };
};
const r = await run(7, 3);
const names = (from = 0) => r.calls.slice(from).map((c) => c[0]);
const tfv = [...r.tfVaryings.values()];
check(tfv.length === 1 && tfv[0].join() === 'vPos,vVel', `transform feedback varyings ${JSON.stringify(tfv)}`);
const mode = r.calls.find((c) => c[0] === 'transformFeedbackVaryings')?.[3];
check(mode === PicoGL.SEPARATE_ATTRIBS, 'transform feedback mode SEPARATE_ATTRIBS (picogl default)');

const draws = r.calls.filter((c) => c[0] === 'drawArraysInstanced');
check(draws.length === 6, `6 draws for 3 frames (got ${draws.length})`);
const upd = draws.filter((_, i) => i % 2 === 0), ren = draws.filter((_, i) => i % 2 === 1);
check(upd.every((c) => c[1] === PicoGL.POINTS && c[2] === 0 && c[3] === N && c[4] === 1), `update draws: POINTS, ${N} vertices, 1 instance`);
check(ren.every((c) => c[1] === PicoGL.TRIANGLES && c[2] === 0 && c[3] === 6 && c[4] === N), `render draws: TRIANGLES, 6 vertices, ${N} instances`);

const seq = names(r.setupEnd).filter((n) => /^(enable|disable|beginTransformFeedback|endTransformFeedback|drawArraysInstanced)$/.test(n));
const rd = (n) => r.calls.slice(r.setupEnd).filter((c) => c[0] === n && c[1] === PicoGL.RASTERIZER_DISCARD).length;
check(rd('enable') === 3 && rd('disable') === 3, 'RASTERIZER_DISCARD enabled and disabled once per frame');
check(seq.slice(0, 6).join() === 'enable,beginTransformFeedback,drawArraysInstanced,endTransformFeedback,disable,drawArraysInstanced',
  `frame order: ${seq.slice(0, 6).join(' > ')}`);

const tfBinds = r.calls.slice(r.setupEnd).filter((c) => c[0] === 'bindTransformFeedback' && c[2]).map((c) => c[2].id);
check(new Set(tfBinds).size === 2 && tfBinds[0] !== tfBinds[1] && tfBinds[0] === tfBinds[2], `transform feedback objects alternate per frame (${tfBinds.join(',')})`);

const div = r.calls.filter((c) => c[0] === 'vertexAttribDivisor');
check(div.some((c) => c[1] === 1 && c[2] === 1) && div.some((c) => c[1] === 2 && c[2] === 1) && !div.some((c) => c[1] === 0 && c[2] !== 0),
  `instance divisors: ${[...new Set(div.map((c) => `${c[1]}:${c[2]}`))].join(' ')}`);

const ubUploads = r.calls.filter((c) => c[0] === 'bufferSubData' && c[1] === PicoGL.UNIFORM_BUFFER);
const last = ubUploads.at(-1);
const want = [0.25, 0.45, 0.9, 0.35, W, H, 0.006, 2 / 60];
check(last && last[2] === 0 && last[3].length === 8 && want.every((v, i) => Math.abs(last[3][i] - Math.fround(v)) < 1e-7),
  `uniform block upload (32 bytes, std140 order tint|resolution|pointSize|time): ${last ? [...last[3]].map((v) => +v.toFixed(4)).join(', ') : 'none'}`);
check(r.calls.some((c) => c[0] === 'bindBufferBase' && c[1] === PicoGL.UNIFORM_BUFFER && c[2] === 0), 'uniform buffer bound at base 0');
check(r.calls.some((c) => c[0] === 'uniformBlockBinding' && c[3] === 0), 'block "Frame" bound to binding 0');
const u1f = r.calls.filter((c) => c[0] === 'uniform1f').map((c) => c[1].name);
check(u1f.includes('uTime') && u1f.includes('uDt'), `plain uniforms set with uniform1f: ${[...new Set(u1f)].join(', ')}`);

// 3. determinism of the seeded initial data
const initial = (calls) => calls.find((c) => c[0] === 'bufferData' && ArrayBuffer.isView(c[2]) && c[2].length === N * 2)?.[2];
const a = initial(r.calls), b = initial((await run(7, 0)).calls), c = initial((await run(8, 0)).calls);
check(a && b && Buffer.compare(Buffer.from(a.buffer), Buffer.from(b.buffer)) === 0, 'seed 7 twice: identical initial positions');
check(a && c && Buffer.compare(Buffer.from(a.buffer), Buffer.from(c.buffer)) !== 0, 'seed 8: different initial positions');

// 4. picogl's packing vs GLSL std140 for vec3 followed by float
const std140 = (types) => {   // offsets in floats; only scalar/vec2/vec3/vec4 here
  let o = 0; return types.map((t) => { const [size, align] = { f: [1, 1], v2: [2, 2], v3: [3, 4], v4: [4, 4] }[t]; o = Math.ceil(o / align) * align; const at = o; o += size; return at; });
};
const fake = fakeWebGL2(4, 4, PicoGL);
const ub = PicoGL.createApp(fake.canvas).createUniformBuffer([PicoGL.FLOAT_VEC3, PicoGL.FLOAT]);
const ref = std140(['v3', 'f']);
check(ub.offsets[1] === 4 && ref[1] === 3,
  `vec3 then float: picogl puts the float at ${ub.offsets[1]}, std140 at ${ref[1]} (known mismatch: use vec4 or put floats first)`);
const ours = PicoGL.createApp(fakeWebGL2(4, 4, PicoGL).canvas).createUniformBuffer([PicoGL.FLOAT_VEC4, PicoGL.FLOAT_VEC2, PicoGL.FLOAT, PicoGL.FLOAT]);
check(ours.offsets.join() === std140(['v4', 'v2', 'f', 'f']).join(), `example layout matches std140: ${ours.offsets.join(',')}`);

console.log('SKIPPED pixels (needs a browser with WebGL2; open examples/picogl/index.html)');
console.log(fail ? 'picogl: FAILED' : 'picogl: all checks passed');
process.exit(fail);
