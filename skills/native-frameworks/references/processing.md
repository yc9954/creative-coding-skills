# Processing (Java) — reference

Processing 4 (Java 17+ based) sketches are `.pde` files in a folder of the same name
(`MySketch/MySketch.pde`). The preprocessor wraps everything in a `PApplet` subclass, turns
`0.5` literals into floats and adds `main()`. Extra tabs = extra `.pde` files in the folder.

## Structure
```java
void settings() { size(1200, 800, P2D); pixelDensity(1); }   // size() with variables -> settings()
void setup()    { randomSeed(42); noiseSeed(42); }
void draw()     { /* every frame, frameCount drives animation */ }
void keyPressed() { if (key == 's') saveFrame("frames/####.png"); }
```
Renderers: default (JAVA2D), `P2D`, `P3D` (OpenGL), `FX2D`, and file renderers `PDF`, `SVG`,
`DXF`. Call `size()` once, first thing in `setup()` — or in `settings()` when it uses
variables.

## Offscreen buffers: PGraphics
`createGraphics(w, h)`, `createGraphics(w, h, renderer)`, `createGraphics(w, h, renderer, path)`.
Draw between `pg.beginDraw()` / `pg.endDraw()`, show with `image(pg, x, y)`.
**P2D/P3D buffers are only allowed when the main `size()` uses P2D or P3D.** With the
default renderer you can make default, PDF or SVG buffers.

## Vector export
- PDF (`import processing.pdf.*;`):
  - `size(400, 400, PDF, "out.pdf");` — no window; draw, then `exit()` (required).
  - `beginRecord(PDF, "out.pdf"); ... endRecord();` — record while showing the window.
  - multi-page: `PGraphicsPDF pdf = (PGraphicsPDF) g; pdf.nextPage();`
  - 3D -> 2D: `beginRaw(PDF, "out.pdf") ... endRaw()`; `hint(ENABLE_DEPTH_SORT)` helps.
  - `createGraphics(w, h, PDF, "out.pdf")` then draw and `dispose()` (like exit, keeps running).
  - Text: since 0120 text isn't outlined by default; `textMode(SHAPE)` after `size()` to
    outline; prefer `createFont()` over `loadFont()`.
- SVG (`import processing.svg.*;`): `size(w, h, SVG, "out.svg")` + `exit()`, or
  `beginRecord(SVG, ...)`. **SVG keeps only the last frame** of a sequence; pixel operations
  don't apply.
- Plotter work: SVG/PDF from Processing, then a plotter tool (e.g. vpype/Inkscape) — out of
  scope here.

