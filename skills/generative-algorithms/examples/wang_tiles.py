#!/usr/bin/env python3
"""Wang tiles and autotiling: edge-matched tiles, seamless textures, corner tiles and the 47-tile blob set.

Wang tiles are squares with a colour on each edge, never rotated; a tiling is valid when every shared edge
has the same colour on both sides. Cohen, Shade, Hiller and Deussen ("Wang Tiles for Image and Texture
Generation", SIGGRAPH 2003) use small sets to cover the plane without visible repeats:

  - Tile set: hc horizontal-edge colours (north/south) and vc vertical-edge colours (west/east); for every
    (north, west) pair give two tiles, so 2 hc vc tiles (8, 12, 18). Lay tiles in scanline order and pick
    one of the two tiles that match the north and west neighbours at random. Every step has a choice, so
    nothing repeats and the scan never gets stuck.
  - Texture: give each edge colour its own diamond-shaped sample (a square turned 45 degrees, centred on
    the edge). A tile is four triangles, one from each of its edges' diamonds. Across a tile edge both sides
    come from the same diamond, so edges are seamless; the seams move inside the tiles, onto the diagonals.

Game autotiling sorts tilesets by what the art depends on (Boris the Brave, "Classification of tilesets"):

  - Corner tiles (marching squares): each corner is land or water, index = sum of 2^corner, 16 tiles.
  - Edge tiles (Wang tiles proper): each edge is one of two values, 16 tiles.
  - Blob tiles: edges and corners, but a corner may be set only when both of its edges are set; 256 raw
    patterns shrink to 47. Painters paint cells; the tile of a cell comes from its 8 neighbours.

  python3 wang_tiles.py --out wang_tiles.png
  python3 wang_tiles.py --hc 3 --vc 3 --grid 40 --single texture.png        # 18-tile texture
  python3 wang_tiles.py --selftest                                          # 11 checks

Written from Cohen et al. 2003 and Boris the Brave's "Classification of Tilesets"; no code copied.
"""
import argparse
import itertools
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)
N_, E_, S_, W_ = 0, 1, 2, 3


# ---------------------------------------------------------------- edge Wang tiles
def tile_set(hc=2, vc=2, seed=0):
    """2 * hc * vc tiles (n, e, s, w). For each (n, w) there are two tiles whose (s, e) differ in both
    entries, and every colour appears on south and east edges."""
    tiles = []
    for n in range(hc):
        for w in range(vc):
            s1, e1 = (n + w) % hc, (n + 2 * w) % vc
            s2, e2 = (s1 + 1) % hc, (e1 + 1) % vc
            tiles.append((n, e1, s1, w))
            tiles.append((n, e2, s2, w))
    return tiles


def scanline_tiling(tiles, rows, cols, seed=0):
    rng = np.random.default_rng(seed)
    by_nw = {}
    for i, t in enumerate(tiles):
        by_nw.setdefault((t[N_], t[W_]), []).append(i)
    hc = max(t[N_] for t in tiles) + 1
    vc = max(t[W_] for t in tiles) + 1
    grid = np.zeros((rows, cols), int)
    for r in range(rows):
        for c in range(cols):
            n = tiles[grid[r - 1, c]][S_] if r else int(rng.integers(hc))
            w = tiles[grid[r, c - 1]][E_] if c else int(rng.integers(vc))
            options = by_nw[(n, w)]
            grid[r, c] = options[int(rng.integers(len(options)))]
    return grid


def valid(tiles, grid):
    T = np.array(tiles)[grid]
    ok_h = np.all(T[:, :-1, E_] == T[:, 1:, W_])
    ok_v = np.all(T[:-1, :, S_] == T[1:, :, N_])
    return bool(ok_h and ok_v)


