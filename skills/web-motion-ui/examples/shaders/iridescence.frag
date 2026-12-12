// Iridescence: thin-film look = cosine palette driven by a slowly evolving interference pattern.
void mainImage(out vec4 fragColor, in vec2 fragCoord){
  vec2 p = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
  float t = iTime * 0.3;
  vec2 q = p;
  for (int i = 1; i < 6; i++) {                                  // iterated warp (cheap turbulence)
    float fi = float(i);
    q += vec2(0.6 / fi * sin(fi * q.y * 3.0 + t + 0.3 * fi), 0.6 / fi * cos(fi * q.x * 3.0 + t + 0.5 * fi));
  }
  float film = length(q) * 2.0;
  vec3 col = 0.55 + 0.45 * cos(6.28318 * (film + vec3(0.0, 0.1, 0.2)));
  fragColor = vec4(mix(col, vec3(0.95), 0.15), 1.0);
}
