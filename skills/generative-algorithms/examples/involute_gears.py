"""Involute spur gears: tooth outlines from the involute of the base circle,
then a blind mesh test that rotates real polygon outlines until they touch.

Outline (general-knowledge gear geometry, module m, pressure angle 20 deg):
pitch radius r = m z / 2, base radius rb = r cos(alpha), addendum m,
dedendum 1.25 m, tooth thickness pi m / 2 at the pitch circle less a small
backlash allowance; the flank's polar half-angle at radius R is
pi/(2z) + inv(alpha) - inv(alpha_R), inv(a) = tan a - a, cos alpha_R = rb/R.

Mesh test: for each angle of the driver, the driven gear is turned back
from a free position until a vertex of one outline enters the other
(matplotlib Path containment, bisection). Nothing in the test knows the
involute or the ratio.

Checks:
 1. involute of a circle: the taut-string length from each point to its
    tangency point equals the arc unwound, and the curve's normal is tangent
    to the base circle (both measured numerically)
 2. an 18-tooth driver turns a 30-tooth gear at a constant ratio 18/30:
    transmission error over one tooth pitch is tiny, and the contact points
    lie on one straight line tangent to both base circles, at 20 deg
 3. pulling the centres 2% apart keeps the ratio constant (the page: mounting
    distance doesn't change the tooth action); the line of action tilts to
    acos((rb1 + rb2) / C); straight-flanked teeth of the same size do not
    keep a constant ratio
 4. a rack with straight flanks at 20 deg meshes with the same gear: rack
    travel per radian equals the pitch radius
 5. render is not blank and runs in reasonable time
"""
import argparse, math, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path

NCHECK = 5
fails = 0
M = 1.0
ALPHA = math.radians(20)
BACKLASH = 0.04          # tooth thinning per gear at the pitch circle, in module units


