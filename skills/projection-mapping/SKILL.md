---
name: projection-mapping
description: Projection mapping for tables, walls and objects. Corner pin / keystone via homography (Python + browser CSS matrix3d), authoring content in physical centimetres, multi-projector edge blending with gamma-correct Bourke ramps (Python + GLSL), Gray-code structured-light calibration, throw ratio / pixel density / lux calculator, anamorphic table content in the Le Petit Chef style, Lightform-style scan (projector-view depth, magic-wand masks, Canny edge effects). Use for projection mapping, 프로젝션 매핑, 테이블 매핑, table projection, dinner show, keystone, corner pin, warp, edge blend, 엣지 블렌딩, projector calibration, 프로젝터 설치, structured light, anamorphic, Lightform, projector camera scan, magic wand mask, MadMapper/Resolume/TouchDesigner mapping prep.
---

# Projection mapping

Everything here is plain numpy + Pillow (Python) or dependency-free JS, so it runs on a show
laptop with no install beyond `pip install numpy pillow`.

## Pick the job
| Job | Start from |
|---|---|
| Project a browser/p5/three.js piece onto a surface, live | `templates/cornerpin.html` (drag 4 handles, arrow keys nudge, E/T/B/R keys) |
| Pre-render a video already warped for one projector | `examples/corner_pin.py` (`pmlib.warp_to_output`) |
| Place content on real objects (plates, table edge) | `examples/table_space.py`: author in cm, map cm → projector px |
| Two or more projectors side by side | `examples/edge_blend.py`, `templates/edge_blend.frag` |
| Calibrate with a camera instead of by hand | `examples/graycode_calibrate.py` (swap `capture()` for a real grab) |
| Choose projector / mounting height | `examples/throw_calc.py --width-cm 180 --ratio 1.2 --res 1920x1200 --lumens 4800` |
| Scan a scene, then mask objects and draw edge effects in projector pixels (Lightform-style) | `examples/lightform_scan.py` (swap `capture()` for a real camera) |
| Theory, Le Petit Chef notes, non-flat surfaces | `references/concepts.md`; tool names and the Lightform workflow in `references/tools.md` |

## Workflow
1. **Measure the surface** in cm and decide px/cm for authoring (6 to 10 px/cm is plenty for a table).
2. **Author in table space** (cm × scale). Keep plate zones and hand zones in mind; keep a black border.
3. **Place the projector**: `throw_calc.py` for distance and pixel size; overhead and straight down if possible.
4. **Calibrate**: 4 corners by hand in `cornerpin.html`, or more points / Gray code and `ransac_homography`.
5. **Blend** overlaps with `blend_weights` (p = 2, γ ≈ 2.2; tune γ per projector by eye on a mid-grey).
6. **Render or run live**: bake with `warp_to_output` + the `export-and-delivery` skill, or run the
   page fullscreen. Non-flat objects need a mesh warp or 3D mapping (see concepts.md).

## API (`scripts/pmlib.py`)
`homography(src, dst)` normalized DLT, 4+ pairs · `apply_h(H, pts)` · `warp_to_output(img, H, w, h)`
bilinear inverse warp · `css_matrix3d(H)` · `blend_weights(x, p, a, gamma)` · `graycode_patterns(w, h)`
/ `graycode_decode(captures, patterns)` · `ransac_homography(src, dst)`.
Browser: `scripts/cornerpin.js` → `homography`, `applyH`, `cssMatrix3d(w, h, corners TL,TR,BR,BL)`.

## Gotchas
- CSS `matrix3d` needs `transform-origin: 0 0` and the element at its own pixel size; otherwise the pin is off.
- A linear pixel ramp in the overlap is too dark (about 44 % at γ 2.2). Always gamma-compensate.
- Gray code: the camera must resolve single projector pixels or the fine bits fail (gaps in the decode map).
  Project inverses too and compare each pair; that removes ambient light and surface colour.
- A homography is exact only for flat surfaces. Plates, domes and food need mesh warp or 3D.
- Projectors are never black: dark scenes show the projector's rectangle and brighter overlaps.

## Verification status
`bash scripts/verify.sh` (run here, all passed): corner reprojection error 3e-13 px; blend ramps sum
to 1.000000 in linear light (naive ramp dips to 0.435); simulated Gray-code calibration with blur,
ambient light and noise recovers the homography to 0.66 px mean / 0.73 px max error; table-space
round trip 3e-14 cm; JS and Python homographies agree to 1e-13 and produce the same CSS string;
`cornerpin.html` script parses; Lightform-style scan on a simulated projector + camera rig decodes 100% of lit camera pixels at 0.40 px median error, depth error median 12.8 mm, magic-wand masks IoU 0.907 to 0.985, Canny edges 91% precision and 91.6% recall, and beats a wall-only corner-pin mask on every object (ball IoU 0.907 vs 0.498); `edge_blend.frag` compiles as GLSL ES 1.00 (glslangValidator).
**Not tested:** a real projector or camera, Lightform hardware and Lightform Creator (company closed in 2022), `cornerpin.html` in a real browser (no browser here),
the shader on real hardware, any MadMapper/Resolume/TouchDesigner project file.
