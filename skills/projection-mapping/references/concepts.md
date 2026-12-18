# Projection mapping concepts (table / surface work)

## Placement
- **Throw ratio** R = D / W (lens-to-surface distance over image width). R ≤ about 0.4 is usually
  called short throw. Solve either way with `examples/throw_calc.py`.
- **Pixel density** on the surface = horizontal resolution / image width. 1920 px over 180 cm is
  10.7 px/cm (0.94 mm per pixel): fine for illustration, visible for thin text.
- **Brightness**: lumens / image area (m²) = lux at full white. Measure the room's ambient lux on the
  surface with a meter or phone app and keep projected white well above it.
- **Overhead table rigs** mount the projector pointing straight down where possible, so keystone is
  small and the homography stays close to a scale + offset. Anything left is fixed by the corner pin.

## Coordinate spaces (author once, map per venue)
1. **Content space**: the pixels you author in (a canvas, a video).
2. **Physical space**: centimetres on the real surface (plates, table edge, cutlery positions).
   Author in cm × a fixed px/cm scale (`examples/table_space.py` uses 6 px/cm) so a plate drawn at
   (70, 22) cm lands on the plate no matter which projector is used.
3. **Projector space**: output pixels. A 3x3 **homography** maps physical → projector for any flat
   surface; measure it by moving a crosshair onto 4 known points (corners) or by structured light.

## Calibration options, from quickest to most accurate
- **4-point corner pin** by hand (`templates/cornerpin.html`, drag or nudge with arrow keys).
  Exact for a flat rectangular surface; error is only your clicking accuracy.
- **Many-point fit**: click more than 4 known points and fit with least squares / RANSAC
  (`pmlib.homography`, `pmlib.ransac_homography`) to average out clicking error.
- **Structured light (Gray code)**: project bit-plane stripes and their inverses, decode every camera
  pixel to a projector pixel, fit. OpenCV's `structured_light` module does the same thing with
  `GrayCodePattern`; `examples/graycode_calibrate.py` is a dependency-free version you can read.
  Needs a camera whose pixels are smaller on the surface than the projector's, or the finest bit
  planes blur out (you see that as the moiré gaps in the decoded maps in the gallery).
- **Non-flat objects** (food domes, sculpture): a homography is not enough. Use a mesh warp
  (grid of control points with bilinear or Bezier interpolation; `examples/mesh_warp.py` builds one
  inside four perspective corners and measures Linear vs Bezier on a curved band) or 3D mapping (a 3D model of the
  object rendered from a virtual camera that matches the projector's position and lens).

## Multiple projectors
- **Edge blending**: overlap the images (often 10 to 25 %) and multiply each projector's output by a
  ramp so the overlap is not twice as bright. Paul Bourke's ramp: f(x) = a(2x)^p for x < 0.5,
  1 − (1 − a)(2(1 − x))^p otherwise, with a = 0.5 and p ≈ 2, then apply gamma compensation
  f^(1/γ) because projectors are not linear. `examples/edge_blend.py` checks that the two ramps sum
  to 1 in linear light, and shows that a naive linear ramp dips to about 44 % brightness (γ = 2.2).
- **Black level**: projectors never output true black, so overlaps are brighter in dark scenes.
  Raise the black level outside the overlap to match, or design content that is rarely pure black.
- Match projector models and lamp age; colour differences show more than geometry errors.

## Content for tables (the "Le Petit Chef" style)
- Per Panasonic's case study, Le Petit Chef used Panasonic PT-VZ570 LCD projectors (4,800 lm,
  10,000:1 contrast, 1920×1200), with the concept by Skullmapping (Antoon Verbeeck, Filip Sterckx).
  Animation was acted out with motion capture and one video took about four to five weeks. The 3D
  effect is described as "a long distorted image from the right point of view" (anamorphic).
  Projector count per table, mounting and playback software are not stated there.
- **Anamorphic** (forced-perspective) content: render the 3D scene from the diner's eye point, then
  project it onto the table plane. A figure standing on the table is drawn stretched away from the
  viewer. In practice: put a virtual camera at the seated eye position, render, then use the
  homography from table plane → projector to place it.
- Leave plate, glass and hand zones dark or low-detail when guests are expected to touch them;
  keep important action inside the plate rings where it is not covered by arms.
- Keep a black safety border and a test pattern toggle in every show file.
