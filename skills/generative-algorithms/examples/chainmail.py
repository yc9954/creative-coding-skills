"""Chainmail weaves: European 4-in-1 and Japanese 4-in-1 / 6-in-1 built from 3D rings, with link and clearance checks.

From the Wikipedia article on mail (armour): in Europe the 4-in-1 pattern, each ring linked with four others, was
completely dominant; Japan developed many weaves, among them a square 4-in-1 (so gusari), a hexagonal 6-in-1
(hana gusari) and a European-style 4-in-1 (nanban gusari); riveted rings were usually 1.0 to 1.6 mm (18 to 14 gauge)
wire; butchers may wear up to 4 kg of mail; "chainmail" is a colloquial name used since the 18th century.

Our model (own code, numpy + Pillow): rings are circles of radius 1 in 3D. Two rings are linked when one passes
through the other's disc an odd number of times. The European 4-in-1 placement (column spacing, row spacing, lean
angles) was found by a random search that maximises the gap between ring centre-lines while keeping exactly four
links per ring; that gap sets the thickest wire, so the aspect ratio (inner diameter over wire diameter) is our
measurement, not the page's. The Japanese weaves are flat rings joined by upright connector rings.

Run: python3 chainmail.py --out chainmail.png      (numpy + Pillow + matplotlib, a few seconds)
"""
import argparse, itertools, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw

T0 = time.time()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        FAILS.append(k)

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="chainmail.png")
args = ap.parse_args()

K = 72
TH = np.linspace(0, 2 * np.pi, K, endpoint=False)
def frame(n):
    n = n / np.linalg.norm(n)
    a = np.cross(n, [0.3, 0.2, 0.9]); a /= np.linalg.norm(a)
    return n, a, np.cross(n, a)
def pts(c, n, r):
    n, a, b = frame(n)
    return c + r * (np.outer(np.cos(TH), a) + np.outer(np.sin(TH), b))
def passes(c, n, r, P):
    """How many times the closed curve P passes through the disc of ring (c, n, r)."""
    n = n / np.linalg.norm(n)
    d = (P - c) @ n; Q = np.roll(P, -1, 0); dq = (Q - c) @ n
    cnt = 0
    for i in np.nonzero(np.sign(d) != np.sign(dq))[0]:
        q = P[i] + d[i] / (d[i] - dq[i]) * (Q[i] - P[i])
        cnt += int(np.linalg.norm(q - c) < r)
    return cnt
def linked(A, B):
    return passes(A[0], A[1], A[2], pts(*B[:3])) % 2 == 1
def gap(A, B):
    P, Q = pts(*A[:3]), pts(*B[:3])
    return float(np.min(np.linalg.norm(P[:, None] - Q[None], axis=2)))
def graph(R, reach):
    E = []; g = 9.0
    for i, j in itertools.combinations(range(len(R)), 2):
        if np.linalg.norm(R[i][0] - R[j][0]) > reach:
            continue
        if linked(R[i], R[j]):
            E.append((i, j))
        g = min(g, gap(R[i], R[j]))
    deg = np.zeros(len(R), int)
    for i, j in E:
        deg[i] += 1; deg[j] += 1
    return E, deg, g

# [1] the link test: a chain pair is linked, a side-by-side pair is not, and the test is symmetric
A = (np.zeros(3), np.array([0, 0, 1.0]), 1.0)
Bl = (np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), 1.0)                 # chain link through A
Bn = (np.array([2.5, 0, 0]), np.array([0, 0, 1.0]), 1.0)                 # flat neighbour, apart
Bt = (np.array([0.5, 0, 0.3]), np.array([0, 0, 1.0]), 1.0)               # stacked coins: not linked
res1 = (linked(A, Bl), linked(Bl, A), linked(A, Bn), linked(A, Bt), linked(Bt, A))
check(1, "link test: chain links are linked both ways; a ring beside or stacked on another is not", res1 == (True, True, False, False, False),
      f"chain {res1[0]}/{res1[1]}, beside {res1[2]}, stacked {res1[3]}/{res1[4]}")

# [2] European 4-in-1: columns of rings leaning alternately; found by search (ring radius 1)
COL, ROW, LEAN = 0.6419, 2.3166, np.radians(35.99)
def e4(nx, ny):
    R = []
    for k in range(nx):
        for j in range(ny):
            s = 1 if k % 2 == 0 else -1
            R.append((np.array([k * COL, j * ROW + (k % 2) * ROW / 2, 0.0]), np.array([s * np.sin(LEAN), 0.0, np.cos(LEAN)]), 1.0, (k, j)))
    return R
RE = e4(7, 5)
EE, degE, gapE = graph(RE, 2.3)
inner = [i for i, r in enumerate(RE) if 0 < r[3][0] < 6 and 0 < r[3][1] < 4]
cross_col = all(abs(RE[i][3][0] - RE[j][3][0]) == 1 for i, j in EE)
check(2, "European 4-in-1: every inner ring links exactly four others, all in the two neighbouring columns",
      np.all(degE[inner] == 4) and cross_col, f"{len(inner)} inner rings, degrees {sorted(set(degE[inner].tolist()))}; {len(EE)} links, all between neighbouring columns: {cross_col}")

