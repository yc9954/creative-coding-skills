// Threads: many thin sine lines with per-line phase; anti-aliased with a distance / fwidth-free width.
void mainImage(out vec4 fragColor, in vec2 fragCoord){
  vec2 uv = fragCoord / iResolution.xy;
  vec3 col = vec3(0.02, 0.02, 0.03);
  float px = 1.0 / iResolution.y;
  for (int i = 0; i < 24; i++) {
    float fi = float(i);
    float y = 0.5 + (fi - 12.0) * 0.012
            + 0.12 * sin(uv.x * 3.0 + iTime * 0.5 + fi * 0.25) * sin(uv.x * 1.3 - iTime * 0.2);
    float d = abs(uv.y - y);
    float line = smoothstep(1.8 * px, 0.0, d);
    col += line * mix(vec3(0.3, 0.6, 1.0), vec3(1.0, 0.4, 0.7), fi / 23.0) * 0.8;
  }
  fragColor = vec4(col, 1.0);
}
