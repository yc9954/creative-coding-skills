#!/usr/bin/env python3
"""Checks for examples/xdog.frag. Each check writes a test image, renders the shader on it with
render.mjs --image (headless-gl, 8-bit in and out) and compares with a NumPy reference of the same
formulas or with closed forms (flat fields, a ramp, edge lines).

  python3 check_xdog.py        # 7 checks, about 20 s

Arrays are kept in GL orientation (row 0 = bottom, offset +j = up) so shader offsets map 1:1.
"""
import os
import subprocess
import tempfile
import time
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FRAG = os.path.join(os.path.dirname(HERE), "examples", "xdog.frag")
TMP = tempfile.mkdtemp(prefix="xdogcheck-")
passed = total = 0
K = 1.6


def check(ok, msg):
    global passed, total
    total += 1
    passed += bool(ok)
    print(("PASS " if ok else "FAIL ") + f"{total}. " + msg)


def to_png(img_gl, name):
    q = np.clip(np.round(img_gl * 255), 0, 255).astype(np.uint8)
    p = os.path.join(TMP, name + ".png")
    Image.fromarray(q[::-1]).save(p)
    return p, q.astype(float) / 255


def render(img_path, defines, size):
    name = os.path.basename(img_path)[:-4] + "_" + "_".join(f"{k}{v}" for k, v in defines.items()).replace(".", "p")
    src, out = os.path.join(TMP, name + ".frag"), os.path.join(TMP, name + "_out.png")
    with open(src, "w") as f:
        for k, v in defines.items():
            f.write(f"#define {k} {v}\n")
        f.write(open(FRAG).read())
    t = time.time()
    r = subprocess.run(["node", os.path.join(HERE, "render.mjs"), src, "--out", out, "--image", img_path,
                        "--size", f"{size[1]}x{size[0]}"], capture_output=True, text=True)
    if r.returncode:
        print(r.stdout[-1500:], r.stderr[-1500:])
        raise SystemExit(f"render failed for {defines}")
    return np.asarray(Image.open(out).convert("L")).astype(float)[::-1] / 255, time.time() - t


# ---------------- NumPy reference (float64) ----------------
def lum(img):
    return img @ np.array([0.299, 0.587, 0.114])


def soft(s, eps, phi):
    return np.where(s >= eps, 1.0, 1.0 + np.tanh(phi * (s - eps)))


def ref_iso(img, sigma, p, rad):
    L = lum(img); h, w = L.shape; P = np.pad(L, rad, mode="edge")
    s1 = np.zeros((h, w)); s2 = np.zeros((h, w)); w1 = w2 = 0.0
    for j in range(-rad, rad + 1):
        for i in range(-rad, rad + 1):
            r2 = i * i + j * j; g1 = np.exp(-r2 / (2 * sigma ** 2)); g2 = np.exp(-r2 / (2 * (K * sigma) ** 2))
            c = P[rad + j:rad + j + h, rad + i:rad + i + w]
            s1 += g1 * c; s2 += g2 * c; w1 += g1; w2 += g2
    return (1 + p) * s1 / w1 - p * s2 / w2


def ref_tensor(img):
    h, w, _ = img.shape; P = np.pad(img, ((6, 6), (6, 6), (0, 0)), mode="edge")
    E = np.zeros((h, w)); F = np.zeros((h, w)); G = np.zeros((h, w))
    for j in range(-4, 5):
        for i in range(-4, 5):
            sx = lambda a, b: P[6 + j + b:6 + j + b + h, 6 + i + a:6 + i + a + w]
            gx = (sx(1, -1) + 2 * sx(1, 0) + sx(1, 1) - sx(-1, -1) - 2 * sx(-1, 0) - sx(-1, 1)) * 0.25
            gy = (sx(-1, 1) + 2 * sx(0, 1) + sx(1, 1) - sx(-1, -1) - 2 * sx(0, -1) - sx(1, -1)) * 0.25
            g = np.exp(-(i * i + j * j) / 8.0)
            E += g * (gx * gx).sum(-1); F += g * (gx * gy).sum(-1); G += g * (gy * gy).sum(-1)
    return E, F, G


