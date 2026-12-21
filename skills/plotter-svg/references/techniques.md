# Plotter techniques: strokes, tone, occlusion, ordering, units, pens

## Strokes, not fills

A pen plotter and a laser in vector mode follow paths; they never rasterise anything.
- A `fill` is ignored, or traced only as its outline, so a filled shape becomes an outline.
- A wide `stroke-width` is not a wide line: the real line width is the pen's tip.
- Text is font outlines, unless you use single-line ("Hershey" style) fonts.

So the rules for plotter output are:
- Set `fill:none` everywhere and give every element a stroke.
- Set `stroke-width` to the real pen width (0.3–0.5 mm for fineliners), so the preview matches the paper.
- Turn every tone, area or solid into lines: hatching, stippling, contours or spirals.
- Remove what should be hidden. On paper, an overlapping shape hides nothing.

## Tone by hatching

- **Density = darkness.** For a single direction, coverage ≈ pen width / spacing. Spacing below about
  2 × the pen width soaks or tears paper; 0.7–1.5 mm suits a 0.3 mm pen.
- **Layered cross-hatching.** This is `examples/hatched_sphere.py`: pass k hatches the region darker than
  threshold k, at a new angle. Typical thresholds are 0.8, 0.55, 0.35 and 0.18 (tone 1 = white), at
  angles 35°, −35°, 90° and 10°, which gives 4 tonal steps plus white.
- **Soften band edges** by adding a little low-frequency noise to the tone, or by using a different hatch
  offset per pass. Hard thresholds read as posterisation.
- **Other tone carriers:**
  - spacing modulated by tone, on parallel lines or a single spiral
  - flow lines whose separation follows the tone
  - stippling: Poisson-disc dots, where a dot is a tiny circle or a 0.1 mm segment
  - contour lines of the tone field
- **Library helpers:**
  - `hatch_polygon(rings, spacing, angle)`: exact, even-odd, works with holes.
  - `hatch_field(inside, bbox, spacing, angle)`: takes any vectorised predicate such as `tone(x, y) < t`,
    sampled every `step` mm.

## TSP art (one continuous line)

- Method (Kaplan and Bosch, Bridges 2005): place points ("cities") whose density follows darkness, then
  join them with one closed travelling-salesman tour. Tone is carried by how tightly the line folds.
- **Point placement.** Weighted Voronoi stippling (Secord) beats random or grid placement: each point
  moves to the darkness-weighted centroid of its Voronoi cell, a few dozen times. In
  `examples/tsp_art.py` the nearest-neighbour spread (std/mean) falls from 0.58 for random samples to
  0.44, and points per block track darkness with r = 0.985. Boost contrast first and send light greys
  to white so highlights stay empty. The paper's drawings use 5,000-22,000 points.
- **Voronoi cells without scipy.** Jump flooding on a pixel grid (steps n/2, n/4, ..., 1, then 1 again)
  matched brute force on 99.99% of pixels.
- **Tour.** The paper used Lin-Kernighan from Concorde; a Hilbert-curve order plus 2-opt is enough for a
  plot. Hilbert alone came within 11% of the 2-opt length here; 2-opt removed all 44 crossings, and on
  random 8-city instances it found the exact optimum 18 times out of 20 (worst 0.8% over).
- **Curves.** Use the cities as control points of a closed uniform cubic B-spline for a line with no
  corners; it passes through (P[i-1] + 4 P[i] + P[i+1]) / 6, so it rounds off and slightly shrinks.
- **Plotting.** One pen-down for the whole picture (the Evil Mad Scientist wiki notes that long
  continuous paths suit plotters better than thousands of dots).

## A picture as scan lines or a spiral (`examples/image_lines.py`)

- Rutt-Etra scan lines: the Rutt/Etra scan processor (Steve Rutt and Bill Etra, New York, early 1970s) fed video
  brightness into the raster's vertical deflection, so bright parts lift the scan lines (the "Vasulka effect").
  For paper: each row becomes a polyline lifted by gain x brightness, then hidden-line removal front (bottom of
  the page) to back with a horizon buffer, cutting each hidden stretch where it meets the nearer line. With gain
  14 mm and 4.5 mm rows, uncut lines cross (35 pairs up to 3 rows apart); after the cut, 0 crossings.
