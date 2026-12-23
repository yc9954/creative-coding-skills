#!/usr/bin/env python3
"""Checks for examples/crt.frag. Each check writes a test image, renders the shader on it with render.mjs
--image (headless-gl, NEAREST sampling, 8-bit in and out) and compares with a NumPy reference of the same
formulas or with closed forms (scanline profile, mask leak, border of the curved screen, colour fringe,
vignette). The last step renders the gallery picture.

  python3 check_crt.py [gallery_dir]        # 10 checks, about 30 s

Arrays are kept in GL orientation (row 0 = bottom) so they line up with gl_FragCoord.
"""
import os, subprocess, sys, tempfile, time
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FRAG = os.path.join(os.path.dirname(HERE), "examples", "crt.frag")
GALLERY = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "..", "gallery", "glsl-shaders")
ROOM = os.path.join(HERE, "..", "..", "..", "gallery", "threejs", "progressive-accumulation.png")
TMP = tempfile.mkdtemp(prefix="crtcheck-")
DEF = dict(LINES=120.0, CURV=0.10, SMIN=0.22, SMAX=0.42, MASK=1, MPX=1.0, MLO=0.35, CA=0.004, VIG=0.25)
passed = total = 0
T0 = time.time()


def check(ok, msg):
    global passed, total
    total += 1; passed += bool(ok)
    print(("PASS " if ok else "FAIL ") + f"{total}. " + msg)


def save(img01, name):
    """img01: HxWx3 in 0..1, GL orientation. Returns the path and the 8-bit values the shader will read."""
    a8 = np.clip(np.round(img01 * 255), 0, 255).astype(np.uint8)
    p = os.path.join(TMP, name + ".png")
    Image.fromarray(a8[::-1]).save(p)
    return p, a8.astype(float) / 255


def fl(v):
    return f"{float(v):.6f}"


def render(img_path, size, name, **over):
    d = dict(DEF, **over)
    src, out = os.path.join(TMP, name + ".frag"), os.path.join(TMP, name + "_out.png")
    with open(src, "w") as f:
        for k, v in d.items():
            f.write(f"#define {k} {v if k == 'MASK' else fl(v)}\n")
        f.write(open(FRAG).read())
    r = subprocess.run(["node", os.path.join(HERE, "render.mjs"), src, "--out", out, "--image", img_path,
                        "--size", f"{size[0]}x{size[1]}"], capture_output=True, text=True)
    if r.returncode:
        print(r.stdout[-1500:], r.stderr[-1500:]); raise SystemExit(f"render failed for {name}")
    return np.asarray(Image.open(out).convert("RGB")).astype(float)[::-1] / 255, out


def lin(c):
    return np.power(np.maximum(c, 0), 2.2)


def ref(src, **over):
    """NumPy version of crt.frag on an HxWx3 source of the same size as the output."""
    d = dict(DEF, **over)
    H, W, _ = src.shape
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    uv = np.stack([(xx + 0.5) / W, (yy + 0.5) / H], -1)
    p = uv * 2 - 1
    p = p * (1 + d["CURV"] * (p * p).sum(-1, keepdims=True))
    uv = p * 0.5 + 0.5
    ins = lambda u: ((u[..., 0] >= 0) & (u[..., 0] <= 1) & (u[..., 1] >= 0) & (u[..., 1] <= 1)).astype(float)
    def tex(u, ch):
        ix = np.clip(np.floor(u[..., 0] * W), 0, W - 1).astype(int)
        iy = np.clip(np.floor(u[..., 1] * H), 0, H - 1).astype(int)
        return src[iy, ix, ch]
    v = uv[..., 1] * d["LINES"]
    i0 = np.floor(v)
    acc = np.zeros((H, W, 3))
    for k in (-1, 0, 1):
        li = i0 + k
        y = (li + 0.5) / d["LINES"]
        c = np.stack([uv[..., 0], y], -1)
        q = c * 2 - 1
        ur = q * (1 + d["CA"]) * 0.5 + 0.5; ub = q * (1 - d["CA"]) * 0.5 + 0.5
        col = np.stack([tex(ur, 0) * ins(ur), tex(c, 1) * ins(c), tex(ub, 2) * ins(ub)], -1)
        col = lin(col) * ((y >= 0) & (y <= 1))[..., None]
        s = d["SMIN"] + (d["SMAX"] - d["SMIN"]) * col
        dd = (v - (li + 0.5))[..., None]
        acc += col * np.exp(-0.5 * dd * dd / (s * s)) / (s * 2.50662827)
    if d["MASK"] == 1:
        colm = np.mod(np.floor(xx / d["MPX"]), 3)
        m = np.full((H, W, 3), d["MLO"])
        for ch in range(3):
            m[..., ch] += (1 - d["MLO"]) * (colm == ch)
        acc *= m * (3 / (1 + 2 * d["MLO"]))
    pp = uv * 2 - 1
    acc *= (1 - d["VIG"] * (pp ** 4).sum(-1))[..., None]
    out = np.power(np.maximum(acc, 0), 1 / 2.2) * ins(uv)[..., None]
    return np.clip(out, 0, 1)


