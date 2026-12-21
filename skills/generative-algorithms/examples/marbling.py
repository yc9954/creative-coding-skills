#!/usr/bin/env python3
"""Mathematical paper marbling (after Aubrey Jaffer's closed-form maps): paint drops and tine strokes as
area-preserving, invertible maps of the plane.

  drop of radius r at C:    P' = C + (P - C) sqrt(1 + r^2 / |P - C|^2)      inverse: sqrt(1 - r^2 / |Q - C|^2)
  straight tine (B, M, z, u): P' = P + z u^d M,  d = |(P - B) . N|            inverse: P = Q - z u^d M
  circular tine (C, r, z, u): rotate about C by a = z u^d / |P - C|, d = | |P - C| - r |   inverse: rotate by -a
  vortex (C, z, u):          circular tine with r = 0 (the page folds r into z)

z is the largest displacement, u in (0, 1) how fast it fades with distance from the tine (viscosity).
A pattern is a list of operations. Two renderers:
  * raster: map every pixel BACK through the operations, last to first; the first drop it falls inside
    gives the colour (exact, no resampling);
  * vector: map each drop's circle FORWARD through the later operations, subdividing the circle where the
    image's edges get long, and fill the polygons oldest first (SVG for plotters or cutters).
Our own NumPy code, written from the formulas on Jaffer's pages; no code copied.

  python3 marbling.py --out marbling.png [--seed 3] [--svg marbling.svg]
  python3 marbling.py --selftest          # 9 checks, about 20 s
"""
import argparse
import math
import sys
import time
import numpy as np
from PIL import Image, ImageDraw

# ---------------------------------------------------------------- operations


class Drop:
    def __init__(self, c, r, color):
        self.c, self.r, self.color = np.asarray(c, float), float(r), color

    def fwd(self, p):
        d = p - self.c; d2 = np.maximum((d * d).sum(-1, keepdims=True), 1e-300)
        return self.c + d * np.sqrt(1 + self.r ** 2 / d2)

    def inv(self, q):
        d = q - self.c; d2 = np.maximum((d * d).sum(-1, keepdims=True), 1e-300)
        return self.c + d * np.sqrt(np.maximum(0.0, 1 - self.r ** 2 / d2))

    def inside(self, q):
        d = q - self.c
        return (d * d).sum(-1) < self.r ** 2


class Tine:
    def __init__(self, b, direction, z, u):
        self.b = np.asarray(b, float); m = np.asarray(direction, float)
        self.m = m / np.linalg.norm(m); self.n = np.array([-self.m[1], self.m[0]]); self.z, self.u = z, u

    def shift(self, p):
        d = np.abs((p - self.b) @ self.n)
        return (self.z * self.u ** d)[..., None] * self.m

    def fwd(self, p):
        return p + self.shift(p)

    def inv(self, q):              # the shift is along the line, so d (and the shift) is the same before and after
        return q - self.shift(q)


class CircularTine:
    def __init__(self, c, r, z, u):
        self.c, self.r, self.z, self.u = np.asarray(c, float), float(r), z, u

    def rot(self, p, sign):
        d = p - self.c; h = np.maximum(np.linalg.norm(d, axis=-1), 1e-12)
        a = sign * self.z * self.u ** np.abs(h - self.r) / h
        ca, sa = np.cos(a), np.sin(a)
        return self.c + np.stack([ca * d[..., 0] - sa * d[..., 1], sa * d[..., 0] + ca * d[..., 1]], -1)

    def fwd(self, p):
        return self.rot(p, 1.0)

    def inv(self, q):              # rotation keeps |P - C|, so the angle is the same
        return self.rot(q, -1.0)


def Vortex(c, z, u):
    return CircularTine(c, 0.0, z, u)


# ---------------------------------------------------------------- renderers


