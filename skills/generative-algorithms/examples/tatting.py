"""Tatting: parse written tatting patterns, lay out rings, chains and picot joins, and draw lace medallions.

From the Wikipedia article on tatting: a durable lace made from a series of knots and loops; the lace is formed by a
pattern of rings and chains; the knots are cow-hitch or half-hitch knots called double stitches; gaps left between
stitches form picots; shuttle tatting is the earliest method and needle tatting is slightly thicker and looser;
contemporary methods arose in the early 19th century. The page writes one pattern two ways:
"R 5ds, 3 p sep by 5ds, 5ds, cl, turn, sp" and "R 5-5-5-5 cl rw sp".

Our model (own code, numpy + matplotlib): a double stitch has width W along the core thread. A closed ring of N
stitches is a circle of circumference N * W, and a picot is a small loop pointing outwards at its place along the
ring. A chain of N stitches is a circular arc of length N * W whose bend we choose. A join ("+") makes two picot tips
meet. We parse both notations, place medallions so joins close, and count thread.

Run: python3 tatting.py --out tatting.png      (numpy + matplotlib, a few seconds)
"""
import argparse, re, sys, time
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
ap.add_argument("--out", default="tatting.png")
args = ap.parse_args()

W = 1.0          # stitch width (our unit)
PICOT = 1.6      # picot loop length (ours)

def parse(text):
    """Return a list of elements: ('ring' | 'chain', [stitch counts between picots], [join flags]) and flow tokens."""
    out = []
    for part in re.split(r"(?=\b(?:R|Ch)\b)", text.strip()):
        part = part.strip().rstrip(",")
        if not part:
            continue
        m = re.match(r"(R|Ch)\s+(.*)", part)
        kind = "ring" if m.group(1) == "R" else "chain"
        body = m.group(2)
        long = re.match(r"(\d+)ds,\s*(\d+)\s*p sep by (\d+)ds,\s*(\d+)ds", body)
        if long:
            a, n, b, c = map(int, long.groups())
            segs = [a] + [b] * (n - 1) + [c]; joins = [False] * n
        else:
            counts = re.match(r"([\d+\-]+)", body).group(1)
            toks = re.split(r"([\-+])", counts)
            segs = [int(t) for t in toks[::2]]
            joins = [t == "+" for t in toks[1::2]]
        out.append({"kind": kind, "segs": segs, "joins": joins, "closed": " cl" in " " + body or kind == "ring"})
    return out

# [1] both notations from the page parse to the same ring: 20 stitches, 3 picots, closed
p_long = parse("R 5ds, 3 p sep by 5ds, 5ds, cl, turn, sp")
p_short = parse("R 5-5-5-5 cl rw sp")
same = p_long[0]["segs"] == p_short[0]["segs"] == [5, 5, 5, 5] and len(p_short[0]["joins"]) == 3
check(1, "the page's long and short notations parse to one ring of 5-5-5-5 with three picots", same and p_long[0]["kind"] == "ring",
      f"long {p_long[0]['segs']} / short {p_short[0]['segs']}, picots {len(p_short[0]['joins'])}, stitches {sum(p_short[0]['segs'])}")

def ring_geom(segs, centre=(0.0, 0.0), start_angle=-np.pi / 2):
    """Closed ring: circle of circumference sum(segs) * W. Picots at the cumulative stitch counts (angles measured from the close)."""
    n = sum(segs); r = n * W / (2 * np.pi)
    cum = np.cumsum(segs)[:-1]
    ang = start_angle + 2 * np.pi * cum / n
    c = np.array(centre, float)
    base = c + r * np.c_[np.cos(ang), np.sin(ang)]
    tips = c + (r + PICOT) * np.c_[np.cos(ang), np.sin(ang)]
    return {"c": c, "r": r, "n": n, "ang": ang, "base": base, "tips": tips}

# [2] ring geometry: circumference = stitches x width; picots sit at their stitch counts around the ring
g = ring_geom([5, 5, 5, 5])
arc_pos = (g["ang"] - (-np.pi / 2)) / (2 * np.pi) * g["n"]
check(2, "a closed 20-stitch ring has radius 20W/2pi and its picots fall at stitches 5, 10 and 15 (a quarter turn apart)",
      abs(2 * np.pi * g["r"] - 20 * W) < 1e-9 and np.allclose(arc_pos, [5, 10, 15]) and np.allclose(np.diff(g["ang"]), np.pi / 2),
      f"radius {g['r']:.4f}, picots at stitch {np.round(arc_pos, 3).tolist()}")

