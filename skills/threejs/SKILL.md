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
- Curves: `CatmullRomCurve3(points, closed, 'centripetal')` (default type; 'catmullrom' with tension 0.5 bulges
  between close points), `getSpacedPoints(n)`/`getPointAt(u)` for even spacing (raise `arcLengthDivisions` from 200
  and call `updateArcLengths()` for long curves), `TubeGeometry(curve, tubular, radius, radial, closed)` sweeps a
  circle along `computeFrenetFrames`.
- Thick lines: `Line2` + `LineGeometry.setPositions/setColors` + `LineMaterial({ linewidth })` in pixels; set
  `material.resolution` to the canvas CSS size yourself in r162 (r163+ Line2 does it in `onBeforeRender`).
- Picking: `Raycaster.intersectObject` returns hits near to far with `distance`, `point`, `face`, `uv`; it honours
  `material.side`, so a FrontSide tube gives only the near wall.

## Gotchas
- One version in both importmap entries, or addons load a second copy of three.
- WebGL1 is gone since r163. Do not add WebGL1 fallbacks; `ShaderMaterial` code compiles as GLSL ES 3.00.
- `canvas.toBlob()` outside the frame that rendered returns blank unless `preserveDrawingBuffer: true`.
- `gl_FragCoord`, `gl_PointSize` and render-target sizes are drawing-buffer pixels (CSS size x pixel ratio).
- Point sprites sized by pixel ratio only change look with canvas size; scale by buffer height.
- Bloom blurs in buffer pixels: tune it at the export resolution.
- Without `OutputPass` (or the two includes) the image is linear and too dark; with both it is washed out.
- Moving vertices on the GPU or from a texture: `frustumCulled = false` or the object pops out.
- `LineBasicMaterial.linewidth` is passed to `gl.lineWidth`, so the width depends on the implementation's
  `ALIASED_LINE_WIDTH_RANGE`: headless-gl allows 1-255 and draws 9 px for 9, while three documents WebGL lines as 1 px.
  Use `Line2` or tubes for widths that hold everywhere.
- `antialias: true` does not reach composer targets (use `samples`, SMAA or FXAA).
- Simulations/feedback must step with fixed `dt` from t=0 to be reproducible (`stateful: true`).
- Dispose geometries/materials/textures/targets you replace.
- `MarchingCubes` (metaballs): call `reset()` every frame or the field keeps adding up (volume x2.35 after one
  missed reset); set `maxPolyCount` for the largest frame, because extra triangles are dropped with only a
  console warning (68% of a ball lost at resolution 96 with the default 10000). Ball positions are 0..1 of
  the grid and the mesh spans -1..1, so `scale` the object; keep balls away from the border, which is never
  meshed; `addPlaneX/Y/Z` add no colour with `enableColors`. Surface radius of one ball:
  `2 sqrt(strength / (subtract + isolation))` in object space.
- Progressive accumulation (path tracing, stochastic AA): accumulate in `FloatType`, put the sample index in
  the seed, reset the count on every camera/scene/size change. An 8-bit or half-float running mean does not
  only stall: dark samples stop counting before bright ones, so the image drifts brighter (+0.34 mean bias
  after 1024 spp in 8 bit). Details in `references/render-targets-gpgpu.md`.

## Where to look next
- `references/core.md`: importmap, versions, renderer, resize, colour management, cameras, lights, cleanup.
- `references/geometry-instancing-points.md`: BufferGeometry, InstancedMesh, Points, lines.
- `references/shaders.md`: ShaderMaterial vs Raw, built-ins, includes, full-screen ShaderToy port, onBeforeCompile.
- `references/postprocessing.md`: composer chain, bloom, custom ShaderPass, AA, ready-made passes.
- `references/render-targets-gpgpu.md`: render to texture, feedback, progressive accumulation, GPUComputationRenderer.
- `references/export-performance.md`: PNG/sequence/video export, performance checklist.
- `references/sources.md`: everything consulted.
- Examples: `instanced-grid` (3,600 boxes, one draw call), `shader-blob` (noise displacement + iridescence),
  `particles-bloom` (60k-point galaxy + UnrealBloom), `feedback-trails` (ping-pong render targets),
  `fullscreen-shader` (ShaderToy port with iResolution/iMouse), `gpgpu-flow` (65k GPU-simulated particles),
  `curves-lines` (centripetal Catmull-Rom knot as a tube, wound with Line2 strands along Frenet frames),
  `marching-metaballs` (MarchingCubes addon: 9 coloured balls melting into a floor, rebuilt every frame),
  `progressive-accumulation` (a small path-traced room refined by a running mean in float targets; drag resets).
