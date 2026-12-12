// Boids: GPU compute + instanced render. Checks positions against a float32 CPU reference after --check
// steps, then renders the last 10 steps as fading trails. Usage: node boids.mjs [--out boids.png] [--n 1024]
import { ensureEnv, getDevice, shader, checked, readBuffer, readTextureRGBA8, writePNG, opt, rng } from '../scripts/gpu.mjs';
import fs from 'node:fs';
ensureEnv();
const N = Number(opt('n', 1024)), CHECK = Number(opt('check', 10)), STEPS = Number(opt('steps', 1500)), S = 640;
const out = opt('out', 'boids.png');
const sim = { dt: 0.04, cohesionDist: 0.1, separationDist: 0.025, alignDist: 0.025, cohesionScale: 0.02, separationScale: 0.05, alignScale: 0.005 };
const g = await getDevice();
if (!g) { console.log('SKIPPED boids (no WebGPU adapter)'); process.exit(4); }
const { device } = g;
const module = await shader(device, fs.readFileSync(new URL('./boids.wgsl', import.meta.url), 'utf8'), 'boids.wgsl');

const rand = rng(11);
const init = new Float32Array(N * 4).map((_, i) => (i % 4 < 2 ? rand() * 2 - 1 : (rand() * 2 - 1) * 0.1));
const pbuf = [0, 1].map(() => device.createBuffer({ size: init.byteLength,
  usage: GPUBufferUsage.STORAGE | GPUBufferUsage.VERTEX | GPUBufferUsage.COPY_DST | GPUBufferUsage.COPY_SRC }));
