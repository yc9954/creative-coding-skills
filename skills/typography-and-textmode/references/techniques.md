# Typography and textmode techniques: notes and gotchas

Notes behind each example. Numbers marked "measured here" come from `scripts/verify.sh` runs.

## 1. Font outlines as geometry (opentype.js)
- `opentype.parse(arrayBuffer)` in Node or the browser (`opentype.load` also exists). A glyph path is a
  list of commands `M L Q C Z` in **y-down** pixel space once you call `glyph.getPath(x, y, size)`.
- **Shaping gotcha (opentype.js 2.0.1, found here):** `font.getPath(text, …)` on Space Mono throws
  `substitutionType : 61 lookupType: 6 - substFormat: 1 is not yet supported` (a chained-context
  `ccmp` lookup); turning features off in the options did not avoid it. Lay text out glyph by glyph
  instead (`scripts/deps.mjs` `layoutGlyphs`): `font.charToGlyph(ch)`, add
  `font.getKerningValue(prev, g) * size / unitsPerEm`, advance by `g.advanceWidth * scale`. This loses
  ligatures and complex-script shaping; for Arabic, Indic etc. use HarfBuzz (harfbuzzjs) — untested here.
- **Variable fonts:** `font.variation.set({ wght: 650 })`, then pass the font as the 5th argument:
  `glyph.getPath(x, y, size, {}, font)`. Without it the default instance is drawn (found here).
  Registered axes are `wght wdth slnt ital opsz` (lower-case); custom axes are upper-case. In CSS use
  `font-variation-settings` or the high-level properties (`font-weight: 300 700` range in `@font-face`).
- **Flatten then resample.** Subdivide Q/C curves adaptively to a tolerance (0.25 px), close each
  contour, then resample by arc length for evenly spaced points (`flatten`, `resample`). In y-down space
  with TrueType winding, outer contours come out with positive shoelace area and counters (holes in
  "A", "P", "e") negative — measured on "TYPE": 5 contours, 1 hole.
- **p5.js equivalent:** `font.textToPoints(str, x, y, …, { sampleFactor, simplifyThreshold })`
  returns points with `x, y, angle` (higher `sampleFactor` = denser; p5 1.x takes the font size as an
  argument, 2.x reads it from options/`textSize` — check the reference for your version). p5 2.x also has
  `textToContours` (points grouped by contour) — use that when holes matter.
- Weight changes ink much more than advance in Space Grotesk. Measured here: ink area of "Grotesk"
  grows ×1.87 from wght 300 to 700 while width moves only 473 → 480 px. Do not assume constant
  advance in general: check `advanceWidth` per instance.

## 2. Text on a path, grids, posters
- Text on a path: build the path as a polyline, keep a running arc length `s`; for each glyph place
  its **centre** at `s + advance/2`, rotate by the tangent there, then `s += advance + tracking`.
  On tight curves glyph tops collide on the inside — open the tracking or follow a larger radius.
- SVG native `<textPath>` works in browsers but depends on the renderer's fonts; outlines are
  portable (cairosvg, plotters, laser cutters). cairosvg rendered `hsl()` fills black here: emit `rgb()`.
- Typographic grid (Müller-Brockmann style): pick a baseline unit (12 px here), set leading as a
  multiple, make column width `(W - margins - gutters*(n-1)) / n`, snap every baseline to the unit
  and every block's left edge to a column. `type_poster.mjs` asserts both.
- Measure, don't guess, cap height and x-height: read `font.tables.os2.sCapHeight / sxHeight`
  (or the bbox of "H" / "x") to place type optically on the grid.

## 3. Kinetic type
- Drive motion from **frame index / N**, not wall-clock: `phase = 2π f / N` makes the loop exact
  (loop error measured 1e-13 px) and frames reproducible for export (see export-and-delivery).
- Displace sampled points (wave, noise, spring toward targets), or interpolate between two words'
  point sets (resample both to the same count, align start points to avoid twisting).
- Check per-frame max displacement (3.56 px here) to avoid strobing at 24–60 fps.

## 4. ASCII art
- **Measure the ramp from the font:** render each candidate char in its cell, take mean ink,
  sort, then pick chars closest to evenly spaced targets. Hand-typed ramps (" .:-=+*#%@") are uneven.
