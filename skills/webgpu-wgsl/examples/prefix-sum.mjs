// GPU inclusive prefix sum checked exactly against a CPU running sum (u32 wrap-around semantics).
// Usage: node prefix-sum.mjs [--n 16349] [--dump dir]   (n <= 16384; not a multiple of 128 on purpose)
import { ensureEnv, getDevice, shader, checked, readBuffer, opt, rng } from '../scripts/gpu.mjs';
import fs from 'node:fs';
import path from 'node:path';
ensureEnv();
const n = Number(opt('n', 16349));
const blocks = Math.ceil(n / 128);
if (blocks > 128) { console.error('n must be <= 16384'); process.exit(2); }
const g = await getDevice();
if (!g) { console.log('SKIPPED prefix-sum (no WebGPU adapter)'); process.exit(4); }
const { device } = g;
const module = await shader(device, fs.readFileSync(new URL('./prefix-sum.wgsl', import.meta.url), 'utf8'), 'prefix-sum.wgsl');

const rand = rng(7);
const input = new Uint32Array(n).map(() => Math.floor(rand() * 600000));   // total ~4.9e9 > 2^32: exercises u32 wrap
const usage = GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST;
const data = device.createBuffer({ size: n * 4, usage });
const sums = device.createBuffer({ size: blocks * 4, usage });   // arrayLength(&sums) == blocks
device.queue.writeBuffer(data, 0, input);

const pipes = await checked(device, 'pipelines', () => Object.fromEntries(['scan_blocks', 'scan_sums', 'add_offsets']
  .map((e) => [e, device.createComputePipeline({ layout: 'auto', compute: { module, entryPoint: e } })])));
const bindFor = (p, withSums = true) => device.createBindGroup({ layout: p.getBindGroupLayout(0), entries: [
  { binding: 0, resource: { buffer: data } }, ...(withSums ? [{ binding: 1, resource: { buffer: sums } }] : [])] });
const enc = device.createCommandEncoder();
for (const [name, groups, bg] of [['scan_blocks', blocks, bindFor(pipes.scan_blocks)],
  ['scan_sums', 1, device.createBindGroup({ layout: pipes.scan_sums.getBindGroupLayout(0), entries: [{ binding: 1, resource: { buffer: sums } }] })],
  ['add_offsets', blocks, bindFor(pipes.add_offsets)]]) {
  const pass = enc.beginComputePass();
  pass.setPipeline(pipes[name]); pass.setBindGroup(0, bg); pass.dispatchWorkgroups(groups); pass.end();
}
device.queue.submit([enc.finish()]);
const out = new Uint32Array(await readBuffer(device, data));

const ref = new Uint32Array(n); let acc = 0;
for (let i = 0; i < n; i++) { acc = (acc + input[i]) >>> 0; ref[i] = acc; }
const diff = out.reduce((a, v, i) => a + (v !== ref[i]), 0);
console.log(`prefix-sum n=${n} (${blocks} blocks): GPU vs CPU differing = ${diff}, last = ${out[n - 1]} via ${g.label}`);
const dump = opt('dump', null);
if (dump) {
  fs.mkdirSync(dump, { recursive: true });
  fs.writeFileSync(path.join(dump, 'scan_in.u32'), Buffer.from(input.buffer));
  fs.writeFileSync(path.join(dump, 'scan_out.u32'), Buffer.from(out.buffer));
}
device.destroy();
process.exit(diff === 0 ? 0 : 1);
