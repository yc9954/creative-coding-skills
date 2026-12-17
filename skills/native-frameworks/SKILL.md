---
name: native-frameworks
description: Compact, source-checked reference for creative coding outside the browser - Processing (Java; settings/setup/draw, PGraphics offscreen buffers, PDF/SVG vector export, processing-java and the Processing 4.4+ "processing cli" command line, headless batch export), openFrameworks (projectGenerator, ofApp setup/update/draw, addons ofxGui/ofxOsc/ofxOpenCv/ofxKinect, ofFbo, ofShader, GLSL 150), Cinder (incl. its Timeline/Tween animation system; Python model), NAP Framework (data-driven JSON resources, entities/components, hot reload; Python model), C4 (iOS/Swift; shapes and ViewAnimation timing as a Python model), nannou (Rust), OPENRNDR (Kotlin/JVM, Gradle), py5 (Processing in Python with numpy), AsyncGraphics/PixelKit (Swift image chains; NumPy model) and pointers to Unity VFX Graph / Unreal Niagara - plus choosing browser vs native vs TouchDesigner vs game engines. Use when the user mentions Processing, py5, OPENRNDR, orx, AsyncGraphics, PixelKit, Cinder Timeline, timeline.apply / appendTo, tween chains, NAP, nap-framework, Napkin, ResourcePtr / ComponentPtr, C4, C4iOS, ViewAnimation, ViewAnimationSequence, .pde, processing-java, openFrameworks, oF, ofApp, Cinder, nannou, a native app for an installation, C++/Java/Rust creative coding, plotter/PDF/SVG export from Processing, or asks which framework to use. For TouchDesigner use the touchdesigner skill; for browser sketches use p5js.
---

# Native creative-coding frameworks

## When to use
- Writing or fixing Processing sketches, openFrameworks apps, Cinder or nannou code.
- Exporting vector/raster output from Processing, running sketches from the command line.
- Deciding browser vs native vs TouchDesigner vs Unity/Unreal: `references/choosing.md`.
Not for: TouchDesigner networks (touchdesigner skill), browser p5.js (p5js skill), shader
technique itself (glsl-shaders skill).

## Quick start
- **Processing**: copy `examples/processing/FlowFieldExport/` (folder name = sketch name).
  Run in the PDE, or `processing cli --sketch=/abs/path/FlowFieldExport --run` on 4.4+
  (`processing-java --sketch=... --run` on 4.3 and older).
- **openFrameworks 0.12.x**: copy `examples/openframeworks/feedbackShader/` into
  `of/apps/myApps/`, then generate the IDE project:
  `projectGenerator -o"<ofRoot>" -a"ofxGui,ofxOsc" <path/to/feedbackShader>` and build
  (Linux: `make && make RunRelease`).
- **nannou**: copy `examples/nannou/nannou_sketch/`, `cargo run --release` (first build is long).
  To get a PNG with no screen: `examples/nannou/nannou_render/run_nannou.sh out.png` (Xvfb + Mesa
  lavapipe Vulkan, `save_screenshot` at frame 5, then `app.quit()`).
- **py5** (Processing from Python): `pip install py5 numpy` (Java 17+, 21 preferred), then
  `python examples/py5/flow_field.py out.png --seed 7` (`xvfb-run -a` in front on a server).
- **OPENRNDR 0.5** (Kotlin, JDK 17+, Gradle): copy `examples/openrndr/`, then
  `gradle run --args="out.png 7"` (`xvfb-run -a` in front on a server). First build downloads
  Kotlin and OPENRNDR from Maven Central.
- **AsyncGraphics / PixelKit** (Swift, Apple GPUs): see `references/pixelkit-asyncgraphics.md`;
  to try the chain model anywhere: `python3 examples/graphics_chain/graphic.py --out sheet.png`.
- **Cinder Timeline** (tween sequencing): plan a sequence with the Python model
  `python3 examples/cinder_style/timeline.py --selftest --out sheet.png`, then write the C++.
- **NAP Framework** (C++, MPL-2.0, Vulkan; data in JSON edited with Napkin): see
  `references/nap.md`; to check a data file's structure and the load/reload rules anywhere:
  `python3 examples/nap_style/napdata.py --selftest --out sheet.png`.
