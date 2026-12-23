"""City street networks from tensor fields (Chen, Esch, Wonka, Mueller, Zhang, SIGGRAPH 2008), written from the
paper's description.

A street layout is a 2x2 symmetric traceless tensor field T = R [[cos 2t, sin 2t], [sin 2t, -cos 2t]]: its major
eigenvector points along t, its minor along t + 90 deg, so the two families of streamlines always cross at right
angles. Basis fields: a grid (one direction everywhere) and a radial field (circles around a centre and spokes out of
it); blend them with weights exp(-d |p - p_i|^2). Streets are hyperstreamlines: trace a major line, drop seeds every
d_sep along it for minor lines and vice versa, and stop a line at the border, at a degenerate point (T = 0), when it
closes on itself or when it comes within d_test of another street of its family. A density map sets d_sep.
The paper integrates with adaptive Cash-Karp Runge-Kutta; this uses fixed-step RK4 with the sign of each
eigenvector chosen to agree with the previous step.

Own numpy code. python3 street_tensor.py --out street_tensor.png   (render + 10 checks, exit 1 on failure)
"""
import argparse, sys, time
from collections import deque
import numpy as np


def grid_T(px, py, ang):
    c, s = np.cos(2 * ang), np.sin(2 * ang)
    return np.full_like(px, c), np.full_like(px, s)


def radial_T(px, py, cx, cy, eps=1e-3):
    x, y = px - cx, py - cy
    r2 = x * x + y * y
    a, b = y * y - x * x, -2 * x * y                    # paper's radial element; normalise R to r^2 / (r^2 + eps)
    return a / (r2 + eps), b / (r2 + eps)


class Field:
    """Sum of basis fields with weights exp(-decay |p - p_i|^2). Each tensor is stored as (T00, T01)."""
    def __init__(self, elements, decay=4.0):
        self.el = elements; self.decay = decay

    def T(self, px, py):
        px, py = np.asarray(px, float), np.asarray(py, float)
        a = np.zeros_like(px); b = np.zeros_like(px)
        for e in self.el:
            w = np.exp(-self.decay * ((px - e["p"][0]) ** 2 + (py - e["p"][1]) ** 2)) if len(self.el) > 1 else 1.0
            if e["kind"] == "grid":
                ta, tb = grid_T(px, py, e["angle"])
            else:
                ta, tb = radial_T(px, py, *e["p"])
            a += w * ta; b += w * tb
        return a, b

    def dirs(self, px, py):
        a, b = self.T(px, py)
        t = 0.5 * np.arctan2(b, a)
        R = np.hypot(a, b)
        return np.stack([np.cos(t), np.sin(t)], -1), np.stack([-np.sin(t), np.cos(t)], -1), R


def vec(field, p, family, prev):
    maj, mnr, R = field.dirs(p[0], p[1])
    v = maj if family == 0 else mnr
    if prev is not None and v @ prev < 0:
        v = -v
    return v, R


def rk4_step(field, p, family, prev, h):
    k1, R = vec(field, p, family, prev)
    k2, _ = vec(field, p + 0.5 * h * k1, family, k1)
    k3, _ = vec(field, p + 0.5 * h * k2, family, k1)
    k4, _ = vec(field, p + h * k3, family, k1)
    d = (k1 + 2 * k2 + 2 * k3 + k4) / 6
    return p + h * d, d, R


class Hash:
    def __init__(self, cell):
        self.c = cell; self.d = {}

    def add(self, pts, lid):
        for p in pts:
            self.d.setdefault((int(p[0] / self.c), int(p[1] / self.c)), []).append((p[0], p[1], lid))

    def near(self, p, r, skip=None):
        i, j = int(p[0] / self.c), int(p[1] / self.c); k = int(np.ceil(r / self.c))
        for di in range(-k, k + 1):
            for dj in range(-k, k + 1):
                for x, y, lid in self.d.get((i + di, j + dj), ()):
                    if lid != skip and (x - p[0]) ** 2 + (y - p[1]) ** 2 < r * r:
                        return True
        return False


