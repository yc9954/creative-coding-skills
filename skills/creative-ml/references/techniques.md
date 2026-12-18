# Techniques: ML as an art material (no pretrained weights needed)

## CPPN - compositional pattern-producing network (`examples/cppn.py`)
- A small random MLP queried once per pixel: inputs `(x, y, r = sqrt(x^2+y^2))` (+ a latent `z`), output RGB
  through a sigmoid. hardmaru's 2016 TensorFlow demo: unit-gaussian weights, `tanh` layers of width 32, sigmoid
  out; mixing in `sin`/softplus layers gives different textures; the image can be rendered "at very high
  resolution, limited by memory" and zoomed because the network is a continuous function of position.
- Knobs that matter (measured here): weight scale (busy vs smooth), input gain (feature size), activation mix,
  `z` scale. Std-normalised weights (`/sqrt(fan_in)`) with scale 1.6 gave an almost flat gradient; scale 3 gave
  the classic marbled CPPN look (`gallery/creative-ml/cppn.png`).
- Resolution independence is literal: a 1024 px render box-filtered to 256 px differs from a direct 256 px render
  by 0.07/255 on average (p99 0.52/255). Use pixel-centre coordinates and normalise by the shorter side so every
  resolution and aspect sees the same function. Print size: render tiles with `center`/`zoom` (the browser example
  tiles a 4096 px PNG in 512 px pieces to bound memory).
- Animate: move `z` (see latent walks), add `t` as an input, or rotate (x, y) before the network.

## Latent walks: lerp vs slerp (`examples/latent_walk.py`)
- Gaussian latents of dimension d concentrate near norm sqrt(d) (512-d: mean 22.627 vs sqrt(d) 22.627).
  Linear interpolation midpoints fall to ~0.71 sqrt(d) (15.98) - off the "shell" where the model was trained,
  which often looks washed out. Slerp keeps the norm (22.60) and moves along the great circle. White (2016)
  recommends slerp for exactly this reason (samples stay close to the prior, look sharper).
- Seamless loops: orthonormalise two latents u, v and walk `sqrt(d) * (cos 2 pi t * u + sin 2 pi t * v)`;
  frame 0 and frame N are identical (diff 9e-15 here). For GANs/VAEs/diffusion init noise the same maths applies.
- Walk speed: constant angular velocity looks even; ease at keyframes; for music sync map tempo to t.

## Small autoencoder (`examples/autoencoder.py`)
- Pure numpy, 576-128-6-128-576, tanh, sigmoid output, BCE loss, Adam. On 3000 generated circles/squares/
  triangles: train BCE 0.281 (epoch 1) -> 0.053 (epoch 60); held-out 0.055; MSE 0.0046 vs 0.112 for
  predicting the mean image. Squares come back with rounded corners: a 6-d latent and a dense net smooth shapes.
- Use for: morphing between your own drawings, "neural sketch" interpolation strips, learning a latent you can
  drive with sensors. For bigger images use a conv AE/VAE in PyTorch or TF.js; keep the dataset your own.

## Neural Cellular Automata (`examples/nca.py`, `examples/nca_train.py`)
- Mordvintsev et al., distill.pub 2020: 16 channels (RGBA + 12 hidden); perception = identity + Sobel x/y of all
  channels (48 values); 1x1 dense 48->128 ReLU -> 16 with the last layer zero-initialised; stochastic update with
  fire rate 0.5; alive masking (3x3 max-pool of alpha > 0.1); L2 loss on RGBA; per-variable gradient L2
  normalisation; BPTT over 64-96 steps; sample pool of 1024, batch 32, worst sample reseeded; damage training
  erases circles from the 3 best samples. ~8K parameters.
- This repo's CPU version: 12 channels, 48 hidden (2352 params), 24x24 grid, pool 128, batch 8, 24-40 steps,
  900 iterations (~2 min on 4 cores), hand-written backprop (finite-difference check: worst rel. err 1e-4).
  Results: loss 0.052 -> 0.018; grown MSE 0.0116 vs 0.079 for an empty canvas; after a circular cut 0.0210 ->
  0.0155 after 96 more steps; still 0.0180 after 500 steps (no explosion). It regrows a recognisable flower but
  stays fuzzy - train longer (thousands of iterations, larger batch, torch/GPU) for crisp results.
- Art uses: grow logos/glyphs, interactive damage with the mouse (erase cells in the browser), texture NCAs
  (style loss instead of a target image), run the trained update rule as a fragment shader (glsl-shaders skill).

## Neural style transfer (pointer)
- Gatys et al. 2015: a deep network's features separate content and style; an optimisation recombines the content
  of one image with the style of another. Needs a pretrained CNN (e.g. VGG) - not shipped here. Fast feed-forward
  variants and img2img diffusion (references/generative-pipelines.md) are the practical routes today.

## Interactive mapping a la Wekinator (`examples/wekinator_mapping.py`)
- Wekinator (Fiebrink, 2009): free tool that sits between inputs and outputs over OSC; you record examples
  (pose -> sound), train, run; modes: classification, continuous (regression), dynamic time warping. Its outputs
  are sent as `/wek/outputs` to port 12000 (ChucK example); inputs commonly go to `/wek/inputs` on port 6448.
- Do the same in code: record ~40 frames per class, standardise features, kNN (k=5) for presets; small MLP for
  continuous parameters with sigmoid outputs in 0..1. Synthetic test here: kNN 99.2 % held-out accuracy (4
  gestures, 8 features), MLP MAE 0.006 vs 0.175 for a constant guess vs 0.032 for 3-NN regression from 60 demos.
- Practice: record examples at the performance position and lighting; include "nothing" as a class; retrain
  live; smooth outputs (One Euro, see computer-vision-input) before mapping to sound.

## Gestures over time: N-dimensional DTW (`examples/dtw_gestures.py`)
- Wekinator's DTW mode and the Gesture Recognition Toolkit's DTW classifier match a live window against one
  template per gesture and fire when it is close enough. Gillian, Knapp & O'Modhrain (NIME 2011) describe it:
  Euclidean distance across all N channels per step; accumulated cost of the best warp path divided by the path
  length; Sakoe-Chiba band as a percentage of the length; template = the training take with the lowest mean
  distance to the others; threshold `tau = mu + gamma*sigma` of the template's distances to its other takes
  (sigma with M-2 in the denominator), gamma about 2, tuned live (their stream test used 5); farther -> null.
- Pre-processing in the paper: per-channel min-max scaling, optional z-normalisation (offset/size invariance),
  downsampling by 5 with a rectangular FIR; the same chain when computing thresholds and when classifying.
- Paper numbers: ~99 % 10-fold accuracy on cut-out gestures; 75 % with 3 examples per gesture, 92 % with 20;
  74-84 % on continuous streams, mostly real gestures rejected as null rather than confused.
- Our synthetic run (3 gestures, 2 channels, 12 takes each): 95 % held-out, every scribble rejected, 6/6 stream
  gestures found once with a hold-off; the gamma sweep and the z-norm vs min-max case are in SKILL.md.
