// Weighted Voronoi stippling: dots whose density follows a data field, relaxed with Lloyd's
// algorithm on d3-delaunay (move each point to the density-weighted centroid of its cell, repeat).
// Usage: node voronoi_stipple.mjs --out stipple.svg
import { d3, svgCanvas, saveSVG, rng, outArg, report } from "../scripts/deps.mjs";

const W = 1000, H = 1000, N = 3200, ITER = 40, S = 2;   // S: density grid is sampled every S px
const rand = rng(11);
// The "data": a two-source wave-interference field times a soft vignette, 0..1.
// Swap in any scalar raster: a KDE of events, an elevation grid, a photo's darkness.
const src = d3.range(2).map(() => [250 + rand() * 500, 250 + rand() * 500, 26 + rand() * 14]);
function density(x, y) {
  let v = 1;
  for (const [cx, cy, wl] of src) v *= 0.5 + 0.5 * Math.cos(Math.hypot(x - cx, y - cy) / wl);
  const r = Math.hypot(x - 500, y - 500) / 430;
  return v * Math.max(0, 1 - r ** 4) ** 2;
}
const gw = W / S, gh = H / S, dens = new Float64Array(gw * gh);
for (let j = 0; j < gh; j++) for (let i = 0; i < gw; i++) dens[j * gw + i] = density(i * S + S / 2, j * S + S / 2);

// Initial points by rejection sampling, so relaxation starts close to the answer.
const pts = new Float64Array(N * 2);
for (let k = 0; k < N;) {
  const x = rand() * W, y = rand() * H;
  if (rand() < density(x, y)) { pts[2 * k] = x; pts[2 * k + 1] = y; k++; }
}
const delaunay = new d3.Delaunay(pts);
const shifts = [];
for (let it = 0; it < ITER; it++) {
  const cx = new Float64Array(N), cy = new Float64Array(N), w = new Float64Array(N);
  let hint = 0;
  for (let j = 0; j < gh; j++) for (let i = 0; i < gw; i++) {
    const d = dens[j * gw + i]; if (d <= 1e-4) continue;
    const x = i * S + S / 2, y = j * S + S / 2;
    hint = delaunay.find(x, y, hint);                  // nearest site = Voronoi cell owner
    cx[hint] += x * d; cy[hint] += y * d; w[hint] += d;
  }
  let shift = 0;
  for (let k = 0; k < N; k++) if (w[k] > 0) {
    const nx = cx[k] / w[k], ny = cy[k] / w[k];
    shift += Math.hypot(nx - pts[2 * k], ny - pts[2 * k + 1]);
    pts[2 * k] = nx; pts[2 * k + 1] = ny;
  }
  shifts.push(shift / N);
  delaunay.update();                                    // points changed in place
}

const svg = svgCanvas(W, H, "#f3efe6");
const g = svg.append("g");
const ink = d3.interpolateRgb("#3a4a6b", "#14141a");
for (let k = 0; k < N; k++) {
  const x = pts[2 * k], y = pts[2 * k + 1];
  let nn = Infinity;                                   // nearest-neighbour spacing keeps dots from merging
  for (const j of delaunay.neighbors(k)) nn = Math.min(nn, Math.hypot(pts[2 * j] - x, pts[2 * j + 1] - y));
  const d = density(x, y);
  g.append("circle").attr("cx", x.toFixed(1)).attr("cy", y.toFixed(1))
    .attr("r", Math.min(0.42 * nn, 0.9 + 2.4 * Math.sqrt(d)).toFixed(2)).attr("fill", ink(Math.sqrt(d)));
}
const vor = delaunay.voronoi([0, 0, W, H]);
saveSVG(svg, outArg("voronoi_stipple.svg"));
const cells = [...vor.cellPolygons()].length;
report("voronoi_stipple", { points: N, cells, shift_first: +shifts[0].toFixed(3), shift_last: +shifts.at(-1).toFixed(4) },
  { one_cell_per_point: cells === N, converging: shifts.at(-1) < shifts[0] / 5 });
