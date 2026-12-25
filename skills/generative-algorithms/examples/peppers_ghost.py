"""Pepper's ghost: a sheet of glass at 45 degrees reflects a hidden, lit room so a translucent figure seems to
stand on the stage, and dims in and out with the hidden room's lights.

From the Wikipedia article: glass, acrylic or film turned 45 degrees about its vertical axis reflects a
hidden area toward the audience; dark hidden room, nothing shows; brighten it and the reflection appears;
the figures look ghostly and translucent, seen among the actors though they are behind the glass; the hidden
room can be a mirror image of the set; a matte black hidden area makes only light objects reflect.
From the Fresnel equations article: about 4% reflectance at normal incidence (8% for both sides of a pane),
Brewster's angle about 56 degrees for glass, unpolarised reflectivity the average of s and p.

Our version (own code): standard Fresnel reflectances for s and p light, an incoherent two-surface pane, the
virtual image found by mirroring across the glass, and a front-view composite (1 - R) * stage + R * hidden,
with the hidden room flipped left to right by the mirror.

Run: python3 peppers_ghost.py --out peppers_ghost.png      (numpy + opencv + matplotlib, a few seconds)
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
ap.add_argument("--out", default="peppers_ghost.png")
args = ap.parse_args()

N1, N2 = 1.0, 1.5


def fresnel(theta, n1=N1, n2=N2):
    """Power reflectance and transmittance (Rs, Rp, Ts, Tp) at incidence angle theta (radians)."""
    ci = np.cos(theta)
    st = n1 / n2 * np.sin(theta)
    ct = np.sqrt(np.maximum(0.0, 1 - st ** 2))
    rs = (n1 * ci - n2 * ct) / (n1 * ci + n2 * ct)
    rp = (n1 * ct - n2 * ci) / (n1 * ct + n2 * ci)
    ts = 2 * n1 * ci / (n1 * ci + n2 * ct)
    tp = 2 * n1 * ci / (n1 * ct + n2 * ci)
    k = (n2 * ct) / (n1 * ci)
    return rs ** 2, rp ** 2, k * ts ** 2, k * tp ** 2


def pane(R):
    """Two surfaces, light bouncing incoherently between them, no absorption."""
    return R + (1 - R) ** 2 * R / (1 - R ** 2)

# [1] normal incidence
Rs0, Rp0, _, _ = fresnel(np.array(0.0))
check(1, "glass reflects about 4% head-on, about 8% for both sides", abs(Rs0 - 0.04) < 1e-9 and abs(pane(Rs0) - 0.077) < 0.002,
      f"one surface {Rs0:.4f}, pane {pane(Rs0):.4f} (= 2R/(1+R))")

# [2] Brewster
th = np.radians(np.linspace(0, 89.9, 8991))
Rs, Rp, Ts, Tp = fresnel(th)
ib = int(np.argmin(Rp))
check(2, "p light is not reflected at Brewster's angle, about 56 degrees", abs(np.degrees(th[ib]) - math.degrees(math.atan(N2 / N1))) < 0.02 and Rp[ib] < 1e-6,
      f"Rp smallest ({Rp[ib]:.1e}) at {np.degrees(th[ib]):.2f} degrees; atan(1.5) = {math.degrees(math.atan(1.5)):.2f}")

# [3] energy
check(3, "reflected plus transmitted light is all the light", max(np.abs(Rs + Ts - 1).max(), np.abs(Rp + Tp - 1).max()) < 1e-9,
      f"largest |R + T - 1| over 0..89.9 degrees: {max(np.abs(Rs + Ts - 1).max(), np.abs(Rp + Tp - 1).max()):.1e}")

# [4] at 45 degrees
r45s, r45p, _, _ = fresnel(np.radians(45.0))
R45 = 0.5 * (pane(r45s) + pane(r45p))
check(4, "at 45 degrees the pane sends back about 9% of unpolarised light", 0.08 < R45 < 0.10 and r45s > 10 * r45p,
      f"one surface Rs {r45s:.4f}, Rp {r45p:.4f}; pane unpolarised {R45:.4f} (s-polarised hidden lights: {pane(r45s):.4f})")

# [5] virtual image: mirror across the glass line, top view (x across, y away from the audience)
G0, GD = np.array([0.0, 4.0]), np.array([1.0, 1.0]) / math.sqrt(2)      # glass through (0, 4) at 45 degrees
NRM = np.array([GD[1], -GD[0]])
def mirror(p):
    return p - 2 * np.dot(p - G0, NRM) * NRM
hidden = np.array([2.5, 4.0])            # actor in the wing, to the right of the glass line
ghost = mirror(hidden)
viewer = np.array([0.0, -6.0])
# ray from viewer to the ghost meets the glass, then goes on to the actor
dv = ghost - viewer
t = np.dot(G0 - viewer, NRM) / np.dot(dv, NRM)
hit = viewer + t * dv
path = np.linalg.norm(hit - viewer) + np.linalg.norm(hidden - hit)
check(5, "the ghost stands at the actor's mirror image, behind the glass on the stage",
      abs(path - np.linalg.norm(ghost - viewer)) < 1e-9 and ghost[1] > G0[1] and abs(np.dot(hit - G0, NRM)) < 1e-12,
      f"actor at ({hidden[0]:.2f}, {hidden[1]:.2f}), ghost at ({ghost[0]:.2f}, {ghost[1]:.2f}); viewer to glass to actor {path:.4f} = "
      f"viewer to ghost {np.linalg.norm(ghost - viewer):.4f}")

# front-view composite
H, W = 260, 360
stage = np.full((H, W, 3), 0.18)
stage[200:, :] = (0.30, 0.22, 0.15)                         # floor
cv2.rectangle(stage, (40, 110), (110, 200), (0.45, 0.30, 0.20), -1)    # a chair-like prop
cv2.rectangle(stage, (250, 60), (320, 200), (0.25, 0.32, 0.45), -1)    # a cupboard
cv2.circle(stage, (285, 90), 6, (0.8, 0.7, 0.3), -1)


def hidden_room(mirrored_text=True):
    img = np.zeros((H, W, 3))
    cv2.ellipse(img, (180, 120), (40, 70), 0, 0, 360, (0.95, 0.95, 1.0), -1)   # a draped figure
    cv2.circle(img, (165, 95), 7, (0, 0, 0), -1); cv2.circle(img, (195, 95), 7, (0, 0, 0), -1)
    txt = np.zeros((H, W), np.uint8)
    cv2.putText(txt, "BOO", (120, 245), cv2.FONT_HERSHEY_DUPLEX, 1.6, 255, 4)
    if mirrored_text:
        txt = txt[:, ::-1]                                  # built mirror-image so it reads right on stage
    img[txt > 127] = (1.0, 0.85, 0.6)
    return img


def composite(level, mirrored_text=True):
    return (1 - R45) * stage + R45 * level * hidden_room(mirrored_text)[:, ::-1]

# [6] fade by lighting the hidden room
levels = np.linspace(0, 10, 11)
fig_mask = hidden_room()[:, ::-1].sum(2) > 0
contrast = [float((composite(l) - (1 - R45) * stage)[fig_mask].mean()) for l in levels]
slope, icpt = np.polyfit(levels, contrast, 1)
resid = np.max(np.abs(np.polyval([slope, icpt], levels) - contrast))
check(6, "the ghost fades in and out with the hidden room's light", contrast[0] == 0 and resid < 1e-9 and slope > 0,
      f"added light on the figure: 0 when dark, {contrast[5]:.3f} at level 5, {contrast[10]:.3f} at level 10 (straight line)")

# [7] matte black hides everything but the figure
dark = ~fig_mask
diff = np.abs(composite(8) - (1 - R45) * stage)[dark].max()
check(7, "a matte black hidden room adds nothing around the figure", diff == 0,
      f"largest change outside the figure: {diff}; stage dimmed by the glass to {1 - R45:.3f}")

# [8] mirror-image building
tm = np.zeros((H, W), np.uint8); cv2.putText(tm, "BOO", (120, 245), cv2.FONT_HERSHEY_DUPLEX, 1.6, 255, 4)
tm = tm > 127
def reads(img):
    seen = np.abs(img - (1 - R45) * stage).sum(2) > 0.05
    seen &= ~(hidden_room()[:, ::-1].sum(2) > 2.8)          # drop the white figure, keep the letters
    return (seen & tm).sum() / max(1, (seen | tm).sum())
r_ok, r_bad = reads(composite(8, True)), reads(composite(8, False))
check(8, "props built mirror-image read the right way round on stage", r_ok > 0.9 and r_bad < 0.5,
      f"overlap with 'BOO': {r_ok:.2f} when built mirrored, {r_bad:.2f} when built normally (seen backwards)")

# render
fig = plt.figure(figsize=(16, 9), facecolor="#f1eee8")
a = fig.add_axes([0.03, 0.52, 0.28, 0.42])
a.plot([-4, 4], [G0[1] - 4, G0[1] + 4], color="#5aa9e6", lw=3, label="glass at 45 degrees")
a.add_patch(plt.Rectangle((-4, 4), 8, 4, color="#e8dcc8", zorder=0)); a.text(-3.8, 7.4, "stage", fontsize=9)
a.add_patch(plt.Rectangle((1.2, 1.5), 3, 4.2, color="#333", zorder=0)); a.text(1.4, 1.7, "hidden room", color="w", fontsize=9)
a.plot(*hidden, "o", color="#f0c040", ms=10, label="lit actor"); a.plot(*ghost, "o", mfc="none", mec="#f0c040", ms=12, mew=2, label="ghost (virtual image)")
a.plot(*viewer, "s", color="#333", label="audience")
a.plot([viewer[0], hit[0], hidden[0]], [viewer[1], hit[1], hidden[1]], color="#c0392b", lw=1.5)
a.plot([hit[0], ghost[0]], [hit[1], ghost[1]], "--", color="#c0392b", lw=1)
a.set_xlim(-4.5, 4.5); a.set_ylim(-6.5, 8.5); a.set_aspect("equal"); a.legend(fontsize=8, loc="lower left"); a.set_title("top view", fontsize=10)
a.set_facecolor("#f1eee8")
a = fig.add_axes([0.04, 0.07, 0.27, 0.36])
a.plot(np.degrees(th), Rs, label="Rs"); a.plot(np.degrees(th), Rp, label="Rp"); a.plot(np.degrees(th), (Rs + Rp) / 2, label="unpolarised")
a.axvline(45, color="#999", ls=":"); a.axvline(np.degrees(th[ib]), color="#c0392b", ls="--", lw=1)
a.set_xlabel("angle of incidence (degrees)"); a.set_ylabel("reflectance, one surface"); a.set_ylim(0, 0.5); a.legend(fontsize=8)
a.set_facecolor("#f1eee8"); a.set_title("glass n = 1.5: 45 degree line and Brewster's angle", fontsize=10)
for i, l in enumerate((0, 3, 10)):
    a = fig.add_axes([0.35 + i * 0.215, 0.53, 0.2, 0.4]); a.imshow(np.clip(composite(l), 0, 1)); a.axis("off")
    a.set_title(f"audience view, hidden light x{l}", fontsize=10)
a = fig.add_axes([0.35, 0.08, 0.2, 0.38]); a.imshow(hidden_room()); a.axis("off"); a.set_title("hidden room (built mirrored)", fontsize=10)
a = fig.add_axes([0.565, 0.08, 0.2, 0.38]); a.imshow(np.clip(composite(10, False), 0, 1)); a.axis("off"); a.set_title("built normally: text reads backwards", fontsize=10)
a = fig.add_axes([0.8, 0.12, 0.17, 0.3]); a.plot(levels, contrast, "o-", color="#7a4b1f"); a.set_xlabel("hidden room light")
a.set_ylabel("added light on the figure"); a.set_facecolor("#f1eee8"); a.set_title("fade in by light", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
