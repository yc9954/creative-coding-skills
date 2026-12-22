# Sources (opened while writing this skill)
- https://d3js.org/d3-delaunay/voronoi — voronoi API: render/renderCell/cellPolygon(s)/neighbors/update (Lloyd relaxation by mutating points then update), default bounds [0,0,960,500].
- https://d3js.org/d3-delaunay — overview page (the Delaunay method details come from the installed d3 7.9.2 package, used and checked locally).
- https://d3js.org/d3-hierarchy — hierarchy overview (tree, cluster, partition, pack, treemap, stratify).
- https://d3js.org/d3-hierarchy/treemap — "You must call root.sum before passing the hierarchy to the treemap layout"; tiling methods, squarify ratio default φ, padding options.
- https://d3js.org/d3-force/simulation — static layouts with stop() + tick(n); alphaMin 0.001, alphaDecay ≈ 0.0228 = 300 ticks; tick() dispatches no events.
- https://d3js.org/d3-geo/path — geoPath(projection, context), path string when context is null, path.area / path.bounds.
- https://d3js.org/d3-geo/projection — fitExtent / fitSize / rotate semantics.
- https://d3js.org/d3-chord — chord matrix format (n×n, matrix[i][j] = flow i -> j).
- https://github.com/d3/d3-sankey/ — sankey() API, nodeWidth 24 / nodePadding 8 defaults, extent, sankeyLinkHorizontal, link.width; installed separately from d3.
- https://github.com/topojson/world-atlas — Natural Earth 4.1.0 as TopoJSON (countries-110m with objects countries + land, land-110m), ISC licence.
- https://observablehq.github.io/plot/features/plots — `document` option "when using a virtual DOM implementation for server-side rendering in Node"; plot returns SVG or figure.
- https://vega.github.io/vega/usage — Node: `new vega.View(vega.parse(spec), {renderer: 'none'})`, `view.toSVG()`; PNG needs node-canvas.
- https://vega.github.io/vega-lite/usage/compile — `vegaLite.compile(vlSpec).spec`; vl2svg/vl2png CLIs.
- https://github.com/terkelg/awesome-creative-coding — the list this repo grows from (data visualization entries: Visualizing Algorithms, awesome visualization research, Data Stories).
- Local checks (installed packages, 2026-12-12): d3 7.9.2, d3-sankey 0.12.3, @observablehq/plot 0.6.19, vega 6.4.2, vega-lite 6.5.0, topojson-client 3.1.0, world-atlas 2.0.2, jsdom 31.2.0, matplotlib 3.11.2. Behaviours found by running them (not from docs): cairosvg renders Plot's SVG blank unless its `<style>` is removed; Vega's stack "center" shares a midline that is not 0; Plot.formatMonth expects a month index; an RFC 7946 (counter-clockwise) ring has geoArea ≈ 4π in d3-geo. API names listed in d3-cookbook.md that are not on the pages above (contourDensity, stackOffsetWiggle, chordDirected, ribbonArrow, curveBumpX, scaleSymlog, geoConicEqualArea, treemapResquarify …) were confirmed to exist in the installed d3 7.9.2 but not exercised by an example.

## Line integral convolution (2026-12-21)
- https://courses.cs.duke.edu/spring03/cps296.8/papers/cabralLineIntegralConvolutions.pdf -- Cabral and Leedom,
  "Imaging Vector Fields Using Line Integral Convolution" (SIGGRAPH 1993): streamline from the cell centre stepped
  to the nearest cell edge plus a round-off term, forward and backward to length L, weights = exact kernel integral
  per segment, normalized sum; box kernel; Hanning ripple kernel with a phase for periodic motion; the 3-degree
  parallel rule; zero vectors stop the line; low-pass the input noise against aliasing; contrast falls with L.
- https://kops.uni-konstanz.de/bitstream/123456789/19893/2/nb-cvt-12.pdf -- Nocaj and Brandes, "Computing Voronoi
  Treemaps: Faster, Simpler, and Resolution-independent" (EuroVis 2012), read through a summarising fetch: power
  diagram |x - s|^2 - w with straight boundaries, Algorithm 1 (sites at random, small epsilon weights, alternate
  AdaptPositionsWeights and AdaptWeights until the area error is small), centroid step with sqrt(w) capped by the
  distance to the cell border, radius scaled by A_target / A and capped by the nearest-neighbour distance, the
  no-empty-cell invariant. The summary lost the error formula's exact form; ours is sum |A - A_target| / (2 A_total).
  Balzer and Deussen 2005 is cited there as the origin of Voronoi treemaps (not opened). Code is our own.
