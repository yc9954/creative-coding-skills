# Portable JavaScript snippets

Plain ES2015+ functions with no imports, so they paste into a p5.js sketch, a three.js app, a canvas
page or Node. Coordinates are plain numbers / `[x, y]` arrays (no `p5.Vector`), so they work in
both p5 global and instance mode. In p5 you can still use `noise()` instead; these exist so the
result is identical everywhere and seedable.

Every block below is executed by `scripts/test_js_snippets.mjs` (Node), which checks basic
properties (ranges, distances, determinism). Edit the file, then re-run that test.

## Seeded randomness

```js
// mulberry32: tiny, fast, good-enough PRNG. Never use Math.random() in generative work you want to reproduce.
function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
function gaussian(rand) { // Box-Muller
  const u = 1 - rand(), v = rand();
  return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
}
```

## Noise: Perlin (gradient), simplex, fBm, domain warp

```js
// Improved Perlin noise in 2D, seeded. Output roughly in [-1, 1].
function makePerlin2(rand) {
  const p = new Uint8Array(512), gx = new Float32Array(256), gy = new Float32Array(256);
  const perm = [...Array(256).keys()];
  for (let i = 255; i > 0; i--) { const j = Math.floor(rand() * (i + 1)); [perm[i], perm[j]] = [perm[j], perm[i]]; }
  for (let i = 0; i < 512; i++) p[i] = perm[i & 255];
  for (let i = 0; i < 256; i++) { const a = rand() * Math.PI * 2; gx[i] = Math.cos(a); gy[i] = Math.sin(a); }
  const fade = t => t * t * t * (t * (t * 6 - 15) + 10);
  return function (x, y) {
    const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi;
    const X = xi & 255, Y = yi & 255;
    const g = (ix, iy, dx, dy) => { const h = p[p[ix] + iy]; return gx[h] * dx + gy[h] * dy; };
    const u = fade(xf), v = fade(yf);
    const a = g(X, Y, xf, yf) + u * (g(X + 1, Y, xf - 1, yf) - g(X, Y, xf, yf));
    const b = g(X, Y + 1, xf, yf - 1) + u * (g(X + 1, Y + 1, xf - 1, yf - 1) - g(X, Y + 1, xf, yf - 1));
    return (a + v * (b - a)) * 1.4;
  };
}

// 2D simplex noise (after Stefan Gustavson's public-domain reference). Output in about [-1, 1].
// Fewer directional artefacts than Perlin and cheaper in higher dimensions.
function makeSimplex2(rand) {
  const grad = [[1,1],[-1,1],[1,-1],[-1,-1],[1,0],[-1,0],[0,1],[0,-1]];
  const perm = new Uint8Array(512), src = [...Array(256).keys()];
  for (let i = 255; i > 0; i--) { const j = Math.floor(rand() * (i + 1)); [src[i], src[j]] = [src[j], src[i]]; }
  for (let i = 0; i < 512; i++) perm[i] = src[i & 255];
  const F2 = 0.5 * (Math.sqrt(3) - 1), G2 = (3 - Math.sqrt(3)) / 6;
  return function (x, y) {
    const s = (x + y) * F2, i = Math.floor(x + s), j = Math.floor(y + s);
    const t = (i + j) * G2, x0 = x - (i - t), y0 = y - (j - t);
    const i1 = x0 > y0 ? 1 : 0, j1 = 1 - i1;
    const x1 = x0 - i1 + G2, y1 = y0 - j1 + G2, x2 = x0 - 1 + 2 * G2, y2 = y0 - 1 + 2 * G2;
    const ii = i & 255, jj = j & 255;
    const corner = (gi, cx, cy) => {
      let tt = 0.5 - cx * cx - cy * cy;
      if (tt < 0) return 0;
      tt *= tt; const g = grad[gi & 7];
      return tt * tt * (g[0] * cx + g[1] * cy);
    };
    return 70 * (corner(perm[ii + perm[jj]], x0, y0) + corner(perm[ii + i1 + perm[jj + j1]], x1, y1)
               + corner(perm[ii + 1 + perm[jj + 1]], x2, y2));
  };
}

// fBm: sum octaves, each with frequency * lacunarity and amplitude * gain; normalise by total amplitude.
function fbm2(noise, x, y, octaves = 5, lacunarity = 2, gain = 0.5) {
  let sum = 0, amp = 0.5, norm = 0;
  for (let o = 0; o < octaves; o++) {
    sum += amp * noise(x, y); norm += amp;
    // rotate + offset between octaves to hide lattice alignment
    const nx = 0.8 * x - 0.6 * y + 17.1, ny = 0.6 * x + 0.8 * y + 9.3;
    x = nx * lacunarity; y = ny * lacunarity; amp *= gain;
  }
  return sum / norm;
}

// Domain warping (Inigo Quilez): f(p + k*r), r = fbm2(p + k*q), q = fbm2(p). Returns {f, q, r} for colouring.
function domainWarp(noise, x, y, k = 4.0) {
  const qx = fbm2(noise, x, y), qy = fbm2(noise, x + 5.2, y + 1.3);
  const rx = fbm2(noise, x + k * qx + 1.7, y + k * qy + 9.2);
  const ry = fbm2(noise, x + k * qx + 8.3, y + k * qy + 2.8);
  return { f: fbm2(noise, x + k * rx, y + k * ry), q: [qx, qy], r: [rx, ry] };
}
```

