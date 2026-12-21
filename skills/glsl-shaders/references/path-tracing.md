# Path tracing in a fragment shader

A path tracer estimates the light reaching each pixel by following random paths from the camera and
averaging. Each pixel runs SPP independent paths inside one shader pass (`examples/path-tracer.frag`).

## The loop
```
L = 0, beta = 1                         // radiance so far, path throughput
repeat up to MAX_DEPTH:
  hit = trace(ray)
  if miss:  L += beta * sky(dir); stop
  L += beta * emission(hit)
  pick a new direction d with pdf p;  beta *= brdf * cos / p
  after a few bounces: survive with probability q, else stop; beta /= q   (Russian roulette)
```
- **Cosine-weighted diffuse bounces** (direction = normal + random unit vector, normalised) have
  pdf = cos/pi, so for a Lambertian surface `beta *= albedo` exactly. Uniform hemisphere sampling has the
  same mean but noise: the furnace check measured 11.6 levels against zero.
- **Russian roulette** keeps the answer unbiased: inside a closed emitting sphere it gave E/(1-a) to 0.06%,
  the same as 48 fixed bounces, at the cost of extra noise.
- **Self-hits**: start the next ray a little off the surface (`p + n * 1e-4`, with n facing the incoming ray)
  or ignore hits with t below an epsilon (1e-3 in Ray Tracing in One Weekend). Without either, the furnace
  sphere lost 60% of its light.

## Random numbers in GLSL ES 1.00
No integers or bit operations, so either hash floats or run small LCGs whose products stay below 2^24
(exact in float32). The example combines three (Wichmann-Hill). Avoid `fract(sin(big))`: at 1e7 the float32
step is 1.0, so neighbouring seeds collapse.

## Checks that need no reference image
- **Furnace**: a diffuse object in a uniform sky of radiance 1 must come out exactly albedo (for a convex
  object every bounce escapes). Any loss means a bug.
- **Closed emitting sphere** (emission E, albedo a): D bounces give E(1 - a^D)/(1 - a), infinite bounces E/(1 - a).
- **Convergence**: RMS error against a high-sample render with another seed should halve for every 4x samples.
All three are in `scripts/check_path_tracer.py`.

## Beyond this example
Light sampling (next event estimation) and multiple importance sampling make small lights cheap; progressive
accumulation over frames needs a float buffer (`mix(prev, cur, 1/(frame+1))`, see `multipass-feedback.md`);
the 8-bit buffers of this repo's renderer can't hold it. Glass needs Fresnel and refraction.
