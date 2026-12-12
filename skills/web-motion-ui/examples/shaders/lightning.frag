// Lightning: a vertical bolt whose x offset is fractal noise (fbm) of y; glow = 1/distance falloff.
float hash(float n){ return fract(sin(n) * 43758.5453); }
float noise1(float x){ float i = floor(x), f = fract(x); return mix(hash(i), hash(i + 1.0), f * f * (3.0 - 2.0 * f)); }
float fbm(float x){ float v = 0.0, a = 0.5; for (int i = 0; i < 6; i++) { v += a * noise1(x); x *= 2.03; a *= 0.5; } return v; }
void mainImage(out vec4 fragColor, in vec2 fragCoord){
  vec2 uv = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
  float seed = floor(iTime * 4.0);                               // new bolt shape 4x per second
  float x = (fbm(uv.y * 3.0 + seed * 13.1) - 0.5) * 0.6;
  float d = abs(uv.x - x);
  float flicker = 0.6 + 0.4 * hash(seed);
  float glow = 0.004 / max(d, 0.0015) * flicker;
  vec3 col = vec3(0.02, 0.02, 0.06) + vec3(0.45, 0.55, 1.0) * glow + vec3(1.0) * smoothstep(0.003, 0.0, d);
  fragColor = vec4(col, 1.0);
}
