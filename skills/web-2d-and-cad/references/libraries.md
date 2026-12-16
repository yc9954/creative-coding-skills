# 2D web libraries: which one, and how to run it headless

"Headless" below means: runs in plain Node here and writes a file that was checked. Versions are the
ones in `scripts/package.json`.

| Library | Model | Good at | Headless here | Example |
|---|---|---|---|---|
| canvas-sketch | sketch fn -> render fn, settings (dimensions, units, pixelsPerInch) | print-size posters, exports, animation loops | sketch body yes (via shim); the CLI/runtime no | `canvas_sketch_poster.js` + `canvas_sketch_shim.cjs` |
| Fragment (fragment-tools) | ES module with named exports props / init / resize / update / rendering | live GUI from props, hot reload, image/video export, 2d / p5 / three / shader renderers | 2d sketch yes (via shim); the CLI/GUI no | `fragment_sketch.js` + `fragment_shim.mjs` |
| Paper.js 0.17 | retained vector scene graph, Bezier paths | booleans (unite/intersect/subtract/exclude), path ops, SVG import/export | yes, `paper-jsdom` (geometry + SVG, no raster) | `paper_boolean.cjs` |
| Two.js 0.8 | renderer-agnostic scene graph (svg / canvas / webgl) | same code for SVG and canvas, groups, simple animation | yes, canvas renderer + `Two.Utils.polyfill` on @napi-rs/canvas | `two_scene.cjs` |
| Zdog 1.1 | flat pseudo-3D shapes, painter's sort | friendly 3D illustrations, turntables | yes, `Anchor.renderGraphCanvas(ctx)` on @napi-rs/canvas | `zdog_scene.cjs` |
| Rough.js 4.6 | generator -> drawables -> paths | hand-drawn / sketchy look, hachure fills | yes, `rough.generator()` + `toPaths()` | `rough_sketch.cjs` |
| Pixi.js 8 | WebGL/WebGPU sprite + Graphics scene graph | thousands of moving sprites, filters | no (needs a GPU context) | `browser/pixi_particles.html` (untested) |
| Pts.js | space / form / Pt vectors | pointer-driven geometry studies | no (DOM canvas) | `browser/pts_pointer.html` (untested) |
| Fabric.js 7 | interactive object canvas | editors: select, drag, scale, rotate, toSVG/toJSON | `fabric/node` (jsdom + node-canvas): rendered, dragged and round-tripped | `fabric_poster_editor.mjs` (checked), `browser/fabric_editor.html` (untested) |
| Maker.js 0.19 | plain-object models of paths (line/arc/circle) | laser / CNC drawings, DXF + SVG export, outlines (kerf) | yes | `makerjs_panel.cjs`, `makerjs_finger_box.cjs` |
| JSCAD (@jscad/modeling 2.13) | functional solid modelling, CSG | 3D-printable parametric parts, STL | yes, + `@jscad/stl-serializer` | `jscad_twist_vase.cjs`, `jscad_lantern.cjs` |

## Headless recipes (all exercised by verify.sh)
```js
// Paper.js without a browser: geometry, booleans, SVG out
const paper = require('paper-jsdom');
paper.setup(new paper.Size(800, 600));
const a = new paper.Path.Circle(new paper.Point(300, 300), 100);
const lens = a.intersect(new paper.Path.Circle(new paper.Point(380, 300), 100));
lens.area;                                        // signed; use Math.abs
paper.project.exportSVG({ asString: true });
```
- `paper-jsdom` has no raster backend: rasterize the SVG (here `scripts/svg2png.py`, cairosvg).
  `paper-jsdom-canvas` would add one but needs node-canvas (Cairo build), not tried here.
- Paper circles are 4 cubic Beziers: area of r=100 is 31424.7, +0.028 % over pi r^2. Compare
  boolean results against Bezier-based expectations, or against polygons, which are exact (1.8e-16).

