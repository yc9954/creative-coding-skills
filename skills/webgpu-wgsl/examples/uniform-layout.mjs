// Verifies WGSL uniform layout rules three ways: (1) wgsl_reflect's computed offsets, (2) Tint/Dawn
// executing the shader on data packed with those offsets, (3) a naive tightly-packed Float32Array
// that must FAIL (the classic vec3 padding bug). Usage: node uniform-layout.mjs
import { ensureEnv, getDevice, shader, readBuffer, reflectWGSL } from '../scripts/gpu.mjs';
import fs from 'node:fs';
ensureEnv();
const code = fs.readFileSync(new URL('./uniform-layout.wgsl', import.meta.url), 'utf8');

const expected = { a: 0, b: 12, c: 16, d: 32, m: 48, e: 96, f: 128 };
const u = (await reflectWGSL(code)).uniforms[0];
const got = Object.fromEntries(u.members.map((m) => [m.name, m.offset]));
const okReflect = JSON.stringify(got) === JSON.stringify(expected) && u.size === 144;
console.log(`wgsl_reflect offsets ${JSON.stringify(got)} size=${u.size} -> ${okReflect ? 'OK' : 'MISMATCH'}`);

// Values chosen so every field is distinct.
const vals = { a: [1, 2, 3], b: 4, c: [5, 6], d: [7, 8, 9], m: [[10, 11, 12], [13, 14, 15], [16, 17, 18]], e: [[19, 0, 0, 20], [21, 0, 0, 22]], f: 23 };
const want = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 1234];
function packCorrect() {
  const f = new Float32Array(144 / 4);              // offsets / 4 = float index
  f.set(vals.a, 0); f[3] = vals.b; f.set(vals.c, 4); f.set(vals.d, 8);
  vals.m.forEach((col, i) => f.set(col, 12 + i * 4)); // each mat3 column padded to 4 floats
  f.set(vals.e[0], 24); f.set(vals.e[1], 28); f[32] = vals.f;
  return f;
}
function packNaive() {                              // what people write first: no padding at all
  const flat = [...vals.a, vals.b, ...vals.c, ...vals.d, ...vals.m.flat(), ...vals.e.flat(), vals.f];
  const f = new Float32Array(144 / 4); f.set(flat); return f;
}

const g = await getDevice();
if (!g) { console.log('SKIPPED uniform-layout execution (no WebGPU adapter)'); process.exit(okReflect ? 0 : 1); }
const { device } = g;
const module = await shader(device, code, 'uniform-layout.wgsl');
const pipe = device.createComputePipeline({ layout: 'auto', compute: { module, entryPoint: 'main' } });
async function run(data, pp = pipe) {
  const ub = device.createBuffer({ size: 144, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
  const ob = device.createBuffer({ size: 24 * 4, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
  device.queue.writeBuffer(ub, 0, data);
  const bg = device.createBindGroup({ layout: pp.getBindGroupLayout(0), entries: [
    { binding: 0, resource: { buffer: ub } }, { binding: 1, resource: { buffer: ob } }] });
  const enc = device.createCommandEncoder(); const pass = enc.beginComputePass();
  pass.setPipeline(pp); pass.setBindGroup(0, bg); pass.dispatchWorkgroups(1); pass.end();
  device.queue.submit([enc.finish()]);
  return Array.from(new Float32Array(await readBuffer(device, ob)));
}
const correct = await run(packCorrect());
const naive = await run(packNaive());
const okRun = JSON.stringify(correct) === JSON.stringify(want);
const naiveWrong = want.filter((v, i) => naive[i] !== v).length;
console.log(`GPU readback with padded packing: ${okRun ? 'OK (all 24 values match)' : 'MISMATCH ' + correct}`);
console.log(`GPU readback with naive packing: ${naiveWrong} of 24 values wrong (expected > 0)`);
// array<f32, N> in a uniform buffer: an error under the original WGSL rules (stride must be 16); legal
// with stride 4 where the 'uniform_buffer_standard_layout' language extension is implemented.
const std = g.gpu.wgslLanguageFeatures?.has('uniform_buffer_standard_layout');
let stdOk = true;
try {
  const m = await shader(device, `struct S { a: array<f32, 4>, b: f32 }
@group(0) @binding(0) var<uniform> s: S; @group(0) @binding(1) var<storage, read_write> o: array<f32, 24>;
@compute @workgroup_size(1) fn main() { o[0] = s.a[1]; o[1] = s.b; o[23] = 1234.0; }`, 'std-layout');
  const p2 = device.createComputePipeline({ layout: 'auto', compute: { module: m, entryPoint: 'main' } });
  const r = await run(new Float32Array([...Array(36).keys()]), p2);
  stdOk = std && r[0] === 1 && r[1] === 4;           // tight packing: a[1] at byte 4, b at byte 16
  console.log(`array<f32,4> in uniform: accepted, a[1] read from float index ${r[0]}, b from ${r[1]} (standard layout ${std ? 'advertised' : 'NOT advertised'})`);
} catch (e) {
  stdOk = !std;                                       // rejection is correct when the extension is absent
  console.log(`array<f32,4> in uniform: rejected (${e.message.split('\n')[0].slice(0, 90)}...)`);
}
console.log(`adapter: ${g.label}`);
device.destroy();
process.exit(okReflect && okRun && naiveWrong > 0 && stdOk ? 0 : 1);