## Raster export
`saveFrame("frames/####.png")` (#### = frame number) for image sequences;
`pg.save(path)` for a buffer; assemble with ffmpeg. For deterministic renders animate from
`frameCount`, seed `randomSeed`/`noiseSeed`.

## Command line / headless
- Processing **4.4+**: the CLI moved into the main executable:
  `processing cli --sketch=/abs/path/MySketch --run` (Windows: `Processing.exe cli ...`;
  forum threads report the Windows `cli` subcommand arrived after 4.4.3 — check your build).
- Processing **up to 4.3** (and 3.x): `processing-java` (on macOS installed via the IDE's
  Tools menu; shipped next to the app on other platforms). Options: `--sketch=<path>` (required), `--output=<path>`, `--force`,
  `--build`, `--run`, `--present`, `--export`, `--no-java`, `--variant=<v>` (export only).
  `--build/--run/--present/--export` must be last; arguments after them go to the sketch.
- Headless Linux: use a file renderer (`size(..., SVG/PDF, file)`) or run under
  `xvfb-run` for OpenGL/JAVA2D windows. Plain-Java route (no PDE): compile against
  `core.jar` (+ library jars) and run with `-Djava.library.path=<natives>`; exporting an
  application from the PDE produces all needed jars.
- Libraries: Sketch > Import Library > Manage Libraries (Contribution Manager). Common for
  installations: Video (GStreamer), Sound, oscP5 (OSC), Syphon (macOS) / Spout (Windows),
  OpenKinect-for-Processing.

## Example in this skill
`examples/processing/FlowFieldExport/` — seeded flow field into a P2D PGraphics; keys export
PNG / PDF / SVG through the same `renderTo(PGraphics)` function.
`examples/processing/HeadlessSVG/` — `size(..., SVG, file)` + `exit()` batch export.
`examples/processing/HeadlessJava/HeadlessChecks.java` — plain Java, no PDE: run and checked
here (see below).

## Running a .pde without the PDE (run here)
`scripts/PdeBuild.java <sketchDir> <outDir> [--harness=<frames>:<keys>]` turns a sketch folder
into `<Name>.java` (and optionally a `Harness` subclass that presses keys after N frames and
exits), so it can be compiled and run with plain JDK tools:
```
java PdeBuild.java examples/processing/FlowFieldExport gen --harness=3:spv
javac -d cls -cp "core.jar:svg/*:pdf/*" gen/*.java
xvfb-run -a java -Djava.library.path=<natives/linux-amd64> \
  -cp "core.jar:svg/*:pdf/*:jogl-all.jar:gluegen-rt.jar:cls" Harness --sketch-path=out
```
- It is a stand-in, not Processing's preprocessor: it wraps the tabs in a `PApplet` subclass,
  makes column-0 methods public, adds `f` to decimal literals, maps `color` -> `int` and
  `#RRGGBB` -> `0xFFRRGGBB`, and moves leading `size()`/`fullScreen()`/`smooth()`/`noSmooth()`/
  `pixelDensity()` from `setup()` into `settings()` (the move the 3.0 changes page describes
  for code outside the PDE).
- `--sketch-path=<dir>` sets where `savePath()`/relative file renderers write; a plain
  `processing.core.PApplet <Class>` main works for sketches that need no harness.
- P2D/P3D need the JOGL jars plus their native libraries (`-Djava.library.path`); py5 ships
  both (`py5/jars/`, `py5/natives/<platform>/`). Under xvfb Mesa prints DRI3 warnings; P2D still
  rendered and gave identical pixels across runs here.

## P3D (run here)
- Default camera (camera() reference): `camera(width/2, height/2, (height/2)/tan(PI*30/180),
  width/2, height/2, 0, 0, 1, 0)`; default `perspective(PI/3, width/height, cameraZ/10,
  cameraZ*10)`. Consequence, measured: at z = 0 one unit is one pixel (screenX(x, y, 0) = x),
  and a point at z = cameraZ/2 (halfway to the eye) sits twice as far from the centre.
- `ortho()` drops the z dependence; `hint(DISABLE_DEPTH_TEST)` makes draw order decide
  (useful for HUD overlays), `hint(ENABLE_DEPTH_TEST)` restores it.
- `lights()` (ambient + a frontal directional) can saturate at the full fill colour in the
  middle of a sphere; shading shows towards the rim. `noLights()` gives flat colour, exact for
  faces at z = 0.
- `createShape(GROUP)` + `addChild(createShape(BOX, s))` keeps one retained shape you draw
  with a single `shape()` call. Example: `examples/processing/HeadlessJava/P3DChecks.java`.

## PShader (run here)
- Shader types (PShader tutorial): POINT, LINE and TRIANGLE; TRIANGLE splits into COLOR, LIGHT,
  TEXTURE, TEXLIGHT. Hint the type with `#define PROCESSING_TEXTURE_SHADER` etc.; a shader whose
  type does not match the current lights/texture state is ignored.
- Names Processing fills in: uniforms `transform`, `modelview`, `projection`, `normalMatrix`,
  `texMatrix`, `texture`, `texOffset`; attributes `vertex`, `color`, `normal`, `texCoord`;
  a fragment-only shader must use the default varyings `vertColor` and `vertTexCoord`.
- `shader.set("name", ...)` for floats, vec2/3/4 (several floats) and `PImage` samplers;
  `resetShader()` goes back to the built-in shaders.
- Measured (P2D, Mesa): `gl_FragCoord.y` grows upwards in a PGraphics; `texOffset` =
  (1/width, 1/height) inside `filter()`; `filter(PShader)` is exact away from colour edges but
  blends pixels within about 2 px of an edge, so do not rely on it for pixel-exact copies.
- Example: `examples/processing/HeadlessJava/ShaderChecks.java` + `shaders/*.glsl`.

## Plain Java against core.jar (run here)
```
javac -cp core.jar HeadlessChecks.java
xvfb-run -a java -cp "core.jar:svg/*:pdf/*:." HeadlessChecks out/
```
- Extend `PApplet`, put `size()`/`pixelDensity(1)` in `settings()`, start with
  `PApplet.main(MyClass.class.getName())`. Any Processing 4 `core.jar` works; py5 ships one in
  `site-packages/py5/jars/` together with `svg/` and `pdf/` library jars.
- No preprocessor: write `0.5f` not `0.5`, `int` not `color`, `color(255, 136, 0)` not `#FF8800`,
  and mark the methods `public`.
- The JAVA2D (default) window needs a display, so use `xvfb-run` on a server; draw into
  `createGraphics(w, h)` buffers and `save()` them, then end the JVM.
- `createGraphics(w, h, SVG, path)` / `(..., PDF, path)` only need the library jars on the
  classpath (the renderer is loaded by class name); call `dispose()` to finish the file.
- Measured (JAVA2D): `colorMode(HSB, 1)` with hue 0 and 1/3 gives exact 255,0,0 and 0,255,0;
  `fill(255, 128)` over black gives 128; `blendMode(ADD)` gives min(A + B, 255) (100+100 = 200),
  matching the reference formula; `noise()` stays inside [0, 1) and is reproducible after
  `noiseSeed()`.

## Gotchas
- `size()` with variables must be in `settings()`.
- `pixelDensity(2)` doubles buffer size on HiDPI; use `pixelDensity(1)` for exact pixel output.
- Hex colour literals (`#FF8800`) and `color` type are preprocessor features — fine in the
  PDE, but they break if you move code to plain Java.
- PDF/SVG renderers ignore pixel operations (`loadPixels`, `filter`, blend of images).
