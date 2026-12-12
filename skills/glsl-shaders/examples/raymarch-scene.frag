// Raymarched SDF scene: smooth-blended shapes on a floor with soft shadows, ambient occlusion,
// fog, ACES-fit tone mapping and sRGB gamma. Techniques from iquilezles.org (distfunctions, smin,
// rmshadows, normalsSDF). Valid in GLSL ES 1.00 and 3.00 (constant loop bounds, early break).
float sdSphere(vec3 p, float r){ return length(p) - r; }
float sdBox(vec3 p, vec3 b){ vec3 q = abs(p) - b; return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0); }
float sdTorus(vec3 p, vec2 t){ vec2 q = vec2(length(p.xz) - t.x, p.y); return length(q) - t.y; }
float smin(float a, float b, float k){ float h = max(k - abs(a - b), 0.0)/k; return min(a, b) - h*h*k*0.25; }
mat2 rot(float a){ float c = cos(a), s = sin(a); return mat2(c, s, -s, c); }

// returns (distance, material id)
vec2 map(vec3 p){
  float t = iTime;
  vec3 q = p - vec3(0.0, 0.75, 0.0);
  q.xz = rot(0.4*t)*q.xz;
  float blob = smin(sdSphere(q - vec3(0.35*sin(t), 0.1, 0.0), 0.45), sdBox(q + vec3(0.3, 0.1, 0.0), vec3(0.3)) - 0.05, 0.35);
  vec3 tq = p - vec3(1.2, 0.35, 0.3); tq.yz = rot(1.2)*tq.yz;
  float tor = sdTorus(tq, vec2(0.35, 0.12));
  float sph = sdSphere(p - vec3(-1.3, 0.3, 0.6), 0.3);
  vec2 res = vec2(p.y, 0.0);                       // floor plane y = 0
  if (blob < res.x) res = vec2(blob, 1.0);
  if (tor  < res.x) res = vec2(tor, 2.0);
  if (sph  < res.x) res = vec2(sph, 3.0);
  return res;
}
vec3 calcNormal(vec3 p){                            // tetrahedron technique
  const vec2 k = vec2(1.0, -1.0); const float h = 0.0005;
  return normalize(k.xyy*map(p + k.xyy*h).x + k.yyx*map(p + k.yyx*h).x +
                   k.yxy*map(p + k.yxy*h).x + k.xxx*map(p + k.xxx*h).x);
}
float softShadow(vec3 ro, vec3 rd, float k){
  float res = 1.0, t = 0.02;
  for (int i = 0; i < 64; i++){
    float h = map(ro + rd*t).x;
    res = min(res, k*h/t);
    t += clamp(h, 0.01, 0.25);
    if (res < 0.001 || t > 8.0) break;
  }
  return clamp(res, 0.0, 1.0);
}
float calcAO(vec3 p, vec3 n){
  float occ = 0.0, sca = 1.0;
  for (int i = 0; i < 5; i++){
    float h = 0.02 + 0.12*float(i);
    occ += (h - map(p + n*h).x)*sca;
    sca *= 0.85;
  }
  return clamp(1.0 - 2.0*occ, 0.0, 1.0);
}
vec3 aces(vec3 x){ return clamp((x*(2.51*x + 0.03))/(x*(2.43*x + 0.59) + 0.14), 0.0, 1.0); } // Narkowicz fit

void mainImage(out vec4 fragColor, in vec2 fragCoord){
  vec2 uv = (fragCoord - 0.5*iResolution.xy)/iResolution.y;
  vec3 ro = vec3(6.5*sin(0.35), 2.8, 6.5*cos(0.35));  // camera
  vec3 ta = vec3(0.0, 0.45, 0.2);
  vec3 ww = normalize(ta - ro), uu = normalize(cross(ww, vec3(0.0, 1.0, 0.0))), vv = cross(uu, ww);
  vec3 rd = normalize(uv.x*uu + uv.y*vv + 2.0*ww);

  vec3 sky = mix(vec3(0.9, 0.55, 0.35), vec3(0.12, 0.18, 0.4), clamp(rd.y*2.5 + 0.2, 0.0, 1.0));
  vec3 col = sky;
  float t = 0.0, m = -1.0;
  for (int i = 0; i < 128; i++){
    vec2 h = map(ro + rd*t);
    if (h.x < 0.0005*t){ m = h.y; break; }
    t += h.x;
    if (t > 20.0) break;
  }
  if (m >= 0.0){
    vec3 p = ro + rd*t, n = calcNormal(p);
    vec3 alb = vec3(0.6);
    if (m < 0.5) alb = vec3(0.32) + 0.12*mod(floor(p.x*2.0) + floor(p.z*2.0), 2.0); // checker floor
    else if (m < 1.5) alb = vec3(0.85, 0.18, 0.06);
    else if (m < 2.5) alb = vec3(0.05, 0.30, 0.80);
    else alb = vec3(0.95, 0.65, 0.10);
    vec3 sun = normalize(vec3(0.8, 0.45, 0.3));
    float dif = clamp(dot(n, sun), 0.0, 1.0)*softShadow(p + n*0.002, sun, 10.0);
    float occ = calcAO(p, n);
    float skyl = 0.5 + 0.5*n.y;
    float spe = pow(clamp(dot(reflect(rd, n), sun), 0.0, 1.0), 32.0)*dif;
    vec3 lin = 2.6*dif*vec3(1.0, 0.85, 0.7) + 0.35*skyl*occ*vec3(0.4, 0.5, 0.9);
    col = alb*lin + 0.6*spe;
    col = mix(col, sky, 1.0 - exp(-0.0015*t*t*t));   // fog
  }
  col = aces(col*0.6);
  col = pow(col, vec3(1.0/2.2));                     // linear -> display gamma
  fragColor = vec4(col, 1.0);
}
