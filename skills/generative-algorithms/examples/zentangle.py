"""Zentangle-style pattern tile: corner dots, border, a pencil string that splits the tile, a pattern per section, graphite shading.

Sources read: Zentangle, Inc. blog, "Back to basics: the eight steps of the Zentangle Method" (gratitude, corner
dots, border, string that divides the tile into sections and is "a suggestion not a demand", tangles in pen one
stroke at a time, shading with pencil and tortillon, initial and sign, appreciate and turn the tile); and
TanglePatterns.com, "What is a Zentangle" (traditionally a 3.5 inch square tile in black ink with pencil
shading; no mistakes, respond to a stroke instead of correcting it; no up or down, the tile is turned as you
work; tangles are non-objective patterns of simple strokes: dot, line, curve, S-curve, orb; tangle categories
such as grid and ribbon). Zentangle is a registered trademark of Zentangle, Inc.; this file only imitates the
look procedurally.

Our algorithms (not from the sources): strings as random Bezier curves between border sides; sections as
connected components; tangle types assigned by greedy graph colouring so neighbours differ; echo lines as
true offsets from a distance transform; orbs by Bridson Poisson-disk sampling; hand wobble as smoothed noise;
graphite shading that fades with distance from the string. The five pattern names here are ours.
Run: python zentangle.py --out zentangle.png
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="zentangle.png"); ap.add_argument("--seed", type=int, default=5)
args = ap.parse_args()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)
rng = np.random.default_rng(args.seed)

DPI = 300; S = int(3.5 * DPI)                         # 3.5 inch tile at 300 dpi
MARGIN = 45

def smooth_noise(n, amp, corr):
    v = rng.normal(0, 1, n + 4 * corr); k = np.exp(-np.linspace(-2, 2, 4 * corr + 1) ** 2 * 2); k /= k.sum()
    v = np.convolve(v, k, "same")[2 * corr:2 * corr + n]; v -= np.linspace(v[0], v[-1], n)   # pinned ends
    return amp * v / (np.abs(v).max() + 1e-9)

# ---------------- steps 2 and 3: corner dots and a hand-drawn border through them ----------------
dots = np.array([[MARGIN, MARGIN], [S - MARGIN, MARGIN], [S - MARGIN, S - MARGIN], [MARGIN, S - MARGIN]], float)
dots += rng.normal(0, 6, dots.shape)
border = []
for i in range(4):
    a, b = dots[i], dots[(i + 1) % 4]; n = 200
    t = np.linspace(0, 1, n)[:, None]; seg = a + t * (b - a)
    nrm = np.array([-(b - a)[1], (b - a)[0]]) / np.linalg.norm(b - a)
    seg = seg + smooth_noise(n, 0.012 * np.linalg.norm(b - a), 12)[:, None] * nrm - 0.015 * np.linalg.norm(b - a) * np.sin(np.pi * t) * nrm
    border.append(seg[:-1])
border = np.vstack(border)
inside = np.zeros((S, S), np.uint8); cv2.fillPoly(inside, [border.astype(np.int32)], 1); inside = inside > 0

# 7. border passes through the corner dots and wobbles like a hand-drawn line, not a ruler or a scribble
dmin = max(float(np.min(np.linalg.norm(border - d, axis=1))) for d in dots)
side = border[:199]; a, b = dots[0], dots[1]; nrm = np.array([-(b - a)[1], (b - a)[0]]) / np.linalg.norm(b - a)
dev = (side - a) @ nrm; L = np.linalg.norm(b - a)
curv = float(np.abs(np.diff(dev, 2)).max())
check(7, "the border runs through all four corner dots with a gentle hand wobble: off straight by a percent or two, and smooth",
      dmin < 1.5 and 0.005 < np.abs(dev).max() / L < 0.04 and curv < 0.5,
      f"furthest corner dot {dmin:.2f} px from the border; side bows {np.abs(dev).max() / L:.1%} of its length; largest bend step {curv:.2f} px")

# ---------------- step 4: the string ----------------
def side_point(sd, u):
    a, b = dots[sd], dots[(sd + 1) % 4]; p = a + u * (b - a)
    out = p - np.array([S / 2, S / 2]); return p + 40 * out / np.linalg.norm(out)   # start past the border so the string meets it
def make_string(n_curves=4):
    curves, sides = [], []
    for _ in range(n_curves):
        s1, s2 = rng.choice(4, 2, replace=False)
        p0, p3 = side_point(s1, rng.uniform(0.15, 0.85)), side_point(s2, rng.uniform(0.15, 0.85))
        p1, p2 = rng.uniform(MARGIN, S - MARGIN, (2, 2))
        t = np.linspace(0, 1, 300)[:, None]
        curves.append((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3); sides += [s1, s2]
    return curves, sides
# 8. no up or down: the string generator favours no side of the tile
side_counts = np.zeros(4)
for _ in range(300): side_counts += np.bincount(make_string()[1], minlength=4)
chi2 = float(((side_counts - side_counts.mean()) ** 2 / side_counts.mean()).sum())
check(8, "no up or down: strings start and end on all four sides equally, so the tile reads the same turned any way",
      chi2 < 11.3, f"string ends per side over 300 strings: {side_counts.astype(int).tolist()}, chi-square {chi2:.1f} (1% critical value 11.3, 3 dof)")

for _ in range(200):
    curves, _ = make_string(int(rng.integers(2, 5)))
    sm = np.zeros((S, S), np.uint8)
    for c in curves: cv2.polylines(sm, [c.astype(np.int32)], False, 1, 5, cv2.LINE_8)
    string = sm > 0
    n_cc, sec = cv2.connectedComponents((inside & ~string).astype(np.uint8), connectivity=4)
    areas = np.bincount(sec.ravel())[1:]
    keep = np.where(areas > 0.01 * inside.sum())[0] + 1
    if 5 <= len(keep) <= 10: break
check(1, "the string divides the tile into a handful of sections, each big enough to hold a pattern",
      5 <= len(keep) <= 10, f"{len(keep)} sections over 1% of the tile, smallest {areas[keep - 1].min() / inside.sum():.1%}")

# ---------------- greedy colouring: neighbours get different tangles ----------------
TYPES = ["grid", "ribbon", "orbs", "echo", "fans"]
DENS = {"grid": 0.55, "ribbon": 0.2, "orbs": 0.4, "echo": 0.3, "fans": 0.08}   # rough ink share each pattern aims for
masks = {k: sec == k for k in keep}
adj = {k: set() for k in keep}
for k in keep:
    grown = cv2.dilate(masks[k].astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
    for j in keep:
        if j != k and (grown & masks[j]).any(): adj[k].add(j)
order = sorted(keep, key=lambda k: -len(adj[k]))
assign = {}
for k in order:
    used = {assign[j] for j in adj[k] if j in assign}
    free = [t for t in TYPES if t not in used]
    # pick the free pattern whose tone stands furthest from its already-patterned neighbours
    score = [min([abs(DENS[t] - DENS[assign[j]]) for j in adj[k] if j in assign] or [0.0]) + 0.3 * (t not in assign.values()) + 0.01 * rng.random() for t in free]   # contrast, then variety
    assign[k] = free[int(np.argmax(score))]
clash = sum(assign[k] == assign[j] for k in keep for j in adj[k]) // 2
check(2, "no two touching sections share a pattern (greedy graph colouring of the section map)",
      clash == 0, f"{len(keep)} sections, {sum(len(v) for v in adj.values()) // 2} borders between them, {clash} shared patterns")

# ---------------- draw the tangles ----------------
ink = np.zeros((S, S), np.uint8)
def wobbly(p, amp=1.2):
    p = np.asarray(p, float); n = len(p)
    if n < 3: return p
    d = np.gradient(p, axis=0); nn = np.stack([-d[:, 1], d[:, 0]], 1); nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9
    return p + smooth_noise(n, amp, max(2, n // 20))[:, None] * nn
def draw_in(mask, fn):
    layer = np.zeros_like(ink); fn(layer); ink[mask & (layer > 0)] = 255
def bbox(mask):
    ys, xs = np.nonzero(mask); return xs.min(), ys.min(), xs.max(), ys.max()

echo_report = None; orb_report = None
for k in keep:
    m = masks[k]; x0, y0, x1, y1 = bbox(m); t = assign[k]
    m_in = cv2.erode(m.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    if t == "grid":
        ang = rng.uniform(0, np.pi / 2); sp = 26
        def f(layer, ang=ang, sp=sp, x0=x0, y0=y0, x1=x1, y1=y1):
            c, s_ = np.cos(ang), np.sin(ang); R = np.hypot(x1 - x0, y1 - y0); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            for off in np.arange(-R, R, sp):
                for (ux, uy) in ((c, s_), (-s_, c)):
                    p = np.array([[cx + off * -uy + q * ux, cy + off * ux + q * uy] for q in np.linspace(-R, R, 80)])
                    cv2.polylines(layer, [wobbly(p).astype(np.int32)], False, 255, 2, cv2.LINE_AA)
            yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
            u = ((xx - cx) * c + (yy - cy) * s_) // sp; v = (-(xx - cx) * s_ + (yy - cy) * c) // sp
            cell = ((u + v) % 2 == 0) & ((np.abs((xx - cx) * c + (yy - cy) * s_) % sp) > 5) & ((np.abs(-(xx - cx) * s_ + (yy - cy) * c) % sp) > 5)
            layer[y0:y1 + 1, x0:x1 + 1][cell] = 255
        draw_in(m_in, f)
    elif t == "ribbon":
        ang = rng.uniform(0, np.pi)
        def f(layer, ang=ang, x0=x0, y0=y0, x1=x1, y1=y1):
            c, s_ = np.cos(ang), np.sin(ang); R = np.hypot(x1 - x0, y1 - y0); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            for i, off in enumerate(np.arange(-R, R, 34)):
                q = np.linspace(-R, R, 120)
                base = np.stack([cx + off * -s_ + q * c, cy + off * c + q * s_], 1)
                wav = 9 * np.sin(q / 30 + i)[:, None] * np.array([-s_, c])
                cv2.polylines(layer, [wobbly(base + wav).astype(np.int32)], False, 255, 2, cv2.LINE_AA)
                cv2.polylines(layer, [wobbly(base + wav + 12 * np.array([-s_, c])).astype(np.int32)], False, 255, 1, cv2.LINE_AA)
        draw_in(m_in, f)
    elif t == "orbs":
        r = 13; dist_min = 2 * r + 3
        pts = []; active = []
        ys, xs = np.nonzero(m_in)
        if len(xs):
            first = np.array([xs[len(xs) // 2], ys[len(ys) // 2]], float); pts.append(first); active.append(first)
        cellsz = dist_min / np.sqrt(2); grid = {}
        def gk(p): return (int(p[0] // cellsz), int(p[1] // cellsz))
        if pts: grid[gk(pts[0])] = 0
        dt_in = cv2.distanceTransform(m_in.astype(np.uint8), cv2.DIST_L2, 5)
        valid_sites = np.argwhere(dt_in >= r)[:, ::-1].astype(float)
        while True:
          while active:
              i = int(rng.integers(len(active))); base = active[i]; placed = False
              for _ in range(30):
                  a_ = rng.uniform(0, 2 * np.pi); rr = rng.uniform(dist_min, 2 * dist_min)
                  p = base + rr * np.array([np.cos(a_), np.sin(a_)])
                  xi, yi = int(p[0]), int(p[1])
                  if not (0 <= xi < S and 0 <= yi < S) or dt_in[yi, xi] < r: continue
                  g = gk(p); ok = True
                  for dx_ in (-2, -1, 0, 1, 2):
                      for dy_ in (-2, -1, 0, 1, 2):
                          j = grid.get((g[0] + dx_, g[1] + dy_))
                          if j is not None and np.linalg.norm(pts[j] - p) < dist_min: ok = False
                  if ok:
                      grid[g] = len(pts); pts.append(p); active.append(p); placed = True; break
              if not placed: active.pop(i)
          # reseed any part of the section the growth never reached (thin necks can cut it off)
          if not pts or len(valid_sites) == 0: break
          Pn = np.array(pts); sub = valid_sites[::7]
          near = np.min(np.linalg.norm(sub[:, None, :] - Pn[None], axis=2), axis=1)
          if near.max() <= 2 * dist_min: break
          p = sub[int(np.argmax(near))]; grid[gk(p)] = len(pts); pts.append(p); active.append(p)
        P = np.array(pts)
        def f(layer, P=P, r=r):
            for p in P:
                cv2.circle(layer, (int(p[0]), int(p[1])), r, 255, -1, cv2.LINE_AA)
                cv2.circle(layer, (int(p[0] - r / 3), int(p[1] - r / 3)), r // 3, 0, -1, cv2.LINE_AA)   # highlight left white
        draw_in(m, f)
        if len(P) > 3 and orb_report is None:
            from itertools import combinations
            dmin_o = min(np.linalg.norm(a - b) for a, b in combinations(P, 2)) if len(P) < 400 else None
            # maximal: every valid centre site lies within 2*dist_min of a placed orb (Bridson's guarantee)
            valid = np.argwhere(dt_in >= r)[:, ::-1].astype(float)
            sub = valid[rng.choice(len(valid), min(3000, len(valid)), replace=False)]
            near = np.min(np.linalg.norm(sub[:, None, :] - P[None], axis=2), axis=1)
            orb_report = (len(P), dmin_o, float(near.max()), dist_min)
    elif t == "echo":
        dt = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5); sp = 16
        lines = []
        def f(layer, dt=dt, sp=sp):
            for lev in np.arange(sp, dt.max(), sp):
                cs, _ = cv2.findContours((dt > lev).astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
                ring = []
                for c in cs:
                    if len(c) > 20:
                        cv2.polylines(layer, [wobbly(c[:, 0, :], 0.6).astype(np.int32)], True, 255, 2, cv2.LINE_AA); ring.append(c[:, 0, :])
                lines.append(ring)
        draw_in(m, f)
        if echo_report is None and len(lines) >= 3:
            # spacing between successive echo lines, measured with a distance transform of the outer line
            gaps = []
            for a_, b_ in zip(lines[:-1], lines[1:]):
                canvas = np.ones((S, S), np.uint8)
                for c in a_: cv2.polylines(canvas, [c.astype(np.int32)], True, 0, 1)
                dd = cv2.distanceTransform(canvas, cv2.DIST_L2, 5)
                for c in b_: gaps.extend(dd[c[:, 1], c[:, 0]].tolist())
            gaps = np.array(gaps)
            # the naive alternative: scaled copies of the outline about its centroid
            cs0, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            c0 = max(cs0, key=len)[:, 0, :].astype(float); ctr = c0.mean(0)
            sc = [ctr + (c0 - ctr) * f_ for f_ in (1.0, 0.8, 0.6)]
            canvas = np.ones((S, S), np.uint8); cv2.polylines(canvas, [sc[0].astype(np.int32)], True, 0, 1)
            dd = cv2.distanceTransform(canvas, cv2.DIST_L2, 5); q = np.clip(sc[1].astype(int), 0, S - 1)
            sgaps = dd[q[:, 1], q[:, 0]]
            echo_report = (float(np.median(gaps)), float(gaps.std() / gaps.mean()), float(sgaps.std() / sgaps.mean()), sp)
    else:  # fans
        ys, xs = np.nonzero(m_in); j = int(rng.integers(len(xs))); hub = np.array([xs[j], ys[j]], float)
        def f(layer, hub=hub, x0=x0, y0=y0, x1=x1, y1=y1):
            R = 2 * np.hypot(x1 - x0, y1 - y0)
            for a_ in np.linspace(0, 2 * np.pi, 22, endpoint=False):
                p = np.array([hub + q * np.array([np.cos(a_), np.sin(a_)]) for q in np.linspace(8, R, 100)])
                cv2.polylines(layer, [wobbly(p).astype(np.int32)], False, 255, 2, cv2.LINE_AA)
            cv2.circle(layer, (int(hub[0]), int(hub[1])), 8, 255, -1, cv2.LINE_AA)
        draw_in(m_in, f)

# the offset-vs-scaling comparison on a fixed concave shape (a crescent), where the difference matters
cres = np.zeros((400, 400), np.uint8); cv2.circle(cres, (200, 200), 170, 1, -1); cv2.circle(cres, (270, 200), 130, 0, -1)
def spacing_cv(lines):
    out = []
    for a_, b_ in zip(lines[:-1], lines[1:]):
        canvas = np.ones(cres.shape, np.uint8); cv2.polylines(canvas, [a_.astype(np.int32)], True, 0, 1)
        dd = cv2.distanceTransform(canvas, cv2.DIST_L2, 5); q = np.clip(b_.astype(int), 0, 399); out.extend(dd[q[:, 1], q[:, 0]].tolist())
    out = np.array(out); return float(out.std() / out.mean())
dtc = cv2.distanceTransform(cres, cv2.DIST_L2, 5)
off_lines = [max(cv2.findContours((dtc > lev).astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0], key=len)[:, 0, :].astype(float) for lev in (0.5, 10, 20)]
c0 = off_lines[0]; ctr = c0.mean(0)
area_scale = [1.0, 0.85, 0.7]
sc_lines = [ctr + (c0 - ctr) * f_ for f_ in area_scale]
cv_off_c, cv_sc_c = spacing_cv(off_lines), spacing_cv(sc_lines)
if echo_report:
    med, cv_off, _, sp = echo_report
    check(3, "echo lines are true offsets, so their spacing stays even round concave corners; scaled copies of the outline bunch up and cross",
          abs(med - sp) < 2.5 and cv_off < 0.25 and cv_sc_c > 3 * cv_off_c,
          f"on the tile: spacing median {med:.1f} px for {sp} px asked, variation {cv_off:.2f}; on a crescent: variation {cv_off_c:.2f} as offsets vs {cv_sc_c:.2f} as scaled copies")
else:
    check(3, "echo lines are true offsets", False, "no echo section on this tile")
if orb_report:
    n_o, dmo, far, dm = orb_report
    check(4, "orbs are Poisson-disk packed: none closer than the minimum gap, and no room left for another (every free site within 2x the gap, pockets cut off by thin necks reseeded)",
          (dmo is None or dmo >= dm - 1e-6) and far <= 2 * dm,
          f"{n_o} orbs; closest pair {dmo if dmo is None else round(dmo, 1)} px vs minimum {dm} px; furthest free site {far:.1f} px from an orb (bound {2 * dm} px)")
else:
    check(4, "orbs are Poisson-disk packed", False, "no orb section on this tile")

# ---------------- step 6: graphite shading along the string ----------------
ds = cv2.distanceTransform((~string).astype(np.uint8), cv2.DIST_L2, 5)
SHADE_W = 28.0
graphite = np.clip(1 - ds / SHADE_W, 0, 1) ** 1.5 * inside
graphite = cv2.GaussianBlur(graphite.astype(np.float32), (0, 0), 4)            # the tortillon
band = inside & ~string & (ds < SHADE_W)
rk = lambda v: np.argsort(np.argsort(v)).astype(float)
c5 = float(np.corrcoef(rk(graphite[band]), rk(ds[band]))[0, 1])
check(5, "graphite shading is darkest against the string and blends away within a few millimetres",
      c5 < -0.9 and graphite[inside & (ds > SHADE_W + 15)].max() < 0.02,
      f"darkness vs distance rank correlation {c5:.2f}; shade width {SHADE_W / DPI * 25.4:.1f} mm; darkness beyond it {graphite[inside & (ds > SHADE_W + 15)].max():.3f}")

# 6. sections differ in tone, so the tile reads as a patchwork
dens = {k: float(ink[masks[k]].mean() / 255) for k in keep}
pairs = [(k, j) for k in keep for j in adj[k] if k < j]
diffs = [abs(dens[k] - dens[j]) for k, j in pairs]
check(6, "touching sections differ in ink density, so the tile reads as a patchwork of light and dark",
      np.mean(diffs) > 0.08, f"ink density per section {', '.join(f'{assign[k]} {dens[k]:.2f}' for k in keep)}; mean difference across borders {np.mean(diffs):.2f}")

# ---------------- compose ----------------
paper = np.ones((S, S, 3)) * np.array([0.97, 0.95, 0.90])
paper -= 0.03 * cv2.GaussianBlur(rng.random((S, S)).astype(np.float32), (0, 0), 2)[..., None]
img = paper * (1 - 0.45 * graphite[..., None])
pencil = np.zeros((S, S), np.uint8)
cv2.polylines(pencil, [border.astype(np.int32)], True, 255, 2, cv2.LINE_AA)
for c in curves: cv2.polylines(pencil, [c.astype(np.int32)], False, 255, 2, cv2.LINE_AA)
pencil[~(cv2.dilate(inside.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)] = 0   # string ends trimmed at the border
for d in dots: cv2.circle(pencil, (int(d[0]), int(d[1])), 5, 255, -1, cv2.LINE_AA)
img = img * (1 - 0.35 * (pencil[..., None] / 255.0))
img = img * (1 - 0.92 * (ink[..., None] / 255.0))
sig = np.zeros((S, S), np.uint8)
cv2.putText(sig, "CC", (S - 120, S - 70), cv2.FONT_HERSHEY_SCRIPT_SIMPLEX, 1.4, 255, 2, cv2.LINE_AA)
img = img * (1 - 0.9 * (sig[..., None] / 255.0))   # step 7: initials
img = np.clip(img, 0, 1)

fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor="#e8e4dc")
ax = fig.add_axes([0.01, 0.03, 0.52, 0.92]); ax.imshow(img); ax.set_title("3.5 in tile at 300 dpi: dots, border, string, five patterns, graphite", fontsize=8); ax.axis("off")
steps = np.ones((S, S, 3)) * np.array([0.97, 0.95, 0.90]); steps *= (1 - 0.6 * (pencil[..., None] / 255.0))
ax = fig.add_axes([0.55, 0.52, 0.21, 0.42]); ax.imshow(steps); ax.set_title("pencil: corner dots, border, string", fontsize=8); ax.axis("off")
secimg = np.ones((S, S, 3)); cols = plt.cm.Set2(np.linspace(0, 1, len(TYPES)))[:, :3]
for k in keep: secimg[masks[k]] = cols[TYPES.index(assign[k])]
ax = fig.add_axes([0.77, 0.52, 0.21, 0.42]); ax.imshow(secimg); ax.set_title("sections coloured by pattern (no neighbours alike)", fontsize=8); ax.axis("off")
for k in keep:
    ys, xs = np.nonzero(masks[k]); ax.text(xs.mean(), ys.mean(), assign[k], fontsize=6, ha="center", va="center")
ax = fig.add_axes([0.58, 0.08, 0.17, 0.34]); ax.bar(range(4), side_counts, color="#555"); ax.set_xticks(range(4)); ax.set_xticklabels(["top", "right", "bottom", "left"], fontsize=6)
ax.set_title("string ends per side (no up or down)", fontsize=8); ax.tick_params(labelsize=6)
ax = fig.add_axes([0.80, 0.08, 0.17, 0.34]); dd_ = np.linspace(0, 60, 61); ax.plot(dd_ / DPI * 25.4, np.clip(1 - dd_ / SHADE_W, 0, 1) ** 1.5, color="#444")
ax.set_xlabel("mm from the string", fontsize=7); ax.set_ylabel("graphite", fontsize=7); ax.tick_params(labelsize=6); ax.set_title("shading falloff", fontsize=8)
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
check(9, "render is not blank", float(pix.std()) > 15, f"pixel std {pix.std():.1f}")
el = time.time() - T0
check(10, "runs in reasonable time", el < 300, f"{el:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
