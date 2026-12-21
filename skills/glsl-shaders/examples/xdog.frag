// XDoG line drawing (Winnemoeller, Kyprianidis, Olsen 2012): sharpen with a difference of Gaussians, then a
// soft threshold, so an image turns into ink lines and flat fills.
// Reads an image from iChannel0 (render with: node scripts/render.mjs examples/xdog.frag --image in.png).
//   S = (1 + p) G_sigma * L - p G_(k sigma) * L          (k = 1.6; L = luminance in 0..1)
//   T = 1 if S >= eps, else 1 + tanh(phi (S - eps))
//   MODE 0  isotropic: 2D Gaussians.
//   MODE 1  edge-aligned: the DoG runs in 1D across the local edge (structure tensor, sigma_c = 2), and
//           the result is averaged along the edge tangent with a Gaussian of SIGMA_M. The tangent is a straight
//           line through the pixel, not the curved flow line of the paper's FDoG (one pass instead of three).
// Units: the paper thresholds Lab L* in 0..100; here L is 0..1, so eps is /100 and phi is x100.
// Written from the paper's formulas; no code copied. Checked against NumPy in scripts/check_xdog.py.
#ifndef MODE
#define MODE 1
#endif
#ifndef SIGMA
#define SIGMA 1.4
#endif
#ifndef P
#define P 20.0
#endif
#ifndef EPS
#define EPS 0.6
#endif
#ifndef PHI
#define PHI 20.0
#endif
#ifndef SIGMA_M
#define SIGMA_M 3.0
#endif
#ifndef RAD
#define RAD 8              // Gaussian window half-width in pixels; keep >= 3 * 1.6 * SIGMA
#endif
#ifndef RAD_M
#define RAD_M 8            // along-edge window half-width; keep >= 2.5 * SIGMA_M
#endif
#ifndef COLOR
#define COLOR 0            // 1: multiply the lines onto the input colours
#endif
#ifndef SPLIT
#define SPLIT 0            // 1: wipe; 2: left half shows the unfiltered right half
#endif
#define KAPPA 1.6

vec3 img(vec2 fc, vec2 off) { return texture(iChannel0, (fc + off) / iResolution.xy).rgb; }
float lum(vec3 c) { return dot(c, vec3(0.299, 0.587, 0.114)); }
// bilinear luminance at a fractional pixel position (the texture itself is read with NEAREST)
float lumAt(vec2 fc, vec2 off) {
  vec2 p = fc + off - 0.5; vec2 i = floor(p); vec2 f = p - i; vec2 c = i + 0.5 - fc;
  float a = lum(img(fc, c)), b = lum(img(fc, c + vec2(1.0, 0.0)));
  float d = lum(img(fc, c + vec2(0.0, 1.0))), e = lum(img(fc, c + vec2(1.0, 1.0)));
  return mix(mix(a, b, f.x), mix(d, e, f.x), f.y);
}
// GLSL ES 1.00 has no tanh (ES 3.00 does); this form never overflows
float tanh_(float x) { float e = exp(-2.0 * abs(x)); return sign(x) * (1.0 - e) / (1.0 + e); }
float soft(float s) { return s >= EPS ? 1.0 : 1.0 + tanh_(PHI * (s - EPS)); }

float isotropic(vec2 fc) {
  float s1 = 0.0, w1 = 0.0, s2 = 0.0, w2 = 0.0;
  for (int j = -RAD; j <= RAD; j++) {
    for (int i = -RAD; i <= RAD; i++) {
      vec2 o = vec2(float(i), float(j)); float r2 = dot(o, o);
      float l = lum(img(fc, o));
      float g1 = exp(-r2 / (2.0 * SIGMA * SIGMA)), g2 = exp(-r2 / (2.0 * KAPPA * KAPPA * SIGMA * SIGMA));
      s1 += g1 * l; w1 += g1; s2 += g2 * l; w2 += g2;
    }
  }
  return (1.0 + P) * s1 / w1 - P * s2 / w2;
}

vec3 tensor(vec2 fc) {   // Sobel on R, G, B, products summed, Gaussian sigma 2 over 9x9
  vec3 t = vec3(0.0);
  for (int j = -4; j <= 4; j++) {
    for (int i = -4; i <= 4; i++) {
      vec2 o = vec2(float(i), float(j));
      vec3 gx = (img(fc, o + vec2(1, -1)) + 2.0 * img(fc, o + vec2(1, 0)) + img(fc, o + vec2(1, 1))
               - img(fc, o + vec2(-1, -1)) - 2.0 * img(fc, o + vec2(-1, 0)) - img(fc, o + vec2(-1, 1))) * 0.25;
      vec3 gy = (img(fc, o + vec2(-1, 1)) + 2.0 * img(fc, o + vec2(0, 1)) + img(fc, o + vec2(1, 1))
               - img(fc, o + vec2(-1, -1)) - 2.0 * img(fc, o + vec2(0, -1)) - img(fc, o + vec2(1, -1))) * 0.25;
      t += exp(-dot(o, o) / 8.0) * vec3(dot(gx, gx), dot(gx, gy), dot(gy, gy));
    }
  }
  return t;
}

float aligned(vec2 fc) {
  vec3 t = tensor(fc);
  float root = sqrt((t.x - t.z) * (t.x - t.z) + 4.0 * t.y * t.y);
  float l1 = 0.5 * (t.x + t.z + root);
  vec2 tan_ = vec2(l1 - t.x, -t.y);                      // along the edge (eigenvector of the smaller eigenvalue)
  tan_ = dot(tan_, tan_) > 1e-20 ? normalize(tan_) : vec2(1.0, 0.0);
  vec2 grad = vec2(-tan_.y, tan_.x);                     // across the edge
  float acc = 0.0, wacc = 0.0;
  for (int m = -RAD_M; m <= RAD_M; m++) {
    float sm = float(m); float wm = exp(-sm * sm / (2.0 * SIGMA_M * SIGMA_M));
    float s1 = 0.0, w1 = 0.0, s2 = 0.0, w2 = 0.0;
    for (int u = -RAD; u <= RAD; u++) {
      float su = float(u);
      float l = lumAt(fc, sm * tan_ + su * grad);
      float g1 = exp(-su * su / (2.0 * SIGMA * SIGMA)), g2 = exp(-su * su / (2.0 * KAPPA * KAPPA * SIGMA * SIGMA));
      s1 += g1 * l; w1 += g1; s2 += g2 * l; w2 += g2;
    }
    acc += wm * ((1.0 + P) * s1 / w1 - P * s2 / w2); wacc += wm;
  }
  return acc / wacc;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
#if MODE == 0
  float s = isotropic(fragCoord);
#else
  float s = aligned(fragCoord);
#endif
  vec3 col = vec3(soft(s));
#if COLOR
  col *= img(fragCoord, vec2(0.0));
#endif
#if SPLIT == 1
  if (fragCoord.x < 0.5 * iResolution.x) col = img(fragCoord, vec2(0.0));
#elif SPLIT == 2
  if (fragCoord.x < 0.5 * iResolution.x) col = img(fragCoord, vec2(floor(0.5 * iResolution.x), 0.0));
#endif
#if SPLIT
  if (abs(fragCoord.x - 0.5 * iResolution.x) < 1.0) col = vec3(1.0);
#endif
  fragColor = vec4(col, 1.0);
}
