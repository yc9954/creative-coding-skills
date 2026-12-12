// Raymarched smooth-union SDF blobs with soft shadows; same 16-byte Uniforms contract as fullscreen-art.wgsl.
struct Uniforms { resolution: vec2f, time: f32, frame: u32 }
@group(0) @binding(0) var<uniform> u: Uniforms;

@vertex fn vs_main(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f {
  let p = vec2f(f32((i << 1u) & 2u), f32(i & 2u));
  return vec4f(p * 2.0 - 1.0, 0.0, 1.0);
}

fn smin(a: f32, b: f32, k: f32) -> f32 {
  let h = clamp(0.5 + 0.5 * (b - a) / k, 0.0, 1.0);
  return mix(b, a, h) - k * h * (1.0 - h);
}

fn map(p: vec3f) -> f32 {
  var d = p.y + 1.0;                                  // ground plane
  var blobs = 1e9;
  for (var i = 0; i < 5; i++) {
    let fi = f32(i);
    let c = vec3f(sin(u.time * 0.7 + fi * 1.3) * 1.2, 0.2 * sin(u.time + fi), cos(u.time * 0.5 + fi * 2.1) * 0.8);
    blobs = smin(blobs, length(p - c) - (0.35 + 0.08 * fi), 0.45);
  }
  return min(d, blobs);
}

fn normal(p: vec3f) -> vec3f {                        // tetrahedron gradient
  let e = vec2f(1.0, -1.0) * 0.0007;
  return normalize(e.xyy * map(p + e.xyy) + e.yyx * map(p + e.yyx) + e.yxy * map(p + e.yxy) + e.xxx * map(p + e.xxx));
}

fn softShadow(ro: vec3f, rd: vec3f) -> f32 {
  var res = 1.0;
  var t = 0.02;
  for (var i = 0; i < 48; i++) {
    let h = map(ro + rd * t);
    res = min(res, 8.0 * h / t);
    t += clamp(h, 0.02, 0.25);
    if (res < 0.001 || t > 8.0) { break; }
  }
  return clamp(res, 0.0, 1.0);
}

@fragment fn fs_main(@builtin(position) pos: vec4f) -> @location(0) vec4f {
  let frag = vec2f(pos.x, u.resolution.y - pos.y);
  let uv = (frag - 0.5 * u.resolution) / u.resolution.y;
  let ro = vec3f(0.0, 1.0, 6.5);
  let rd = normalize(vec3f(uv.x, uv.y - 0.15, -1.8));
  var t = 0.0;
  var hit = false;
  for (var i = 0; i < 128; i++) {
    let d = map(ro + rd * t);
    if (d < 0.0005 * t) { hit = true; break; }
    t += d;
    if (t > 20.0) { break; }
  }
  let sky = mix(vec3f(0.55, 0.6, 0.75), vec3f(0.12, 0.15, 0.3), clamp(uv.y + 0.5, 0.0, 1.0));
  var col = sky;
  if (hit) {
    let p = ro + rd * t;
    let n = normal(p);
    let l = normalize(vec3f(0.6, 0.8, 0.4));
    let dif = clamp(dot(n, l), 0.0, 1.0) * softShadow(p + n * 0.01, l);
    let base = select(vec3f(0.9, 0.35, 0.25), vec3f(0.75), p.y < -0.99);
    col = base * (0.15 + 0.85 * dif) + 0.1 * sky * (0.5 + 0.5 * n.y);
    col = mix(col, sky, 1.0 - exp(-0.0004 * t * t * t));   // fog
  }
  col = pow(col, vec3f(1.0 / 2.2));
  return vec4f(col, 1.0);
}
