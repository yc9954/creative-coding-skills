"""Sundial dial faces by ray casting: cast the style's shadow for real sun directions and read off the hour lines.

From the Wikipedia article on sundials: the style's angle from horizontal equals the latitude and the style must be
parallel to Earth's axis to be right all year; on a horizontal dial the 3 pm line is at arctan(sin L), on a vertical
south-facing dial at arctan(cos L); equatorial dial hour lines are 15 degrees apart; in polar dials the dial plane
is parallel to the style; the tip of a nodus traces a conic such as a hyperbola; the equation of time correction is
up to about 16 min 33 s, and longitude within a time zone shifts the dial by 4 minutes per degree.

Our version (own code): sun direction from hour angle H and declination d in local east/north/up coordinates, the
style along the celestial pole direction, and every shadow found by projecting along the sun ray onto the dial plane.
The hour lines come from the shadows, and we compare them with tan(a) = sin(L) tan(15 t) and its relatives.

Run: python3 sundial.py --out sundial.png      (numpy + matplotlib, a few seconds)
"""
import argparse, sys, time
import numpy as np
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
ap.add_argument("--out", default="sundial.png")
args = ap.parse_args()

LAT = np.radians(37.57)                                        # Seoul
OBL = np.radians(23.44)

def sun(H, d, lat=LAT):
    """Unit vector toward the sun in (east, north, up) for hour angle H (0 at noon, + afternoon) and declination d."""
    e = -np.cos(d) * np.sin(H)
    n = np.cos(lat) * np.sin(d) - np.sin(lat) * np.cos(d) * np.cos(H)
    u = np.sin(lat) * np.sin(d) + np.cos(lat) * np.cos(d) * np.cos(H)
    return np.array([e, n, u])
def pole(lat=LAT):
    return np.array([0.0, np.cos(lat), np.sin(lat)])           # north celestial pole: the style direction
def shadow(P, s, n_plane, p0=np.zeros(3)):
    """Project point P along the sun ray onto the plane through p0 with normal n_plane."""
    t = (P - p0) @ n_plane / (s @ n_plane)
    return P - t * s

def hour_angle_on(plane_n, up_dir, ref_dir, style, H, d, lat=LAT):
    """Angle of the style's shadow line on a plane, measured from ref_dir toward up_dir x ... (signed)."""
    s = sun(H, d, lat)
    a = shadow(np.zeros(3), s, plane_n); b = shadow(style * 3, s, plane_n)
    v = b - a
    x = v @ ref_dir; y = v @ np.cross(plane_n, ref_dir)
    return np.degrees(np.arctan2(y, x))

HOURS = np.arange(-5, 6)                                       # 7 am .. 5 pm
Hs = np.radians(15 * HOURS)

# [1] with the style parallel to Earth's axis the hour lines do not depend on the date
E, N, U = np.eye(3)
def horiz_angles(d, lat=LAT):
    return np.array([hour_angle_on(U, N, N, pole(lat), H, d, lat) for H in Hs])
A_eq = horiz_angles(0.0); A_ws = horiz_angles(-OBL); A_ss = horiz_angles(OBL)
line_diff = lambda x, y: np.abs(np.mod(x - y + 90, 180) - 90)     # compare lines, not rays
spread = max(line_diff(A_ws, A_eq).max(), line_diff(A_ss, A_eq).max())
check(1, "hour lines are the same on the solstices and the equinox when the style points at the pole", spread < 1e-9, f"largest difference {spread:.1e} degrees")

# [2] horizontal dial: tan(a) = sin(L) tan(15 t); 3 pm at arctan(sin L) as in the article
form = np.degrees(np.arctan(np.sin(LAT) * np.tan(Hs)))
three = A_eq[list(HOURS).index(3)]
check(2, "horizontal dial lines match tan(a) = sin(L) tan(15 t); 3 pm at arctan(sin L)", np.abs(np.abs(A_eq) - np.abs(form)).max() < 1e-9 and abs(abs(three) - np.degrees(np.arctan(np.sin(LAT)))) < 1e-9,
      f"3 pm line {abs(three):.3f} degrees from the noon line at {np.degrees(LAT):.2f} N; largest difference from the formula {np.abs(np.abs(A_eq) - np.abs(form)).max():.1e}")

