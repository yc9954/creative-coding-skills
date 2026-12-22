---
name: data-art
description: Turns data into art and generative information design with D3 (scales, shapes, force layouts, treemap/pack/partition hierarchies, chord and sankey flows, Voronoi/Delaunay, geo projections and TopoJSON maps), Observable Plot, Vega-Lite and Python (numpy, matplotlib). Renders headlessly in Node via jsdom to SVG/PNG, so pieces can be checked, printed, plotted or projected. Use for data art, data visualization as art, generative infographics, network art, maps and globes, radial or spiral time series, streamgraphs, ridgelines, Voronoi stippling, Lloyd relaxation, flow diagrams, calendar heatmaps, or when the user says 데이터 시각화, 데이터 아트, 인포그래픽, 지도, 네트워크 시각화, 벡터장 시각화, D3, d3.js, Observable Plot, Vega-Lite, line integral convolution (LIC), vector field, Voronoi treemap, power diagram, 보로노이 트리맵. Includes 14 seeded examples with numeric self-checks (equal-area map, flow conservation, packing without overlap), a browser template and a verify script. Points to sound-and-livecoding for sonification and to plotter-svg / projection-mapping for physical output.
---

# Data art

## When to use
- The piece starts from data (a table, a graph, a time series, a map, a density field) and the
  visual must stay traceable to it, whether it ends up as a chart, a poster or a wall piece.
- You need D3 layouts (treemap, pack, force, chord, sankey, Voronoi, geo) without a browser,
  or a Plot / Vega-Lite chart rendered to a file for print, plotter or projection.
- Not for purely generative noise pieces with no data: use generative-algorithms or p5js.

## Quick start
```bash
cd skills/data-art/scripts && npm install          # d3, d3-sankey, plot, vega(-lite), jsdom, topojson, world-atlas
cd ../examples
node voronoi_stipple.mjs --out /tmp/stipple.svg    # prints one JSON line of numbers + "checks":"ok"
python3 -c "import cairosvg; cairosvg.svg2png(url='/tmp/stipple.svg', write_to='/tmp/stipple.png', output_width=1200)"
bash ../scripts/verify.sh /tmp/data-art            # renders all 12 and checks them
```
Every example imports from `../scripts/deps.mjs`, which re-exports the packages and gives
`svgCanvas(w, h, bg)` (a d3 selection in a jsdom document), `saveSVG`, `rng(seed)` (mulberry32),
`worldAtlas(name)` and `report(name, stats, checks)`. In your own project replace that import with
`import * as d3 from "d3"` and friends. For a live browser piece start from `templates/d3-sketch.html`
(D3 from a CDN, `?seed=` in the URL, R re-seeds, S downloads the SVG).

## Workflow
1. **Write the mapping first**: field -> channel (position, length, area, angle, colour, order).
   Decide informative (keep scales honest) or expressive (may drop axes, never fake numbers).
2. **Get or simulate the data** with a seeded generator; bundle only redistributable files.
   Normalise once (`d3.extent`, `d3.scale*`) and keep the raw values for labels and checks.
3. **Lay out**: run the D3 layout (hierarchy `.sum().sort()` then treemap/pack, `forceSimulation`
   `.stop().tick(n)`, `d3.chord`, `sankey`, `Delaunay`, projection `.fitSize`). Layouts write
   coordinates onto your objects.
4. **Draw** SVG (exact, printable, plottable) or Canvas (100k+ marks). Area ∝ value (`scaleSqrt`
   for radii), Lab/HCL colour ramps, background as an explicit rect.
5. **Check numerically**: each example asserts a property of its layout (below). Do the same for
   new pieces: totals preserved, no overlaps, expected counts, a rhythm really in the data.
6. **Render and look**: SVG -> PNG with cairosvg at the target size, open the PNG, iterate.
7. **Deliver**: print (300 dpi), plotter (plotter-svg skill), projection (projection-mapping skill),
   sound (sound-and-livecoding skill), video (export-and-delivery skill).

