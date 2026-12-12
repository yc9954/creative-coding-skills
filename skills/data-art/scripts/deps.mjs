// Re-exports the npm packages installed in this folder so examples (one level up) can import them
// with a relative path. In your own project write `import * as d3 from "d3"` etc. instead.
// Also: a jsdom-backed SVG helper so D3 / Plot run headlessly in Node.
import * as d3 from "d3";
import { sankey, sankeyLinkHorizontal, sankeyJustify } from "d3-sankey";
import { JSDOM } from "jsdom";
import * as topojson from "topojson-client";
import * as Plot from "@observablehq/plot";
import * as vega from "vega";
import * as vegaLite from "vega-lite";
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";

const require = createRequire(import.meta.url);
export { d3, sankey, sankeyLinkHorizontal, sankeyJustify, JSDOM, topojson, Plot, vega, vegaLite };

/** A fresh jsdom document, e.g. for Plot.plot({document}). */
export const newDocument = () => new JSDOM("<!DOCTYPE html><body></body>").window.document;

/** Natural Earth 1:110m countries as TopoJSON (from the world-atlas npm package, no network). */
export const worldAtlas = (name = "countries-110m.json") => require(`world-atlas/${name}`);

/** A detached SVG in a jsdom document, returned as a d3 selection. */
export function svgCanvas(width, height, background = "#f4f1ea") {
  const dom = new JSDOM("<!DOCTYPE html><body></body>");
  const svg = d3.select(dom.window.document.body).append("svg")
    .attr("xmlns", "http://www.w3.org/2000/svg")
    .attr("width", width).attr("height", height).attr("viewBox", `0 0 ${width} ${height}`);
  if (background) svg.append("rect").attr("width", width).attr("height", height).attr("fill", background);
  return svg;
}

/** Write an SVG selection or element (or a string) to disk; returns the byte count. */
export function saveSVG(svgOrString, out) {
  const s = typeof svgOrString === "string" ? svgOrString
    : (svgOrString.node ? svgOrString.node() : svgOrString).outerHTML;
  fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
  fs.writeFileSync(out, s.startsWith("<svg") && !s.includes("xmlns=") ? s.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"') : s);
  return s.length;
}

/** Tiny seeded PRNG (mulberry32) so every example is deterministic. */
export function rng(seed = 1) {
  let a = seed >>> 0;
  return () => { a = (a + 0x6d2b79f5) >>> 0; let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

/** --out path from argv (default given). */
export const outArg = (def) => { const i = process.argv.indexOf("--out"); return i > 0 ? process.argv[i + 1] : def; };

/** Print one JSON line of checks and exit 1 if any assertion failed. */
export function report(name, stats, checks) {
  const failed = Object.entries(checks).filter(([, ok]) => !ok).map(([k]) => k);
  console.log(JSON.stringify({ example: name, ...stats, checks: failed.length ? { failed } : "ok" }));
  if (failed.length) process.exit(1);
}
