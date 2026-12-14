// MODE: POINTS COUNT: 24000
// Vertex shader art: no geometry, only vertexId 0..vertexCount-1. Each vertex is one seed of a
// golden-angle (Vogel) spiral; seeds breathe along their radius and the head of the spiral swirls.
// Render: node ../../scripts/vsa-render.mjs phyllotaxis-bloom.vert --out bloom.png --time 2
#define PI 3.14159265
#define GOLDEN_ANGLE 2.39996323   // pi * (3 - sqrt(5))

vec3 hsv2rgb(vec3 c) {
  vec3 p = abs(fract(c.xxx + vec3(0.0, 2.0 / 3.0, 1.0 / 3.0)) * 6.0 - 3.0);
  return c.z * mix(vec3(1.0), clamp(p - 1.0, 0.0, 1.0), c.y);
}

void main() {
  float u = vertexId / vertexCount;                 // 0..1 along the spiral
  float a = vertexId * GOLDEN_ANGLE;
  float r = sqrt(u);                                 // equal-area spacing
  float wave = sin(r * 18.0 - time * 2.2);           // ring that travels outwards
  r *= 0.86 + 0.06 * wave;
  a += 0.9 * (1.0 - r) * sin(time * 0.6);            // the inner part swirls more than the rim
  vec2 p = vec2(cos(a), sin(a)) * r * 0.92;
  p.x *= resolution.y / resolution.x;                // keep it round on non-square canvases
  gl_Position = vec4(p, 0.0, 1.0);
  gl_PointSize = mix(1.5, 5.0, smoothstep(-0.2, 1.0, wave)) * resolution.y / 800.0;
  float hue = 0.62 + 0.25 * u + 0.08 * wave;
  v_color = vec4(hsv2rgb(vec3(hue, 0.65, 0.55 + 0.45 * smoothstep(-0.5, 1.0, wave))), 0.85);
}
