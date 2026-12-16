---
name: web-2d-and-cad
description: 2D vector and canvas graphics on the web plus parametric CAD for fabrication, run headless in Node and checked. canvas-sketch posters in print units, thi.ng dithering and AxiDraw pen-plotter commands, Fragment (fragment-tools) sketches with props, lifecycle and seamless loops, Paper.js boolean path operations, Two.js, Zdog pseudo-3D, Rough.js hand-drawn style, Pixi.js, Pts.js, Fabric.js editors, Maker.js laser/CNC drawings exported to SVG and DXF with kerf compensation and finger joints, JSCAD parametric solids exported to STL with watertight/manifold and volume checks, thi.ng/umbrella, F3 SDF forms, Turtletoy, JOY.JS-style click-built programs and tixy.land 16x16 dot sketches. Use for vector graphics, dithering, 디더링, pen plotter, 펜 플로터, AxiDraw, 벡터 그래픽, SVG, canvas, laser cutting, 레이저 커팅, CNC, DXF, 3D printing, 3D 프린팅, STL, parametric design, 파라메트릭 디자인, CSG, SDF to mesh, kerf, finger joint box, generative poster, hand-drawn sketch style, turtle graphics, tixy, JOY.JS, canvas-sketch, Fragment, fragment-tools, Paper.js, Maker.js, JSCAD, OpenJSCAD, Rough.js, Zdog, Two.js, Pixi.js, Pts.js, Fabric.js.
---

# Web 2D graphics and parametric CAD

Node scripts that draw with the common 2D web libraries and produce files a machine can use:
PNG/SVG for screens and plotters, DXF/SVG for laser and CNC, STL for 3D printing. Each example
checks its own output (areas, entity counts, mating edges, watertightness, volume, determinism).

## When to use
- Posters, prints and vector art from code (canvas-sketch, Paper.js, Two.js, Rough.js, Zdog).
- Laser-cut or CNC parts: panels, boxes, stencils (Maker.js -> DXF/SVG).
- 3D-printable parametric objects: vases, enclosures, lanterns (JSCAD -> STL).
- Interactive editors and sprite-heavy canvases in a browser (Fabric.js, Pixi.js, Pts.js).
- Pen-plotter path work -> the plotter-svg skill. p5.js sketches -> the p5js skill.

## Quick start
```bash
(cd scripts && npm install)                                   # once: see scripts/package.json
node examples/makerjs_panel.cjs --out panel                    # panel.svg + panel.dxf, prints checks
python3 scripts/svg2png.py panel.svg panel.png 1000 '#f6f3ec'  # look at it
node examples/jscad_twist_vase.cjs --out vase.stl
python3 scripts/stl_tool.py vase.stl --png vase.png --expect-volume 155146.9732 --tol 1e-5
python3 examples/f3_sdf/f3.py examples/f3_sdf/vessel.f3.py --png v.png --stl v.stl --obj v.obj   # F3-style SDF form
python3 examples/f3_sdf/f3.py examples/f3_sdf/vessel.f3.py --watch --png v.png                  # live: re-runs on save
bash scripts/verify.sh                                         # everything -> <repo>/gallery/web-2d-and-cad
```
Open the PNG and look at it before telling the user it is done.