- Cells are ~1:2 (9×18 here): sample the image at the cell aspect or it stretches vertically.
- Contrast-stretch and gamma (1.8 here) before mapping; mid-greys otherwise collapse to two chars.
- Edge-aware: Sobel per cell; above a magnitude threshold, swap in `- / | \` by gradient direction
  (rotate 90° — the stroke runs along the edge). Tone correlation 0.891 measured here.
- Output plain `.txt` (monospace view) and a PNG render; colour ASCII uses the cell's mean colour.

## 5. Textmode
- A grid of (char, fg, bg) cells; any field → char via a ramp, colour via a palette.
- ANSI truecolour: `ESC[38;2;r;g;bm` foreground, `ESC[48;2;r;g;bm` background, `ESC[0m` reset —
  `textmode_plasma.py` writes such an `.ans` (view with `cat` in a truecolour terminal).
- Check the font has every glyph you use: Space Mono has **no box-drawing U+2500 block** (found with
  fontTools cmap), so frames fall back to `+ - |`. Fonts like Cascadia Mono, IBM Plex Mono or
  JetBrains Mono include them.
- **textmode.js** (code.textmode.art) is a JS library for textmode/ASCII rendering in the browser on a
  WebGL canvas; reach for it for live, interactive textmode pieces. Not exercised here (no browser).

## 6. Dithering
Error diffusion: quantise, push the error to unvisited neighbours. Work in **linear light** so the
average brightness survives (measured: linear mean 0.2856 → FS 0.2848).

| kernel | weights | notes |
|---|---|---|
| Floyd–Steinberg | right 7/16; below-left 3/16, below 5/16, below-right 1/16 | serpentine scan removes directional worms |
| Atkinson | 1/8 each to x+1, x+2, (y+1: x-1, x, x+1), y+2: x | spreads only 6/8 of the error → more contrast, blown highlights/shadows (mean 0.2686 here) |
| Jarvis–Judice–Ninke, Stucki, Sierra | 12-neighbour kernels | smoother, slower (see tannerhelland) |
| Ordered (Bayer) | threshold map `M_{2n} = [[4M, 4M+2],[4M+3, 4M+1]]`, threshold `(M+0.5)/n²` | parallel, stable in animation (no shimmer), crosshatch texture |

- Ordered dithering is the one to use for animation and shaders (no frame-to-frame crawl).
- Blue-noise thresholds give ordered speed with error-diffusion look (not implemented here).
- Show dithers with nearest-neighbour upscaling, never smooth resampling.

## 7. Halftone (CMYK)
- RGB → CMY = 1 − RGB; K = GCR × min(C,M,Y); subtract K from C, M, Y (grey-component replacement).
- Per channel, rotate the sample grid by its screen angle (C 15°, M 75°, Y 0°, K 45°), sample the
  coverage at each cell centre and draw a dot of **area** = coverage × cell² → r = cell·√(cov/π).
- Composite inks by multiply on white. PIL's ellipse box is inclusive (+1 px diameter) — subtract
  0.5 from the radius or coverage runs high (found here; measured error now ≤ 0.007).
- Dots touch at ~78.5% coverage (π/4); for a classic look switch to inverted (white) dots above 50%.

## 8. Pixel sorting
- Choose intervals per row (or column): runs where brightness lies in [lo, hi] (Kim Asendorf's
  threshold mode), or edge-delimited runs. Sort each run by a key (brightness, hue, saturation).
- Invariants worth checking: each row's pixel multiset is unchanged; each run is monotonic.
- Rotate the image first to sort along any angle.

## 9. Glitch / datamosh
- Channel shift (RGB split), row slicing with random offsets, byte-level corruption of a JPEG's
  scan data (keep the header intact) are the quick ones.
- Datamosh imitates dropped I-frames: estimate block motion between two frames, then keep applying
  the *motion* to the *old* pixels, so the new scene moves with the old texture. `glitch_datamosh.py`
  does block matching on numpy arrays; with real video use ffmpeg to drop keyframes (untested here).

## 10. Pixel art and fantasy consoles
- Work at native resolution and upscale by an integer with nearest-neighbour.
- **TIC-80:** 240×136 screen, 16-colour palette (default Sweetie 16), Lua/JS/… carts. PICO-8 is
  128×128 with its fixed 16 colours.
- Palette mapping: nearest in **CIELAB**, not RGB; for gradients dither between the two nearest
  palette colours by projecting the pixel onto the segment between them and comparing with a Bayer
  threshold. Unconstrained "nearest + dither everywhere" speckles flat areas.
- Clean pixel art avoids orphan pixels and jaggy diagonals; automatic downsampling won't — treat the
  output as a starting sketch.

## 11. Word clouds (tag clouds)
- Jason Davies' notes on his d3 word cloud (jasondavies.com/wordcloud/about): place the most important
  word first at a seed position near the middle; while it intersects a placed word, move it one step along
  an increasing spiral. Glyph shapes come from drawing each word and reading its pixels. Placed words are
  copied into one board sprite for the whole area, so a candidate is tested once against that board,
  with 32 one-bit pixels packed into each 32-bit integer (32x fewer tests than per pixel). His quadtree
  version was slower; Wordle (per Jonathan Feinberg) uses hierarchical bounding boxes and quadtrees.
- d3-cloud README defaults: Archimedean spiral stretched to the layout's aspect (capped at 64:1),
  rectangular spiral as an alternative, padding 1, size [256, 256], random seed position and direction;
  a word that cannot be placed is dropped (`place()` returns null).
- Our choices in `examples/word_cloud.py`: font size on a square-root scale of the weight (12 to 96 px),
  a quarter of the words turned 90 degrees, seed within 5% of the centre, the candidate mask dilated by the
  padding. On 1000 x 600 it placed 79 of 80 words with 22.5% ink coverage; the rectangular spiral placed 80.

## 12. Multi-channel signed distance fields (MSDF) for text
- Chlumský's msdfgen README (MIT): a monochrome SDF blurs sharp corners when magnified; MSDF spreads edge
  directions over the RGB channels so the median of the three reproduces corners almost exactly.
  Reconstruction: `sd = median(r, g, b)` with `median = max(min(r, g), min(max(r, g), b))`;
  `screenPxDistance = screenPxRange * (sd - 0.5)`; `opacity = clamp(screenPxDistance + 0.5, 0, 1)`.
  For 2D, `screenPxRange = pxrange * (drawn size / field size)` (a 2-pixel range on a 32-texel field drawn
  at 72 px gives 4.5). In 3D it comes from derivatives: `unitRange = pxrange / textureSize`,
  `screenTexSize = 1 / fwidth(uv)`, `max(0.5 * dot(unitRange, screenTexSize), 1)`. Keep it >= 1, and below 2
  anti-aliasing suffers: regenerate with a larger range. Channels are linear data, not sRGB.
- Edge colouring rules from the same page: every edge keeps at least two channels; at a corner the
  default threshold is 3 radians (`-angle`); msdfgen-atlas-gen packs many glyphs into one atlas.
- What `examples/msdf_text.py` does (own code): TrueType contours become quadratic segments (lines are
  degenerate quadratics). A corner is a join where the directions' dot product is <= 0 or the cross product
  exceeds sin(3 rad) (turn > ~8 degrees). No corners: all white. One corner: magenta, white, yellow thirds.
  More: cycle cyan, magenta, yellow at each corner, with the last spline re-coloured when it would match the
  first. Per channel, the nearest edge of that colour by true distance (ties to the more orthogonal edge)
  gives a pseudo-distance (past an endpoint, the distance to the extended tangent). Inside is positive,
  calibrated once against an exact inside test. Error correction: where the MSDF median is on the wrong side
  by > 0.3 texel while a plain SDF of the same size is right (probed on a 1/8-texel grid), the texel that
  pulls hardest is set to its median, until clean.
- Measured on "AMSDF&" (Space Grotesk, 32-texel em, pxrange 4, 8x magnification): convex corner gap
  SDF 0.486, MSDF 0.152 texels; concave corners within 0.2 texel: SDF 0 of 16, MSDF 9; 11 of 5178 texels
  flattened by error correction.

## Related skills
- p5js for browser sketches with `textToPoints`; glsl-shaders for dithering/ASCII as post-process
  passes; plotter-svg for outlines to pen plotters; export-and-delivery for frames → video/GIF;
  data-art for typographic data pieces.
