# Noise, hashing, fBm, Voronoi, domain warping

All GLSL blocks in this file are concatenated and compiled for GLSL ES 1.00 and 3.00 by
`scripts/verify.sh` (they share one namespace, so names are unique). Copy what you need.

## Hashes (pseudo-random from coordinates)

`sin`-based hashes are short and fine for art, but precision differs between GPUs (results can
change on mobile / `mediump`). The `fract`-only hash avoids large `sin` arguments.
Integer/bitwise hashes (PCG, xxhash) need `uint` and bit ops: GLSL ES 3.00 only.

```glsl
float hash12(vec2 p){                       // vec2 -> float, no sin()
  vec3 p3 = fract(vec3(p.xyx)*0.1031);
  p3 += dot(p3, p3.yzx + 33.33);
  return fract((p3.x + p3.y)*p3.z);
}
vec2 hash22(vec2 p){                        // vec2 -> vec2 in [0,1)
  vec3 p3 = fract(vec3(p.xyx)*vec3(0.1031, 0.1030, 0.0973));
  p3 += dot(p3, p3.yzx + 33.33);
  return fract((p3.xx + p3.yz)*p3.zy);
}
float hashSin(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233)))*43758.5453); } // classic
```

## Value noise (smooth interpolation of random lattice values), range [0,1]

```glsl
float valueNoise(vec2 p){
  vec2 i = floor(p), f = fract(p);
  vec2 u = f*f*(3.0 - 2.0*f);               // smoothstep fade; quintic: f*f*f*(f*(f*6.0-15.0)+10.0)
  return mix(mix(hash12(i), hash12(i + vec2(1.0, 0.0)), u.x),
             mix(hash12(i + vec2(0.0, 1.0)), hash12(i + vec2(1.0, 1.0)), u.x), u.y);
}
```

## Gradient (Perlin-style) noise, range about [-0.7, 0.7]

Random gradient per lattice corner, dot with offset, quintic fade. Less blocky than value noise.

```glsl
vec2 grad2(vec2 i){ return normalize(hash22(i)*2.0 - 1.0 + 1e-4); }
float gradientNoise(vec2 p){
  vec2 i = floor(p), f = fract(p);
  vec2 u = f*f*f*(f*(f*6.0 - 15.0) + 10.0);
  float a = dot(grad2(i), f);
  float b = dot(grad2(i + vec2(1.0, 0.0)), f - vec2(1.0, 0.0));
  float c = dot(grad2(i + vec2(0.0, 1.0)), f - vec2(0.0, 1.0));
  float d = dot(grad2(i + vec2(1.0, 1.0)), f - vec2(1.0, 1.0));
  return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}
```

## Simplex noise 2D (Ashima Arts / Stefan Gustavson, MIT license), range about [-1, 1]

Verbatim algorithm from github.com/stegu/webgl-noise `src/noise2D.glsl`
(Copyright (C) 2011 Ashima Arts, MIT License — keep this notice when you copy it).
Texture-free, valid in ES 1.00. 3D/4D versions are in the same repo (`noise3D.glsl`, `noise4D.glsl`).

```glsl
vec3 mod289(vec3 x){ return x - floor(x*(1.0/289.0))*289.0; }
vec2 mod289(vec2 x){ return x - floor(x*(1.0/289.0))*289.0; }
vec3 permute(vec3 x){ return mod289(((x*34.0) + 10.0)*x); }
float snoise(vec2 v){
  const vec4 C = vec4(0.211324865405187, 0.366025403784439, -0.577350269189626, 0.024390243902439);
  vec2 i  = floor(v + dot(v, C.yy));
  vec2 x0 = v - i + dot(i, C.xx);
  vec2 i1 = (x0.x > x0.y) ? vec2(1.0, 0.0) : vec2(0.0, 1.0);
  vec4 x12 = x0.xyxy + C.xxzz;
  x12.xy -= i1;
  i = mod289(i);
  vec3 p = permute(permute(i.y + vec3(0.0, i1.y, 1.0)) + i.x + vec3(0.0, i1.x, 1.0));
  vec3 m = max(0.5 - vec3(dot(x0, x0), dot(x12.xy, x12.xy), dot(x12.zw, x12.zw)), 0.0);
  m = m*m; m = m*m;
  vec3 x = 2.0*fract(p*C.www) - 1.0;
  vec3 h = abs(x) - 0.5;
  vec3 ox = floor(x + 0.5);
  vec3 a0 = x - ox;
  m *= 1.79284291400159 - 0.85373472095314*(a0*a0 + h*h);
  vec3 g;
  g.x  = a0.x*x0.x + h.x*x0.y;
  g.yz = a0.yz*x12.xz + h.yz*x12.yw;
  return 130.0*dot(m, g);
}
```

