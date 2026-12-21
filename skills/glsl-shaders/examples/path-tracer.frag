// Monte Carlo path tracer in one ShaderToy-style pass (GLSL ES 1.00, written for this repo).
// A box room lit by a ceiling panel, with a diffuse sphere, a mirror sphere, a glass sphere and a tinted box.
// Every pixel averages SPP camera paths; each path bounces until it escapes, is killed by Russian
// roulette or reaches MAX_DEPTH, adding emission at every hit (no light sampling, so the light must
// be large). Diffuse bounces use cosine-weighted directions (normal + random unit vector), so the
// throughput update f*cos/pdf is just the albedo.
//
// Compile-time switches (prepend a #define; scripts/check_path_tracer.py does this):
//   MODE 0  the room (default), tone-mapped and gamma-encoded
//   MODE 1  furnace test: one diffuse sphere, albedo 0.8, in a uniform white sky; linear output * 0.4
//   MODE 2  camera inside a closed diffuse sphere that also emits 0.25; albedo 0.75; linear output * 0.4
//   SPP N, MAX_DEPTH N, RR_START N (set RR_START >= MAX_DEPTH to switch Russian roulette off),
//   UNIFORM_HEMI 1 (sample the hemisphere uniformly instead of by cosine), SEED_OFFSET x (0..30000), HIT_EPS x, ORIGIN_OFFSET x,
//   LINEAR_OUT 1 (room as linear radiance / 4 instead of tone-mapped).
//   MODE 3  direct light only: a white floor under a 1 x 1 light panel at height 1, seen from straight
//           above with an orthographic camera; linear output * 2. Matches a closed-form form factor.
//           TEST_LIGHT_Y, TEST_LIGHT_HALF and TEST_LIGHT_LE move, resize and dim the panel.
//   MODE 4  glass furnace: a lossless glass sphere (or cube, TEST_GLASS_CUBE 1) in a uniform white sky;
//           every path keeps weight 1, so every pixel is exactly 1; linear output * 0.4
//   MODE 5  a glass slab 1 thick in front of an emitting wall of radiance 1, seen head-on by an
//           orthographic camera: the pixel is the slab's transmittance; linear output * 0.4.
//           IOR and GLASS_SIGMA_R / _G / _B set the glass (the default is a light teal).
//   LIGHT_SAMPLING 0 / 1 / 2: BSDF sampling only / light sampling (next event estimation) only /
//           both, weighted by the power heuristic (multiple importance sampling; the default).
#ifndef MODE
#define MODE 0
#endif
#ifndef SPP
#define SPP 512
#endif
#ifndef MAX_DEPTH
#define MAX_DEPTH 48
#endif
#ifndef RR_START
#define RR_START 3
#endif
#ifndef UNIFORM_HEMI
#define UNIFORM_HEMI 0
#endif
#ifndef IOR
#define IOR 1.5                  // glass index of refraction (air = 1)
#endif
#ifndef GLASS_SIGMA_R             // absorption per unit length inside glass (Beer-Lambert), per channel
#define GLASS_SIGMA_R 0.5
#endif
#ifndef GLASS_SIGMA_G
#define GLASS_SIGMA_G 0.12
#endif
#ifndef GLASS_SIGMA_B
#define GLASS_SIGMA_B 0.15
#endif
#ifndef TEST_RAW_NORMAL
#define TEST_RAW_NORMAL 0
#endif
#ifndef TEST_GLSL_REFRACT
#define TEST_GLSL_REFRACT 0
#endif
#ifndef TEST_GLASS_CUBE
#define TEST_GLASS_CUBE 0
#endif
#ifndef LIGHT_SAMPLING
#define LIGHT_SAMPLING 2         // 0: BSDF sampling only, 1: light sampling (NEE) only, 2: both, MIS power heuristic
#endif
#ifndef LINEAR_OUT
#define LINEAR_OUT 0
#endif
#ifndef SEED_OFFSET
#define SEED_OFFSET 0.0
#endif

const float PI = 3.14159265359;
const float FAR = 1e9;
const vec3 GLASS_SIGMA = vec3(GLASS_SIGMA_R, GLASS_SIGMA_G, GLASS_SIGMA_B);
#ifndef ORIGIN_OFFSET
#define ORIGIN_OFFSET 1e-4
#endif
#ifndef HIT_EPS
#define HIT_EPS 1e-3
#endif
const float EPS = HIT_EPS;       // ignore hits closer than this: stops a bounce re-hitting its own surface