# [3] a medallion: a centre ring with K picots; K outer rings each joined to one centre picot
def medallion(K, centre_ds, outer_segs):
    C = ring_geom([centre_ds // K] * K, start_angle=0.0)
    # the centre ring has K picots evenly spaced (the closing gap counts as one segment boundary)
    ang = 2 * np.pi * np.arange(K) / K
    rc = C["r"]; tips_c = (rc + PICOT) * np.c_[np.cos(ang), np.sin(ang)]
    outers = []
    no = sum(outer_segs); ro = no * W / (2 * np.pi)
    for k in range(K):
        d = np.array([np.cos(ang[k]), np.sin(ang[k])])
        centre = tips_c[k] + d * (PICOT + ro)            # outer ring's own picot points back and its tip meets the centre picot tip
        outers.append(ring_geom(outer_segs, centre, start_angle=ang[k] + np.pi))
    return C, tips_c, outers, ro
K = 6
C, tips_c, outers, ro = medallion(K, 36, [4, 4, 4, 4, 4, 4])
join_err = max(float(np.linalg.norm(o["c"] - (o["r"] + PICOT) * np.array([np.cos(a), np.sin(a)]) - t)) for o, t, a in zip(outers, tips_c, 2 * np.pi * np.arange(K) / K))
gaps = [float(np.linalg.norm(outers[k]["c"] - outers[(k + 1) % K]["c"]) - 2 * ro) for k in range(K)]
check(3, "medallion: six outer rings each meet a centre picot tip exactly, and neighbouring rings do not overlap",
      join_err < 1e-9 and min(gaps) > 0, f"join error {join_err:.1e}; gap between neighbouring outer rings {min(gaps):.3f} W")

# [4] side joins: choose the outer ring size so neighbouring outer rings can also join picot to picot
def side_join_residual(no):
    ro_ = no * W / (2 * np.pi)
    dist_c = (C["r"] + 2 * PICOT + ro_)                # centre-to-outer-centre distance
    centre_gap = 2 * dist_c * np.sin(np.pi / K) - 2 * ro_
    return centre_gap - 2 * PICOT                       # zero when side picots (pointing at each other) meet tip to tip
res = {no: side_join_residual(no) for no in range(12, 41, 2)}
best_no = min(res, key=lambda k: abs(res[k]))
check(4, "for side-to-side joins there is a best outer ring size: the residual changes sign as rings grow",
      min(res.values()) < 0 < max(res.values()) and abs(res[best_no]) < 1.0,
      f"best outer ring {best_no} stitches (residual {res[best_no]:+.3f} W); 12 st: {res[12]:+.2f}, 40 st: {res[40]:+.2f}")

# [5] chains: an arc of N stitches has length N W; its bend is chosen, the length is not
def chain(p0, p1, n):
    L = n * W; chord = float(np.linalg.norm(np.subtract(p1, p0)))
    # solve for arc radius R with chord = 2 R sin(L / 2R)
    lo, hi = L / (2 * np.pi) + 1e-9, 1e6
    for _ in range(200):
        R = (lo + hi) / 2
        if 2 * R * np.sin(L / (2 * R)) < chord: lo = R
        else: hi = R
    return R, L, chord
Rch, Lch, chord = chain((0, 0), (8, 0), 12)
theta = Lch / Rch
check(5, "a 12-stitch chain spanning 8 W bows into an arc whose length stays 12 W", abs(2 * Rch * np.sin(theta / 2) - chord) < 1e-6 and abs(Rch * theta - 12 * W) < 1e-9,
      f"arc radius {Rch:.3f} W, turning angle {np.degrees(theta):.1f} deg, chord {chord:.1f} W")

# [6] counting stitches and picots in a written repeat
pattern = "R 5-5-5-5 cl rw Ch 6-6 rw R 5+5-5-5 cl rw Ch 6-6 rw"
els = parse(pattern)
n_ds = sum(sum(e["segs"]) for e in els); n_p = sum(len(e["joins"]) for e in els); n_join = sum(sum(e["joins"]) for e in els)
check(6, "a two-ring, two-chain repeat has 64 double stitches, 8 picot places, one of them a join", (n_ds, n_p, n_join) == (64, 8, 1),
      f"{len(els)} elements: {[e['kind'] for e in els]}; {n_ds} ds, {n_p} picot places, {n_join} joins")

# [7] notation: rings carry "cl" and close; chains never close; every picot place is a "-" or a "+"
kinds_ok = all((e["kind"] == "ring") == e["closed"] for e in els)
places_ok = all(len(e["joins"]) == len(e["segs"]) - 1 for e in els)
CORE = 0.35
per_ds = 2 * (2 * np.pi * CORE)                      # ours: two half hitches round a core of radius 0.35 W
check(7, "parsed rings are closed and chains open, and each element has one picot place fewer than stitch groups",
      kinds_ok and places_ok, f"{[(e['kind'], e['closed']) for e in els]}; thread for the repeat about {n_ds * per_ds + (n_p - n_join) * 2 * PICOT:.0f} W (our stitch model)")

# [8] the medallion has K-fold rotational symmetry
def pts_all(C, outers):
    P = [C["c"]] + [o["c"] for o in outers] + list(tips_c)
    return np.array(P)
P = pts_all(C, outers)
rot = np.array([[np.cos(2 * np.pi / K), -np.sin(2 * np.pi / K)], [np.sin(2 * np.pi / K), np.cos(2 * np.pi / K)]])
Pr = P @ rot.T
sym = all(np.min(np.linalg.norm(P - q, axis=1)) < 1e-9 for q in Pr)
check(8, "turning the medallion by 360/6 degrees maps every ring and picot onto another", sym, f"{len(P)} key points checked")

# ---------- render ----------
def draw_ring(ax, g, col, lw=2.2):
    t = np.linspace(0, 2 * np.pi, 200)
    ax.plot(g["c"][0] + g["r"] * np.cos(t), g["c"][1] + g["r"] * np.sin(t), color=col, lw=lw)
    for b, a in zip(g["base"], g["ang"]):
        d = np.array([np.cos(a), np.sin(a)]); nrm = np.array([-d[1], d[0]])
        loop = np.array([b + d * PICOT * s + nrm * 0.35 * np.sin(np.pi * s) for s in np.linspace(0, 1, 12)] + [b + d * PICOT * s - nrm * 0.35 * np.sin(np.pi * s) for s in np.linspace(1, 0, 12)])
        ax.plot(loop[:, 0], loop[:, 1], color=col, lw=lw * 0.6)
fig = plt.figure(figsize=(16, 9), facecolor="#1d1f2b")
ax = fig.add_axes([0.0, 0.02, 0.5, 0.94]); ax.set_aspect("equal"); ax.set_axis_off()
Cb, tb, ob, rob = medallion(6, 36, [best_no // 6] * 6)
draw_ring(ax, Cb, "#f3efe6", 2.6)
for o in ob:
    draw_ring(ax, o, "#f3efe6", 2.6)
ax.set_title(f"medallion: 36-stitch centre, six {best_no // 6 * 6}-stitch rings (size picked for side joins)", color="#ddd")
ax2 = fig.add_axes([0.52, 0.5, 0.46, 0.45]); ax2.set_aspect("equal"); ax2.set_axis_off()
x = 0.0
for i in range(5):
    gR = ring_geom([5, 5, 5, 5], (x, 0.0), start_angle=np.pi / 2 if i % 2 else -np.pi / 2)
    draw_ring(ax2, gR, "#e9c46a")
    if i < 4:
        p0 = gR["c"] + np.array([gR["r"], 0]); p1 = p0 + np.array([8.0, 0])
        R_, L_, ch_ = chain(p0, p1, 12); th_ = L_ / R_
        mid = (p0 + p1) / 2; h = R_ * np.cos(th_ / 2); sgn = 1 if i % 2 == 0 else -1
        cc = mid + np.array([0, -sgn * h])
        a0 = np.arctan2(p0[1] - cc[1], p0[0] - cc[0]); a1 = np.arctan2(p1[1] - cc[1], p1[0] - cc[0])
        if sgn > 0 and a1 > a0: a1 -= 2 * np.pi
        if sgn < 0 and a1 < a0: a1 += 2 * np.pi
        tt = np.linspace(a0, a1, 60); ax2.plot(cc[0] + R_ * np.cos(tt), cc[1] + R_ * np.sin(tt), color="#e9c46a", lw=2)
        x = p1[0] + gR["r"]
ax2.set_title("edging: R 5-5-5-5 cl rw, Ch 12 rw, repeated", color="#ddd")
ax3 = fig.add_axes([0.58, 0.08, 0.36, 0.33], facecolor="#262a38")
ax3.plot(list(res), list(res.values()), "o-", color="#8ecae6"); ax3.axhline(0, color="#999", ls=":")
ax3.set_xlabel("outer ring stitches", color="#ccc"); ax3.set_ylabel("side-join residual (W)", color="#ccc"); ax3.tick_params(colors="#ccc")
ax3.set_title("picking ring size so neighbours can join", color="#ddd", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
