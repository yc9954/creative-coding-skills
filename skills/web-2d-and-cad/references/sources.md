# Sources (opened while writing this skill)
- https://github.com/terkelg/awesome-creative-coding — list of creative-coding libraries this skill picks from (2D, vector, CAD).
- https://mattdesl.github.io/canvas-sketch/docs/api.html — canvas-sketch API: sketch/render functions, settings (dimensions, units, pixelsPerInch, orientation), render props.
- https://maker.js.org/docs/basic-drawing — Maker.js paths and models, built-in models (RoundRectangle, BoltRectangle, Star, Slot, Ring, ConnectTheDots).
- https://maker.js.org/docs/exporting — Maker.js toSVG / toDXF, units, layers and layerOptions.
- https://cdn.jsdelivr.net/npm/@jscad/modeling@2.13.0/README.md — @jscad/modeling package: primitives, booleans, transforms, extrusions, measurements.
- https://jscad.app/docs/tutorial-02_modelingBasics.html — JSCAD modelling basics: primitives, booleans, transforms.
- https://cdn.jsdelivr.net/npm/@jscad/stl-serializer@2.1.23/README.md — STL serializer: serialize({ binary }, geometry).
- http://paperjs.org/reference/pathitem — Paper.js PathItem: unite, intersect, subtract, exclude, divide; area.
- https://cdn.jsdelivr.net/npm/paper@0.17.0/README.md — Paper.js in Node: paper-jsdom and paper-jsdom-canvas packages.
- https://github.com/rough-stuff/rough/wiki — Rough.js shapes and options (roughness, bowing, seed, fill, fillStyle, hachure options).
- https://cdn.jsdelivr.net/npm/roughjs@4.6.6/bundled/generator.d.ts — RoughGenerator typings: toPaths(), opsToPath().
- https://raw.githubusercontent.com/jonobr1/two.js/dev/README.md — Two.js renderers (svg, canvas, webgl) and headless Node use with a polyfilled canvas.
- https://zzz.dog/shapes — Zdog shapes (Box faces, Cylinder, Hemisphere, Cone, Ellipse, Shape stroke).
- https://zzz.dog/extras — Zdog without Illustration: Anchor.updateGraph() and renderGraphCanvas(ctx).
- https://pixijs.com/8.x/guides/getting-started/quick-start.md — Pixi.js v8: new Application(), await app.init(), app.canvas, ticker.
- https://ptsjs.org/guide/get-started-0100 — Pts.js: quickStart, space.add({ start, animate }), form, bindMouse/play.
- https://cdn.jsdelivr.net/npm/fabric@7.3.1/README.md — Fabric.js 7: ES module imports, Node usage via fabric/node with node-canvas.
- https://www.Github.com/thi-ng/umbrella — thi.ng/umbrella monorepo: package list, move to Codeberg (GitHub read-only mirror).
- https://github.com/reindernijhoff/turtletoy-package — Turtletoy API (Turtle methods, Canvas, walk loop) as a package.
- https://learncgames.com/?p=1715 — tixy.land: a 16x16 grid driven by one function of t, i, x, y.
- https://clare-wiki.herokuapp.com/pages/coding/webdev/js/tixy-land — tixy.land rules: negative values red, size 0..1, meaning of t, i, x, y.

Opened but not used (empty or metadata only): https://pixijs.com/8.x/guides/basics/getting-started,
https://coe.psu.ac.th/ad/tixy/index.html.

Local evidence (run here, Node 22 + Python 3, packages from scripts/package.json):
- makerjs 0.19, @jscad/modeling 2.13 + @jscad/stl-serializer, paper-jsdom 0.17, two.js 0.8, zdog 1.1,
  roughjs 4.6.6, @napi-rs/canvas, cairosvg — every example in examples/ (except browser/) runs.
- roughjs 4.6.6 bundle (scripts/node_modules/roughjs/bundled/rough.cjs.js): the dots filler calls
  Math.random(); toPaths() calls opsToPath() without a precision argument.
