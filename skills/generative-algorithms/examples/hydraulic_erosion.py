#!/usr/bin/env python3
"""Droplet hydraulic erosion of a heightmap (numpy), after the method in Hans Theobald Beyer's thesis
"Implementation of a method for hydraulic erosion" as summarised by the erodr README (parameter set) and
the UIUC CS 418 notes (particle loop). Written from those descriptions; no code copied.

Each droplet starts at a random cell with water 1, speed 1, no sediment, then for up to `ttl` steps:
  g    = bilinear gradient of the terrain at its position
  dir  = dir * inertia - g * (1 - inertia), normalised;  pos += dir
  dh   = h(new) - h(old)
  cap  = max(-dh, min_slope) * speed * water * capacity
  if dh > 0 (uphill) or sediment > cap: deposit  min(dh, sediment) or (sediment - cap) * deposition
       bilinearly at the old position
  else: erode  min((cap - sediment) * erosion, -dh), taken with a round brush of `radius`
  speed = sqrt(max(speed^2 - dh * gravity, 0));  water *= 1 - evaporation
Droplets run in batches (all droplets of a batch move together, writes summed with np.add.at), which is
much faster in numpy than one droplet at a time; `--selftest` compares the two.

  python3 hydraulic_erosion.py --out hydraulic_erosion.png    # 256 x 256, 60k droplets, 4 panels (~10 s)
  python3 hydraulic_erosion.py --selftest                     # 10 checks
  python3 hydraulic_erosion.py --heightmap in.png --out eroded.png --droplets 80000
"""
import argparse
import sys
import numpy as np
from PIL import Image, ImageDraw

DEFAULTS = dict(inertia=0.3, capacity=8.0, min_slope=0.0001, deposition=0.3, erosion=0.7,
                evaporation=0.02, gravity=4.0, ttl=32, radius=2)

# ---------------------------------------------------------------- terrain helpers


def fbm_terrain(n=256, seed=1, beta=2.8, dome=0.5):
    """Spectral 1/f^beta noise plus a soft dome, scaled to heights 0..1 (an island that drains outward)."""
    rng = np.random.default_rng(seed)
    f = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None, :])
    f[0, 0] = 1
    spec = (rng.standard_normal((n, n)) + 1j * rng.standard_normal((n, n))) / f ** (beta / 2)
    spec[0, 0] = 0
    h = np.real(np.fft.ifft2(spec))
    h = (h - h.min()) / np.ptp(h)
    yy, xx = np.mgrid[:n, :n] / (n - 1) * 2 - 1
    h = h * (1 - dome) + dome * np.clip(1 - np.hypot(yy, xx) ** 2, 0, 1)
    return (h - h.min()) / np.ptp(h)


def height_grad(H, x, y):
    """Bilinear height and gradient at float positions (arrays). Cells are 1 apart."""
    ix = np.floor(x).astype(int)
    iy = np.floor(y).astype(int)
    u, v = x - ix, y - iy
    h00, h10 = H[iy, ix], H[iy, ix + 1]
    h01, h11 = H[iy + 1, ix], H[iy + 1, ix + 1]
    gx = (h10 - h00) * (1 - v) + (h11 - h01) * v
    gy = (h01 - h00) * (1 - u) + (h11 - h10) * u
    h = h00 * (1 - u) * (1 - v) + h10 * u * (1 - v) + h01 * (1 - u) * v + h11 * u * v
    return h, gx, gy


def brush(radius):
    """Offsets and weights max(0, r - d), normalised to 1."""
    r = int(np.ceil(radius))
    offs, w = [], []
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            d = np.hypot(dx, dy)
            if d < radius:
                offs.append((dy, dx))
                w.append(radius - d)
    w = np.array(w)
    return np.array(offs), w / w.sum()

# ---------------------------------------------------------------- the erosion


