// Plasma: sum of sines (classic demoscene) mapped through a cosine palette (a + b*cos(2pi(c*t + d))).
vec3 palette(float t){ return vec3(0.5) + vec3(0.5) * cos(6.28318 * (vec3(1.0) * t + vec3(0.0, 0.33, 0.67))); }
void mainImage(out vec4 fragColor, in vec2 fragCoord){
  vec2 p = (fragCoord - 0.5 * iResolution.xy) / iResolution.y * 6.0;
  float t = iTime * 0.6;
  float v = sin(p.x + t) + sin(p.y * 1.3 - t) + sin((p.x + p.y) * 0.7 + t * 1.3)
          + sin(length(p + vec2(sin(t), cos(t))) * 1.5);
  fragColor = vec4(palette(v * 0.25 + 0.2) * 0.9, 1.0);
}
