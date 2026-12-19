#!/usr/bin/env python3
"""Isometric graphics: true isometric projection, 2:1 pixel-art dimetric, tile maps and voxel scenes.

True isometric (Wikipedia "Isometric projection"): turn the scene 45 degrees about the vertical, then
tilt it by arcsin(tan 30 deg) = 35.264 deg; the three axes come out equally foreshortened, 120 degrees apart.
Games and pixel art mostly use a 2:1 dimetric variant instead (Wikipedia "Isometric video game
graphics"): axes at arctan(1/2) = 26.565 deg, because a 30-degree line has no neat pixel pattern while a
2:1 line steps exactly two pixels across per pixel down.

This file projects points both ways, rasterises 2:1 and 30-degree lines, converts between screen
pixels and diamond-tile coordinates, and draws voxel scenes back to front (painter's algorithm),
checked against a per-pixel ray cast.

  python3 isometric.py --out isometric.png
  python3 isometric.py --single voxels.png --seed 4
  python3 isometric.py --selftest                 # 11 checks

Written from Wikipedia's "Isometric projection" and "Isometric video game graphics" pages; no code
copied (the tile-picking code on the second page was not used; ours is derived from the projection).
"""
import argparse
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)
TW = 32  # tile width in pixels for the 2:1 view; tile height TW / 2, cube height TW / 2


# ---------------------------------------------------------------- projections
def true_iso_matrix():
    """Rotate 45 deg about z (vertical), then tilt about the screen x axis by alpha = arcsin(tan 30 deg).
    Returns the 2x3 map from (x, y, z) to screen (right, up)."""
    b = math.radians(45)
    a = math.asin(math.tan(math.radians(30)))
    Rz = np.array([[math.cos(b), -math.sin(b), 0], [math.sin(b), math.cos(b), 0], [0, 0, 1]])
    # after Rz, look down from above: screen right = x', screen up = z' cos a - y' sin a
    P = np.array([[1, 0, 0], [0, -math.sin(a), math.cos(a)]])
    return P @ Rz


def pixel_iso(x, y, z, tw=TW):
    """2:1 dimetric to screen pixels (u right, v down)."""
    u = (x - y) * tw / 2
    v = (x + y) * tw / 4 - z * tw / 2
    return u, v


def screen_to_tile(u, v, tw=TW):
    """Inverse of pixel_iso on the ground plane z = 0 (our derivation): returns fractional (x, y)."""
    a = u / (tw / 2)          # x - y
    b = v / (tw / 4)          # x + y
    return (a + b) / 2, (b - a) / 2


# ---------------------------------------------------------------- lines
def raster_line(dx, dy, n):
    """Pixels of a line with slope dy/dx from (0, 0), one pixel per column (|slope| < 1)."""
    xs = np.arange(n)
    ys = np.floor(xs * dy / dx + 0.5).astype(int)
    return xs, ys


def run_lengths(ys):
    runs = []
    cur = 1
    for a, b in zip(ys, ys[1:]):
        if a == b:
            cur += 1
        else:
            runs.append(cur)
            cur = 1
    return runs[1:]  # drop the first (partial) run


# ---------------------------------------------------------------- voxels
FACE = {"top": 1.0, "x": 0.72, "y": 0.5}


def cube_faces(x, y, z, ox, oy):
    """Polygons (screen pixels) of the three visible faces of unit cube (x, y, z): top (+z), +x and +y."""
    def P(a, b, c):
        u, v = pixel_iso(a, b, c)
        return (ox + u, oy + v)
    top = [P(x, y, z + 1), P(x + 1, y, z + 1), P(x + 1, y + 1, z + 1), P(x, y + 1, z + 1)]
    fx = [P(x + 1, y, z), P(x + 1, y + 1, z), P(x + 1, y + 1, z + 1), P(x + 1, y, z + 1)]
    fy = [P(x, y + 1, z), P(x + 1, y + 1, z), P(x + 1, y + 1, z + 1), P(x, y + 1, z + 1)]
    return {"top": top, "x": fx, "y": fy}


def voxel_scene(seed=0, n=12):
    rng = np.random.default_rng(seed)
    X, Y = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
    h = 2 + 1.6 * np.sin(X / 2.3 + rng.random() * 6) + 1.4 * np.cos(Y / 1.9 + rng.random() * 6)
    h = np.clip(np.round(h), 1, 6).astype(int)
    vox = set()
    for i in range(n):
        for j in range(n):
            for k in range(h[i, j]):
                vox.add((i, j, k))
    for _ in range(3):
        i, j = rng.integers(1, n - 1, 2)
        for k in range(h[i, j], h[i, j] + rng.integers(2, 5)):
            vox.add((int(i), int(j), int(k)))
    return vox