def erode(H, droplets=60000, batch=1000, seed=0, p=None, trace=None):
    """Erode H (float array, modified copy returned). Returns (H, ledger) where ledger['lost'] is the
    sediment carried off the map or still held when a droplet ended (so terrain + lost is conserved)."""
    p = {**DEFAULTS, **(p or {})}
    H = np.array(H, dtype=np.float64)
    n_y, n_x = H.shape
    rng = np.random.default_rng(seed)
    offs, bw = brush(p["radius"])
    lost = 0.0
    done = 0
    while done < droplets:
        m = min(batch, droplets - done)
        done += m
        x = rng.uniform(1, n_x - 2, m)
        y = rng.uniform(1, n_y - 2, m)
        dx = np.zeros(m)
        dy = np.zeros(m)
        speed = np.ones(m)
        water = np.ones(m)
        sed = np.zeros(m)
        alive = np.ones(m, bool)
        for step in range(p["ttl"]):
            idx = np.nonzero(alive)[0]
            if idx.size == 0:
                break
            h0, gx, gy = height_grad(H, x[idx], y[idx])
            ndx = dx[idx] * p["inertia"] - gx * (1 - p["inertia"])
            ndy = dy[idx] * p["inertia"] - gy * (1 - p["inertia"])
            ln = np.hypot(ndx, ndy)
            flat = ln < 1e-12
            if flat.any():                                   # no slope and no momentum: pick a heading
                a = rng.uniform(0, 2 * np.pi, flat.sum())
                ndx[flat], ndy[flat], ln[flat] = np.cos(a), np.sin(a), 1.0
            ndx /= ln
            ndy /= ln
            ox, oy = x[idx], y[idx]
            nx, ny = ox + ndx, oy + ndy
            out = (nx < 1) | (nx >= n_x - 2) | (ny < 1) | (ny >= n_y - 2)
            if out.any():                                    # leaves the map: its sediment is lost
                lost += sed[idx[out]].sum()
                sed[idx[out]] = 0
                alive[idx[out]] = False
            keep = ~out
            idx, h0, ox, oy, nx, ny, ndx, ndy = (a[keep] for a in (idx, h0, ox, oy, nx, ny, ndx, ndy))
            if idx.size == 0:
                break
            h1, _, _ = height_grad(H, nx, ny)
            dh = h1 - h0
            s = sed[idx]
            cap = np.maximum(-dh, p["min_slope"]) * speed[idx] * water[idx] * p["capacity"]
            dep_mask = (dh > 0) | (s > cap)
            amount_dep = np.where(dh > 0, np.minimum(dh, s), (s - cap) * p["deposition"])
            amount_dep = np.where(dep_mask, amount_dep, 0.0)
            amount_ero = np.where(dep_mask, 0.0, np.minimum((cap - s) * p["erosion"], -dh))
            # deposit bilinearly at the old position
            ix, iy = np.floor(ox).astype(int), np.floor(oy).astype(int)
            u, v = ox - ix, oy - iy
            for ddy, ddx, wt in ((0, 0, (1 - u) * (1 - v)), (0, 1, u * (1 - v)), (1, 0, (1 - u) * v), (1, 1, u * v)):
                np.add.at(H, (iy + ddy, ix + ddx), amount_dep * wt)
            # erode with the brush around the old position (cells off the map are dropped, weights renormalised)
            cy = np.rint(oy).astype(int)[:, None] + offs[None, :, 0]
            cx = np.rint(ox).astype(int)[:, None] + offs[None, :, 1]
            inside = (cy >= 0) & (cy < n_y) & (cx >= 0) & (cx < n_x)
            w = np.where(inside, bw[None, :], 0.0)
            w /= w.sum(1, keepdims=True)
            take = amount_ero[:, None] * w
            np.subtract.at(H, (np.clip(cy, 0, n_y - 1), np.clip(cx, 0, n_x - 1)), take)
            sed[idx] = s - amount_dep + amount_ero
            if trace is not None:
                trace.append((step, idx.copy(), ox.copy(), oy.copy(), h0.copy()))
            speed[idx] = np.sqrt(np.maximum(speed[idx] ** 2 - dh * p["gravity"], 0))
            water[idx] *= 1 - p["evaporation"]
            x[idx], y[idx], dx[idx], dy[idx] = nx, ny, ndx, ndy
        lost += sed[alive].sum()                             # still carried when the droplet ends
    return H, {"lost": lost}

# ---------------------------------------------------------------- measures


def flow_accumulation(H):
    """D8 flow accumulation (cells draining through each cell), highest cells first."""
    n_y, n_x = H.shape
    acc = np.ones_like(H)
    order = np.argsort(H, axis=None)[::-1]
    nbr = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
    for k in order:
        y, x = divmod(int(k), n_x)
        best, by, bx = 0.0, -1, -1
        for ddy, ddx in nbr:
            yy, xx = y + ddy, x + ddx
            if 0 <= yy < n_y and 0 <= xx < n_x:
                drop = (H[y, x] - H[yy, xx]) / np.hypot(ddy, ddx)
                if drop > best:
                    best, by, bx = drop, yy, xx
        if by >= 0:
            acc[by, bx] += acc[y, x]
    return acc


def pits(H):
    """Interior cells lower than all 8 neighbours."""
    c = H[1:-1, 1:-1]
    lower = np.ones_like(c, bool)
    for ddy in (-1, 0, 1):
        for ddx in (-1, 0, 1):
            if ddy or ddx:
                lower &= c < H[1 + ddy:H.shape[0] - 1 + ddy, 1 + ddx:H.shape[1] - 1 + ddx]
    return int(lower.sum())


def blur(H, sigma):
    """Separable Gaussian blur, mirrored edges (the smoothing-only control)."""
    r = int(np.ceil(3 * sigma))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    P = np.pad(H, r, mode="reflect")
    P = np.apply_along_axis(lambda v: np.convolve(v, k, "valid"), 0, P)
    return np.apply_along_axis(lambda v: np.convolve(v, k, "valid"), 1, P)


