"""Rain shadows and foehn winds: carry air parcels over a heightmap and let them rain on the way up.

Maps look right when the windward side of a range is wet and the lee side dry. Here that comes from parcel
physics, not from a hand-made rule. Each row of the map is a stream of air blowing from the ocean in the west:

- over the sea the parcel takes the sea temperature and is moistened toward 80% relative humidity;
- over land it follows the ground. Going up it cools at the dry adiabatic rate g / c_pd; whenever its vapour
  exceeds saturation the excess condenses, falls as rain on that cell, and its latent heat L dw / c_pd warms the
  parcel (saturation adjustment). Going down it warms at the dry rate (all condensate has already fallen);
- saturation follows Clausius-Clapeyron with constant L: e_s = e0 exp(L / R_v (1/T0 - 1/T)), mixing ratio
  w_s = eps e_s / (p - e_s); the parcel carries its own pressure, changed hydrostatically: dp = -p g dz / (R_d T).

Constants g, L, R_d, R_v, eps, c_pd are the ones listed on Wikipedia's Lapse rate page; e0 = 6.11 hPa at 0 C and
p0 = 1013.25 hPa at sea level are our assumptions. All code is our own.

Run: python3 rain_shadow.py --out rain_shadow.png      (numpy + matplotlib, a few seconds)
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
ap.add_argument("--out", default="rain_shadow.png")
ap.add_argument("--seed", type=int, default=3)
args = ap.parse_args()

g, L, Rd, Rv, eps, cpd = 9.8067, 2.501e6, 287.0, 461.5, 0.622, 1003.5
E0, TK0, P0 = 611.0, 273.15, 101325.0

def es(T):            # Pa
    return E0 * np.exp(L / Rv * (1 / TK0 - 1 / T))
def ws(T, p):         # kg/kg
    e = es(T); return eps * e / (p - e)
def gamma_w(T, p):    # K/m, the saturated adiabatic lapse rate formula (terms as on the Lapse rate page)
    r = ws(T, p)
    return g * (1 + L * r / (Rd * T)) / (cpd + L * L * r * eps / (Rd * T * T))

def adjust(T, w, p):
    """Saturation adjustment: condense the excess vapour, warming the parcel. Returns T, w, condensed."""
    T = np.array(T, float); w = np.array(w, float); c = np.zeros_like(T)
    m = w > ws(T, p)
    if m.any():
        Ti, wi, pi = T[m], w[m], p[m]
        Tx = Ti.copy()
        for _ in range(8):                                 # Newton on f(Tx) = Tx - Ti - L (wi - ws(Tx)) / c_pd
            s = ws(Tx, pi); ds = s * L / (Rv * Tx * Tx) * pi / (pi - es(Tx))
            Tx = Tx - (Tx - Ti - L * (wi - s) / cpd) / (1 + L * ds / cpd)
        cond = wi - ws(Tx, pi)
        T[m] = Tx; c[m] = cond; w[m] = wi - cond
    return T, w, c

def step(T, w, p, z0, z1, sub=20.0):
    """Move parcels from heights z0 to z1. Returns new T, w, p and the rain (kg per kg of air) they dropped."""
    rain = np.zeros_like(T)
    n = max(int(np.ceil(np.max(np.abs(z1 - z0)) / sub)), 1)
    for k in range(n):
        dz = (z1 - z0) / n
        p = p * np.exp(-g * dz / (Rd * T))                 # hydrostatic, with the parcel's own temperature
        T = T - g / cpd * dz
        T, w, c = adjust(T, w, p)
        rain += c
    return T, w, p, rain

# 1. Dry adiabatic lapse rate g / c_pd.
check(1, "dry adiabatic lapse rate", abs(g / cpd * 1000 - 9.77) < 0.01, f"g / c_pd = {g / cpd * 1000:.3f} K/km (Wikipedia: about 9.8)")

# 2. Clausius-Clapeyron: about 7% more vapour capacity per kelvin.
rates = {tc: 100 * (es(TK0 + tc + 0.5) / es(TK0 + tc - 0.5) - 1) for tc in (0, 15, 30)}
check(2, "saturation vapour pressure grows about 7% per kelvin", all(6.0 < r < 7.6 for r in rates.values()),
      ", ".join(f"{t} C: {r:.2f}%/K" for t, r in rates.items()) + f"; e_s(20 C) = {es(TK0 + 20) / 100:.2f} hPa")

# 3. The parcel scheme's moist lapse rate equals the formula; ICAO's typical 3.6-9.2 K/km holds for -10..20 C.
rows = []
for tc in (-10, 0, 10, 20, 30):
    T = np.array([TK0 + tc]); p = np.array([95000.0]); w = ws(T, p)
    T2, _, p2, _ = step(T, w, p, np.array([0.0]), np.array([20.0]), sub=0.5)
    num = (T - T2)[0] / 20.0; fm = gamma_w((T[0] + T2[0]) / 2, np.sqrt(p[0] * p2[0]))
    rows.append((tc, num * 1000, fm * 1000))
check(3, "moist lapse rate: parcel scheme = formula", all(abs(a - b) < 0.02 * b for _, a, b in rows) and all(3.6 <= a <= 9.2 for t, a, _ in rows if t <= 20),
      ", ".join(f"{t} C: {a:.2f} vs {b:.2f} K/km" for t, a, b in rows) + " within 2% (the formula takes w_s as eps e/p; the scheme uses eps e/(p - e)); inside ICAO's 3.6-9.2 up to 20 C, below it at 30 C")

# 4. Cloud base: lift 20 C air at 70% humidity; compare with Espy's rule of thumb, about 125 m per K of dew point spread.
T = np.array([TK0 + 20.0]); p = np.array([P0]); w = 0.7 * ws(T, p); z = 0.0; lcl = None
while lcl is None:
    T2, w2, p2, c = step(T, w, p, np.array([z]), np.array([z + 5.0]), sub=5.0)
    if c[0] > 0: lcl = z
    T, w, p, z = T2, w2, p2, z + 5.0
e_act = 0.7 * ws(TK0 + 20.0, P0) / (eps + 0.7 * ws(TK0 + 20.0, P0)) * P0     # vapour pressure of the start air
Td = 1 / (1 / TK0 - Rv / L * np.log(e_act / E0)) - TK0
check(4, "cloud base near Espy's 125 m per K", abs(lcl - 125 * (20 - Td)) < 0.12 * 125 * (20 - Td),
      f"saturation reached at {lcl:.0f} m; dew point {Td:.2f} C, 125 x {20 - Td:.2f} = {125 * (20 - Td):.0f} m")

# 5. One parcel over a 2.5 km ridge: rain on the way up, warmer at sea level on the far side (foehn).
xs = np.linspace(-80e3, 80e3, 321); h = 2500 * np.exp(-(xs / 25e3) ** 2)
T = np.array([TK0 + 20.0]); p = np.array([P0]); w = 0.8 * ws(T, p); rain1 = np.zeros(len(xs))
Tline = [T[0]]
for i in range(1, len(xs)):
    T, w, p, c = step(T, w, p, np.array([h[i - 1]]), np.array([h[i]]))
    rain1[i] = c[0]; Tline.append(T[0])
Tline = np.array(Tline); up = xs <= 0
warm = Tline[-1] - Tline[0]; predicted = L * rain1.sum() / cpd
check(5, "foehn: the lee is warmer by the latent heat of the rain", abs(warm - predicted) < 0.02 * predicted and rain1[~up].sum() == 0,
      f"{1000 * rain1.sum():.2f} g/kg rained out, all on the windward side; back at sea level {warm:.2f} K warmer, L dw / c_pd = {predicted:.2f} K")

# The map: 200 x 160 cells of 4 km, ocean on the west, a north-south range plus hills.
rng = np.random.default_rng(args.seed)
NY, NX, DX = 160, 200, 4000.0
yy, xx = np.mgrid[0:NY, 0:NX].astype(float)
def fbm(oct=5):
    out = np.zeros((NY, NX)); amp = 1.0; f = 2 * np.pi / 120
    for _ in range(oct):
        th = rng.uniform(0, 2 * np.pi, 5); ph = rng.uniform(0, 2 * np.pi, 5)
        out += amp * sum(np.sin(f * (xx * np.cos(t) + yy * np.sin(t)) + p) for t, p in zip(th, ph)) / 5
        amp *= 0.5; f *= 2
    return out
coast_x = 45 + 10 * np.sin(yy / 23) + 6 * fbm(3)
ridge_x = 95 + 14 * np.sin(yy / 31 + 1)
height = np.where(xx > coast_x, 150 + 2600 * np.exp(-((xx - ridge_x) / 13) ** 2) * (0.75 + 0.25 * np.sin(yy / 9)) + 350 * fbm() + 4 * (xx - coast_x), -50.0)
height = np.where(xx > coast_x, np.maximum(height, 5.0), height)
z = np.maximum(height, 0.0)
SST = TK0 + 24 - 6 * yy / NY                                   # warmer sea in the south

def run(zmap, sst, ocean, east=False):
    """Parcels enter at the upwind edge with 60% humidity and blow across every row."""
    cols = list(range(NX))[::-1] if east else list(range(NX))
    c0 = cols[0]
    T = sst[:, c0].copy(); p = np.full(NY, P0) * np.exp(-g * zmap[:, c0] / (Rd * T)); w = 0.6 * ws(T, p); w_in = w.sum()
    rain = np.zeros_like(zmap); temp = np.zeros_like(zmap); evap = 0.0
    for a, b in zip([None] + cols[:-1], cols):
        if a is not None:
            T, w, p, c = step(T, w, p, zmap[:, a], zmap[:, b]); rain[:, b] += c
        sea = ocean[:, b]
        tgt = 0.8 * ws(sst[:, b], p)
        add = np.where(sea, np.maximum(tgt - w, 0) * 0.3, 0.0)
        evap += add.sum(); w = w + add; T = np.where(sea, sst[:, b], T)
        temp[:, b] = T
    return rain, temp, evap, w.sum(), w_in
ocean = height <= 0
rain, temp, evap, outflow, inflow = run(z, SST, ocean)
check(6, "water budget closes", abs(inflow + evap - rain.sum() - outflow) < 1e-12 * (inflow + evap),
      f"inflow {inflow:.4f} + evaporation {evap:.4f} = rain {rain.sum():.4f} + outflow {outflow:.4f} (kg/kg summed over parcels)")

# 7. Windward vs lee: rain within 60 km upwind and downwind of each row's crest.
crest = np.argmax(np.where(xx > coast_x, height, -1), axis=1)
wind_r = np.array([rain[j, max(c - 15, 0):c].sum() for j, c in enumerate(crest)])
lee_r = np.array([rain[j, c + 1:c + 16].sum() for j, c in enumerate(crest)])
ratio = wind_r.sum() / max(lee_r.sum(), 1e-12)
check(7, "rain shadow: the lee of the range is dry", ratio > 5,
      f"rain within 60 km upwind of the crest {wind_r.sum():.4f}, within 60 km downwind {lee_r.sum():.2e} (ratio "
      + (f"{ratio:.1f}" if ratio < 1e4 else "over 10^4") + "; South Island: about 6300-8900 mm a year west vs under 760 mm east)")

# 8. Foehn on the map: on the lee side the ground air is warmer than on the windward side at the same height.
diffs = []
for j in range(NY):
    c = crest[j]
    for band in (300, 600, 900):
        wi = np.where((np.arange(NX) < c) & ~ocean[j] & (np.abs(z[j] - band) < 100))[0]
        le = np.where((np.arange(NX) > c) & (np.abs(z[j] - band) < 100))[0]
        if len(wi) and len(le): diffs.append(temp[j, le].mean() - temp[j, wi].mean())
diffs = np.array(diffs)
check(8, "lee side warmer at the same height", (diffs > 0).mean() > 0.9,
      f"{len(diffs)} row-and-height pairs: lee minus windward {np.mean(diffs):.2f} K on average, warmer in {100 * (diffs > 0).mean():.0f}%")

# 9. Wind from the east over the mirrored map gives the mirrored rain, bit for bit.
rain_m, _, _, _, _ = run(z[:, ::-1], SST[:, ::-1], ocean[:, ::-1], east=True)
check(9, "mirror test", np.array_equal(rain_m[:, ::-1], rain), "east wind on the flipped map = flipped west-wind rain, exactly")

# Render.
mm = rain * 1e3
fig = plt.figure(figsize=(16, 9), facecolor="#f4f1ea")
ax = fig.add_axes([0.02, 0.36, 0.30, 0.56])
from matplotlib.colors import LightSource
ls = LightSource(315, 40)
land_rgb = plt.cm.gist_earth(np.clip(z / 3200 * 0.6 + 0.35, 0, 1))[:, :, :3]
rgb = np.where(ocean[..., None], np.array([0.17, 0.36, 0.6]), ls.shade_rgb(land_rgb, height, vert_exag=0.004, blend_mode="soft"))
ax.imshow(rgb, origin="lower"); ax.set_title("terrain, wind from the west"); ax.axis("off")
ax.annotate("", xy=(30, 150), xytext=(5, 150), arrowprops=dict(arrowstyle="->", color="white", lw=2))
ax = fig.add_axes([0.34, 0.36, 0.30, 0.56])
im = ax.imshow(np.where(ocean, np.nan, mm), origin="lower", cmap="YlGnBu"); ax.contour(z, levels=[1000, 2000], colors="#6b4f2a", linewidths=0.6)
ax.set_title("rain dropped by passing parcels (g per kg of air)"); ax.axis("off"); fig.colorbar(im, ax=ax, fraction=0.04)
ax = fig.add_axes([0.66, 0.36, 0.30, 0.56])
im = ax.imshow(np.where(ocean, np.nan, temp - TK0), origin="lower", cmap="coolwarm"); ax.contour(z, levels=[1000, 2000], colors="k", linewidths=0.5)
ax.set_title("ground air temperature (C)"); ax.axis("off"); fig.colorbar(im, ax=ax, fraction=0.04)
ax = fig.add_axes([0.05, 0.07, 0.40, 0.22])
ax.fill_between(xs / 1e3, 0, h, color="#b08d57", alpha=0.6); ax.set_ylabel("height (m)"); ax.set_xlabel("km")
ax2 = ax.twinx(); ax2.plot(xs / 1e3, Tline - TK0, color="#c92a2a"); ax2.set_ylabel("parcel T (C)", color="#c92a2a")
ax.bar(xs / 1e3, rain1 / rain1.max() * 1500, width=0.5, color="#1c7ed6", alpha=0.8)
ax.set_title(f"one parcel over a 2.5 km ridge: rain (blue) only on the way up, {warm:.1f} K warmer after")
ax = fig.add_axes([0.55, 0.07, 0.40, 0.22])
tc = np.linspace(-20, 35, 100)
ax.plot(tc, [gamma_w(TK0 + t, P0) * 1000 for t in tc], color="#1c7ed6", label="saturated, sea level")
ax.plot(tc, [gamma_w(TK0 + t, 70000.0) * 1000 for t in tc], "--", color="#1c7ed6", label="saturated, 700 hPa")
ax.axhline(g / cpd * 1000, color="#c92a2a", label="dry"); ax.set_xlabel("temperature (C)"); ax.set_ylabel("K per km"); ax.legend(fontsize=8)
ax.set_title("lapse rates"); ax.grid(alpha=0.3)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())
from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(10, "render is not blank", sd > 15, f"{args.out}: pixel std {sd:.1f}, {time.time() - T0:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
