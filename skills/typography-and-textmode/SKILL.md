---
name: typography-and-textmode
description: Generative typography and text/pixel image effects. Turns font outlines into points and paths with opentype.js (also p5 textToPoints), drives variable-font axes, sets text on a path, builds grid-based posters and looping kinetic type frames. Converts images to ASCII art (measured character ramps, edge-aware), textmode/ANSI graphics (textmode.js for the browser), 1-bit dithering (Floyd-Steinberg, Atkinson, ordered Bayer), CMYK halftone dots, pixel sorting, glitch and datamosh, limited-palette pixel art at TIC-80's 240x136, and word clouds (tag clouds, Wordle-style layouts: pixel-exact word sprites on a spiral with bit-packed collision tests, d3-cloud style). Use for kinetic typography, type posters, lettering as generative geometry, ASCII or textmode art, retro/1-bit looks, risograph-style halftone, glitch art, or when the user says 타이포그래피, 키네틱 타이포, 아스키 아트, 디더링, 하프톤, 픽셀아트, 글리치, 워드 클라우드, 텍스트 모드, 폰트 아웃라인, DrawBot, shoebot, NodeBox, basil.js. Also DrawBot (drawbot-skia) and shoebot posters to PDF/SVG. Bundles OFL fonts (Space Grotesk variable, Space Mono), 14 examples with numeric self-checks, a kinetic-type template and a verify script.
---

# Typography and textmode

## When to use
- Letters are the material: outlines to sample, fill, displace, plot or animate; posters on a grid;
  variable-font weight as a parameter; text flowing along a curve.
- An image should be re-rendered *as* characters, dots or a limited palette: ASCII, textmode/ANSI,
  1-bit dithers, CMYK halftone, pixel art, or deliberately broken (pixel sort, glitch, datamosh).
- Not for: data charts (use data-art), shader-only post effects at 60 fps (glsl-shaders has the
  GPU versions of dithering/ASCII), pen-plotter path optimisation (plotter-svg).

## Quick start
```bash
cd skills/typography-and-textmode
(cd scripts && npm install)            # opentype.js 2.0.1 only
bash scripts/verify.sh                 # renders all examples -> gallery/typography-and-textmode/
cd examples && node glyph_points.mjs --out /tmp/type.svg      # one example
python3 dithering.py --out /tmp/dither.png
```
Python needs numpy, Pillow, cairosvg (SVG->PNG) and fontTools (variable-font instancing for the
Pillow test image). Every example takes `--out`, is seeded, and prints one line of stats; it exits
non-zero when a check fails.

## Examples
Node / opentype.js (write SVG; verify rasterises with cairosvg):

| file | what it shows | checks (measured here) |
|---|---|---|
| `glyph_points.mjs` | "TYPE" outlines flattened and resampled to even points, holes found by winding | 5 contours, 1 hole, 424 pts |
| `variable_weights.mjs` | Space Grotesk `wght` 300→700 in 9 steps | ink area rises monotonically ×1.87 |
| `text_on_path.mjs` | glyphs placed by arc length along a spiral, rotated to the tangent | 503 glyphs use 7203 of 7211 px |
| `type_poster.mjs` | A-series poster on a 12-column, 12 px baseline grid | every baseline on grid, blocks on columns, inside margins |
| `kinetic_frames.mjs` | 48-frame seamless loop of displaced outlines + contact sheet | loop error 1e-13 px, max step 3.56 px |

Python / numpy + Pillow (all use the same synthetic test image from `testimage.py`):

