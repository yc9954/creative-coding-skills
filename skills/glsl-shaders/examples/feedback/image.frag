// Image pass for the feedback example: shows Buffer A (iChannel0) with a soft glow and vignette.
// Valid in GLSL ES 1.00 and 3.00.
void mainImage(out vec4 fragColor, in vec2 fragCoord){
  vec2 uv = fragCoord/iResolution.xy;
  vec3 col = texture(iChannel0, uv).rgb;
  vec2 px = 2.0/iResolution.xy;                      // cheap 4-tap glow
  vec3 glow = texture(iChannel0, uv + vec2(px.x, 0.0)).rgb + texture(iChannel0, uv - vec2(px.x, 0.0)).rgb
            + texture(iChannel0, uv + vec2(0.0, px.y)).rgb + texture(iChannel0, uv - vec2(0.0, px.y)).rgb;
  col = col + 0.35*glow;
  col = 1.0 - exp(-1.6*col);                        // soft exposure curve
  vec2 q = uv - 0.5;
  col *= 1.0 - 0.8*dot(q, q);
  col += vec3(0.015, 0.012, 0.03);                  // lift blacks slightly
  fragColor = vec4(col, 1.0);
}
