# Sources actually read (2026-12)

## WebXR specs and engines
- https://www.w3.org/TR/webxr - WebXR Device API (CRD 4 Dec 2026): isSessionSupported, requestSession, modes, reference spaces, secure context, user activation.
- https://www.w3.org/TR/webxr-hit-test/ - Hit Test Module (WD 11 Dec 2025): requestHitTestSource, getHitTestResults, getPose, cancel, entityTypes default.
- https://immersive-web.github.io/anchors/ - Anchors Module (ED 27 Apr 2026): createAnchor, anchorSpace, trackedAnchors, delete, persistent handles; Chromium-only support.
- https://www.w3.org/TR/webxr-hand-input/ - Hand Input (WD 29 Oct 2026): 'hand-tracking', XRHand 25 joints, getJointPose, radius.
- https://threejs.org/manual/en/webxr-basics.html - renderer.xr.enabled, VRButton, setAnimationLoop, HTTPS on LAN, metres / 1.6 m.
- https://threejs.org/docs/pages/ARButton.html.md - ARButton.createButton(renderer, sessionInit), import path.
- npm package `three@0.187.0` (fetched with `npm pack`) - addon file paths, getHand/getControllerGrip/setReferenceSpaceType, XRHandModelFactory profiles, ARButton dom-overlay handling, CubeTextureLoader face order (px nx py ny pz nz).
- https://aframe.io/docs/1.8.0/components/ar-hit-test.html - ar-hit-test properties and events, webxr optionalFeatures example.
- https://aframe.io/docs/1.8.0/components/hand-tracking-controls.html - hand, modelStyle, modelColor, pinch events.
- npm package `aframe@1.8.0` (`dist/aframe-v1.8.0.js`) - component names, pinch event detail position, xr-mode-ui, overlayElement.

## Marker / image AR and model-viewer
- https://hiukim.github.io/mind-ar-js-doc/quick-start/webpage - MindAR + A-Frame minimal page, script URLs, mindar-image / mindar-image-target.
- npm package `mind-ar@1.2.5` (`dist/`) - targetFound / targetLost events, file names.
- https://ar-js-org.github.io/AR.js-Docs/marker-based - a-marker presets (hiro, kanji), types (pattern, barcode).
- https://github.com/AR-js-org/AR.js - README: aframe-ar.js vs aframe-ar-nft.js, minimal marker scene, MIT + LGPLv3 dependency.
- npm package `@ar-js-org/ar.js@3.4.8` - aframe/build file names, arjs system, sourceType, debugUIEnabled.
- https://developers.google.com/ar/develop/webxr/model-viewer?hl=en - model-viewer AR attributes, ios-src, script include.
- npm package `@google/model-viewer@4.4.0` (`dist/model-viewer.min.js`) - ar-modes, ar-scale, ar-placement, ar-status, quick-look.
- https://roadtovr.com/niantic-webar-platform-8th-wall-open-source/ - 8th Wall open-sourced, hosted services shut down, licences (2026-03-10).

## 360, stereo, dome
- https://paulbourke.net/panorama/cubemaps/index.html - cubemap <-> equirect method, face naming/layout, face = width/4, AA levels, EAC.
- https://paulbourke.net/dome/2fish - spherical -> fisheye tool: equidistant default, 180 deg FOV, rotations, AA.
- https://paulbourke.net/dome/fisheye/ - angular fisheye definition, 180 deg = half environment, r > 1 black, square images.
- https://www.site.uottawa.ca/~edubois/anaglyph - Dubois anaglyph page (links to the matrices).
- https://www.site.uottawa.ca/~edubois/anaglyph/LeastSquaresHowToPhotoshop.pdf - red/cyan least-squares matrices, linear-light processing, clipping.
- https://help.vimeo.com/hc/en-us/articles/29496561749265-Immersive-and-spatial-video-format-support-overview - VR180/360 Spherical V2, APMP, MV-HEVC spatial video.
- https://support.google.com/youtube/answer/6178631?hl=en - 180/360 upload: metadata via editor or script, spatial-media links, playback check.

## Spatial audio
- https://developer.mozilla.org/en-US/docs/Web/API/Web_Audio_API/Web_audio_spatialization_basics - PannerNode options, cones, AudioListener, browser differences.
- https://developer.mozilla.org/docs/Web/API/PannerNode/distanceModel - linear / inverse / exponential formulas.
- https://chromium.googlesource.com/external/w3c/web-platform-tests.git/+/HEAD/webaudio/resources/panner-formulas.js - equal-power gain and azimuth computation used by the conformance tests.
- https://link.springer.com/chapter/10.1007/978-3-030-17207-7_4 - Zotter & Frank, Ambisonics ch. 4: circular harmonics, sampling decoder, max-rE a_m = cos(pi m/(2N+2)), rE and width, L >= 2N+1 / 2N+2, ACN, SN3D.
- https://en.wikipedia.org/wiki/Ambisonic_data_exchange_formats - FuMa WXYZ with W -3 dB, ACN WYZX, SN3D vs N3D first-order factors, azimuth counter-clockwise, no Condon-Shortley phase.
- https://support.google.com/youtube/answer/6395969?hl=en - YouTube spatial audio: FOA AmbiX (ACN, SN3D) W Y Z X 48 kHz, optional head-locked L R, one track, metadata, codecs.
- https://core.ac.uk/download/80701351.pdf - Pulkki 2001 dissertation: VBAP as barycentric gains g = L^-1 p in a pair/triangle, loudness scaling, spread varies with direction.
- https://www.cs.waikato.ac.nz/%7Eihw/papers/94-HWT-SI-IHW-SIRDS-paper.pdf - Thimbleby, Inglis, Witten, "Displaying 3D
  images: algorithms for single-image random-dot stereograms" (IEEE Computer, 1994): s = (1 - mu z) E / (2 - mu z),
  E = 2.5 in at 72 dpi, mu = 1/3, symmetric same[] links, hidden-surface test, right-to-left colouring, echoes and
  chance artifacts, about 8 grey levels, convergence marks. Read 2026-12-24; our code is written from the text.
