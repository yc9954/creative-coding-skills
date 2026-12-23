"""Electric and magnetic field lines: trace them, seed them, and read them honestly.

A field line is an integral curve of the field direction: dx/ds = F/|F|. We step it with RK4 at a fixed
arc length h, start lines on positive charges, and stop them on a negative charge, at a null point,
outside the box, or after a full loop (magnetic lines close on themselves).

The part most drawings get wrong is the seeding. "The number of lines is proportional to the charge" is
only true when each line carries the same flux. For 3D point charges drawn in a plane through their axis,
that means equal steps in cos(theta) around each charge, not equal steps in theta; equal angles is the
right rule only for 2D (line-charge) fields. Check 4 measures the difference: with +4q and -q the line that
separates the lines caught by -q from the ones that escape leaves +4q at 60 degrees in 3D and at 45 in 2D.

Run: python3 field_lines.py --out field_lines.png      (numpy + matplotlib, about 10 s)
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

# ---------------------------------------------------------------- fields (charges: list of (q, x, y))
def e_field(p, charges, dim=3):
    """Field at points p (..., 2) in the plane z = 0. dim 3: point charges (1/r^2), dim 2: line charges (1/r)."""
    p = np.asarray(p, float)
    E = np.zeros(p.shape)
    for q, x, y in charges:
        d = p - (x, y)
        r2 = (d * d).sum(-1, keepdims=True)
        E += q * d / (r2 ** 1.5 if dim == 3 else r2)
    return E

def potential(p, charges, dim=3):
    p = np.asarray(p, float)
    V = np.zeros(p.shape[:-1])
    for q, x, y in charges:
        r = np.hypot(p[..., 0] - x, p[..., 1] - y)
        V += q / r if dim == 3 else -q * np.log(r)
    return V

def b_wires(p, wires):
    """Magnetic field of long straight wires along z (current I at (x, y)): B = I z^ x d / |d|^2."""
    p = np.asarray(p, float)
    B = np.zeros(p.shape)
    for I, x, y in wires:
        d = p - (x, y)
        r2 = (d * d).sum(-1, keepdims=True)
        B += I * np.concatenate([-d[..., 1:2], d[..., 0:1]], -1) / r2
    return B

# ---------------------------------------------------------------- tracer
def trace(field, p0, h=0.01, sinks=(), sink_r=0.04, box=4.0, max_steps=4000, close_loop=False, sign=1.0):
    """RK4 along the unit field direction. Returns (points, reason)."""
    def u(p):
        f = field(p) * sign
        n = math.hypot(f[0], f[1])
        return None if n < 1e-9 else f / n
    p = np.array(p0, float)
    pts = [p.copy()]
    for i in range(max_steps):
        k1 = u(p)
        if k1 is None:
            return np.array(pts), "null"
        k2 = u(p + 0.5 * h * k1); k3 = u(p + 0.5 * h * k2) if k2 is not None else None
        k4 = u(p + h * k3) if k3 is not None else None
        if k4 is None:
            return np.array(pts), "null"
        p = p + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        pts.append(p.copy())
        for j, (sx, sy) in enumerate(sinks):
            if math.hypot(p[0] - sx, p[1] - sy) < sink_r:
                return np.array(pts), f"sink{j}"
        if abs(p[0]) > box or abs(p[1]) > box:
            return np.array(pts), "out"
        if close_loop and i > 20 and math.hypot(p[0] - p0[0], p[1] - p0[1]) < 0.6 * h:
            return np.array(pts), "closed"
    return np.array(pts), "max"

def seeds(q_abs, n_per_unit, around=(0.0, 0.0), r0=0.05, dim=3, axis_angle=0.0, n=None):
    """Launch angles for equal-flux lines from a charge, in the plane through the axis (angle axis_angle).
    dim 3: theta_k with cos(theta_k) evenly spaced (equal flux per cone, both half-planes);
    dim 2: theta evenly spaced."""
    n = n or max(2, int(round(q_abs * n_per_unit)))
    if dim == 2:
        th = (np.arange(n) + 0.5) / n * 2 * np.pi
    else:
        half = n // 2
        c = 1 - (np.arange(half) + 0.5) / half * 2          # cos theta in (1, -1), equal flux cones
        t = np.arccos(c)
        th = np.concatenate([t, -t])
    th = th + axis_angle
    return [(around[0] + r0 * math.cos(a), around[1] + r0 * math.sin(a), a) for a in th]

def lines_from(charges, n_per_unit, dim=3, **kw):
    sinks = [(x, y) for q, x, y in charges if q < 0]
    out = []
    for q, x, y in charges:
        if q <= 0:
            continue
        others = [(qq, xx, yy) for qq, xx, yy in charges if (xx, yy) != (x, y)]
        ax = 0.0 if not others else math.atan2(others[0][2] - y, others[0][1] - x)
        for sx, sy, a in seeds(q, n_per_unit, (x, y), dim=dim, axis_angle=ax):
            pts, why = trace(lambda p: e_field(p, charges, dim), (sx, sy), sinks=sinks, **kw)
            out.append((pts, why, a - ax))
    return out

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="field_lines.png")
args = ap.parse_args()

# 1. Coulomb field and potential agree: E = -grad V (central differences), both for 3D and 2D charges.
cs = [(1.0, -0.5, 0.0), (-1.0, 0.5, 0.0), (0.5, 0.2, 0.7)]
rng = np.random.default_rng(1)
P = rng.uniform(-1.5, 1.5, (200, 2))
P = P[np.min([np.hypot(P[:, 0] - x, P[:, 1] - y) for _, x, y in cs], axis=0) > 0.2]
errs = []
for dim in (3, 2):
    eps = 1e-5
    gx = (potential(P + (eps, 0), cs, dim) - potential(P - (eps, 0), cs, dim)) / (2 * eps)
    gy = (potential(P + (0, eps), cs, dim) - potential(P - (0, eps), cs, dim)) / (2 * eps)
    E = e_field(P, cs, dim)
    errs.append(np.max(np.abs(E + np.stack([gx, gy], -1)) / (1 + np.abs(E))))
check(1, "field is minus the potential gradient", max(errs) < 1e-6,
      f"max relative error 3D {errs[0]:.1e}, 2D {errs[1]:.1e} over {len(P)} points")

# 2. RK4 tracing converges at fourth order: endpoint of one dipole line at h vs h/2 vs h/4.
dip = [(1.0, -0.5, 0.0), (-1.0, 0.5, 0.0)]
fd = lambda p: e_field(p, dip)
p0 = (-0.5 + 0.3 * math.cos(1.0), 0.3 * math.sin(1.0))   # nearer the charge the curvature needs smaller h
def arc_end(h, L=0.8):
    p = np.array(p0, float)
    def u(q):
        f = fd(q); return f / math.hypot(*f)
    for _ in range(int(round(L / h))):
        k1 = u(p); k2 = u(p + .5 * h * k1); k3 = u(p + .5 * h * k2); k4 = u(p + h * k3)
        p = p + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    return p
e1 = np.linalg.norm(arc_end(0.04) - arc_end(0.02)); e2 = np.linalg.norm(arc_end(0.02) - arc_end(0.01))
order = math.log2(e1 / e2)
check(2, "RK4 tracer error shrinks ~16x per halving", order > 3.7, f"observed order {order:.2f} ({e1:.1e} -> {e2:.1e})")

# 3. Dipole: every line from + ends on -, except the one aimed straight away from - along the axis.
dl = lines_from(dip, 24, dim=3, h=0.01, box=6.0, max_steps=6000)
ends = [w for _, w, _ in dl]
caught = sum(w == "sink0" for w in ends)
far = [abs(a) for _, w, a in dl if w != "sink0"]
check(3, "dipole lines end on the negative charge", caught >= len(dl) - 2 and all(a > 2.6 for a in far),
      f"{caught}/{len(dl)} caught" + (f"; the rest leave at {[round(math.degrees(a)) for a in far]} deg from the axis "
      "(a box of 6 cuts the widest loops)" if far else " (seeds sit between the axis directions, so no line leaves straight backwards)"))

# 4. +4q and -q: the separating line. Flux theory: 3D 1 - cos(theta) = 2 * (1/4) -> 60 deg; 2D theta = pi/4 -> 45.
def caught_by_minus(theta, dim):
    cs4 = [(4.0, 0.0, 0.0), (-1.0, 1.0, 0.0)]
    p = (0.01 * math.cos(theta), 0.01 * math.sin(theta))
    _, why = trace(lambda q: e_field(q, cs4, dim), p, h=0.005, sinks=[(1.0, 0.0)], sink_r=0.03, box=12, max_steps=12000)
    return why == "sink0"
sep = {}
for dim in (3, 2):
    lo, hi = 0.2, 2.5                       # caught at lo, escapes at hi
    for _ in range(22):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if caught_by_minus(mid, dim) else (lo, mid)
    sep[dim] = math.degrees(0.5 * (lo + hi))
check(4, "separatrix angle follows flux, not angle", abs(sep[3] - 60) < 0.7 and abs(sep[2] - 45) < 0.7,
      f"3D point charges {sep[3]:.2f} deg (theory 60), 2D line charges {sep[2]:.2f} deg (theory 45)")

# 5. With equal-flux seeding, the share of +4q's lines caught by -q is 1/4 (3D cos seeding) in both pictures.
def share(dim, n=40):
    cs4 = [(4.0, 0.0, 0.0), (-1.0, 1.0, 0.0)]
    ls = lines_from(cs4, n / 4, dim=dim, h=0.01, box=8, max_steps=3000)
    return sum(w == "sink0" for _, w, _ in ls) / len(ls), len(ls)
s3, n3 = share(3); s2, n2 = share(2)
naive = sum(abs(a) < math.radians(sep[3]) for a in np.linspace(-np.pi, np.pi, 40, endpoint=False) + np.pi / 40) / 40
check(5, "equal-flux seeding sends 1/4 of the lines to -q", abs(s3 - 0.25) < 0.03 and abs(s2 - 0.25) < 0.03,
      f"3D cos seeding {s3:.3f} of {n3}, 2D even seeding {s2:.3f} of {n2}; even angles on a 3D field would give {naive:.3f}")

# 6. Null points: equal charges -> midpoint; +q at 0 and +4q at 1 -> x = 1/3 (|E| = 0 where q/x^2 = 4q/(1-x)^2).
def null_on_axis(cs, a, b):
    for _ in range(80):
        m = 0.5 * (a + b)
        if e_field(np.array([m, 0.0]), cs)[0] > 0: a = m
        else: b = m
    return 0.5 * (a + b)
n1 = null_on_axis([(1, 0, 0), (1, 1, 0)], 0.01, 0.99)
n2 = null_on_axis([(1, 0, 0), (4, 1, 0)], 0.01, 0.99)
pts, why = trace(lambda p: e_field(p, [(1, 0, 0), (1, 1, 0)]), (0.05, 0.0), h=0.01)
check(6, "null points where the fields cancel; axis lines stop there", abs(n1 - .5) < 1e-9 and abs(n2 - 1 / 3) < 1e-9 and why == "null"
      and abs(pts[-1][0] - 0.5) < 0.02, f"x = {n1:.6f} and {n2:.6f} (theory 1/3); the axis line from the first charge stops at x = {pts[-1][0]:.3f}")

# 7. Potential drops monotonically along every traced electric line (no line climbs back up).
mono = 0; tot = 0
for pts, _, _ in dl:
    V = potential(pts, dip)
    tot += 1; mono += np.all(np.diff(V) < 1e-12)
check(7, "potential falls along every line", mono == tot, f"{mono}/{tot} dipole lines strictly downhill")

# 8. Magnetic lines of two antiparallel wires close on themselves (divergence-free, curl at the wires).
wires = [(1.0, -0.6, 0.0), (-1.0, 0.6, 0.0)]
loops = []
for x0 in (-0.45, -0.3, -0.1, 0.1, 0.3, 0.45):
    pts, why = trace(lambda p: b_wires(p, wires), (x0, 0.0), h=0.005, box=20, max_steps=200000, close_loop=True)
    loops.append((pts, why))
closed = sum(w == "closed" for _, w in loops)
gap = max(np.linalg.norm(p[-1] - p[0]) for p, _ in loops)
check(8, "magnetic lines close into loops", closed == len(loops), f"{closed}/{len(loops)} closed, worst gap {gap:.4f}")

# 9. Lines never cross: test every pair of dipole lines for segment intersections away from the charges.
def segs(pts):
    pts = pts[::4]
    keep = np.min([np.hypot(pts[:, 0] - x, pts[:, 1] - y) for _, x, y in dip], axis=0) > 0.1
    s0, s1 = pts[:-1], pts[1:]
    return s0[keep[:-1] & keep[1:]], s1[keep[:-1] & keep[1:]]
def crossings(A, B):
    (a0, a1), (b0, b1) = A, B
    def orient(p, q, r):
        return (q[..., 0] - p[..., 0]) * (r[..., 1] - p[..., 1]) - (q[..., 1] - p[..., 1]) * (r[..., 0] - p[..., 0])
    P0, P1 = a0[:, None], a1[:, None]; Q0, Q1 = b0[None], b1[None]
    d1 = orient(P0, P1, Q0); d2 = orient(P0, P1, Q1); d3 = orient(Q0, Q1, P0); d4 = orient(Q0, Q1, P1)
    return int(np.sum((d1 * d2 < 0) & (d3 * d4 < 0)))
S = [segs(p) for p, _, _ in dl]
pairs = 0; hits = 0
for i in range(len(S)):
    for j in range(i + 1, len(S)):
        pairs += 1; hits += crossings(S[i], S[j])
check(9, "no two field lines cross", hits == 0, f"{pairs} pairs of dipole lines, {hits} crossings")

# ---------------------------------------------------------------- render
fig, axs = plt.subplots(2, 3, figsize=(15, 10), facecolor="#f4efe6")
def setup(a, title, lim=2.0):
    a.set_title(title, fontsize=10); a.set_aspect("equal"); a.set_xlim(-lim, lim); a.set_ylim(-lim, lim)
    a.set_xticks([]); a.set_yticks([]); a.set_facecolor("#fbf8f2")
def iso(a, cs, dim, lim):
    g = np.linspace(-lim, lim, 300)
    X, Y = np.meshgrid(g, g)
    V = potential(np.stack([X, Y], -1), cs, dim)
    lv = np.percentile(V, np.linspace(5, 95, 18))
    a.contour(X, Y, V, levels=np.unique(lv), colors="#9bb7c9", linewidths=0.6)
def charges(a, cs):
    for q, x, y in cs:
        a.add_patch(plt.Circle((x, y), 0.07 + 0.02 * abs(q), color="#c0392b" if q > 0 else "#2e5fa1", zorder=5))

a = axs[0, 0]; setup(a, "dipole: 24 equal-flux lines, equipotentials")
iso(a, dip, 3, 2.0)
for pts, w, _ in dl:
    a.plot(pts[:, 0], pts[:, 1], color="#333", lw=0.9)
charges(a, dip)

for a, dim, title in ((axs[0, 1], 3, "+4q and -q, point charges (cos seeding)"),
                      (axs[0, 2], 2, "+4q and -q, line charges (even angles)")):
    cs4 = [(4.0, -0.5, 0.0), (-1.0, 0.5, 0.0)]
    setup(a, f"{title}: separatrix {sep[dim]:.1f} deg", 2.5)
    iso(a, cs4, dim, 2.5)
    for pts, w, _ in lines_from(cs4, 8, dim=dim, h=0.01, box=3, max_steps=1500):
        a.plot(pts[:, 0], pts[:, 1], color="#2e5fa1" if w == "sink0" else "#333", lw=0.9)
    for s in (1, -1):
        t = math.radians(sep[dim]) * s
        pts, _ = trace(lambda p: e_field(p, cs4, dim), (-0.5 + .05 * math.cos(t), .05 * math.sin(t)), h=0.01, box=3,
                       sinks=[(0.5, 0)], max_steps=1500)
        a.plot(pts[:, 0], pts[:, 1], color="#e67e22", lw=2.0)
    charges(a, cs4)

a = axs[1, 0]; setup(a, "two antiparallel wires: closed magnetic loops", 2.5)
for x0 in np.linspace(-0.5, 0.5, 9):
    if abs(x0) < 0.05: x0 = 0.04
    pts, _ = trace(lambda p: b_wires(p, wires), (x0, 0.0), h=0.01, box=20, max_steps=30000, close_loop=True)
    a.plot(pts[:, 0], pts[:, 1], color="#6c3483", lw=0.9)
for I, x, y in wires:
    a.add_patch(plt.Circle((x, y), 0.08, color="#6c3483", zorder=5))
    a.text(x, y, "x" if I < 0 else ".", color="w", ha="center", va="center", fontsize=12, zorder=6)

a = axs[1, 1]; setup(a, "quadrupole + offset charge: art from the same tracer", 2.5)
cq = [(1, -0.8, -0.8), (-1, 0.8, -0.8), (1, 0.8, 0.8), (-1, -0.8, 0.8), (1.5, 0.0, 0.1)]
for i, (pts, w, _) in enumerate(lines_from(cq, 18, dim=2, h=0.01, box=3, max_steps=1500)):
    a.plot(pts[:, 0], pts[:, 1], color=plt.cm.twilight(i / 80 % 1), lw=0.8)
charges(a, cq)

a = axs[1, 2]; a.set_facecolor("#fbf8f2"); a.set_title("share of +4q's lines caught by -q", fontsize=10)
a.bar(["3D, cos seeding", "2D, even angles", "3D field,\neven angles"], [s3, s2, naive], color=["#2e5fa1", "#2e5fa1", "#c0392b"])
a.axhline(0.25, color="#333", ls="--", lw=1); a.text(2.4, 0.26, "q ratio 1/4", ha="right", fontsize=9)
a.set_ylim(0, 0.5)
fig.tight_layout()
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

img = plt.imread(args.out)[..., :3]
std = float(img.std() * 255)
check(10, "render is not blank", std > 15, f"{args.out}, pixel std {std:.1f}, {time.time() - T0:.1f} s")
sys.exit(1 if FAILS else 0)
