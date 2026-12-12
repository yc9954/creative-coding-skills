// Uniform-buffer layout probe: the compute shader copies every field of Params into a flat f32 array
// so the host can check that its byte packing matches WGSL's layout rules.
// Offsets (bytes) as computed by WGSL's rules - the comments are what the host must write:
struct Params {
  a: vec3f,               // @0   size 12, align 16
  b: f32,                 // @12  packs into the vec3's 4-byte tail (legal and common)
  c: vec2f,               // @16  size 8, align 8
  d: vec3f,               // @32  NOT 24: vec3f aligns to 16, so 8 bytes of padding after c
  m: mat3x3f,             // @48  3 columns, each a vec3f padded to 16 -> size 48
  e: array<vec4f, 2>,     // @96  stride 16
  f: f32,                 // @128
}                         // struct align 16 -> size roundUp(16, 132) = 144
@group(0) @binding(0) var<uniform> p: Params;
@group(0) @binding(1) var<storage, read_write> o: array<f32, 24>;

@compute @workgroup_size(1) fn main() {
  o[0] = p.a.x; o[1] = p.a.y; o[2] = p.a.z; o[3] = p.b;
  o[4] = p.c.x; o[5] = p.c.y;
  o[6] = p.d.x; o[7] = p.d.y; o[8] = p.d.z;
  for (var col = 0; col < 3; col++) {
    for (var row = 0; row < 3; row++) { o[9 + col * 3 + row] = p.m[col][row]; }
  }
  o[18] = p.e[0].x; o[19] = p.e[0].w; o[20] = p.e[1].x; o[21] = p.e[1].w;
  o[22] = p.f;
  o[23] = 1234.0;          // sentinel: proves the shader ran
}
