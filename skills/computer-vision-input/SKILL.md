---
name: computer-vision-input
description: Turns cameras into input for interactive art and installations - webcam capture (getUserMedia), hand / pose / face tracking with MediaPipe Tasks Vision and ml5.js (p5.js 2.x), frame differencing and motion energy, OpenCV background subtraction (MOG2) and blob tracking with One Euro smoothing, Farneback optical flow, camera-to-projector homography, depth cameras (Kinect, Azure Kinect / Orbbec Femto, RealSense, OAK-D), Leap Motion / Ultraleap hand data (LeapC hands, digits and bones, pinch and grab, InteractionBox mapping) and sending the data over OSC / WebSocket to TouchDesigner, p5.js, Max or SuperCollider, plus privacy guidance for public spaces. Use when the user says "webcam", "camera input", "hand tracking", "pose tracking", "body tracking", "MediaPipe", "ml5", "Kinect", "Leap Motion", "Ultraleap", "립모션", "depth camera", "motion detection", "blob tracking", "optical flow", "interactive installation", "slit-scan", "time displacement", "seam carving", "content-aware resize", "liquid rescale", "심 카빙", "line drawing", "coherent line drawing", "FDoG", "edge tangent flow", "선화", "Poisson image editing", "seamless cloning", "gradient-domain blending", "mixed gradients", "seamless tile", "자연스러운 합성", "rolling shutter effect", "photo finish", "슬릿 스캔", "타임 디스플레이스먼트", "people counting", "touch floor", "인터랙티브", "웹캠", "손 인식", "모션 인식", "키넥트", "인터랙티브 설치".
---

# Computer vision as input

## When to use
- A sketch, projection or installation should react to people: presence, position, motion, hands, body pose.
- Not for making visuals from sound -> audio-reactive skill. Warping projected content onto surfaces ->
  projection-mapping skill (this skill only maps *camera* coordinates into projector space).

## Quick start
Browser, no install (serve over `localhost` - the camera needs a secure context):
```bash
cp examples/motion.js examples/webcam-motion.html examples/mediapipe-hands.html examples/package.json ./
python3 -m http.server 8000   # open http://localhost:8000/mediapipe-hands.html (pinch + smoothed fingertip)
```
p5.js 2.x + ml5: `examples/ml5-handpose-sketch.js` (`await ml5.handPose()` in `async setup`).
Python / OpenCV (camera or file), sending OSC to TouchDesigner on UDP 7000:
```bash
python3 examples/track_blobs.py --camera 0 out/          # MOG2 blobs + One Euro + motion energy -> out/track.csv
python3 examples/osc_send.py out/track.csv --port 7000   # /blob/present, /blob/xy (0..1), /motion
```

## Workflow
1. **Pick the cheapest signal that works** (`references/browser-ml.md` "Choosing"): motion energy ->
   background-subtraction blobs -> optical flow -> hand/pose landmarks -> depth camera.
2. **Fix the camera**: lock exposure / white balance / focus; mount (overhead for crowds, frontal for
   gestures); IR camera + IR light if projection hits the people.
3. **Process small** (160-640 px wide), blur, then detect. Learn the empty scene first.
4. **Track and smooth**: IDs by nearest-centroid matching, One Euro filter per point; trigger events from
   raw values with hysteresis, draw smoothed values.
5. **Map coordinates**: normalise to 0..1; camera -> projector with a homography if interaction is on a
   projected surface.
6. **Send** over OSC (UDP) or WebSocket; receivers fade out when data stops.
7. **Test on site** at show lighting, with many people, for hours (background drift, heat, USB dropouts).