## Examples (`examples/`, all seeded, each < 150 lines)
| file | technique | self-check it prints |
|---|---|---|
| `voronoi_stipple.mjs` | weighted Lloyd relaxation on `d3.Delaunay` (stippling a density field) | one cell per point, mean shift falls 2.31 -> 0.014 px |
| `treemap_mosaic.mjs` | `d3.treemap` squarify, Albers-style nested squares | area/value CV 9e-16, 0 overlaps, covers 100% |
| `circle_pack.mjs` | `d3.pack`, 3 levels, growth rings | siblings disjoint, children inside parents |
| `force_network.mjs` | stochastic-block graph, static `forceSimulation`, bowed edges | 300 ticks, community gap 222 vs spread 81 |
| `world_equal_area.mjs` | world-atlas TopoJSON, `geoEqualEarth`, `topojson.mesh` borders | 177 countries, px²/sr CV 0.06% (equal-area holds) |
| `dot_globe.mjs` | equal-area lon/lat lattice, `geoContains`, orthographic globe on Seoul | land fraction 28.9% of lattice |
| `radial_rhythm.mjs` | 6 years daily series as radial loops (`lineRadial`, `areaRadial`) | lag-7 autocorrelation 0.15 vs lag-3 −0.04 |
| `sankey_flow.mjs` | `d3-sankey` with gradient ribbons | in 133 = out 133, height/value CV 2e-15 |
| `chord_ribbons.mjs` | `d3.chord` + `d3.ribbon`, gravity-model matrix | arcs + pads = 2π, arc = row sum |
| `plot_calendar.mjs` | Observable Plot `cell` calendar heatmap, server-side | 365 rects, weekday > weekend |
| `vegalite_stream.mjs` | Vega-Lite streamgraph -> Vega -> `toSVG()` | 8 area marks, shared midline spread 6e-14 |
| `lic.py` | line integral convolution of a vortex field (Cabral and Leedom 1993: cell-edge streamline stepping, box and phase-animated Hanning ripple kernels), numpy | variance 0.0040 vs 0.0040 predicted from the weights; LIC(-V) = LIC(3.7V) = LIC(V); white-noise streaks bent up to 14.4 deg toward the grid, 1.4 deg with low-passed noise; 10 checks |
| `voronoi_treemap.py` | two-level Voronoi treemap in a circle: power-diagram cells by half-plane clipping, centroid steps plus radius updates (Nocaj and Brandes 2012), numpy | power cells = argmin |x - s|^2 - w on 31k samples, misplaced area 0.10% (22 cells, values 1..49), leaves median 0.19% off |
| `mpl_ridgelines.py` | matplotlib (Agg) ridgelines with occlusion fills | 64 lines, 95% of energy central |

## Core patterns
```js
// hierarchy -> treemap (area exactly ∝ value when padding is 0; draw gaps as insets)
const root = d3.hierarchy(data).sum(d => d.value ?? 0).sort((a, b) => b.value - a.value);
d3.treemap().size([W, H]).tile(d3.treemapSquarify.ratio(1.3))(root);   // leaves get x0,y0,x1,y1

// static, reproducible force layout
const sim = d3.forceSimulation(nodes).randomSource(rng(3))
  .force("link", d3.forceLink(links).id(d => d.id)).force("charge", d3.forceManyBody()).stop();
sim.tick(300);

// weighted Voronoi (stippling): accumulate density-weighted centroids per cell, move, update
hint = delaunay.find(x, y, hint);   // pass the last index as hint: scanline order makes it O(1)-ish
delaunay.update();

// equal-area world map from bundled TopoJSON
const countries = topojson.feature(world, world.objects.countries).features;
const path = d3.geoPath(d3.geoEqualEarth().fitExtent([[30, 30], [W - 30, H - 30]], { type: "Sphere" }));
```
More in `references/d3-cookbook.md` (scales, shapes, every layout, geo, Plot, Vega-Lite, Python).

## Gotchas
- **cairosvg renders Observable Plot output blank** because of Plot's `<style>` (`:where()`
  selectors). Remove the style element and add a background `<rect>` before saving (see
  `plot_calendar.mjs`). Also set `fill` on the root `<svg>` for `currentColor` text.
- `Plot.formatMonth`/`formatWeekday` take an index, not a Date: labels silently vanish.
- Vega's `stack: "center"` puts every column on a shared midline that is **not** zero.
- Vega PNG output needs node-canvas; render `view.toSVG()` and rasterise with cairosvg instead.
- `d3.forceSimulation` starts a timer as soon as it is created: call `.stop()` before `.tick(n)`
  or Node keeps running. Isolated nodes drift away and ruin `fitExtent`-style framing.
