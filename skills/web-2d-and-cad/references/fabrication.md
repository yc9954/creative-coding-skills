# Fabrication output: laser / CNC (SVG, DXF) and 3D printing (STL)

## Units
- Decide units first and write them into the file. Maker.js: set `units: makerjs.unitType.Millimeter`
  on the model and pass the same to `toSVG` / `toDXF`; the SVG then has width/height in mm.
- SVG from canvas-style code is in px, and programs can disagree on how many px make an inch:
  prefer explicit `width="160mm"` + a viewBox, or DXF for CNC, and cut a test square first.
- JSCAD and STL are unitless; slicers assume mm. Model in mm.

## Laser cutting / CNC (2D)
- Cut vs engrave vs score: one layer (colour) per operation. Maker.js `layer` on a model or path is
  written as DXF layer and SVG stroke via `layerOptions`. `makerjs_panel.cjs`: red cut, blue engrave.
- Closed outlines: every cut part should be one closed chain. `makerjs.model.findChains(model)`
  returns chains with `endless: true` when closed (panel: 15/15, finger box: 6/6).
- Kerf: the beam removes a fraction of a millimetre (measure it with a test cut). For press-fit parts, offset the cut path outward by kerf/2:
  `makerjs.model.outline(model, kerf / 2)`. The offset rounds every convex corner with an arc of
  radius kerf/2 (finger box: 408 LINE + 216 ARC in the DXF; found by re-parsing the DXF, the example
  originally counted only LINEs). Holes shrink by the same amount.
- Finger joints: mating edges need complementary depth profiles (tab where the partner has a slot);
  check `depth_a[i] + depth_b[i] == thickness` for every segment before cutting (max error 0 here).
- Nesting: a simple shelf layout (fill rows left to right, new row when the sheet width is reached)
  is enough for a few parts; leave >= 3-6 mm gaps.
- DXF from Maker.js contains LINE / ARC / CIRCLE entities, which basic CAM and laser tools read.
  Re-parse what you export (group code 0 entities in the ENTITIES section) instead of trusting the
  generator's own count: verify.sh does this.
- Drawing a hand-drawn or Rough.js look for a laser? It is many short overlapping strokes: fine for
  engraving, wrong for cutting (double cuts, burn marks). Cut outlines should be single clean paths.

## 3D printing (STL)
- A printable STL is a closed, consistently oriented 2-manifold: every edge used by exactly two
  triangles, once in each direction. `scripts/stl_tool.py` checks this, the signed volume (must be
  > 0: outward normals), the Euler characteristic V - E + F (2 for a sphere-like solid; a solid
  with g through-holes has 2 - 2g), and a closure residual |sum of face vector areas| / area.
- Boolean-free JSCAD shapes (extrudeLinear / extrudeRotate of a 2D shape) came out strictly
  watertight: the twisted star vase has 0 open edges, Euler 2, closure 6e-18.
- CSG booleans (subtract / union) came out with T-junctions: a vertex of one polygon lies on the edge
  of its neighbour, so edges no longer pair up. Lantern (shell minus 40 drills plus a band): 1715
  "open" edges, but closure residual 8e-8 and volume equal to JSCAD's within 1e-5, so the surface is
  closed geometrically. A single radial drill already gives 184 such edges; a plain cylinder minus
  cylinder stays strictly manifold. `modifiers.generalize({ snap, triangulate })` and welding
  tolerances 1e-6..1e-2 did not remove them; a naive "split edges at T-vertices" pass removed about
  half (the rest looked like chord-vs-arc mismatches on the curved wall). Most slicers repair this on import
  (not tested here); for a strict mesh, prefer boolean-free construction or a mesh repair tool.
- Volume check: JSCAD `measurements.measureVolume` vs the divergence-theorem volume of the written
  STL catches serializer or orientation bugs. Against analytic values remember facet error: a
  twisted extrusion splits each non-planar side quad along one diagonal, so the volume error is first
  order in the step: 1.8e-2 (15 twist steps), 4.2e-3 (60), 1.0e-3 (240) for the vase.
- Vase mode (spiral, single wall) prints any watertight solid as a hollow vase: model it solid.
- Steep overhangs and long bridges need support; keep windows in a vertical wall small (lantern).

## Previewing without CAD software
- SVG -> PNG: `python3 scripts/svg2png.py in.svg out.png 1000 '#f6f3ec'` (cairosvg; it ignores
  `hsl()` colours, so emit hex).
- STL -> PNG: `python3 scripts/stl_tool.py part.stl --png part.png --elev 20 --azim 35`
  (flat shading, painter's algorithm; good enough to spot missing faces or a wrong scale).
