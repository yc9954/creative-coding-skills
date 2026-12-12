# Sensors, cameras and network I/O

## Cameras
**Video Device In TOP** — webcams and capture cards. Params: `driver`, `device`,
`signalformat` (capture resolution + frame rate combined). Drivers (menu names):
`directshow`, `mediafoundation` (Windows webcams), `avfoundation` (macOS), `blackmagic`,
`aja`, `deltacast`, `bluefish444`, `datapath`, `alliedvisiongige`, `ids`,
`pointgreyflycapture`, `flirspinnaker`, `ximea`. Several of these are Windows-only.
NDI has its own NDI In TOP. The TOP's `resolution`/`outputresolution` are output settings,
not capture settings.

## Depth cameras
| Device | OP | Platform | Notes |
|---|---|---|---|
| Azure Kinect, Orbbec Femto Mega / Bolt | Kinect Azure TOP (+ Kinect Azure CHOP for skeletons, Kinect Azure Select TOP for extra images) | Windows 10 (April 2018+) | images: Color, Depth (float metres), IR, Point Cloud (XYZ in RGBA float, metres), Player Index (needs CUDA GPU); "aligned" variants remap depth<->colour. Params: `active`, `library`, `sensor`, `fps`, `colorres`, `depthmode`, `image`, `remapimage`, `bodyimage`. One Kinect Azure TOP per physical camera. |
| Kinect v1 / v2 (Kinect for Windows) | Kinect TOP (+ Kinect CHOP) | Windows | v2 needs the Kinect for Windows 2.0 SDK or runtime; Xbox One Kinect is not supported per the page; Color Point Cloud is v2-only. |
| OAK-D (Luxonis) | OAK Device CHOP + OAK Select TOP/CHOP | per docs | driven by the TDOAK Python package (built on depthai) for TD 2025.33xxx+: you write `createPipeline()` in a callbacks DAT, pulse Initialize, then Start. |
| ZED | ZED TOP/CHOP | — | SDK 5.0.4 support in 2025 Official. |

Point cloud workflow: depth camera Point Cloud image (a float TOP) -> instancing source or
TOP to POP -> POPs. Calibrate camera-to-projector with the **kinectCalibration** palette
component (checkerboards; listed on the Projection Mapping page).

## Pose / hands / face without a depth camera: MediaPipe plugin
`github.com/torinmb/mediapipe-touchdesigner` (MIT). It runs MediaPipe vision tasks in an
embedded Chromium inside TD (GPU, offline, models bundled), returning results over a local
WebSocket. Supports face detection/landmarks, hands/gestures, pose, object detection, image
segmentation and classification. Install per README: download the latest `release.zip`, open
`MediaPipe TouchDesigner.toe` (components in `/toxes`), use `MediaPipe.tox` and pick the
webcam; when dragging it into your own project enable "Enable External .tox" to keep the .toe
small. Video input is limited to 720p. Output: per-model DATs (decoded by helper .toxes),
an overlay TOP, timing CHOPs, segmentation masks in a Script TOP.

## OSC (phones, TouchOSC, other software, microcontrollers)
- **OSC In CHOP**: numeric messages become channels. Params: `port`, `protocol`,
  `netaddress` (multicast), `localaddress`, `oscaddressscope` (pattern filter), `queued`.
  Address-to-channel naming: the docs only show that stripped addresses appear like `d/e`
  (`d_e` as final channel name) — inspect the channel names rather than assuming.
- **OSC In DAT**: every message as a row (use for strings and event-like messages;
  pair with a DAT Execute or the OSC In DAT callbacks).
- **OSC Out CHOP / OSC Out DAT**: send channels or messages to `address:port`.
- TouchOSC: point the app at the TD machine's IP and the OSC In port (UDP); layouts send
  addresses like `/1/fader1`. Firewall must allow the UDP port.
- Other I/O worth knowing: MIDI In/Out CHOP, Serial DAT (Arduino), DMX Out CHOP / Art-Net,
  NDI In/Out TOP, Spout/Syphon In/Out TOP, Web Server DAT and WebSocket DAT, TCP/IP DAT.

## Practical sensor hygiene
- Smooth everything (Lag/Filter CHOP) and clamp ranges (Math CHOP `fromrange`/`torange`)
  before it touches visuals.
- Put a Null CHOP at the end of every sensor chain and reference only the Null.
- Log sensor dropouts (CHOP Execute `onValueChange` or a Timer) for unattended installations.
