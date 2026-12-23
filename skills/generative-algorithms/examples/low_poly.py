"""Low-poly pictures: triangulate an image and paint each triangle.

Delaunay triangulation by incremental Bowyer-Watson (remove every triangle whose circumcircle holds the new point,
re-fan the hole). Where the points go decides everything:
  greedy  - Garland & Heckbert's greedy insertion: start from the four corners, keep for each triangle the pixel
            the triangle's linear colour ramp gets most wrong, and always insert the worst pixel of all (a heap);
  edges   - Laske & Ziegelmeier: Sobel gradient magnitude, keep pixels above a threshold, subsample them evenly;
  random / grid - baselines.
Paint each triangle flat (mean colour of its pixels: the low-poly look) or with the linear ramp between its corner
colours (what greedy insertion optimises).

Own numpy code. python3 low_poly.py --out low_poly.png   (render + 10 checks, exit 1 on failure)
"""
import argparse, heapq, os, sys, time
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))


class Mesh:
    def __init__(self, W, H, cap=20000):
        self.P = np.zeros((cap, 2)); self.n = 0
        self.T = np.zeros((8 * cap + 16, 3), int); self.C = np.zeros((8 * cap + 16, 3)); self.alive = np.zeros(8 * cap + 16, bool)
        self.m = 0
        for x, y in ((0, 0), (W - 1, 0), (W - 1, H - 1), (0, H - 1)):
            self.P[self.n] = (x, y); self.n += 1
        self._add(0, 1, 2); self._add(0, 2, 3)

    def _add(self, a, b, c):
        (ax, ay), (bx, by), (cx, cy) = self.P[a], self.P[b], self.P[c]
        d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
        ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
        uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
        self.T[self.m] = (a, b, c); self.C[self.m] = (ux, uy, (ax - ux) ** 2 + (ay - uy) ** 2); self.alive[self.m] = True
        self.m += 1
        return self.m - 1

    def insert(self, x, y):
        """Bowyer-Watson. Returns (new point index, ids of the new triangles)."""
        p = self.n; self.P[p] = (x, y); self.n += 1
        idx = np.nonzero(self.alive[:self.m])[0]
        C = self.C[idx]
        bad = idx[(C[:, 0] - x) ** 2 + (C[:, 1] - y) ** 2 < C[:, 2] * (1 - 1e-12)]
        edges = {}
        for t in bad:
            a, b, c = self.T[t]
            for e in ((a, b), (b, c), (c, a)):
                k = (min(e), max(e))
                edges[k] = None if k in edges else e
            self.alive[t] = False
        new = [self._add(e[0], e[1], p) for e in edges.values() if e is not None]
        return p, new

    def tris(self):
        return self.T[:self.m][self.alive[:self.m]]


def raster(P, tri, W, H, pad=0):
    """Pixels (integer centres) inside or on triangle tri, with barycentric weights."""
    a, b, c = P[tri]
    x0, x1 = int(np.floor(min(a[0], b[0], c[0]))), int(np.ceil(max(a[0], b[0], c[0])))
    y0, y1 = int(np.floor(min(a[1], b[1], c[1]))), int(np.ceil(max(a[1], b[1], c[1])))
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W - 1), min(y1, H - 1)
    ys, xs = np.mgrid[y0:y1 + 1, x0:x1 + 1]
    xs, ys = xs.ravel().astype(float), ys.ravel().astype(float)
    det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
    l1 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / det
    l2 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / det
    l3 = 1 - l1 - l2
    m = (l1 >= -1e-9) & (l2 >= -1e-9) & (l3 >= -1e-9)
    return xs[m].astype(int), ys[m].astype(int), np.stack([l1[m], l2[m], l3[m]], 1)


