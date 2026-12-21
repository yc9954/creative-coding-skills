#!/usr/bin/env python3
"""Checks for examples/kuwahara.frag. Each check writes a test image, renders the shader on it with
render.mjs --image (headless-gl, 8-bit in and out) and compares with a NumPy reference of the same
formulas or with measured properties (edge width, noise, thin lines, stripe contrast).

  python3 check_kuwahara.py        # 8 checks, under a minute

Arrays are kept in GL orientation (row 0 = bottom, offset +j = up) so shader offsets map 1:1.
"""
import os
import subprocess
import tempfile
import time
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FRAG = os.path.join(os.path.dirname(HERE), "examples", "kuwahara.frag")
TMP = tempfile.mkdtemp(prefix="kwcheck-")
passed = total = 0
NSEC = 8


def check(ok, msg):
    global passed, total
    total += 1
    passed += bool(ok)
    print(("PASS " if ok else "FAIL ") + f"{total}. " + msg)


def to_png(img_gl, name):
    """img_gl: float HxWx3 in 0..1, GL orientation -> 8-bit PNG (top row first). Returns the 8-bit image as floats."""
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
    return np.asarray(Image.open(out).convert("RGB")).astype(float)[::-1] / 255, time.time() - t


# ---------------- NumPy reference (float64) ----------------
def padded(img, p):
    return np.pad(img, ((p, p), (p, p), (0, 0)), mode="edge")


def shift(P, p, i, j, h, w):
    return P[p + j:p + j + h, p + i:p + i + w]


def ref_classic(img, R):
    h, w, _ = img.shape
    P = padded(img, R)
    quads = [(range(-R, 1), range(-R, 1)), (range(0, R + 1), range(-R, 1)),
             (range(-R, 1), range(0, R + 1)), (range(0, R + 1), range(0, R + 1))]
    ms, vs = [], []
    for xs, ys in quads:
        s = np.zeros_like(img); s2 = np.zeros_like(img)
        for j in ys:
            for i in xs:
                c = shift(P, R, i, j, h, w); s += c; s2 += c * c
        n = (R + 1) ** 2
        m = s / n; ms.append(m); vs.append((s2 / n - m * m).sum(-1))
    vs = np.stack(vs); best = np.zeros(vs.shape[1:], int); bv = vs[0].copy()
    for k in range(1, 4):                   # first minimum wins, like the shader
        better = vs[k] < bv; best[better] = k; bv[better] = vs[k][better]
    return np.take_along_axis(np.stack(ms), best[None, :, :, None], 0)[0], best


def ref_tensor(img):
    h, w, _ = img.shape
    P = padded(img, 6)
    S = lambda i, j: shift(P, 6, i, j, h + 0, w + 0)
    E = np.zeros((h, w)); F = np.zeros((h, w)); G = np.zeros((h, w))
    for j in range(-4, 5):
        for i in range(-4, 5):
            sx = lambda a, b: shift(P, 6, i + a, j + b, h, w)
            gx = (sx(1, -1) + 2 * sx(1, 0) + sx(1, 1) - sx(-1, -1) - 2 * sx(-1, 0) - sx(-1, 1)) * 0.25
            gy = (sx(-1, 1) + 2 * sx(0, 1) + sx(1, 1) - sx(-1, -1) - 2 * sx(0, -1) - sx(1, -1)) * 0.25
            g = np.exp(-(i * i + j * j) / 8.0)
            E += g * (gx * gx).sum(-1); F += g * (gx * gy).sum(-1); G += g * (gy * gy).sum(-1)
    return E, F, G