// ---- random numbers: Wichmann-Hill (three small LCGs whose products stay below 2^24, so float32
// arithmetic is exact; a large argument to sin() would not be). Seeded per pixel and per SEED_OFFSET.
vec3 gS;
float lcg(float s, float a, float m) { s = mod(s * a, m); return s < 0.0 ? s + m : s; }
float rnd() {
  gS = vec3(lcg(gS.x, 171.0, 30269.0), lcg(gS.y, 172.0, 30307.0), lcg(gS.z, 170.0, 30323.0));
  return fract(gS.x / 30269.0 + gS.y / 30307.0 + gS.z / 30323.0);
}
void seedRandom(vec2 fragCoord, float stream) {
  float idx = floor(fragCoord.y) * 4096.0 + floor(fragCoord.x);          // pixel index, exact below 2^24
  gS = vec3(1.0 + mod(idx, 30268.0),
            1.0 + mod(floor(idx / 30268.0) * 977.0 + stream, 30306.0),
            1.0 + mod(idx * 0.5 + 17.0 * stream + 1.0, 30322.0));
  gS = floor(gS);
  for (int i = 0; i < 4; i++) rnd();                                     // let nearby seeds drift apart
}

vec3 randomUnitVector() {          // uniform on the sphere: z uniform in [-1,1], angle uniform
  float z = 2.0 * rnd() - 1.0;
  float a = 2.0 * PI * rnd();
  float r = sqrt(max(0.0, 1.0 - z * z));
  return vec3(r * cos(a), r * sin(a), z);
}
vec3 diffuseDir(vec3 n, out float weightScale) {
#if UNIFORM_HEMI
  vec3 d = randomUnitVector();
  if (dot(d, n) < 0.0) d = -d;     // uniform hemisphere, pdf 1/(2pi): weight = albedo/pi * cos / pdf = 2 albedo cos
  weightScale = 2.0 * dot(d, n);
  return d;
#else
  vec3 d = n + randomUnitVector(); // cosine-weighted, pdf cos/pi: weight = albedo exactly
  weightScale = 1.0;
  float l = length(d);
  return l > 1e-6 ? d / l : n;
#endif
}

// ---- scene ----
// mirror: material id, 0 diffuse, 1 mirror, 2 glass (refraction with exact Fresnel, Beer-Lambert absorption)
// front: 1 when the ray hit the outside of the surface, 0 when it hit from inside (n is flipped to face the ray)
struct Hit { float dist; vec3 n; vec3 albedo; vec3 emit; float mirror; float front; };

void sphere(vec3 ro, vec3 rd, vec3 c, float r, vec3 alb, vec3 em, float mir, inout Hit h) {
  vec3 oc = ro - c;
  float b = dot(oc, rd);
  float disc = b * b - (dot(oc, oc) - r * r);
  if (disc < 0.0) return;
  float s = sqrt(disc);
  float t = -b - s;
  if (t < EPS) t = -b + s;         // inside the sphere: take the far root
  if (t < EPS || t > h.dist) return;
  h.dist = t;
#if TEST_RAW_NORMAL
  h.n = (ro + rd * t - c) / r;     // test only: the textbook form, with reflected directions left unnormalised too
#else
  h.n = normalize(ro + rd * t - c);  // (p - c) / r drifts off unit length, and inside glass that error grows bounce after bounce
#endif
  h.albedo = alb; h.emit = em; h.mirror = mir; h.front = 1.0;
  if (dot(h.n, rd) > 0.0) { h.n = -h.n; h.front = 0.0; }   // face the ray; remember we were inside
}

// axis-aligned box by the slab method; normal from the axis that set the entry distance
void box(vec3 ro, vec3 rd, vec3 lo, vec3 hi, vec3 alb, vec3 em, float mat, inout Hit h) {
  vec3 inv = 1.0 / rd;
  vec3 t0 = (lo - ro) * inv, t1 = (hi - ro) * inv;
  vec3 tn = min(t0, t1), tf = max(t0, t1);
  float tNear = max(max(tn.x, tn.y), tn.z), tFar = min(min(tf.x, tf.y), tf.z);
  if (tNear > tFar || tFar < EPS) return;
  float t = tNear > EPS ? tNear : tFar;
  if (t > h.dist) return;
  vec3 p = ro + rd * t, c = 0.5 * (lo + hi), q = (p - c) / (0.5 * (hi - lo));
  vec3 a = abs(q);
  vec3 n = a.x > a.y && a.x > a.z ? vec3(sign(q.x), 0, 0) : (a.y > a.z ? vec3(0, sign(q.y), 0) : vec3(0, 0, sign(q.z)));
  float front = 1.0;
  if (dot(n, rd) > 0.0) { n = -n; front = 0.0; }
  h.dist = t; h.n = n; h.albedo = alb; h.emit = em; h.mirror = mat; h.front = front;
}

