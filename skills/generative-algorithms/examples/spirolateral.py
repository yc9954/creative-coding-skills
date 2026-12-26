"""Spirolaterals: draw edges of length 1, 2, ..., n with a fixed angle, repeat until the figure closes, and predict
how many repeats that takes.

From the Wikipedia article: Frank Odds' spirolaterals (1962, Mathematics Teacher 1973); n_theta draws edge
lengths 1..n with internal angle theta, repeating until closed; reversed turns are listed as indices; with
theta = 180 (1 - 2q/p), reduce (p - 2q)(n - 2k) / 2p to a/b (k reversed turns): the figure repeats after b
cycles, and never closes when b = 1; 4_90 never closes while 2_90 closes after 2 cycles; regular polygons {p}
and stars {p/q} are special cases.

Our version (own code): a turtle walks the edges with exterior turn 180 - theta (left, or right for reversed
indices) in exact complex arithmetic; we count cycles until it is back at the start facing the same way, and
compare with the article's formula.

Run: python3 spirolateral.py --out spirolateral.png      (numpy + matplotlib, a few seconds)
"""
import argparse, math, sys, time
from fractions import Fraction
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
ap.add_argument("--out", default="spirolateral.png")
args = ap.parse_args()


def walk(n, theta, reversed_idx=(), max_cycles=60):
    """Vertices of the spirolateral and the number of cycles to close (None if it never does)."""
    turn = math.radians(180 - theta)
    z, h = 0j, 1 + 0j
    pts = [z]
    for c in range(1, max_cycles + 1):
        for i in range(1, n + 1):
            z += i * h
            pts.append(z)
            h *= complex(math.cos(turn), (-1 if i in reversed_idx else 1) * math.sin(turn))
        if abs(z) < 1e-9 and abs(h - 1) < 1e-9:
            return np.array(pts), c
    return np.array(pts), None


def predicted_cycles(n, theta, k=0):
    """The article's rule as printed: p/q = 360 / (180 - theta); reduce (p - 2q)(n - 2k) / 2p to a/b;
    the figure repeats after b cycles, never if b = 1."""
    frac = Fraction(180 - theta, 360)            # = q / p in lowest terms
    q, p = frac.numerator, frac.denominator
    b = Fraction((p - 2 * q) * (n - 2 * k), 2 * p).denominator
    return None if b == 1 else b


def turn_cycles(n, theta, k=0):
    """Our rule from the turns: one cycle turns (n - 2k) * (180 - theta) degrees; the heading returns after
    b = denominator of (n - 2k) q / p cycles, and if b = 1 the cycle's displacement just repeats."""
    frac = Fraction(180 - theta, 360)
    b = (frac * (n - 2 * k)).denominator
    return None if b == 1 else b

# [1] the formulas against the turtle
cases, ours, art, art_odd, odd_total = 0, 0, 0, 0, 0
mism = []
for theta in (90, 60, 120, 108, 144, 36, 72, 150, 135, 45):
    for n in range(1, 13):
        for rev in ((), (2,), (1, 3)):
            if any(i > n for i in rev):
                continue
            _, c = walk(n, theta, rev)
            cases += 1
            ours += c == turn_cycles(n, theta, len(rev))
            pa = predicted_cycles(n, theta, len(rev))
            fr = Fraction(180 - theta, 360)
            odd = ((fr.denominator - 2 * fr.numerator) * (n - 2 * len(rev))) % 2 == 1
            odd_total += odd
            if c == pa:
                art += 1
            else:
                mism.append((n, theta, rev, c, pa))
                art_odd += odd
check(1, "cycles to close: the turn rule matches the turtle in every case", ours == cases,
      f"turn rule {ours}/{cases}; the article's printed formula {art}/{cases}, and {art_odd} of its "
      f"{len(mism)} misses are cases where (p - 2q)(n - 2k) is odd (e.g. 1_60, a triangle: turtle {walk(1, 60)[1]}, "
      f"formula {predicted_cycles(1, 60)})")

# [2, 3] the article's two examples
p4, c4 = walk(4, 90, max_cycles=8)
ends = [abs(p4[(i + 1) * 4]) for i in range(8)]
check(2, "4_90 never closes: it drifts away a fixed step each cycle", c4 is None and np.allclose(np.diff(ends), ends[0]),
      f"distance from the start after 1..4 cycles: {[round(float(e), 3) for e in ends[:4]]}")
