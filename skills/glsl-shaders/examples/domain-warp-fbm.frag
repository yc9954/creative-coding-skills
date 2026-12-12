// Domain-warped fBm (Inigo Quilez, "warp" article) with a cosine palette.
// Valid in GLSL ES 1.00 and 3.00. Render: node ../scripts/render.mjs domain-warp-fbm.frag --out out.png
float hash(vec2 p){ p = fract(p*vec2(123.34, 456.21)); p += dot(p, p+45.32); return fract(p.x*p.y); }
float noise(vec2 p){
  vec2 i = floor(p), f = fract(p);
  vec2 u = f*f*(3.0-2.0*f);
  return mix(mix(hash(i), hash(i+vec2(1,0)), u.x), mix(hash(i+vec2(0,1)), hash(i+vec2(1,1)), u.x), u.y);
}
float fbm(vec2 p){
  float v = 0.0, a = 0.5;
  mat2 r = mat2(0.8, 0.6, -0.6, 0.8);
  for (int i = 0; i < 6; i++){ v += a*noise(p); p = r*p*2.02 + 17.1; a *= 0.5; }
  return v;
}
vec3 palette(float t){ // iquilezles.org/articles/palettes
  return vec3(0.5) + vec3(0.5)*cos(6.28318*(vec3(1.0)*t + vec3(0.0, 0.10, 0.20)));
}
void mainImage(out vec4 fragColor, in vec2 fragCoord){
  vec2 uv = (fragCoord - 0.5*iResolution.xy)/iResolution.y*3.0;
  vec2 q = vec2(fbm(uv + 0.05*iTime), fbm(uv + vec2(5.2, 1.3)));
  vec2 r = vec2(fbm(uv + 4.0*q + vec2(1.7, 9.2) + 0.15*iTime), fbm(uv + 4.0*q + vec2(8.3, 2.8)));
  float f = fbm(uv + 4.0*r);
  vec3 col = palette(f*1.4 + length(q)*0.6);
  col *= 0.4 + 0.8*f;
  fragColor = vec4(col, 1.0);
}
