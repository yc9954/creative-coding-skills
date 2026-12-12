// Dot-matrix globe: an equal-area lattice of lon/lat points, kept where d3.geoContains says
// "land" (Natural Earth 110m, bundled via world-atlas), drawn in an orthographic projection
// rotated to centre on Seoul. The land fraction of the lattice is a free sanity check (~29%).
// Usage: node dot_globe.mjs --out globe.svg
import { d3, topojson, worldAtlas, svgCanvas, saveSVG, outArg, report } from "../scripts/deps.mjs";

const S = 1000, STEP = 1.6;                               // lattice spacing in degrees of latitude
const world = worldAtlas("land-110m.json");
const land = topojson.feature(world, world.objects.land);
const centre = [127.0, 37.5];
const projection = d3.geoOrthographic().rotate([-centre[0], -centre[1] + 12]).fitExtent([[60, 60], [S - 60, S - 60]], { type: "Sphere" });
const path = d3.geoPath(projection);

// Equal-area lattice: rows every STEP degrees, longitude spacing stretched by 1/cos(lat).
const pts = [];
for (let lat = -90 + STEP / 2; lat < 90; lat += STEP) {
  const n = Math.max(1, Math.round(360 * Math.cos(lat * Math.PI / 180) / STEP));
  for (let i = 0; i < n; i++) pts.push([-180 + (i + 0.5) * 360 / n, lat]);
}
// geoContains on the whole MultiPolygon is slow; test only polygons whose geoBounds hold the point.
const polys = land.features.flatMap(f => f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates)
  .map(c => { const g = { type: "Polygon", coordinates: c }; return { g, b: d3.geoBounds(g) }; });
const inBox = ([lon, lat], [[x0, y0], [x1, y1]]) => lat >= y0 && lat <= y1 && (x0 <= x1 ? lon >= x0 && lon <= x1 : lon >= x0 || lon <= x1);
const isLand = pts.map(p => polys.some(({ g, b }) => inBox(p, b) && d3.geoContains(g, p)));
const landFrac = isLand.filter(Boolean).length / pts.length;

const svg = svgCanvas(S, S, "#06080f");
const defs = svg.append("defs").append("radialGradient").attr("id", "glow");
defs.append("stop").attr("offset", "60%").attr("stop-color", "#1b2a4a");
defs.append("stop").attr("offset", "100%").attr("stop-color", "#06080f");
svg.append("path").attr("d", path({ type: "Sphere" })).attr("fill", "url(#glow)");
svg.append("path").attr("d", path(d3.geoGraticule().step([20, 20])())).attr("fill", "none").attr("stroke", "#2f4470").attr("stroke-width", 0.5);
const rot = projection.rotate(), vis = [-rot[0], -rot[1]];
let drawn = 0;
for (let k = 0; k < pts.length; k++) {
  const p = pts[k], dist = d3.geoDistance(p, vis);
  if (dist > Math.PI / 2) continue;                       // back hemisphere
  const [x, y] = projection(p), limb = Math.cos(dist);   // 1 at centre, 0 at the edge
  const near = d3.geoDistance(p, centre);
  if (isLand[k]) {
    svg.append("circle").attr("cx", x.toFixed(1)).attr("cy", y.toFixed(1)).attr("r", (0.8 + 2.2 * limb).toFixed(2))
      .attr("fill", near < 0.12 ? "#ff5d73" : d3.interpolateRgb("#3d6ea8", "#d7f0ff")(limb)); drawn++;
  } else if (k % 3 === 0) {
    svg.append("circle").attr("cx", x.toFixed(1)).attr("cy", y.toFixed(1)).attr("r", 0.6).attr("fill", "#2a3d63");
  }
}
svg.append("path").attr("d", path({ type: "Sphere" })).attr("fill", "none").attr("stroke", "#5d7fbf").attr("stroke-width", 1);
saveSVG(svg, outArg("dot_globe.svg"));
report("dot_globe", { lattice: pts.length, land_points: isLand.filter(Boolean).length, land_fraction: +landFrac.toFixed(4), drawn_land: drawn },
  { land_fraction_plausible: landFrac > 0.26 && landFrac < 0.32 });
