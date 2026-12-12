# Core setup: importmap, renderer, loop, resize, colour

Checked against three 0.187.0 sources (`node_modules/three-latest`) and the docs listed in sources.md.

## Loading three without a bundler

```html
<script type="importmap">
  { "imports": {
      "three": "https://cdn.jsdelivr.net/npm/three@0.187.0/build/three.module.js",
      "three/addons/": "https://cdn.jsdelivr.net/npm/three@0.187.0/examples/jsm/" } }
</script>
<script type="module">
  import * as THREE from 'three';
  import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
</script>
```

- Pin one exact version in both entries. Addons import `'three'` themselves, so a mismatch loads two copies
  of three and breaks `instanceof` checks.
- `three/addons/*` maps to `examples/jsm/*` (the package.json `exports` has both spellings).
- Serve over http (`npx serve .`, `python3 -m http.server`); `file://` blocks module scripts.
- With npm + a bundler: `npm i three` and the same import specifiers.
- `three/webgpu` (WebGPURenderer + TSL node materials) also exists. This skill targets `WebGLRenderer`
  and GLSL; do not mix WebGPU node materials with `ShaderMaterial`.

## Version facts

- WebGL 1 support was removed in r163. Current releases need WebGL 2; `ShaderMaterial` code is compiled
  as GLSL ES 3.00 with compatibility defines (see shaders.md).
- `THREE.Clock` is deprecated since r183 (constructor warns). Use the timestamp passed to the
  `setAnimationLoop` callback, or `THREE.Timer`:
  ```js
  const timer = new THREE.Timer();
  renderer.setAnimationLoop((ms) => { timer.update(ms); const t = timer.getElapsed(), dt = timer.getDelta(); /* ... */ });
  ```

## The sketch pattern used in this skill

Put everything that draws in `export function sketch({ renderer, width, height, pixelRatio })` that
returns `{ camera, render(t, dt), resize(w, h), stateful? }` and never touches `window`/`document`.
A browser-only `start()` creates the renderer, controls, listeners and loop and ends the file with
`if (!globalThis.HEADLESS) start();`. This keeps one file runnable in a browser and in `scripts/render.mjs`.

Rules that make output deterministic and exportable:
- Animate from `t` (seconds), not from accumulated `+= 0.01` per frame, unless the sketch is a
  simulation (then set `stateful: true` and step a fixed `dt`).
- Seed every random number (`mulberry32(seed)` / Park-Miller), never `Math.random()` for layout.

## Renderer

```js
const renderer = new THREE.WebGLRenderer({ antialias: true });   // alpha, preserveDrawingBuffer: see export-performance.md
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));     // cap: 3x DPR phones cost 9x the pixels
renderer.setSize(window.innerWidth, window.innerHeight);          // also sets canvas CSS size
document.body.appendChild(renderer.domElement);
renderer.setAnimationLoop((ms) => { app.render(ms / 1000); });    // rAF wrapper, also drives WebXR
```

Resize: `renderer.setSize(w, h)`, then `camera.aspect = w / h; camera.updateProjectionMatrix()`, then resize
every render target and composer to the drawing-buffer size (`renderer.getDrawingBufferSize(v)` = CSS size
times pixel ratio). Pixel-based uniforms (`iResolution`, point sizes) must use drawing-buffer pixels.

## Colour management (defaults)

- `ColorManagement.enabled` is `true`; `renderer.outputColorSpace` defaults to `SRGBColorSpace`.
- Hex and CSS colours (`new THREE.Color(0xff6a3d)`) are treated as sRGB and converted to linear for lighting.
- Colour textures (albedo, emissive, UI images) need `tex.colorSpace = THREE.SRGBColorSpace`. Data textures
  (normal, roughness, positions) stay `NoColorSpace`.
- Tone mapping (`renderer.toneMapping = THREE.ACESFilmicToneMapping`, `AgXToneMapping`, `NeutralToneMapping`)
  and the sRGB encode are applied by built-in materials. A `ShaderMaterial` gets them only if its fragment
  shader ends with `#include <tonemapping_fragment>` and `#include <colorspace_fragment>`.
- When rendering into a render target, the renderer skips tone mapping and encoding; with EffectComposer put
  `OutputPass` last so they happen once at the end.

## Cameras and controls

- `PerspectiveCamera(fov, aspect, near, far)`: keep `far / near` modest (e.g. 0.1 .. 100) to avoid z-fighting.
- `OrthographicCamera(-1, 1, 1, -1, 0, 1)` + `PlaneGeometry(2, 2)` + a vertex shader that writes
  `gl_Position = vec4(position.xy, 0.0, 1.0)` is the full-screen-quad recipe.
- `OrbitControls(camera, renderer.domElement)`; with `enableDamping = true` call `controls.update()` every frame.

## Lights and materials, quick picks

- Cheap good look: `HemisphereLight(sky, ground, 1)` + one `DirectionalLight(0xffffff, 2-3)`.
- `MeshStandardMaterial({ roughness, metalness })` is PBR; `MeshPhysicalMaterial` adds clearcoat,
  transmission, iridescence; `MeshBasicMaterial` ignores lights (use for glow/emissive shapes, lines).
- Environment lighting: `scene.environment = pmrem.fromScene(new RoomEnvironment()).texture` with
  `new THREE.PMREMGenerator(renderer)` and `RoomEnvironment` from `three/addons/environments/RoomEnvironment.js`.
  (Not used in the verified examples.)

## Cleanup

Call `.dispose()` on geometries, materials, textures and render targets you replace; three does not free
GPU memory on garbage collection. `renderer.info.memory` shows live geometries and textures.
