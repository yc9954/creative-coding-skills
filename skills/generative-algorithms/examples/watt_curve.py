"""Watt's curve: the midpoint of a rod of length 2c whose ends ride on two
circles of radius b centred at (-a, 0) and (a, 0).

Checks (d^2 = a^2 + b^2 - c^2 as on the Wikipedia page):
 1. one sextic: the traced midpoints fit a single degree-6 polynomial and
    no degree-5 one, on three parameter sets
 2. existence and the origin: no points unless a < b + c and c < a + b;
    the curve reaches the origin when b < a + c and stays away when
    b > a + c; at b = a + c the page reports a quadruple point, measured
    here as two branches touching with a common vertical tangent (lowest
    terms of the fitted sextic a perfect square, multiplicity 2)
 3. special cases: a = c, b = sqrt2 c is the lemniscate of Bernoulli;
    d = b (a = c) splits into a circle of radius b and a Booth curve
    (x^2+y^2)^2 = p x^2 + q y^2; d = 0 is a figure eight with a horizontal
    tangent at the origin (a = c always gives d = b, so the lemniscate is
    the curve left after removing the circle)
 4. the page's shapes: double points at +-d for 0 < d < b, acnodes there
    (sextic vanishes, no curve nearby) for d > b, two loops crossing at
    +-d when b > a + c and a < c, two ovals off the x axis when a > c
 5. straight line: when a^2 = b^2 + c^2 (right triangle, a the hypotenuse)
    the branch through the origin leaves its tangent like x^5 instead of
    x^3, the reason Watt's linkage draws a near-straight line
 6. render
"""
import argparse, math, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

NCHECK = 6
fails = 0
def check(k, name, ok, msg):
    global fails
    print(f"[{k}/{NCHECK}] {name}: {'ok' if ok else 'FAIL'} ({msg})")
    if not ok: fails += 1

def watt(a, b, c, n=20000):
    out = []; C2 = np.array([a, 0.0])
    for ph in np.linspace(0, 2*math.pi, n, endpoint=False):
        A = np.array([-a + b*math.cos(ph), b*math.sin(ph)])
        d = np.linalg.norm(C2 - A); r0, r1 = 2*c, b
        if d > r0 + r1 or d < abs(r0 - r1) or d == 0: continue
        l = (r0*r0 - r1*r1 + d*d)/(2*d); h = math.sqrt(max(r0*r0 - l*l, 0.0))
        e = (C2 - A)/d; base = A + l*e; perp = np.array([-e[1], e[0]])
        for s in (1, -1): out.append((A + base + s*h*perp)/2)
    return np.array(out).reshape(-1, 2)

def mono(Z, deg, scale):
    x, y = Z[:, 0]/scale, Z[:, 1]/scale
    return np.array([x**i * y**j for i in range(deg + 1) for j in range(deg + 1 - i)]).T
def svals(Z, deg):
    M = mono(Z, deg, np.max(np.abs(Z))); M = M/np.linalg.norm(M, axis=0)
    return np.linalg.svd(M, compute_uv=False)
def sextic(Z):
    sc = np.max(np.abs(Z)); M = mono(Z, 6, sc); nrm = np.linalg.norm(M, axis=0)
    v = np.linalg.svd(M/nrm, full_matrices=False)[2][-1]/nrm
    return lambda P: float((mono(np.atleast_2d(np.asarray(P, float)), 6, sc) @ v)[0]) / np.max(np.abs(v))
def components(Z, grid=500):
    lo, hi = Z.min(0) - 1e-9, Z.max(0) + 1e-9
    ij = np.floor((Z - lo)/(hi - lo).max()*grid).astype(int)
    cells = set(map(tuple, ij)); seen = set(); count = 0
    for cl in cells:
        if cl in seen: continue
        count += 1; stack = [cl]; seen.add(cl)
        while stack:
            x, y = stack.pop()
            for dx in (-2, -1, 0, 1, 2):
                for dy in (-2, -1, 0, 1, 2):
                    nb = (x + dx, y + dy)
                    if nb in cells and nb not in seen: seen.add(nb); stack.append(nb)
    return count