- Squiggle spiral: one Archimedean spiral (`r = pitch theta / 2 pi`) carries a sine across the track whose
  amplitude follows darkness (DrawingBotV3's spiral path finders, SquiggleCam). Keep the amplitude at most
  `(pitch - gap) / 2` so turns never touch. Ink per track length is the sine's arc length ratio, 1 for a flat
  track and towards `4 A / lambda` for tall waves (1.000, 1.113, 1.727, 3.231 at A = 0, 0.1, 0.3, 0.675 mm with
  lambda 0.9 mm). Mapping amplitude = darkness gives ink that is not linear in darkness (R^2 0.975 over 144 cells);
  inverting the arc-length curve gives R^2 1.0000. A flat track still lays ink, so paper white is not reachable
  unless the pen lifts.
- Both run in arc length or fixed x steps: resample the spiral by arc length (Newton on `s(theta)`), not by
  angle, or the outer turns get long chords.

## Hidden lines (occlusion)

- **Painter's order in reverse.** Process shapes from front to back, keep a mask or a geometric union of
  what is already drawn, and clip each new shape by it. Do it exactly with polygon boolean operations
  (shapely, or `vpype occult` on closed paths), or approximately by clipping against `inside()`
  predicates (`clip_polyline`).
- **Height fields** (ridgelines, terrain slices): use a horizon buffer. Walk the rows front to back and
  keep min(y) per x column; a point is visible only above the horizon. See `examples/ridgelines.py`.
- **Simple cases:** test points against the nearer shape's analytic inside test. A shadow ellipse
  clipped by the sphere's disc is an example.
- **3D scenes:** put the lines on the surfaces (mesh edges, stripes), chop them into short samples,
  and keep a sample when a ray from it towards the eye hits nothing (Fogleman's ln). Start the ray a
  hair (1e-6) along its direction so the sample's own triangle doesn't count. A depth buffer looks
  cheaper but needs a bias that is wrong somewhere: too small and lines on a surface hide themselves,
  too large and hidden lines show (see `examples/hidden_lines_3d.py --selftest`).
- **Outlines (contours) of smooth meshes.** A smooth object needs its silhouette drawn, which no surface
  line gives you. The mesh contour is the set of edges between a front-facing and a back-facing triangle
  ((c - p) . n > 0 is front-facing); it is coarse but lies on edges, so the ray test treats it like any
  other line. The interpolated contour (where n . v changes sign, n from exact or averaged vertex normals)
  is much closer to the true one but runs across facets at grazing angles, so the ray test misfires on
  it unless the points are pushed slightly out along the normal (Benard and Hertzmann's tutorial).
- **Don't leave hidden lines to be painted over.** A white fill covers them on screen and in a cairosvg
  preview, but the plotter still draws them.

## Merge, order, simplify

- **Why it matters.** The plotter's pen-up moves are wasted time, and every lift and drop can leave a dot
  or a blob. Generators usually emit lines in random order (seed order, shuffled cells), which cost 7–22× more pen-up travel
  than needed in this skill's examples.
- **Merge** (`merge`, `vpype linemerge`): join polylines whose ends touch, reversing them when needed.
  Truchet arcs and per-cell pieces collapse from thousands of fragments into a few hundred strands, with
  no visible joints and no double ink at seams.
- **Sort** (`sort_paths`, `vpype linesort`): greedy nearest neighbour from the current pen position,
  considering both ends of each path when reversal is allowed. It is O(n²) here, fine for tens of
  thousands of paths. For more, use vpype (spatial index; `--two-opt` improves further).
- **Reloop** (`vpype reloop`): start each closed path at the vertex nearest the pen. `sort_paths`
  already does this.
- **Simplify** (`simplify`, RDP; `vpype linesimplify`): remove vertices within the tolerance (0.02–0.05
  mm is invisible). This shrinks files and smooths motion, because the controller slows at every vertex.
- **Don't reverse** (`no-flip`) when direction matters: a brush or nib with a direction, a dip pen, or
  laser cuts where you want a consistent kerf.
- **Measure.** `stats()` or `vpype stat` gives draw length and pen-up length. Pen-up as a fraction of
  draw length is the useful number: after optimisation it is typically 5–15% for dense work.

## Page, units, margins

- Write the physical size in the root element, `width="210mm" height="297mm" viewBox="0 0 210 297"`, so
  that one user unit is 1 mm. Without units, most tools read the numbers as px (96 per inch), and the
  drawing comes out at the wrong size.
- Portrait sizes: A4 210 × 297, A3 297 × 420, A5 148 × 210, Letter 215.9 × 279.4 mm, and
  Letter = 8.5 × 11 in.
- Leave at least 10–15 mm of margin. Clamps, the pen holder's reach and paper cockle all eat the edge.
  Clip generated geometry to the margin box, with `clip_to_rect` or `layout --fit-to-margins`.
- Check the plotter's travel. For example, the AxiDraw SE/A3 covers 430 × 297 mm, so A3 portrait has to
  be rotated.

## Multiple pens and layers

- Use one layer per pen or colour. Number the layers in plot order and give them a meaningful colour, such
  as `<g inkscape:groupmode="layer" inkscape:label="1 yellow" style="stroke:#e9b308">`.
- Optimise each layer on its own: a pen change is a full stop anyway, and lines must never move between
  layers.
- Plot light inks first, then darker ones, so dark ink isn't dragged through wet light ink. Let wet ink dry
  before overplotting.
- Registration drifts slightly between pens. Avoid designs that need two colours to meet exactly. Overlap
  and moiré (`examples/offset_rings.py`) are forgiving.
- AxiDraw/NextDraw: a `!` prefix on a layer name pauses before that layer, which is convenient for a pen
  change.

## Laser notes

- Many laser programs (LightBurn and others) map stroke colour to an operation such as cut, score or
  engrave. So keep colours exact and consistent, and use one colour per operation.
- Hairline widths are common.
- Ordering matters there too. Cut inner shapes before outer ones so parts don't drop out of place: put
  them on separate layers, or sort them yourself.
- This skill did not test any laser software.
