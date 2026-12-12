// Circle packing of a 3-level hierarchy (d3.pack), drawn as nested rings like tree growth / cells.
// Usage: node circle_pack.mjs --out pack.svg
import { d3, svgCanvas, saveSVG, rng, outArg, report } from "../scripts/deps.mjs";

const S = 1000, rand = rng(21);
const data = { children: d3.range(9).map(g => ({ g, children: d3.range(4 + Math.floor(rand() * 9)).map(() => ({
  g, children: d3.range(3 + Math.floor(rand() * 14)).map(() => ({ g, value: 0.2 + rand() ** 3 * 4 })) })) })) };
const root = d3.hierarchy(data).sum(d => d.value ?? 0).sort((a, b) => b.value - a.value);
d3.pack().size([S - 60, S - 60]).padding(d => (d.depth === 0 ? 14 : 4))(root);

const hue = d3.scaleSequential(d3.interpolateRainbow).domain([0, 9]);
const svg = svgCanvas(S, S, "#0f1115");
const g = svg.append("g").attr("transform", "translate(30,30)");
for (const n of root.descendants()) {
  if (n.depth === 0) continue;
  const c = d3.hsl(hue(n.data.g)); c.s = 0.55; c.l = 0.18 + 0.17 * n.depth;
  g.append("circle").attr("cx", n.x).attr("cy", n.y).attr("r", n.r)
    .attr("fill", n.children ? "none" : c.formatHex()).attr("stroke", c.brighter(0.6).formatHex())
    .attr("stroke-width", n.children ? 1.2 : 0.6).attr("opacity", n.children ? 0.7 : 0.95);
  if (!n.children) for (let k = 1; k < 4; k++)        // growth rings inside each leaf
    g.append("circle").attr("cx", n.x).attr("cy", n.y).attr("r", n.r * (1 - k / 4))
      .attr("fill", "none").attr("stroke", "#0f1115").attr("stroke-opacity", 0.35).attr("stroke-width", 0.6);
}
saveSVG(svg, outArg("circle_pack.svg"));

let overlaps = 0, escapes = 0;
for (const n of root.descendants()) {
  const kids = n.children ?? [];
  for (let i = 0; i < kids.length; i++) {
    const a = kids[i];
    if (Math.hypot(a.x - n.x, a.y - n.y) + a.r > n.r + 1e-6) escapes++;
    for (let j = i + 1; j < kids.length; j++) { const b = kids[j];
      if (Math.hypot(a.x - b.x, a.y - b.y) < a.r + b.r - 1e-6) overlaps++; }
  }
}
report("circle_pack", { nodes: root.descendants().length, leaves: root.leaves().length, overlaps, escapes },
  { siblings_disjoint: overlaps === 0, children_inside_parent: escapes === 0 });
