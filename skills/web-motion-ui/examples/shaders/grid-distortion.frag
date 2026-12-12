// Grid distortion: a line grid whose lookup coordinates are pushed away from the pointer, which pinches the
// lines toward it like a lens (flip the sign for a bulge), plus a slow ripple.
void mainImage(out vec4 fragColor, in vec2 fragCoord){
  vec2 p = fragCoord;
  vec2 toM = p - iMouse.xy;
  float d = length(toM);
  p += normalize(toM + 1e-4) * 60.0 * exp(-d * d / (2.0 * 120.0 * 120.0));   // lens around the pointer
  p += 6.0 * vec2(sin(p.y * 0.02 + iTime), cos(p.x * 0.02 + iTime));          // slow ripple
  vec2 g = abs(fract(p / 40.0 - 0.5) - 0.5) * 40.0;                          // distance to grid lines (px)
  float line = smoothstep(1.5, 0.0, min(g.x, g.y));
  vec3 col = vec3(0.03, 0.03, 0.05) + line * mix(vec3(0.2, 0.9, 0.8), vec3(0.9, 0.9, 1.0), exp(-d / 200.0));
  fragColor = vec4(col, 1.0);
}
