# Raymarching (sphere tracing) template

Sphere tracing: step along the ray by the SDF value, which is a safe distance. Techniques after
Inigo Quilez (iquilezles.org/articles/raymarchingdf, /normalsSDF, /rmshadows). All GLSL here is
compiled together (ES 1.00 + 3.00) by `scripts/verify.sh`; it is a complete `mainImage`.
Working example with materials: `examples/raymarch-scene.frag`.

```glsl
// ---- scene: return vec2(distance, materialId) ----
float rmBox(vec3 p, vec3 b){ vec3 q = abs(p) - b; return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0); }
vec2 map(vec3 p){
  vec2 res = vec2(p.y + 0.5, 0.0);                                   // floor at y = -0.5
  float s = length(p - vec3(0.0, 0.2, 0.0)) - 0.6;                   // sphere
  if (s < res.x) res = vec2(s, 1.0);
  float b = rmBox(p - vec3(1.2, -0.1, 0.3), vec3(0.4)) - 0.05;       // rounded box
  if (b < res.x) res = vec2(b, 2.0);
  return res;
}

// ---- march: constant max steps (ES 1.00 rule), break early ----
#define MAX_STEPS 128
#define MAX_DIST 30.0
vec2 raymarch(vec3 ro, vec3 rd){
  float t = 0.0;
  for (int i = 0; i < MAX_STEPS; i++){
    vec2 h = map(ro + rd*t);
    if (abs(h.x) < 0.0005*t) return vec2(t, h.y);   // relative epsilon: coarser far away
    t += h.x;                                        // multiply by 0.5..0.9 for inexact SDFs
    if (t > MAX_DIST) break;
  }
  return vec2(-1.0);
}

// ---- normal: tetrahedron technique, 4 map() calls ----
vec3 calcNormal(vec3 p){
  const vec2 k = vec2(1.0, -1.0);
  const float h = 0.0005;
  return normalize(k.xyy*map(p + k.xyy*h).x + k.yyx*map(p + k.yyx*h).x +
                   k.yxy*map(p + k.yxy*h).x + k.xxx*map(p + k.xxx*h).x);
}

// ---- soft shadow (iq): k = hardness (2 soft .. 32 hard) ----
float softShadow(vec3 ro, vec3 rd, float mint, float maxt, float k){
  float res = 1.0, t = mint;
  for (int i = 0; i < 64; i++){
    float h = map(ro + rd*t).x;
    res = min(res, k*h/t);
    t += clamp(h, 0.01, 0.2);
    if (res < 0.001 || t > maxt) break;
  }
  return clamp(res, 0.0, 1.0);
}

// ---- ambient occlusion: sample the SDF along the normal ----
float calcAO(vec3 p, vec3 n){
  float occ = 0.0, sca = 1.0;
  for (int i = 0; i < 5; i++){
    float h = 0.01 + 0.12*float(i)/4.0;
    occ += (h - map(p + h*n).x)*sca;
    sca *= 0.95;
  }
  return clamp(1.0 - 3.0*occ, 0.0, 1.0);
}

// ---- camera: look-at basis, focal length fl (bigger = narrower FOV) ----
mat3 setCamera(vec3 ro, vec3 ta){
  vec3 w = normalize(ta - ro);
  vec3 u = normalize(cross(w, vec3(0.0, 1.0, 0.0)));
  vec3 v = cross(u, w);
  return mat3(u, v, w);
}

void mainImage(out vec4 fragColor, in vec2 fragCoord){
  vec2 p = (fragCoord - 0.5*iResolution.xy)/iResolution.y;
  float an = 0.3*iTime;
  vec3 ro = vec3(5.5*sin(an), 1.8, 5.5*cos(an));
  vec3 rd = setCamera(ro, vec3(0.0)) * normalize(vec3(p, 2.0));
  vec3 col = vec3(0.6, 0.75, 0.95) - 0.4*rd.y;                       // sky
  vec2 hit = raymarch(ro, rd);
  if (hit.x > 0.0){
    vec3 pos = ro + rd*hit.x, nor = calcNormal(pos);
    vec3 alb = hit.y < 0.5 ? vec3(0.4) : (hit.y < 1.5 ? vec3(0.8, 0.25, 0.1) : vec3(0.1, 0.4, 0.8));
    vec3 sun = normalize(vec3(0.7, 0.6, 0.3));
    float dif = clamp(dot(nor, sun), 0.0, 1.0)*softShadow(pos + nor*0.002, sun, 0.02, 10.0, 12.0);
    float occ = calcAO(pos, nor);
    float sky = 0.5 + 0.5*nor.y;
    vec3 lin = 2.2*dif*vec3(1.0, 0.9, 0.75) + 0.5*sky*occ*vec3(0.4, 0.55, 0.9);
    col = alb*lin;
    col = mix(col, vec3(0.6, 0.75, 0.95), 1.0 - exp(-0.002*hit.x*hit.x*hit.x)); // fog
  }
  col = col/(1.0 + col);                     // Reinhard tone map (see color.md for ACES)
  fragColor = vec4(pow(col, vec3(1.0/2.2)), 1.0);
}
```

## Notes and gotchas
- **Compile time / driver crashes**: `calcNormal` inlines `map()` 4x, shadows/AO more. On
  ES 3.00 (ShaderToy/WebGL2) iq's trick stops inlining: `#define ZERO min(iFrame,0)` and loop
  `for (int i = ZERO; i < 4; i++)` over the 4 tetrahedron offsets. It is **not** valid in ES 1.00
  (`min(int,int)` does not exist there and loop init must be constant).
- **Overstepping / holes**: an SDF that is not exact (twist, displacement, non-uniform scale)
  needs `t += 0.6*h.x`. Increase `MAX_STEPS` only after that.
- **Banding on the floor / acne**: offset shadow ray origins along the normal (`pos + nor*0.002`).
- **Precision**: use `highp` (the renderer header does); keep scenes near the origin.
- **Anti-aliasing**: supersample by rendering a larger image and downscaling, or in-shader with
  a constant 2x2 loop over sub-pixel offsets (4x cost).
- **Performance**: bound expensive objects with a cheap sphere/box test first
  (`if (sdSphere(p, R) > current) skip`), lower `MAX_STEPS`, march at reduced resolution.

## Distance-estimated fractals (Mandelbulb)
- No exact SDF exists; a distance *estimate* drives the same sphere tracer. For the power-n Mandelbulb carry a
  scalar derivative through the orbit, `dr = n*pow(r, n-1)*dr + 1` (start at 1), and return `0.5*log(r)*r/dr`
  when the orbit escapes (Hvidtfeldt's DE series). Triplex power: `theta = acos(z/r)`, `phi = atan(y, x)`, then
  `r^n * (sin(n theta) cos(n phi), sin(n theta) sin(n phi), cos(n theta)) + c` (MathWorld's definition).
- Stop when `d < 5e-4*t`, not at a fixed epsilon: the surface is fractal, so the threshold sets the level of
  detail and should shrink with distance on screen. Use the same scaled epsilon for the normal's finite difference.
- Clip rays to a bounding sphere first (r = 1.25 for power 8) to save steps on rays that miss.
- Colour from an orbit trap (minimum |w|^2 over the orbit) and use the step count as cheap occlusion.
- Points whose orbit has not escaped within the iteration count get an estimate <= 0: the tracer treats them as hits.
- Example: `examples/mandelbulb.frag`; tests in `scripts/check_mandelbulb.py`.