def greedy(img, npts):
    """Garland-Heckbert greedy insertion with a heap of one candidate per triangle; returns mesh and L-inf history."""
    H, W, _ = img.shape
    M = Mesh(W, H, npts + 8)
    heap, hist = [], []

    def cand(t):
        tri = M.T[t]
        xs, ys, L = raster(M.P, tri, W, H)
        V = img[M.P[tri, 1].astype(int), M.P[tri, 0].astype(int)]
        err = ((img[ys, xs] - L @ V) ** 2).sum(1)
        ok = (xs > 0) & (xs < W - 1) & (ys > 0) & (ys < H - 1)   # never insert on the border (it is the hull)
        if not ok.any():
            return
        e = np.where(ok, err, -1); k = int(np.argmax(e))
        if e[k] > 1e-12:
            heapq.heappush(heap, (-e[k], t, xs[k], ys[k]))

    for t in range(M.m):
        cand(t)
    while M.n < npts + 4 and heap:
        e, t, x, y = heapq.heappop(heap)
        if not M.alive[t]:
            continue
        hist.append(-e)
        _, new = M.insert(float(x), float(y))
        for t2 in new:
            cand(t2)
    return M, hist


def build(points, W, H):
    M = Mesh(W, H, len(points) + 8)
    for x, y in points:
        M.insert(float(x), float(y))
    return M


def paint(img, M, mode):
    H, W, _ = img.shape
    out = np.zeros_like(img); seen = np.zeros((H, W), bool); owner = -np.ones((H, W), int)
    for k, tri in enumerate(M.tris()):
        xs, ys, L = raster(M.P, tri, W, H)
        f = ~seen[ys, xs]; xs, ys, L = xs[f], ys[f], L[f]
        if not len(xs):
            continue
        if mode == "flat":
            out[ys, xs] = img[ys, xs].mean(0)
        else:
            V = img[M.P[tri, 1].astype(int), M.P[tri, 0].astype(int)]
            out[ys, xs] = L @ V
        seen[ys, xs] = True; owner[ys, xs] = k
    return out, owner


def cross2(u, v):
    return u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]


