// glslViewer one-file multipass sketch: three passes from one source, picked by defines.
//   BUFFER_0         draws three orbiting coloured dots              -> u_buffer0
//   DOUBLE_BUFFER_0  advects its own last frame along a swirl field,
//                    fades it and adds u_buffer0 (ink that smears)   -> u_doubleBuffer0
//   main             tone-maps the ink and darkens the corners
// Real app:   glslViewer ink-swirl.frag     (screenshot: glslViewer ink-swirl.frag -e wait,4 -E screenshot,ink.png)
// Headless:   node ../../scripts/glslviewer-render.mjs ink-swirl.frag --time 4 --out ink.png
// Written for GLSL 1.20 / ES 1.00 (texture2D, gl_FragColor), which both run.
#ifdef GL_ES
precision highp float;
#endif

uniform float u_time;
uniform int u_frame;
uniform vec2 u_resolution;
uniform sampler2D u_buffer0;        // declaring these two is what creates the extra passes
uniform sampler2D u_doubleBuffer0;

vec3 palette(float t) { return 0.5 + 0.5 * cos(6.28318 * (t + vec3(0.0, 0.33, 0.67))); }

void main() {
  vec2 uv = gl_FragCoord.xy / u_resolution;
  vec2 p = (gl_FragCoord.xy - 0.5 * u_resolution) / u_resolution.y;

#if defined(BUFFER_0)
  vec3 col = vec3(0.0);
  for (int i = 0; i < 3; i++) {
    float fi = float(i);
    float a = u_time * (0.7 + 0.25 * fi) + fi * 2.094;
    vec2 c = 0.28 * vec2(cos(a), sin(1.3 * a + fi));
    float d = length(p - c);
    col += palette(fi * 0.31 + 0.05 * u_time) * smoothstep(0.045, 0.0, d);
  }
  gl_FragColor = vec4(col, 1.0);

#elif defined(DOUBLE_BUFFER_0)
  // swirl: rotate around the centre, faster near it, and pull slightly inward
  float r = length(p);
  float ang = 0.06 * exp(-2.5 * r);
  vec2 q = mat2(cos(ang), -sin(ang), sin(ang), cos(ang)) * p * 1.004;
  vec2 back = q * u_resolution.y / u_resolution + 0.5;
  vec3 prev = texture2D(u_doubleBuffer0, back).rgb;
  vec3 ink = max(prev * 0.99 - 1.0 / 255.0, 0.0);    // 8-bit buffers need the small subtraction to reach 0
  if (u_frame == 0) ink = vec3(0.0);
  ink = max(ink, texture2D(u_buffer0, uv).rgb);
  gl_FragColor = vec4(ink, 1.0);

#else
  vec3 ink = texture2D(u_doubleBuffer0, uv).rgb;
  vec3 col = vec3(0.03, 0.03, 0.05) + 1.2 * ink / (1.0 + ink);
  col *= 1.0 - 0.6 * dot(p, p);
  gl_FragColor = vec4(pow(col, vec3(0.9)), 1.0);
#endif
}