## Pick the job
| Want | Start from | Core idea |
|---|---|---|
| Laser-cut panel with cut + engrave layers | `examples/makerjs_panel.cjs` | Maker.js models, layers, toSVG/toDXF in mm |
| Press-fit finger-joint box | `examples/makerjs_finger_box.cjs` | complementary depth profiles, `model.outline` for kerf, shelf nesting |
| Boolean shapes (logos, stencils, venn) | `examples/paper_boolean.cjs` | Paper.js unite/intersect/subtract/exclude, area checks |
| Hand-drawn / sketchy illustration | `examples/rough_sketch.cjs` | Rough.js generator + toPaths, seeded |
| Print poster in cm at a set ppi | `examples/canvas_sketch_poster.js` (+ `canvas_sketch_shim.cjs`) | canvas-sketch settings/units |
| Looping animation with GUI props (Fragment) | `examples/fragment_sketch.js` (+ `fragment_shim.mjs`) | named exports props/init/resize/update, `duration` -> playhead |
| Flat pseudo-3D illustration | `examples/zdog_scene.cjs` | Zdog Anchor + renderGraphCanvas |
| SVG-or-canvas scene graph | `examples/two_scene.cjs` | Two.js groups, canvas renderer in Node |
| Turtle / L-system line art | `examples/turtle_hilbert.cjs` | Turtletoy-compatible Turtle + walk(i) |
| Beginner tool: edit a program by clicking, share it as a link (JOY.JS) | `examples/joy_turtle.cjs` | typed fields + action lists, step previews, program data in the URL hash |
| Seeded geometry poster with clipping and hulls (thi.ng/umbrella) | `examples/thing_geom_poster.mjs` | `@thi.ng/geom` shapes, `clipConvex`, `convexHull`, `asSvg(svgDoc(...))`, `@thi.ng/random` seeds |
| Dithering for print and stipple for a pen plotter (thi.ng/umbrella) | `examples/thing_dither_plot.mjs` | `@thi.ng/pixel-dither` Floyd-Steinberg / Atkinson / Bayer, `@thi.ng/geom-axidraw` + `@thi.ng/axidraw` on `MOCK_SERIAL` |
| Tiny formula animations | `examples/tixy.cjs` | f(t, i, x, y) on a 16x16 grid |
| 3D-printable parametric solid | `examples/jscad_twist_vase.cjs` | extrudeLinear with twist: strictly manifold |
| CSG part (holes, unions) | `examples/jscad_lantern.cjs` | subtract/union; closure check, T-junctions |
| Form from functions (F3-style): blends, morphs, lattices, materials -> STL/OBJ | `examples/f3_sdf/vessel.f3.py` + `f3.py` | live-coded SDF scene, sphere-traced preview, marching tetrahedra mesh |
| Tiny creative-coding loop on a 2D context (sketch.js) | `examples/sketchjs_jsdom.mjs` | `Sketch.create({ setup, update, draw, mousemove })`: the sketch is the context; run in jsdom with a manual rAF |
| Sprites / particles in WebGL (headless, checked) | `examples/pixi_node_particles.mjs` | Pixi 8 via `@pixi/node` under xvfb-run: Graphics, blend modes, ParticleContainer, RenderTexture + extract |
| Sprites / particles in WebGL (browser page) | `examples/browser/pixi_particles.html` | Pixi v8 `await app.init()` |
| Pointer geometry study | `examples/browser/pts_pointer.html` | Pts quickStart, space/form |
| Drag-and-drop editor (headless, checked) | `examples/fabric_poster_editor.mjs` | Fabric 7 `fabric/node`: StaticCanvas render, mouse-event drag on Canvas, Group, toJSON/loadFromJSON, toSVG, Grayscale filter |
| Drag-and-drop editor (browser page) | `examples/browser/fabric_editor.html` | Fabric canvas, toSVG |

## Workflow
1. Fix units and output first: mm for fabrication (Maker.js `unitType.Millimeter`, JSCAD in mm),
   cm/in + ppi for print (canvas-sketch), px for screen.
2. Build geometry as data (Maker.js models, JSCAD geometries, Paper paths); keep parameters in one
   object at the top so the design stays parametric.
3. Check the geometry numerically before rendering: closed chains, areas, mating edges, volume.
4. Export (SVG/DXF/STL), then re-read the exported file independently (verify.sh re-parses DXF
   entities and SVG elements; `stl_tool.py` re-reads the STL).
5. Rasterize a preview (svg2png.py, stl_tool.py --png) and look at it.

## Rules that bit here
- Paper.js circles are cubic Beziers: area +0.028 % over pi r^2. Compare against polygons or
  Bezier-calibrated values.
- Rough.js: pass `seed` per shape; `fillStyle: 'dots'` is not reproducible (uses Math.random());
  round `toPaths()` coordinates or the SVG balloons (7 MB -> 0.2 MB here).
- cairosvg ignores `hsl()` colours (blank PNG): write hex.
- Turtle `jump()` starts a new pen-down path; take the longest path, not `paths[0]`.
- Maker.js `model.outline(m, kerf/2)` adds an ARC at every convex corner (216 in the box).
- JSCAD CSG output has T-junctions: a strict edge-pair test fails even when the solid is fine.
  Use `stl_tool.py --allow-tjunctions` (closure residual < 1e-6) and say so, or build without
  booleans when a strictly manifold mesh is required.
- A twisted extrusion's volume error is first order in the step count (non-planar quads).

## Headless notes
- paper-jsdom: geometry + SVG export, no raster; rasterize the SVG.
- Two.js: `Two.Utils.polyfill(canvas, Image)` with @napi-rs/canvas, `type: Two.Types.canvas`.
- Zdog: skip `Illustration`; `anchor.updateGraph(); anchor.renderGraphCanvas(ctx)`.
- canvas-sketch: the shim runs a sketch body only; use the real CLI for exports and animation.
- Fragment: the shim runs the documented 2d lifecycle (init return spread into later hooks,
  `fps = 0` = one update, `duration` -> playhead/playcount/frame); use `npx fragment sketch.js` for
  the GUI, hot reload and image/video export.
- Fabric: `import * as fabric from 'fabric/node'` gives a jsdom window and node-canvas; `StaticCanvas` to
  render, `Canvas` for interaction (dispatch jsdom `MouseEvent`s on `upperCanvasEl`, moves/ups on the document).
  Fabric 7 defaults `originX/originY` to `'center'`: `left/top` are the object's centre, not its corner.