def rmse(a, b):
    return float(np.sqrt(((a - b) ** 2).mean()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="low_poly.png")
    ap.add_argument("--image", default=os.path.join(HERE, "..", "..", "..", "gallery", "threejs", "progressive-accumulation.png"))
    ap.add_argument("--seed", type=int, default=2)
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(k, name, ok, msg):
        print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
        if not ok:
            fails.append(k)

    rng = np.random.default_rng(a.seed)

    # 1 + 2 Delaunay: empty circumcircles and the triangle count 2n - h - 2
    W0, H0 = 200, 150
    pts = np.column_stack([rng.uniform(1, W0 - 2, 300), rng.uniform(1, H0 - 2, 300)])
    M = build(pts, W0, H0)
    T = M.tris(); P = M.P[:M.n]
    C = M.C[:M.m][M.alive[:M.m]]
    d2 = (P[None, :, 0] - C[:, None, 0]) ** 2 + (P[None, :, 1] - C[:, None, 1]) ** 2
    inside = d2 < C[:, None, 2] * (1 - 1e-9)
    check(1, "empty circumcircles", not inside.any(), f"{len(T)} triangles over {M.n} points: {int(inside.sum())} points strictly inside any circumcircle")
    area = 0.5 * np.abs(cross2(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])).sum()
    check(2, "count and area", len(T) == 2 * M.n - 4 - 2 and abs(area - (W0 - 1) * (H0 - 1)) < 1e-6,
          f"triangles {len(T)} = 2n - h - 2 = {2 * M.n - 6} (h = 4 corners); areas sum to {area:.6f} = {(W0 - 1) * (H0 - 1)}")

    # 3 a plane is reproduced exactly by the four corners; a pyramid needs only its ridge points
    yy, xx = np.mgrid[0:H0, 0:W0].astype(float)
    plane = np.stack([0.2 + xx / W0 * 0.5, 0.1 + yy / H0 * 0.6, 0.5 + 0.2 * (xx - yy) / W0], -1)
    Mp, hp = greedy(plane, 50)
    pyr = 1 - np.maximum(np.abs(xx - 100) / 100, np.abs(yy - 75) / 75); pyr = np.repeat(pyr[..., None], 3, -1)
    My, hy = greedy(pyr, 200)
    lin_y, _ = paint(pyr, My, "linear")
    check(3, "exact cases", Mp.n == 4 and My.n <= 20 and rmse(lin_y, pyr) < 0.002,
          f"linear ramp image: {Mp.n} vertices, nothing to insert; pyramid: {My.n} vertices, RMSE {rmse(lin_y, pyr):.4f} "
          f"(its ridges miss the pixel-centre corners by a pixel, so a few extra points go in)")

    # load the picture
    img = np.asarray(Image.open(a.image).convert("RGB").resize((200, 150), Image.LANCZOS)).astype(float) / 255
    H, W, _ = img.shape
    N = 400
    t1 = time.time()
    G, hist = greedy(img, N)
    tg = time.time() - t1

    # 4 every pixel painted once; flat colour = mean of the triangle's pixels
    flat, owner = paint(img, G, "flat")
    nt = len(G.tris()); cnt = np.bincount(owner.ravel(), minlength=nt)
    means = np.stack([np.bincount(owner.ravel(), weights=img[..., c].ravel(), minlength=nt) for c in range(3)], 1) / np.maximum(cnt, 1)[:, None]
    dev = np.abs(flat - means[owner]).max()
    check(4, "coverage and means", (owner >= 0).all() and dev < 1e-12,
          f"all {W * H} pixels painted exactly once by {nt} triangles ({int((cnt == 0).sum())} too thin to own a pixel); flat colour = mean of owned pixels to {dev:.0e}")

    # 5 the worst error keeps falling as points go in
    h = np.array(hist)
    marks = [h[k] for k in (0, 49, 149, 399)]
    check(5, "greedy L-inf", marks[0] > marks[1] > marks[2] > marks[3] and h[-1] < 0.05 * h[0],
          f"largest squared colour error at insertion 1 / 50 / 150 / 400: " + " / ".join(f"{m:.3f}" for m in marks) + f" ({tg:.1f} s for 400 points)")

    # 6 + 7 point placement at equal count
    gray = img @ [0.299, 0.587, 0.114]
    gx = np.zeros_like(gray); gy = np.zeros_like(gray)
    gx[1:-1, 1:-1] = (gray[:-2, 2:] + 2 * gray[1:-1, 2:] + gray[2:, 2:] - gray[:-2, :-2] - 2 * gray[1:-1, :-2] - gray[2:, :-2])
    gy[1:-1, 1:-1] = (gray[2:, :-2] + 2 * gray[2:, 1:-1] + gray[2:, 2:] - gray[:-2, :-2] - 2 * gray[:-2, 1:-1] - gray[:-2, 2:])
    mag = np.hypot(gx, gy)
    sel = np.argwhere(mag > np.percentile(mag[1:-1, 1:-1], 90))
    sel = sel[(sel[:, 0] > 0) & (sel[:, 0] < H - 1) & (sel[:, 1] > 0) & (sel[:, 1] < W - 1)]
    pick = sel[np.linspace(0, len(sel) - 1, N).astype(int)]
    edge_pts = pick[:, ::-1]
    rand_pts = np.column_stack([rng.integers(1, W - 1, N), rng.integers(1, H - 1, N)])
    rand_pts = np.unique(rand_pts, axis=0)
    gxs = np.linspace(1, W - 2, 23).round(); gys = np.linspace(1, H - 2, 17).round()
    grid_pts = np.array([(x, y) for x in gxs for y in gys])[:N]
    res = {}
    for name, M_ in (("greedy", G), ("edges", build(edge_pts, W, H)), ("random", build(rand_pts, W, H)), ("grid", build(grid_pts, W, H))):
        lin, _ = paint(img, M_, "linear"); fl, _ = paint(img, M_, "flat")
        res[name] = (M_.n, rmse(lin, img), rmse(fl, img))
    best_lin = min(res, key=lambda k: res[k][1])
    check(6, "greedy wins (linear)", best_lin == "greedy" and res["greedy"][1] < 0.8 * min(res[k][1] for k in ("random", "grid")),
          "RMSE with linear colour ramps at ~400 points: " + ", ".join(f"{k} {v[1]:.4f} ({v[0]} pts)" for k, v in res.items()))
    check(7, "flat look", min(res, key=lambda k: res[k][2]) == "greedy" and res["edges"][2] < 0.6 * res["edges"][1],
          "RMSE painted flat (mean colour): " + ", ".join(f"{k} {v[2]:.4f}" for k, v in res.items())
          + f"; edge points suit flat fills ({res['edges'][2]:.4f} flat vs {res['edges'][1]:.4f} linear: a ramp between two sides of an edge smears it)")

    # 8 points needed for a target error
    curve = []
    for n_ in (50, 100, 200, 400):
        Mg, _ = greedy(img, n_)
        Mr = build(np.unique(np.column_stack([rng.integers(1, W - 1, n_), rng.integers(1, H - 1, n_)]), axis=0), W, H)
        curve.append((n_, rmse(paint(img, Mg, "linear")[0], img), rmse(paint(img, Mr, "linear")[0], img)))
    g_err = [c[1] for c in curve]
    check(8, "error vs points", all(x > y for x, y in zip(g_err, g_err[1:])) and curve[2][1] < curve[3][2],
          "linear RMSE greedy / random at " + ", ".join(f"{n_}: {g:.4f} / {r:.4f}" for n_, g, r in curve) + " (greedy at 200 beats random at 400)")

    # 9 triangle shape: greedy places small triangles where the picture changes
    T = G.tris(); P = G.P[:G.n]
    ar = 0.5 * np.abs(cross2(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]))
    cen = P[T].mean(1).astype(int)
    detail = mag[cen[:, 1], cen[:, 0]]
    q = detail > np.median(detail)
    check(9, "adaptive size", np.median(ar[q]) < 0.5 * np.median(ar[~q]),
          f"median triangle area where the picture has edges {np.median(ar[q]):.1f} px vs flat parts {np.median(ar[~q]):.1f} px")

    # 10 render
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(11.2, 6.6), dpi=100, facecolor="#141414")
    def show(pos, im, title, mesh=None):
        ax = fig.add_axes(pos); ax.imshow(np.clip(im, 0, 1), interpolation="nearest"); ax.set_axis_off()
        if mesh is not None:
            T_ = mesh.tris(); P_ = mesh.P[:mesh.n]
            ax.triplot(P_[:, 0], P_[:, 1], T_, color="white", lw=0.25, alpha=0.5)
        ax.set_title(title, color="#ddd", fontsize=8)
    lin_g, _ = paint(img, G, "linear")
    show([0.01, 0.52, 0.32, 0.43], img, "input (200x150)")
    show([0.34, 0.52, 0.32, 0.43], flat, f"low poly, greedy {G.n} points, flat colour", None)
    show([0.67, 0.52, 0.32, 0.43], lin_g, f"same mesh, linear colour (RMSE {res['greedy'][1]:.3f})", G)
    Me = build(edge_pts, W, H); Mr = build(rand_pts, W, H)
    show([0.01, 0.04, 0.32, 0.43], paint(img, Me, "flat")[0], f"Sobel-edge points, flat (RMSE {res['edges'][2]:.3f})", Me)
    show([0.34, 0.04, 0.32, 0.43], paint(img, Mr, "flat")[0], f"random points, flat (RMSE {res['random'][2]:.3f})", Mr)
    ax = fig.add_axes([0.72, 0.09, 0.26, 0.33], facecolor="#141414")
    ax.plot([c[0] for c in curve], [c[1] for c in curve], "o-", color="#ffb347", label="greedy insertion")
    ax.plot([c[0] for c in curve], [c[2] for c in curve], "s--", color="#7fd3ff", label="random points")
    ax.set_xscale("log"); ax.set_xlabel("points", color="#aaa", fontsize=7); ax.set_ylabel("RMSE (linear)", color="#aaa", fontsize=7)
    ax.tick_params(colors="#aaa", labelsize=6); ax.legend(fontsize=7, frameon=False, labelcolor="#ddd")
    for sp in ax.spines.values(): sp.set_color("#555")
    fig.savefig(a.out, facecolor=fig.get_facecolor()); plt.close(fig)
    im = np.asarray(Image.open(a.out).convert("L"), float)
    check(10, "render", im.std() > 15, f"{a.out} {im.shape[1]}x{im.shape[0]}, pixel std {im.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
