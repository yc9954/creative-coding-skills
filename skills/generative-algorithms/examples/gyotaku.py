"""Gyotaku: printing a fish, direct (ink on the fish, paper rubbed on) and indirect (paper on the fish, ink dabbed on).

From the Wikipedia article on gyotaku: the traditional Japanese method of printing fish, dating back to the mid-1800s,
used by fishermen to record catches; sumi ink and washi (mulberry) paper; in the direct method the fish is cleaned,
supported and inked, damp washi is applied and the image made by careful hand rubbing or pressing; direct prints are
reversed, unlike transfer prints; in the indirect method washi or silk is attached to the fish with rice paste and ink
is applied to it with tampos (silk wrapped round cotton), and the fish gives the detail of its relief through the
silk; direct prints are sometimes left black and white with the eyes painted in afterwards.

Our model (own code, numpy + OpenCV): the fish is a height map (body, overlapping scales, fin rays, a sunken eye).
Paper or a tampo bends with a limited radius, so it touches the surface where the height equals a grey-level closing
by a paraboloid (built from flat disks at falling heights), within the thickness of the ink film. Direct prints take ink at those contacts and are seen mirrored;
indirect prints build up tone from many tampo dabs and are seen the right way round.

Run: python3 gyotaku.py --out gyotaku.png      (numpy, OpenCV, matplotlib, a few seconds)
"""
import argparse, sys, time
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
ap.add_argument("--out", default="gyotaku.png")
args = ap.parse_args()

H, W = 320, 640
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
cx, cy, A, B = 300.0, 160.0, 200.0, 75.0
u, v = (xx - cx) / A, (yy - cy) / B
body = np.clip(1 - u ** 2 - v ** 2, 0, None)
body_mask = body > 0
height = 30 * np.sqrt(body)
# tail: a flat fan behind the body
tail = (xx > cx + A - 20) & (xx < cx + A + 90) & (np.abs(yy - cy) < 10 + 0.9 * (xx - (cx + A - 20)))
# fin rays on the tail and a dorsal fin: thin ridges
rays_t = tail & (np.abs(np.sin(np.arctan2(yy - cy, xx - (cx + A - 30)) * 18)) < 0.25)
dorsal = (np.abs(xx - (cx - 10)) < 90) & (yy < cy - B * np.sqrt(np.clip(1 - ((xx - cx) / A) ** 2, 0, 1)) + 2) & (yy > cy - B - 38 + 0.004 * (xx - (cx - 10)) ** 2)
rays_d = dorsal & (np.abs(np.sin(xx / 7.0 * np.pi)) < 0.3)
height = height + np.where(tail | dorsal, 3.0, 0) + np.where(rays_t | rays_d, 2.0, 0)
# scales: staggered grid of round bumps on the body
S = 14.0
gx = (xx - cx) / S; gy = (yy - cy) / (S * 0.8)
row = np.floor(gy); off = (row % 2) * 0.5
du = (gx - off) - np.round(gx - off); dv = gy - row - 0.5
scale = np.clip(1 - np.hypot(du, dv) / 0.62, 0, None)
SCALE_BUMP = 2.2
height = height + np.where(body_mask & (u < 0.55), SCALE_BUMP * scale, 0)
# sunken eye
eye = np.hypot(xx - (cx - A + 45), yy - (cy - 18)) < 13
height = np.where(eye, height - 9, height)
height = height.astype(np.float32)
FISH = body_mask | tail | dorsal

DISKS = {r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)) for r in range(0, 31, 2)}
def closing_ball(h, R):
    """Grey closing with a paraboloid 'sheet' of bending radius R: union of flat disks at falling heights (umbra)."""
    dil = np.max([cv2.dilate(h, DISKS[r]) - r * r / (2.0 * R) for r in DISKS], axis=0)
    return np.min([cv2.erode(dil, DISKS[r]) + r * r / (2.0 * R) for r in DISKS], axis=0)