# [3] vertical south-facing dial: 3 pm at arctan(cos L)
wall_n = -N                                                    # the wall faces south
style_v = -pole()                                              # the style points out of the wall toward the south pole
A_v = np.array([hour_angle_on(wall_n, U, -U, style_v, H, 0.0) for H in Hs])
form_v = np.degrees(np.arctan(np.cos(LAT) * np.tan(Hs)))
three_v = A_v[list(HOURS).index(3)]
check(3, "vertical south dial lines match tan(a) = cos(L) tan(15 t); 3 pm at arctan(cos L)", np.abs(np.abs(A_v) - np.abs(form_v)).max() < 1e-9 and abs(abs(three_v) - np.degrees(np.arctan(np.cos(LAT)))) < 1e-9,
      f"3 pm line {abs(three_v):.3f} degrees from the vertical noon line; largest difference {np.abs(np.abs(A_v) - np.abs(form_v)).max():.1e}")

# [4] equatorial dial: hour lines 15 degrees apart
eq_n = pole()
ref = np.cross(E, eq_n); ref /= np.linalg.norm(ref)
A_e = np.array([hour_angle_on(eq_n, ref, ref, pole(), H, np.radians(10)) for H in Hs])
check(4, "equatorial dial lines are exactly 15 degrees apart", np.allclose(np.diff(np.unwrap(np.radians(A_e))), np.radians(15)) or np.allclose(np.diff(np.unwrap(np.radians(A_e))), -np.radians(15)),
      f"steps {np.round(np.degrees(np.diff(np.unwrap(np.radians(A_e)))), 6)}")

# [5] polar dial: the dial plane is parallel to the style, so hour lines are parallel; offsets go as h tan(15 t)
h = 1.0
pol_n = np.cross(pole(), E)                                    # plane containing the style direction and east
offs = []
for H in Hs:
    s = sun(H, 0.0)
    a = shadow(h * pol_n, s, pol_n); b = shadow(h * pol_n + 3 * pole(), s, pol_n)
    v = b - a
    offs.append((a @ E, abs(np.cross(v / np.linalg.norm(v), pole())).max()))
offs = np.array(offs)
check(5, "polar dial: every hour line is parallel to the style and sits at h tan(15 t) from noon", offs[:, 1].max() < 1e-9 and np.abs(np.abs(offs[:, 0]) - h * np.abs(np.tan(Hs))).max() < 1e-9,
      f"offsets for 7 am..5 pm {np.round(offs[:, 0], 3)}")

# [6] a nodus on the style: the equinox path of the shadow tip is a straight line, the solstice paths are conics
nod = 2.0 * pole()
def tip_path(d):
    pts = []
    for H in np.radians(np.linspace(-75, 75, 61)):
        s = sun(H, d)
        if s[2] > 0.05:
            pts.append(shadow(nod, s, U)[:2])
    return np.array(pts)
eqp = tip_path(0.0)
straight = np.abs(np.linalg.svd(eqp - eqp.mean(0), compute_uv=False)[1])
def conic_resid(P):
    x, y = P[:, 0], P[:, 1]
    M = np.stack([x * x, x * y, y * y, x, y, np.ones_like(x)], 1)
    sv = np.linalg.svd(M / np.abs(M).max(0), compute_uv=False)
    return sv[-1] / sv[0], sv[-2] / sv[0]
ws, ss = tip_path(-OBL), tip_path(OBL)
cr_w, cr_s = conic_resid(ws), conic_resid(ss)
curved = np.linalg.svd(ss - ss.mean(0), compute_uv=False)[1]
check(6, "the nodus shadow runs straight at the equinox and along a conic (not a line) at the solstices", straight < 1e-9 and cr_w[0] < 1e-9 and cr_s[0] < 1e-9 and curved > 0.05,
      f"equinox path off a line by {straight:.1e}; conic fit residual winter {cr_w[0]:.1e}, summer {cr_s[0]:.1e}; summer path bends {curved:.3f}")

# [7] at the equator the horizontal hour lines are all parallel to the noon line; at the pole they are 15 degrees apart
A0 = horiz_angles(np.radians(10), lat=np.radians(1e-9))
A90 = horiz_angles(np.radians(10), lat=np.radians(90))
check(7, "at latitude 0 the horizontal hour lines are parallel; at 90 they are 15 degrees apart", np.abs(np.mod(A0 + 90, 180) - 90).max() < 1e-6 and np.allclose(np.abs(np.diff(A90)), 15),
      f"equator angles {np.round(A0, 6)}; pole steps {np.round(np.abs(np.diff(A90)), 6)}")