| file | what it shows | checks (measured here) |
|---|---|---|
| `dithering.py` | Floyd–Steinberg (serpentine, linear light), Atkinson, Bayer 8×8 | FS keeps mean (0.2856→0.2848); ramp block error FS 0.0035 |
| `halftone_cmyk.py` | GCR separation, rotated screens C15/M75/Y0/K45, area-true dots | coverage within 0.007 of target per ink |
| `pixel_sort.py` | brightness-interval sorting along rows | 872 runs, rows keep their pixels, runs monotonic |
| `glitch_datamosh.py` | RGB split, slice shift, block-motion datamosh between two frames | recovers offset 6 and motion (−2, 3) |
| `pixel_art_tic80.py` | 240×136, Sweetie 16 palette, CIELAB + Bayer between nearest pair | 10 colours, all in palette |
| `ascii_art.py` | ramp measured from the font, aspect-correct cells, Sobel edge chars, `.txt` | tone correlation 0.891 |
| `textmode_plasma.py` | 80×36 char/colour grid, PNG + ANSI truecolour `.ans` | every ramp char used, no missing glyphs |
| `msdf_text.py` | multi-channel signed distance field text written from scratch: TrueType quadratics (fontTools), edge colouring, per-channel pseudo-distance, error correction, the median + screen-pixel-range shader in numpy | 135 edges coloured with 0 rule breaks; worst convex corner gap 0.152 texel vs SDF 0.486; 793 vs 166 wrong pixels near corners; 8-bit storage moves the edge <= 0.0075 texel; 10 checks |
| `word_cloud.py` | word cloud: glyph masks placed largest first along an Archimedean spiral, 32-pixel packed collision board | 79 of 80 words, no shared or touching pixels, 2000/2000 packed vs plain probes agree, 11 checks |

Python vector environments (`examples/python-vector/`, notes in `references/python-vector.md`):

| file | what it shows | checks (measured here) |
|---|---|---|
| `drawbot_poster.py` | DrawBot API on drawbot-skia: dot field on a radial wave, `wght` ramp, ring of letters; PNG + PDF + SVG | 595×842, PDF and SVG written, 6 runs byte-identical |
| `shoebot_grid.bot` | shoebot (NodeBox 1 grammar on cairo): field-driven rotated squares and text | `sbot -o` PNG/SVG/PDF, SVG text as outlines, 2 runs identical |

