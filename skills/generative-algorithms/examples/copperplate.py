"""Copperplate: a pointed flexible nib; pressing on downstrokes spreads the tines into shades, upstrokes are hairlines.

Sources read: Maria Montes, Calligraphy Guidelines and Materials 2026 (Copperplate: slant 55 deg, ratio
2 : 1 : 2, x-height 6 to 8 mm, G nibs and Hunt 101); Lettering Daily, Copperplate calligraphy (inclination 52 to
60 deg, ascender : x-height : descender 1.5 : 1 : 1.5, upstrokes thin without pressing, downstrokes thick, an
oblique holder for slanted scripts, the nib at the same angle as the letter); Wikipedia, Copperplate script
(flexible fine-point metal nibs, Bickham's The Universal Penman 1733 to 1741).

Our model: two tines a distance s apart across the nib's axis; s = S_MAX x pressure and pressure follows how
much the pen is moving down the page, so downstrokes shade and upstrokes stay hairline. The line is the area
swept by the segment joining the tines plus a hairline h0; seen across a stroke moving in direction phi it is
h0 + s |cos(phi - axis)|. Ink feed is limited: when speed x width exceeds it the middle of a shade stays dry
and the two tine tracks show (railroading). Letter skeletons are ours.
Run: python copperplate.py --out copperplate.png
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="copperplate.png"); args = ap.parse_args()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)

SS = 4
SLANT = 55.0
H0, S_MAX = 1.2, 7.0             # hairline and full tine spread, px (ours)
INK_Q = 900.0                    # ink feed, px^2 per second (ours)
def canvas(h, w): return np.zeros((h * SS, w * SS), np.uint8)
def down(m): return cv2.resize(m, (m.shape[1] // SS, m.shape[0] // SS), interpolation=cv2.INTER_AREA).astype(float) / 255

def write_path(mask, P, axis_deg=SLANT, speed=60.0, pressure=None, s_max=S_MAX):
    """P: (n,2) y-up points (px). Draws tine tracks and, where ink keeps up, the shade between them."""
    P = np.asarray(P, float); Hh = mask.shape[0] / SS
    d = np.gradient(P, axis=0); seg = np.linalg.norm(d, axis=1) + 1e-9; u = d / seg[:, None]
    if pressure is None:
        pressure = np.clip(-u[:, 1], 0, 1) ** 1.5                      # pressing while moving down the page
        k = np.ones(9) / 9; pressure = np.convolve(np.pad(pressure, 4, mode="edge"), k, "valid")
    s = s_max * pressure
    ax = np.radians(axis_deg); perp = np.array([np.cos(ax + np.pi / 2), np.sin(ax + np.pi / 2)])
    L, R = P - 0.5 * s[:, None] * perp, P + 0.5 * s[:, None] * perp
    img = lambda q: np.round(np.c_[q[:, 0] * SS, (Hh - q[:, 1]) * SS]).astype(np.int32)
    Li, Ri = img(L), img(R)
    width_need = H0 + s * np.abs(u @ np.array([np.cos(ax), np.sin(ax)]))
    wet = speed * width_need <= INK_Q                                  # ink keeps up: shade fills
    for i in range(len(P) - 1):
        if wet[i] and wet[i + 1]:
            cv2.fillPoly(mask, [np.array([Li[i], Ri[i], Ri[i + 1], Li[i + 1]])], 255)
    r = max(int(round(H0 / 2 * SS)), 1)
    for A in (Li, Ri):
        for i in range(len(P) - 1):
            cv2.line(mask, tuple(A[i]), tuple(A[i + 1]), 255, 2 * r)
    return pressure, wet

def straight(p0, p1, n=200):
    t = np.linspace(0, 1, n)[:, None]; return np.asarray(p0, float) * (1 - t) + np.asarray(p1, float) * t

# ---------- 1: width across a stroke with a fixed tine spread ----------
res1 = []
for phi in (55, 90, 125, 145, 180, 235):
    m = canvas(400, 400); c = np.array([200, 200]); dv = np.array([np.cos(np.radians(phi)), np.sin(np.radians(phi))])
    write_path(m, straight(c - 120 * dv, c + 120 * dv, 400), pressure=np.full(400, 1.0), speed=10)
    wid = (m > 127).sum() / SS ** 2 / 240
    res1.append((phi, wid, H0 + S_MAX * abs(np.cos(np.radians(phi - SLANT)))))
err1 = max(abs(w - p) for _, w, p in res1)
check(1, "with the tines held open, a stroke is h0 + s |cos(direction - nib axis)| wide: full along the slant, hairline across it",
      err1 < 0.8, ", ".join(f"{phi} deg {w:.1f} (pred {p:.1f})" for phi, w, p in res1))

# ---------- letters ----------
SH = 1 / np.tan(np.radians(SLANT))
def bez(p0, p1, p2, p3, n=50):
    t = np.linspace(0, 1, n)[:, None]
    p0, p1, p2, p3 = map(lambda q: np.array(q, float), (p0, p1, p2, p3))
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3
def chain(*parts): return np.vstack(parts)
ASC, DESC = 2.0, 2.0
def glyph(ch):
    """one continuous skeleton per letter in x-height units, upright; slant is applied later"""
    entry = bez((0, 0), (0.15, 0.1), (0.25, 0.6), (0.3, 1.0))
    if ch == "i":
        return [chain(entry, bez((0.3, 1.0), (0.3, 0.5), (0.3, 0.1), (0.35, 0.02)), bez((0.35, 0.02), (0.45, -0.03), (0.55, 0.1), (0.7, 0.3))),
                bez((0.34, 1.35), (0.35, 1.37), (0.36, 1.39), (0.37, 1.4), 8)], 0.75
    if ch == "u":
        return [chain(entry, bez((0.3, 1.0), (0.3, 0.4), (0.3, 0.05), (0.5, 0.02)), bez((0.5, 0.02), (0.75, 0.0), (0.85, 0.5), (0.9, 1.0)),
                      bez((0.9, 1.0), (0.9, 0.5), (0.9, 0.1), (0.95, 0.02)), bez((0.95, 0.02), (1.05, -0.03), (1.15, 0.1), (1.3, 0.3)))], 1.35
    if ch == "n":
        return [chain(entry, bez((0.3, 1.0), (0.3, 0.6), (0.3, 0.3), (0.3, 0.0)), bez((0.3, 0.0), (0.35, 0.6), (0.6, 1.05), (0.8, 0.95)),
                      bez((0.8, 0.95), (0.9, 0.85), (0.9, 0.4), (0.92, 0.05)), bez((0.92, 0.05), (1.0, -0.03), (1.15, 0.1), (1.3, 0.3)))], 1.35
    if ch == "m":
        return [chain(entry, bez((0.3, 1.0), (0.3, 0.6), (0.3, 0.3), (0.3, 0.0)), bez((0.3, 0.0), (0.35, 0.6), (0.55, 1.05), (0.72, 0.95)),
                      bez((0.72, 0.95), (0.8, 0.85), (0.8, 0.4), (0.8, 0.0)), bez((0.8, 0.0), (0.85, 0.6), (1.05, 1.05), (1.22, 0.95)),
                      bez((1.22, 0.95), (1.32, 0.85), (1.32, 0.4), (1.34, 0.05)), bez((1.34, 0.05), (1.42, -0.03), (1.57, 0.1), (1.72, 0.3)))], 1.8
    if ch == "l":
        return [chain(bez((0, 0), (0.4, 0.6), (0.9, 2.2), (0.6, 3.0)), bez((0.6, 3.0), (0.4, 3.2), (0.25, 2.6), (0.3, 1.8)),
                      bez((0.3, 1.8), (0.3, 1.0), (0.3, 0.1), (0.4, 0.02)), bez((0.4, 0.02), (0.5, -0.03), (0.6, 0.1), (0.75, 0.3)))], 0.8
    if ch == "p":
        return [chain(entry, bez((0.3, 1.0), (0.3, 0.0), (0.3, -1.0), (0.3, -2.0)), bez((0.3, -2.0), (0.3, -1.0), (0.3, 0.2), (0.4, 0.6)),
                      bez((0.4, 0.6), (0.6, 1.1), (1.0, 0.9), (0.9, 0.4)), bez((0.9, 0.4), (0.85, 0.0), (0.5, -0.05), (0.4, 0.1)),
                      bez((0.4, 0.1), (0.7, 0.05), (1.0, 0.1), (1.2, 0.3)))], 1.3
    if ch == "o":
        return [chain(bez((0, 0), (0.2, 0.3), (0.5, 1.0), (0.75, 0.98)), bez((0.75, 0.98), (0.4, 1.0), (0.25, 0.4), (0.35, 0.1)),
                      bez((0.35, 0.1), (0.5, -0.1), (0.95, 0.2), (0.85, 0.75)), bez((0.85, 0.75), (0.82, 0.95), (0.9, 1.0), (1.1, 0.95)))], 1.15
    if ch == "e":
        return [chain(bez((0, 0), (0.3, 0.3), (0.65, 0.55), (0.6, 0.85)), bez((0.6, 0.85), (0.55, 1.05), (0.25, 0.9), (0.28, 0.35)),
                      bez((0.28, 0.35), (0.3, -0.05), (0.6, -0.02), (0.85, 0.3)))], 0.95
    if ch == "c":
        return [chain(bez((0, 0), (0.3, 0.4), (0.5, 1.0), (0.8, 0.9)), bez((0.8, 0.9), (0.75, 0.75), (0.65, 0.8), (0.6, 0.95)),
                      bez((0.6, 0.95), (0.35, 0.9), (0.2, 0.4), (0.35, 0.1)), bez((0.35, 0.1), (0.5, -0.05), (0.7, 0.1), (0.85, 0.3)))], 0.95
    return [], 0.5
def word(mask, text, x0, base, xh, axis_deg=SLANT, speed=60.0, s_max=S_MAX):
    x = x0
    for ch in text:
        strokes, adv = glyph(ch)
        for s in strokes:
            q = s.copy(); q[:, 0] = q[:, 0] + q[:, 1] * SH
            write_path(mask, q * xh + np.array([x, base]), axis_deg, speed, s_max=s_max)
        x += adv * xh
    return x

# ---------- 2: slant of the shaded stems ----------
m = canvas(300, 300); word(m, "i", 80, 80, 90)
img = down(m) > 0.5
core = cv2.erode(img.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0           # only the shades survive
ys, xs = np.nonzero(core)
cov = np.cov(np.vstack([xs, -ys]))
ev, evec = np.linalg.eigh(cov); v = evec[:, np.argmax(ev)]
ang = np.degrees(np.arctan2(abs(v[1]), v[0] * np.sign(v[1]) if v[1] else v[0])) % 180
check(2, "the shaded stem leans at the 55 deg slant of the guide sheet",
      abs(ang - SLANT) < 3, f"stem axis {ang:.1f} deg from the baseline")

# ---------- 3: proportions ----------
def ink_extent(text):
    m = canvas(700, 400); word(m, text, 60, 260, 60)
    rows = np.nonzero((down(m) > 0.5).any(1))[0]; return 700 - rows.max(), 700 - rows.min()
lo_n, hi_n = ink_extent("n"); lo_l, hi_l = ink_extent("l"); lo_p, hi_p = ink_extent("p")
asc_r = (hi_l - 260) / (hi_n - 260); desc_r = (260 - lo_p) / (hi_n - 260)
check(3, "ascenders and descenders reach about two x-heights beyond the body (ratio 2 : 1 : 2)",
      2.4 < asc_r < 3.4 and 1.6 < desc_r < 2.6, f"l tops out at {asc_r:.2f} x-heights above the baseline, p reaches {desc_r:.2f} below (inked, nib width included)")

# ---------- 4: shades against hairlines ----------
m = canvas(300, 300)
pr, _ = write_path(m, straight((150, 260), (150 - 200 * SH, 60), 300), speed=40)   # a slanted downstroke
img = down(m) > 0.5; down_w = img.sum(1)[110:190].mean()
m2 = canvas(300, 300)
write_path(m2, straight((150 - 200 * SH, 60), (150, 260), 300), speed=40)          # the same line written upward
up_w = (down(m2) > 0.5).sum(1)[110:190].mean()
check(4, "the same line is a shade written downward and a hairline written upward",
      down_w > 4 * up_w, f"horizontal ink width: downstroke {down_w:.1f} px, upstroke {up_w:.1f} px")

# ---------- 5: oblique vs straight holder ----------
def shade_width(axis):
    m = canvas(300, 300); write_path(m, straight((150, 260), (150 - 200 * SH, 60), 300), axis_deg=axis, speed=20)
    return (m > 127).sum() / SS ** 2 / np.hypot(200 * SH, 200)
w_obl, w_str = shade_width(SLANT), shade_width(85.0)
pred5 = (H0 + S_MAX * abs(np.cos(np.radians(85 - SLANT)))) / (H0 + S_MAX)
check(5, "with an oblique holder the nib points along the slant and the shade gets the full spread; a straight holder at 85 deg loses some",
      w_str < w_obl and abs(w_str / w_obl - pred5) < 0.06, f"shade {w_obl:.2f} px oblique vs {w_str:.2f} px straight (ratio {w_str/w_obl:.2f}, pred {pred5:.2f})")

# ---------- 6: swelling shade ----------
m = canvas(300, 300); n = 300
swell = np.sin(np.linspace(0, np.pi, n)) ** 1.2
write_path(m, straight((150, 260), (150 - 200 * SH, 60), n), pressure=swell, speed=20)
img = down(m) > 0.5; prof = img.sum(1)[45:255]
peak = int(np.mean(np.nonzero(prof >= 0.9 * prof.max())[0])); mid = len(prof) // 2      # centre of the widest part
check(6, "easing pressure in and out gives a shade that swells in the middle and tapers to hairlines at both ends",
      abs(peak - mid) < 0.15 * len(prof) and prof[5] < 0.4 * prof.max() and prof[-6] < 0.4 * prof.max(),
      f"widest {prof.max()} px, centred at {peak}/{len(prof)}, ends {prof[5]} and {prof[-6]} px")

# ---------- 7: railroading when the hand outruns the ink ----------
def gap_fraction(speed):
    m = canvas(300, 300); _, wet = write_path(m, straight((150, 260), (150 - 200 * SH, 60), 300), speed=speed)
    return 1 - float(wet[50:250].mean()), m
g_slow, m_slow = gap_fraction(40); g_fast, m_fast = gap_fraction(160)
check(7, "pressing a full shade too fast lets the middle run dry, leaving two tine tracks",
      g_slow == 0 and g_fast > 0.5, f"dry share of the shade: {g_slow:.2f} at 40 px/s, {g_fast:.2f} at 160 px/s (our ink feed)")

# ---------- 8: weight vs x-height ----------
dens = {}
for xh in (40, 60, 90):
    m = canvas(400, 900); word(m, "minimum", 30, 150, xh)
    band = down(m)[int(400 - 150 - xh):int(400 - 150), :]
    cols = np.nonzero(band.max(0) > 0.5)[0]; dens[xh] = float(band[:, cols.min():cols.max()].mean())
v8 = list(dens.values())
check(8, "with the same nib, writing smaller makes the page look darker",
      v8[0] > v8[1] > v8[2], ", ".join(f"x-height {k} px: ink {v:.2f}" for k, v in dens.items()))

# ---------- render ----------
Hc, Wc = 520, 1150
sheet = canvas(Hc, Wc)
word(sheet, "minimum", 30, 330, 52)
word(sheet, "lemon", 660, 330, 52)
word(sheet, "union", 30, 110, 52)
word(sheet, "column", 520, 110, 52, axis_deg=85.0)
ink = down(sheet)
paper = np.array([0.97, 0.95, 0.90]); inkc = np.array([0.05, 0.05, 0.12])
rgb = paper * (1 - ink[..., None]) + inkc * ink[..., None]
for yb in (330, 110):
    for f in (-2, 0, 1, 3):
        y = int(Hc - (yb + f * 52))
        if 0 <= y < Hc: rgb[y] = rgb[y] * 0.85 + np.array([0.55, 0.7, 0.9]) * 0.15
fig = plt.figure(figsize=(12.8, 7.2), dpi=100); fig.patch.set_facecolor("#efe9dc")
ax = fig.add_axes([0.01, 0.30, 0.64, 0.66]); ax.imshow(rgb); ax.axis("off")
ax.text(10, 22, "oblique holder, nib along the 55 deg slant (2 : 1 : 2 guide lines)", fontsize=8)
ax.text(520, Hc - 110 + 140, "straight holder (nib axis 85 deg)", fontsize=8)
ax = fig.add_axes([0.69, 0.60, 0.29, 0.34])
phs = np.arange(0, 360, 2)
ax.plot(phs, H0 + S_MAX * np.abs(np.cos(np.radians(phs - SLANT))), "k-", lw=1, label="h0 + s |cos(phi - 55)|")
ax.plot([r[0] for r in res1], [r[1] for r in res1], "o", color="#30409a", label="measured")
ax.set_xlabel("stroke direction (deg)", fontsize=7); ax.set_ylabel("width (px)", fontsize=7); ax.legend(fontsize=6); ax.tick_params(labelsize=6)
ax = fig.add_axes([0.69, 0.10, 0.13, 0.38]); ax.imshow(1 - down(m_slow)[50:260, 0:220], cmap="gray"); ax.set_title("40 px/s", fontsize=7); ax.axis("off")
ax = fig.add_axes([0.85, 0.10, 0.13, 0.38]); ax.imshow(1 - down(m_fast)[50:260, 0:220], cmap="gray"); ax.set_title("160 px/s: railroading", fontsize=7); ax.axis("off")
ax = fig.add_axes([0.06, 0.06, 0.25, 0.18]); ax.plot(prof, color="#30409a"); ax.set_title("swelling shade: width along the stroke", fontsize=7); ax.tick_params(labelsize=6)
ax = fig.add_axes([0.38, 0.06, 0.22, 0.18]); ax.bar([str(k) for k in dens], list(dens.values()), color="#222")
ax.set_xlabel("x-height (px), same nib", fontsize=7); ax.tick_params(labelsize=6)
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
check(9, "render is not blank", float(pix.std()) > 15, f"pixel std {pix.std():.1f}")
el = time.time() - T0
check(10, "runs in reasonable time", el < 300, f"{el:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
