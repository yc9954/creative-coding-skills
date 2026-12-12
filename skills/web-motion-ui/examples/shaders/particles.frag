// Particles: a drifting star field without buffers. Space is cut into cells; each cell owns one particle
// at a hashed position with a hashed size/twinkle. Three layers at different scales give parallax.
vec2 hash2(vec2 p){ p = vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3))); return fract(sin(p) * 43758.5453); }
float layer(vec2 uv, float scale, float speed){
  uv = uv * scale + vec2(iTime * speed, iTime * speed * 0.3);
  vec2 id = floor(uv), f = fract(uv);
  vec2 h = hash2(id);
  vec2 pos = 0.15 + 0.7 * h;                                        // keep the dot inside its cell
  float r = 0.04 + 0.08 * h.x;
  float tw = 0.6 + 0.4 * sin(iTime * (1.0 + 3.0 * h.y) + h.x * 6.28);
  return smoothstep(r, 0.0, length(f - pos)) * tw;
}
void mainImage(out vec4 fragColor, in vec2 fragCoord){
  vec2 uv = fragCoord / iResolution.y;
  float v = layer(uv, 5.0, 0.05) * 0.5 + layer(uv, 9.0, 0.1) * 0.8 + layer(uv, 16.0, 0.2);
  vec3 col = vec3(0.02, 0.02, 0.05) + v * vec3(0.75, 0.85, 1.0);
  fragColor = vec4(col, 1.0);
}