def check(k, name, ok, msg):
    global fails
    print(f"[{k}/{NCHECK}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        fails += 1


def inv(a):
    return math.tan(a) - a


def tooth(z, involute=True, nf=160):
    """One tooth outline (open polyline, root to root) centred on angle 0."""
    r = M * z / 2
    rb = r * math.cos(ALPHA)
    ra, rf = r + M, r - 1.25 * M
    half_p = (math.pi * M / 2 - BACKLASH * M) / (2 * r)          # half thickness angle at r
    rs = np.linspace(max(rb, rf), ra, nf)
    psi = half_p + inv(ALPHA) - np.array([inv(math.acos(min(1.0, rb / R))) for R in rs])
    if not involute:
        # same tooth below the pitch circle, but a straight flank (in the tooth's
        # own frame) from the pitch circle to the same tip width above it
        wr, wa = r * math.sin(half_p), ra * math.sin(psi[-1])
        up = rs > r
        psi[up] = np.arcsin((wr + (wa - wr) * (rs[up] - r) / (ra - r)) / rs[up])
    pts = []
    if rf < rs[0]:
        pts += [(R, -psi[0]) for R in np.linspace(rf, rs[0], 20)[:-1]]
    pts += [(R, -p) for R, p in zip(rs, psi)]
    pts += [(ra, a) for a in np.linspace(-psi[-1], psi[-1], 20)[1:-1]]
    pts += [(R, p) for R, p in zip(rs[::-1], psi[::-1])]
    if rf < rs[0]:
        pts += [(R, psi[0]) for R in np.linspace(rs[0], rf, 20)[1:]]
    root_half = math.pi / z - psi[0]
    pts += [(rf, psi[0] + root_half * s) for s in np.linspace(0, 1, 12)[1:]]
    R_, A_ = np.array(pts).T
    return R_, A_


def gear_outline(z, centre, rot, teeth_ids, involute=True):
    R_, A_ = tooth(z, involute)
    xs, ys = [], []
    for k in teeth_ids:
        a = A_ + rot + 2 * math.pi * k / z
        xs.append(centre[0] + R_ * np.cos(a))
        ys.append(centre[1] + R_ * np.sin(a))
    return np.column_stack([np.concatenate(xs), np.concatenate(ys)])


def closed(poly, centre):
    return Path(np.vstack([poly, centre, poly[:1]]))


def touching(p1, c1, p2, c2):
    return closed(p1, c1).contains_points(p2).any() or closed(p2, c2).contains_points(p1).any()


def mesh_angle(z1, z2, C, th1, involute=True):
    """Driven-gear angle at first touch, found by bisection from a free spot."""
    c1, c2 = (0.0, 0.0), (C, 0.0)
    ids1 = list(range(-3, 4))
    base2 = math.pi + math.pi / z2
    p1 = gear_outline(z1, c1, th1, ids1, involute)
    th2_free = -(z1 / z2) * th1
    k0 = round(-th2_free * z2 / (2 * math.pi))
    ids2 = [k0 + j for j in range(-3, 4)]

    def hit(th2):
        return touching(p1, c1, gear_outline(z2, c2, base2 + th2, ids2, involute), c2)
    step = 2 * math.pi / z2
    lo, hi = th2_free, th2_free + 0.45 * step
    while hit(lo):                     # a non-involute outline can bind at the nominal spot
        lo -= 0.01 * step
        assert lo > th2_free - 0.45 * step
    assert hit(hi)
    for _ in range(34):
        mid = 0.5 * (lo + hi)
        if hit(mid):
            hi = mid
        else:
            lo = mid
    th2 = 0.5 * (lo + hi)
    p2 = gear_outline(z2, c2, base2 + th2, ids2, involute)
    # contact point: gap from each vertex of p1 to the polyline p2, minimum
    # refined by a parabola through the gap profile around the closest vertex
    d = np.linalg.norm(p1[:, None, :] - p2[None, :, :], axis=2)
    i, j = np.unravel_index(np.argmin(d), d.shape)
    a, b = p2[max(j - 8, 0):j + 9][:-1], p2[max(j - 8, 0):j + 9][1:]

    def gap(q):
        ab = b - a
        u = np.clip(((q - a) * ab).sum(1) / (ab * ab).sum(1), 0, 1)
        return np.min(np.linalg.norm(a + u[:, None] * ab - q, axis=1))
    ks = np.arange(max(i - 4, 0), min(i + 5, len(p1)))
    gs = np.array([gap(p1[k]) for k in ks])
    c2_, c1_, c0_ = np.polyfit(ks - i, gs, 2)
    s = float(np.clip(-c1_ / (2 * c2_), -4, 4)) if c2_ > 0 else 0.0
    k0, fr = int(math.floor(s)), s - math.floor(s)
    q = p1[i + k0] * (1 - fr) + p1[min(i + k0 + 1, len(p1) - 1)] * fr
    return th2, q


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="involute_gears.png")
    args = ap.parse_args()
    t0 = time.time()

    # 1. involute of a circle
    rb = 5.0
    t = np.linspace(0, 2.5, 20001)
    ix, iy = rb * (np.cos(t) + t * np.sin(t)), rb * (np.sin(t) - t * np.cos(t))
    tanx, tany = rb * np.cos(t), rb * np.sin(t)           # tangency point after unwinding angle t
    string = np.hypot(ix - tanx, iy - tany)
    arc = rb * t
    serr = np.max(np.abs(string - arc))
    dx, dy = np.gradient(ix, t, edge_order=2), np.gradient(iy, t, edge_order=2)
    # normal line through the point: distance from the centre should be rb
    nx, ny = -dy, dx
    nn = np.hypot(nx, ny)
    dist = np.abs(ix * ny / nn * 0 + (ix * dx + iy * dy) / np.hypot(dx, dy))   # |p . tangent| = distance of normal line from origin
    nerr = np.max(np.abs(dist[100:] - rb))
    check(1, "involute of a circle", serr < 1e-9 and nerr < 1e-6,
          f"string length vs arc unwound max {serr:.1e}; normal line passes at {dist[100:].min():.6f}..{dist[100:].max():.6f} from the centre (rb = {rb})")

    # 2. nominal mesh 18:30
    z1, z2 = 18, 30
    r1, r2 = M * z1 / 2, M * z2 / 2
    rb1, rb2 = r1 * math.cos(ALPHA), r2 * math.cos(ALPHA)
    C0 = r1 + r2
    pitch1 = 2 * math.pi / z1
    th1s = np.linspace(-0.5, 0.5, 31) * pitch1

    def run(C, involute=True):
        th2, cps = [], []
        for th in th1s:
            a2, cp = mesh_angle(z1, z2, C, th, involute)
            th2.append(a2)
            cps.append(cp)
        th2, cps = np.array(th2), np.array(cps)
        A = np.vstack([th1s, np.ones_like(th1s)]).T
        (slope, icpt), *_ = np.linalg.lstsq(A, th2, rcond=None)
        te = th2 - (-(z1 / z2) * th1s + icpt)
        return th2, cps, slope, te
    th2n, cpn, sn, ten = run(C0)
    # line through contact points
    cc = cpn - cpn.mean(0)
    _, _, vt = np.linalg.svd(cc)
    dirv = vt[0]
    off = np.abs(cc @ vt[1])
    ang = math.degrees(math.atan2(abs(dirv[0]), abs(dirv[1])))   # angle from the line of centres' normal (y axis)
    # tangent to base circles: distance from each centre to the line
    nrm = vt[1]
    d1 = abs((np.array([0, 0]) - cpn.mean(0)) @ nrm)
    d2 = abs((np.array([C0, 0]) - cpn.mean(0)) @ nrm)
    te_pp = np.ptp(ten) * r2                                   # as arc length on the driven pitch circle
    check(2, "constant ratio and line of action", abs(sn + z1 / z2) < 2e-4 and te_pp < 2e-3 * M and off.max() < 1.2e-2
          and abs(ang - 20) < 0.3 and abs(d1 - rb1) < 0.01 and abs(d2 - rb2) < 0.01,
          f"ratio {-sn:.5f} vs 18/30 = {z1 / z2:.5f}; transmission error {te_pp:.1e} m over one pitch; contact points within "
          f"{off.max():.1e} m of a line at {ang:.2f} deg, {d1:.3f} and {d2:.3f} from the centres (rb {rb1:.3f}, {rb2:.3f})")

    # 3. stretched centres; straight flanks
    C1 = 1.02 * C0
    th2s, cps_, ss, tes = run(C1)
    cc = cps_ - cps_.mean(0)
    _, _, vt = np.linalg.svd(cc)
    ang_s = math.degrees(math.atan2(abs(vt[0][0]), abs(vt[0][1])))
    ang_exp = math.degrees(math.acos((rb1 + rb2) / C1))
    _, _, sf, tef = run(C0, involute=False)
    check(3, "centre distance and straight flanks", abs(ss + z1 / z2) < 2e-4 and np.ptp(tes) * r2 < 2e-3 * M
          and abs(ang_s - ang_exp) < 0.3 and np.ptp(tef) * r2 > 10 * np.ptp(ten) * r2,
          f"centres 2% apart: ratio {-ss:.5f}, transmission error {np.ptp(tes) * r2:.1e} m, line at {ang_s:.2f} deg vs acos((rb1+rb2)/C) {ang_exp:.2f}; "
          f"straight-flanked teeth: transmission error {np.ptp(tef) * r2:.1e} m")

    # 4. rack and pinion
    def rack_outline(shift, n=5):
        pr = math.pi * M
        pts = []
        h_a, h_f = M, 1.25 * M
        half = (math.pi * M / 2 - BACKLASH * M) / 2
        for k in range(-n, n + 1):
            xc = shift + k * pr + pr / 2          # rack tooth centred between gear teeth at rest
            for (xx, yy) in [(xc - half - h_f * math.tan(ALPHA), -h_f), (xc - half + h_a * math.tan(ALPHA), h_a),
                             (xc + half - h_a * math.tan(ALPHA), h_a), (xc + half + h_f * math.tan(ALPHA), -h_f)]:
                pts.append((xx, -r1 + yy))
        pts = np.array(pts)
        dense = []
        for a_, b_ in zip(pts[:-1], pts[1:]):
            dense.append(np.linspace(a_, b_, 60, endpoint=False))
        dense.append(pts[-1:])
        return np.vstack(dense)

    def rack_shift(th):
        p1 = gear_outline(z1, (0, 0), th - math.pi / 2, list(range(-3, 4)))
        free = r1 * th

        def hit(s):
            pr_ = rack_outline(s)
            body = np.vstack([pr_, [pr_[-1, 0], -r1 - 5], [pr_[0, 0], -r1 - 5]])
            return Path(np.vstack([body, body[:1]])).contains_points(p1).any() or closed(p1, (0, 0)).contains_points(pr_).any()
        lo, hi = free, free - 0.45 * math.pi * M
        assert not hit(lo) and hit(hi)
        for _ in range(34):
            mid = 0.5 * (lo + hi)
            if hit(mid):
                hi = mid
            else:
                lo = mid
        return 0.5 * (lo + hi)
    rs_ = np.array([rack_shift(th) for th in th1s])
    rslope = np.polyfit(th1s, rs_, 1)[0]
    rte = np.ptp(rs_ - np.polyval(np.polyfit(th1s, rs_, 1), th1s))
    check(4, "rack and pinion", abs(rslope - r1) / r1 < 1e-3 and rte < 2e-3 * M,
          f"rack travel {rslope:.5f} per radian vs pitch radius {r1}; deviation from linear {rte:.1e} m")

    # 5. render
    bg = "#101318"
    fig, axs = plt.subplots(1, 3, figsize=(17, 5.8), facecolor=bg, gridspec_kw={"width_ratios": [1.5, 1, 1]})
    ax = axs[0]
    th_show = th1s[10]
    g1 = gear_outline(z1, (0, 0), th_show, list(range(z1)))
    g2 = gear_outline(z2, (C0, 0), math.pi + math.pi / z2 + th2n[10], list(range(z2)))
    for g, col in ((g1, "#f2b134"), (g2, "#5ec2b7")):
        ax.fill(g[:, 0], g[:, 1], color=col, alpha=0.25)
        ax.plot(np.append(g[:, 0], g[0, 0]), np.append(g[:, 1], g[0, 1]), color=col, lw=0.9)
    for c, rr in (((0, 0), rb1), ((C0, 0), rb2)):
        ax.add_patch(plt.Circle(c, rr, fill=False, ls=":", color="#9aa3b2", lw=0.7))
    ax.plot(cpn[:, 0], cpn[:, 1], ".", color="#e86a5f", ms=5)
    e = cpn.mean(0)
    ax.plot([e[0] - 8 * dirv[0], e[0] + 8 * dirv[0]], [e[1] - 8 * dirv[1], e[1] + 8 * dirv[1]], color="#e86a5f", lw=0.7)
    ax.set_aspect("equal"); ax.set_xlim(-11, 41); ax.set_ylim(-17, 17)
    ax.set_title("18:30 mesh, contact points on the line of action", color="#dfe3ea", fontsize=12)
    ax = axs[1]
    tt = np.linspace(0, 1.4, 300)
    ax.add_patch(plt.Circle((0, 0), 1, fill=False, color="#9aa3b2", lw=0.8))
    ax.plot(np.cos(tt) + tt * np.sin(tt), np.sin(tt) - tt * np.cos(tt), color="#f2b134", lw=1.8)
    for tk in (0.4, 0.8, 1.2):
        ax.plot([math.cos(tk), math.cos(tk) + tk * math.sin(tk)], [math.sin(tk), math.sin(tk) - tk * math.cos(tk)], color="#e86a5f", lw=0.9)
    ax.set_aspect("equal")
    ax.set_title("involute: unwinding a taut string", color="#dfe3ea", fontsize=12)
    ax = axs[2]
    deg = np.degrees(th1s)
    ax.plot(deg, ten * r2 * 1000, "o-", color="#f2b134", ms=3, label="involute, nominal")
    ax.plot(deg, tes * r2 * 1000, "o-", color="#5ec2b7", ms=3, label="involute, centres +2%")
    ax.plot(deg, tef * r2 * 1000, "o-", color="#e86a5f", ms=3, label="straight flanks")
    ax.set_xlabel("driver angle (deg)", color="#9aa3b2"); ax.set_ylabel("transmission error (0.001 m)", color="#9aa3b2")
    ax.legend(facecolor=bg, edgecolor="#4a5260", labelcolor="#dfe3ea", fontsize=8)
    ax.set_title("measured transmission error", color="#dfe3ea", fontsize=12)
    for a_ in axs:
        a_.tick_params(colors="#9aa3b2")
        for sp_ in a_.spines.values():
            sp_.set_color("#4a5260")
        a_.set_facecolor(bg)
    fig.tight_layout()
    fig.savefig(args.out, dpi=100, facecolor=fig.get_facecolor())
    plt.close(fig)
    dt = time.time() - t0
    from PIL import Image
    std = float(np.asarray(Image.open(args.out).convert("L"), float).std())
    check(5, "render", std > 15 and dt < 300, f"pixel std {std:.1f}, {dt:.0f} s")
    print(f"{NCHECK - fails}/{NCHECK} checks passed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
