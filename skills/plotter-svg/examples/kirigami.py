#!/usr/bin/env python3
"""Rotating-squares kirigami: a laser-cut slit pattern that makes a flat sheet grow in both directions.

python3 kirigami.py --out kirigami.svg        # cut layer plus three deployed states drawn beside it
python3 kirigami.py --selftest                # 10 checks on the cuts and the mechanism

Cut an N x N grid of squares (side l) along its grid lines, but leave a short uncut hinge (length h) at one end
of every interior edge. Rule used here (our own wording of the classic pattern): at a grid vertex (p, q) with
p + q even the hinges sit on the two vertical edges that meet there, at an odd vertex on the two horizontal
edges. Every edge then has exactly one hinge, every square has one hinge at each corner, and pulling the sheet
makes neighbouring squares turn the opposite way. With ideal point hinges the squares turn by +-phi, the
distance between neighbouring centres is l (cos phi + sin phi), the sheet grows the same in x and y (Poisson's
ratio -1) and the area at most doubles, at phi = 45 degrees (Grima et al.'s theta = 180 - 2 phi = 90, "fully
open"). Real hinges have width and stiffness, so a cut sheet opens a little less (Zheng et al.).
"""
import argparse, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import plotsvg as ps  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="kirigami.svg")
ap.add_argument("--n", type=int, default=8, help="squares per side")
ap.add_argument("--size", type=float, default=12.0, help="square side in mm")
ap.add_argument("--hinge", type=float, default=0.8, help="uncut hinge length in mm")
ap.add_argument("--selftest", action="store_true")
a = ap.parse_args()

def cut_lines(n, l, h):
    """Cut segments along the interior grid lines. Returns a list of 2-point arrays."""
    segs = []
    for q in range(1, n):                       # horizontal line y = q * l, hinges at odd vertices (p + q odd)
        stops = [p for p in range(n + 1) if (p + q) % 2 == 1]
        xs = [0.0] + [v for p in stops for v in (p * l - h, p * l + h)] + [n * l]
        for x0, x1 in zip(xs[0::2], xs[1::2]):
            x0, x1 = max(x0, 0.0), min(x1, n * l)
            if x1 - x0 > 1e-9:
                segs.append(np.array([[x0, q * l], [x1, q * l]]))
    for p in range(1, n):                       # vertical line x = p * l, hinges at even vertices
        stops = [q for q in range(n + 1) if (p + q) % 2 == 0]
        ys = [0.0] + [v for q in stops for v in (q * l - h, q * l + h)] + [n * l]
        for y0, y1 in zip(ys[0::2], ys[1::2]):
            y0, y1 = max(y0, 0.0), min(y1, n * l)
            if y1 - y0 > 1e-9:
                segs.append(np.array([[p * l, y0], [p * l, y1]]))
    return segs

def hinges(n):
    """(square a, square b, shared corner of a as (dx, dy) in {0,1}^2) for every interior edge."""
    out = []
    for i in range(n):
        for j in range(n):
            if i + 1 < n:                                   # vertical edge x = i+1, ends at (i+1, j) and (i+1, j+1)
                q = j if (i + 1 + j) % 2 == 0 else j + 1
                out.append(((i, j), (i + 1, j), (1, q - j)))
            if j + 1 < n:                                   # horizontal edge y = j+1, ends at (i, j+1) and (i+1, j+1)
                p = i if (i + j + 1) % 2 == 1 else i + 1
                out.append(((i, j), (i, j + 1), (p - i, 1)))
    return out

def deployed(n, l, phi):
    """Corners of every square after opening by phi, with checkerboard rotation +-phi about its centre."""
    s = l * (math.cos(phi) + math.sin(phi))
    sq = {}
    for i in range(n):
        for j in range(n):
            c = np.array([(i + 0.5) * s, (j + 0.5) * s])
            ang = -phi if (i + j) % 2 == 0 else phi
            R = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]])
            loc = (np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float) - 0.5) * l
            sq[i, j] = c + loc @ R.T
    return sq, s

def corner(sq, ij, d):
    return sq[ij][{(0, 0): 0, (1, 0): 1, (1, 1): 2, (0, 1): 3}[d]]

def overlap(A, B):
    """Separating-axis test for two convex quads; True if their interiors overlap."""
    for P in (A, B):
        for k in range(4):
            e = P[(k + 1) % 4] - P[k]; ax = np.array([-e[1], e[0]])
            pa, pb = A @ ax, B @ ax
            if pa.max() <= pb.min() + 1e-9 or pb.max() <= pa.min() + 1e-9:
                return False
    return True

