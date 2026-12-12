// Time-series rhythm as a radial chart: six years of synthetic daily data (season + week + noise),
// one closed loop per year with angle = day of year and radius = year ring + value (d3.lineRadial).
// Usage: node radial_rhythm.mjs --out radial.svg
import { d3, svgCanvas, saveSVG, rng, outArg, report } from "../scripts/deps.mjs";

const S = 1000, YEARS = 6, DAYS = 365, rand = rng(5);
// Synthetic series: annual cycle + weekly rhythm + AR(1) noise + a slow upward trend.
let ar = 0;
const series = d3.range(YEARS).map(y => d3.range(DAYS).map(d => {
  ar = 0.8 * ar + 0.6 * (rand() - 0.5);
  return 0.55 - 0.35 * Math.cos(2 * Math.PI * d / DAYS) + 0.18 * (d % 7 < 5 ? 1 : -0.6) * (0.5 + 0.5 * Math.sin(d / 20)) + ar + 0.05 * y;
}));
const angle = d3.scaleLinear().domain([0, DAYS]).range([0, 2 * Math.PI]);
const v = d3.scaleLinear().domain(d3.extent(series.flat())).range([0, 1]);
const ring = d3.scaleLinear().domain([0, YEARS]).range([120, 440]);
const band = (ring(1) - ring(0)) * 1.6;                   // loops overlap a little, like stacked ridges
const color = d3.scaleSequential(d3.interpolateCool).domain([0, YEARS - 1]);

const svg = svgCanvas(S, S, "#101014");
const g = svg.append("g").attr("transform", `translate(${S / 2},${S / 2})`);
for (let m = 0; m < 12; m++) {                            // month spokes
  const a = angle(m * DAYS / 12) - Math.PI / 2;
  g.append("line").attr("x1", 100 * Math.cos(a)).attr("y1", 100 * Math.sin(a))
    .attr("x2", 470 * Math.cos(a)).attr("y2", 470 * Math.sin(a)).attr("stroke", "#2a2a33").attr("stroke-width", 1);
}
for (let y = 0; y < YEARS; y++) {
  const area = d3.areaRadial().angle((_, i) => angle(i)).innerRadius(ring(y))
    .outerRadius(d => ring(y) + band * v(d)).curve(d3.curveCatmullRomClosed);
  const line = d3.lineRadial().angle((_, i) => angle(i)).radius(d => ring(y) + band * v(d)).curve(d3.curveCatmullRomClosed);
  g.append("path").attr("d", area(series[y])).attr("fill", color(y)).attr("fill-opacity", 0.09);
  g.append("path").attr("d", line(series[y])).attr("fill", "none").attr("stroke", color(y)).attr("stroke-width", 1.3);
  // weekly beats as ticks: one per Monday
  for (let d = 0; d < DAYS; d += 7) {
    const a = angle(d) - Math.PI / 2, r = ring(y) + band * v(series[y][d]);
    g.append("circle").attr("cx", r * Math.cos(a)).attr("cy", r * Math.sin(a)).attr("r", 1.6).attr("fill", "#fff").attr("opacity", 0.7);
  }
}
saveSVG(svg, outArg("radial_rhythm.svg"));
const paths = svg.selectAll("path").size();
// weekly rhythm should show up as a peak at lag 7 in the autocorrelation of day-to-day changes
const diff = series.flat().slice(1).map((x, i) => x - series.flat()[i]);
const mu = d3.mean(diff), ac = lag => d3.sum(diff.slice(lag), (x, i) => (x - mu) * (diff[i] - mu)) / d3.sum(diff, x => (x - mu) ** 2);
report("radial_rhythm", { years: YEARS, paths, autocorr_lag7: +ac(7).toFixed(3), autocorr_lag3: +ac(3).toFixed(3) },
  { two_paths_per_year: paths === 2 * YEARS, weekly_rhythm_visible: ac(7) > ac(3) + 0.1 });
