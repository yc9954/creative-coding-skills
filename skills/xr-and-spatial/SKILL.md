---
name: xr-and-spatial
description: Builds immersive and spatial art - WebXR VR/AR in the browser with three.js and A-Frame (immersive-vr / immersive-ar sessions, hit-test placement, anchors, hand tracking and pinch), image and marker AR with MindAR and AR.js, "view in your room" with Google model-viewer, pointers to 8th Wall, Unity, visionOS and Quest, plus the format math these projects need - equirectangular 360 <-> cubemap, fisheye domemaster for planetariums and fulldome, stereo pairs from depth, red/cyan anaglyph (Dubois), VR180 side-by-side, and Web Audio spatial sound and first-order Ambisonics / VBAP for speaker rings (HRTF PannerNode, equal-power panning, distance models). Use when the user says "WebXR", "VR", "AR", "XR", "mixed reality", "hit test", "hand tracking", "A-Frame", "MindAR", "AR.js", "image tracking", "marker AR", "model-viewer", "360 video", "equirectangular", "cubemap", "skybox", "fulldome", "domemaster", "planetarium", "VR180", "stereoscopic", "anaglyph", "autostereogram", "Magic Eye", "SIRDS", "random dot stereogram", "매직아이", "spatial audio", "binaural", "ambisonics", "AmbiX", "VBAP", "웹XR", "증강현실", "가상현실", "360 영상", "돔 영상", "입체 영상".
---

# XR and spatial media

## When to use
- Art the audience views in a headset, through a phone camera, in a dome, as 360/180 video or in 3-D sound.
- General three.js scenes, materials and loaders -> threejs skill. Webcam body/hand tracking without XR
  hardware -> computer-vision-input skill. Projecting onto objects -> projection-mapping skill.
  Native Unity / openFrameworks toolchains -> native-frameworks skill.