```js
// Two.js into an @napi-rs/canvas Canvas
const Two = require('two.js'); const { Canvas, Image } = require('@napi-rs/canvas');
const canvas = new Canvas(900, 600); Two.Utils.polyfill(canvas, Image);
const two = new Two({ width: 900, height: 600, domElement: canvas, type: Two.Types.canvas });
/* make shapes */ two.update(); fs.writeFileSync('out.png', canvas.toBuffer('image/png'));
```
```js
// Zdog without Illustration (which wants a DOM element)
const root = new Zdog.Anchor(); /* addTo: root ... */
root.rotate.y = t; root.updateGraph();
ctx.translate(w / 2, h / 2); root.renderGraphCanvas(ctx);   // Zdog draws around the origin
```
```js
// Rough.js: no DOM needed for the generator
const gen = rough.generator();
const d = gen.rectangle(10, 10, 80, 60, { seed: 3, fill: '#e76f51', fillStyle: 'hachure' });
gen.toPaths(d);   // [{ d, stroke, strokeWidth, fill }]
```
Rough.js gotchas found here: pass `seed` on every shape for repeatable output; `fillStyle: 'dots'`
calls `Math.random()` inside the dot filler (read in the 4.6.6 bundle), so it is not reproducible
even with a seed; `toPaths()` prints full-precision floats (7 MB SVG before rounding to 0.01).

## canvas-sketch
A sketch exports `sketch = () => ({ context, width, height, playhead }) => { ... }` and calls
`canvasSketch(sketch, settings)`. `settings.dimensions` takes paper names ('A4') or `[w, h]`,
`units` (for example 'cm', 'in', 'px'), and `pixelsPerInch` for the export size; the render function then
draws in those units. Run it with `npx canvas-sketch-cli sketch.js --open` (not tested here). The
shim in examples/ reproduces only the unit scaling (A4 at 100 ppi -> 827x1169 px, checked) so the
same sketch body renders in Node; it is not the library.

## Fragment (fragment-tools)
A Vite-based web development environment for sketches (MIT). Create one with
`npx fragment-tools sketch.js --new --template=2d` and run it with `npx fragment sketch.js`
(neither run here). A sketch is a plain ES module:
- `props = { size: { value: 256, params: { min: 64, max: 512, step: 1 } }, shape: { value: 'circle',
  params: { options: ['circle', 'square'] } } }` -- the value type picks the GUI control (colour string
  -> colour input, number -> input, `min/max` -> slider, `options` -> select); read `props.size.value`.
- Lifecycle `load` (may be async) -> `init` -> `resize` -> `update`; whatever `init` returns is spread
  into the later hooks; `dispose` runs before a hot reload.
- `update({ context, width, height, time, deltaTime, playhead, playcount, frame })`: times in ms;
  `playhead`/`playcount`/`frame` exist only when `duration` (seconds) is set.
- `rendering`: '2d' | 'three' | 'p5' | 'p5-webgl' | 'fragment'; `fps` undefined = display rate,
  a number = fixed rate, 0 = update once and on prop changes; `name`, `exportDir`, `filenamePattern`.
- Seamless loops: make every shape a function of its continuous position (here a slot index that
  advances a whole colour period per loop), then compare the last-to-first step with a normal step.
The shim reproduces only the 2d lifecycle above so a sketch body renders in Node; it is not the tool.

## JOY.JS (programs without typing)
JOY.JS (Nicky Case, CC0) is "a tool for making tools": the user edits a program by clicking, dragging
and hovering instead of typing, and sees the result at once; hovering a step number previews the
program built up to that step; program data is stored in the URL, so sharing needs no server. From
the getting-started guide: `Joy({ container, init, data: Joy.loadFromURL(), modules: ['instructions',
'math', 'random'], onupdate(my) { ... } })`. `init` is a sentence with embedded actors
(`{id, type}`): `number` (min, max), `color` ([hue, saturation, value]), `choose` (options), `string`,
`actions` (an editable list run with `my.<id>.act(target)`) and `save` (save/share button).
`Joy.add({ name, type: 'turtle/forward', tags: ['action'], init, onact(my) { my.target ... } })`
registers an action; `Joy.module(name, fn)` groups them. Not run here (browser library).
`examples/joy_turtle.cjs` is our own engine on the same model (typed fields, action lists, modules,
step-limited previews, deflate + base64url program data in `#joy=`), runnable and checked in Node.

## Pixi.js v8, Pts.js (browser only here), Fabric.js (also in Node)
- Pixi v8: `const app = new Application(); await app.init({ resizeTo: window, background });
  document.body.appendChild(app.canvas);` then `app.ticker.add(ticker => ...)`.
- Pts: `Pts.quickStart('#el', bg)` creates `space` and `form`; `space.add({ start, animate })`,
  `space.bindMouse().bindTouch().play()`.
- Fabric 6+/7: named ES exports (`import { Canvas, Rect } from 'fabric'`), interactive by default;
  `canvas.toSVG()` / `toJSON()` to save, `canvas.loadFromJSON(json)` (a Promise) to load.
