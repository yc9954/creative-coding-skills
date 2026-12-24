"""Tectonic plates on a sphere: rigid rotations about Euler poles, boundary types, and terrain from them.

A planet map that looks geological starts from plates. Here: 12000 near-uniform points on a sphere (Fibonacci
lattice) joined to their nearest neighbours; 11 plates grown from random seeds with noisy priorities; every
plate turns rigidly about its own Euler pole, so the velocity of a point r is omega x r (plate motion as
rotations on a sphere, as in McKenzie and Parker 1967). Where two plates meet, the relative velocity split into
the part across the boundary and the part along it says whether the boundary is divergent, convergent or
transform.

Terrain from the boundaries (our own simplified rules, not a simulation):
- crust is continental or oceanic (noise blobs, independent of the plates);
- oceanic depth follows the age of the seafloor: age = distance from the nearest oceanic divergent boundary
  divided by that ridge's half spreading rate, depth from Parsons and Sclater (1977):
  d = 2500 + 350 sqrt(t) m for young floor and d = 6400 - 3200 exp(-t / 62.8) m for old floor;
- convergent boundaries raise mountains where both sides are continental, a trench plus a volcanic arc where
  both are oceanic, and a trench on the ocean side with mountains on the continent side where they differ;
- continental divergence opens a rift valley; transform boundaries change nothing.

Run: python3 tectonic_plates.py --out tectonic_plates.png      (numpy + matplotlib, about 60 s)
"""
import argparse, heapq, sys, time
from collections import deque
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
ap.add_argument("--out", default="tectonic_plates.png")
ap.add_argument("--seed", type=int, default=7)
args = ap.parse_args()
rng = np.random.default_rng(args.seed)
RE = 6371.0                                                   # km

def fibonacci_sphere(n):
    i = np.arange(n) + 0.5
    z = 1 - 2 * i / n
    phi = np.pi * (1 + 5 ** 0.5) * i
    s = np.sqrt(1 - z * z)
    return np.stack([s * np.cos(phi), s * np.sin(phi), z], 1)

def knn(P, Q, k, chunk=1500):
    idx = np.empty((len(Q), k), int); dots = np.empty((len(Q), k))
    for a in range(0, len(Q), chunk):
        d = Q[a:a + chunk] @ P.T
        part = np.argpartition(-d, k, axis=1)[:, :k]
        dd = np.take_along_axis(d, part, 1)
        o = np.argsort(-dd, 1)
        idx[a:a + chunk] = np.take_along_axis(part, o, 1); dots[a:a + chunk] = np.take_along_axis(dd, o, 1)
    return idx, dots

def boundary_frame(Pts, a, b, pa, pb, radius):
    """Midpoint m of each boundary edge a-b and a smoothed unit normal at m pointing from plate pa to plate pb:
    the average of the edge directions of all edges between the same two plates within `radius` (radians),
    which removes the zigzag of single lattice edges."""
    m = Pts[a] + Pts[b]; m /= np.linalg.norm(m, axis=1, keepdims=True)
    d = Pts[b] - Pts[a]
    key = np.minimum(pa, pb) * 1000 + np.maximum(pa, pb); sgn = np.where(pa < pb, 1.0, -1.0)
    dcan = d * sgn[:, None]                                      # direction from the lower-numbered plate
    close = (m @ m.T > np.cos(radius)) & (key[:, None] == key[None])
    avg = close.astype(float) @ dcan
    n = avg * sgn[:, None]
    n -= np.einsum("ij,ij->i", n, m)[:, None] * m
    return m, n / np.linalg.norm(n, axis=1, keepdims=True)

def classify(rel, n):
    """rel: relative velocity of the near plate w.r.t. the far one; n: unit tangent from near cell to far cell.
    Returns +1 convergent, -1 divergent, 0 transform."""
    vn = np.einsum("ij,ij->i", rel, n)                       # > 0: near plate moves toward the far one
    vt = np.linalg.norm(rel - vn[:, None] * n, axis=1)
    return np.where(np.abs(vn) < 0.5 * vt, 0, np.sign(vn)).astype(int), vn

