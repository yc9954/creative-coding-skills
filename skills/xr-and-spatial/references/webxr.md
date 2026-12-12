# WebXR, A-Frame, marker/image AR, model-viewer

Basics of three.js scenes, loaders and materials: see the **threejs** skill. This file covers the XR parts.

## WebXR Device API (W3C Candidate Recommendation Draft, Dec 2026)
- `navigator.xr` exists only in secure contexts (HTTPS or localhost). `isSessionSupported(mode)` -> boolean;
  `requestSession(mode, {requiredFeatures, optionalFeatures})` -> `XRSession`. Call it from a user gesture
  (button click). A missing *required* feature means no session; unknown *optional* features are ignored.
- Modes: `inline` (in the page), `immersive-vr` (exclusive display), `immersive-ar` (AR module; camera passthrough).
- Reference spaces: `viewer` (always), `local` (default for immersive, seated), `local-floor`, `bounded-floor`,
  `unbounded` (need consent / `xr-spatial-tracking` permission). `getViewerPose()` may be null while tracking starts.
- Units are metres; put the camera at ~1.6 m for standing VR. For a phone/headset on another machine, serve
  over HTTPS on the LAN (three.js manual).

## Hit test (Working Draft) and anchors (Editor's Draft)
```js
const session = await navigator.xr.requestSession('immersive-ar', { requiredFeatures: ['hit-test'] });
const viewer = await session.requestReferenceSpace('viewer');
const source = await session.requestHitTestSource({ space: viewer });   // ray = -Z of the viewer
// per frame:
const hit = frame.getHitTestResults(source)[0];
const pose = hit && hit.getPose(refSpace);                               // place reticle at pose.transform.matrix
const anchor = await hit.createAnchor();                                 // 'anchors' feature, Chromium only
// later frames: if (frame.trackedAnchors.has(anchor)) frame.getPose(anchor.anchorSpace, refSpace)
```
- `entityTypes` default `["plane"]`; `source.cancel()` when done. Anchors keep content locked as tracking refines;
  `requestPersistentHandle()` gives a UUID to restore an anchor in a later session (draft API, may change).
- `examples/webxr-ar-hittest.html`: three.js 0.187 `ARButton.createButton(renderer, {requiredFeatures:
  ['hit-test'], optionalFeatures: ['anchors', 'dom-overlay'], domOverlay: {root}})`, reticle, tap to place, anchors.

## Hand input (Working Draft, Oct 2026)
- Feature `'hand-tracking'`; `inputSource.hand` is an `XRHand` with 25 joints (`wrist`, `thumb-tip`,
  `index-finger-tip`, ...); `frame.getJointPose(joint, baseSpace)` -> pose + `radius` (m).
- three.js: `renderer.xr.getHand(i)` + `XRHandModelFactory().createHandModel(hand, 'spheres'|'boxes'|'mesh')`;
  controller `select` fires on trigger or pinch (`examples/webxr-vr-360.html`).
- A-Frame: `hand-tracking-controls="hand: left; modelStyle: dots|mesh"`, events `pinchstarted / pinchmoved /
  pinchended` with world position in `detail` (`examples/aframe-vr-hands.html`).

## three.js XR checklist
- `renderer.xr.enabled = true`; `renderer.setAnimationLoop(render)` instead of `requestAnimationFrame`.
- Buttons: `VRButton`, `ARButton`, `XRButton` from `three/addons/webxr/`; AR needs `alpha: true` on the renderer.
- 360 photo/video: inverted sphere (`geo.scale(-1, 1, 1)`) with the equirect texture, `colorSpace = SRGBColorSpace`.

## A-Frame 1.8
- `<a-scene webxr="optionalFeatures: hit-test, dom-overlay; overlayElement: #hud" ar-hit-test="target: #model">`:
  reticle follows surfaces, tap places `#model`; events `ar-hit-test-start / -achieved / -select`;
  `type: footprint|map`; hide the model before AR with `hide-on-enter-ar` (`examples/aframe-ar-hit-test.html`).
- `<a-sky src="equirect.png">` for 360 backgrounds; `xr-mode-ui` controls the enter-VR/AR button.

## Image and marker tracking (camera-based, no WebXR needed; works on iOS Safari)
- **MindAR** (image targets): compile `targets.mind` from your image, then
  `<a-scene mindar-image="imageTargetSrc: ./targets.mind;">`, `<a-entity mindar-image-target="targetIndex: 0">`;
  events `targetFound` / `targetLost`. Quick-start pins mind-ar 1.2.5 with A-Frame 1.5.0 (`examples/mindar-image.html`).
  Size content in target units: width 1 = image width (height 0.552 for that example's aspect).
- **AR.js**: `aframe-ar.js` = marker + location-based; `aframe-ar-nft.js` = image tracking (NFT);
  `<a-scene embedded arjs>`, `<a-marker preset="hiro">` (or `kanji`, `type="pattern"` with a `.patt`, or barcode).
  MIT, with an LGPLv3 dependency (`examples/arjs-marker.html` pins @ar-js-org/ar.js 3.4.8 from npm).
- **8th Wall**: Niantic made it free and open source in early 2026 and shut down the hosted editor/logins; the
  engine framework is MIT (no SLAM), SLAM ships as a binary-only engine (Road to VR, 2026-03-10). Treat it as
  self-hosted from now on; check its GitHub before starting.

## `<model-viewer>` (Google web component)
- `<model-viewer src="x.glb" ios-src="x.usdz" ar ar-modes="webxr scene-viewer quick-look" camera-controls>`:
  Android uses WebXR or the Scene Viewer app, iOS uses Quick Look with the USDZ. Also `ar-scale="auto|fixed"`,
  `ar-placement="floor|wall"`, event `ar-status` (`examples/model-viewer.html`). Cheapest way to show a sculpture
  "in your room" from a link or QR code.

## Native / headset pointers (not covered by runnable code here)
- Unity (AR Foundation, XR Interaction Toolkit), Unreal OpenXR, Apple visionOS (RealityKit, Reality Composer Pro),
  Meta Quest (Meta XR SDK / OpenXR). Use them for hand-tracked performance pieces, passthrough mixed reality and
  high frame rates; see the native-frameworks skill for native toolchains. WebXR remains the shortest path for
  link-shareable work on Quest browsers and Android.