- T-junction / closure numbers in fabrication.md come from scripts/stl_tool.py on JSCAD output.
- https://github.com/raphaelameaume/fragment — Fragment README: MIT licence, features (templates, GUI from props, shader reload, inputs, image/video export, static build), the 2D shape example and props syntax.
- https://raw.githubusercontent.com/raphaelameaume/fragment/dev/docs/introduction/getting-started.md — install and `--new --template=2d`, the 2d template exports.
- https://raw.githubusercontent.com/raphaelameaume/fragment/dev/docs/api/sketch.md — sketch exports: load/init/update/resize/dispose order, init return spread, update params, rendering values, duration, fps (0 = once), name, exportDir, filenamePattern.
- https://www.npmjs.com/package/fragment-tools — package page: `npx fragment-tools sketch.js --new`, `fragment sketch.js`, export formats.
- https://ncase.me/joy/ — JOY.JS introduction: edit by clicking/dragging/hovering, step-number previews, data stored in the URL, examples (turtle art, music, nonlinear dynamics), public domain.
- https://ncase.me/joy/getting-started — `Joy({...})` options, actor types (number, color, choose, string, actions, save), `Joy.add`, `Joy.module`, built-in modules, `onupdate` and `act(target)`.
- https://raw.githubusercontent.com/ncase/joy/master/README.md — "version zero", CC0 dedication.
- https://www.syedrezaali.com/work/f3/ — F3 (Form From Function): Reza Ali's Mac app, Mac App Store 2016 to December 2020; SDF (F-Rep) modelling with booleans, blends, morphs and materials; live coding with immediate feedback and a GPU renderer; OBJ/STL export; influences (Processing, OpenSCAD, Inventing on Principle) and the author's lessons.
- https://raw.githubusercontent.com/terkelg/awesome-creative-coding/master/README.md — the F3 entry ("Powerful 3D design app that enables you to live code 3D form", Mac) that the gap queue asked to identify.
- https://raw.githubusercontent.com/thi-ng/umbrella/develop/packages/geom/README.md — @thi.ng/geom: shape factories, polymorphic operations (asSvg, svgDoc, area, clipConvex, offset, resample, simplify, convexHull), ESM usage, Apache-2.0. Package versions and the ESM-only exports field were read from npm (`npm view`, installed package.json).

## sketch.js (2026-12-16)
- https://github.com/soulwire/sketch.js/wiki/API — options and defaults (fullscreen, autostart, autoclear, autopause, container, interval, globals, retina, type, eventTarget), callbacks, properties (mouse, touches, dragging, keys, millis, now, dt), create/augment/install.
- npm package sketch-js@1.1.3 (MIT), installed here: README (example, highlights: the sketch is the context, mouse = touches[0]) and `js/sketch.js` (loop, event map, Date-based clock, rAF shim) read to explain what the checks measured.

## PixiJS in Node (2026-12-16)
- https://pixijs.com/8.x/guides/components/scene-objects/particle-container.md — Particle fields, `addParticle`, `dynamicProperties` (position dynamic by default, static properties uploaded only on `update()`), one blend mode per container.
- https://pixijs.com/8.x/guides/components/renderers — renderer options (`preference`), `generateTexture`, render `target`, extract reads 8-bit pixels.
- https://pixijs.com/8.x/guides/migrations/v8 — async `app.init()`, `Graphics.rect().fill()`, ParticleContainer takes `Particle` not Sprite, `app.canvas`.
- npm package @pixi/node@8.0.0 (MIT), installed here: README (`import * as PIXI`, run under `xvfb-run`, Assets.init, toDataURL) and its dependencies (pixi.js 8.23.0, gl 8.1.6, canvas). The crop of `extract.pixels(container)` to bounds and the static-property behaviour were measured here, not taken from the docs.

## Fabric.js in Node (2026-12-15)
- npm package fabric@7.4.0 (MIT), installed here: README (Node.js section: `fabric/node`, node-canvas and jsdom), CHANGELOG (v7: `originX`/`originY` deprecated, default `'center'`), `package.json` (exports `./node`, optional dependencies `canvas` and `jsdom`).

## thi.ng dithering and AxiDraw (2026-12-16)
Read in the installed npm packages (all Apache-2.0), not on the web:
- @thi.ng/pixel-dither@1.1.209: `dither.js` (`ditherWith`: threshold `num * 0.5`, `(err * w) >> shift`, plain scan), `ordered.js` (`defBayer`, `orderedDither`), `floyd-steinberg.js`, `atkinson.js` kernels.
- @thi.ng/pixel@7.7.1: `intBuffer`, `GRAY8`, `getChannel`/`setChannel` used by the ditherers.
- @thi.ng/axidraw@1.1.197: `axidraw.js` (`DEFAULT_OPTS`: 2032 steps/inch, 25.4 units/inch, speeds, pen delays; `draw()` waits each command's duration; `sendMove` truncates XM deltas with `| 0`), `serial.js` (`MOCK_SERIAL`, `MockSerial.sent`). @thi.ng/compose `delayed.js` (one `setTimeout` per wait).
- @thi.ng/geom-axidraw@1.0.99: `as-axidraw.js` (points get one pen down/up each and `pointsByNearestNeighbor` by default, `__axi.sort`), `api.d.ts` (`__axi` attributes).
The coverage numbers, the Atkinson and Bayer tone results and the step drift were measured here, not taken from any doc.
