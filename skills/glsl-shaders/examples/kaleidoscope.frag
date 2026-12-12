// Kaleidoscope: polar mirror-fold of a layered fBm + ring pattern with a cosine palette.
// Valid in GLSL ES 1.00 and 3.00.
float hash(vec2 p){ p = fract(p*vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x*p.y); }
float noise(vec2 p){
  vec2 i = floor(p), f = fract(p); vec2 u = f*f*(3.0 - 2.0*f);
  return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);
}
float fbm(vec2 p){ float v = 0.0, a = 0.5; for (int i = 0; i < 5; i++){ v += a*noise(p); p = p*2.03 + 3.1; a *= 0.5; } return v; }
vec3 palette(float t){ return vec3(0.5) + vec3(0.5)*cos(6.28318*(vec3(1.0)*t + vec3(0.0, 0.10, 0.20))); }

vec2 kaleido(vec2 p, float n){                 // fold the plane into n mirrored wedges
  float a = atan(p.y, p.x), r = length(p);
  float w = 6.28318/n;
  a = mod(a, w);
  a = abs(a - 0.5*w);                          // mirror inside each wedge
  return r*vec2(cos(a), sin(a));
}

void mainImage(out vec4 fragColor, in vec2 fragCoord){
  vec2 p = (fragCoord - 0.5*iResolution.xy)/iResolution.y;
  float t = 0.1*iTime;
  float r = length(p);
  vec2 q = kaleido(p, 10.0);
  float f = fbm(q*5.0 + vec2(t, -0.5*t));
  float g = fbm(q*9.0 - 2.0*f + t);
  float petals = abs(sin(q.y*28.0 + 7.0*f));              // sharp ridges along the wedge
  float rings = 0.5 + 0.5*cos(55.0*r - 9.0*f - iTime);
  vec3 col = palette(0.9*f + 1.2*r - 0.2*t + 0.3*g);
  col *= 0.25 + 0.95*smoothstep(0.2, 0.95, rings*(1.0 - 0.6*petals) + 0.4*g);
  col += 0.6*vec3(1.0, 0.85, 0.6)*smoothstep(0.08, 0.0, abs(r - 0.18 - 0.03*f)); // glowing ring
  col += 0.5*vec3(1.0, 0.9, 0.7)*exp(-80.0*r*r);
  col *= smoothstep(0.78, 0.35, r);                        // circular vignette
  fragColor = vec4(pow(col, vec3(0.9)), 1.0);
}
