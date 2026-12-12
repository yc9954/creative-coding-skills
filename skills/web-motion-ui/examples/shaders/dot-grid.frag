// Dot grid: one disc per cell; dots near the pointer grow and brighten (iMouse in pixels, GL y-up).
void mainImage(out vec4 fragColor, in vec2 fragCoord){
  float cell = 28.0;
  vec2 id = floor(fragCoord / cell), local = fract(fragCoord / cell) - 0.5;
  vec2 center = (id + 0.5) * cell;
  float d = length(center - iMouse.xy);
  float near = exp(-d * d / (2.0 * 140.0 * 140.0));            // gaussian falloff, 140 px sigma
  float wave = 0.5 + 0.5 * sin(iTime * 2.0 - length(center) * 0.02);
  float r = 0.12 + 0.18 * near + 0.04 * wave;
  float dotMask = smoothstep(r, r - 0.04, length(local));
  vec3 col = mix(vec3(0.25, 0.27, 0.35), vec3(0.55, 0.45, 1.0), near);
  fragColor = vec4(vec3(0.04, 0.04, 0.06) + col * dotMask, 1.0);
}