- **C4** (iOS, Swift, MIT; last release 3.0.1, last commit 2018): see the pattern below; to
  check shape placement and animation timing without Xcode:
  `python3 examples/c4_style/c4model.py --selftest --out sheet.png`.

## Workflow
1. Pick the tool (`references/choosing.md`); prototype where you will exhibit.
2. Start from the example skeleton; keep project files generated, not hand-edited.
3. Seed every RNG (`randomSeed`/`noiseSeed`, `ofSeedRandom`) and animate from frame count so
   renders reproduce.
4. Keep the visual core in GLSL if it might move between tools.
5. Wire inputs via OSC (ofxOsc, oscP5) and video via Spout/Syphon/NDI when combining tools.
6. Export: Processing PDF/SVG for print/plotter, PNG sequences + ffmpeg for video.

## Core patterns
**Processing**
```java
void settings() { size(1200, 800, P2D); pixelDensity(1); }      // size() with variables -> settings()
PGraphics pg;
void setup() { pg = createGraphics(width, height, P2D); }       // P2D buffer needs P2D/P3D main renderer
void draw()  { pg.beginDraw(); pg.background(0); pg.endDraw(); image(pg, 0, 0); }
// vector: import processing.pdf.*;  PGraphics pdf = createGraphics(w, h, PDF, "out.pdf"); ... pdf.dispose();
// headless file: size(800, 800, SVG, "out.svg"); draw...; exit();   (SVG keeps only the last frame)
```
**openFrameworks**
```cpp
// main.cpp (0.12 template + GL 3.2 for GLSL 150)
ofGLWindowSettings s; s.setGLVersion(3, 2); s.setSize(1280, 720);
auto w = ofCreateWindow(s); ofRunApp(w, std::make_shared<ofApp>()); ofRunMainLoop();
// ofApp: setup() once, then update(), draw() every frame + key/mouse/windowResized callbacks
ofDisableArbTex();                          // before allocating, if shaders use sampler2D + 0..1 UVs
fbo.allocate(w, h, GL_RGBA16F); fbo.begin(); ofClear(0,0,0,255); fbo.end();
shader.load("shadersGL3/feedback");         // bin/data/shadersGL3/feedback.vert + .frag
shader.begin(); shader.setUniformTexture("prevFrame", fbo.getTexture(), 0);
shader.setUniform1f("decay", 0.97f); /* draw a full-screen rect */ shader.end();
gui.setup(); gui.add(slider.setup("decay", 0.97f, 0.8f, 1.0f)); gui.draw();   // ofxGui
osc.setup(9000); while (osc.hasWaitingMessages()) { ofxOscMessage m; osc.getNextMessage(m); }
```
**py5 (module mode)**
```python
import py5                      # never `from py5 import *`: fields like mouse_x would not update
def settings(): py5.size(800, 800); py5.pixel_density(1)
def setup():
    py5.random_seed(7); py5.noise_seed(7)
    img = py5.create_image_from_numpy(rgb_uint8_hxwx3, "RGB")   # numpy -> Py5Image (uint8, 3-D)
    py5.image(img, 0, 0)
    py5.save_frame("out.png"); py5.exit_sketch()            # still: render once, save, quit
py5.run_sketch(block=True)      # blocks outside Jupyter; returns at once inside Jupyter
```
Other modes: class mode (`class S(Sketch)`, the only way to run several sketches at once),
imported mode (no `py5.` prefix, `py5-run-sketch`), static mode (no functions, py5bot).
`size()` in `setup()` only works if it is the very first statement. Offscreen buffers:
`py5.create_graphics(w, h)` and draw between `pg.begin_draw()` / `pg.end_draw()`.
`save_frame("f_####.png")` numbers frames from 1.
**OPENRNDR 0.5 (Kotlin)**
```kotlin
fun main() = application {
    configure { width = 900; height = 900 }
    program {
        val rt = renderTarget(width, height) { colorBuffer(); depthBuffer() }   // offscreen
        drawer.isolatedWithTarget(rt) {
            clear(ColorRGBa.BLACK); fill = null; stroke = ColorRGBa.WHITE.opacify(0.2)
            shadeStyle = shadeStyle { fragmentTransform = "x_stroke.rgb = vec3(1.0, 0.5, 0.3);" }
            contours(listOfShapeContours)            // one batched draw; contour { moveTo(); continueTo() }
        }
        rt.colorBuffer(0).saveToFile(File("out.png"), async = false)
        application.exit()                           // still: render once, save, quit
        // for a live window, draw inside extend { ... } (runs every frame) and don't exit
    }
}
```
Shade styles inject GLSL into OPENRNDR's own shaders: `x_fill` / `x_stroke` are the colours,
`v_viewPosition` the position, `p_<name>` the values set with `parameter("name", v)`.
Gradle: depend on `openrndr-application` + `openrndr-application-glfw` (+ `-draw`, `-math`,
`-shape`) and add the LWJGL `natives-<os>` jar for every LWJGL module on the runtime classpath.
**Cinder**: `class MyApp : public App { void setup() override; void draw() override; };`
`CINDER_APP(MyApp, RendererGl, prepareSettings)`; projects via TinderBox.
**Cinder Timeline** (from the reference pages): `Anim<float> mX;` then
`timeline().apply(&mX, 1.0f, 0.5f, EaseInOutQuad())` replaces every tween on `mX` and starts at
the timeline's current time; `timeline().appendTo(&mX, 0.0f, 0.5f)` starts where the last tween on
`mX` ends (or now, if there is none). Both return options to chain: `.delay(s)`, `.startFn()`,
`.updateFn()`, `.finishFn()`, `.loop()`, `.pingPong()`, `.infinite()`, `.autoRemove(false)`,
`.timelineEnd(offset)`, `.appendTo(&other, offset)` (negative offset overlaps). `timeline().add(fn,
t)` is a cue, `timeline().findEndTimeOf(&mX)` the end of its last tween, `mX.stop()` removes its
tweens. The same rules as runnable Python: `examples/cinder_style/timeline.py`.
**NAP** (from the manual): an app's content is one JSON file, `{"Objects": [{"Type":
"nap::ImageFromFile", "mID": "BackgroundImage", "ImagePath": "background.jpg"}, ...]}`. A pointer
property holds the target's `mID` (`"Shader": "FogShader"`), an array of pointers a list of ids;
components sit embedded in an entity's `Components`, child entities in `Children`, and a
`nap::Scene` lists `{"Entity": "Bicycle"}` items (the same entity may appear twice with instance
properties). In C++ a component is a resource (`Component`, `DECLARE_COMPONENT(X, XInstance)`)
plus a `ComponentInstance` that does the work in `init()` / `update()`; link to a sibling with
`ComponentPtr<T>` and the path `"./Name"`, resolved per spawned instance via `ComponentInstancePtr`.
**C4** (iOS, read from the C4iOS source): a `CanvasController` with `setup()`; shapes such as
`Circle(center:radius:)`, `RegularPolygon(center:radius:sides:phase:)`,
`Star(center:pointCount:innerRadius:outerRadius:)`, `Wedge(center:radius:start:end:)` are added
with `canvas.add(shape)`. Animate with
`let a = ViewAnimation(duration: 0.5) { shape.center = self.canvas.center; shape.lineWidth = 5 }`,
set `a.curve`, `a.delay`, `a.autoreverses`, `a.repeats`, then `a.animate()`; chain with
`ViewAnimationSequence(animations: [a, b]).animate()` or run together with
`ViewAnimationGroup(animations: [a, b])`; `addCompletionObserver { }` fires after each run.
Helpers: `map(x, from: 0...1, to: 0...100)` (no clamping), `lerp`, `clamp`, `random(below:)`,
`degToRad`.
**nannou 0.20 (Bevy-based)**: `nannou::app(model).update(update).run();`, window via
`app.new_window().view(view).build()` returning an `Entity`; `fn view(app: &App, model: &Model)`
with `let draw = app.draw();`. 0.19-and-older tutorials use `view(app, model, frame: Frame)`.
Colours in 0.20 are Bevy's: `Color::srgb(r, g, b)` and `Color::hsl(hue_degrees, s, l)` (hue 0..360,
not 0..1; there is no `rgb()`/`hsl()` free function any more), named ones like `STEEL_BLUE`. Drawing
coordinates put (0, 0) at the window centre with +y up. Headless PNG:
`app.main_window().save_screenshot(path)` in `update` a few frames in, then `app.quit()` later
(the file is written asynchronously, so do not quit on the same frame).

## Gotchas
- Processing: P2D/P3D `createGraphics` only if `size()` uses P2D/P3D; PDF/SVG ignore pixel
  operations; always `exit()` after `size(..., PDF|SVG, file)`; `#RRGGBB` literals and `color`
  are preprocessor-only.