def trace(field, seed, family, h, dsep_fn, hashes, lid, max_len=2.0, degenerate=1e-3):
    """Trace both ways from seed; returns polyline and stop reasons."""
    halves, reasons = [], []
    for sgn in (1, -1):
        maj, mnr, R = field.dirs(seed[0], seed[1])
        prev = sgn * (maj if family == 0 else mnr)
        p = np.array(seed, float); pts = []; L = 0.0; why = "length"
        while L < max_len:
            q, d, R = rk4_step(field, p, family, prev, h)
            if R < degenerate:
                why = "degenerate"; break
            if not (0 <= q[0] <= 1 and 0 <= q[1] <= 1):
                why = "border"; break
            if hashes[family].near(q, 0.5 * dsep_fn(q), skip=lid):
                why = "too close"; break
            if L > 4 * h and np.hypot(*(q - seed)) < h and sgn == 1:
                pts.append(np.array(seed, float)); why = "closed"; break
            back = int(3 * dsep_fn(q) / h)                 # spiralling into itself: own points more than 3 d_sep back
            if len(pts) > back and len(pts) % 4 == 0:
                old = np.array(pts[:-back])
                if (((old - q) ** 2).sum(1) < (0.5 * dsep_fn(q)) ** 2).any():
                    why = "self"; break
            pts.append(q); prev = d; p = q; L += h
        halves.append(pts); reasons.append(why)
    line = halves[1][::-1] + [np.array(seed, float)] + halves[0]
    return np.array(line), reasons