def dist_to(Z, p): return float(np.min(np.hypot(Z[:, 0] - p[0], Z[:, 1] - p[1]))) if len(Z) else math.inf

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="watt_curve.png")
args = ap.parse_args(); t0 = time.time()

# 1. sextic
sets = [(1.0, 1.2, 0.8), (1.25, 1.0, 0.75), (0.5, 2.0, 0.8)]
s6 = [svals(watt(*p), 6) for p in sets]; s5 = [svals(watt(*p), 5)[-1] for p in sets]
check(1, "one sextic", all(s[-1] < 1e-12 and s[-2] > 1e-7 for s in s6) and min(s5) > 1e-5,
      "; ".join(f"{p}: deg-6 smallest {s[-1]:.1e}, next {s[-2]:.1e}, deg-5 smallest {q:.1e}" for p, s, q in zip(sets, s6, s5)))

# 2. existence and the origin
empty = [len(watt(*p, n=4000)) for p in ((2.0, 0.8, 0.9), (0.4, 0.5, 1.0))]   # a > b + c ; c > a + b
reach = {p: dist_to(watt(*p, n=40000), (0, 0)) for p in ((1.0, 1.2, 0.8), (1.0, 1.2, 1.3), (0.5, 2.0, 0.8))}
def mult_at_origin(Z):
    """lowest total degree with a non-negligible coefficient in the fitted sextic"""
    sc = np.max(np.abs(Z)); M = mono(Z, 6, sc); nrm = np.linalg.norm(M, axis=0)
    v = np.linalg.svd(M/nrm, full_matrices=False)[2][-1]/nrm; v = v/np.max(np.abs(v))
    degs = np.array([i + j for i in range(7) for j in range(7 - i)])
    per = [float(np.max(np.abs(v[degs == k]))) for k in range(7)]
    i2 = {(i, j): k for k, (i, j) in enumerate((i, j) for i in range(7) for j in range(7 - i))}
    q2 = (v[i2[(2, 0)]], v[i2[(1, 1)]], v[i2[(0, 2)]])            # x^2, xy, y^2
    return next(k for k in range(7) if per[k] > 1e-8), per, q2
pq = (0.5, 1.3, 0.8)                                                          # b = a + c
mq, perq, q2q = mult_at_origin(watt(*pq, n=40000))
m2, per2, q22 = mult_at_origin(watt(1.0, 1.2, 0.8, n=40000))
disc = (q2q[1]**2 - 4*q2q[0]*q2q[2]) / max(abs(c) for c in q2q)**2   # 0: the quadratic part is a square
Zt = watt(*pq, n=100000); ring = Zt[np.abs(np.hypot(*Zt.T) - 0.05) < 1e-3]
angs = np.sort(np.degrees(np.arctan2(ring[:, 1], ring[:, 0]))); gaps = np.diff(np.r_[angs, angs[0] + 360])
crossings = int(np.sum(gaps > 3))
ok2 = (empty == [0, 0] and reach[(1.0, 1.2, 0.8)] < 2e-3 and reach[(1.0, 1.2, 1.3)] < 2e-3 and reach[(0.5, 2.0, 0.8)] > 0.1 and mq == 2 and m2 == 2 and abs(disc) < 1e-6 and crossings == 4)
check(2, "existence and origin", ok2,
      f"a > b + c and c > a + b: {empty} points; nearest approach to O: " + ", ".join(f"{p} {v:.1e}" for p, v in reach.items()) +
      f"; b = a + c: lowest terms of the fitted sextic at O are quadratic and a perfect square (discriminant {disc:.1e}), "
      f"x^2 coefficient share {abs(q2q[0])/max(abs(c) for c in q2q):.3f}, the circle r = 0.05 is crossed {crossings} times in two close pairs: "
      f"two branches touching with a vertical common tangent, multiplicity {mq}, not the page's quadruple point; b < a + c: multiplicity {m2}")

