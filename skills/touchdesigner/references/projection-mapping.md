# Projection mapping in TouchDesigner (practical, table-show oriented)

Tools Derivative ships (Palette, folder "Mapping"; see the Projection Mapping docs page):
| Tool | What it does | Use on a table show for |
|---|---|---|
| **Corner Pin TOP** (operator) | 4-point extract (`extractp1..4`) and pin (`pinp1..4`, x/y sub-params `pinp11`, `pinp12`, ...) | last 2D keystone trim of the whole raster |
| **Stoner** (palette) | interactive keystone (4 corners) + bezier/linear grid warp; outputs the warped image and a displacement map for the Remap TOP; stores its data in the COMP named in its `Project` parameter | warping the raster onto a flat or slightly curved table; bake the map, remove Stoner, keep Remap TOP for performance |
| **Kantan Mapper** (palette, "Kantan Mapper 2") | draw quads/freeform (bezier) shapes in the projector view, assign a TOP per shape, mask, softedge; output via its own Window COMP ("Open Kantan Window" / Toggle Output) | per-plate / per-object masks and content regions |
| **Kantan UV Helper** (palette) | uses Kantan's UV-map output so Kantan leaves the render chain | finished show: mapping as a lookup, cheaper |
| **camSchnappr** (palette) | calibrates a Camera COMP to the physical scene from a 3D model: align >= 6 points in the projector output; OpenCV `calibrateCamera` solves intrinsics/extrinsics; result stored as two Table DATs in the camera; reports reprojection error | objects with known 3D shape (centrepiece, cloche, cake, the table edge itself); also auto-blends several projectors |
| **projectorBlend** (palette) | NxM projector array edge blending (overlap px, blend, gamma, luminance, per-side control) based on Paul Bourke's method | long tables with 2+ projectors in a row |
| **sweetSpot** (palette) | trompe-l'oeil: render from viewer position, reproject (can pair with camSchnappr) | anamorphic tricks seen from one seat; not needed for top-down plates |
| **kinectCalibration** (palette) | Kinect-to-projector calibration with checkerboards | interactive tables with depth sensing |
| **Scalable Display TOP**, VIOSO import | load auto-calibration from those vendors' software | large multi-projector installs |

## Table show workflow ("Le Petit Chef" style: top-down onto a dining table)
1. **Physical first.** Projector above the table, lens axis as close to perpendicular as the
   rig allows. Turn off projector keystone/warp (camSchnappr requires digital transforms
   reset; it is also good practice for every method). Use lens shift, not keystone.
   Throw: image width = throw distance / throw ratio. Example: ceiling 2.4 m, table top
   0.75 m -> ~1.65 m distance; to cover 1.8 m of table width you need throw ratio
   <= 1.65 / 1.8 ≈ 0.92 (short-throw lens). Leave margin for the mount.
2. **Output raster.** One Window COMP, borders off, size = projector native resolution
   (or the spanned resolution for several projectors), placed on the projector display
   (`justifyoffsetto='specifydisplay'`, `display=<index>`). One window for all outputs
   performs better than several; arrange displays in the GPU control panel to match.
   Use Perform mode for the show (Window COMP `performance` / `setperform`).
3. **Content space vs projector space.** Author content in *table space*: a canvas with the
   table's aspect ratio (e.g. 1 px = 1 mm, 1800x900 for a 1.8 x 0.9 m table). Keep seat/plate
   positions in a Table DAT (seat, x_mm, y_mm, diameter_mm) and drive per-plate content from
   it (instancing or Replicator COMP). Map table space -> projector space once at the end with
   Stoner (grid warp) or a camSchnappr-calibrated camera rendering a table-sized rectangle.
   Re-alignment on site then never touches the content.
4. **Masks.** Kill spill off the table edge and onto guests: a soft-edged table mask
   (`examples/shaders/table_mask.frag`), plus Kantan shapes for plates, glasses, centrepiece.
   Black outside the mask; projector black level still glows — accept it or use a darker cloth.
5. **3D objects** (food domes, sculpted props): model them (even a rough SOP/POP), calibrate
   with camSchnappr, render the content onto the model from the calibrated camera, composite
   into the raster.
6. **Multiple projectors** (long table): split the table-space canvas per projector with
   overlap, run projectorBlend (or camSchnappr auto-blend), place each projector's image into
   the spanned raster with Over/Composite translate, one Window COMP over the whole raster.
7. **Show control.** Cue list as a Table DAT (cue, start_s, scene) + a Timer CHOP or the
   timeline; audio from Audio File In CHOP so picture and sound share one clock; external
   triggers (waiter's tablet, lighting desk) via OSC In DAT. Make every scene resettable.
8. **Unattended start.** Execute DAT `onStart()` opens the window / sets perform mode, or set
   `project.performOnStart`; disable OS sleep and notifications; test a cold boot.
9. **Alignment aids.** Keep a grid test pattern (`examples/shaders/table_grid.frag`) and a
   per-seat circle overlay one toggle away; re-check alignment after the projector warms up
   (thermal drift) and after any bump of the rig.

`examples/build_projection_output.py` builds steps 2–4 (test grid -> content select ->
table mask -> Corner Pin trim -> Null -> Window COMP, plus a Perform CHOP) and can optionally
load the Kantan/Stoner .tox files from `app.paletteFolder` (searched by file name; the exact
palette file layout is not documented, so it falls back to telling you to drag them from
Palette > Mapping).

## Palette components and scripting
Kantan Mapper, Stoner and camSchnappr are interactive tools: you align them by hand in their
own windows. Their internal data lives inside the component (Stoner: in the COMP set in its
`Project` parameter; camSchnappr: Table DATs in the target Camera COMP). An agent can place
and wire them, but should not try to "compute" an alignment; ask the human to align, then
save the .toe / externalise the data COMP so it is versioned.

## Gotchas
- Projector EDID may report a resolution other than native; force native in the OS/GPU.
- VSync on, one GPU driving all projectors; mixed refresh rates cause tearing.
- Kantan Mapper doc page (last edited 2021) is inconsistent about its palette folder
  (Mapping vs Tools); look in both.
- Corner Pin is linear (projective); it cannot fix lens distortion or curved surfaces — use
  Stoner grid warp or camSchnappr.
