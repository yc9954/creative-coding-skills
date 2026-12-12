#!/usr/bin/env node
// Executes the behaviour claims in references/wgsl-vs-glsl.md on the GPU (not just compiles them):
// float % truncates, int % truncates, select(false, true, cond), step(edge, x), atan2, inverseSqrt, while.
import { ensureEnv, getDevice, shader, readBuffer } from './gpu.mjs';
ensureEnv();
const g = await getDevice();
if (!g) { console.log('SKIPPED semantics check (no WebGPU adapter)'); process.exit(0); }
const { device } = g;
const cases = [
  ['-1.5 % 1.0 (truncating, GLSL mod gives 0.5)', 'var a = -1.5; var b = 1.0; o[0] = a % b;', -0.5],
  ['-7 % 3 on i32', 'var i = -7; var j = 3; o[1] = f32(i % j);', -1],
  ['select(10, 20, true) -> true value is 2nd arg', 'o[2] = select(10.0, 20.0, true);', 20],
  ['step(0.5, 0.7)', 'o[3] = step(0.5, 0.7);', 1],
  ['atan2(1, 0)', 'o[4] = atan2(1.0, 0.0);', Math.fround(Math.PI / 2)],
  ['inverseSqrt(4)', 'o[5] = inverseSqrt(4.0);', 0.5],
  ['while loop', 'var k = 0; while (k < 3) { k++; } o[6] = f32(k);', 3],
];
const code = `@group(0) @binding(0) var<storage, read_write> o: array<f32, ${cases.length}>;
@compute @workgroup_size(1) fn main() { ${cases.map((c) => c[1]).join('\n')} }`;
const module = await shader(device, code, 'semantics');
const pipe = device.createComputePipeline({ layout: 'auto', compute: { module, entryPoint: 'main' } });
const ob = device.createBuffer({ size: cases.length * 4, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
const bg = device.createBindGroup({ layout: pipe.getBindGroupLayout(0), entries: [{ binding: 0, resource: { buffer: ob } }] });
const enc = device.createCommandEncoder(); const p = enc.beginComputePass();
p.setPipeline(pipe); p.setBindGroup(0, bg); p.dispatchWorkgroups(1); p.end(); device.queue.submit([enc.finish()]);
const r = new Float32Array(await readBuffer(device, ob));
let bad = 0;
cases.forEach(([name, , want], i) => { const ok = Math.abs(r[i] - want) < 1e-6; bad += !ok; console.log(`${ok ? 'OK  ' : 'FAIL'} ${name} = ${r[i]}`); });
device.destroy();
process.exit(bad ? 1 : 0);
