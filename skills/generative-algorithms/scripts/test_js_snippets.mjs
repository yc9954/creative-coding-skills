// Executes every ```js block in references/js-snippets.md (concatenated, plain script scope) and checks
// basic properties of each algorithm.  Usage: node scripts/test_js_snippets.mjs   (exit 1 on failure)
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import vm from "node:vm";

const md = readFileSync(fileURLToPath(new URL("../references/js-snippets.md", import.meta.url)), "utf8");
const blocks = [...md.matchAll(/```js\n([\s\S]*?)```/g)].map(m => m[1]);
const ctx = vm.createContext({ Math, console, Map, Set, Array, Float32Array, Float64Array, Int32Array, Uint8Array, Uint32Array, Infinity });
vm.runInContext(blocks.join("\n"), ctx, { filename: "js-snippets.md" });

let failed = 0;
const check = (name, fn) => {
  const t0 = Date.now();
  try { const info = fn(); console.log(`PASS ${name} ${info ?? ""} (${Date.now() - t0} ms)`); }
  catch (e) { failed++; console.log(`FAIL ${name}: ${e.message}`); }
};
const assert = (c, msg) => { if (!c) throw new Error(msg); };
const run = src => vm.runInContext(src, ctx);

check("mulberry32 deterministic", () => {
  const a = run("[mulberry32(7)(), mulberry32(7)(), mulberry32(8)()]");
  assert(a[0] === a[1] && a[0] !== a[2] && a[0] >= 0 && a[0] < 1, "not deterministic");
});
check("perlin/simplex range + continuity", () => {
  const r = run(`(() => { const P = makePerlin2(mulberry32(1)), S = makeSimplex2(mulberry32(1));
    let lo = 9, hi = -9, jump = 0;
    for (let i = 0; i < 20000; i++) { const x = i * 0.0137, y = i * 0.0071;
      for (const f of [P, S]) { const v = f(x, y); lo = Math.min(lo, v); hi = Math.max(hi, v);
        jump = Math.max(jump, Math.abs(f(x + 1e-4, y) - v)); } }
    return [lo, hi, jump]; })()`);
  assert(r[0] > -1.2 && r[1] < 1.2 && r[1] - r[0] > 1, `range ${r}`);
  assert(r[2] < 0.01, `discontinuity ${r[2]}`);
  return `range [${r[0].toFixed(2)}, ${r[1].toFixed(2)}]`;
});
check("fbm + domainWarp finite", () => {
  const v = run("(() => { const P = makePerlin2(mulberry32(2)); const d = domainWarp(P, 0.3, 0.7); return [fbm2(P, 1.1, 2.2), d.f, d.q[0], d.r[1]]; })()");
  assert(v.every(Number.isFinite), "NaN");
});
check("traceFlowField", () => {
  const n = run("(() => { const P = makePerlin2(mulberry32(3)); return traceFlowField((x, y) => P(x * 0.01, y * 0.01) * 6, 400, 400, { rand: mulberry32(3) }); })()");
  assert(n.length > 20, `only ${n.length} lines`);
  return `${n.length} lines`;
});
check("boidsStep moves & respects maxSpeed", () => {
  const s = run(`(() => { const r = mulberry32(4); const B = Array.from({ length: 60 }, () => ({ p: [r() * 200, r() * 200], v: [r() - .5, r() - .5] }));
    for (let i = 0; i < 50; i++) boidsStep(B); return Math.max(...B.map(b => Math.hypot(b.v[0], b.v[1]))); })()`);
  assert(s <= 3 + 1e-9 && s > 0, `speed ${s}`);
});
check("lsystem + turtle", () => {
  const r = run(`(() => { const s = lsystem("X", { X: [[0.5, "F[+X]F[-X]+X"], [0.5, "F[-X]F[+X]-X"]], F: "FF" }, 4, mulberry32(5));
    return [s.length, turtle(s, { angle: 25 }).length]; })()`);
  assert(r[0] > 100 && r[1] > 50, `${r}`);
  return `${r[1]} segments`;
});
check("grayScottStep stays bounded and forms pattern", () => {
  const r = run(`(() => { const w = 64, h = 64, A = new Float32Array(w * h).fill(1), B = new Float32Array(w * h);
    for (let y = 28; y < 36; y++) for (let x = 28; x < 36; x++) { A[y * w + x] = 0.5; B[y * w + x] = 0.25; }
    for (let i = 0; i < 1500; i++) grayScottStep(A, B, w, h);
    let lo = 9, hi = -9, s = 0; for (const v of B) { lo = Math.min(lo, v); hi = Math.max(hi, v); s += v; } return [lo, hi, s]; })()`);
  assert(Number.isFinite(r[2]) && r[0] >= -1e-6 && r[1] <= 1.0 && r[1] - r[0] > 0.1, `${r}`);
});
check("poissonDisc min distance", () => {
  const r = run(`(() => { const P = poissonDisc(300, 300, 10, mulberry32(6)); let m = Infinity;
    for (let i = 0; i < P.length; i++) for (let j = i + 1; j < P.length; j++) m = Math.min(m, Math.hypot(P[i][0] - P[j][0], P[i][1] - P[j][1]));
    return [P.length, m]; })()`);
  assert(r[1] >= 10 - 1e-9 && r[0] > 400, `${r}`);
  return `${r[0]} pts, min dist ${r[1].toFixed(2)}`;
});
check("delaunay triangle count + empty circumcircle", () => {
  const r = run(`(() => { const r = mulberry32(7); const P = Array.from({ length: 200 }, () => [r() * 100, r() * 100]);
    const T = delaunay(P); let bad = 0;
    for (const [a, b, c] of T) {
      const [ax, ay] = P[a], [bx, by] = P[b], [cx, cy] = P[c];
      const D = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by));
      const ux = ((ax*ax+ay*ay)*(by-cy)+(bx*bx+by*by)*(cy-ay)+(cx*cx+cy*cy)*(ay-by))/D, uy = ((ax*ax+ay*ay)*(cx-bx)+(bx*bx+by*by)*(ax-cx)+(cx*cx+cy*cy)*(bx-ax))/D;
      const R = (ax-ux)**2+(ay-uy)**2;
      for (let i = 0; i < P.length; i++) if (i !== a && i !== b && i !== c && (P[i][0]-ux)**2+(P[i][1]-uy)**2 < R - 1e-7) bad++;
    }
    return [T.length, bad]; })()`);
  // Euler: 2n - 2 - hull triangles; for 200 random points expect roughly 370..398
  assert(r[0] > 350 && r[0] <= 398 && r[1] === 0, `${r}`);
  return `${r[0]} triangles`;
});
check("lloydRelax improves spacing", () => {
  const r = run(`(() => { const r = mulberry32(8); const P = Array.from({ length: 40 }, () => [r() * 100, r() * 100]);
    const nn = S => Math.min(...S.map((p, i) => Math.min(...S.filter((_, j) => j !== i).map(q => Math.hypot(p[0]-q[0], p[1]-q[1])))));
    return [nn(P), nn(lloydRelax(P, 100, 100, 6, 20000, r))]; })()`);
  assert(r[1] > r[0], `${r}`);
  return `min NN ${r[0].toFixed(2)} -> ${r[1].toFixed(2)}`;
});
check("packCircles non-overlapping", () => {
  const r = run(`(() => { const C = packCircles(300, 300, { attempts: 4000, rand: mulberry32(9) }); let ov = 0;
    for (let i = 0; i < C.length; i++) for (let j = i + 1; j < C.length; j++) if (Math.hypot(C[i].x-C[j].x, C[i].y-C[j].y) < C[i].r + C[j].r) ov++;
    return [C.length, ov]; })()`);
  assert(r[0] > 50 && r[1] === 0, `${r}`);
  return `${r[0]} circles`;
});
check("elementaryCA rule 90 = Sierpinski", () => {
  const rows = run("elementaryCA(90, 33, 16)");
  assert(rows[1][15] === 1 && rows[1][17] === 1 && rows[1][16] === 0, "rule 90 row 1 wrong");
});
check("lifeStep blinker oscillates", () => {
  const r = run(`(() => { const w = 5, G = new Uint8Array(25); G[11] = G[12] = G[13] = 1;
    const G1 = lifeStep(G, w, 5), G2 = lifeStep(G1, w, 5); return [G1[7], G1[12], G1[17], G1[11], G2.join("") === G.join("")]; })()`);
  assert(r.join() === "1,1,1,0,true", `${r}`);
});
check("cyclicStep changes state", () => {
  const r = run(`(() => { const r = mulberry32(10), w = 40, G = Uint8Array.from({ length: w * w }, () => Math.floor(r() * 14));
    let H = G; for (let i = 0; i < 20; i++) H = cyclicStep(H, w, w); let diff = 0; for (let i = 0; i < G.length; i++) diff += G[i] !== H[i]; return diff; })()`);
  assert(r > 100, `${r}`);
});
check("truchet draws 2 arcs per tile", () => {
  const n = run("(() => { let n = 0; truchet(5, 4, 10, mulberry32(11), () => n++); return n; })()");
  assert(n === 40, `${n}`);
});
check("wfc respects sockets", () => {
  const r = run(`(() => { const tiles = []; for (let m = 0; m < 16; m++) tiles.push({ edges: [m & 1, (m >> 1) & 1, (m >> 2) & 1, (m >> 3) & 1], weight: 1 });
    let g = null, tries = 0; while (!g && tries++ < 20) g = wfc(tiles, 12, 12, mulberry32(12 + tries)); if (!g) return "fail";
    let bad = 0; for (let y = 0; y < 12; y++) for (let x = 0; x < 12; x++) {
      if (x < 11 && tiles[g[y * 12 + x]].edges[1] !== tiles[g[y * 12 + x + 1]].edges[3]) bad++;
      if (y < 11 && tiles[g[y * 12 + x]].edges[2] !== tiles[g[(y + 1) * 12 + x]].edges[0]) bad++; }
    return bad; })()`);
  assert(r === 0, `${r} mismatches`);
});
check("spaceColonize grows a tree", () => {
  const n = run(`(() => { const r = mulberry32(13); const A = Array.from({ length: 300 }, () => [100 + (r() - .5) * 120, 60 + (r() - .5) * 80]);
    return spaceColonize(A, [100, 200]).length; })()`);
  assert(n > 60, `${n} nodes`);
  return `${n} nodes`;
});
check("growthStep grows", () => {
  const n = run(`(() => { let P = Array.from({ length: 40 }, (_, i) => [10 * Math.cos(i / 40 * 2 * Math.PI), 10 * Math.sin(i / 40 * 2 * Math.PI)]);
    const r = mulberry32(14); for (let i = 0; i < 150; i++) P = growthStep(P, { rand: r }); return P.length; })()`);
  assert(n > 40, `${n}`);
  return `${n} nodes`;
});
check("attractorDensity fills histogram", () => {
  const nz = run(`(() => { const H = attractorDensity("clifford", [-1.4, 1.6, 1.0, 0.7], 100, 100, 2e5); let n = 0; for (const v of H) n += v > 0; return n; })()`);
  assert(nz > 1000, `${nz} non-empty cells`);
});
check("cosinePalette + OKLab round trip", () => {
  const r = run(`(() => { const c = cosinePalette(0.3, [.5,.5,.5], [.5,.5,.5], [1,1,1], [0,.33,.67]);
    const x = [0.2, 0.6, 0.9], y = oklabToRgb(rgbToOklab(x)); const w = rgbToOklab([1, 1, 1]);
    return [Math.max(...x.map((v, i) => Math.abs(v - y[i]))), w[0], c.every(v => v >= 0 && v <= 1), mixOklab([1,0,0],[0,0,1],0.5)]; })()`);
  assert(r[0] < 1e-6 && Math.abs(r[1] - 1) < 1e-3 && r[2], `${r}`);
  return `mid red-blue = ${r[3].map(v => v.toFixed(2))}`;
});

console.log(failed ? `${failed} snippet check(s) FAILED` : "all JS snippet checks passed");
process.exit(failed ? 1 : 0);
