// Flow-field particles splatted into a density image with atomics, then tone-mapped into a storage texture.
// Trails come for free: the density buffer is never cleared between frames, so paths accumulate.
struct U { size: vec2u, frame: u32, exposure: f32 }  // 16 bytes
@group(0) @binding(0) var<uniform> u: U;
@group(0) @binding(1) var<storage, read_write> parts: array<vec2f>;          // positions in pixels
@group(0) @binding(2) var<storage, read_write> density: array<atomic<u32>>;  // one counter per pixel
@group(0) @binding(3) var view: texture_storage_2d<rgba8unorm, write>;

fn flow(p: vec2f) -> vec2f {                     // smooth, deterministic curl-ish field from trig sums
  let q = p / f32(u.size.x) * 6.0;
  let a = sin(q.x * 1.3 + cos(q.y * 0.9)) * 2.0 + cos(q.y * 1.7 - sin(q.x * 0.6)) * 1.5;
  return vec2f(cos(a), sin(a));
}

fn splatAt(p: vec2f) {
  let ip = vec2u(p);                              // p is kept inside [0, size) by the wrap below
  atomicAdd(&density[ip.y * u.size.x + ip.x], 1u);
}

@compute @workgroup_size(64)
fn advect(@builtin(global_invocation_id) id: vec3u) {
  if (id.x >= arrayLength(&parts)) { return; }
  let s = vec2f(u.size);
  var p = parts[id.x] + flow(parts[id.x]) * 0.9;
  p = p - s * floor(p / s);                       // wrap into [0, size)
  p = min(p, s - vec2f(0.001));                   // guard float rounding at the upper edge
  parts[id.x] = p;
  splatAt(p);
}

@compute @workgroup_size(64)
fn splat(@builtin(global_invocation_id) id: vec3u) { // splat only (used by the exactness test)
  if (id.x >= arrayLength(&parts)) { return; }
  splatAt(parts[id.x]);
}

@compute @workgroup_size(8, 8)
fn tonemap(@builtin(global_invocation_id) id: vec3u) {
  if (id.x >= u.size.x || id.y >= u.size.y) { return; }
  let d = f32(atomicLoad(&density[id.y * u.size.x + id.x]));
  let t = 1.0 - exp(-d * u.exposure);
  let col = pow(vec3f(t), vec3f(2.2, 1.1, 0.6)) * vec3f(1.0, 0.95, 0.9);   // blue-to-white ramp on dark
  textureStore(view, id.xy, vec4f(col + vec3f(0.02, 0.02, 0.04) * (1.0 - t), 1.0));
}