## Flow field tracing with collision

```js
// angleAt(x, y) -> radians. Returns an array of polylines. Lines stop at the border or near earlier lines.
function traceFlowField(angleAt, width, height, { sep = 8, step = 2, maxSteps = 400, minLen = 10, rand = Math.random } = {}) {
  const cw = Math.ceil(width / sep), ch = Math.ceil(height / sep), occ = new Uint8Array(cw * ch);
  const cell = (x, y) => Math.floor(y / sep) * cw + Math.floor(x / sep);
  const inside = (x, y) => x >= 0 && y >= 0 && x < width && y < height;
  const march = (x, y, dir) => {
    const pts = [];
    for (let i = 0; i < maxSteps && inside(x, y) && !occ[cell(x, y)]; i++) {
      pts.push([x, y]);
      const a = angleAt(x, y); x += Math.cos(a) * step * dir; y += Math.sin(a) * step * dir;
    }
    return pts;
  };
  const seeds = [];
  for (let j = 0; j < ch; j++) for (let i = 0; i < cw; i++) seeds.push([(i + rand()) * sep, (j + rand()) * sep]);
  for (let i = seeds.length - 1; i > 0; i--) { const j = Math.floor(rand() * (i + 1)); [seeds[i], seeds[j]] = [seeds[j], seeds[i]]; }
  const lines = [];
  for (const [x, y] of seeds) {
    if (!inside(x, y) || occ[cell(x, y)]) continue;
    const line = march(x, y, -1).reverse().slice(0, -1).concat(march(x, y, 1));
    if (line.length < minLen) continue;
    for (const [px, py] of line) occ[cell(px, py)] = 1; // commit after tracing so a line never blocks itself
    lines.push(line);
  }
  return lines;
}
```

## Particles, steering, boids