- Pixi in Node: `@pixi/node` (pixi.js 8 + headless-gl + node-canvas). Run under `xvfb-run -a`: without an X server
  headless-gl returns no context and `app.init()` crashes. It is WebGL 1 (`renderer.context.webGLVersion === 1`).
  The package has no default export: `import * as PIXI` from its `index.mjs`.
- Pixi `extract.pixels(container)` crops to the container's bounds (a 40x60 rect gives 40x60 px). To read canvas
  coordinates, render into a full-size `RenderTexture` and extract with `frame: new Rectangle(0, 0, W, H)`.
- Pixi `ParticleContainer`: only `position` is dynamic by default. A change to alpha, tint, scale or rotation is not
  drawn until `container.update()`; list it in `dynamicProperties` if it changes every frame. One blend mode per container.
- sketch.js: the returned sketch is the `CanvasRenderingContext2D` itself (draw with `this.fillRect` in `draw`).
  `Sketch.create()` runs setup, resize, update and draw once at once, before any animation frame. `fullscreen`
  defaults to true and overrides `width`/`height`; pass `fullscreen: false`. Every mouse callback also fires its
  touch twin (mousedown -> touchstart and back), so handle one of each pair. `globals` (default true) writes
  `PI`, `sin`, `random`, `map`, `lerp`... onto `window`. Its loop reads `new Date()`, so stub `Date` and
  `requestAnimationFrame` in jsdom for repeatable frames; window blur pauses it (`autopause`).
- Pts: browser only here.

## Where to look next
- references/libraries.md: library table, headless recipes, canvas-sketch, Fragment, thi.ng/umbrella,
  Turtletoy, tixy.land.
- references/fabrication.md: units, layers, kerf, finger joints, DXF, STL manifold, T-junctions,
  volume checks, previews.
- references/sdf-modelling.md: F3-style form from function: scene files, operators, meshing, materials, export.
- references/sources.md: what each claim rests on.

## Verification status
`bash scripts/verify.sh` (run here, all passed; numbers from that run):
- Maker.js panel: 160x110 mm, 15/15 closed chains, DXF LINE 76 / ARC 6 / CIRCLE 6 (re-parsed).
- Finger box 120x80x50, t=3, kerf 0.15: mating error 0, 6/6 closed outlines, sheet 246.15 x
  192.15 mm, DXF LINE 408 + ARC 216 (re-parsed).
- Paper.js booleans vs analytic (Bezier-calibrated): unite 9.9e-5, intersect 4.1e-4, subtract and
  exclude 2.6e-4; polygon subtract exact (1.8e-16); Bezier circle vs pi r^2 +2.8e-4.
- Rough.js: 95 shapes -> 188 paths; same seed byte-identical, other seed differs.
- Hilbert order 6: 4095 segments = 4^6 - 1, length exact. tixy f = x - y: 120 / 16 / 120.
- canvas-sketch shim: A4 at 100 ppi -> 827x1169 px.
- JOY.JS-style turtle: a 4 x (forward, turn 90) square closes exactly; the example runs 765 actions
  into 264 segments; a preview stops after N actions; the program survives a URL round trip (323
  chars) with identical pixels; out-of-range numbers clamp; unknown actions, bad options, missing
  fields and text in number fields are refused.
- Fragment shim self-test: hooks run init -> resize -> update, the step from the last frame back to
  frame 0 matches an ordinary step (4.51 vs 4.43 mean diff), props change the picture, number props
  clamp to max, unknown options are rejected, filenamePattern sees props, same time = same pixels.
- Twist vase STL: 1704 triangles, 0 open edges, Euler 2, closure 6e-18, volume matches JSCAD
  (4e-6); vs analytic area x height 4.2e-3 (60 steps; 1.8e-2 at 15, 1.0e-3 at 240).
- Lantern STL: 13103 triangles, 1715 T-junction edges (strict test fails), closure 8e-8, volume
  matches JSCAD (1e-5) -> passes with `--allow-tjunctions` only.
- thi.ng/umbrella poster (2026-12-15, @thi.ng/geom 8.3.39): circle, star, N-gon, clipConvex and convexHull
  areas match closed forms; 20 clipped poster shapes match our own shoelace area; the hull holds all 60
  cloud points; same seed gives an identical SVG, another seed differs. `offset()` on a polygon was
  found to edit its input and is printed as a gotcha.
