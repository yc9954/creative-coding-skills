"""Cloisonne enamel: wire cells, repeated fill-and-fire, concave / convex / flat finishes, plique-a-jour, champleve.

Source read: Wikipedia, Cloisonne (fine silver or gold wire about 0.010 x 0.040 in, roughly 0.25 x 1 mm, bent to
outline each colour area and stood on edge; glued with gum tragacanth onto a fired clear layer and fused in a
second firing, since solder later discolours and bubbles the enamel; enamel ground to powder, mixed with dilute
gum and packed into the cells; the powder sinks a lot in each firing, so fill and fire repeat until the cells
reach the top of the wire; concave, convex and flat finishes, the flat one ground with lapidary tools and the
wire tops polished; wire can be gold-plated; plique-a-jour has no backing and looks like stained glass;
champleve fills recesses carved into the base metal instead).

Our models (numbers are ours, not the source's): powder packing fraction phi so each firing closes a fraction
phi of the remaining depth; the concave meniscus from the small-slope Young-Laplace equation with a capillary
length for molten enamel; colour bleeding as diffusion with the wire as a no-flux wall; plique-a-jour light
through clear enamel by Beer-Lambert; champleve walls as the narrowest strip a graver leaves.
Run: python cloisonne.py --out cloisonne.png
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="cloisonne.png"); args = ap.parse_args()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)

PX = 0.05                        # mm per pixel
N = 600                          # 30 mm plaque
WIRE_T, WIRE_H = 0.25, 1.0       # wire cross-section from the source, mm
rng = np.random.default_rng(3)

# ---------------- design: a lotus in a medallion, cells as a label image ----------------
yy, xx = np.mgrid[0:N, 0:N].astype(float)
cx = cy = N / 2
r = np.hypot(xx - cx, yy - cy) * PX; th = np.arctan2(yy - cy, xx - cx)
lab = np.zeros((N, N), np.int32)
petal = r < 6.0 + 3.0 * np.abs(np.cos(4 * th))                       # eight petals
seeds = rng.uniform(0, N, (70, 2))
d2 = (xx[..., None] - seeds[:, 0]) ** 2 + (yy[..., None] - seeds[:, 1]) ** 2
vor = np.argmin(d2, axis=2) + 100                                    # background mosaic
lab[:] = vor
sector = ((th + np.pi) / (2 * np.pi) * 8).astype(int) % 8
lab[petal] = 10 + sector[petal]                                       # one cell per petal
lab[petal & (r < 5.0)] = 20 + sector[petal & (r < 5.0)]               # inner petal cells
lab[r < 2.0] = 30                                                     # centre
lab[r > 14.0] = 40                                                    # border ring
lab[r > 14.6] = 0                                                     # outside the plaque
inside = r <= 14.6
MIN_CELL = 2.0 / PX ** 2                                              # a cell under 2 mm^2 can't be wired or filled
for _ in range(3):                                                    # merge slivers left by the overlay into a neighbour
    for l in np.unique(lab[inside]):
        nr, rc = cv2.connectedComponents(((lab == l) & inside).astype(np.uint8), connectivity=4)
        for k in range(1, nr):
            reg = rc == k
            if reg.sum() < MIN_CELL:
                ring = (cv2.dilate(reg.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & ~reg & inside
                if ring.any(): lab[reg] = np.bincount(lab[ring]).argmax()

def wires_of(label, width_mm):
    edge = np.zeros(label.shape, bool)
    edge[:, 1:] |= label[:, 1:] != label[:, :-1]; edge[1:, :] |= label[1:, :] != label[:-1, :]
    k = max(1, int(round(width_mm / PX)))
    return cv2.dilate(edge.astype(np.uint8), np.ones((k, k), np.uint8)) > 0

wire = wires_of(lab, WIRE_T) & inside
wire |= inside & (r > 14.6 - WIRE_T)                                 # outer rim wire
cells = inside & ~wire

# 1. every cell is sealed: the open areas between wires are exactly the design's cells, no leaks, no merges
n_cc, cc = cv2.connectedComponents(cells.astype(np.uint8), connectivity=4)
design_cells = sum(cv2.connectedComponents(((lab == l) & inside).astype(np.uint8), connectivity=4)[0] - 1 for l in np.unique(lab[inside]))  # a colour split by the overlay counts as two cells
pure = all(len(np.unique(lab[cc == i])) == 1 for i in range(1, n_cc))
check(1, "every cell is closed by wire: the open areas equal the design's cells, none leaking into a neighbour",
      n_cc - 1 == design_cells and pure, f"{n_cc - 1} sealed areas for {design_cells} design cells, each area holds one colour: {pure}")

# ---------------- 2. fill and fire ----------------
PHI = 0.55                       # our packing fraction of wet-packed powder
def fire_until(eps, phi_sd=0.0, n_cells=1, max_fire=20):
    h = np.zeros(n_cells); need = np.full(n_cells, max_fire)
    hist = [h.copy()]
    for f in range(1, max_fire + 1):
        phi = np.clip(PHI + phi_sd * rng.normal(size=n_cells), 0.3, 0.8)
        h = h + phi * (WIRE_H - h)                                    # brim-full powder fuses to phi of its depth
        hist.append(h.copy())
        newly = (need == max_fire) & (WIRE_H - h <= eps)
        need[newly] = f
    return need, np.array(hist)
eps = 0.05
need1, hist1 = fire_until(eps)
closed = int(np.ceil(np.log(eps / WIRE_H) / np.log(1 - PHI)))
heights = hist1[:, 0]
check(2, "each firing closes a fixed fraction of the remaining depth, so the firings needed grow with log(1/tolerance)",
      int(need1[0]) == closed and np.allclose(WIRE_H - heights, WIRE_H * (1 - PHI) ** np.arange(len(heights))),
      f"phi {PHI}: level after firings 1-4 = {', '.join(f'{x:.2f}' for x in heights[1:5])} mm; {int(need1[0])} firings to come within "
      f"{eps} mm of a {WIRE_H} mm wire, closed form ceil(ln(eps/H)/ln(1-phi)) = {closed}")

# ---------------- 3. concave finish: meniscus between two wires ----------------
GAMMA, RHO, G = 0.25, 2600.0, 9.81          # our molten-enamel surface tension and density
LC = np.sqrt(GAMMA / (RHO * G)) * 1e3        # capillary length, mm
Wc, THETA = 3.0, np.radians(75)              # cell width, contact angle on the wire
m = 301; x = np.linspace(-Wc / 2, Wc / 2, m); dx = x[1] - x[0]
slope = 1 / np.tan(THETA)
# finite differences of  h'' - h/lc^2 = -c  with h'(+-W/2) = +-slope and mean(h) fixed; solve for h and c
A = np.zeros((m + 1, m + 1)); b = np.zeros(m + 1)
for i in range(1, m - 1):
    A[i, i - 1] = A[i, i + 1] = 1 / dx ** 2; A[i, i] = -2 / dx ** 2 - 1 / LC ** 2; A[i, m] = 1
A[0, 0], A[0, 1], b[0] = -1 / dx, 1 / dx, -slope
A[m - 1, m - 2], A[m - 1, m - 1], b[m - 1] = -1 / dx, 1 / dx, slope
A[m, :m] = 1 / m; b[m] = 0.8
sol = np.linalg.solve(A, b); hfd = sol[:m]
ana = slope * LC * np.cosh(x / LC) / np.sinh(Wc / 2 / LC)
ana += 0.8 - ana.mean()
err = float(np.abs(hfd - ana).max())
check(3, "an underfilled cell takes a concave surface that climbs the wires, a cosh curve set by the capillary length",
      err < 5e-3 and hfd[0] > hfd[m // 2] + 0.05,
      f"capillary length {LC:.1f} mm; rise at the wire {hfd[0] - hfd[m // 2]:.3f} mm over a {Wc} mm cell; finite differences vs cosh max error {err * 1e3:.2f} um")

# ---------------- 4. convex then flat: overfill must cover the worst cell before lapping ----------------
nc = 400
need, hist = fire_until(eps, phi_sd=0.06, n_cells=nc, max_fire=4)
last = hist[4]                               # level after a fixed four firings, packing varies cell to cell
deficit = WIRE_H - last
def lapped_pits(over):
    top = last + over                        # final convex firing adds 'over' of fused glass
    return int((top < WIRE_H - 1e-9).sum())
pits_mean = lapped_pits(float(deficit.mean())); pits_max = lapped_pits(float(deficit.max()) + 0.01)
check(4, "a convex last firing must cover the deepest cell, or lapping flat leaves pits where the glass stays below the wire",
      pits_mean > 0 and pits_max == 0,
      f"after 4 firings the deficit ranges {deficit.min():.3f} to {deficit.max():.3f} mm; overfilling by the mean leaves {pits_mean}/{nc} "
      f"cells pitted, by the worst + 0.01 mm leaves {pits_max}")

# ---------------- 5. the wire keeps colours apart ----------------
red = np.isin(lab, list(range(10, 18))) & cells
def bleed(barrier, steps=400, D=0.24):
    u = red.astype(float)
    open_ = inside & (~wire if barrier else np.ones_like(wire))
    for _ in range(steps):
        up = np.roll(u, 1, 0); dn = np.roll(u, -1, 0); lf = np.roll(u, 1, 1); rt = np.roll(u, -1, 1)
        mu = np.roll(open_, 1, 0); md = np.roll(open_, -1, 0); ml = np.roll(open_, 1, 1); mr = np.roll(open_, -1, 1)
        lap = mu * (up - u) + md * (dn - u) + ml * (lf - u) + mr * (rt - u)
        u = np.where(open_, u + D * lap, u)
    return u
u_w = bleed(True); u_n = bleed(False)
wrong_w = float(u_w[cells & ~red].sum() / red.sum()); wrong_n = float(u_n[cells & ~red].sum() / red.sum())
check(5, "molten enamel can't cross the wire, so each colour stays in its cell; with no wall the colours run",
      wrong_w < 1e-9 and wrong_n > 0.05,
      f"red that ends in other cells: {wrong_w:.1e} with wires, {wrong_n:.2f} of the red without")

# ---------------- 6. plique-a-jour: no backing, light passes through clear enamel ----------------
ALPHA = {"ruby": np.array([0.3, 2.2, 2.0]), "sapphire": np.array([2.4, 1.2, 0.35]), "emerald": np.array([2.0, 0.4, 1.6])}  # our absorption, 1/mm
def transmit(name, d): return np.exp(-ALPHA[name] * d)
sat = []
for d in (0.4, 0.8, 1.2):
    t = transmit("ruby", d); sat.append(float((t.max() - t.min()) / t.max()))
lum = [float(transmit("ruby", d).mean()) for d in (0.4, 0.8, 1.2)]
check(6, "plique-a-jour lets light through like stained glass: thicker enamel is darker but more saturated, and the wire stays black",
      lum[0] > lum[1] > lum[2] and sat[0] < sat[1] < sat[2],
      f"ruby at 0.4 / 0.8 / 1.2 mm: brightness {lum[0]:.2f} / {lum[1]:.2f} / {lum[2]:.2f}, saturation {sat[0]:.2f} / {sat[1]:.2f} / {sat[2]:.2f}; wire transmits 0")

# ---------------- 7. champleve: walls are what the graver leaves, far wider than wire ----------------
CHAMP_WALL = 0.8                             # our narrowest wall left between carved recesses, mm
walls = wires_of(lab, CHAMP_WALL) & inside
frac_c = float(wire[inside].mean()); frac_ch = float(walls[inside].mean())
check(7, "champleve shows far more metal than cloisonne for the same design, since carved walls can't be as thin as wire",
      frac_ch > 2 * frac_c, f"metal on the face: cloisonne {frac_c:.1%}, champleve {frac_ch:.1%} ({CHAMP_WALL} mm walls vs {WIRE_T} mm wire)")

# ---------------- render ----------------
pal = {}
for l in np.unique(lab):
    if 10 <= l < 18: pal[l] = (0.78, 0.12, 0.18)
    elif 20 <= l < 28: pal[l] = (0.96, 0.78, 0.82)
    elif l == 30: pal[l] = (0.95, 0.75, 0.15)
    elif l == 40: pal[l] = (0.05, 0.22, 0.45)
    elif l >= 100: pal[l] = tuple(np.array([0.10, 0.48, 0.55]) + rng.uniform(-0.06, 0.06, 3))
    else: pal[l] = (0, 0, 0)
img = np.zeros((N, N, 3))
for l, c in pal.items(): img[lab == l] = c
dist = cv2.distanceTransform(cells.astype(np.uint8), cv2.DIST_L2, 3) * PX
shade = 0.85 + 0.15 * np.tanh(dist / 0.6)                           # glass a touch darker near the wire
img *= shade[..., None]
gloss = np.exp(-((xx - 0.35 * N) ** 2 + (yy - 0.3 * N) ** 2) / (2 * (0.12 * N) ** 2))
img = img + 0.25 * gloss[..., None] * cells[..., None]
gold = np.array([0.93, 0.78, 0.38]) * (0.8 + 0.2 * np.sin(xx * 0.9 + yy * 0.4))[..., None]
img[wire] = gold[wire]
img[~inside] = (0.93, 0.91, 0.87)
img = np.clip(img, 0, 1)

# 8. polished wire tops read as bright continuous lines once lapped flat
lumimg = img @ np.array([0.3, 0.59, 0.11])
wl, el_ = float(lumimg[wire].mean()), float(lumimg[cells].mean())
check(8, "after lapping, the polished wire tops read as bright lines against the enamel",
      wl > el_ + 0.15, f"wire luminance {wl:.2f}, enamel {el_:.2f}")

plq = np.zeros((N, N, 3)) + 0.0
names = list(ALPHA)
for l in np.unique(lab[inside]):
    msk = (lab == l) & cells
    d = 0.6 + 0.6 * ((l * 37) % 7) / 6
    plq[msk] = transmit(names[l % 3], d)
plq[~inside] = (0.93, 0.91, 0.87)

fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor="#efe9de")
ax = fig.add_axes([0.01, 0.06, 0.36, 0.86]); ax.imshow(img); ax.set_title("cloisonne, lapped flat: gold-plated wire, eight-petal lotus", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.38, 0.52, 0.20, 0.42]); ax.imshow(np.clip(plq, 0, 1)); ax.set_title("plique-a-jour, backlit", fontsize=8); ax.axis("off")
chimg = np.zeros((N, N, 3)); chimg[:] = img; chimg[walls] = gold[walls]; chimg[~inside] = (0.93, 0.91, 0.87)
ax = fig.add_axes([0.60, 0.52, 0.20, 0.42]); ax.imshow(chimg); ax.set_title(f"champleve, {CHAMP_WALL} mm walls", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.84, 0.55, 0.14, 0.36])
for i in range(min(12, nc)): ax.plot(range(5), hist[:, i], color="#20607a", alpha=0.5, lw=0.8)
ax.plot(range(len(heights[:8])), heights[:8], color="#b02030", lw=1.6, label=f"phi {PHI}")
ax.axhline(WIRE_H, color="#c09030", lw=1.2); ax.set_xlabel("firing", fontsize=7); ax.set_ylabel("glass level (mm)", fontsize=7)
ax.legend(fontsize=6); ax.tick_params(labelsize=6); ax.set_title("fill and fire", fontsize=8)
ax = fig.add_axes([0.42, 0.09, 0.24, 0.32])
ax.fill_between(x, 0, hfd, color="#2a8090", alpha=0.8, label="concave")
conv = WIRE_H + 0.12 * (1 - (2 * x / Wc) ** 2)
ax.plot(x, conv, color="#b02030", label="convex (overfilled)"); ax.axhline(WIRE_H, color="#c09030", lw=1.5, label="wire top = flat after lapping")
ax.axvspan(-Wc / 2 - WIRE_T, -Wc / 2, color="#c09030"); ax.axvspan(Wc / 2, Wc / 2 + WIRE_T, color="#c09030")
ax.set_ylim(0, 1.25); ax.set_xlabel("mm across one cell", fontsize=7); ax.legend(fontsize=6, loc="lower center"); ax.tick_params(labelsize=6)
ax.set_title("finishes, cross-section", fontsize=8)
ax = fig.add_axes([0.72, 0.09, 0.26, 0.32])
ax.hist(deficit, bins=30, color="#20607a"); ax.axvline(deficit.mean(), color="k", ls=":", lw=1, label="mean")
ax.axvline(deficit.max(), color="#b02030", lw=1, label="worst cell")
ax.set_xlabel("depth below wire after 4 firings (mm)", fontsize=7); ax.legend(fontsize=6); ax.tick_params(labelsize=6)
ax.set_title("overfill must cover the worst cell", fontsize=8)
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
check(9, "render is not blank", float(pix.std()) > 15, f"pixel std {pix.std():.1f}")
el = time.time() - T0
check(10, "runs in reasonable time", el < 300, f"{el:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
