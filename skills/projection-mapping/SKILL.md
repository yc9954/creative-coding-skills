---
name: projection-mapping
description: Projection mapping for tables, walls and objects. Corner pin / keystone via homography (Python + browser CSS matrix3d), authoring content in physical centimetres, multi-projector edge blending with gamma-correct Bourke ramps (Python + GLSL), Gray-code structured-light calibration, throw ratio / pixel density / lux calculator, anamorphic table content in the Le Petit Chef style, Lightform-style scan (projector-view depth, magic-wand masks, Canny edge effects), MadMapper/Resolume-style mesh warp (perspective corners, Linear or Bezier warp points with linked or unlinked handles, Precision). Use for projection mapping, 프로젝션 매핑, 테이블 매핑, table projection, dinner show, keystone, corner pin, warp, edge blend, 엣지 블렌딩, projector calibration, 프로젝터 설치, structured light, anamorphic, Lightform, projector camera scan, magic wand mask, MadMapper/Resolume/TouchDesigner mapping prep, mesh warp, 메시 워프, bezier warp, curved screen.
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
| Fit a curved surface (column, curved screen, dome edge) with a grid of warp points, as in MadMapper or Resolume | `examples/mesh_warp.py` (`Mesh`: `set_perspective`, `mode = 'bezier'`, `set_handle`, `insert_column`, `tessellated`) |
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
- Mesh warp: set the four perspective corners first (they keep scale right on an angled wall), then add warp
  points. Linear warp does not correct perspective: on a trapezoid its centre lands on the corners' mean,
  60 px from the true centre in `mesh_warp.py`, and a straight diagonal bends 47 px. Bezier with 4 x 2
  points fits a curved band to 0.8 px where Linear with the same points is 43 px off (on 1000 px), so add
  handles before adding points. Keep tangents linked unless you want a crease, and raise Precision until
  curves stop showing facets (one sub-quad per cell was 42 px off, eight 0.8 px).
- Projectors are never black: dark scenes show the projector's rectangle and brighter overlaps.

## Verification status
`bash scripts/verify.sh` (run here, all passed): corner reprojection error 3e-13 px; blend ramps sum
to 1.000000 in linear light (naive ramp dips to 0.435); simulated Gray-code calibration with blur,
ambient light and noise recovers the homography to 0.66 px mean / 0.73 px max error; table-space
round trip 3e-14 cm; JS and Python homographies agree to 1e-13 and produce the same CSS string;
`cornerpin.html` script parses; Lightform-style scan on a simulated projector + camera rig decodes 100% of lit camera pixels at 0.40 px median error, depth error median 12.8 mm, magic-wand masks IoU 0.907 to 0.985, Canny edges 91% precision and 91.6% recall, and beats a wall-only corner-pin mask on every object (ball IoU 0.907 vs 0.498); `edge_blend.frag` compiles as GLSL ES 1.00 (glslangValidator).
Mesh warp (2026-12-18), `examples/mesh_warp.py --selftest` 13/13: perspective corners put the centre on
the diagonals' crossing (500, 340) where linear corners give the mean (500, 400); a diagonal stays
straight under perspective and bends 47 px under linear; Bezier with untouched handles equals Linear to
4e-16 and hits every point; linked handles keep the tangent continuous while unlinked ones break it by
67 deg; a handle edit changes only its own cells; no gap at seams; adding a Linear column changes nothing
and removing it restores the grid; Precision 1/2/4/8 gives 42.2/12.2/3.1/0.8 px; Bezier 0.8 px vs Linear
43 px on the curved band; no fold-over. Our reading: the maths (perspective after the mesh, bicubic
patches from handles, k x k sub-quads), since the MadMapper and Resolume pages describe controls only.
**Not tested:** a real projector or camera, Lightform hardware and Lightform Creator (company closed in 2022), `cornerpin.html` in a real browser (no browser here),
the shader on real hardware, any MadMapper/Resolume/TouchDesigner project file, or whether those apps' own Linear/Bezier warps match
the maths in `mesh_warp.py`.
