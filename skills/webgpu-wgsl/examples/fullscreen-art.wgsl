// Fullscreen-triangle fragment art: domain-warped fBm value noise + cosine palette.
// Contract (see scripts/render.mjs): 16-byte Uniforms at @group(0) @binding(0), vs_main + fs_main.
struct Uniforms {
  resolution: vec2f,   // offset 0, pixels
  time: f32,           // offset 8, seconds
  frame: u32,          // offset 12
}
@group(0) @binding(0) var<uniform> u: Uniforms;

// One triangle that covers the screen: (-1,-1), (3,-1), (-1,3). No vertex buffer needed.
@vertex fn vs_main(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f {
  let p = vec2f(f32((i << 1u) & 2u), f32(i & 2u));
  return vec4f(p * 2.0 - 1.0, 0.0, 1.0);
}

fn hash2(p: vec2f) -> f32 {                       // fract hash, stable across GPUs
  var p3 = fract(vec3f(p.xyx) * 0.1031);
  p3 += dot(p3, p3.yzx + 33.33);
  return fract((p3.x + p3.y) * p3.z);
}

fn vnoise(p: vec2f) -> f32 {
  let i = floor(p);
  let f = fract(p);
  let w = f * f * (3.0 - 2.0 * f);                // smoothstep weights
  let a = hash2(i);
  let b = hash2(i + vec2f(1.0, 0.0));
  let c = hash2(i + vec2f(0.0, 1.0));
  let d = hash2(i + vec2f(1.0, 1.0));
  return mix(mix(a, b, w.x), mix(c, d, w.x), w.y);
}

fn fbm(p0: vec2f) -> f32 {
  var p = p0;
  var amp = 0.5;
  var sum = 0.0;
  let rot = mat2x2f(0.8, 0.6, -0.6, 0.8);
  for (var k = 0; k < 6; k++) {                   // WGSL: loops need no constant bounds (unlike WebGL1)
    sum += amp * vnoise(p);
    p = rot * p * 2.02;
    amp *= 0.5;
  }
  return sum;
}

fn palette(t: f32) -> vec3f {                     // iq cosine palette a + b*cos(2pi(c*t + d))
  return vec3f(0.5) + vec3f(0.5) * cos(6.28318 * (vec3f(1.0, 1.0, 1.0) * t + vec3f(0.0, 0.15, 0.3)));
}

@fragment fn fs_main(@builtin(position) pos: vec4f) -> @location(0) vec4f {
  // pos.xy is in pixels with the origin at the TOP-left (WebGPU); flip y for math-style coordinates.
  let frag = vec2f(pos.x, u.resolution.y - pos.y);
  let uv = (frag - 0.5 * u.resolution) / u.resolution.y;
  let t = u.time * 0.15;
  let p = uv * 3.0;
  let q = vec2f(fbm(p + vec2f(0.0, t)), fbm(p + vec2f(5.2, 1.3 - t)));
  let r = vec2f(fbm(p + 4.0 * q + vec2f(1.7, 9.2)), fbm(p + 4.0 * q + vec2f(8.3, 2.8) + t));
  let n = fbm(p + 4.0 * r);
  var col = palette(n * 1.4 + 0.2 * length(q));
  col *= 0.6 + 0.8 * n;
  col = mix(col, vec3f(0.05, 0.02, 0.1), smoothstep(0.6, 1.1, length(uv)));  // vignette
  return vec4f(clamp(col, vec3f(0.0), vec3f(1.0)), 1.0);
}