```js
// Reynolds steering: steer = desired - velocity, clamped to maxForce. Vectors are [x, y].
const vlen = v => Math.hypot(v[0], v[1]);
const vsetMag = (v, m) => { const l = vlen(v) || 1; return [v[0] / l * m, v[1] / l * m]; };
const vlimit = (v, m) => { const l = vlen(v); return l > m ? [v[0] / l * m, v[1] / l * m] : v; };
function steer(desired, vel, maxSpeed, maxForce) {
  const d = vsetMag(desired, maxSpeed);
  return vlimit([d[0] - vel[0], d[1] - vel[1]], maxForce);
}

// One boids update for an array of {p:[x,y], v:[x,y]}. O(n^2): use a grid (see poissonDisc) above ~1500 boids.
function boidsStep(boids, { sepR = 18, nbR = 55, maxSpeed = 3, maxForce = 0.08, wSep = 1.6, wAli = 1.0, wCoh = 0.9 } = {}) {
  const acc = boids.map(b => {
    let sx = 0, sy = 0, ax = 0, ay = 0, cx = 0, cy = 0, n = 0, ns = 0;
    for (const o of boids) {
      if (o === b) continue;
      const dx = b.p[0] - o.p[0], dy = b.p[1] - o.p[1], d = Math.hypot(dx, dy);
      if (d < nbR) { ax += o.v[0]; ay += o.v[1]; cx += o.p[0]; cy += o.p[1]; n++; }
      if (d < sepR && d > 0) { sx += dx / (d * d); sy += dy / (d * d); ns++; }
    }
    let f = [0, 0];
    const add = (g, w) => { f = [f[0] + g[0] * w, f[1] + g[1] * w]; };
    if (ns) add(steer([sx, sy], b.v, maxSpeed, maxForce), wSep);
    if (n) {
      add(steer([ax / n, ay / n], b.v, maxSpeed, maxForce), wAli);
      add(steer([cx / n - b.p[0], cy / n - b.p[1]], b.v, maxSpeed, maxForce), wCoh);
    }
    return f;
  });
  boids.forEach((b, i) => {
    b.v = vlimit([b.v[0] + acc[i][0], b.v[1] + acc[i][1]], maxSpeed);
    b.p = [b.p[0] + b.v[0], b.p[1] + b.v[1]];
  });
}
```

## L-systems

```js
// rules: { X: [[0.5, "F[+X]F[-X]+X"], [0.5, "F[-X]F[+X]-X"]], F: "FF" }  (string = deterministic)
function lsystem(axiom, rules, iterations, rand = Math.random) {
  let s = axiom;
  for (let n = 0; n < iterations; n++) {
    let out = "";
    for (const ch of s) {
      const r = rules[ch];
      if (r === undefined) { out += ch; continue; }
      if (typeof r === "string") { out += r; continue; }
      let u = rand() * r.reduce((t, [p]) => t + p, 0);
      for (const [p, rep] of r) { if ((u -= p) <= 0) { out += rep; break; } }
    }
    s = out;
  }
  return s;
}
// Turtle: F draws, f moves, + - turn, [ ] push/pop. Heading starts pointing up (-y). Returns segments.
function turtle(s, { angle = 25, step = 5, x = 0, y = 0 } = {}) {
  let h = -90; const stack = [], segs = [];
  for (const ch of s) {
    if (ch === "F" || ch === "f") {
      const nx = x + step * Math.cos(h * Math.PI / 180), ny = y + step * Math.sin(h * Math.PI / 180);
      if (ch === "F") segs.push([x, y, nx, ny, stack.length]);
      x = nx; y = ny;
    } else if (ch === "+") h += angle; else if (ch === "-") h -= angle;
    else if (ch === "[") stack.push([x, y, h]); else if (ch === "]") [x, y, h] = stack.pop();
  }
  return segs;
}
```

## Reaction-diffusion (Gray-Scott)

```js
// In-place Gray-Scott step on Float32Arrays A, B (w*h), wrapping edges. Karl Sims' parameters:
// dA = 1.0, dB = 0.5, dt = 1; Laplacian weights centre -1, sides 0.2, corners 0.05.
// Presets (f, k): coral (0.0545, 0.062), mitosis (0.0367, 0.0649), maze ~(0.029, 0.057).
function grayScottStep(A, B, w, h, f = 0.0545, k = 0.062, dA = 1.0, dB = 0.5, A2 = new Float32Array(A.length), B2 = new Float32Array(B.length)) {
  for (let y = 0; y < h; y++) {
    const ym = ((y - 1 + h) % h) * w, y0 = y * w, yp = ((y + 1) % h) * w;
    for (let x = 0; x < w; x++) {
      const xm = (x - 1 + w) % w, xp = (x + 1) % w, i = y0 + x;
      const lap = (Z) => 0.2 * (Z[ym + x] + Z[yp + x] + Z[y0 + xm] + Z[y0 + xp])
        + 0.05 * (Z[ym + xm] + Z[ym + xp] + Z[yp + xm] + Z[yp + xp]) - Z[i];
      const a = A[i], b = B[i], abb = a * b * b;
      A2[i] = a + dA * lap(A) - abb + f * (1 - a);
      B2[i] = b + dB * lap(B) + abb - (k + f) * b;
    }
  }
  A.set(A2); B.set(B2);
}
```