- Processing CLI changed in 4.4 (`processing cli`); Windows support for `cli` landed after 4.4.3.
- oF textures default to ARB rectangle (pixel coords) — `ofDisableArbTex()` or use
  `sampler2DRect`. Use float FBOs (`GL_RGBA16F`) for feedback. `getTextureReference()` is old API.
- oF projects: regenerate with projectGenerator per platform; list addons in `addons.make`.
- nannou 0.20 is a Bevy rewrite; expect API churn, long first builds (about 450 crates, ~25 min on
  4 cores for a debug build), system deps (audio/GPU). With no GPU, Bevy picks Mesa llvmpipe
  (lavapipe) through Vulkan and warns that it is software rendering; that is fine for stills.
- Cinder's last tagged release (0.9.3) is old; check GitHub master before relying on docs.
- Cinder Timeline: `apply` cancels whatever the Anim was doing, so a second `apply` in the same
  frame wins and the first never plays; use `appendTo` for consecutive moves. `pingPong` overrides
  `loop`. Tweens remove themselves when complete unless `autoRemove(false)`; an `infinite()`
  tween is never marked complete, so it stays on the timeline and `findEndTimeOf` keeps counting it. To
  restart a sequence, re-add it (the forum's advice) instead of rewinding a removed tween.
- NAP: `init()` must not touch global state, because a reload that fails anywhere is cancelled
  and the old objects keep running; a failed first load exits the app. Pointed-to objects are
  initialized first and cycles are not supported, so two entities that list each other fail to
  load. Components update in declaration order, so a component that writes the transform must not
  rely on the transform running after it; declare dependencies with `getDependentComponents()`
  so they init first. Runtime-created resources are yours to own (`unique_ptr`) and need their
  properties set before `init()`.
- C4: `curve = .easeInOut` (the default) ends up as UIView `.curveLinear`, because C4 ORs
  `.curveEaseIn` and `.curveEaseOut` into a two-bit field; view properties (center, frame) then
  move linearly while layer properties in the same block ease. Pick `.easeIn` / `.easeOut` /
  `.linear` explicitly, or set the frame through a layer property, when the feel matters.
  Setting `sides` or `phase` on a `RegularPolygon` rebuilds it at radius = width/2, so odd-sided
  or turned polygons shrink each time; set them once in the initializer. Shapes are placed by
  their bounding box, so a pentagon's centre is not its circumcentre. `autoreverses` alone does
  not add `.repeat`, which Apple says autoreverse needs. Spring animations ignore the curve
  option (Apple developer forum report). C4 targets Swift 4-era UIKit names
  (`UIViewAnimationOptions`, `kCAMediaTimingFunction...`); expect renames on a current Xcode.
- py5: `import py5` itself fails without a display (it starts a non-headless JVM and raises
  `Unable to instantiate Java class py5.util.CheckHeadless`); on servers run under `xvfb-run -a`.
  A headless JRE package does not work at all. Every py5 release on PyPI is tagged alpha
  (0.10.12a0 on 2026-12-13); pin the version you tested.
- OPENRNDR: `openrndr-application-glfw` alone does not put `application { }` on the compile
  classpath; add `openrndr-application`. A missing LWJGL native (jemalloc and tinyexr are easy to
  miss) fails at startup with `Failed to locate library`. A shade style that ignores `bounds` logs
  a harmless "does not have a uniform called 'bounds'" warning. Maven Central can answer 429 to a
  cold parallel resolve; `gradle --max-workers=1` and a retry got through here.
- Unity VFX Graph / Unreal Niagara: see `references/cinder-nannou-engines.md` (pointers only).

## Where to look next
- `references/processing.md` — renderers, PGraphics, PDF/SVG, CLI/headless, libraries.
- `references/openframeworks.md` — projectGenerator CLI, skeleton, shaders, ofFbo, addons table.
- `references/cinder-nannou-engines.md` — Cinder skeleton, nannou versions/skeleton, VFX Graph, Niagara.
- `references/nap.md` — NAP Framework: platforms, JSON data file, init order, hot reload, entities and components.
- `references/openrndr.md` — OPENRNDR 0.5 project setup, program structure, drawing, shade styles, orx.
- `references/pixelkit-asyncgraphics.md` — AsyncGraphics/PixelKit chain model, coordinates,
  blend operators, and the runnable NumPy model `examples/graphics_chain/graphic.py`.
- `references/choosing.md` — browser vs native vs TouchDesigner vs engines.
- `references/sources.md` — every URL used.
- `examples/` — Processing (2 sketches + HeadlessJava/HeadlessChecks.java), openFrameworks (feedbackShader), nannou (sketch + `nannou_render` headless renderer),
  py5 (`py5/flow_field.py`, see `py5/README.md`), OPENRNDR (`openrndr/`, Gradle project),
  graphics_chain (`graphics_chain/graphic.py`, AsyncGraphics/PixelKit-style chain in NumPy),
  cinder_style (`cinder_style/timeline.py`, Cinder Timeline/Tween model in Python),
  nap_style (`nap_style/napdata.py`, NAP resource manager + scene model in Python),
  c4_style (`c4_style/c4model.py`, C4 math, shapes and animation timing in Python);
  `scripts/check_examples.sh` runs the offline checks.

## Verification status
Checked here (Linux container, no Processing / openFrameworks / Cinder SDK, no display):
- Processing `.pde`: parsed with the JDK compiler API via `scripts/PdeParse.java` (syntax only,
  works with no Processing jar). When a `core.jar` is present the checker also translates each
  sketch folder with `scripts/PdeBuild.java` (our small stand-in for the preprocessor: wrap in a
  `PApplet` subclass, public methods, `0.5` -> `0.5f`, `color` -> `int`, `#RRGGBB`, leading
  `size()`/`smooth()`/`pixelDensity()` moved into `settings()`), type-checks it with javac and
  runs it (2026-12-16): `HeadlessSVG` writes `concentric.svg` with exactly 60 ring paths;
  `FlowFieldExport` runs with **P2D** (JOGL natives from py5, Mesa under xvfb) and a generated
  harness presses `s`, `p`, `v`: the PNG is identical across two runs
  (`gallery/native-frameworks/processing_pde_flowfield.png`), the SVG has exactly 900 paths (one
  per line) and the PDF is valid. A deliberate typo (`circel(...)`) passes the parse-only check
  but fails javac after PdeBuild.
- Processing **P3D** `examples/processing/HeadlessJava/P3DChecks.java`: run with py5's JOGL
  jars and natives on Mesa under xvfb (2026-12-16). 7 checks pass: a flat rect keeps its exact
  fill; the documented default camera (eye z = (height/2)/tan(PI/6)) maps z=0 1:1 and doubles
  offsets at z = cameraZ/2 (screenX/Y); `ortho()` removes the z dependence; the nearer square
  wins in either draw order and `hint(DISABLE_DEPTH_TEST)` lets the last one win; `lights()`
  shades a sphere (centre 220, near the rim 199) while `noLights()` stays flat 220; a
  `createShape(GROUP)` of 12 boxes draws all 12; the lit lattice poster renders identically
  twice (`gallery/native-frameworks/processing_p3d_lattice.png`).
- Processing **PShader** `examples/processing/HeadlessJava/ShaderChecks.java` with fragment
  shaders in `HeadlessJava/shaders/` (all written here), P2D under xvfb (2026-12-16). 5 checks
  pass: `set("tint", 0.2, 0.6, 1.0)` gives exactly 51,153,255 and `resetShader()` returns to
  `fill()`; in a PGraphics `gl_FragCoord.y` grows **upwards** (row 0 of `pixels[]` is the top,
  so flip y when porting Shadertoy-style code that assumes otherwise); `filter(PShader)` with
  `PROCESSING_TEXTURE_SHADER` copies pixels exactly (identity) or as 255 - x (invert) wherever
  the 5x5 neighbourhood is one colour, but blends pixels on and next to colour edges (up to
  46/255 here, with or without `smooth()`); `texOffset` is set to (1/width, 1/height) for you;
  the domain-warp poster renders identically twice
  (`gallery/native-frameworks/processing_shader_warp.png`).
- Processing plain Java `examples/processing/HeadlessJava/HeadlessChecks.java` (a `PApplet`
  subclass): compiled with javac against the real `core.jar` that py5 0.10.12a0 bundles and run
  on OpenJDK 21 under xvfb on 2026-12-16 (default JAVA2D renderer). 11 checks pass: exact
  `background()`, `colorMode(HSB,1)` hue 0 / 1/3 = pure red / green, 50% alpha over black = 128,
  `blendMode(ADD)` 100+100 = 200, `randomSeed`/`noiseSeed` repeat (noise stays in [0,1)),
  `map`/`lerp`/`constrain`/`lerpColor` closed forms, `translate`+`rotate(HALF_PI)` checked with
  `screenX/Y` and a drawn dot, `pixels[]` round trip, the poster renders identically twice
  (`gallery/native-frameworks/processing_java_orbits.png`), and `createGraphics(..., SVG|PDF, file)`
  + `dispose()` write a valid SVG and PDF from the bundled svg/pdf library jars. The checker
  skips this step when there is no core.jar (set `PROCESSING_JARS`), javac or xvfb-run.
- openFrameworks shaders: `glslangValidator` on `feedback.vert/.frag` (GLSL 150) passes.
- nannou: `cargo check` of `examples/nannou/nannou_sketch` against the real crates
  (nannou 0.20.0, bevy 0.19.1, rustc 1.97) passed on 2026-12-12 (run with
  `CHECK_NANNOU=1 scripts/check_examples.sh`; skipped by default because it downloads Bevy).
- nannou **render** `examples/nannou/nannou_render` (2026-12-16): built with nannou 0.20.0 / Bevy
  0.19 / rustc 1.97 and run under Xvfb on Mesa 25.2 lavapipe (Vulkan, llvmpipe). 14 checks in
  `check_nannou.py` pass: 640x480 screenshot; background `Color::srgb(0.04,0.04,0.06)` comes back as
  exactly (10,10,15), so no tonemapping touches 2D draws; the four calibration squares land where
  origin-at-centre, +y-up predicts (red at nannou (200,150) is pixel (520,90)); the spiral's outer
  radius is 225 px against 220.3 + dot radius predicted; four dot centres match a
  `colorsys` HSL model within 1/255; 599 separate dots out of 600; seed 7 twice gives identical
  pixels and seed 8 differs (`gallery/native-frameworks/nannou_phyllotaxis.png`). The checker runs
  it when `CHECK_NANNOU=1` or a build is cached. Animation timing, audio, egui and macOS/Windows are
  untested.
- py5 `examples/py5/flow_field.py`: rendered with py5 0.10.12a0, OpenJDK 21 under xvfb on
  2026-12-13; the checker renders it twice with seed 7 and requires identical pixels and a
  non-blank image (`gallery/native-frameworks/py5_flow_field.png`). SVG/PDF export from py5,
  Jupyter/py5bot modes and P2D/P3D renderers are untested.
- OPENRNDR `examples/openrndr/` (`Orbits.kt`): built with Gradle 8.14, Kotlin 2.4.21, OPENRNDR
  0.5.0, LWJGL 3.4.3 and run on OpenJDK 21 under xvfb (Mesa llvmpipe, OpenGL 4.5 core) on
  2026-12-14; the checker renders it twice with seed 7, requires identical pixels and a non-blank
  image (`gallery/native-frameworks/openrndr_orbits.png`, inspected). orx extensions, live
  windowed animation, video export and macOS/Windows natives are untested.
- graphics_chain `examples/graphics_chain/graphic.py` (our NumPy model of AsyncGraphics /
  PixelKit chains): `--selftest` passes 26 checks (blend maths, fit/fill, centre-origin y-up
  coordinates, blur symmetry, 8 vs 16-bit, immutability, seeded noise) on 2026-12-15; the
  checker renders `gallery/native-frameworks/graphics_chain.png` and requires it non-blank.
  AsyncGraphics and PixelKit themselves are untested (no Swift or Metal here).
- cinder_style `examples/cinder_style/timeline.py` (our Python model of Cinder's Timeline,
  written from the class reference pages and a forum answer, 2026-12-17): `--selftest` passes
  10 checks. `apply` at 0.5 s into a 0->10 tween over 2 s leaves 1 tween on the Anim and starts
  the new one from 2.5; three `appendTo` calls at t=3 start at 3, 4 and 6; `delay(0.25)` fires
  `startFn` once at 0.25 and `finishFn` once at 0.75 with 11 `updateFn` calls at 20 fps;
  `appendTo(&a, -0.5)` starts 1.5 (a ends at 2) and `timelineEnd(0.25)` starts at 2.75; loop at
  2.25 s and pingPong (with loop also set) at 1.25 s give 1.0 and 3.0 on a 0->4 tween; only the
  `autoRemove(false)` and `infinite()` items stay; a cue fires once; `stop()` puts
  `findEndTimeOf` back at the current time; `appendPingPong` mirrors the sequence (value at 4-t
  equals value at t). The checker renders `gallery/native-frameworks/cinder_timeline.png` twice,
  identical and non-blank. Our reading where the pages are silent: a tween with no start value
  reads the Anim when it starts. Real Cinder (C++) is untested; easing curves are the standard
  formulas, not compared with Cinder's `Easing.h`.
- nap_style `examples/nap_style/napdata.py` (our Python model of NAP's resource manager and scene,
  from the manual's Resource Management, Scene Management and FAQ pages, 2026-12-17): `--selftest`
  passes 11 checks. Pointers resolve by `mID`, embedded components land in the manager (12 objects);
  a duplicate id, an unknown type, a missing required property and an unresolved pointer each fail;
  the shader initializes before both materials and a two-entity cycle is rejected; a reload that
  edits one material makes a new instance that a held `ObjectPtr` follows while unchanged objects
  keep their identity; a reload with a device whose `init()` fails changes nothing (same objects,
  pointer and running device); a device logs init, start, init, stop, start, stop over create, change
  and removal; one entity spawned twice gives separate instances with the overrides only on the
  second; Transform initializes before the Orbit declared ahead of it and a missing dependency
  fails; update order is parent components in declaration order, then the child; `"./Transform"`
  resolves to each instance's own sibling and `"./Nowhere"` fails. The checker renders
  `gallery/native-frameworks/nap_scene.png` twice, identical and non-blank. Our reading where the
  pages are silent: change detection by comparing properties, objects that point at a changed
  object are rebuilt too, destroy in reverse init order; `../` and absolute component paths are
  not modelled. NAP itself (C++, Vulkan, Napkin) is untested.
- c4_style `examples/c4_style/c4model.py` (our Python model of the C4iOS 3.0.1 source, read
  2026-12-17): `--selftest` passes 11 checks. `map` gives 150 and extrapolates to 300, `clamp`
  asserts when min == max; `random(below:)` overflows only for `Int.min`; a pentagon placed at
  the origin has its circumcentre 4.775 px off; setting `sides = 5` three times shrinks a radius-50
  pentagon to 45.225, 40.907, 37.001 while a hexagon stays 50 and a hexagon turned by 30 degrees
  drops to 43.30; `Star` gives 10 points alternating radii, 36 degrees apart, first at -108
  degrees; `.easeInOut` gives option bits 0x30004 (curve field = linear), so at 25% a view property
  is at 0.25 and a layer property at 0.129; autoreverse is set without repeat; a sequence of 0.5,
  1.0 and 0.25 s starts its steps at 0, 0.5 and 1.5 and completes at 1.75, ignoring a second
  `animate()`; a group completes once at 1.0 and can rerun; delay 0.3 + autoreverse 0.5 ends at
  1.3, `repeats = true` never completes, and a repeating 2 s sequence starts its third lap at 4 s.
  The checker renders `gallery/native-frameworks/c4_shapes_curves.png` twice, identical and
  non-blank. Our reading: finite repeat counts and the infinite-repeat completion are left to
  UIKit in the source; the ease curves are the CSS named Béziers. C4 itself (Swift, UIKit, a
  device or simulator) is untested.
- **Untested**: the Processing PDE itself and its real preprocessor (PdeBuild covers only the
  rewrites listed above, not static-mode sketches); vertex shaders and
  LIGHT/TEXLIGHT/LINE/POINT shader types, textures and `PShape` OBJ loading; `processing cli`; live interaction
  beyond the scripted key presses. The openFrameworks C++ (`ofApp.h/.cpp`, `main.cpp`) was not compiled (needs
  the oF SDK) and the Cinder snippets (app skeleton, Timeline calls) the NAP C++ lines and the C4 Swift lines were not compiled, so their runtime behaviour, visuals and
  export files are untested. CLI flags were copied from docs/source as
  of 2026-12-12.
