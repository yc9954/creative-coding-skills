# Tools you will meet (names and what they are for; check each tool's docs before relying on details)

| Need | Code route (in this repo) | Typical tools |
|---|---|---|
| Corner pin / keystone | `templates/cornerpin.html`, `pmlib.homography` | MadMapper, Resolume Arena (Advanced Output), TouchDesigner (Stoner / Kantan Mapper) |
| Edge blend | `pmlib.blend_weights`, `templates/edge_blend.frag` | TouchDesigner projectorBlend palette component, Resolume Arena, MadMapper |
| Structured-light calibration | `examples/graycode_calibrate.py` | OpenCV `structured_light` (GrayCodePattern), TouchDesigner camSchnappr (3D) |
| Show playback | export frames → `export-and-delivery` skill | Resolume, Millumin, MadMapper, TouchDesigner, a browser in kiosk mode |
| Real-time interaction | `computer-vision-input`, `audio-reactive` skills | TouchDesigner, openFrameworks, Notch |

Only the TouchDesigner projectorBlend page and the OpenCV Gray code tutorial were read for this
skill (see sources.md); the other product names are listed so you know where a client file may come
from, not as verified feature claims. For TouchDesigner networks see the `touchdesigner` skill.
