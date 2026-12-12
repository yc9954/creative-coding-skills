// 2D SDF composition: circle, box, hexagon, star blended with smooth-min, with pixel-exact AA,
// drop shadow and iso-lines. Distance functions after iquilezles.org/articles/distfunctions2d
// and smooth-min after iquilezles.org/articles/smin. Valid in GLSL ES 1.00 and 3.00.
float sdCircle(vec2 p, float r){ return length(p) - r; }
float sdBox(vec2 p, vec2 b){ vec2 d = abs(p) - b; return length(max(d, 0.0)) + min(max(d.x, d.y), 0.0); }
float sdHexagon(vec2 p, float r){
  const vec3 k = vec3(-0.866025404, 0.5, 0.577350269);
  p = abs(p);
  p -= 2.0*min(dot(k.xy, p), 0.0)*k.xy;
  p -= vec2(clamp(p.x, -k.z*r, k.z*r), r);
  return length(p)*sign(p.y);
}
float sdStar5(vec2 p, float r, float rf){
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
float smin(float a, float b, float k){ float h = max(k - abs(a - b), 0.0)/k; return min(a, b) - h*h*k*0.25; }
mat2 rot(float a){ float c = cos(a), s = sin(a); return mat2(c, s, -s, c); }

float scene(vec2 p, float t){
  float d = sdCircle(p - vec2(-0.55 + 0.08*sin(t), 0.18), 0.22);
  d = smin(d, sdBox(rot(0.4 + 0.3*t)*(p - vec2(0.0, -0.12)), vec2(0.20, 0.12)) - 0.03, 0.12);
  d = smin(d, sdHexagon(rot(-0.2*t)*(p - vec2(0.52, 0.12)), 0.18), 0.10);
  d = smin(d, sdStar5(rot(0.15*t)*(p - vec2(0.05, 0.34 + 0.05*cos(1.3*t))), 0.17, 0.45), 0.08);
  return d;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord){
  vec2 p = 1.7*(fragCoord - 0.5*iResolution.xy)/iResolution.y; // y in [-0.85, 0.85]
  float px = 1.7/iResolution.y;                                // one pixel in p units
  float t = iTime;
  float d = scene(p, t);
  float ds = scene(p - vec2(0.025, -0.035), t);              // offset copy for a soft shadow

  vec3 bg = mix(vec3(0.93, 0.90, 0.84), vec3(0.85, 0.80, 0.74), p.y + 0.5);
  bg *= 1.0 - 0.06*smoothstep(0.0, 0.3, abs(fract(d*18.0) - 0.5))*step(0.0, d); // iso-lines outside
  bg *= 1.0 - 0.35*(1.0 - smoothstep(0.0, 0.07, ds));        // shadow
  vec3 fill = mix(vec3(0.95, 0.36, 0.22), vec3(0.17, 0.33, 0.62), smoothstep(-0.5, 0.6, p.x + 0.3*p.y));
  fill *= 0.85 + 0.15*smoothstep(-0.08, 0.0, d);             // darker toward the inside edge
  vec3 col = mix(fill, bg, smoothstep(-px, px, d));           // 2-pixel AA edge
  col = mix(col, vec3(0.08), 1.0 - smoothstep(0.0, 1.5*px, abs(d) - 0.004)); // outline
  col *= 1.0 - 0.12*dot(p, p);                                // vignette
  fragColor = vec4(col, 1.0);
}
