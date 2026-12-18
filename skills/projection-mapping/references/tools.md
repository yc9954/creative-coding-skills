# Tools you will meet (names and what they are for; check each tool's docs before relying on details)

| Need | Code route (in this repo) | Typical tools |
|---|---|---|
| Corner pin / keystone | `templates/cornerpin.html`, `pmlib.homography` | MadMapper, Resolume Arena (Advanced Output), TouchDesigner (Stoner / Kantan Mapper) |
| Edge blend | `pmlib.blend_weights`, `templates/edge_blend.frag` | TouchDesigner projectorBlend palette component, Resolume Arena, MadMapper |
| Mesh warp (curved or uneven surfaces) | `examples/mesh_warp.py` | MadMapper (Perspective + warp points, Bezier checkbox, Precision), Resolume Arena (Output Transformation: perspective, Linear, Bezier) |
| Structured-light calibration | `examples/graycode_calibrate.py` | OpenCV `structured_light` (GrayCodePattern), TouchDesigner camSchnappr (3D) |
| Show playback | export frames → `export-and-delivery` skill | Resolume, Millumin, MadMapper, TouchDesigner, a browser in kiosk mode |
| Real-time interaction | `computer-vision-input`, `audio-reactive` skills | TouchDesigner, openFrameworks, Notch |

Only the TouchDesigner projectorBlend page, the OpenCV Gray code tutorial, MadMapper's mesh warping
guide and Resolume's Output Transformation article were read for this skill (see sources.md); the other product names are listed so you know where a client file may come
from, not as verified feature claims. For TouchDesigner networks see the `touchdesigner` skill.

## Lightform (scan, create, publish)

Lightform (LF1, LF2, LF2+, LFC Kit, LFX, Lightform Creator) was a projector-plus-camera product for
projected AR. The company stopped operating on 2022-08-12, so treat it as a workflow to copy, not a
tool to buy. From its own pages and the SIGGRAPH 2018 Labs paper:

1. **Scan.** A camera next to the projector watches visible structured-light patterns (about 30 s of
   patterns, 60 s of processing on the device). Each camera pixel learns which projector pixel lit it
   (dense projector-camera correspondence, method adapted from Yamazaki et al. 2011).
2. **Projector image.** The scan is resampled into the projector's own view: a photo of the scene and
   a depth map, both in projector pixels, so anything drawn on it lands on the real object with no
   corner pin. Depth comes from treating projector and camera as a stereo pair (their disparity).
3. **Create.** Vision-assisted selection (magic wand / quick select / magnetic lasso style) uses
   colour and depth to cut out objects; effects are applied to those masks. The "TRON" effect ran
   Canny edge detection on the projector image. Effects were written as Shadertoy-style GLSL.
4. **Publish** to the device, which plays without a computer.

Code route here: `examples/lightform_scan.py` runs all of it on a simulated rig (ray-cast wall, two
boxes and a ball; projector 256x160, camera 320x240, 0.35 m baseline): Gray-code capture with ambient
light, shadow and noise, decoding (`pmlib.graycode_decode`), triangulation `Z = B / (u_p - u_c)` in
normalized coordinates, scatter into projector pixels with hole filling, a flood-fill magic wand on
colour and depth steps, our own Canny (blur, Sobel, non-maximum suppression, hysteresis) on luminance
plus depth, and striped mask fills with an edge glow. It checks every stage against the ground truth
and compares against masks drawn on the camera photo and mapped with a wall-only homography (the
corner-pin way), which miss on objects that stand off the wall. For a real rig, replace `capture()`
with a camera grab of each pattern and calibrate `f`, `B` and the principal points first.
**Untested:** any Lightform device, Lightform Creator files, a physical projector and camera.
