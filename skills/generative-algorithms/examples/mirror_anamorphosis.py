"""Cylindrical mirror anamorphosis: paint a warped picture on the table so that a mirror cylinder standing on it
shows the picture undistorted to a viewer in front.

From the Wikipedia article: in mirror (catoptric) anamorphosis a conical or cylindrical mirror placed on the
distorted drawing reveals an undistorted image; unlike perspective anamorphosis (Holbein's skull in The
Ambassadors) such images can be viewed from many angles; developed in Ming China, first European manual
about 1630.

Our version (own code, ray tracing): the picture is laid on the front of the cylinder as the viewer sees it.
For each picture pixel, a ray from the eye hits the cylinder, reflects (r = d - 2 (d.n) n, n horizontal) and
lands on the table; we paint the pixel's colour there. Viewing traces the same rays and reads the table back.

Run: python3 mirror_anamorphosis.py --out mirror_anamorphosis.png      (numpy + opencv + matplotlib, seconds)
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
ap.add_argument("--out", default="mirror_anamorphosis.png")
args = ap.parse_args()

R, HM = 1.0, 3.0                     # mirror radius and height
EYE = np.array([0.0, -8.0, 5.0])     # viewer in front (-y) and above
PW, PH = 160, 200                    # picture size in pixels
PHI_MAX = math.radians(70)           # how far round the cylinder the picture reaches
Z0, Z1 = 0.25, 2.75


def picture():
    img = np.full((PH, PW, 3), 0.95)
    cv2.circle(img, (80, 70), 45, (0.95, 0.75, 0.2), -1)
    cv2.circle(img, (64, 60), 7, (0.1, 0.1, 0.1), -1); cv2.circle(img, (96, 60), 7, (0.1, 0.1, 0.1), -1)
    cv2.ellipse(img, (80, 82), (24, 14), 0, 10, 170, (0.1, 0.1, 0.1), 4)
    for i in range(6):
        cv2.rectangle(img, (10 + i * 25, 135), (30 + i * 25, 190), ((i % 3) / 2, 0.3 + 0.1 * i, 1 - (i % 2) * 0.7), -1)
    m = np.zeros((PH, PW), np.uint8)
    cv2.putText(m, "L", (6, 30), cv2.FONT_HERSHEY_SIMPLEX, 1.0, 255, 3)   # putText needs 8-bit images
    img[m > 127] = (0.8, 0.1, 0.1)
    return img


def surface(eye=EYE):
    """Picture pixel -> point on the front of the cylinder, spaced so it looks even from straight ahead."""
    u = (np.arange(PW) + 0.5) / PW * 2 - 1
    v = (np.arange(PH) + 0.5) / PH
    phi = np.arcsin(u * math.sin(PHI_MAX))
    z = Z1 - v * (Z1 - Z0)
    PHI, Z = np.meshgrid(phi, z)
    P = np.stack([R * np.sin(PHI), -R * np.cos(PHI), Z], -1)
    N = np.stack([np.sin(PHI), -np.cos(PHI), np.zeros_like(PHI)], -1)
    return P, N


def trace(eye=EYE):
    P, N = surface(eye)
    d = P - eye
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    r = d - 2 * np.sum(d * N, -1, keepdims=True) * N
    t = -P[..., 2] / r[..., 2]
    T = P + t[..., None] * r
    return P, N, d, r, T

P, N, d, r, T = trace()
img = picture()

# table drawing: rasterise the picture's quads onto a 1400 px table, -11..11 by -11..11 (units)
TS, X0, Y0, SPAN = 1400, -11.0, -11.0, 22.0
def to_px(T_):
    return np.stack([(T_[..., 0] - X0) / SPAN * TS, (T_[..., 1] - Y0) / SPAN * TS], -1)
tp = to_px(T)
table = np.ones((TS, TS, 3))
for i in range(PH - 1):
    for j in range(PW - 1):
        q = np.array([tp[i, j], tp[i, j + 1], tp[i + 1, j + 1], tp[i + 1, j]]).astype(np.int32)
        cv2.fillConvexPoly(table, q, img[i, j].tolist(), lineType=cv2.LINE_AA)
cv2.circle(table, tuple(to_px(np.array([0.0, 0.0])).astype(int)), int(R / SPAN * TS), (0.6, 0.6, 0.65), -1)


def view(eye=EYE):
    _, _, _, _, T_ = trace(eye)
    p = to_px(T_).astype(np.float32)
    return cv2.remap(table.astype(np.float32), p[..., 0], p[..., 1], cv2.INTER_LINEAR, borderValue=(1, 1, 1))

# [1] law of reflection
cos_in = -np.sum(d * N, -1)
cos_out = np.sum(r * N, -1)
check(1, "every ray leaves the mirror at the angle it came in", np.abs(cos_in - cos_out).max() < 1e-12 and np.abs(np.linalg.norm(r, axis=-1) - 1).max() < 1e-12,
      f"largest angle-of-incidence mismatch {np.abs(cos_in - cos_out).max():.1e}; reflected rays unit length")

# [2] the viewer sees the picture again
seen = view()
err = np.abs(seen - img).mean()
check(2, "seen in the mirror, the table drawing gives back the picture", err < 0.05,
      f"mean colour error {err:.4f} after a round trip through a {TS} px table drawing")

# [3] wraps round the mirror much wider than the picture's arc
ang = np.degrees(np.arctan2(T[..., 0], -T[..., 1]))
span = ang.max() - ang.min()
check(3, "the drawing wraps round the mirror", span > 180 and span > 2 * math.degrees(2 * PHI_MAX) * 0.9,
      f"the drawing covers {span:.0f} degrees around the mirror for a picture on {math.degrees(2 * PHI_MAX):.0f} degrees of it")

# [4] the mirror flips left and right
rad = np.hypot(T[..., 0], T[..., 1])
left_x, right_x = T[PH // 2, 0, 0], T[PH // 2, -1, 0]
top_y, bot_y = T[0, PW // 2, 1], T[-1, PW // 2, 1]
check(4, "the drawing is a mirror image: flipped top to bottom, left kept on the left", left_x < 0 < right_x and top_y < bot_y < 0,
      f"picture's left edge at x {left_x:+.2f}, right edge {right_x:+.2f}; top painted at y {top_y:+.2f} (nearest the "
      f"viewer), bottom at {bot_y:+.2f}")

# [5] the top of the picture lands farthest out
mid = rad[:, PW // 2]
check(5, "the top of the picture is painted farthest from the mirror", np.all(np.diff(mid) < 0) and mid[0] > 2 * mid[-1],
      f"distance from the mirror's axis along the middle column: {mid[0]:.2f} at the top, {mid[-1]:.2f} at the bottom")

# [6] still readable from a slightly different eye height
def best_fit(s):
    """Best correlation with the picture after a vertical stretch and shift (the eye change mostly zooms)."""
    best = -1
    for sy in np.linspace(0.75, 1.3, 23):
        h = int(round(PH * sy))
        z = cv2.resize(img.astype(np.float32), (PW, h), interpolation=cv2.INTER_AREA)
        for dy in range(-60, 61, 3):
            canvas = np.ones_like(img, dtype=np.float32)
            y0, y1 = max(0, dy), min(PH, dy + h)
            if y1 - y0 < PH // 2:
                continue
            canvas[y0:y1] = z[y0 - dy:y1 - dy]
            best = max(best, np.corrcoef(canvas.ravel(), s.ravel())[0, 1])
    return best
raw, fit = {}, {}
for dz in (-0.5, 0.5):
    s2 = view(EYE + np.array([0, 0, dz]))
    raw[dz] = np.corrcoef(s2.ravel(), img.ravel())[0, 1]
    fit[dz] = best_fit(s2)
check(6, "with the eye 10% higher or lower the picture mostly zooms and slides, staying intact", min(fit.values()) > 0.9,
      f"correlation with the picture: raw {raw[-0.5]:.2f} / {raw[0.5]:.2f}, after the best vertical zoom and shift "
      f"{fit[-0.5]:.2f} / {fit[0.5]:.2f} (eye lower / higher)")

# [7] only the front of the cylinder is used
facing = np.sum((EYE - P) * N, -1)
check(7, "every picture pixel sits on the side of the mirror facing the viewer", facing.min() > 0,
      f"smallest (eye - point) . normal = {facing.min():.3f} > 0")

# [8] the drawing stays off the mirror's base
check(8, "the drawing lies around the mirror, not under it", rad.min() > R,
      f"closest painted point {rad.min():.2f} from the axis (mirror radius {R})")

# render
fig = plt.figure(figsize=(16, 9), facecolor="#f3f0ea")
a = fig.add_axes([0.02, 0.06, 0.5, 0.88]); a.imshow(table[::-1, :], extent=[X0, X0 + SPAN, Y0, Y0 + SPAN]); a.set_xlim(-11, 11); a.set_ylim(-11, 4)
a.text(-1.8, -10.6, "viewer this way", fontsize=9)
a.set_title("table drawing around a mirror cylinder (grey disc)", fontsize=11); a.set_facecolor("#f3f0ea")
a = fig.add_axes([0.56, 0.52, 0.18, 0.42]); a.imshow(img); a.axis("off"); a.set_title("intended picture", fontsize=10)
a = fig.add_axes([0.78, 0.52, 0.18, 0.42]); a.imshow(np.clip(seen, 0, 1)); a.axis("off"); a.set_title("what the viewer sees in the mirror", fontsize=10)
for k, dz in enumerate((-0.5, 0.5)):
    a = fig.add_axes([0.56 + k * 0.22, 0.05, 0.18, 0.4]); a.imshow(np.clip(view(EYE + np.array([0, 0, dz])), 0, 1)); a.axis("off")
    a.set_title(f"eye {'lower' if dz < 0 else 'higher'} by {abs(dz)}", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
