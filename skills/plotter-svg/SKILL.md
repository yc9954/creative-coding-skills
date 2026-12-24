---
name: plotter-svg
description: Produces clean, plot-ready SVG line art for pen plotters, laser cutters and vinyl cutters, and teaches the plotter workflow. Use when the user mentions a pen plotter, plotter art, 플로터, 펜 플로터, AxiDraw, NextDraw, Bantam Tools, vpype, vsketch, "plottable SVG", line art, hatching or cross-hatching, hidden-line removal, single-line output, TSP art / continuous-line drawings (weighted Voronoi stippling plus a travelling-salesman tour),  pen-up travel, path optimisation or ordering, multi-pen or multi-colour layers, mm page sizes (A4/A3/letter), laser-cut SVG, or exporting SVG from p5.js (p5.js-svg, p5.plotSvg), Processing, Paper.js or canvas-sketch. Includes a dependency-light Python library (numpy only) that writes mm-unit SVGs with Inkscape layers, merges and sorts paths, reports draw and pen-up length before and after, hatches polygons and tone fields, and clips; plus eight seeded examples (flow lines, hatched sphere, Truchet arcs, offset rings, ridgelines with hidden lines, geometric grid, TSP art, a 3D scene of meshes with hidden lines removed by ray casting) and a verify script. Also for "3D to plotter", "3D wireframe without hidden lines", "ln-style line art", laser-cut jigsaw puzzles (직소 퍼즐 생성기: interlocking tabs, unique pieces, edge-to-edge cut lines, kerf), machine embroidery files (자수 기계, Tajima DST export, tatami fill, satin columns, running stitch, jumps and colour stops), and kirigami / auxetic cut patterns (키리가미, rotating squares, a sheet that stretches in both directions, Poisson's ratio -1).
---

# Plotter SVG

## When to use
- The output goes to a physical pen (AxiDraw, NextDraw, HP-GL plotters, a pen on a CNC), a laser in
  vector mode, or a cutter, or it is SVG line art meant to stay line art.
- You have generative geometry (from any language) and need it on paper: in mm, layered by pen,
  optimised, with tone made of lines and hidden lines removed.
- For the algorithms themselves (noise, flow fields, Truchet, packing and so on), pair this with a
  generative-algorithms skill if one is installed. This skill is about turning lines into a plot.

## Quick start
```bash
cd skills/plotter-svg
python3 examples/flow_lines.py --seed 7 --out /tmp/flow.svg      # prints {"before":…, "after":…, "penup_saved_pct":…}
python3 scripts/plotsvg.py stats /tmp/flow.svg                    # draw / pen-up mm per layer
scripts/verify.sh /tmp/plots                                      # self-test + all examples + PNG previews
```
```python
import sys; sys.path.insert(0, "skills/plotter-svg/scripts")
import plotsvg as ps
d = ps.Drawing("a4")                                  # 210 x 297 mm, viewBox in mm
d.layer(1, "black", "#111", 0.3); d.layer(2, "red", "#c33", 0.3)   # one layer per pen, plot order = number
d.add(ps.circle(105, 148, 60), layer=1)
d.add_many(ps.hatch_polygon([ps.circle(105, 148, 60)], 1.0, 0.6), layer=2)
print(d.save("out.svg"))                              # merge + sort + reloop per layer, then write
```

## Workflow
1. **Pick the paper and pen first.** Choose the size in mm, a margin of at least 12 mm and the pen width.
   All geometry is in mm: `Drawing("a3", landscape=True)` or `Drawing(w_mm, h_mm)`.
2. **Generate polylines, not shapes.** Lists of (N, 2) arrays. Circles and arcs become polylines; the
   library's default chord error is under 0.02 mm.
3. **Turn every fill into lines.** Use hatching (`hatch_polygon`, `hatch_field`) with spacing at least
   2 × the pen width, or contours, spirals or stipple. Use more passes or angles for darker tones.
4. **Remove hidden lines.** Clip farther geometry by nearer shapes (`clip_polyline` with an `inside`
   predicate), use a horizon buffer for height fields, or `vpype occult` for closed shapes.
5. **Assign pens to layers.** Use numbered layers with light inks first, and keep each layer's lines in
   it.
6. **Optimise.** `Drawing.save()` runs dedupe, then merge, then greedy nearest-neighbour sort with path
   reversal and reloop, then a sequential merge, separately per layer. Print the stats: pen-up should
   drop sharply when the input was unordered.
7. **Preview, then plot.**
   - Render with cairosvg as `verify.sh` does, and look at the PNG. `travel_preview_svg()` shows the
     pen-up moves in red.
   - Then plot with `axicli out.svg`, Inkscape or the NextDraw software.
   - Or refine further with `vpype read out.svg linemerge linesort reloop linesimplify write final.svg`.
   - Test on scrap paper first, at reduced speed.

## Core patterns
| need | call | notes |
|---|---|---|
| page in mm | `Drawing("a4" \| "a3" \| "letter" …, landscape=)` | writes `width="210mm" … viewBox="0 0 210 297"` |
| layer per pen | `d.layer(n, name, color, pen_width)` | `<g inkscape:groupmode="layer" inkscape:label="n name">`; AxiDraw codes go in the name (`"2 red +S40"`) |
| optimise | `ps.optimize(polys, merge_tol=0.05, simplify_tol=0)` | same idea as `vpype linemerge linesort reloop linesimplify` |
| stats | `ps.stats(polys)` / `d.stats()` | `{paths, draw_mm, penup_mm}` from the home position (0, 0) |
| hatch a shape | `ps.hatch_polygon([outer, hole, …], spacing, angle)` | exact scanline, even-odd rule |
| hatch tone | `ps.hatch_field(lambda x, y: tone(x, y) < t, bbox, spacing, angle)` | vectorised predicate; stack thresholds for cross-hatching |
| clip | `ps.clip_polyline(p, inside)`, `ps.clip_to_rect(polys, x0, y0, x1, y1)` | resamples at `step` mm |
| simplify | `ps.simplify(p, tol)` | RDP; 0.02–0.05 mm is invisible |
| read / fix an SVG | `plotsvg.py optimize in.svg out.svg` | straight segments only; use vpype for curves and transforms |

Examples (each is self-contained, seeded, and writes `--out x.svg`):
- `flow_lines.py`: evenly spaced streamlines with an occupancy grid; 2 pens.
- `hatched_sphere.py`: Lambert tone turned into 4-pass cross-hatching, a cast shadow hidden behind the
  sphere, and a perspective floor.
- `truchet_arcs.py`: nested quarter-arc tiles. 2,640 fragments merge into 209 strands.
- `offset_rings.py`: three wobbly ring families on 3 pen layers, plus a frame layer, giving moiré.
- `ridgelines.py`: stacked noise ridges with horizon-buffer hidden-line removal.
- `geometric_grid.py`: Molnar-style disordered nested squares, with annular hatching (a hole via
  even-odd).
- `tsp_art.py`: a picture as one closed line (Kaplan and Bosch TSP art): weighted Voronoi stippling
  with jump flooding, a Hilbert-order start, 2-opt, and a B-spline version with no corners. `--image`
  stipples your own picture; `--selftest` runs 11 checks.
- `image_lines.py`: a picture as Rutt-Etra scan lines (lifted by brightness, nearer lines hide farther ones,
  cuts ending on the occluding line) or as one squiggle spiral whose wave amplitude is calibrated so ink per
  area is linear in darkness. `--image` takes your own picture; `--selftest` runs 9 checks.
- `hidden_lines_3d.py`: a 3D scene (UV sphere, torus, striped box, gridded floor) as triangle meshes,
  projected through a perspective camera; every line is chopped into samples and a sample is drawn only
  if a ray from it to the eye hits no triangle (the approach of Fogleman's ln). The sphere and torus
  also get contour (silhouette) outlines: mesh edges between a front-facing and a back-facing triangle.
  `--selftest` runs 8 checks, including a depth-buffer comparison and two contour checks.
- `jigsaw.py`: a laser-cut jigsaw puzzle (8 x 6 pieces of 30 mm by default). Each interior edge gets one
  keyhole tab (straight neck, round head wider than the neck) with random position, size and side, and
  every row and column of edges joins into one polyline across the board, so the laser makes 13 cuts
  instead of 96 edge pieces. `--selftest` runs 10 checks (simple tabs, interlock margin, tiling, unique pieces).
- `kirigami.py`: rotating-squares kirigami. Grid-line slits with a short uncut hinge at one end of every
  interior edge (vertical edges at even vertices, horizontal at odd ones), plus a blue preview layer of the
  sheet opened by 15, 30 and 45 degrees. `--selftest` runs 10 checks on the hinges and the mechanism.
- `embroidery_dst.py`: a badge for an embroidery machine: tatami-filled disc (rows 0.4 mm apart, stitches up to
  3.5 mm, needle points shifted a third of a stitch per row), satin border, running-stitch star, written as a
  Tajima DST file (512-byte header, 3-byte balanced-ternary records, jumps, stops, 00 00 F3) plus an SVG preview.
  `--selftest` runs 10 checks, including all 59049 record values and a decode of the written file.

## Gotchas
- **Embroidery: put a needle point on every corner.** Resampling a running-stitch path at equal steps cut the
  star's tips here; split each segment on its own instead. DST steps are 0.1 mm and at most 121 per record, so
  a stitch longer than 12.1 mm must be split (into jumps when it travels), and the file is only as accurate as
  the rounding of absolute positions: encode differences of rounded absolute coordinates, never rounded
  differences, or the error adds up. Fill needle points that line up row after row make a visible groove;
  shifting each row by a third of a stitch left 1.7% of inner points near one in the next row.
- **Kirigami: hinge layout and turning direction go together.** With the hinge rule above, the squares with
  i + j even must turn clockwise and the others counter-clockwise; the other way round left 17 mm gaps at the
  hinges here, and turning all squares the same way opens 8.5 mm gaps at 30 degrees on 12 mm squares. Check the
  hinge corners meet before cutting. Ideal point hinges give sqrt 2 linear stretch at 45 degrees; real hinges
  have width and stiffness, so a cut sheet opens less (not measured here).
- **Jigsaw tabs: keep each tab out of its neighbours' way.** If a tab's height is less than its distance
  from either corner of its edge, the tabs on two perpendicular edges of one piece can't touch. With the
  first ranges tried here (centre 0.45-0.55, head radius up to 0.16) tabs reached 0.364 of the edge, more
  than their 0.29 corner clearance; 0.47-0.53 and 0.145 give height 0.307 against clearance 0.327. The head
  has to be wider than the neck by more than a few kerfs or the pieces fall apart once cut: the smallest
  margin here is 1.87 mm on 30 mm pieces with a 0.2 mm kerf.
- **3D hidden lines: cast rays, don't trust a depth buffer.** Against ray casting, a 768 px depth buffer
  disagreed on 25.5% of samples with no bias (lines on surfaces hide themselves) and 6.7% at bias 0.05
  (hidden lines show through); the best bias, 0.01, still left 0.8%. Ray casting needs only a tiny offset
  (1e-6) along the ray for samples that lie on the mesh. Chop lines finely: a run's ends are only as
  exact as the sample step.
- **Silhouettes of smooth meshes: mesh contours are easy to hide, interpolated ones are accurate.** On a
  36 x 18 sphere the mesh contour sits up to 0.098 R off the true contour generator along the view axis,
  the interpolated contour (zero set of n . v from exact vertex normals) 0.0021 R; on the page both trace
  the apparent circle within 0.75%. But interpolated contour points lie on facets at grazing angles, so
  only 56% pass the ray test (eps 1e-2 along the ray barely helps); pushing them 0.005 R out along the
  normal gives 100%. Mesh contour edges were 100% visible with no offset.
- **Fills and wide strokes don't plot.** A white fill "hiding" a line on screen still gets drawn.
  Remove hidden geometry; don't cover it.
- **Units.** An SVG without `mm` on width and height is read as px (96 per inch), so the plot comes out at
  the wrong scale. Give the viewBox in mm too, so that one unit is 1 mm.
- **Hatch spacing too tight** soaks and tears paper and blurs tone. Below about 2 × the pen width, every
  tone turns black.
- **Truchet with several strands per corner:** radii must be symmetric about T/2 (r and T−r), or
  strands don't meet across tiles, and below T·√2/2, or opposite corners cross. The first version of
  the example had this wrong, and merge only fused 2,640 pieces into 1,809.
- **Generation order is not plot order.** Shuffled or seed-order output measured 7–22× more pen-up than
  optimised in these examples. Raster-order output (the geometric grid) still gains about 54%.
- **Don't optimise across layers.** Mixing pens breaks multi-colour plots. `Drawing` optimises each layer
  separately.
- **Path reversal is not always allowed.** Calligraphic nibs and brushes have a direction, and some laser
  cuts need one. Use `sort_paths(..., reverse=False)` or `vpype linesort --no-flip`.
- **A tolerance that is too large** merges lines that only look connected. 0.05 mm is vpype's default;
  this library uses 0.05 mm too.
- **Plot area versus paper.** The AxiDraw SE/A3 travels 430 × 297 mm, so an A3 portrait SVG must be
  rotated to landscape.
- **TSP art has long bridges.** The tour must cross every white area once, so a picture with islands
  of tone gets straight jumps across the paper (visible in `tsp_art.png`). Keep some tone between
  islands, or accept them as part of the look. 2-opt with nearest-neighbour lists and don't-look bits
  can stop with an improving move left; repeat full sweeps until one finds nothing.
- **`read_svg` / the CLI** handle only M/L/H/V/Z, polyline, polygon and line, without transforms. Flatten
  anything else with vpype first.

## Where to look next
- `references/techniques.md`: strokes versus fills, tone by hatching, occlusion methods, ordering,
  units, multiple pens, laser notes.
- `references/toolchain.md`: vpype commands and options, vpype-occult, vsketch, AxiDraw/NextDraw layer
  naming and specs, and SVG export from p5.js-svg, p5.plotSvg, Processing, Paper.js and canvas-sketch.
- `references/sources.md`: the pages these facts came from.
- `scripts/plotsvg.py` docstrings, and `scripts/selftest.py` for usage by example.

## Verification status
Added 2026-12-24 (later): `examples/embroidery_dst.py --selftest` 10/10 (about 3 s): all 243 x 243 steps round-trip;
records match the published bit table (x+1 01 00 03, y+1 80 00 03, x+81 00 00 07, jump 00 00 83, stop 00 00 43);
header fields at the published offsets with the right ST and CO; the written file decodes to every needle point;
no sewn stitch over 12.1 mm; 110 fill rows exactly 0.4 mm apart; satin 3 mm wide at 0.4 mm; two stops and the end
record; about 5 m of thread. `embroidery_dst` row in `verify.sh`. Not sewn: the DST was not loaded on a machine or in
embroidery software, and pull compensation, underlay and trims are not implemented.

Added 2026-12-24: `examples/kirigami.py --selftest` 10/10 (about 2 s): 112 hinges = 2 n (n - 1) for 8 x 8, none
sharing a corner; one connected piece; no hinge midpoint on a cut (63 segments, 1254 of 1344 mm cut); hinge corners
meet to 3e-14 mm for 0-45 degrees; sqrt 2 x spacing = Grima et al.'s l sqrt(2 (1 + sin theta)) to 7e-15; Poisson's
ratio -1.00000 at four angles; area x2 at 45 degrees; no panel overlap; co-rotation opens 8.5 mm gaps. `kirigami`
row in `verify.sh`. Not cut: hinge width, material and how far a real sheet opens are untested.

Added 2026-12-24: `examples/jigsaw.py --selftest` 10/10 (about 10 s): 500 random tabs run (0,0) to (1,0)
with 0 self-crossings; head minus neck width at least 1.87 mm on 30 mm pieces; tab height 0.307 below the
corner clearance 0.327; 48 piece areas (777-1066 mm^2) sum to the board area exactly; 0 crossings in all 48
outlines; neighbours share edges exactly; one tab per interior edge (82), outies per piece 0-3; 48 distinct
shapes with all four turns compared; 13 cuts, 4.71 m, pen-up 2331 -> 387 mm. `jigsaw` row in `verify.sh`.
Not cut on a laser: real fit depends on kerf and material, so no fit offset is applied.

Added 2026-12-21: `examples/image_lines.py --selftest` 9/9 (about 15 s): every scan-line vertex at row - gain x
brightness exactly; horizon visibility = brute force against every nearer line for all 13640 kept points (5.5%
hidden); cut ends on the nearer outline to 1e-13 mm, 0 crossings among the 63 kept pieces vs 35 crossing pairs
uncut; spiral tracks 1.6 mm apart to 2e-14 with amplitude <= (pitch - gap)/2; sine arc-length ratios agree with a
200000-segment polyline to 2e-7; ink vs darkness R^2 1.0000 calibrated vs 0.975 naive; the spiral is 1 path
(26.7 m); a saved picture reads back within 1/255; Rutt-Etra 12.3 m in 114 paths. The two gallery SVGs
(`rutt_etra`, `squiggle_spiral`) were inspected. Untested: a real plot (pen bleed changes the tone curve), photos.
Added 2026-12-20: `examples/hidden_lines_3d.py --selftest` 8/8 (about 45 s): vectorised Moeller-Trumbore
= scalar reference on 400 pairs; one sphere 98.63% equal to the analytic front-facing test, all
disagreements within |cos| < 0.051 of the silhouette; a floor grid behind a sphere 99.97% equal to an
analytic ray-sphere test; eps = 0 loses only 0.17% of front samples; depth buffer vs ray casting as in
Gotchas; the scene SVG (23421 samples, 54.4% visible, pen-up 6798 -> 816 mm) stays inside the margin.
Contours (also 2026-12-20): mesh and interpolated contours of a sphere against the analytic contour
circle, and their ray-test visibility, as in Gotchas; in the scene the sphere's and torus's 178 contour
edges are 86% visible. `hidden_lines_3d` row in `verify.sh`. Not plotted on paper; CSG, suggestive
contours, creases and an acceleration grid are not implemented.

Added 2026-12-18: `examples/tsp_art.py --selftest` 11/11 (about 5 s) and the `tsp_art` row in
`verify.sh` (2 paths, one closed line per pen, stddev 42.5). `--image` ran on a drawn test PNG (600
points). Not plotted on paper; no photograph was tried.

Run here (Linux, Python 3.13, numpy 2.5, cairosvg 2.9, Pillow 13) on 2026-12-12:
- **`scripts/verify.sh /home/user/creative-coding-skills/gallery/plotter-svg`: ALL PASSED.**
  - `scripts/selftest.py`: 18/18 checks passed.
    - Optimise keeps draw length and cuts pen-up travel.
    - Merge fuses shuffled and reversed arcs into one closed path.
    - Reloop works; hatch coverage matches the expected area, including with holes and when rotated.
    - RDP, clipping and page sizes are correct.
    - The SVG has mm units, numbered Inkscape layers and no fills, and it round-trips through `read_svg`.
  - Six examples exited 0 in 0.2–1.0 s each and rendered with cairosvg at 1200 px (grayscale stddev
    40–69, threshold 3). Draw length was unchanged by optimisation.
  - Pen-up travel saved:

    | example | saved | before → after (mm) |
    |---|---|---|
    | flow_lines | 91.1% | 38405 → 3423 |
    | hatched_sphere | 95.5% | 36729 → 1641 |
    | truchet_arcs | 93.9% | 26396 → 1604 |
    | offset_rings | 86.7% | 7390 → 984 |
    | ridgelines | 93.4% | 23197 → 1536 |
    | geometric_grid | 53.6% | 8456 → 3921 |
- Every gallery PNG was opened and reviewed; the sphere, Truchet, rings and grid examples were reworked
  after review.
- **Not tested here:**
  - No physical plot was made.
  - `axicli`, vpype, vpype-occult and vsketch were not installed. Installing vpype was not permitted in
    this environment, so the vpype command lines come from its docs and were not executed.
  - The p5.js-svg, p5.plotSvg, Processing, Paper.js and canvas-sketch snippets were not run.
  - No laser software was tried.