# 3. special cases
Zl = watt(1.0, math.sqrt(2), 1.0); Zl = Zl[np.abs(np.hypot(*Zl.T) - math.sqrt(2)) > 1e-9]   # drop the circle part (a = c)
r2 = np.sum(Zl**2, axis=1)
kfit = np.linalg.lstsq((Zl[:, 0]**2 - Zl[:, 1]**2)[:, None], r2**2, rcond=None)[0][0]
lem = np.max(np.abs(r2**2 - kfit*(Zl[:, 0]**2 - Zl[:, 1]**2)))
ab, bb = 0.6, 1.5                                      # a = c, so d = b
Zs = watt(ab, bb, ab); rr = np.hypot(*Zs.T)
on_circle = np.abs(rr - bb) < 1e-9; rest = Zs[~on_circle]
A_ = np.c_[rest[:, 0]**2, rest[:, 1]**2]; pq_ = np.linalg.lstsq(A_, np.sum(rest**2, axis=1)**2, rcond=None)[0]
booth = np.max(np.abs(A_ @ pq_ - np.sum(rest**2, axis=1)**2))
Z0 = watt(1.0, 0.75, 1.25, n=60000)                    # d = 0
near = Z0[(np.hypot(*Z0.T) < 0.03) & (np.hypot(*Z0.T) > 0.002)]
slope = float(np.max(np.abs(near[:, 1]/near[:, 0])))
ok3 = lem < 1e-12 and abs(kfit - 2.0) < 1e-9 and on_circle.sum() > 1000 and len(rest) > 1000 and booth < 1e-12 and slope < 0.05
check(3, "special cases", ok3,
      f"a = c, b = sqrt2 c: (x^2+y^2)^2 = {kfit:.9f} (x^2 - y^2) to {lem:.1e}; d = b: {on_circle.sum()} points on the circle r = b, "
      f"{len(rest)} on (x^2+y^2)^2 = {pq_[0]:.4f} x^2 + {pq_[1]:.4f} y^2 to {booth:.1e}; d = 0: |y/x| <= {slope:.3f} within 0.03 of O")

# 4. shapes
def dd(a, b, c): return math.sqrt(max(a*a + b*b - c*c, 0))
rows = []; ok4 = True
for name, p in (("0 < d < b", (1.0, 1.2, 1.3)), ("d > b", (1.0, 1.2, 0.8)), ("b > a+c, a < c", (0.5, 2.0, 0.8)), ("b > a+c, a > c", (0.8, 2.0, 0.5))):
    Z = watt(*p, n=40000); d = dd(*p); f6 = sextic(Z)
    near_d = dist_to(Z, (d, 0)); val = abs(f6((d, 0))); ncomp = components(Z)
    axis = Z[np.abs(Z[:, 1]) < 1e-3]; crosses = len(axis) > 0
    rows.append(f"{name} {p}: d = {d:.3f}, curve to (d,0) {near_d:.1e}, sextic there {val:.1e}, pieces {ncomp}, meets x axis {crosses}")
    if name == "0 < d < b": ok4 &= near_d < 2e-3 and d < p[1]
    if name == "d > b": ok4 &= near_d > 0.05 and val < 1e-8
    if name == "b > a+c, a < c": ok4 &= near_d < 2e-3 and dist_to(Z, (0, 0)) > 0.1
    if name == "b > a+c, a > c": ok4 &= not crosses and ncomp == 2
check(4, "shapes", ok4, "; ".join(rows))

