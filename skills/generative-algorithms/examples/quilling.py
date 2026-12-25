"""Paper quilling: roll a paper strip into tight and loose coils, pinch teardrops and eyes, glue a heart.

Quilling rolls narrow paper strips (1/8 inch, 3 mm, is the standard width; 5 mm the most used) around a
slotted tool, shapes them and glues them. A loose coil is rolled, allowed to relax off the tool and glued at
the end; a teardrop is a loose coil pinched sharply at one point; two teardrops side by side make a heart.

Our model (own code; the numbers marked "assumed" are ours, not from the sources):
- a strip seen from above is a curve; its length L is fixed because paper does not stretch;
- tight coil: an Archimedean spiral r = r0 + t theta / (2 pi) with pitch equal to the paper thickness t, so
  its outer radius is sqrt(r0^2 + L t / pi);
- loose coil: the same strip relaxed to an outer radius R; an Archimedean spiral with core rc that keeps L
  has theta_max = 2 L / (rc + R) and pitch 2 pi (R - rc) / theta_max;
- pinching: each point's radius is scaled by 1 + (f(phi) - 1) (r / R)^q, so the outer turn takes the full
  shape f and the inner turns follow less; f has a corner (a cusp in slope) where the paper is pinched. The
  piece is then scaled so its outer turn keeps the loose coil's outer length.

Run: python3 quilling.py --out quilling.png      (numpy + matplotlib, about 3 s)
"""
import argparse, math, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path

T0 = time.time()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        FAILS.append(k)

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="quilling.png")
args = ap.parse_args()

L = 300.0        # strip length, mm (about 12 inches)
t = 0.10         # paper thickness, mm (assumed)
r0 = 0.5         # slot of the tool, mm (assumed)
R = 7.0          # loose coil outer radius after relaxing, mm (assumed)
rc = 0.9         # loose coil core radius, mm (assumed)
DTH = 0.01


def arclen(xy):
    return float(np.hypot(*np.diff(xy, axis=0).T).sum())


def spiral(core, pitch, theta_max):
    th = np.arange(0, theta_max + DTH, DTH)
    r = core + pitch * th / (2 * np.pi)
    return th, r


def to_xy(th, r, rot=0.0):
    return np.stack([r * np.cos(th + rot), r * np.sin(th + rot)], 1)


def gaps_along_rays(th, r, n_rays=72):
    """Distances between neighbouring turns along rays from the centre (needs r to grow with theta)."""
    out = []
    for k in range(n_rays):
        a = 2 * np.pi * k / n_rays
        rs = np.interp(np.arange(a, th[-1], 2 * np.pi), th, r)
        out.append(np.diff(rs))
    return np.concatenate([g for g in out if len(g)])


# tight coil
R_tight = math.sqrt(r0 ** 2 + L * t / math.pi)
th_t_max = 2 * math.pi * (R_tight - r0) / t
th_t, r_t = spiral(r0, t, th_t_max)
tight = to_xy(th_t, r_t)
check(1, "tight coil size follows from strip length and thickness", abs(arclen(tight) - L) / L < 0.005,
      f"a {L:g} mm strip of {t} mm paper rolls to an outer radius of {R_tight:.2f} mm in "
      f"{th_t_max / 2 / math.pi:.1f} turns; the drawn spiral is {arclen(tight):.1f} mm long")

# loose coil
th_l_max = 2 * L / (rc + R)
pitch_l = 2 * math.pi * (R - rc) / th_l_max
th_l, r_l = spiral(rc, pitch_l, th_l_max)
loose = to_xy(th_l, r_l)
check(2, "the relaxed coil keeps the strip's length", abs(arclen(loose) - L) / L < 0.005 and abs(r_l[-1] - R) < 0.01,
      f"loose coil of outer radius {R:g} mm: {th_l_max / 2 / math.pi:.1f} turns, pitch {pitch_l:.3f} mm, "
      f"length {arclen(loose):.1f} mm")