def colour_of(v, face):
    i, j, k = v
    base = np.array([90, 150, 110]) if k < 3 else (np.array([200, 190, 150]) if k < 6 else np.array([230, 230, 240]))
    return tuple(int(c * FACE[face]) for c in base)


def painter(vox, W, H, ox, oy):
    """Back to front by x + y + z (larger sums are nearer the viewer); faces hidden by a neighbour skipped."""
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    order = sorted(vox, key=lambda v: (v[0] + v[1] + v[2], v[2], v[0]))
    drawn = 0
    for v in order:
        x, y, z = v
        faces = cube_faces(x, y, z, ox, oy)
        for f, nb in (("x", (x + 1, y, z)), ("y", (x, y + 1, z)), ("top", (x, y, z + 1))):
            if nb in vox:
                continue
            dr.polygon(faces[f], fill=colour_of(v, f))
            drawn += 1
    return im, drawn


def raycast(vox, W, H, ox, oy, step=0.01):
    """Per pixel centre: walk from the viewer along -(1,1,1) and colour by the face of the first voxel hit."""
    img = np.zeros((H, W, 3), np.uint8) + np.array(BG, np.uint8)
    if not vox:
        return img
    arr = np.array(sorted(vox))
    lo, hi = arr.min(0), arr.max(0) + 1
    occ = np.zeros(tuple(hi - lo + 2), bool)
    for v in vox:
        occ[tuple(np.array(v) - lo + 1)] = True
    tmax = float((hi - lo).sum()) + 3
    ts = np.arange(tmax, -tmax, -step)
    for py in range(H):
        for px in range(W):
            u, v = px + 0.5 - ox, py + 0.5 - oy
            gx, gy = screen_to_tile(u, v)          # point on z = 0 that projects here
            pts = np.stack([gx + ts, gy + ts, ts], 1)  # the whole view line (kernel direction (1, 1, 1))
            cells = np.floor(pts).astype(int) - lo + 1
            ok = ((cells >= 0) & (cells < np.array(occ.shape))).all(1)
            idx = np.nonzero(ok)[0]
            if len(idx) == 0:
                continue
            c = cells[idx]
            hit = occ[c[:, 0], c[:, 1], c[:, 2]]
            if not hit.any():
                continue
            first = idx[np.argmax(hit)]
            prev = cells[first - 1] if first > 0 else cells[first] + 1
            d = prev - cells[first]
            face = "top" if d[2] > 0 else ("x" if d[0] > 0 else "y")
            vv = tuple(cells[first] + lo - 1)
            img[py, px] = colour_of(vv, face)
    return img


# ---------------------------------------------------------------- tiles
def diamond_mask(W, H, tx, ty, ox, oy, tw=TW):
    """Pixels whose centre maps into tile (tx, ty) under screen_to_tile (half-open floor rule)."""
    py, px = np.mgrid[0:H, 0:W]
    gx, gy = screen_to_tile(px + 0.5 - ox, py + 0.5 - oy, tw)
    return (np.floor(gx) == tx) & (np.floor(gy) == ty)


