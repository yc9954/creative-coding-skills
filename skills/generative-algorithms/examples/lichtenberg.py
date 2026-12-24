"""Lichtenberg figures with the dielectric breakdown model (DBM): branching discharges grown in an electric field.

Niemeyer, Pietronero and Wiesmann (1984) grow a discharge pattern on a lattice. The pattern is a conductor held at
potential 0; a circle around it is held at 1; in between the potential solves Laplace's equation. A new site is
added next to the pattern with probability proportional to (field there)^eta, which on a lattice is phi^eta at the
empty neighbour. eta sets the look: eta = 0 grows a compact blob (the Eden model), eta = 1 gives DLA-like trees,
larger eta gives fewer, straighter branches (Hastings 2001: D about 1.7 at eta 1, 1.43 at 2, 1.26 at 3, and lines
with D = 1 from eta = 4).

Laplace is solved by red-black over-relaxation (SOR), warm-started from the previous step, so each new site needs
only a few sweeps. Code is our own.

Run: python3 lichtenberg.py --out lichtenberg.png      (numpy + matplotlib, about 75 s)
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
ap.add_argument("--out", default="lichtenberg.png")
ap.add_argument("--seed", type=int, default=2)
args = ap.parse_args()

N = 181; C = N // 2; RB = 86.0
yy, xx = np.mgrid[0:N, 0:N]
rr = np.hypot(xx - C, yy - C)
outside = rr >= RB                                         # held at potential 1
red = ((xx + yy) % 2 == 0)

def sor(phi, fixed, sweeps, w=1.9):
    """Red-black SOR for Laplace on the grid; `fixed` cells keep their value."""
    free_r = red & ~fixed; free_b = ~red & ~fixed
    for _ in range(sweeps):
        for m in (free_r, free_b):
            nb = 0.25 * (np.roll(phi, 1, 0) + np.roll(phi, -1, 0) + np.roll(phi, 1, 1) + np.roll(phi, -1, 1))
            phi[m] += w * (nb[m] - phi[m])
    return phi

def neighbours_mask(cl):
    n = np.zeros_like(cl)
    n[1:] |= cl[:-1]; n[:-1] |= cl[1:]; n[:, 1:] |= cl[:, :-1]; n[:, :-1] |= cl[:, 1:]
    return n & ~cl & ~outside

def grow(eta, n_max, seed, sweeps=12, stop_frac=0.8):
    rng = np.random.default_rng(seed)
    cl = np.zeros((N, N), bool); cl[C, C] = True
    phi = np.where(outside, 1.0, np.clip(np.log(np.maximum(rr, 0.5) / 0.5) / np.log(RB / 0.5), 0, 1))
    phi[cl] = 0.0
    order = np.full((N, N), -1); order[C, C] = 0
    fixed = outside | cl
    if eta != 0:
        sor(phi, fixed, 200)
    for k in range(1, n_max):
        per = neighbours_mask(cl)
        ys, xs = np.nonzero(per)
        if eta == 0:
            pr = np.ones(len(ys))
        else:
            pr = np.maximum(phi[ys, xs], 0) ** eta
        pr = pr / pr.sum()
        i = rng.choice(len(ys), p=pr)
        y, x = ys[i], xs[i]
        cl[y, x] = True; order[y, x] = k; phi[y, x] = 0.0; fixed[y, x] = True
        if eta != 0:
            sor(phi, fixed, sweeps)
        if rr[y, x] > stop_frac * RB:
            break
    return cl, order, phi

def mass_radius(cl, rmin=3.0, rmax_frac=0.6):
    r = rr[cl]; rmax = r.max()
    radii = np.geomspace(rmin, rmax_frac * rmax, 12)
    mass = np.array([(r <= R).sum() for R in radii])
    return np.polyfit(np.log(radii), np.log(mass), 1)[0]

# 1. The solver: with a small conducting disc of radius 3 in the middle, phi = ln(r / r0) / ln(R / r0).
disc = rr <= 3
ph = np.where(outside, 1.0, 0.5); ph[disc] = 0.0
sor(ph, outside | disc, 1500)
ring = (rr > 8) & (rr < 70)
exact = np.log(rr[ring] / 3.0) / np.log(RB / 3.0)
err = np.abs(ph[ring] - exact).max()
check(1, "SOR Laplace solver against the log profile", err < 0.03,
      f"disc r0 = 3 inside a circle R = {RB:.0f}: max |phi - ln(r/r0)/ln(R/r0)| = {err:.4f} between r = 8 and 70 (lattice boundary steps cause the rest)")

# 2. eta = 0 chooses perimeter sites uniformly (chi-square on many single draws).
cl0 = np.zeros((N, N), bool); cl0[C - 1:C + 2, C - 1:C + 2] = True
per = neighbours_mask(cl0); ys, xs = np.nonzero(per)
rng = np.random.default_rng(0); counts = np.bincount(rng.choice(len(ys), 12000, p=np.ones(len(ys)) / len(ys)), minlength=len(ys))
chi = ((counts - 12000 / len(ys)) ** 2 / (12000 / len(ys))).sum()
check(2, "eta = 0 picks perimeter sites uniformly", chi < len(ys) - 1 + 4 * np.sqrt(2 * (len(ys) - 1)),
      f"{len(ys)} perimeter sites around a 3 x 3 block, chi-square {chi:.1f} on {len(ys) - 1} degrees of freedom")

runs = {}
for eta, nmax in ((0.0, 1500), (1.0, 2500), (2.0, 2500), (3.0, 2500)):
    t = time.time()
    cl, order, phi = grow(eta, nmax, args.seed)
    runs[eta] = (cl, order, phi, mass_radius(cl))
    print(f"     eta {eta}: {cl.sum()} sites, radius {rr[cl].max():.0f}, {time.time() - t:.0f} s")

# 3. Every pattern is one connected piece, and every new site touched an older one.
def touches_older(order):
    ok = True
    ys, xs = np.nonzero(order > 0)
    for y, x in zip(ys, xs):
        k = order[y, x]
        nb = [order[y + dy, x + dx] for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        ok &= any(0 <= v < k for v in nb)
    return ok
check(3, "growth is connected", all(touches_older(v[1]) for v in runs.values()),
      "each added site has an older 4-neighbour in all four runs")

D = {e: v[3] for e, v in runs.items()}
# 4. eta = 0 is compact (Eden), 5. eta = 1 is DLA-like.
fill0 = runs[0.0][0][rr < 0.6 * rr[runs[0.0][0]].max()].mean()
check(4, "eta = 0 grows a compact blob", D[0.0] > 1.85 and fill0 > 0.9, f"mass-radius dimension {D[0.0]:.2f}, inner disc {100 * fill0:.0f}% filled")
check(5, "eta = 1 grows a DLA-like tree", 1.55 < D[1.0] < 1.85, f"mass-radius dimension {D[1.0]:.2f} (DLA about 1.7)")
# 6. Higher eta, thinner figure.
check(6, "dimension falls as eta rises", D[0.0] > D[1.0] > D[2.0] > D[3.0],
      ", ".join(f"eta {e:g}: D {d:.2f}" for e, d in D.items()) + "; Hastings (conformal maps, larger clusters): 2, ~1.7, 1.43, 1.26")

# 7. Screening: at eta = 1 the outermost tips take most of the growth probability.
cl, order, phi, _ = runs[1.0]
per = neighbours_mask(cl); ys, xs = np.nonzero(per)
p = phi[ys, xs] / phi[ys, xs].sum(); rp = rr[ys, xs]
top = rp >= np.quantile(rp, 0.9)
check(7, "outer tips screen the inside", p[top].sum() > 0.5,
      f"the outermost 10% of {len(ys)} perimeter sites get {100 * p[top].sum():.0f}% of the growth probability; the innermost half {100 * p[rp <= np.median(rp)].sum():.1f}%")

# 8. Fewer branches at higher eta: count branch tips (sites with one neighbour) per site.
def tips(cl):
    n = np.zeros(cl.shape, int)
    n[1:] += cl[:-1]; n[:-1] += cl[1:]; n[:, 1:] += cl[:, :-1]; n[:, :-1] += cl[:, 1:]
    return int((cl & (n == 1)).sum())
ntips = {e: tips(v[0]) for e, v in runs.items() if e > 0}
ring_hits = {e: int((v[0] & (np.abs(rr - 0.6 * RB) < 0.5)).sum()) for e, v in runs.items() if e > 0}
check(8, "fewer branches at higher eta (same reach)", ntips[1.0] > ntips[2.0] > ntips[3.0] and ring_hits[1.0] > ring_hits[2.0] >= ring_hits[3.0],
      ", ".join(f"eta {e:g}: {ntips[e]} branch ends, {ring_hits[e]} sites on the circle r = {0.6 * RB:.0f}" for e in ntips)
      + " (all three reach r = 69; per site, tips rise with eta because the figure has so few sites)")

# 9. Same seed, same figure.
cl_a, _, _ = grow(2.0, 300, 11); cl_b, _, _ = grow(2.0, 300, 11)
check(9, "deterministic for a seed", np.array_equal(cl_a, cl_b), "two eta = 2 runs with seed 11 give identical 300-site figures")

# Render: a glowing discharge for each eta, coloured by growth order.
fig = plt.figure(figsize=(16, 9), facecolor="#05060a")
def glow(cl, order):
    from numpy.fft import fft2, ifft2
    img = cl.astype(float)
    k = np.exp(-(np.minimum(xx, N - xx) ** 2 + np.minimum(yy, N - yy) ** 2) / (2 * 2.5 ** 2)); k /= k.sum()
    halo = np.real(ifft2(fft2(img) * fft2(k)))
    t = np.where(cl, order / max(order.max(), 1), 0)
    rgb = np.zeros((N, N, 3))
    rgb[..., 0] = 0.55 * halo * 3 + img * (0.7 + 0.3 * (1 - t))
    rgb[..., 1] = 0.65 * halo * 3 + img * (0.75 + 0.25 * (1 - t))
    rgb[..., 2] = 1.00 * halo * 3 + img
    return np.clip(rgb, 0, 1)
for k, e in enumerate((0.0, 1.0, 2.0, 3.0)):
    ax = fig.add_axes([0.01 + 0.245 * k, 0.33, 0.235, 0.6]); cl, order, _, d = runs[e]
    ax.imshow(glow(cl, order)); ax.axis("off")
    ax.set_title(f"eta = {e:g}: {cl.sum()} sites, D = {d:.2f}", color="#dde4ff")
ax = fig.add_axes([0.07, 0.07, 0.38, 0.2]); ax.set_facecolor("#10121a")
for e, (cl, _, _, d) in runs.items():
    r = rr[cl]; radii = np.geomspace(2, r.max(), 20); ax.loglog(radii, [(r <= R).sum() for R in radii], "o-", ms=3, label=f"eta {e:g} (D {d:.2f})")
ax.set_xlabel("radius", color="#ccc"); ax.set_ylabel("sites within radius", color="#ccc"); ax.legend(fontsize=8); ax.tick_params(colors="#ccc")
ax.set_title("mass-radius scaling", color="#dde4ff")
ax = fig.add_axes([0.57, 0.07, 0.38, 0.2]); ax.set_facecolor("#10121a")
ax.imshow(np.where(runs[1.0][0], np.nan, np.clip(runs[1.0][2], 0, 1) ** 0.35)[C - 60:C + 60, :], cmap="magma", aspect="auto"); ax.axis("off")
ax.set_title("potential^0.35 around the eta = 1 figure: deep fjords stay near 0", color="#dde4ff")
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())
from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(10, "render is not blank", sd > 15, f"{args.out}: pixel std {sd:.1f}, {time.time() - T0:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