def bilinear(L, x, y):
    h, w = L.shape
    i0, j0 = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x - i0, y - j0
    cl = lambda a, n: np.clip(a, 0, n - 1)
    a = L[cl(j0, h), cl(i0, w)]; b = L[cl(j0, h), cl(i0 + 1, w)]
    c = L[cl(j0 + 1, h), cl(i0, w)]; d = L[cl(j0 + 1, h), cl(i0 + 1, w)]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def ref_aligned(img, sigma, p, rad, sigma_m, rad_m):
    L = lum(img); h, w = L.shape
    E, F, G = ref_tensor(img)
    root = np.sqrt((E - G) ** 2 + 4 * F * F); l1 = 0.5 * (E + G + root)
    t = np.stack([l1 - E, -F], -1); n = np.linalg.norm(t, axis=-1)
    t = np.where((n * n > 1e-20)[..., None], t / np.maximum(n, 1e-30)[..., None], [1.0, 0.0])
    g = np.stack([-t[..., 1], t[..., 0]], -1)
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    us = np.arange(-rad, rad + 1.0)
    g1 = np.exp(-us ** 2 / (2 * sigma ** 2)); g2 = np.exp(-us ** 2 / (2 * (K * sigma) ** 2))
    acc = np.zeros((h, w)); wacc = 0.0
    for m in range(-rad_m, rad_m + 1):
        wm = np.exp(-m * m / (2 * sigma_m ** 2))
        s1 = np.zeros((h, w)); s2 = np.zeros((h, w))
        for u, a1, a2 in zip(us, g1, g2):
            v = bilinear(L, xx + m * t[..., 0] + u * g[..., 0], yy + m * t[..., 1] + u * g[..., 1])
            s1 += a1 * v; s2 += a2 * v
        acc += wm * ((1 + p) * s1 / g1.sum() - p * s2 / g2.sum()); wacc += wm
    return acc / wacc


rng = np.random.default_rng(11)
t_start = time.time()
D = dict(SIGMA=1.4, P=20.0, EPS=0.6, PHI=20.0, SIGMA_M=3.0, RAD=8, RAD_M=8)

# 1. GPU = NumPy for both modes (soft threshold PHI = 2 so differences in S stay visible)
H, W = 80, 112
yy, xx = np.mgrid[0:H, 0:W].astype(float)
scene = np.zeros((H, W, 3)); scene[..., 0] = 0.4 + 0.4 * xx / W; scene[..., 1] = 0.5 + 0.3 * yy / H; scene[..., 2] = 0.55
for cx, cy, rr, col in [(30, 35, 16, (0.9, 0.85, 0.5)), (80, 50, 20, (0.3, 0.4, 0.8))]:
    scene[(xx - cx) ** 2 + (yy - cy) ** 2 < rr * rr] = col
scene = np.clip(scene + rng.normal(0, 0.04, scene.shape), 0, 1)
sc_png, sc8 = to_png(scene, "scene")
res = {}
for mode in (0, 1):
    d = dict(D, MODE=mode, PHI=2.0)
    gpu = render(sc_png, d, (H, W))[0]
    s = ref_iso(sc8, 1.4, 20.0, 8) if mode == 0 else ref_aligned(sc8, 1.4, 20.0, 8, 3.0, 8)
    diff = np.abs(gpu - soft(s, 0.6, 2.0)) * 255
    res[mode] = (diff.max(), (diff > 1.0).mean() * 100)
check(res[0][0] <= 1.0 and res[1][1] < 0.5,
      "GPU vs NumPy reference (8-bit output, PHI 2): " + ", ".join(
          f"{['isotropic', 'edge-aligned'][m]} max {res[m][0]:.2f}/255, {res[m][1]:.2f}% of pixels off by more than 1" for m in res))

# 2. flat fields: S = c exactly, so the output is the soft threshold of c
vals = [0.3, 0.55, 0.59, 0.6, 0.8]
got = []
for c in vals:
    png, c8 = to_png(np.full((24, 32, 3), c), f"flat{c}")
    o = render(png, dict(D, MODE=1), (24, 32))[0]
    got.append((o.mean() * 255, float(soft(np.array(c8[0, 0, 0]), 0.6, 20.0)) * 255, o.std()))
check(all(abs(g - e) <= 0.6 and sd < 1e-9 for g, e, sd in got),
      "flat fields come out as T(c) = 1 + tanh(20 (c - 0.6)) below eps, 1 above: " +
      ", ".join(f"c={c}: {g:.1f} vs {e:.1f}" for c, (g, e, _) in zip(vals, got)) + " (of 255)")

# 3. a linear ramp: the DoG of a linear function is 0, so the output crosses 0.5 where the ramp = eps - atanh(0.5)/phi
Wr = 160
ramp = np.tile(np.linspace(0.3, 0.9, Wr), (40, 1))[..., None].repeat(3, -1)
rp_png, rp8 = to_png(ramp, "ramp")
target = 0.6 - np.arctanh(0.5) / 20.0
lum_row = rp8[20, :, 0]
x_pred = np.interp(target, lum_row, np.arange(Wr))
xs = {}
for m in (0, 1):
    row = render(rp_png, dict(D, MODE=m), (40, Wr))[0][20]
    xs[m] = np.interp(0.5, row, np.arange(Wr))