// the one area light: a rectangle at height LIGHT_Y over [LIGHT_X] x [LIGHT_Z], facing down
#if MODE == 3
#ifndef TEST_LIGHT_Y
#define TEST_LIGHT_Y 1.0
#endif
#ifndef TEST_LIGHT_HALF
#define TEST_LIGHT_HALF 0.5
#endif
#ifndef TEST_LIGHT_LE
#define TEST_LIGHT_LE 1.0
#endif
#define HAS_LIGHT 1
const float LIGHT_Y = TEST_LIGHT_Y;
const vec2 LIGHT_X = vec2(-TEST_LIGHT_HALF, TEST_LIGHT_HALF);
const vec2 LIGHT_Z = vec2(-TEST_LIGHT_HALF, TEST_LIGHT_HALF);
const vec3 LIGHT_LE = vec3(TEST_LIGHT_LE);
#elif MODE == 0
#define HAS_LIGHT 1
const float LIGHT_Y = 3.98;
const vec2 LIGHT_X = vec2(-0.8, 0.8);
const vec2 LIGHT_Z = vec2(-0.8, 0.6);
const vec3 LIGHT_LE = vec3(14.0, 12.5, 10.5);
#else
#define HAS_LIGHT 0
#endif

// one-sided rectangle in a plane y = const, facing down (the ceiling light)
void lightPanel(vec3 ro, vec3 rd, float y, vec2 xr, vec2 zr, vec3 em, inout Hit h) {
  if (rd.y <= 0.0) return;
  float t = (y - ro.y) / rd.y;
  if (t < EPS || t > h.dist) return;
  vec3 p = ro + rd * t;
  if (p.x < xr.x || p.x > xr.y || p.z < zr.x || p.z > zr.y) return;
  h.dist = t; h.n = vec3(0, -1, 0); h.albedo = vec3(0.0); h.emit = em; h.mirror = 0.0; h.front = 1.0;
}

Hit trace(vec3 ro, vec3 rd) {
  Hit h; h.dist = FAR; h.n = vec3(0.0); h.albedo = vec3(0.0); h.emit = vec3(0.0); h.mirror = 0.0; h.front = 1.0;
#if MODE == 1
  sphere(ro, rd, vec3(0.0), 1.0, vec3(0.8), vec3(0.0), 0.0, h);
#elif MODE == 2
  sphere(ro, rd, vec3(0.0), 3.0, vec3(0.75), vec3(0.25), 0.0, h);
#elif MODE == 3
  lightPanel(ro, rd, LIGHT_Y, LIGHT_X, LIGHT_Z, LIGHT_LE, h);
  box(ro, rd, vec3(-50.0, -1.0, -50.0), vec3(50.0, 0.0, 50.0), vec3(1.0), vec3(0.0), 0.0, h);
#elif MODE == 4
#if TEST_GLASS_CUBE
  box(ro, rd, vec3(-0.8), vec3(0.8), vec3(1.0), vec3(0.0), 2.0, h);
#else
  sphere(ro, rd, vec3(0.0), 1.0, vec3(1.0), vec3(0.0), 2.0, h);
#endif
#elif MODE == 5
  box(ro, rd, vec3(-20.0, -20.0, -0.5), vec3(20.0, 20.0, 0.5), vec3(1.0), vec3(0.0), 2.0, h);       // slab, z in [-0.5, 0.5]
  box(ro, rd, vec3(-20.0, -20.0, -3.0), vec3(20.0, 20.0, -2.0), vec3(0.0), vec3(1.0), 0.0, h);      // emitting wall behind
#else
  // room: x in [-2,2], y in [0,4], z in [-2,2]; camera looks along -z through the open front
  lightPanel(ro, rd, LIGHT_Y, LIGHT_X, LIGHT_Z, LIGHT_LE, h);
  box(ro, rd, vec3(-2.2, -0.2, -2.2), vec3(-2.0, 4.2, 2.2), vec3(0.75, 0.12, 0.10), vec3(0.0), 0.0, h); // left, red
  box(ro, rd, vec3(2.0, -0.2, -2.2), vec3(2.2, 4.2, 2.2), vec3(0.12, 0.55, 0.20), vec3(0.0), 0.0, h);   // right, green
  box(ro, rd, vec3(-2.2, -0.2, -2.2), vec3(2.2, 0.0, 2.2), vec3(0.73), vec3(0.0), 0.0, h);               // floor
  box(ro, rd, vec3(-2.2, 4.0, -2.2), vec3(2.2, 4.2, 2.2), vec3(0.73), vec3(0.0), 0.0, h);                // ceiling
  box(ro, rd, vec3(-2.2, -0.2, -2.2), vec3(2.2, 4.2, -2.0), vec3(0.73), vec3(0.0), 0.0, h);              // back
  sphere(ro, rd, vec3(-0.85, 0.75, -0.6), 0.75, vec3(0.85, 0.82, 0.78), vec3(0.0), 0.0, h);        // diffuse
  sphere(ro, rd, vec3(0.95, 0.6, 0.55), 0.6, vec3(0.95), vec3(0.0), 1.0, h);                       // mirror
  sphere(ro, rd, vec3(-0.35, 0.45, 1.25), 0.45, vec3(1.0), vec3(0.0), 2.0, h);                      // glass
  box(ro, rd, vec3(0.3, 0.0, -1.6), vec3(1.5, 1.7, -0.6), vec3(0.25, 0.35, 0.75), vec3(0.0), 0.0, h);   // blue block
#endif
  return h;
}

