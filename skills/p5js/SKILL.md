---
name: p5js
description: Writes p5.js 2.x sketches (generative art, animation, interactive canvas pieces, data-driven drawings) the correct 2.x way (async setup instead of preload, splineVertex, bezierOrder, mouseButton.left), seeded so every image is reproducible, with a browser viewer template (seed navigation + save PNG) and a headless Node renderer that turns a sketch into PNG stills or frame sequences without a browser, including WEBGL mode (lights, materials, shader hooks) on headless-gl. Use when the user asks for a p5.js / p5 / Processing-style sketch, generative or algorithmic art in the browser, creative coding canvas, a quick visual prototype, poster or pattern made with code, an animated loop, or says 피오파이브, 제너러티브 아트, 크리에이티브 코딩 스케치. For GPU per-pixel work use the glsl-shaders skill; for 3D scenes use threejs.
---

# p5.js 2.x sketches

## When to use
- 2D generative stills, posters, patterns, animated loops, interactive canvas toys, teaching-style sketches.
- Fast prototyping of any algorithm from the generative-algorithms skill.
- Not for heavy per-pixel effects at 60 fps (glsl-shaders) or real 3D scenes (threejs).

## Quick start
```bash
cp templates/index.html templates/sketch.js <project>/        # browser: open index.html via any static server
(cd scripts && npm install)                                     # once: jsdom + @napi-rs/canvas + p5@2.4.0
node scripts/render.mjs <project>/sketch.js --out out.png --seed 42              # headless still
node scripts/render.mjs sketch.js --frames 120 --out frames/f_%04d.png            # headless frames
bash scripts/verify.sh                                           # re-render all examples -> gallery/p5js/
```
Then look at the PNG (open the image) before telling the user it is done.

## Workflow
1. **Pin the idea in one sentence + parameters** (palette, density, scale, motion). Put tunables in one `P` object.
2. **Start from `templates/sketch.js`.** Keep the `SEED` line: `window.CC_SEED` (headless) > `?seed=` (browser) > random.
3. **Seed every source**: `randomSeed(SEED); noiseSeed(SEED);` Never use `Math.random()`.
4. **Static art** → draw in `setup()` and call `noLoop()`. **Animation** → `draw()` driven by `frameCount`.
5. **Render headless and look at the result**; iterate on composition (see references/patterns.md heuristics).
6. **Deliver**: `index.html` + `sketch.js` (+ the rendered PNG / frames). For video/GIF/print, see the export-and-delivery skill.

## p5.js 2.x rules (most online examples are 1.x — do not copy them blindly)
- No `preload()`. Use `async function setup(){ img = await loadImage('a.png'); }`.
- `curveVertex` → `splineVertex`; 6-arg `bezierVertex` → `bezierOrder(3)` + one point per `bezierVertex` call.
- `mouseButton.left` instead of `mouseButton === LEFT`; prefer `keyIsDown(UP_ARROW)`.
- `textSize(s)` before `font.textToPoints(str, x, y, opts)` (no size argument).
- `createVector(0, 0)` not `createVector()`. Dict/array helpers (`append`, `subset`, `createStringDict`) are gone.
- Full table: references/p5-v2-changes.md. If the user's project pins p5 1.x, write 1.x code and say so.

## Core patterns (details in references/patterns.md)
- Trails: draw a translucent rect over a persistent `createGraphics` layer each frame.
- Glow/gradients/dashes: use `drawingContext` (raw Canvas2D).
- Pixel effects: `pixelDensity(1)` then `loadPixels()` / `updatePixels()`.
- Many shapes: batch inside one `beginShape()`; keep static art out of `draw()`.
- Seamless loops: integer multiples of `TWO_PI * t` or noise sampled on a circle.

## Examples (all render headless; outputs in gallery/p5js/)
| File | Shows |
|---|---|
| examples/flow-field.js | noise flow field, 1,400 particle polylines, palette with alpha |
| examples/ridgelines.js | noise ridgelines with occlusion by filled shapes |
| examples/recursive-subdivision.js | recursive rectangle splitting, restrained palette |
| examples/grain-gradient.js | soft blobs + film grain through `pixels[]` |
| examples/orbit-loop.js | seamless 120-frame loop driven by `frameCount` |
| templates/sketch.js | async-setup starter used by templates/index.html |
| examples/webgl/lit-forms.js | WEBGL: seeded lit primitives, three lights, Phong materials, a vertex-ripple hook, 120-frame loop |
| examples/webgl/reaction-diffusion.js | WEBGL: Gray-Scott on the GPU with FLOAT framebuffer ping-pong and a palette shader |

