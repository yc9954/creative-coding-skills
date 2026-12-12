# D3 cookbook for data art

D3 v7 is a toolbox, not a chart library: scales map data to visual values, shape generators turn
arrays into SVG path strings, layouts add coordinates to your objects, and you draw the result
yourself (SVG via `d3.select`/`d3.create`, or Canvas by passing a context to the generator).
Everything below runs in Node too: build the SVG in a jsdom document (see `scripts/deps.mjs`).

## Scales: data -> visual
| need | scale | notes |
|---|---|---|
| numbers -> pixels | `d3.scaleLinear().domain([a,b]).range([x0,x1])` | `.nice()`, `.clamp(true)` |
| huge ranges | `d3.scaleLog()` / `d3.scaleSymlog()` / `d3.scaleSqrt()` | sqrt for circle **area** ∝ value |
| time | `d3.scaleUtc()` | use UTC for reproducible output across machines |
| categories -> slots | `d3.scaleBand().padding(0.1)` / `d3.scalePoint()` | `.bandwidth()` |
| value -> colour | `d3.scaleSequential(d3.interpolateViridis)` | log variant: `scaleSequentialLog` |
| diverging | `d3.scaleDiverging(d3.interpolateRdBu).domain([min, 0, max])` | |
| custom ramp | `d3.interpolateRgbBasis([...hex])`, `d3.interpolateLab(a, b)` | Lab/HCL interpolation avoids muddy midpoints |
| quantise | `d3.scaleQuantize()`, `d3.scaleQuantile()`, `d3.scaleThreshold()` | for stepped palettes and pen-per-class plots |

