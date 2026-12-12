// Inclusive prefix sum (scan) of up to 128*128 u32 values in three compute passes:
//   1. scan_blocks: Hillis-Steele scan of each 128-element block in workgroup memory; block total -> sums
//   2. scan_sums:   one workgroup scans the block totals
//   3. add_offsets: block b > 0 adds sums[b - 1]
// workgroupBarrier() must be reached by every invocation (uniform control flow), so out-of-range
// threads load 0 and keep looping instead of returning early.
const WG: u32 = 128u;   // 128 = compatibility-mode default limit (core allows 256)
@group(0) @binding(0) var<storage, read_write> data: array<u32>;
@group(0) @binding(1) var<storage, read_write> sums: array<u32>;
var<workgroup> tmp: array<array<u32, 128>, 2>;       // double buffer avoids read/write races

fn scanBlock(lid: u32, v: u32) -> u32 {
  var src = 0u;
  tmp[0][lid] = v;
  workgroupBarrier();
  for (var off = 1u; off < WG; off = off * 2u) {
    let dst = 1u - src;
    var x = tmp[src][lid];
    if (lid >= off) { x += tmp[src][lid - off]; }
    tmp[dst][lid] = x;
    workgroupBarrier();
    src = dst;
  }
  return tmp[src][lid];
}

@compute @workgroup_size(128)
fn scan_blocks(@builtin(global_invocation_id) gid: vec3u, @builtin(local_invocation_id) lid: vec3u,
               @builtin(workgroup_id) wid: vec3u) {
  let n = arrayLength(&data);
  let inRange = gid.x < n;
  let r = scanBlock(lid.x, select(0u, data[min(gid.x, n - 1u)], inRange));
  if (inRange) { data[gid.x] = r; }
  if (lid.x == WG - 1u) { sums[wid.x] = r; }          // last lane holds the block total
}

@compute @workgroup_size(128)
fn scan_sums(@builtin(local_invocation_id) lid: vec3u) {
  let n = arrayLength(&sums);
  let r = scanBlock(lid.x, select(0u, sums[min(lid.x, n - 1u)], lid.x < n));
  if (lid.x < n) { sums[lid.x] = r; }
}

@compute @workgroup_size(128)
fn add_offsets(@builtin(global_invocation_id) gid: vec3u, @builtin(workgroup_id) wid: vec3u) {
  if (wid.x == 0u || gid.x >= arrayLength(&data)) { return; }   // no barrier here: early return is fine
  data[gid.x] += sums[wid.x - 1u];
}