def contact(h, soft, ink=0.25):
    """Where a sheet with bending radius `soft` touches (within the ink film thickness `ink`)."""
    return (h >= closing_ball(h, soft) - ink) & FISH
def view(x, s=1.0):
    return cv2.GaussianBlur(x.astype(np.float32), (0, 0), s)
def direct(soft=4, ink=0.25):
    return contact(height, soft, ink)[:, ::-1]           # paper lifted and turned over: mirrored
def indirect(dabs=60, soft=6, seed=0):
    r = np.random.default_rng(seed)
    c = contact(height, soft).astype(np.float32)
    tone = np.zeros((H, W), np.float32)
    for _ in range(dabs):
        tone = tone + 0.06 * c * (r.random((H, W)) < 0.7)      # each dab inks part of the touching paper (ours)
    return 1 - np.exp(-tone * 3)                            # seen from the top: not mirrored

# [1] direct prints are mirrored, indirect prints are not
d_print = direct(); i_print = indirect()
def corr(a, b):
    a = view(a, 3).ravel(); b = view(b, 3).ravel(); return float(np.corrcoef(a, b)[0, 1])
check(1, "a direct print matches the mirrored fish; an indirect print matches the fish as it lies", corr(d_print, FISH[:, ::-1]) > corr(d_print, FISH) + 0.15 and corr(i_print, FISH) > corr(i_print, FISH[:, ::-1]) + 0.15,
      f"direct vs mirrored fish {corr(d_print, FISH[:, ::-1]):.3f} / as it lies {corr(d_print, FISH):.3f}; indirect {corr(i_print, FISH[:, ::-1]):.3f} / {corr(i_print, FISH):.3f}")

# [2] the scales show: printed texture on the body follows the scale bumps
scale_zone = body_mask & (u < 0.5) & (np.abs(v) < 0.6) & ~eye
dp = direct()[:, ::-1]
c_scale = float(np.corrcoef(dp[scale_zone].astype(float), scale[scale_zone])[0, 1])
check(2, "on the body the print is inked on the scale crowns and blank in the gaps between scales", c_scale > 0.3 and 0.2 < dp[scale_zone].mean() < 0.95,
      f"correlation of ink with scale height {c_scale:.3f}; inked share of the scaled area {dp[scale_zone].mean():.3f}")

# [3] rubbing harder (a softer, more conforming sheet) reaches deeper and prints more of the fish
cov = {s: float(direct(soft=s)[:, ::-1][FISH].mean()) for s in (1, 4, 16, 64)}
check(3, "a more conforming press (smaller softness) touches more of the fish", cov[1] > cov[4] > cov[16] > cov[64],
      ", ".join(f"softness {s} px: {c:.3f} inked" for s, c in cov.items()))

# [4] the sunken eye stays blank, so it is painted in afterwards
eye_ink = float(dp[eye].mean()); ring = (np.hypot(xx - (cx - A + 45), yy - (cy - 18)) < 26) & ~eye
check(4, "the eye socket stays blank on the print (painted in afterwards, as the page says) while the head around it prints",
      eye_ink < 0.25 * dp[ring].mean(), f"inked share in the eye {eye_ink:.3f}, in the ring around it {dp[ring].mean():.3f}")

# [5] fin rays print as lines: ray crowns take ink, the fan between rays mostly does not
fan = (tail | dorsal) & ~(rays_t | rays_d)
fan_far = fan & (cv2.distanceTransform((~(rays_t | rays_d)).astype(np.uint8), cv2.DIST_L2, 3) > 3)
dl = direct(soft=16)[:, ::-1]                          # a lighter press (stiffer sheet), as for fine detail
ray_ink, gap_ink = float(dl[rays_t | rays_d].mean()), float(dl[fan_far].mean())
check(5, "with a light press the fin rays print darker than the membrane between them, so they show as lines", ray_ink > gap_ink + 0.2,
      f"inked share on rays {ray_ink:.3f}, on membrane more than 3 px from a ray {gap_ink:.3f}")

