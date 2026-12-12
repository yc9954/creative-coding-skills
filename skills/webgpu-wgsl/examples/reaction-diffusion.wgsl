// Gray-Scott reaction-diffusion on ping-pong STORAGE TEXTURES (rgba32float: r = A, g = B).
// Reads the previous state with textureLoad (no sampler: rgba32float is unfilterable), writes the next
// one with textureStore. Rates are pipeline-overridable constants (set via `constants` at pipeline creation).
override feed: f32 = 0.055;
override kill: f32 = 0.062;
override dA: f32 = 1.0;
override dB: f32 = 0.5;

@group(0) @binding(0) var src: texture_2d<f32>;
@group(0) @binding(1) var dst: texture_storage_2d<rgba32float, write>;
@group(0) @binding(2) var view: texture_storage_2d<rgba8unorm, write>;

fn at(p: vec2i, size: vec2i) -> vec2f {                 // toroidal wrap
  return textureLoad(src, (p + size) % size, 0).rg;
}

@compute @workgroup_size(8, 8)
fn step(@builtin(global_invocation_id) id: vec3u) {
  let size = vec2i(textureDimensions(src));
  let p = vec2i(id.xy);
  if (p.x >= size.x || p.y >= size.y) { return; }
  let c = at(p, size);
  // 3x3 Laplacian: centre -1, edges 0.2, corners 0.05 (sum 0)
  let edges = at(p + vec2i(1, 0), size) + at(p - vec2i(1, 0), size) + at(p + vec2i(0, 1), size) + at(p - vec2i(0, 1), size);
  let corners = at(p + vec2i(1, 1), size) + at(p + vec2i(-1, 1), size) + at(p + vec2i(1, -1), size) + at(p + vec2i(-1, -1), size);
  let lap = 0.2 * edges + 0.05 * corners - c;
  let abb = c.x * c.y * c.y;
  let a = c.x + (dA * lap.x - abb + feed * (1.0 - c.x));
  let b = c.y + (dB * lap.y + abb - (kill + feed) * c.y);
  textureStore(dst, p, vec4f(clamp(a, 0.0, 1.0), clamp(b, 0.0, 1.0), 0.0, 1.0));
}

@compute @workgroup_size(8, 8)
fn colorize(@builtin(global_invocation_id) id: vec3u) {
  let size = vec2i(textureDimensions(src));
  let p = vec2i(id.xy);
  if (p.x >= size.x || p.y >= size.y) { return; }
  let s = textureLoad(src, p, 0).rg;
  let t = clamp((s.x - s.y) * 1.2 - 0.1, 0.0, 1.0);     // A - B: ~1 empty, low inside patterns
  let col = 0.5 + 0.5 * cos(6.28318 * (vec3f(0.8, 0.9, 1.0) * t + vec3f(0.55, 0.6, 0.7)));
  textureStore(view, p, vec4f(col * (0.25 + 0.75 * t), 1.0));
}
