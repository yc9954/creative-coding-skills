"""Pinhole camera / camera obscura: find the sharpest pinhole by simulating Fresnel diffraction through it.

From the Wikipedia article: light through a small hole projects an inverted image; up to a point a smaller
hole is sharper but dimmer, and a very small hole blurs by diffraction; the f-number is distance / diameter;
depth of field is basically infinite; with the natural focal length f = s^2 / lambda (s the hole radius) the
optimum diameter is d = 2 sqrt(f lambda) (about 0.33 mm for f = 50 mm at 550 nm).

Our version (own code): the spot a distant point makes is the near-field (Fresnel) diffraction pattern of a
round hole, computed on a grid with the Fresnel transfer function exp(-i pi lambda z (fx^2 + fy^2)). We
measure the radius holding half the light (r50) for a sweep of hole sizes, find the sharpest hole, check how
it scales with f and lambda, and blur a test chart with the spots.

Run: python3 pinhole_camera.py --out pinhole_camera.png      (numpy + opencv + matplotlib, about 30 s)
"""
import argparse, math, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        FAILS.append(k)

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="pinhole_camera.png")
args = ap.parse_args()

NG, LG = 1024, 3.0e-3            # grid points and width (m)
DX = LG / NG
x = (np.arange(NG) - NG / 2) * DX
XX, YY = np.meshgrid(x, x)
RR = np.hypot(XX, YY)
FX = np.fft.fftfreq(NG, DX)
FXX, FYY = np.meshgrid(FX, FX)


def spot(d, f, lam):
    """Intensity a distant point makes on the screen at distance f behind a round hole of diameter d."""
    U0 = (RR <= d / 2).astype(complex)
    H = np.exp(-1j * math.pi * lam * f * (FXX ** 2 + FYY ** 2))
    I = np.abs(np.fft.ifft2(np.fft.fft2(U0) * H)) ** 2
    return I