## Shapes: arrays -> paths
- `d3.line().x(..).y(..).curve(d3.curveCatmullRom)`; `d3.area().y0(..).y1(..)`.
- Radial: `d3.lineRadial().angle(..).radius(..)`, `d3.areaRadial().innerRadius(..).outerRadius(..)`
  (angle 0 is 12 o'clock, clockwise). Closed loops: `d3.curveCatmullRomClosed` / `curveLinearClosed`.
- `d3.arc()` for donuts and chord groups, `d3.pie()` for angles, `d3.link(d3.curveBumpX)` for trees.
- `d3.stack().offset(d3.stackOffsetWiggle).order(d3.stackOrderInsideOut)` = streamgraph by hand.
- Pass a Canvas 2D context to any generator (`line.context(ctx)`) to draw 100k+ marks fast.

## Layouts (they mutate your data with coordinates)
- **Hierarchy**: `d3.hierarchy(data).sum(d => d.value).sort((a,b) => b.value - a.value)` then
  `d3.treemap()` (x0,y0,x1,y1), `d3.pack()` (x,y,r), `d3.partition()` (sunburst/icicle), `d3.tree()`,
  `d3.cluster()`. treemap/pack/partition need `.sum()` first (or `.count()`). `d3.stratify()` builds
  a hierarchy from flat id/parentId rows. Treemap tiles: `treemapSquarify.ratio(r)`, `treemapBinary`,
  `treemapSliceDice`, `treemapResquarify` (stable across updates, for animation).
- **Force**: `d3.forceSimulation(nodes).force("link", d3.forceLink(links).id(d => d.id))
  .force("charge", d3.forceManyBody()).force("collide", d3.forceCollide(r)).stop()` then
  `.tick(300)` for a static, deterministic layout. Default ~300 ticks = `ceil(log(alphaMin)/log(1-alphaDecay))`.
  Seed jiggle with `.randomSource(prng)`. Beeswarm = forceX to a value + forceY to a line + collide.
- **Flows**: `d3.chord().padAngle(a)(matrix)` + `d3.ribbon()` (square n×n matrix, i -> j);
  `d3.chordDirected()` + `d3.ribbonArrow()` for asymmetric flows. Sankey is a separate package
  (`d3-sankey`): `sankey().nodeWidth().nodePadding().extent(..)({nodes, links})` then
  `sankeyLinkHorizontal()` with `stroke-width = link.width`. Input must be acyclic.
- **Delaunay / Voronoi** (`d3-delaunay`, in the d3 bundle): `d3.Delaunay.from(points)`,
  `delaunay.find(x, y, hint)` (nearest point, very fast when you pass the previous index as hint),
  `delaunay.voronoi([x0,y0,x1,y1])`, `voronoi.cellPolygon(i)`, `voronoi.render()` (path string),
  `voronoi.neighbors(i)`. Lloyd relaxation = move points to cell centroids, then `voronoi.update()`.
  Weighted (stippling) = centroids weighted by a density raster (example `voronoi_stipple.mjs`).
- **Contours / density**: `d3.contourDensity().x(..).y(..).bandwidth(20)(points)` and
  `d3.contours().size([w,h]).thresholds(n)(grid)` give GeoJSON MultiPolygons; draw with
  `d3.geoPath()` (no projection). Great for topographic-style art from any 2D field.

## Geo and maps
- Data: `world-atlas` (Natural Earth 1:110m/50m/10m as TopoJSON, ISC licence) and `us-atlas`.
  `topojson.feature(topo, topo.objects.countries)` -> GeoJSON; `topojson.mesh(topo, obj, (a,b) => a !== b)`
  -> internal borders only (draw them once, not twice per country).
- Projections: `d3.geoEqualEarth()` (equal-area, good default for world choropleths),
  `d3.geoNaturalEarth1()`, `d3.geoOrthographic()` (globe; `.rotate([-lon, -lat])` centres a place),
  `d3.geoMercator()` (only for web-tile alignment), conic for mid-latitude countries
  (`d3.geoConicEqualArea().parallels([..])`). Fit with `.fitSize([w,h], geojson)` / `.fitExtent(..)`.
- `d3.geoPath(projection)` -> SVG path strings; `path.area`, `path.bounds`, `path.centroid`.
  `d3.geoArea` (steradians), `d3.geoDistance`, `d3.geoContains(feature, [lon,lat])`,
  `d3.geoGraticule10()`, `{type: "Sphere"}` for the globe outline and ocean fill.
- Winding order matters in d3-geo: a polygon wound the wrong way covers the whole sphere minus
  your shape (checked here: the 1°×1° square wound counter-clockwise, RFC 7946 style, has
  `d3.geoArea` 12.566 sr ≈ 4π; reversed it is 0.0003 sr). TopoJSON from world-atlas is already correct; hand-made GeoJSON from other tools
  (RFC 7946 is the opposite convention) may need `turf.rewind` or reversing rings.
- Orthographic clipping: points on the far side still project; test `d3.geoDistance(p, centre) > π/2`.

## Observable Plot (concise grammar on top of D3)
- `Plot.plot({marks: [Plot.dot(data, {x, y, fill, r})], ...})` returns an SVG (or a `<figure>` when it
  has a title/legend). Marks: dot, line, area, cell, rect, bar, text, rule, tick, vector, link,
  arrow, raster, contour, density, hexagon (via `Plot.hexbin`), geo, delaunayMesh, voronoi.
- In Node pass `document` (a jsdom document). For cairosvg/resvg remove Plot's `<style>` element
  (cairosvg fails on its `:where()` selectors and renders a blank image) and add a background rect.
- `Plot.formatMonth` / `formatWeekday` take a month/day **index**, not a Date; for Date labels
  use `d3.utcFormat("%b")`.

## Vega-Lite (declarative JSON)
- Write a spec, `vegaLite.compile(spec).spec` -> Vega, `new vega.View(vega.parse(vg), {renderer: "none"})`,
  `await view.toSVG()`. PNG needs node-canvas (`view.toCanvas()`), so rasterise the SVG instead.
- `stack: "center"` gives a streamgraph; Vega's center offset puts all columns on one shared
  midline (not zero). `view.data(name)` exposes the computed dataset for checks.
- CLI: `vl2svg spec.vl.json > out.svg` (ships with vega-lite / vega-cli).

## Python side
- numpy for the data and the maths; matplotlib with the `Agg` backend for headless output.
  Art settings: `ax.axis("off")`, `fig.add_axes([0,0,1,1])`, explicit `facecolor`, `dpi` for print,
  `fill_between` with the background colour for ridgeline occlusion, `LineCollection` for 10k+ lines.
- pandas for reshaping; geopandas/shapely if you need real GIS operations (not used here).
