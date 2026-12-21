#!/usr/bin/env python3
"""Checks for examples/path-tracer.frag. Each check prepends #defines to the shader, renders it with
render.mjs (headless-gl, 8-bit output) and compares the pixels with closed-form answers.

  python3 check_path_tracer.py          # 7 checks, about 15 s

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

# 7. seeds: same seed, same image; another seed, other noise
s1 = render({"SPP": 8}, 96)
s2 = render({"SPP": 8}, 96)
s3 = render({"SPP": 8, "SEED_OFFSET": "333.0"}, 96)
check(np.array_equal(s1, s2) and np.abs(s1 - s3).mean() > 1.0,
      f"same seed renders pixel-identical; SEED_OFFSET 333 changes the noise (mean difference {np.abs(s1 - s3).mean():.1f} levels)")

print(f"{passed}/{total} checks passed")
sys.exit(0 if passed == total else 1)