# [3] the clearance sets the thickest wire: our aspect ratio for this geometry
WD = gapE                                             # wire diameter that just fits (centre-lines that close)
AR = (2 - WD) / WD
check(3, "the closest approach of linked rings limits the wire; our searched geometry gives an aspect ratio between 2 and 5",
      2 < AR < 5, f"closest centre-lines {gapE:.3f} ring radii -> wire up to {WD:.3f}, inner diameter {2 - WD:.3f}, aspect ratio {AR:.2f} (ours)")

# [4] Japanese square 4-in-1 (so gusari): flat rings on a square grid, upright connectors on the edges
def jp(kind, nx, ny, L=2.2, rc=0.75):
    R = []; flats = []
    if kind == "square":
        for i in range(nx):
            for j in range(ny):
                flats.append(np.array([i * L, j * L, 0.0]))
        edges = [(f, f + np.array([L, 0, 0])) for f in flats if f[0] < (nx - 1) * L] + [(f, f + np.array([0, L, 0])) for f in flats if f[1] < (ny - 1) * L]
    else:
        for i in range(nx):
            for j in range(ny):
                flats.append(np.array([i * L + (j % 2) * L / 2, j * L * np.sqrt(3) / 2, 0.0]))
        F = np.array(flats)
        edges = [(F[a], F[b]) for a, b in itertools.combinations(range(len(F)), 2) if abs(np.linalg.norm(F[a] - F[b]) - L) < 1e-6]
    for f in flats:
        R.append((f, np.array([0, 0, 1.0]), 1.0, "flat"))
    for p, q in edges:
        d = (q - p) / np.linalg.norm(q - p)
        R.append(((p + q) / 2, np.cross(d, [0, 0, 1.0]), rc, "conn"))
    return R
RS = jp("square", 5, 5)
ES, degS, gapS = graph(RS, 2.4)
flat_inner = [i for i, r in enumerate(RS) if r[3] == "flat" and 0 < r[0][0] < 4 * 2.2 and 0 < r[0][1] < 4 * 2.2]
conn = [i for i, r in enumerate(RS) if r[3] == "conn"]
check(4, "Japanese square 4-in-1: each inner flat ring holds four connectors, each connector holds two flat rings, and flat rings never touch",
      np.all(degS[flat_inner] == 4) and np.all(degS[conn] == 2) and all(RS[i][3] != RS[j][3] for i, j in ES),
      f"inner flat degrees {sorted(set(degS[flat_inner].tolist()))}, connector degrees {sorted(set(degS[conn].tolist()))}, closest centre-lines {gapS:.3f}")

# [5] Japanese hexagonal 6-in-1 (hana gusari): flat rings on a triangular grid, six connectors each
RH = jp("hex", 5, 5)
EH, degH, gapH = graph(RH, 2.4)
F = np.array([r[0] for r in RH if r[3] == "flat"]); cen = F.mean(0)
flat_c = [i for i, r in enumerate(RH) if r[3] == "flat" and np.linalg.norm(r[0][:2] - cen[:2]) < 2.5]
connH = [i for i, r in enumerate(RH) if r[3] == "conn"]
check(5, "hexagonal 6-in-1: each inner flat ring holds six connectors, each connector two flat rings", len(flat_c) > 0 and np.all(degH[flat_c] == 6) and np.all(degH[connH] == 2),
      f"inner flat degrees {sorted(set(degH[flat_c].tolist()))}, connectors {sorted(set(degH[connH].tolist()))}, closest centre-lines {gapH:.3f}")

