"""Needlepoint: tent-stitch variants on canvas mesh (half cross, continental, basketweave), canvas distortion,
yarn use, Bargello flame stitch, and charting a picture for Berlin-wool-style work.

Source read: Wikipedia, Needlepoint (canvas sized by threads per inch from 5 to 24, popular 10, 12, 14, 18, 24;
silk gauze 32 to 48 for petit point; Penelope canvas as 10/20 with paired threads that can be split; tent stitch
as continental, half cross and basketweave, basketweave using the most wool but not distorting the mesh and
wearing best; upright cross, Gobelin, Bargello with Old Florentine and Hungarian stitches; charts with a symbol
per intersection; Berlin wool work in the mid 19th century from hand-coloured charts).

Our models (not the source's): stitch paths on the canvas grid, front and back, for each tent variant; yarn per
stitch from those paths; canvas as a spring lattice loaded by stitch tension to see how far it shears; back
coverage by rasterising the back stitches; Bargello as vertical stitches over four threads stepping along a
curve; charting a picture by k-means on colour at a given mesh.
Run: python needlepoint.py --out needlepoint.png
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="needlepoint.png"); args = ap.parse_args()
FAILS = []
NCHECK = 8
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)
rng = np.random.default_rng(4)

# ---------------- tent stitch paths on a unit canvas grid (x right, y down) ----------------
def tent_paths(variant, n=8):
    """List of (front segment, back segment) for an n x n patch; front always lower-left to upper-right of a cell."""
    out = []
    if variant == "half_cross":                    # rows worked left to right, short vertical on the back
        for y in range(n):
            for x in range(n):
                f = ((x, y + 1), (x + 1, y)); b = ((x + 1, y), (x + 1, y + 1)); out.append((f, b))
    elif variant == "continental":                 # rows worked right to left, long slant on the back
        for y in range(n):
            for x in range(n - 1, -1, -1):
                f = ((x, y + 1), (x + 1, y)); b = ((x + 1, y), (x - 1, y + 1)); out.append((f, b))
    else:                                          # basketweave: diagonal rows, back runs straight down or across
        for s in range(2 * n - 1):
            cells = [(x, s - x) for x in range(n) if 0 <= s - x < n]
            down = s % 2 == 0
            cells = sorted(cells, key=lambda c: c[1]) if down else sorted(cells, key=lambda c: -c[1])
            for (x, y) in cells:
                f = ((x, y + 1), (x + 1, y))
                b = ((x + 1, y), (x + 1, y + 2)) if down else ((x + 1, y), (x - 1, y))
                out.append((f, b))
    return out
L = lambda s: float(np.hypot(s[1][0] - s[0][0], s[1][1] - s[0][1]))
use = {v: np.mean([L(f) + L(b) for f, b in tent_paths(v)]) for v in ("half_cross", "continental", "basketweave")}

# 1. yarn per stitch
check(1, "half cross uses least yarn because its back is a short vertical; continental and basketweave pad the back and use roughly 40 to 50% more",
      use["half_cross"] < use["basketweave"] and use["half_cross"] < use["continental"] and 1.3 < use["basketweave"] / use["half_cross"] < 1.6,
      f"canvas-thread lengths per stitch: half cross {use['half_cross']:.2f}, basketweave {use['basketweave']:.2f}, continental {use['continental']:.2f} "
      f"(the source says basketweave uses the most; by our path geometry continental is {use['continental'] / use['basketweave'] - 1:+.0%}, a difference this model can't settle)")

# 2. back coverage
def back_cover(variant, n=12, px=12, width=0.45):
    img = np.zeros((n * px + px, n * px + px), np.uint8)
    for f, b in tent_paths(variant, n):
        p0 = (int((b[0][0] + 0.5) * px), int((b[0][1] + 0.5) * px)); p1 = (int((b[1][0] + 0.5) * px), int((b[1][1] + 0.5) * px))
        cv2.line(img, p0, p1, 255, max(1, int(width * px)))
    inner = img[2 * px:(n - 1) * px, 2 * px:(n - 1) * px]; return float((inner > 0).mean()), img
cov = {v: back_cover(v)[0] for v in use}
check(2, "continental and basketweave cover most of the back with yarn (padding that wears well); half cross leaves much of it bare",
      cov["half_cross"] < 0.6 and cov["continental"] > 0.85 and cov["basketweave"] > 0.75,
      ", ".join(f"{v.replace('_', ' ')} {c:.0%}" for v, c in cov.items()) + " of the back covered (yarn 0.45 of a mesh wide, ours)")

# ---------------- 3. canvas distortion: spring lattice loaded by stitch tension ----------------
def shear_angle(variant, n=10, T=0.02, k_thread=40.0, k_diag=1.0):
    nn = n + 3; idx = lambda x, y: (y * nn + x)
    N = nn * nn; K = np.zeros((2 * N, 2 * N)); F = np.zeros(2 * N)
    def spring(a, b, k):
        (xa, ya), (xb, yb) = a, b; d = np.array([xb - xa, yb - ya], float); ln = np.linalg.norm(d); e = d / ln
        ia, ib = idx(*a), idx(*b); kk = k * np.outer(e, e)
        for (i, j, s) in ((ia, ia, 1), (ib, ib, 1), (ia, ib, -1), (ib, ia, -1)):
            K[2 * i:2 * i + 2, 2 * j:2 * j + 2] += s * kk
    for y in range(nn):
        for x in range(nn):
            if x + 1 < nn: spring((x, y), (x + 1, y), k_thread)
            if y + 1 < nn: spring((x, y), (x, y + 1), k_thread)
            if x + 1 < nn and y + 1 < nn: spring((x, y), (x + 1, y + 1), k_diag); spring((x + 1, y), (x, y + 1), k_diag)
    for f, b in tent_paths(variant, n):
        for seg in (f, b):
            (xa, ya), (xb, yb) = [(p[0] + 1, p[1] + 1) for p in seg]
            if not (0 <= xa < nn and 0 <= xb < nn and 0 <= ya < nn and 0 <= yb < nn): continue
            d = np.array([xb - xa, yb - ya], float); e = d / np.linalg.norm(d)
            F[2 * idx(xa, ya):2 * idx(xa, ya) + 2] += T * e; F[2 * idx(xb, yb):2 * idx(xb, yb) + 2] -= T * e   # stitch pulls its ends together
    # remove rigid motion: pin node 0 fully and node 1 in y
    fix = [0, 1, 3]; free = [i for i in range(2 * N) if i not in fix]
    u = np.zeros(2 * N); u[free] = np.linalg.solve(K[np.ix_(free, free)] + 1e-9 * np.eye(len(free)), F[free])
    P = np.array([[x, y] for y in range(nn) for x in range(nn)], float) + u.reshape(-1, 2)
    a, b, c = P[idx(2, 2)], P[idx(n, 2)], P[idx(2, n)]
    ang = np.degrees(np.arccos(np.dot(b - a, c - a) / np.linalg.norm(b - a) / np.linalg.norm(c - a)))
    return abs(90 - ang), P.reshape(nn, nn, 2)
sh = {v: shear_angle(v)[0] for v in use}
check(3, "continental pulls front and back on the same slant, so the canvas skews into a parallelogram; basketweave's straight backs balance it far better",
      sh["continental"] > 1.8 * sh["basketweave"],
      ", ".join(f"{v.replace('_', ' ')} {s:.2f} deg" for v, s in sh.items()) + " of skew in a 10 x 10 patch (our thread and stitch stiffness)")

# 4. basketweave order: every stitch once, diagonal rows alternate down and up, back runs two threads straight
bw = tent_paths("basketweave", 10)
cells = [(min(f[0][0], f[1][0]), min(f[0][1], f[1][1])) for f, _ in bw]
backs = [L(b) for _, b in bw]
check(4, "basketweave works diagonal rows, alternately down and up, so the back is a woven 'basket' of straight two-thread stitches",
      len(set(cells)) == 100 and len(cells) == 100 and all(abs(x - 2) < 1e-9 for x in backs),
      f"{len(cells)} stitches, {len(set(cells))} distinct cells; back stitch lengths {sorted(set(round(x, 3) for x in backs))}")

# ---------------- 5. Bargello flame stitch ----------------
BW, BH, STEP, OVER = 96, 48, 2, 4
curve = (STEP * np.round(4 * np.abs(((np.arange(BW) / 12) % 2) - 1))).astype(int)   # zigzag peaks, steps of 2 threads
flame = -np.ones((BH, BW), int)
cols = [0, 1, 2, 3, 4, 3, 2, 1]
for x in range(BW):
    y = -OVER + curve[x] % OVER - 2 * OVER; band = 0
    while y < BH:
        y0, y1 = max(0, y), min(BH, y + OVER)
        if y1 > y0: flame[y0:y1, x] = cols[(band + (curve[x] // OVER)) % len(cols)]
        y += OVER; band += 1
check(5, "Bargello: upright stitches over four threads, each column shifted by two along a zigzag, tile the canvas with no gaps into flame rows",
      (flame >= 0).all() and np.all(np.abs(np.diff(curve)) % STEP == 0),
      f"{BW} x {BH} threads covered, steps between neighbouring columns {sorted(set(np.abs(np.diff(curve)).tolist()))} threads")

# ---------------- 6. charting a picture at different mesh counts ----------------
H0 = W0 = 360
yy, xx = np.mgrid[0:H0, 0:W0] / H0
r = np.hypot(xx - 0.5, yy - 0.45); th = np.arctan2(yy - 0.45, xx - 0.5)
pic = np.ones((H0, W0, 3)) * np.array([0.12, 0.16, 0.22])
petal = r < 0.22 + 0.07 * np.cos(5 * th)
pic[petal] = np.stack([0.75 + 0.2 * (1 - r[petal] / 0.3), 0.15 + 0.3 * (1 - r[petal] / 0.3), 0.25 + 0.1 * np.cos(th[petal])], -1)
pic[r < 0.06] = (0.95, 0.80, 0.25)
leaf = (np.abs(yy - 0.8 + 0.25 * (xx - 0.5) ** 2 * 4) < 0.03) & (np.abs(xx - 0.5) < 0.35)
pic[leaf] = (0.25, 0.55, 0.30)
pic = np.clip(pic, 0, 1)
def kmeans(X, k, it=25):
    C = X[rng.choice(len(X), k, replace=False)]
    for _ in range(it):
        lab = np.argmin(((X[:, None] - C[None]) ** 2).sum(-1), 1)
        C = np.array([X[lab == j].mean(0) if (lab == j).any() else C[j] for j in range(k)])
    return C, lab
INCH = 4.0                                                  # a 4 inch square design
errs = {}; charts = {}
for mesh in (5, 10, 14, 18):
    n = int(INCH * mesh); small = cv2.resize(pic, (n, n), interpolation=cv2.INTER_AREA)
    C, lab = kmeans(small.reshape(-1, 3), 8)
    chart = C[lab].reshape(n, n, 3); charts[mesh] = chart
    back = cv2.resize(chart, (W0, H0), interpolation=cv2.INTER_NEAREST)
    errs[mesh] = float(np.abs(back - pic).mean())
check(6, "a finer mesh charts the same picture with more stitches and less error, which is why petit point uses fine canvas",
      all(errs[a] > errs[b] for a, b in [(5, 10), (10, 14), (14, 18)]),
      ", ".join(f"{m} mesh: {int(INCH * m) ** 2} stitches, error {e:.3f}" for m, e in errs.items()))

# 7. Penelope canvas: splitting a 10/20 pair gives four petit-point stitches per gros-point stitch, sharpening detail
detail = np.abs(r - (0.22 + 0.07 * np.cos(5 * th))) < 0.02     # the petal outline, where resolution shows
def region_err(mesh, k=8):
    n = int(INCH * mesh); small = cv2.resize(pic, (n, n), interpolation=cv2.INTER_AREA)
    C, lab = kmeans(small.reshape(-1, 3), k); back = cv2.resize(C[lab].reshape(n, n, 3), (W0, H0), interpolation=cv2.INTER_NEAREST)
    return float(np.abs(back - pic)[detail].mean())
e10, e20 = region_err(10), region_err(20)
n10 = int(INCH * 10); det10 = cv2.resize(detail.astype(np.uint8), (n10, n10), interpolation=cv2.INTER_NEAREST) > 0
st_gros = n10 * n10; st_mixed = st_gros + 3 * int(det10.sum())
check(7, "Penelope 10/20 canvas lets a detail be split into petit point: four stitches where one was, and the petal outlines come out sharper",
      e20 < 0.8 * e10, f"error along the petal outline {e10:.3f} at 10 mesh vs {e20:.3f} at 20; whole design {st_gros} stitches, {st_mixed} with the outline ({int(det10.sum())} cells) split")

# ---------------- render ----------------
def stitched(chart, px=8):
    n = chart.shape[0]; img = np.ones((n * px, n * px, 3)) * 0.85
    for y in range(n):
        for x in range(n):
            c = chart[y, x]; p0 = (x * px + 1, (y + 1) * px - 1); p1 = ((x + 1) * px - 1, y * px + 1)
            cv2.line(img, p0, p1, tuple(float(v) * 0.7 for v in c), px // 2 + 2, cv2.LINE_AA)
            cv2.line(img, p0, p1, tuple(float(v) for v in c), px // 2, cv2.LINE_AA)
    return np.clip(img, 0, 1)
st14 = stitched(charts[14])
pal = np.array([[0.55, 0.12, 0.18], [0.80, 0.30, 0.25], [0.95, 0.65, 0.35], [0.98, 0.88, 0.60], [0.95, 0.95, 0.88]])
bimg = np.ones((BH * 6, BW * 6, 3))
for x in range(BW):
    for y in range(BH):
        bimg[y * 6:(y + 1) * 6, x * 6 + 1:(x + 1) * 6 - 1] = pal[flame[y, x]] * (0.85 + 0.15 * np.sin(np.pi * ((y % OVER) + 0.5) / OVER))
fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor="#ece8e0")
ax = fig.add_axes([0.01, 0.30, 0.34, 0.64]); ax.imshow(st14); ax.set_title("tent stitch at 14 mesh, 4 in square, 8 wool colours", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.37, 0.58, 0.28, 0.36]); ax.imshow(bimg); ax.set_title("Bargello flame: upright stitches over 4, stepping by 2", fontsize=8); ax.axis("off")
for i, v in enumerate(("half_cross", "continental", "basketweave")):
    ax = fig.add_axes([0.37 + i * 0.105, 0.30, 0.095, 0.22]); ax.imshow(back_cover(v, 8, 14)[1], cmap="copper"); ax.set_title(f"back: {v.replace('_', ' ')}", fontsize=7); ax.axis("off")
ax = fig.add_axes([0.70, 0.58, 0.28, 0.36])
for v, col in (("continental", "#a03020"), ("basketweave", "#2a6a50")):
    _, Pg = shear_angle(v, 10); g0 = np.stack(np.meshgrid(np.arange(Pg.shape[1]), np.arange(Pg.shape[0])), -1).astype(float)
    Pg = g0 + 8 * (Pg - g0 - (Pg - g0).mean((0, 1)))       # displacements drawn 8x
    for yy_ in range(Pg.shape[0]): ax.plot(Pg[yy_, :, 0], Pg[yy_, :, 1], color=col, lw=0.6)
    for xx_ in range(Pg.shape[1]): ax.plot(Pg[:, xx_, 0], Pg[:, xx_, 1], color=col, lw=0.6)
ax.set_aspect("equal"); ax.invert_yaxis(); ax.set_title("canvas skew, drawn 8x: continental red, basketweave green", fontsize=8); ax.tick_params(labelsize=6)
ax = fig.add_axes([0.06, 0.07, 0.25, 0.18]); ax.bar([v.replace("_", "\n") for v in use], list(use.values()), color=["#bbb", "#a03020", "#2a6a50"])
ax.set_ylabel("thread lengths / stitch", fontsize=7); ax.tick_params(labelsize=6); ax.set_title("yarn per stitch", fontsize=8)
ax = fig.add_axes([0.72, 0.08, 0.25, 0.36]); ms = list(errs); ax.plot(ms, [errs[m] for m in ms], "o-", color="#a03020")
ax.set_xlabel("canvas mesh (threads per inch)", fontsize=7); ax.set_ylabel("chart error", fontsize=7); ax.tick_params(labelsize=6); ax.set_title("charting the flower", fontsize=8)
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
el = time.time() - T0
check(8, "render is not blank and runs in reasonable time", float(pix.std()) > 15 and el < 300, f"pixel std {pix.std():.1f}, {el:.0f} s")
print(f"{NCHECK - len(FAILS)}/{NCHECK} checks passed")
sys.exit(1 if FAILS else 0)
