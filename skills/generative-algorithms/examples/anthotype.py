"""Anthotype: a print made by sunlight bleaching a plant dye; shielded parts keep their colour.

Source read: Wikipedia, Anthotype (emulsion from crushed petals or plants, colour depends on pH, contact print
under a positive or leaves in direct sun for days, shielded parts keep colour, cannot be fixed; Herschel's
summary: yellows tending to orange destroyed most by blue rays, blues by red, orange and yellow rays, purples
and pinks by yellow and green rays; Vogel 1816: red tinctures whitened behind blue glass but not behind red).

Our model, not measured data: each dye is a Gaussian absorption band (peaks chosen from the dye's colour, not
from Herschel's table); a dye is bleached only by the light it absorbs (Grotthuss-Draper), at a rate
  dc/dt = -phi * integral S(l) * a_i(l) dl,  a_i = (D_i / D) (1 - 10^-D),  D = sum_i c_i eps_i(l)
so thin coats bleach first-order and thick coats near zero-order; dyes in a mixture share the light.
phi is fitted once so beet red loses 90% in 4 days of 8 h sun (the source only says "days").
Colour: reflectance paper * 10^(-2D) integrated with three Gaussian sensitivities (ours, not CIE).
Run: python anthotype.py --out anthotype.png
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="anthotype.png"); args = ap.parse_args()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)

L = np.arange(400, 701, 5.0)
dL = 5.0
def band(peak, sig): return np.exp(-0.5 * ((L - peak) / sig) ** 2)
h, c0, k = 6.626e-34, 2.998e8, 1.381e-23
SUN = 1 / (L * 1e-9) ** 5 / (np.exp(h * c0 / (L * 1e-9 * k * 5800)) - 1)
SUN = SUN / (SUN.sum() * dL)                           # relative full-sun spectrum, unit power over 400-700 nm
DYES = {
    "turmeric":  band(430, 32),                        # yellow: absorbs blue
    "blue":      band(610, 40),                        # blue: absorbs orange-red
    "pink":      band(555, 35),                        # purple/pink: absorbs green-yellow
    "beet":      band(530, 35),                        # red: absorbs blue-green
    "spinach":   band(432, 18) + 0.8 * band(662, 15),  # chlorophyll-like green
}
def anthocyanin(pH):                                   # peak moves from red to blue as pH rises (ours)
    return band(np.interp(pH, [3, 7, 10], [520, 565, 610]), 38)
PAPER = 0.92
SENS = [band(600, 38), band(545, 35), band(450, 30)]   # our R, G, B sensitivities
def rgb(conc):                                         # conc: dict name -> array of concentrations
    D = sum(np.multiply.outer(np.asarray(c, float), DYES[n]) for n, c in conc.items())
    R = PAPER * 10 ** (-2 * D)
    lin = np.stack([(R * s).sum(-1) / s.sum() for s in SENS], -1)
    return np.clip(lin, 0, 1) ** (1 / 2.2)

def rate(c, eps, light):
    """bleach rate of each dye in a mixture. c: (n,), eps: (n, L), light: (L,) -> (n,)"""
    D = (c[:, None] * eps).sum(0)
    absorbed = 1 - 10 ** (-D)
    share = np.where(D > 1e-12, c[:, None] * eps / np.maximum(D, 1e-12), 0.0)
    return (light * share * absorbed).sum(1) * dL
def expose(c_init, eps, light, hours, phi, dt=0.1):
    c = np.array(c_init, float); out = [c.copy()]
    for _ in range(int(round(hours / dt))):
        c = np.maximum(c - dt * phi * rate(c, eps, light), 0); out.append(c.copy())
    return np.array(out)
def t_frac(c_init, eps, light, phi, frac=0.1, hmax=2000, dt=0.1):
    c = np.array(c_init, float); t = 0.0
    while c[0] > frac * c_init[0] and t < hmax:
        c = np.maximum(c - dt * phi * rate(c, eps, light), 0); t += dt
    return t

# ---------- calibrate phi: beet red, 90% bleached in 4 days x 8 h of full sun ----------
C0 = 0.8
lo, hi = 1e-3, 100.0
for _ in range(40):
    mid = np.sqrt(lo * hi)
    if t_frac([C0], DYES["beet"][None], SUN, mid, hmax=200) > 32: lo = mid
    else: hi = mid
PHI = np.sqrt(lo * hi)

# ---------- 1: Herschel's table follows from "absorbed light bleaches" ----------
BANDS = {"blue": (400, 490), "green": (490, 560), "yellow": (560, 590), "orange": (590, 620), "red": (620, 700)}
def band_light(lo_, hi_):
    s = ((L >= lo_) & (L < hi_)).astype(float); return s / (s.sum() * dL)   # equal power in every band
def fastest(dye):
    r = {b: rate(np.array([0.3]), DYES[dye][None], band_light(*v))[0] for b, v in BANDS.items()}
    return max(r, key=r.get), r
fy, ry = fastest("turmeric"); fb, rb = fastest("blue"); fp, rp = fastest("pink")
check(1, "each dye is bleached fastest by the light it absorbs, which reproduces Herschel's summary",
      fy == "blue" and fb in ("red", "orange", "yellow") and fp in ("yellow", "green"),
      f"yellow dye -> {fy} light, blue dye -> {fb}, pink -> {fp}")

# ---------- 2: Vogel's red tincture behind blue and red glass ----------
BLUE_GLASS = band(450, 35); RED_GLASS = 1 / (1 + np.exp(-(L - 610) / 8))
rb_ = rate(np.array([0.3]), DYES["beet"][None], SUN * BLUE_GLASS)[0]
rr_ = rate(np.array([0.3]), DYES["beet"][None], SUN * RED_GLASS)[0]
check(2, "a red dye bleaches behind blue glass but hardly behind red glass (Vogel's observation)",
      rb_ > 5 * rr_, f"bleach rate behind blue glass {rb_:.4f}, behind red glass {rr_:.5f} (x{rb_/max(rr_,1e-12):.0f})")

# ---------- 3: a positive gives a positive ----------
H, W = 160, 220
yy, xx = np.mgrid[0:H, 0:W].astype(float)
def leaf_mask():
    m = np.zeros((H, W), np.uint8)
    s = np.linspace(0, 1, 80)
    half = 48 * np.sin(np.pi * s) ** 0.8 * (1 - 0.25 * s)
    xs_ = 25 + 170 * s
    cv2.fillPoly(m, [np.vstack([np.c_[xs_, 80 - half], np.c_[xs_[::-1], 80 + half[::-1]]]).astype(np.int32)], 1)
    cv2.line(m, (5, 80), (195, 80), 2, 2)                                    # midrib and stalk: thicker, shield more
    for k in range(1, 8):
        x0 = 25 + 21 * k; w_ = 48 * np.sin(np.pi * (x0 - 25) / 170) ** 0.8
        for sg in (-1, 1):
            cv2.line(m, (x0, 80), (int(x0 + 16), int(80 + sg * 0.85 * w_)), 2, 1)
    return m.astype(float)
leaf = leaf_mask()
positive = 0.08 + 0.92 * (0.5 + 0.5 * np.sin(xx / 18) * np.cos(yy / 23))   # transmission of a positive transparency
positive[:, :30] = 0.05; positive[:, -30:] = 1.0
DOSE_H = 40.0
def dose_curve(dyes, c_init, hours=DOSE_H, steps=81):
    """concentrations after exposure to full sun scaled by transmission T, as a table over T"""
    eps = np.array([DYES[d] for d in dyes])
    Ts = np.linspace(0, 1, steps); tab = []
    for T in Ts:
        tab.append(expose(c_init, eps, SUN * T, hours, PHI, dt=0.25)[-1])
    return Ts, np.array(tab)
Ts, tab = dose_curve(["beet"], [C0])
c_img = np.interp(positive, Ts, tab[:, 0])
rk = lambda a: np.argsort(np.argsort(a.ravel())).astype(float)
corr = float(np.corrcoef(rk(c_img), rk(1 - positive))[0, 1])          # rank correlation: the curve is not linear
check(3, "under a positive transparency the dye stays where the positive is dark, so the print is a positive",
      corr > 0.95, f"rank correlation of remaining dye with the positive's darkness {corr:.3f}")

# ---------- 4: exposure times, and thick coats ----------
t_beet = t_frac([C0], DYES["beet"][None], SUN, PHI)
t_turm = t_frac([C0], DYES["turmeric"][None], SUN, PHI)
t_thin = t_frac([0.2], DYES["beet"][None], SUN, PHI); t_thick = t_frac([1.6], DYES["beet"][None], SUN, PHI)
check(4, "with phi fitted to beet red, other dyes and coat thicknesses take their own number of sunny days; a thick coat takes longer than its share",
      abs(t_beet - 32) < 0.5 and t_thick > t_thin and t_thick / t_thin < 8 and t_thick / t_thin > 1.2,
      f"90% bleach: beet {t_beet:.1f} h (fitted), turmeric {t_turm:.1f} h; coat 0.2 -> {t_thin:.1f} h, coat 1.6 -> {t_thick:.1f} h (8x the dye, x{t_thick/t_thin:.1f} the time)")

# ---------- 5: a mixed emulsion changes colour as one part goes first ----------
mix = expose([0.5, 0.5], np.array([DYES["turmeric"], DYES["blue"]]), SUN, 16, PHI, dt=0.25)
ratio0, ratio1 = mix[0, 0] / mix[0, 1], mix[-1, 0] / max(mix[-1, 1], 1e-9)
c_mix0 = rgb({"turmeric": mix[0, 0], "blue": mix[0, 1]}); c_mix1 = rgb({"turmeric": mix[-1, 0], "blue": mix[-1, 1]})
check(5, "a green made of a yellow and a blue dye drifts in colour because the two bleach at different speeds",
      abs(np.log(ratio1 / ratio0)) > 0.3,
      f"yellow:blue {ratio0:.2f} -> {ratio1:.2f} after 16 h; rgb {np.round(c_mix0, 2)} -> {np.round(c_mix1, 2)}")

# ---------- 6: it cannot be fixed ----------
WINDOW = 0.08                                          # indoor display light, share of full sun (ours)
img_c = c_img.copy(); contrasts = []
days = [0, 30, 90, 180, 365]
dark_px, light_px = positive < 0.1, positive > 0.95
cd, cl = float(img_c[dark_px].mean()), float(img_c[light_px].mean())
state = np.array([cd, cl])
prev = 0
for d in days:
    hours = (d - prev) * 8 * WINDOW; prev = d
    for i in range(2):
        state[i] = expose([state[i]], DYES["beet"][None], SUN, hours, PHI, dt=max(hours / 200, 0.05))[-1][0] if hours > 0 else state[i]
    contrasts.append(state[0] - state[1])
mono = all(a > b for a, b in zip(contrasts, contrasts[1:]))
check(6, "the finished print stays light-sensitive: on display its image keeps fading",
      mono and contrasts[-1] < 0.3 * contrasts[0],
      "dye contrast at " + ", ".join(f"{d} d: {c:.3f}" for d, c in zip(days, contrasts)) + f" (display light {WINDOW:.0%} of sun, 8 h/day)")

# ---------- 7: pH changes the colour, and which glass bleaches it ----------
res = {}
for pH in (3, 10):
    e = anthocyanin(pH)[None]
    res[pH] = (rate(np.array([0.3]), e, SUN * BLUE_GLASS)[0], rate(np.array([0.3]), e, SUN * RED_GLASS)[0])
DYES["acid"] = anthocyanin(3); DYES["alkali"] = anthocyanin(10)
ca, cb = rgb({"acid": 0.5}), rgb({"alkali": 0.5})
check(7, "the same berry juice is red when acid and blue when alkaline, and the glass that bleaches it swaps",
      ca[0] > ca[2] and cb[2] > cb[0] and res[3][0] > res[3][1] and res[10][1] > res[10][0],
      f"pH 3 rgb {np.round(ca, 2)}, blue/red glass rates {res[3][0]:.4f}/{res[3][1]:.4f}; pH 10 rgb {np.round(cb, 2)}, {res[10][0]:.4f}/{res[10][1]:.4f}")

# ---------- 8: tone scale: a thicker coat holds a longer scale ----------
wedge = np.linspace(0.05, 1.0, 12)
def scale(c_init):
    Ts_, tb = dose_curve(["beet"], [c_init], steps=41)
    rem = np.interp(wedge, Ts_, tb[:, 0])
    dens = 2 * rem * DYES["beet"].max()
    return rem, dens
rem1, d1 = scale(0.4); rem2, d2 = scale(1.6)
mono8 = bool(np.all(np.diff(rem1) <= 1e-9) and np.all(np.diff(rem2) <= 1e-9))
steps_seen = lambda r: int((np.abs(np.diff(r)) > 0.02).sum())      # steps that differ by 0.02 of dye
check(8, "print density falls steadily along a step wedge; a thin coat is burnt out over more steps, a thick one separates more of them",
      mono8 and steps_seen(rem2) > steps_seen(rem1),
      f"distinguishable steps (of 11): thin coat {steps_seen(rem1)}, thick coat {steps_seen(rem2)}")

# ---------- picture ----------
prints = {}
for dye in ("beet", "turmeric", "spinach"):
    Ts_, tb = dose_curve([dye], [1.6], hours=DOSE_H, steps=41)      # a thick coat for the picture
    trans = np.where(leaf > 1.5, 0.02, np.where(leaf > 0.5, 0.2, 1.0))   # a laid-on leaf: thin lamina lets some light through, veins less (ours)
    trans_pos = positive
    prints[dye] = (np.interp(trans, Ts_, tb[:, 0]), np.interp(trans_pos, Ts_, tb[:, 0]))
fig = plt.figure(figsize=(12.8, 7.2), dpi=100); fig.patch.set_facecolor("#efe9dc")
for i, dye in enumerate(("beet", "turmeric", "spinach")):
    ax = fig.add_axes([0.01 + 0.2 * i, 0.55, 0.19, 0.38]); ax.imshow(rgb({dye: prints[dye][0]})); ax.axis("off")
    ax.set_title(f"{dye}: leaf laid on, {DOSE_H:.0f} h sun", fontsize=8)
    ax = fig.add_axes([0.01 + 0.2 * i, 0.12, 0.19, 0.38]); ax.imshow(rgb({dye: prints[dye][1]})); ax.axis("off")
    ax.set_title(f"{dye}: under a positive", fontsize=8)
ax = fig.add_axes([0.64, 0.58, 0.34, 0.34])
for n, col in [("turmeric", "#d8a500"), ("blue", "#2b5fbf"), ("pink", "#c0508a"), ("beet", "#a0103a"), ("spinach", "#3a7d2a")]:
    ax.plot(L, DYES[n], color=col, label=n)
ax.plot(L, SUN / SUN.max(), "k:", lw=1, label="sun")
ax.plot(L, BLUE_GLASS, color="#2b5fbf", ls="--", lw=0.8); ax.plot(L, RED_GLASS, color="#c03030", ls="--", lw=0.8)
ax.set_xlabel("wavelength (nm)", fontsize=7); ax.set_title("dye absorption, sun, blue and red glass", fontsize=8); ax.legend(fontsize=6); ax.tick_params(labelsize=6)
ax = fig.add_axes([0.66, 0.12, 0.14, 0.32])
tt = np.arange(mix.shape[0]) * 0.25
ax.plot(tt, mix[:, 0], color="#d8a500", label="yellow"); ax.plot(tt, mix[:, 1], color="#2b5fbf", label="blue")
ax.set_xlabel("hours of sun", fontsize=7); ax.set_title("mixed green emulsion", fontsize=8); ax.legend(fontsize=6); ax.tick_params(labelsize=6)
ax = fig.add_axes([0.85, 0.12, 0.13, 0.32])
ax.plot(days, contrasts, "o-", color="#a0103a"); ax.set_xlabel("days on display", fontsize=7); ax.set_title("unfixed: image fades", fontsize=8); ax.tick_params(labelsize=6)
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
check(9, "render is not blank", float(pix.std()) > 15, f"pixel std {pix.std():.1f}")
el = time.time() - T0
check(10, "runs in reasonable time", el < 300, f"{el:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
