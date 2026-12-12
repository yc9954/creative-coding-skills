// Flow diagram with d3-sankey: synthetic energy-style flows source -> carrier -> use -> outcome,
// drawn with gradient ribbons. Checks flow conservation and that heights are proportional to value.
// Usage: node sankey_flow.mjs --out sankey.svg
import { d3, sankey, sankeyLinkHorizontal, svgCanvas, saveSVG, outArg, report } from "../scripts/deps.mjs";

const W = 1400, H = 800;
const names = ["Solar", "Wind", "Hydro", "Gas", "Coal", "Electricity", "Heat", "Fuel",
  "Homes", "Industry", "Transport", "Services", "Useful", "Lost"];
const L = (s, t, v) => ({ source: s, target: t, value: v });
const raw = [L(0, 5, 14), L(1, 5, 22), L(2, 5, 9), L(3, 5, 30), L(3, 6, 18), L(3, 7, 6), L(4, 5, 26), L(4, 6, 8),
  L(5, 8, 31), L(5, 9, 44), L(5, 10, 6), L(5, 11, 20), L(6, 8, 15), L(6, 9, 11), L(7, 10, 6),
  L(8, 12, 27), L(8, 13, 19), L(9, 12, 33), L(9, 13, 22), L(10, 12, 3), L(10, 13, 9), L(11, 12, 13), L(11, 13, 7)];
const graph = sankey().nodeWidth(14).nodePadding(26).extent([[40, 40], [W - 40, H - 40]])
  ({ nodes: names.map(name => ({ name })), links: raw.map(d => ({ ...d })) });

const hue = d3.scaleOrdinal(names, ["#ffb703", "#8ecae6", "#219ebc", "#fb8500", "#6c584c", "#e9ff70", "#ff595e",
  "#c77dff", "#f4a261", "#2a9d8f", "#e76f51", "#90be6d", "#f1faee", "#5c5c66"]);
const svg = svgCanvas(W, H, "#14151a");
const defs = svg.append("defs");
graph.links.forEach((l, i) => {
  const gr = defs.append("linearGradient").attr("id", `g${i}`).attr("gradientUnits", "userSpaceOnUse")
    .attr("x1", l.source.x1).attr("x2", l.target.x0);
  gr.append("stop").attr("offset", 0).attr("stop-color", hue(l.source.name));
  gr.append("stop").attr("offset", 1).attr("stop-color", hue(l.target.name));
  svg.append("path").attr("d", sankeyLinkHorizontal()(l)).attr("fill", "none").attr("stroke", `url(#g${i})`)
    .attr("stroke-width", Math.max(1, l.width)).attr("stroke-opacity", 0.55);
});
for (const n of graph.nodes) {
  svg.append("rect").attr("x", n.x0).attr("y", n.y0).attr("width", n.x1 - n.x0).attr("height", n.y1 - n.y0).attr("fill", hue(n.name));
  svg.append("text").attr("x", n.x0 < W / 2 ? n.x1 + 8 : n.x0 - 8).attr("y", (n.y0 + n.y1) / 2).attr("dy", "0.35em")
    .attr("text-anchor", n.x0 < W / 2 ? "start" : "end").attr("fill", "#e8e8ea")
    .attr("font-family", "DejaVu Sans, Helvetica, sans-serif").attr("font-size", 15).text(`${n.name} ${n.value}`);
}
saveSVG(svg, outArg("sankey_flow.svg"));

const mid = graph.nodes.filter(n => n.sourceLinks.length && n.targetLinks.length);
const imbalance = d3.max(mid, n => Math.abs(d3.sum(n.sourceLinks, l => l.value) - d3.sum(n.targetLinks, l => l.value)));
const k = graph.nodes.map(n => (n.y1 - n.y0) / n.value), cv = d3.deviation(k) / d3.mean(k);
const inTotal = d3.sum(graph.nodes.filter(n => !n.targetLinks.length), n => n.value);
const outTotal = d3.sum(graph.nodes.filter(n => !n.sourceLinks.length), n => n.value);
report("sankey_flow", { nodes: graph.nodes.length, links: graph.links.length, columns: new Set(graph.nodes.map(n => n.depth)).size,
  in_total: inTotal, out_total: outTotal, max_imbalance: imbalance, height_per_value_cv: +cv.toExponential(2) },
  { conserved: imbalance === 0 && inTotal === outTotal, height_proportional: cv < 1e-9 });
