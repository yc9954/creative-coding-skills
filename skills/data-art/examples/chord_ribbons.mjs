// Chord diagram (d3.chord + d3.ribbon) of a synthetic 10-region exchange matrix, styled as a
// string-art rosette. Checks that arcs plus pads close the circle and arc size equals row sum.
// Usage: node chord_ribbons.mjs --out chord.svg
import { d3, svgCanvas, saveSVG, rng, outArg, report } from "../scripts/deps.mjs";

const S = 1000, N = 10, rand = rng(13), PAD = 0.035;
// Gravity-model flows: big regions exchange more, nearby (index-adjacent) regions exchange more.
const size = d3.range(N).map(() => 0.3 + rand());
const matrix = d3.range(N).map(i => d3.range(N).map(j => i === j ? 0
  : Math.round(100 * size[i] * size[j] / (1 + Math.min(Math.abs(i - j), N - Math.abs(i - j)) ** 1.5) * (0.6 + 0.8 * rand()))));
const chords = d3.chord().padAngle(PAD).sortSubgroups(d3.descending).sortChords(d3.ascending)(matrix);
const inner = 380, outer = 400;
const arc = d3.arc().innerRadius(inner).outerRadius(outer);
const ribbon = d3.ribbon().radius(inner - 4);
const color = d3.scaleSequential(d3.interpolateRgbBasis(["#264653", "#2a9d8f", "#e9c46a", "#f4a261", "#e76f51", "#9d4edd"])).domain([0, N - 1]);

const svg = svgCanvas(S, S, "#f5f0e6");
const g = svg.append("g").attr("transform", `translate(${S / 2},${S / 2})`);
for (const c of chords) g.append("path").attr("d", ribbon(c)).attr("fill", color(c.source.index))
  .attr("fill-opacity", 0.55).attr("stroke", d3.color(color(c.source.index)).darker(1)).attr("stroke-width", 0.5).attr("stroke-opacity", 0.6);
for (const grp of chords.groups) {
  g.append("path").attr("d", arc(grp)).attr("fill", color(grp.index));
  for (let a = grp.startAngle; a < grp.endAngle; a += 0.02) {   // tick comb on the outside, like a dial
    const x = Math.sin(a), y = -Math.cos(a);
    g.append("line").attr("x1", x * (outer + 6)).attr("y1", y * (outer + 6)).attr("x2", x * (outer + 16)).attr("y2", y * (outer + 16))
      .attr("stroke", "#2b2b2b").attr("stroke-width", 0.8);
  }
}
saveSVG(svg, outArg("chord_ribbons.svg"));

const span = d3.sum(chords.groups, d => d.endAngle - d.startAngle);
const total = d3.sum(matrix.flat()), k = (2 * Math.PI - N * PAD) / total;
const arcErr = d3.max(chords.groups, d => Math.abs((d.endAngle - d.startAngle) - k * d3.sum(matrix[d.index])));
report("chord_ribbons", { groups: chords.groups.length, chords: chords.length, total_flow: total,
  closure_error: +Math.abs(span + N * PAD - 2 * Math.PI).toExponential(2), max_arc_error: +arcErr.toExponential(2) },
  { circle_closes: Math.abs(span + N * PAD - 2 * Math.PI) < 1e-9, arc_equals_row_sum: arcErr < 1e-9 });
