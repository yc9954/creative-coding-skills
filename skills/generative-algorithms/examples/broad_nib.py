"""Broad-nib calligraphy: a flat nib held at a fixed angle sweeps thick and thin strokes.

Sources read: Maria Montes, Calligraphy Guidelines and Materials 2026 (Foundational hand: 30 deg pen angle,
upright, ascender : x-height : descender 2.5 : 4 : 2.5 nib widths; Italic: 45 deg, 5 deg slant, 5 : 5 : 5;
Textura 2 : 5 : 2; Neuland written at 0 and 90 deg); Scribblers, What is broad edge nib calligraphy (line
variation comes from the nib's shape, not pressure; verticals thick, horizontals and diagonals thinner, curves
vary); Speedball broad-edge nib leaflet (C-series flat nibs held at a consistent angle that depends on the
alphabet; smaller number, wider nib).

Model: the nib is a segment of width w at angle alpha; a stroke is the area the segment sweeps along a
skeleton path (filled quad by quad at 4x supersampling). Width across a straight stroke going in direction phi
is w |sin(phi - alpha)|. Letter skeletons and spacing are ours, drawn in x-heights.
Run: python broad_nib.py --out broad_nib.png
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="broad_nib.png"); args = ap.parse_args()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)

SS = 4
def sweep(mask, path, w, alpha_deg, origin=(0, 0), scale=1.0, rot=None):
    """path: (n,2) points in a y-up frame (pixels); fills the area the nib sweeps into mask (y-down, SSx)."""
    a = np.radians(alpha_deg) if rot is None else None
    P = np.asarray(path, float) * scale + np.asarray(origin, float)
    n = len(P)
    angs = np.full(n, np.radians(alpha_deg)) if rot is None else np.radians(rot)
    half = 0.5 * w * np.c_[np.cos(angs), np.sin(angs)]
    A, B = P - half, P + half
    H = mask.shape[0]
    def img(q): return np.c_[q[:, 0] * SS, (H / SS - q[:, 1]) * SS]
    Ai, Bi = img(A), img(B)
    for i in range(n - 1):
        quad = np.array([Ai[i], Bi[i], Bi[i + 1], Ai[i + 1]])
        cv2.fillPoly(mask, [np.round(quad).astype(np.int32)], 255)
    return mask
def canvas(h, w): return np.zeros((h * SS, w * SS), np.uint8)
def down(mask):
    return cv2.resize(mask, (mask.shape[1] // SS, mask.shape[0] // SS), interpolation=cv2.INTER_AREA).astype(float) / 255
def line(p0, p1, n=200):
    t = np.linspace(0, 1, n)[:, None]; return np.asarray(p0) * (1 - t) + np.asarray(p1) * t

# ---------- 1: width law ----------
W_NIB, ALPHA, L = 20.0, 30.0, 300.0
errs, meas = [], {}
for phi in range(0, 180, 15):
    m = canvas(500, 500)
    c = np.array([250, 250]); d = np.array([np.cos(np.radians(phi)), np.sin(np.radians(phi))])
    sweep(m, line(c - d * L / 2, c + d * L / 2), W_NIB, ALPHA)
    area = (m > 127).sum() / SS ** 2
    wid = area / L
    meas[phi] = wid
    errs.append(abs(wid - W_NIB * abs(np.sin(np.radians(phi - ALPHA)))))
check(1, "a straight stroke in direction phi is w |sin(phi - pen angle)| wide",
      max(errs) < 0.5, f"nib {W_NIB:.0f} px at {ALPHA:.0f} deg: worst error {max(errs):.2f} px over 12 directions")

# ---------- 2: thinnest and thickest directions ----------
thin, thick = min(meas, key=meas.get), max(meas, key=meas.get)
check(2, "at a 30 deg pen angle the hairline runs up-right at 30 deg and the heaviest stroke at 120 deg; verticals are heavier than horizontals",
      thin == 30 and thick == 120 and meas[90] > meas[0],
      f"thinnest {thin} deg ({meas[thin]:.2f} px), thickest {thick} deg ({meas[thick]:.2f} px), vertical {meas[90]:.1f} vs horizontal {meas[0]:.1f} px")

# ---------- 3: the stress of an o ----------
def o_stress(alpha):
    m = canvas(400, 400); t = np.linspace(0, 2 * np.pi, 800)
    sweep(m, np.c_[200 + 120 * np.cos(t), 200 + 120 * np.sin(t)], W_NIB, alpha)
    img = down(m) > 0.5
    th_list = np.arange(0, 180, 2); thick_ = []
    for th in th_list:
        r = np.arange(60, 190, 0.5)
        xs = (200 + r * np.cos(np.radians(th))).astype(int); ys = (400 - 200 - r * np.sin(np.radians(th))).astype(int)
        thick_.append(img[ys, xs].sum() * 0.5)
    thick_ = np.array(thick_)
    return th_list[np.argmin(thick_)], th_list[np.argmax(thick_)], thick_
s30_thin, s30_thick, prof30 = o_stress(30); s45_thin, s45_thick, prof45 = o_stress(45)
ok3 = abs(((s30_thin - 120 + 90) % 180) - 90) <= 4 and abs(((s45_thin - 135 + 90) % 180) - 90) <= 4
check(3, "an o drawn with the pen at alpha is thinnest at alpha + 90 deg around the bowl, so its stress axis tilts with the pen",
      ok3, f"30 deg pen: thinnest at {s30_thin} deg, thickest at {s30_thick} deg; 45 deg pen: thinnest at {s45_thin} deg, thickest at {s45_thick} deg")

# ---------- letters ----------
def bez(p0, p1, p2, p3, n=60):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3
def arc(cx, cy, rx, ry, a0, a1, n=80):
    t = np.radians(np.linspace(a0, a1, n)); return np.c_[cx + rx * np.cos(t), cy + ry * np.sin(t)]
P = lambda *a: np.array(a, float)
def glyph(ch, asc):
    """skeleton strokes in x-height units (baseline 0, x-height 1); returns (strokes, advance)"""
    if ch == "o": return [arc(0.5, 0.5, 0.5, 0.5, 90, 450)], 1.15
    if ch == "c": return [arc(0.5, 0.5, 0.5, 0.5, 50, 315)], 1.0
    if ch == "e": return [np.vstack([line((0.02, 0.5), (0.98, 0.5), 30), arc(0.5, 0.5, 0.48, 0.5, 0, 320)])], 1.05
    if ch == "n": return [line((0, 0), (0, 1)), bez(P(0, 0.7), P(0.15, 1.05), P(0.65, 1.1), P(0.65, 0.6)), line((0.65, 0.6), (0.65, 0))], 0.95
    if ch == "m": return [line((0, 0), (0, 1)), bez(P(0, 0.7), P(0.12, 1.05), P(0.5, 1.1), P(0.5, 0.6)), line((0.5, 0.6), (0.5, 0)),
                          bez(P(0.5, 0.7), P(0.62, 1.05), P(1.0, 1.1), P(1.0, 0.6)), line((1.0, 0.6), (1.0, 0))], 1.3
    if ch == "u": return [line((0, 1), (0, 0.4)), bez(P(0, 0.4), P(0, -0.1), P(0.5, -0.05), P(0.65, 0.3)), line((0.65, 1), (0.65, 0))], 0.95
    if ch == "i": return [line((0, 0), (0, 1)), line((0, 1.4), (0.02, 1.5), 10)], 0.45
    if ch == "l": return [line((0, 0), (0, 1 + asc))], 0.45
    return [], 0.6
def write(mask, text, x0, base, xh, w, alpha, asc, slant=0.0, rx_scale=1.0):
    x = x0
    for ch in text:
        strokes, adv = glyph(ch, asc)
        for s in strokes:
            s2 = s.copy(); s2[:, 0] = s2[:, 0] * rx_scale + s2[:, 1] * np.tan(np.radians(slant))
            sweep(mask, s2 * xh + np.array([x, base]), w, alpha)
        x += (adv * rx_scale) * xh + 0.25 * xh
    return x

# ---------- 4: x-height of four nib widths ----------
WN = 12.0
m = canvas(200, 400)
write(m, "n", 40, 50, 4 * WN, WN, 30, 2.5 / 4)
img = down(m) > 0.5
rows = np.nonzero(img.any(1))[0]
ink_h = (rows.max() - rows.min() + 1)
pred = 4 * WN + WN * abs(np.sin(np.radians(30)))      # skeleton height plus the nib's own vertical reach
check(4, "a foundational n at 4 nib widths spans 4 nib widths plus the nib's vertical reach of w sin(30 deg)",
      abs(ink_h - pred) <= 2, f"inked height {ink_h} px vs {pred:.0f} px predicted (nib {WN:.0f} px)")

# ---------- 5: weight follows x-height in nib widths ----------
dens = {}
for xn in (3, 4, 5, 7):
    m = canvas(260, 1400)
    write(m, "minimum", 20, 60, xn * WN, WN, 30, 0.6)
    img = down(m)
    band = img[int(260 - 60 - xn * WN):int(260 - 60), :]
    cols = np.nonzero(band.max(0) > 0.5)[0]
    dens[xn] = float(band[:, cols.min():cols.max()].mean())
vals = list(dens.values())
check(5, "the fewer nib widths to the x-height, the heavier the writing looks",
      all(a > b for a, b in zip(vals, vals[1:])), ", ".join(f"{k} nib widths: ink {v:.2f}" for k, v in dens.items()))

# ---------- 6: italic at 45 deg vs foundational at 30 deg ----------
h30 = meas[0]; h45 = W_NIB * abs(np.sin(np.radians(0 - 45)))
m = canvas(300, 300); sweep(m, line((50, 150), (250, 150)), W_NIB, 45); h45m = (m > 127).sum() / SS ** 2 / 200
m = canvas(300, 300); sweep(m, line((150, 50), (150, 250)), W_NIB, 45); v45m = (m > 127).sum() / SS ** 2 / 200
check(6, "turning the pen from 30 to 45 deg evens out horizontals and verticals (italic) instead of favouring verticals",
      abs(h45m - v45m) < 0.5 and meas[90] / meas[0] > 1.5,
      f"30 deg: vertical/horizontal {meas[90]:.1f}/{meas[0]:.1f} px; 45 deg: {v45m:.1f}/{h45m:.1f} px")

# ---------- 7: Neuland at 0 and 90 deg ----------
def hv(alpha):
    m = canvas(300, 300); sweep(m, line((50, 150), (250, 150)), W_NIB, alpha); hh = (m > 127).sum() / SS ** 2 / 200
    m = canvas(300, 300); sweep(m, line((150, 50), (150, 250)), W_NIB, alpha); vv = (m > 127).sum() / SS ** 2 / 200
    return hh, vv
h0, v0 = hv(0); h90, v90 = hv(90)
check(7, "at 0 deg horizontals vanish to hairlines and verticals are full width; at 90 deg it is the other way round",
      h0 < 1.0 and v0 > 0.95 * W_NIB and v90 < 1.0 and h90 > 0.95 * W_NIB,
      f"0 deg: horizontal {h0:.2f}, vertical {v0:.1f} px; 90 deg: horizontal {h90:.1f}, vertical {v90:.2f} px")

# ---------- 8: twisting the nib along a stroke ----------
m = canvas(300, 300)
path = line((150, 40), (150, 260), 300)
sweep(m, path, W_NIB, 0, rot=np.linspace(0, 90, 300))           # vertical stroke while turning the pen from 0 to 90 deg
img = down(m) > 0.5
wid_rows = img.sum(1)
top_w, bot_w = float(wid_rows[60:80].mean()), float(wid_rows[220:240].mean())
check(8, "turning the nib during a vertical stroke tapers it from full width to a hairline",
      top_w < 0.4 * bot_w or bot_w < 0.4 * top_w, f"width near the end {top_w:.1f} px vs near the start {bot_w:.1f} px")

# ---------- render ----------
Hc, Wc = 560, 1100
sheet = canvas(Hc, Wc)
WN2 = 9.0
yb1, yb2, yb3 = 430, 250, 80
write(sheet, "lemon column", 40, yb1, 4 * WN2, WN2, 30, 2.5 / 4)                       # foundational
write(sheet, "minimum union", 40, yb2, 5 * WN2, WN2, 45, 1.0, slant=5, rx_scale=0.72)    # italic, oval and slanted
write(sheet, "nine", 40, yb3, 5 * WN2, WN2 * 1.3, 0, 0.4)                                  # Neuland-like pen at 0 deg
write(sheet, "nine", 520, yb3, 5 * WN2, WN2 * 1.3, 90, 0.4)
ink = down(sheet)
paper = np.array([0.96, 0.94, 0.88]); inkc = np.array([0.10, 0.08, 0.12])
rgb = paper * (1 - ink[..., None]) + inkc * ink[..., None]
for yb, xn, asc, desc in ((yb1, 4, 2.5, 2.5), (yb2, 5, 5, 5)):
    for f in (0, xn, xn + asc, -desc):
        y = int(Hc - (yb + f * WN2))
        if 0 <= y < Hc: rgb[y, :, :] = rgb[y, :, :] * 0.85 + np.array([0.6, 0.7, 0.9]) * 0.15
fig = plt.figure(figsize=(12.8, 7.2), dpi=100); fig.patch.set_facecolor("#efe9dc")
ax = fig.add_axes([0.01, 0.30, 0.62, 0.66]); ax.imshow(rgb); ax.axis("off")
ax.text(10, Hc - yb1 - 70, "foundational: 30 deg, 2.5:4:2.5 nib widths", fontsize=8)
ax.text(10, Hc - yb2 - 100, "italic: 45 deg, 5 deg slant, 5:5:5", fontsize=8)
ax.text(10, Hc - yb3 - 80, "pen at 0 deg", fontsize=8); ax.text(500, Hc - yb3 - 80, "pen at 90 deg", fontsize=8)
ax = fig.add_axes([0.68, 0.58, 0.30, 0.36])
ph = np.arange(0, 180, 1); ax.plot(ph, W_NIB * np.abs(np.sin(np.radians(ph - ALPHA))), "k-", lw=1, label="w |sin(phi - 30)|")
ax.plot(list(meas.keys()), list(meas.values()), "o", color="#b03030", label="measured")
ax.set_xlabel("stroke direction (deg)", fontsize=7); ax.set_ylabel("width (px)", fontsize=7); ax.legend(fontsize=6); ax.tick_params(labelsize=6)
ax = fig.add_axes([0.68, 0.10, 0.30, 0.36])
ax.plot(np.arange(0, 180, 2), prof30, label="pen 30 deg"); ax.plot(np.arange(0, 180, 2), prof45, label="pen 45 deg")
ax.set_xlabel("angle around an o (deg)", fontsize=7); ax.set_ylabel("bowl thickness (px)", fontsize=7); ax.legend(fontsize=6); ax.tick_params(labelsize=6)
ax = fig.add_axes([0.05, 0.05, 0.25, 0.20]); ax.bar([str(k) for k in dens], list(dens.values()), color="#333")
ax.set_xlabel("x-height in nib widths", fontsize=7); ax.set_ylabel("ink in the x band", fontsize=7); ax.tick_params(labelsize=6)
ax = fig.add_axes([0.36, 0.04, 0.24, 0.22]); ax.imshow(1 - img[30:270, 100:200], cmap="gray", aspect="auto"); ax.set_title("nib turned 0 to 90 deg down a stem", fontsize=7); ax.axis("off")
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
check(9, "render is not blank", float(pix.std()) > 15, f"pixel std {pix.std():.1f}")
el = time.time() - T0
check(10, "runs in reasonable time", el < 300, f"{el:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