def render_raster(ops, W, H, background, ss=1):
    """Colour of every pixel: pull it back through the operations; the first drop it lands in owns it."""
    ys, xs = np.mgrid[0:H * ss, 0:W * ss].astype(float)
    q = np.stack([(xs + 0.5) / ss, (ys + 0.5) / ss], -1).reshape(-1, 2)
    owner = np.full(len(q), -1)
    alive = np.arange(len(q))
    for k in range(len(ops) - 1, -1, -1):
        op = ops[k]
        if isinstance(op, Drop):
            hit = op.inside(q[alive])
            owner[alive[hit]] = k
            alive = alive[~hit]
        q[alive] = op.inv(q[alive])
    cols = np.array([op.color if isinstance(op, Drop) else background for op in ops] + [background], float)
    img = cols[owner].reshape(H * ss, W * ss, 3)
    if ss > 1:
        img = img.reshape(H, ss, W, ss, 3).mean((1, 3))
    return img, owner.reshape(H * ss, W * ss)


def drop_polygon(ops, k, max_edge=2.0, start=64, max_points=200000):
    """Boundary of drop k after every later operation, subdividing (in the drop's own angle) any edge whose
    image is longer than max_edge."""
    d = ops[k]; later = ops[k + 1:]
    def image(theta):
        p = d.c + d.r * np.stack([np.cos(theta), np.sin(theta)], -1)
        for op in later:
            p = op.fwd(p)
        return p
    th = np.linspace(0, 2 * np.pi, start, endpoint=False)
    while True:
        pts = image(th)
        nxt = np.roll(pts, -1, 0); long_ = np.linalg.norm(nxt - pts, axis=1) > max_edge
        if not long_.any() or len(th) > max_points:
            return pts
        th_next = np.concatenate([th[1:], [th[0] + 2 * np.pi]])
        th = np.sort(np.concatenate([th, 0.5 * (th + th_next)[long_]]) % (2 * np.pi))


def render_vector(ops, W, H, background, max_edge=2.0):
    img = Image.new("RGB", (W, H), tuple(int(255 * c) for c in background)); dr = ImageDraw.Draw(img)
    polys = []
    for k, op in enumerate(ops):
        if isinstance(op, Drop):
            pts = drop_polygon(ops, k, max_edge)
            polys.append((k, pts, op.color))
            dr.polygon([tuple(p) for p in pts], fill=tuple(int(255 * c) for c in op.color))
    return np.asarray(img) / 255.0, polys


