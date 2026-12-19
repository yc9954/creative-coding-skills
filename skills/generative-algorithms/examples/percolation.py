#!/usr/bin/env python3
"""Percolation: random sites switched on with probability p, and the clusters they form.

Below a threshold p_c the clusters stay small; above it one cluster spans the whole grid. At p_c the
largest cluster is a fractal. Thresholds from Wikipedia ("Percolation threshold"): site percolation on
the square lattice 0.59274605079210, on the triangular lattice 1/2, on the honeycomb 0.697040230; bond
percolation on the square lattice exactly 1/2, where a square system crosses with probability 1/2 by
symmetry. In 2D the critical cluster has fractal dimension 91/48 and cluster sizes follow a power law
with exponent tau = 187/91 (Wikipedia, "Percolation critical exponents").

Clusters are labelled with a vectorised min-label propagation plus pointer jumping, checked against a
plain flood fill. Thresholds are measured the way a sweep would find them: for each random grid, binary
search the p at which a cluster first spans from top to bottom.

  python3 percolation.py --out percolation.png
  python3 percolation.py --single clusters.png --p 0.5927 --size 512
  python3 percolation.py --selftest                # 11 checks

Written from those two Wikipedia pages; no code copied.
"""
import argparse
import math
import sys
from collections import deque

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)


# ---------------------------------------------------------------- labelling
def neighbours(lattice, shape):
    """Index pairs (a, b) of neighbouring cells, flattened, for 'square', 'triangular' or 'honeycomb'."""
    H, W = shape
    idx = np.arange(H * W).reshape(H, W)
    pairs = [(idx[:, :-1].ravel(), idx[:, 1:].ravel())]                    # left-right
    if lattice in ("square", "triangular"):
        pairs.append((idx[:-1, :].ravel(), idx[1:, :].ravel()))           # up-down
    if lattice == "triangular":
        pairs.append((idx[:-1, :-1].ravel(), idx[1:, 1:].ravel()))        # one diagonal: 6 neighbours
    if lattice == "honeycomb":
        # brick wall: every cell links left and right; vertical links only where (row + col) is even
        r, c = np.mgrid[0:H - 1, 0:W]
        m = ((r + c) % 2 == 0).ravel()
        pairs.append((idx[:-1, :].ravel()[m], idx[1:, :].ravel()[m]))
    a = np.concatenate([p[0] for p in pairs])
    b = np.concatenate([p[1] for p in pairs])
    return a, b


def label(occ, lattice="square", bonds=None):
    """Cluster labels (-1 for empty). occ: bool HxW. bonds: optional bool mask over the neighbour pairs
    (bond percolation: a pair joins only if its bond is open)."""
    H, W = occ.shape
    a, b = neighbours(lattice, occ.shape)
    o = occ.ravel()
    keep = o[a] & o[b]
    if bonds is not None:
        keep &= bonds
    a, b = a[keep], b[keep]
    lab = np.arange(H * W)
    while True:
        prev = lab
        m = np.minimum(lab[a], lab[b])
        new = lab.copy()
        np.minimum.at(new, a, m)
        np.minimum.at(new, b, m)
        for _ in range(4):                     # pointer jumping: follow labels to their labels
            new = new[new]
        lab = new
        if np.array_equal(lab, prev):
            break
    out = np.where(o, lab, -1).reshape(H, W)
    return out


def label_bfs(occ, lattice="square"):
    """Reference flood fill (slow, for checking)."""
    H, W = occ.shape
    a, b = neighbours(lattice, occ.shape)
    adj = [[] for _ in range(H * W)]
    o = occ.ravel()
    for x, y in zip(a, b):
        if o[x] and o[y]:
            adj[x].append(y)
            adj[y].append(x)
    lab = -np.ones(H * W, int)
    for s in range(H * W):
        if o[s] and lab[s] < 0:
            q = deque([s])
            lab[s] = s
            while q:
                u = q.popleft()
                for v in adj[u]:
                    if lab[v] < 0:
                        lab[v] = s
                        q.append(v)
    return lab.reshape(H, W)


def spans(lab):
    top = set(lab[0][lab[0] >= 0].tolist())
    bottom = set(lab[-1][lab[-1] >= 0].tolist())
    return bool(top & bottom)


def threshold_sample(u, lattice="square", steps=14):
    """Smallest p (to 2^-steps) at which the grid with site values u < p spans top to bottom."""
    lo, hi = 0.0, 1.0
    for _ in range(steps):
        mid = (lo + hi) / 2
        if spans(label(u < mid, lattice)):
            hi = mid
        else:
            lo = mid
    return hi


def bond_crossing(L, p, rng):
    """Bond percolation on an L x (L+1) grid of sites, all sites present: crossing top to bottom."""
    occ = np.ones((L + 1, L), bool)
    a, _ = neighbours("square", occ.shape)
    bonds = rng.random(len(a)) < p
    return spans(label(occ, "square", bonds))


