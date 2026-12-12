// Boids: a compute pass updates particles (ping-pong storage buffers), a render pass draws each boid as an
// instanced triangle by binding the SAME buffer as an instance-rate VERTEX buffer (no storage in vertex stage).
struct Particle { pos: vec2f, vel: vec2f }           // 16 bytes, vertex attributes at offsets 0 and 8
struct Sim {                                          // 8 x f32 = 32 bytes, no padding surprises
  dt: f32, cohesionDist: f32, separationDist: f32, alignDist: f32,
  cohesionScale: f32, separationScale: f32, alignScale: f32, fade: f32,
}
@group(0) @binding(0) var<uniform> sim: Sim;
@group(0) @binding(1) var<storage, read> pin: array<Particle>;
@group(0) @binding(2) var<storage, read_write> pout: array<Particle>;

@compute @workgroup_size(64)
fn update(@builtin(global_invocation_id) id: vec3u) {
  let i = id.x;
  let n = arrayLength(&pin);
  if (i >= n) { return; }
  let me = pin[i];
  var center = vec2f(0.0); var nCenter = 0u;
  var away = vec2f(0.0);
  var avgVel = vec2f(0.0); var nVel = 0u;
  for (var j = 0u; j < n; j++) {
    if (j == i) { continue; }
    let o = pin[j];
    let d = distance(o.pos, me.pos);
    if (d < sim.cohesionDist) { center += o.pos; nCenter++; }
    if (d < sim.separationDist) { away -= o.pos - me.pos; }
    if (d < sim.alignDist) { avgVel += o.vel; nVel++; }
  }
  var v = me.vel;
  if (nCenter > 0u) { v += (center / f32(nCenter) - me.pos) * sim.cohesionScale; }
  if (nVel > 0u) { v += (avgVel / f32(nVel)) * sim.alignScale; }
  v += away * sim.separationScale;
  v = normalize(v) * clamp(length(v), 0.0, 0.1);      // speed limit
  var p = me.pos + v * sim.dt;
  p = select(p, p - 2.0 * sign(p), abs(p) > vec2f(1.0)); // wrap to [-1, 1]
  pout[i] = Particle(p, v);
}

struct VOut { @builtin(position) pos: vec4f, @location(0) color: vec4f }

@vertex
fn vs(@location(0) ipos: vec2f, @location(1) ivel: vec2f, @location(2) corner: vec2f) -> VOut {
  let a = -atan2(ivel.x, ivel.y);                      // point the triangle along the velocity
  let r = mat2x2f(cos(a), sin(a), -sin(a), cos(a));
  var o: VOut;
  o.pos = vec4f(ipos + r * corner, 0.0, 1.0);
  let hue = 0.5 + 0.5 * cos(6.28318 * (atan2(ivel.y, ivel.x) / 6.28318 + vec3f(0.0, 0.33, 0.67)));
  o.color = vec4f(hue * sim.fade, sim.fade);
  return o;
}

@fragment fn fs(v: VOut) -> @location(0) vec4f { return v.color; }
