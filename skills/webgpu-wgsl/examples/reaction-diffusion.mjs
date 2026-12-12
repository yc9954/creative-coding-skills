// Gray-Scott on storage textures; checks the GPU against a float32 CPU reference after --check steps,
// then keeps simulating and writes a PNG. Usage: node reaction-diffusion.mjs [--out rd.png] [--size 256]
//   [--check 200] [--steps 3000]
import { ensureEnv, getDevice, shader, checked, readTextureRGBA8, writePNG, opt, rng } from '../scripts/gpu.mjs';
import fs from 'node:fs';
ensureEnv();
const N = Number(opt('size', 256)), CHECK = Number(opt('check', 200)), STEPS = Number(opt('steps', 3000));
const out = opt('out', 'reaction-diffusion.png');
const P = { feed: 0.055, kill: 0.062, dA: 1.0, dB: 0.5 };
const g = await getDevice();
if (!g) { console.log('SKIPPED reaction-diffusion (no WebGPU adapter)'); process.exit(4); }
const { device } = g;
const module = await shader(device, fs.readFileSync(new URL('./reaction-diffusion.wgsl', import.meta.url), 'utf8'), 'reaction-diffusion.wgsl');

const init = new Float32Array(N * N * 4);
for (let i = 0; i < N * N; i++) { init[i * 4] = 1; init[i * 4 + 3] = 1; }
const rand = rng(3);
for (let k = 0; k < 12; k++) {                     // seed B in a few random squares
  const cx = Math.floor(rand() * N), cy = Math.floor(rand() * N), r = 3 + Math.floor(rand() * 6);
  for (let y = cy - r; y <= cy + r; y++) for (let x = cx - r; x <= cx + r; x++) init[(((y + N) % N) * N + ((x + N) % N)) * 4 + 1] = 1;
}
const usage = GPUTextureUsage.TEXTURE_BINDING | GPUTextureUsage.STORAGE_BINDING | GPUTextureUsage.COPY_DST | GPUTextureUsage.COPY_SRC;
const tex = [0, 1].map(() => device.createTexture({ size: [N, N], format: 'rgba32float', usage }));
device.queue.writeTexture({ texture: tex[0] }, init, { bytesPerRow: N * 16 }, [N, N]);
const view = device.createTexture({ size: [N, N], format: 'rgba8unorm', usage: GPUTextureUsage.STORAGE_BINDING | GPUTextureUsage.COPY_SRC });

const [stepP, colorP] = await checked(device, 'pipelines', () => ['step', 'colorize'].map((entryPoint) =>
  device.createComputePipeline({ layout: 'auto', compute: { module, entryPoint, constants: P } })));
const stepBG = [0, 1].map((i) => device.createBindGroup({ layout: stepP.getBindGroupLayout(0), entries: [
  { binding: 0, resource: tex[i].createView() }, { binding: 1, resource: tex[1 - i].createView() }] }));
const wg = Math.ceil(N / 8);
let cur = 0;
function run(steps) {
  const enc = device.createCommandEncoder();
  for (let s = 0; s < steps; s++) {
    const pass = enc.beginComputePass();
    pass.setPipeline(stepP); pass.setBindGroup(0, stepBG[cur]); pass.dispatchWorkgroups(wg, wg); pass.end();
    cur = 1 - cur;
  }
  device.queue.submit([enc.finish()]);
}
async function readState() {                       // rgba32float: N*16 bytes per row (multiple of 256 for N % 16 == 0)
  const buf = device.createBuffer({ size: N * N * 16, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
  const enc = device.createCommandEncoder();
  enc.copyTextureToBuffer({ texture: tex[cur] }, { buffer: buf, bytesPerRow: N * 16 }, [N, N]);
  device.queue.submit([enc.finish()]);
  await buf.mapAsync(GPUMapMode.READ);
  const f = new Float32Array(buf.getMappedRange().slice(0)); buf.unmap(); return f;
}
function cpuStep(s) {                              // same formula and operation order, rounded to float32
  const f = Math.fround, o = new Float32Array(s.length);
  const at = (x, y, c) => s[(((y + N) % N) * N + ((x + N) % N)) * 4 + c];
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const v = [0, 1].map((c) => {
      const e = f(f(f(at(x + 1, y, c) + at(x - 1, y, c)) + at(x, y + 1, c)) + at(x, y - 1, c));
      const k = f(f(f(at(x + 1, y + 1, c) + at(x - 1, y + 1, c)) + at(x + 1, y - 1, c)) + at(x - 1, y - 1, c));
      return f(f(f(f(0.2) * e) + f(f(0.05) * k)) - at(x, y, c));
    });
    const A = at(x, y, 0), B = at(x, y, 1), abb = f(f(A * B) * B);
    const a = f(A + f(f(f(f(P.dA) * v[0]) - abb) + f(f(P.feed) * f(1 - A))));
    const b = f(B + f(f(f(f(P.dB) * v[1]) + abb) - f(f(f(P.kill) + f(P.feed)) * B)));
    const i = (y * N + x) * 4;
    o[i] = Math.min(1, Math.max(0, a)); o[i + 1] = Math.min(1, Math.max(0, b)); o[i + 3] = 1;
  }
  return o;
}
run(CHECK);
const gpu = await readState();
let ref = init; for (let s = 0; s < CHECK; s++) ref = cpuStep(ref);
let maxErr = 0; for (let i = 0; i < gpu.length; i++) maxErr = Math.max(maxErr, Math.abs(gpu[i] - ref[i]));
let massB = 0; for (let i = 1; i < gpu.length; i += 4) massB += gpu[i];
console.log(`reaction-diffusion ${N}x${N}: after ${CHECK} steps max |GPU-CPU| = ${maxErr.toExponential(2)}, sum(B) = ${massB.toFixed(1)}`);
run(STEPS - CHECK);
const cbg = device.createBindGroup({ layout: colorP.getBindGroupLayout(0), entries: [
  { binding: 0, resource: tex[cur].createView() }, { binding: 2, resource: view.createView() }] });
const enc = device.createCommandEncoder(); const pass = enc.beginComputePass();
pass.setPipeline(colorP); pass.setBindGroup(0, cbg); pass.dispatchWorkgroups(wg, wg); pass.end();
device.queue.submit([enc.finish()]);
writePNG(out, N, N, await readTextureRGBA8(device, view, N, N));
console.log(`wrote ${out} after ${STEPS} steps via ${g.label}`);
device.destroy();
process.exit(maxErr < 1e-4 && massB > 1 ? 0 : 1);