## WEBGL mode (headless)
`scripts/render-webgl.mjs` renders `createCanvas(w, h, WEBGL)` sketches on headless-gl under xvfb, same flags as
`render.mjs`. headless-gl is WebGL 1, so p5 2.4 falls back from WebGL 2 by itself (`webglVersion` is `'webgl'`);
WebGL-2-only features cannot be tested here. `scripts/check_webgl.py` measures the pixels (origin at the centre,
default camera 1:1 at z = 0, Lambert shading, depth test, a `baseMaterialShader().modify()` vertex hook).
```bash
node scripts/render-webgl.mjs examples/webgl/lit-forms.js --out lit.png --seed 7
python3 scripts/check_webgl.py           # 9 pixel checks
```
- Lights: `ambientLight`, `directionalLight(r, g, b, dx, dy, dz)`, `pointLight`; materials `specularMaterial`,
  `shininess`. Diffuse light is scaled by a fixed 0.73 in p5's shader (a white sphere lit head-on peaks at 186, not 255).
- Shader hooks (p5.strands, beta): `baseMaterialShader().modify({...})` with a `uniforms` map such as
  `{'float uTime': () => frameCount / 120}` and a hook key `'Vertex getWorldInputs'` whose value is a GLSL string
  `(Vertex inputs) { ...; return inputs; }`; then `shader(s)` before drawing (see `examples/webgl/lit-forms.js`).
- Default camera: eyeZ 800, fov = 2 atan(height / 2 / 800), so shapes at z = 0 keep their 2D pixel sizes.
- GPU simulations: two `createFramebuffer({format: FLOAT, density: 1, textureFiltering: NEAREST, depth: false})`
  buffers, draw a `plane()` into one with `createShader(vert, frag)` reading the other via `setUniform('uState', fb)`,
  then swap (`examples/webgl/reaction-diffusion.js`). Use `gl_FragCoord.xy / res` for exact texel lookups.
- Post effects: `createFilterShader(frag)` gets `tex0`, `texelSize`, `canvasSize`, `vTexCoord`; `filter(s)`.

## Gotchas
- `render.mjs` supports **global mode** and the **2D renderer**; use `render-webgl.mjs` for `WEBGL`. DOM/UI
  (`createSlider`, video capture, sound) are browser-only: test those in a browser.
- Keep simulation state in FLOAT framebuffers: the default 8-bit ones round every step (a Gray-Scott run was 0.29
  off after 200 steps, against 5e-7 for FLOAT).
- p5 2.4's built-in `filter(INVERT/BLUR/...)` and `buildFilterShader` fail on a WebGL 1 context (old devices, this
  harness): the base filter shader writes `OUT_COLOR.rgb *= outColor.a` and `outColor` exists only under WebGL 2.
  `createFilterShader()` with your own GLSL works on both.
- Under jsdom the sketch runs in another JS realm: typed arrays it makes are not Node's, and headless-gl rejects
  them (bufferData INVALID_VALUE, nothing drawn). `render-webgl.mjs` copies them across; reuse it rather than a bare
  `gl` context.
- In headless mode `requestAnimationFrame` is off; frames advance only via the renderer, so time must come from `frameCount`.
- `pixelDensity` defaults to the display density in the browser (2 on Retina): saved PNGs are then 2× the canvas size.
- Canvas sizes above ~8k px per side can fail in browsers; for print, tile or render vector output (plotter-svg skill).

## Verification status
Run here on 2026-12-12 (Linux, Node 22, p5 2.4.0, jsdom 31 + @napi-rs/canvas 1.2):
- `bash scripts/verify.sh` → all 5 examples and the template render (grayscale stddev 28–88, none blank),
  a 3-frame sequence of orbit-loop has differing frames, and rendering flow-field twice with seed 3 gives
  pixel-identical PNGs. Result: `verify: ALL PASSED`.
- `templates/index.html` inline script parses (`new Function`), but the page itself was **not opened in a real
  browser** (no browser available here). DOM controls, sound and webcam are untested.
- WEBGL (added 2026-12-20, headless-gl 8.1.6 under xvfb): `check_webgl.py` 6/6 - WebGL 1 fallback, ortho
  rect(-50, -25, 100, 50) fills exactly x 50..149, y 50..99 with pure red and `get()` reads it back; default
  perspective covers the same pixels at z = 0; Lambert sphere = 0.73 x 255 n_z (mean error 0.26 levels);
  depth test; a `getWorldInputs` hook adding 40 to x shifts the silhouette 40.00 px; lit-forms same seed identical,
  other seed different; frames 10/20/30 differ. Framebuffers (added 2026-12-20, 9/9): a framebuffer and a
  createGraphics texture read back exactly; GPU Gray-Scott ping-pong = NumPy float32 to 5.1e-7 after 200 steps, 8-bit
  framebuffers 0.286 off; createFilterShader invert gives 255 - c exactly; built-in filter(INVERT) fails on WebGL 1
  ('outColor' undeclared); no depth textures in headless-gl (p5 falls back). Untested: WebGL 2 features, textures from loaded images and text in
  WEBGL, built-in filters on WebGL 2, a real GPU/browser.
