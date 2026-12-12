#!/usr/bin/env node
// Render a fullscreen-triangle WGSL fragment shader to PNG headlessly (WebGPU via Dawn / dawn.node).
// Usage: node render.mjs art.wgsl --out out.png [--size 640x640] [--time 2] [--frames 1] [--fps 30]
// Shader contract (the file must be complete, valid WGSL on its own):
//   struct Uniforms { resolution: vec2f, time: f32, frame: u32 }        // 16 bytes, filled by this script
//   @group(0) @binding(0) var<uniform> u: Uniforms;
//   @vertex fn vs_main(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f   // fullscreen triangle
//   @fragment fn fs_main(@builtin(position) pos: vec4f) -> @location(0) vec4f        // pos.xy in pixels, y DOWN
// With --frames N > 1, --out must contain %04d (1-based frame numbers, like ffmpeg).
import { ensureEnv, getDevice, shader, checked, readTextureRGBA8, writePNG, opt, argv } from './gpu.mjs';
import fs from 'node:fs';
ensureEnv();

const file = argv[0];
if (!file || file.startsWith('-')) { console.log('usage: node render.mjs art.wgsl --out out.png [--size WxH] [--time T] [--frames N] [--fps F]'); process.exit(1); }
const out = opt('out', file.replace(/\.wgsl$/, '.png'));
const [W, H] = opt('size', '640x640').split('x').map(Number);
const t0 = Number(opt('time', 0)), frames = Number(opt('frames', 1)), fps = Number(opt('fps', 30));

const g = await getDevice();
if (!g) { console.log('SKIPPED render (no WebGPU adapter)'); process.exit(4); }
const { device } = g;
const module = await shader(device, fs.readFileSync(file, 'utf8'), file);
const format = 'rgba8unorm';
const pipeline = await checked(device, 'createRenderPipeline', () => device.createRenderPipeline({
  layout: 'auto',
  vertex: { module, entryPoint: 'vs_main' },
  fragment: { module, entryPoint: 'fs_main', targets: [{ format }] },
  primitive: { topology: 'triangle-list' },
}));
const ubuf = device.createBuffer({ size: 16, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
const bind = device.createBindGroup({ layout: pipeline.getBindGroupLayout(0), entries: [{ binding: 0, resource: { buffer: ubuf } }] });
const target = device.createTexture({ size: [W, H], format, usage: GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.COPY_SRC });

for (let f = 0; f < frames; f++) {
  const frame = Math.round(t0 * fps) + f;
  const ab = new ArrayBuffer(16);
  new Float32Array(ab, 0, 3).set([W, H, t0 + f / fps]);   // resolution.xy @0, time @8
  new Uint32Array(ab, 12, 1)[0] = frame;                   // frame @12
  device.queue.writeBuffer(ubuf, 0, ab);
  const enc = device.createCommandEncoder();
  const pass = enc.beginRenderPass({ colorAttachments: [{ view: target.createView(), loadOp: 'clear', storeOp: 'store', clearValue: [0, 0, 0, 1] }] });
  pass.setPipeline(pipeline); pass.setBindGroup(0, bind); pass.draw(3); pass.end();
  device.queue.submit([enc.finish()]);
  const px = await readTextureRGBA8(device, target, W, H);
  const name = frames > 1 ? out.replace('%04d', String(f + 1).padStart(4, '0')) : out;
  writePNG(name, W, H, px);
  console.log(`wrote ${name} (${W}x${H}, t=${(t0 + f / fps).toFixed(3)}) via ${g.label}`);
}
device.destroy();
