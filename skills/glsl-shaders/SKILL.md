---
name: glsl-shaders
description: Writes, validates, renders and ports GLSL fragment shaders for creative coding — ShaderToy-style mainImage shaders, 2D/3D signed distance fields (SDF), raymarching with soft shadows and AO, noise (value, gradient, simplex, Voronoi/Worley, fBm, domain warping), cosine palettes, tone mapping, kaleidoscopes, Truchet tiles, plasma, metaballs, Mandelbulb and other distance-estimated 3D fractals, Monte Carlo path tracing (global illumination, Cornell box), tunnels, feedback/multipass buffers and image filters on an input picture (classic, generalized and anisotropic Kuwahara for a painterly look, XDoG and edge-aligned DoG for ink lines). Includes a headless renderer, a GLSL ES 1.00/3.00 validator, a Lygia-style #include resolver, plus porting recipes to plain WebGL, three.js ShaderMaterial, p5.js createShader/createFilterShader, TouchDesigner GLSL TOP, ISF, Hydra, glslViewer, KodeLife and HLSL, a Shader Park sculpture-to-GLSL compiler and a vertexshaderart-style renderer. Use when the user mentions a shader, GLSL, fragment shader, pixel shader, ShaderToy, Shader Park, Lygia, vertexshaderart, glslViewer, KodeLife, HLSL, ShaderTool, raymarching, SDF, distance field, Mandelbulb, 3D fractal, path tracing, global illumination, Cornell box, Kuwahara, painterly or oil-paint filter, XDoG, DoG edges, line drawing or ink filter, depth of field, CRT monitor look (screen curvature, Gaussian scanline beams, aperture-grille phosphor mask, chromatic aberration, vignette, retro TV effect, 브라운관 효과), bokeh, circle of confusion, lens blur post effect, procedural texture, noise shader, generative pattern on the GPU, or 셰이더 / 프래그먼트 셰이더 / 레이마칭.
---

# GLSL shaders (ShaderToy-style, portable)

## When to use
- Any per-pixel generative image or animation: patterns, noise fields, SDF graphics, raymarched 3D,
  post-effects, feedback trails.
- Porting a ShaderToy shader to a web page, three.js, p5.js, TouchDesigner, ISF or Hydra (or back).
- Shader Park sculptures (JS-like `sphere()`, `blend()`, `displace()` code from shaderpark.com): compile them
  to GLSL with `scripts/sp-to-frag.mjs`, then validate and render like any other shader here.
- Vertex shader art (vertexshaderart.com): drawing with only a vertex index, no geometry. Render with
  `scripts/vsa-render.mjs`; see `references/vertexshaderart.md`.
- Desktop live coding in glslViewer (terminal, one `.frag` with `BUFFER_n` / `DOUBLE_BUFFER_n` passes,
  `-E screenshot`) or KodeLife: wrap a `mainImage` shader with `scripts/port-host.mjs`, check a
  glslViewer-style multipass file headlessly with `scripts/glslviewer-render.mjs`; see `references/glslviewer-kodelife.md`.
- Shader code split into `#include` modules (Lygia-style: one function per file, `FNC_` guards, option
  defines): flatten with `scripts/glsl-include.mjs`; see `references/modular-glsl.md` and its license note.
- Global illumination in one pass: `examples/path-tracer.frag` (Monte Carlo path tracer, Cornell-style room,
  cosine-weighted diffuse bounces, mirror, glass with exact Fresnel and Beer-Lambert absorption, Russian
  roulette, light sampling combined with BSDF sampling by multiple importance sampling); see `references/path-tracing.md`.
- Filters on an input picture: `examples/kuwahara.frag` (classic, generalized and anisotropic Kuwahara: painterly,
  edge-keeping smoothing) and `examples/xdog.frag` (XDoG ink lines, isotropic or edge-aligned), rendered on any
  image with `render.mjs --image`; see `references/image-filters.md`.
- Depth of field from a colour + depth picture: `examples/depth-of-field.frag` (thin-lens circle of confusion,
  scatter-as-gather bokeh, round or polygonal blades, near blur spills over a sharp background but a far blur
  never smears over a sharp foreground; right half of the output shows the CoC).
