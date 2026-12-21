# Sources

Only pages and files actually opened while writing this skill (2026-12). Web pages were read as data.

## Web

- https://www.github.com/mrdoob/three.js/releases/tag/r163 (release notes: WebGL 1 support removed)
- https://threejs.org/docs/pages/WebGLRenderer.html.md (renderer options, WebGL 2 requirement, preserveDrawingBuffer)
- https://threejs.org/docs/pages/ShaderMaterial.html.md (built-in uniforms/attributes, glslVersion)
- https://threejs.org/docs/pages/RawShaderMaterial.html
- https://threejs.org/manual/en/installation.html (importmap + CDN, `three/addons/`)
- https://threejs.org/docs/pages/UnrealBloomPass.html (parameters; tone mapping recommendation)
- https://threejs.org/manual/pages/post-processing.html (EffectComposer, RenderPass, OutputPass order)
- https://threejs.org/manual/en/tips.html (taking a screenshot of the canvas: preserveDrawingBuffer or capture right after render)
- https://threejs.org/docs/pages/InstancedMesh.html
- https://threejs.org/docs/pages/BufferGeometry.html
- npm registry metadata for `three` (latest = 0.187.0), via `npm view three version`

## Local package sources (npm three@0.187.0 in scripts/node_modules/three-latest, three@0.162.0 in scripts/node_modules/three)

- package.json `exports` (`./addons/*`, `./examples/jsm/*`, `./webgpu`, `./tsl`)
- src/renderers/webgl/WebGLProgram.js (ShaderMaterial vs RawShaderMaterial prefixes, `#version 300 es`, GLSL1 compatibility defines)
- src/renderers/WebGLRenderer.js (`preserveDrawingBuffer = false`, `outputColorSpace` default, `compile`/`compileAsync`, `debug.checkShaderErrors`)
- src/renderers/webgl/WebGLCapabilities.js (precision fallback, maxTextureSize, half-float support check)
- src/core/Clock.js (deprecated since r183) and src/core/Timer.js (`update(timestamp)`, `getDelta`, `getElapsed`)
- src/math/ColorManagement.js (`enabled: true`)
- src/materials/LineBasicMaterial.js (`linewidth` ignored by WebGL/WebGPU)
- src/renderers/shaders/ShaderLib/points.glsl.js and src/renderers/webgl/WebGLMaterials.js (PointsMaterial `scale = height * 0.5`)
- src/renderers/shaders/ShaderLib/meshphysical.glsl.js (`begin_vertex`, `color_fragment` chunks)
- examples/jsm/postprocessing/{EffectComposer,UnrealBloomPass,OutputPass,ShaderPass,AfterimagePass}.js
- examples/jsm/misc/GPUComputationRenderer.js (API and usage comment)
- examples/jsm/utils/BufferGeometryUtils.js (`mergeGeometries`)

## Curves, tubes and fat lines (read locally, 2026-12-20)

- three 0.162.0 and 0.187.0 npm sources: `src/extras/curves/CatmullRomCurve3.js` (centripetal default, chordal,
  catmullrom with tension 0.5), `src/extras/core/Curve.js` (`arcLengthDivisions = 200`, `getPointAt` via
  `getUtoTmapping`, `getSpacedPoints`, `computeFrenetFrames`), `src/geometries/TubeGeometry.js` (rings from
  `getPointAt(i / tubularSegments)`), `examples/jsm/lines/LineMaterial.js` and `LineSegments2.js` (pixel
  `linewidth` over `resolution`; r187's `onBeforeRender` sets resolution from the viewport, r162 has none),
  `src/materials/LineBasicMaterial.js` in r187 (doc: WebGL renders line primitives 1 px wide) and the
  `state.setLineWidth` calls in both builds.

## MarchingCubes (2026-12-21)
- three 0.162.0 npm source `examples/jsm/objects/MarchingCubes.js` (read locally): field on resolution^3, `addBall`
  adding strength / d^2 - subtract where positive with ball coordinates over `size`, `isolation = 80`, vertices at
  (x - halfsize) / halfsize, normals from central differences, `posnormtriv` writing past `maxPolyCount` into
  typed arrays (ignored) with a console warning, `update()` skipping the outer cells. MIT; used as a dependency.
- https://threejs.org/docs/pages/MarchingCubes.html -- constructor parameters and defaults (`maxPolyCount` 10000),
  `isolation` 80, `addBall`, `addPlaneX/Y/Z`, `blur`, `reset`, `update`.
- https://discourse.threejs.org/t/change-the-size-of-marchingcubes-meta-balls-volume/59706 -- a maintainer's note that
  the example was not designed as a general metaball modeller and slows past about 10 balls.

## Progressive accumulation (2026-12-21)
- https://cdn.jsdelivr.net/npm/three-gpu-pathtracer@0.0.24/README.md -- three-gpu-pathtracer's API: `renderSample()`
  adds one sample, `samples` counts them, `reset()` restarts, tiles, `minSamples` before display, a fade-in.
  The page does not say how samples are combined. Nothing copied.
- https://gamedev.net/shaderlab/43-progressive-path-tracer/ -- a Shadertoy-style progressive path tracer: a
  feedback buffer mixed with weight 1/N, the count kept in one pixel's alpha because the frame counter wraps,
  seeds from pixel, time and frame. Nothing copied.

## Libraries used by the verification harness

- headless-gl (`gl` 8.x on npm): WebGL 1 only; no OES_texture_half_float, handled by a shim in scripts/render.mjs
- @napi-rs/canvas (PNG encoding and downscaling)
