// Conway's Game of Life on ping-pong storage buffers (one u32 per cell, toroidal wrap),
// plus a draw pass that writes the grid into an rgba8unorm storage texture (scale x scale pixels per cell).
@group(0) @binding(0) var<uniform> grid: vec2u;                       // cells in x, y
@group(0) @binding(1) var<storage, read> cellsIn: array<u32>;
@group(0) @binding(2) var<storage, read_write> cellsOut: array<u32>;
@group(0) @binding(3) var outTex: texture_storage_2d<rgba8unorm, write>;

fn idx(x: i32, y: i32) -> u32 {                                       // wrap with a positive modulo
  let w = i32(grid.x);
  let h = i32(grid.y);
  return u32(((y + h) % h) * w + ((x + w) % w));
}

@compute @workgroup_size(8, 8)
fn step(@builtin(global_invocation_id) id: vec3u) {
  if (id.x >= grid.x || id.y >= grid.y) { return; }                   // guard: grid may not be a multiple of 8
  let x = i32(id.x);
  let y = i32(id.y);
  var n = 0u;
  for (var dy = -1; dy <= 1; dy++) {
    for (var dx = -1; dx <= 1; dx++) {
      if (dx != 0 || dy != 0) { n += cellsIn[idx(x + dx, y + dy)]; }
    }
  }
  let alive = cellsIn[idx(x, y)];
  cellsOut[idx(x, y)] = select(0u, 1u, n == 3u || (alive == 1u && n == 2u));
}

@compute @workgroup_size(8, 8)
fn draw(@builtin(global_invocation_id) id: vec3u) {
  let dims = textureDimensions(outTex);
  if (id.x >= dims.x || id.y >= dims.y) { return; }
  let scale = dims.x / grid.x;
  let c = id.xy / scale;
  let uv = vec2f(c) / vec2f(grid);
  let alive = cellsIn[idx(i32(c.x), i32(c.y))] == 1u;
  var col = mix(vec3f(0.04, 0.05, 0.12), vec3f(0.08, 0.1, 0.2), uv.y);
  if (alive) { col = mix(vec3f(1.0, 0.75, 0.2), vec3f(0.95, 0.25, 0.45), uv.x); }
  if ((id.x % scale) == 0u || (id.y % scale) == 0u) { col *= 0.7; }   // faint cell borders
  textureStore(outTex, id.xy, vec4f(col, 1.0));
}