## Poisson-disc sampling (Bridson 2007)

```js
function poissonDisc(width, height, r, rand = Math.random, k = 30) {
  const cell = r / Math.SQRT2, gw = Math.ceil(width / cell), gh = Math.ceil(height / cell);
  const grid = new Int32Array(gw * gh).fill(-1), pts = [], active = [];
  const add = (x, y) => { grid[Math.floor(y / cell) * gw + Math.floor(x / cell)] = pts.length; active.push(pts.length); pts.push([x, y]); };
  add(rand() * width, rand() * height);
  while (active.length) {
    const ai = Math.floor(rand() * active.length), [px, py] = pts[active[ai]];
    let found = false;
    for (let t = 0; t < k && !found; t++) {
      const a = rand() * 2 * Math.PI, d = r * Math.sqrt(1 + 3 * rand()); // uniform in annulus [r, 2r]
      const x = px + d * Math.cos(a), y = py + d * Math.sin(a);
      if (x < 0 || y < 0 || x >= width || y >= height) continue;
      const gx = Math.floor(x / cell), gy = Math.floor(y / cell);
      let ok = true;
      for (let yy = Math.max(gy - 2, 0); yy <= Math.min(gy + 2, gh - 1) && ok; yy++)
        for (let xx = Math.max(gx - 2, 0); xx <= Math.min(gx + 2, gw - 1); xx++) {
          const j = grid[yy * gw + xx];
          if (j >= 0 && (pts[j][0] - x) ** 2 + (pts[j][1] - y) ** 2 < r * r) { ok = false; break; }
        }
      if (ok) { add(x, y); found = true; }
    }
    if (!found) { active[ai] = active[active.length - 1]; active.pop(); } // swap-remove
  }
  return pts;
}
```

## Delaunay (Bowyer-Watson) and Lloyd relaxation

```js
// Bowyer-Watson, O(n^2) worst case: fine for a few thousand points. For production use the
// "delaunator" / "d3-delaunay" npm packages (also give Voronoi cells). Returns triangles as index triples.
function delaunay(points) {
  const n = points.length, P = points.slice();
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  for (const [x, y] of P) { minX = Math.min(minX, x); minY = Math.min(minY, y); maxX = Math.max(maxX, x); maxY = Math.max(maxY, y); }
  const d = Math.max(maxX - minX, maxY - minY) * 20, mx = (minX + maxX) / 2, my = (minY + maxY) / 2;
  P.push([mx - d, my - d], [mx + d, my - d], [mx, my + d]); // super-triangle
  const circum = (a, b, c) => {
    const [ax, ay] = P[a], [bx, by] = P[b], [cx, cy] = P[c];
    const D = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by));
    const ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / D;
    const uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / D;
    return [ux, uy, (ax - ux) ** 2 + (ay - uy) ** 2];
  };
  let tris = [[n, n + 1, n + 2, ...circum(n, n + 1, n + 2)]];
  for (let i = 0; i < n; i++) {
    const [x, y] = P[i], edges = [], keep = [];
    for (const t of tris) {
      if ((x - t[3]) ** 2 + (y - t[4]) ** 2 < t[5]) edges.push([t[0], t[1]], [t[1], t[2]], [t[2], t[0]]);
      else keep.push(t);
    }
    const key = (a, b) => a < b ? a + "," + b : b + "," + a, count = new Map();
    for (const [a, b] of edges) count.set(key(a, b), (count.get(key(a, b)) || 0) + 1);
    for (const [a, b] of edges) if (count.get(key(a, b)) === 1) keep.push([a, b, i, ...circum(a, b, i)]);
    tris = keep;
  }
  return tris.filter(t => t[0] < n && t[1] < n && t[2] < n).map(t => [t[0], t[1], t[2]]);
}

// Lloyd relaxation by sampling: assign random samples to nearest site, move sites to sample centroids.
// (Exact version: clip Voronoi cells, e.g. d3-delaunay's voronoi.cellPolygon(i), and use polygon centroids.)
function lloydRelax(sites, width, height, iterations = 5, samples = 20000, rand = Math.random) {
  let S = sites.map(p => p.slice());
  for (let it = 0; it < iterations; it++) {
    const sx = new Float64Array(S.length), sy = new Float64Array(S.length), c = new Uint32Array(S.length);
    for (let s = 0; s < samples; s++) {
      const x = rand() * width, y = rand() * height;
      let best = 0, bd = Infinity;
      for (let i = 0; i < S.length; i++) { const d = (S[i][0] - x) ** 2 + (S[i][1] - y) ** 2; if (d < bd) { bd = d; best = i; } }
      sx[best] += x; sy[best] += y; c[best]++;
    }
    S = S.map((p, i) => c[i] ? [sx[i] / c[i], sy[i] / c[i]] : p);
  }
  return S;
}
```