def period_score(grid, max_shift=24):
    """Largest fraction of equal tiles between the grid and a shifted copy (over non-zero shifts)."""
    best = 0.0
    R, C = grid.shape
    for dy in range(0, max_shift + 1):
        for dx in range(-max_shift, max_shift + 1):
            if dy == 0 and dx <= 0:
                continue
            a = grid[dy:, max(dx, 0):C + min(dx, 0)]
            b = grid[:R - dy, max(-dx, 0):C - max(dx, 0)]
            best = max(best, float((a == b).mean()))
    return best


# ---------------------------------------------------------------- texture by diamonds
def value_noise(size, cells, rng):
    g = rng.random((cells + 1, cells + 1))
    x = np.linspace(0, cells, size, endpoint=False)
    i = x.astype(int)
    f = x - i
    f = f * f * (3 - 2 * f)
    a = g[i][:, i]
    b = g[i][:, i + 1]
    c = g[i + 1][:, i]
    d = g[i + 1][:, i + 1]
    fx, fy = f[None, :], f[:, None]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def diamond_samples(colours, size, seed=0, kind="h"):
    """One square sample per edge colour; the diamond inscribed in it is what tiles use."""
    rng = np.random.default_rng(seed + (0 if kind == "h" else 1000))
    out = []
    for k in range(colours):
        v = 0.0
        for o, cells in enumerate((3, 6, 12)):
            v = v + value_noise(size, cells, rng) / (o + 1)
        v = (v - v.min()) / (v.max() - v.min())
        out.append(v)
    return out


def tile_images(tiles, size, seed=0, feather=0.0):
    """Each tile: N triangle from the north edge's diamond (the lower half of a sample centred on the tile's
    top edge), and so on. A sample is size x size, centred on the edge midpoint."""
    hc = max(t[N_] for t in tiles) + 1
    vc = max(t[W_] for t in tiles) + 1
    H = diamond_samples(hc, size, seed, "h")
    V = diamond_samples(vc, size, seed, "v")
    yy, xx = np.mgrid[0:size, 0:size] + 0.5
    u, v = xx / size, yy / size
    tri = np.select([(v <= u) & (v <= 1 - u), (u >= v) & (u >= 1 - v), (v >= u) & (v >= 1 - u)], [N_, E_, S_], W_)
    # how far inside each triangle a pixel is (positive inside); used to feather the diagonal seams
    m = {N_: np.minimum(u - v, 1 - u - v), E_: np.minimum(u - v, u + v - 1),
         S_: np.minimum(v - u, u + v - 1), W_: np.minimum(v - u, 1 - u - v)}
    if feather > 0:
        wts = {k: np.clip(m[k] / feather + 0.5, 0, 1) for k in m}
    else:
        wts = {k: (tri == k).astype(float) for k in m}
    tot = sum(wts.values())
    h2 = size // 2
    imgs = []
    for t in tiles:
        # north triangle: rows 0..h2 of the tile = lower half of the north sample (rows h2..size)
        src = {N_: np.roll(H[t[N_]], -h2, axis=0), S_: np.roll(H[t[S_]], h2, axis=0),
               W_: np.roll(V[t[W_]], -h2, axis=1), E_: np.roll(V[t[E_]], h2, axis=1)}
        imgs.append(sum(wts[k] * src[k] for k in src) / tot)
    return imgs, tri


def assemble(grid, imgs):
    size = imgs[0].shape[0]
    R, C = grid.shape
    out = np.zeros((R * size, C * size))
    for r in range(R):
        for c in range(C):
            out[r * size:(r + 1) * size, c * size:(c + 1) * size] = imgs[grid[r, c]]
    return out


# ---------------------------------------------------------------- corner tiles (marching squares)
def corner_index(vgrid):
    """Tile index per cell from a (rows+1, cols+1) vertex grid: NW 1, NE 2, SE 4, SW 8."""
    nw, ne = vgrid[:-1, :-1], vgrid[:-1, 1:]
    sw, se = vgrid[1:, :-1], vgrid[1:, 1:]
    return nw * 1 + ne * 2 + se * 4 + sw * 8


