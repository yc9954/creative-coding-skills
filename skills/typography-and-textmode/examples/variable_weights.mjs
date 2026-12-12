// Variable fonts: step Space Grotesk's wght axis from 300 to 700 and set the same word at each
// instance, stacked like a weight specimen. The ink area of each line is measured from the outlines
// (shoelace over flattened contours) and must grow monotonically with weight.
// Usage: node variable_weights.mjs --out weights.svg
import { loadFont, layoutGlyphs, flatten, signedArea, polyD, svgDoc, outArg, report } from "../scripts/deps.mjs";

const W = 1200, H = 1000, SIZE = 124, STEPS = 9;
const font = loadFont("SpaceGrotesk[wght].ttf");
const axis = font.tables.fvar.axes.find(a => a.tag === "wght");   // {minValue: 300, maxValue: 700, ...}
const svg = svgDoc(W, H, "#f1ece2");
const ink = [], widths = [];
for (let i = 0; i < STEPS; i++) {
  const wght = axis.minValue + (axis.maxValue - axis.minValue) * i / (STEPS - 1);
  font.variation.set({ wght });                         // all later outlines use this instance
  const x0 = 60, y = 140 + i * 104;
  const gl = layoutGlyphs(font, "Variable", x0, y, SIZE);
  const w = gl.at(-1).x + gl.at(-1).advance - x0;
  const polys = gl.flatMap(g => flatten(g.path.commands));
  const area = polys.reduce((s, p) => s + signedArea(p), 0);
  ink.push(area); widths.push(w);
  const t = i / (STEPS - 1), col = `rgb(${Math.round(40 + 190 * t)},${Math.round(60 + 30 * t)},${Math.round(90 - 40 * t)})`;
  svg.add(`<path d="${polyD(polys)}" fill="${col}"/>`);
  svg.add(`<text x="${W - 50}" y="${y - 28}" text-anchor="end" font-family="DejaVu Sans Mono, monospace" font-size="20" fill="#555">wght ${wght}</text>`);
  svg.add(`<rect x="${W - 50 - area / 120}" y="${y - 16}" width="${area / 120}" height="6" fill="${col}"/>`);   // bar = measured ink
}
font.variation.set({ wght: axis.defaultValue });
svg.save(outArg("variable_weights.svg"));
const mono = ink.every((a, i) => i === 0 || a > ink[i - 1]);
report("variable_weights", { axis: `${axis.tag} ${axis.minValue}-${axis.maxValue}`, steps: STEPS,
  ink_area_px2: ink.map(a => Math.round(a)), ink_ratio_700_vs_300: +(ink.at(-1) / ink[0]).toFixed(2),
  width_px: [Math.round(widths[0]), Math.round(widths.at(-1))] },
  { ink_grows_with_weight: mono, bold_has_more_ink: ink.at(-1) > 1.5 * ink[0] });
