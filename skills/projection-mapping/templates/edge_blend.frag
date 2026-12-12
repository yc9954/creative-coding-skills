// Edge-blend + corner-pin output pass (ShaderToy-style mainImage, GLSL ES 1.00 compatible).
// iChannel0 = your content. uOverlapL / uOverlapR = overlap width as a fraction of this projector's
// output on the left / right side (0 = no blend). Same curve as scripts/pmlib.py blend_weights().
// Set uniforms in your host; defaults below make it run as-is in ShaderToy (right-side blend only).
#ifndef BLEND_P
#define BLEND_P 2.0
#endif
#ifndef BLEND_GAMMA
#define BLEND_GAMMA 2.2
#endif
float ramp(float x) {                 // Paul Bourke: a = 0.5
  x = clamp(x, 0.0, 1.0);
  float f = x < 0.5 ? 0.5 * pow(2.0 * x, BLEND_P) : 1.0 - 0.5 * pow(2.0 * (1.0 - x), BLEND_P);
  return pow(f, 1.0 / BLEND_GAMMA);
}
void mainImage(out vec4 fragColor, in vec2 fragCoord) {
  vec2 uv = fragCoord / iResolution.xy;
  float overlapL = 0.0, overlapR = 0.2;
  float w = 1.0;
  if (overlapL > 0.0) w *= ramp(uv.x / overlapL);
  if (overlapR > 0.0) w *= ramp((1.0 - uv.x) / overlapR);
  vec3 col = texture2D(iChannel0, uv).rgb;
  fragColor = vec4(col * w, 1.0);
}
