---
name: threejs
description: Builds interactive and exportable 3D and WebGL creative-coding sketches with three.js (r187, WebGL2) as single HTML files loaded through an importmap from a CDN — scenes, cameras, lights, OrbitControls, the setAnimationLoop render loop, BufferGeometry, InstancedMesh for thousands of objects, points and particles, custom ShaderMaterial/RawShaderMaterial and onBeforeCompile, EffectComposer post-processing with UnrealBloomPass and OutputPass, render targets and ping-pong feedback trails, GPGPU particle simulations with GPUComputationRenderer, colour management and tone mapping, PNG and frame-sequence export, and performance tuning. Includes a starter template, verified examples and a headless renderer that writes PNG stills and sequences without a browser. Use when the user mentions three.js, threejs, Three, 3D, WebGL, WebGL2, a 3D scene, particles, bloom, glow, InstancedMesh, GPGPU, shader on a mesh, orbit camera, generative 3D, or 쓰리js / 스리js / 3D 그래픽 / 파티클 / 블룸.
---

# three.js creative coding

## When to use
- 3D scenes with meshes, lights, cameras, orbiting, or many objects (instancing).
- Particles (tens of thousands of points), glow/bloom, trails, GPU simulations.
- Hosting a custom GLSL shader on a mesh or full screen when the page also needs 3D or post-processing.
- Not for a single 2D fragment shader with no scene (use the glsl-shaders skill; it has a lighter renderer),
  not for CPU 2D drawing (use the p5js skill).

## Quick start
```bash
cd skills/threejs/scripts && npm install        # once: three 0.162 (headless), three 0.187 (API check), headless-gl
cp ../templates/index.html ~/my-sketch.html     # edit sketch() in it
node render.mjs ~/my-sketch.html --out out.png --size 1200x800 --time 2 --ss 2       # headless still
node render.mjs ~/my-sketch.html --out frames/f_%04d.png --frames 120 --fps 30         # sequence
node check_api.mjs ~/my-sketch.html             # THREE.* names + addon imports exist in r187 and r162
bash verify.sh                                  # re-check template + examples -> gallery/threejs/
npx serve ~ # or: python3 -m http.server   -> open in a browser (module scripts need http, not file://)
```
File contract (every example and the template follow it):
```js
export function sketch({ renderer, width, height }) {   // no window/document in here
  /* build scene */ return { camera, render(t, dt) { /* animate from t; renderer.render(...) */ },
                            resize(w, h) {}, stateful: false /* true for simulations/feedback */ };
}
function start() { /* WebGLRenderer, OrbitControls, resize listener, setAnimationLoop */ }
if (!globalThis.HEADLESS) start();
```

## Workflow
1. Start from `templates/index.html` (importmap pinned to `three@0.187.0`, ACES tone mapping, lights,
   OrbitControls, resize, "s" saves a PNG) or the closest example.
2. Put all scene code in `sketch()`; derive animation from `t`; seed all randomness.
3. Render a still headlessly and LOOK at it. Fix framing, exposure, aliasing (`--ss 2`), then render 2-3
   other times or a short sequence to check motion.
4. Run `node check_api.mjs file.html` so names you used exist in the current release (the headless renderer
   runs an older one, see Verification status).
5. For delivery: keep the single HTML file; tell the user to serve it over http.

## Core patterns (details in references/)
- Renderer: `new THREE.WebGLRenderer({ antialias: true })`, `setPixelRatio(Math.min(devicePixelRatio, 2))`,
  `setSize`, `setAnimationLoop((ms) => ...)`; resize updates renderer, camera aspect, render targets, composer.
- Time: use the `setAnimationLoop` timestamp or `THREE.Timer` (`timer.update(ms)`). `THREE.Clock` is
  deprecated since r183.
- Colour: output is sRGB by default; colour textures need `tex.colorSpace = THREE.SRGBColorSpace`; pick a tone
  mapper (`ACESFilmicToneMapping`, `AgXToneMapping`, `NeutralToneMapping`).
- Many objects: `InstancedMesh` + `setMatrixAt`/`setColorAt` + `needsUpdate` + `computeBoundingSphere()`.
- Particles: `Points` + `ShaderMaterial`, `gl_PointSize = size * 0.5 * bufferHeight / -mv.z`, additive blending,
  `depthWrite: false`.
- Shaders: `ShaderMaterial` gets matrices/attributes and GLSL1→ES3 defines; end the fragment shader with
  `#include <tonemapping_fragment>` and `#include <colorspace_fragment>` to match built-in materials.