# [8] clock time: a common equation-of-time approximation (not from the sources) peaks near the article's 16 min 33 s
days = np.arange(1, 366)
B = np.radians(360 * (days - 81) / 364)
eot = 9.87 * np.sin(2 * B) - 7.53 * np.cos(B) - 1.5 * np.sin(B)
lon_corr = 4 * (135 - 126.98)                                  # Seoul is west of the 135 E zone meridian
check(8, "equation of time peaks near +16.5 min in early November; Seoul's sun runs about 32 min behind its zone", 15.5 < eot.max() < 17.0 and 300 < days[eot.argmax()] < 312 and abs(lon_corr - 32.1) < 0.1,
      f"approximation max {eot.max():.2f} min on day {days[eot.argmax()]}, min {eot.min():.2f} min; longitude correction 4 min x 8.02 degrees = {lon_corr:.1f} min")

# ---------- render ----------
fig = plt.figure(figsize=(16, 9), facecolor="#efe6d6")
ax = fig.add_axes([0.02, 0.06, 0.46, 0.88]); ax.set_aspect("equal"); ax.axis("off")
R = 4.0
ax.add_patch(plt.Circle((0, 0.8), R + 0.6, fc="#d9c7a3", ec="#6b5235", lw=2))
for t in np.arange(-6, 6.5, 0.25):
    H = np.radians(15 * t)
    a = np.arctan(np.sin(LAT) * np.tan(H)) if abs(t) < 6 else np.sign(t) * np.pi / 2
    major = t == int(t)
    x2, y2 = R * np.sin(a), 0.8 + R * np.cos(a)
    ax.plot([0, x2 * (1 if major else 1)], [0.8, y2], color="#3a2a18", lw=1.6 if major else 0.4)
    if major:
        lab = ["VI", "VII", "VIII", "IX", "X", "XI", "XII", "I", "II", "III", "IV", "V", "VI"][int(t) + 6]
        ax.text(1.1 * x2, 0.8 + 1.1 * (y2 - 0.8), lab, ha="center", va="center", fontsize=13, family="serif", color="#3a2a18")
for d, col, lbl in ((-OBL, "#2f5fa8", "winter solstice"), (0.0, "#3a2a18", "equinox"), (OBL, "#c43b2f", "summer solstice")):
    P = tip_path(d) * 1.0
    P = P[(np.hypot(P[:, 0], P[:, 1]) < R)]
    ax.plot(P[:, 0], P[:, 1] + 0.8, color=col, lw=1.8, label=lbl)          # east to the right, north up
ax.plot([0, 0], [0.8, 0.8 + 2.0 * np.cos(LAT)], color="#6b5235", lw=5, alpha=0.6)   # style seen from above, nodus at its end
ax.plot([0], [0.8 + 2.0 * np.cos(LAT)], "o", color="#6b5235", ms=6)
ax.legend(loc="lower left", fontsize=9, frameon=False)
ax.set_title(f"horizontal dial for {np.degrees(LAT):.2f} N: hour lines and nodus date lines from cast shadows", fontsize=11)
ax = fig.add_axes([0.52, 0.55, 0.22, 0.4])
lats = np.radians(np.arange(0, 91, 1))
ax.plot(np.degrees(lats), np.degrees(np.arctan(np.sin(lats))), label="horizontal: arctan(sin L)")
ax.plot(np.degrees(lats), np.degrees(np.arctan(np.cos(lats))), label="vertical south: arctan(cos L)")
ax.axhline(45, color="k", lw=0.6, ls=":", label="equatorial: 45")
ax.set_xlabel("latitude (degrees)"); ax.set_ylabel("3 pm line from noon line (degrees)"); ax.legend(fontsize=8); ax.set_title("where the 3 pm line goes", fontsize=10)
ax = fig.add_axes([0.78, 0.55, 0.2, 0.4]); ax.set_aspect("equal"); ax.axis("off")
for t, a in zip(HOURS, A_v):
    ar = np.radians(a)
    ax.plot([0, 3 * np.sin(ar)], [0, -3 * np.cos(ar)], color="#3a2a18", lw=1.2)
    ax.text(3.4 * np.sin(ar), -3.4 * np.cos(ar), str((t + 12 - 1) % 12 + 1), ha="center", va="center", fontsize=9)
ax.set_title("vertical south-facing dial", fontsize=10)
ax = fig.add_axes([0.54, 0.08, 0.44, 0.36])
ax.plot(days, eot, color="#c43b2f"); ax.axhline(0, color="k", lw=0.5)
ax.set_xlabel("day of year"); ax.set_ylabel("sun ahead of clock (min)"); ax.set_title("equation of time (common approximation)", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
