"""Voronoi treemaps: nested power-diagram cells whose areas match the data, own numpy code.

A Voronoi treemap (Balzer and Deussen 2005) splits a region (here a circle) into polygonal cells
whose areas are proportional to values, then splits each cell again for the next level of the
hierarchy. Following Nocaj and Brandes (EuroVis 2012) the cells form a power diagram: site s_i with
weight w_i owns the points x where |x - s_i|^2 - w_i is smallest, so every boundary is a straight
line and each cell is the container clipped by half-planes

    2 x . (s_j - s_i) <= |s_j|^2 - |s_i|^2 - w_j + w_i     for every other site j.

Iteration (their Algorithms 1 and 2): move each site to its cell's centroid and cap sqrt(w) by the
distance to the cell's border; then scale each radius sqrt(w) by A_target / A_current, cap it at
the distance to the nearest other site and floor w at a small epsilon. Stop when the misplaced
area sum |A - A_target| / (2 A_total) is below a threshold. The caps keep every cell non-empty.

The data are made up (a two-level "where the time goes" budget). Pure numpy + Pillow.

    python3 voronoi_treemap.py --out voronoi_treemap.png     (render + 10 checks, exit 1 on failure)
"""
import argparse, colorsys, math, sys, time
import numpy as np
from PIL import Image, ImageDraw

EPS_W = 1e-6


def area(poly):
    if len(poly) < 3:
        return 0.0
    x, y = poly[:, 0], poly[:, 1]
    return 0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def centroid(poly):
    x, y = poly[:, 0], poly[:, 1]
    xn, yn = np.roll(x, -1), np.roll(y, -1)
    c = x * yn - xn * y
    a = 0.5 * c.sum()
    return np.array([((x + xn) * c).sum(), ((y + yn) * c).sum()]) / (6 * a)


def perimeter(poly):
    return float(np.linalg.norm(poly - np.roll(poly, -1, axis=0), axis=1).sum())


def clip(poly, n, c):
    """Keep the part of a convex polygon with n . x <= c (Sutherland-Hodgman, one half-plane)."""
    if len(poly) == 0:
        return poly
    d = poly @ n - c
    out = []
    m = len(poly)
    for k in range(m):
        p, q = poly[k], poly[(k + 1) % m]
        dp, dq = d[k], d[(k + 1) % m]
        if dp <= 0:
            out.append(p)
        if (dp < 0 < dq) or (dq < 0 < dp):
            t = dp / (dp - dq)
            out.append(p + t * (q - p))
    return np.array(out) if out else np.zeros((0, 2))


def power_cells(container, sites, w):
    cells = []
    sq = (sites ** 2).sum(1)
    for i in range(len(sites)):
        poly = container
        for j in range(len(sites)):
            if j != i:
                poly = clip(poly, 2 * (sites[j] - sites[i]), sq[j] - sq[i] - w[j] + w[i])
                if len(poly) == 0:
                    break
        cells.append(poly)
    return cells


def dist_to_border(p, poly):
    best = np.inf
    for k in range(len(poly)):
        a, b = poly[k], poly[(k + 1) % len(poly)]
        ab = b - a
        t = np.clip(np.dot(p - a, ab) / np.dot(ab, ab), 0, 1)
        best = min(best, np.linalg.norm(p - (a + t * ab)))
    return best


def treemap_level(container, values, rng, max_iter=1000, err_stop=0.001, move_sites=True, history=None, rule="damped"):
    """One level. rule 'paper': sqrt(w) *= A_target/A and sqrt(w) capped by the border distance after the centroid
    step (our reading of Nocaj-Brandes); rule 'damped': sqrt(w) *= sqrt(A_target/A), no border cap (ours; see check 4).
    Returns sites, weights, cells, error, iterations."""
    values = np.asarray(values, float)
    A = area(container)
    target = A * values / values.sum()
    lo, hi = container.min(0), container.max(0)
    sites = []
    while len(sites) < len(values):     # random distinct sites inside the (convex) container
        p = lo + rng.random(2) * (hi - lo)
        if inside(container, p[None])[0]:
            sites.append(p)
    sites = np.array(sites)
    w = np.full(len(values), EPS_W)
    cells = power_cells(container, sites, w)
    err, it = 1.0, 0
    for it in range(1, max_iter + 1):
        if move_sites:
            for i, c in enumerate(cells):
                if len(c) >= 3:
                    sites[i] = centroid(c)
                    if rule == "paper":
                        r = min(math.sqrt(w[i]), dist_to_border(sites[i], c))
                        w[i] = max(r * r, EPS_W)
            cells = power_cells(container, sites, w)
        areas = np.array([area(c) for c in cells])
        dd = np.linalg.norm(sites[:, None] - sites[None], axis=2)
        np.fill_diagonal(dd, np.inf)
        nn = dd.min(1)
        f = target / np.maximum(areas, 1e-12)
        r = np.sqrt(w) * (f if rule == "paper" else np.sqrt(f))
        r = np.minimum(r, nn)
        w = np.maximum(r * r, EPS_W)
        cells = power_cells(container, sites, w)
        areas = np.array([area(c) for c in cells])
        err = float(np.abs(areas - target).sum() / (2 * A))
        if history is not None:
            history.append((err, sites.copy(), w.copy()))
        if err < err_stop:
            break
    return sites, w, cells, err, it


