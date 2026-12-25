"""Lenticular printing: interlace several pictures into strips behind a sheet of cylindrical lenses, so each
viewing angle shows a different picture (flip, animation, stereo 3D).

From the Wikipedia article: each image is sliced into strips and the strips are combined; the lenses are
aligned with the interlaces so light from each image goes in its own direction; a flip needs a large angle
change, animation a medium one, 3D a small one (each eye sees a different view); ghosting, double images,
misregistration (registration must be exact), phasing errors from imprecise cutting and banding from poor
calibration are the usual defects.

Our model (own code, paraxial 1D): a lenticule j of pitch p (print pixels) over print columns j*p .. j*p+p
focuses the print at depth f. Seen from angle a, it shows the print at x = centre_j - f*tan(a), averaged over
a spot of width s (the lens blur). Interlace: print column j*p + q holds frame N-1-floor(q*N/p) of picture
column j (the lens flips, so the leftmost strip is seen from the right).

Run: python3 lenticular.py --out lenticular.png      (numpy + opencv + matplotlib, a few seconds)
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
ap.add_argument("--out", default="lenticular.png")
args = ap.parse_args()

H, L, P = 120, 120, 12          # picture height, lenticules (picture columns), print pixels per lenticule
F = 18.0                         # lens focal depth in print pixels
CONE = 2 * math.degrees(math.atan(P / (2 * F)))   # one lobe of viewing angles


def cube_views(n, spread=30.0):
    """n views of a wireframe cube from camera angles spread over -spread/2 .. spread/2 degrees."""
    V = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
    E = [(a, b) for a in range(8) for b in range(a + 1, 8) if np.sum(V[a] != V[b]) == 1]
    out = []
    for i in range(n):
        t = math.radians(-spread / 2 + spread * i / max(1, n - 1) + 30)
        R = np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]])
        T = np.array([[1, 0, 0], [0, math.cos(0.45), -math.sin(0.45)], [0, math.sin(0.45), math.cos(0.45)]])
        Q = V @ R.T @ T.T
        img = np.full((H, L), 235, np.uint8)
        pts = [(int(L / 2 + 30 * q[0]), int(H / 2 - 30 * q[1])) for q in Q]
        for a, b in E:
            cv2.line(img, pts[a], pts[b], 30, 2, cv2.LINE_AA)
        out.append(img.astype(float))
    return out


def word(txt):
    img = np.full((H, L), 235, np.uint8)
    (w, h), _ = cv2.getTextSize(txt, cv2.FONT_HERSHEY_DUPLEX, 1.6, 4)
    cv2.putText(img, txt, ((L - w) // 2, (H + h) // 2), cv2.FONT_HERSHEY_DUPLEX, 1.6, 30, 4, cv2.LINE_AA)
    return img.astype(float)


def interlace(frames, p=P):
    N = len(frames)
    pr = np.zeros((H, L * p))
    for q in range(p):
        pr[:, q::p] = frames[N - 1 - (q * N) // p]
    return pr


def view(pr, ang, spot=0.0, shift=0.0, lens_pitch=P, sub=9):
    """What each lenticule shows from angle ang (degrees). shift moves the print under the lenses."""
    xs = (np.arange(L) + 0.5) * lens_pitch - F * math.tan(math.radians(ang)) - shift
    acc = np.zeros((H, L))
    offs = np.linspace(-spot / 2, spot / 2, sub) if spot > 0 else [0.0]
    for o in offs:
        idx = np.clip(np.floor(xs + o).astype(int), 0, pr.shape[1] - 1)
        acc += pr[:, idx]
    return acc / len(offs)


def zone_angle(N, k):
    """Centre angle of the zone showing frame k (q at the centre of strip N-1-k)."""
    q = (N - 1 - k + 0.5) * P / N
    return math.degrees(math.atan((P / 2 - q) / F))

N = 12
frames = cube_views(N)
pr = interlace(frames)

# [1] interlace bookkeeping
cnt = [(np.isclose(pr[:, :P], frames[k][:, :1]).all(0)).sum() for k in range(N)]
check(1, "each frame gets p/N columns under every lenticule", pr.shape == (H, L * P) and all(c >= P // N for c in cnt),
      f"print {pr.shape[1]} px wide for {L} lenticules; columns per frame under lenticule 0: {sorted(set(cnt))} (p/N = {P // N})")

# [2] perfect registration: each zone shows its frame exactly
errs = [np.abs(view(pr, zone_angle(N, k)) - frames[k]).max() for k in range(N)]
check(2, "with exact registration each angle shows one whole frame", max(errs) == 0,
      f"largest pixel error over {N} zone centres: {max(errs):.0f}")

# [3, 4] zones in order, zone width = cone / N
angs = np.linspace(-CONE / 2 + 0.01, CONE / 2 - 0.01, 600)
def seen_frame(img, fr):
    return int(np.argmin([np.abs(img - f).mean() for f in fr]))
seq = [seen_frame(view(pr, a), frames) for a in angs]
steps = np.diff(seq)
check(3, "turning the print steps through the frames in order", set(steps.tolist()) <= {0, 1} and seq[0] == 0 and seq[-1] == N - 1,
      f"frames seen from {angs[0]:.1f} to {angs[-1]:.1f} degrees: {seq[0]} .. {seq[-1]}, steps {sorted(set(steps.tolist()))}")
widths = [math.degrees(math.atan((P / 2 - (N - 1 - k) * P / N) / F)) - math.degrees(math.atan((P / 2 - (N - k) * P / N) / F)) for k in range(N)]
meas = np.bincount(seq, minlength=N) * (angs[1] - angs[0])
check(4, "each frame owns its slice of the viewing cone", np.max(np.abs(meas[1:-1] - np.array(widths[1:-1]))) < 0.3,
      f"cone {CONE:.1f} degrees; zone widths measured {meas[1:-1].min():.2f}..{meas[1:-1].max():.2f}, "
      f"predicted {min(widths[1:-1]):.2f}..{max(widths[1:-1]):.2f} (wider at the centre, by the tangent)")

# [5] crosstalk / ghosting from the lens spot: more frames ghost more at the same spot
def ghost(frs, spot):
    prr = interlace(frs)
    n = len(frs)
    g = []
    for k in range(n):
        v = view(prr, zone_angle(n, k), spot)
        others = [f for i, f in enumerate(frs) if i != k]
        g.append(np.abs(v - frs[k]).mean() / max(1e-9, np.mean([np.abs(o - frs[k]).mean() for o in others])))
    return float(np.mean(g))
flip = [word("YES"), word("NO")]
g_flip, g_anim = ghost(flip, 2.0), ghost(frames, 2.0)
check(5, "a 2 px lens spot ghosts a 12-frame animation, not a 2-frame flip", g_flip < 0.01 and g_anim > 0.2,
      f"ghost level {g_flip:.3f} for the flip (6 px strips), {g_anim:.3f} for 12 frames (1 px strips)")

# [6] phasing: a print shifted by one strip shows the neighbouring frame
k0 = 5
v_shift = view(pr, zone_angle(N, k0), shift=P / N)
check(6, "print shifted by one strip width shows the neighbouring frame", seen_frame(v_shift, frames) in (k0 - 1, k0 + 1),
      f"zone of frame {k0} now shows frame {seen_frame(v_shift, frames)}")

# [7] banding: lens pitch 1% off makes the frame change across the print
def frames_across(img):
    out = []
    for c0 in range(0, L, 20):
        sl = slice(c0, c0 + 20)
        out.append(int(np.argmin([np.abs(img[:, sl] - f[:, sl]).mean() for f in frames])))
    return out
band_ok = frames_across(view(pr, zone_angle(N, k0)))
band_bad = frames_across(view(pr, zone_angle(N, k0), lens_pitch=P * 1.01))
check(7, "lens pitch 1% off gives banding across the print", len(set(band_ok)) == 1 and len(set(band_bad)) >= 4,
      f"frames seen in six bands: matched pitch {band_ok}, 1% off {band_bad}")

# [8] stereo: the two eyes fall in different zones for the animation, the same zone for the flip
eye_d, dist = 65.0, 400.0            # mm between eyes and viewing distance
dang = math.degrees(2 * math.atan(eye_d / 2 / dist))
zone_w = CONE / N
pairs_anim = sum(seen_frame(view(pr, a - dang / 2), frames) != seen_frame(view(pr, a + dang / 2), frames)
                 for a in np.linspace(-CONE / 2 + dang, CONE / 2 - dang, 40))
prf = interlace(flip)
pairs_flip = sum(seen_frame(view(prf, a - dang / 2), flip) != seen_frame(view(prf, a + dang / 2), flip)
                 for a in np.linspace(-CONE / 2 + dang, CONE / 2 - dang, 40))
pred_flip = dang / (CONE - 2 * dang)      # the eyes straddle the flip's one boundary only when |a| < dang/2
check(8, "eyes 65 mm apart at 40 cm always see different frames of 12; a flip splits only near its boundary",
      pairs_anim == 40 and abs(pairs_flip / 40 - pred_flip) < 0.1,
      f"eyes {dang:.1f} degrees apart, frame zones {zone_w:.1f} degrees: different frames in {pairs_anim}/40 positions "
      f"for 12 frames; flip {pairs_flip}/40, predicted {pred_flip:.2f} of positions")

# render
fig = plt.figure(figsize=(16, 9), facecolor="#f2f0ea")
a = fig.add_axes([0.02, 0.55, 0.3, 0.38]); a.imshow(pr[:, :L * P // 3], cmap="gray", aspect="auto", vmin=0, vmax=255)
a.set_title("interlaced print (left third): 12 strips under each lens", fontsize=10); a.axis("off")
a = fig.add_axes([0.02, 0.08, 0.3, 0.38]); a.imshow(pr[40:80, 300:420], cmap="gray", interpolation="nearest", vmin=0, vmax=255)
for x in range(0, 120, P):
    a.axvline(x - 0.5, color="#d9822b", lw=1)
a.set_title("close-up, lens borders in orange", fontsize=10); a.axis("off")
for i, k in enumerate((0, 3, 6, 9, 11)):
    a = fig.add_axes([0.35 + i * 0.125, 0.6, 0.115, 0.3])
    a.imshow(view(pr, zone_angle(N, k)), cmap="gray", vmin=0, vmax=255); a.axis("off")
    a.set_title(f"seen at {zone_angle(N, k):+.1f} deg", fontsize=9)
for i, (img, t) in enumerate(((view(prf, zone_angle(2, 0)), "flip at -side"), (view(prf, zone_angle(2, 1)), "flip at +side"),
                               (view(pr, zone_angle(N, k0), 2.0), "2 px spot: ghosting"),
                               (view(pr, zone_angle(N, k0), lens_pitch=P * 1.01), "pitch 1% off: banding"))):
    a = fig.add_axes([0.35 + i * 0.155, 0.12, 0.14, 0.36]); a.imshow(img, cmap="gray", vmin=0, vmax=255); a.axis("off")
    a.set_title(t, fontsize=9)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