W, H = 320, 240
yy, xx = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
test = np.stack([xx, yy, 0.5 + 0.5 * np.sin(12 * xx) * np.cos(9 * yy)], -1)
test[60:120, 80:200] = [0.9, 0.2, 0.1]
test[150:200, 220:300] = 1.0

# 1. GPU = NumPy with every feature on.
path, s8 = save(test, "test")
gpu, _ = render(path, (W, H), "all")
r = ref(s8)
err = np.abs(gpu - r) * 255
check(np.mean(err <= 2.01) > 0.995, f"GPU matches NumPy: {np.mean(err <= 2.01) * 100:.2f}% of channels within 2/255, "
      f"median {np.median(err):.2f}, worst {err.max():.0f} ({W}x{H}, curvature, beams, mask, aberration, vignette)")

# 2. A flat field keeps its average brightness: normalised beams + mask boost, in linear light.
flat = np.full((H, W, 3), 128 / 255)
path, s8 = save(flat, "flat")
means = []
for m in (0, 1):
    g, _ = render(path, (W, H), f"flat{m}", CURV=0, CA=0, VIG=0, MASK=m, LINES=30)
    means.append(lin(g[40:200, 30:291]).mean() / lin(s8).mean())
check(all(abs(x - 1) < 0.02 for x in means), f"flat field keeps its mean in linear light: output / input "
      f"{means[0]:.4f} without the mask, {means[1]:.4f} with it")