def gini(a):
    """0 = flow spread evenly, towards 1 = a few cells carry all of it."""
    a = np.sort(np.asarray(a, float).ravel())
    n = a.size
    return float((2 * np.arange(1, n + 1) - n - 1).dot(a) / (n * a.sum()))


def rank_corr(a, b):
    ra = np.argsort(np.argsort(a.ravel())).astype(float)
    rb = np.argsort(np.argsort(b.ravel())).astype(float)
    return float(np.corrcoef(ra, rb)[0, 1])

# ---------------------------------------------------------------- render


def hillshade(H, scale=60.0):
    gy, gx = np.gradient(H * scale)
    nx, ny, nz = -gx, -gy, np.ones_like(H)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    L = np.array([-0.6, -0.6, 0.53])
    L /= np.linalg.norm(L)
    shade = np.clip((nx * L[0] + ny * L[1] + nz * L[2]) / ln, 0, 1)
    low = np.array([70, 110, 80.0])
    high = np.array([235, 225, 205.0])
    base = low + (high - low) * H[..., None]
    return np.clip(base * (0.25 + 0.85 * shade[..., None]), 0, 255).astype(np.uint8)


def render(out, H0=None, droplets=60000):
    H0 = fbm_terrain() if H0 is None else H0
    H1, _ = erode(H0, droplets, trace=None)
    P = 300
    img = Image.new("RGB", (4 * P + 5 * 8, P + 60), (14, 14, 22))
    dr = ImageDraw.Draw(img)

    def put(i, arr, title, note):
        x0 = 8 + i * (P + 8)
        img.paste(Image.fromarray(arr).resize((P, P), Image.LANCZOS), (x0, 30))
        dr.text((x0, 8), title, fill=(230, 230, 230))
        dr.text((x0, P + 38), note, fill=(160, 160, 175))

    put(0, hillshade(H0), "before: 1/f noise + dome", f"{H0.shape[0]} x {H0.shape[1]}, {pits(H0)} pits")
    put(1, hillshade(H1), f"after {droplets // 1000}k droplets", f"{pits(H1)} pits, channels and fans")
    d = H1 - H0
    s = np.percentile(np.abs(d), 99.5) + 1e-12
    rgb = np.zeros(d.shape + (3,))
    rgb[..., 0] = np.clip(-d / s, 0, 1) * 230 + 20
    rgb[..., 1] = 20 + np.clip(np.abs(d) / s, 0, 1) * 40
    rgb[..., 2] = np.clip(d / s, 0, 1) * 230 + 20
    put(2, rgb.astype(np.uint8), "height change", "red eroded, blue deposited")
    acc = flow_accumulation(H1[::2, ::2])
    a = np.log1p(acc) / np.log1p(acc.max())
    put(3, (np.stack([a * 120, a * 200, a * 255], -1)).astype(np.uint8), "drainage after erosion",
        "D8 flow accumulation, log scale")
    img.save(out)

# ---------------------------------------------------------------- self-test


