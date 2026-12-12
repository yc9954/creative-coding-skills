// Font outlines -> points: lay out a word with opentype.js, flatten its Bezier contours, resample
// each contour at equal arc length (like p5's textToPoints / textToContours), then draw the points
// as dots with short normals, coloured by contour. Outer contours and counters (holes) have opposite
// winding, which is how fills know where the holes are.
// Usage: node glyph_points.mjs --out points.svg
import { loadFont, layoutGlyphs, flatten, resample, signedArea, polyD, svgDoc, outArg, report } from "../scripts/deps.mjs";

const W = 1400, H = 640, SIZE = 330, STEP = 9;
const font = loadFont("SpaceMono-Bold.ttf");
const word = "TYPE";
const glyphs = layoutGlyphs(font, word, 0, 0, SIZE);
const width = glyphs.at(-1).x + glyphs.at(-1).advance;
const ox = (W - width) / 2, oy = H / 2 + SIZE * 0.36;

const svg = svgDoc(W, H, "#101317");
const hues = ["#ff6b6b", "#ffd166", "#06d6a0", "#4cc9f0", "#b388eb", "#f4a261"];
let contours = 0, points = 0, holes = 0, outOfBox = 0, ci = 0;
for (const g of layoutGlyphs(font, word, ox, oy, SIZE)) {
  const polys = flatten(g.path.commands, 0.2);
  const bb = g.path.getBoundingBox();
  svg.add(`<path d="${polyD(polys)}" fill="#1c2128" fill-rule="nonzero"/>`);   // nonzero + winding = counters stay open
  for (const poly of polys) {
    const hole = signedArea(poly) < 0; holes += hole;
    const pts = resample(poly, STEP), col = hues[ci++ % hues.length];
    contours++; points += pts.length;
    pts.forEach((p, i) => {
      const q = pts[(i + 1) % pts.length], r = pts[(i - 1 + pts.length) % pts.length];
      let nx = q[1] - r[1], ny = -(q[0] - r[0]); const n = Math.hypot(nx, ny) || 1; nx /= n; ny /= n;
      const s = hole ? -1 : 1;                           // flip so normals point away from the ink
      svg.add(`<line x1="${p[0].toFixed(1)}" y1="${p[1].toFixed(1)}" x2="${(p[0] - s * nx * 14).toFixed(1)}" y2="${(p[1] - s * ny * 14).toFixed(1)}" stroke="${col}" stroke-opacity="0.45" stroke-width="1.2"/>`);
      svg.add(`<circle cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="2.6" fill="${col}"/>`);
      if (p[0] < bb.x1 - 0.5 || p[0] > bb.x2 + 0.5 || p[1] < bb.y1 - 0.5 || p[1] > bb.y2 + 0.5) outOfBox++;
    });
  }
}
svg.save(outArg("glyph_points.svg"));
// T, Y, E have one contour each; P has an outer contour plus one counter -> 5 contours, 1 hole.
report("glyph_points", { word, font: "Space Mono Bold", contours, holes, points, step_px: STEP, advance_px: +width.toFixed(1) },
  { contours_5: contours === 5, one_counter: holes === 1, points_inside_glyph_boxes: outOfBox === 0, enough_points: points > 200 });