- CRT / retro monitor look on any picture: `examples/crt.frag` (barrel curvature with a black border, one colour
  per scanline drawn as a normalised Gaussian beam that widens when bright, aperture-grille R/G/B stripes with
  brightness compensation, radial chromatic aberration, vignette; all blending in linear light).
- Not for scene graphs with meshes/cameras/lights — use the threejs skill (it can host these shaders);
  not for CPU canvas drawing — use the p5js skill.

## Quick start
```bash
(cd scripts && npm install)                  # once, from this skill dir: headless-gl + canvas (needs xvfb on Linux)
bash scripts/validate.sh my.frag                # GLSL ES 1.00 + 3.00 + WebGL1 loop lint
node scripts/render.mjs my.frag --out out.png --size 800x800 --time 2
node scripts/render.mjs my.frag --out frames/f_%04d.png --frames 90 --fps 30   # sequence
node scripts/render.mjs image.frag --bufA bufA.frag --time 4 --out fb.png       # feedback buffer
node scripts/render.mjs examples/kuwahara.frag --image in.png --out painted.png  # image filter on iChannel0
bash scripts/port_check.sh my.frag              # compile through WebGL2 / three.js / TD / ISF wrappers
node scripts/sp-to-frag.mjs sculpt.sp.js --out port.frag --bg 0.03,0.03,0.06   # Shader Park -> mainImage
node scripts/vsa-render.mjs art.vert --out out.png --mode POINTS --count 20000 --time 2  # vertex shader art
node scripts/port-host.mjs my.frag --to glslviewer --out my.gv.frag    # or --to kodelife (#version 150)
node scripts/glslviewer-render.mjs my.gv.frag --time 3 --out gv.png    # glslViewer-style passes, headless
node scripts/glsl-to-hlsl.mjs my.frag --out my.hlsl   # HLSL pixel shader for ShaderTool / D3D11 / Unity / Unreal
python3 scripts/hlsl_roundtrip.py /tmp/hlsl           # pixel check of the HLSL ports via glslang + spirv-cross
node scripts/glsl-include.mjs scene.frag --out flat.frag -I . -D FBM_OCTAVES=3  # resolve #include modules
bash scripts/check_modular.sh                   # guards, options, cycles in examples/modular/
bash scripts/verify.sh                          # re-check every example -> gallery/glsl-shaders/
```
Shader file contract (same as ShaderToy's Image tab):
```glsl
void mainImage(out vec4 fragColor, in vec2 fragCoord){   // fragCoord in pixels, origin bottom-left
  vec2 uv = (fragCoord - 0.5*iResolution.xy)/iResolution.y; // centred, aspect-correct, y in [-0.5,0.5]
  fragColor = vec4(0.5 + 0.5*cos(iTime + uv.xyx + vec3(0.0, 2.0, 4.0)), 1.0);
}
```
Provided automatically (do not redeclare unless you need to): `iResolution` (vec3, pixels),
`iTime`, `iTimeDelta`, `iFrame` (int), `iMouse` (vec4), `iChannel0` (sampler2D, with `--bufA` or `--image`).

## Workflow
1. **Write** `mainImage` in the portable subset below. Start from the closest file in `examples/`.
2. **Validate**: `bash scripts/validate.sh file.frag` — must print `OK` for ES 1.00 and ES 3.00.
3. **Render stills** at 2–3 different `--time` values and **look at the PNGs** (Read tool). Check:
   composition (nothing important cropped), contrast, aliasing on edges, banding, NaN/black pixels.
4. **Render a sequence** (`--frames N --fps F`) when motion matters; compare first/last frame for
   loops; assemble with `ffmpeg -framerate 30 -i f_%04d.png -pix_fmt yuv420p out.mp4` if available.
5. **Iterate** on parameters (scale, palette, speed) until it looks intentional, then **port**
   (`references/porting.md`) and run `scripts/port_check.sh`.

## Portable subset (compiles as GLSL ES 1.00/WebGL1 and ES 3.00/WebGL2)
Checked in this repo with glslangValidator (ES 1.00 vs 3.00) and the WebGL 1.0 spec.
- **Float literals everywhere**: `2.0*x`, not `2*x` — neither ES 1.00 nor 3.00 converts int↔float implicitly.
- **Loops**: `for (int i = 0; i < 64; i++)` with a constant start, a constant bound (`#define`/`const int`
  ok) and `++`/`+=` const; exit early with `break`. No `while`/`do-while` (WebGL1 forbids them),
  no `i < int(x)` bounds, don't modify `i` in the body. (`lint_es1.py` checks this; glslang does not.)
- **Array indexing (WebGL1)**: only constants or loop indices (no `arr[int(x)]`). Not linted — avoid.
- **No integer bit ops / `%` / `uint` / `switch`** in ES 1.00: use `mod(x, 2.0)`, `floor`, float hashes.
- **Missing in ES 1.00**: `round`, `trunc`, `tanh/sinh/cosh`, `inverse`, `transpose`, `determinant`,
  `isnan`, `fma`, array constructors `float[2](...)`, `mat2x2`-style types, non-constant global
  initialisers (`float g = iTime;` at file scope). Write `floor(x + 0.5)`, explicit formulas, `mat2(...)`.
- **Derivatives** (`fwidth`, `dFdx`) need `#extension GL_OES_standard_derivatives : enable` in ES 1.00.
  Prefer analytic pixel size: `px = 1.0/iResolution.y` for the centred `uv` above.
- **Textures**: write `texture(...)`; in ES 1.00 hosts add `#define texture texture2D` (the tools here
  do it). `texture2D` does not exist in ES 3.00.
- **No `#version` and no `precision` line in the file**: hosts add them (`render.mjs` uses highp
  when available). Keep `const` initialisers to literals/built-in calls.
- `atan(y, x)` is the two-argument form (there is no `atan2`). `mod` of negatives is `x - y*floor(x/y)`.

## Core patterns (details in references/)
- **Coordinates**: `uv = (fragCoord - 0.5*iResolution.xy)/iResolution.y`; pixel size `1.0/iResolution.y`;
  `fragCoord/iResolution.xy` for 0..1 texture-style UVs.
- **Anti-aliasing**: draw SDFs with `mix(fg, bg, smoothstep(-px, px, d))`; scale `px` by any zoom
  factor you applied to `uv`. Supersample raymarchers (render 2x, downscale) for finals.
- **Colour**: pick colours in display space for flat 2D work; for lighting work in linear space,
  tone-map (ACES fit / Reinhard), then `pow(col, vec3(1.0/2.2))` or exact sRGB. Cosine palettes
  `a + b*cos(6.28318*(c*t + d))` give coherent colour ramps fast.
- **Noise**: fBm of value/simplex noise; domain warp `fbm(p + 4.0*fbm(p + ...))`; Voronoi for cells.
- **SDF**: compose primitives with `min`/`max`/`smin`; transform the *point*, not the shape.
- **Raymarching**: `map(p)` → distance; march ≤128 steps with relative epsilon; tetrahedron normal;
  soft shadow `min(res, k*h/t)`; 5-tap AO; fog `mix(col, sky, 1.0 - exp(-k*t*t*t))`.
- **Determinism**: animate from `iTime`/`iFrame` only; hashes instead of random; same input → same frame.

## Gotchas
- Black image: NaN from `pow(negative, x)`, `normalize(vec3(0))`, `sqrt(<0)`, division by 0 — clamp.
- Image looks washed out: double gamma (gamma applied on colours already picked in display space).
- Blocky noise after long runs: float precision of large `iTime`; use `mod(iTime, 1000.0)`.
- Raymarch holes/banding: inexact SDF (twist/displace) → scale step by 0.5–0.8; offset shadow rays.
- ShaderToy's `#define ZERO min(iFrame,0)` loop trick is ES 3.00-only (breaks WebGL1 rules).
- `sin`-based hashes differ across GPUs/precisions; prefer the `fract` hashes in `references/noise.md`.
- 8-bit feedback buffers leave ghost trails with pure multiplicative decay; subtract a small constant.
- headless-gl compiles ES 1.00 only and does **not** enforce WebGL1 loop/index limits — browsers do.
  Always run `validate.sh` (it adds the ES 3.00 compile and the loop lint).
- Shader Park: `input(value, min, max)` takes its uniform name from the variable (`let k = input(0.5)`);
  passing a name string fails with "must be constant numbers". The port freezes such uniforms at their
  default, and the miss branch `discard`s unless you pass `--bg`. Its own output is GLSL ES 3.00 only.
- Vertex shader art: `vertexId` is a float attribute (WebGL1 has no `gl_VertexID`); point size has a
  hardware cap and lines are 1 px, so thickness comes from more vertices. No sound/touch textures here.
- glslViewer: a pass exists only if its sampler is declared (`uniform sampler2D u_doubleBuffer0;` creates the
  `DOUBLE_BUFFER_0` pass); `u_mouse` is vec2 and `u_date` vec4. KodeLife's uniform names are whatever the
  project's parameters are called (`time`, `resolution`, `prevFrame` in published sketches). Its sketches are
  `#version 150`: use `texture()` and an `out vec4`, not `texture2D`/`gl_FragColor`. `glslviewer-render.mjs` picks
  a pass order that the glslViewer wiki doesn't state.
- `#include` modules: set an option define **before** the include (the library's `#ifndef` default wins
  otherwise); `-D` on `glsl-include.mjs` beats both. Without `FNC_` guards a diamond include gives
  `function already has a body`. Lygia itself is non-commercial (Prosperity 3.0.0) unless you hold its Patron license.
- Fractal distance estimates (Mandelbulb): `0.5*log(r)*r/dr` is approximate and can go to 0 or below where the
  orbit has not escaped in `ITERS` steps; stop at `d < eps*t` (eps ~5e-4) rather than a fixed eps, clip rays to a
  bounding sphere (power 8 fits in r < 1.1), and keep `ITERS` around 8-12: more iterations sharpen detail near the
  surface but cost every step. The power-8 bulb has 7-fold symmetry about its own z axis, not 8, and no up/down mirror.
- Path tracing: a bounce that starts exactly on its surface can hit that surface again at t ~ 0. With
  neither a hit epsilon nor an origin offset the furnace test came out 60% too dark; either fix alone made it
  exact. Don't seed the random stream through `sin()` of a large number (a seed of 1e5 times 91 has float32
  steps of 1.0): the example uses Wichmann-Hill, whose products stay exact in float32. Without light sampling a
  small light means noise: error only halves per 4x samples (measured 1.99 and 1.98). Sample the light too
  (next event estimation) and weight both strategies with the power heuristic: alone, light sampling breaks
  down for a big light close to a surface (RMS 175 levels where BSDF sampling gave 2.1). For glass, normalise the
  sphere normal and every reflected direction: left as `(p - c)/r` and `reflect()`, grazing rays that reflect
  many times inside a sphere drift until trapped (68 of 40000 furnace pixels lost light; 354 with GLSL
  `refract()` as well, whose own cos(theta_t) can disagree with the Fresnel test's).
- Kuwahara (and any filter after a paper written for 0..255 pixels): measure standard deviations in 0..255 units or
  rescale Q. With colours in 0..1 the generalized filter at Q = 8 blurred a step edge to 2.6 px instead of 0.8 px.
  The classic filter cannot erase a 1-px line on its own column (all four squares contain it): 14.3% survives.
- XDoG: the paper's eps and phi are for Lab L* in 0..100; with 0..1 luminance use eps/100 and phi*100, and set eps
  near the picture's midtone. Its sharpening p turns noise into texture (8.7% of a flat noisy field dark at p 20,
  32.7% at p 60): abstract or denoise first (Kuwahara works).