N = 12000
P = fibonacci_sphere(N)
nb, nbd = knn(P, P, 7)
nb = nb[:, 1:]                                                # drop self
spacing = np.arccos(np.clip(nbd[:, 1], -1, 1)) * RE

# 1. Lattice quality and graph.
sym = np.mean([i in nb[j] for i in range(0, N, 7) for j in nb[i]])
check(1, "Fibonacci lattice is near uniform", spacing.std() / spacing.mean() < 0.05 and sym > 0.95,
      f"nearest-neighbour spacing {spacing.mean():.0f} km +- {100 * spacing.std() / spacing.mean():.1f}%; {100 * sym:.1f}% of 6-neighbour links are mutual")
adj = [set(row) for row in nb]
for i in range(N):
    for j in nb[i]:
        adj[j].add(i)
adj = [np.array(sorted(s)) for s in adj]

# Plates: grow from seeds by a priority queue with noisy costs (uneven, organic shapes).
NP = 11
seeds = rng.choice(N, NP, replace=False)
plate = np.full(N, -1)
cost_scale = rng.uniform(0.6, 1.6, NP)                        # some plates grow faster -> big and small plates
heap = [(0.0, int(s), p) for p, s in enumerate(seeds)]
noise_dirs = rng.normal(size=(8, 3)); noise_dirs /= np.linalg.norm(noise_dirs, axis=1, keepdims=True)
def fbm(X, f0=2.0, oct=4, seed=0):
    r = np.random.default_rng(seed); out = np.zeros(len(X)); amp = 1.0; f = f0
    for _ in range(oct):
        D = r.normal(size=(6, 3)); D /= np.linalg.norm(D, axis=1, keepdims=True); ph = r.uniform(0, 2 * np.pi, 6)
        out += amp * np.sin(f * X @ D.T + ph).sum(1) / 6; amp *= 0.5; f *= 2.1
    return out
wob = fbm(P, 3.0, 4, args.seed + 1)
while heap:
    c, i, p = heapq.heappop(heap)
    if plate[i] >= 0: continue
    plate[i] = p
    for j in adj[i]:
        if plate[j] < 0:
            heapq.heappush(heap, (c + cost_scale[p] * (1.0 + 0.9 * wob[j]) + rng.uniform(0, 0.3), int(j), p))
def components(mask):
    seen = np.zeros(N, bool); comps = 0
    for s in np.where(mask)[0]:
        if seen[s]: continue
        comps += 1; dq = deque([s]); seen[s] = True
        while dq:
            i = dq.popleft()
            for j in adj[i]:
                if mask[j] and not seen[j]: seen[j] = True; dq.append(j)
    return comps
ncomp = [components(plate == p) for p in range(NP)]
sizes = np.bincount(plate, minlength=NP) / N
check(2, "plates partition the sphere into connected pieces", (plate >= 0).all() and all(c == 1 for c in ncomp),
      f"{NP} plates, each one connected piece; areas {100 * sizes.min():.1f}% to {100 * sizes.max():.1f}% of the sphere")

# Euler poles: random axis, angular speed giving 2-9 cm/yr at the equator of the pole.
axes = rng.normal(size=(NP, 3)); axes /= np.linalg.norm(axes, axis=1, keepdims=True)
eq_speed = rng.uniform(2, 9, NP)                              # cm/yr at 90 degrees from the pole
omega = axes * eq_speed[:, None]                              # cm/yr per unit radius
V = np.cross(omega[plate], P)                                 # cm/yr, tangent
spd = np.linalg.norm(V, axis=1)
theta = np.arccos(np.clip(np.einsum("ij,ij->i", axes[plate], P), -1, 1))
check(3, "rigid rotation: velocity is tangent and |v| = |omega| sin(angle to pole)",
      np.abs(np.einsum("ij,ij->i", V, P)).max() < 1e-9 and np.allclose(spd, eq_speed[plate] * np.sin(theta)) and spd.max() <= 9,
      f"max |v . r| {np.abs(np.einsum('ij,ij->i', V, P)).max():.1e}; speeds 0-{spd.max():.1f} cm/yr (Earth: up to about 10, Nazca 16)")

