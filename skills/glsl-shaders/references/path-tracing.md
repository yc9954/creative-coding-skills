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

## Light sampling and MIS
- **Next event estimation**: at each diffuse vertex pick a point q on the light, cast one shadow ray, and add
  `beta * (albedo/pi) * Le * cos_surface / p_light`, where the area density 1/A becomes a solid-angle density
  `p_light = d^2 / (cos_light * A)`. A ray that then hits the light by BSDF sampling must not add its emission
  again (or only with its MIS weight).
- **MIS**: keep both estimates and weight each by the power heuristic, `w = p_this^2 / (p_this^2 + p_other^2)`
  (pbrt hard-codes exponent 2). Camera rays and rays after a mirror bounce add emission with weight 1, since
  light sampling could not have made those paths.
- Measured (`check_path_tracer.py`): for a small light, light sampling and MIS cut the RMS error 6.6x against
  BSDF sampling; for a big light 0.1 above the floor, light sampling alone is 80x worse than BSDF sampling and
  MIS sits between (8.9 vs 2.1 levels). MIS is the safe default when you don't know the scene.
- Checking it: a diffuse floor lit only by a rectangle has `L = albedo * Le * F`, F the point-to-rectangle form
  factor (corner formula, superposed for any position).

## Glass
- At each surface: relative index eta = n_from / n_to (flip it when the ray hits from inside), Fresnel
  reflectance F from the exact dielectric formula (`F = (r_s^2 + r_p^2)/2`), F = 1 when sin^2(theta_t) >= 1
  (total internal reflection). Reflect with probability F, otherwise refract: the path weight stays 1.
- Absorption: when a ray hits glass from inside it has crossed the glass, so multiply by `exp(-sigma * t)`.
- Refract with the cos(theta_t) you already computed for F, and normalise the sphere normal and reflected
  directions. The glass furnace (lossless glass in a white sky must come out exactly 1) catches every slip.
- Slab check (no reference image needed): head-on transmittance `(1 - R)^2 a / (1 - R^2 a^2)` with
  `R = ((n - 1)/(n + 1))^2` and `a = exp(-sigma d)`, which is `(1 - R)/(1 + R)` for clear glass.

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
Caustics under glass come only from BSDF paths here (the shadow ray treats glass as opaque), so they stay
noisy; several lights need a light-selection pdf; glossy surfaces are where MIS pays off most; progressive
accumulation over frames needs a float buffer (`mix(prev, cur, 1/(frame+1))`, see `multipass-feedback.md`);
the 8-bit buffers of this repo's renderer can't hold it. Glass needs Fresnel and refraction.