device.queue.writeBuffer(pbuf[0], 0, init);
const ubuf = device.createBuffer({ size: 32, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
const setUniforms = (fade) => device.queue.writeBuffer(ubuf, 0, new Float32Array([...Object.values(sim), fade]));
setUniforms(1);
const tri = device.createBuffer({ size: 24, usage: GPUBufferUsage.VERTEX | GPUBufferUsage.COPY_DST });
device.queue.writeBuffer(tri, 0, new Float32Array([-0.008, -0.016, 0.008, -0.016, 0.0, 0.016]));

const cp = await checked(device, 'compute pipeline', () => device.createComputePipeline({ layout: 'auto', compute: { module, entryPoint: 'update' } }));
const rp = await checked(device, 'render pipeline', () => device.createRenderPipeline({ layout: 'auto',
  vertex: { module, entryPoint: 'vs', buffers: [
    { arrayStride: 16, stepMode: 'instance', attributes: [{ shaderLocation: 0, offset: 0, format: 'float32x2' }, { shaderLocation: 1, offset: 8, format: 'float32x2' }] },
    { arrayStride: 8, stepMode: 'vertex', attributes: [{ shaderLocation: 2, offset: 0, format: 'float32x2' }] }] },
  fragment: { module, entryPoint: 'fs', targets: [{ format: 'rgba8unorm',
    blend: { color: { srcFactor: 'one', dstFactor: 'one-minus-src-alpha' }, alpha: { srcFactor: 'one', dstFactor: 'one-minus-src-alpha' } } }] } }));
const cbg = [0, 1].map((i) => device.createBindGroup({ layout: cp.getBindGroupLayout(0), entries: [
  { binding: 0, resource: { buffer: ubuf } }, { binding: 1, resource: { buffer: pbuf[i] } }, { binding: 2, resource: { buffer: pbuf[1 - i] } }] }));
const rbg = device.createBindGroup({ layout: rp.getBindGroupLayout(0), entries: [{ binding: 0, resource: { buffer: ubuf } }] });
const target = device.createTexture({ size: [S, S], format: 'rgba8unorm', usage: GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.COPY_SRC });

let cur = 0;
function step(enc) {
  const pass = enc.beginComputePass(); pass.setPipeline(cp); pass.setBindGroup(0, cbg[cur]);
  pass.dispatchWorkgroups(Math.ceil(N / 64)); pass.end(); cur = 1 - cur;
}
let enc = device.createCommandEncoder();
for (let s = 0; s < CHECK; s++) step(enc);
device.queue.submit([enc.finish()]);
const gpu = new Float32Array(await readBuffer(device, pbuf[cur]));

const f = Math.fround;
let ref = init;
for (let s = 0; s < CHECK; s++) {                    // float32 CPU mirror of update()
  const o = new Float32Array(N * 4);
  for (let i = 0; i < N; i++) {
    const px = ref[i * 4], py = ref[i * 4 + 1];
    let cx = 0, cy = 0, nc = 0, ax = 0, ay = 0, vx = 0, vy = 0, nv = 0;
    for (let j = 0; j < N; j++) {
      if (j === i) continue;
      const ox = ref[j * 4], oy = ref[j * 4 + 1], dx = f(ox - px), dy = f(oy - py);
      const d = f(Math.sqrt(f(f(dx * dx) + f(dy * dy))));
      if (d < f(sim.cohesionDist)) { cx = f(cx + ox); cy = f(cy + oy); nc++; }
      if (d < f(sim.separationDist)) { ax = f(ax - dx); ay = f(ay - dy); }
      if (d < f(sim.alignDist)) { vx = f(vx + ref[j * 4 + 2]); vy = f(vy + ref[j * 4 + 3]); nv++; }
    }
    let ux = ref[i * 4 + 2], uy = ref[i * 4 + 3];
    if (nc) { ux = f(ux + f(f(f(cx / nc) - px) * f(sim.cohesionScale))); uy = f(uy + f(f(f(cy / nc) - py) * f(sim.cohesionScale))); }
    if (nv) { ux = f(ux + f(f(vx / nv) * f(sim.alignScale))); uy = f(uy + f(f(vy / nv) * f(sim.alignScale))); }
    ux = f(ux + f(ax * f(sim.separationScale))); uy = f(uy + f(ay * f(sim.separationScale)));
    const len = f(Math.hypot(ux, uy)), sp = Math.min(len, f(0.1));
    ux = f(f(ux / len) * sp); uy = f(f(uy / len) * sp);
    let nx = f(px + f(ux * f(sim.dt))), ny = f(py + f(uy * f(sim.dt)));
    if (Math.abs(nx) > 1) nx = f(nx - 2 * Math.sign(nx));
    if (Math.abs(ny) > 1) ny = f(ny - 2 * Math.sign(ny));
    o.set([nx, ny, ux, uy], i * 4);
  }
  ref = o;
}
let maxErr = 0; for (let i = 0; i < gpu.length; i++) maxErr = Math.max(maxErr, Math.abs(gpu[i] - ref[i]));
console.log(`boids n=${N}: after ${CHECK} steps max |GPU-CPU| = ${maxErr.toExponential(2)}`);

enc = device.createCommandEncoder();
for (let s = CHECK; s < STEPS - 10; s++) step(enc);
device.queue.submit([enc.finish()]);
for (let k = 0; k < 10; k++) {                       // trails: 10 snapshots, older = fainter
  setUniforms(0.15 + 0.85 * ((k + 1) / 10) ** 2);    // queue order: this write lands before the next submit
  enc = device.createCommandEncoder();
  step(enc);
  const rp2 = enc.beginRenderPass({ colorAttachments: [{ view: target.createView(), loadOp: k ? 'load' : 'clear',
    clearValue: [0.02, 0.02, 0.05, 1], storeOp: 'store' }] });
  rp2.setPipeline(rp); rp2.setBindGroup(0, rbg); rp2.setVertexBuffer(0, pbuf[cur]); rp2.setVertexBuffer(1, tri);
  rp2.draw(3, N); rp2.end();
  device.queue.submit([enc.finish()]);
}
writePNG(out, S, S, await readTextureRGBA8(device, target, S, S));
console.log(`wrote ${out} after ${STEPS} steps via ${g.label}`);
device.destroy();
process.exit(maxErr < 1e-3 ? 0 : 1);