def corner_bits(idx):
    return np.stack([(idx >> b) & 1 for b in range(4)], -1)  # NW, NE, SE, SW


def corner_art(size):
    """16 tiles drawn by thresholding the bilinear blend of the corner values (smooth coastlines)."""
    yy, xx = np.mgrid[0:size, 0:size] + 0.5
    u, v = xx / size, yy / size
    tiles = []
    for idx in range(16):
        nw, ne, se, sw = [(idx >> b) & 1 for b in range(4)]
        f = nw * (1 - u) * (1 - v) + ne * u * (1 - v) + se * u * v + sw * (1 - u) * v
        tiles.append(f)
    return tiles


# ---------------------------------------------------------------- blob tiles (47)
# neighbour order: N, NE, E, SE, S, SW, W, NW -> bits 0..7
OFFS = [(-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1)]
CORNERS = {1: (0, 2), 3: (2, 4), 5: (4, 6), 7: (6, 0)}  # corner bit -> its two edge bits


def blob_reduce(mask):
    for c, (a, b) in CORNERS.items():
        if not ((mask >> a) & 1 and (mask >> b) & 1):
            mask &= ~(1 << c)
    return mask


def blob_set():
    return sorted({blob_reduce(m) for m in range(256)})


def blob_index(cells):
    """8-neighbour blob mask (reduced) for every filled cell; -1 for empty cells. Outside the map is empty."""
    R, C = cells.shape
    P = np.zeros((R + 2, C + 2), int)
    P[1:-1, 1:-1] = cells
    raw = np.zeros((R, C), int)
    for bit, (dy, dx) in enumerate(OFFS):
        raw |= P[1 + dy:R + 1 + dy, 1 + dx:C + 1 + dx] << bit
    red = np.vectorize(blob_reduce)(raw)
    return np.where(cells == 1, red, -1)


def rotate_mask(m):
    """Rotate a blob mask a quarter turn clockwise (N -> E)."""
    out = 0
    for b in range(8):
        if (m >> b) & 1:
            out |= 1 << ((b + 2) % 8)
    return out


def mirror_mask(m):
    """Mirror left-right: E <-> W, NE <-> NW, SE <-> SW."""
    perm = [0, 7, 6, 5, 4, 3, 2, 1]
    out = 0
    for b in range(8):
        if (m >> b) & 1:
            out |= 1 << perm[b]
    return out


def blob_art(mask, size, inset=0.3):
    """A filled cell: centre square, plus a bar to each set edge, plus each set corner square."""
    a = np.zeros((size, size), bool)
    i0, i1 = int(size * inset), int(size * (1 - inset))
    a[i0:i1, i0:i1] = True
    if mask & 1:
        a[:i1, i0:i1] = True
    if mask & 4:
        a[i0:i1, i0:] = True
    if mask & 16:
        a[i0:, i0:i1] = True
    if mask & 64:
        a[i0:i1, :i1] = True
    if mask & 2:
        a[:i0, i1:] = True
    if mask & 8:
        a[i1:, i1:] = True
    if mask & 32:
        a[i1:, :i0] = True
    if mask & 128:
        a[:i0, :i0] = True
    return a


# ---------------------------------------------------------------- drawing
PAL = [(70, 140, 220), (235, 170, 70), (110, 200, 140), (220, 100, 130)]


def draw_edge_tiles(tiles, grid, size_px):
    R, C = grid.shape
    cell = size_px // C
    im = Image.new("RGB", (cell * C, cell * R), BG)
    dr = ImageDraw.Draw(im)
    for r in range(R):
        for c in range(C):
            t = tiles[grid[r, c]]
            x0, y0 = c * cell, r * cell
            x1, y1 = x0 + cell, y0 + cell
            cx, cy = x0 + cell / 2, y0 + cell / 2
            tri = {N_: [(x0, y0), (x1, y0), (cx, cy)], E_: [(x1, y0), (x1, y1), (cx, cy)],
                   S_: [(x0, y1), (x1, y1), (cx, cy)], W_: [(x0, y0), (x0, y1), (cx, cy)]}
            for side in (N_, E_, S_, W_):
                col = PAL[t[side]] if side in (N_, S_) else tuple(int(v * 0.6) for v in PAL[2 + t[side] % 2])
                dr.polygon(tri[side], fill=col)
            dr.rectangle([x0, y0, x1 - 1, y1 - 1], outline=(14, 15, 20))
    return im.resize((size_px, size_px), Image.LANCZOS)