# Boundary edges.
I, J = [], []
for i in range(N):
    for j in adj[i]:
        if j > i and plate[i] != plate[j]:
            I.append(i); J.append(j)
I, J = np.array(I), np.array(J)
def tangent(a, b):
    t = P[b] - P[a] - np.einsum("ij,ij->i", P[b] - P[a], P[a])[:, None] * P[a]
    return t / np.linalg.norm(t, axis=1, keepdims=True)
M, NRM = boundary_frame(P, I, J, plate[I], plate[J], 3.5 * spacing.mean() / RE)
rel = np.cross(omega[plate[I]], M) - np.cross(omega[plate[J]], M)          # both plates' velocities at the midpoint
rel_euler = np.cross(omega[plate[I]] - omega[plate[J]], M)
btype, vn = classify(rel, NRM)
M2, NRM2 = boundary_frame(P, J, I, plate[J], plate[I], 3.5 * spacing.mean() / RE)
btype2, _ = classify(-rel, NRM2)
check(4, "relative motion is the difference of Euler vectors and symmetric", np.allclose(rel, rel_euler) and np.allclose(NRM2, -NRM) and (btype == btype2).all(),
      f"{len(I)} boundary edges; v_a - v_b = (omega_a - omega_b) x r on all; classification the same from either side; "
      f"convergent {np.mean(btype == 1) * 100:.0f}%, divergent {np.mean(btype == -1) * 100:.0f}%, transform {np.mean(btype == 0) * 100:.0f}%")

# 5. Two-plate test: north and south hemispheres, relative Euler pole on the equator at longitude 0.
Q = fibonacci_sphere(4000); north = Q[:, 2] > 0
qn, _ = knn(Q, Q, 7)
ii, jj = [], []
for i in range(4000):
    for j in qn[i, 1:]:
        if north[i] and not north[j]: ii.append(i); jj.append(j)
ii, jj = np.array(ii), np.array(jj)
om_n = np.array([1.0, 0, 0]) * 5; om_s = np.zeros(3)
Mq, tq = boundary_frame(Q, ii, jj, np.ones(len(ii), int), np.zeros(len(ii), int), 3.5 * 0.056)
relq = np.cross(om_n - om_s, Mq)
bq, _ = classify(relq, tq)
lon = np.arctan2(Mq[:, 1], Mq[:, 0])
clear = np.abs(np.sin(lon)) > 0.15                          # away from the Euler pole, where the speed is near zero
agree = np.mean(bq[clear] == -np.sign(np.sin(lon[clear])))
bz, _ = classify(np.cross(np.array([0, 0, 5.0]), Mq), tq)   # pole at the north pole: plates slide along the equator
check(5, "boundary types follow the Euler pole", agree > 0.97 and np.mean(bz == 0) > 0.97,
      f"north half against south half on the equator: relative pole (1,0,0) gives divergence where sin(lon) > 0 and "
      f"convergence where < 0 on {100 * agree:.1f}% of {clear.sum()} edges (|sin(lon)| > 0.15); pole (0,0,1) gives transform on "
      f"{100 * np.mean(bz == 0):.1f}% of {len(bz)}")