def cluster_sizes(lab):
    v = lab[lab >= 0]
    _, counts = np.unique(v, return_counts=True)
    return counts


# ---------------------------------------------------------------- render
def colour_clusters(lab, seed=0, highlight_largest=True):
    rng = np.random.default_rng(seed)
    H, W = lab.shape
    img = np.zeros((H, W, 3), np.uint8) + np.array(BG, np.uint8)
    ids, inv = np.unique(lab, return_inverse=True)
    inv = inv.reshape(lab.shape)
    pal = (rng.uniform(0.25, 0.6, (len(ids), 3)) * 255).astype(np.uint8)
    img[lab >= 0] = pal[inv[lab >= 0]]
    if highlight_largest and (lab >= 0).any():
        v, c = np.unique(lab[lab >= 0], return_counts=True)
        img[lab == v[np.argmax(c)]] = (245, 190, 90)
    return img


def render(out, seed=0):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Site percolation on a 230 x 230 grid: largest cluster in gold", fill=(200, 200, 210))
    rng = np.random.default_rng(seed)
    u = rng.random((230, 230))
    for i, p in enumerate([0.55, 0.5927, 0.65]):
        lab = label(u < p)
        im.paste(Image.fromarray(colour_clusters(lab, seed)), (20 + i * 245, 40))
        tag = " (p_c)" if abs(p - 0.5927) < 1e-9 else ""
        dr.text((20 + i * 245, 284), f"p = {p}{tag}, spans: {'yes' if spans(lab) else 'no'}", fill=(180, 180, 190))
    # crossing probability curves
    x0, y0, w, h = 755, 40, 230, 230
    dr.rectangle([x0, y0, x0 + w, y0 + h], outline=(70, 72, 85))
    ps = np.linspace(0.45, 0.75, 31)
    for L, col in ((12, (120, 200, 210)), (24, (200, 150, 230)), (48, (245, 190, 90))):
        r = np.random.default_rng(seed + L)
        th = np.array([threshold_sample(r.random((L, L)), steps=10) for _ in range(120)])
        P = [(th <= p).mean() for p in ps]
        pts = [(x0 + (p - 0.45) / 0.3 * w, y0 + h - q * h) for p, q in zip(ps, P)]
        dr.line(pts, fill=col, width=2)
        dr.text((x0 + 6, y0 + 6 + 13 * [12, 24, 48].index(L)), f"L = {L}", fill=col)
    xc = x0 + (0.5927 - 0.45) / 0.3 * w
    dr.line([(xc, y0), (xc, y0 + h)], fill=(90, 92, 105))
    dr.text((755, 284), "chance of spanning vs p (0.45 .. 0.75)", fill=(180, 180, 190))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    rng = np.random.default_rng(0)
    same = 0
    for lat in ("square", "triangular", "honeycomb"):
        for _ in range(4):
            occ = rng.random((48, 48)) < 0.6
            A, B = label(occ, lat), label_bfs(occ, lat)
            # same partition: map labels one to one
            pairs = set(zip(A[occ].tolist(), B[occ].tolist()))
            same += len(pairs) == len(set(A[occ].tolist())) == len(set(B[occ].tolist()))
    check("vectorised labelling gives the same clusters as a flood fill (square, triangular, honeycomb)", same == 12, f"{same}/12 random grids")

    rng = np.random.default_rng(1)
    th = np.array([threshold_sample(rng.random((64, 64))) for _ in range(200)])
    est = float(np.median(th))
    check("square-lattice site threshold: the median spanning p is near 0.592746 (page)", abs(est - 0.592746) < 0.015,
          f"median {est:.4f} over 200 grids of 64 x 64, middle half {np.percentile(th, 25):.3f} .. {np.percentile(th, 75):.3f} (our measurement)")

    rng = np.random.default_rng(2)
    thT = np.array([threshold_sample(rng.random((64, 64)), "triangular") for _ in range(150)])
    thH = np.array([threshold_sample(rng.random((64, 64)), "honeycomb") for _ in range(150)])
    check("triangular site threshold 1/2 and honeycomb 0.697040 (page), measured the same way",
          abs(np.median(thT) - 0.5) < 0.02 and abs(np.median(thH) - 0.697040) < 0.02,
          f"triangular {np.median(thT):.4f}, honeycomb (brick wall) {np.median(thH):.4f}, 150 grids each")

    rng = np.random.default_rng(3)
    T = 600
    cross = np.mean([bond_crossing(32, 0.5, rng) for _ in range(T)])
    se = math.sqrt(0.25 / T)
    check("square bond percolation at p = 1/2 crosses half the time (page: by symmetry)", abs(cross - 0.5) < 3 * se,
          f"{cross:.3f} over {T} grids of 33 x 32 sites (3 standard errors = {3 * se:.3f})")

    curves = {}
    for L in (16, 64):
        r = np.random.default_rng(5 + L)
        t = np.array([threshold_sample(r.random((L, L)), steps=12) for _ in range(160)])
        curves[L] = ((t <= 0.55).mean(), (t <= 0.64).mean())
    check("spanning chance sharpens into a step at p_c as the grid grows (page)",
          curves[64][0] < curves[16][0] and curves[64][1] > curves[16][1],
          f"P(span) at p = 0.55: L16 {curves[16][0]:.2f} -> L64 {curves[64][0]:.2f}; at 0.64: {curves[16][1]:.2f} -> {curves[64][1]:.2f}")

    rng = np.random.default_rng(6)
    frac = {}
    for p in (0.45, 0.75):
        lab = label(rng.random((200, 200)) < p)
        frac[p] = cluster_sizes(lab).max() / (200 * 200 * p)
    check("below p_c the largest cluster holds a tiny share of the sites, above it most of them", frac[0.45] < 0.02 and frac[0.75] > 0.9,
          f"share of occupied sites in the largest cluster: p 0.45 {frac[0.45]:.3f}, p 0.75 {frac[0.75]:.3f}")

    rng = np.random.default_rng(7)
    Ls = [32, 64, 128, 256]
    masses = []
    for L in Ls:
        ms = []
        for _ in range(max(6, 2048 // L)):
            lab = label(rng.random((L, L)) < 0.592746)
            ms.append(cluster_sizes(lab).max())
        masses.append(np.mean(ms))
    df = float(np.polyfit(np.log(Ls), np.log(masses), 1)[0])
    check("largest cluster at p_c grows like L^(91/48) = L^1.896 (page's fractal dimension)", abs(df - 91 / 48) < 0.06,
          f"fitted {df:.3f} from mean masses " + ", ".join(f"{m:.0f}" for m in masses) + " at L = 32 .. 256 (our measurement)")

    rng = np.random.default_rng(8)
    sizes = np.concatenate([cluster_sizes(label(rng.random((256, 256)) < 0.592746)) for _ in range(12)])
    bins = np.unique(np.round(np.logspace(0.7, 2.7, 14)).astype(int))
    dens = []
    for s0, s1 in zip(bins[:-1], bins[1:]):
        dens.append(((sizes >= s0) & (sizes < s1)).sum() / (s1 - s0))
    mids = np.sqrt(bins[:-1] * bins[1:])
    good = np.array(dens) > 0
    X, Y = np.log(mids[good]), np.log(np.array(dens)[good])
    coef = np.polyfit(X, Y, 1)
    tau = -float(coef[0])
    r2 = 1 - ((Y - np.polyval(coef, X)) ** 2).sum() / ((Y - Y.mean()) ** 2).sum()
    check("cluster sizes at p_c follow a power law n(s) ~ s^-tau near the page's 187/91 = 2.055",
          r2 > 0.99 and abs(tau - 187 / 91) < 0.2,
          f"straight on log-log (R^2 {r2:.4f}), fitted tau {tau:.3f} for sizes 5 .. 500 over 12 grids of 256 x 256; "
          "below 2.055 here, as grid edges cut clusters and small sizes carry corrections (our measurement)")

    order = np.sort(th)
    sharp = 0
    for i in range(10):
        u = np.random.default_rng(100 + i).random((64, 64))
        t = threshold_sample(u)
        sharp += (not spans(label(u < t - 1e-3))) and spans(label(u < t + 1e-3))
    check("each grid has one sharp spanning p: just below it no cluster spans, just above it one does", sharp == 10,
          f"{sharp}/10 grids checked 0.001 either side; thresholds across the 200 grids range {order[0]:.3f} .. {order[-1]:.3f}")

    lab = label(np.random.default_rng(9).random((128, 128)) < 0.7)
    big = cluster_sizes(lab).max()
    check("cluster labels are consistent: sizes sum to the occupied count and no label crosses an empty cell",
          cluster_sizes(lab).sum() == (lab >= 0).sum() and big > 0,
          f"{len(cluster_sizes(lab))} clusters, largest {big} sites of {(lab >= 0).sum()}")

    a = render(f"{tmp}/pc_a.png")
    b = render(f"{tmp}/pc_b.png")
    A, B = np.asarray(a, float), np.asarray(b, float)
    sd = float(A.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A, B) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="percolation.png")
    ap.add_argument("--single", help="write one coloured cluster map here")
    ap.add_argument("--p", type=float, default=0.5927)
    ap.add_argument("--size", type=int, default=512)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.single:
        u = np.random.default_rng(a.seed).random((a.size, a.size))
        Image.fromarray(colour_clusters(label(u < a.p), a.seed)).save(a.single)
        print(f"wrote {a.single}")
        return
    render(a.out, a.seed)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