- CRT: blend the beams and the mask in linear light and normalise them, or the picture darkens: our flat grey
  keeps 1.002 of its linear mean with normalised beams and the mask boost 3 / (1 + 2 MLO). Boosted stripes clip on
  white (the leak measured 0.61 instead of 0.35 until we tested on grey), so leave headroom or accept the clip.
  Tie the scanline count to the screen height, not to output pixels, so it survives resizing (40 lines at 240 and
  480 px). The grille needs at least one output pixel per stripe (MPX); the gallery uses 2 px stripes so
  the R, G, B columns stay visible in the zoom. Curvature pushes the picture's edge in to where p (1 + k p^2) = 1.
- Depth of field: an 8-bit LDR light spreads into a dim bokeh disc (a 1.0 pixel over a 10 px CoC leaves 1/314 per
  pixel, which 8-bit rounds away), so feed HDR or make highlights a few pixels wide. Normalising by the summed
  weights makes a near blur over a sharp wall too thin: 0.32 of the near colour at the edge where a lens gives
  about 0.5. Let a background tap spread only as far as this pixel's own CoC, or a blurry far wall tints the
  edge of a sharp object (9 px without that rule, 0 with it). The plain per-pixel gather (each pixel blurs with
  its own CoC) cannot spill a near blur at all. Cost is (2 MAXR + 1)^2 taps; cap the CoC.
