// Vega-Lite, server-side: a streamgraph (area + stack "center") of 8 synthetic series,
// compiled to Vega and rendered to SVG with a renderer:"none" View. No browser, no canvas.
// Usage: node vegalite_stream.mjs --out stream.svg
import { d3, vega, vegaLite, saveSVG, rng, outArg, report } from "../scripts/deps.mjs";

const rand = rng(77), SERIES = 8, T = 120;
// Each series is a smooth bump (a "wave" of attention) plus small noise.
const values = [];
for (let s = 0; s < SERIES; s++) {
  const peak = 10 + rand() * 100, width = 8 + rand() * 25, height = 20 + rand() * 80;
  for (let t = 0; t < T; t++) values.push({ t, series: `s${s}`,
    v: height * Math.exp(-((t - peak) ** 2) / (2 * width ** 2)) + 3 + 2 * rand() });
}

const spec = {
  $schema: "https://vega.github.io/schema/vega-lite/v6.json",
  width: 1200, height: 520, background: "#f2ede4", padding: 30,
  config: { view: { stroke: null }, axis: { domain: false, grid: false, labelFont: "DejaVu Sans", titleFont: "DejaVu Sans" } },
  data: { values },
  mark: { type: "area", interpolate: "basis", stroke: "#f2ede4", strokeWidth: 0.8 },
  encoding: {
    x: { field: "t", type: "quantitative", axis: { title: null, tickCount: 6 } },
    y: { field: "v", type: "quantitative", stack: "center", axis: null },
    color: { field: "series", type: "nominal", legend: null,
      scale: { range: ["#3d405b", "#81b29a", "#f2cc8f", "#e07a5f", "#5f797b", "#c06c84", "#355070", "#eaac8b"] } },
    order: { field: "series" },
  },
};
const vgSpec = vegaLite.compile(spec).spec;              // Vega-Lite -> Vega
const view = new vega.View(vega.parse(vgSpec), { renderer: "none" });
const svg = await view.toSVG();
saveSVG(svg, outArg("vegalite_stream.svg"));

// The stacked dataset carries v_start / v_end per row. Vega's "center" offset shifts each column so
// that all columns share one midline (it is not centred on 0): check the midline is constant.
const name = vgSpec.data.find(d => (d.transform ?? []).some(t => t.type === "stack")).name;
const rows = view.data(name);
const mids = [...d3.group(rows, d => d.t).values()].map(g => (d3.min(g, d => d.v_start) + d3.max(g, d => d.v_end)) / 2);
const asym = d3.max(mids) - d3.min(mids);
view.finalize();
const areas = (svg.match(/class="mark-area/g) ?? []).length;
report("vegalite_stream", { series: SERIES, points: values.length, stacked_rows: rows.length, area_marks: areas, midline_spread: +asym.toExponential(2) },
  { one_area_per_series: areas === SERIES, centered_stack: asym < 1e-9, all_rows: rows.length === values.length });
