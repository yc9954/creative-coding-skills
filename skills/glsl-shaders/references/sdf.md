# Signed distance functions (2D and 3D) and operators

Formulas after Inigo Quilez — iquilezles.org/articles/distfunctions2d, /distfunctions, /smin.
Credit him when you reuse them. Convention: negative inside, positive outside, 0 on the surface.
All GLSL blocks here are compiled together for ES 1.00 + 3.00 by `scripts/verify.sh`.
"Exact" = true Euclidean distance; "bound" = never overestimates (safe to raymarch, AA slightly off).

## Rendering a 2D SDF with anti-aliasing

```glsl
// px = size of one pixel in the same units as p, e.g. p = (fragCoord-0.5*iResolution.xy)/iResolution.y -> px = 1.0/iResolution.y
float fillAA(float d, float px){ return 1.0 - smoothstep(-px, px, d); }        // 1 inside
float strokeAA(float d, float w, float px){ return 1.0 - smoothstep(-px, px, abs(d) - w); }
```
`fwidth(d)` gives `px` automatically but needs `#extension GL_OES_standard_derivatives : enable`
in ES 1.00 (built in for ES 3.00); the analytic `px` above works everywhere.

## 2D primitives

```glsl
float sdCircle(vec2 p, float r){ return length(p) - r; }                          // exact
float sdBox2(vec2 p, vec2 b){ vec2 d = abs(p) - b; return length(max(d, 0.0)) + min(max(d.x, d.y), 0.0); } // exact
float sdRoundedBox2(vec2 p, vec2 b, vec4 r){   // r = corner radii (top-right, bottom-right, top-left, bottom-left)
  r.xy = (p.x > 0.0) ? r.xy : r.zw;
  r.x  = (p.y > 0.0) ? r.x  : r.y;
  vec2 q = abs(p) - b + r.x;
  return min(max(q.x, q.y), 0.0) + length(max(q, 0.0)) - r.x;
}
float sdSegment(vec2 p, vec2 a, vec2 b){       // exact; add -r for a capsule/line of width r
  vec2 pa = p - a, ba = b - a;
  float h = clamp(dot(pa, ba)/dot(ba, ba), 0.0, 1.0);
  return length(pa - ba*h);
}
float sdHexagon(vec2 p, float r){
  const vec3 k = vec3(-0.866025404, 0.5, 0.577350269);
  p = abs(p);
  p -= 2.0*min(dot(k.xy, p), 0.0)*k.xy;
  p -= vec2(clamp(p.x, -k.z*r, k.z*r), r);
  return length(p)*sign(p.y);
}
float sdEquilateralTriangle(vec2 p, float r){
  const float k = 1.7320508;                    // sqrt(3)
  p.x = abs(p.x) - r;
  p.y = p.y + r/k;
  if (p.x + k*p.y > 0.0) p = vec2(p.x - k*p.y, -k*p.x - p.y)/2.0;
  p.x -= clamp(p.x, -2.0*r, 0.0);
  return -length(p)*sign(p.y);
}
float sdStar5(vec2 p, float r, float rf){        // rf = inner radius factor (0.3..0.6)
  const vec2 k1 = vec2(0.809016994375, -0.587785252292);
  const vec2 k2 = vec2(-0.809016994375, -0.587785252292);
  p.x = abs(p.x);
  p -= 2.0*max(dot(k1, p), 0.0)*k1;
  p -= 2.0*max(dot(k2, p), 0.0)*k2;
  p.x = abs(p.x);
  p.y -= r;
  vec2 ba = rf*vec2(-k1.y, k1.x) - vec2(0.0, 1.0);
  float h = clamp(dot(p, ba)/dot(ba, ba), 0.0, r);
  return length(p - ba*h)*sign(p.y*ba.x - p.x*ba.y);
}
float dot2v(vec2 v){ return dot(v, v); }
float sdHeart(vec2 p){                           // roughly unit size, centred near (0,0.5)
  p.x = abs(p.x);
  if (p.y + p.x > 1.0) return sqrt(dot2v(p - vec2(0.25, 0.75))) - sqrt(2.0)/4.0;
  return sqrt(min(dot2v(p - vec2(0.0, 1.0)), dot2v(p - 0.5*max(p.x + p.y, 0.0))))*sign(p.x - p.y);
}
```
(iq's `sdRing` uses `mat2x2(...)`, which is ES 3.00-only syntax: write `mat2(...)` for ES 1.00.)

## 3D primitives

```glsl
float sdSphere(vec3 p, float s){ return length(p) - s; }
float sdBox(vec3 p, vec3 b){ vec3 q = abs(p) - b; return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0); }
float sdRoundBox(vec3 p, vec3 b, float r){ vec3 q = abs(p) - b + r; return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0) - r; }
float sdTorus(vec3 p, vec2 t){ vec2 q = vec2(length(p.xz) - t.x, p.y); return length(q) - t.y; }  // t = (major, minor)
float sdCapsule(vec3 p, vec3 a, vec3 b, float r){
  vec3 pa = p - a, ba = b - a;
  float h = clamp(dot(pa, ba)/dot(ba, ba), 0.0, 1.0);
  return length(pa - ba*h) - r;
}
float sdCappedCylinder(vec3 p, float h, float r){ // vertical, half-height h
  vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
  return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}
float sdPlane(vec3 p, vec3 n, float h){ return dot(p, n) + h; } // n normalized
float sdOctahedronBound(vec3 p, float s){ p = abs(p); return (p.x + p.y + p.z - s)*0.57735027; } // bound
```

## Boolean and smooth operators

```glsl
float opUnion(float a, float b){ return min(a, b); }
float opSubtract(float a, float b){ return max(-a, b); }        // b minus a
float opIntersect(float a, float b){ return max(a, b); }
// Quadratic polynomial smooth min (iq): k = blend distance in scene units.
float smin(float a, float b, float k){ float h = max(k - abs(a - b), 0.0)/k; return min(a, b) - h*h*k*0.25; }
float smax(float a, float b, float k){ return -smin(-a, -b, k); }
float sminCubic(float a, float b, float k){ float h = max(k - abs(a - b), 0.0)/k; return min(a, b) - h*h*h*k*(1.0/6.0); }
float sminExp(float a, float b, float k){ float res = exp2(-k*a) + exp2(-k*b); return -log2(res)/k; } // k ~ 8..32, NOT a distance
// The mix-based forms from iq's distfunctions page (blend factor h is handy for blending colour too):
float opSmoothUnion(float d1, float d2, float k){ float h = clamp(0.5 + 0.5*(d2 - d1)/k, 0.0, 1.0); return mix(d2, d1, h) - k*h*(1.0 - h); }
float opSmoothSubtraction(float d1, float d2, float k){ float h = clamp(0.5 - 0.5*(d2 + d1)/k, 0.0, 1.0); return mix(d2, -d1, h) + k*h*(1.0 - h); }
float opSmoothIntersection(float d1, float d2, float k){ float h = clamp(0.5 - 0.5*(d2 - d1)/k, 0.0, 1.0); return mix(d2, d1, h) + k*h*(1.0 - h); }
```
Blend materials with the same factor: `col = mix(colB, colA, clamp(0.5 + 0.5*(dB - dA)/k, 0.0, 1.0))`.

## Shape modifiers and domain operators

```glsl
float opRound(float d, float r){ return d - r; }                // inflate / round corners
float opOnion(float d, float th){ return abs(d) - th; }         // hollow shell of thickness th
vec3  opRep(vec3 p, vec3 c){ return mod(p + 0.5*c, c) - 0.5*c; } // infinite repetition (period c)
vec3  opRepLim(vec3 p, float s, vec3 lim){ return p - s*clamp(floor(p/s + 0.5), -lim, lim); } // finite (iq: avoids clipping)
vec3  opElongate(vec3 p, vec3 h){ return p - clamp(p, -h, h); } // then evaluate a primitive at the result
vec3  opTwist(vec3 p, float k){ float c = cos(k*p.y), s = sin(k*p.y); return vec3(mat2(c, -s, s, c)*p.xz, p.y).xzy; } // not exact: shrink step
mat2  rot2(float a){ float c = cos(a), s = sin(a); return mat2(c, s, -s, c); } // column-major: rotates the point by +a, so the shape turns by -a
vec2  opMirrorX(vec2 p){ return vec2(abs(p.x), p.y); }           // symmetry for free
```
Rules: transform the **point** with the inverse of the transform you want for the shape;
non-uniform scale breaks distances (divide by the max scale factor or shrink the march step);
twist/bend/displacement are not exact — multiply the march step by ~0.5–0.8.

Examples: `examples/sdf-2d-shapes.frag`, `examples/raymarch-scene.frag`, `examples/sdf-3d-blobs.frag`.