def ref_sectors(img, R, q=8.0, scale=255.0, aniso=False, alpha=1.0):
    h, w, _ = img.shape
    if aniso:
        E, F, G = ref_tensor(img)
        root = np.sqrt((E - G) ** 2 + 4 * F * F)
        l1, l2 = 0.5 * (E + G + root), 0.5 * (E + G - root)
        d = np.stack([l1 - E, -F], -1); n = np.linalg.norm(d, axis=-1)
        d = np.where((n * n > 1e-20)[..., None], d / np.maximum(n, 1e-30)[..., None], [1.0, 0.0])
        A = np.where(l1 + l2 > 1e-12, (l1 - l2) / np.maximum(l1 + l2, 1e-30), 0.0)
        a, b = R * (alpha + A) / alpha, R * alpha / (alpha + A)
    else:
        d = np.broadcast_to([1.0, 0.0], (h, w, 2)); a = b = np.full((h, w), float(R))
    zeta = 2.0 / R; th = 3 * np.pi / (2 * NSEC); eta = (zeta + np.cos(th)) / np.sin(th) ** 2
    P = padded(img, 2 * R)
    S = np.zeros((NSEC, h, w, 3)); S2 = np.zeros((NSEC, h, w, 3)); W = np.zeros((NSEC, h, w))
    for j in range(-2 * R, 2 * R + 1):
        for i in range(-2 * R, 2 * R + 1):
            vx = (i * d[..., 0] + j * d[..., 1]) / a; vy = (-i * d[..., 1] + j * d[..., 0]) / b
            r2 = vx * vx + vy * vy; inside = r2 <= 1.0
            if not inside.any():
                continue
            c = shift(P, 2 * R, i, j, h, w)
            ws = []
            for k in range(NSEC):
                ang = -2 * np.pi * k / NSEC
                ux = np.cos(ang) * vx - np.sin(ang) * vy; uy = np.sin(ang) * vx + np.cos(ang) * vy
                p = np.maximum(0.0, (ux + zeta) - eta * uy * uy); ws.append(p * p)
            ws = np.stack(ws); g = np.exp(-3.125 * r2) / np.maximum(ws.sum(0), 1e-12) * inside
            wk = ws * g
            S += wk[..., None] * c; S2 += wk[..., None] * c * c; W += wk
    m = S / W[..., None]; v = np.maximum(S2 / W[..., None] - m * m, 0)
    s = np.sqrt(v.sum(-1)); al = 1.0 / (1.0 + scale * s) ** q
    return (al[..., None] * m).sum(0) / al.sum(0)[..., None]


def box(img, R):
    h, w, _ = img.shape; P = padded(img, R); s = np.zeros_like(img)
    for j in range(-R, R + 1):
        for i in range(-R, R + 1):
            s += shift(P, R, i, j, h, w)
    return s / (2 * R + 1) ** 2


rng = np.random.default_rng(7)
R = 6
t_start = time.time()

# 1. the image reaches the shader unchanged: classic filter with R = 0 returns the input exactly
H, Wd = 96, 128
yy, xx = np.mgrid[0:H, 0:Wd].astype(float)
scene = np.zeros((H, Wd, 3))
scene[..., 0] = 0.3 + 0.4 * (xx / Wd); scene[..., 1] = 0.5 * (yy / H) + 0.2; scene[..., 2] = 0.35
for cx, cy, rr, col in [(34, 40, 18, (0.9, 0.8, 0.3)), (90, 55, 24, (0.2, 0.3, 0.8)), (70, 20, 10, (0.85, 0.25, 0.2))]:
    m = (xx - cx) ** 2 + (yy - cy) ** 2 < rr * rr; scene[m] = col
scene = np.clip(scene + rng.normal(0, 0.06, scene.shape), 0, 1)
scene_png, scene8 = to_png(scene, "scene")
out0, _ = render(scene_png, {"MODE": 0, "RADIUS": 0}, (H, Wd))
check(np.array_equal(np.round(out0 * 255), np.round(scene8 * 255)),
      f"--image upload is lossless and unflipped: MODE 0 with RADIUS 0 returns the {Wd}x{H} input bit for bit")

# 2. GPU = NumPy reference for all three modes on a noisy test scene
res = {}
for mode, ref in [(0, lambda: ref_classic(scene8, R)[0]), (1, lambda: ref_sectors(scene8, R)),
                  (2, lambda: ref_sectors(scene8, R, aniso=True))]:
    gpu, _ = render(scene_png, {"MODE": mode, "RADIUS": R}, (H, Wd))
    d = np.abs(gpu - ref()) * 255
    res[mode] = (d.max(), (d > 1.0).mean() * 100)
