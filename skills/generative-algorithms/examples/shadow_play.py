"""Shadow play: a flat, jointed, perforated cut-out between a lamp and a translucent screen; shadow size, blur,
coloured translucent leather and fitting a figure to the screen.

Source read: Wikipedia, Shadow play (flat jointed cut-outs held between a light source and a translucent screen,
moving the puppets and the light gives the effects; often silhouettes, with translucent colour or detailing from
hides thinned and oiled to translucency, Chinese figures "not 100% black and white"; oil lamps and candles, today
halogen lamps; wayang kulit in buffalo hide with rods and buffalo-horn handles; Karagoz with waxed-thread joints,
a white cotton screen about three feet by four and figures about 15 inches high; Thai nang yai held in front).

The source does not give the geometry. Our models: a disc-shaped lamp, the puppet in a plane parallel to the
screen; the shadow is the puppet's transmission scaled by L / (L - d) and blurred by the lamp's disc projected
through the puppet plane, diameter D d / (L - d); colours of translucent hide pass through as transmission (rendered, not checked); a two-joint
arm by forward kinematics. Distances, lamp sizes and hide colours are ours.
Run: python shadow_play.py --out shadow_play.png
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="shadow_play.png"); args = ap.parse_args()
FAILS = []
NCHECK = 5
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)

PXCM = 10.0                                   # screen pixels per cm
SW, SH = int(120 * PXCM), int(90 * PXCM)      # the Karagoz screen: about 3 ft by 4 ft

def disk(dpx):
    r = max(dpx / 2, 0.5); n = int(np.ceil(r)) * 2 + 1; g = np.mgrid[:n, :n] - n // 2
    k = (np.hypot(g[0], g[1]) <= r).astype(np.float32); return k / k.sum()

def cast(puppet_rgb, puppet_cm_per_px, L, d, D, centre=(60, 45)):
    """Screen image (RGB transmission) of a puppet plane at distance d in front of the screen, lamp disc of
    diameter D at distance L from the screen. puppet_rgb: transmission 0..1 per channel."""
    M = L / (L - d)
    scale = puppet_cm_per_px * M * PXCM
    h, w = puppet_rgb.shape[:2]
    big = cv2.resize(puppet_rgb, (max(1, int(w * scale)), max(1, int(h * scale))), interpolation=cv2.INTER_AREA)
    scr = np.ones((SH, SW, 3), np.float32)
    cx, cy = int(centre[0] * PXCM), int(centre[1] * PXCM)
    y0, x0 = cy - big.shape[0] // 2, cx - big.shape[1] // 2
    ys, xs = slice(max(0, y0), min(SH, y0 + big.shape[0])), slice(max(0, x0), min(SW, x0 + big.shape[1]))
    scr[ys, xs] = big[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0]
    blur = D * d / (L - d) * PXCM
    if blur > 1: scr = cv2.filter2D(scr, -1, disk(blur), borderType=cv2.BORDER_REPLICATE)
    return scr, M, blur / PXCM

# ---------------- a Karagoz-sized figure: 38 cm tall, perforated, with coloured hide ----------------
PCM = 0.1                                     # puppet image: 0.1 cm per pixel
FH, FW = 380, 220
fig_t = np.ones((FH, FW, 3), np.float32)
body = np.zeros((FH, FW), np.uint8)
cv2.ellipse(body, (110, 70), (38, 44), 0, 0, 360, 1, -1)                    # head
cv2.ellipse(body, (110, 200), (58, 90), 0, 0, 360, 1, -1)                   # robe
cv2.rectangle(body, (80, 270), (100, 375), 1, -1); cv2.rectangle(body, (120, 270), (140, 375), 1, -1)
cv2.ellipse(body, (95, 22), (40, 16), -10, 0, 360, 1, -1)                   # hat
fig_t[body > 0] = 0.0
holes = np.zeros((FH, FW), np.uint8)
for yy in range(140, 260, 18):
    for xx in range(70, 151, 18): cv2.circle(holes, (xx + (yy // 18 % 2) * 9, yy), 2, 1, -1)      # 4 mm perforations
fig_t[(holes > 0) & (body > 0)] = 1.0
robe_band = (body > 0) & (np.abs(np.arange(FH)[:, None] - 230) < 14) & (holes == 0)
fig_t[robe_band] = (0.85, 0.20, 0.15)                                       # oiled, dyed hide: red
eye = np.zeros((FH, FW), np.uint8); cv2.circle(eye, (122, 62), 6, 1, -1); fig_t[eye > 0] = (1.0, 0.9, 0.3)

# 1. magnification with a near point lamp
L = 200.0
for d in (20.0, 60.0):
    scr, M, b = cast(fig_t, PCM, L, d, D=0.01)
    dark = (scr.mean(-1) < 0.5); rows = np.nonzero(dark.any(1))[0]
    h_meas = (rows.max() - rows.min() + 1) / PXCM
    if d == 20.0: m1 = (h_meas, M * 37.5)
    else: m2 = (h_meas, M * 37.5)
check(1, "the shadow grows by L / (L - d): a puppet pulled back toward the lamp casts a bigger shadow",
      abs(m1[0] / m1[1] - 1) < 0.03 and abs(m2[0] / m2[1] - 1) < 0.03 and m2[0] > m1[0],
      f"lamp 200 cm from the screen: figure 20 cm off the screen casts {m1[0]:.1f} cm (predicted {m1[1]:.1f}), 60 cm off {m2[0]:.1f} cm (predicted {m2[1]:.1f})")

# 2. penumbra: a lamp disc of diameter D blurs an edge by D d / (L - d)
edge = np.ones((200, 200, 3), np.float32); edge[:, :100] = 0
D_lamp, d = 6.0, 40.0
scr, M, wcm = cast(edge, PCM, L, d, D=D_lamp)
prof = scr[SH // 2, :, 0]; mid = SW // 2
seg = prof[mid - 60:mid + 60]
i10 = np.argmax(seg > 0.1); i90 = np.argmax(seg > 0.9); meas = (i90 - i10) / PXCM
# predicted 10-90% width of a straight edge under a uniform disc of diameter w (segment-area fraction)
xs_ = np.linspace(-0.5, 0.5, 20001); frac = (np.arccos(np.clip(-2 * xs_, -1, 1)) - (-2 * xs_) * np.sqrt(np.clip(1 - 4 * xs_ ** 2, 0, 1))) / np.pi
w1090 = (xs_[np.argmax(frac > 0.9)] - xs_[np.argmax(frac > 0.1)]) * wcm
check(2, "a bigger lamp or a puppet further from the screen softens the edge: penumbra D d / (L - d)",
      abs(meas - w1090) < 0.6, f"6 cm lamp, puppet 40 cm off the screen: penumbra {wcm:.2f} cm, so 10-90% edge {w1090:.2f} cm predicted, {meas:.2f} cm measured")

# 3. perforations vanish when the penumbra outgrows them (a test strip of black hide with 4 mm holes every 9 mm)
strip = np.zeros((200, 200, 3), np.float32)
for yy in range(10, 200, 18):
    for xx in range(10, 200, 18): cv2.circle(strip, (xx + (yy // 18 % 2) * 9, yy), 2, (1, 1, 1), -1)
def hole_contrast(d, D):
    scr, M, b = cast(strip, PCM, L, d, D=D)
    cy, cx = int(45 * PXCM), int(60 * PXCM); half = int(6 * PXCM)
    patch = scr[cy - half:cy + half, cx - half:cx + half].mean(-1)
    return float(np.percentile(patch, 98) - np.percentile(patch, 2)), b
c_near, b_near = hole_contrast(5.0, 1.5); c_far, b_far = hole_contrast(60.0, 6.0)
check(3, "the perforated detail reads only while the penumbra is smaller than the holes: pressed to the screen under a small flame it is crisp, held back under a big lamp it is gone",
      c_near > 0.6 and c_far < 0.15, f"4 mm holes: contrast {c_near:.2f} with penumbra {b_near * 10:.1f} mm, {c_far:.2f} with penumbra {b_far * 10:.1f} mm")

# 5. a big shadow is a soft shadow: at magnification M the penumbra is D (M - 1), however far the lamp
M_max = 90 / 37.5; flame = 1.5; res5 = []
for Lx in (200.0, 400.0):
    d_max = Lx * (1 - 1 / M_max)
    scr, M, b = cast(fig_t, PCM, Lx, d_max * 0.999, D=flame)
    rows = np.nonzero((scr.mean(-1) < 0.5).any(1))[0]; res5.append((Lx, d_max, (rows.max() - rows.min() + 1) / PXCM, b))
check(4, "filling the 90 cm screen with the 37.5 cm figure means magnifying 2.4 times, and the blur is then flame x (M - 1) whatever the lamp distance, so only a smaller flame sharpens it",
      all(abs(r[2] - 90) < 3 for r in res5) and abs(res5[0][3] - res5[1][3]) < 0.02 and abs(res5[0][3] - flame * (M_max - 1)) < 0.02,
      "; ".join(f"lamp {r[0]:.0f} cm, puppet {r[1]:.0f} cm off: shadow {r[2]:.1f} cm, penumbra {r[3] * 10:.1f} mm" for r in res5) + f" (1.5 cm flame x {M_max - 1:.1f} = {flame * (M_max - 1) * 10:.1f} mm)")

# ---------------- render: a scene on the screen, a two-joint arm moving, and plots ----------------
def arm_puppet(theta1, theta2):
    img = np.ones((260, 260, 3), np.float32); sh = (130, 130); l1, l2 = 70, 60
    e = (sh[0] + l1 * np.cos(theta1), sh[1] + l1 * np.sin(theta1)); h = (e[0] + l2 * np.cos(theta1 + theta2), e[1] + l2 * np.sin(theta1 + theta2))
    m = np.zeros((260, 260), np.uint8)
    cv2.line(m, (int(sh[0]), int(sh[1])), (int(e[0]), int(e[1])), 1, 16); cv2.line(m, (int(e[0]), int(e[1])), (int(h[0]), int(h[1])), 1, 12)
    cv2.circle(m, (int(h[0]), int(h[1])), 10, 1, -1); img[m > 0] = 0; return img
scene = np.ones((SH, SW, 3), np.float32)
s1, _, _ = cast(fig_t, PCM, L, 20, D=1.5, centre=(38, 47)); s2, _, _ = cast(fig_t[:, ::-1].copy(), PCM, L, 70, D=1.5, centre=(85, 42))
scene = s1 * s2
glow = np.exp(-(((np.arange(SW) - SW / 2) / (SW * 0.7)) ** 2))[None, :] * np.exp(-(((np.arange(SH) - SH / 2) / (SH * 0.9)) ** 2))[:, None]
warm = np.array([1.0, 0.86, 0.60], np.float32)
img = np.clip(scene * warm * (0.55 + 0.45 * glow[..., None]), 0, 1)
fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor="#1a1714")
ax = fig.add_axes([0.01, 0.30, 0.50, 0.64]); ax.imshow(img); ax.set_title("two figures on a 90 x 120 cm screen: near one crisp, far one big and soft", fontsize=8, color="w"); ax.axis("off")
for i, (t1, t2) in enumerate([(-0.6, -0.9), (0.2, -1.4), (0.9, -0.4)]):
    s, _, _ = cast(arm_puppet(t1, t2), PCM, L, 15, D=1.5)
    ax = fig.add_axes([0.53 + i * 0.15, 0.62, 0.14, 0.32]); ax.imshow(np.clip(s[SH // 2 - 160:SH // 2 + 160, SW // 2 - 160:SW // 2 + 160] * warm, 0, 1)); ax.set_title(f"arm on rods, frame {i + 1}", fontsize=7, color="w"); ax.axis("off")
ax = fig.add_axes([0.56, 0.12, 0.18, 0.36]); dd = np.linspace(0, 120, 100)
for Dl, col in ((1.5, "#f0c060"), (6.0, "#c06030")): ax.plot(dd, Dl * dd / (L - dd), color=col, label=f"lamp {Dl} cm")
ax.axhline(0.4, color="#444", ls=":", lw=1); ax.set_xlabel("puppet distance from screen (cm)", fontsize=7, color="w"); ax.set_ylabel("penumbra (cm)", fontsize=7, color="w")
ax.legend(fontsize=6); ax.tick_params(labelsize=6, colors="w"); ax.set_title("blur; dotted = 4 mm perforation", fontsize=8, color="w")
ax = fig.add_axes([0.80, 0.12, 0.18, 0.36]); ax.plot(dd, 37.5 * L / (L - dd), color="#f0c060"); ax.axhline(90, color="#444", ls=":", lw=1)
ax.set_xlabel("puppet distance from screen (cm)", fontsize=7, color="w"); ax.set_ylabel("shadow height (cm)", fontsize=7, color="w"); ax.tick_params(labelsize=6, colors="w")
ax.set_title("size; dotted = screen height", fontsize=8, color="w")
ax = fig.add_axes([0.06, 0.05, 0.40, 0.20]); ax.plot(np.arange(-60, 60) / PXCM, seg, color="#f0c060"); ax.set_xlabel("cm across an edge", fontsize=7, color="w")
ax.tick_params(labelsize=6, colors="w"); ax.set_title(f"edge through a 6 cm lamp, puppet 40 cm off: 10-90% {meas:.2f} cm", fontsize=8, color="w")
fig.savefig(args.out, facecolor=fig.get_facecolor()); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
el = time.time() - T0
check(5, "render is not blank and runs in reasonable time", float(pix.std()) > 15 and el < 300, f"pixel std {pix.std():.1f}, {el:.0f} s")
print(f"{NCHECK - len(FAILS)}/{NCHECK} checks passed")
sys.exit(1 if FAILS else 0)