# ---------------------------------------------------------------- render
def render(out, seed=0):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Isometric: true 120-degree axes, 2:1 pixel art, tile maps, voxels drawn back to front", fill=(200, 200, 210))
    # 1: axes, true iso (left) and 2:1 (right)
    M = true_iso_matrix()
    for cx, mode in ((75, "true"), (195, "2:1")):
        cy = 150
        for k, col in enumerate([(235, 120, 95), (120, 200, 210), (180, 200, 120)]):
            e = np.eye(3)[k]
            if mode == "true":
                s = M @ e
                du, dv = 55 * s[0] / 0.8165, -55 * s[1] / 0.8165
            else:
                u, v = pixel_iso(*e)
                du, dv = 55 * u / 16 / 1.118, 55 * v / 16 / 1.118
            dr.line([(cx, cy), (cx + du, cy + dv)], fill=col, width=3)
        dr.text((cx - 22, 230), "true iso" if mode == "true" else "2:1 dimetric", fill=(180, 180, 190))
    dr.text((20, 284), "axes: 120/120/120 vs 116.6/116.6/126.9", fill=(180, 180, 190))
    # 2: pixel lines, zoomed
    z = Image.new("RGB", (46, 46), BG)
    zd = ImageDraw.Draw(z)
    for row, (dx, dy) in enumerate([(2, 1), (math.sqrt(3), 1)]):
        xs, ys = raster_line(dx, dy, 40)
        for x, y in zip(xs, ys):
            zd.point((3 + x, 4 + row * 22 + y), fill=(240, 200, 120) if row == 0 else (150, 170, 230))
    im.paste(z.resize((230, 230), Image.NEAREST), (265, 40))
    dr.text((265, 284), "2:1 line (top) vs 30-degree line", fill=(180, 180, 190))
    # 3: tile map with picking
    tm = Image.new("RGB", (230, 230), BG)
    tarr = np.asarray(tm).copy()
    rng = np.random.default_rng(seed)
    for tx in range(7):
        for ty in range(7):
            m = diamond_mask(230, 230, tx, ty, 115, 60)
            col = (70, 130, 190) if (tx - 3) ** 2 + (ty - 3) ** 2 < 3 else ((90, 150, 100) if (tx + ty) % 2 else (110, 170, 115))
            tarr[m] = col
    tm = Image.fromarray(tarr)
    td = ImageDraw.Draw(tm)
    for _ in range(6):
        u, v = rng.uniform(-90, 90), rng.uniform(70, 160)
        gx, gy = screen_to_tile(u - 0.0, v - 60)
        tx, ty = int(math.floor(gx)), int(math.floor(gy))
        if 0 <= tx < 7 and 0 <= ty < 7:
            cu, cv = pixel_iso(tx + 0.5, ty + 0.5, 0)
            td.line([(115 + u, v), (115 + cu, 60 + cv)], fill=(255, 255, 255))
            td.ellipse([115 + u - 3, v - 3, 115 + u + 3, v + 3], fill=(255, 90, 90))
    im.paste(tm, (510, 40))
    dr.text((510, 284), "diamond tiles, clicks mapped to tiles", fill=(180, 180, 190))
    # 4: voxel terrain
    vox = voxel_scene(seed, 9)
    vim, _ = painter(vox, 460, 460, 230, 150)
    box = Image.fromarray((np.asarray(vim) != np.array(BG, np.uint8)).any(-1).astype(np.uint8) * 255).getbbox()
    vim = vim.crop(box)
    vim.thumbnail((230, 230), Image.LANCZOS)
    im.paste(vim, (755 + (230 - vim.width) // 2, 40 + (230 - vim.height) // 2))
    dr.text((755, 284), "voxels, painter's algorithm", fill=(180, 180, 190))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def angle_between(a, b):
    return math.degrees(math.acos(np.dot(a, b) / np.linalg.norm(a) / np.linalg.norm(b)))


def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    M = true_iso_matrix()
    axes = [M @ e for e in np.eye(3)]
    lens = [np.linalg.norm(a) for a in axes]
    angs = sorted(angle_between(axes[i], axes[j]) for i, j in ((0, 1), (1, 2), (0, 2)))
    check("true isometric: 45 deg turn then arcsin(tan 30 deg) tilt gives equal foreshortening and axes 120 deg apart (page)",
          max(lens) - min(lens) < 1e-12 and all(abs(a - 120) < 1e-9 for a in angs),
          f"axis lengths {lens[0]:.6f} (= sqrt(2/3), our derivation), angles {angs[0]:.6f}")

    a1 = math.degrees(math.asin(math.tan(math.radians(30))))
    a2 = math.degrees(math.atan(math.sin(math.radians(45))))
    a3 = math.degrees(math.atan(1 / math.sqrt(2)))
    check("tilt angle arcsin(tan 30) = arctan(sin 45) = arctan(1/sqrt 2) = 35.264 deg (both pages)",
          abs(a1 - a2) < 1e-12 and abs(a1 - a3) < 1e-12 and abs(a1 - 35.264) < 5e-4, f"{a1:.6f} deg")

    ax2 = [np.array(pixel_iso(*e)) * np.array([1, -1]) for e in np.eye(3)]
    a21 = sorted(angle_between(ax2[i], ax2[j]) for i, j in ((0, 1), (1, 2), (0, 2)))
    slope = math.degrees(math.atan2(-ax2[0][1], ax2[0][0]))
    check("2:1 pixel view: ground axes at arctan(1/2) = 26.565 deg, axis angles 116.565 / 116.565 / 126.870 (page)",
          abs(abs(slope) - 26.565) < 1e-3 and np.allclose(a21, [116.565, 116.565, 126.870], atol=1e-3),
          f"slope {abs(slope):.3f} deg, angles " + " / ".join(f"{a:.3f}" for a in a21))

    _, y2 = raster_line(2, 1, 200)
    _, y30 = raster_line(math.sqrt(3), 1, 200)
    r2, r30 = run_lengths(y2), run_lengths(y30)
    check("a 2:1 line steps exactly 2 pixels per row; a 30-degree line mixes 1- and 2-pixel steps (page: no neat pattern)",
          set(r2) == {2} and len(set(r30)) > 1, f"2:1 runs {sorted(set(r2))}; 30-degree runs {sorted(set(r30))}, mean {np.mean(r30):.3f} (our measurement)")

    rng = np.random.default_rng(0)
    pts = rng.uniform(-20, 20, (5000, 2))
    back = np.array([screen_to_tile(*pixel_iso(x, y, 0)) for x, y in pts])
    err = float(np.abs(back - pts).max())
    centres_ok = all(screen_to_tile(*pixel_iso(i + 0.5, j + 0.5, 0)) == (i + 0.5, j + 0.5) for i in range(20) for j in range(20))
    check("screen <-> tile conversion round-trips (our inverse of the 2:1 projection)", err < 1e-12 and centres_ok,
          f"5000 random ground points, max error {err:.1e}; 400 tile centres exact")

    Wt, Ht = 400, 240
    cover = np.zeros((Ht, Wt), int)
    for tx in range(-12, 30):
        for ty in range(-12, 30):
            cover += diamond_mask(Wt, Ht, tx, ty, 200, 20)
    inner = cover[30:200, 80:320]
    areas = {int(diamond_mask(Wt, Ht, 4, 4, 200, 20).sum()), int(diamond_mask(Wt, Ht, 7, 5, 200, 20).sum())}
    check("diamond tiles cover the screen once: no gaps, no overlaps, each tile TW x TW/2 / 2 pixels",
          inner.min() == 1 and inner.max() == 1 and areas == {TW * TW // 4}, f"interior covered exactly once, tile area {areas} px (32 x 16 / 2 = 256)")

    k1 = np.array(pixel_iso(0.3, 0.7, 0.2))
    k2 = np.array(pixel_iso(1.3, 1.7, 1.2))
    kt = M @ np.array([1.0, 1.0, 1.0])
    check("depth is lost along (1, 1, 1): (x, y, z) and (x + 1, y + 1, z + 1) land on the same pixel (why stacked scenes can mislead)",
          np.allclose(k1, k2) and np.abs(kt).max() < 1e-12,
          "both the 2:1 and the true isometric view send (1, 1, 1) to 0 (our derivation); the page shows depth that cannot be read locally")

    vox = voxel_scene(3, 6)
    W, H, ox, oy = 180, 160, 90, 40
    pim, drawn = painter(vox, W, H, ox, oy)
    rim = raycast(vox, W, H, ox, oy)
    P = np.asarray(pim)
    lit = (P != np.array(BG)).any(-1) | (rim != np.array(BG)).any(-1)
    same = (P == rim).all(-1)
    agree = float(same[lit].mean())
    edge = np.zeros(same.shape, bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            edge |= ~(np.roll(np.roll(P, dy, 0), dx, 1) == P).all(-1)
    off_edge = int((~same & ~edge).sum())
    check("painter's algorithm (back to front by x + y + z) matches a per-pixel ray cast away from polygon edges",
          off_edge == 0 and agree > 0.9,
          f"{agree:.2%} of {int(lit.sum())} covered pixels identical; all {int((~same).sum())} differences sit within 1 px of an edge (our measurement)")

    hidden = 0
    for (x, y, z) in vox:
        for nb in ((x + 1, y, z), (x, y + 1, z), (x, y, z + 1)):
            hidden += nb in vox
    check("faces against a neighbour are skipped: drawn + hidden = 3 faces per voxel", drawn + hidden == 3 * len(vox),
          f"{len(vox)} voxels, {drawn} faces drawn, {hidden} skipped")

    ordered = sorted(vox, key=lambda v: sum(v))
    pos = {v: i for i, v in enumerate(ordered)}
    occl = all(pos[v] < pos[(v[0] + 1, v[1] + 1, v[2] + 1)] for v in vox if (v[0] + 1, v[1] + 1, v[2] + 1) in vox)
    check("a voxel is always drawn before the one that hides it exactly", occl, "every (x, y, z) precedes (x + 1, y + 1, z + 1)")

    a = render(f"{tmp}/iso_a.png")
    b = render(f"{tmp}/iso_b.png")
    A, B = np.asarray(a, float), np.asarray(b, float)
    sd = float(A.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A, B) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="isometric.png")
    ap.add_argument("--single", help="write one voxel scene here")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.single:
        painter(voxel_scene(a.seed, 14), 900, 700, 450, 200)[0].save(a.single)
        print(f"wrote {a.single}")
        return
    render(a.out, a.seed)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
