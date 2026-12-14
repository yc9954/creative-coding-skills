# Learning log

One entry per day of new knowledge added to this repo. Newest first.

Each entry:

```
## YYYY-MM-DD: short title
- Added: what was added and where (skill, file)
- Sources: pages actually opened
- Checked: how it was verified, or "untested" with the reason
- Coverage: which row of docs/coverage.md changed
```

<!-- entries below -->

## 2026-12-14: Structure Synth / EisenScript rule grammar
- Added: `examples/eisenscript.py` in skills/generative-algorithms, our own interpreter for an EisenScript subset (weighted rules, `md N > rule`, chained loops, geometry and HSV colour transforms, colour pools, `#define`, box/grid/sphere/line/point) with a numpy z-buffer PNG renderer and OBJ export; three scripts in `examples/eisenscript/`; `references/grammars.md`; three renders in `gallery/generative-algorithms/`
- Sources: structuresynth.sourceforge.net home, reference and Learn pages; the Structure Synth entry in awesome-creative-coding
- Checked: `--selftest` 9/9 (loop counts from the Learn page, transform order, 3:1 weights, retirement, maxdepth, maxobjects, minsize, same seed gives same build); all three scripts render, not blank, viewed; OBJ counts match. Untested: the real Structure Synth app (not installed), its raytracer, triangle/mesh primitives, image colour pools
- Coverage: Structure Synth row gap -> verified, removed from the gap queue

## 2026-12-13: py5 (Processing in Python)
- Added: py5 section in skills/native-frameworks (SKILL.md quick start, module-mode pattern, gotchas), runnable `examples/py5/flow_field.py` (numpy wash via create_image_from_numpy + Processing noise() flow lines), py5 render step in `scripts/check_examples.sh`, render in `gallery/native-frameworks/py5_flow_field.png`
- Sources: py5coding.org home, install, modes, and the run_sketch, create_graphics, create_image_from_numpy and save_frame reference pages; pypi.org/project/py5
- Checked: py5 0.10.12a0 on OpenJDK 21 under xvfb; image not blank (stddev 39.3); two renders with seed 7 are pixel-identical, seed 8 differs. Found that `import py5` fails without a display. Untested: SVG/PDF export (a quick SVG test hung and was stopped), Jupyter/py5bot, P2D/P3D
- Coverage: py5 row gap -> verified, removed from the gap queue