# 3. Scanline profile down the screen matches the sum of three normalised Gaussians.
g, _ = render(path, (W, H), "prof", CURV=0, CA=0, VIG=0, MASK=0, LINES=30)
col = lin(g[:, W // 2, 1])
v = (np.arange(H) + 0.5) / H * 30
cl = lin(128 / 255); sg = 0.22 + 0.20 * cl
pred = sum(cl * np.exp(-0.5 * (v - (np.floor(v) + k + 0.5)) ** 2 / sg ** 2) / (sg * 2.50662827) for k in (-1, 0, 1))
pe = np.abs(col - pred)[8:-8].max()
check(pe < 0.02, f"scanline profile: max |GPU - theory| {pe:.4f} (linear), peak {pred.max():.3f}, "
      f"gap {pred.min():.3f} for linear grey {cl:.3f}")

# 4. Bright lines bloom: the gap between lines fills in as the beam widens.
ratios = {}
for level in (0.25, 1.0):
    p_, _ = save(np.full((H, W, 3), level), f"lvl{level}")
    g, _ = render(p_, (W, H), f"lvl{level}", CURV=0, CA=0, VIG=0, MASK=0, LINES=30)
    c = lin(g[16:-16, W // 2, 1])
    ratios[level] = c.min() / c.max()
check(ratios[1.0] > 2 * ratios[0.25], f"bright scanlines widen into the gaps: gap / peak {ratios[0.25]:.3f} for dark grey vs {ratios[1.0]:.3f} for white")

# 5. Aperture grille: stripes cycle R, G, B; each passes the other two channels at MLO.
p_, _ = save(np.full((H, W, 3), 1.0), "white")
pm, _ = save(np.full((H, W, 3), 0.4), "grey40")          # grey, so the boosted stripe does not clip at 1
g, _ = render(pm, (W, H), "mask", CURV=0, CA=0, VIG=0, MASK=1, LINES=60, SMIN=0.6, SMAX=0.6)
row = lin(g[H // 2, 30:270])
dom = row.argmax(1)
cyc = np.all(dom == (np.arange(30, 270) % 3))
leak = np.mean([row[i, (dom[i] + 1) % 3] / row[i, dom[i]] for i in range(len(row))])
check(cyc and abs(leak - 0.35) < 0.02, f"aperture grille: dominant channel cycles R, G, B on every column: {cyc}; other channels at {leak:.3f} of it (MLO 0.35)")

# 6. Curved screen: the top edge of the picture sits where p (1 + k p^2) = 1 on the centre column.
g, _ = render(p_, (W, H), "curv", CURV=0.10, CA=0, VIG=0, MASK=0, LINES=120, SMIN=0.6, SMAX=0.6)
k = 0.10
pt = 1.0
for _ in range(50):
    pt -= (pt + k * pt ** 3 - 1) / (1 + 3 * k * pt ** 2)
lit = np.flatnonzero(g[:, W // 2, 1] > 0.05)
edge_px = lit.max() + 1
pred_px = (pt * 0.5 + 0.5) * H
lit_x = np.flatnonzero(g[H // 2, :, 1] > 0.05)
predx = (pt * 0.5 + 0.5) * W
check(abs(edge_px - pred_px) <= 1.5 and abs(lit_x.max() + 1 - predx) <= 1.5, f"barrel border where p (1 + k p^2) = 1: top edge at row {edge_px} (theory {pred_px:.1f}), right edge at column {lit_x.max() + 1} (theory {predx:.1f}); "
      f"corners pulled in further, black outside")

# 7. Chromatic aberration: a white bar's right edge shows red inside, blue outside, split by theory.
bar = np.zeros((H, W, 3)); bar[:, 200:260] = 1.0
p7, _ = save(bar, "bar")
ca = 0.02
g, _ = render(p7, (W, H), "ca", CURV=0, CA=ca, VIG=0, MASK=0, LINES=120, SMIN=0.6, SMAX=0.6)
rowc = g[H // 2]
def edge(ch):
    on = np.flatnonzero(rowc[:, ch] > 0.5); return on.max() + 1
xs = 260 / W * 2 - 1
pred = (xs / (1 - ca) - xs / (1 + ca)) * W / 2
meas = edge(2) - edge(0)
check(abs(meas - pred) <= 1.0, f"chromatic aberration split: blue edge {meas} px outside red (theory {pred:.2f}) at "
      f"x = {xs:.3f}; green between them at {edge(1)}")

# 8. The number of scanlines does not depend on the output size.
counts = []
for hh in (240, 480):
    pf, _ = save(np.full((hh, W, 3), 0.6), f"f{hh}")
    g, _ = render(pf, (W, hh), f"cnt{hh}", CURV=0, CA=0, VIG=0, MASK=0, LINES=40)
    c = g[:, W // 2, 1]
    counts.append(int(np.sum((c[1:-1] > c[:-2]) & (c[1:-1] >= c[2:]))))
check(counts == [40, 40], f"scanline count is resolution independent: {counts[0]} peaks at 240 px, {counts[1]} at 480 px (LINES 40)")

# 9. Vignette: corner / centre brightness follows 1 - VIG (px^4 + py^4).
g, _ = render(p_, (W, H), "vig", CURV=0, CA=0, VIG=0.25, MASK=0, LINES=120, SMIN=0.6, SMAX=0.6)
L = lin(g[..., 1])
cx, cy = int(0.9 * W), int(0.9 * H)
px, py = (cx + 0.5) / W * 2 - 1, (cy + 0.5) / H * 2 - 1
meas = L[cy - 1:cy + 2, cx - 1:cx + 2].mean() / L[H // 2 - 1:H // 2 + 2, W // 2 - 1:W // 2 + 2].mean()
th = 1 - 0.25 * (px ** 4 + py ** 4)
check(abs(meas - th) < 0.02, f"vignette: brightness at (0.9, 0.9) / centre {meas:.3f} (theory {th:.3f})")

# 10. Gallery: the path-traced room through the CRT, with a 4x crop showing beams and the grille.
gal, gp = render(ROOM, (640, 480), "room", MPX=2.0)
img = (gal[::-1] * 255).astype(np.uint8)
crop = img[240:300, 190:270]          # the white sphere's edge
zoom = np.kron(crop, np.ones((4, 4, 1), np.uint8))
canvas = np.full((480, 640 + 20 + zoom.shape[1], 3), 20, np.uint8)
canvas[:, :640] = img
canvas[(480 - zoom.shape[0]) // 2:(480 - zoom.shape[0]) // 2 + zoom.shape[0], 660:] = zoom
os.makedirs(GALLERY, exist_ok=True)
outp = os.path.join(GALLERY, "crt.png")
Image.fromarray(canvas).save(outp)
std = canvas.std()
check(std > 15, f"gallery picture {outp}: pixel std {std:.1f}, {time.time() - T0:.1f} s")

print(f"{passed}/{total} checks passed")
sys.exit(0 if passed == total else 1)
