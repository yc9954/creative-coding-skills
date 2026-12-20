# Coverage map

Which skill covers each category of creative coding, and how far it is checked.
Sources mapped: [terkelg/awesome-creative-coding](https://github.com/terkelg/awesome-creative-coding)
(readme.md, read 2026-12-12) and [DavidHDev/react-bits](https://github.com/DavidHDev/react-bits)
(source tree, read 2026-12-12), plus the categories added from general practice (data art,
physics, creative ML, XR, physical computing, fabrication).

Status words used below:

- **verified**: a runnable example in the repo is executed by the skill's `scripts/verify.sh`
  and its output is checked (image stats, numeric tolerances, round trips, compilers).
- **partial**: some examples are verified, others are syntax-checked only or need a browser /
  device / app that the headless checker does not have.
- **reference**: the skill explains how to work with it (API, workflow, gotchas) but the repo has
  no executed example. Usually a GUI app, hardware, or a paid tool.
- **gap**: not covered yet. The daily knowledge routine picks from `## Gap queue` first.

`scripts/verify-all.sh` runs every skill's checker; its last full result is in the README.

## awesome-creative-coding: Tools

### Frameworks, Libraries, Ecosystems

| Entry | Skill | Status |
|---|---|---|
| Processing | native-frameworks | verified (plain-Java sketch, 11 checks; both .pde sketches translated, type-checked against core.jar and run, P2D included, with exact SVG path counts; P3D camera/depth/lights checked, 7 checks; PShader uniforms, gl_FragCoord, filter() and texOffset checked, 5 checks; PDE, real preprocessor, vertex shaders untested) |
| py5 | native-frameworks | verified (flow-field sketch rendered under xvfb, same seed gives identical pixels) |
| Cinder | native-frameworks | partial: app skeleton (not compiled) + Timeline/Tween rules as a runnable Python model (`examples/cinder_style/timeline.py`, 10 checks); real C++ untested |
| openFrameworks | native-frameworks | partial (example source, not built headless) |
| NAP | native-frameworks | partial: `references/nap.md` + JSON resources, reload rollback and entity/component instancing as a runnable Python model (`examples/nap_style/napdata.py`, 11 checks); real C++ untested |
| C4 | native-frameworks | partial: C4iOS (MIT) math, shape placement and ViewAnimation sequence/group timing as a runnable Python model (`examples/c4_style/c4model.py`, 11 checks); Swift/UIKit untested |
| Unity | web-3d-engines-and-dcc | partial: engine rules (Euler ZXY order, capped deltaTime and fixed-step clock, event order, Mathf.SmoothDamp) as a runnable Python model (`examples/unity_style/unitymodel.py`, 12 checks); C# examples not compiled, Unity untested |
| Godot | web-3d-engines-and-dcc | partial (Godot 3.5 MultiMesh + shader port run under xvfb with GLES3 and measured; the Godot 4 example and export not run) |
| PlayCanvas | web-3d-engines-and-dcc | partial (engine on headless WebGPU with pixel checks; glTF loaded from memory as a container asset, LINEAR/STEP/CUBICSPLINE anim checked against references, GltfExporter round trip; browser, textures in glTF, skinning, editor untested) |
| hg_sdf | glsl-shaders | partial (same SDF operators written from scratch, hg_sdf itself not vendored) |
| nannou | native-frameworks | verified (nannou_render built with 0.20/Bevy, rendered headless on lavapipe Vulkan, 14 pixel checks; opt-in in verify because the first build is long) |
| thi.ng | web-2d-and-cad | partial (@thi.ng/geom + @thi.ng/random poster run in Node, areas checked against closed forms; pixel-dither FS/Atkinson/Bayer equal an own reference pixel for pixel with flat-field tone measured; geom-axidraw + axidraw run on MOCK_SERIAL with pen, distance, timing and step-drift checks; no real plotter, hiccup-svg notes only) |
| PixelKit | native-frameworks | partial (archived Swift library; its PIX chain model, operators and y-up coordinates run in our NumPy engine, PixelKit itself untested) |
| OPENRNDR | native-frameworks | verified (Kotlin/Gradle project built, rendered under xvfb, same seed gives identical pixels) |
| Phaser | physics-simulation | verified (Phaser 4.3.0 Arcade with its CanvasRenderer on jsdom and its WebGLRenderer on headless-gl, pixel- and state-compared; Matter inside Phaser compared bit for bit with matter-js; real browsers untested) |
| canvas-sketch | web-2d-and-cad | verified (shim run in Node) |
| AsyncGraphics | native-frameworks | partial (Swift/Metal, not run here; same Graphic chain model runs in our NumPy engine with a 26-check self-test) |
| Lygia | glsl-shaders, webgpu-wgsl | partial (conventions applied to our own #include module library, resolved and compile/render-checked; Lygia itself not vendored for licence reasons) |
| Fragment.tools | web-2d-and-cad | partial (2d sketch format run through a lifecycle shim and checked; the Fragment CLI/GUI and its shader renderer not run) |

### Visual programming languages

| Entry | Skill | Status |
|---|---|---|
| vvvv | visual-programming-and-av-tools | partial (vvvv-style spreads and ForEach/Repeat regions with splicers, accumulators, Keep and Break, runnable; vvvv itself untested) |
| NodeBox | visual-programming-and-av-tools | partial (list-matching network engine checked; the NodeBox app not run) |
| TouchDesigner | touchdesigner | partial (Python/GLSL checked, .toe needs the app) |
| Quartz Composer | visual-programming-and-av-tools | partial: provider/processor/consumer evaluation, rendering layers and macros run in Python and checked; the app itself (deprecated, macOS) untested |
| Vuo | visual-programming-and-av-tools | partial (own engine with the manual's event rules: split/join, walls, doors, event-only cables, port actions, feedback loop refusal, Spin Off Event, Enqueue/Drop throttling, 10 checks; Vuo itself not run) |
| Max | visual-programming-and-av-tools | partial (.maxpat generated and checked against counts in real Max 6.0.8 files, 11 objects run offline; Max itself not run) |
| Pure Data | visual-programming-and-av-tools | verified (patch generated by `pdpatch.py` and run in Pd 0.54.1 itself by `check_pd.py`: batch render measured, real UDP OSC, IO table checked against Pd) |
| ossia score | visual-programming-and-av-tools | partial (its parameter-discovery protocol OSCQuery is verified with an own host + client: HTTP namespace, attribute queries, status codes, OSC writes with RANGE/CLIPMODE/VALS, websocket LISTEN/IGNORE/PATH_ADDED, 20 checks; ossia score itself and zeroconf untested) |
| TiXL | visual-programming-and-av-tools | partial (TiXL-style pull evaluation with dirty flags, runnable; TiXL itself untested) |
| XOD | physical-computing | verified (own patch transpiled with xod-cli 0.35.3 libraries, compiled for Uno, run in simavr: D9 PWM and D13 match a model 1856/1856; bundled blink transpile equals XOD's fixture; IDE and upload untested) |
| Isadora | visual-programming-and-av-tools | partial (Isadora-style scene show with secondary scenes, crossfades and link scaling, runnable; Isadora itself untested) |
| cables | visual-programming-and-av-tools | partial (own engine with the documented port rules: depth-first trigger order, value equality skip, changeAlways, unlink restore, crash handling, 13 checks; cables.gl itself not run) |
| eternal | visual-programming-and-av-tools | partial (own eternal-style dataflow engine and JSON patch verified; the eternal web app not run) |
| Notch Builder | visual-programming-and-av-tools | partial: JavaScript node lifecycle, SetFloat vs SetEnvelopeValue, exposed parameters (Unique ID links, Read Only, DMX offset and 16-bit) and the CSV export as a runnable Python model (`examples/notch_style/notchscript.py`, 12 checks); Notch itself untested |
| JOY.JS | web-2d-and-cad | partial (own JOY.JS-style action-list engine with URL saving verified; the JOY.JS browser library not run) |
| TIC-80 | typography-and-textmode | verified (palette + 240x136 constraint emulated in Python) |

### Sound programming languages

| Entry | Skill | Status |
|---|---|---|
| SuperCollider | sound-and-livecoding | verified for non-realtime rendering (sclang + scsynth 3.13 from apt: a Pbind turned into a Score and rendered with `scsynth -N`; note times, sustains, pitches, sample-exact OffsetOut onsets and seeded determinism measured in the audio; realtime server, scide and the live OSC sketch untested) |
| ChucK | visual-programming-and-av-tools | verified (chuck 1.5.2.1 from apt runs with --silent and records with WvOut; sample-exact clicks from two shreds, per-voice onsets of a 3-against-4 polyrhythm, pitch and seeded determinism measured in the audio; sound card, miniAudicle, chugins untested) |
| TidalCycles / Strudel | sound-and-livecoding, visual-programming-and-av-tools | verified for the pattern engines (tidal-core 1.10.2 compiled with GHC 9.4 and checked with exact rational onsets; the same 18 patterns compared with Strudel 1.3.0: 14 identical, Euclid rotation direction and random streams differ; GHCi + SuperDirt sound untested) |
| Sonic Pi | sound-and-livecoding, visual-programming-and-av-tools | verified for the headless server (Sonic Pi 3.2.2 from apt on JACK's dummy driver, code and recording sent over OSC: tempo, pitch, amp, reverb tail, seeded rand/choose and a live_loop piece measured in its own recording; Qt GUI, hot-swapping live loops, OSC/MIDI I/O and 4.x untested) |
| Csound | visual-programming-and-av-tools | verified (csound 6.18 from apt renders offline; pitch, FM sidebands vs Bessel, Euclidean onsets and seeded determinism measured in the audio; realtime I/O and front ends untested) |
| Orca | visual-programming-and-av-tools | partial: own headless interpreter for most operators, patch notes checked, MIDI/WAV out; the app untested |
| handel | sound-and-livecoding | verified (example run through handel-pl in Node to .mid, notes checked; browser playback untested) |
| Overtone | visual-programming-and-av-tools | reference (snippet) |
| Melrose | sound-and-livecoding | verified (example exported headlessly to .mid with melrose as a Go library, 21 notes checked) |
| Glicol | visual-programming-and-av-tools | verified (glicol crate 0.13.5 rendered offline in Rust, 23 checks: pitch, lpf, bar-line edit with no click, parse-error fallback, seq timing, choose model, the snippet; browser playback untested) |
| Tone.js / Web Audio | sound-and-livecoding | verified (offline render) |
| State-variable filter (Chamberlin and trapezoidal SVF, offline) | sound-and-livecoding | verified for the signals (Chamberlin denominator, exact stability limit sqrt(1/Q^2 + 4) - 1/Q from the poles, peak drift up to +2% at 13 kHz, trapezoidal = bilinear analog SVF to 1e-13 with exact peaks and unconditional stability, notch/allpass/bp outputs, Butterworth needs Q = 1/sqrt 2, a fast sweep blows up Chamberlin but not the trapezoidal form, WAV round trip; render stddev checked; nonlinear SVFs and listening untested) |
| Phase vocoder (time stretch, pitch shift, identity phase locking, offline) | sound-and-livecoding | verified for the signals (STFT round trip, instantaneous frequency to 1e-6 Hz, stretches x0.5-2 keep pitch and level, phase locking cuts spectral error from 0.037 to about 1e-4, click smearing measured, chirp timing at twice the time, pitch shift by stretch + resample, peak picking, WAV round trip; render stddev checked; transient handling, PGHI and listening untested) |
| Modal synthesis (struck bars and drums, offline) | sound-and-livecoding | verified for the signals (free-free bar roots and ratios from cos x cosh x = 1, Cook's 2.765 found to be 2.7565, Csound aluminum bar 0.2-0.8% above ideal, free-end mode shapes, middle strike removes modes 2 and 4, resonator bank = closed form, spectral peaks on the ratios, membrane Bessel ratios, centre strike rings only m = 0, Csound xylophone table, WAV round trip; render stddev checked; listening, measured per-mode damping and nonlinear drums untested) |
| Channel vocoder (filter bank, envelope followers, synth carrier, offline) | sound-and-livecoding | verified for the signals (bands peak at 1 with 3.2 dB summed ripple, follower amplitude and 10 ms time constant, output pitch from the carrier (98.2% on its harmonics), band-level error falls with band count, noise in a dark carrier restores s sounds, chord carrier, 6.4 kbit/s quantised envelopes, WAV round trip; render stddev checked; real voice recordings, live input and listening untested) |
| Artificial reverb (Schroeder allpass/comb, Householder FDN, JCRev, offline) | sound-and-livecoding | verified for the signals (allpass flat to 7e-16 and one echo from a comb, comb colouring (1+g)/(1-g), lossless Householder FDN conserves energy, T60 gain formula within 4%, loss filters split low/high decay as predicted, echo density 80 -> 43920/s, coprime delays meet the mode-density rule, JCRev combs share one T60, stereo taps decorrelated, WAV round trip; render stddev checked; Freeverb values, modulated delays and listening untested) |
| Moog ladder filter and subtractive synthesis (resonance, self-oscillation, tuning, tanh drive, offline) | sound-and-livecoding | verified for the signals (matrix-method run = analog response x hold sinc within 0.012 dB, -12 dB at cutoff, -24 dB/oct, DC gain 1/(1+k), k = 4 stability edge ringing at Fc, untuned digital ladder rings sharp exactly as its loop phase predicts, tuning table within 0.18% to 8 kHz, tanh bounds self-oscillation, drive adds 3rd harmonic, saw brightness follows a cutoff sweep, WAV round trip; render stddev checked; Huovilainen's half-sample compensation, oversampling and listening untested) |
| Additive synthesis (Fourier series, band-limited waves, Risset bell, IFFT synthesis, offline) | sound-and-livecoding | verified for the signals (series convergence rates N^-0.5 / N^-1.5, Gibbs peak = (2/pi) Si(pi), naive saw aliasing 9.33% vs none, CCRMA triangle table typo and missing signs, phase changes crest factor not spectrum, IFFT = oscillator bank, bell pairs beat at 0.003 f, bell darkens, 11 partials recovered from spectral peaks, WAV round trip; render stddev checked; original bell durations and detunes, real-recording resynthesis and listening untested) |
| Granular synthesis (grain clouds, granular time stretch and pitch shift, offline) | sound-and-livecoding | verified for the signals (grain bandwidth x duration constant 1.44 for Hann, steeper envelopes splash wider, quasi-sync grains give 50 Hz lines, Hann 50% overlap sums to 1, naive grid stretch out of tune exactly as derived, spray fixes it to within 0.1% (x4 stretch) and 0.3% (x1.5 shift), held notes survive a x3 stretch, Poisson clouds add in power, reversed grain same spectrum, WAV round trip; render stddev checked; real recordings, spatialisation and listening untested) |
| FM synthesis (Chowning: Bessel sidebands, ratios, feedback FM, offline) | sound-and-livecoding | verified for the signals (Bessel's integral matches the CCRMA table to 3e-4, measured sidebands = J_n(I) to 1e-11, Carson band >= 99.00% of power for I = 1..10, harmonic vs inharmonic ratios, fold-over below 0 Hz matches the derived formula, FM with deviation D = PM with index D/fm to 1e-4, feedback FM periodic at 0.8 and noisy at 3, brass brightness follows its envelope r 0.942, WAV round trip; render stddev checked; DX7 algorithms, a Web Audio version and listening untested) |
| Karplus-Strong plucked strings (physical modelling, offline) | sound-and-livecoding | verified for the signals (vectorised loop = per-sample recurrence, pitch fs/(N + 1/2) within 3e-7, stretch S moves pitch to fs/(N + S), measured per-period decay of partials 1/5/10 matches rho cos(pi f/fs) within 2e-4, S = 0.2 decay matches prediction, energy never grows, pick position 1/4 removes harmonic 4 (0.088), pick-direction lowpass darkens, solved allpass tunes 440.000 Hz, WAV round trip; render stddev checked; drum variant, string stiffness allpass, an AudioWorklet version and listening untested) |
| Shepard tones and the Risset glissando (endless rising pitch) | sound-and-livecoding | verified for the signals (octave-spaced partials, scale step 12 = step 0 sample for sample, raised-cosine amplitudes fitted back to 3e-15, spectral centre flat (0.03 octave) vs a plain scale climbing 1.00 octave per 12 steps, tritone pair halfway between partials, glissando spectra repeat every 6 s (corr 1.000), partials rise 0.163 octave/s vs 1/6, wraps happen in silence, 16-bit WAV round trip; render stddev checked; the perceived illusion and tritone paradox untested, no listening test) |
| Oscilloscope music (XY audio drawing) | sound-and-livecoding | verified for the signals (Lissajous, text and rotating cube as stereo WAV; redraw rate = pitch, constant beam speed, stroke order, edge routing, AC-coupling drift checked in a phosphor simulation); no real scope or sound card |

### Web programming libraries

| Entry | Skill | Status |
|---|---|---|
| three.js | threejs | verified (headless WebGL render) |
| regl | web-3d-engines-and-dcc | verified |
| stack.gl | web-3d-engines-and-dcc | verified (glslify + gl-shader + gl-fbo 3-pass render on headless-gl) |
| Paper.js | web-2d-and-cad | verified (boolean areas checked) |
| Pixi.js | web-2d-and-cad | verified (Node: @pixi/node + headless-gl under xvfb; browser page syntax only) |
| p5.js | p5js | verified |
| Pts.js | web-2d-and-cad | verified |
| Fabric.js | web-2d-and-cad | verified (Fabric 7 via fabric/node: render, mouse-event drag, groups, JSON round trip, SVG export and a filter checked in Node; the browser page itself untested) |
| Maker.js | web-2d-and-cad | verified (DXF output) |
| JSCAD | web-2d-and-cad | verified (watertight STL check) |
| Sketch.js | web-2d-and-cad | verified (sketch-js 1.1.3 run unchanged in jsdom + node-canvas: context, lifecycle, autoclear with control, interval, mouse/touch, keys, autopause, globals; browser, retina and WebGL/DOM types untested) |
| Two.js | web-2d-and-cad | verified |
| lightgl.js | web-3d-engines-and-dcc | partial (not on npm, library not run; our engine on its model, matrix stack + `gl_` built-ins + immediate mode, rendered on headless-gl with a 16-check self-test) |
| picogl.js | web-3d-engines-and-dcc | partial (shaders compiled, library run on a recording WebGL2 stub; no pixels) |
| Alfrid | web-3d-engines-and-dcc | verified (0.4.0 from npm rendered on headless-gl, WebGL1 FBO depth gotcha shown with a negative control) |
| Babylon.js | web-3d-engines-and-dcc | verified (NullEngine tests) |
| twgl.js | web-3d-engines-and-dcc | verified |
| luma.gl | web-3d-engines-and-dcc | verified (WebGPU via Dawn headless; WebGL2 adapter and browser untested) |
| css-doodle | web-motion-ui | partial (generator + @svg renders checked; page needs a browser) |
| OGL | web-3d-engines-and-dcc, web-motion-ui | verified |
| Zdog | web-2d-and-cad | verified |
| Oimo.js / Ammo.js | physics-simulation | verified (same 3D scenes run in both in Node: integrator, restitution rule, stack, dominoes with control, determinism measured; Oimo joints and Ammo soft bodies/vehicles not run) |
| Rapier / cannon-es | physics-simulation | verified (same 3D scenes run in both in Node: integrator and substeps, restitution rule with controls, damping, stack creep, dominoes with control, determinism measured; joints, character controllers and the Rapier deterministic build not run) |
| Box2D / Planck.js | physics-simulation | verified (Box2D 2.4.1 via box2d-wasm and Planck.js run on the same 2D scenes in Node: integrator, restitution rule, restitution threshold with control, speed cap with control, contact skin, stack, dominoes with control, determinism; Box2D v3 and joints not run) |
| Theatre.js | web-motion-ui | partial: @theatre/core keyframes from a hand-written saved state, checked headless; studio untested |
| textmode.js | typography-and-textmode | partial (same effects in Python, library not run) |
| WebGPU / WGSL (not in the list) | webgpu-wgsl | verified (Dawn on llvmpipe) |

### Projection mapping, VJing

| Entry | Skill | Status |
|---|---|---|
| MadMapper, Millumin, Resolume, VDMX, Modul8, Smode, Veejay, VirtualMapper | projection-mapping, visual-programming-and-av-tools, export-and-delivery | reference for the apps; homography, edge blend, Gray-code calibration, ISF, delivery codecs and a MadMapper/Resolume-style mesh warp (perspective corners, Linear/Bezier points, handles, Precision; 13 checks) are verified as our own models |
| ISF shaders for these apps | visual-programming-and-av-tools | verified (converted to GLSL and rendered) |

### Online editors and playgrounds

Shadertoy, Shader Park, GLSL Sandbox, Shdr, CodePen, Shadershop, Vertexshaderart, Cyos, GlslEditor,
OpenProcessing, p5.js Editor, LiveCodeLab, Turtletoy, ShaderGif, P5LIVE, NEORT, Shelly, tixy.land,
BBC Micro bot, Hydra, editor.textmode.art, synth.textmode.art.

These are places to run code, not techniques. Shadertoy-style `mainImage` (glsl-shaders, verified),
Turtletoy-style turtle and tixy.land formulas (web-2d-and-cad, verified), Hydra (sound-and-livecoding,
verified: hydra-synth 1.4.0 itself rendered on headless-gl, pixels checked against its formulas, feedback and
render() layout measured; browser, camera sources and mic untested), OpenProcessing / p5 editor sketches (p5js, verified) and Shader Park sculptures (glsl-shaders,
verified: compiled with shader-park-core, ported to ES 1.00 and rendered) and Vertexshaderart-style
vertexId-only shaders (glsl-shaders, verified: `vsa-render.mjs`, two examples rendered) are covered.
LiveCodeLab-style programs (tab blocks, `>>` inlinable chains, beat-driven defaults, doOnce) and Shelly-style
turtle programs (trampolined runner, run as you type) are covered by our own runnable languages
(sound-and-livecoding, partial: the real LiveCodeLab and Shelly are untested). LiveCodeLab's `play`/`bpm`
sound path (16th-note patterns on a quarter-beat clock, queue rebuilt every frame) renders offline to audio
with onsets checked against the schedule (`lcl-sound.mjs`; its own samples and browser timing untested).

### Hardware

| Entry | Skill | Status |
|---|---|---|
| Arduino | physical-computing | partial (framing code host-tested; sensor_to_serial.ino compiled for Uno with the apt Arduino core and run in simavr, 200 frames checked against an EMA model; serial_to_leds (FastLED) and real boards untested) |
| Raspberry Pi | physical-computing | partial (systemd unit, serial reader self-test; gpiozero devices run on its MockFactory with pulse, button bounce/hold, HC-SR04 source chain and servo duty checked from recorded pin changes; no real Pi, lgpio or pigpio) |
| Teensy | physical-computing | partial (Teensy Audio Library block scheduling, cord rules and AudioMemory sizing simulated on the host, sketch export syntax-checked; no Teensy core or board) |
| Puck.js, BeagleBoard, Phidgets | physical-computing | partial (Puck.js beacon run against an Espruino stand-in and decoded; Phidgets and libgpiod examples self-tested without hardware) |
| Makey Makey | physical-computing | partial (touch-to-key model: moving-window average with settings.h press/release thresholds, 18-key default map, mouse ramp, 14 checks; the real board and firmware untested) |
| Leap Motion | physical-computing, computer-vision-input | partial (LeapC-shaped hand model: hand/digit/bone layout, pinch and grab, ids after loss, InteractionBox mapping, pinch hysteresis, 15 checks; no controller or SDK) |
| AxiDraw | plotter-svg | verified (plot-ready SVG checks) |
| Lightform | projection-mapping | partial (own scan -> projector image -> magic wand -> Canny edge pipeline verified on a simulated rig; Lightform hardware and Creator untested, company closed 2022) |
| OSC, MIDI files, Art-Net, sACN, COBS, SLIP | physical-computing | verified (loopback and cross-checks) |
| Show timecode: SMPTE LTC and MIDI timecode (MTC) | physical-computing | verified for encode/decode and timing math (own LTC encoder/decoder bit-identical to libltc 1.3.2 at 25 fps and 29.97 DF, both decode each other, reverse and 0.9x/1.12x varispeed read; drop-frame counting matches libltc; MTC quarter frames parsed by mido; LTC to MTC bridge timed); no real sound card, console or MIDI port |

### Other tools

| Entry | Skill | Status |
|---|---|---|
| Structure Synth | generative-algorithms | verified (own EisenScript-subset interpreter, not the app) |
| Lenia (continuous cellular automata) | generative-algorithms | verified (FFT Lenia in numpy: kernel/growth formulas, Life as the R = T = 1 case, symmetry, a glider found by seed search with its mu/sigma/T niche and scale invariance; no GPU, multi-channel or 3D Lenia) |
| Hydraulic erosion (droplet model, terrain heightmaps) | generative-algorithms | verified (own numpy droplet erosion after Beyer: gradient, brush, mass ledger, downhill paths, channels measured by D8 flow accumulation against a blur control, parameter effects, batched vs one-at-a-time; no GPU, pipe-model or thermal erosion) |
| Particle life (Ventrella's Clusters, attraction matrix) | generative-algorithms | verified (numpy O(n^2) on a torus: tent kernel, forces vs a double loop, momentum kept only for a symmetric matrix, chaser pair speed against the formula, half-life, clumping and spreading, species sorting, torus symmetry, time step; no GPU, delays or spatial grid) |
| Chladni figures (cymatics, nodal lines of plates) | generative-algorithms | verified (square-plate formula and disc Bessel modes in numpy, sand by amplitude-scaled random walk: symmetry, membrane eigenvalues, free edges, nodal domains, Bessel zeros vs tables, grains on nodes vs a flat-plate control; no biharmonic plate solver or audio input) |
| Fourier epicycles (drawing with circles), spirographs / hypotrochoids | generative-algorithms | verified (DFT of a closed path with signed frequencies, largest-first arms, arc-length resampling, Gibbs ringing and Lanczos sigma, x/y vs complex DFTs, spirographs as two arms with closure and their own DFT, 12 checks; p5.js/canvas version and live mouse input untested) |
| Superformula / supershapes (Gielis), superellipses and squircles | generative-algorithms | verified (2D formula, superellipse identity and gamma area, symmetry and closing for integer and rational m, log-space form for huge n, 3D spherical product: sphere, cube, starfish mesh, 12 checks; mesh export and shader versions untested) |
| Harmonographs (damped pendulum drawings, lateral and rotary) | generative-algorithms | verified (damped-sine sums with additive ink: Lissajous ellipse area and closing, exponential peak decay, detuning period pi/delta, half-pixel cutoff, rotary = counter-rotating circles, RK4 pendulum periods and length ratio, large-swing slowdown, 10 checks; p5.js/plotter versions and pintographs untested) |
| Computational string art (thread portraits on a ring of pins) | generative-algorithms | verified (super-sampled clamped-overlap model, error-driven greedy winding one thread, opacity, importance map, darkest-line shortcut compared, least-squares infeasibility, 11 checks on a synthetic target; real photos, add/remove refinement, colour threads and fabrication untested) |
| Islamic star patterns (Hankin's polygons in contact, interlaced strapwork, parquet deformations) | generative-algorithms | verified (4.4.4.4, 6.6.6, 4.8.8, 3.12.12 tilings, Kaplan's greedy ray pairing, closed-form star tips, strands and over-under parity, theta ramps, 11 checks; rosette transform, girih/Altair tilings and SVG output untested) |
| Abelian sandpiles (chip-firing, one-cell fractal pile, sandpile group identity, avalanches) | generative-algorithms | verified (batch toppling matched against serial orders, odometer equation, recurrent count = det on 2x2 and 2x3, burning test, identity and inverses on 20x30, D4 symmetry, sqrt(N) growth, driven pile and avalanches, 11 checks; other graphs, torus and GPU versions untested) |
| Penrose tilings / quasicrystals (de Bruijn pentagrid, P3 rhombs, cut and project, five-wave interference) | generative-algorithms | verified (rhomb shapes and phi ratios, edge-to-edge, no gaps or overlaps, seven vertex kinds with sum gamma 0, fivefold symmetry, no translation symmetry, bounded perpendicular image, 10-fold wave sum, 11 checks; kite-and-dart, deflation and 7/8-fold multigrids untested) |
| Dragon curves (Heighway dragon, regular paperfolding sequence, twindragon, terdragon) | generative-algorithms | verified (three turn constructions agree, no repeated edge or crossing, end point sqrt(2)^n, area tends to 1/2, boundary growth, four dragons around a point, twindragon loop, terdragon, 11 checks; Levy C curve, other folding sequences and plotter output untested) |
| Langton's ant, multi-colour ants (Turk-Propp rule strings), turmites | generative-algorithms | verified (first steps by hand, highway onset 9977 and period 104, 2-cell diagonal shift, reversibility, random starts escape, LLRR / RLLR symmetry, LRRRRRLLR square, colour = visits mod k, turmite isotropy, 1M steps in 0.2 s, 11 checks; hexagonal ants, absolute turmites and several ants untested) |
| Iterated function systems, chaos game and fractal flames (Barnsley fern, Sierpinski, restricted chaos games, Draves flames) | generative-algorithms | verified (fern maps contract and box, Sierpinski middle empty and dimension 1.585, chaos game vs deterministic IFS IoU 0.99, abs(det) probabilities vs equal ones, restricted square dimension 1.585, julia and spherical identities, bounded variations, colour index halving, log display ratio, flame search and vibrancy, 11 checks; density estimation, final transform, flame animation and GPU versions untested) |
| Halvorsen and Aizawa (Langford) flows, circulant flow equilibria | generative-algorithms | verified (Halvorsen cyclic symmetry exact, invariant line and its equilibria, exponents 0.685 / -0.008 / -4.877 summing to -3a vs arXiv's rough 0.696, a = 1.3 chaotic; Aizawa polar form r' = (z - b) r and theta' = d, invariant z axis, f breaks rotation, chaos at 0.95 vs a torus at 0.8, exponent sum = mean divergence; circulant flow equilibrium and eigenvalues match Rajagopal et al. to 5e-4; render stddev checked; the circulant flow's coexisting attractors untested) |
| Ikeda map (optical ring cavity attractor, period doubling, Lyapunov shrimp plane) | generative-algorithms | verified (complex = real form to 1e-15, det J = u_x u_y to 9e-16, u = 0.9 exponents 0.5087 / -0.7194 summing to 2 ln 0.9, periods 1..64 along u_x, flip points match the arXiv table to 9e-9 except its missing 4 -> 8 doubling at 0.654509, phi = 0.6 as printed gives no cascade, Feigenbaum ratios to 4.656, 65% chaotic Lyapunov plane, bounded disc; render stddev checked; the conservative u = 1 KAM picture and basins of attraction untested) |
| Henon attractor and Chirikov standard map (2D chaotic maps, KAM curves, islands) | generative-algorithms | verified (Henon det -0.3 to 1e-16, fixed points, inverse map, box dimension 1.240 vs Wikipedia 1.261 +- 0.003, correlation dimension 1.202 vs 1.21 +- 0.01, exponents 0.421 / -1.625 summing to ln 0.3, small-a fixed point; standard map det 1, 20-step time reversal to 3e-10, momentum fenced at K = 0.9 and free at K = 1.2, diffusion 64.2 vs K^2/2 = 67.5 at K = 11.62, entropy 1.620 vs ln 5; render stddev checked; other maps (Ikeda now has its own row), and the exact K_g by Greene's residue method, untested) |
| Roessler and Thomas chaotic flows (period-doubling sweep, cyclic symmetry, labyrinth chaos) | generative-algorithms | verified (Roessler equilibria residual 1.2e-14, one Poincare point at c = 4 and six at c = 12.8 with a = b = 0.1, unimodal maxima map, spectrum 0.072 / 0.000 / -5.38 summing to the mean divergence; Thomas equilibria on x = y = z with b x = sin x, pitchfork at b = 1, Hopf at 0.3290 and 0.1199 vs the paper's 0.329 and 0.1198, bit-exact cyclic symmetry, exponents sum to -3b to 1e-6, largest 0.059 vs the paper's 0.076 at b = 0.1, rms speed 1.216 vs sqrt(3/2) at b = 0, bounded orbits; render stddev checked; other flows untested; Aizawa and Halvorsen now have their own row) |
| Schottky groups and Indra's pearls (Moebius circle pairings, limit sets, Indra's necklace) | generative-algorithms | verified (pairing map takes circle onto circle and outside onto inside, Moebius images of circles are circles to 8e-12, loxodromic generators with fixed points in their circles, 4 * 3^(n-1) reduced words, no word up to length 6 is the identity, length-4 discs nested in their parents, disc area 1.15 -> 3e-4, fixed points and their images all inside leaf discs, box dimension 0.64 (our measurement), kissing commutator trace -2 to 1e-12, necklace discs all on the unit circle; render stddev checked; Grandma's recipe, Maskit and Riley slices, and the Apollonian gasket as a limit set untested) |
| Droste effect (straight and twisted, Escher Print Gallery spiral) | generative-algorithms | verified (source picture self-containing, double period ln s and 2 pi over exp, twisted picture repeats under zoom 3.7507 and turn 16.71 deg for s = 4, s = 256 gives 22.58 / 157.6 deg, s = 227 gives 22.4 / 153.8 deg vs the Leiden paper's about 22 / 154, no seam on the branch cut (wrong twist jumps 1.36), Cauchy-Riemann to 8e-10, spiral pitch atan(ln s / 2 pi), rendered image matches itself zoomed and turned (4.4/255 vs 40 the wrong way); render stddev checked; photo input and a GLSL shader version untested) |
| Integer sequences as pictures (Recaman arcs, Thue-Morse turtle / Koch curve, Collatz coral and stopping times) | generative-algorithms | verified (Recaman first 40 terms vs OEIS, first repeat 42 = a(20) = a(24), 852655 absent from the first 10^6 terms (smallest missing 1355), three Thue-Morse definitions and its recurrences agree on 16384 terms, overlap-free on 1024 terms, 010010 at bit 16, Prouhet-Tarry-Escott for k = 1..5, turtle end point (3^(j-1) - 3)/2 after 4^j symbols, Collatz 27 = 111 steps / 41 odd / peak 9232, stopping-time records below 10..10^6 match Wikipedia, all starts below 10^6 reach 1; render stddev checked; Recaman sonification and the Ulam-style Collatz graph untested) |
| Circle inversion (Steiner chains, Pappus chain, inverted raster pictures) | generative-algorithms | verified (involution 1.8e-15, circle image formula to 1.2e-14 over 50 circles, circles through the centre become lines, orthogonal circles fixed, angles flip sign, cross ratio goes to its conjugate, concentric inversions dilate by (r2/r1)^2, ring closure for (n, m) = (5,1) (9,1) (12,1) (7,2) (11,3), inverted chains close from 20 starts, centres on an ellipse, touching points on a circle, Pappus tangencies and h_n = n d_n for four arbelos; render stddev checked; Apollonian-style inversive fractals (Kleinian groups) and an interactive p5.js version untested) |
| Lorenz attractor (continuous chaotic flow, Lyapunov spectrum, Lorenz map, rho sweep) | generative-algorithms | verified (equilibria residual 1e-14, Hopf at 470/19 by eigenvalue bisection, 1 s tangent-map determinant matches exp(-41/3) to 1e-7, exact (-x, -y, z) symmetry, RK4 order 4.03, Lyapunov 0.910 / -0.001 / -14.58 summing to -41/3, Kaplan-Yorke 2.062 vs published 2.06 +- 0.01, twins separate at 17 s, thin tent-shaped Lorenz map with slopes 1.38 and -1.40, cusp cut-off predicts 99.9% of lobe switches, rho 0.5 and 15 limits; render stddev checked; 3D line rendering, Rossler and other flows, and a p5.js version untested) |
| Hitomezashi (sashiko stitch patterns from bit sequences) | generative-algorithms | verified (interior points have exactly two stitches, loops and border-ending paths, 6773 loops all with odd width and height, length 4 mod 8 and area 1 mod 4 as in Defant and Kravitz, all-zero bits give unit squares, two-colouring never conflicts, regions per cell 0.0738 vs (pi^2 - 9)/12 = 0.0725 at 400 x 400, bit flips shift stitches, loops of 59 sizes; render stddev checked; sewing-pattern export and curved (cylindrical) hitomezashi untested) |
| Percolation (site and bond, square / triangular / honeycomb, cluster labelling) | generative-algorithms | verified (labels match a flood fill on 12 grids, median spanning p 0.5935 / 0.5002 / 0.7127 vs the page's 0.5927 / 0.5 / 0.6970, bond crossing 0.535 at p = 1/2, spanning curve sharpens with size, largest-cluster share 0.007 vs 0.985 below and above, mass exponent 1.853 vs 91/48, power-law cluster sizes (tau 1.896 vs 187/91), sharp per-grid thresholds; render stddev checked; 3D lattices, invasion percolation and continuum percolation untested) |
| Fractal dimension by box counting (Koch, Sierpinski, carpet, Vicsek, Menger, Cantor, Minkowski sausage) | generative-algorithms | verified (log N / log s matches the page's 7 values, aligned box counts exact for Cantor, carpet, Vicsek and Menger in 3D, circle 0.991 and disc 1.981, drawn Koch 1.2737 at mid scales vs 1.083 at pixel scale, misaligned carpet 1.8646, Pascal mod 2 = Sierpinski with 3^m odd entries, Koch length x 4/3 and area to 8/5, Minkowski sausage 1.5019 aligned; render stddev checked; Hausdorff dimension proper, dragon boundary and random fractals untested) |
| Rosette groups and kaleidoscopes (mandala symmetry, C_n and D_n, two- and three-mirror kaleidoscopes) | generative-algorithms | verified (group orders n and 2n, D6 mirrors at 0-150 degrees, patterns invariant to 6e-15 with no extra symmetry, D_1 vs C_2 differ, kaleidoscope fold is D_n-invariant, Brewster's six angles give 8 to 20 images, 50 degrees overlaps, three-mirror triangles fold order-independently while 70-60-50 does not, crystallographic n; render stddev checked; a real-time shader version and four-mirror kaleidoscopes untested) |
| Isometric graphics (true isometric, 2:1 pixel art, tile maps, voxel scenes) | generative-algorithms | verified (equal foreshortening 0.8165 and 120-degree axes, 35.264-degree tilt three ways, 2:1 axes 26.565 deg and 116.565/116.565/126.870, 2:1 lines step exactly 2 px while 30-degree lines mix 1 and 2, screen-to-tile round trip 3.6e-15, diamond tiles cover once, (1, 1, 1) ambiguity, painter's order matches a ray cast off edges, face culling counts, occlusion order; render stddev checked; staggered maps, sprites taller than one tile and real-time engines untested) |
| Weaving drafts (threading, tie-up, treadling, drawdown; twill, satin, houndstooth) | generative-algorithms | verified (drawdown rule matches the Arizona notes' worked row, plain weave alternates on 2 shafts, twills need a + b shafts and step one end per pick, warp/weft-faced fractions 0.75 / 0.25 / 0.5, Z and S directions and the back reversing them, 5- and 8-harness satins with floats 4 and 7, regular satin moves found by weaving every move for n = 4..10, houndstooth blocks 32 solid + 32 striped, fabric analysis round trip, point-threaded diamonds mirror-symmetric; render stddev checked; Jacquard (one end per hook), double weave, overshot, real loom limits untested) |
| Prime spirals (Ulam spiral, Sacks spiral, Klauber triangle) | generative-algorithms | verified (spiral is a bijection with unit steps, start 41 gives the page's 40 primes 1523..1601 on one diagonal, Euler's polynomial prime for x = 1..40, every ray a quadratic with the page's b parity, odd primes on one checkerboard colour, 4x^2 - 2x + 41 is 6.66x as prime-rich (page: about 6.6), primes deviate per diagonal 7.0 vs 0.79 for random dots, Sacks squares on one axis and Euler's curve flattening at -128.02, Klauber rows and columns; render stddev checked; hexagonal and triangular number spirals untested) |
| Lissajous knots and billiard knots (with Alexander polynomials of any 3D curve) | generative-algorithms | verified (Alexander polynomial from a sampled diagram matches the unknot, trefoil, figure-eight, (2,5) and (3,4) torus knots; coprime frequencies never self-intersect, (2,4,3) does; odd and even symmetries to 1e-14; top-view crossings 2 nx ny - nx - ny; Delta(1) = +-1 and symmetric; all-odd polynomials perfect squares (18), even case squares mod 2 (5), Arf 0 (23); triangle-wave billiard knots match; render stddev checked; knot names beyond the polynomial (needs a knot table), Lissajous-toric knots and a tube mesh untested) |
| Self-avoiding walks (SAW counts, growing walks, pivot algorithm) | generative-algorithms | verified (exact counts c_0..c_10 with c_4 = 100, symmetry shortcut equals a full listing, growth ratio about 2.73, shortest trapping walk 7 moves, growing walks trapped after 69.6 steps vs the page's 71, straight-walk probabilities 0.04 and 1/27, pivot keeps walks self-avoiding and samples uniformly (chi-square 81.5 / 99), n^(3/4) growth fitted 0.758, wider than a random walk; render stddev checked; 3D lattices, other 2D lattices and Rosenbluth / PERM sampling untested) |
| Frieze groups (the 7 border and ribbon symmetries, Conway's footprint names) | generative-algorithms | verified (all 7 close with the expected operations per period, mirrors, glides and half-turns as in Wikipedia's table, strip functions exactly invariant under their groups and under nothing else (6 candidate operations x 7), 7 distinct operation sets, subgroup inclusions and spinning sidle's half-turns between its mirrors, footprint friezes symmetric pixel for pixel, footprints per period = group size; render stddev checked; colour-swapping friezes and friezes bent round a circle untested) |
| Evolutionary art (genetic algorithms, Karl Sims evolved expression images) | generative-algorithms | verified (phrase GA converges with population 150 and 1000, 0% and 10% mutation stall, exponential fitness halves the median, roulette selection chi-square 1.7, random expressions finite and round-trip through Lisp text, all six mutation kinds keep trees valid, rate per size, slight simplification drift, subtree crossover mixes parents, best score rises; render stddev checked; a clickable interactive breeding UI and 3D/animated genotypes untested) |
| Torus knots and tubes along curves (trefoil, (p, q) knots and links, rotation-minimising frames) | generative-algorithms | verified (curve on the torus and closed, gcd loops disjoint, axis-view crossings (p - 1) q for six knots, (3, 2) vs (2, 3) drawings, alternation of (2, q) only, q-fold symmetry, double reflection fourth order on a helix, twist 0.6 vs 16 mrad per step against Frenet, closed frame seamless and orthonormal, OBJ quad mesh; render stddev checked; other knot families (Lissajous, satellite) and GPU tube shaders untested) |
| Domain colouring (complex function plots, phase portraits) | generative-algorithms | verified (lightness rule and 1/f symmetry, sixth-root hues as on Wikipedia, argument principle on 5 circles, hue cycles of z^k read from pixels, modulus band counts, Cauchy-Riemann right angles, HSL vs OKLab luminance, essential singularity, zeros black; render stddev checked; Riemann sphere 3D view and animated deformations untested) |
| Wallpaper groups (the 17 plane symmetry groups, symmetric repeat patterns) | generative-algorithms | verified (all 17 close with the expected operations per cell, rotation orders limited to 1/2/3/4/6, patterns exactly invariant under their groups and under nothing else in their lattice family (170 pairs), 17 distinct operation sets, mirrors and glides as in Wikipedia's table, p3m1 vs p31m by mirror position, rotation orders seen in the pattern, orbifold costs 2, seamless repeat; render stddev checked; colour-swapping groups and Escher-style motif tiles untested) |
| Random walks (Brownian, Lévy flights, accept-reject steps, loop-erased walks, Wilson uniform spanning tree mazes) | generative-algorithms | verified (mean square distance n and 2 sigma^2 n, growth exponents 0.492 and 0.661 vs 1/2 and 1/alpha, Hill tail 1.516 vs 1.5, accept-reject density and rate, loop erasure self-avoiding and in order, Wilson spanning tree on 40 x 40, all 192 trees of a 3 x 3 grid equally likely, LERW exponent 1.261 vs 5/4, dead ends 28% vs 10%, Lévy coverage 1.3x; render stddev checked; self-avoiding walk growth and 3D walks untested) |
| Op art and moiré (compressed and bulging checkerboards, wavy line fields, moiré of gratings and rings) | generative-algorithms | verified (parallel-grating beat p1 p2 / abs(p1 - p2) exact on 3 pairs, rotated-grating spacing p / (2 sin(a/2)) within 1.2% and fringe direction, product makes the beat and the average does not, fringe speed s p_m / p_r, ring moiré matches cos(2 pi (r1 - r2) / p) with 48 fringes on a circle, compressed checker, one-to-one radial lens, wavy-line spacing rule exact, 50% black, SVG; render stddev checked; colour op art and animated moiré untested) |
| Wang tiles and autotiling (edge-matched tile sets, non-repeating seamless textures, corner / marching-squares tiles, 47-tile blob tileset) | generative-algorithms | verified (8/12/18-tile sets with two tiles per north-west pair, 200 x 200 scanline fills with every edge matching, even use of all tiles, no repeating shift, seamless edges and diagonal seams measured with and without feathering, corner tiles decode to the vertex grid and join across edges, 256 blob patterns reduce to 47 under the corner rule and stay closed under turns and mirrors, autotiled map uses all 47 with neighbours agreeing; render stddev checked; aperiodic sets (Culik 13), Poisson-disc tiles and game-engine import untested) |
| Phyllotaxis (Vogel sunflower spiral, golden angle, Fibonacci parastichies, pine cone and pineapple cylinder model, Fibonacci sphere lattice) | generative-algorithms | verified (golden angle value and even spacing, consecutive Fibonacci neighbour pairs growing outward, golden most even against 137.3/137.5/137.6, 144 deg gives 5 spokes, minimum spacing bounded for golden and crowding for 2/5, encyclic numbers, (5, 8, 13) and (3, 5, 8) hexagonal cylinders at the window ends, Fibonacci sphere bands and cap areas beat a lat-long grid; render stddev checked; the existing shader, regl, nannou and Unity phyllotaxis demos are decorative; 3D cone meshes untested) |
| Guilloché (banknote rosettes, geometric lathe, rose engine, straight-line engine, moiré) | generative-algorithms | verified (band curves stay inside and touch both envelopes, family mean on the band centre, exactly 2m crossings per pair, rosette and lathe symmetry equal to the frequency gcd, 7/3 wheel closes after 3 turns, rose-engine and line-engine closest approach match d - 2A|sin(dphi/2)|, moiré beat frequency by FFT, SVG polygons; render stddev checked; physical engraving and plotter output untested) |
| Apollonian gaskets (Descartes circle theorem, integral circle packings, tangent-circle fractals) | generative-algorithms | verified (real and complex Descartes exact on 8256 integer quadruples, tangency 2e-13, integer k and Gaussian-integer w, 8 residues mod 24, D2 and D3 symmetry, growth exponent 1.3061 vs dimension 1.3057, area fill, no overlaps from an arbitrary triple, swap equals inversion in the dual circle, random-inversion points on the gasket, SVG export; render stddev checked; lines as circles (strip packings) and p5.js version untested) |
| Escape-time fractals (Mandelbrot set, Julia sets, Burning Ship, Newton basins; smooth, distance and histogram colouring) | generative-algorithms | verified (known points, smooth count step 0.004 and bailout-independent, distance estimate within [b/4, b] on the exact disc and segment, cardioid/bulb/periodicity tests at 5% of the work, Julia connected for c in M and empty outside, inverse iteration on the boundary, Burning Ship asymmetry and real slice, Newton z^3 - 1 equal basins and Wada boundary, z^3 - 2z + 2 cycle, histogram hue stable; render stddev checked; perturbation deep zoom, GLSL version untested; the 3D Mandelbulb lives in glsl-shaders) |
| Mirror curves (sikku kolam, Chokwe sona / lusona, Celtic knot weaves around a grid of dots) | generative-algorithms | verified (gcd rule on 144 grids, every step used once, mirror join/split rule, one line after gcd - 1 joining mirrors, 2ab - a - b mirror sites, over/under alternates on 437 curves, rounded line clears the dots, 9 x 9 one-line kolam with 4-fold turn symmetry, odd/even/8-fold search result, single-path SVG, 11 checks; pulli kolam variants, hexagonal or triangular grids and physical plotting untested) |
| Marching squares (contour lines / isolines, topographic maps, metaball outlines) | generative-algorithms | verified (16-case table, interpolated circle error 0.008 vs 0.5 cells for midpoints, area and length within 0.2%, closed loops on a padded field, even-odd fill vs threshold IoU 0.98, nested levels never touch, metaball merge at 2 sqrt(2) r, saddle rule vs true centre 84/129, edge-keyed joining, 9 levels of 601^2 in 0.3 s, 11 checks; marching cubes (3D) and plotter output untested; GLSL metaballs.frag in glsl-shaders is the per-pixel shader version) |
| Maurer roses, rose curves (rhodonea), times-table circles (cardioid / epicycloid envelopes of chords) | generative-algorithms | verified (petals for integer and rational k, closing ranges, rose area, closed 361-point walk, vertex count from gcd(d, 360), d = 1 = rose, (n, 360 - d) mirror, chord envelope vs neighbouring-chord intersections, m - 1 cusps, single-path SVG, 11 checks; physical plot untested; string art and spirographs have their own rows) |
| Space-filling curves (Hilbert, Moore, Peano, Z-order / Morton, Gosper flowsnake, curve-order dithering) | generative-algorithms | verified (grid coverage with unit steps, Moore loop, bit interleaving, locality windows vs Z-order, aligned-block runs, block-exact dithering, Gosper 7^n steps, sqrt(7) scale and 19.1-degree turn, 11 checks; 3D Hilbert and plotter output untested; a JS turtle Hilbert sits in web-2d-and-cad) |
| Hyperbolic tilings ({p,q}, Poincaré disc, Escher Circle Limit style) | generative-algorithms | verified (per-pixel fold into the fundamental triangle in numpy: {p,q} condition, geodesic mirror, vertex angle and distance, inversion isometry, Gauss-Bonnet area, rotational symmetry, exponential layer growth; no motif warping, GPU shader or uniform tilings) |
| Photomosaics (image mosaics from a tile pool) | generative-algorithms | verified (generated tile pool and target in numpy: k x k colour signatures, nearest / greedy / optimal no-repeat assignment with an own Hungarian solver checked against brute force, shift-and-scale colour correction; no real photo pool, adjacency penalty or non-grid cells) |
| Mandelbulb (distance-estimated 3D fractal) | glsl-shaders | verified (power-8 GLSL shader with scalar-derivative distance estimate, orbit trap and soft shadow; numpy copy checked against escape-time membership: symmetry, bound, safe steps, no tunnelling, hits on the surface; shader hit mask matches numpy 99.99%; no Mandelbox, Julia bulbs or other powers) |
| Physarum / slime-mould transport networks | generative-algorithms | verified (Jones multi-agent model in numpy: sensing rule, deposit bookkeeping, network vs sensor-blind control, RA/SA mesh size, food routing; no GPU version) |
| F3 (Form From Function, Reza Ali) | web-2d-and-cad | partial (own F3-style SDF modeller: live-coded scene file, blends, morphs, materials, sphere-traced preview, watertight STL/OBJ export verified; F3 itself untested, off sale since 2020) |
| ShaderTool, KodeLife, glslViewer | glsl-shaders | partial (glslViewer and KodeLife wrappers compile; glslViewer one-file multipass checked with a headless stand-in; ShaderTool's HLSL side covered by `glsl-to-hlsl.mjs`, all 10 ports pixel-identical through glslang's HLSL front end + spirv-cross; none of the three apps run) |
| Syphon / Spout / NDI | visual-programming-and-av-tools | partial: Spout-style sender/receiver handshake over shared memory (names, active sender, frame count, resize, lock) run between two processes; real GPU sharing and NDI untested |
| ISF | visual-programming-and-av-tools | verified |
| shoebot, DrawBot, basil.js | typography-and-textmode | partial (DrawBot API via drawbot-skia and shoebot rendered and verified; basil.js notes only, needs InDesign) |
| Klak | visual-programming-and-av-tools | partial: KlakMath ported to Python and checked (XXHash vs XXH32, spring and exponential tweens, noise, from-to); Unity and the other Klak packages untested |
| Konstrukt | generative-algorithms | partial (own Konstrukt-style seamless SVG pattern generator verified; Konstrukt binary not run here) |

## awesome-creative-coding: Learning sections

| Section | Where it lands | Status |
|---|---|---|
| Books, Online Books, Courses, Videos, Talks | not code; key ideas folded into the skills' references | reference |
| Articles: Shaders, OpenGL, WebGL | glsl-shaders, webgpu-wgsl, threejs | verified |
| Articles: Canvas | p5js, web-2d-and-cad | verified |
| Articles: Hardware | physical-computing | partial |
| Interactive explainers | generative-algorithms, glsl-shaders | verified (techniques reimplemented) |
| Cheat sheets | each skill's `references/` | reference |
| Math (easing, lerp, vectors, matrices, Perlin noise, image kernels, L-systems, random shepherding) | generative-algorithms, web-motion-ui (`motion-math.js`), glsl-shaders | verified |
| Machine Learning, Computer Vision, AI (ml4a, ml5.js, TensorFlow.js, Teachable Machine, Wekinator, Tesseract.js, Runway) | creative-ml, computer-vision-input | partial (CPPN, NCA, latent walks, kNN, Wekinator/GRT-style ND-DTW gesture recognition (templates, mu + 2 sigma null rejection, stream with hold-off; 14 checks), TF.js parity and Tesseract.js OCR in Node verified; hosted tools reference only) |
| Inspiration, Events, Museums, Schools, Blogs, Communities, Related | not implementable | out of scope |

## React Bits

React Bits code is MIT + Commons Clause and may not be redistributed, ported or bundled.
The web-motion-ui skill therefore holds original implementations of the same effect
categories and points to React Bits' own CLI for the real components.

| React Bits category | Skill | Status |
|---|---|---|
| Text Animations (split, blur, scramble, shiny, glitch, rotating, count-up, scroll reveal ...) | web-motion-ui | verified (SSR + jsdom interaction tests) |
| Animations (cursor trails, magnet, click spark, pixel transition, fade, ...) | web-motion-ui | verified |
| Components (cards, docks, galleries, carousels, masonry, ...) | web-motion-ui | partial (rendered in jsdom, not in a browser) |
| Backgrounds (aurora, waves, particles, iridescence, ...) | web-motion-ui, glsl-shaders | verified (10 shaders rendered headless) |
| Installing the real React Bits components | web-motion-ui | reference (`npx shadcn@latest add @react-bits/<Name>-TS-TW`) |

## Categories beyond the two lists

| Category | Skill | Status |
|---|---|---|
| Generative algorithms (noise, flow fields, L-systems, DLA, RD, WFC, packing, Physarum, ...) | generative-algorithms | verified |
| Plotter and laser line art | plotter-svg | verified |
| TSP art / continuous-line drawings (weighted Voronoi stippling, travelling-salesman tour, 2-opt, B-spline line) | plotter-svg | verified (Lloyd convergence, jump-flood Voronoi vs brute force, empty highlights, density vs tone, even spacing, tour permutation, 2-opt optimality and no crossings, small-instance optimum, B-spline smoothness, one closed path per pen, 11 checks; Lin-Kernighan, photographs and a physical plot untested) |
| Projection mapping math | projection-mapping | verified |
| Audio-reactive visuals | audio-reactive | verified |
| Camera input and tracking | computer-vision-input | partial (MediaPipe needs a browser) |
| Slit-scan, strip photography, time displacement | computer-vision-input | verified on synthetic video with known motion (strip widths and crossing times, delay maps, rolling-shutter lean, ring buffer, OpenCV file round trip); no live webcam |
| Export and delivery (MP4, ProRes, GIF, print) | export-and-delivery | verified |
| Data art and information design | data-art | verified |
| Typography, ASCII and pixel art | typography-and-textmode | verified |
| Word clouds (tag clouds, Wordle / d3-cloud layout) | typography-and-textmode | verified (no shared or touching pixels with padding 1, all inside, largest first with monotone sizes, 32-pixel packed collision agrees with a plain test on 2000 probes, largest word near the centre, spiral stretched to the aspect, rectangular spiral works too, words that do not fit are dropped, rotated masks, 22.5% ink; render deterministic; d3-cloud itself (needs a browser canvas) and word lists counted from real text untested) |
| Physics for art and UI | physics-simulation | verified |
| Double pendulum (chaos, Lyapunov exponent, time-to-flip map) | physics-simulation | verified (rod kinetic energy against direct integration, energy drift 4.5e-8, RK4 order 4.00, time reversal, mirror symmetry, normal modes 2.680 / 7.189 rad/s, 1e-9 twins grow 1.8e10 vs 8.3, Lyapunov 1.36 vs 0.076 /s, no flips inside the derived energy bound and 99% flips far outside, point-symmetric flip map; render deterministic; point-mass and 3D variants untested) |
| Magnetic pendulum (fractal basins of attraction over three magnets) | physics-simulation | verified (stable rest points, frictionless energy drift 1.6e-9, energy falls at a |v|^2, RK4 order 4.02, all starts settle, equal basin shares, 120-degree and mirror symmetry on 3000 starts, stopping rule matches a 120 s run, uncertainty exponent 0.870 (boundary dimension 1.13, varies 0.72-0.87 with the sample), third basin found on 79/80 boundary segments (Wada test); render stddev checked; GPU shader version and more magnets or uneven strengths untested) |
| 2D vector graphics and parametric CAD | web-2d-and-cad | verified |
| GPU compute | webgpu-wgsl | verified |
| Blender / DCC scripting | web-3d-engines-and-dcc | verified when a bpy venv is present |
| Creative ML | creative-ml | partial |
| XR, 360 and dome content, spatial audio | xr-and-spatial | partial (image math verified; first-order Ambisonics (AmbiX/FuMa, rotation, ring decoders with rE/rV) and 2-D VBAP verified, 12 checks; WebXR pages syntax only, real speakers and binaural untested) |
| Physical computing and show control | physical-computing | partial (show timecode LTC/MTC verified against libltc; real hardware untested) |

## Gap queue

The daily knowledge routine takes the first open item, adds a runnable example where the
environment allows it (or a sourced reference where it doesn't), updates the row above and
logs it in `docs/learning-log.md`.

When only blocked items are left, a run picks a `reference` or thin `partial` row above that can be run here.

1. Real-browser checks for the partial rows (blocked here: browser downloads are disabled in this environment; needs a checker with a browser)
