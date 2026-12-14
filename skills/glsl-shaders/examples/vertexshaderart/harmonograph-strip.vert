// MODE: LINE_STRIP COUNT: 12000
// One long LINE_STRIP: vertex i is the pen position at "time" i of a damped two-pendulum
// harmonograph. The frequencies drift with time, so the figure slowly re-knots itself.
// Render: node ../../scripts/vsa-render.mjs harmonograph-strip.vert --out strip.png --time 2

void main() {
  float t = vertexId / vertexCount * 120.0;          // pen time along the curve
  float d = exp(-t * 0.018);                         // damping: the curve winds inwards
  float f1 = 2.01 + 0.004 * sin(time * 0.3), f2 = 3.0, f3 = 2.99 + 0.006 * cos(time * 0.2);
  vec2 p = vec2(sin(t * f1 + time * 0.25) + 0.6 * sin(t * f3 + 1.7),
                sin(t * f2) * 0.8 + 0.6 * cos(t * f1 + 0.4)) * d * 0.55;
  p.x *= resolution.y / resolution.x;
  gl_Position = vec4(p, 0.0, 1.0);
  float u = vertexId / vertexCount;
  v_color = vec4(mix(vec3(1.0, 0.55, 0.25), vec3(0.3, 0.6, 1.0), u), 0.35 + 0.5 * d);
}