# [6] indirect tone builds up with dabbing and saturates
dabs = {n: float(indirect(n)[FISH & contact(height, 6)].mean()) for n in (5, 20, 60, 150)}
check(6, "indirect method: each round of tampo dabs darkens the touching paper, ever more slowly", dabs[5] < dabs[20] < dabs[60] < dabs[150] and dabs[150] - dabs[60] < dabs[20] - dabs[5],
      ", ".join(f"{n} dabs: {t:.3f}" for n, t in dabs.items()))

# [7] a thicker ink film also catches the shallow gaps between scales, so the scale pattern fades
crown, gap_ = scale_zone & (scale > 0.5), scale_zone & (scale < 0.05)
detail = {}
for f in (0.25, 0.5, 0.8):
    p = direct(ink=f)[:, ::-1]
    detail[f] = (float(p[crown].mean()), float(p[gap_].mean()))
contrast = {f: c - g for f, (c, g) in detail.items()}
check(7, "thicker ink fills the scale gaps: contrast between scale crowns and gaps drops", contrast[0.25] > contrast[0.5] > contrast[0.8],
      ", ".join(f"ink film {f}: crowns {c:.2f} / gaps {g:.2f}" for f, (c, g) in detail.items()))

# [8] the paper cannot reach far down the curved flanks: the body edge prints thinner than the silhouette if soft is large
width_soft = {s: int(direct(soft=s)[:, ::-1][:, int(cx)].sum()) for s in (2, 64)}
sil = int(FISH[:, int(cx)].sum())
check(8, "a stiff sheet bridges more and prints fewer pixels across the body than a supple one; neither prints outside the fish",
      width_soft[64] <= width_soft[2] <= sil and not np.any(direct()[:, ::-1] & ~FISH), f"silhouette {sil} px tall at mid-body; printed {width_soft[2]} px (softness 2), {width_soft[64]} px (softness 64)")

# ---------- render ----------
paper = np.array([0.96, 0.94, 0.88])
def on_paper(p, s=0.8):
    t = np.clip(view(p, s), 0, 1)[..., None]
    return paper * (1 - t) + np.array([0.08, 0.08, 0.1]) * t
fig = plt.figure(figsize=(16, 9), facecolor="#2b2b2b")
ax = fig.add_axes([0.01, 0.52, 0.48, 0.44]); img = on_paper(direct().astype(np.float32))
ex, ey = W - 1 - int(cx - A + 45), int(cy - 18)
cv2.circle(img, (ex, ey), 9, (0.08, 0.08, 0.1), -1); cv2.circle(img, (ex - 3, ey - 3), 3, (0.96, 0.94, 0.88), -1)
ax.imshow(img); ax.set_axis_off(); ax.set_title("direct gyotaku (mirrored), eye painted in afterwards", color="#eee")
ax = fig.add_axes([0.51, 0.52, 0.48, 0.44]); ax.imshow(on_paper(indirect(80), 0.6)); ax.set_axis_off(); ax.set_title("indirect gyotaku: paper on the fish, ink dabbed on (right way round)", color="#eee")
ax = fig.add_axes([0.01, 0.04, 0.48, 0.44]); ax.imshow(height, cmap="gray"); ax.set_axis_off(); ax.set_title("the fish as a height map", color="#eee")
ax = fig.add_axes([0.56, 0.1, 0.38, 0.32], facecolor="#383838")
ax.plot(list(cov), list(cov.values()), "o-", label="share of fish inked vs softness"); ax.set_xscale("log"); ax.set_xlabel("sheet bending radius (px)", color="#ddd"); ax.tick_params(colors="#ddd")
ax.legend(fontsize=8); ax.set_title("press harder, print more", color="#eee", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
