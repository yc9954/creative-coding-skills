"""Repousse and chasing: hammering sheet metal on pitch from the back (raise) and the front (sink) into low relief.

Source read: Wikipedia, Repousse and chasing (repousse hammers from the reverse to raise low relief, chasing
hammers from the front to sink it, and the two alternate; the plate is set in chaser's pitch that grips it but
gives under the hammer; metals harden and turn brittle as they are worked, so the plate is annealed again and
again; no metal is removed, so the sheet keeps roughly its size and thickness; liners raise narrow ridges on
the back, planishers push out flat areas, doming and matting tools; gold and silver for fine detail).

Our models and numbers (not the source's): the plate as a thin elastic plate on a Winkler foundation (the
pitch) solved by FFT; work hardening as flow stress = s0 + K eps^n with copper-like numbers; a forming-limit
strain for cracking; thinning from surface area at constant volume; a greedy punch planner for a target relief;
liner and planisher contact as simple height rules.
Run: python repousse.py --out repousse.png
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="repousse.png"); args = ap.parse_args()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)
rng = np.random.default_rng(11)

# ---------------- 1. a punch on pitch: plate on an elastic foundation ----------------
E, NU, T_SHEET = 110e3, 0.34, 0.5                    # MPa (N/mm^2), copper-like; sheet mm
D = E * T_SHEET ** 3 / (12 * (1 - NU ** 2))          # N*mm
NG, DX = 512, 0.2
kx = 2 * np.pi * np.fft.fftfreq(NG, DX)
KX, KY = np.meshgrid(kx, kx); K4 = (KX ** 2 + KY ** 2) ** 2
gx = (np.arange(NG) - NG // 2) * DX
GX, GY = np.meshgrid(gx, gx)
load = np.exp(-(GX ** 2 + GY ** 2) / (2 * 0.3 ** 2)); load /= load.sum() * DX * DX   # unit force under a 0.3 mm punch
def deflect(kp):
    w = np.real(np.fft.ifft2(np.fft.fft2(np.fft.ifftshift(load)) / (D * K4 + kp)))
    return np.fft.fftshift(w)
def half_width(w):
    prof = w[NG // 2, NG // 2:]; return float(np.argmax(prof < prof[0] / 2) * DX)
kps = np.array([0.25, 1.0, 4.0, 16.0])                # our pitch stiffness, N/mm^3 (soft warm to hard cold)
hw = np.array([half_width(deflect(k)) for k in kps])
expo = float(np.polyfit(np.log(kps), np.log(hw), 1)[0])
lc = (D / kps) ** 0.25
check(1, "a blow on pitch spreads over the plate's own length (D/k)^(1/4): soft pitch makes a broad swell, hard pitch a sharp dent",
      abs(expo + 0.25) < 0.04 and np.all(np.diff(hw) < 0),
      f"0.5 mm copper, D {D:.0f} N mm; pitch 0.25 / 1 / 4 / 16 N/mm^3: half-width {', '.join(f'{x:.1f}' for x in hw)} mm "
      f"(plate length {', '.join(f'{x:.1f}' for x in lc)} mm), fitted exponent {expo:.3f} vs -0.25")

# ---------------- 2 and 8. work hardening, annealing, cracking ----------------
S0, KH, NH = 70.0, 320.0, 0.54                       # our copper-like flow stress, MPa
EPS_LIMIT = 0.45                                     # our forming-limit strain
BLOW = 6.0                                           # our blow energy scale, mm*MPa
def hammer(n_blows, anneal_every=None):
    eps = 0.0; depth = 0.0; gains = []; eps_max = 0.0
    for b in range(n_blows):
        if anneal_every and b and b % anneal_every == 0: eps = 0.0   # anneal relieves the stored strain
        flow = S0 + KH * eps ** NH
        g = BLOW / flow; depth += g; gains.append(g)
        eps += 0.9 * g                                # strain added by the dent
        eps_max = max(eps_max, eps)
    return depth, np.array(gains), eps_max
d_no, g_no, e_no = hammer(60)
d_an, g_an, e_an = hammer(60, 15)
check(2, "each blow sinks the metal less as it work-hardens",
      g_no[-1] < 0.5 * g_no[0] and bool(np.all(np.diff(g_no) < 0)),
      f"depth per blow {g_no[0]:.3f} mm first, {g_no[29]:.3f} mm at blow 30, {g_no[-1]:.3f} mm at blow 60 with no anneal")
check(8, "sixty blows with no anneal push the strain past the forming limit and the plate cracks; annealing every 15 blows stays under it and goes deeper",
      e_no > EPS_LIMIT and e_an < EPS_LIMIT and d_an > d_no,
      f"peak strain {e_no:.2f} with no anneal vs {e_an:.2f} annealing every 15 (limit {EPS_LIMIT}); depth {d_no:.2f} vs {d_an:.2f} mm")

# ---------------- 3. thinning: low relief keeps its thickness, deep relief doesn't ----------------
a = 10.0; xs = np.arange(-a * 1.2, a * 1.2, 0.02); XX, YY = np.meshgrid(xs, xs); RR = np.hypot(XX, YY)
res3 = []
for ratio in (0.2, 0.5, 0.8):
    h = ratio * a; Rs = (a ** 2 + h ** 2) / (2 * h)
    z = np.where(RR < a, np.sqrt(np.maximum(Rs ** 2 - RR ** 2, 0)) - (Rs - h), 0.0)
    gy, gx_ = np.gradient(z, 0.02)
    area = float((np.sqrt(1 + gx_ ** 2 + gy ** 2) * (RR < a)).sum() * 0.02 ** 2)
    res3.append((ratio, area, np.pi * (a ** 2 + h ** 2), T_SHEET * np.pi * a ** 2 / area))
err3 = max(abs(r[1] / r[2] - 1) for r in res3)
check(3, "no metal is removed, so a dome thins by its gain in area: low relief barely thins, a deep dome loses much of its thickness",
      err3 < 0.02 and res3[0][3] > 0.95 * T_SHEET and res3[2][3] < 0.65 * T_SHEET,
      "; ".join(f"h/a {r[0]}: thickness {r[3]:.3f} mm" for r in res3) + f" (from 0.5 mm); area vs cap formula pi(a^2+h^2) within {err3:.1%}")

# ---------------- 4. a target relief needs both sides ----------------
NP = 160
yy, xx = np.mgrid[0:NP, 0:NP].astype(float)
u = (xx - 80) / 60; v = (yy - 80) / 32
leaf = np.clip(1 - u ** 2 - (v / (1 - 0.6 * u ** 2 + 1e-6)) ** 2, 0, None)
leaf = np.where(np.abs(u) < 1, leaf, 0)
target = 1.6 * np.sqrt(leaf)                          # raised leaf, mm
vein = np.zeros_like(target)
cv2.line(vein, (22, 80), (138, 80), 1.0, 2)
for t in np.linspace(-0.7, 0.7, 7):
    x0 = int(80 + 60 * t); cv2.line(vein, (x0, 80), (x0 + 18, 80 - 22), 1.0, 1); cv2.line(vein, (x0, 80), (x0 + 18, 80 + 22), 1.0, 1)
target = target - 0.5 * vein * (target > 0.1)
def bump(sig):
    r = int(3 * sig); g = np.mgrid[-r:r + 1, -r:r + 1]
    return np.exp(-(g[0] ** 2 + g[1] ** 2) / (2 * sig ** 2))
BACK, FRONT = bump(5.0), bump(1.0)                   # doming punch on soft pitch vs liner from the front
def plan(both, iters=1500, lr=0.6):
    """Blow-density maps found by projected gradient descent (densities can't go negative). Back blows only raise
    and, on soft pitch, spread over the plate's length (check 1); front blows only sink, and with the back
    cavities filled and the pitch firm they can be fine (a liner) or broad."""
    conv = lambda img, k: cv2.filter2D(img.astype(np.float32), -1, k.astype(np.float32), borderType=cv2.BORDER_CONSTANT)
    kb, kf = BACK / BACK.sum(), FRONT / FRONT.sum()
    wb = np.zeros_like(target, np.float32); wf = np.zeros_like(wb); wfb = np.zeros_like(wb)
    for _ in range(iters):
        h = conv(wb, kb) - (conv(wf, kf) + conv(wfb, kb) if both else 0)
        res = (target - h).astype(np.float32)
        wb = np.maximum(wb + lr * conv(res, kb), 0)
        if both:
            wf = np.maximum(wf - lr * conv(res, kf), 0); wfb = np.maximum(wfb - lr * conv(res, kb), 0)
    return conv(wb, kb) - (conv(wf, kf) + conv(wfb, kb) if both else 0)
h_both = plan(True); h_back = plan(False)
cor = lambda a_, b_: float(np.corrcoef(a_.ravel(), b_.ravel())[0, 1])
vm = vein > 0
c_both, c_back = cor(h_both, target), cor(h_back, target)
vd_both = float((target - h_both)[vm].__abs__().mean()); vd_back = float((target - h_back)[vm].__abs__().mean())
check(4, "repousse from the back raises the forms, but the sharp sunk veins need chasing from the front; with both the relief matches the design",
      c_both > 0.97 and vd_both < 0.5 * vd_back,
      f"correlation with the design {c_both:.3f} using both sides vs {c_back:.3f} from the back only; vein error {vd_both:.3f} vs {vd_back:.3f} mm")

# ---------------- 5. a liner walked along a line ----------------
L_TOOL = 2.0
def liner(step, n=60, dxl=0.01):
    xl = np.arange(0, step * n + L_TOOL, dxl); dep = np.zeros_like(xl)
    for i in range(n):
        s = xl - i * step
        inside = (s >= 0) & (s <= L_TOOL)
        edge = np.minimum(s, L_TOOL - s) / (0.3 * L_TOOL)
        prof = np.where(inside, np.clip(edge, 0, 1) ** 0.5, 0)
        dep = np.maximum(dep, prof)                   # each strike presses the groove to the tool's depth, never deeper
    mid = (xl > 10 * step + L_TOOL) & (xl < (n - 10) * step)
    seg = dep[mid]; return float((seg.max() - seg.min()) / seg.max())
rip = {s: liner(s) for s in (0.5, 1.0, 1.4, 2.0)}
check(5, "a liner stepped less than its own length leaves an even groove; step it too far and the line beads",
      rip[0.5] < 0.05 and rip[2.0] > 0.5,
      ", ".join(f"step {s} mm: ripple {v:.0%}" for s, v in rip.items()) + f" (tool {L_TOOL} mm)")

# ---------------- 6. planisher smooths the doming tool's bumps ----------------
surf = np.zeros((200, 200))
for _ in range(400):
    y, x = rng.integers(5, 195, 2); r = 4
    surf[y - r:y + r + 1, x - r:x + r + 1] += 0.08 * bump(1.8)[:9, :9][:2 * r + 1, :2 * r + 1]
rough0 = float(surf.std())
pl = surf.copy()
for _ in range(1500):
    y, x = rng.integers(6, 194, 2)
    patch = pl[y - 6:y + 7, x - 6:x + 7]; m = patch.mean()
    pl[y - 6:y + 7, x - 6:x + 7] = m + 0.4 * (patch - m)
rough1 = float(pl.std())
check(6, "the planisher's flat face knocks the doming tool's bumps down to a smooth surface",
      rough1 < 0.3 * rough0, f"surface roughness {rough0 * 1000:.1f} um before, {rough1 * 1000:.1f} um after planishing")

# ---------------- render: lit copper plaque ----------------
hz = cv2.GaussianBlur(h_both.astype(np.float32), (0, 0), 0.8)
gy7, gx7 = np.gradient(hz, 0.1)
nrm = np.dstack([-gx7, -gy7, np.ones_like(hz)]); nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
Ld = np.array([-0.6, -0.5, 0.62]); Ld /= np.linalg.norm(Ld)
lam = np.clip(nrm @ Ld, 0, 1)
Hh = (Ld + np.array([0, 0, 1])); Hh /= np.linalg.norm(Hh)
spec = np.clip(nrm @ Hh, 0, 1) ** 40
copper = np.array([0.72, 0.38, 0.22])
img = np.clip(copper * (0.25 + 0.85 * lam[..., None]) + 0.6 * spec[..., None] * np.array([1.0, 0.8, 0.6]), 0, 1)
lumi = img @ np.array([0.3, 0.59, 0.11])
slope_l = -(gx7 * Ld[0] + gy7 * Ld[1])
rk = lambda v: np.argsort(np.argsort(v)).astype(float)
c7 = cor(rk(lumi[target > 0.05]), rk(slope_l[target > 0.05]))   # rank correlation: the highlight is monotone but not linear
check(7, "lit from the upper left, faces of the relief that turn toward the light read brighter",
      c7 > 0.8, f"brightness vs slope toward the light, rank correlation {c7:.2f}")

fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor="#efe9de")
ax = fig.add_axes([0.01, 0.40, 0.33, 0.55]); ax.imshow(img); ax.set_title("repousse + chasing: raised leaf, chased veins (copper, lit)", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.35, 0.40, 0.20, 0.55]); ax.plot(np.arange(NP) * 0.1, target[80 + 12], color="k", lw=1, label="design")
ax.plot(np.arange(NP) * 0.1, h_both[80 + 12], color="#b05a30", label="both sides"); ax.plot(np.arange(NP) * 0.1, h_back[80 + 12], color="#6a8aa0", ls="--", label="back only")
ax.set_xlabel("mm", fontsize=7); ax.set_ylabel("relief (mm)", fontsize=7); ax.legend(fontsize=6); ax.tick_params(labelsize=6); ax.set_title("section through veins", fontsize=8)
ax = fig.add_axes([0.60, 0.58, 0.17, 0.36])
for k in kps: w = deflect(k)[NG // 2, NG // 2:NG // 2 + 100]; ax.plot(np.arange(100) * DX, w / w[0], label=f"k {k:g}")
ax.axhline(0, color="k", lw=0.5); ax.set_xlabel("mm from the punch", fontsize=7); ax.legend(fontsize=6); ax.tick_params(labelsize=6); ax.set_title("one blow on pitch", fontsize=8)
ax = fig.add_axes([0.82, 0.58, 0.16, 0.36]); ax.plot(np.cumsum(g_no), color="#6a8aa0", label="no anneal"); ax.plot(np.cumsum(g_an), color="#b05a30", label="anneal / 15")
ax.set_xlabel("blow", fontsize=7); ax.set_ylabel("depth (mm)", fontsize=7); ax.legend(fontsize=6); ax.tick_params(labelsize=6); ax.set_title("work hardening", fontsize=8)
ax = fig.add_axes([0.60, 0.10, 0.17, 0.33]); rr = np.linspace(0.01, 1, 50); ax.plot(rr, T_SHEET / (1 + rr ** 2), color="#b05a30")
ax.plot([r[0] for r in res3], [r[3] for r in res3], "o", color="k"); ax.set_xlabel("dome height / radius", fontsize=7); ax.set_ylabel("thickness (mm)", fontsize=7); ax.tick_params(labelsize=6); ax.set_title("thinning", fontsize=8)
ax = fig.add_axes([0.82, 0.10, 0.16, 0.33]); ax.bar([str(s) for s in rip], [100 * v for v in rip.values()], color="#b05a30")
ax.set_xlabel("liner step (mm)", fontsize=7); ax.set_ylabel("groove ripple (%)", fontsize=7); ax.tick_params(labelsize=6); ax.set_title("walking the liner", fontsize=8)
ax = fig.add_axes([0.05, 0.06, 0.12, 0.26]); ax.imshow(surf, cmap="copper"); ax.set_title("doming bumps", fontsize=7); ax.axis("off")
ax = fig.add_axes([0.19, 0.06, 0.12, 0.26]); ax.imshow(pl, cmap="copper", vmin=surf.min(), vmax=surf.max()); ax.set_title("after planisher", fontsize=7); ax.axis("off")
ax = fig.add_axes([0.36, 0.06, 0.18, 0.26]); ax.imshow(target - h_both, cmap="coolwarm", vmin=-0.5, vmax=0.5); ax.set_title("design minus result", fontsize=7); ax.axis("off")
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
check(9, "render is not blank", float(pix.std()) > 15, f"pixel std {pix.std():.1f}")
el = time.time() - T0
check(10, "runs in reasonable time", el < 300, f"{el:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
