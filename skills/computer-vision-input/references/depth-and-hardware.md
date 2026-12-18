# Depth cameras and hardware (status as read 2026-12; nothing here was tested with hardware)

Depth cameras give a per-pixel distance image: robust in the dark and under projection, trivial
foreground masks (`near < depth < far`), and real-world units. Use one when RGB vision fails because of
lighting, projection on bodies, or the need for "how far / how high".

| Camera | Status | Depth tech / notes | Software |
|---|---|---|---|
| Kinect v2 (Xbox One) | discontinued; used units + USB adapter | ToF 512x424, ~0.5-4.5 m, skeleton via Kinect SDK 2.0 (Windows only) | TouchDesigner `Kinect TOP`/`Kinect CHOP`, libfreenect2 |
| Azure Kinect DK | discontinued by Microsoft (Oct 2023) | ToF, body tracking SDK | TouchDesigner `Kinect Azure TOP` / `Kinect Azure Select TOP` |
| Orbbec Femto Bolt / Mega | current; common Azure Kinect replacement | same depth modes as Azure Kinect | Orbbec SDK; "K4A Wrapper" eases porting Azure Kinect code but is **not drop-in** (some APIs unimplemented, e.g. some colour controls, temperature, sync differences; different power supply). TD `Orbbec TOP` / `Orbbec Select TOP` |
| Intel RealSense D400 (D435/D455/D421...) | RealSense spun out of Intel as an independent company in 2025; products continue | active stereo + IR projector, works outdoors better than ToF | librealsense / `pyrealsense2`, TD `RealSense TOP` |
| Luxonis OAK-D | current | stereo (7.5 cm baseline), on-device neural accelerator (RVC2), ideal range ~0.8-12 m, <2 % error under 4 m | DepthAI (Python/C++), TD `OAK Select TOP` |
| Stereolabs ZED | current | passive stereo, needs NVIDIA GPU for SDK | ZED SDK, TD `ZED TOP` |

## Depth patterns
- **Floor/wall touch:** capture an empty-scene depth image (median of ~60 frames) as reference; a pixel is
  "touching" when `ref - depth` is within 2-5 cm of the surface. Blob those pixels, map with a homography.
- **Presence volume:** mask `near < depth < far`, ignore pixels outside a polygon ROI, then blob as in
  `opencv-recipes.md`.
- **Height above floor** for overhead mounts: `floor_depth - depth` -> person height, crouch detection.
- Fill holes (zeros) with a median filter or morphological close before blobbing; ToF has flying pixels at edges.
- ToF cameras interfere with each other; multi-camera rigs need sync cables or different modulation settings.
- Sunlight blinds most ToF/structured-light IR; active stereo (RealSense) and passive stereo (ZED/OAK) cope better.

## Leap Motion / Ultraleap hand trackers
- A small IR stereo controller that tracks hands above it (desktop) and reports skeletal hands, not images.
  LeapC is the C API: the app pumps messages with `LeapPollConnection()` (messages drop if the queue fills),
  and tracking frames carry `LEAP_HAND`s. Engine plugins (Unity, Unreal) wrap the same data.
- Hand fields: `id` (new after loss), `type`, `visible_time` (us), `pinch_distance` (thumb to index),
  `pinch_strength` and `grab_strength` (0..1), `grab_angle`, `palm`, `digits[5]` with `bones[4]`
  (metacarpal, proximal, intermediate, distal; `prev_joint` toward the body, `next_joint` away, `width` mm),
  `is_extended`, and an `arm` bone. `confidence` is documented as unused (always 1.0).
- Space: mm from the top centre of the device, right-handed, +y up, +z toward the user. Use an
  InteractionBox to normalize into 0..1, then flip y for 2D screens and z for left-handed engines.
- Model and tests with no device: `examples/leap_style/leapmodel.py`.

## TouchDesigner device TOPs (names from docs.derivative.ca/TOP)
`Video Device In TOP` (webcams/capture cards), `NDI In TOP`, `Kinect TOP`, `Kinect Azure TOP`,
`Kinect Azure Select TOP`, `RealSense TOP`, `OAK Select TOP`, `ZED TOP`, `Orbbec TOP`, `Orbbec Select TOP`.
Typical network: depth TOP -> `Threshold TOP` -> `Blob Track TOP` (or `TOP to CHOP` for averages) ->
`Lag/Filter CHOP` -> drive parameters. Untested here.

## Webcams for installations
- Fixed focus/exposure control matters more than resolution (UVC controls via `v4l2-ctl` on Linux).
- Long USB runs: active extension cables or USB-over-Cat6; or network cameras (RTSP, NDI).
- For IR: cameras without an IR-cut filter (or with it removed) + 850 nm illuminators + IR-pass filter.
