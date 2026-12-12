# OpenCV recipes for installations (Python, cv2 4.x/5.x)

All numbers below come from `scripts/verify.sh` runs on synthetic video with ground truth unless marked.

## Capture
```python
cap = cv2.VideoCapture(0)                      # or a file / RTSP URL / GStreamer pipeline
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640); cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 360)
ok, frame = cap.read()                         # BGR uint8; ok False -> camera lost, reopen
```
- Lock exposure/white balance/gain on the camera (vendor tool or `CAP_PROP_AUTO_EXPOSURE`) - auto exposure
  changes the whole image when a visitor walks in and every background model sees "motion" everywhere.
- Process small (320-640 px wide) and blur (`GaussianBlur 5x5`) before differencing to kill sensor noise.

## Frame differencing (motion energy)
```python
g = cv2.GaussianBlur(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (5, 5), 0)
diff = cv2.absdiff(g, prev); prev = g
energy = (diff > 25).mean()                    # fraction of moving pixels, 0..1
```
Cheap, no learning, only sees *change* (a still person vanishes). Verified: empty room 0.00000 vs moving
visitor 0.00119 (fraction; small disc in a 640x360 frame) - normalise per site by a running 98th percentile.

## Background subtraction (presence + blobs)
```python
bg = cv2.createBackgroundSubtractorMOG2(history=300, varThreshold=32, detectShadows=True)
fg = bg.apply(frame, learningRate=0.1 if warming_up else -1)   # -1 = automatic (1/history)
fg = cv2.threshold(fg, 200, 255, cv2.THRESH_BINARY)[1]         # shadows are 127 -> dropped
fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, k3); fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, k7)
n, labels, stats, cents = cv2.connectedComponentsWithStats(fg)
```
- Defaults: MOG2(history=500, varThreshold=16, detectShadows=True); KNN(history=500, dist2Threshold=400,
  detectShadows=True). varThreshold 16 is noisy on cheap webcams; 25-50 is typical.
- Learn the empty room first (fast learning rate for ~1 s), then the default rate. A visitor who stands
  still for `history` frames is absorbed into the background - lower the learning rate (e.g. 0.001) or
  `learningRate=0` while someone is present, and re-learn when the room is empty.
- Verified (`track_blobs.py`, textured background, noise sigma 6, +-4 % flicker, 26 px disc):
  detection 1.000, 0 false-positive frames, centroid error mean 0.18 px, p95 0.33 px, max 1.82 px.

## Blob tracking across frames (multiple people)
1. Per frame: components with area >= min area; centroid from `cv2.moments` or `stats`.
2. Match to existing tracks by nearest centroid (Hungarian / greedy with a max distance, e.g. 0.1 x width).
3. Unmatched detection -> new ID after 3 consecutive frames; unmatched track -> keep for ~0.5 s
   (occlusion), then drop. Send "enter"/"leave" events, not just positions.
4. Smooth each track with its own One Euro filter.

## Smoothing: One Euro filter
Adaptive low-pass: cutoff = `mincutoff + beta * |speed|`. Tune: set beta = 0, lower `mincutoff` until rest
jitter is acceptable (~1 Hz), then raise beta until fast moves stop lagging (start 0.001-0.01 for pixel
units, ~0.5 for 0..1 units). Verified (`smoothing_test.py`, noise sigma 3 px, rest/move/rest):

| filter | RMSE at rest | RMSE moving |
|---|---|---|
| raw | 2.72 | 2.48 |
| EMA a=0.5 | 1.51 | 4.71 |
| EMA a=0.095 (as smooth as 1-euro at rest) | 1.61 | 38.30 |
| One Euro (1.0 Hz, beta 0.05) | 1.15 | 2.75 |

On the tracker's Lissajous path, One Euro (1.0, 0.05) costs ~2.9 px mean lag versus 0.18 px raw error -
smoothing is a trade, not free accuracy. Smooth for *display*, trigger events from raw + hysteresis.

## Dense optical flow (direction of motion, crowd flow, "wind")
```python
flow = cv2.calcOpticalFlowFarneback(prev_gray, gray, None, 0.5, 3, 15, 3, 5, 1.2, 0)
# args: pyr_scale, levels, winsize, iterations, poly_n, poly_sigma, flags; flow[...,0]=dx, [...,1]=dy (px/frame)
mag, ang = cv2.cartToPolar(flow[..., 0], flow[..., 1])
```
Verified: patch moved (3, -2) px -> median flow (2.999, -2.000); (-1.3, 0.7) -> error 0.003 px; static
background median |flow| 0.028 px. Average flow over a coarse grid (e.g. 16x9 cells) and send that, not
the full field. Farneback at 640x360 is ~10-30 ms on a laptop CPU (unmeasured here) - downscale for 60 fps.
Sparse alternative: `goodFeaturesToTrack` + `calcOpticalFlowPyrLK`.

## Camera -> projector mapping (homography)
Interaction on a projected floor/wall needs camera pixels in projector pixels.
1. Project a grid of dots (>= 4, better 16+), detect them in the camera (threshold + centroids, or
   `findChessboardCorners` on a projected chessboard).
2. `H, _ = cv2.findHomography(cam_pts, proj_pts, 0)` (least squares). With `cv2.RANSAC`, the reprojection
   threshold is in *destination* (projector) pixels - with a 4.5x scale a 3 px threshold rejects good points.
3. Per frame map blob centroids: `cv2.perspectiveTransform(pts.reshape(-1,1,2), H)`; for whole images
   `cv2.warpPerspective(frame, H, (proj_w, proj_h))`.
Verified (`homography.py`, 640x480 camera, 1920x1080 projector, keystoned, 0.7 px detection noise, 4x4 grid):
mean error 1.59 projector px (max 4.31) on 200 test points; one camera pixel = 4.48 projector pixels, so
camera resolution caps precision. A homography is exact only for a *plane*; lens distortion needs
`cv2.calibrateCamera` + `undistort` first. Warping the projected content itself: see the projection-mapping skill.

## Lighting & cameras (practical, not measured here)
- Projection changes what an RGB camera sees -> feedback loops. Use an IR-pass filter on the camera plus
  850 nm IR floodlights; projector light (visible) disappears from the image.
- Prefer global-shutter or at least fixed-exposure cameras; avoid 50/60 Hz flicker by matching exposure to
  mains (1/50 or 1/60 s multiples).
- Mount overhead for crowds (no occlusion), frontal for gestures.