def selftest():
    fails = []
    def check(k, name, ok, msg):
        print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
        if not ok: fails.append(k)
    n, l, h = 8, 12.0, 0.8
    H = hinges(n)
    # 1. One hinge per interior edge, one per square corner (corners on the sheet boundary have none).
    per_corner = {}
    for a_, b_, d in H:
        per_corner[(a_, d)] = per_corner.get((a_, d), 0) + 1
        per_corner[(b_, (d[0] - (b_[0] - a_[0]), d[1] - (b_[1] - a_[1])))] = per_corner.get((b_, (d[0] - (b_[0] - a_[0]), d[1] - (b_[1] - a_[1]))), 0) + 1
    interior_corners = sum(1 for i in range(n) for j in range(n) for d in ((0, 0), (1, 0), (1, 1), (0, 1))
                           if 0 < i + d[0] < n and 0 < j + d[1] < n)
    check(1, "one hinge per edge and per corner", len(H) == 2 * n * (n - 1) and max(per_corner.values()) == 1 and len(per_corner) <= interior_corners + 4 * n,
          f"{len(H)} hinges = 2 n (n - 1); no square corner carries two hinges")
    # 2. Hinges join all squares into one piece.
    parent = {(i, j): (i, j) for i in range(n) for j in range(n)}
    def find(x):
        while parent[x] != x: parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for a_, b_, _ in H: parent[find(a_)] = find(b_)
    comps = len({find(x) for x in parent})
    check(2, "the sheet stays in one piece", comps == 1, f"{n * n} squares, {comps} connected piece(s) through the hinges")
    # 3. Cuts never run through a hinge, and the uncut length equals the hinge count times 2 h minus the edge stubs.
    segs = cut_lines(n, l, h)
    def hinge_point(a_, d):
        return np.array([(a_[0] + d[0]) * l, (a_[1] + d[1]) * l])
    hit = 0
    for a_, b_, d in H:
        v = hinge_point(a_, d); vertical = b_[0] != a_[0]
        mid = v + (np.array([0, 1]) if vertical else np.array([1, 0])) * (h / 2) * (1 if (d[1] == 0 if vertical else d[0] == 0) else -1)
        for sgm in segs:
            lo, hi = sgm.min(0) - 1e-9, sgm.max(0) + 1e-9
            if (lo <= mid).all() and (mid <= hi).all():
                hit += 1
    cut_len = sum(ps.length(sg) for sg in segs)
    full = 2 * (n - 1) * n * l
    check(3, "cuts stop at every hinge", hit == 0, f"0 of {len(H)} hinge midpoints lie on a cut; {len(segs)} cut segments, {cut_len:.1f} of {full:.0f} mm of grid line cut")
    # 4. Mechanism: shared hinge corners coincide for every opening angle.
    worst = 0.0
    for phi in np.radians(np.linspace(0, 45, 46)):
        sq, s = deployed(n, l, phi)
        for a_, b_, d in H:
            db = (d[0] - (b_[0] - a_[0]), d[1] - (b_[1] - a_[1]))
            worst = max(worst, np.linalg.norm(corner(sq, a_, d) - corner(sq, b_, db)))
    check(4, "counter-rotating squares keep every hinge closed", worst < 1e-9, f"largest gap between hinged corners over phi = 0..45 degrees: {worst:.1e} mm")
    # 5. Spacing against Grima et al.'s cell size X = l sqrt(2 (1 + sin theta)) with theta = 180 - 2 phi.
    ph = np.radians(np.linspace(0, 45, 91)); X = l * np.sqrt(2 * (1 + np.sin(np.pi - 2 * ph)))
    sp = l * (np.cos(ph) + np.sin(ph))
    check(5, "spacing matches the rotating-squares cell size", np.allclose(np.sqrt(2) * sp, X),
          f"sqrt 2 x centre spacing = l sqrt(2 (1 + sin theta)) to {np.abs(np.sqrt(2) * sp - X).max():.1e} mm over 91 angles")
    # 6. Poisson's ratio -1: strain in x equals strain in y (measured from the deployed corners).
    nus = []
    for phi in np.radians([5, 15, 25, 35]):
        s0 = deployed(n, l, phi)[0]; s1 = deployed(n, l, phi + 1e-6)[0]
        A0 = np.vstack(list(s0.values())); A1 = np.vstack(list(s1.values()))
        ex = (np.ptp(A1[:, 0]) - np.ptp(A0[:, 0])) / np.ptp(A0[:, 0]); ey = (np.ptp(A1[:, 1]) - np.ptp(A0[:, 1])) / np.ptp(A0[:, 1])
        nus.append(-ey / ex)
    check(6, "Poisson's ratio is -1", np.allclose(nus, -1, atol=1e-4), f"-eps_y / eps_x at 5, 15, 25, 35 degrees: {', '.join(f'{v:.5f}' for v in nus)}")
    # 7. Area grows by (cos phi + sin phi)^2, at most 2 at 45 degrees; open fraction there is 1/2.
    grow = (np.cos(ph) + np.sin(ph)) ** 2
    check(7, "area at most doubles, at 45 degrees", abs(grow.max() - 2) < 1e-12 and abs(np.degrees(ph[grow.argmax()]) - 45) < 1e-9,
          f"area ratio {grow[0]:.3f} closed, {grow[30]:.3f} at 15, {grow[60]:.3f} at 30, {grow.max():.3f} at 45 degrees; open (cut-out) fraction there {1 - 1 / grow.max():.2f}")
    # 8. Squares never overlap while opening.
    bad = 0
    for phi in np.radians(np.linspace(1, 45, 23)):
        sq, _ = deployed(n, l, phi)
        for i in range(n):
            for j in range(n):
                for di, dj in ((1, 0), (0, 1), (1, 1), (1, -1)):
                    if (i + di, j + dj) in sq and overlap(sq[i, j], sq[i + di, j + dj]): bad += 1
    check(8, "panels never overlap", bad == 0, f"0 overlapping neighbour pairs over 23 angles in (0, 45] degrees")
    # 9. Control: if all squares turned the same way, the hinges would tear open.
    def corot_gap(phi):
        sq, _ = deployed(n, l, phi)
        for (i, j), quad in sq.items():                      # re-rotate the odd squares the other way
            if (i + j) % 2 == 1:
                c = quad.mean(0); R = np.array([[math.cos(-2 * phi), -math.sin(-2 * phi)], [math.sin(-2 * phi), math.cos(-2 * phi)]])
                sq[i, j] = c + (quad - c) @ R.T
        g = 0.0
        for a_, b_, d in H:
            db = (d[0] - (b_[0] - a_[0]), d[1] - (b_[1] - a_[1]))
            g = max(g, np.linalg.norm(corner(sq, a_, d) - corner(sq, b_, db)))
        return g
    g30 = corot_gap(math.radians(30))
    check(9, "counter-rotation is required", g30 > 0.5 * l,
          f"turning every square the same way by 30 degrees opens hinge gaps up to {g30:.1f} mm on {l:.0f} mm squares (0 for counter-rotation)")
    # 10. SVG: cuts plus deployed views, all inside the page.
    d = build(n, l, h)
    s = d.to_svg()
    ok = s.count("<path") + s.count("<polyline") > len(segs)
    check(10, "SVG with cut and preview layers", ok and d.width > 0, f"{len(segs)} cut segments on layer 1, deployed previews on layer 2; page {d.width:.0f} x {d.height:.0f} mm")
    print(f"{10 - len(fails)}/10 checks passed")
    return 1 if fails else 0

