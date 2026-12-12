// Flow-field particles + atomic density splatting. Exactness test: one splat-only pass into a cleared
// density buffer must equal the CPU histogram of the read-back particle positions (integer, exact).
// Usage: node particles.mjs [--out particles.png] [--n 20000] [--frames 120]
import { ensureEnv, getDevice, shader, checked, readBuffer, readTextureRGBA8, writePNG, opt, rng } from '../scripts/gpu.mjs';
import fs from 'node:fs';
ensureEnv();
const W = 512, H = 512, N = Number(opt('n', 20000)), FRAMES = Number(opt('frames', 120));
const out = opt('out', 'particles.png');
const g = await getDevice();
if (!g) { console.log('SKIPPED particles (no WebGPU adapter)'); process.exit(4); }
const { device } = g;
const module = await shader(device, fs.readFileSync(new URL('./particles.wgsl', import.meta.url), 'utf8'), 'particles.wgsl');

const rand = rng(5);
const init = new Float32Array(N * 2).map((_, i) => rand() * (i % 2 ? H : W));
const S = GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST;
const parts = device.createBuffer({ size: init.byteLength, usage: S });
device.queue.writeBuffer(parts, 0, init);
const trail = device.createBuffer({ size: W * H * 4, usage: S });       // new buffers are zero-filled
const test = device.createBuffer({ size: W * H * 4, usage: S });
const ubuf = device.createBuffer({ size: 16, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
const ub = new ArrayBuffer(16); new Uint32Array(ub, 0, 3).set([W, H, 0]); new Float32Array(ub, 12, 1)[0] = 0.08;
device.queue.writeBuffer(ubuf, 0, ub);
const view = device.createTexture({ size: [W, H], format: 'rgba8unorm', usage: GPUTextureUsage.STORAGE_BINDING | GPUTextureUsage.COPY_SRC });

const pipe = await checked(device, 'pipelines', () => Object.fromEntries(['advect', 'splat', 'tonemap']
  .map((e) => [e, device.createComputePipeline({ layout: 'auto', compute: { module, entryPoint: e } })])));
const bg = (p, dens, withView) => device.createBindGroup({ layout: p.getBindGroupLayout(0), entries: [
  { binding: 0, resource: { buffer: ubuf } },
  ...(withView ? [] : [{ binding: 1, resource: { buffer: parts } }]),
  { binding: 2, resource: { buffer: dens } },
  ...(withView ? [{ binding: 3, resource: view.createView() }] : [])] });
const dispatch = (enc, p, b, x, y = 1) => { const ps = enc.beginComputePass(); ps.setPipeline(p); ps.setBindGroup(0, b); ps.dispatchWorkgroups(x, y); ps.end(); };

let enc = device.createCommandEncoder();
const advBG = bg(pipe.advect, trail, false);
for (let f = 0; f < FRAMES; f++) dispatch(enc, pipe.advect, advBG, Math.ceil(N / 64));
dispatch(enc, pipe.splat, bg(pipe.splat, test, false), Math.ceil(N / 64));
dispatch(enc, pipe.tonemap, bg(pipe.tonemap, trail, true), W / 8, H / 8);
device.queue.submit([enc.finish()]);

const pos = new Float32Array(await readBuffer(device, parts));
const dens = new Uint32Array(await readBuffer(device, test));
const hist = new Uint32Array(W * H);
for (let i = 0; i < N; i++) hist[Math.floor(pos[i * 2 + 1]) * W + Math.floor(pos[i * 2])]++;
const diff = hist.reduce((a, v, i) => a + (v !== dens[i]), 0);
const total = dens.reduce((a, v) => a + v, 0);
const trailTotal = new Uint32Array(await readBuffer(device, trail)).reduce((a, v) => a + v, 0);
console.log(`particles n=${N}: splat histogram GPU vs CPU differing pixels = ${diff}, total = ${total} (want ${N}), trail hits = ${trailTotal} (want ${N * FRAMES})`);
writePNG(out, W, H, await readTextureRGBA8(device, view, W, H));
console.log(`wrote ${out} after ${FRAMES} frames via ${g.label}`);
device.destroy();
process.exit(diff === 0 && total === N && trailTotal === N * FRAMES ? 0 : 1);