- Fabric in Node: `import * as fabric from 'fabric/node'` (needs the `canvas` and `jsdom` packages; `canvas`
  ships prebuilt binaries for common platforms). `new fabric.StaticCanvas(null, { width, height })` renders;
  `canvas.toDataURL({ format: 'png' })`, `createPNGStream()` or `toSVG()` export.
  `new fabric.Canvas(null, ...)` is the interactive one: its `upperCanvasEl` lives in a jsdom document, so
  `el.dispatchEvent(new window.MouseEvent('mousedown', { clientX, clientY, bubbles: true }))` followed by
  `mousemove`/`mouseup` on the document drives drag, selection and `object:modified` (as in
  `fabric_poster_editor.mjs`). Filters use `Canvas2dFilterBackend` there.
- Fabric 7 breaking change (CHANGELOG): `originX`/`originY` are deprecated and default to `'center'`, so
  `left`/`top` place an object's centre. Code written for v5/v6 (top-left origin) shifts by half the size.

## thi.ng/umbrella
A large monorepo of small, composable TypeScript packages (data, geometry, color, SVG, pen
plotters, pixels). Development moved to Codeberg; the GitHub repo is a read-only mirror. Packages are
ESM-only (`exports: {".": {default: "./index.js"}}`), so `require()` fails: use `import`, or from a `.cjs`
file a dynamic `import()` of the file URL. Apache-2.0, so using them as dependencies is fine.

Run here: `examples/thing_geom_poster.mjs` (`@thi.ng/geom` 8.3.39, `@thi.ng/random` 4.1.54).

```js
import * as g from '@thi.ng/geom';
import { Smush32 } from '@thi.ng/random';
const rnd = new Smush32(7);                                    // seeded, same output every run
const win = g.asPolygon(g.circle([300, 300], 50), 48)[0];      // asPolygon returns an ARRAY
const star = g.translate(g.rotate(g.star(60, 7, [1, 0.4]), rnd.float() * Math.PI), [300, 300]);
const parts = g.clipConvex(star, win);                         // also an array; the clip window must be convex
const svg = g.asSvg(g.svgDoc({ width: 600, height: 600 }, g.group({ fill: '#e63946' }, parts)));
```

Measured in 8.3.39 (all asserted or printed by the example):
- `area`, `arcLength` of a circle are exact; `star(r, n, [1, k])` area = n r (k r) sin(pi/n);
  `asPolygon(circle, N)` area = N/2 r^2 sin(2pi/N); `clipConvex` of two squares and of a square with an
  N-gon centred on its corner give the exact overlap; every clipped poster shape's `area` equals our own
  shoelace sum.
- `simplify(resample(circle, {num: 400}), 0.05)` keeps 48 vertices and the area within 1%.
- `offset(polygon, d)` changes the input polygon in place and moves each vertex by d along the angle
  bisector, so a 10 x 10 square offset by 2 has area 164.50, not the mitred 196. Pass a copy, and
  check the result's area before you cut or plot it.

### Dithering and pen plotting: `@thi.ng/pixel-dither` and `@thi.ng/axidraw`
Run here: `examples/thing_dither_plot.mjs` (`@thi.ng/pixel` 7.7.1, `@thi.ng/pixel-dither` 1.1.209,
`@thi.ng/axidraw` 1.1.197, `@thi.ng/geom-axidraw` 1.0.99, `@thi.ng/geom` 8.3.41; exact pins). No plotter is
needed: AxiDraw takes a `serial` option, and the package's own `MOCK_SERIAL` records every EBB command it
would have sent.

```js
import { intBuffer, GRAY8 } from '@thi.ng/pixel';
import { ditherWith, orderedDither, FLOYD_STEINBERG, ATKINSON } from '@thi.ng/pixel-dither';
import { AxiDraw, MOCK_SERIAL } from '@thi.ng/axidraw';
import { asAxiDraw } from '@thi.ng/geom-axidraw';
import { NULL_LOGGER } from '@thi.ng/logger';
const img = intBuffer(128, 128, GRAY8);              // fill img.data with 0..255
const fs = ditherWith(FLOYD_STEINBERG, img.copy());   // dithers IN PLACE: pass a copy
const bayer = orderedDither(img.copy(), 8, 2);       // 8x8 Bayer, 2 levels (see the contrast note below)
const axi = new AxiDraw({ serial: MOCK_SERIAL, logger: NULL_LOGGER, sigint: false }); // units: mm
await axi.connect('mock');
const metrics = await axi.draw([...asAxiDraw(g.points(dots)), ...asAxiDraw(g.rect([10, 10], [100, 100]))]);
console.log(axi.serial.sent);                        // 'SP,0,150\r', 'XM,<ms>,<dx steps>,<dy steps>\r', ...
```