- treemap/pack/partition silently produce garbage without `.sum()`; padding makes area no longer
  exactly proportional to value.
- `geoContains` on a whole MultiPolygon is slow (14 s for 16k points here); pre-filter with each
  polygon's `geoBounds` (3.5 s, same answer).
- Winding order: hand-made RFC 7946 GeoJSON rings are opposite to d3-geo's convention and turn
  into "the whole world minus this shape". Orthographic projections also project the far side:
  cull with `geoDistance(p, centre) > π/2`.
- Use `d3.scaleUtc`/`utcDay` for time so output does not change with the machine's time zone.
- Sankey input must be acyclic; chord input must be a square matrix.
- Voronoi treemaps: scaling the radius sqrt(w) by A_target / A and capping it by the border distance after each
  centroid step (our reading of Nocaj and Brandes) stalled at 2.1% misplaced area on a 1..49 value range; without the
  border cap it reached 0.3% and then diverged (19% at 300 iterations). Scaling by sqrt(A_target / A) converged
  steadily (0.10% in 294 iterations). The area error is area-weighted, so the smallest cell can still be 16% off:
  stop on a tighter error or check small cells. Fixed sites (no centroid steps) never converge here.
- LIC on raw white noise bends the streaks toward the pixel grid: in uniform fields at 10/30/60 deg the
  structure-tensor angle was off by up to 14.4 deg, and 1.4 deg after a 1.5 px Gaussian on the noise (the
  paper also says to low-pass the input). Contrast drops as L grows (std 0.135, 0.088, 0.064, 0.046 at L =
  2, 5, 10, 20), so stretch it afterwards. Only the field's direction matters; show speed with colour.

## Where to look next
- `references/d3-cookbook.md`: scales, shape generators, layouts, geo, Delaunay, contours, Plot,
  Vega-Lite, matplotlib settings for art.
- `references/art-direction.md`: choosing encodings, colour, data licensing, data to sound
  (sound-and-livecoding skill), data to plotter / projection / print / fabrication.
- `references/sources.md`: the pages and local checks these facts came from.
- `examples/voronoi_treemap.py`: Voronoi treemaps (nested power diagrams) in any convex container.
- `examples/lic.py`: line integral convolution for vector fields (wind, flow, gradients), with a
  seamless phase loop for animation.
- Related skills: generative-algorithms (noise, flow fields), plotter-svg, projection-mapping,
  export-and-delivery, typography-and-textmode (labels and type posters).

## Verification status
Run here (Linux, Node 22.23, Python 3.13, cairosvg 2.9.1, matplotlib 3.11.2) on 2026-12-12:
- **`bash scripts/verify.sh`: ALL PASSED** -> `gallery/data-art/`.
  - All 12 examples exited 0 with their checks passing (numbers in the table above), each in
    1.2–4.1 s including rasterisation.
  - All 12 PNGs passed `scripts/check_image.py` (grayscale stddev 17–68, threshold 3).
  - Determinism: `voronoi_stipple` and `force_network` produce byte-identical SVGs on a second run.
  - `templates/d3-sketch.html`: its module script passes `node --check`.
- 2026-12-22: `voronoi_treemap.py` (10 checks, about 25 s): power diagram and Voronoi agreement on 31343 samples,
  exact partition (1e-15), 0.10% misplaced area for 22 cells vs 2.1% for the undamped rule, radius cap kept and no
  empty cell, rounder cells with centroid steps (isoperimetric 0.79 vs 0.69), children tile parents, two-level leaf
  areas median 0.19% / worst 1.7% off, deterministic; `voronoi_treemap.png` viewed. Untested: non-convex
  containers, animated transitions, d3-voronoi-treemap itself.
- 2026-12-21: `lic.py` (10 checks, about 15 s) writes `lic.png` (512 px field plus four ripple phases);
  viewed, and the field was strengthened after review so the vortices read.
- Every gallery PNG was opened and reviewed; the stipple, network, chord palette, ridgeline
  amplitude and calendar labels were reworked after review.
- **Not tested here:** the browser template in a real browser (no browser in this environment;
  it loads D3 from jsDelivr at runtime), Canvas rendering paths, Vega's PNG path (node-canvas not
  installed), `vl2svg` CLI, LIC on the GPU and fast LIC (streamline reuse), LIC zero-vector cells (the
  field here has none), real (non-synthetic) datasets other than world-atlas, physical output.