g_t, g_l = gaps_along_rays(th_t, r_t), gaps_along_rays(th_l, r_l)
check(3, "relaxing opens the turns", g_t.min() >= t - 1e-9 and g_l.min() > 3 * t,
      f"gap between turns {g_t.min():.3f} mm tight (the paper thickness), {g_l.min():.3f} to {g_l.max():.3f} mm loose")


def pinch_f(phi, tips, a, w, squeeze):
    """Radial factor with a corner at each tip angle; squeeze pulls in the sides between tips."""
    f = np.ones_like(phi)
    for tip in tips:
        d = np.abs((phi - tip + np.pi) % (2 * np.pi) - np.pi)
        f += a * np.clip(1 - d / w, 0, None) ** 2
    if squeeze:
        s = np.min([np.abs((phi - tip + np.pi) % (2 * np.pi) - np.pi) for tip in tips], axis=0)
        f -= squeeze * np.sin(np.clip(s, 0, np.pi / 2)) ** 2
    return f


def shaped(tips, a=0.7, w=1.2, squeeze=0.0, q=1.5):
    phi = th_l % (2 * np.pi)
    f = pinch_f(phi, tips, a, w, squeeze)
    r2 = r_l * (1 + (f - 1) * (r_l / R) ** q)
    xy = to_xy(th_l, r2)
    outer_n = int(2 * np.pi / DTH)
    scale = (2 * np.pi * R) / arclen(xy[-outer_n:])
    return th_l, r2 * scale, xy * scale


def tip_angle(xy, tip):
    """Angle of the outer turn at a tip, between chords to points 0.25 rad either side."""
    outer = xy[-int(2 * np.pi / DTH) - 1:]
    ang = np.arctan2(outer[:, 1], outer[:, 0])
    def at(a):
        i = np.argmin(np.abs((ang - a + np.pi) % (2 * np.pi) - np.pi))
        return outer[i]
    p0, pa, pb = at(tip), at(tip - 0.25), at(tip + 0.25)
    u, v = pa - p0, pb - p0
    return math.degrees(math.acos(np.dot(u, v) / np.linalg.norm(u) / np.linalg.norm(v)))


def no_crossing(th, r):
    return gaps_along_rays(th, r).min() > 0


thd, rd, tear = shaped([0.0])
thm, rm, eye = shaped([0.0, np.pi], a=0.55, w=1.1, squeeze=0.3)
circle_tip = tip_angle(loose, 0.0)
ta = tip_angle(tear, 0.0)
ea, eb = tip_angle(eye, 0.0), tip_angle(eye, np.pi)
check(4, "pinching makes points", ta < 110 and ea < 110 and eb < 110 and circle_tip > 160,
      f"outer turn angle at the pinch: teardrop {ta:.0f} degrees, eye {ea:.0f} and {eb:.0f}, unpinched coil {circle_tip:.0f}")

check(5, "no turn crosses another", all(no_crossing(a_, b_) for a_, b_ in ((th_t, r_t), (th_l, r_l), (thd, rd), (thm, rm))),
      "every gap between neighbouring turns, along 72 rays, stays positive for the tight, loose, teardrop and eye coils")


def area(poly):
    x, y = poly[:, 0], poly[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1)))

n_out = int(2 * np.pi / DTH)
def roundness(xy):
    """Isoperimetric quotient 4 pi A / P^2 of the outer turn closed by a chord: 1 for a circle."""
    p = xy[-n_out:]
    return 4 * np.pi * area(p) / arclen(np.vstack([p, p[:1]])) ** 2
A_c, A_t, A_e = area(loose[-n_out:]), area(tear[-n_out:]), area(eye[-n_out:])
Q_c, Q_t, Q_e = roundness(loose), roundness(tear), roundness(eye)
lt, le = arclen(tear), arclen(eye)
check(6, "for its outline length the round coil holds most", Q_c > Q_t > Q_e
      and abs(lt - L) / L < 0.08 and abs(le - L) / L < 0.08,
      f"roundness 4 pi A / P^2 of the outer turn {Q_c:.3f} round, {Q_t:.3f} teardrop, {Q_e:.3f} eye; strip length "
      f"{lt:.0f} and {le:.0f} mm against {L:g} (inner turns follow the pinch less)")


