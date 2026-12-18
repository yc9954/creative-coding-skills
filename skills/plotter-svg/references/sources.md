# Sources (pages actually opened while writing this skill)

- https://vpype.readthedocs.io/en/latest/reference.html: vpype command options and defaults
  (linemerge, linesort, linesimplify, reloop, layout, read, write, multipass, filter, splitall, stat).
- https://vpype.readthedocs.io/en/latest/cookbook.html: the optimise recipe
  (`linemerge linesort reloop linesimplify`), `layout --fit-to-margins`, `write --pen-up`,
  `read --attr stroke`, batch processing with `forfile`.
- https://pypi.org/project/vpype-occult/: occult install commands, usage example and the `-i` / `-a` / `-k`
  flags; later geometry occludes earlier geometry.
- https://github.com/abey79/occult: the occult plugin repository (maintainer and history).
- https://vsketch.readthedocs.io/en/latest/overview.html: `vsk init/run/save`, `--seed` ranges, the
  SketchClass `draw`/`finalize` pattern, and `vsk.vpype(...)` in finalize.
- https://wiki.evilmadscientist.com/ALC: AxiDraw layer control (numbered layer names and plot order,
  `%` documentation layers, `!` pause, `+S` / `+H` / `+D` codes, inkscape layer groups).
- https://shop.evilmadscientist.com/908: AxiDraw SE/A3 specs (430 × 297 mm area, 2032 steps/in, 38 cm/s,
  pen holder up to 25.4 mm).
- https://www.evilmadscientist.com/2019/axidraw-cli-python-api/: `axicli` and the Python API.
- https://www.evilmadscientist.com/2024/bantam-tools-nextdraw/: NextDraw by Bantam Tools after the EMSL
  acquisition, A4–A1 models, software derived from the AxiDraw/Inkscape software.
- https://github.com/zenozeng/p5.js-svg: p5.js-svg usage (`createCanvas(w, h, SVG)`), the unpkg build,
  p5 version compatibility, `clear()` per frame, performance note.
- https://unpkg.com/p5.plotsvg@0.3.0/README.md: `beginRecordSvg` / `endRecordSvg`, fills ignored,
  96-dpi letter canvas, `setSvgCoordinatePrecision`.
- https://bjango.com/articles/processingsvg/: Processing SVG export with `beginRecord` / `endRecord`,
  style-order and `pixelDensity` caveats.
- https://raw.githubusercontent.com/mattdesl/canvas-sketch-util/HEAD/docs/penplot.md: `pathsToSVG`
  options, `optimize` sub-options, `mergeThreshold` 0.25 mm.
- https://www.mikechambers.com/blog/2014/07/01/saving-svg-content-from-paper.js/: Paper.js
  `project.exportSVG({asString: true})`.
- https://cdn.jsdelivr.net/npm/paper@0.17.0/CHANGELOG.md: Paper.js exportSVG `precision`, `bounds` and
  `matrix` options (0.10+, fixed in 0.17).

- https://cs.uwaterloo.ca/~csk/publications/Papers/kaplan_bosch_2005.pdf: Kaplan and Bosch, TSP Art
  (Bridges 2005): grid, weighted Voronoi stippling and dithering city placement, contrast boost, Concorde
  Lin-Kernighan tours, B-spline curves, line width from cell size, point counts. Nothing copied.
- https://wiki.evilmadscientist.com/TSP_art: TSP art workflow for plotters (stippling, then a tour;
  StippleGen; pen-lowering speed). GFDL text, nothing copied.
- https://en.wikipedia.org/wiki/2-opt: the 2-opt move (remove two edges, reverse the segment), gain
  from four edges, repeat until no improvement. Nothing copied.

Not taken from a source: the library's algorithms (greedy NN sort, endpoint merge, RDP, scanline hatching,
horizon-buffer occlusion) are standard techniques, implemented here and checked by `scripts/selftest.py`.
