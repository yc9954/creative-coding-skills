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

- https://github.com/fogleman/ln (README, 2026-12-20): ln renders 3D scenes to 2D vector paths; shapes
  supply `Paths()` on their surfaces, paths are chopped at a `step`, each point is tested with a ray
  towards the camera and drawn only if nothing is hit; meshes from OBJ/STL, CSG; MIT. Nothing copied.
- https://aka-gabor.xyz/texts/webgl-line-hiding/ (2026-12-20): a plotter artist's notes on hiding
  lines; a depth-buffer attempt "worked under some circumstances, but not reliably", a colour-mask
  method on the GPU did; timings for about 37,000 lines. Nothing copied.
- https://ar5iv.labs.arxiv.org/html/1810.01175 (Benard and Hertzmann, "Line Drawings from 3D Models: A
  Tutorial", 2026-12-20): mesh contours are edges joining front-facing and back-facing faces, with front
  facing meaning (c - p) . n > 0; only front-facing parts can be visible; interpolated contours as a
  compromise with few inconsistencies. The interpolated-contour code here is our own. Nothing copied.

Not taken from a source: the library's algorithms (greedy NN sort, endpoint merge, RDP, scanline hatching,
horizon-buffer occlusion) are standard techniques, implemented here and checked by `scripts/selftest.py`.

## Image to lines (2026-12-21)
- https://vasulka.org/Kitchen/PDF_Eigenwelt/pdf/136-139.pdf -- the Rutt/Etra scan processor in the Vasulkas'
  "Eigenwelt der Apparatewelt": ramp-driven deflection chains with multipliers, scaling and a rotation slot,
  intensity control, the "Vasulka effect" of feeding brightness into vertical position, origin in New York in
  the early 1970s.
- https://en.wikipedia.org/wiki/Rutt/Etra_Video_Synthesizer -- name and inventors (Steve Rutt, Bill Etra).
- https://docs.drawingbotv3.com/en/latest/pfms.html -- DrawingBotV3's path finding modules: spiral (Archimedean or
  parabolic, a mark across the track sized by brightness, ring spacing x amplitude), sketch, scribble and hatch
  modules and how they map tone. No code read.


## Jigsaw puzzles (2026-12-24)
- https://hackaday.com/2016/11/05/hackit-laser-cut-your-own-jigsaw-puzzle -- laser-cut puzzles from a laminated
  photo; generator approaches named in the post and comments (Bezier template shapes with a deviation
  parameter, random curves row by row), the warning that purely random curves may not interlock, and that
  closed generators repeat piece shapes. No code read.
- https://infoscience.epfl.ch/record/199960?ln=en -- "Creating Personalized Jigsaw Puzzles" (NPAR, authors not
  checked): cuts that follow image contours, an interlocking constraint, self-intersection removal and a
  minimum width, for laser cutting. Abstract only; the tab geometry and checks here are our own.

## Kirigami (2026-12-24)
- https://www.um.edu.mt/library/oar/bitstream/123456789/18644/1/OA%20-%20%20Auxetic%20behaviour%20from%20connected%20different-sized%20squares%20and%20rectangles.1.pdf --
  Grima, Manicaro, Attard 2011 (Proc R Soc A): rotating squares, cell size l sqrt(2 (1 + sin theta)), theta 90 fully
  open, Poisson's ratio -1 for equal squares, the rectangle formula.
- https://arxiv.org/pdf/2206.00153 -- Zheng, Niloy, Tobasco, Celli, Plucinsky 2023: laser-cut rubber rotating-squares
  kirigami, hinge size ell/20 by ell/80, nu = -1, hinge bending and gradient terms that make real sheets open less.
  No code read; the slit rule and checks here are our own.

## Embroidery DST (2026-12-24)
- https://edutechwiki.unige.ch/en/Embroidery_format_DST -- 512-byte header (LA, ST, CO, +X, -X, +Y, -Y, AX, AY, MX,
  MY, PD), 3-byte records with plus/minus bits for 1, 3, 9, 27, 81, the two set bits, jump 83, colour change 43,
  end F3, at most 121 per axis.
- https://community.kde.org/Projects/Liberty/File_Formats/Tajima_Ternary -- the same bit table as a 24-bit value,
  header field offsets, units of 0.1 mm (CC BY-SA 4.0 text; no code copied). The encoder here is our own.