- Performance: cost = pixels × per-pixel work. Lower loop counts, octaves and raymarch steps first;
  render at half resolution and upscale for heavy scenes; avoid branches that diverge per pixel.

## Where to look next
- `references/noise.md` — hashes, value/gradient/simplex noise, fBm, turbulence, ridged, domain warp, Worley.
- `references/sdf.md` — 2D/3D primitives, booleans, smooth min/max, repetition, twist, rounding (after iq).
- `references/raymarching.md` — complete raymarch template: camera, normals, soft shadows, AO, fog.
- `references/color.md` — cosine palettes (iq presets), sRGB, tone mapping, HSV, dithering.
- `references/patterns.md` — polar/kaleidoscope, tiling, brick/mirror, Truchet, easing, seamless loops.
- `references/multipass-feedback.md` — buffers, ping-pong, decay trails, reaction–diffusion, accumulation.
- `references/shader-park.md` — Shader Park sculpt API, what `sp-to-frag.mjs` changes, other hosts.
- `references/vertexshaderart.md` — vertexId-only drawing: contract, id-to-shape patterns, modes, gotchas.
- `references/glslviewer-kodelife.md` — glslViewer uniforms, defines, one-file passes, console export; KodeLife parameters.
- `references/hlsl-porting.md` — GLSL → HLSL table (matrix order, `mod`, casts, `SV_Position` flip), ShaderTool notes, round-trip check and its blind spot.
- `references/modular-glsl.md` — Lygia's file/guard/option conventions, its license, `glsl-include.mjs`, writing a module.
- `references/porting.md` — ShaderToy ↔ WebGL1/2 ↔ three.js ↔ p5.js 2.x ↔ TouchDesigner ↔ ISF ↔ Hydra.
- `references/image-filters.md` — Kuwahara family and XDoG: formulas, parameters, what the checks measured, cost.
- `references/path-tracing.md` — the path loop, cosine sampling, Russian roulette, self-hits, GLSL ES random numbers, reference-free checks.
- `references/sources.md` — URLs read while writing this skill.
- `examples/` — `domain-warp-fbm`, `sdf-2d-shapes`, `voronoi-cells`, `raymarch-scene`, `sdf-3d-blobs`,
  `kaleidoscope`, `truchet`, `plasma-palette`, `metaballs`, `tunnel`, `mandelbulb`, `path-tracer`, `kuwahara`, `xdog`, `depth-of-field`, `crt`, `feedback/{bufA,image}`,
  `shader-park/coral-bloom.sp.js` (Shader Park sculpture), `vertexshaderart/{phyllotaxis-bloom,harmonograph-strip}.vert`,
  `glslviewer/ink-swirl.frag` (BUFFER_0 + DOUBLE_BUFFER_0 in one file), `modular/ink-rings.frag` + `modular/lib/`
  (our own Lygia-style module library: math, space, generative, color, sdf, draw).