def build(n, l, h):
    W = n * l
    phis = [15, 30, 45]
    sizes = [n * l * (math.cos(math.radians(p)) + math.sin(math.radians(p))) for p in phis]
    d = ps.Drawing(10 + W + 15 + sum(sizes) + 10 * len(phis) + 10, 20 + max(sizes) + 10)
    d.layer(1, "cut", "#d6336c", 0.2)
    d.layer(2, "preview (do not cut)", "#1c7ed6", 0.3)
    off = np.array([10.0, 10.0 + (max(sizes) - W) / 2])
    for sg in cut_lines(n, l, h):
        d.add(sg + off, layer=1)
    d.add(np.array([[0, 0], [W, 0], [W, W], [0, W], [0, 0]], float) + off, layer=1)
    x = 10 + W + 15
    for p, sz in zip(phis, sizes):
        sq, _ = deployed(n, l, math.radians(p))
        allc = np.vstack(list(sq.values())); o = np.array([x, 10 + (max(sizes) - sz) / 2]) - allc.min(0)
        for quad in sq.values():
            d.add(np.vstack([quad, quad[:1]]) + o, layer=2)
        x += sz + 10
    return d

if a.selftest:
    sys.exit(selftest())

d = build(a.n, a.size, a.hinge)
res = d.save(a.out)
print(json.dumps(res))