def shade(v, lo=(25, 50, 40), hi=(200, 225, 160)):
    v = np.clip(v, 0, 1)[..., None]
    return (np.array(lo) * (1 - v) + np.array(hi) * v).astype(np.uint8)


def render(out, seed=0):
    W, H, P = 1000, 340, 230
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Wang tiles and autotiling", fill=(200, 200, 210))
    tiles = tile_set(2, 2)
    grid = scanline_tiling(tiles, 10, 10, seed)
    p1 = draw_edge_tiles(tiles, grid, P)
    # texture from 18 tiles
    t18 = tile_set(3, 3)
    g18 = scanline_tiling(t18, 8, 8, seed + 1)
    imgs, _ = tile_images(t18, 48, seed, feather=0.12)
    tex = assemble(g18, imgs)
    v = np.clip((tex - 0.25) * 1.8, 0, 1)
    p2 = Image.fromarray(shade(v, (30, 40, 70), (150, 210, 240))).resize((P, P), Image.LANCZOS)
    # corner tiles from a random vertex grid
    rng = np.random.default_rng(seed + 2)
    field = value_noise(17, 4, rng)
    vg = (field > 0.5).astype(int)
    idx = corner_index(vg)
    art = corner_art(40)
    big = assemble(idx, art)
    land = big > 0.5
    rgb = np.where(land[..., None], np.array([120, 180, 100], np.uint8), np.array([40, 80, 140], np.uint8))
    edge = land ^ np.roll(land, 1, 0) | land ^ np.roll(land, 1, 1)
    rgb[edge] = (235, 225, 170)
    p3 = Image.fromarray(rgb.astype(np.uint8)).resize((P, P), Image.LANCZOS)
    # blob tiles: a cave
    rng = np.random.default_rng(seed + 3)
    cave = (value_noise(20, 5, rng) > 0.45).astype(int)
    bi = blob_index(cave)
    cell = 24
    out_a = np.zeros((20 * cell, 20 * cell, 3), np.uint8)
    out_a[:] = (32, 26, 30)
    for r in range(20):
        for c in range(20):
            if bi[r, c] >= 0:
                a = blob_art(int(bi[r, c]), cell)
                blk = out_a[r * cell:(r + 1) * cell, c * cell:(c + 1) * cell]
                blk[a] = (205, 160, 110)
    fill = (out_a == (205, 160, 110)).all(-1)
    inner = fill & np.roll(fill, 1, 0) & np.roll(fill, -1, 0) & np.roll(fill, 1, 1) & np.roll(fill, -1, 1)
    out_a[fill & ~inner] = (250, 225, 180)  # outline shows the notches the 47 pieces make
    p4 = Image.fromarray(out_a).resize((P, P), Image.LANCZOS)
    labels = ("8 edge tiles, random scanline", "texture from 18 tiles, feathered seams",
              "corner tiles: 16 coast pieces", "blob tiles: 47 pieces from 8 neighbours")
    for i, (p, s) in enumerate(zip((p1, p2, p3, p4), labels)):
        x = 20 + i * 245
        im.paste(p, (x, 40))
        dr.text((x, 284), s, fill=(200, 200, 210))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    # 1 tile set structure
    info, ok = [], True
    for hc, vc in ((2, 2), (3, 2), (3, 3)):
        t = tile_set(hc, vc)
        nw = {}
        for x in t:
            nw.setdefault((x[N_], x[W_]), []).append(x)
        two = all(len(v) == 2 and v[0][S_] != v[1][S_] and v[0][E_] != v[1][E_] for v in nw.values())
        cover = len(nw) == hc * vc and {x[S_] for x in t} == set(range(hc)) and {x[E_] for x in t} == set(range(vc))
        ok &= two and cover and len(t) == 2 * hc * vc and len(set(t)) == len(t)
        info.append(f"{hc}x{vc}: {len(t)} tiles")
    check("tile sets: two tiles for every north-west pair, every colour reachable", ok, ", ".join(info) + " (Cohen: 8, 12, 18)")

    # 2 scanline tilings are valid
    sizes = []
    ok = True
    for hc, vc in ((2, 2), (3, 2), (3, 3)):
        t = tile_set(hc, vc)
        g = scanline_tiling(t, 200, 200, seed=hc * 10 + vc)
        ok &= valid(t, g)
        sizes.append(g.size)
    check("random scanline tiling never gets stuck and every edge matches", ok, f"3 tile sets x 200 x 200 tiles, all edges match")

    # 3 uniform use
    t = tile_set(2, 2)
    g = scanline_tiling(t, 300, 300, seed=7)
    freq = np.bincount(g.ravel(), minlength=8) / g.size
    check("all 8 tiles are used about equally", np.abs(freq - 1 / 8).max() < 0.01,
          "shares " + ", ".join(f"{f:.3f}" for f in freq))

    # 4 no period
    g = scanline_tiling(t, 96, 96, seed=3)
    ps = period_score(g, 24)
    check("no translation repeats the tiling", ps < 0.2,
          f"best match of the 96 x 96 tiling with any shifted copy (shifts up to 24): {ps:.3f} of tiles (1/8 = 0.125 by chance)")

    # 5, 6 seamless edges, seams on the diagonals
    t18 = tile_set(3, 3)
    imgs, tri = tile_images(t18, 48, seed=0)
    g = scanline_tiling(t18, 12, 12, seed=5)
    tex = assemble(g, imgs)
    s = 48
    dx = np.abs(np.diff(tex, axis=1))  # dx[:, j] is the step from column j to j+1
    edge_cols = np.arange(s - 1, tex.shape[1] - 1, s)
    across = float(dx[:, edge_cols].mean())
    inside_mask = np.ones(dx.shape[1], bool)
    inside_mask[edge_cols] = False
    inside_all = float(dx[:, inside_mask].mean())
    # diagonal seams: steps between pixels of different triangles inside one tile
    yy, xx = np.mgrid[0:s, 0:s - 1]
    seam = (tri[:, :-1] != tri[:, 1:])
    D = np.zeros_like(dx, bool)
    for c in range(12):
        D[:, c * s:c * s + s - 1] = np.tile(seam, (12, 1))
    on_seam = float(dx[D].mean())
    off = float(dx[~D & inside_mask[None, :]].mean())
    check("tile edges are seamless: the step across an edge is no larger than an ordinary step",
          across / off < 1.25, f"mean step across tile edges {across:.4f}, elsewhere {off:.4f} (ratio {across / off:.2f})")
    imgs_f, _ = tile_images(t18, 48, seed=0, feather=0.12)
    tf = assemble(g, imgs_f)
    dxf = np.abs(np.diff(tf, axis=1))
    on_f = float(dxf[D].mean())
    across_f = float(dxf[:, edge_cols].mean())
    check("the seams sit on the tile diagonals, where four diamonds meet (Cohen's artifact); feathering hides them",
          on_seam > 2 * off and on_f < 0.5 * on_seam and across_f < 1.25 * off,
          f"mean step across diagonals {on_seam:.4f} vs {off:.4f} elsewhere ({on_seam / off:.1f}x); feathered "
          f"{on_f:.4f}, edges still {across_f:.4f} (our measurement)")

    # 7 corner tiles
    rng = np.random.default_rng(4)
    vg = (rng.random((61, 61)) > 0.5).astype(int)
    idx = corner_index(vg)
    bits = corner_bits(idx)
    dec = np.zeros_like(vg)
    dec[:-1, :-1] = bits[..., 0]
    dec[:-1, -1] = bits[:, -1, 1]
    dec[-1, :-1] = bits[-1, :, 3]
    dec[-1, -1] = bits[-1, -1, 2]
    shared = bool(np.all(bits[:, :-1, 1] == bits[:, 1:, 0]) and np.all(bits[:-1, :, 3] == bits[1:, :, 0]))
    check("corner tiles: index = sum of 2^corner, neighbours agree on shared corners, all 16 used",
          np.array_equal(dec, vg) and shared and len(np.unique(idx)) == 16,
          f"60 x 60 cells decode back to the vertex grid; {len(np.unique(idx))} distinct tiles")

    # 8 corner art is continuous across tile edges
    art = corner_art(32)
    big = assemble(idx[:20, :20], art)
    st = np.abs(np.diff(big, axis=1))
    bmask = np.zeros(st.shape[1], bool)
    bmask[31::32] = True
    jump = st[:, bmask].max()
    inner = st[:, ~bmask].max()
    check("corner-tile coastlines join across tile edges", jump <= 1.01 * inner,
          f"largest step across tile edges {jump:.4f}, inside tiles {inner:.4f} (bilinear blend of shared corners)")

    # 9 blob set
    bs = blob_set()
    sym = all(rotate_mask(m) in bs and mirror_mask(m) in bs for m in bs)
    check("blob tiles: 256 patterns reduce to 47, closed under turns and mirrors", len(bs) == 47 and sym and 255 in bs and 0 in bs,
          f"{len(bs)} tiles; with only edges there would be {len({m & 0b01010101 for m in range(256)})}")

    # 10 autotiling a random map
    rng = np.random.default_rng(9)
    cells = (rng.random((300, 300)) > 0.35).astype(int)
    bi = blob_index(cells)
    used = set(np.unique(bi[bi >= 0]).tolist())
    # mutual consistency: if a cell has its E bit, the cell to its right exists and has W bit
    e = (bi[:, :-1] >= 0) & ((bi[:, :-1] >> 2) & 1 == 1)
    w = (bi[:, 1:] >= 0) & ((bi[:, 1:] >> 6) & 1 == 1)
    s_ = (bi[:-1] >= 0) & ((bi[:-1] >> 4) & 1 == 1)
    n_ = (bi[1:] >= 0) & ((bi[1:] >> 0) & 1 == 1)
    check("autotiling: every cell gets one of the 47, neighbours agree, all 47 appear",
          used <= set(bs) and len(used) == 47 and np.array_equal(e, w) and np.array_equal(s_, n_),
          f"{int((bi >= 0).sum())} filled cells use {len(used)} tiles; edge bits agree both ways")

    # 11 render
    a = render(f"{tmp}/wang_a.png")
    b = render(f"{tmp}/wang_b.png")
    A_, B_ = np.asarray(a, float), np.asarray(b, float)
    sd = float(A_.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A_, B_) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="wang_tiles.png")
    ap.add_argument("--hc", type=int, default=2)
    ap.add_argument("--vc", type=int, default=2)
    ap.add_argument("--grid", type=int, default=24)
    ap.add_argument("--tile", type=int, default=48)
    ap.add_argument("--single", help="write one seamless texture here")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.single:
        t = tile_set(a.hc, a.vc)
        g = scanline_tiling(t, a.grid, a.grid, a.seed)
        imgs, _ = tile_images(t, a.tile, a.seed)
        Image.fromarray(shade(assemble(g, imgs))).save(a.single)
        print(f"wrote {a.single} ({len(t)} tiles, {a.grid} x {a.grid})")
        return
    render(a.out, a.seed)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