def circle(n, r, cx=0.0, cy=0.0):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.stack([cx + r * np.cos(t), cy + r * np.sin(t)], 1)


DATA = {
    "work": {"build": 21, "meetings": 9, "email": 6, "review": 5, "planning": 3},
    "sleep": {"night": 49, "naps": 3},
    "people": {"family": 9, "friends": 6, "calls": 2},
    "body": {"run": 4, "climb": 3, "cook": 5, "eat": 7},
    "play": {"music": 5, "games": 3, "reading": 6, "sketching": 4, "films": 2},
    "admin": {"chores": 5, "errands": 3, "bills": 1},
}


def inside(poly, pts):
    """Points inside a CCW convex polygon."""
    ok = np.ones(len(pts), bool)
    for k in range(len(poly)):
        a, b = poly[k], poly[(k + 1) % len(poly)]
        ok &= ((b[0] - a[0]) * (pts[:, 1] - a[1]) - (b[1] - a[1]) * (pts[:, 0] - a[0])) >= -1e-9
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="voronoi_treemap.png")
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    t0 = time.time()
    fails = 0

    def check(i, name, ok, info):
        nonlocal fails
        print(f"[{'PASS' if ok else 'FAIL'}] {i}. {name}: {info}")
        fails += 0 if ok else 1

    R = 1.0
    disc = circle(128, R)
    A_disc = area(disc)

    # 1.-3. power diagram correctness on random sites and weights
    rng = np.random.default_rng(1)
    sites = rng.uniform(-0.6, 0.6, (25, 2))
    w = rng.uniform(0, 0.02, 25)
    cells = power_cells(disc, sites, w)
    pts = rng.uniform(-1, 1, (40000, 2))
    pts = pts[inside(disc, pts)]
    pw = ((pts[:, None] - sites[None]) ** 2).sum(2) - w[None]
    owner = pw.argmin(1)
    hits = np.zeros(len(pts), int)
    agree = 0
    for i, c in enumerate(cells):
        if len(c) >= 3:
            ins = inside(c, pts)
            hits += ins
            agree += int(np.sum(ins & (owner == i)))
    check(1, "cells = argmin of |x - s|^2 - w (power diagram)", agree == len(pts) and np.all(hits == 1),
          f"{agree}/{len(pts)} sample points in the cell of their lowest-power site; each point in exactly one cell")
    tot = sum(area(c) for c in cells)
    check(2, "cells partition the container", abs(tot - A_disc) < 1e-12,
          f"sum of cell areas {tot:.15f} vs disc polygon {A_disc:.15f}")
    cells0 = power_cells(disc, sites, np.zeros(25))
    own0 = ((pts[:, None] - sites[None]) ** 2).sum(2).argmin(1)
    agree0 = sum(int(np.sum(inside(c, pts) & (own0 == i))) for i, c in enumerate(cells0) if len(c) >= 3)
    check(3, "equal weights give the ordinary Voronoi diagram", agree0 == len(pts),
          f"{agree0}/{len(pts)} points in their nearest site's cell")

    # 4.-5. one level reaches the target areas; values spanning 49:1; no cell empties on the way
    leaves = [(g, k, v) for g, d in DATA.items() for k, v in d.items()]
    vals = np.array([v for _, _, v in leaves], float)
    hist = []
    rng = np.random.default_rng(args.seed)
    s1, w1, c1, e1, it1 = treemap_level(disc, vals, rng, history=hist)
    a1 = np.array([area(c) for c in c1])
    rel = np.abs(a1 / (A_disc * vals / vals.sum()) - 1)
    rng = np.random.default_rng(args.seed)
    _, _, _, e_paper, it_paper = treemap_level(disc, vals, rng, rule="paper", max_iter=300)
    check(4, "flat treemap: areas proportional to values (damped radius update)",
          e1 < 0.001 and rel.max() < 0.2 and np.median(rel) < 0.01 and e_paper > 5 * e1,
          f"{len(vals)} cells, values {vals.min():.0f}..{vals.max():.0f}; misplaced area {e1:.4f} after {it1} iterations; "
          f"worst cell off by {rel.max():.1%}, median {np.median(rel):.2%}; the undamped rule with the border cap "
          f"stalls at {e_paper:.4f} after {it_paper}")
    worst_gap = min(float(np.min(np.linalg.norm(s[:, None] - s[None], axis=2) + np.eye(len(s)) * 9
                                 - np.maximum(np.sqrt(ww)[:, None], np.sqrt(ww)[None])))
                    for _, s, ww in hist)
    check(5, "radius cap |s - t| >= max(sqrt w_s, sqrt w_t) holds; no cell ever empties", worst_gap >= -1e-12 and all(len(c) >= 3 for c in c1),
          f"smallest margin over all {len(hist)} iterations {worst_gap:.2e} (the cap is reached); every cell non-empty")

    # 6. moving sites to centroids makes rounder cells than adapting weights alone
    def compact(cells_):
        return float(np.mean([4 * math.pi * area(c) / perimeter(c) ** 2 for c in cells_]))

    rng = np.random.default_rng(args.seed)
    _, _, cw, ew, itw = treemap_level(disc, vals, rng, move_sites=False, max_iter=300)
    check(6, "centroid steps give rounder cells than weights alone", compact(c1) > compact(cw) + 0.05,
          f"mean isoperimetric quotient 4 pi A / P^2: {compact(c1):.3f} with centroid steps vs {compact(cw):.3f} weights only "
          f"(error {ew:.4f} after {itw} iterations)")

    # 7.-8. two levels: groups first, then each group's cell is the container for its items
    groups = list(DATA)
    gvals = np.array([sum(DATA[g].values()) for g in groups], float)
    rng = np.random.default_rng(args.seed)
    gs, gw, gcells, ge, git = treemap_level(disc, gvals, rng)
    nested, leaf_err, inside_ok, sum_ok = {}, [], True, True
    for g, gc in zip(groups, gcells):
        items = list(DATA[g])
        iv = np.array([DATA[g][k] for k in items], float)
        _, _, ic, ie, _ = treemap_level(gc, iv, rng)
        nested[g] = (items, ic)
        leaf_err.append(ie)
        for c in ic:
            inside_ok &= bool(np.all(inside(gc, c)))
        sum_ok &= abs(sum(area(c) for c in ic) - area(gc)) < 1e-12
    check(7, "children tile their parent exactly", inside_ok and sum_ok,
          f"{sum(len(v[0]) for v in nested.values())} leaves in {len(groups)} groups, every vertex inside its parent, child areas sum to the parent")
    leaf_area = np.array([area(c) for g in groups for c in nested[g][1]])
    leaf_val = np.array([DATA[g][k] for g in groups for k in nested[g][0]], float)
    lrel = np.abs(leaf_area / (A_disc * leaf_val / leaf_val.sum()) - 1)
    check(8, "two-level leaf areas match the data", ge < 0.001 and max(leaf_err) < 0.001 and np.median(lrel) < 0.01,
          f"group error {ge:.4f} ({git} iterations), worst child-level error {max(leaf_err):.4f}; leaf area vs value "
          f"median {np.median(lrel):.2%}, worst {lrel.max():.1%}")

    # 9. deterministic
    rng = np.random.default_rng(args.seed)
    s1b, w1b, _, e1b, _ = treemap_level(disc, vals, rng)
    check(9, "same seed, same layout", np.array_equal(s1, s1b) and np.array_equal(w1, w1b),
          f"error {e1:.6f} both runs")

    # 10. render the two-level treemap in a circle
    S = 720
    img = Image.new("RGB", (S + 260, S), (250, 247, 240))
    d = ImageDraw.Draw(img)

    def px(poly):
        return [(S / 2 + 0.47 * S * x, S / 2 - 0.47 * S * y) for x, y in poly]

    hues = np.linspace(0, 1, len(groups), endpoint=False) + 0.03
    for gi, g in enumerate(groups):
        items, ic = nested[g]
        for k, (item, c) in enumerate(zip(items, ic)):
            light = 0.55 + 0.25 * (k / max(1, len(items) - 1))
            rgb = tuple(int(255 * v) for v in colorsys.hls_to_rgb(hues[gi] % 1, light, 0.55))
            d.polygon(px(c), fill=rgb, outline=(250, 247, 240))
            cx, cy = px(centroid(c)[None])[0]
            if area(c) > 0.035:
                d.text((cx - 3 * len(item), cy - 5), item, fill=(30, 30, 30))
        d.line(px(np.vstack([gcells[gi], gcells[gi][:1]])), fill=(250, 247, 240), width=5)
    d.line(px(np.vstack([disc, disc[:1]])), fill=(60, 60, 60), width=2)
    for gi, g in enumerate(groups):
        rgb = tuple(int(255 * v) for v in colorsys.hls_to_rgb(hues[gi] % 1, 0.6, 0.55))
        y = 40 + 28 * gi
        d.rectangle((S + 20, y, S + 40, y + 18), fill=rgb)
        d.text((S + 50, y + 3), f"{g}  {int(gvals[gi])} h/week", fill=(30, 30, 30))
    d.text((S + 20, 40 + 28 * len(groups) + 10), f"area = hours ({int(gvals.sum())} total)", fill=(90, 90, 90))
    img.save(args.out)
    arr = np.asarray(img).astype(float)
    check(10, "render", arr.std() > 20, f"{args.out} {img.size[0]}x{img.size[1]}, pixel std {arr.std():.1f}")
    print(f"{10 - fails}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
