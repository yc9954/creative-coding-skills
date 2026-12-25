"""Phenakistiscope: an animation disc with a ring of pictures and evenly spaced slits, spun and viewed through
the slits in a mirror (Plateau 1833, Stampfer's stroboscopic discs).

From the Wikipedia article: if the disc spins fast enough the eye fuses the alternating views; with as many
slits as pictures the figures move in place, with more pictures than slits they drift the same way as the
spin, with fewer pictures than slits the other way; thinner slits give a sharper but darker image.

Our model (own code): pictures k = 0..P-1 sit at angles 90 - 360k/P degrees, so the next frame follows behind
in the spin direction. The disc turns counter-clockwise; each slit passing the eye is one view, a turn of
360/S degrees. We rasterise the disc, rotate it for each view, read which frame sits at the viewing spot
(each frame carries an anchor dot whose colour encodes its index), and measure drift and loop length. Slit
blur is modelled as the average of the disc over the rotation while the slit is open (direct view, the
mirror's parallax and the known slimming of the figures are not modelled).

Run: python3 phenakistiscope.py --out phenakistiscope.png      (numpy + opencv + matplotlib, a few seconds)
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
ap.add_argument("--out", default="phenakistiscope.png")
args = ap.parse_args()

SZ = 720
C = SZ / 2
R_PIC = 250          # radius of the picture ring centre
R_ANC = 330          # anchor dots
R_SLIT = 345


def frame_art(k, P):
    """Picture k of a bounce: a ball that rises, falls and squashes while it drifts right, in a local box."""
    box = np.zeros((150, 110, 3), np.uint8)
    ph = k / P
    h = abs(math.sin(math.pi * ph))                      # 0 at contact, 1 at top
    y = int(125 - 95 * h)
    squash = 1.0 + 0.6 * max(0.0, 0.25 - h) * 4
    ax_x, ax_y = int(18 * squash), int(18 / squash)
    cv2.line(box, (8, 145), (102, 145), (90, 90, 90), 3)
    x = int(32 + 46 * ph)                               # rolls left to right, so rise and fall differ
    cv2.ellipse(box, (x, y), (ax_x, ax_y), 0, 0, 360, (40, 120, 230), -1)
    cv2.ellipse(box, (x, y), (ax_x, ax_y), 0, 0, 360, (40, 40, 40), 2)
    return box


def make_disc(P, S, slit_deg=2.0):
    disc = np.full((SZ, SZ, 3), 245, np.uint8)
    cv2.circle(disc, (int(C), int(C)), int(C) - 2, (190, 214, 225), -1)
    for k in range(P):
        art = frame_art(k, P)
        ang = 90 - 360 * k / P
        tmp = np.zeros_like(disc)
        x0, y0 = int(C - 55), int(C - R_PIC - 75)
        tmp[y0:y0 + 150, x0:x0 + 110] = art
        M = cv2.getRotationMatrix2D((C, C), ang - 90, 1.0)    # opencv: positive angle = counter-clockwise
        tmp = cv2.warpAffine(tmp, M, (SZ, SZ), flags=cv2.INTER_NEAREST)
        m = tmp.any(2)
        disc[m] = tmp[m]
        a = math.radians(ang)
        cv2.circle(disc, (int(round(C + R_ANC * math.cos(a))), int(round(C - R_ANC * math.sin(a)))), 6,
                   (0, 0, 20 + 10 * k), -1)
    slit = np.zeros((SZ, SZ), bool)
    yy, xx = np.mgrid[0:SZ, 0:SZ]
    th = (np.degrees(np.arctan2(C - yy, xx - C))) % 360
    rr = np.hypot(xx - C, yy - C)
    for s in range(S):
        sa = (90 + 360 * s / S) % 360
        d = np.abs((th - sa + 180) % 360 - 180)
        slit |= (d < slit_deg / 2) & (rr > R_SLIT - 12) & (rr < R_SLIT + 12)
    disc[slit] = (20, 20, 20)
    return disc, slit, th, rr


def rotate(img, deg, interp=cv2.INTER_NEAREST):
    M = cv2.getRotationMatrix2D((C, C), deg, 1.0)
    return cv2.warpAffine(img, M, (SZ, SZ), flags=interp, borderValue=(245, 245, 245))


def anchors(img):
    m = (img[..., 0] == 0) & (img[..., 1] == 0) & (img[..., 2] >= 15)
    n, lab, stats, cen = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    out = []
    for i in range(1, n):
        x, y = cen[i]
        k = int(round((np.median(img[lab == i][:, 2]) - 20) / 10))
        out.append((k, math.degrees(math.atan2(C - y, x - C)) % 360))
    return out


def view_sequence(P, S, views):
    disc, _, _, _ = make_disc(P, S)
    seq = []
    for j in range(views):
        img = rotate(disc, j * 360 / S)
        an = anchors(img)
        k, a = min(an, key=lambda t: abs((t[1] - 90 + 180) % 360 - 180))
        seq.append((k, (a - 90 + 180) % 360 - 180))
    return seq

P = 12
# [1] layout: anchors equally spaced
disc12, slit12, th, rr = make_disc(P, P)
an = sorted(anchors(disc12))
gaps = [((an[i][1] - an[(i + 1) % P][1]) % 360) for i in range(P)]
check(1, "pictures are equally spaced, next frame behind in the spin direction",
      len(an) == P and max(abs(g - 360 / P) for g in gaps) < 0.6,
      f"{len(an)} anchors, gaps {min(gaps):.2f} to {max(gaps):.2f} degrees (ideal {360 / P:.1f})")

# [2, 3] as many slits as pictures: figure stays in place and steps one frame per slit
seq = view_sequence(P, P, 2 * P + 1)
dk = [(seq[j + 1][0] - seq[j][0]) % P for j in range(len(seq) - 1)]
offs = [o for _, o in seq]
check(2, "equal counts: one frame per slit, figure in place", all(d == 1 for d in dk) and max(map(abs, offs)) < 0.6,
      f"frame steps {sorted(set(dk))}, offset from the viewing spot at most {max(map(abs, offs)):.2f} degrees")
first_back = next(j for j in range(1, len(seq)) if seq[j][0] == seq[0][0])
check(3, "the loop closes after P views", first_back == P, f"frame {seq[0][0]} comes back after {first_back} views (P = {P})")

# [4, 5] drift: more pictures than slits drifts with the spin, fewer drifts against it
def drift(P_, S_):
    s = view_sequence(P_, S_, 4)
    return np.mean(np.diff([o for _, o in s])), 360 / S_ - 360 / P_
d_more, pred_more = drift(13, 12)
d_less, pred_less = drift(11, 12)
check(4, "13 pictures, 12 slits: drift the same way as the spin", d_more > 0 and abs(d_more - pred_more) < 0.4,
      f"{d_more:+.2f} degrees per view (counter-clockwise spin is +), predicted 360/S - 360/P = {pred_more:+.2f}")
check(5, "11 pictures, 12 slits: drift against the spin", d_less < 0 and abs(d_less - pred_less) < 0.4,
      f"{d_less:+.2f} degrees per view, predicted {pred_less:+.2f}")

# [6] the perceived frames are the animation in order (image content, not just anchors)
def crop(img):
    return img[int(C - R_PIC - 75):int(C - R_PIC + 75), int(C - 55):int(C + 55)].astype(float)
temps = [(frame_art(k, P) == (40, 120, 230)).all(2) for k in range(P)]      # ball pixels of each drawing
views = [crop(rotate(disc12, j * 360 / P)) for j in range(P)]
seen = [(np.abs(v - (40, 120, 230)).sum(2) < 1) for v in views]
best = [int(np.argmax([(s & t).sum() / max(1, (s | t).sum()) for t in temps])) for s in seen]
check(6, "what the eye sees through the slits is frame 0, 1, 2, ... in order", best == list(range(P)),
      f"best-matching frame per view: {best}")

# [7] brightness = fraction of the rim that is open
ring = (rr > R_SLIT - 12) & (rr < R_SLIT + 12)
for w in (2.0, 6.0):
    _, sl, _, _ = make_disc(P, P, w)
    duty = sl[ring].mean()
    if w == 2.0:
        duty2 = duty
pred2, pred6 = P * 2.0 / 360, P * 6.0 / 360
check(7, "light through the slits grows with slit width", abs(duty2 - pred2) < 0.02 and abs(duty - pred6) < 0.03,
      f"open rim {duty2:.3f} for 2 degree slits (S*w/360 = {pred2:.3f}), {duty:.3f} for 6 degrees ({pred6:.3f})")

# [8] blur: average the disc over the rotation while a slit is open
def edge_width(w):
    acc = np.zeros((SZ, SZ, 3))
    n = 25
    for i in range(n):
        acc += rotate(disc12, (i / (n - 1) - 0.5) * w, cv2.INTER_LINEAR)
    acc /= n
    # tangential profile through the anchor dot of frame 0 at the top
    row = acc[int(C - R_ANC), :, 2]
    base, lo = row[int(C) - 40], row.min()
    inside = np.where(row < base - 0.5 * (base - lo))[0]
    return acc, inside.max() - inside.min() + 1
blur2, wd2 = edge_width(2.0)
blur10, wd10 = edge_width(10.0)
arc2, arc10 = math.radians(2.0) * R_ANC, math.radians(10.0) * R_ANC
check(8, "wider slits smear the picture by the turn during the opening", wd10 > wd2 + 0.6 * (arc10 - arc2),
      f"anchor dot (12 px) seen {wd2} px wide with 2 degree slits, {wd10} px with 10 degrees "
      f"(arc turned: {arc2:.0f} vs {arc10:.0f} px)")

# render
fig = plt.figure(figsize=(16, 9), facecolor="#f3efe6")
a = fig.add_axes([0.01, 0.06, 0.42, 0.88]); a.imshow(disc12[..., ::-1]); a.axis("off")
a.set_title(f"disc: {P} pictures, {P} slits (anchor dots encode the frame)", fontsize=11)
for j in range(P):
    a = fig.add_axes([0.45 + (j % 6) * 0.075, 0.6 - (j // 6) * 0.2, 0.07, 0.17])
    a.imshow(views[j].astype(np.uint8)[..., ::-1]); a.axis("off"); a.set_title(f"view {j}", fontsize=8)
a = fig.add_axes([0.47, 0.08, 0.22, 0.24])
for P_, col in ((13, "#2a6f97"), (12, "#333"), (11, "#b5442b")):
    s = view_sequence(P_, 12, 6)
    a.plot([o for _, o in s], marker="o", color=col, label=f"{P_} pictures, 12 slits")
a.set_xlabel("view"); a.set_ylabel("drift (degrees, + = with spin)"); a.legend(fontsize=8); a.set_facecolor("#f3efe6")
a = fig.add_axes([0.74, 0.06, 0.24, 0.3]); a.imshow(np.clip(blur10, 0, 255).astype(np.uint8)[int(C - 360):int(C - 150), int(C - 120):int(C + 120)][..., ::-1])
a.axis("off"); a.set_title("10 degree slits: smeared during the opening", fontsize=9)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