Measured (2026-12-16, all asserted by the example):
- Floyd-Steinberg, Atkinson and Bayer 8x8 match a reference written from the same integer rules pixel for
  pixel: threshold 128, error shares `(err * w) >> shift` (an arithmetic shift, so negative shares round
  down), left-to-right scan with no serpentine. Same input, same output.
- Floyd-Steinberg keeps grey: on 64x64 flat fields white coverage is within 0.013 of L/255 from L = 8 to 248.
- Atkinson spreads only 6/8 of the error, so a flat field settles near 4L: L <= 32 comes out solid black and
  L >= 224 solid white. That is the classic Atkinson look (punchy midtones, lost shadows and highlights).
- `orderedDither(img, 8, 2)` computes `trunc(2 v / 256 + m / 64 - 0.5)`, so white coverage is
  clamp(2L/256 - 0.5, 0, 1): contrast doubled around mid grey, solid black for L <= 64 and solid white for
  L >= 192. To keep tone with 2 colours, feed it `64 + L/2`; coverage then equals L/256 to the 1/64 step.
- `asAxiDraw(points(...))` gives one pen down/up per point and sorts the points nearest-neighbour by default:
  1288 stipple dots took 4930 mm of pen-up travel against 11337 mm in raster order (`__axi: { sort: false }`).
  Pen-down count, `metrics.drawDist` (frame + 96-gon perimeters, stipple adds none) and every `XM` duration
  (`1000 * max(|dx|,|dy|) / speed`, truncated) check out against the recorded commands.
- `XM` sends whole motor steps (80 per mm at the default 2032 steps/inch) and truncates each move's delta
  while the library keeps the exact float position. On the 1/80 mm grid the replayed moves return exactly
  home; with sub-step jitter the carriage ended 0.32 mm away after 1391 moves, and the library's own metrics
  don't show it. Snap plot coordinates to 1/80 mm (or to your `stepsPerInch`) before drawing.
- For a quick run, pass `delayUp: 0, delayDown: 0` and a high `speedUp`/`speedDown`: `draw()` really waits
  each move's duration (one `setTimeout` per command), so the default speeds make a mock run take as long as
  a real plot. Keep the real values for the machine.

Not installed or tested here: `@thi.ng/hiccup-svg` (SVG from arrays; `asSvg` already converts for you), and a
real AxiDraw on a serial port (`serialport` 13 is installed with the package but never opened).

## sketch.js (soulwire)
- npm `sketch-js` 1.1.3 (MIT, 2013 core, ~2 kB gzipped): `Sketch.create(options)` returns a drawing context
  (2D, WebGL or a DOM element) with an animation loop, normalised mouse/touch/keys and Math helpers added.
- Options: fullscreen (true), autostart, autoclear, autopause (true), container (body), interval (1), globals
  (true), retina (false), type (`Sketch.CANVAS` / `WEB_GL` / `DOM`), eventTarget. Callbacks: setup, update, draw,
  resize, mouse*/touch*, click, keydown/keyup. Properties: mouse {x, y, ox, oy, dx, dy}, touches, dragging, keys,
  running, millis, now, dt. `Sketch.augment(ctx)` adds all this to a context you made (three.js renderer etc.).
- Measured in jsdom (`examples/sketchjs_jsdom.mjs`): create() already runs one setup/resize/update/draw before
  the first animation frame; each mouse callback also fires its touch twin and a touch fires the mouse one; the
  first frame's dt is 0. jsdom's `pageX` equals `clientX` and `getBoundingClientRect()` is all zeros, so mouse
  coordinates are page coordinates there.

## Turtletoy and tixy.land
- Turtletoy (turtletoy.net): JS turtle sketches on a -100..100 canvas, a `walk(i)` function called
  until it returns false, line-only output (good for plotters). `turtle_hilbert.cjs` implements the
  same Turtle API so a sketch runs in Node and exports SVG.
- tixy.land: one expression `(t, i, x, y) => value` drives a 16x16 dot grid; |value| is the dot
  size (clamped to 1), negative values draw red. `tixy.cjs` is a Node port that renders a sheet.

## Related skills
- plotter-svg: path optimisation, pen plotting, SVG for AxiDraw.
- p5js: when the sketch is p5 rather than one of these libraries.