# Parsons-Sclater depth with the switch where the two fits cross.
def ps_young(t): return 2500 + 350 * np.sqrt(t)
def ps_old(t): return 6400 - 3200 * np.exp(-t / 62.8)
ts = np.linspace(20, 70, 50001); tx = ts[np.argmin(np.abs(ps_young(ts) - ps_old(ts)))]
def depth(t): return np.where(t < tx, ps_young(t), ps_old(t))
check(6, "the two Parsons-Sclater fits meet inside their shared range", 20 < tx < 70 and abs(ps_young(tx) - ps_old(tx)) < 1,
      f"sqrt fit (valid to 70 Myr) and exponential fit (from 20 Myr) cross at {tx:.1f} Myr, {ps_young(tx):.0f} m; at 70 Myr they differ "
      f"by {ps_young(70) - ps_old(70):.0f} m; old floor flattens toward 6400 m (depth at 180 Myr {ps_old(180):.0f} m)")

# Crust type: continental blobs, about a third of the surface.
cnoise = fbm(P, 1.6, 5, args.seed + 3)
cont = cnoise > np.quantile(cnoise, 0.66)

# Seafloor age: multi-source Dijkstra over oceanic cells from oceanic divergent boundaries, carrying the ridge's
# half spreading rate (cm/yr). age (Myr) = distance (km) / rate (cm/yr) * 0.1   [1 km at 1 cm/yr = 0.1 Myr]
dist = np.full(N, np.inf); rate = np.zeros(N)
heap = []
for e in np.where(btype == -1)[0]:
    for a in (I[e], J[e]):
        if not cont[a]:
            hr = abs(vn[e]) / 2
            if hr > 0.2:
                heap.append((0.0, int(a), hr))
heapq.heapify(heap)
while heap:
    d, i, hr = heapq.heappop(heap)
    if d / hr >= (dist[i] / rate[i] if np.isfinite(dist[i]) else np.inf): continue
    dist[i] = d; rate[i] = hr
    for j in adj[i]:
        if not cont[j] and plate[j] == plate[i]:
            dj = d + RE * np.arccos(np.clip(P[i] @ P[j], -1, 1))
            if not np.isfinite(dist[j]) or dj / hr < dist[j] / rate[j]:
                heapq.heappush(heap, (dj, int(j), hr))
age = np.where(np.isfinite(dist), 0.1 * dist / np.maximum(rate, 1e-9), np.nan)
ocean = ~cont
age_o = np.where(ocean, np.nan_to_num(age, nan=150.0), np.nan)
age_o = np.minimum(age_o, 180.0)
ridge_cells = np.isfinite(dist) & (dist == 0)
young = ocean & (age_o < 10); old = ocean & (age_o > 80)
check(7, "seafloor ages from zero at ridges", ridge_cells.sum() > 0 and np.nanmin(age_o) == 0 and young.sum() > 0 and old.sum() > 0,
      f"{ridge_cells.sum()} ridge cells at age 0; median ocean age {np.nanmedian(age_o):.0f} Myr; {100 * young.sum() / ocean.sum():.0f}% of ocean "
      f"younger than 10 Myr, {100 * old.sum() / ocean.sum():.0f}% older than 80 (capped at 180, unreached basins set to 150)")

# Elevation (m).
elev = np.where(ocean, -depth(np.nan_to_num(age_o, nan=150.0)), 300 + 400 * (cnoise - np.quantile(cnoise, 0.66)) / cnoise.std())
# distance (km) from each kind of boundary, by BFS over the graph with edge lengths
def dist_from(cells, limit=1500.0):
    d = np.full(N, np.inf); h = [(0.0, int(c)) for c in cells]; heapq.heapify(h)
    while h:
        dd, i = heapq.heappop(h)
        if dd >= d[i] or dd > limit: continue
        d[i] = dd
        for j in adj[i]:
            nd = dd + RE * np.arccos(np.clip(P[i] @ P[j], -1, 1))
            if nd < d[j]: heapq.heappush(h, (nd, int(j)))
    return d
