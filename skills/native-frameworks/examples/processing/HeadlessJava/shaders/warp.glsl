// Poster: domain-warped value-noise bands, all maths written here. Uniforms: res, seed.
#ifdef GL_ES
precision highp float;
#endif
uniform vec2 res;
uniform float seed;
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7)) + seed) * 43758.5453); }
float vnoise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);
}
float fbm(vec2 p) { float a = 0.5, s = 0.0; for (int k = 0; k < 5; k++) { s += a * vnoise(p); p *= 2.03; a *= 0.5; } return s; }
void main() {
  vec2 uv = gl_FragCoord.xy / res.y;
  vec2 q = vec2(fbm(uv * 3.0), fbm(uv * 3.0 + 5.2));
  float v = fbm(uv * 3.0 + 2.5 * q);
  float bands = 0.5 + 0.5 * sin(v * 26.0);
  vec3 a = vec3(0.06, 0.07, 0.12), b = vec3(0.95, 0.55, 0.25), c = vec3(0.25, 0.55, 0.95);
  vec3 col = mix(a, mix(c, b, q.x), bands * smoothstep(0.2, 0.8, v));
  gl_FragColor = vec4(col, 1.0);
}