_, c2 = walk(2, 90)
check(3, "2_90 closes after 2 cycles", c2 == 2, f"closed after {c2} cycles")

# [4] regular polygons and stars are n = 1
pp, cp = walk(1, 108)        # pentagon: internal angle 108
ps, cs = walk(1, 36)         # pentagram {5/2}: internal angle 36
check(4, "n = 1 gives the regular pentagon (108) and the pentagram {5/2} (36)", cp == 5 and cs == 5 and
      np.allclose(np.abs(np.diff(pp)), 1) and np.allclose(np.abs(np.diff(ps)), 1),
      f"pentagon closes in {cp} edges, pentagram in {cs}; all edges length 1")

# [5] a closed spirolateral has b-fold rotational symmetry
pts, b = walk(5, 90)
cen = pts[:-1].mean()
rot = (pts[:-1] - cen) * complex(math.cos(2 * math.pi / b), math.sin(2 * math.pi / b)) + cen
dmin = max(np.min(np.abs(pts[:-1] - r)) for r in rot)
check(5, "a closed figure turns onto itself by 360 / cycles", b == 4 and dmin < 1e-9,
      f"5_90 closes after {b} cycles; turning it 90 degrees about its centre moves every vertex onto another "
      f"(worst gap {dmin:.1e})")

# [6] reversed turns can close an open figure: 4_90 drifts, but reversing turn 2 closes it
pr2, cr2 = walk(4, 90, (2,))
segs = [(pr2[i], pr2[i + 1]) for i in range(len(pr2) - 1)]
def cross(a, b, c, d):
    def orient(p, q, r):
        return np.sign(((q - p).conjugate() * (r - p)).imag)
    return orient(a, b, c) * orient(a, b, d) < 0 and orient(c, d, a) * orient(c, d, b) < 0
nx = sum(cross(*segs[i], *segs[j]) for i in range(len(segs)) for j in range(i + 2, len(segs)) if not (i == 0 and j == len(segs) - 1))
check(6, "reversing one turn closes 4_90", walk(4, 90, max_cycles=8)[1] is None and cr2 == turn_cycles(4, 90, 1) == 2,
      f"4_90 with turn 2 reversed closes after {cr2} cycles ({len(segs)} edges, {nx} self-crossings); "
      f"k = 1 makes (n - 2k) = 2 quarter turns per cycle")

# [7] total length
lens = {n: walk(n, 90)[1] for n in (3, 5, 6, 7)}
tl = {n: float(np.sum(np.abs(np.diff(walk(n, 90)[0])))) for n in lens}
check(7, "the path length is cycles x n(n+1)/2", all(abs(tl[n] - lens[n] * n * (n + 1) / 2) < 1e-9 for n in lens),
      f"lengths {[(n, round(tl[n])) for n in lens]}")

# [8] at 90 degrees, simple spirolaterals stay open exactly when n is a multiple of 4
open_n = [n for n in range(1, 25) if walk(n, 90, max_cycles=8)[1] is None]
check(8, "at 90 degrees the open ones are n = 4, 8, 12, ...", open_n == list(range(4, 25, 4)),
      f"open for n in {open_n} (n x 90 is a multiple of 360)")

# render
fig = plt.figure(figsize=(16, 9), facecolor="#f3f1ec")
shows = [(3, 90, ()), (5, 90, ()), (7, 90, ()), (9, 90, ()), (6, 120, ()), (7, 60, ()), (5, 108, ()), (8, 144, ()),
         (10, 135, ()), (4, 90, (2,)), (6, 90, (2, 5)), (7, 72, (3,))]
for i, (n, th, rev) in enumerate(shows):
    pts, c = walk(n, th, rev, max_cycles=12)
    a = fig.add_axes([0.01 + (i % 6) * 0.165, 0.52 - (i // 6) * 0.47, 0.155, 0.4])
    a.plot(pts.real, pts.imag, color=plt.cm.viridis(i / len(shows)), lw=1.3)
    a.set_aspect("equal"); a.axis("off")
    tag = f"{n}_{th}" + (f" rev {','.join(map(str, rev))}" if rev else "")
    a.set_title(f"{tag}: {'closes in ' + str(c) if c else 'open'}", fontsize=9)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