- Scripts: `render.mjs` (headless renderer), `sp-to-frag.mjs` (Shader Park compiler + port), `vsa-render.mjs` (vertex shader art), `port-host.mjs` (glslViewer / KodeLife wrappers), `glslviewer-render.mjs` (glslViewer-style multipass stand-in), `glsl-to-hlsl.mjs` + `hlsl_roundtrip.py` (HLSL port and its pixel check), `glsl-include.mjs` + `check_modular.sh` (#include resolver and its checks), `validate.sh`, `lint_es1.py`, `port_check.sh`, `check_mandelbulb.py` (Mandelbulb distance-estimate checks), `check_path_tracer.py` (path tracer vs closed forms), `check_kuwahara.py` (Kuwahara filters vs NumPy), `check_xdog.py` (XDoG vs NumPy and closed forms), `check_dof.py` (depth of field vs NumPy and the thin lens), `verify.sh`.

## Verification status
- CRT (2026-12-24): `examples/crt.frag` passes `validate.sh` (ES 1.00 + 3.00), the four port wrappers and the
  glslViewer pixel match; `check_crt.py` 10/10 in about 6 s: GPU = NumPy with every feature on (100% of channels
  within 2/255), flat grey keeps its linear mean (1.0023 / 1.0022 with the mask), scanline profile within 0.0017 of
  three normalised Gaussians, gap / peak 0.22 for dark grey vs 0.94 for white, grille cycling R, G, B with leak
  0.347 (MLO 0.35), curved border at row 231 / column 307 vs 230.6 / 307.5, colour fringe 4 px vs 4.00, 40
  scanlines at 240 and 480 px, vignette 0.790 vs 0.791; gallery viewed. Untested: slot and shadow masks, interlacing,
  real phosphor bloom and halation, NTSC colour bleed, a three.js or TouchDesigner host.
- Depth of field (2026-12-23): `examples/depth-of-field.frag` passes `validate.sh` (ES 1.00 + 3.00) and the four port
  wrappers; `check_dof.py` 10/10 in about 10 s: in-focus picture unchanged (0/255), GPU = NumPy within 1/255 on a
  layered scene and 0/255 for hexagonal blades, flat colour over random depth unchanged, point light becomes a flat
  disc of radius 8.0 px vs thin lens 8.17, energy 1.000 in float (0.87 after 8-bit), near blur spills 10 px over a
  sharp wall where the per-pixel gather spills 0, far blur tints 0 px of a sharp object (9 without the depth rule),
  lit areas 301 vs pi r^2 314 and 255 vs hexagon 260, CoC view colours; gallery viewed. Untested: HDR input, a
  separable or half-resolution version, partial-occlusion layers, the HLSL port (skipped: textures), the glslViewer
  pixel match (skipped: our glslViewer stand-in binds iChannel0 to a feedback buffer, so the shader reads its own
  output back as depth), a browser.
- XDoG (2026-12-21): `examples/xdog.frag` passes `validate.sh` and the four port wrappers; `check_xdog.py` 7/7 in about
  8 s: GPU = NumPy within 0.5/255 (isotropic and edge-aligned); flat fields equal T(c); a ramp crosses 0.5 within
  0.03 px of the prediction; an edge between 0.7 and 0.9 gets no line at p = 0 and a 3 / 6 px line at sigma 1 / 2;
  under noise the edge-aligned mode leaves 0% specks vs 1.31% isotropic; p 0 / 20 / 60 darkens 0 / 8.7 / 32.7% of a
  flat noisy field. Gallery: Kuwahara then XDoG over the path-traced room (inspected). The curved-flow FDoG of the
  paper now runs in NumPy (computer-vision-input `examples/fdog.py`); untested here: hatching textures, the HLSL port (skipped: textures), a browser, video.
- Kuwahara (2026-12-21): `examples/kuwahara.frag` passes `validate.sh` (ES 1.00 + 3.00) and the four port wrappers;
  `check_kuwahara.py` 8/8 in about 10 s: `--image` upload bit-exact; GPU = NumPy reference (generalized and
  anisotropic within 0.5/255; classic 0.01% of values differ on near-tied squares); constant images unchanged; noisy
  step edge kept at 0.8 px with noise 12.7 -> 1.8 levels (13x13 box: 10.5 px); Q = 0 = the sector-weighted Gaussian
  (0.5/255); 1-px line keeps 14.4% classic (7/49 predicted), 6.5% generalized, 22.2% anisotropic; stripe direction
  1.3 deg off, contrast 98% anisotropic vs 83% generalized. Gallery: before/after of the domain-warp picture
  (inspected). Untested: the HLSL port (the porter refuses textures, so `hlsl_roundtrip.py` skips it), a browser,
  real photos, video.
Run in this repo on Linux (node 22, headless-gl 8 under xvfb-run, glslangValidator), 2026-12-12:
- `bash skills/glsl-shaders/scripts/verify.sh` → `verify: ALL PASSED`:
  - `validate.sh`: all 12 example shaders (10 single-pass + feedback `bufA`/`image`) compile as
    GLSL ES 1.00 and ES 3.00 and pass the WebGL1 loop lint.
  - `port_check.sh`: all 12 compile inside the WebGL2, three.js-ShaderMaterial-prefix, TouchDesigner
    (GLSL 4.60) and ISF (GLSL 1.10) wrappers. TD/ISF/three built-ins are **stubbed declarations**, so this
    checks GLSL validity of the wrapper code, not the host applications.
  - The ```glsl blocks of `noise.md`, `sdf.md`, `raymarching.md`, `color.md`, `patterns.md` compile
    (ES 1.00 + 3.00); the raymarching template is also rendered.
  - Rendered to `gallery/glsl-shaders/`: 10 stills (640×640, t=2), the feedback pair (121 simulated
    frames), a 3-frame sequence of `sdf-3d-blobs` (frames differ), the raymarch template. All pass the
    blank check (grayscale stddev ≥ 3); every PNG was also inspected visually.
- Mandelbulb (2026-12-17): `examples/mandelbulb.frag` (power 8, scalar-derivative distance estimate, orbit-trap
  colour, soft shadow) passes `validate.sh` and all four `port_check.sh` wrappers and renders at 640×640 in about 9 s
  under headless-gl, identical on two runs, and its HLSL port matches pixel for pixel (mean |diff| 0.000); the example count above is now 11 single-pass (13 with the feedback pair).
  `scripts/check_mandelbulb.py` passes 10 checks in about 10 s: the triplex power keeps |w^8| = |w|^8 (3.3e-16), is
  the identity at power 1 and a complex square on a half-plane at power 2; the farthest set point on 4000 rays is at
  radius 1.095 (< the 1.25 clip sphere); membership agrees after a 2pi/7 turn and a y-mirror (1.0000) but not after
  2pi/8 (0.961) or a z-mirror (0.912); the median estimate rises 0.0000 / 0.0020 / 0.0326 at 0.01 / 0.05 / 0.2
  outside the bisected surface; of 2811 outside points with estimate > 3e-3, none has a set point inside the
  promised ball (60 probes each), while points with tinier estimates can; 400 random rays never step past the first
  crossing found by a 0.002 scan; 10 iterations sit 2.9e-4 from 30 near the surface (4 iterations 5.4e-3); 99.1% of
  traced hits have the set within 0.02 and all are outside 0.02 back along the ray; 98.9% of normals face the
  viewer; the shader's 96×96 hit mask matches the numpy tracer on 99.99% of pixels. Untested: other powers' looks,
  Mandelbox / Julia-bulb variants, a trig-free polynomial power, the analytic-Jacobian or gradient estimates.
- Path tracer (2026-12-21): `examples/path-tracer.frag` passes `validate.sh` (ES 1.00 + 3.00), all four port wrappers
  and the HLSL round trip (mean |diff| 0.001); 512 samples per pixel at 640x640 render in a few seconds under
  headless-gl (`gallery/glsl-shaders/path-tracer.png`, inspected). `scripts/check_path_tracer.py` passes 7 checks in
  about 10 s: furnace test (albedo 0.8 sphere, white sky) gives 0.804 with zero pixel spread under cosine sampling;
  uniform hemisphere sampling keeps the mean (0.797) but adds 11.6 levels of noise vs the predicted 11.8; with no hit
  epsilon and no origin offset the sphere is 60% too dark; inside a closed emitting sphere 4 bounces give
  E(1-a^4)/(1-a) and Russian roulette gives E/(1-a) = 1.0006 vs 1.0000; RMS error vs a 4096-sample render falls
  1.99x and 1.98x per 4x samples; same seed, same pixels. Untested: glass, textures, progressive accumulation across
  frames (the renderer's buffers are 8-bit).
  Light sampling and MIS (2026-12-21, 10 checks, about 20 s): a white floor under a 1 x 1 panel matches the closed-form
  point-to-rectangle form factor (itself checked against brute-force integration to 1e-6) with mean error +0.15 /
  +0.01 / +0.01 levels for BSDF / light / MIS sampling and RMS 13.8 / 2.1 / 2.0; a 6 x 6 panel 0.1 above the floor
  flips it: RMS 2.1 / 175 (9% of pixels saturated) / 8.9. In the room at 32 samples RMS falls 17.07 -> 4.23, about
  16x fewer samples for the same error; image means agree within 0.04 levels. The gallery render now uses MIS.
  Glass (2026-12-21, 13 checks, about 25 s): a lossless glass sphere and cube (with total internal reflection) in a
  white sky give exactly 1 in every pixel; a slab seen head-on gives 0.9228 vs (1 - R)/(1 + R) = 0.9231 at IOR 1.5
  and 0.7097 vs 0.7101 at 2.4, and 0.5590 vs 0.5593 with absorption 0.5. HLSL round trip mean |diff| 0.001.
  Untested: rough glass, dispersion, the 1/eta^2 radiance scaling (not needed for camera paths here).
- Shader Park (2026-12-14, shader-park-core 0.2.8): `coral-bloom.sp.js` compiles; Shader Park's own GLSL ES 3.00
  output passes glslangValidator; the port (with and without `--bg`) passes `validate.sh`; rendered at t=2
  (`gallery/glsl-shaders/shader-park-coral-bloom.png`, inspected) and t=3.5 (frames differ).
  Not run: Shader Park's three.js, p5, TouchDesigner and Hydra targets and its minimal browser renderer.
- Vertex shader art (2026-12-14): `phyllotaxis-bloom.vert` (POINTS, 24000) and `harmonograph-strip.vert` (LINE_STRIP,
  12000) compile as GLSL ES 1.00 vertex shaders (glslangValidator on the full source `vsa-render.mjs` builds) and render
  at t=2 (`gallery/glsl-shaders/vsa-*.png`, inspected) and t=3.5 (frames differ). Not run: vertexshaderart.com itself,
  ossia score, sound/touch inputs, TRIANGLES modes.
- glslViewer / KodeLife (2026-12-14): all 11 single-pass and feedback shaders wrap for both hosts and compile with
  glslangValidator (glslViewer file as desktop GLSL without `#version`, KodeLife as `#version 150`). The 10 glslViewer
  wrappers render pixel-identical to `render.mjs` (256×256, t=2) through `glslviewer-render.mjs`, and `bufA` mapped to
  `DOUBLE_BUFFER_0` matches `render.mjs --bufA` after 91 frames. `ink-swirl.frag` compiles per pass as GLSL 1.20,
  renders (`gallery/glsl-shaders/glslviewer-ink-swirl.png`, inspected), repeats byte-identically, and t=3 differs
  from t=5. Not run: glslViewer itself (not in apt or PyPI here; it builds from source) and KodeLife (desktop app).
- HLSL / ShaderTool (2026-12-15, glslangValidator 15.1.0, spirv-cross 2021.01.15 from apt): all 10 single-pass
  examples ported with `glsl-to-hlsl.mjs`, compiled by glslang's HLSL front end, decompiled with spirv-cross and
  rendered: pixel-identical to the GLSL (mean |diff| 0.000). Wrong ports differ as they should: GLSL matrix order on
  `sdf-2d-shapes` (10.6) and `domain-warp-fbm` (46.6), no `SV_Position` flip (40.7). Sheet:
  `gallery/glsl-shaders/hlsl-roundtrip.png` (inspected). Blind spot: glslang maps HLSL `fmod` to `OpFMod`, so a
  fmod-for-mod mistake is not visible here. Not run: ShaderTool (Windows app), fxc/dxc, a D3D11 device, Unity/Unreal.
- Modular GLSL (2026-12-15): `check_modular.sh` passes. All 11 files in `examples/modular/lib/` carry the header and
  their `FNC_<NAME>` guard and compile alone (ES 1.00 + 3.00); `ink-rings.frag` resolves to 12 files / 237 lines,
  validates and renders (`gallery/glsl-shaders/modular-ink-rings.png`, inspected). With every include inlined
  (4 copies of `hash21.glsl`) the guards keep one definition and pixels are identical; with guards stripped
  glslangValidator fails with `'hash21' : function already has a body`. `-D FBM_OCTAVES=6` is byte-identical to the
  scene's default, `FBM_OCTAVES=1` changes 97.0% of pixels and `FBM_NOISE_FNC=ridge` 97.8%; a cycle and a missing file
  are reported. Not run: Lygia itself (not vendored, for license reasons), lygia.xyz's `resolveLygia`, bundler plugins.
- Rendering uses WebGL1/ES 1.00 (headless-gl); ES 3.00 is compile-checked only.
- Reference-only (not executed here): the JS host snippets in `porting.md` (plain WebGL2 page, p5.js,
  TouchDesigner network setup, ISF host, Hydra) and the reaction–diffusion/particle notes in
  `multipass-feedback.md`. No real browser or GPU was available.