basil.js (InDesign's scripting API in Processing style) is covered in the same reference as notes
only; it needs InDesign and was not run.

`templates/kinetic-type.html`: browser sketch (opentype.js from jsDelivr, canvas, frame-indexed loop,
S saves a PNG). Serve the skill folder over http so the font can be fetched.

## Workflow
1. **Pick the font first and check coverage.** List the glyphs you need and test the cmap
   (fontTools) — Space Mono, for instance, lacks box-drawing characters. Keep the licence file next
   to any font you ship (OFL lets you bundle and modify, not sell the font alone, and reserved names
   apply to modified versions).
2. **Get geometry, not pixels, for type.** opentype.js → commands → `flatten` → `resample`
   (`scripts/deps.mjs`). Lay out glyph by glyph with kerning; opentype.js 2.0.1's `font.getPath`
   failed on Space Mono's GSUB, and it never does complex-script shaping (use HarfBuzz for that).
3. **Variable fonts:** `font.variation.set({ wght })` and pass the font as `getPath`'s 5th argument.
4. **Lay out on a grid.** Baseline unit, columns, margins as numbers; snap and assert (see
   `type_poster.mjs`). Treat optical corrections (overshoot, tracking at large sizes) as explicit
   offsets.
5. **For image effects, work in the right space:** dithering error in linear light, palette
   distance in CIELAB, halftone dot *area* proportional to coverage, ASCII ramps measured from the
   actual font at the actual cell size.
6. **Animate by frame index** (`phase = 2πf/N`), export numbered frames, assemble with
   export-and-delivery. Ordered dithering doesn't shimmer between frames; error diffusion does.
7. **Show crisp:** upscale pixel art and dithers by integers with nearest-neighbour; export type as
   SVG outlines for print/plotter/laser.

Details, kernels and gotchas: `references/techniques.md`.

## Gotchas found here
- opentype.js 2.0.1: `getPath` on whole strings throws on chained-context `ccmp` (Space Mono).
- Without the font argument, `glyph.getPath` ignores variation settings.
- cairosvg draws `hsl()` colours as black; write `rgb()`.
- Pillow ellipses are 1 px wider than the radius you ask for (inclusive box).
- Atkinson drops 1/4 of the error on purpose: highlights and shadows clip (mean 0.2686 vs 0.2856).
- Nearest-colour-plus-dither everywhere speckles flat areas in pixel art; dither only between the
  two nearest palette colours.
- ASCII cells are ~1:2; sampling square cells stretches the image vertically.
- drawbot-skia: `from drawbot_skia.drawbot import *` brings in a `random` name that shadows the module;
  it has no `textBox`/`FormattedString`/multi-line text, and its SVG keeps `<text>` (font needed to view).
  The first run in a fresh container segfaulted once (likely font cache); later runs were fine.
- Word clouds: test collisions on the glyph pixels, not bounding boxes, and dilate the candidate by the
  padding (not the board) so the gap rule holds both ways. An Archimedean step of 0.1 rad moves r x 0.1 px,
  so far from the centre the steps are coarse; very full canvases need a finer step or a second pass.
- MSDF: a one-channel SDF rounds every corner by about half a texel; the median of three coloured channels
  keeps them (convex gap 0.15 texel, pixel floor 0.09). Corners closer than ~1.5 texels (a tiny flat at the tip
  of a notch) can't be resolved by either, so size the field for the smallest feature, not the em.
- MSDF without error correction leaves specks at T-junctions (37 wrong probes here, 0.3 to 0.7 texel inside the
  ink). A half-texel probe grid missed them; a 1/8-texel grid compared against the plain SDF found them.
  Flattening a texel to its median fixes it but rounds the corner next to it (worst concave gap 0.48 texel).
- MSDF storage: keep `screenPxRange = pxrange x scale >= 1` (2 or more for clean anti-aliasing), read the
  texture as linear (not sRGB), and remember values clip beyond pxrange, so effects like outlines and glows
  only reach pxrange texels out.
- shoebot 1.4.0 from PyPI needs `libgirepository-2.0-dev`, the Pango gir typelibs and `setuptools<81`.

## Related skills
p5js (`textToPoints`, `textToContours` in the browser), glsl-shaders (dither/ASCII as GPU passes),
plotter-svg (outline text to pen plots), export-and-delivery (frames → video/GIF), data-art
(typographic data pieces).

## Verification status
Run here (Linux, Node 22.23, Python 3.13, Pillow 13.0, numpy 2.5, cairosvg 2.9.1, fontTools 4.69) on 2026-12-12:
- **`bash scripts/verify.sh`: ALL PASSED** -> `gallery/typography-and-textmode/`.
  - All 12 examples (plus the test-image generator) exited 0 with their checks passing (numbers
    in the tables above); 48 kinetic frames written to `gallery/.../seq/kinetic/`.
  - All 13 PNGs passed `scripts/check_image.py` (grayscale stddev 15–107, threshold 3).
  - Determinism: `dithering.py` and `glyph_points.mjs` give byte-identical output on a second run.
  - `templates/kinetic-type.html`: its module script passes `node --check`.
  - Both OFL licence files are present next to the fonts.
- 2026-12-14: `drawbot_poster.py` (drawbot-skia 0.5.1, skia-python 144.1) and `shoebot_grid.bot`
  (shoebot 1.4.0 in a venv, `SBOT=/path/to/sbot`) render in verify.sh; both PNGs viewed and passed the
  image check (stddev 47.5 and 60.4). Without the packages they print SKIPPED. Not run: the DrawBot app
  (macOS only), shoebot's window and live `var` sliders, basil.js (needs InDesign).
- 2026-12-21: `msdf_text.py` (10 checks, about 16 s) renders "AMSDF&" from 32-texel fields with pxrange 4 into
  `msdf_text.png`; the picture was viewed and specks at T-junctions led to the finer artefact probe.
- Every gallery PNG was opened and reviewed; dithering metric, halftone dot size, pixel-art
  speckle, ASCII contrast, textmode palette/frame, text-on-path colours and the kinetic contact
  sheet were reworked after review.
- **Not tested here:** the browser template and textmode.js (no browser in this environment),
  the MSDF shader on a GPU (the same median + screenPxRange code runs here in numpy), msdfgen itself, cubic (CFF) fonts in `msdf_text.py` (it splits cubics into 4 quadratics, untested), p5 `textToPoints` / `textToContours`, HarfBuzz shaping and non-Latin scripts, WOFF2 fonts,
  real video datamosh with ffmpeg, TIC-80 itself, physical output (print, riso, plotter).
