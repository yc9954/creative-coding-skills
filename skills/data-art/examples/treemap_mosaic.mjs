// Treemap as a mosaic: d3.hierarchy -> sum -> sort -> treemap (squarify). Each leaf becomes an
// Albers-style nested square study whose inner square size encodes a second variable.
// Usage: node treemap_mosaic.mjs --out treemap.svg
import { d3, svgCanvas, saveSVG, rng, outArg, report } from "../scripts/deps.mjs";

const W = 1200, H = 800, rand = rng(4);
const palettes = [["#e4572e", "#f3a712"], ["#29335c", "#669bbc"], ["#a8c686", "#3f784c"],
  ["#d4a5a5", "#7a3e48"], ["#f0e2a3", "#c08b30"], ["#6b4e71", "#c3a6c9"]];
// Synthetic hierarchy: 6 groups x 3-7 subgroups x 2-8 leaves, log-normal sizes, a "share" in 0..1.
const data = { name: "root", children: palettes.map((_, g) => ({
  name: `g${g}`, children: d3.range(3 + Math.floor(rand() * 5)).map(s => ({
    name: `g${g}s${s}`, children: d3.range(2 + Math.floor(rand() * 7)).map(l => ({
      name: `g${g}s${s}l${l}`, value: Math.exp(rand() * 2.5), share: rand(), group: g })) })) })) };

const root = d3.hierarchy(data).sum(d => d.value ?? 0).sort((a, b) => b.value - a.value);
// No padding in the layout, so area stays exactly proportional to value; gaps are drawn as insets.
d3.treemap().size([W, H]).tile(d3.treemapSquarify.ratio(1.3))(root);

const svg = svgCanvas(W, H, "#1d1b19");
for (const leaf of root.leaves()) {
  const { x0, y0, x1, y1 } = leaf, d = leaf.data, [c0, c1] = palettes[d.group];
  const gap = 2 + 2 * (3 - leaf.depth), w = x1 - x0 - 2 * gap, h = y1 - y0 - 2 * gap;
  if (w <= 0 || h <= 0) continue;
  const g = svg.append("g").attr("transform", `translate(${x0 + gap},${y0 + gap})`);
  g.append("rect").attr("width", w).attr("height", h).attr("fill", d3.interpolateLab(c0, c1)(d.share));
  // nested squares, centred low like Albers' Homage to the Square; size = share
  const k = 0.25 + 0.6 * d.share;
  for (let i = 1; i <= 2; i++) {
    const s = Math.min(w, h) * k ** i, cx = w / 2 - s / 2, cy = h - s - (h - s) * 0.35;
    g.append("rect").attr("x", cx).attr("y", cy).attr("width", s).attr("height", s)
      .attr("fill", d3.interpolateLab(c1, c0)(d.share * (i / 2)));
  }
}
saveSVG(svg, outArg("treemap_mosaic.svg"));

const leaves = root.leaves(), ratio = leaves.map(l => (l.x1 - l.x0) * (l.y1 - l.y0) / l.value);
const cv = d3.deviation(ratio) / d3.mean(ratio);
let overlaps = 0;
for (let i = 0; i < leaves.length; i++) for (let j = i + 1; j < leaves.length; j++) {
  const a = leaves[i], b = leaves[j];
  if (Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0) > 1e-6 && Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0) > 1e-6) overlaps++;
}
const area = d3.sum(leaves, l => (l.x1 - l.x0) * (l.y1 - l.y0));
report("treemap_mosaic", { leaves: leaves.length, area_over_value_cv: +cv.toExponential(2), covered: +(area / (W * H)).toFixed(6), overlaps },
  { area_proportional_to_value: cv < 1e-9, no_overlap: overlaps === 0, fills_canvas: Math.abs(area / (W * H) - 1) < 1e-9 });
