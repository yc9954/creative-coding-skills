# Colour: cosine palettes, gamma / sRGB, tone mapping, colour spaces

All GLSL blocks here are compiled together (ES 1.00 + 3.00) by `scripts/verify.sh`.

## Cosine palettes (Inigo Quilez, iquilezles.org/articles/palettes)

`color(t) = a + b*cos(2*pi*(c*t + d))` — a = bias, b = amplitude, c = frequency, d = phase per channel.

```glsl
vec3 palette(float t, vec3 a, vec3 b, vec3 c, vec3 d){ return a + b*cos(6.28318*(c*t + d)); }
// presets from iq's article (a, b, c, d):
vec3 palRainbow(float t){ return palette(t, vec3(0.5), vec3(0.5), vec3(1.0), vec3(0.00, 0.33, 0.67)); }
vec3 palWarm(float t)   { return palette(t, vec3(0.5), vec3(0.5), vec3(1.0), vec3(0.00, 0.10, 0.20)); }
vec3 palTeal(float t)   { return palette(t, vec3(0.5), vec3(0.5), vec3(1.0), vec3(0.30, 0.20, 0.20)); }
vec3 palLime(float t)   { return palette(t, vec3(0.5), vec3(0.5), vec3(1.0, 1.0, 0.5), vec3(0.80, 0.90, 0.30)); }
vec3 palSunset(float t) { return palette(t, vec3(0.5), vec3(0.5), vec3(1.0, 0.7, 0.4), vec3(0.00, 0.15, 0.20)); }
vec3 palCandy(float t)  { return palette(t, vec3(0.5), vec3(0.5), vec3(2.0, 1.0, 0.0), vec3(0.50, 0.20, 0.25)); }
vec3 palEarth(float t)  { return palette(t, vec3(0.8, 0.5, 0.4), vec3(0.2, 0.4, 0.2), vec3(2.0, 1.0, 1.0), vec3(0.00, 0.25, 0.25)); }
```
Drive `t` with distance, noise value, angle, cell id, time. `c` integer-valued keeps `t` in [0,1] periodic.

## Linear vs display (gamma / sRGB)

Lighting maths (diffuse, specular, blending light) belongs in **linear** space. A canvas /
ShaderToy output is shown as sRGB, so convert at the very end. Pure 2D patterns that pick
colours directly can skip this (their colours are already "display" values).

```glsl
vec3 linearToSRGB(vec3 c){   // exact piecewise sRGB transfer (IEC 61966-2-1)
  vec3 lo = c*12.92;
  vec3 hi = 1.055*pow(c, vec3(1.0/2.4)) - 0.055;
  return mix(lo, hi, step(vec3(0.0031308), c));
}
vec3 sRGBToLinear(vec3 c){
  vec3 lo = c/12.92;
  vec3 hi = pow((c + 0.055)/1.055, vec3(2.4));
  return mix(lo, hi, step(vec3(0.04045), c));
}
vec3 gammaApprox(vec3 c){ return pow(c, vec3(1.0/2.2)); }   // common cheap approximation
```
- `pow()` of a negative number is undefined: `max(c, 0.0)` first if values can go negative.
- three.js: the renderer's `outputColorSpace = SRGBColorSpace` (default) converts for built-in
  materials; a `ShaderMaterial` must opt in with `#include <colorspace_fragment>` (see threejs skill)
  or do the conversion itself.
- TouchDesigner, p5.js and plain WebGL write your value straight to the framebuffer: convert yourself.

## Tone mapping (HDR -> [0,1])

```glsl
vec3 tonemapReinhard(vec3 x){ return x/(1.0 + x); }
vec3 tonemapACESFit(vec3 x){  // Krzysztof Narkowicz's fit of the ACES curve: (2.51x^2+0.03x)/(2.43x^2+0.59x+0.14)
  return clamp((x*(2.51*x + 0.03))/(x*(2.43*x + 0.59) + 0.14), 0.0, 1.0);
}
// order: col = lighting (linear) -> *exposure -> tonemap -> linearToSRGB -> output
```
`tanh()` is a popular soft-clip on ShaderToy but **does not exist in GLSL ES 1.00**; use the
above, or `(exp(2x)-1)/(exp(2x)+1)` written out.

## Useful colour helpers

```glsl
vec3 hsv2rgb(vec3 c){        // c = (hue 0..1, saturation, value)
  vec3 p = abs(fract(c.xxx + vec3(1.0, 2.0/3.0, 1.0/3.0))*6.0 - 3.0);
  return c.z*mix(vec3(1.0), clamp(p - 1.0, 0.0, 1.0), c.y);
}
float luma(vec3 c){ return dot(c, vec3(0.2126, 0.7152, 0.0722)); } // Rec.709 weights, linear RGB
vec3 saturateColor(vec3 c, float s){ return mix(vec3(luma(c)), c, s); }
vec3 vignette(vec3 c, vec2 uv01, float k){ vec2 q = uv01 - 0.5; return c*(1.0 - k*dot(q, q)); }
float dither(vec2 fragCoord){ return fract(sin(dot(fragCoord, vec2(12.9898, 78.233)))*43758.5453)/255.0; } // add to kill banding
```
