---
name: creative-ml
description: Uses machine learning as an art material - CPPNs (compositional pattern-producing networks) for infinite-resolution abstract images, Neural Cellular Automata that grow and regenerate, latent-space walks (slerp vs lerp, seamless loops), small autoencoders on your own drawings, Wekinator-style interactive mapping (kNN / MLP from sensor features to synth or visual parameters, DTW gesture-over-time recognition, OSC), TensorFlow.js and ml5.js 1.x in the browser, Teachable Machine, Tesseract.js OCR, and image/video generation (diffusers, ComfyUI, hosted APIs) as one stage of a pipeline, plus dataset ethics. Pure-numpy examples, no pretrained weights. Use when the user says "machine learning art", "AI art", "neural art", "CPPN", "neural cellular automata", "NCA", "latent space walk", "slerp", "autoencoder", "Wekinator", "interactive machine learning", "ml5", "TensorFlow.js", "Teachable Machine", "style transfer", "diffusion pipeline", "ComfyUI", "Runway", "머신러닝 아트", "AI 아트", "뉴럴 아트", "뉴럴 셀룰러 오토마타", "잠재 공간", "생성 AI 파이프라인".
---

# Creative ML: machine learning as an art material

## When to use
- Images or motion *made by* a network: CPPN fields, NCA growth, latent walks, AE morphs.
- Interactive pieces where a model *maps* input to output (gesture -> sound, sensor -> visuals), trained live.
- Putting a diffusion / video model into a pipeline without giving up control (procedural source -> model -> output).
- Not for webcam body/hand/face tracking itself -> **computer-vision-input** skill (MediaPipe, ml5 pose/hands,
  optical flow). Shader ports of an NCA/CPPN -> glsl-shaders skill. Sound synthesis -> sound-and-livecoding.

## Quick start
```bash
python3 examples/cppn.py out/                 # 1024 px CPPN + 4x zoom re-render + weights JSON
python3 examples/latent_walk.py out/          # lerp / slerp / loop rows through the CPPN latent
python3 examples/autoencoder.py out/          # numpy AE on generated shapes: recon + latent morph strip
python3 examples/wekinator_mapping.py out/    # kNN presets + MLP regression from "sensor" features
python3 examples/dtw_gestures.py --selftest   # gesture-over-time recognition (ND-DTW, null rejection, stream)
python3 examples/nca_train.py out/            # train a Neural CA on CPU (~2 min), grow, damage, regrow
bash scripts/verify.sh                        # everything + checks -> <repo>/gallery/creative-ml
```
Browser: serve `examples/` (`python3 -m http.server`) with `cppn_weights.json` next to `cppn-tfjs.html`.
Look at every PNG before calling a result done.

## Workflow
1. **Pick the role of the model**: generator (CPPN, NCA, AE decoder, diffusion), mapper (kNN/MLP), or reader
   (OCR, classifier). Generators want control knobs; mappers want good training examples; readers want robust input.
2. **Start tiny and seeded**: numpy or TF.js models of a few KB run per frame anywhere and are reproducible.
   Seed every RNG (`np.random.default_rng(seed)`); save weights next to outputs.
3. **Expose knobs**: latent `z`, weight scale, input gain, time input, fire rate - map them to UI / MIDI / sensors.
4. **Verify numerically** (loss goes down, held-out accuracy, round trips), then look at the images.
5. **Scale up only where it pays**: torch/GPU for a crisp NCA, diffusion for texture - keep the procedural core.
6. **Document data and models** (source, licence, consent, seeds) before showing the work.

