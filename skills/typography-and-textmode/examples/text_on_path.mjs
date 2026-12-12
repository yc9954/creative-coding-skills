// Text on a path: walk an Archimedean spiral by arc length, placing each glyph at its advance
// (with kerning), rotated to the tangent at the glyph's centre. Size shrinks toward the centre.
// The same arc-length walk works for any polyline (a flattened SVG path, a data line, a contour).
// Usage: node text_on_path.mjs --out spiral.svg
import { loadFont, layoutGlyphs, flatten, polyD, svgDoc, outArg, report } from "../scripts/deps.mjs";

const S = 1000, C = S / 2;
const font = loadFont("SpaceGrotesk[wght].ttf");
font.variation.set({ wght: 600 });
const TEXT = ("THE MEDIUM IS THE MESSAGE · TYPE IS A PICTURE OF LANGUAGE · ").repeat(10);

// Spiral polyline r = a + b·θ, outside-in; plus cumulative arc length for lookups.
const pts = [];
for (let th = 0; th < 2 * Math.PI * 5.2; th += 0.004) { const r = 450 - 13.5 * th; if (r < 90) break; pts.push([C + r * Math.cos(th - Math.PI / 2), C + r * Math.sin(th - Math.PI / 2)]); }
const cum = [0];
for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
const total = cum.at(-1);
function at(s) {                                           // point + tangent angle at arc length s
  let lo = 0, hi = cum.length - 1;
  while (hi - lo > 1) { const m = (lo + hi) >> 1; if (cum[m] < s) lo = m; else hi = m; }
  const t = (s - cum[lo]) / (cum[hi] - cum[lo] || 1), [x0, y0] = pts[lo], [x1, y1] = pts[hi];
  return { x: x0 + t * (x1 - x0), y: y0 + t * (y1 - y0), a: Math.atan2(y1 - y0, x1 - x0) };
}

const svg = svgDoc(S, S, "#14110f");
svg.add(`<path d="M${pts.map(p => p.map(v => v.toFixed(1)).join(",")).join("L")}" fill="none" stroke="#3a302a" stroke-width="1"/>`);
let s = 0, placed = 0, maxErr = 0;   // maxErr counts out-of-order glyphs
const centres = [];
for (const ch of TEXT) {
  const here = at(s), r = Math.hypot(here.x - C, here.y - C);
  const size = 10 + 0.055 * r;                             // smaller toward the centre
  const [g] = layoutGlyphs(font, ch, 0, 0, size);
  if (s + g.advance > total) break;
  const mid = at(s + g.advance / 2);                       // rotate about the glyph's centre on the path
  const local = flatten(layoutGlyphs(font, ch, -g.advance / 2, size * 0.35, size)[0].path.commands);
  const cos = Math.cos(mid.a), sin = Math.sin(mid.a);
  const moved = local.map(poly => poly.map(([x, y]) => [mid.x + x * cos - y * sin, mid.y + x * sin + y * cos]));
  const t = s / total, rgb = [255, Math.round(120 + 110 * t), Math.round(60 + 150 * t)];   // cairosvg: no hsl()
  if (moved.length) svg.add(`<path d="${polyD(moved)}" fill="rgb(${rgb.join(",")})"/>`);
  centres.push(s + g.advance / 2);
  s += g.advance + size * 0.04;                            // a little tracking
  placed++;
}
svg.save(outArg("text_on_path.svg"));
// glyph centres must advance along the path in order
for (let i = 1; i < centres.length; i++) if (centres[i] <= centres[i - 1]) maxErr++;
report("text_on_path", { path_length_px: Math.round(total), glyphs_placed: placed, used_length_px: Math.round(s) },
  { glyphs_in_order: maxErr === 0, fills_most_of_path: s > 0.9 * total, many_glyphs: placed > 150 });