conv = np.where(btype == 1)[0]
cc = [e for e in conv if cont[I[e]] and cont[J[e]]]
oo = [e for e in conv if ocean[I[e]] and ocean[J[e]]]
oc = [e for e in conv if cont[I[e]] != cont[J[e]]]
cdiv = [e for e in np.where(btype == -1)[0] if cont[I[e]] and cont[J[e]]]
def ends(es): return np.unique(np.concatenate([I[es], J[es]])) if len(es) else np.array([], int)
d_cc = dist_from(ends(cc)); d_oo = dist_from(ends(oo)); d_cdiv = dist_from(ends(cdiv))
oc_ocean = np.array([I[e] if ocean[I[e]] else J[e] for e in oc], int); oc_cont = np.array([J[e] if ocean[I[e]] else I[e] for e in oc], int)
d_occ = dist_from(oc_cont); d_oco = dist_from(oc_ocean)
bump = lambda d, w: np.exp(-(np.nan_to_num(d, posinf=1e9) / w) ** 2)
elev += 4500 * bump(d_cc, 350) * cont                                              # collision ranges
elev += 3500 * bump(np.abs(np.nan_to_num(d_occ, posinf=1e9) - 150), 180) * cont      # Andes-like range inland
elev -= 3000 * bump(d_oco, 120) * ocean                                            # trench at the ocean side
elev += np.where(ocean, -2500 * bump(d_oo, 90) + 3200 * bump(np.abs(np.nan_to_num(d_oo, posinf=1e9) - 260), 90), 0)  # trench + arc
elev -= 1500 * bump(d_cdiv, 120) * cont                                            # rift valley
elev += 350 * fbm(P, 8.0, 4, args.seed + 5)
for _ in range(2):                                                                 # light smoothing on the graph
    elev = 0.6 * elev + 0.4 * np.array([elev[a].mean() for a in adj])
land = elev > 0
near_cc = cont & (d_cc < 300); near_div = cont & (d_cdiv < 300)
check(8, "land share and mountains at collisions", 0.2 < land.mean() < 0.45 and near_cc.sum() > 0 and elev[near_cc].mean() > elev[cont & ~near_cc & ~near_div].mean() + 1000,
      f"{100 * land.mean():.1f}% land (Earth about 29%); mean height within 300 km of a continent-continent collision "
      f"{elev[near_cc].mean():.0f} m vs {elev[cont & ~near_cc & ~near_div].mean():.0f} m elsewhere on continents"
      + (f", {elev[near_div].mean():.0f} m in rifts" if near_div.sum() else ""))
hist, edges = np.histogram(elev, bins=np.arange(-8000, 6001, 500))
mid = (edges[:-1] + edges[1:]) / 2
pk_land = hist[(mid > -500) & (mid < 1500)].max(); pk_sea = hist[(mid > -6000) & (mid < -3000)].max(); slope = hist[(mid > -2500) & (mid < -1000)].min()
check(9, "hypsometry is bimodal like Earth's", slope < 0.5 * min(pk_land, pk_sea),
      f"cells per 500 m bin: continental peak {pk_land}, ocean-floor peak {pk_sea}, fewest between -2.5 and -1 km {slope}")

# Render: equirectangular map by inverse-distance weighting of the 3 nearest cells, boundaries on top.
W, H = 900, 450
lo = np.linspace(-np.pi, np.pi, W, endpoint=False) + np.pi / W; la = np.linspace(np.pi / 2, -np.pi / 2, H, endpoint=False) - np.pi / (2 * H)
LO, LA = np.meshgrid(lo, la)
G = np.stack([np.cos(LA) * np.cos(LO), np.cos(LA) * np.sin(LO), np.sin(LA)], -1).reshape(-1, 3)
gi, gd = knn(P, G, 3)
wgt = 1 / (1 - np.clip(gd, -1, 1 - 1e-12) + 1e-9); wgt /= wgt.sum(1, keepdims=True)
E = (elev[gi] * wgt).sum(1).reshape(H, W); PL = plate[gi[:, 0]].reshape(H, W)
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
cm = LinearSegmentedColormap.from_list("terra", [(0, "#0b1f4d"), (0.35, "#1f5fa8"), (0.5, "#8fc6e8"), (0.5001, "#5b8c3a"),
                                                  (0.62, "#a7a052"), (0.8, "#8a6239"), (1.0, "#f4f1ee")])
