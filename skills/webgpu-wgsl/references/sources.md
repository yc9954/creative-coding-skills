# Sources

Only pages and files actually opened while writing this skill (2026-12). Web pages were read as data.

## Web
- https://developer.mozilla.org/en-US/docs/Web/API/WebGPU_API (adapter/device, canvas `configure`, render + compute pipelines, `mapAsync` readback)
- https://developer.mozilla.org/en-US/docs/Web/API/GPUDevice/createComputePipeline (`layout: 'auto'`, entryPoint, `constants` overrides, workgroup-limit validation)
- https://www.w3.org/tr/webgpu/ (limits table: `minUniformBufferOffsetAlignment` default 256; `featureLevel` in `requestAdapter`)
- https://www.w3.org/TR/2026/CRD-WGSL-20260119/ (`uniform_buffer_standard_layout` language extension text; the layout tables were past the readable part, so offsets were measured instead)
- https://www.w3.org/2025/webgpu/wgsl-align.html (W3C buffer-offset tool; confirms strict alignment rules, no numbers)
- https://groups.google.com/a/chromium.org/g/blink-dev/c/Ww2eL6b74V0 (Intent to Ship: uniform buffer standard layout, Chrome 144)
- https://developer.chrome.com/blog/new-in-webgpu-139?hl=en (compatibility mode, `featureLevel: "compatibility"`, `core-features-and-limits`)
- https://codelabs.developers.google.com/your-first-webgpu-app (Game of Life: ping-pong storage buffers, two bind groups, instancing; first 100k chars)
- https://shi-yan.github.io/webgpuunleashed/Compute/prefix_sum.html (workgroup-memory scan, barriers in uniform control flow, multi-block passes)
- https://docs.rs/crate/wgpu/0.12.0/source/examples/boids/compute.wgsl (boids rule structure: cohesion/separation/alignment, speed clamp 0.1, wrap)
- https://threejs.org/docs/pages/TSL.html.md (TSL nodes, `.compute(count, workgroupSize)`, compute builtins)
- https://threejs.org/docs/pages/WebGPURenderer.html (WebGL 2 fallback, `forceWebGL`)
- https://threejs.org/docs/pages/Renderer.html (`init()`, `compute()`, `computeAsync()`)
- https://raw.githubusercontent.com/patriciogonzalezvivo/lygia/main/README_WebGPU.md (WGSL/WESL usage)
- https://www.npmjs.com/package/lygia (languages, Prosperity/Patron license, `resolveLygia`)
- npm registry metadata via `npm view` for `webgpu` (0.6.2, maintained by the Dawn/WebGPU team), `wgsl_reflect` (1.6.0), `naga-wasm` (rejected: new single-maintainer package)

## Local package sources (scripts/node_modules)
- `webgpu/README.md` (dawn.node usage, `backend=` and `adapter=` options), `webgpu/index.js`
- `wgsl_reflect/package.json` (CJS `main` inside a `type: module` package -> import `wgsl_reflect.module.js`)

## Measured in this repo (reproduce with `scripts/verify.sh`)
- Adapter: Dawn OpenGL backend, Mesa llvmpipe (LLVM 20), compatibility mode; Vulkan has no driver here.
- Compat default limits: workgroup size X / invocations 128, workgroup storage 16384, min UBO offset 256.
- Struct offsets in `memory-layout.md`; `array<f32,4>` in a uniform accepted with stride 4.
- WGSL semantics in `wgsl-vs-glsl.md` (`%` truncation, `select` order, ...) via `scripts/semantics_check.mjs`.
