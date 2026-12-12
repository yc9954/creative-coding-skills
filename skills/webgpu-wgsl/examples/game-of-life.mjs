// Runs Game of Life on the GPU and checks every step against a CPU reference (exact, integer).
// Usage: node game-of-life.mjs [--out life.png] [--size 128] [--steps 64] [--dump dir]
// --dump writes life_init.u32 / life_final.u32 (little-endian u32, row-major) for the numpy check.
import { ensureEnv, getDevice, shader, checked, readBuffer, readTextureRGBA8, writePNG, opt, rng } from '../scripts/gpu.mjs';
import fs from 'node:fs';
import path from 'node:path';
ensureEnv();
const N = Number(opt('size', 128)), STEPS = Number(opt('steps', 64)), SCALE = 4, out = opt('out', 'life.png');
const g = await getDevice();
if (!g) { console.log('SKIPPED game-of-life (no WebGPU adapter)'); process.exit(4); }
const { device } = g;
const module = await shader(device, fs.readFileSync(new URL('./game-of-life.wgsl', import.meta.url), 'utf8'), 'game-of-life.wgsl');

const rand = rng(42);
const init = new Uint32Array(N * N).map(() => (rand() < 0.3 ? 1 : 0));
const usage = GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST | GPUBufferUsage.COPY_SRC;
const cells = [0, 1].map(() => device.createBuffer({ size: init.byteLength, usage }));
device.queue.writeBuffer(cells[0], 0, init);
const ubuf = device.createBuffer({ size: 8, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
device.queue.writeBuffer(ubuf, 0, new Uint32Array([N, N]));
const tex = device.createTexture({ size: [N * SCALE, N * SCALE], format: 'rgba8unorm', usage: GPUTextureUsage.STORAGE_BINDING | GPUTextureUsage.COPY_SRC });

const [stepPipe, drawPipe] = await checked(device, 'pipelines', () => ['step', 'draw'].map((entryPoint) =>
  device.createComputePipeline({ layout: 'auto', compute: { module, entryPoint } })));
// Two bind groups: A->B and B->A. 'auto' layouts only contain bindings the entry point uses.
const stepBG = [0, 1].map((i) => device.createBindGroup({ layout: stepPipe.getBindGroupLayout(0), entries: [
  { binding: 0, resource: { buffer: ubuf } }, { binding: 1, resource: { buffer: cells[i] } }, { binding: 2, resource: { buffer: cells[1 - i] } }] }));

const enc = device.createCommandEncoder();
for (let s = 0; s < STEPS; s++) {                 // passes in one encoder run in order
  const pass = enc.beginComputePass();
  pass.setPipeline(stepPipe); pass.setBindGroup(0, stepBG[s % 2]);
  pass.dispatchWorkgroups(Math.ceil(N / 8), Math.ceil(N / 8)); pass.end();
}
const final = cells[STEPS % 2];
const drawBG = device.createBindGroup({ layout: drawPipe.getBindGroupLayout(0), entries: [
  { binding: 0, resource: { buffer: ubuf } }, { binding: 1, resource: { buffer: final } }, { binding: 3, resource: tex.createView() }] });
const pass = enc.beginComputePass();
pass.setPipeline(drawPipe); pass.setBindGroup(0, drawBG);
pass.dispatchWorkgroups(Math.ceil(N * SCALE / 8), Math.ceil(N * SCALE / 8)); pass.end();
device.queue.submit([enc.finish()]);
const gpu = new Uint32Array(await readBuffer(device, final));

function cpuStep(a) {
  const b = new Uint32Array(N * N);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    let n = 0;
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++)
      if (dx || dy) n += a[((y + dy + N) % N) * N + ((x + dx + N) % N)];
    b[y * N + x] = n === 3 || (a[y * N + x] && n === 2) ? 1 : 0;
  }
  return b;
}
let ref = init; for (let s = 0; s < STEPS; s++) ref = cpuStep(ref);
const diff = gpu.reduce((acc, v, i) => acc + (v !== ref[i]), 0);
const alive = gpu.reduce((a, v) => a + v, 0);
console.log(`life ${N}x${N}, ${STEPS} steps: GPU vs CPU differing cells = ${diff}, alive = ${alive}`);
writePNG(out, N * SCALE, N * SCALE, await readTextureRGBA8(device, tex, N * SCALE, N * SCALE));
const dump = opt('dump', null);
if (dump) {
  fs.mkdirSync(dump, { recursive: true });
  fs.writeFileSync(path.join(dump, 'life_init.u32'), Buffer.from(init.buffer));
  fs.writeFileSync(path.join(dump, 'life_final.u32'), Buffer.from(gpu.buffer));
  fs.writeFileSync(path.join(dump, 'life_meta.txt'), `${N} ${STEPS}\n`);
}
console.log(`wrote ${out} via ${g.label}`);
device.destroy();
process.exit(diff === 0 && alive > 0 ? 0 : 1);