def place(xy, rot, dx, dy, mirror=False):
    c, s = math.cos(rot), math.sin(rot)
    p = xy @ np.array([[c, -s], [s, c]]).T          # turn counter-clockwise by rot
    if mirror:
        p = p * [-1, 1]
    return p + [dx, dy]

# heart: two teardrops, tips down, side by side
half = place(tear, -np.pi / 2 - 0.55, 0, 0)    # tip points down and in
shift = -half[:, 0].min() + 0.05     # left edge of the right teardrop just right of the axis
right = half + [shift, 0]
left = right * [-1, 1]
d = np.min(np.hypot(*(right[-n_out:, None, :] - left[None, -n_out:, :]).transpose(2, 0, 1)))
inside_ = Path(left[-n_out:]).contains_points(right[-n_out:]).sum() + Path(right[-n_out:]).contains_points(left[-n_out:]).sum()
check(7, "two teardrops make a heart that touches without overlap", d < 0.3 and inside_ == 0,
      f"the two outer turns come within {d:.2f} mm of each other and neither has a point inside the other")

# a flower for the render: eye petals, tight coil centre, teardrop leaves
fig = plt.figure(figsize=(16, 9), facecolor="#f3efe6")
PAPER = ["#d1495b", "#edae49", "#00798c", "#30638e", "#8a5a83", "#5c946e"]

def draw(ax, xy, col, lw=1.4):
    ax.plot(xy[:, 0], xy[:, 1], color=col, lw=lw, solid_capstyle="round")

ax = fig.add_axes([0.33, 0.06, 0.36, 0.88]); ax.set_aspect("equal"); ax.axis("off")
for k in range(8):
    ang = 2 * np.pi * k / 8
    p = place(eye * 0.62, ang, 0, 0) + 12.5 * np.array([math.cos(ang), math.sin(ang)])
    draw(ax, p, PAPER[k % 2], 1.0)
draw(ax, tight * 1.6, PAPER[2], 0.45)
for k in range(8):
    ang = 2 * np.pi * (k + 0.5) / 8
    p = place(tear * 0.5, ang + np.pi, 0, 0) + 18.5 * np.array([math.cos(ang), math.sin(ang)])
    draw(ax, p, PAPER[5], 0.9)
ax.set_xlim(-25, 25); ax.set_ylim(-25, 25)
ax.set_title("eight eyes, a tight centre, eight teardrops", fontsize=12)

panels = [(tight * 2.5, "tight coil (drawn x2.5)", PAPER[2]), (loose, "loose coil", PAPER[3]),
          (tear, f"teardrop: tip {ta:.0f}°", PAPER[0]), (eye, f"eye: tips {ea:.0f}°/{eb:.0f}°", PAPER[1])]
for k, (xy, title, col) in enumerate(panels):
    ax = fig.add_axes([0.02 + (k % 2) * 0.155, 0.52 - (k // 2) * 0.44, 0.14, 0.38]); ax.set_aspect("equal"); ax.axis("off")
    draw(ax, xy, col, 0.45 if k == 0 else 0.9); ax.set_xlim(-11, 11); ax.set_ylim(-11, 11); ax.set_title(title, fontsize=10)
ax = fig.add_axes([0.72, 0.5, 0.26, 0.42]); ax.set_aspect("equal"); ax.axis("off")
draw(ax, left, PAPER[0], 0.9); draw(ax, right, PAPER[0], 0.9); ax.set_title("heart: two teardrops", fontsize=10)
ax = fig.add_axes([0.75, 0.1, 0.22, 0.3])
ax.bar(["round", "teardrop", "eye"], [Q_c, Q_t, Q_e], color=[PAPER[3], PAPER[0], PAPER[1]])
ax.set_ylim(0.6, 1.0); ax.set_ylabel("roundness 4πA / P²"); ax.set_facecolor("#f3efe6")
ax.set_title(f"outer turn, same length {2 * math.pi * R:.1f} mm", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(8, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(9, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{9 - len(FAILS)}/9 checks passed")
sys.exit(1 if FAILS else 0)