def selftest():
    res = []

    def check(name, ok, detail):
        res.append(ok)
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")

    # 1. bilinear height and gradient are exact on a plane
    yy, xx = np.mgrid[:32, :32].astype(float)
    plane = 0.03 * xx - 0.02 * yy + 0.5
    rng = np.random.default_rng(0)
    px, py = rng.uniform(1, 29, 50), rng.uniform(1, 29, 50)
    h, gx, gy = height_grad(plane, px, py)
    err = max(np.abs(h - (0.03 * px - 0.02 * py + 0.5)).max(), np.abs(gx - 0.03).max(), np.abs(gy + 0.02).max())
    check("plane gradient", err < 1e-12, f"height and gradient error {err:.1e} at 50 random points")

    # 2. brush weights
    offs, w = brush(2)
    offs3, w3 = brush(3)
    g = np.arange(-4, 5)
    want = [int((np.hypot(g[:, None], g[None, :]) < r).sum()) for r in (2, 3)]
    check("brush", abs(w.sum() - 1) < 1e-12 and abs(w3.sum() - 1) < 1e-12 and [len(offs), len(offs3)] == want
          and w.argmax() == len(offs) // 2,
          f"radius 2/3: {len(offs)}/{len(offs3)} cells (lattice count {want[0]}/{want[1]}), weights sum to 1, "
          "heaviest at the centre")

    # 3. a flat world does not change
    F = np.full((64, 64), 0.5)
    F1, led = erode(F, 2000, batch=500)
    check("flat terrain", np.abs(F1 - F).max() < 1e-12 and led["lost"] < 1e-12,
          f"2000 droplets on a flat 64 x 64 map: largest change {np.abs(F1 - F).max():.1e}, "
          f"sediment {led['lost']:.1e} (rounding only)")

    # 4. material is conserved: terrain + sediment lost or still carried
    H0 = fbm_terrain(128, seed=2)
    H1, led = erode(H0, 20000, seed=3)
    diff = (H0.sum() - H1.sum()) - led["lost"]
    moved = np.abs(H1 - H0).sum()
    check("conservation", abs(diff) < 1e-9 * max(moved, 1),
          f"terrain lost {H0.sum() - H1.sum():.6f}, sediment carried off or held {led['lost']:.6f}, "
          f"difference {diff:.1e}; {moved:.3f} moved in total")

    # 5. droplets on a tilted plane only go downhill and accelerate
    tilt = 0.02 * xx + 0.5
    tr = []
    erode(tilt, 64, batch=64, p={"capacity": 0.0}, trace=tr)   # capacity 0: no erosion, pure motion
    hs = {}
    for step, idx, ox, oy, h0 in tr:
        for i, hv in zip(idx, h0):
            hs.setdefault(int(i), []).append(hv)
    mono = all(np.all(np.diff(v) < 0) for v in hs.values() if len(v) > 1)
    check("downhill", mono, f"{len(hs)} droplet paths on a tilted plane, every height step negative")

    # 6. sediment moves down: eroded cells sat higher than cells that gained
    d = H1 - H0
    hi, lo = H0[d < -1e-6].mean(), H0[d > 1e-6].mean()
    check("material moves down", hi > lo + 0.03, f"mean starting height of eroded cells {hi:.3f}, of filled cells {lo:.3f}")

    # 7. flow gathers into channels: the Gini index of D8 flow accumulation rises, and more than a blur
    #    that removes about as many (or far more) pits can manage, so this is carving, not just smoothing
    gi = [gini(flow_accumulation(A)) for A in (H0, H1, blur(H0, 1.0), blur(H0, 5 / 3))]
    check("channels form", gi[1] > gi[0] + 0.1 and gi[1] > max(gi[2], gi[3]) + 0.02,
          f"Gini of flow accumulation: terrain {gi[0]:.3f}, eroded {gi[1]:.3f}, "
          f"blurred sigma 1 {gi[2]:.3f}, sigma 1.67 {gi[3]:.3f}")

    # 8. pits fill: fewer local minima after erosion
    p0, p1 = pits(H0), pits(H1)
    check("pits fill", p1 < p0, f"local minima {p0} -> {p1}")

    # 9. more capacity moves more material; a wider brush leaves fewer sharp single-cell holes
    mv = []
    for cap in (2, 8, 32):
        Hc, _ = erode(H0, 8000, seed=4, p={"capacity": cap})
        mv.append(np.abs(Hc - H0).sum())
    Hr1, _ = erode(H0, 8000, seed=4, p={"radius": 1})
    Hr3, _ = erode(H0, 8000, seed=4, p={"radius": 3})
    lap1 = np.abs(np.diff(Hr1 - H0, 2, axis=0)).mean()
    lap3 = np.abs(np.diff(Hr3 - H0, 2, axis=0)).mean()
    check("parameters", mv[0] < mv[1] < mv[2] and lap3 < lap1,
          "material moved at capacity 2/8/32: " + "/".join(f"{m:.2f}" for m in mv)
          + f"; roughness of the change, radius 1 vs 3: {lap1:.2e} vs {lap3:.2e}")

    # 10. batched droplets behave like one-at-a-time droplets, and runs repeat
    Hs, _ = erode(H0, 3000, batch=1, seed=5)
    Hb, _ = erode(H0, 3000, batch=1000, seed=5)
    ms, mb = np.abs(Hs - H0).sum(), np.abs(Hb - H0).sum()
    cs = rank_corr(Hs - H0, Hb - H0)
    again, _ = erode(H0, 3000, batch=1000, seed=5)
    check("batched vs sequential", abs(mb / ms - 1) < 0.1 and cs > 0.5 and np.array_equal(again, Hb),
          f"material moved {ms:.3f} one at a time vs {mb:.3f} in batches of 1000, rank correlation of the "
          f"change {cs:.3f}; same seed bit-identical")

    print(f"{sum(res)}/{len(res)} checks passed")
    return all(res)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="hydraulic_erosion.png")
    ap.add_argument("--seed", type=int, default=None, help="unused; the render is fixed")
    ap.add_argument("--droplets", type=int, default=60000)
    ap.add_argument("--heightmap", help="greyscale image to erode instead of the built-in terrain")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    H0 = None
    if a.heightmap:
        H0 = np.asarray(Image.open(a.heightmap).convert("F"), float)
        H0 = (H0 - H0.min()) / (np.ptp(H0) + 1e-12)
    render(a.out, H0, a.droplets)
    print("wrote", a.out)
