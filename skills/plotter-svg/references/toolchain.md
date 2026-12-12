# Plotter toolchain: vpype, AxiDraw / NextDraw, vsketch, and exporting from p5, Processing, Paper.js

Facts here were checked against the pages in `sources.md`. Option names change between releases, so run
`vpype --help` and `vpype COMMAND --help` on the installed version before you rely on a flag.

## vpype (command-line SVG pipeline)

vpype chains commands left to right. Each one acts on the layers that the earlier commands produced.

```bash
pip install vpype                       # or: pipx install "vpype[all]"
vpype read input.svg linemerge linesort reloop linesimplify write output.svg   # the standard "optimise" recipe
vpype read input.svg layout --fit-to-margins 3cm --valign top a4 write output.svg
vpype read input.svg linesort write --pen-up output.svg     # adds pen-up moves in a layer to preview travel
vpype read input.svg stat                                   # pen-down / pen-up length per layer
vpype read --attr stroke input.svg write out.svg            # one layer per stroke colour (multi-pen files)
```

| command | what it does | key options (defaults from the reference) |
|---|---|---|
| `read FILE` | loads SVG; groups become layers | `-q` quantization 0.1mm (curve flattening), `--attr stroke` (one layer per colour), `-s` (single layer) |
| `linemerge` | joins lines whose ends touch | `-t/--tolerance` 0.05mm, `-f/--no-flip` (don't reverse lines) |
| `linesort` | reorders to cut pen-up travel (greedy) | `-f/--no-flip`, `-t/--two-opt` (slower, better), `-p/--passes` 250 |
| `reloop` | moves each closed path's start to cut travel | `-t/--tolerance` 0.05mm |
| `linesimplify` | drops redundant vertices | `-t/--tolerance` 0.05mm |
| `layout SIZE` | centres or fits the drawing on a page | sizes `a6…a0`, `letter`, `legal`, `tabloid`, `WxH` such as `11x14in`, `tight`; `-l/--landscape`, `-m/--fit-to-margins`, `-h/--align`, `-v/--valign` |
| `multipass -n N` | draws each line N times (stronger ink) | |
| `filter -m/-M LEN` | drops lines shorter than `-m` or longer than `-M` | |
| `splitall` | splits everything into single segments (rarely what you want) | |
| `write FILE` | writes SVG or HPGL | `--pen-up`, `-f svg\|hpgl`, `-p` page size, `-c` centre, `-m/--color-mode` |

Use `forfile` in the cookbook to batch-process many files.

**Hidden lines.** Install the `vpype-occult` plugin (`pip install vpype-occult` or `pipx inject vpype vpype-occult`).
`vpype read in.svg occult write out.svg` removes lines hidden behind closed shapes. Geometry drawn later
occludes geometry drawn earlier. The flags are:
- `-i`: ignore layers; the occlusion then crosses layers, and the higher layer is on top.
- `-a`: occlude across layers only.
- `-k`: keep the occluded lines in a separate layer for checking.

## vsketch (Python sketches on top of vpype)

```bash
# install: follow the Installation page linked from the vsketch docs
vsk init -p a4 -l my_sketch     # scaffold (page size, landscape)
vsk run my_sketch               # live viewer that re-renders on save, with parameter widgets
vsk save --seed 42 my_sketch    # or a range: --seed 0..99
```

```python
import vsketch

class MySketch(vsketch.SketchClass):
    def draw(self, vsk: vsketch.Vsketch) -> None:
        vsk.size("a4", landscape=False)
        vsk.scale("1cm")
        vsk.stroke(1); vsk.circle(0, 0, 5)      # stroke(n) picks the layer / pen
        vsk.stroke(2); vsk.rect(-3, -3, 6, 6)
        vsk.penWidth("0.5mm", 2)

    def finalize(self, vsk: vsketch.Vsketch) -> None:   # runs only on export, keeps the viewer fast
        vsk.vpype("linemerge linesimplify reloop linesort")
```
(`size`, `finalize` and `vpype(...)` are from the overview page; `scale`, `stroke(n)` and `penWidth` are from
the vsketch API reference as recalled. Check them with `help(vsketch.Vsketch)`.)

## AxiDraw (Evil Mad Scientist) and NextDraw (Bantam Tools)

- AxiDraw SE/A3 has a 430 × 297 mm (16.93 × 11.69 in) plot area, 2032 steps per inch (80 steps per mm) and
  38 cm/s maximum speed. Its pen holder takes pens up to 25.4 mm across.
- Plot from the command line with `axicli file.svg`, or from Inkscape. A Python API also exists; see the
  AxiDraw CLI and API page.
- **Layer names drive plotting.** A layer is a top-level `<g inkscape:groupmode="layer">`, named by
  `inkscape:label`.
  - A name that starts with an integer (0–1000) sets the plot order, from lowest to highest, and lets you
    plot one layer at a time.
  - A `%` prefix marks a documentation layer that is never plotted.
  - A `!` prefix forces a pause before that layer, for example to change pens.
  - Per-layer codes override the speed and pen height: `+S` speed (1–100), `+H` height (0–100), `+D` delay
    in ms. Example: `inkscape:label="2 red +S40"`.
- NextDraw is Bantam Tools' line, after Bantam Tools acquired Evil Mad Scientist. Models range from A4 to
  A1 drawing area. Its software was adapted from the EMSL Inkscape-based software, so the same layer
  conventions apply. Check the NextDraw docs for model-specific limits.
- `plotsvg.Drawing` writes exactly this structure, with labels like `"1 black"` and `"2 red"`. Pass a
  name such as `"2 red +S40"` to `layer()` to add codes.

## Exporting from other tools

- **p5.js-svg** (zenozeng): an SVG renderer for p5. Load it from unpkg (`p5.js-svg@1.6.0`, which works with
  p5 1.11.x), then call `createCanvas(w, h, SVG)` and `save("out.svg")`.
  - In `draw()`, call `clear()` each frame, or the elements pile up.
  - It is much slower than canvas, so draw once with `noLoop()`.
- **p5.plotSvg** (Golan Levin): wrap a normal canvas sketch in `beginRecordSvg("file.svg")` …
  `endRecordSvg()`. Older versions use `beginRecordSvg(this, "file.svg")`, which still works.
  - It ignores `fill()`, so hatch where you want fills.
  - The README's letter-size example uses `createCanvas(816, 1056)`, which is 8.5 × 11 in at 96 dpi.
  - Set the coordinate precision with `setSvgCoordinatePrecision()`.
- **Processing**: `import processing.svg.*;` then `beginRecord(SVG, "out.svg")` … `endRecord()`, with
  `noLoop()`.
  - Set styles after `beginRecord`.
  - Avoid `pixelDensity(2)`, which doubles the exported size.
  - Units are pixels, so scale to mm afterwards with `vpype read out.svg layout a4 write plot.svg`.
- **Paper.js**: `paper.project.exportSVG({ asString: true })` returns the SVG text; without `asString`
  it returns a DOM node. Version 0.10 and later accept `precision`, `bounds` and `matrix` options.
- **canvas-sketch-util/penplot**: `pathsToSVG(paths, { width, height, units: "cm", optimize: true })`.
  - `units` defaults to `px`.
  - `optimize` sorts paths, removes duplicate and collinear points, and merges ends within
    `mergeThreshold`, 0.25 mm by default.
- **Anything else**: write the polylines with `plotsvg.Drawing` from Python, or run the tool's SVG
  through `vpype read … linemerge linesort write …`.