- Scripts: `render.mjs` (headless renderer), `check_api.mjs` (static API check), `check_curves.mjs` (curve,
  tube, raycast and line-width checks; `tests/line-widths.html`), `check_marching.mjs` (MarchingCubes against
  closed forms), `check_accum.mjs` (running-mean accumulation checks), `verify.sh`.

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
- Curves and lines (added 2026-12-20), `check_curves.mjs` 6/6: Catmull-Rom (3 types, open/closed) through
  every point (1e-16); bulge between close points y 2.2500 uniform vs 2.0344 centripetal vs 2.0037 chordal;
  spacing spread 94% by parameter vs 0.91% by arc length (0.82% with 20000 divisions); TubeGeometry 3025 vertices,
  radius error 2e-7, radial unit normals, orthonormal Frenet frames; raycast 1 hit (FrontSide) / 2 hits at 9 and
  11 (DoubleSide); pixels: Line2 9 and 4 px, tube 24 px, LineBasicMaterial 9 px under headless-gl's 1-255 range.
  `curves-lines` renders and passes the API check. Untested: Line2 dashes and worldUnits, r187's automatic
  resolution, LineSegments2 raycasting.
- MarchingCubes (added 2026-12-21), `check_marching.mjs` 6/6 in plain Node (the addon builds its mesh on the CPU):
  one ball's area and volume against the sphere of radius 2 sqrt(s / (subtract + isolation)), volume -0.34 /
  -0.07 / -0.01% at resolution 24 / 48 / 96, welded meshes closed with chi 2; normals 0.19 deg mean, 0.38 deg worst
  from radial, all triangles wound for FrontSide; the default maxPolyCount 10000 keeps 10000 of 31208 triangles at
  resolution 96 with one console warning; a missed reset() gives x2.354 volume vs 2.353 predicted; two balls fuse at
  the predicted distance (chi 4 at 1.06x, 2 at 0.94x); resolution 64 with 8 balls in about 15 ms per frame.
  `marching-metaballs` renders (inspected) and passes the API check. Untested: r187's version of the addon, UVs,
  `blur()`, the GPU-side alternatives (raymarching the field in a shader, see the glsl-shaders skill).
- Progressive accumulation (added 2026-12-21), `check_accum.mjs` 7/7 in about 8 s at 64x48: running mean =
  arithmetic mean of 8 separate samples (5e-7); RMS vs a 4096-spp reference 1.315 / 0.651 / 0.334 / 0.164 / 0.084
  at 1 / 4 / 16 / 64 / 256 spp (1/sqrt(N)); the same seed every frame leaves 64 spp bit-identical to 1 spp; an 8-bit
  target improves to 256 spp, then drifts up (RMS 0.379 at 1024, bias +0.34); after a view change the image equals a
  fresh 1-spp render, and without the reset it is the 32/33 + 1/33 blend (to 5e-7); a CPU model of fp16
  accumulation drifts up past 2458 samples; 0.8 ms per sample at 64x48 on llvmpipe. The 1024-spp gallery still
  (800x600) renders in about 20 s and was inspected. Untested: real fp16 targets, a browser, WebGL2.
- Rendered once outside verify.sh: the `onBeforeCompile` and `ShaderPass` vignette snippets (both worked with r162).
