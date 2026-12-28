"""Gold leaf and gilding: beating a bar to leaf, thin-film colour of leaf, laying overlapping leaves, burnish, shell gold.

Source read: Wikipedia, Gold leaf (leaf is usually around 0.1 um thick; the rolled bar is about 25 um; the ribbon
is cut into 2.5 cm squares, beaten in a cutch of about 150 skins, cut into four, beaten in a shoder of about
1,500 skins to a 13 cm square, then beaten in a mould of about 1,500 pieces to a roughly 15 cm circle; sold as
8.6 cm squares in books of 25; 23 karat is most common; Kinkaku-ji's leaf is 0.5 um; water gilding is the most
highly regarded kind; tezhip uses leaf crushed in honey or gum arabic).

Our models and numbers (not the source's): volume conservation through the beating stages; light through a
gold film by the characteristic-matrix (Airy) formula for one absorbing layer in air, with rough refractive
indices for gold that we typed in, so colours are qualitative; positional jitter when laying leaves; a Beckmann
highlight lobe for burnished vs matte gold; shell gold flakes as a Poisson coverage process.
Run: python gold_leaf.py --out gold_leaf.png
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="gold_leaf.png"); args = ap.parse_args()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)
rng = np.random.default_rng(7)

# ---------------- 1. beating: volume is conserved, so thickness falls with area ----------------
t_bar = 25.0                                        # um, from the source
a_cutch = 2.5 ** 2                                  # cm^2
a_quarter = a_cutch / 4
a_shoder = 13.0 ** 2
a_mould = np.pi * 7.5 ** 2
t_shoder = t_bar * a_quarter / a_shoder
t_mould_whole = t_shoder * a_shoder / a_mould      # shoder leaf goes into the mould whole
t_mould_quart = t_shoder * (a_shoder / 4) / a_mould  # or quartered again (the source doesn't say)
check(1, "beating conserves the gold's volume, so the stages in the source land the leaf around the quoted 0.1 um",
      t_mould_quart < 0.1 < t_mould_whole,
      f"25 um x 1.25 cm square -> 13 cm square: {t_shoder:.3f} um; into a 15 cm circle {t_mould_whole:.3f} um if whole, "
      f"{t_mould_quart:.3f} um if quartered again; quoted 0.1 um lies between")

# ---------------- thin-film optics of a gold layer in air ----------------
lam = np.linspace(400, 700, 61)                    # nm
# rough complex index of gold that we typed in, not a measurement: (wavelength nm, n, k)
tab = np.array([[400, 1.66, 1.96], [450, 1.40, 1.88], [500, 0.97, 1.87], [550, 0.43, 2.45],
                [600, 0.25, 2.98], [650, 0.17, 3.40], [700, 0.16, 3.90]])
N_AU = np.interp(lam, tab[:, 0], tab[:, 1]) - 1j * np.interp(lam, tab[:, 0], tab[:, 2])   # n - ik, the sign that absorbs for this matrix

def film(d_nm, layers=1):
    """Reflectance and transmittance of `layers` gold films, each d_nm thick, stacked with no gap, in air."""
    R = np.zeros_like(lam); T = np.zeros_like(lam)
    for i, (l, nc) in enumerate(zip(lam, N_AU)):
        M = np.eye(2, dtype=complex)
        for _ in range(layers):
            dl = 2 * np.pi * nc * d_nm / l
            M = M @ np.array([[np.cos(dl), 1j * np.sin(dl) / nc], [1j * nc * np.sin(dl), np.cos(dl)]])
        B, C = M @ np.array([1.0, 1.0])
        r = (B - C) / (B + C); t = 2 / (B + C)
        R[i] = abs(r) ** 2; T[i] = abs(t) ** 2
    return R, T

def rgb(spec):
    bands = [(600, 700), (500, 600), (400, 500)]
    return np.array([spec[(lam >= a) & (lam <= b)].mean() for a, b in bands])

R1, T1 = film(100)
peak = float(lam[np.argmax(T1)])
check(2, "a 0.1 um leaf held to the light passes blue-green and reflects mostly red and yellow, so it looks gold in front and green behind",
      480 <= peak <= 540 and R1[lam >= 600].mean() > R1[lam <= 480].mean() + 0.2,
      f"transmission peaks at {peak:.0f} nm ({T1.max() * 100:.2f}%); reflectance red {R1[lam >= 600].mean():.2f} vs blue {R1[lam <= 480].mean():.2f}")

# 3. thick leaf goes opaque at the absorption rate 4 pi k / lambda
ds = np.array([60, 100, 200, 300, 500.0])
Ts = np.array([film(d)[1][lam == 500][0] for d in ds])
slope = -np.polyfit(ds[2:], np.log(Ts[2:]), 1)[0]
pred = 4 * np.pi * abs(N_AU[lam == 500][0].imag) / 500
check(3, "thicker leaf transmits exponentially less, at the rate 4 pi k / lambda once interference fades; Kinkaku-ji's 0.5 um leaf is opaque",
      np.all(np.diff(Ts) < 0) and abs(slope / pred - 1) < 0.05 and Ts[-1] < 1e-4,
      f"at 500 nm: 0.06 / 0.1 / 0.2 / 0.3 / 0.5 um transmit {', '.join(f'{x:.1e}' for x in Ts)}; fitted decay {slope * 1e3:.1f} /um vs 4 pi k/lambda {pred * 1e3:.1f} /um")

# 7. overlaps: double leaf reflects the same, transmits about T squared
R2, T2 = film(100, 2)
dR = float(np.abs(R2 - R1).max()); ratio = float((T2 / T1 ** 2)[lam == 520][0])
check(7, "where two leaves overlap the front looks the same, but held to the light the overlap shows dark",
      dR < 0.03 and T2[lam == 520][0] < 0.2 * T1[lam == 520][0],
      f"reflectance changes by at most {dR:.3f}; transmission at 520 nm {T1[lam == 520][0] * 100:.2f}% single vs {T2[lam == 520][0] * 100:.3f}% double")

# ---------------- 4. laying leaves on a panel: overlap must beat the jitter ----------------
LEAF = 86.0                                        # mm, from the source
PXM = 1.0                                          # mm per pixel
def lay(overlap, jitter, W=600, Hh=400, trials=40):
    holes = 0; layer_map = None
    step = LEAF - overlap
    for tr in range(trials):
        cnt = np.zeros((Hh, W), np.uint8)
        for y0 in np.arange(-LEAF / 2, Hh, step):
            for x0 in np.arange(-LEAF / 2, W, step):
                jx, jy = rng.normal(0, jitter, 2)
                xa, ya = int(max(0, x0 + jx)), int(max(0, y0 + jy))
                xb, yb = int(min(W, x0 + jx + LEAF)), int(min(Hh, y0 + jy + LEAF))
                if xb > xa and yb > ya: cnt[ya:yb, xa:xb] += 1
        holes += int((cnt == 0).any())
        if tr == 0: layer_map = cnt
    return holes / trials, layer_map
JIT = 2.0
p_small, _ = lay(2.0, JIT); p_big, cover = lay(4 * JIT + 2, JIT)
check(4, "leaves laid by hand wander a little, so the overlap has to be several times that wander or bare gaps open between leaves",
      p_small > 0.3 and p_big == 0.0,
      f"hand jitter {JIT} mm: overlap 2 mm leaves gaps on {p_small:.0%} of panels, overlap {4 * JIT + 2:.0f} mm on {p_big:.0%}")

# ---------------- 5. burnish: water-gilded gold burnished vs matte ----------------
def beckmann(h_angle, m):
    c = np.cos(h_angle); return np.exp(-(np.tan(h_angle) / m) ** 2) / (np.pi * m ** 2 * c ** 4)
ang = np.radians(np.linspace(0, 40, 401))
burn, matt = beckmann(ang, 0.08), beckmann(ang, 0.35)
def fwhm(lobe): return float(np.degrees(ang[np.argmax(lobe < lobe[0] / 2)]))
check(5, "burnishing smooths the gold so its highlight is narrow and bright; matte (oil) gilding spreads it wide",
      burn[0] > 10 * matt[0] and fwhm(burn) < fwhm(matt) / 3,
      f"peak {burn[0]:.0f} vs {matt[0]:.1f}; half-width {fwhm(burn):.1f} deg vs {fwhm(matt):.1f} deg (our roughness 0.08 vs 0.35)")

# ---------------- 6. shell gold (tezhip): crushed leaf flakes cover by Poisson statistics ----------------
S = 400; flake = 20                                # px
cov_sim, cov_th, ns = [], [], [50, 200, 800, 2000]
for n in ns:
    m = np.zeros((S, S), bool)
    for _ in range(n):
        x, y = rng.integers(-flake, S, 2); m[max(0, y):y + flake, max(0, x):x + flake] = True
    cov_sim.append(m.mean()); cov_th.append(1 - np.exp(-n * flake ** 2 / (S + flake) ** 2))
err6 = max(abs(a - b) for a, b in zip(cov_sim, cov_th))
check(6, "crushed-leaf shell gold covers a surface like random flakes: coverage 1 - exp(-n a / A), so the last bare specks need many more flakes",
      err6 < 0.03, f"flakes {ns}: coverage {', '.join(f'{c:.2f}' for c in cov_sim)} vs {', '.join(f'{c:.2f}' for c in cov_th)}")

# 8. front colour from the computed reflectance is a gold hue
c_front = rgb(R1); c_back = rgb(T1) / rgb(T1).max()
hsv = cv2.cvtColor(np.uint8([[np.clip(c_front / c_front.max(), 0, 1) * 255]]), cv2.COLOR_RGB2HSV)[0, 0]
hue = float(hsv[0]) * 2
hsvb = cv2.cvtColor(np.uint8([[np.clip(c_back, 0, 1) * 255]]), cv2.COLOR_RGB2HSV)[0, 0]; hueb = float(hsvb[0]) * 2
check(8, "the computed reflectance renders as a gold hue in front and a green-blue hue behind",
      25 <= hue <= 60 and 90 <= hueb <= 200, f"front hue {hue:.0f} deg, transmitted hue {hueb:.0f} deg")

# ---------------- render ----------------
H, W = 400, 600
yy, xx = np.mgrid[0:H, 0:W].astype(float)
panel = np.zeros((H, W, 3))
# gilded halo with burnished centre and matte ring, punched tooling dots
cx, cy = 300, 210; r = np.hypot(xx - cx, yy - cy)
nz = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 3)
nx_, ny_ = np.gradient(nz)
burnished = r < 150
rough = np.where(burnished, 0.08, 0.35)
tilt = np.where(burnished, 0.02, 0.12)
h_ang = np.abs(np.arctan(np.hypot(nx_, ny_) * tilt * 40 + np.hypot(xx - 250, yy - 160) / 700.0))
spec = np.minimum(beckmann(h_ang, rough) / beckmann(0.0, 0.08), 1.0)
base = c_front / c_front.max()
panel = base * (0.45 + 0.55 * spec[..., None])
dots = (np.abs(r - 160) < 4) & ((np.degrees(np.arctan2(yy - cy, xx - cx)) % 12) < 4)
panel[dots] *= 0.55
panel[r > 175] = (0.55, 0.12, 0.10)                # bole-red ground showing outside
seams = (cover[:H, :W] >= 2)
panel[seams & (r <= 175)] *= 0.98                  # overlaps barely show in front
panel = np.clip(panel, 0, 1)
back = np.where((r <= 175)[..., None], np.where(seams[..., None], (c_back * (T2[lam == 520][0] / T1[lam == 520][0])), c_back) * 0.9, 0.05)
back = np.clip(back, 0, 1)

fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor="#f2ede3")
ax = fig.add_axes([0.01, 0.30, 0.40, 0.64]); ax.imshow(panel); ax.set_title("water-gilded halo: burnished centre, matte ring, punched dots", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.42, 0.30, 0.27, 0.64]); ax.imshow(back); ax.set_title("same leaf held to the light: green, overlaps dark", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.74, 0.58, 0.24, 0.34]); ax.plot(lam, R1, color="#c89020", label="reflect, 0.1 um"); ax.plot(lam, T1 * 20, color="#2a8a6a", label="transmit x20")
ax.plot(lam, T2 * 20, color="#2a8a6a", ls=":", label="two leaves x20"); ax.set_xlabel("wavelength (nm)", fontsize=7); ax.legend(fontsize=6); ax.tick_params(labelsize=6)
ax = fig.add_axes([0.74, 0.12, 0.24, 0.32]); ax.semilogy(ds / 1000, Ts, "o-", color="#2a8a6a"); ax.set_xlabel("leaf thickness (um)", fontsize=7)
ax.set_ylabel("transmission at 500 nm", fontsize=7); ax.tick_params(labelsize=6)
ax = fig.add_axes([0.05, 0.06, 0.28, 0.18]); ax.plot(np.degrees(ang), burn / burn[0], color="#c89020", label="burnished"); ax.plot(np.degrees(ang), matt / burn[0], color="#7a5a20", label="matte")
ax.set_xlabel("half-angle (deg)", fontsize=7); ax.legend(fontsize=6); ax.tick_params(labelsize=6)
ax = fig.add_axes([0.42, 0.06, 0.25, 0.18]); ax.plot(ns, cov_sim, "o", color="#c89020", label="simulated"); ax.plot(ns, cov_th, color="k", lw=0.8, label="1 - exp(-na/A)")
ax.set_xscale("log"); ax.set_xlabel("shell-gold flakes", fontsize=7); ax.legend(fontsize=6); ax.tick_params(labelsize=6)
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
check(9, "render is not blank", float(pix.std()) > 15, f"pixel std {pix.std():.1f}")
el = time.time() - T0
check(10, "runs in reasonable time", el < 300, f"{el:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
