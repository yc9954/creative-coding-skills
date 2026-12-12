---
name: webgpu-wgsl
description: Writes, validates and runs WebGPU + WGSL for creative coding — adapter/device and canvas setup, fullscreen-triangle fragment art, compute shaders for particles, boids, reaction-diffusion and Game of Life on ping-pong storage buffers and storage textures, atomics splatting, workgroup-memory prefix sums, bind groups, uniform/storage buffer alignment and padding (vec3 and mat3 16-byte gotchas), readback and PNG export, compatibility mode limits, and a GLSL-to-WGSL porting table. Includes a headless Node runner (Dawn via the webgpu npm package, works on CPU-only Linux through Mesa llvmpipe), a WGSL validator (Tint + wgsl_reflect), and examples checked numerically against CPU/numpy references. Points to three.js WebGPURenderer/TSL and the Lygia library. Use when the user mentions WebGPU, WGSL, compute shader, GPGPU in the browser, storage buffer, bind group, workgroup, GPU particles/boids/simulation, porting GLSL to WGSL, or 웹GPU / 컴퓨트 셰이더 / WGSL 셰이더 / GPU 파티클.
---

# WebGPU + WGSL

## When to use
- GPU simulations in the browser or Node: particles, flocking, cellular automata, reaction-diffusion,
  fluid-ish grids, image processing — anything that wants **compute shaders** and storage buffers.
- Fullscreen fragment art in WGSL, or porting a GLSL/ShaderToy shader to WebGPU.
- Debugging WebGPU: blank output, validation errors, garbage uniforms (alignment), slow readbacks.
- Not for scene graphs/materials/lights: use the threejs skill (its WebGPURenderer + TSL emit WGSL
  for you). Pure GLSL/WebGL fragment work: the glsl-shaders skill.

## Quick start
```bash
cd skills/webgpu-wgsl/scripts && npm install          # webgpu (Dawn dawn.node) + wgsl_reflect
node validate.mjs my.wgsl                             # Tint errors with line:col + entry points/bindings
node render.mjs ../examples/fullscreen-art.wgsl --out art.png --size 800x800 --time 2
node render.mjs art.wgsl --out f_%04d.png --frames 90 --fps 30     # sequence -> ffmpeg
node ../examples/game-of-life.mjs --out life.png      # compute example, checked against a CPU reference
node probe.mjs                                        # which adapter/backend is available
bash verify.sh                                        # everything -> gallery/webgpu-wgsl/
```
Fragment-file contract for `render.mjs` and `examples/browser-fullscreen.html` (file is complete WGSL):
```wgsl
struct Uniforms { resolution: vec2f, time: f32, frame: u32 }   // 16 bytes
@group(0) @binding(0) var<uniform> u: Uniforms;
@vertex fn vs_main(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f {
  let p = vec2f(f32((i << 1u) & 2u), f32(i & 2u));            // fullscreen triangle, no vertex buffer
  return vec4f(p * 2.0 - 1.0, 0.0, 1.0);
}
@fragment fn fs_main(@builtin(position) pos: vec4f) -> @location(0) vec4f {
  let frag = vec2f(pos.x, u.resolution.y - pos.y);           // pos is top-left origin: flip for math
  let uv = (frag - 0.5 * u.resolution) / u.resolution.y;
  return vec4f(0.5 + 0.5 * cos(u.time + uv.xyx + vec3f(0.0, 2.0, 4.0)), 1.0);
}
```

## Workflow
1. Start from the closest example (`examples/`): fragment art → `fullscreen-art.wgsl`; grid sim →
   `game-of-life`; continuous field → `reaction-diffusion`; particles → `particles`/`boids`;
   reductions/sorting → `prefix-sum`; uniforms → `uniform-layout`.
2. **Validate** with `node scripts/validate.mjs file.wgsl` after every edit (Tint is strict:
   no implicit int↔float, uniformity analysis, limits).
3. **Run headless** and check numbers, not just pixels: read buffers back (`readBuffer`) and compare
   with a small CPU reference for a few steps (pattern in every `examples/*.mjs`).
