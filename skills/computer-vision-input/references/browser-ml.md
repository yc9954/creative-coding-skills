# Browser ML: webcam, MediaPipe Tasks Vision, ml5.js

Versions checked (npm, 2026-12): `@mediapipe/tasks-vision` 1.4.0, `ml5` 1.5.1, `p5` 2.x.
API names below were grepped from the published packages (`verify.sh` step 9 with `API_CHECK=1`);
runtime behaviour was NOT exercised (no browser/webcam here).

## Webcam (getUserMedia)
```js
const stream = await navigator.mediaDevices.getUserMedia({
  video: { width: { ideal: 1280 }, height: { ideal: 720 }, frameRate: { ideal: 30 }, facingMode: 'user' },
  audio: false });
video.srcObject = stream; video.playsInline = true; video.muted = true; await video.play();
```
- Secure context only (HTTPS or `localhost`). Errors: `NotAllowedError` (user/policy denied),
  `NotFoundError` (no camera), `OverconstrainedError` (impossible `exact` constraint). Use `ideal`, not `exact`.
- Pick a device: `navigator.mediaDevices.enumerateDevices()` -> `{ video: { deviceId: { exact: id } } }`.
  Labels are empty until permission has been granted once.
- Stop the camera: `stream.getTracks().forEach(t => t.stop())` (the LED goes off; do this when idle).
- Process at low resolution: draw the video into a 160x120 / 320x240 canvas and read `getImageData`
  (`willReadFrequently: true` on the 2D context). Motion/blob work rarely needs more.
- Mirror for the viewer only (`ctx.scale(-1,1)`); keep analysis coordinates un-mirrored, or mirror once and
  remember to flip `x -> 1 - x` everywhere downstream.

## MediaPipe Tasks Vision (Google)
```js
import { FilesetResolver, HandLandmarker, DrawingUtils } from
  'https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@1.4.0/vision_bundle.mjs';
const vision = await FilesetResolver.forVisionTasks(
  'https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@1.4.0/wasm');
const hands = await HandLandmarker.createFromOptions(vision, {
  baseOptions: { modelAssetPath: 'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task',
                 delegate: 'GPU' },          // 'CPU' fallback
  runningMode: 'VIDEO', numHands: 2 });
let lastT = -1;
function loop() {
  if (video.currentTime !== lastT) {            // only new frames
    lastT = video.currentTime;
    const r = hands.detectForVideo(video, performance.now());   // timestamps must increase
    // r.landmarks[h][i] = {x,y,z} normalised 0..1 image coords; r.worldLandmarks in metres;
    // r.handedness[h][0].categoryName = 'Left'|'Right'
  }
  requestAnimationFrame(loop);
}
```
Tasks (same pattern, `<Task>.createFromOptions`): `HandLandmarker` (21 points/hand), `PoseLandmarker`
(33 points, `numPoses`, `outputSegmentationMasks`), `FaceLandmarker` (478 points, `outputFaceBlendshapes`
for 52 expression weights), `GestureRecognizer` (7 canned gestures + hand landmarks), `HolisticLandmarker`,
`ImageSegmenter` (person/selfie masks), `ObjectDetector`.

Model files (from the package README; float16 variants):
- pose: `.../pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task` (also `_full`, `_heavy`)
- face: `.../face_landmarker/face_landmarker/float16/1/face_landmarker.task`
- gesture: `.../gesture_recognizer/gesture_recognizer/float16/1/gesture_recognizer.task`
  (all under `https://storage.googleapis.com/mediapipe-models/`). Self-host `.task` + `wasm/` for offline shows.

Hand landmark indices: 0 wrist; thumb 1-4 (4 tip); index 5-8 (8 tip); middle 9-12; ring 13-16; pinky 17-20.
Pose (BlazePose 33): 0 nose, 11/12 shoulders, 13/14 elbows, 15/16 wrists, 23/24 hips, 25/26 knees,
27/28 ankles (odd = subject's left). Drawing: `new DrawingUtils(ctx).drawConnectors(lm, HandLandmarker.HAND_CONNECTIONS)`,
`.drawLandmarks(lm)`; `PoseLandmarker.POSE_CONNECTIONS`.

Gotchas
- `handedness` assumes a mirrored (selfie) image; on an un-mirrored camera Left/Right are swapped. The
  old field `handednesses` is deprecated.
- `runningMode: 'IMAGE'` uses `detect(img)`; `'VIDEO'` needs `detectForVideo(frame, ms)` with strictly
  increasing timestamps - calling it twice for the same frame wastes time and can throw.
- Normalised coords: multiply by the *drawn* canvas size, not the video's intrinsic size, if they differ.
- Scale-free gestures: divide distances by a hand size (wrist 0 -> middle MCP 9). Pinch ~ `d(4,8)/d(0,9) < 0.35`.
- GPU delegate may fail on some machines/browsers -> catch and retry with `'CPU'`.
- Landmarks jitter by 1-3 px at rest: smooth with One Euro (`motion.js` `OneEuro`), not a plain EMA.

## ml5.js 1.x (friendly wrapper, p5-oriented)
CDN `https://unpkg.com/ml5@1/dist/ml5.js`. Models: `ml5.handPose`, `ml5.bodyPose` (`'MoveNet'` 17 keypoints
or `'BlazePose'` 33), `ml5.faceMesh`, `ml5.bodySegmentation`, plus classifiers.
```js
// p5.js 2.x: constructors return promises -> await in async setup
let video, handPose, hands = [];
async function setup() {
  createCanvas(640, 480);
  video = createCapture(VIDEO, { flipped: true }); video.size(640, 480); video.hide();
  handPose = await ml5.handPose({ maxHands: 2, flipped: true });
  handPose.detectStart(video, r => { hands = r; });
}
```
- p5.js 1.x: create the model in `preload()` instead (ml5 registers with preload).
- handPose options: `maxHands` (default 2), `runtime: 'tfjs'|'mediapipe'` (default tfjs),
  `modelType: 'lite'|'full'`, `flipped` (alias of `flipHorizontal`).
- Results: `hand.keypoints[i] = {x, y, name}` in pixels, `keypoints3D`, `handedness`, `confidence`
  (renamed from `score` in 1.x), named parts e.g. `hand.index_finger_tip.x`.
- `detectStop()` to pause; `getConnections()` for skeleton lines.
- Uses TensorFlow.js; first inference compiles shaders (1-3 s stall) - warm up before the audience arrives.

## Choosing
| Need | Use |
|---|---|
| Presence / motion / "someone walked by" | frame differencing or MOG2 (`motion.js`, `track_blobs.py`) - cheap, robust, no model |
| Fingers, pinch, hand pose | MediaPipe HandLandmarker (or ml5 handPose in p5) |
| Full body skeleton, dancing | PoseLandmarker / ml5 bodyPose BlazePose; depth camera for >1-2 people or darkness |
| Silhouette mask | ImageSegmenter / ml5 bodySegmentation, or depth threshold |
| Many people, crowd flow | overhead camera + background subtraction + optical flow |
| Dark rooms, projection on bodies | IR camera + IR illuminator (projector light doesn't change the IR image) or depth camera |