## Quick start
Format math, headless (numpy + Pillow; OpenCV only for the stereo check):
```bash
python3 examples/equirect_cubemap.py out/ --width 2048       # equirect.png, cubemap_cross.png, cubemap_faces/
python3 examples/domemaster.py out/ --size 2048 --tilt 0     # 180 deg angular fisheye domemaster
python3 examples/stereo_anaglyph.py out/ --baseline-px 24    # stereo_sbs.png, anaglyph_dubois.png
python3 examples/vr180_stereo.py out/ --size 2048            # vr180_sbs.png (left | right, 180x180 per eye)
```
Your own image: `import spherical as sp`, then `sp.sample_equirect(eq_float01, sp.face_dirs('F', 1024))` for a
cube face, `domemaster.render(lambda d: sp.sample_equirect(eq, d), size, 180, tilt)` for a dome frame.
Browser XR (needs HTTPS or `localhost`; for a phone/headset serve HTTPS on the LAN):
```bash
python3 -m http.server 8000   # http://localhost:8000/examples/webxr-vr-360.html (desktop: falls back to inline)
```
`webxr-ar-hittest.html` (three.js, tap to place + anchors), `aframe-ar-hit-test.html`, `aframe-vr-hands.html`
(pinch to spawn), `mindar-image.html` (needs your `targets.mind`), `arjs-marker.html` (Hiro marker),
`model-viewer.html` (glb + usdz), `spatial-audio.html` (HRTF orbit, click to start).
Speaker rings, domes and 360 video sound: `python3 examples/ambisonics.py --selftest` (AmbiX encode, FuMa,
rotation, ring decoders, VBAP) and `--render out.png`.
Autostereograms (Magic Eye, random-dot or textured): `python3 examples/autostereogram.py out/` (Thimbleby,
Inglis and Witten's symmetric links with hidden-surface removal, a decoder that reads the depth back).

## Workflow
1. **Pick the delivery**: link/QR for anyone -> model-viewer or image-target AR (MindAR / AR.js, camera
   only, no WebXR needed); placement on real surfaces -> WebXR `immersive-ar` + `hit-test` (Android Chrome, Quest
   browser); headset with hands -> WebXR `immersive-vr` + `hand-tracking`, or native (Unity / visionOS) when
   you need passthrough tricks, high frame rates or app-store distribution; dome / 360 / VR180 -> render frames
   offline in the right projection.
2. **Feature-detect, then ask**: `navigator.xr?.isSessionSupported(mode)`; put must-haves in
   `requiredFeatures`, nice-to-haves (`anchors`, `dom-overlay`, `hand-tracking`) in `optionalFeatures`;
   start the session from a button press. Always keep a non-XR fallback (inline 3-D view, video, photo).
3. **Work in metres, right-handed, +y up**. Pick a reference space: `local` seated/360, `local-floor` standing.
4. **Render loop**: three.js `renderer.setAnimationLoop`, never `requestAnimationFrame`, inside XR.
5. **For 360 / dome / stereo output**, render a cubemap or equirect per frame, then convert
   (`references/stereo-360-dome.md`); confirm orientation with the coloured axis markers before a full render.
6. **Sound**: one PannerNode (`HRTF`) per source, listener follows the head pose; test on headphones. For a
   speaker ring/dome or a 360 video soundtrack, work in Ambisonics (AmbiX) and decode at the venue.
7. **Test on the target devices** at the venue: lighting for AR tracking, marker print size, dome orientation,
   headset comfort (no forced camera motion, stable horizon, frame rate first).

## Core patterns
WebXR AR placement (three.js 0.187, `examples/webxr-ar-hittest.html`):
```js
document.body.appendChild(ARButton.createButton(renderer, { requiredFeatures: ['hit-test'],
  optionalFeatures: ['anchors', 'dom-overlay'], domOverlay: { root: document.getElementById('hud') } }));
// in the XR frame: source = await session.requestHitTestSource({ space: viewerSpace });
const hit = frame.getHitTestResults(source)[0];
if (hit) reticle.matrix.fromArray(hit.getPose(refSpace).transform.matrix);
```
Hands: `renderer.xr.getHand(0)` + `XRHandModelFactory`; A-Frame `hand-tracking-controls` emits `pinchstarted`
with the pinch position. 360 photo: `SphereGeometry` scaled `(-1, 1, 1)` with the equirect as its map.
Image target: `<a-scene mindar-image="imageTargetSrc: ./targets.mind">` + `<a-entity
mindar-image-target="targetIndex: 0">`. Marker: `<a-scene embedded arjs><a-marker preset="hiro">`.
Format math (`examples/spherical.py`): ray per output pixel -> sample the source (inverse mapping, bilinear,
horizontal wrap). Equirect `lon = 2 pi (u+.5)/W - pi`, `lat = pi/2 - pi (v+.5)/H`; front = +z.
Angular fisheye: `theta = r * fov/2`; outside `r > 1` black.
Equal-power pan (`examples/spatial_math.js`): `x = (az + 90)/180`, `gL = cos(x pi/2)`, `gR = sin(x pi/2)`.
Ambisonics (`examples/ambisonics.py`): AmbiX = ACN order W Y Z X, SN3D: `W = s, Y = s sin az cos el, Z = s sin el,
X = s cos az cos el` (az counter-clockwise from front, left = +90). FuMa = W X Y Z with W / sqrt 2. Yaw turns
only X/Y. Ring decoder (L speakers at p_l): `g_l = (W + 2 a1 (X cos p_l + Y sin p_l)) / L`, a1 = 1 (basic) or
cos 45 deg (max-rE). VBAP: the adjacent pair with `g = M^-1 p >= 0`, scaled to `g1^2 + g2^2 = 1`.

## Gotchas
- `navigator.xr` is undefined over plain HTTP from another device; `file://` never works. Session requests
  outside a user gesture are rejected. Where `isSessionSupported('immersive-ar')` is false (common on iPhones),
  fall back to model-viewer (iOS uses Quick Look with the `.usdz` from `ios-src`) or MindAR/AR.js tracking.
- Anchors and persistent anchors are Chromium-only drafts; treat them as optional and keep working without.
- `getViewerPose()` returns null while tracking initialises - skip the frame, don't crash.
- AR.js / MindAR need camera permission and good contrast; matte prints, even light, markers large enough for
  the viewing distance. Compile MindAR targets from the exact image you print.
- Cubemap face order and orientation differ between engines (three.js `CubeTextureLoader` expects
  px, nx, py, ny, pz, nz); check with the axis markers instead of trusting names. Pad faces by 1 px for
  bilinear GPU sampling.
- Equirect needs ~4x face width horizontally to keep cube detail (2048x1024 <-> 512 faces); poles are
  oversampled, so blur/pinch there is normal.
- Domemaster orientation differs per venue (front at top or bottom, tilt angle): ask for their spec; rotate
  180 deg, never mirror. Supersample - dome pixels are huge on the screen.
- Stereo: keep background disparity small, don't let near objects cut the frame edge, never swap eyes.
  Anaglyph colours shift; Dubois matrices work in linear light.
- 360/180 uploads need spherical (and stereo-mode) metadata or players show a flat image.
- Web Audio needs a click before `AudioContext` starts; ramp positions with `setTargetAtTime` to avoid zipper
  noise; spatialisation differs slightly between browsers.
- Never ship analytics or camera frames off the device in AR installations without consent signage.
- Autostereograms: link each pair symmetrically about x (left = x - s // 2, right = left + s). Copying each
  pixel from s to its left, the older way, slid our decoded shapes 42 px left of where they were drawn. At 72 dpi
  with E = 2.5 in and mu = 1/3 there are only 19 depth levels (90 to 72 px), so smooth domes look terraced; raise
  the dpi for more. Binary dots agree by chance half the time: 8 grey levels decoded 97.3% of pixels within one
  level against 95.6%. A texture tile must be at least the far separation (90 px) wide.
- Ambisonics: FuMa vs AmbiX mix-ups swap channels and change W by 3 dB; YouTube wants AmbiX 4 channels (W Y Z X,
  48 kHz, one audio track) plus spatial-audio metadata. First order is wide (max-rE source width 45 deg) and
  sends an out-of-phase lobe to the rear speakers (13 % of the peak with max-rE, 30 % basic). A ring needs
  >= 4 speakers (2N+2) for an even image; 3 keep loudness even but the image pulls toward the speakers.
  VBAP is sharper on a speaker and wider between them; the image only holds near the centre for both.

## Where to look next
- `references/webxr.md` - WebXR sessions, reference spaces, hit test, anchors, hands; three.js and A-Frame
  setup; MindAR, AR.js, model-viewer, 8th Wall status, native pointers.
- `references/stereo-360-dome.md` - equirect/cubemap/fisheye math, DIBR stereo, anaglyph matrices, VR180
  packing and metadata, Web Audio panning and distance formulas.
- `references/sources.md` - every page read for this skill.
- `examples/` - Python format tools (`spherical.py` shared helpers), HTML XR pages, `spatial_math.js`.

## Verification status
`bash scripts/verify.sh [outdir]` (default `<repo>/gallery/xr-and-spatial`, ~70 s; `API_CHECK=1` also
`npm pack`s three 0.187.0, aframe 1.8.0, mind-ar 1.2.5, @google/model-viewer 4.4.0 and @ar-js-org/ar.js
3.4.8 and greps every file path / component / attribute the HTML uses). Last run: ALL PASSED.
- Equirect 2048x1024 -> cube 6x512 vs analytic cube: mean 0.44/255 (p99 11, at sharp edges); cube -> equirect
  round trip mean 0.42/255; front marker lands at face centre (256, 259), +x marker at u = 1536.
- Domemaster: equidistant radius error 3e-15, pixel round trip 2e-14 px, front marker at image top centre;
  direct render vs via equirect mean 0.05/255; 25 deg tilt round trip passes.
- Stereo from depth: OpenCV SGBM measures -12 / 0 / 12 / 24 px for the 6 / 3 / 2 / 1.5 m layers = expected.
- VR180: sphere angular disparities 1.83 / 0.94 / 1.96 / 0.54 deg match eye geometry within 0.0034 deg
  (0.176 deg per px).
- Panning: |gL^2 + gR^2 - 1| <= 2e-16, JS vs numpy 1e-16, linear pan centre -3.01 dB; azimuth and the three
  distance models checked in Node.
- Ambisonics (`ambisonics.py --selftest`, 12/12): AmbiX front/left/back/up gains exact; FuMa round trip, W ratio
  1.4142; yaw = re-encode; 8-speaker basic decoder |rV| = 1 at the source; |rE| 2/3 (48.2 deg) basic, 0.7071
  (45 deg) max-rE at every azimuth; rear lobe -0.298 vs -0.133; 3 speakers: even loudness, |rE| varies by 0.50,
  4 and 8: constant; VBAP <= 2 speakers, power 1, |rE| 1.000 on a speaker vs 0.924 midway; 4-channel 48 kHz
  WAV read back in ACN order; decoded feeds peak as a circling noise passes each speaker (worst 9 deg).
- Autostereogram (2026-12-24, `autostereogram.py`, 10/10 in about 3 s): separations 90 / 72 px and 19 levels,
  135203 links all satisfied, 99.9% of interior pixels away from depth edges decoded within one level (texture
  100%), hidden-surface removal dropping 5695 links, the background repeating every 90 px exactly, symmetric links
  0 px off vs 42 px for the asymmetric method, 8 grey levels beating 2, 18 depth steps; pictures viewed. Untested:
  free-viewing by people (we decode by machine), animated or shimmering versions, colour textures from photos.
- All 8 HTML pages: inline module scripts pass `node --check`; 20 PNGs pass `check_image.py` and were looked at.
- **Untested (reference only)**: everything that needs a device or browser - live WebXR VR/AR sessions,
  hit-test, anchors, hand tracking, MindAR / AR.js tracking, model-viewer AR, HRTF listening, Ambisonics on real
  speakers or binaural, YouTube's metadata injector, real dome or
  headset playback, YouTube/Vimeo metadata injection, 8th Wall, Unity / visionOS / Quest. No browser was run
  (headless Chromium is not available here).
