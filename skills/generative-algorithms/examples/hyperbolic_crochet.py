"""Hyperbolic crochet: increase stitches at a fixed ratio each row and the fabric ruffles into negative curvature.

From the Wikipedia article on Daina Taimina: starting in 1997 she crocheted durable hyperbolic planes by increasing
at a fixed ratio, for example one extra stitch in the next row for every five in the row before, so the stitch count
grows exponentially and the fabric folds into shape; her book Crocheting Adventures with Hyperbolic Planes (2009);
the Crochet Coral Reef grew out of the approach.

Our version (own code, own model): rows of stitches as rings of nodes joined into triangles; ring edges are one stitch
long and edges between rows have the row height and the sideways offset between matched stitches. Gaussian curvature
comes from the angle deficit of each node (intrinsic, from edge lengths alone). A mass-spring relaxation in 3D gives
the ruffled shape. A flat circle that adds a constant number of stitches per round is the control.

Run: python3 hyperbolic_crochet.py --out hyperbolic_crochet.png      (numpy + matplotlib, under a minute)
"""
import argparse, math, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        FAILS.append(k)

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="hyperbolic_crochet.png")
args = ap.parse_args()

H = 1.0                                                       # row height in stitch widths

def counts_ratio(start, rows, n):
    """One extra stitch for every n stitches of the previous row."""
    s = [start]
    for _ in range(rows - 1):
        s.append(s[-1] + s[-1] // n)
    return s

def counts_flat(start, rows):
    """A flat circle: circumference grows by 2*pi*H per row (about 6 stitches per round)."""
    return [int(round(start + 2 * math.pi * H * k)) for k in range(rows)]

def build(counts):
    """Nodes per ring, triangles between rings, rest lengths for every edge."""
    rings, idx = [], 0
    for s in counts:
        rings.append(np.arange(idx, idx + s)); idx += s
    frac = np.concatenate([np.arange(s) / s for s in counts])
    ring_of = np.concatenate([[k] * s for k, s in enumerate(counts)])
    tris = []
    for k in range(len(counts) - 1):
        a, b = rings[k], rings[k + 1]
        i = j = 0
        while i < len(a) or j < len(b):                        # merge the two rings by angle
            fa = (i + 1) / len(a) if i < len(a) else 2
            fb = (j + 1) / len(b) if j < len(b) else 2
            if fa <= fb:
                tris.append((a[i % len(a)], a[(i + 1) % len(a)], b[j % len(b)])); i += 1
            else:
                tris.append((a[i % len(a)], b[(j + 1) % len(b)], b[j % len(b)])); j += 1
    tris = np.array(tris)
    edges = {tuple(sorted(e)) for t in tris for e in ((t[0], t[1]), (t[1], t[2]), (t[0], t[2]))}
    edges = np.array(sorted(edges))
    rest = np.empty(len(edges))
    for m, (p, q) in enumerate(edges):
        if ring_of[p] == ring_of[q]:
            rest[m] = 1.0
        else:
            d = ((frac[q] - frac[p] + 0.5) % 1) - 0.5
            lat = d * 0.5 * (counts[ring_of[p]] + counts[ring_of[q]])
            rest[m] = math.hypot(H, lat)
    return rings, ring_of, tris, edges, rest

def deficits(n_nodes, tris, edges, rest):
    L = {tuple(e): r for e, r in zip(map(tuple, edges), rest)}
    ang = np.zeros(n_nodes); area = np.zeros(n_nodes)
    for t in tris:
        for k in range(3):
            v, a, b = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
            la, lb, lc = L[tuple(sorted((v, a)))], L[tuple(sorted((v, b)))], L[tuple(sorted((a, b)))]
            cosv = np.clip((la ** 2 + lb ** 2 - lc ** 2) / (2 * la * lb), -1, 1)
            ang[v] += math.acos(cosv)
        la, lb, lc = (L[tuple(sorted((t[0], t[1])))], L[tuple(sorted((t[1], t[2])))], L[tuple(sorted((t[0], t[2])))])
        s = (la + lb + lc) / 2
        ar = math.sqrt(max(s * (s - la) * (s - lb) * (s - lc), 0))
        area[t] += ar / 3
    return 2 * math.pi - ang, area

def ring_curvature(counts):
    rings, ring_of, tris, edges, rest = build(counts)
    dfc, area = deficits(sum(counts), tris, edges, rest)
    K = [dfc[r].sum() / area[r].sum() for r in rings[1:-1]]  # interior rings only
    return np.array(K), (rings, ring_of, tris, edges, rest)

ROWS = 14
flat = counts_flat(12, ROWS)
hyp5 = counts_ratio(12, ROWS, 5)
hyp3 = counts_ratio(12, ROWS, 3)

# [1] stitch counts grow by the fixed ratio
ratios = np.array(hyp5[1:]) / np.array(hyp5[:-1])
check(1, "one increase per 5 stitches multiplies each row by about 1.2", np.all(np.abs(ratios[3:] - 1.2) < 0.05) and hyp5[-1] > 8 * hyp5[0],
      f"row counts {hyp5}")

# [2] the flat circle's stitch count grows linearly
diffs = np.diff(flat)
check(2, "the flat circle adds about 2*pi stitches per round", set(diffs) <= {6, 7}, f"row counts {flat}")

# [3, 4] curvature from angle deficits: flat about 0, increases negative, more increases more negative
Kf, _ = ring_curvature(flat)
K5, geo5 = ring_curvature(hyp5)
K3, geo3 = ring_curvature(hyp3)
check(3, "the flat circle has (nearly) zero curvature; ratio increases give negative curvature", np.abs(Kf[2:]).mean() < 0.02 and K5[2:].mean() < -0.02,
      f"mean curvature over outer rings: flat {Kf[2:].mean():+.4f}, every 5th {K5[2:].mean():+.4f}, every 3rd {K3[2:].mean():+.4f}")
check(4, "increasing more often curves the fabric more", K3[2:].mean() < 1.5 * K5[2:].mean(), f"every 3rd stitch {K3[2:].mean():+.3f} vs every 5th {K5[2:].mean():+.3f}")

# [5] the hyperbolic-plane prediction: circumference ratio per row e^(h/R) gives K = -(ln(1 + 1/n) / h)^2
for n, K in ((5, K5), (3, K3)):
    pred = -(math.log(1 + 1 / n) / H) ** 2
    if n == 5:
        r5 = K[4:].mean() / pred
    else:
        r3 = K[4:].mean() / pred
check(5, "measured curvature is within a factor of 2 of the constant-curvature prediction", 0.5 < r5 < 2 and 0.5 < r3 < 2,
      f"measured / predicted: every 5th {r5:.2f} (pred {-(math.log(1.2)) ** 2:.4f}), every 3rd {r3:.2f} (pred {-(math.log(4 / 3)) ** 2:.4f})")

# [6, 7] relax in 3D: springs settle near rest length; the flat circle stays flat, the hyperbolic one ruffles
def relax(counts, geo, iters=2500, seed=1):
    rings, ring_of, tris, edges, rest = geo
    rng = np.random.default_rng(seed)
    P = []
    for k, s in enumerate(counts):
        th = np.arange(s) / s * 2 * np.pi
        r = 2 + k * H
        P.append(np.stack([r * np.cos(th), r * np.sin(th), rng.normal(0, 0.05, s)], 1))
    P = np.concatenate(P)
    a, b = edges[:, 0], edges[:, 1]
    # bending: weak springs between stitches two apart along each row keep the fabric from crinkling stitch by stitch
    ba = np.concatenate([r for r in rings]); bb = np.concatenate([np.roll(r, -2) for r in rings])
    step, kb = 0.1, 0.15
    for it in range(iters):
        d = P[b] - P[a]
        L = np.linalg.norm(d, axis=1) + 1e-9
        f = ((L - rest) / L)[:, None] * d
        F = np.zeros_like(P)
        np.add.at(F, a, f); np.add.at(F, b, -f)
        d2 = P[bb] - P[ba]; L2 = np.linalg.norm(d2, axis=1) + 1e-9
        f2 = kb * ((L2 - 2.0) / L2)[:, None] * d2
        np.add.at(F, ba, f2); np.add.at(F, bb, -f2)
        P += step * F
    err = np.abs(np.linalg.norm(P[b] - P[a], axis=1) - rest) / rest
    return P, float(np.median(err))
Pf, ef = relax(flat, ring_curvature(flat)[1])
P5, e5 = relax(hyp5, geo5)
def out_of_plane(P):
    c = P - P.mean(0); _, s, _ = np.linalg.svd(c, full_matrices=False)
    return float(s[2] / s[0])
check(6, "the springs reach their rest lengths (median error under 5%)", ef < 0.05 and e5 < 0.05, f"median relative length error: flat {ef:.3f}, every 5th {e5:.3f}")
check(7, "the flat circle stays flat while the hyperbolic one ruffles out of the plane", out_of_plane(Pf) < 0.01 and out_of_plane(P5) > 5 * out_of_plane(Pf),
      f"thickness / width: flat {out_of_plane(Pf):.3f}, every 5th {out_of_plane(P5):.3f}")

# [8] the outer edge waves: count height sign changes around the last ring
last = geo5[0][-1]
z = P5[last] @ np.linalg.svd(P5 - P5.mean(0), full_matrices=False)[2][2]
waves = int(np.sum(np.diff(np.sign(z - np.median(z))) != 0) // 2)
check(8, "the edge of the hyperbolic piece folds into several waves", waves >= 3, f"{waves} waves around the {len(last)}-stitch edge")

# render
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
fig = plt.figure(figsize=(16, 9), facecolor="#f2ede4")
for i, (P, geo, counts, title, col) in enumerate(((Pf, ring_curvature(flat)[1], flat, "flat circle: +6 stitches per round", "#4a7ab0"),
                                                  (P5, geo5, hyp5, "hyperbolic: +1 per 5 stitches each row", "#c2553c"))):
    ax = fig.add_axes([0.0 + i * 0.36, 0.08, 0.36, 0.86], projection="3d")
    tris = geo[2]
    shade = np.linspace(0.5, 1, len(counts))[geo[1][tris[:, 0]]]
    pc = Poly3DCollection(P[tris], facecolors=[tuple(np.array(matplotlib.colors.to_rgb(col)) * s) for s in shade], edgecolor="#00000030", linewidths=0.2)
    ax.add_collection3d(pc)
    lim = np.abs(P).max(); ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_zlim(-lim, lim)
    ax.view_init(28, 35); ax.set_axis_off(); ax.set_title(title, fontsize=11)
a = fig.add_axes([0.76, 0.56, 0.22, 0.36])
a.semilogy(flat, "o-", label="flat"); a.semilogy(hyp5, "s-", label="every 5th"); a.semilogy(hyp3, "^-", label="every 3rd")
a.set_xlabel("row"); a.set_ylabel("stitches"); a.legend(fontsize=8); a.set_title("stitches per row", fontsize=10)
a = fig.add_axes([0.76, 0.1, 0.22, 0.34])
a.plot(Kf, "o-", label="flat"); a.plot(K5, "s-", label="every 5th"); a.plot(K3, "^-", label="every 3rd"); a.axhline(0, color="k", lw=0.5)
a.set_xlabel("ring"); a.set_ylabel("curvature"); a.legend(fontsize=8); a.set_title("angle-deficit curvature", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
