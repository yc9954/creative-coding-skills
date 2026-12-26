"""Analemma: the Sun's place at the same mean time every day for a year, built from Kepler's equation and the tilt.

From the Wikipedia article on the analemma: on Earth it is a long, slender figure-eight with one lobe much larger
than the other; axial tilt makes the north-south spread and orbital eccentricity the east-west spread; tilt alone
with a circular orbit gives equal lobes, eccentricity alone a straight east-west line; the lobes differ because
perihelion and aphelion fall about two weeks after the solstices; vertical axis = declination, horizontal = equation
of time; tilt 23.439 degrees, long axis about 47 degrees, width about 7.7 degrees; Mars gives a teardrop, Jupiter
(tilt about 3 degrees) roughly an ellipse.

Our model (own code): mean anomaly -> Kepler's equation -> true anomaly -> ecliptic longitude -> right ascension and
declination; the equation of time is mean longitude minus right ascension. Eccentricity and the perihelion longitude
are our own inputs (Earth 0.0167 and 283 degrees, about 13 days after the December solstice; Mars and Jupiter values
are approximate and ours, not from the article).

Run: python3 analemma.py --out analemma.png      (numpy + matplotlib, a few seconds)
"""
import argparse, sys, time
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
ap.add_argument("--out", default="analemma.png")
args = ap.parse_args()

def kepler(M, e):
    E = M.copy()
    for _ in range(50):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return E
def analemma(tilt_deg, e, peri_deg, n=2000):
    """Return (equation-of-time angle in degrees, declination in degrees, true anomaly, radius) over one orbit."""
    M = np.linspace(0, 2 * np.pi, n, endpoint=False)
    E = kepler(M, e)
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
    r = 1 - e * np.cos(E)
    w, eps = np.radians(peri_deg), np.radians(tilt_deg)
    lam = nu + w                                               # true ecliptic longitude of the Sun
    ra = np.arctan2(np.cos(eps) * np.sin(lam), np.cos(lam))
    dec = np.degrees(np.arcsin(np.sin(eps) * np.sin(lam)))
    eot = np.degrees((M + w - ra + np.pi) % (2 * np.pi) - np.pi)
    return eot, dec, nu, r, M

def crossings(x, y):
    P = np.stack([x, y], 1); n = len(P)
    hits = []
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        for j in range(i + 2, n):
            if (j + 1) % n == i:
                continue
            c, d = P[j], P[(j + 1) % n]
            den = (b[0] - a[0]) * (d[1] - c[1]) - (b[1] - a[1]) * (d[0] - c[0])
            if den == 0:
                continue
            t = ((c[0] - a[0]) * (d[1] - c[1]) - (c[1] - a[1]) * (d[0] - c[0])) / den
            u = ((c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0])) / den
            if 0 < t < 1 and 0 < u < 1:
                hits.append((i, j))
    return hits
def lobes(x, y):
    """Split a figure-eight at its crossing and return the two loop areas (north loop first)."""
    hits = crossings(x[::4], y[::4])
    if len(hits) != 1:
        return None
    i, j = (4 * hits[0][0], 4 * hits[0][1])
    def area(ix):
        xs, ys = x[ix], y[ix]
        return 0.5 * abs(np.dot(xs, np.roll(ys, 1)) - np.dot(ys, np.roll(xs, 1)))
    inner = np.arange(i + 1, j + 1); outer = np.r_[np.arange(j + 1, len(x)), np.arange(0, i + 1)]
    A1, A2 = area(inner), area(outer)
    north = A1 if y[inner].mean() > y[outer].mean() else A2
    south = A2 if north == A1 else A1
    return north, south

# [1] Kepler: the solver satisfies its equation and the orbit sweeps equal areas in equal times
M = np.linspace(0, 2 * np.pi, 2000, endpoint=False)
E = kepler(M, 0.0167)
res = np.abs(E - 0.0167 * np.sin(E) - M).max()
_, _, nu, r, _ = analemma(23.439, 0.0167, 283.0)
dnu = np.diff(np.unwrap(nu)); r_mid = 0.5 * (r[1:] + r[:-1])
sweep = r_mid ** 2 * dnu
check(1, "Kepler's equation is solved and equal times sweep equal areas", res < 1e-12 and sweep.std() / sweep.mean() < 1e-4,
      f"residual {res:.1e}; swept area varies by {sweep.std() / sweep.mean():.1e} (relative)")

# [2] Earth's analemma: about 47 degrees tall and 7.7 wide (article), a figure-eight with one crossing
ex, dy, *_ = analemma(23.439, 0.0167, 283.0)
height, width = np.ptp(dy), np.ptp(ex)
nx = len(crossings(ex[::4], dy[::4]))
check(2, "Earth: about 47 degrees tall, about 7.7 wide, crossing itself once", abs(height - 46.88) < 0.01 and abs(width - 7.7) < 0.15 and nx == 1,
      f"height {height:.2f} (2 x tilt 46.88), width {width:.2f} degrees = {width * 4:.1f} min of time, {nx} crossing")