4. **Look at the PNG** (`render.mjs` or the example's `--out`) for composition/contrast; render 2–3
   times or a short sequence for motion.
5. Ship to the browser with `examples/browser-fullscreen.html` as the host pattern (canvas
   `configure`, `getPreferredCanvasFormat`, `requestAnimationFrame`).

## Core patterns (details in references/)
- **Setup**: `navigator.gpu.requestAdapter()` → `requestDevice()` → `canvas.getContext('webgpu')
  .configure({ device, format: navigator.gpu.getPreferredCanvasFormat() })`.
- **Fullscreen pass**: one triangle from `vertex_index`, `draw(3)`, uniforms in a 16-byte struct.
- **Compute**: `@compute @workgroup_size(64)` (1D) or `(8, 8)` (2D); dispatch
  `ceil(n / size)` workgroups; guard `if (id.x >= n) { return; }`.
- **Ping-pong**: two buffers or textures + two bind groups; alternate each step; many passes in one
  encoder, one submit per frame.
- **Draw sim results**: write an `rgba8unorm` storage texture from compute, or bind the particle
  buffer as an instance-rate vertex buffer (`usage: STORAGE | VERTEX`).
- **Atomics** (`atomic<u32>`, `atomicAdd`) for splatting/histograms; workgroup memory +
  `workgroupBarrier()` for scans/reductions.
- **Pipeline constants**: `override feed: f32 = 0.055;` + `constants: { feed }` at pipeline creation.
- **Determinism**: seed host-side PRNGs, use integer hashes (PCG) in WGSL, step simulations by frame.

## Gotchas
- **Alignment**: `vec3f` aligns to 16, `mat3x3f` is 48 bytes, `array<vec3f>` stride 16, struct size
  rounds up to its alignment. Tightly packed JS arrays put 17/24 values in the wrong slots in
  `examples/uniform-layout.mjs`. See `references/memory-layout.md`; print offsets with wgsl_reflect.
- **Uniform arrays**: `array<f32, N>` in a uniform buffer needs the `uniform_buffer_standard_layout`
  extension (Chrome 144+); portable code uses `array<vec4f, N>` or a storage buffer.
- **`@builtin(position)` is top-left origin, y down** — flip for ShaderToy-style math.
- **`%` truncates** (−1.5 % 1.0 = −0.5); GLSL `mod` is `x - y * floor(x / y)`.
- **`select(falseValue, trueValue, cond)`** — reversed compared to `?:`.
- **Barriers/derivatives need uniform control flow**: don't `return` early before `workgroupBarrier()`.
- **Limits**: compatibility mode (and some devices) default to 128 invocations per workgroup; core
  defaults to 256. `@workgroup_size(256)` failed here until lowered. Check `device.limits`.
- **Readback**: `copyTextureToBuffer` needs `bytesPerRow` multiple of 256; `getMappedRange().slice()`
  before `unmap()`. Readbacks stall — tests/export only.
- **Errors are async**: invalid pipelines don't throw. Use `getCompilationInfo()`, error scopes and
  the `uncapturederror` event; label objects so messages name them.
- **`layout: 'auto'`** includes only the bindings an entry point uses and can't be shared between
  pipelines; use explicit bind group layouts for shared bind groups.
- **`bgra8unorm`** (typical canvas format) is not a storage-texture format without a feature:
  compute into `rgba8unorm`, then blit.
- **dawn.node**: keep the GPU instance referenced for the whole process (letting it be collected
  crashed the process here); on Linux the GL backends need `libEGL.so` (shimmed by `scripts/gpu.mjs`).

## Where to look next
- `references/setup-and-pipelines.md` — browser + Node setup, render/compute pipelines, bind groups,
  readback, error handling, compatibility mode.
- `references/memory-layout.md` — alignment/size table, worked struct, JS packing, offset rules.
- `references/wgsl-vs-glsl.md` — porting table, ShaderToy skeleton, PCG hash, porting pitfalls.
- `references/compute-patterns.md` — automata, fields, particles, boids, scans, image filters, perf.
- `references/ecosystem.md` — three.js WebGPURenderer + TSL (threejs skill), Lygia, Dawn/wgpu.
- `references/sources.md` — URLs and files read; measured facts.
- `examples/` — `fullscreen-art.wgsl`, `sdf-raymarch.wgsl`, `game-of-life`, `reaction-diffusion`,
  `particles`, `boids`, `prefix-sum`, `uniform-layout` (each `.wgsl` + `.mjs`), `browser-fullscreen.html`.
- `scripts/` — `gpu.mjs` (helpers), `render.mjs`, `validate.mjs`, `semantics_check.mjs`,
  `check_numpy.py`, `probe.mjs`, `verify.sh`.

## Verification status
Run in this repo on Linux x86-64 without a GPU (node 22, `webgpu` 0.6.2 = Dawn dawn.node,
`wgsl_reflect` 1.6.0), 2026-12-12. `bash skills/webgpu-wgsl/scripts/verify.sh` → `verify: ALL PASSED`:
- **Adapter that worked**: Dawn's OpenGL backend on Mesa llvmpipe (OpenGL 4.5, CPU), WebGPU
  **compatibility mode**. Native Vulkan found no driver; `featureLevel: 'core'` on GL gave no adapter.
  With `CC_WEBGPU_BACKEND=null` only validation runs and execution prints SKIPPED.
- Validation: 8 example `.wgsl` files and 6 ```wgsl blocks in SKILL.md + references pass Tint (plus compute
  pipeline creation) and wgsl_reflect; 4 known-bad snippets are rejected with Tint's messages.
- Executed and checked: Game of Life 128², 64 steps = CPU reference and numpy (0 differing cells);
  prefix sum n = 16349 = CPU and `np.cumsum` (exact, u32 wrap); reaction-diffusion 256², max
  |GPU−CPU| = 1.4e-6 after 200 steps; boids n = 1024, max error 1.2e-7 after 10 steps; particle splat
  histogram = CPU histogram exactly (20000 particles, 2.4M trail hits); uniform layout offsets and
  readback; 7 WGSL semantics claims from the porting table.
- Rendered to `gallery/webgpu-wgsl/`: 6 stills + a 3-frame sequence, all pass `check_image.py`
  and were inspected visually.
- Reference-only (not run): `examples/browser-fullscreen.html` and the browser snippets in references
  (no browser here); behaviour on real GPUs, core-mode-only features, Safari/Firefox differences;
  three.js TSL and Lygia (pointers only).