fig = plt.figure(figsize=(16, 9.4), facecolor="#f4f1ea")
ax = fig.add_axes([0.03, 0.30, 0.62, 0.64])
ax.imshow(E, cmap=cm, norm=TwoSlopeNorm(0, -7000, 6000), extent=(-180, 180, -90, 90))
cols = {1: "#e03131", -1: "#f8f9fa", 0: "#fcc419"}
mid_pts = P[I] + P[J]; mid_pts /= np.linalg.norm(mid_pts, axis=1, keepdims=True)
blon = np.degrees(np.arctan2(mid_pts[:, 1], mid_pts[:, 0])); blat = np.degrees(np.arcsin(mid_pts[:, 2]))
for t, lab in ((1, "convergent"), (-1, "divergent"), (0, "transform")):
    m = btype == t
    ax.scatter(blon[m], blat[m], s=1.2, c=cols[t], label=lab, linewidths=0)
sub = np.arange(0, N, 97)
slon = np.degrees(np.arctan2(P[sub, 1], P[sub, 0])); slat = np.degrees(np.arcsin(P[sub, 2]))
east = np.stack([-np.sin(np.radians(slon)), np.cos(np.radians(slon)), np.zeros(len(sub))], 1)
north_v = np.stack([-np.sin(np.radians(slat)) * np.cos(np.radians(slon)), -np.sin(np.radians(slat)) * np.sin(np.radians(slon)), np.cos(np.radians(slat))], 1)
ax.quiver(slon, slat, np.einsum("ij,ij->i", V[sub], east), np.einsum("ij,ij->i", V[sub], north_v), color="#222", scale=260, width=0.0016, alpha=0.7)
ax.set_xlim(-180, 180); ax.set_ylim(-90, 90); ax.set_xticks(range(-180, 181, 60)); ax.set_yticks(range(-90, 91, 30))
ax.legend(loc="lower left", markerscale=8, fontsize=9, framealpha=0.8)
ax.set_title(f"{NP} plates turning about Euler poles; terrain from boundary types ({100 * land.mean():.0f}% land)")
ax = fig.add_axes([0.68, 0.55, 0.30, 0.39])
ax.imshow(PL, cmap="tab20", extent=(-180, 180, -90, 90), interpolation="nearest"); ax.set_title("plates")
ax.set_xticks([]); ax.set_yticks([])
ax = fig.add_axes([0.70, 0.08, 0.27, 0.36])
tt = np.linspace(0, 180, 400)
ax.plot(tt, -ps_young(tt), "--", color="#999", label="2500 + 350 sqrt(t)"); ax.plot(tt, -ps_old(tt), ":", color="#999", label="6400 - 3200 exp(-t/62.8)")
ax.plot(tt, -depth(tt), color="#1f5fa8", lw=2, label=f"used (switch at {tx:.0f} Myr)")
oa = np.where(ocean)[0][::5]
ax.scatter(age_o[oa], elev[oa], s=2, c="#e8590c", alpha=0.3, label="ocean cells")
ax.set_xlabel("seafloor age (Myr)"); ax.set_ylabel("elevation (m)"); ax.set_title("depth vs age (Parsons and Sclater 1977)")
ax.legend(fontsize=8); ax.grid(alpha=0.3)
ax = fig.add_axes([0.05, 0.07, 0.25, 0.17])
ax.bar(mid, hist, width=450, color=np.where(mid > 0, "#5b8c3a", "#1f5fa8")); ax.set_title("hypsometry: cells per 500 m"); ax.set_xlabel("elevation (m)")
ax = fig.add_axes([0.37, 0.07, 0.26, 0.17])
ax.hist(spd, bins=40, color="#495057"); ax.set_xlabel("plate speed (cm/yr)"); ax.set_title("surface speeds")
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())
from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(10, "render is not blank", sd > 15, f"{args.out}: pixel std {sd:.1f}, {time.time() - T0:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
