"""Ferrofluid spikes (Rosensweig instability): a hexagonal crest pattern at the capillary wavelength, with hysteresis.

Sources read: Wikipedia, Ferrofluid: in a strong vertical field the surface forms a regular pattern of peaks and
valleys, only above a critical field, where the magnetic energy gain beats surface tension and gravity.
Gollwitzer, Matthies, Richter, Rehberg and Tobiska, "The Surface Topography of a Magnetic Fluid": critical
wavenumber k_c = sqrt(rho g / sigma) (0.629 per mm, wavelength 9.98 mm for APG512a: sigma 30.57 mN/m, rho 1236
kg/m^3, initial susceptibility 1.172), critical magnetization M_c^2 = (2/mu0)(1 + 1/r0) sqrt(g rho sigma) with
r0 = sqrt(mu_c mu_t)/mu0, calculated B_c 17.22 mT, and a hysteretic (subcritical) jump from a flat surface to
hexagons.

Our model (own code, not the paper's): a Swift-Hohenberg pattern equation in units where k_c = 1,
du/dt = eps u - (1 + lap)^2 u + g u^2 - u^3, solved pseudo-spectrally; the quadratic term breaks the up/down symmetry
the way spikes do. Lengths are turned into millimetres with the fluid's k_c.

Run: python3 ferrofluid_spikes.py --out ferrofluid_spikes.png      (numpy + matplotlib, under a minute)
"""
import argparse, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource

T0 = time.time()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        FAILS.append(k)

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="ferrofluid_spikes.png")
args = ap.parse_args()

# [1] the fluid's critical wavenumber
SIG, RHO, G0, CHI = 30.57e-3, 1236.0, 9.81, 1.172
kc = np.sqrt(RHO * G0 / SIG) / 1000                            # per mm
lam = 2 * np.pi / kc
check(1, "k_c = sqrt(rho g / sigma) gives the paper's 0.629 per mm and 9.98 mm", abs(kc - 0.629) < 0.001 and abs(lam - 9.98) < 0.02, f"k_c {kc:.4f} per mm, wavelength {lam:.2f} mm")

N, L = 128, 75.5                                               # grid and box in units of 1/k_c (about 120 mm)
k = 2 * np.pi * np.fft.fftfreq(N, L / N)
KX, KY = np.meshgrid(k, k); K2 = KX ** 2 + KY ** 2; KK = np.sqrt(K2)
def run(eps, g, u0, steps=3000, dt=0.5):
    u = u0.copy(); lin = eps - (1 - K2) ** 2
    for _ in range(steps):
        nl = g * u * u - u ** 3
        u = np.real(np.fft.ifft2((np.fft.fft2(u) + dt * np.fft.fft2(nl)) / (1 - dt * lin)))
    return u
rng = np.random.default_rng(1)
u0 = 0.01 * rng.normal(size=(N, N))

# [2] linear stage: growth rates follow eps - (1 - k^2)^2 and peak at k_c
eps = 0.1
uA = run(eps, 0.0, u0, steps=20, dt=0.1); uB = run(eps, 0.0, uA, steps=20, dt=0.1)
SA, SB = np.abs(np.fft.fft2(uA)), np.abs(np.fft.fft2(uB))
bins = np.linspace(0.3, 1.7, 15); rate_m, rate_t = [], []
for b0, b1 in zip(bins[:-1], bins[1:]):
    m = (KK >= b0) & (KK < b1)
    rate_m.append(np.log(SB[m].sum() / SA[m].sum()) / 2.0)
    kb = KK[m]
    amp = (1 / (1 - 0.1 * (eps - (1 - kb ** 2) ** 2))) ** 20     # the semi-implicit step's own linear response over 20 steps
    rate_t.append(np.log(np.sum(amp * SA[m]) / SA[m].sum()) / 2.0)
rate_m, rate_t = np.array(rate_m), np.array(rate_t)
kpk = 0.5 * (bins[:-1] + bins[1:])[rate_m.argmax()]
check(2, "early growth follows eps - (1 - k^2)^2 (as the time step applies it) and is fastest at k_c", np.abs(rate_m - rate_t).max() < 0.01 and abs(kpk - 1) < 0.1,
      f"fastest band at k = {kpk:.2f} k_c; largest gap to the formula {np.abs(rate_m - rate_t).max():.1e}")

H = run(0.1, 1.0, u0)                                          # with the quadratic term: spikes
S = run(0.1, 0.0, u0)                                          # without it: stripes

def spikes(u):
    m = (u > np.roll(u, 1, 0)) & (u > np.roll(u, -1, 0)) & (u > np.roll(u, 1, 1)) & (u > np.roll(u, -1, 1)) & \
        (u > np.roll(np.roll(u, 1, 0), 1, 1)) & (u > np.roll(np.roll(u, -1, 0), -1, 1)) & (u > np.roll(np.roll(u, 1, 0), -1, 1)) & (u > np.roll(np.roll(u, -1, 0), 1, 1)) & (u > 0.5 * u.max())
    return np.argwhere(m) * (L / N)
def psi6(P):
    out, nn = [], []
    for i, p in enumerate(P):
        d = (P - p + L / 2) % L - L / 2
        r = np.hypot(d[:, 0], d[:, 1]); r[i] = 1e9
        j = np.argsort(r)[:6]
        nn.append(np.median(r[j]))
        out.append(abs(np.mean(np.exp(6j * np.arctan2(d[j, 1], d[j, 0])))))
    return float(np.mean(out)), float(np.median(nn))
skewH = float(((H - H.mean()) ** 3).mean() / H.std() ** 3); skewS = float(((S - S.mean()) ** 3).mean() / S.std() ** 3)
P = spikes(H); ps6, nnd = psi6(P)