## Circle packing

```js
// Random placement with maximal radius. Returns [{x, y, r}]. O(n) per attempt: use a grid for > ~5k circles.
function packCircles(width, height, { attempts = 20000, rMin = 2, rMax = 80, gap = 2, rand = Math.random } = {}) {
  const circles = [];
  for (let t = 0; t < attempts; t++) {
    const x = rand() * width, y = rand() * height;
    let r = Math.min(x, y, width - x, height - y, rMax);
    for (const c of circles) { r = Math.min(r, Math.hypot(x - c.x, y - c.y) - c.r - gap); if (r < rMin) break; }
    if (r >= rMin) circles.push({ x, y, r });
  }
  return circles;
}
```

## Cellular automata

```js
// Elementary (Wolfram) rule, wrap-around. Returns array of rows (Uint8Array).
function elementaryCA(rule, width, rows, init) {
  let row = init ? Uint8Array.from(init) : new Uint8Array(width);
  if (!init) row[width >> 1] = 1;
  const out = [];
  for (let r = 0; r < rows; r++) {
    out.push(row);
    const next = new Uint8Array(width);
    for (let i = 0; i < width; i++) {
      const idx = (row[(i - 1 + width) % width] << 2) | (row[i] << 1) | row[(i + 1) % width];
      next[i] = (rule >> idx) & 1;
    }
    row = next;
  }
  return out;
}
// Game of Life step (B3/S23) on a Uint8Array grid, wrapping.
function lifeStep(G, w, h) {
  const N = new Uint8Array(G.length);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    let c = 0;
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++)
      if (dx || dy) c += G[((y + dy + h) % h) * w + ((x + dx + w) % w)];
    const i = y * w + x;
    N[i] = c === 3 || (G[i] && c === 2) ? 1 : 0;
  }
  return N;
}
// Cyclic CA step: advance to (s+1)%states if >= threshold von Neumann neighbours hold (s+1)%states.
function cyclicStep(G, w, h, states = 14, threshold = 1) {
  const N = new Uint8Array(G.length);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = y * w + x, nxt = (G[i] + 1) % states;
    const c = (G[y * w + (x + 1) % w] === nxt) + (G[y * w + (x - 1 + w) % w] === nxt)
            + (G[((y + 1) % h) * w + x] === nxt) + (G[((y - 1 + h) % h) * w + x] === nxt);
    N[i] = c >= threshold ? nxt : G[i];
  }
  return N;
}
```

## Truchet

```js
// Smith tiles: each cell picks orientation 0/1; draw two quarter arcs of radius size/2.
// drawArc(cx, cy, r, startAngle, endAngle) is whatever your renderer offers (p5: arc(cx, cy, 2r, 2r, a0, a1)).
function truchet(cols, rows, size, rand, drawArc) {
  const H = Math.PI / 2;
  for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) {
    const x = i * size, y = j * size;
    if (rand() < 0.5) { drawArc(x, y, size / 2, 0, H); drawArc(x + size, y + size, size / 2, 2 * H, 3 * H); }
    else { drawArc(x + size, y, size / 2, H, 2 * H); drawArc(x, y + size, size / 2, 3 * H, 4 * H); }
  }
}
```