# 5. straight line
def tangent_power(Z):
    near = Z[(np.hypot(*Z.T) < 0.3) & (np.hypot(*Z.T) > 1e-6)]
    ang = np.mod(np.arctan2(near[:, 1], near[:, 0]), math.pi)
    small = np.hypot(*near.T) < 0.05
    h, e = np.histogram(ang[small], bins=180, range=(0, math.pi)); k = np.argmax(h); t = (e[k] + e[k + 1])/2
    band = near[np.abs((ang - t + math.pi/2) % math.pi - math.pi/2) < 0.15]       # one branch
    cl = band[np.hypot(*band.T) < 0.02]
    t = math.atan2(*np.linalg.svd(cl, full_matrices=False)[2][0][::-1])
    R = np.array([[math.cos(t), math.sin(t)], [-math.sin(t), math.cos(t)]]); P = band @ R.T
    m = (np.abs(P[:, 0]) > 0.02) & (np.abs(P[:, 0]) < 0.25)
    return np.polyfit(np.log(np.abs(P[m, 0])), np.log(np.abs(P[m, 1]) + 1e-300), 1)[0], math.degrees(t) % 180
pw = {p: tangent_power(watt(*p, n=40000)) for p in ((1.25, 1.0, 0.75), (1.5, 1.2, 0.9), (1.0, 1.2, 0.8), (1.0, 1.25, 0.75))}
ok5 = all(abs(v[0] - 5) < 0.2 for p, v in pw.items() if abs(p[0]**2 - p[1]**2 - p[2]**2) < 1e-12) and \
      all(abs(v[0] - 3) < 0.2 for p, v in pw.items() if abs(p[0]**2 - p[1]**2 - p[2]**2) > 1e-3)
check(5, "straight line", ok5, "; ".join(f"{p}{' a^2 = b^2 + c^2' if abs(p[0]**2 - p[1]**2 - p[2]**2) < 1e-12 else ''}: "
                                       f"gap to tangent ~ x^{v[0]:.2f} (tangent at {v[1]:.1f} deg)" for p, v in pw.items()))

# 6. render
fig, axs = plt.subplots(2, 3, figsize=(15, 9), facecolor="#101318")
panels = [("lemniscate: a = c, b = sqrt2 c", (1.0, math.sqrt(2), 1.0)), ("pretzel: 0 < d < b", (1.0, 1.2, 1.3)),
          ("figure eight, acnodes at +-d", (1.0, 1.2, 0.8)), ("two loops crossing at +-d", (0.5, 2.0, 0.8)),
          ("two ovals off the axis", (0.8, 2.0, 0.5)), ("Watt linkage: a^2 = b^2 + c^2", (1.25, 1.0, 0.75))]
w = np.linspace(0, 2*math.pi, 200)
for ax, (title, p) in zip(axs.flat, panels):
    ax.set_facecolor("#101318"); ax.set_aspect("equal"); ax.tick_params(colors="#9aa0a6")
    for sp in ax.spines.values(): sp.set_color("#3a3f47")
    a, b, c = p; Z = watt(*p, n=12000)
    for s in (-1, 1): ax.plot(s*a + b*np.cos(w), b*np.sin(w), color="#3a3f47", lw=1)
    ax.scatter(Z[:, 0], Z[:, 1], s=0.3, color="#f5a623")
    d = dd(*p)
    if title.startswith(("pretzel", "figure", "two loops")): ax.plot([-d, d], [0, 0], "o", color="#ef5350", ms=4)
    if title.startswith("Watt"):
        Cc = np.array([a, 0.0])
        for ph in np.linspace(1.2, 2.6, 50):
            A = np.array([-a + b*math.cos(ph), b*math.sin(ph)]); dist = np.linalg.norm(Cc - A)
            l = (4*c*c - b*b + dist*dist)/(2*dist)
            if 4*c*c - l*l > 0: break
        e = (Cc - A)/dist; B = A + l*e + math.sqrt(4*c*c - l*l)*np.array([-e[1], e[0]])
        for P_, Q_ in ((np.array([-a, 0]), A), (A, B), (B, Cc)): ax.plot([P_[0], Q_[0]], [P_[1], Q_[1]], color="#4ecdc4", lw=2)
        ax.plot(*((A + B)/2), "o", color="#ef5350", ms=5)
    ax.set_title(title + f"  (a, b, c) = ({a:g}, {b:.3g}, {c:g})", color="#e6e6e6", fontsize=10)
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt = time.time() - t0
check(6, "render", std > 15 and dt < 300, f"pixel std {std:.1f}, {dt:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