# [3, 4] hexagons with spikes up vs stripes
check(3, "with the up/down asymmetry the surface forms spikes in a hexagonal arrangement", ps6 > 0.8 and skewH > 0.5, f"{len(P)} spikes, hexagonal order {ps6:.2f}, height skew {skewH:.2f}")
check(4, "without it the same equation makes stripes, symmetric up and down", abs(skewS) < 0.05, f"height skew {skewS:.1e}")

# [5] spike spacing: a hexagonal lattice of crests made of waves at k_c has spacing 4 pi / (sqrt 3 k_c)
a_pred = 4 * np.pi / np.sqrt(3)
check(5, "neighbouring spikes are 4 pi / (sqrt 3 k_c) apart, about 11.5 mm for this fluid", abs(nnd / a_pred - 1) < 0.05,
      f"median spacing {nnd:.2f} / k_c vs {a_pred:.2f}; {nnd / kc:.1f} mm vs {a_pred / kc:.1f} mm")

# [6] hysteresis: just below threshold the spikes survive, but a flat surface stays flat
Hdown = run(-0.02, 1.0, H); Flat = run(-0.02, 1.0, u0)
check(6, "at eps = -0.02 existing spikes persist while a flat surface stays flat (hysteresis)", Hdown.std() > 0.2 and Flat.std() < 1e-6, f"spiky start keeps amplitude {Hdown.std():.3f}; flat start decays to {Flat.std():.1e}")

# [7] onset from a flat surface happens only above eps = 0
amps = {e: run(e, 1.0, u0, steps=1500).std() for e in (-0.05, -0.01, 0.02, 0.05)}
check(7, "from a flat surface, spikes grow only above the linear threshold eps = 0", amps[-0.05] < 1e-6 and amps[-0.01] < 1e-4 and amps[0.02] > 0.1 and amps[0.05] > 0.1,
      ", ".join(f"eps {e:+.2f}: {v:.1e}" for e, v in amps.items()))

# [8] critical field from the paper's formula with a linear magnetization law
mu0 = 4e-7 * np.pi
r0 = 1 + CHI                                                   # chord = tangent permeability for a linear law
Mc = np.sqrt(2 / mu0 * (1 + 1 / r0) * np.sqrt(G0 * RHO * SIG))
Bc = mu0 * (Mc / CHI + Mc)                                     # induction just outside the flat surface
check(8, "the paper's critical-magnetization formula with a linear law gives B_c within 15% below its 17.22 mT", 0.85 * 17.22 < Bc * 1000 < 17.22,
      f"M_c {Mc:.0f} A/m, B_c {Bc * 1000:.2f} mT (the paper uses the fluid's real, saturating magnetization curve)")

# ---------- render ----------
fig = plt.figure(figsize=(16, 9), facecolor="#0b0b0d")
ax = fig.add_axes([0.0, 0.25, 0.5, 0.75], projection="3d", facecolor="#0b0b0d")
sub = H[:64, :64]
xs = np.arange(64) * (L / N) / kc
Xg, Yg = np.meshgrid(xs, xs)
ls = LightSource(azdeg=315, altdeg=35)
rgb = ls.shade(sub, cmap=plt.cm.gray, vert_exag=2, blend_mode="soft")
ax.plot_surface(Xg, Yg, 4 * sub, facecolors=rgb, rstride=1, cstride=1, linewidth=0, antialiased=False, shade=False)
ax.set_box_aspect((1, 1, 0.25)); ax.set_axis_off(); ax.view_init(38, -60)
ax.set_title(f"spike field, {xs[-1]:.0f} mm square (APG512a, k_c = {kc:.3f}/mm)", color="#e8e8e8", fontsize=11)
ax = fig.add_axes([0.52, 0.52, 0.22, 0.44]); ax.imshow(H, cmap="gray", extent=[0, L / kc, 0, L / kc]); ax.set_title("spikes from above (mm)", color="#e8e8e8", fontsize=10); ax.tick_params(colors="#aaa")
ax.plot(P[:, 1] / kc, L / kc - P[:, 0] / kc, ".", color="#ff6a3d", ms=2)
ax = fig.add_axes([0.77, 0.52, 0.22, 0.44]); ax.imshow(S, cmap="gray", extent=[0, L / kc, 0, L / kc]); ax.set_title("without asymmetry: stripes", color="#e8e8e8", fontsize=10); ax.tick_params(colors="#aaa")
ax = fig.add_axes([0.08, 0.07, 0.3, 0.17], facecolor="#151518")
kb = 0.5 * (bins[:-1] + bins[1:])
ax.plot(kb, rate_m, "o", color="#ff6a3d", label="measured"); ax.plot(kb, rate_t, "-", color="#9ad1ff", label="eps - (1 - k^2)^2")
ax.set_xlabel("k / k_c", color="#aaa"); ax.set_ylabel("growth rate", color="#aaa"); ax.tick_params(colors="#aaa"); ax.legend(fontsize=8)
ax = fig.add_axes([0.55, 0.07, 0.4, 0.33], facecolor="#151518")
F = np.fft.fftshift(np.abs(np.fft.fft2(H))); F[N // 2, N // 2] = 0
ax.imshow(np.log1p(F)[N // 2 - 20:N // 2 + 20, N // 2 - 20:N // 2 + 20], cmap="magma", extent=[-20 * 2 * np.pi / L, 20 * 2 * np.pi / L] * 2)
ax.set_title("spectrum of the spike field: rings at |k| = k_c", color="#e8e8e8", fontsize=10); ax.tick_params(colors="#aaa")
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
