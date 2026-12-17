// Mandelbulb (power 8), sphere-traced with the scalar-derivative distance estimate.
// Triplex power (White and Nylander, 2009): r = |w|, theta = acos(w.z/r), phi = atan(w.y, w.x),
//   w^n = r^n (sin(n theta) cos(n phi), sin(n theta) sin(n phi), cos(n theta));   iterate w = w^n + c.
// Distance estimate: carry dr = n r^(n-1) dr + 1 alongside the orbit, then d = 0.5 log(r) r / dr.
// The bulb lives inside |c| < 1.2, so rays first clip to a sphere of radius 1.25.
// The fractal's own z axis (its 7-fold symmetry axis for n = 8) is drawn vertical: map world p to p.xzy.
// Colour comes from an orbit trap (closest approach of the orbit to the origin).
// scripts/check_mandelbulb.py tests this distance estimate in numpy and compares a hit mask of this
// shader (MASK_ONLY 1) with a numpy sphere tracer. Valid in GLSL ES 1.00 and 3.00.
#define POWER 8.0
#define ITERS 10
#define BAIL 2.0
#define MASK_ONLY 0

// returns (distance estimate, orbit trap)
vec2 bulb(vec3 c){
  vec3 w = c;
  float dr = 1.0, r = length(w), trap = dot(w, w);
  for (int i = 0; i < ITERS; i++){
    r = length(w);
    if (r > BAIL) break;
    float th = acos(clamp(w.z/max(r, 1e-9), -1.0, 1.0));
    float ph = atan(w.y, w.x);
    dr = POWER*pow(r, POWER - 1.0)*dr + 1.0;
    float rn = pow(r, POWER);
    th *= POWER; ph *= POWER;
    w = rn*vec3(sin(th)*cos(ph), sin(th)*sin(ph), cos(th)) + c;
    trap = min(trap, dot(w, w));
  }
  r = length(w);
  return vec2(0.5*log(r)*r/dr, trap);
}
vec2 map(vec3 p){ return bulb(p.xzy); }

vec3 calcNormal(vec3 p, float h){                        // tetrahedron technique
  const vec2 k = vec2(1.0, -1.0);
  return normalize(k.xyy*map(p + k.xyy*h).x + k.yyx*map(p + k.yyx*h).x +
                   k.yxy*map(p + k.yxy*h).x + k.xxx*map(p + k.xxx*h).x);
}
vec2 sphere(vec3 ro, vec3 rd, float r){                   // entry and exit distance, or (-1, -1)
  float b = dot(ro, rd), c = dot(ro, ro) - r*r, h = b*b - c;
  if (h < 0.0) return vec2(-1.0);
  h = sqrt(h);
  return vec2(-b - h, -b + h);
}
float softShadow(vec3 ro, vec3 rd){
  float res = 1.0, t = 0.01;
  for (int i = 0; i < 40; i++){
    float h = map(ro + rd*t).x;
    res = min(res, 10.0*h/t);
    t += clamp(h, 0.005, 0.1);
    if (res < 0.002 || t > 2.5) break;
  }
  return clamp(res, 0.0, 1.0);
}
vec3 aces(vec3 x){ return clamp((x*(2.51*x + 0.03))/(x*(2.43*x + 0.59) + 0.14), 0.0, 1.0); } // Narkowicz fit

void mainImage(out vec4 fragColor, in vec2 fragCoord){
  vec2 uv = (fragCoord - 0.5*iResolution.xy)/iResolution.y;
  float a = 0.6 + 0.15*iTime;                              // slow orbit
  vec3 ro = 4.0*vec3(cos(a)*cos(0.45), sin(0.45), sin(a)*cos(0.45));
  vec3 ww = normalize(-ro), uu = normalize(cross(ww, vec3(0.0, 1.0, 0.0))), vv = cross(uu, ww);
  vec3 rd = normalize(uv.x*uu + uv.y*vv + 1.5*ww);

  float hit = 0.0, t = 0.0, trap = 0.0, steps = 0.0;
  vec2 span = sphere(ro, rd, 1.25);
  if (span.y > 0.0){
    t = max(span.x, 0.0);
    for (int i = 0; i < 200; i++){
      vec2 h = map(ro + rd*t);
      if (h.x < 0.0005*t){ hit = 1.0; trap = h.y; break; }
      t += h.x;
      steps += 1.0;
      if (t > span.y) break;
    }
  }
#if MASK_ONLY
  fragColor = vec4(vec3(hit), 1.0);
  return;
#endif
  vec3 bg = mix(vec3(0.02, 0.02, 0.05), vec3(0.10, 0.08, 0.16), 0.5 + 0.5*uv.y);
  vec3 col = bg;
  if (hit > 0.5){
    vec3 p = ro + rd*t;
    vec3 n = calcNormal(p, 0.0005*t);
    vec3 L = normalize(vec3(0.6, 0.8, -0.3));
    float dif = clamp(dot(n, L), 0.0, 1.0)*softShadow(p + n*0.002, L);
    float occ = clamp(1.0 - steps/120.0, 0.0, 1.0);        // march steps as cheap occlusion
    occ *= clamp(0.35 + 0.65*sqrt(trap), 0.0, 1.0);        // deep folds have orbits that dip low
    vec3 base = 0.5 + 0.5*cos(6.2832*(vec3(0.0, 0.15, 0.3) + 0.9*sqrt(trap) + 0.55));
    float fre = pow(clamp(1.0 + dot(n, rd), 0.0, 1.0), 3.0);
    col = base*(0.15*occ + 1.6*dif*vec3(1.0, 0.92, 0.8)) + 0.25*fre*occ*vec3(0.6, 0.7, 1.0);
  }
  col = aces(col);
  fragColor = vec4(pow(col, vec3(0.4545)), 1.0);
}