# [6] tearing: remove random rings and see how much of the sheet stays in one piece
def largest_component(n, E, removed):
    parent = list(range(n))
    def f(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for i, j in E:
        if i in removed or j in removed: continue
        parent[f(i)] = f(j)
    sizes = {}
    for i in range(n):
        if i not in removed: sizes[f(i)] = sizes.get(f(i), 0) + 1
    return max(sizes.values()) / (n - len(removed))
rng = np.random.default_rng(0)
REb = e4(12, 9); EEb, _, _ = graph(REb, 2.3)
RSb = jp("square", 8, 8); ESb, _, _ = graph(RSb, 2.4)
tear = {}
for name, R, E in (("European 4-in-1", REb, EEb), ("Japanese 4-in-1", RSb, ESb)):
    vals = []
    for trial in range(40):
        rem = set(rng.choice(len(R), int(0.3 * len(R)), replace=False).tolist())
        vals.append(largest_component(len(R), E, rem))
    tear[name] = float(np.mean(vals))
check(6, "with 30% of rings knocked out at random, the European weave (every ring holds 4) keeps more of the sheet in one piece than the Japanese square weave (connectors hold only 2)",
      tear["European 4-in-1"] > tear["Japanese 4-in-1"], ", ".join(f"{k}: {v:.2f} of the remaining rings in the largest piece" for k, v in tear.items()))

# [7] weight: with the page's 1.0-1.6 mm wire at our aspect ratio, how much European 4-in-1 makes 4 kg?
RHO = 7850.0
def kg_per_m2(wd_mm):
    r_mean = wd_mm / WD * 1e-3                         # scale: our gap equals the wire diameter
    rings_per_m2 = 1 / (COL * ROW * r_mean ** 2)            # one ring per column per row step
    mass_ring = np.pi * 2 * r_mean * np.pi * (wd_mm * 1e-3 / 2) ** 2 * RHO
    return rings_per_m2 * mass_ring, rings_per_m2
w12, n12 = kg_per_m2(1.2)
check(7, "with 1.2 mm wire at our aspect ratio, 4 kg of European 4-in-1 covers a fraction of a square metre to about a square metre",
      0.1 < 4 / w12 < 2.0, f"{w12:.2f} kg per m^2, {n12:.0f} rings per m^2; 4 kg covers {4 / w12:.2f} m^2 (ours; 1.0 mm: {kg_per_m2(1.0)[0]:.2f}, 1.6 mm: {kg_per_m2(1.6)[0]:.2f} kg/m^2)")

# [8] the lean is what makes the weave: the same spacing with rings lying flat links nothing correctly
def e4_lean(lean, nx=5, ny=4):
    R = []
    for k in range(nx):
        for j in range(ny):
            s = 1 if k % 2 == 0 else -1
            R.append((np.array([k * COL, j * ROW + (k % 2) * ROW / 2, 0.0]), np.array([s * np.sin(lean), 0.0, np.cos(lean)]), 1.0, (k, j)))
    return R
lean_deg = {}
for L in (0, 15, 35.99, 60):
    R_ = e4_lean(np.radians(L)); _, dg, gp = graph(R_, 2.3)
    inn = [i for i, r in enumerate(R_) if 0 < r[3][0] < 4 and 0 < r[3][1] < 3]
    lean_deg[L] = (sorted(set(dg[inn].tolist())), round(gp, 3))
check(8, "the alternating lean is essential: flat rings at the same spacing do not form the 4-in-1", lean_deg[35.99][0] == [4] and lean_deg[0][0] != [4],
      "; ".join(f"lean {L} deg: inner degrees {v[0]}, gap {v[1]}" for L, v in lean_deg.items()))

# ---------- render: shaded tubes drawn back to front ----------
def render(R, W=560, H=420, scale=55, wire=None, tilt=0.55):
    img = Image.new("RGB", (W, H), (24, 26, 32)); d = ImageDraw.Draw(img)
    cs = np.array([r[0] for r in R]); mid = (cs.min(0) + cs.max(0)) / 2
    ct, st = np.cos(tilt), np.sin(tilt)
    segs = []
    for r in R:
        P = pts(r[0], r[1], r[2]) - mid
        P = np.c_[P[:, 0], P[:, 1] * ct - P[:, 2] * st, P[:, 1] * st + P[:, 2] * ct]
        for i in range(K):
            a, b = P[i], P[(i + 1) % K]
            t = b - a; t /= np.linalg.norm(t)
            shade = 0.4 + 0.6 * abs(t @ np.array([0.6, 0.6, 0.5]))
            segs.append(((a[2] + b[2]) / 2, a, b, shade))
    segs.sort(key=lambda s: s[0])
    w = int(max(2, (wire or 0.4) * scale))
    for z, a, b, sh in segs:
        col = tuple(int(c * sh) for c in (205, 210, 220))
        d.line([(W / 2 + a[0] * scale, H / 2 - a[1] * scale), (W / 2 + b[0] * scale, H / 2 - b[1] * scale)], fill=col, width=w, joint="curve")
    return img
imgs = [render(e4(7, 3), scale=44, wire=WD * 0.8), render(jp("square", 4, 4), scale=48, wire=0.3), render(jp("hex", 4, 4), scale=48, wire=0.3)]
fig = plt.figure(figsize=(16, 9), facecolor="#15161a")
for k, (im, t) in enumerate(zip(imgs, ["European 4-in-1 (searched geometry)", "Japanese square 4-in-1 (so gusari)", "Japanese hexagonal 6-in-1 (hana gusari)"])):
    ax = fig.add_axes([0.01 + (k % 2) * 0.33, 0.5 - (k // 2) * 0.47, 0.32, 0.45]); ax.imshow(im); ax.set_axis_off(); ax.set_title(t, color="#ddd", fontsize=11)
ax = fig.add_axes([0.70, 0.55, 0.27, 0.35], facecolor="#202228")
ax.bar(list(tear), list(tear.values()), color=["#9ab", "#c97"]); ax.set_ylim(0, 1); ax.tick_params(colors="#ccc", labelsize=8)
ax.set_title("largest piece after losing 30% of rings", color="#ddd", fontsize=10)
fig.text(0.70, 0.3, f"European 4-in-1 (ours):\nclosest centre-lines {gapE:.3f} r\nwire up to {WD:.3f} r, AR {AR:.2f}\n{w12:.1f} kg/m^2 at 1.2 mm wire", color="#ddd", fontsize=11)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