## Wave function collapse (simple tiled, edge sockets)

```js
// tiles: [{ name, edges: [n, e, s, w], weight }]; neighbours must have equal sockets on the shared edge.
// Returns a grid of tile indices or null on contradiction (caller retries with another seed).
function wfc(tiles, W, H, rand) {
  const T = tiles.length, D = [[0, -1], [1, 0], [0, 1], [-1, 0]];
  const dom = Array.from({ length: W * H }, () => new Set([...Array(T).keys()]));
  const propagate = (stack) => {
    while (stack.length) {
      const c = stack.pop(), x = c % W, y = (c / W) | 0;
      for (let d = 0; d < 4; d++) {
        const nx = x + D[d][0], ny = y + D[d][1];
        if (nx < 0 || ny < 0 || nx >= W || ny >= H) continue;
        const offered = new Set([...dom[c]].map(t => tiles[t].edges[d]));
        const n = ny * W + nx, before = dom[n].size;
        for (const t of [...dom[n]]) if (!offered.has(tiles[t].edges[(d + 2) % 4])) dom[n].delete(t);
        if (dom[n].size === 0) return false;
        if (dom[n].size < before) stack.push(n);
      }
    }
    return true;
  };
  for (;;) {
    let best = -1, bestE = Infinity;
    for (let c = 0; c < W * H; c++) {
      if (dom[c].size === 1) continue;
      let sw = 0, swl = 0;
      for (const t of dom[c]) { sw += tiles[t].weight; swl += tiles[t].weight * Math.log(tiles[t].weight); }
      const e = Math.log(sw) - swl / sw + rand() * 1e-6; // Shannon entropy + tie-break noise
      if (e < bestE) { bestE = e; best = c; }
    }
    if (best < 0) return dom.map(s => [...s][0]);
    const opts = [...dom[best]];
    let u = rand() * opts.reduce((a, t) => a + tiles[t].weight, 0), pick = opts[opts.length - 1];
    for (const t of opts) { if ((u -= tiles[t].weight) <= 0) { pick = t; break; } }
    dom[best] = new Set([pick]);
    if (!propagate([best])) return null;
  }
}
```

## Space colonization

```js
// attractors: [[x,y]...], root: [x,y]. Returns nodes [{p:[x,y], parent}] (open venation).
function spaceColonize(attractors, root, { seg = 6, attractDist = 54, killDist = 11, maxIter = 1000 } = {}) {
  const nodes = [{ p: root, parent: -1 }];
  let A = attractors.slice();
  for (let it = 0; it < maxIter && A.length; it++) {
    const pull = new Map();
    for (const a of A) {
      let best = -1, bd = attractDist;
      for (let i = 0; i < nodes.length; i++) { const d = Math.hypot(a[0] - nodes[i].p[0], a[1] - nodes[i].p[1]); if (d < bd) { bd = d; best = i; } }
      if (best < 0) continue;
      const v = pull.get(best) || [0, 0];
      pull.set(best, [v[0] + (a[0] - nodes[best].p[0]) / bd, v[1] + (a[1] - nodes[best].p[1]) / bd]);
    }
    if (!pull.size) { const last = nodes[nodes.length - 1]; nodes.push({ p: [last.p[0], last.p[1] - seg], parent: nodes.length - 1 }); continue; } // grow trunk
    for (const [i, v] of pull) { const l = Math.hypot(v[0], v[1]) || 1; nodes.push({ p: [nodes[i].p[0] + v[0] / l * seg, nodes[i].p[1] + v[1] / l * seg], parent: i }); }
    A = A.filter(a => nodes.every(n => Math.hypot(a[0] - n.p[0], a[1] - n.p[1]) > killDist));
  }
  return nodes;
}
```

## Differential growth (closed curve)