# classic: where two squares have almost the same variance, fp32 and fp64 may pick different ones (a few pixels)
check(res[0][1] < 0.1 and res[1][0] <= 1.0 and res[2][0] <= 1.0,
      "GPU vs NumPy reference (R = 6, 8-bit output): " + ", ".join(
          f"{['classic', 'generalized', 'anisotropic'][m]} max {res[m][0]:.2f}/255 with {res[m][1]:.2f}% of values off by more than 1"
          for m in res))

# 3. a constant image stays constant in every mode
const_png, c8 = to_png(np.full((48, 64, 3), [0.6, 0.4, 0.2]), "const")
dc = max(np.abs(render(const_png, {"MODE": m, "RADIUS": R}, (48, 64))[0] - c8).max() * 255 for m in (0, 1, 2))
check(dc == 0, f"a constant image comes back unchanged in all three modes (max diff {dc:.0f}/255)")

# 4. a noisy step edge: smoothing without widening the edge, unlike a box blur of the same radius
H4, W4 = 64, 96
step = np.where(xx[:H4, :W4] < 48, 0.25, 0.75)[..., None].repeat(3, -1)
step = np.clip(step + rng.normal(0, 0.05, step.shape), 0, 1)
step_png, step8 = to_png(step, "step")


def edge_width(img):   # 10-90% rise of the row-averaged profile, in pixels (linear interpolation)
    prof = img[8:-8, :, 0].mean(0); lo, hi = prof[:30].mean(), prof[-30:].mean()
    f = (prof - lo) / (hi - lo); x = np.arange(len(f))
    return np.interp(0.9, f[30:66], x[30:66]) - np.interp(0.1, f[30:66], x[30:66])


def flat_noise(img):
    return 0.5 * (img[8:-8, 4:36, 0].std() + img[8:-8, 60:92, 0].std()) * 255


rows = {"input": step8, "box 13x13": box(step8, R)}
for m, nm in [(0, "classic"), (1, "generalized"), (2, "anisotropic")]:
    rows[nm] = render(step_png, {"MODE": m, "RADIUS": R}, (H4, W4))[0]
stats = {k: (edge_width(v), flat_noise(v)) for k, v in rows.items()}
ok = all(stats[k][0] < 3.0 for k in ("classic", "generalized", "anisotropic")) and stats["box 13x13"][0] > 8 and \
    all(stats[k][1] < stats["input"][1] / 2 for k in ("classic", "generalized", "anisotropic"))
check(ok, "noisy step edge (0.25 | 0.75, noise 0.05): 10-90% edge width / noise in flat parts (of 255): " +
      ", ".join(f"{k} {w:.1f} px / {n:.1f}" for k, (w, n) in stats.items()))

# 5. Q = 0 is a plain Gaussian-weighted disc mean; SIGMA_SCALE 1 (colours in 0..1 used as-is) is almost that
g0 = render(step_png, {"MODE": 1, "RADIUS": R, "Q": "0.0"}, (H4, W4))[0]
d0 = np.abs(g0 - ref_sectors(step8, R, q=0.0)).max() * 255
w_q0, w_s1 = edge_width(g0), edge_width(render(step_png, {"MODE": 1, "RADIUS": R, "SIGMA_SCALE": "1.0"}, (H4, W4))[0])
check(d0 <= 1.0 and w_q0 > 4 and w_s1 > 2 * stats["generalized"][0],
      f"Q = 0 equals the sector-weighted Gaussian mean (max diff {d0:.2f}/255) and blurs the edge to {w_q0:.1f} px; "
      f"Q = 8 with standard deviations in 0..1 units gives {w_s1:.1f} px, vs {stats['generalized'][0]:.1f} px in 0..255 units")

