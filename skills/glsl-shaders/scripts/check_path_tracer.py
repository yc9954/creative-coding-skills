#!/usr/bin/env python3
"""Checks for examples/path-tracer.frag. Each check prepends #defines to the shader, renders it with
render.mjs (headless-gl, 8-bit output) and compares the pixels with closed-form answers.

  python3 check_path_tracer.py          # 13 checks, about 40 s

Test scenes (see the shader's header): MODE 1 is a furnace (diffuse sphere, albedo a = 0.8, uniform sky
of radiance 1), MODE 2 puts the camera inside a closed diffuse sphere that emits E = 0.25 with albedo
a = 0.75. Both test modes write linear radiance * 0.4, so one 8-bit level is 1/102 of radiance.
"""
import os
import subprocess
import sys
import tempfile
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FRAG = os.path.join(os.path.dirname(HERE), "examples", "path-tracer.frag")
SCALE = 0.4 * 255.0
TMP = tempfile.mkdtemp(prefix="ptcheck-")
passed = total = 0


def render(defines, size=200):
    name = "_".join(f"{k}{v}" for k, v in defines.items()).replace(".", "p") or "default"
    src = os.path.join(TMP, name + ".frag")
    png = os.path.join(TMP, name + ".png")
    with open(src, "w") as f:
        for k, v in defines.items():
            f.write(f"#define {k} {v}\n")
        f.write(open(FRAG).read())
    r = subprocess.run(["node", os.path.join(HERE, "render.mjs"), src, "--out", png, "--size", f"{size}x{size}"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout[-2000:], r.stderr[-2000:])
        raise SystemExit(f"render failed for {defines}")
    return np.asarray(Image.open(png).convert("RGB")).astype(float)


def check(ok, msg):
    global passed, total
    total += 1
    passed += bool(ok)
    print(("PASS " if ok else "FAIL ") + msg)


def centre(img, frac=0.4):
    h, w = img.shape[:2]
    a, b = int(h * (0.5 - frac / 2)), int(h * (0.5 + frac / 2))
    return img[a:b, int(w * (0.5 - frac / 2)):int(w * (0.5 + frac / 2)), 0]


# 1. furnace with cosine-weighted sampling: every sample is exactly a * 1, so the sphere is flat 0.8
a = 0.8
fc = centre(render({"MODE": 1, "SPP": 16}))
check(abs(fc.mean() - a * SCALE) <= 0.6 and fc.std() == 0.0,
      f"furnace test (diffuse sphere, albedo {a}, white sky): cosine-weighted bounces give {fc.mean() / SCALE:.4f} "
      f"(expected {a}) with zero pixel-to-pixel spread at 16 samples, since f cos / pdf = albedo for every sample")

# 2. the same furnace with uniform hemisphere sampling: same mean, noise a/sqrt(3)/sqrt(spp)
fu = centre(render({"MODE": 1, "SPP": 16, "UNIFORM_HEMI": 1}))
pred = a / np.sqrt(3) / np.sqrt(16) * SCALE
check(abs(fu.mean() - a * SCALE) < 1.0 and abs(fu.std() / pred - 1) < 0.1,
      f"uniform hemisphere sampling, same furnace: mean {fu.mean() / SCALE:.4f} (still unbiased) but pixel noise "
      f"{fu.std():.2f} levels vs the predicted a/sqrt(3)/sqrt(16) = {pred:.2f}; cosine sampling removes all of it")

# 3. self-hits: a bounce must not re-hit its own surface at t ~ 0. Either a hit epsilon or an origin offset
#    along the normal stops it; with neither, the furnace sphere loses most of its light
fe = centre(render({"MODE": 1, "SPP": 16, "HIT_EPS": "0.0", "ORIGIN_OFFSET": "0.0"}))
fo = centre(render({"MODE": 1, "SPP": 16, "HIT_EPS": "0.0"}))
fh = centre(render({"MODE": 1, "SPP": 16, "ORIGIN_OFFSET": "0.0"}))
check(fe.mean() < 0.8 * fc.mean() and fo.mean() == fc.mean() and fh.mean() == fc.mean(),
      f"self-hits: with no hit epsilon and no origin offset the furnace sphere drops to {fe.mean() / SCALE:.3f} "
      f"({100 * (1 - fe.mean() / fc.mean()):.0f}% darker, noise {fe.std():.1f} levels); the 1e-4 normal offset alone or the "
      f"1e-3 hit epsilon alone each give the exact {fc.mean() / SCALE:.3f}")

# 4. closed emitting sphere, fixed depth, no roulette: sum_{k<D} a^k E
E, a2, D = 0.25, 0.75, 4
want = E * (1 - a2 ** D) / (1 - a2)
cd = render({"MODE": 2, "SPP": 16, "RR_START": 99, "MAX_DEPTH": D})[..., 0]
off = (cd != np.median(cd)).mean()
check(abs(np.median(cd) - want * SCALE) <= 0.6 and off < 1e-3,
      f"inside a closed sphere (emits {E}, albedo {a2}), 4 bounces and no Russian roulette: {np.median(cd) / SCALE:.4f} "
      f"vs E(1 - a^4)/(1 - a) = {want:.4f}; {100 * (1 - off):.2f}% of pixels exactly that value")

# 5. Russian roulette stays unbiased: the infinite series E/(1-a) = 1
cr = render({"MODE": 2, "SPP": 16})[..., 0]
cn = render({"MODE": 2, "SPP": 16, "RR_START": 99})[..., 0]
inf = E / (1 - a2)
se = cr.std() / np.sqrt(cr.size)
check(abs(cr.mean() / SCALE - inf) < 0.01 and abs(cr.mean() - cn.mean()) < 4 * se + 0.6 and cr.std() > 3,
      f"Russian roulette from bounce 3: {cr.mean() / SCALE:.4f} vs E/(1 - a) = {inf:.4f} (48 bounces without it: "
      f"{cn.mean() / SCALE:.4f}); the price is noise, {cr.std():.1f} levels per pixel at 16 samples instead of {cn.std():.1f}")

# 6. error falls like 1/sqrt(N): room at 8, 32, 128 samples against a 4096-sample reference
ref = render({"SPP": 4096, "SEED_OFFSET": "20000.0", "LINEAR_OUT": 1}, 128)
errs = []
for n in (8, 32, 128):
    img = render({"SPP": n, "LINEAR_OUT": 1}, 128)
    errs.append(np.sqrt(((img - ref) ** 2).mean()))
r1, r2 = errs[0] / errs[1], errs[1] / errs[2]
check(1.6 < r1 < 2.4 and 1.5 < r2 < 2.4,
      f"room, linear radiance / 4, RMS error vs a 4096-sample render with another seed: {errs[0]:.2f} / {errs[1]:.2f} / {errs[2]:.2f} levels "
      f"at 8 / 32 / 128 samples; each 4x more samples cuts it by {r1:.2f} and {r2:.2f} (1/sqrt(N) predicts 2)")

# 7-9. light sampling (next event estimation) and multiple importance sampling (power heuristic)
def form_factor(x, z, half, h):
    """Point-to-parallel-rectangle form factor: a square [-half, half]^2 at height h above (x, 0, z),
    by superposing the corner formula over four rectangles."""
    def corner(a, b):
        X, Y = a / h, b / h
        return (X / np.sqrt(1 + X * X) * np.arctan(Y / np.sqrt(1 + X * X))
                + Y / np.sqrt(1 + Y * Y) * np.arctan(X / np.sqrt(1 + Y * Y))) / (2 * np.pi)
    G = lambda u, v: np.sign(u) * np.sign(v) * corner(np.abs(u), np.abs(v))  # noqa: E731
    return G(half - x, half - z) - G(-half - x, half - z) - G(half - x, -half - z) + G(-half - x, -half - z)


def floor_reference(size, half, h, le):
    j, i = np.mgrid[0:size, 0:size]
    fx, fy = i + 0.5, (size - 1 - j) + 0.5          # gl_FragCoord has y up, PNG row 0 is the top
    x, z = (fx - size / 2) / size * 4.0, -(fy - size / 2) / size * 4.0
    return form_factor(x, z, half, h) * le * 2.0 * 255.0   # white floor: L = albedo * Le * F; MODE 3 writes L * 2


# the closed form itself against brute-force integration over the panel
g = (np.arange(800) + 0.5) / 800 - 0.5
GX, GZ = np.meshgrid(g, g)
brute = (1.0 / ((GX - 0.7) ** 2 + (GZ + 0.2) ** 2 + 1.0) ** 2).sum() / 800 ** 2 / np.pi
assert abs(form_factor(0.7, -0.2, 0.5, 1.0) - brute) < 1e-6, (form_factor(0.7, -0.2, 0.5, 1.0), brute)

names = ("BSDF sampling", "light sampling", "MIS")
small, big = [], []
ref_s = floor_reference(200, 0.5, 1.0, 1.0)
ref_b = floor_reference(200, 3.0, 0.1, 0.4)
for ls in range(3):
    e = render({"MODE": 3, "SPP": 64, "LIGHT_SAMPLING": ls})[..., 0] - ref_s
    small.append((e.mean(), np.sqrt((e ** 2).mean())))
    img = render({"MODE": 3, "SPP": 16, "LIGHT_SAMPLING": ls, "TEST_LIGHT_Y": 0.1, "TEST_LIGHT_HALF": "3.0", "TEST_LIGHT_LE": 0.4})[..., 0]
    e = img - ref_b
    big.append((e.mean(), np.sqrt((e ** 2).mean()), (img >= 255).mean()))
check(all(abs(m) < 0.5 for m, _ in small) and small[1][1] < small[0][1] / 4 and small[2][1] < small[0][1] / 4,
      "direct light from a 1 x 1 panel 1 above a white floor, against the closed-form form factor (64 samples): "
      + ", ".join(f"{n} mean error {m:+.2f}, RMS {r:.1f} levels" for n, (m, r) in zip(names, small))
      + "; all three unbiased, sampling the light cuts the noise "
      + f"{small[0][1] / small[1][1]:.1f}x")
check(abs(big[0][0]) < 0.5 and abs(big[2][0]) < 0.5 and big[1][1] > 10 * big[0][1] and big[2][1] < big[1][1] / 5,
      "a 6 x 6 panel only 0.1 above the floor (16 samples): BSDF sampling RMS "
      f"{big[0][1]:.1f} levels; light sampling alone RMS {big[1][1]:.0f} with {100 * big[1][2]:.0f}% of pixels saturated "
      f"(points right under the panel get rare huge samples); MIS RMS {big[2][1]:.1f}, mean error {big[2][0]:+.2f}. "
      "Each single strategy fails one of the two scenes; MIS stays usable in both")
ref2 = render({"SPP": 4096, "SEED_OFFSET": "20000.0", "LINEAR_OUT": 1}, 128)
room = [render({"SPP": 32, "LINEAR_OUT": 1, "LIGHT_SAMPLING": ls}, 128) for ls in range(3)]
rms = [np.sqrt(((r - ref2) ** 2).mean()) for r in room]
means = [r.mean() - ref2.mean() for r in room]
check(all(abs(m) < 0.3 for m in means) and rms[1] < rms[0] / 3 and rms[2] < rms[0] / 3,
      "room at 32 samples vs a 4096-sample MIS render: RMS " + " / ".join(f"{r:.2f}" for r in rms)
      + " levels for BSDF / light / MIS sampling, image means within " + f"{max(abs(m) for m in means):.2f} levels; "
      + f"{(rms[0] / rms[2]) ** 2:.0f}x fewer samples for the same error with the light sampled")

# 11-13. glass: exact Fresnel, Snell refraction, total internal reflection, Beer-Lambert absorption
clear = {"GLASS_SIGMA_R": "0.0", "GLASS_SIGMA_G": "0.0", "GLASS_SIGMA_B": "0.0"}
gs = render({"MODE": 4, "SPP": 16, "RR_START": 999, **clear})[..., 0]
gc = render({"MODE": 4, "SPP": 16, "RR_START": 999, "TEST_GLASS_CUBE": 1, **clear})[..., 0]
gr = render({"MODE": 4, "SPP": 16, "RR_START": 999, "TEST_RAW_NORMAL": 1, **clear})[..., 0]
gg = render({"MODE": 4, "SPP": 16, "RR_START": 999, "TEST_RAW_NORMAL": 1, "TEST_GLSL_REFRACT": 1, **clear})[..., 0]
lost, lost2 = int((gr < round(SCALE)).sum()), int((gg < round(SCALE)).sum())
check((gs == round(SCALE)).all() and (gc == round(SCALE)).all() and 0 < lost < lost2,
      f"glass furnace (lossless glass, IOR 1.5, white sky; reflect with probability F, else refract, so every path keeps "
      f"weight 1): sphere and cube (with total internal reflection) give exactly 1 in all {gs.size} pixels. With the "
      f"sphere normal (p - c)/r and reflected directions left unnormalised, {lost} pixels near the rim lose light "
      f"(grazing rays enter near the critical angle, reflect inside many times, and the length error grows until the "
      f"path is trapped); with GLSL refract() on top, {lost2}")


def slab_t(n, sigma, d=1.0):
    """Transmittance of a slab at normal incidence with incoherent multiple reflections (geometric series)."""
    r = ((n - 1) / (n + 1)) ** 2
    a = np.exp(-sigma * d)
    return (1 - r) ** 2 * a / (1 - r * r * a * a)


got = []
for n in (1.5, 2.4):
    got.append((n, render({"MODE": 5, "SPP": 64, "IOR": n, **clear})[..., 0].mean() / SCALE, slab_t(n, 0.0)))
check(all(abs(g - w) < 0.002 for _, g, w in got),
      "glass slab seen head-on, against T = (1 - R)/(1 + R) with R = ((n - 1)/(n + 1))^2 (both faces, all inner "
      "reflections): " + ", ".join(f"IOR {n}: {g:.4f} vs {w:.4f}" for n, g, w in got))
ab = render({"MODE": 5, "SPP": 64, "GLASS_SIGMA_R": "0.5", "GLASS_SIGMA_G": "0.5", "GLASS_SIGMA_B": "0.5"})[..., 0].mean() / SCALE
want = slab_t(1.5, 0.5)
check(abs(ab - want) < 0.002,
      f"absorbing slab (sigma 0.5, thickness 1): {ab:.4f} vs (1 - R)^2 e^(-sigma d) / (1 - R^2 e^(-2 sigma d)) = {want:.4f}")

# 10. seeds: same seed, same image; another seed, other noise
s1 = render({"SPP": 8}, 96)
s2 = render({"SPP": 8}, 96)
s3 = render({"SPP": 8, "SEED_OFFSET": "333.0"}, 96)
check(np.array_equal(s1, s2) and np.abs(s1 - s3).mean() > 1.0,
      f"same seed renders pixel-identical; SEED_OFFSET 333 changes the noise (mean difference {np.abs(s1 - s3).mean():.1f} levels)")

print(f"{passed}/{total} checks passed")
sys.exit(0 if passed == total else 1)
