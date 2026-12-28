"""Terrazzo: chips cast in a binder, ground flat to reveal their cross-sections; stereology, packing, divider strips.

Source read: Wikipedia, Terrazzo (marble, quartz, granite or glass chips in a cementitious or epoxy binder; epoxy
thin-set 1/4 to 3/8 inch thick; metal divider strips set at joints and colour changes so the floor can expand and
shrink with less cracking, introduced 1924; after curing the surface is ground with a heavy terrazzo grinder,
pits filled with matching grout, then polished and sealed; Venetian pavement of fragments set side by side vs
seminato, chips tossed into cement then ground; "bracketing" to match chips for partial repairs).

Our models and numbers (not the source's): chips as random ellipsoids placed without overlap in a slab; what the
grinder reveals as a plane section; stereology (Delesse: area fraction on a section equals volume fraction;
Rosiwal: line fraction equals area fraction); random sequential addition for packing; a friction-restrained
shrinking strip for crack spacing; a grit sequence where each stage must remove the last one's scratches;
recovering a chip-grade mix from section sizes by non-negative least squares.
Run: python terrazzo.py --out terrazzo.png
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="terrazzo.png"); args = ap.parse_args()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)
rng = np.random.default_rng(21)

PX = 0.1                         # mm per pixel
LX = LY = 60.0                   # slab mm
HZ = 9.5                         # mm, the thick end of the source's epoxy thin-set range
GRADES = [(1.2, 0.35), (2.0, 0.35), (3.2, 0.30)]   # our chip grades: mean semi-axis (mm), share of attempts

def rand_rot():
    q = rng.normal(size=4); q /= np.linalg.norm(q); w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])

# ---------------- cast: ellipsoid chips placed without overlap (bounding spheres, periodic in x and y) ----------------
chips = []                       # (centre, axes, rotation, A matrix, bounding radius, grade)
cen = np.zeros((0, 3)); brad = np.zeros(0)
for _ in range(60000):
    g = rng.choice(3, p=[s for _, s in GRADES]); m = GRADES[g][0]
    ax_ = m * rng.uniform(0.6, 1.3, 3); ax_ = np.minimum(ax_, HZ / 2 - 0.05)
    R = rand_rot(); rb = ax_.max()
    c = np.array([rng.uniform(0, LX), rng.uniform(0, LY), rng.uniform(rb, HZ - rb)])   # chips can't poke out of the mould
    if len(cen):
        d = cen - c; d[:, 0] -= LX * np.round(d[:, 0] / LX); d[:, 1] -= LY * np.round(d[:, 1] / LY)
        if np.any(np.linalg.norm(d, axis=1) < brad + rb): continue
    A = R @ np.diag(1 / ax_ ** 2) @ R.T
    chips.append((c, ax_, R, A, rb, g)); cen = np.vstack([cen, c]); brad = np.append(brad, rb)
V_V = sum(4 / 3 * np.pi * np.prod(ch[1]) for ch in chips) / (LX * LY * HZ)

NXp, NYp = int(LX / PX), int(LY / PX)
gx = (np.arange(NXp) + 0.5) * PX; gy = (np.arange(NYp) + 0.5) * PX
def section(z, jag=None):
    """Label image of the plane the grinder exposes at depth z (chip index + 1, 0 = binder)."""
    lab = np.zeros((NYp, NXp), np.int32)
    for i, (c, ax_, R, A, rb, g) in enumerate(chips):
        dz = z - c[2]
        if abs(dz) >= rb: continue
        for sx in (-LX, 0, LX):
            for sy in (-LY, 0, LY):
                cx, cy = c[0] + sx, c[1] + sy
                x0, x1 = int(max(0, (cx - rb) / PX)), int(min(NXp, (cx + rb) / PX + 1))
                y0, y1 = int(max(0, (cy - rb) / PX)), int(min(NYp, (cy + rb) / PX + 1))
                if x0 >= x1 or y0 >= y1: continue
                X, Y = np.meshgrid(gx[x0:x1] - cx, gy[y0:y1] - cy)
                q = A[0, 0] * X * X + A[1, 1] * Y * Y + A[2, 2] * dz * dz + 2 * (A[0, 1] * X * Y + A[0, 2] * X * dz + A[1, 2] * Y * dz)
                if jag is not None: q = q + jag[y0:y1, x0:x1]
                inside = q < 1
                lab[y0:y1, x0:x1][inside] = i + 1
    return lab

# 1. Delesse: averaged over grind depths, the chip share of the floor equals the chip share of the slab volume
zs = (np.arange(24) + 0.5) * HZ / 24
AA = np.array([(section(z) > 0).mean() for z in zs])
check(1, "averaged over grinding depths, the chip share of the exposed floor equals the chips' share of the slab volume (Delesse)",
      abs(AA.mean() / V_V - 1) < 0.04,
      f"{len(chips)} chips, volume fraction {V_V:.3f}; mean area fraction over 24 depths {AA.mean():.3f} ({AA.mean() / V_V - 1:+.1%})")

# 2. the mould wall: near the surface there is a binder skin, so the grinder has to cut down past it
mid = AA[(zs > 3.2) & (zs < HZ - 3.2)].mean()
z_reach = float(zs[np.argmax(AA > 0.9 * mid)])
check(2, "chips can't cross the mould face, so the top is a binder skin: grinding has to go down about one chip radius before the floor shows its full chip share",
      AA[0] < 0.4 * mid and z_reach < max(m for m, _ in GRADES) * 1.3 + 0.5,
      f"chip share at {zs[0]:.2f} mm {AA[0]:.3f}, in the middle {mid:.3f}; reaches 90% of it at {z_reach:.2f} mm (largest mean semi-axis {GRADES[-1][0]} mm)")

lab = section(HZ / 2)
# 8. Rosiwal: lines across the floor see the same chip share as the area does
LL = float(np.mean([(lab[r] > 0).mean() for r in range(0, NYp, 7)]))
check(8, "a line drawn across the floor crosses chips for the same share of its length as the chips' share of the area (Rosiwal)",
      abs(LL - (lab > 0).mean()) < 0.02, f"line fraction {LL:.3f}, area fraction {(lab > 0).mean():.3f}")

# 7. sections look smaller than the chips: for spheres the mean section diameter is pi/4 of the true one
Dsph = 4.0; zz = rng.uniform(-Dsph / 2, Dsph / 2, 200000)
dsec = 2 * np.sqrt(Dsph ** 2 / 4 - zz ** 2)
check(7, "a random cut through a chip is usually not through its middle, so chips on the floor look smaller: mean section diameter is pi/4 of a sphere's",
      abs(dsec.mean() / Dsph - np.pi / 4) < 0.005, f"mean section diameter {dsec.mean() / Dsph:.4f} D vs pi/4 = {np.pi / 4:.4f}")

# ---------------- 3. packing: random sequential addition in 2D (Venetian fragments laid one by one) ----------------
def rsa(radii_p, Lb=100.0, attempts=400000):
    pts = np.zeros((0, 2)); rs = np.zeros(0); cov = []
    nc = int(Lb // (2 * max(r for r, _ in radii_p))); cell = Lb / nc; grid = {}   # whole cells so the periodic wrap lines up
    rr_choice = rng.choice(len(radii_p), attempts, p=[p for _, p in radii_p]); xy = rng.uniform(0, Lb, (attempts, 2))
    for t in range(attempts):
        r = radii_p[rr_choice[t]][0]; p = xy[t]; ci, cj = int(p[0] // cell), int(p[1] // cell); ok = True
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                for j in grid.get(((ci + di) % nc, (cj + dj) % nc), ()):
                    d = pts[j] - p; d -= Lb * np.round(d / Lb)
                    if d @ d < (rs[j] + r) ** 2: ok = False; break
                if not ok: break
            if not ok: break
        if ok:
            grid.setdefault((ci % nc, cj % nc), []).append(len(pts))
            pts = np.vstack([pts, p]); rs = np.append(rs, r)
        if t in (attempts // 100, attempts // 10, attempts - 1): cov.append(float(np.sum(np.pi * rs ** 2) / Lb ** 2))
    return cov, pts, rs
cov_mono, P1, R1 = rsa([(2.0, 1.0)])
cov_bi, P2, R2 = rsa([(2.0, 0.5), (0.7, 0.5)])
check(3, "laying chips one by one at random jams at a coverage near the usual 0.547 for one size; mixing in a small grade fills the gaps and packs more",
      0.50 < cov_mono[-1] < 0.56 and cov_bi[-1] > cov_mono[-1] + 0.05,
      f"one size: coverage {', '.join(f'{c:.3f}' for c in cov_mono)} after 1% / 10% / all attempts; two sizes: {cov_bi[-1]:.3f}")

# ---------------- 4. divider strips: a shrinking strip on a rough base cracks once it is longer than L_c ----------------
SIG_T, TAU, H_L = 3.0, 0.02, 9.5       # our tensile strength (MPa), base friction (MPa), layer (mm)
L_C = 2 * H_L * SIG_T / TAU             # length at which friction builds stress to the strength
def cracks(L, divider=None, dx=5.0):
    segs = [(0.0, L)]
    if divider: segs = [(a, min(a + divider, L)) for a in np.arange(0, L, divider)]
    out = []
    strength_noise = lambda n: SIG_T * (1 + 0.05 * rng.normal(size=n))
    while True:
        new = []; cracked = False
        for a, b in segs:
            x = np.arange(a + dx / 2, b, dx)
            stress = TAU * np.minimum(x - a, b - x) / H_L            # friction from both free ends
            s = strength_noise(len(x))
            i = np.argmax(stress - s)
            if len(x) and stress[i] > s[i]:
                new += [(a, x[i]), (x[i], b)]; out.append(x[i]); cracked = True
            else: new.append((a, b))
        segs = new
        if not cracked: break
    return sorted(out), segs
cr_none, sg_none = cracks(12000.0)
cr_div, _ = cracks(12000.0, divider=0.8 * L_C)
spac = np.diff([0] + cr_none + [12000.0])
check(4, "without dividers a shrinking floor cracks itself into bays between half and one critical length; dividers closer than that leave it whole",
      len(cr_none) > 3 and len(cr_div) == 0 and 0.45 * L_C <= spac.min() and spac.max() <= 1.02 * L_C,
      f"critical length 2 h sigma_t / tau = {L_C / 1000:.2f} m; 12 m floor: {len(cr_none)} cracks, bays {spac.min() / 1000:.2f} to {spac.max() / 1000:.2f} m; "
      f"dividers every {0.8 * L_C / 1000:.2f} m: {len(cr_div)} cracks")

# ---------------- 5. grinding and polishing: each grit must remove the last one's scratches ----------------
GRITS = [24, 60, 120, 220, 400, 800, 1500, 3000]
def scratch_depth(g): return 1500.0 / g                   # um, our coarse-grit scratch model
def removal(g): return 60.0 / g * 10                       # um per pass, our model
def passes(seq):
    tot = 0; prev = scratch_depth(seq[0]) * 4                # casting roughness before the first grit
    for g in seq:
        tot += int(np.ceil(prev / removal(g))); prev = scratch_depth(g)
    return tot, prev
p_all, fin_all = passes(GRITS)
p_skip, fin_skip = passes([24, 120, 800, 3000])
check(5, "skipping grits saves no work: the finer grit needs many more passes to grind out scratches it didn't make",
      p_skip > p_all and abs(fin_skip - fin_all) < 1e-9,
      f"every grit {GRITS}: {p_all} passes; skipping to 24 / 120 / 800 / 3000: {p_skip} passes, same final scratch {fin_all:.2f} um")

# ---------------- 6. bracketing: recover the chip-grade mix from the sizes seen on the floor ----------------
def sec_sizes(lbl):
    ids, cnt = np.unique(lbl[lbl > 0], return_counts=True); return np.sqrt(cnt * PX * PX / np.pi)   # equivalent radius mm
bins = np.linspace(0, 4.5, 19)
def grade_hist(g, n=1500):
    m = GRADES[g][0]; out = []
    for _ in range(n):
        ax_ = m * rng.uniform(0.6, 1.3, 3); R = rand_rot(); A = R @ np.diag(1 / ax_ ** 2) @ R.T
        dz = rng.uniform(-ax_.max(), ax_.max())
        # area of the ellipse cut at height dz: pi / sqrt(det A2) * (1 - dz^2 (A33 - b^T A2^-1 b))
        A2 = A[:2, :2]; b = A[:2, 2]; k = A[2, 2] - b @ np.linalg.solve(A2, b)
        s = 1 - dz * dz * k
        if s > 0: out.append(np.sqrt(s / np.sqrt(np.linalg.det(A2))))
    h, _ = np.histogram(out, bins); return h / max(1, h.sum())
Gm = np.stack([grade_hist(g) for g in range(3)], 1)
obs, _ = np.histogram(sec_sizes(lab), bins); obs = obs / obs.sum()
w = np.ones(3) / 3
for _ in range(5000):                                       # projected gradient non-negative least squares
    w = np.maximum(w - 0.5 * Gm.T @ (Gm @ w - obs), 0)
w = w / w.sum()
true_counts = np.bincount([ch[5] for ch in chips], minlength=3)
true_share = true_counts / true_counts.sum()
# section counts favour big chips (more planes cut them), so convert the recovered section mix to a chip mix
sizes = np.array([m for m, _ in GRADES]); chip_mix = (w / sizes) / (w / sizes).sum()
check(6, "from section sizes alone the floor's chip-grade mix can be recovered, as a repair has to when matching chips",
      np.abs(chip_mix - true_share).max() < 0.08,
      f"grades {', '.join(str(m) for m, _ in GRADES)} mm: true chip shares {', '.join(f'{x:.2f}' for x in true_share)}, recovered {', '.join(f'{x:.2f}' for x in chip_mix)}")

# ---------------- render ----------------
jag = cv2.GaussianBlur(rng.normal(0, 1, (NYp, NXp)).astype(np.float32), (0, 0), 3) * 0.6
labj = section(HZ / 2, jag)
pal = np.array([[0.93, 0.92, 0.88], [0.78, 0.30, 0.25], [0.20, 0.22, 0.25], [0.86, 0.72, 0.55], [0.55, 0.62, 0.58], [0.95, 0.95, 0.93], [0.45, 0.32, 0.28]])
binder = np.array([0.86, 0.84, 0.80])
col = np.array([pal[(i * 3 + ch[5]) % len(pal)] for i, ch in enumerate(chips)])
img = np.where((labj > 0)[..., None], col[np.maximum(labj - 1, 0)], binder)
img = img * (1 + 0.04 * cv2.GaussianBlur(rng.normal(0, 1, (NYp, NXp)).astype(np.float32), (0, 0), 1.0)[..., None])
strip = np.zeros((NYp, NXp), bool); strip[:, 298:302] = True; strip[298:302, :] = True
img[strip] = (0.80, 0.62, 0.30)                            # brass divider strips
gloss = np.exp(-((np.arange(NXp)[None, :] - 180) ** 2 + (np.arange(NYp)[:, None] - 150) ** 2) / (2 * 140 ** 2))
img = np.clip(img + 0.10 * gloss[..., None], 0, 1)

fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor="#eceae4")
ax = fig.add_axes([0.01, 0.05, 0.47, 0.88]); ax.imshow(img); ax.set_title("ground terrazzo, 60 mm square: chip sections, brass divider strips", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.53, 0.58, 0.20, 0.35]); ax.plot(zs, AA, "o-", color="#7a3a2a", ms=3); ax.axhline(V_V, color="k", ls=":", lw=0.8, label="volume fraction")
ax.set_xlabel("grind depth (mm)", fontsize=7); ax.set_ylabel("chip share of floor", fontsize=7); ax.legend(fontsize=6); ax.tick_params(labelsize=6); ax.set_title("binder skin and Delesse", fontsize=8)
ax = fig.add_axes([0.78, 0.58, 0.20, 0.35]); ax.set_aspect("equal")
for p, r in zip(P2, R2): ax.add_patch(plt.Circle(p, r, color="#7a3a2a" if r > 1 else "#c9a070", lw=0))
ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.set_xticks([]); ax.set_yticks([]); ax.set_title(f"two-grade random packing, coverage {cov_bi[-1]:.2f}", fontsize=8)
ax = fig.add_axes([0.53, 0.10, 0.20, 0.33]); x = np.linspace(0, 12, 400)
ax.plot(x, np.zeros_like(x), color="#aaa")
for c in cr_none: ax.axvline(c / 1000, color="#b03020", lw=1)
ax.set_xlim(0, 12); ax.set_yticks([]); ax.set_xlabel("m along a floor with no dividers (red = cracks)", fontsize=7); ax.tick_params(labelsize=6); ax.set_title(f"shrinkage cracks, L_c = {L_C / 1000:.1f} m", fontsize=8)
ax = fig.add_axes([0.78, 0.10, 0.20, 0.33]); cb = 0.5 * (bins[1:] + bins[:-1])
ax.bar(cb, obs, width=0.22, color="#999", label="seen on floor"); ax.plot(cb, Gm @ w, color="#7a3a2a", label="fitted grade mix")
ax.set_xlabel("section radius (mm)", fontsize=7); ax.legend(fontsize=6); ax.tick_params(labelsize=6); ax.set_title("bracketing: grade mix from sections", fontsize=8)
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
check(9, "render is not blank", float(pix.std()) > 15, f"pixel std {pix.std():.1f}")
el = time.time() - T0
check(10, "runs in reasonable time", el < 300, f"{el:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
