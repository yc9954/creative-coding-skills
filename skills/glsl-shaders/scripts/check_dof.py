#!/usr/bin/env python3
"""Checks for examples/depth-of-field.frag. Each check builds a colour + depth picture (colour on the left half,
depth in the right half), renders the shader on it with render.mjs --image (headless-gl, 8-bit in and out) and
compares with a NumPy reference of the same scatter-as-gather or with closed forms (thin-lens CoC, disc and hexagon
areas, energy). The last step renders the gallery scene.

  python3 check_dof.py [gallery_dir]        # 10 checks, about 1 minute

Arrays are kept in GL orientation (row 0 = bottom, offset +j = up) so shader offsets map 1:1.
"""
import os, subprocess, sys, tempfile, time
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FRAG = os.path.join(os.path.dirname(HERE), "examples", "depth-of-field.frag")
GALLERY = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "..", "gallery", "glsl-shaders")
TMP = tempfile.mkdtemp(prefix="dofcheck-")
ZN, ZF = 1.0, 20.0
passed = total = 0


def check(ok, msg):
    global passed, total
    total += 1; passed += bool(ok)
    print(("PASS " if ok else "FAIL ") + f"{total}. " + msg)


def zq(level):
    return ZN + (ZF - ZN) * level / 255.0


def pack(col, dlev, name):
    """col: HxWx3 floats 0..1 (GL orientation); dlev: HxW depth levels 0..255. Returns png path and the 8-bit
    values the shader will read."""
    c8 = np.clip(np.round(col * 255), 0, 255).astype(np.uint8)
    d8 = np.clip(np.round(dlev), 0, 255).astype(np.uint8)
    img = np.concatenate([c8, np.repeat(d8[..., None], 3, -1)], 1)
    p = os.path.join(TMP, name + ".png")
    Image.fromarray(img[::-1]).save(p)
    return p, c8.astype(float) / 255, d8.astype(float)


def render(img_path, defines, size_wh, name):
    src, out = os.path.join(TMP, name + ".frag"), os.path.join(TMP, name + "_out.png")
    with open(src, "w") as f:
        for k, v in defines.items():
            f.write(f"#define {k} {v}\n")
        f.write(open(FRAG).read())
    t = time.time()
    r = subprocess.run(["node", os.path.join(HERE, "render.mjs"), src, "--out", out, "--image", img_path,
                        "--size", f"{size_wh[0]}x{size_wh[1]}"], capture_output=True, text=True)
    if r.returncode:
        print(r.stdout[-1500:], r.stderr[-1500:]); raise SystemExit(f"render failed for {name}")
    a = np.asarray(Image.open(out).convert("RGB")).astype(float)[::-1] / 255
    return a, time.time() - t, out


def shape_dist(dx, dy, sides):
    ln = np.hypot(dx, dy)
    if sides == 0:
        return ln
    s = 2 * np.pi / sides
    k = np.mod(np.arctan2(dy, dx), s) - 0.5 * s
    return ln * np.cos(k) / np.cos(0.5 * s)


def shape_area(r, sides):
    a = np.pi * r * r if sides == 0 else 0.5 * sides * r * r * np.sin(2 * np.pi / sides)
    return np.maximum(a, 1.0)


def coc(z, F, K, M):
    return np.maximum(np.minimum(K * np.abs(z - F) / z, M), 0.5)


def ref(col, dlev, F, K=30.0, M=10, sides=0, depth_rule=True):
    z = zq(dlev); H, W = z.shape
    rp = coc(z, F, K, M)
    P = lambda a, v: np.pad(a, [(M, M), (M, M)] + [(0, 0)] * (a.ndim - 2), constant_values=v)
    cP, zP, rP = P(col, 0.0), P(z, 0.0), P(rp, 0.0)
    vP = P(np.ones((H, W)), 0.0)
    S = np.zeros((H, W, 3)); Wt = np.zeros((H, W))
    for j in range(-M, M + 1):
        for i in range(-M, M + 1):
            sl = (slice(M + j, M + j + H), slice(M + i, M + i + W))
            zqq, rq, v = zP[sl], rP[sl], vP[sl]
            r = np.where(zqq > z, np.minimum(rq, rp), rq) if depth_rule else rq
            cov = np.clip(r - shape_dist(-i, -j, sides) + 0.5, 0, 1) * v
            w = cov / shape_area(r, sides)
            S += w[..., None] * cP[sl]; Wt += w
    return S / np.maximum(Wt, 1e-6)[..., None]