check(all(abs(xs[m] - x_pred) < 0.6 for m in xs),
      f"ramp 0.3 -> 0.9: output crosses 0.5 at x = {xs[0]:.2f} (isotropic), {xs[1]:.2f} (edge-aligned); "
      f"predicted {x_pred:.2f}, where the 8-bit ramp equals {target:.4f}")

# 4. an edge between two light greys (0.7 | 0.9, both above eps 0.65): only the sharpening draws a line, on the
#    darker side, and its width follows sigma
step = np.where(xx[:48, :96] < 48, 0.7, 0.9)[..., None].repeat(3, -1)
st_png, st8 = to_png(step, "step")
wd = {}
for sg, p in [(1.0, 20.0), (2.0, 20.0), (1.0, 0.0)]:
    o = render(st_png, dict(D, MODE=0, SIGMA=sg, P=p, EPS=0.65, RAD=10), (48, 96))[0][24]
    dark = np.where(o < 0.5)[0]
    wd[(sg, p)] = (len(dark), dark.min() if len(dark) else None, dark.max() if len(dark) else None)
w1, w2, w0 = wd[(1.0, 20.0)], wd[(2.0, 20.0)], wd[(1.0, 0.0)]
check(w0[0] == 0 and w1[0] > 0 and w1[2] < 48 and 1.6 < w2[0] / w1[0] < 2.5,
      f"edge 0.7 | 0.9 with eps 0.65: p = 0 draws nothing; p = 20 draws a {w1[0]} px line at x = {w1[1]}..{w1[2]} "
      f"(darker side ends at 47) for sigma 1, {w2[0]} px at x = {w2[1]}..{w2[2]} for sigma 2 (ratio {w2[0] / w1[0]:.2f})")

# 5. a noisy slanted edge: the edge-aligned DoG keeps one continuous line and leaves fewer specks in the flat parts
Hn, Wn = 96, 128
ang = np.deg2rad(20.0)
yn, xn = np.mgrid[0:Hn, 0:Wn].astype(float)
dist = (xn - 64) * np.cos(ang) - (yn - 48) * np.sin(ang)
noisy = np.where(dist < 0, 0.7, 0.9)[..., None].repeat(3, -1)
noisy = np.clip(noisy + rng.normal(0, 0.025, noisy.shape), 0, 1)
nz_png, _ = to_png(noisy, "noisy")
inner = (slice(12, -12), slice(12, -12))
stats = {}
for m in (0, 1):
    o = render(nz_png, dict(D, MODE=m, EPS=0.65), (Hn, Wn))[0][inner]
    dd = dist[inner]
    specks = ((o < 0.5) & (np.abs(dd) > 6)).mean() * 100
    rows = [(o[r][np.abs(dd[r]) <= 4] < 0.5).any() for r in range(o.shape[0])]
    stats[m] = (specks, 100 * np.mean(rows))
check(stats[1][0] < stats[0][0] and stats[1][1] >= stats[0][1] and stats[1][1] > 95,
      "edge 0.7 | 0.9 at 20 deg with noise 0.025: dark specks away from the edge / rows where the line is present: " +
      ", ".join(f"{['isotropic', 'edge-aligned'][m]} {s:.2f}% / {r:.0f}%" for m, (s, r) in stats.items()))

# 6. the sharpening amplifies noise: flat noise of 0.025 around eps turns into texture unless p is small
fl = np.clip(np.full((48, 64, 3), 0.62) + rng.normal(0, 0.025, (48, 64, 3)), 0, 1)
fl_png, _ = to_png(fl, "flatnoise")
frac = {p: (render(fl_png, dict(D, MODE=0, P=p), (48, 64))[0][8:-8, 8:-8] < 0.5).mean() * 100 for p in (0.0, 20.0, 60.0)}
check(frac[0.0] < frac[20.0] < frac[60.0],
      "flat 0.62 plus noise 0.025 (eps 0.6): share of pixels drawn dark for p = 0 / 20 / 60: " +
      " / ".join(f"{v:.1f}%" for v in frac.values()))

# 7. speed on this software GL (llvmpipe): 800x600
big_png, _ = to_png(np.clip(np.repeat(np.repeat(scene, 6, 0), 6, 1)[:600, :672], 0, 1), "big")
ts = {m: render(big_png, dict(D, MODE=m), (600, 800))[1] for m in (0, 1)}
check(max(ts.values()) < 60, "800x600 render incl. node start-up: " + ", ".join(
    f"{['isotropic', 'edge-aligned'][m]} {v:.1f} s" for m, v in ts.items()))

print(f"{passed}/{total} checks passed in {time.time() - t_start:.0f} s")
raise SystemExit(0 if passed == total else 1)