## Core patterns
Motion energy + centroid in the browser (`examples/motion.js`):
```js
import { MotionDetector, OneEuro } from './motion.js';
const md = new MotionDetector({ width: 160, height: 120, threshold: 30 });
const fx = new OneEuro(30, 1.0, 0.5), fy = new OneEuro(30, 1.0, 0.5);
ctx.drawImage(video, 0, 0, 160, 120);
const m = md.update(ctx.getImageData(0, 0, 160, 120).data);   // {energy, cx, cy, box} in 0..1
if (m.energy > 0.002) { x = fx.filter(m.cx); y = fy.filter(m.cy); }
```
MediaPipe hands (`examples/mediapipe-hands.html`): `HandLandmarker.createFromOptions(vision, {baseOptions:
{modelAssetPath, delegate:'GPU'}, runningMode:'VIDEO', numHands:2})`, call `detectForVideo(video,
performance.now())` only when `video.currentTime` changed; 21 normalised landmarks per hand; pinch =
`dist(4,8) / dist(0,9) < 0.35`.
OpenCV blobs (`examples/track_blobs.py`): `createBackgroundSubtractorMOG2(300, 32, True)`, fast learning
during warm-up, `threshold 200` to drop shadows (127), open/close, `connectedComponentsWithStats`, largest
blob >= min area, One Euro (1 Hz, beta 0.05).
Flow: `calcOpticalFlowFarneback(prev, next, None, 0.5, 3, 15, 3, 5, 1.2, 0)`, average per grid cell.
Slit-scan / time displacement (`examples/slit_scan.py`): keep the clip as an x-y-t stack; a strip photo is
`frames[:, :, x0]` laid side by side (time runs along x); a delay map D gives `out(y, x) =
frames[t - D(y, x)](y, x)` (D = k * y is a rolling shutter, D = k * radius rings of time). Live: a ring buffer
of `max(D) + 2` frames (`SlitScanner`), blend the two nearest frames for fractional delays.
Seam carving (`examples/seam_carving.py`): resize by removing the cheapest 8-connected seams found by dynamic
programming, `M(i, j) = cost(i, j) + min` of the three pixels above; forward energy charges the edges a removal
creates, enlarging duplicates the first k seams, a negative-energy mask removes an object (`references/seam-carving.md`).
Coherent line drawing (`examples/fdog.py`, Kang, Lee and Chui 2007): an edge tangent flow (Sobel gradient turned
90 deg, smoothed 3 times over radius 5 with magnitude, direction and sign weights) steers a flow-based DoG: a 1D DoG
across the flow (sigma_c 1, rho 0.99), summed along the streamline with a Gaussian (sigma_m 3), black where H < 0 and
1 + tanh(H) < tau (0.5). Iterating lays the last lines over the input and runs FDoG again on the same flow.
Poisson image editing (`examples/poisson_editing.py`, Perez, Gangnet and Blake 2003): inside a mask, keep the
source's gradients and match the destination on the outline: for each pixel `4 f_p - sum(f_q inside) = sum(f*_q on
the outline) + sum(v_pq)`, with `v_pq = g_p - g_q` (seamless cloning) or the larger of the source and destination
differences (mixed gradients, for ink or holes). One scalar solve per channel; plain conjugate gradients on the masked
Laplacian converge in a few hundred iterations. Seamless tiles: put the averages of opposite borders on the outline.
Camera -> projector: `cv2.findHomography(cam_pts, proj_pts, 0)` then `perspectiveTransform`
(`examples/homography.py`; JS `applyHomography` in `motion.js`).

- **Leap Motion / Ultraleap hand data**: `examples/leap_style/leapmodel.py` builds frames shaped like LeapC's
  `LEAP_HAND` (id, type, visible_time in us, pinch_distance, pinch_strength, grab_angle, grab_strength,
  digits[5] thumb..pinky, each with bones[4] metacarpal..distal and is_extended) from a synthetic hand, keeps
  ids the documented way (new id after the hand is lost), maps palm positions through an InteractionBox
  (`normalize_point`, then `appX = nx*W`, `appY = (1-ny)*H`) and turns pinch strength into start/end events
  with hysteresis. Write the piece against these fields, test it here, then swap in real frames from LeapC's
  `LeapPollConnection` loop or an engine plugin. Units are mm from the top centre of the device,
  right-handed, +y up, +z toward the user.

## Gotchas
- FDoG's tanh threshold assumes 8-bit intensities: on 0..1 images H is a few hundredths, 1 + tanh(H) never drops
  below tau and nothing is drawn (scale by 255). Sample the tangent flow nearest, not bilinear: neighbours can hold t
  and -t, which cancel when blended (specks on the test disc went from 110 to 23). On a weak edge (contrast 0.06,
  twice the noise) both FDoG and isotropic DoG find only about a quarter of it; FDoG's gain is far fewer specks (55
  vs 652) and fewer pieces (28 vs 65) at the same coverage, not more edge.
- Leap/Ultraleap: the thumb's metacarpal is a zero-length bone (both joints at one point, width 0), so
  code that normalizes every bone direction divides by zero on it. pinch_strength counts the thumb against
  ANY finger, while pinch_distance is thumb to index only: a thumb on the middle fingertip gives strength 1
  and 21 mm in our model. A hand that leaves and comes back gets a new id, so key per-hand state by id and
  drop it on loss. The InteractionBox can change every frame; reuse one box for stable normalized
  coordinates, and flip z for a left-handed engine.
- Auto exposure / white balance turns every entrance into whole-frame "motion" - lock them.
- MOG2 absorbs people who stand still (after ~`history` frames) - lower the learning rate while occupied.
- MediaPipe `handedness` assumes a mirrored selfie image; Left/Right swap on an un-mirrored camera.
- Mirror once, in one place; keep analysis coordinates consistent (`x -> 1 - x` bugs are the most common).
- `detectForVideo` timestamps must strictly increase; don't run it twice on the same frame.
- Smoothing adds lag (measured ~2.9 px mean on a fast path vs 0.18 px raw) - smooth for display only.
- `cv2.RANSAC` threshold in `findHomography` is in projector pixels; camera resolution limits mapping
  precision (1 camera px = 4.5 projector px in the test setup).
- Projectors and RGB cameras form feedback loops; use IR, or sample the camera between projected frames.
- ml5 / TF.js first inference stalls 1-3 s; warm up before the show. Stop camera tracks when idle.
- Browsers can't send UDP: use a WebSocket or the osc-js bridge (`examples/osc_bridge_test.cjs`).
- Slit-scan: in a strip photo anything moving toward the slit's time axis reads front first, so right-movers
  come out mirrored, and width is width / speed (a still pole becomes a streak). Rounding fractional delays
  leaves seams (row-to-row jump 24.9 vs 9.2 blended); a radial map needs a buffer of max delay + 2 frames.
- Seam carving: forward energy keeps lines unbroken (4 pieces vs 5 with backward energy) but sees nothing to protect
  inside a flat-coloured object (a flat disc squashed to 0.79); add a protect mask. Replicate the edge pixels: with the
  exact zero cost on edge columns carving becomes cropping. Enlarge with k distinct seams, not one seam k times.
- Poisson cloning changes the source's colours, not just its edges: the clone only keeps gradients, so a yellow
  emblem on a green card cloned onto sky and bricks came out pink (mean RGB 0.53 0.53 0.30 -> 0.88 0.49 0.63). Keep the
  mask tight around the object, or use mixed gradients. Plain cloning also wipes destination texture inside the mask
  (mortar edges kept 1% vs 99% with mixed gradients). The mask must not touch the image border here (np.roll wraps).
- Azure Kinect DK is discontinued; Orbbec Femto Bolt is the usual replacement but its K4A wrapper is not drop-in.
- Privacy: process on-device, store no frames, put up a sign; face *recognition* or recording needs consent
  and legal review (`references/networking-and-privacy.md`).

## Where to look next
- `references/browser-ml.md` - getUserMedia, MediaPipe tasks/models/landmark indices, ml5 1.x with p5 2.x, choosing a method.
- `references/opencv-recipes.md` - differencing, MOG2/KNN, multi-blob IDs, One Euro tuning table, flow, homography, lighting.
- `references/depth-and-hardware.md` - Kinect / Femto / RealSense / OAK-D / ZED status, depth patterns, TouchDesigner TOPs.
- `references/networking-and-privacy.md` - OSC/WebSocket message design, TD/Max/Pd/SC receivers, osc-js bridge, privacy.
- `references/slit-scan.md` - strip photos, delay maps, rolling shutter, streaming buffer, notable works.
- `references/seam-carving.md` - backward and forward energy, enlarging, object removal, what the checks measured.
- `references/sources.md` - URLs and packages read.
- Examples: `make_synthetic_video.py` (ground-truth clip), `track_blobs.py`, `smoothing_test.py`,
  `optical_flow.py`, `homography.py`, `slit_scan.py`, `seam_carving.py`, `osc_send.py`, `motion.js` + `test_motion_node.mjs`,
  `osc_bridge_test.cjs`, `webcam-motion.html`, `mediapipe-hands.html`, `ml5-handpose-sketch.js`,
  `leap_style/leapmodel.py`.

## Verification status
Command run: `API_CHECK=1 bash skills/computer-vision-input/scripts/verify.sh gallery/computer-vision-input`
(Python 3 + numpy + opencv-python-headless 5.x + Pillow, Node 22, Linux, network for npm; no webcam, no
browser). All checks passed:
- Synthetic 640x360 clip (textured background, noise sigma 6, +-4 % flicker, 30 empty frames, then a 26 px
  disc on a Lissajous path): MOG2 tracker detection rate 1.000, 0 false-positive frames, centroid error
  mean 0.18 px / p95 0.33 / max 1.82; One Euro output mean error 2.91 px (lag); motion energy empty
  0.00000 vs visitor 0.00119.
- Smoothing (noise sigma 3 px) RMSE rest/moving: raw 2.72/2.48, EMA 0.5 1.51/4.71, EMA 0.095 1.61/38.30,
  One Euro 1.15/2.75.
- Farneback: (3, -2) px -> (2.999, -2.000), error 0.001 px; (-1.3, 0.7) -> error 0.003 px; background 0.028 px.
- Homography (16 points, 0.7 px noise, 640x480 -> 1920x1080): mean 1.59 / max 4.31 projector px.
- OSC encoder UDP loopback 4/4 messages; osc-js 2.4.1 bridge WebSocket -> UDP `/blob/xy 0.25 0.75` round trip.
- `motion.js` in Node: centroid error mean 0.12 px / max 2.04 px, static scene energy 0, One Euro jitter
  ratio 0.243, homography helper correct.
- `node --check` of `ml5-handpose-sketch.js`, `osc_bridge_test.cjs` and the inline modules of both HTML files;
  every MediaPipe 1.4.0 / ml5 1.5.1 API name used was found in the published packages.
- `annotated.png`, `flow.png`, `homography.png` non-blank and visually inspected.
- 2026-12-21: `examples/seam_carving.py --selftest` 10/10 in about 5 s: DP = brute force (40 grids, both energies);
  forward cost = energy of the new neighbour pairs (exact, interior seams); 60 valid seams, no pixel twice; discs
  stay round (1.00) where scaling gives 0.74-0.77; thin lines 4 pieces forward vs 5 backward; a flat disc 0.79
  forward, 1.00 backward and with a protect mask; enlarging with 48 distinct seams (longest repeated run 2 vs 34);
  object removal in 33 seams for a 34 px disc; heights by transposing; zero edge cost turns carving into cropping
  (100% edge seams). `seam_carving.png` (the path-traced room carved 35% both ways, scaled, enlarged) inspected.
  Untested: ImageMagick liquid-rescale, the transport map for both dimensions, video.
- 2026-12-22: `examples/poisson_editing.py` 10/10 in about 6 s: CG to relative residual 1e-10 (322-348 iterations,
  9841 pixels) and equal to a dense solve to 3e-16, outline jump 0.283 (paste) -> 0.031 (clone; inside pairs 0.016),
  f - g discrete-harmonic to 9e-11, added brightness, ramp and saddle removed to 2e-15, self-clone is the identity,
  mixed gradients keep 99% of mortar contrast vs 1%, seamless tiling wrap jump 0.18 -> 0, CG iterations 94 / 192 / 349
  for radius 15 / 30 / 60, channel independence; render viewed. Untested: local illumination change (log domain),
  texture flattening, multigrid, GPU, real photos.
- 2026-12-21: `examples/fdog.py --selftest` 10/10 in about 7 s: ETF median edge-angle error 20.2, 10.0, 6.1, 5.3 deg
  over passes 0-3; random sign flips give the same flow; DoG profile sums to 1 - rho; specks > 6 px off the edge at
  noise 0.03: FDoG 23 vs isotropic DoG 2383 (0.08: 3385 vs 13741); iterating takes edge coverage 99.6% -> 99.9%;
  tau orders the line count; a flat image draws nothing. `fdog.png` (input, flow hue, DoG, FDoG x3 on the path-traced
  room) inspected: FDoG walls and the light are continuous, parts of the sphere outlines are missing in both. Untested:
  the GPU version, video (flow flicker), the paper's optional blur between iterations.
- 2026-12-16: `examples/slit_scan.py --selftest` 10/10 on a synthetic scene with known motion: runner widths in
  the strip photo 24/12/6/12 columns at 1/2/4/-2 px/frame (= 24 / speed); photo-finish frames read from the strip
  equal ground truth (161, 99, 72, 85); 40 rows without runners do not change along time; every runner's front
  shows first; D = 0 and D = 17 give frame t and t - 17 exactly; a bar at 3 px/frame leans -1.500 px/row
  under D = 0.5 y; the streaming ring buffer (57 frames) matches the whole-clip version for 200 frames;
  blending fractional delays cuts the largest row jump from 24.9 to 9.2; an MJPG AVI written and read back
  with OpenCV gives the same strip within 1.24 levels; under D = 0.6 y the blade angles of a 3-blade
  propeller spread 40.4 deg instead of 3.56. `slit_scan.png` renders the same twice; `--video` was run on
  an ffmpeg test clip. Untested: a live webcam, a real rolling-shutter camera for comparison, GPU/shader versions.
- 2026-12-18: `examples/leap_style/leapmodel.py --selftest` 15/15: an open hand gives pinch 0, grab 0 and five
  extended digits; a fist gives grab_strength 1.00 and no extended finger; closing the pinch drops
  pinch_distance 89, 67, 44, 22, 0 mm while strength rises to 1; the thumb metacarpal has zero length and
  width; every bone starts where the previous one ends; digits are thumb..pinky with ids 0..4; a thumb on
  the middle fingertip gives strength 1 with the index distance at 21 mm; ids stay while visible and change
  after a 4-frame gap with visible_time restarting; InteractionBox corners map to 0 and 1, clamped and
  unclamped; the box centre lands at (400, 300) in an 800x600 app; one 0.7 threshold gives 4 pinch starts on
  a wobbling signal and 0.8/0.6 hysteresis gives 1; a left hand mirrors the right; the render is the same
  twice (`leap_hand_model.png`). The strength and grab formulas, bone lengths, box size and hysteresis
  values are our own; no Ultraleap SDK, service or controller was used.
Untested: real webcams and getUserMedia, MediaPipe and ml5 inference at runtime (API names only), GPU
delegate, depth cameras and their SDKs, a Leap Motion / Ultraleap controller with LeapC or its plugins, TouchDesigner/Max/Pd/SuperCollider receivers, the osc-js bridge
from a real browser, performance numbers, and tracking of real people (only synthetic video was scored).