```js
// One step on a closed polyline pts=[[x,y]...]. O(n^2) repulsion; use a spatial hash above ~2k nodes.
function growthStep(pts, { R = 4, maxEdge = 1.6, kAttract = 0.35, kRepel = 0.25, growP = 0.003, maxMove = 0.4, rand = Math.random } = {}) {
  const n = pts.length;
  const moved = pts.map((p, i) => {
    const a = pts[(i - 1 + n) % n], b = pts[(i + 1) % n];
    let fx = ((a[0] + b[0]) / 2 - p[0]) * kAttract, fy = ((a[1] + b[1]) / 2 - p[1]) * kAttract;
    for (const q of pts) {
      const dx = p[0] - q[0], dy = p[1] - q[1], d = Math.hypot(dx, dy);
      if (d > 0 && d < R) { fx += dx / d * (R - d) / R * kRepel; fy += dy / d * (R - d) / R * kRepel; }
    }
    const m = Math.hypot(fx, fy), s = m > maxMove ? maxMove / m : 1;
    return [p[0] + fx * s, p[1] + fy * s];
  });
  const out = [];
  for (let i = 0; i < n; i++) {
    const p = moved[i], q = moved[(i + 1) % n];
    out.push(p);
    if (Math.hypot(q[0] - p[0], q[1] - p[1]) > maxEdge || rand() < growP) out.push([(p[0] + q[0]) / 2, (p[1] + q[1]) / 2]);
  }
  return out;
}
```

## Strange attractors

```js
// Accumulate a density histogram (Float32Array w*h). Tone-map with log(1+h)/log(1+max) before drawing.
function attractorDensity(kind, [a, b, c, d], w, h, iterations = 2e6, scale = 0.22) {
  const H = new Float32Array(w * h);
  let x = 0.1, y = 0.1;
  for (let i = 0; i < iterations; i++) {
    const nx = kind === "clifford" ? Math.sin(a * y) + c * Math.cos(a * x) : Math.sin(a * y) - Math.cos(b * x);
    const ny = kind === "clifford" ? Math.sin(b * x) + d * Math.cos(b * y) : Math.sin(c * x) - Math.cos(d * y);
    x = nx; y = ny;
    if (i < 100) continue; // skip transient
    const px = Math.floor((x * scale + 0.5) * w), py = Math.floor((y * scale + 0.5) * h);
    if (px >= 0 && py >= 0 && px < w && py < h) H[py * w + px]++;
  }
  return H;
}
```

## Colour: cosine palettes and OKLab

```js
// Inigo Quilez: color(t) = a + b * cos(2*pi*(c*t + d)); a,b,c,d are RGB triplets, result in 0..1.
function cosinePalette(t, a, b, c, d) {
  return [0, 1, 2].map(i => a[i] + b[i] * Math.cos(2 * Math.PI * (c[i] * t + d[i])));
}
// sRGB (0..1) <-> OKLab (Bjorn Ottosson). Interpolate in OKLab for even, non-muddy gradients.
const toLinear = c => c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
const toGamma = c => c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055;
function rgbToOklab([r, g, b]) {
  r = toLinear(r); g = toLinear(g); b = toLinear(b);
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  return [0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
          1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
          0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s];
}
function oklabToRgb([L, a, b]) {
  const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3;
  const m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3;
  const s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3;
  const clamp = v => Math.min(1, Math.max(0, v));
  return [ 4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
          -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
          -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s].map(v => clamp(toGamma(clamp(v))));
}
function mixOklab(rgbA, rgbB, t) {
  const A = rgbToOklab(rgbA), B = rgbToOklab(rgbB);
  return oklabToRgb(A.map((v, i) => v + (B[i] - v) * t));
}
```

### Using these in p5.js

```text
const rand = mulberry32(42); const noise2 = makeSimplex2(rand);
function setup() { createCanvas(800, 800); noLoop(); }
function draw() {
  background(245, 239, 226); noFill(); stroke(30);
  for (const line of traceFlowField((x, y) => noise2(x * 0.003, y * 0.003) * TAU, width, height, { rand }))
    { beginShape(); for (const [x, y] of line) vertex(x, y); endShape(); }
}
```
In three.js, feed the same polylines into `BufferGeometry` (`setFromPoints`) or use noise values as
vertex displacements; nothing here depends on a renderer.
