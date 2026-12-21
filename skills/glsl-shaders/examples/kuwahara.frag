// Kuwahara filters: edge-preserving smoothing that turns photos and renders into flat painted patches.
// Reads an image from iChannel0 (render with: node scripts/render.mjs examples/kuwahara.frag --image in.png).
//   MODE 0  classic Kuwahara (1976): four overlapping (R+1)x(R+1) squares that meet at the pixel; output the
//           mean of the square with the smallest variance (sum of the R, G, B variances).
//   MODE 1  generalized Kuwahara (Papari et al. 2007) with the polynomial sector weights of Kyprianidis et
//           al. (2010): N = 8 smooth sectors of a disc of radius R, each sector's weighted mean and standard
//           deviation s, blended with weights 1 / (1 + 255 |s|)^Q (255: the paper's s is in 0..255 units).
//   MODE 2  anisotropic Kuwahara (Kyprianidis, Kang, Doellner 2009): the disc becomes an ellipse stretched
//           along the local edge direction from a smoothed structure tensor; anisotropy A = (l1-l2)/(l1+l2),
//           half axes a = R (ALPHA + A) / ALPHA along the edge, b = R ALPHA / (ALPHA + A) across it.
// Written from the papers' formulas; no code copied. Checked against a NumPy reference in
// scripts/check_kuwahara.py.
#ifndef MODE
#define MODE 2
#endif
#ifndef RADIUS
#define RADIUS 6           // classic: squares of (R+1)^2 pixels; sectors: disc radius in pixels
#endif
#ifndef Q
#define Q 8.0              // sharpness of the sector blend (Q = 0: plain Gaussian-weighted mean)
#endif
#ifndef SIGMA_SCALE
#define SIGMA_SCALE 255.0  // standard deviations measured in 0..255 units, as in the papers
#endif
#ifndef ALPHA
#define ALPHA 1.0          // anisotropic: 1 gives up to 2:1 stretch each way (4:1 eccentricity)
#endif
#ifndef SPLIT
#define SPLIT 0            // 1: wipe (left half input, right half filter); 2: left half shows the unfiltered
                           //    right half, for a before/after of the same region
#endif
#define NSEC 8
#define TWO_PI 6.28318531

vec3 img(vec2 fc, vec2 off) { return texture(iChannel0, (fc + off) / iResolution.xy).rgb; }

vec3 classic(vec2 fc) {
  vec3 m0 = vec3(0.0), m1 = vec3(0.0), m2 = vec3(0.0), m3 = vec3(0.0);
  vec3 q0 = vec3(0.0), q1 = vec3(0.0), q2 = vec3(0.0), q3 = vec3(0.0);
  for (int j = -RADIUS; j <= RADIUS; j++) {
    for (int i = -RADIUS; i <= RADIUS; i++) {
      vec3 c = img(fc, vec2(float(i), float(j)));
      vec3 c2 = c * c;
      if (i <= 0 && j <= 0) { m0 += c; q0 += c2; }
      if (i >= 0 && j <= 0) { m1 += c; q1 += c2; }
      if (i <= 0 && j >= 0) { m2 += c; q2 += c2; }
      if (i >= 0 && j >= 0) { m3 += c; q3 += c2; }
    }
  }
  float n = float((RADIUS + 1) * (RADIUS + 1));
  m0 /= n; m1 /= n; m2 /= n; m3 /= n;
  vec3 one = vec3(1.0);
  float v0 = dot(q0 / n - m0 * m0, one), v1 = dot(q1 / n - m1 * m1, one);
  float v2 = dot(q2 / n - m2 * m2, one), v3 = dot(q3 / n - m3 * m3, one);
  vec3 best = m0; float bv = v0;                       // ties keep the first square
  if (v1 < bv) { best = m1; bv = v1; }
  if (v2 < bv) { best = m2; bv = v2; }
  if (v3 < bv) { best = m3; }
  return best;
}