def write_svg(path, polys, W, H, background):
    hexc = lambda c: "#%02x%02x%02x" % tuple(int(255 * v) for v in c)
    with open(path, "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">\n')
        f.write(f'<rect width="{W}" height="{H}" fill="{hexc(background)}"/>\n')
        for _, pts, col in polys:
            d = "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts) + " Z"
            f.write(f'<path d="{d}" fill="{hexc(col)}"/>\n')
        f.write("</svg>\n")


# ---------------------------------------------------------------- a pattern


PALETTE = [(0.07, 0.16, 0.33), (0.85, 0.72, 0.42), (0.62, 0.15, 0.13), (0.93, 0.9, 0.82), (0.2, 0.42, 0.45)]


def pattern(W=800, H=800, seed=3):
    """Stone pattern (random drops), then a nonpareil comb (tines back and forth), a wave of drops, a vortex."""
    rng = np.random.default_rng(seed); ops = []
    for i in range(70):
        ops.append(Drop(rng.uniform([0, 0], [W, H]), rng.uniform(25, 70), PALETTE[i % len(PALETTE)]))
    for k, x in enumerate(np.arange(20, W, 40)):
        ops.append(Tine((x, 0), (0, 1 if k % 2 == 0 else -1), 60, 0.93))
    for y in np.arange(30, H, 60):
        ops.append(Tine((0, y), (1, 0), 25, 0.9))
    for i in range(12):
        ops.append(Drop(rng.uniform([0, 0], [W, H]), rng.uniform(10, 22), PALETTE[(i + 2) % len(PALETTE)]))
    ops.append(Vortex((W * 0.55, H * 0.5), 400.0, 0.985))
    return ops, (0.96, 0.94, 0.88)


# ---------------------------------------------------------------- checks


def selftest():
    ok_all = True
    def check(ok, msg):
        nonlocal ok_all
        ok_all &= bool(ok)
        print(("PASS " if ok else "FAIL ") + msg)
    rng = np.random.default_rng(5)
    t0 = time.time()

    # 1. every operation's inverse undoes it
    ops = [Drop((40, 50), 20, (1, 0, 0)), Tine((10, 5), (0.3, 1.0), 35, 0.9), CircularTine((60, 40), 25, 40, 0.92),
           Vortex((30, 70), 300, 0.97)]
    p = rng.uniform(0, 100, (5000, 2))
    errs = [np.abs(op.inv(op.fwd(p)) - p).max() for op in ops]
    check(max(errs) < 1e-9, "inverse after forward returns the point for drop, tine, circular tine, vortex: max error " +
          " / ".join(f"{e:.1e}" for e in errs))

    # 2. every map preserves area: Jacobian determinant 1 (central differences, away from the drop centre)
    h = 1e-5; dets = []
    for op in ops:
        q = p[np.linalg.norm(p - getattr(op, "c", np.array([1e9, 1e9])), axis=1) > 3]
        jx = (op.fwd(q + [h, 0]) - op.fwd(q - [h, 0])) / (2 * h); jy = (op.fwd(q + [0, h]) - op.fwd(q - [0, h])) / (2 * h)
        dets.append(np.abs(jx[:, 0] * jy[:, 1] - jx[:, 1] * jy[:, 0] - 1).max())
    check(max(dets) < 1e-5, "Jacobian determinant = 1 for all four maps: max |det - 1| " + " / ".join(f"{d:.1e}" for d in dets))

    # 3. concentric drops: the k-th boundary from the outside sits at sqrt(k) r
    r = 30.0; cops = [Drop((200, 200), r, PALETTE[i % 5]) for i in range(6)]
    radii = [np.linalg.norm(drop_polygon(cops, k, 1.0) - [200, 200], axis=1) for k in range(6)]
    pred = [math.sqrt(6 - k) * r for k in range(6)]
    err = max(np.abs(rr - pp).max() for rr, pp in zip(radii, pred))
    check(err < 1e-9, f"6 drops of radius 30 at one point: boundaries at {', '.join(f'{rr.mean():.2f}' for rr in radii)} "
          f"= sqrt(6..1) x 30 (max error {err:.1e})")

    # 4. paint area is conserved: each drop's pixel count after 40 drops and 8 tines = pi r^2
    W = H = 600
    ops2 = [Drop(rng.uniform(150, 450, 2), rng.uniform(20, 40), PALETTE[i % 5]) for i in range(40)]
    ops2 += [Tine((x, 0), (0, 1), 30, 0.92) for x in range(200, 420, 30)]
    _, owner = render_raster(ops2, W, H, (1, 1, 1), ss=2)
    rel = [abs((owner == k).sum() / 4 - math.pi * op.r ** 2) / (math.pi * op.r ** 2) for k, op in enumerate(ops2) if isinstance(op, Drop)]
    check(max(rel) < 0.02, f"40 overlapping drops (r 20-40 px) then 8 tines: every drop keeps pi r^2 of paint, "
          f"pixel count off by {100 * np.mean(rel):.2f}% on average, {100 * max(rel):.2f}% at most (2x2 supersampling)")

    # 5. vector and raster renderers agree
    vec, _ = render_vector(ops2, W, H, (1, 1, 1), max_edge=1.5)
    ras, own = render_raster(ops2, W, H, (1, 1, 1))
    diff = np.any(np.abs(vec - ras) > 0.02, -1)
    edge = np.zeros_like(diff)                      # pixels within 1 px of a change of owner
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            edge |= own != np.roll(np.roll(own, dy, 0), dx, 1)
    off_edge = (diff & ~edge).sum()
    check(diff.mean() < 0.03 and off_edge < 1e-4 * diff.size,
          f"forward-mapped polygons vs pulled-back pixels: {100 * diff.mean():.2f}% of pixels differ, {off_edge} of the "
          f"{diff.size} more than 1 px from a boundary the raster sees (filaments thinner than a pixel); the rest are "
          "boundary pixels that polygon fill and pixel centres round differently")

    # 6. tine profile: a point at distance d from the tine moves z u^d along it
    t = Tine((0, 0), (0, 1), 40, 0.9); ds = np.array([0, 1, 5, 10, 30.0])
    moved = t.fwd(np.stack([ds, np.zeros(5)], -1))[:, 1]
    check(np.allclose(moved, 40 * 0.9 ** ds, atol=1e-12),
          "tine with z 40, u 0.9: points at distance " + ", ".join(f"{d:g}" for d in ds) + " move " +
          ", ".join(f"{m:.2f}" for m in moved) + " = 40 * 0.9^d")

    # 7. combing back and forth: alternate tines give the nonpareil zigzag; area still conserved
    comb = [Drop((300, 300), 120, PALETTE[0])] + [Tine((x, 0), (0, 1 if i % 2 == 0 else -1), 50, 0.93)
                                                    for i, x in enumerate(range(190, 420, 20))]
    poly = drop_polygon(comb, 0, 1.0)
    area = 0.5 * abs(np.dot(poly[:, 0], np.roll(poly[:, 1], -1)) - np.dot(poly[:, 1], np.roll(poly[:, 0], -1)))
    perim0, perim = 2 * math.pi * 120, np.linalg.norm(np.roll(poly, -1, 0) - poly, axis=1).sum()
    check(abs(area / (math.pi * 120 ** 2) - 1) < 1e-3,
          f"drop of radius 120 combed by 12 alternating tines: polygon area {area:.0f} vs pi r^2 {math.pi * 120 ** 2:.0f}, "
          f"outline {perim / perim0:.1f}x longer ({len(poly)} points after subdivision)")

    # 8. without subdivision the outline cuts corners and loses area
    th = np.linspace(0, 2 * np.pi, 64, endpoint=False)
    pts = np.array([120, 120]) * 0 + [300, 300] + 120 * np.stack([np.cos(th), np.sin(th)], -1)
    for op in comb[1:]:
        pts = op.fwd(pts)
    a64 = 0.5 * abs(np.dot(pts[:, 0], np.roll(pts[:, 1], -1)) - np.dot(pts[:, 1], np.roll(pts[:, 0], -1)))
    longest = np.linalg.norm(np.roll(pts, -1, 0) - pts, axis=1).max()
    check(longest > 20,
          f"same comb with the 64 starting points only: edges up to {longest:.0f} px long (subdivided: <= 1 px), so the "
          f"zigzag's tips are cut off; the area is still only {100 * (a64 / (math.pi * 120 ** 2) - 1):+.1f}% off")

    # 9. speed: the gallery pattern at 800x800
    t = time.time(); ops3, bg = pattern(); render_raster(ops3, 800, 800, bg); dt = time.time() - t
    check(dt < 60, f"raster render of {len(ops3)} operations at 800x800: {dt:.1f} s")
    print(f"selftest finished in {time.time() - t0:.1f} s")
    return ok_all


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default="marbling.png")
    ap.add_argument("--svg")
    ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--size", type=int, default=800)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    ops, bg = pattern(a.size, a.size, a.seed)
    img, _ = render_raster(ops, a.size, a.size, bg, ss=2)
    Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(a.out)
    print(f"wrote {a.out} ({len(ops)} operations)")
    if a.svg:
        _, polys = render_vector(ops, a.size, a.size, bg)
        write_svg(a.svg, polys, a.size, a.size, bg)
        print(f"wrote {a.svg} ({sum(len(p) for _, p, _ in polys)} points)")


if __name__ == "__main__":
    main()
