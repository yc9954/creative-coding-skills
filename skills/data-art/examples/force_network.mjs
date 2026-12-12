// Network art: a stochastic-block-model graph (5 communities) laid out with d3-force, run
// statically (stop + tick) so the result is deterministic. Edges are drawn as soft arcs.
// Usage: node force_network.mjs --out network.svg
import { d3, svgCanvas, saveSVG, rng, outArg, report } from "../scripts/deps.mjs";

const S = 1000, K = 5, PER = 40, rand = rng(8);
const nodes = d3.range(K * PER).map(i => ({ id: i, c: Math.floor(i / PER) }));
const links = [];
for (let i = 0; i < nodes.length; i++) for (let j = i + 1; j < nodes.length; j++) {
  const p = nodes[i].c === nodes[j].c ? 0.13 : 0.003;   // dense inside, sparse between communities
  if (rand() < p) links.push({ source: i, target: j });
}
for (const n of nodes)                                    // no isolated nodes: they drift off and wreck the fit
  if (!links.some(l => l.source === n.id || l.target === n.id)) links.push({ source: n.id, target: n.c * PER + ((n.id + 1) % PER) });
// d3-force initialises positions in a phyllotaxis spiral (no randomness), and jiggle uses
// simulation.randomSource, so seed that too.
const sim = d3.forceSimulation(nodes).randomSource(rng(3))
  .force("link", d3.forceLink(links).id(d => d.id).distance(20))
  .force("charge", d3.forceManyBody().strength(-60))
  .force("collide", d3.forceCollide(6))
  .force("x", d3.forceX(S / 2).strength(0.06)).force("y", d3.forceY(S / 2).strength(0.06))
  .stop();
const ticks = Math.ceil(Math.log(sim.alphaMin()) / Math.log(1 - sim.alphaDecay()));   // 300 by default
sim.tick(ticks);

// fit to the canvas
const xs = d3.extent(nodes, d => d.x), ys = d3.extent(nodes, d => d.y);
const k = (S - 120) / Math.max(xs[1] - xs[0], ys[1] - ys[0]);
const X = x => 60 + (x - xs[0]) * k + ((S - 120) - (xs[1] - xs[0]) * k) / 2;
const Y = y => 60 + (y - ys[0]) * k + ((S - 120) - (ys[1] - ys[0]) * k) / 2;

const col = ["#ff6b6b", "#ffd166", "#06d6a0", "#4cc9f0", "#b388eb"];
const svg = svgCanvas(S, S, "#0b0c10");
const eg = svg.append("g").attr("fill", "none").attr("stroke-width", 0.8);
for (const l of links) {
  const [x1, y1, x2, y2] = [X(l.source.x), Y(l.source.y), X(l.target.x), Y(l.target.y)];
  const mx = (x1 + x2) / 2 - (y2 - y1) * 0.18, my = (y1 + y2) / 2 + (x2 - x1) * 0.18;   // bowed arc
  const same = l.source.c === l.target.c;
  eg.append("path").attr("d", `M${x1},${y1}Q${mx},${my} ${x2},${y2}`)
    .attr("stroke", same ? col[l.source.c] : "#e8e8e8").attr("stroke-opacity", same ? 0.35 : 0.55);
}
const deg = new Map(nodes.map(n => [n.id, 0]));
for (const l of links) { deg.set(l.source.id, deg.get(l.source.id) + 1); deg.set(l.target.id, deg.get(l.target.id) + 1); }
for (const n of nodes) svg.append("circle").attr("cx", X(n.x)).attr("cy", Y(n.y))
  .attr("r", 1.5 + Math.sqrt(deg.get(n.id)) * 1.1).attr("fill", col[n.c]).attr("stroke", "#0b0c10").attr("stroke-width", 1);
saveSVG(svg, outArg("force_network.svg"));

// Does the layout reveal the communities? Spread inside a community vs distance between their centres.
const cent = d3.range(K).map(c => { const m = nodes.filter(n => n.c === c); return [d3.mean(m, n => n.x), d3.mean(m, n => n.y)]; });
const spread = d3.mean(nodes, n => Math.hypot(n.x - cent[n.c][0], n.y - cent[n.c][1]));
let gap = Infinity;
for (let a = 0; a < K; a++) for (let b = a + 1; b < K; b++) gap = Math.min(gap, Math.hypot(cent[a][0] - cent[b][0], cent[a][1] - cent[b][1]));
report("force_network", { nodes: nodes.length, links: links.length, ticks, alpha: +sim.alpha().toExponential(3),
  community_spread: +spread.toFixed(1), min_centre_gap: +gap.toFixed(1) },
  { cooled: sim.alpha() < sim.alphaMin(), communities_separate: gap > 1.5 * spread });
