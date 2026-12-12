// Typographic grid poster (Swiss / International Style): a 12-column grid with gutters, a baseline
// grid, headline type set as outlines, body text wrapped to column widths using real advance widths,
// and every baseline snapped to the baseline grid. The grid is drawn faintly so you can see it.
// Usage: node type_poster.mjs --out poster.svg
import { loadFont, layoutGlyphs, flatten, polyD, svgDoc, outArg, report } from "../scripts/deps.mjs";

const W = 840, H = 1188, M = 60, COLS = 12, GUT = 16, BL = 12;          // A-series ratio, px
const colW = (W - 2 * M - (COLS - 1) * GUT) / COLS;
const colX = c => M + c * (colW + GUT);                                    // left edge of column c (0-based)
const span = (c0, n) => n * colW + (n - 1) * GUT;
const snap = y => Math.round(y / BL) * BL;
const head = loadFont("SpaceGrotesk[wght].ttf"), mono = loadFont("SpaceMono-Regular.ttf");

const svg = svgDoc(W, H, "#efebe3");
for (let c = 0; c < COLS; c++) svg.add(`<rect x="${colX(c)}" y="${M}" width="${colW}" height="${H - 2 * M}" fill="#e3434b" opacity="0.045"/>`);
for (let y = M; y <= H - M; y += BL) svg.add(`<line x1="${M}" x2="${W - M}" y1="${y}" y2="${y}" stroke="#2a6fdb" stroke-opacity="0.06"/>`);

const placed = [];                                                         // {x0,y0,x1,y1,baseline,left} for checks
function setLine(font, text, x, baseline, size, fill, wght) {
  if (wght) font.variation.set({ wght });
  const gl = layoutGlyphs(font, text, x, baseline, size);
  const polys = gl.flatMap(g => flatten(g.path.commands));
  if (!polys.length) return;
  svg.add(`<path d="${polyD(polys)}" fill="${fill}"/>`);
  const xs = polys.flat().map(p => p[0]), ys = polys.flat().map(p => p[1]);
  placed.push({ x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys), baseline, left: x });
}
function wrap(font, text, size, maxW) {                                    // greedy line breaking by advance width
  const lines = []; let line = "";
  for (const word of text.split(/\s+/)) {
    const tryLine = line ? line + " " + word : word;
    const gl = layoutGlyphs(font, tryLine, 0, 0, size);
    if (gl.at(-1).x + gl.at(-1).advance > maxW && line) { lines.push(line); line = word; } else line = tryLine;
  }
  return line ? [...lines, line] : lines;
}

// Headline: three lines, cap height spans 10 baselines, set flush to column 0.
const H1 = 196;
["Grid", "Sys", "tems"].forEach((w, i) => setLine(head, w, colX(0) - H1 * 0.05, snap(M + 156 + i * 168), H1, i === 1 ? "#e3434b" : "#151515", 700));
// A circle placed on the grid: centre on a column edge, radius = 4 columns.
svg.add(`<circle cx="${colX(8) + colW}" cy="${snap(560)}" r="${span(0, 4) / 2}" fill="#e3434b" opacity="0.9"/>`);
// Body copy in three columns of 4, starting on the same baseline.
const body = "Type sits on a baseline grid so that lines in neighbouring columns align. " +
  "Column edges, not eyeballing, decide where things start. The grid is a constraint that makes " +
  "decisions faster and the page calmer; break it on purpose, once, for emphasis.";
const SIZE = 12.5, LEAD = 2 * BL;                                           // leading = 2 baseline units
const lines = wrap(mono, body, SIZE, span(0, 4));
const per = Math.ceil(lines.length / 3);                                    // balance lines over 3 column blocks
lines.forEach((ln, i) => {
  const block = Math.floor(i / per), row = i % per;
  setLine(mono, ln, colX(block * 4), snap(H - M - 7 * LEAD) + row * LEAD, SIZE, "#151515");
});
setLine(mono, "A-SERIES  12 COL  BL 12PX", colX(0), H - M, 10, "#e3434b");
svg.save(outArg("type_poster.svg"));

const inside = placed.every(p => p.x0 >= M - 12 && p.x1 <= W - M + 1 && p.y0 >= M - 1 && p.y1 <= H - M + 4);
const onGrid = placed.every(p => Math.abs(p.baseline / BL - Math.round(p.baseline / BL)) < 1e-9);
const bodyLefts = placed.filter(p => Math.abs(p.left - colX(0)) < 1e-9 || Math.abs(p.left - colX(4)) < 1e-9 || Math.abs(p.left - colX(8)) < 1e-9).length;
report("type_poster", { size: `${W}x${H}`, column_px: +colW.toFixed(2), text_lines: placed.length, body_lines: lines.length },
  { inside_margins: inside, baselines_on_grid: onGrid, body_starts_on_columns: bodyLefts >= lines.length });
