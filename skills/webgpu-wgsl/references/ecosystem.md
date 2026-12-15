# Ecosystem pointers (not exercised by this skill's tests)

## three.js WebGPURenderer + TSL — use the threejs skill
- `three/webgpu` exports `WebGPURenderer`; it uses WebGPU when available and otherwise falls back to a
  WebGL 2 backend (`new WebGPURenderer({ forceWebGL: true })` forces WebGL 2). `await renderer.init()`
  before calling `renderer.compute(...)`; `renderer.computeAsync(...)` resolves when compute finishes.
- TSL (three.js shading language) builds shaders from JS node graphs (`Fn`, `uniform`, `uv()`,
  `positionLocal`, `If`, `Loop`) and emits WGSL or GLSL. Compute: `Fn(() => { ... })().compute(count,
  [workgroupSize])` (default workgroup size 64), run with `renderer.compute(node)`; builtins like
  `instanceIndex`, `workgroupId`.
- Reach for it when the piece needs scene graph, materials, lights, post-processing *and* compute.
  Hand-written WebGPU (this skill) is leaner for fullscreen shaders, sims and installations where you
  want full control of buffers and passes. The threejs skill owns three.js; it is not duplicated here.

## Lygia shader library
- Large library of small, one-function-per-file shader utilities (noise, SDFs, colour, lighting,
  filters) for GLSL and HLSL, with WGSL (and Metal/CUDA) ports that are less complete.
- WGSL usage: copy the needed functions into your shader (they are self-contained), or use the newer
  WESL (`.wesl`) version with a linker (`npm install lygia`, `import lygia::...`). The GLSL side uses
  `#include` resolved locally or with `resolveLygia()` from lygia.xyz. The glsl-shaders skill shows the same
  layout with its own modules and a local resolver (`examples/modular/`, `references/modular-glsl.md`).
- License: Prosperity License (non-commercial) + Patron License for sponsors; check before using in
  paid work, and `color/mixBox` has its own non-commercial terms.

## Native WebGPU for installations
- Dawn (C++, Chrome's implementation; this skill's Node runner uses its `dawn.node` build) and wgpu
  (Rust) expose the same API outside the browser — the WGSL and the
  pipeline/bind-group code in this skill port directly. wgpu's `boids` example mirrors `examples/boids`.
- Node: the `webgpu` npm package (dawn.node). Backends: `backend=vulkan|metal|d3d12|opengl|opengles|null`.

## Debugging
- Label every object (`label: 'particles'`): Dawn's validation messages name objects by label
  (unlabelled ones print as `[ComputePipeline (unlabeled)]`).
