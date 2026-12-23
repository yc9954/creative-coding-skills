// CRT monitor look as an image filter: screen curvature, Gaussian scanline beams that widen when bright,
// an aperture-grille phosphor mask with brightness compensation, radial chromatic aberration and a vignette.
// Reads an image from iChannel0 (render with: node scripts/render.mjs examples/crt.frag --image in.png).
//
// Order: curve the screen coordinate, then for each of the 3 nearest scanlines sample the source at the line's
// centre (one colour per line, like a real raster), weight it by a normalised Gaussian of the distance to the
// line, in linear light; then the phosphor mask, then back to sRGB. The normalised beam keeps the average
// brightness of a line period equal to the source, and BOOST undoes the mask's dimming, so a flat field keeps
// its mean. Written from our own formulas after reading libretro's crt-royale notes and Cherkasov's 2014
// tutorial; no code copied. Checked against a NumPy reference in scripts/check_crt.py.
#ifndef LINES
#define LINES 120.0        // scanlines over the screen height
#endif
#ifndef CURV
#define CURV 0.10          // barrel: sample at p * (1 + CURV |p|^2), p in -1..1 (0 = flat)
#endif
#ifndef SMIN
#define SMIN 0.22          // beam sigma in line spacings for black ...
#endif
#ifndef SMAX
#define SMAX 0.42          // ... and for white: bright lines bloom into the gaps
#endif
#ifndef MASK
#define MASK 1             // 0 none, 1 aperture grille (vertical R, G, B stripes, MPX pixels each)
#endif
#ifndef MPX
#define MPX 1.0
#endif
#ifndef MLO
#define MLO 0.35           // how much of the other two channels each stripe lets through
#endif
#ifndef CA
#define CA 0.004           // chromatic aberration: red sampled at p (1 + CA), blue at p (1 - CA)
#endif
#ifndef VIG
#define VIG 0.25           // vignette strength (0 = off)
#endif
#ifndef SPLIT
#define SPLIT 0            // 1: left half shows the source, right half the CRT
#endif

vec3 toLin(vec3 c) { return pow(max(c, 0.0), vec3(2.2)); }
vec3 toSrgb(vec3 c) { return pow(max(c, 0.0), vec3(1.0 / 2.2)); }

vec2 curve(vec2 uv) {
  vec2 p = uv * 2.0 - 1.0;
  p *= 1.0 + CURV * dot(p, p);
  return p * 0.5 + 0.5;
}

float inside(vec2 uv) { return step(0.0, uv.x) * step(uv.x, 1.0) * step(0.0, uv.y) * step(uv.y, 1.0); }

// One channel of the source at a line centre, with the radial chromatic offset for that channel.
vec3 lineColour(vec2 uv, float y) {
  vec2 c = vec2(uv.x, y);
  vec2 q = c * 2.0 - 1.0;
  vec2 ur = (q * (1.0 + CA)) * 0.5 + 0.5;
  vec2 ub = (q * (1.0 - CA)) * 0.5 + 0.5;
  float r = texture(iChannel0, ur).r * inside(ur);
  float g = texture(iChannel0, c).g * inside(c);
  float b = texture(iChannel0, ub).b * inside(ub);
  return toLin(vec3(r, g, b));
}

vec3 crt(vec2 fc) {
  vec2 uv = curve(fc / iResolution.xy);
  if (inside(uv) < 0.5) return vec3(0.0);
  float v = uv.y * LINES;
  float i0 = floor(v);
  vec3 acc = vec3(0.0);
  for (int k = -1; k <= 1; k++) {
    float li = i0 + float(k);
    float y = (li + 0.5) / LINES;
    vec3 c = (y < 0.0 || y > 1.0) ? vec3(0.0) : lineColour(uv, y);
    vec3 s = mix(vec3(SMIN), vec3(SMAX), c);             // per channel: bright channels get wider beams
    vec3 d = vec3(v - (li + 0.5));
    acc += c * exp(-0.5 * d * d / (s * s)) / (s * 2.50662827);
  }
#if MASK == 1
  float col = mod(floor(fc.x / MPX), 3.0);
  vec3 m = vec3(MLO);
  m += (1.0 - MLO) * vec3(1.0 - step(0.5, col), step(0.5, col) * (1.0 - step(1.5, col)), step(1.5, col));
  acc *= m * (3.0 / (1.0 + 2.0 * MLO));                 // BOOST: the mask's mean is (1 + 2 MLO) / 3
#endif
  vec2 p = uv * 2.0 - 1.0;
  acc *= 1.0 - VIG * dot(p * p, p * p);
  return toSrgb(acc);
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
#if SPLIT == 1
  if (fragCoord.x < 0.5 * iResolution.x) {
    fragColor = vec4(texture(iChannel0, fragCoord / iResolution.xy).rgb, 1.0);
    return;
  }
#endif
  fragColor = vec4(crt(fragCoord), 1.0);
}