rb = np.arange(0, NG // 2) * DX
def r50(I):
    w = np.bincount(np.minimum((RR / DX).astype(int), NG // 2 - 1).ravel(), I.ravel(), NG // 2)
    c = np.cumsum(w) / w.sum()
    return float(np.interp(0.5, c, rb + DX))


def sweep(f, lam, ds):
    return np.array([r50(spot(d, f, lam)) for d in ds])


def best(f, lam, ds):
    r = sweep(f, lam, ds)
    i = int(np.argmin(r))
    j = slice(max(0, i - 2), i + 3)
    c = np.polyfit(np.log(ds[j]), r[j], 2)               # refine the minimum on a parabola in log d
    return math.exp(-c[1] / (2 * c[0])), r

F, LAM = 50e-3, 550e-9
dopt = 2 * math.sqrt(F * LAM)
ds = dopt * np.geomspace(0.25, 3.5, 23)
d_best, r_sweep = best(F, LAM, ds)

# [1] inversion: a pinhole maps (x, y) on the object to (-x, -y) * f / u on the screen
obj = np.zeros((120, 120), np.uint8)
cv2.putText(obj, "F", (30, 100), cv2.FONT_HERSHEY_DUPLEX, 3.2, 255, 8, cv2.LINE_8)
obj = np.where(obj > 127, 255, 0).astype(np.uint8)
yy, xx = np.nonzero(obj)
u = 2.0
sx, sy = -(xx - 59.5) * F / u, -(yy - 59.5) * F / u     # screen position, pixel centres about the axis
img = np.zeros_like(obj)
img[np.round(sy * u / F + 59.5).astype(int), np.round(sx * u / F + 59.5).astype(int)] = 255
check(1, "the image is upside down and mirrored", np.array_equal(img, obj[::-1, ::-1]),
      "projecting each object point through the hole gives the object turned 180 degrees")

# [2, 3] large holes blur like their shadow, small holes like diffraction
big = ds >= 2.2 * dopt
small = ds <= 0.4 * dopt
s_big = np.polyfit(np.log(ds[big]), np.log(r_sweep[big]), 1)[0]
s_small = np.polyfit(np.log(ds[small]), np.log(r_sweep[small]), 1)[0]
check(2, "a large hole blurs in proportion to its size", 0.75 < s_big < 1.25,
      f"log-log slope {s_big:.2f} for d >= 2.2 x optimum (geometric shadow: slope 1, r50 of a disc = 0.354 d)")
check(3, "a tiny hole blurs more the smaller it gets (diffraction)", -1.25 < s_small < -0.6,
      f"log-log slope {s_small:.2f} for d <= 0.4 x optimum (far-field Airy spot: slope -1)")

# [4] the sharpest hole is near 2 sqrt(f lambda)
check(4, "the sharpest hole sits between sqrt(2 f lambda) and 2 sqrt(f lambda)", 0.65 < d_best / dopt < 1.05,
      f"f = 50 mm, 550 nm: half-light radius is smallest at {d_best * 1e3:.3f} mm, {d_best / dopt:.2f} x the "
      f"article's 2 sqrt(f lambda) = {dopt * 1e3:.3f} mm (sqrt(2 f lambda) = {math.sqrt(2 * F * LAM) * 1e3:.3f} mm; the "
      f"article says published optima differ by about 41%); r50 there {min(r_sweep) * 1e6:.0f} um")

# [5, 6] scaling with wavelength and distance
d_red, _ = best(F, 650e-9, 2 * math.sqrt(F * 650e-9) * np.geomspace(0.5, 2, 11))
d_blue, _ = best(F, 450e-9, 2 * math.sqrt(F * 450e-9) * np.geomspace(0.5, 2, 11))
check(5, "red light wants a bigger hole than blue, by sqrt of the wavelength", abs(d_red / d_blue - math.sqrt(650 / 450)) < 0.1,
      f"sharpest {d_red * 1e3:.3f} mm at 650 nm, {d_blue * 1e3:.3f} mm at 450 nm: ratio {d_red / d_blue:.2f} "
      f"(sqrt ratio {math.sqrt(650 / 450):.2f})")
d25, _ = best(25e-3, LAM, 2 * math.sqrt(25e-3 * LAM) * np.geomspace(0.5, 2, 11))
d100, _ = best(100e-3, LAM, 2 * math.sqrt(100e-3 * LAM) * np.geomspace(0.5, 2, 11))
check(6, "a 4x longer box wants a 2x wider hole", abs(d100 / d25 - 2) < 0.25,
      f"sharpest {d25 * 1e3:.3f} mm at 25 mm, {d100 * 1e3:.3f} mm at 100 mm: ratio {d100 / d25:.2f}")

# [7] brightness: light through the hole goes as d^2, so f/100 needs 4x the exposure of f/50
p1, p2 = (RR <= 0.25e-3).sum(), (RR <= 0.5e-3).sum()
check(7, "doubling the hole lets in four times the light", abs(p2 / p1 - 4) < 0.15,
      f"area ratio {p2 / p1:.2f} for holes of 1.0 and 0.5 mm at 50 mm (f/{F / 1e-3:.0f} vs f/{F / 0.5e-3:.0f})")

# [8] depth of field: geometric blur d (1 + f/u) barely changes from 0.5 m to infinity
blur = lambda u_: dopt * (1 + F / u_)
check(8, "depth of field is nearly infinite", blur(0.5) / blur(1e9) < 1.11,
      f"shadow blur at 0.5 m is {blur(0.5) / blur(1e9):.2f} x the blur at infinity")

# render: spots and a test chart blurred by them (chart pixels = 2 grid cells, about 5.9 um; chart 2.3 mm wide)
chart = np.full((400, 400), 0.95)
for i, w in enumerate((40, 24, 14, 8, 5)):
    y0 = 20 + i * 76
    for k in range(0, 360 // (2 * w) * 2 * w, 2 * w):
        chart[y0:y0 + 60, 20 + k:20 + k + w] = 0.05
def blur_chart(I):
    s = cv2.resize(I, (NG // 2, NG // 2), interpolation=cv2.INTER_AREA)
    s = s[NG // 4 - 100:NG // 4 + 100, NG // 4 - 100:NG // 4 + 100]
    s /= s.sum()
    return cv2.filter2D(chart, -1, s, borderType=cv2.BORDER_REFLECT)
cases = [(0.35 * dopt, "too small"), (d_best, "sharpest"), (2.8 * dopt, "too big")]
fig = plt.figure(figsize=(16, 9), facecolor="#f2efe8")
for i, (d, t) in enumerate(cases):
    I = spot(d, F, LAM)
    a = fig.add_axes([0.02 + i * 0.16, 0.55, 0.15, 0.37])
    a.imshow(np.sqrt(I[NG // 2 - 120:NG // 2 + 120, NG // 2 - 120:NG // 2 + 120]), cmap="magma"); a.axis("off")
    a.set_title(f"{t}: d = {d * 1e3:.2f} mm (480 um window)", fontsize=9)
    a = fig.add_axes([0.02 + i * 0.16, 0.08, 0.15, 0.4])
    a.imshow(blur_chart(I)[::-1, ::-1], cmap="gray", vmin=0, vmax=1); a.axis("off")
    a.set_title("test chart on the screen (inverted)", fontsize=9)
a = fig.add_axes([0.55, 0.12, 0.42, 0.75])
a.loglog(ds * 1e3, r_sweep * 1e6, "o-", color="#7a2e1f", label="Fresnel simulation, r50")
a.loglog(ds * 1e3, 0.354 * ds * 1e6, "--", color="#999", label="shadow of the hole, 0.354 d")
a.loglog(ds * 1e3, 0.51 * LAM * F / ds * 1e6, ":", color="#2a5d8a", label="far-field diffraction, about 0.51 lambda f / d")
a.axvline(dopt * 1e3, color="#d9a400", lw=2, label="2 sqrt(f lambda)")
a.set_xlabel("pinhole diameter (mm)"); a.set_ylabel("radius holding half the light (um)")
a.set_title("f = 50 mm, 550 nm: blur against hole size", fontsize=11); a.legend(fontsize=9); a.set_facecolor("#f2efe8")
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