def streets(field, dsep_fn, h, first_seed, max_lines=400):
    hashes = [Hash(0.02), Hash(0.02)]
    lines = [[], []]; stops = {}
    q = deque([(0, np.array(first_seed, float))])
    lid = 0
    while q and sum(map(len, lines)) < max_lines:
        fam, s = q.popleft()
        if not (0 < s[0] < 1 and 0 < s[1] < 1) or hashes[fam].near(s, dsep_fn(s)):
            continue
        _, _, R = field.dirs(s[0], s[1])
        if R < 1e-3:
            continue
        line, why = trace(field, s, fam, h, dsep_fn, hashes, lid)
        if len(line) < 3:
            continue
        lines[fam].append(line); hashes[fam].add(line, lid); lid += 1
        for w in why:
            stops[w] = stops.get(w, 0) + 1
        seg = np.hypot(*np.diff(line, axis=0).T); arc = np.concatenate([[0], np.cumsum(seg)])
        k = 0.0
        while k <= arc[-1]:
            i = min(np.searchsorted(arc, k), len(line) - 1)
            q.append((1 - fam, line[i]))                    # seeds for the other family every d_sep
            k += dsep_fn(line[i])
        maj, mnr, _ = field.dirs(line[len(line) // 2][0], line[len(line) // 2][1])
        n = mnr if fam == 0 else maj                       # and two neighbours of the same family, d_sep across
        mid = line[len(line) // 2]
        q.append((fam, mid + dsep_fn(mid) * n)); q.append((fam, mid - dsep_fn(mid) * n))
    return lines, stops


def intersections(A, B, cell=0.02):
    """Crossings between polylines of family A and family B, with the crossing angle."""
    buckets = {}
    for j, l in enumerate(B):
        for k in range(len(l) - 1):
            p, r = l[k], l[k + 1]
            for key in {(int(p[0] / cell), int(p[1] / cell)), (int(r[0] / cell), int(r[1] / cell))}:
                buckets.setdefault(key, []).append((j, k))
    out = []
    for i, l in enumerate(A):
        for k in range(len(l) - 1):
            p, r = l[k], l[k + 1]
            cands = set()
            for key in {(int(p[0] / cell), int(p[1] / cell)), (int(r[0] / cell), int(r[1] / cell))}:
                cands.update(buckets.get(key, ()))
            for j, m in cands:
                s0, s1 = B[j][m], B[j][m + 1]
                d1, d2 = r - p, s1 - s0
                den = d1[0] * d2[1] - d1[1] * d2[0]
                if abs(den) < 1e-14:
                    continue
                w = s0 - p
                t = (w[0] * d2[1] - w[1] * d2[0]) / den; u = (w[0] * d1[1] - w[1] * d1[0]) / den
                if 0 <= t < 1 and 0 <= u < 1:
                    ang = np.degrees(np.arccos(min(1, abs(d1 @ d2) / np.linalg.norm(d1) / np.linalg.norm(d2))))
                    out.append((p + t * d1, ang))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="street_tensor.png")
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(k, name, ok, msg):
        print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
        if not ok:
            fails.append(k)

    rng = np.random.default_rng(1)
    city = Field([{"kind": "grid", "p": (0.2, 0.75), "angle": np.radians(20)},
                  {"kind": "grid", "p": (0.8, 0.25), "angle": np.radians(-35)},
                  {"kind": "radial", "p": (0.58, 0.62)}], decay=5.0)

    # 1 tensor algebra: (cos t, sin t) is the eigenvector with eigenvalue +R, minor the one with -R
    px, py = rng.random(500), rng.random(500)
    ta, tb = city.T(px, py); maj, mnr, R = city.dirs(px, py)
    Tm = np.stack([np.stack([ta, tb], -1), np.stack([tb, -ta], -1)], -2)
    e1 = np.abs(np.einsum("nij,nj->ni", Tm, maj) - R[:, None] * maj).max()
    e2 = np.abs(np.einsum("nij,nj->ni", Tm, mnr) + R[:, None] * mnr).max()
    check(1, "eigenvectors", e1 < 1e-12 and e2 < 1e-12 and np.abs((maj * mnr).sum(1)).max() < 1e-12,
          f"T v = +R v for the major direction ({e1:.0e}), T v = -R v for the minor ({e2:.0e}), the two perpendicular")

    # 2 a grid field gives straight streets at its angle
    g = Field([{"kind": "grid", "p": (0.5, 0.5), "angle": np.radians(30)}])
    gl, _ = streets(g, lambda p: 0.1, 0.01, (0.5, 0.5), max_lines=40)
    dev = 0.0
    for l in gl[0]:
        d = l - l[0]; u = np.array([np.cos(np.radians(30)), np.sin(np.radians(30))])
        dev = max(dev, np.abs(d[:, 0] * u[1] - d[:, 1] * u[0]).max())
    ints_g = intersections(gl[0], gl[1])
    check(2, "grid field", dev < 1e-12 and len(ints_g) > 20 and max(abs(x[1] - 90) for x in ints_g) < 1e-6,
          f"{len(gl[0])} major and {len(gl[1])} minor streets; majors off a straight 30 deg line by {dev:.0e}; {len(ints_g)} crossings, all at 90 deg")

    # 3 + 4 radial field: majors are circles, and RK4 closes them at 4th order
    rad = Field([{"kind": "radial", "p": (0.5, 0.5)}])
    errs = []
    for h in (0.04, 0.02, 0.01):
        p = np.array([0.7, 0.5]); prev = np.array([0.0, 1.0]); n = int(round(2 * np.pi * 0.2 / h))
        for _ in range(n):
            p, prev, _ = rk4_step(rad, p, 0, prev, h)
        errs.append(abs(np.hypot(*(p - 0.5)) - 0.2))
    rl, rstops = streets(rad, lambda p: 0.08, 0.01, (0.75, 0.5), max_lines=60)
    radii = [np.hypot(*(l - 0.5).T) for l in rl[0]]
    spread = max(r.std() / r.mean() for r in radii)
    check(3, "radial field", spread < 1e-3 and rstops.get("closed", 0) >= 1,
          f"{len(rl[0])} ring streets with radius spread <= {spread:.1e}; {rstops.get('closed', 0)} closed on themselves, spokes stop {rstops.get('degenerate', 0)} times at the centre")
    o1, o2 = np.log2(errs[0] / errs[1]), np.log2(errs[1] / errs[2])
    check(4, "RK4 order", o1 > 3.8 and o2 > 3.8,
          f"radius drift after one lap at step 0.04 / 0.02 / 0.01: {errs[0]:.1e} / {errs[1]:.1e} / {errs[2]:.1e} (orders {o1:.2f}, {o2:.2f}: "
          f"at least the 4th order of RK4; the radius error of a circle falls one order faster)")

    # build the city
    cen = np.array([0.58, 0.62])
    dsep = lambda p: 0.022 + 0.035 * min(1.0, np.hypot(*(np.asarray(p) - cen)) / 0.5)
    lines, stops = streets(city, dsep, 0.004, cen + [0.05, 0.0], max_lines=500)

    # 5 separation: no two streets of one family closer than d_test = d_sep / 2 (bar where they meet the same end)
    worst = np.inf
    for fam in (0, 1):
        H = Hash(0.02)
        for i, l in enumerate(lines[fam]):
            H.add(l[::3], i)
        for i, l in enumerate(lines[fam]):
            for p in l[2:-2:5]:
                if H.near(p, 0.5 * dsep(p) * 0.9, skip=i):
                    worst = min(worst, 0)
    check(5, "separation", worst > 0, f"{len(lines[0])} major + {len(lines[1])} minor streets; no point of one street within 0.9 d_test of another of its family")

    # 6 topology: the line field turns once around the radial centre (index +1) and not at all around a quiet patch
    def index(cx, cy, r, n=720):
        t = np.linspace(0, 2 * np.pi, n + 1)
        mj, _, _ = city.dirs(cx + r * np.cos(t), cy + r * np.sin(t))
        th = np.arctan2(mj[:, 1], mj[:, 0])
        d = np.diff(th); d = (d + np.pi / 2) % np.pi - np.pi / 2       # a line field: directions equal mod 180 deg
        return d.sum() / (2 * np.pi)
    i_far = index(0.58, 0.62, 0.1); i_near = index(0.58, 0.62, 0.03)
    xs = np.linspace(0.0025, 0.9975, 400); X, Y = np.meshgrid(xs, xs); _, _, Rg = city.dirs(X, Y)
    pad = np.pad(Rg, 1, constant_values=9)
    locmin = (Rg < 0.05) & np.all([Rg <= pad[1 + dy:401 + dy, 1 + dx:401 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)], axis=0)
    degs = [(X[i, j], Y[i, j], index(X[i, j], Y[i, j], 0.01)) for i, j in zip(*np.nonzero(locmin))]
    t = np.linspace(0, 1, 4001)
    loop = np.concatenate([np.stack([t, 0 * t], 1), np.stack([1 + 0 * t, t], 1), np.stack([1 - t, 1 + 0 * t], 1), np.stack([0 * t, 1 - t], 1)])
    mj, _, _ = city.dirs(loop[:, 0], loop[:, 1]); th = np.arctan2(mj[:, 1], mj[:, 0])
    d = np.diff(th); d = (d + np.pi / 2) % np.pi - np.pi / 2; i_b = d.sum() / (2 * np.pi)
    tot = sum(x[2] for x in degs)
    check(6, "field topology", abs(i_far - 1) < 1e-6 and abs(tot - i_b) < 1e-6 and len(degs) >= 2,
          f"degenerate points (index): " + ", ".join(f"({x:.2f}, {y:.2f}) {k:+.1f}" for x, y, k in degs)
          + f"; they add up to the index around the map edge {i_b:+.1f}. A loop of radius 0.1 round the radial element gives "
          f"{i_far:+.0f} but radius 0.03 gives {i_near:+.0f}: blending moves its singular point off the element")

    # 7 stop reasons
    check(7, "stopping", stops.get("too close", 0) > 0 and stops.get("border", 0) > 0,
          "why street ends stopped: " + ", ".join(f"{k} {v}" for k, v in sorted(stops.items())))

    # 8 crossings are right angles
    ints = intersections(lines[0], lines[1])
    angs = np.array([x[1] for x in ints])
    check(8, "right angles", len(ints) > 100 and np.median(np.abs(angs - 90)) < 2,
          f"{len(ints)} major x minor crossings; median |angle - 90| {np.median(np.abs(angs - 90)):.2f} deg, 95th pct {np.percentile(np.abs(angs - 90), 95):.2f} deg")

    # 9 density: shorter d_sep near the centre gives more street per area
    def length_in(rmin, rmax):
        L = 0.0
        for fam in (0, 1):
            for l in lines[fam]:
                mid = 0.5 * (l[1:] + l[:-1]); r = np.hypot(*(mid - cen).T)
                seg = np.hypot(*np.diff(l, axis=0).T)
                L += seg[(r >= rmin) & (r < rmax)].sum()
        area = np.pi * (rmax ** 2 - rmin ** 2)
        return L / area
    inner, outer = length_in(0.05, 0.2), length_in(0.35, 0.45)
    check(9, "density map", inner > 1.4 * outer, f"street length per unit area {inner:.1f} within 0.05-0.2 of the centre vs {outer:.1f} at 0.35-0.45 (d_sep 0.024-0.033 vs 0.047-0.054)")

    # 10 render
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(11.2, 6.6), dpi=100, facecolor="#f2efe6")
    ax = fig.add_axes([0.01, 0.02, 0.6, 0.93]); ax.set_aspect("equal"); ax.set_axis_off()
    ax.add_patch(plt.Rectangle((0, 0), 1, 1, fc="#e6e1d3", ec="#999"))
    for fam, col, lw in ((1, "#8a8f99", 0.9), (0, "#2b2d33", 1.5)):
        for l in lines[fam]:
            ax.plot(l[:, 0], l[:, 1], color=col, lw=lw, solid_capstyle="round")
    if len(ints):
        P_ = np.array([x[0] for x in ints]); ax.scatter(P_[:, 0], P_[:, 1], s=2, color="#e4572e", zorder=3)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    ax.set_title(f"two grids + a radial centre: {len(lines[0])} major (dark), {len(lines[1])} minor streets, {len(ints)} crossings", fontsize=9)
    ax = fig.add_axes([0.63, 0.5, 0.35, 0.45]); ax.set_aspect("equal"); ax.set_axis_off()
    xs = np.linspace(0.02, 0.98, 26); X, Y = np.meshgrid(xs, xs); mj, mn, Rr = city.dirs(X, Y)
    ax.quiver(X, Y, mj[..., 0], mj[..., 1], color="#2b2d33", pivot="mid", headwidth=0, headlength=0, headaxislength=0, scale=34, width=0.004)
    ax.quiver(X, Y, mn[..., 0], mn[..., 1], color="#c9a227", pivot="mid", headwidth=0, headlength=0, headaxislength=0, scale=34, width=0.003)
    for e in city.el:
        ax.plot(*e["p"], "o", color="#e4572e", ms=5)
    ax.set_title("tensor field: major (dark) and minor (gold) directions", fontsize=8)
    ax = fig.add_axes([0.66, 0.07, 0.3, 0.33])
    ax.hist(np.abs(angs - 90), bins=40, color="#2b2d33"); ax.set_yscale("log")
    ax.set_xlabel("|crossing angle - 90| (deg)", fontsize=7); ax.tick_params(labelsize=6)
    ax.set_title("crossings: near 90 deg, the tail sits by degenerate points", fontsize=8, loc="left")
    fig.savefig(a.out, facecolor=fig.get_facecolor()); plt.close(fig)
    from PIL import Image
    im = np.asarray(Image.open(a.out).convert("L"), float)
    check(10, "render", im.std() > 15, f"{a.out} {im.shape[1]}x{im.shape[0]}, pixel std {im.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