- Bloom: `EffectComposer` → `RenderPass` → `UnrealBloomPass(res, strength, radius, threshold)` → `OutputPass`
  (last; does tone mapping + sRGB). Make glowing things bright instead of raising strength.
- Feedback: HalfFloat render targets, ping-pong `rtRead`/`rtWrite`, decay `0.9-0.99`.
- GPGPU: `GPUComputationRenderer` float textures, one texel per particle; Points read positions in the vertex shader.

## Gotchas
- One version in both importmap entries, or addons load a second copy of three.
- WebGL1 is gone since r163. Do not add WebGL1 fallbacks; `ShaderMaterial` code compiles as GLSL ES 3.00.
- `canvas.toBlob()` outside the frame that rendered returns blank unless `preserveDrawingBuffer: true`.
- `gl_FragCoord`, `gl_PointSize` and render-target sizes are drawing-buffer pixels (CSS size x pixel ratio).
- Point sprites sized by pixel ratio only change look with canvas size; scale by buffer height.
- Bloom blurs in buffer pixels: tune it at the export resolution.
- Without `OutputPass` (or the two includes) the image is linear and too dark; with both it is washed out.
- Moving vertices on the GPU or from a texture: `frustumCulled = false` or the object pops out.
- `LineBasicMaterial.linewidth` is ignored: lines are 1 px (use `Line2` or tubes).
- `antialias: true` does not reach composer targets (use `samples`, SMAA or FXAA).
- Simulations/feedback must step with fixed `dt` from t=0 to be reproducible (`stateful: true`).
- Dispose geometries/materials/textures/targets you replace.

## Where to look next
- `references/core.md`: importmap, versions, renderer, resize, colour management, cameras, lights, cleanup.
- `references/geometry-instancing-points.md`: BufferGeometry, InstancedMesh, Points, lines.
- `references/shaders.md`: ShaderMaterial vs Raw, built-ins, includes, full-screen ShaderToy port, onBeforeCompile.
- `references/postprocessing.md`: composer chain, bloom, custom ShaderPass, AA, ready-made passes.
- `references/render-targets-gpgpu.md`: render to texture, feedback, GPUComputationRenderer.
- `references/export-performance.md`: PNG/sequence/video export, performance checklist.
- `references/sources.md`: everything consulted.
- Examples: `instanced-grid` (3,600 boxes, one draw call), `shader-blob` (noise displacement + iridescence),
  `particles-bloom` (60k-point galaxy + UnrealBloom), `feedback-trails` (ping-pong render targets),
  `fullscreen-shader` (ShaderToy port with iResolution/iMouse), `gpgpu-flow` (65k GPU-simulated particles).
- Scripts: `render.mjs` (headless renderer), `check_api.mjs` (static API check), `verify.sh`.

## Verification status
Run in this repo on Linux (node 22, headless-gl 8 under xvfb-run), 2026-12-12:
- `bash skills/threejs/scripts/verify.sh` → `verify: ALL PASSED`:
  - `check_api.mjs`: template + 6 examples parse (`node --check`), pin `three@0.187.0`, and every
    `THREE.*` name and every `three/addons/...` import/export they use exists in both three 0.187.0 and
    0.162.0. Negative test (misspelled class + missing addon path) fails with 4 errors; `THREE.Clock` is warned
    as deprecated.
  - Template and all 6 examples render headlessly with **three r162 on headless-gl (WebGL 1)** without shader
    or GL errors, into `gallery/threejs/` (stills at 2x supersampling; `feedback-trails` and `gpgpu-flow`
    simulated from t=0), plus a 3-frame sequence of `instanced-grid` (frames differ). All pass the blank
    check (grayscale stddev ≥ 3), and every PNG was inspected visually.
- Harness differences from a browser: r162 instead of r187 (r187 needs WebGL 2, which headless-gl lacks);
  headless-gl has no half-float render targets, so `render.mjs` maps `OES_texture_half_float` to FLOAT
  (bloom, HalfFloat feedback targets and the composer then run in 32-bit float).
- Not run at all: the r187/WebGL2 code path, the browser-only `start()` functions (OrbitControls, resize,
  "s" to save, MediaRecorder notes), `AfterimagePass`, SMAA/FXAA/MSAA targets, selective bloom and
  `BatchedMesh`. No real browser or GPU was available.
- Rendered once outside verify.sh: the `onBeforeCompile` and `ShaderPass` vignette snippets (both worked with r162).