- thi.ng dithering and AxiDraw (2026-12-16, @thi.ng/pixel-dither 1.1.209, @thi.ng/axidraw 1.1.197, geom 8.3.41):
  `thing_dither_plot.mjs` passes 22 checks. Floyd-Steinberg, Atkinson and 8x8 Bayer equal our own integer
  reference on all 16384 pixels; on flat fields FS stays within 0.013 of L/255, Atkinson turns L <= 32 black and
  L >= 224 white, 2-colour Bayer doubles contrast (coverage clamp(2L/256 - 0.5, 0, 1), exact to the matrix count)
  and input remapped to 64 + L/2 restores the tone. On MOCK_SERIAL: 1290 pen downs = 1288 dots + 2 outlines,
  draw distance = the two perimeters, every XM duration matches, nearest-neighbour order travels 4930 mm vs 11337
  mm raster; grid-snapped moves return exactly home, sub-step jitter leaves the carriage 0.32 mm off after 1391
  moves. The PNG renders twice identically. (The poster also re-runs unchanged on geom 8.3.41.)
- F3-style SDF modeller (2026-12-15): self-test meshes a sphere (watertight, Euler 2, volume error 0.08%,
  vertices within 0.0006 of r), a torus (Euler 0, volume within 0.2%), box minus sphere (Euler -8, genus 5,
  volume within 0.6%); smooth blend adds volume over a hard union; morph endpoints equal their inputs; two
  materials reach the mesh. Control: an alternating tetrahedron split leaves 56264 open edges. The vessel at
  res 80: 171224 faces, watertight in `stl_tool.py` too, same volume (1.5756) in both, OBJ with 3 material
  groups, preview byte-identical on re-render, `--watch` re-ran on save and the preview changed.
- SVG element counts re-parsed; rough_sketch, tixy and the lantern STL re-render byte-identical;
  every PNG passes `scripts/check_image.py`.

- Fabric.js 7.4.0 (2026-12-15) via `fabric/node` (node-canvas 3.2.5): `fabric_poster_editor.mjs` passes 10 checks.
  A rect's centre pixel equals its fill; a 45-degree 120x40 rect's bbox is (w+h)/sqrt2 = 113.137085; mouse events on the
  interactive Canvas drag the sun by exactly the pointer delta (-73, 41), select it and fire one `object:modified`,
  while a drag on empty canvas moves nothing; a group scaled x2 doubles a child's distance (44 -> 88); toJSON ->
  loadFromJSON renders with 0 differing bytes; toSVG through cairosvg differs from Fabric's render by mean 0.016
  (0.007% of pixels off by >48), the sun moved 60 px gives 6.2%; Grayscale (Canvas2dFilterBackend) makes r = g = b.

- PixiJS 8.23.0 via @pixi/node 8.0.0 under xvfb-run (2026-12-16): `pixi_node_particles.mjs` passes 6 checks. The renderer is
  WebGL 1 through headless-gl; a Graphics fill reads back exactly (#ff3366) and the background too; 50 % green over the
  background is src*a + dst*(1-a) within 1; two 'add' rects give bg + colour and bg + 2 colours in the overlap, 'normal'
  gives the top colour; 19,200 tinted 4x4 particles tile the canvas and every cell centre equals its tint; alpha 0 on every
  7th particle draws nothing new before `update()` and hides exactly those cells after it; `extract.pixels(container)`
  returns 40x60 for a 40x60 rect; the poster (176,923 particles, one additive ParticleContainer) renders twice identically.

- sketch.js 1.1.3 (2026-12-16) unchanged in jsdom 31 + node-canvas: `sketchjs_jsdom.mjs` passes 9 checks. fillRect on the
  sketch reads back #ff3366; fullscreen takes the window (1024x768), `fullscreen:false` keeps 200x120; create() runs
  setup, resize, update, draw at once, then update before draw each frame, 3 frames of 20 ms give dt 20 and millis 60;
  autoclear leaves 1 of 4 dots, autoclear:false keeps 4; interval 3 draws on frames 0, 3, 6, 9; mouse events fire
  their touch twins and a touchstart fires mousedown too, mouse (45,32) dx 15 dy -8, dragging follows down/up; keys
  SPACE/32/A; blur pauses and focus resumes; globals map/lerp/random(array) check; seeded poster renders twice identically.

**Not tested:** F3 itself (Mac app, off sale since 2020), its GPU renderer and material export; JOY.JS itself (a browser library); the canvas-sketch CLI/runtime; the Fragment CLI/GUI, its p5/three/fragment-shader
renderers and its exports; Pixi.js, Pts.js, Fabric.js and sketch.js in a browser (sketch.js retina mode and its WEBGL/DOM types too) (browser examples are
only syntax-checked: no browser here; Pixi's and Fabric's Node builds are run, see above), Pixi's WebGPU renderer, WebGL 2 features, text and Assets loading in Node, Fabric text editing (IText/Textbox
keyboard input), touch gestures and the WebGL filter backend; paper-jsdom-canvas; thi.ng `@thi.ng/hiccup-svg` and a real AxiDraw on a serial port (the plot is checked on `MOCK_SERIAL` only); slicer import of the STLs; real laser/CNC/printer runs.
