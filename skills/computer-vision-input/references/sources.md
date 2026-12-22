# Sources actually read (2026-12)

## Browser camera and ML
- https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia - secure context, constraints, error names.
- https://developer.mozilla.org/en-US/docs/Web/API/MediaTrackConstraints - ideal/exact, width/height/frameRate/facingMode.
- https://developers.google.com/mediapipe/solutions/vision/hand_landmarker/web_js - HandLandmarker setup, VIDEO mode, detectForVideo.
- https://developers.google.com/mediapipe/solutions/vision/pose_landmarker/web_js - PoseLandmarker options, 33 landmarks.
- npm package `@mediapipe/tasks-vision@1.4.0` (`vision.d.ts`, `README.md`, fetched with `npm pack`) - class/option names,
  model URLs, handedness semantics, canned gesture list, blendshape option.
- https://ml5js.org/blog/releasing-version-1/ - ml5 1.0 models (handPose, bodyPose, faceMesh, bodySegmentation).
- https://app.unpkg.com/ml5@1.2.1/files/README.md - CDN usage.
- npm package `ml5@1.5.1` (`dist/ml5.js`, fetched with `npm pack`) - handPose options, flipped alias, detectStart/Stop,
  keypoints3D, score -> confidence rename, MoveNet/BlazePose keypoint names, p5 2.x promise handling.
- https://p5js.org/tutorials/speak-with-your-hands/ - p5.js 2 + ml5 1 async setup with await ml5.handPose().

## OpenCV and filtering
- https://docs.opencv.org/5.0/tutorials/others/background_subtraction.html - MOG2/KNN usage.
- https://docs.opencv.org/4.x/de/de1/group__video__motion.html - MOG2/KNN parameter defaults, shadow value.
- https://docs.opencv.org/4.x/d4/dee/tutorial_optical_flow.html - Lucas-Kanade and Farneback examples/parameters.
- https://docs.opencv.org/5.0/examples/samples_python_snippets_opt_flow_py.html - flow visualisation sample.
- https://gery.casiez.net/1euro/ - One Euro filter paper (CHI 2012) and tuning procedure.

## Slit-scan (2026-12-16)
- https://flong.com/archive/texts/lists/slit_scan/index.html - Golan Levin, "An Informal Catalogue of Slit-Scan
  Video Artworks and Research": XYT cube, fixed and moving slits, per-line and per-pixel delays, rolling
  shutter, frame buffers, works and dates. No code copied.
- https://en.wikipedia.org/wiki/Strip_photography - time replaces one axis, still objects become stripes,
  width = constant / speed.

## Depth cameras and TouchDesigner
- https://en.wikipedia.org/wiki/Azure_Kinect - Azure Kinect DK discontinued (October 2023).
- https://doc.orbbec.com/documentation/Orbbec Femto Bolt Documentation/Femto Bolt Comparison with Azure Kinect DK - same depth modes; wrapper not drop-in.
- https://techcrunch.com/2025/07/11/realsense-spins-out-of-intel-to-scale-its-stereoscopic-imaging-technology - RealSense independent company, $50M raise, products continue.
- https://docs.luxonis.com/hardware/products/OAK-D.md - OAK-D stereo baseline, sensors, range, accuracy, RVC2.
- https://docs.derivative.ca/TOP - device TOP names (Kinect, Kinect Azure, RealSense, OAK, ZED, Orbbec, Video Device In, NDI In).
- https://docs.derivative.ca/CHOP - OSC In/Out CHOP and related CHOPs.

## Leap Motion / Ultraleap (2026-12-18)
- https://docs.ultraleap.com/api-reference/tracking-api/struct/struct_l_e_a_p___h_a_n_d.html - LEAP_HAND fields
  (id after loss, type, confidence unused, visible_time us, pinch_distance, grab_angle, pinch/grab strength 0..1).
- https://docs.ultraleap.com/api-reference/tracking-api/struct/struct_l_e_a_p___d_i_g_i_t.html - LEAP_DIGIT bones and
  the zero-length thumb metacarpal, is_extended.
- https://docs.ultraleap.com/api-reference/tracking-api/struct/struct_l_e_a_p___b_o_n_e.html - prev_joint,
  next_joint, width (mm), rotation.
- https://docs.ultraleap.com/api-reference/tracking-api/leapc-guide.html - LeapC as a message pump
  (LeapPollConnection), dropped messages when the queue fills, SDK layout.
- https://www.leapmotiontechnology.com/developer-sub/documentation/cpp/devguide/Leap_Coordinate_Mapping - mm,
  origin at the top centre, right-handed, +z toward the user, InteractionBox normalizePoint and the 2D map.
  No SDK code was read or copied; `examples/leap_style/leapmodel.py` is our own.

## Networking
- npm package `osc-js@2.4.1` (`README.md`, `lib/osc.js`) - plugins, BridgePlugin config and default ports (WS 8080).

## Seam carving (2026-12-21)
- https://www.cs.princeton.edu/courses/archive/spring14/cos426/papers/Avidan07.pdf -- Avidan and Shamir, "Seam Carving
  for Content-Aware Image Resizing" (SIGGRAPH 2007): e1 energy, seam definition, the DP recurrence and backtracking,
  enlarging by duplicating the first k seams (and why one seam k times stretches), object removal, the transport map,
  enlarging in steps past about 50%. Formulas used, no code copied.
- https://merl.com/publications/docs/TR2008-064.pdf -- Rubinstein, Shamir and Avidan, "Improved Seam Carving for Video
  Retargeting" (SIGGRAPH 2008): forward energy C_L, C_U, C_R and the recurrence with P(i, j); why backward energy breaks
  straight structures. Formulas used, no code copied.
- https://umsl.edu/cmpsci/about/People/Faculty/HenryKang/coon.pdf -- Kang, Lee and Chui, "Coherent Line Drawing"
  (NPAR 2007): ETF update with ws (radius r), wm = 1/2 (1 + tanh(eta (g(y) - g(x)))), wd = |t(x).t(y)|, the sign term,
  2-3 passes, r = 5, eta = 1; FDoG f(t) = G(sigma_c) - rho G(1.6 sigma_c) across the flow, Gaussian sigma_m along it,
  threshold H < 0 and 1 + tanh(H) < tau; defaults sigma_c 1, sigma_m 3, rho 0.99, tau 0.5; iterated FDoG. Formulas
  used, no code copied.
- https://www.cs.princeton.edu/courses/archive/fall14/cos526/papers/perez03.pdf -- Perez, Gangnet and Blake, "Poisson
  Image Editing" (SIGGRAPH 2003): guided interpolation min |grad f - v|^2 with f = f* on the outline, the discrete
  system (eq. 7), seamless cloning v = grad g, mixed gradients (eq. 13), texture flattening, local illumination and
  colour changes, seamless tiling from averaged opposite borders, Gauss-Seidel/SOR or multigrid, each colour channel
  solved on its own. Equations used; the solver here is our own CG.