def naive_gather(col, dlev, F, K=30.0, M=10):
    """Each pixel averages a disc of its own CoC: the cheap 'reverse-mapped' method."""
    z = zq(dlev); H, W = z.shape; rp = coc(z, F, K, M)
    cP = np.pad(col, [(M, M), (M, M), (0, 0)]); vP = np.pad(np.ones((H, W)), M)
    S = np.zeros((H, W, 3)); Wt = np.zeros((H, W))
    for j in range(-M, M + 1):
        for i in range(-M, M + 1):
            sl = (slice(M + j, M + j + H), slice(M + i, M + i + W))
            w = np.clip(rp - np.hypot(i, j) + 0.5, 0, 1) * vP[sl]
            S += w[..., None] * cP[sl]; Wt += w
    return S / Wt[..., None]


def main():
    rng = np.random.default_rng(3)
    H, W = 64, 96
    F40 = zq(40)                                  # a focus distance that 8-bit depth hits exactly
    FD = {"FOCUS": f"{F40:.9f}"}

    # 1 in-focus picture is untouched
    col = rng.random((H, W, 3)); d = np.full((H, W), 40.0)
    p, c8, d8 = pack(col, d, "infocus")
    out, _, _ = render(p, FD, (2 * W, H), "infocus")
    e1 = np.abs(out[:, :W] - c8).max() * 255
    check(e1 <= 1, f"everything at the focus distance: output equals input to {e1:.0f}/255 (CoC clamps to half a pixel)")

    # 2 GPU = NumPy on a layered scene
    yy, xx = np.mgrid[0:H, 0:W]
    dl = np.full((H, W), 200.0)                   # far wall
    dl[(xx - 30) ** 2 + (yy - 30) ** 2 < 15 ** 2] = 40           # disc in focus
    dl[(xx > 55) & (xx < 80) & (yy > 10) & (yy < 50)] = 5        # near box
    col = 0.5 + 0.5 * np.sin(np.stack([xx * 0.3, yy * 0.25, (xx + yy) * 0.2], -1))
    p, c8, d8 = pack(col, dl, "layers")
    out, t2, _ = render(p, FD, (2 * W, H), "layers")
    R = ref(c8, d8, F40)
    e2 = np.abs(out[:, :W] - R) * 255
    check(e2.max() <= 2 and e2.mean() < 0.6, f"layered scene (far wall, focused disc, near box): GPU vs NumPy max {e2.max():.0f}/255, "
          f"mean {e2.mean():.2f}/255 ({t2:.1f} s for {2 * W}x{H})")

    # 3 flat colour stays flat whatever the depth
    col = np.ones((H, W, 3)) * [0.8, 0.4, 0.2]; dl = rng.integers(0, 256, (H, W)).astype(float)
    p, c8, d8 = pack(col, dl, "flat")
    out, _, _ = render(p, FD, (2 * W, H), "flat")
    e3 = np.abs(out[:, :W] - c8).max() * 255
    check(e3 <= 1, f"one colour over random depths: output still that colour to {e3:.0f}/255 (weights are normalised)")

    # 4 + 5 a point light becomes a flat disc of the thin-lens radius, energy kept
    lev = 60; z = zq(lev); rpred = 30 * abs(z - F40) / z
    col = np.zeros((H, W, 3)); col[32, 48] = 1.0; dl = np.full((H, W), float(lev))
    p, c8, d8 = pack(col, dl, "point")
    out, _, _ = render(p, FD, (2 * W, H), "point")
    R = ref(c8, d8, F40)
    lit = R[..., 0] > 1e-9
    ys, xs = np.nonzero(lit)
    rmeas = ((xs.max() - xs.min()) + (ys.max() - ys.min())) / 4
    inner = R[..., 0][np.hypot(xx - 48, yy - 32) < rpred - 1.5]
    check(abs(rmeas - rpred) <= 1.0 and inner.std() < 0.02 * inner.mean(),
          f"point light at z = {z:.2f} with focus {F40:.2f}: disc radius {rmeas:.1f} px vs KCOC |z - F| / z = {rpred:.2f}; "
          f"flat top (interior spread {inner.std() / inner.mean():.1%})")
    gpu_sum = out[:, :W, 0].sum()
    check(abs(R[..., 0].sum() - 1) < 0.05 and abs(gpu_sum - 1) < 0.25,
          f"energy: the disc sums to {R[..., 0].sum():.3f} of the light in float, {gpu_sum:.2f} after 8-bit output "
          f"(each pixel holds 1/{shape_area(rpred, 0):.0f}, which 8-bit rounds)")

    # 6 a blurry foreground spills over a sharp background; the cheap gather can't do it
    col = np.zeros((H, W, 3)); col[..., 1] = 0.3; col[:, :40] = [1.0, 0.2, 0.2]
    dl = np.full((H, W), 40.0); dl[:, :40] = 5.0       # near red slab on the left, sharp green wall behind
    rnear = float(coc(zq(5), F40, 30, 10))
    p, c8, d8 = pack(col, dl, "spill")
    out, _, _ = render(p, FD, (2 * W, H), "spill")
    o_spill = out[:, W:].copy()
    row = out[32, :W, 0]; naive = naive_gather(c8, d8, F40)[32, :, 0]
    spill = int(np.sum(row[40:] > 0.5 / 255)); spill_naive = int(np.sum(naive[40:] > 0.5 / 255))
    check(abs(spill - rnear) <= 1.5 and spill_naive == 0,
          f"near slab (CoC {rnear:.1f} px) over a sharp wall: red reaches {spill} px past its edge (share {row[40]:.2f} at the first wall pixel "
          f"where a true lens gives about 0.5); the per-pixel gather reaches {spill_naive}")

    # 7 a blurry background never smears over a sharp foreground
    col = np.zeros((H, W, 3)); col[..., 2] = 1.0; col[:, 40:] = [1.0, 1.0, 1.0]
    dl = np.full((H, W), 230.0); dl[:, 40:] = 40.0      # sharp white object on the right, far blue wall on the left
    p, c8, d8 = pack(col, dl, "nosmear")
    out, _, _ = render(p, FD, (2 * W, H), "nosmear")
    row = out[32, :W, 0]
    bad = ref(c8, d8, F40, depth_rule=False)[32, :, 0]
    smear = int(np.sum(row[40:] < 0.98)); smear_bad = int(np.sum(bad[40:] < 0.98))
    check(smear == 0 and smear_bad >= 5,
          f"sharp white object beside a far blue wall: {smear} of its pixels tinted; without the depth rule {smear_bad} would be")

    # 8 hexagonal blades
    lev = 255
    col = np.zeros((H, W, 3)); col[32, 48] = 1.0; dl = np.full((H, W), float(lev))
    p, c8, d8 = pack(col, dl, "hex")
    o6, _, _ = render(p, dict(FD, SIDES=6), (2 * W, H), "hex")
    o0, _, _ = render(p, FD, (2 * W, H), "disc")
    n6, n0 = int((o6[:, :W, 0] > 0).sum()), int((o0[:, :W, 0] > 0).sum())
    r = 10.0
    a6, a0 = 1.5 * np.sqrt(3) * r * r, np.pi * r * r
    R6 = ref(c8, d8, F40, sides=6)
    check(abs(n6 / a6 - 1) < 0.08 and abs(n0 / a0 - 1) < 0.08 and np.abs(o6[:, :W] - R6).max() * 255 <= 2,
          f"far point light at the 10 px cap: lit pixels {n0} round (pi r^2 = {a0:.0f}), {n6} with SIDES 6 (hexagon {a6:.0f}); hexagon GPU vs NumPy max {np.abs(o6[:, :W] - R6).max() * 255:.0f}/255")

    # 9 CoC view in the right half
    o = out[:, W:]
    check(o[32, 10, 2] > 0.5 and o[32, 10, 0] < o[32, 10, 2] and o_spill[32, 10, 0] > 0.5 and o_spill[32, 10, 2] < o_spill[32, 10, 0]
          and o[32, 60].max() < 0.1,
          f"right half shows the CoC: far wall blue {o[32, 10].round(2).tolist()}, near slab orange {o_spill[32, 10].round(2).tolist()}, "
          f"sharp object dark {o[32, 60].round(2).tolist()}")

    # 10 gallery scene
    Wg, Hg = 480, 320
    yy, xx = np.mgrid[0:Hg, 0:Wg].astype(float)
    hor = 190.0
    col = np.zeros((Hg, Wg, 3)); dl = np.full((Hg, Wg), 255.0)
    col[:] = np.stack([0.05 + 0.1 * yy / Hg, 0.06 + 0.12 * yy / Hg, 0.16 + 0.2 * yy / Hg], -1)
    g = np.random.default_rng(11)
    for _ in range(45):                                   # far string lights
        cx, cy = g.uniform(0, Wg), g.uniform(hor + 10, Hg - 10)
        hue = g.choice([[1.0, 0.75, 0.35], [1.0, 0.45, 0.3], [0.6, 0.85, 1.0]])
        m = (xx - cx) ** 2 + (yy - cy) ** 2 < g.uniform(2.0, 4.0) ** 2
        col[m] = hue
    fl = yy < hor                                          # floor: z from 19.5 at the horizon to 1.5 at the bottom row
    zfl = 1.5 + 18 * (yy / hor) ** 2
    u = (xx - Wg / 2) / Wg * zfl * 2.2
    chk = ((np.floor(u) + np.floor(zfl * 1.3)) % 2)[fl]
    col[fl] = np.stack([0.25 + 0.5 * chk, 0.22 + 0.42 * chk, 0.2 + 0.3 * chk], -1)
    dl[fl] = np.round((zfl[fl] - ZN) / (ZF - ZN) * 255)
    for cx, zpost, c in ((110, 3.98, [0.95, 0.7, 0.2]), (250, 7.0, [0.3, 0.8, 0.6]), (370, 12.0, [0.7, 0.4, 0.9]), (330, 3.98, [0.9, 0.3, 0.3])):
        base = hor * np.sqrt((zpost - 1.5) / 18)
        hgt = 260 / zpost; wid = 70 / zpost
        m = (np.abs(xx - cx) < wid) & (yy > base) & (yy < base + hgt)
        lev_ = np.round((zpost - ZN) / (ZF - ZN) * 255)
        m &= dl > lev_
        stripe = 0.75 + 0.25 * np.sign(np.sin(yy * 0.6))
        col[m] = (np.array(c) * stripe[..., None])[m]; dl[m] = lev_
    for cx, cy, a_, b_ in ((40, 280, 70, 30), (90, 300, 50, 22), (440, 40, 60, 26)):  # leaves right at the lens
        m = ((xx - cx) / a_) ** 2 + ((yy - cy) / b_) ** 2 < 1
        col[m] = [0.1, 0.35, 0.12]; dl[m] = 3
    p, c8, d8 = pack(col, dl, "gallery")
    os.makedirs(GALLERY, exist_ok=True)
    out, t10, path = render(p, dict(FD, SIDES=6), (2 * Wg, Hg), "gallery")
    sheet = np.concatenate([np.concatenate([np.repeat(d8[..., None] / 255, 3, -1), out[:, Wg:]], 1), np.concatenate([c8, out[:, :Wg]], 1)], 0)  # GL rows: bottom row first
    Image.fromarray(np.round(sheet[::-1] * 255).astype(np.uint8)).save(os.path.join(GALLERY, "depth-of-field.png"))
    sd = float(np.asarray(Image.open(os.path.join(GALLERY, "depth-of-field.png")).convert("L")).std())
    check(sd > 15, f"gallery scene {Wg}x{Hg} (input, hexagonal bokeh, depth, CoC) rendered in {t10:.1f} s, pixel std {sd:.1f}")

    print(f"depth of field: {passed}/{total} checks passed")
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