# 6. a 1-pixel dark line on a flat background: beside the line every filter picks the clean side, but on the
#    line itself all four classic squares share the centre column, so the line survives at 7/49 = 14.3%
H6, W6 = 48, 64
line = np.full((H6, W6, 3), 0.8); line[:, 31] = 0.2
line_png, line8 = to_png(line, "line")
contr = {}
for m, nm in [(0, "classic"), (1, "generalized"), (2, "anisotropic")]:
    o = render(line_png, {"MODE": m, "RADIUS": R}, (H6, W6))[0]
    contr[nm] = (o[8:-8, 20:44, 0].max() - o[8:-8, 31, 0].mean()) / 0.6
check(abs(contr["classic"] - 1 / 7) < 0.01 and contr["generalized"] < contr["classic"] < contr["anisotropic"],
      "1-px line of contrast 0.6 on a flat field, contrast kept: " + ", ".join(f"{k} {100 * v:.1f}%" for k, v in contr.items()) +
      " (classic predicted 7/49 = 14.3%: the line runs through all four squares)")

# 7. oriented stripes under noise: the tensor finds the direction, the ellipse keeps more of the stripes
H7, W7 = 80, 80
ang = np.deg2rad(30.0)
u = (xx[:H7, :W7] * np.cos(ang) + yy[:H7, :W7] * np.sin(ang))
stripes = (0.5 + 0.3 * np.sign(np.sin(2 * np.pi * u / 10.0)))[..., None].repeat(3, -1)
stripes = np.clip(stripes + rng.normal(0, 0.08, stripes.shape), 0, 1)
st_png, st8 = to_png(stripes, "stripes")
E, F, G = ref_tensor(st8)
root = np.sqrt((E - G) ** 2 + 4 * F * F); l1 = 0.5 * (E + G + root)
grad_dir = np.degrees(np.arctan2(l1 - E, F))[10:-10, 10:-10]       # eigenvector of l1 = (F, l1 - E)
err = np.abs(((grad_dir - 30.0) + 90) % 180 - 90)
clean = (0.5 + 0.3 * np.sign(np.sin(2 * np.pi * u / 10.0)))
amp = {}
for m, nm in [(1, "generalized"), (2, "anisotropic")]:
    o = render(st_png, {"MODE": m, "RADIUS": R}, (H7, W7))[0][10:-10, 10:-10, 0]
    c = clean[10:-10, 10:-10]
    amp[nm] = (o[c > 0.5].mean() - o[c < 0.5].mean()) / 0.6, np.sqrt(((o - c) ** 2).mean()) * 255
bx = box(st8, R)[10:-10, 10:-10, 0]
amp["box 13x13"] = (bx[clean[10:-10, 10:-10] > 0.5].mean() - bx[clean[10:-10, 10:-10] < 0.5].mean()) / 0.6, \
    np.sqrt(((bx - clean[10:-10, 10:-10]) ** 2).mean()) * 255
check(np.median(err) < 3 and amp["anisotropic"][1] < amp["generalized"][1],
      f"stripes at 30 deg, period 10 px, noise 0.08: tensor gradient direction off by {np.median(err):.1f} deg median; "
      "stripe contrast kept / RMS error vs the clean stripes (of 255): " +
      ", ".join(f"{k} {100 * a:.0f}% / {e:.1f}" for k, (a, e) in amp.items()))

# 8. speed on this software GL (llvmpipe): 400x300, R = 6
big = np.clip(np.repeat(np.repeat(scene, 3, 0), 3, 1)[:300, :400], 0, 1)
big_png, _ = to_png(big, "big")
ts = {nm: render(big_png, {"MODE": m, "RADIUS": R}, (300, 400))[1] for m, nm in [(0, "classic"), (1, "generalized"), (2, "anisotropic")]}
check(max(ts.values()) < 60, "400x300 render incl. node start-up: " + ", ".join(f"{k} {v:.1f} s" for k, v in ts.items()))

print(f"{passed}/{total} checks passed in {time.time() - t_start:.0f} s")
raise SystemExit(0 if passed == total else 1)