# [3] unequal lobes: the southern (December) lobe is the big one
ln, ls = lobes(ex, dy)
check(3, "the lobes are unequal; the southern one is much larger", ls > 2 * ln, f"north lobe {ln:.2f}, south lobe {ls:.2f} square degrees (ratio {ls / ln:.2f})")

# [4] tilt alone (circular orbit): equal lobes
tx, ty, *_ = analemma(23.439, 0.0, 283.0)
tn, ts = lobes(tx, ty)
check(4, "tilt alone gives a symmetric figure-eight with equal lobes", abs(tn / ts - 1) < 0.01, f"lobe ratio {tn / ts:.4f}; width {np.ptp(tx):.2f} degrees")

# [5] eccentricity alone (no tilt): a straight east-west line on the celestial equator
qx, qy, *_ = analemma(0.0, 0.0167, 283.0)
check(5, "eccentricity alone gives a straight east-west line", np.abs(qy).max() < 1e-12 and np.ptp(qx) > 1.5,
      f"declination never leaves {np.abs(qy).max():.1e}; east-west span {np.ptp(qx):.2f} degrees")

# [6] the equation of time: our Kepler model against the common approximation used in sundial.py
days = M / (2 * np.pi) * 365.2422                               # days since perihelion
eot_min = ex * 4
doy = (days + 3.0) % 365.2422                                  # perihelion on about 3 January (13 days after the solstice)
B = np.radians(360 * (doy - 81) / 364)
approx = 9.87 * np.sin(2 * B) - 7.53 * np.cos(B) - 1.5 * np.sin(B)
check(6, "the Kepler equation of time ranges about -14 to +16.5 min and follows the common approximation within 1.5 min", 16.0 < eot_min.max() < 16.8 and -14.6 < eot_min.min() < -13.9 and np.abs(eot_min - approx).max() < 1.5,
      f"max {eot_min.max():.2f}, min {eot_min.min():.2f} min; largest gap to the approximation {np.abs(eot_min - approx).max():.2f} min")

# [7] the lobe difference comes from where perihelion sits: at an equinox the lobes match
ax0, ay0, *_ = analemma(23.439, 0.0167, 0.0)
an, as_ = lobes(ax0, ay0)
check(7, "with perihelion at the equinox the lobes are equal; at Earth's 283 degrees they are not", abs(an / as_ - 1) < 0.02 and abs(ln / ls - 1) > 0.3,
      f"lobe ratio {an / as_:.3f} with perihelion at the equinox vs {ln / ls:.3f} for Earth")

# [8] other planets with our approximate values: Mars a teardrop (no crossing), Jupiter an oval (no crossing)
mx, my, *_ = analemma(25.19, 0.0934, 251.0)
jx, jy, *_ = analemma(3.13, 0.0489, 15.0)
nm, nj = len(crossings(mx[::4], my[::4])), len(crossings(jx[::4], jy[::4]))
check(8, "Mars (tilt 25.2, e 0.093) makes a loop without a crossing (teardrop); Jupiter (3.1, 0.049) an oval", nm == 0 and nj == 0 and np.ptp(jx) > np.ptp(jy),
      f"crossings Mars {nm}, Jupiter {nj}; Jupiter {np.ptp(jx):.1f} wide x {np.ptp(jy):.1f} tall degrees")

# ---------- render ----------
fig = plt.figure(figsize=(16, 9), facecolor="#0f1a2b")
def panel(rect, x, y, title, col="#ffd27a", mark=True):
    ax = fig.add_axes(rect, facecolor="#0f1a2b")
    ax.plot(x, y, color=col, lw=1.6)
    if mark:
        idx = np.linspace(0, len(x) - 1, 52).astype(int)
        ax.scatter(x[idx], y[idx], s=10, color=col, zorder=3)
    ax.set_aspect("equal"); ax.tick_params(colors="#a9b7c9", labelsize=8)
    for s in ax.spines.values():
        s.set_color("#33445c")
    ax.set_title(title, color="#e9eef5", fontsize=10)
    ax.set_xlabel("sun ahead of mean time (degrees)", color="#a9b7c9", fontsize=8)
    return ax
ax = panel([0.03, 0.08, 0.22, 0.86], ex, dy, "Earth (our Kepler model)")
ax.set_ylabel("declination (degrees)", color="#a9b7c9")
panel([0.28, 0.08, 0.14, 0.86], tx, ty, "tilt only: equal lobes", "#8fd0ff")
panel([0.45, 0.4, 0.2, 0.2], qx, qy + 0, "eccentricity only: a line", "#ff9b8f")
panel([0.45, 0.08, 0.2, 0.28], jx, jy, "Jupiter (our values): oval", "#c8b6ff")
panel([0.45, 0.65, 0.2, 0.3], ax0, ay0, "perihelion at the equinox", "#9be3b0")
ax = panel([0.70, 0.08, 0.27, 0.86], mx, my, "Mars (our values): teardrop", "#ff8a5c")
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