## fBm (fractal Brownian motion), turbulence, ridged

Sum octaves; each octave multiplies frequency by the *lacunarity* (~2) and amplitude by the
*gain* (~0.5). Rotating between octaves hides lattice alignment. Loop count must be a constant
in ES 1.00 (use a `#define` or literal).

```glsl
#define OCTAVES 6
const mat2 OCT_ROT = mat2(0.8, 0.6, -0.6, 0.8);
float fbm(vec2 p){                          // uses valueNoise: range ~[0,1]
  float v = 0.0, a = 0.5;
  for (int i = 0; i < OCTAVES; i++){ v += a*valueNoise(p); p = OCT_ROT*p*2.02 + 17.1; a *= 0.5; }
  return v;
}
float turbulence(vec2 p){                   // abs() of signed noise -> sharp valleys
  float v = 0.0, a = 0.5;
  for (int i = 0; i < OCTAVES; i++){ v += a*abs(snoise(p)); p = OCT_ROT*p*2.0; a *= 0.5; }
  return v;
}
float ridged(vec2 p){                       // invert + square -> sharp ridges (mountains, veins)
  float v = 0.0, a = 0.5;
  for (int i = 0; i < OCTAVES; i++){ float n = 1.0 - abs(snoise(p)); v += a*n*n; p = OCT_ROT*p*2.0; a *= 0.5; }
  return v;
}
```

## Domain warping (Inigo Quilez, iquilezles.org/articles/warp)

Feed fBm into its own input: `f(p) = fbm(p + fbm(p))`, or two levels with vector offsets.
The offset constants only decorrelate the fBm calls. Use `q`, `r` and `f` to drive colour.

```glsl
float warpPattern(vec2 p, out vec2 q, out vec2 r){
  q = vec2(fbm(p + vec2(0.0, 0.0)), fbm(p + vec2(5.2, 1.3)));
  r = vec2(fbm(p + 4.0*q + vec2(1.7, 9.2)), fbm(p + 4.0*q + vec2(8.3, 2.8)));
  return fbm(p + 4.0*r);
}
```
Full example: `examples/domain-warp-fbm.frag`.

## Voronoi / Worley (cellular) noise

Worley (1996, "A Cellular Texture Basis Function"): one random feature point per cell; F1 = distance
to the nearest point. Scan the 3x3 neighbourhood. For exact distance to cell *borders* (clean
outlines), do a second pass over 5x5 around the nearest cell (see `examples/voronoi-cells.frag`).

```glsl
// returns vec3(F1 distance, F2 distance, cell id hash)
vec3 worley(vec2 x, float t){
  vec2 n = floor(x), f = fract(x);
  float f1 = 8.0, f2 = 8.0, id = 0.0;
  for (int j = -1; j <= 1; j++)
  for (int i = -1; i <= 1; i++){
    vec2 g = vec2(float(i), float(j));
    vec2 o = hash22(n + g);
    o = 0.5 + 0.5*sin(t + 6.2831*o);         // animate feature points
    float d = length(g + o - f);
    if (d < f1){ f2 = f1; f1 = d; id = hash12(n + g); }
    else if (d < f2){ f2 = d; }
  }
  return vec3(f1, f2, id);
}
```
Useful mappings: `F1` = blobs/cells, `F2 - F1` = cell edges (cheap, approximate), `id` = per-cell colour.

## Tips
- Noise in 3D (`snoise(vec3)`) with `z = time` animates without the "sliding" look of `p + time`.
- Scale first, then animate: `fbm(p*3.0 + 0.1*iTime)`.
- Large coordinates lose float precision (visible blockiness after hours of `iTime`): wrap time with
  `mod(iTime, 1000.0)` or keep inputs small.
