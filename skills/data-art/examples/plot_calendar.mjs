// Observable Plot, server-side: a calendar heatmap of one synthetic year of daily activity.
// Plot builds DOM, so pass a jsdom document via the `document` option (no browser needed).
// Usage: node plot_calendar.mjs --out calendar.svg
import { d3, Plot, newDocument, saveSVG, rng, outArg, report } from "../scripts/deps.mjs";

const rand = rng(2025);
const days = d3.utcDays(new Date(Date.UTC(2025, 0, 1)), new Date(Date.UTC(2026, 0, 1)));
// Synthetic "steps per day": weekday commute bump, summer high, a two-week holiday, noise.
const data = days.map(date => {
  const doy = d3.utcDay.count(d3.utcYear(date), date), dow = date.getUTCDay();
  let v = 6000 + 2500 * Math.sin(Math.PI * doy / 365) ** 2 + (dow > 0 && dow < 6 ? 2200 : -800) + 2500 * (rand() - 0.5);
  if (doy >= 200 && doy < 214) v += 6000;                 // holiday walking
  return { date, steps: Math.max(0, Math.round(v)) };
});

const document = newDocument();
const chart = Plot.plot({
  document, width: 1200, height: 260, padding: 0.08, marginLeft: 40, marginTop: 34,
  style: { background: "#111318", color: "#c9ccd6", fontFamily: "DejaVu Sans, sans-serif", fontSize: "12px" },
  x: { axis: null }, y: { domain: d3.range(7), tickFormat: Plot.formatWeekday("en", "narrow"), tickSize: 0 },
  color: { type: "sequential", scheme: "viridis" },
  marks: [
    Plot.cell(data, { x: d => d3.utcWeek.count(d3.utcYear(d.date), d.date), y: d => d.date.getUTCDay(), fill: "steps", inset: 0.5, rx: 2 }),
    Plot.text(d3.utcMonths(days[0], days.at(-1)), { x: d => d3.utcWeek.count(d3.utcYear(d), d), y: 0, dy: -20,
      text: d3.utcFormat("%b"), textAnchor: "start", fill: "#c9ccd6" }),
  ],
});
const svgNode = chart.tagName.toLowerCase() === "svg" ? chart : chart.querySelector("svg");
// For static rasterisers (cairosvg, resvg): Plot's <style> uses :where() selectors that cairosvg
// cannot parse (it renders a blank image), and the CSS background is ignored. Replace both.
svgNode.querySelector("style")?.remove();
const bg = document.createElementNS("http://www.w3.org/2000/svg", "rect");
bg.setAttribute("width", "100%"); bg.setAttribute("height", "100%"); bg.setAttribute("fill", "#111318");
svgNode.insertBefore(bg, svgNode.firstChild);
svgNode.setAttribute("fill", "#c9ccd6");                  // currentColor fallback for axis text
saveSVG(svgNode, outArg("plot_calendar.svg"));
const cells = svgNode.querySelectorAll("rect").length - 1;   // minus the background
const wk = d3.mean(data.filter(d => d.date.getUTCDay() % 6), d => d.steps), we = d3.mean(data.filter(d => !(d.date.getUTCDay() % 6)), d => d.steps);
report("plot_calendar", { days: data.length, rects: cells, weekday_mean: Math.round(wk), weekend_mean: Math.round(we) },
  { one_rect_per_day: cells >= 365 && cells <= 367, weekday_rhythm: wk > we });
