// A world map from bundled Natural Earth 1:110m data (world-atlas npm package, no network) in the
// Equal Earth projection, each country shaded by its own spherical area (computed from the geometry,
// so the "data" is real and offline). Checks the projection really is equal-area.
// Usage: node world_equal_area.mjs --out world.svg
import { d3, topojson, worldAtlas, svgCanvas, saveSVG, outArg, report } from "../scripts/deps.mjs";

const W = 1400, H = 720;
const world = worldAtlas("countries-110m.json");
const countries = topojson.feature(world, world.objects.countries).features;
const borders = topojson.mesh(world, world.objects.countries, (a, b) => a !== b);   // shared edges only
const projection = d3.geoEqualEarth().fitExtent([[30, 30], [W - 30, H - 30]], { type: "Sphere" });
const path = d3.geoPath(projection);

const area = new Map(countries.map(f => [f, d3.geoArea(f)]));            // steradians
const color = d3.scaleSequentialLog(d3.interpolateRgbBasis(["#f6e8c3", "#d8b365", "#8c510a", "#3b1f0b"]))
  .domain(d3.extent(countries, f => area.get(f)));

const svg = svgCanvas(W, H, "#f7f4ee");
svg.append("path").attr("d", path({ type: "Sphere" })).attr("fill", "#dfe8ea");
svg.append("path").attr("d", path(d3.geoGraticule10())).attr("fill", "none").attr("stroke", "#9fb3b8").attr("stroke-width", 0.5);
const g = svg.append("g");
for (const f of countries) g.append("path").attr("d", path(f)).attr("fill", color(area.get(f)));
svg.append("path").attr("d", path(borders)).attr("fill", "none").attr("stroke", "#f7f4ee").attr("stroke-width", 0.6);
svg.append("path").attr("d", path({ type: "Sphere" })).attr("fill", "none").attr("stroke", "#33302b").attr("stroke-width", 1.2);
saveSVG(svg, outArg("world_equal_area.svg"));

// Equal-area check: projected px² / steradians should be the same constant for every country.
const big = countries.filter(f => area.get(f) > 1e-3);                   // skip slivers (pixel rounding)
const ratio = big.map(f => path.area(f) / area.get(f));
const cv = d3.deviation(ratio) / d3.mean(ratio);
const sphereRatio = path.area({ type: "Sphere" }) / (4 * Math.PI);
report("world_equal_area", { countries: countries.length, checked: big.length, px2_per_sr: +d3.mean(ratio).toFixed(0),
  sphere_px2_per_sr: +sphereRatio.toFixed(0), ratio_cv: +cv.toExponential(2) },
  { has_177_countries: countries.length === 177, equal_area: cv < 0.01, matches_sphere: Math.abs(d3.mean(ratio) / sphereRatio - 1) < 0.01 });
