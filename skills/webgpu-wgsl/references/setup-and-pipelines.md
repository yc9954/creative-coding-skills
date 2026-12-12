# WebGPU setup, pipelines, bind groups, readback

## Browser setup
```js
if (!navigator.gpu) throw new Error('WebGPU not available');        // secure context (https or localhost)
const adapter = await navigator.gpu.requestAdapter();                // optional { powerPreference, featureLevel }
const device = await adapter.requestDevice({ requiredLimits: {}, requiredFeatures: [] });
device.lost.then((i) => console.error('device lost', i.message));
const context = canvas.getContext('webgpu');
const format = navigator.gpu.getPreferredCanvasFormat();             // 'bgra8unorm' or 'rgba8unorm'
context.configure({ device, format, alphaMode: 'opaque' });           // 'premultiplied' for transparent canvases
// per frame: context.getCurrentTexture().createView() as the colour attachment
```
Full working page: `examples/browser-fullscreen.html` (reference only here: no browser in this repo).

## Headless (Node) setup used by this skill
`scripts/gpu.mjs` wraps the `webgpu` npm package (Dawn's `dawn.node`):
```js
import { ensureEnv, getDevice, shader, checked, readBuffer, readTextureRGBA8, writePNG } from './gpu.mjs';
ensureEnv();                                  // Linux: re-exec with libEGL.so shim + EGL_PLATFORM=surfaceless
const { device, label } = await getDevice();  // tries native core -> OpenGL compat -> OpenGL ES compat
```
In this repo's container (no GPU, no Vulkan driver) the adapter is **Dawn's OpenGL backend on Mesa
llvmpipe in compatibility mode** — WebGPU running on the CPU. `CC_WEBGPU_BACKEND=null` forces the
validation-only null backend. Keep the GPU *instance* referenced for the whole process (gpu.mjs does):
letting it be garbage-collected while a device lives crashed dawn.node here.

## Render pipeline (fullscreen fragment art)
```js
const module = device.createShaderModule({ code });
const pipeline = device.createRenderPipeline({
  layout: 'auto',                                   // bind group layout inferred from the shader
  vertex: { module, entryPoint: 'vs_main' },        // no vertex buffers: positions from vertex_index
  fragment: { module, entryPoint: 'fs_main', targets: [{ format }] },
  primitive: { topology: 'triangle-list' },
});
const ubuf = device.createBuffer({ size: 16, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
const bind = device.createBindGroup({ layout: pipeline.getBindGroupLayout(0),
  entries: [{ binding: 0, resource: { buffer: ubuf } }] });
// frame: queue.writeBuffer(ubuf, 0, data); encoder.beginRenderPass({ colorAttachments: [{ view,
//   loadOp: 'clear', storeOp: 'store', clearValue: [0, 0, 0, 1] }] }); setPipeline; setBindGroup; draw(3); end; submit
```
- Blending (trails, additive glow) is per colour target: `targets: [{ format, blend: { color:
  { srcFactor: 'one', dstFactor: 'one' }, alpha: { ... } } }]`. `loadOp: 'load'` keeps the previous
  contents of that texture (canvas textures are fresh each frame — render trails into your own texture).
- Instanced geometry: give the vertex stage two buffers, one with `stepMode: 'instance'`
  (`examples/boids.mjs` binds the particle storage buffer itself as the instance buffer).

## Compute pipeline, bind groups, ping-pong
```js
const pipe = device.createComputePipeline({ layout: 'auto', compute: { module, entryPoint: 'step',
  constants: { feed: 0.055 } } });            // fills `override feed: f32` in WGSL
const bgs = [0, 1].map((i) => device.createBindGroup({ layout: pipe.getBindGroupLayout(0), entries: [
  { binding: 1, resource: { buffer: state[i] } }, { binding: 2, resource: { buffer: state[1 - i] } }] }));
const enc = device.createCommandEncoder();
for (let s = 0; s < steps; s++) {             // passes run in order; writes are visible to the next pass
  const pass = enc.beginComputePass();
  pass.setPipeline(pipe); pass.setBindGroup(0, bgs[s % 2]);
  pass.dispatchWorkgroups(Math.ceil(W / 8), Math.ceil(H / 8)); pass.end();
}
device.queue.submit([enc.finish()]);
```
- `layout: 'auto'` creates a layout containing **only the bindings the entry point uses**, and that
  layout can't be shared with another pipeline. When two pipelines must share bind groups, create an
  explicit `GPUBindGroupLayout` + `createPipelineLayout`.
- Dispatch count is in **workgroups**: `ceil(size / workgroup_size)`, and guard `if (id.x >= n) { return; }`.
- `queue.writeBuffer` calls are ordered with `queue.submit` calls: changing a uniform between submits
  works (boids trails); changing it between passes of the same encoder does not.

## Readback
```js
const rb = device.createBuffer({ size, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
enc.copyBufferToBuffer(src, 0, rb, 0, size);  device.queue.submit([enc.finish()]);
await rb.mapAsync(GPUMapMode.READ);
const data = rb.getMappedRange().slice(0); rb.unmap();   // copy before unmap
```
Texture → buffer: `copyTextureToBuffer({ texture }, { buffer, bytesPerRow }, [w, h])`, where
`bytesPerRow` must be a multiple of 256 — pad rows and strip the padding (`readTextureRGBA8` in gpu.mjs).
Canvas → PNG in a browser: `canvas.toBlob` right after submitting the frame.

## Errors
- Shader errors: `await module.getCompilationInfo()` gives `messages[]` with `lineNum`/`linePos`.
- Everything else is asynchronous: wrap creation in `device.pushErrorScope('validation')` /
  `await device.popErrorScope()`, and listen for `device.addEventListener('uncapturederror', ...)`.
  An invalid pipeline/bind group doesn't throw — it silently poisons the encoder; scopes find it.

## Compatibility mode (`requestAdapter({ featureLevel: 'compatibility' })`)
Opt-in WebGPU subset that also runs on OpenGL ES 3.1 / D3D11-class devices. Code written for it runs
unchanged in core WebGPU. Observed here: default `maxComputeWorkgroupSizeX` and
`maxComputeInvocationsPerWorkgroup` are **128** (core: 256) — Dawn rejected `@workgroup_size(256)` until
the size was dropped to 128. Request higher limits from `adapter.limits` via `requiredLimits` if needed.
Enabling the `core-features-and-limits` feature on the device lifts all compatibility restrictions.