// smoothed structure tensor (E, F, G) from Sobel derivatives, Gaussian sigma 2 over a 9x9 window
vec3 tensor(vec2 fc) {
  vec3 t = vec3(0.0);
  for (int j = -4; j <= 4; j++) {
    for (int i = -4; i <= 4; i++) {
      vec2 o = vec2(float(i), float(j));
      vec3 gx = (img(fc, o + vec2(1, -1)) + 2.0 * img(fc, o + vec2(1, 0)) + img(fc, o + vec2(1, 1))
               - img(fc, o + vec2(-1, -1)) - 2.0 * img(fc, o + vec2(-1, 0)) - img(fc, o + vec2(-1, 1))) * 0.25;
      vec3 gy = (img(fc, o + vec2(-1, 1)) + 2.0 * img(fc, o + vec2(0, 1)) + img(fc, o + vec2(1, 1))
               - img(fc, o + vec2(-1, -1)) - 2.0 * img(fc, o + vec2(0, -1)) - img(fc, o + vec2(1, -1))) * 0.25;
      float g = exp(-dot(o, o) / 8.0);
      t += g * vec3(dot(gx, gx), dot(gx, gy), dot(gy, gy));
    }
  }
  return t;
}

// sector filter over the unit disc; m maps a pixel offset to disc coordinates
vec3 sectors(vec2 fc, mat2 m) {
  float zeta = 2.0 / float(RADIUS);
  float th = 3.0 * TWO_PI / (4.0 * float(NSEC));                 // 3 pi / (2N): zero crossing on the circle
  float eta = (zeta + cos(th)) / (sin(th) * sin(th));
  vec4 sum[NSEC]; vec3 sq[NSEC]; float w[NSEC];
  for (int k = 0; k < NSEC; k++) { sum[k] = vec4(0.0); sq[k] = vec3(0.0); }
  for (int j = -2 * RADIUS; j <= 2 * RADIUS; j++) {
    for (int i = -2 * RADIUS; i <= 2 * RADIUS; i++) {
      vec2 v = m * vec2(float(i), float(j));
      float r2 = dot(v, v);
      if (r2 > 1.0) continue;
      vec3 c = img(fc, vec2(float(i), float(j)));
      float total = 0.0;
      for (int k = 0; k < NSEC; k++) {
        float a = -TWO_PI * float(k) / float(NSEC);                // rotate sector k onto sector 0 (+x)
        vec2 u = vec2(cos(a) * v.x - sin(a) * v.y, sin(a) * v.x + cos(a) * v.y);
        float p = max(0.0, (u.x + zeta) - eta * u.y * u.y);
        w[k] = p * p; total += w[k];
      }
      float g = exp(-3.125 * r2) / max(total, 1e-12);              // radial Gaussian, sigma 0.4 of the radius
      for (int k = 0; k < NSEC; k++) {
        float wk = w[k] * g;
        sum[k] += vec4(c * wk, wk); sq[k] += c * c * wk;
      }
    }
  }
  vec3 acc = vec3(0.0); float aw = 0.0;
  for (int k = 0; k < NSEC; k++) {
    vec3 mk = sum[k].rgb / sum[k].a;
    vec3 vk = max(sq[k] / sum[k].a - mk * mk, 0.0);
    float s = sqrt(vk.r + vk.g + vk.b);
    float ak = 1.0 / pow(1.0 + SIGMA_SCALE * s, Q);
    acc += ak * mk; aw += ak;
  }
  return acc / aw;
}

vec3 anisotropic(vec2 fc) {
  vec3 t = tensor(fc);
  float e = t.x, f = t.y, g = t.z;
  float root = sqrt((e - g) * (e - g) + 4.0 * f * f);
  float l1 = 0.5 * (e + g + root), l2 = 0.5 * (e + g - root);
  vec2 dir = vec2(l1 - e, -f);                                   // eigenvector of l2: along the edge
  dir = dot(dir, dir) > 1e-20 ? normalize(dir) : vec2(1.0, 0.0);
  float A = l1 + l2 > 1e-12 ? (l1 - l2) / (l1 + l2) : 0.0;
  float a = float(RADIUS) * (ALPHA + A) / ALPHA, b = float(RADIUS) * ALPHA / (ALPHA + A);
  // rows: offset . dir / a (along the edge), offset . perp / b (across)
  mat2 m = mat2(dir.x / a, -dir.y / b, dir.y / a, dir.x / b);
  return sectors(fc, m);
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
  vec3 col;
#if MODE == 0
  col = classic(fragCoord);
#elif MODE == 1
  col = sectors(fragCoord, mat2(1.0 / float(RADIUS)));
#else
  col = anisotropic(fragCoord);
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