vec3 sky(vec3 rd) {
#if MODE == 1 || MODE == 4
  return vec3(1.0);                // furnace: uniform radiance 1 in every direction
#else
  return vec3(0.0);
#endif
}

#if HAS_LIGHT && LIGHT_SAMPLING > 0
const float LIGHT_AREA = (LIGHT_X.y - LIGHT_X.x) * (LIGHT_Z.y - LIGHT_Z.x);
// solid-angle density of hitting point q on the light from p (area pdf 1/A turned into solid angle)
float lightPdf(vec3 p, vec3 q) {
  vec3 d = q - p;
  float d2 = dot(d, d), cosL = d.y / sqrt(d2);            // cos at the light: its normal is -y, the ray arrives along -d
  return cosL > 0.0 ? d2 / (cosL * LIGHT_AREA) : 0.0;
}
float bsdfPdf(vec3 n, vec3 wi) {
#if UNIFORM_HEMI
  return dot(n, wi) > 0.0 ? 1.0 / (2.0 * PI) : 0.0;
#else
  return max(dot(n, wi), 0.0) / PI;
#endif
}
float powerHeuristic(float a, float b) { return a * a / (a * a + b * b); }
#endif

vec3 radiance(vec3 ro, vec3 rd) {
  vec3 L = vec3(0.0), beta = vec3(1.0);
  bool lastDiffuse = false;        // was the previous vertex a diffuse bounce (then light sampling saw this light)?
  float lastPdfB = 0.0;            // solid-angle pdf of the BSDF sample that led here
  vec3 lastP = ro;
  for (int depth = 0; depth < MAX_DEPTH; depth++) {
    Hit h = trace(ro, rd);
    if (h.dist >= FAR) { L += beta * sky(rd); break; }
    vec3 p = ro + rd * h.dist;
#if HAS_LIGHT && LIGHT_SAMPLING == 1
    if (!lastDiffuse) L += beta * h.emit;                  // camera rays and mirror paths only: NEE covers the rest
#elif HAS_LIGHT && LIGHT_SAMPLING == 2
    if (dot(h.emit, h.emit) > 0.0)
      L += beta * h.emit * (lastDiffuse ? powerHeuristic(lastPdfB, lightPdf(lastP, p)) : 1.0);
#else
    L += beta * h.emit;
#endif
    if (dot(h.albedo, h.albedo) == 0.0) break;
    ro = p + h.n * ORIGIN_OFFSET;  // h.n faces the incoming ray, which is the side every bounce leaves on
    if (h.mirror > 1.5) {
      // glass: the ray just crossed the inside if it hit this surface from within (convex, non-overlapping solids)
      if (h.front < 0.5) beta *= exp(-GLASS_SIGMA * h.dist);
      float eta = h.front > 0.5 ? 1.0 / IOR : IOR;          // n_incident / n_transmitted
      float cosi = -dot(rd, h.n);
      float sin2t = eta * eta * (1.0 - cosi * cosi);
      float F = 1.0;                                        // total internal reflection when sin2t >= 1
      float cost = 0.0;
      if (sin2t < 1.0) {
        cost = sqrt(1.0 - sin2t);
        float rs = (eta * cosi - cost) / (eta * cosi + cost);   // exact Fresnel, unpolarised
        float rp = (cosi - eta * cost) / (cosi + eta * cost);
        F = 0.5 * (rs * rs + rp * rp);
      }
      if (rnd() < F) {
#if TEST_RAW_NORMAL
        rd = reflect(rd, h.n);                              // (test only: no renormalisation)
#else
        rd = normalize(reflect(rd, h.n));                   // pick reflection with probability F: weight stays 1
#endif
      } else {
        // Snell's law with the same cos(theta_t) the Fresnel term used (GLSL's refract() recomputes it; together
        // with unnormalised normals that lost more light in the glass furnace, see check_path_tracer.py)
#if TEST_GLSL_REFRACT
        rd = refract(rd, h.n, eta);                         // (test only)
#else
        rd = normalize(eta * rd + (eta * cosi - cost) * h.n);
#endif
        ro = p - h.n * ORIGIN_OFFSET;                       // continue on the other side of the surface
      }
      lastDiffuse = false;
    } else if (h.mirror > 0.5) {
      rd = normalize(reflect(rd, h.n));
      beta *= h.albedo;
      lastDiffuse = false;
    } else {
#if HAS_LIGHT && LIGHT_SAMPLING > 0
      // next event estimation: one point on the light, one shadow ray
      vec3 q = vec3(mix(LIGHT_X.x, LIGHT_X.y, rnd()), LIGHT_Y, mix(LIGHT_Z.x, LIGHT_Z.y, rnd()));
      vec3 toL = q - ro;
      float dist = length(toL);
      vec3 wi = toL / dist;
      float cosS = dot(h.n, wi), pl = lightPdf(ro, q);
      if (cosS > 0.0 && pl > 0.0) {
        Hit s = trace(ro, wi);
        if (s.dist > dist - 2.0 * EPS) {                   // nothing in front of the light
#if LIGHT_SAMPLING == 2
          float wl = powerHeuristic(pl, bsdfPdf(h.n, wi));
#else
          float wl = 1.0;
#endif
          L += beta * (h.albedo / PI) * LIGHT_LE * cosS / pl * wl;
        }
      }
#endif
      float w;
      rd = diffuseDir(h.n, w);
      beta *= h.albedo * w;
      lastDiffuse = true;
#if HAS_LIGHT && LIGHT_SAMPLING > 0
      lastPdfB = bsdfPdf(h.n, rd);
#endif
      lastP = ro;
    }
    if (depth + 1 >= RR_START) {   // Russian roulette: survive with p, divide by p (unbiased)
      float rr = clamp(max(beta.r, max(beta.g, beta.b)), 0.05, 0.95);
      if (rnd() > rr) break;
      beta /= rr;
    }
  }
  return L;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
  seedRandom(fragCoord, SEED_OFFSET + float(iFrame) * 101.0);
  vec3 col = vec3(0.0);
  for (int s = 0; s < SPP; s++) {
    vec2 jitter = vec2(rnd(), rnd()) - 0.5;          // anti-aliasing: a new sub-pixel position per sample
    vec2 uv = (fragCoord + jitter - 0.5 * iResolution.xy) / iResolution.y;
#if MODE == 1
    vec3 ro = vec3(0.0, 0.0, 3.2);
    vec3 rd = normalize(vec3(uv, -1.4));
#elif MODE == 2
    vec3 ro = vec3(0.3, -0.4, 0.5);
    vec3 rd = normalize(vec3(uv, -1.0));
#elif MODE == 3
    vec3 ro = vec3(uv.x * 4.0, 5.0, -uv.y * 4.0);   // orthographic, straight down: pixel -> floor point (x, z)
    vec3 rd = vec3(0.0, -1.0, 0.0);
#elif MODE == 4
    vec3 ro = vec3(0.0, 0.0, 3.2);
    vec3 rd = normalize(vec3(uv, -1.4));
#elif MODE == 5
    vec3 ro = vec3(uv * 4.0, 3.0);                   // orthographic, head-on through the slab
    vec3 rd = vec3(0.0, 0.0, -1.0);
#else
    vec3 ro = vec3(0.0, 2.0, 9.0);
    vec3 fw = normalize(vec3(0.0, 2.0, 0.0) - ro), rt = normalize(cross(fw, vec3(0, 1, 0))), up = cross(rt, fw);
    vec3 rd = normalize(uv.x * rt + uv.y * up + 1.8 * fw);
#endif
    col += radiance(ro, rd);
  }
  col /= float(SPP);
#if MODE == 0 && LINEAR_OUT
  col *= 0.25;                             // linear radiance / 4, for the convergence check
#elif MODE == 0
  col = col / (1.0 + col);                 // Reinhard tone map
  col = pow(col, vec3(1.0 / 2.2));         // gamma encode
#elif MODE == 3
  col *= 2.0;                              // linear; the brightest floor point is about 0.24
#else
  col *= 0.4;                              // linear, scaled so the expected values fit in 8 bits
#endif
  fragColor = vec4(col, 1.0);
}
