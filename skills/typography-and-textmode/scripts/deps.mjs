// Shared helpers for the Node typography examples: opentype.js (installed in this folder), font
// loading, Bezier flattening, arc-length resampling, polygon area, tiny SVG writer, seeded PRNG.
// In your own project: `import opentype from "opentype.js"` and copy the helpers you need.
import opentype from "opentype.js";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

export { opentype };
const HERE = path.dirname(fileURLToPath(import.meta.url));
export const FONTS = path.join(HERE, "..", "examples", "fonts");

/** Parse a TTF/OTF/WOFF file into an opentype.Font (WOFF2 must be decompressed first). */
export function loadFont(file) {
  const buf = fs.readFileSync(path.isAbsolute(file) ? file : path.join(FONTS, file));
  return opentype.parse(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength));
}

/** Lay text out glyph by glyph: cmap lookup + advance width + pair kerning, no GSUB shaping.
 * opentype.js 2.0.1's font.getPath() throws on some fonts' GSUB lookups (Space Mono's ccmp:
 * "lookupType: 6 - substFormat: 1 is not yet supported"); this path avoids the shaper entirely.
 * Fine for Latin; scripts that need shaping (Arabic, Indic, Hangul jamo) need HarfBuzz instead.
 * Returns [{ch, glyph, x, y, advance, path}] with x in px at fontSize. */
export function layoutGlyphs(font, text, x, y, fontSize, { kerning = true, tracking = 0 } = {}) {
  const scale = fontSize / font.unitsPerEm, out = [];
  let pen = x, prev = null;
  for (const ch of text) {
    const glyph = font.charToGlyph(ch);
    if (kerning && prev) pen += font.getKerningValue(prev, glyph) * scale;
    const advance = glyph.advanceWidth * scale;
    out.push({ ch, glyph, x: pen, y, advance, path: glyph.getPath(pen, y, fontSize, {}, font) });   // pass font: applies variable-font axes
    pen += advance + tracking; prev = glyph;
  }
  return out;
}
export const textCommands = (font, text, x, y, size, opts) => layoutGlyphs(font, text, x, y, size, opts).flatMap(g => g.path.commands);

/** opentype Path commands -> array of closed polylines [[x,y],...], curves flattened to `tol` px. */
export function flatten(commands, tol = 0.25) {
  const out = []; let cur = null, x = 0, y = 0;
  const seg = (n) => Math.max(1, Math.min(64, Math.ceil(n)));
  for (const c of commands) {
    if (c.type === "M") { if (cur && cur.length > 1) out.push(cur); cur = [[c.x, c.y]]; x = c.x; y = c.y; }
    else if (c.type === "L") { cur.push([c.x, c.y]); x = c.x; y = c.y; }
    else if (c.type === "Q") {
      const n = seg(Math.sqrt(Math.hypot(x - 2 * c.x1 + c.x, y - 2 * c.y1 + c.y) / (4 * tol)) * 2);
      for (let i = 1; i <= n; i++) { const t = i / n, u = 1 - t;
        cur.push([u * u * x + 2 * u * t * c.x1 + t * t * c.x, u * u * y + 2 * u * t * c.y1 + t * t * c.y]); }
      x = c.x; y = c.y;
    } else if (c.type === "C") {
      const d = Math.max(Math.hypot(x - 2 * c.x1 + c.x2, y - 2 * c.y1 + c.y2), Math.hypot(c.x1 - 2 * c.x2 + c.x, c.y1 - 2 * c.y2 + c.y));
      const n = seg(Math.sqrt((3 * d) / (4 * tol)));
      for (let i = 1; i <= n; i++) { const t = i / n, u = 1 - t;
        cur.push([u ** 3 * x + 3 * u * u * t * c.x1 + 3 * u * t * t * c.x2 + t ** 3 * c.x,
                  u ** 3 * y + 3 * u * u * t * c.y1 + 3 * u * t * t * c.y2 + t ** 3 * c.y]); }
      x = c.x; y = c.y;
    } else if (c.type === "Z") { if (cur && cur.length > 1) out.push(cur); cur = null; }
  }
  if (cur && cur.length > 1) out.push(cur);
  return out;
}

/** Evenly spaced points along a closed polyline, `step` px apart (last gap absorbs the remainder). */
export function resample(poly, step) {
  const pts = [...poly, poly[0]], seglen = [];
  let L = 0;
  for (let i = 1; i < pts.length; i++) { const d = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); seglen.push(d); L += d; }
  const n = Math.max(3, Math.round(L / step)), out = [];
  let i = 0, acc = 0;
  for (let k = 0; k < n; k++) {
    const s = (k * L) / n;
    while (acc + seglen[i] < s && i < seglen.length - 1) { acc += seglen[i]; i++; }
    const t = seglen[i] ? (s - acc) / seglen[i] : 0;
    out.push([pts[i][0] + t * (pts[i + 1][0] - pts[i][0]), pts[i][1] + t * (pts[i + 1][1] - pts[i][1])]);
  }
  return out;
}

/** Signed shoelace area (y down: positive = clockwise on screen). Sum over contours = ink area. */
export const signedArea = (poly) => poly.reduce((s, p, i) => { const q = poly[(i + 1) % poly.length]; return s + p[0] * q[1] - q[0] * p[1]; }, 0) / 2;
export const polyLength = (poly) => poly.reduce((s, p, i) => { const q = poly[(i + 1) % poly.length]; return s + Math.hypot(q[0] - p[0], q[1] - p[1]); }, 0);

/** Minimal SVG document builder. */
export function svgDoc(w, h, bg) {
  const parts = [];
  return {
    add(s) { parts.push(s); return this; },
    toString() { return `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">`
      + (bg ? `<rect width="${w}" height="${h}" fill="${bg}"/>` : "") + parts.join("") + "</svg>"; },
    save(file) { fs.mkdirSync(path.dirname(path.resolve(file)), { recursive: true }); fs.writeFileSync(file, this.toString()); return file; },
  };
}
export const polyD = (polys) => polys.map(p => "M" + p.map(q => `${q[0].toFixed(2)},${q[1].toFixed(2)}`).join("L") + "Z").join("");

export function rng(seed = 1) {
  let a = seed >>> 0;
  return () => { a = (a + 0x6d2b79f5) >>> 0; let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
export const outArg = (def) => { const i = process.argv.indexOf("--out"); return i > 0 ? process.argv[i + 1] : def; };
export function report(name, stats, checks) {
  const failed = Object.entries(checks).filter(([, ok]) => !ok).map(([k]) => k);
  console.log(JSON.stringify({ example: name, ...stats, checks: failed.length ? { failed } : "ok" }));
  if (failed.length) process.exit(1);
}