## Core patterns
CPPN (`examples/cppn.py`): pixel-centre coords normalised by the short side, inputs `(x, y, r) * gain` + `z`,
layers alternating `tanh` / `sin`, sigmoid RGB. Weight scale ~3 / sqrt(fan_in) gives the marbled look; ~1.6 is flat.
```python
x, y = coords(w, h, center=(cx, cy), zoom=k)     # same function at any resolution / zoom
rgb = cppn(x, y, z, weights)                      # (h, w, 3) in 0..1
```
Slerp (`examples/latent_walk.py`): `u = (sin((1-t)w) a + sin(t w) b) / sin w` on unit vectors, norms
interpolated; loop: `sqrt(d) * (cos 2pi t * u + sin 2pi t * v)` with u, v orthonormal.
NCA (`examples/nca.py`): perceive `[s, sobel_x(s), sobel_y(s)]` -> dense ReLU -> zero-init dense -> `s += ds *
(rand < 0.5)` -> alive mask `maxpool3(alpha) > 0.1` before and after. Train from a pool, reseed the worst sample,
damage the best ones, normalise each gradient, Adam.
Mapping (`examples/wekinator_mapping.py`): standardise features with the training mean/std; kNN (k=5) vote for
presets; MLP with sigmoid outputs for continuous params in 0..1; send `/wek/outputs`-style OSC.
Gestures over time (`examples/dtw_gestures.py`, Wekinator's DTW mode / GRT DTW after Gillian 2011): min-max
scale with training ranges, moving-average downsample by 5, ND-DTW (Euclidean per step, cost / path length,
Sakoe-Chiba band 20 %); template per gesture = the take with the lowest mean distance to the others; reject as
null when `d > tau = mu + gamma*sigma` (gamma 2); stream = window per gesture every 10 samples + hold-off.
TF.js (`examples/cppn_tf.js`): core ops inside `tf.tidy`, `tf.browser.toPixels(img, canvas)`, dispose results.
ml5 1.x (`examples/ml5-regression-sketch.js`): `ml5.neuralNetwork({task: 'regression'})`, `addData`,
`normalizeData`, `train({epochs}, done)`, `predict(input, results => results[i].value)`.
Pipelines: `examples/diffusers_img2img_loop.py` (fixed seed, low strength, provenance file),
`examples/comfyui_submit.py` (patch API-format graph, POST /prompt, poll /history, GET /view).

## Gotchas
- CPPN too smooth or too noisy -> weight scale and input gain, not resolution. Sigmoid outputs saturate: that
  is the look; for softer palettes map the output through a colour ramp.
- Lerp between Gaussian latents passes through low-norm "grey" regions (512-d midpoint norm 0.71 of normal).
- The NCA is fragile: zero-init last layer, gradient normalisation and the alive mask all matter; train with
  damage or it won't regenerate; long runs can drift (check 500+ steps). CPU training here gives a fuzzy result.
- Backprop by hand: always run a finite-difference gradient check (`nca.grad_check()`) before trusting training.
- Autoencoders blur and round corners; a tiny latent can't hold position + size + shape exactly.
- Wekinator-style models learn the lighting / mounting of the rehearsal: record examples in show conditions,
  include an idle class, smooth outputs.
- DTW gestures: gamma trades misses for false triggers (here 27 % of real takes rejected at gamma 0.5, 4 % at 2,
  0 % at 4); a sliding window fires on several overlapping windows per gesture unless you hold off after a hit;
  min-max scaling rejects the same gesture done bigger or elsewhere (z-normalise for that, but then a near-still
  window is blown up to unit variance); pre-process identically when training and when running.
- ml5 0.x tutorials use `(error, results)` callbacks; 1.x passes results only. tfjs in Node without
  `tfjs-node` is slow (fine for tests). First GPU inference stalls - warm up.
- Never commit API keys; browsers must not hold provider keys. Gated model licences differ per checkpoint.
- Diffusion on frame sequences flickers; keep the seed, lower strength, use ControlNet / video models.

## Where to look next
- `references/techniques.md` - CPPN, latent walks, AE, NCA (paper vs this repo's numbers), style transfer, Wekinator.
- `references/browser-ml.md` - TF.js, ml5 1.x, Teachable Machine, Tesseract.js, performance.
- `references/generative-pipelines.md` - diffusers, ComfyUI API, hosted APIs and keys, dataset ethics checklist.
- `references/sources.md` - every URL / package actually read.
- Examples: `cppn.py`, `latent_walk.py`, `autoencoder.py`, `wekinator_mapping.py`, `dtw_gestures.py`, `nca.py` + `nca_train.py`,
  `cppn_tf.js` + `test_cppn_tfjs.mjs` + `cppn-tfjs.html`, `ml5-regression-sketch.js`,
  `diffusers_img2img_loop.py`, `comfyui_submit.py`.

## Verification status
Command run: `API_CHECK=1 bash skills/creative-ml/scripts/verify.sh` (Linux, Python 3.13, numpy 2.5, Pillow,
OpenBLAS 4 threads, Node 22, @tensorflow/tfjs 4.22.0; no GPU, no browser) -> `verify: ALL PASSED`:
- CPPN: two runs pixel-identical; 1024 px box-filtered to 256 vs direct 256 render: mean 0.069/255, p99 0.52/255.
- Latent (512-d): endpoint norm 22.627 (sqrt d 22.627); lerp midpoint 15.98, slerp midpoint 22.60; unit-vector
  slerp norm deviation 3e-16; loop closure 9e-15.
- Autoencoder: train BCE 0.281 -> 0.053 (60 epochs), held-out 0.055, MSE 0.0046 vs 0.112 mean-image baseline.
- Mapping: kNN-5 held-out accuracy 0.992 (1-NN 0.985, chance 0.25); MLP MAE 0.0062 vs 0.175 constant, 0.032 3-NN.
- DTW gestures (`dtw_gestures.py --selftest`, 14/14): tempo-warped circle 0.051 vs lockstep 0.683; band 0..40 %
  never raises the cost; offset cost 0.424 at 30 and 90 samples (raw 12.7 vs 38.2); template = argmin mean
  distance; tau matches mu + 2 sigma (M-2); held-out 0.95 (3 gestures x 20); scribbles rejected 1.00 (0.00 with no
  threshold); z-norm accepts a 2.5x moved circle that min-max rejects; downsample 5 -> 400 vs 10100 cells, same
  accuracy (0.87 at 6 examples); stream 6/6 gestures, 0 false, 11 events without hold-off.
- NCA: gradient check worst rel. err 9.8e-5; loss 0.052 -> 0.018 (900 iters); grown MSE 0.0116 vs empty 0.079;
  damaged 0.0210 -> regrown 0.0155; 0.0180 after 500 steps. Same numbers on a repeat run (same thread count).
- TF.js CPPN (Node, cpu backend) vs numpy with the same weights: max abs diff 3.0e-6; 0 tensors leaked.
- Syntax: `node --check` of the ml5 sketch, `cppn_tf.js`, the inline module of `cppn-tfjs.html`; Python parse
  of the diffusers / ComfyUI scripts; no hard-coded keys. ml5@1.5.1 API names found in the published bundle.
- Tesseract.js 7.0.0 in Node, offline model from @tesseract.js-data/eng: clean words 20/20 (box IoU >= 0.98),
  identical output twice; faint ink 160-215 missed raw, all read after flat-field + threshold; a 90-degree
  word read only from the 270-degree pass (conf 95). `examples/ocr/run_ocr.sh`.
- All 8 PNGs non-blank and visually inspected.
Untested: anything in a real browser (TF.js WebGL, ml5 training UI, Teachable Machine models, Tesseract.js in a
browser worker), handwriting OCR,
diffusers / ComfyUI / Runway runs (no GPU, weights, server or keys), PyTorch (not installed), OSC sending to a
real Wekinator, Wekinator's or GRT's own DTW (our model follows the paper; their defaults may differ), and NCA
training at paper scale.
