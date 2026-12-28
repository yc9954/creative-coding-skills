"""Marquetry: pictures from cut wood veneers; partie and contre-partie, kerf gaps, sand shading, grain, balance veneers.

Source read: Wikipedia, Marquetry (two glued sheets cut together give a partie and contre-partie with the same
design; knife or fret / scroll saw cutting; laser cutting where the offset sets the gap between pieces; sand
shading by dipping a piece in hot sand for a few seconds; quarter-sawn veneers matched symmetrically; a
balancing veneer on the other face of the board offsets the stresses; boxwood near-white, ebony near-black,
sycamore takes dye; Boulle's tortoiseshell and brass).

Our models: kerf and bevel geometry from first principles (a saw of kerf k tilted by theta through a stack of
thickness t); sand shading as in-plane heat conduction from the buried part of the veneer with Arrhenius
scorching; grain as anisotropic noise per piece, read back with a structure tensor; panel warp from classical
lamination with a moisture strain in the veneer. All material numbers are ours.
Run: python marquetry.py --out marquetry.png
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="marquetry.png"); args = ap.parse_args()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)

PX = 0.1                         # mm per pixel
H, W = 300, 400

# ---------------- grain textures ----------------
def grain(h, w, angle_deg, period=1.2, seed=0):
    r = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(float) * PX
    a = np.radians(angle_deg)
    v = -xx * np.sin(a) + yy * np.cos(a); u = xx * np.cos(a) + yy * np.sin(a)
    n = cv2.GaussianBlur(r.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 6)
    n /= n.std() + 1e-9
    return 0.5 + 0.5 * np.sin(2 * np.pi * v / period + 1.2 * n + 0.15 * np.sin(u / 7))
def orientation(tex, mask):
    gy, gx = np.gradient(cv2.GaussianBlur(tex.astype(np.float32), (0, 0), 1.0))
    jxx, jyy, jxy = (gx * gx)[mask].sum(), (gy * gy)[mask].sum(), (gx * gy)[mask].sum()
    theta_g = 0.5 * np.degrees(np.arctan2(2 * jxy, jxx - jyy))     # dominant gradient direction
    return (theta_g + 90) % 180                                      # grain runs across the gradient

# ---------- 1: grain direction of each piece reads back ----------
errs = []
for ang in (0, 30, 75, 120, 160):
    tex = grain(120, 120, ang, seed=ang)
    est = orientation(tex, np.ones_like(tex, bool))
    errs.append(abs(((est - ang) + 90) % 180 - 90))
check(1, "each piece's grain direction can be read back from its texture (structure tensor)",
      max(errs) < 5, "errors " + ", ".join(f"{e:.1f}" for e in errs) + " deg for 0 / 30 / 75 / 120 / 160 deg")

# ---------- 2: partie and contre-partie ----------
yy, xx = np.mgrid[0:H, 0:W].astype(float)
motif = np.zeros((H, W), np.uint8)
t = np.linspace(0, 2 * np.pi, 9)[:-1]
for k, th in enumerate(t):                                          # a rosette of eight petals
    cx, cy = 200 + 70 * np.cos(th), 150 + 70 * np.sin(th)
    cv2.ellipse(motif, (int(cx), int(cy)), (52, 20), np.degrees(th), 0, 360, 1, -1)
cv2.circle(motif, (200, 150), 38, 1, -1)
motif = motif.astype(bool)
KERF = 0.25                                                         # mm, fretsaw blade (ours)
edge = cv2.morphologyEx(motif.astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0
kerf_px = max(int(round(KERF / PX)), 1)
cut = cv2.dilate(edge.astype(np.uint8), np.ones((kerf_px, kerf_px), np.uint8)) > 0
LIGHT, DARK = np.array([0.90, 0.82, 0.62]), np.array([0.24, 0.15, 0.10])
def panel(bg, fg):
    img = np.where(motif[..., None], fg, bg) * 1.0
    img[cut] = [0.05, 0.04, 0.03]                                    # glue line where the saw took wood
    return img
partie, contre = panel(LIGHT, DARK), panel(DARK, LIGHT)
inside = ~cut
swap = np.all(np.isclose(partie[inside & motif], DARK), 1).mean() == 1 and np.all(np.isclose(contre[inside & motif], LIGHT), 1).mean() == 1
gap_area = cut.sum() * PX * PX
perimeter = edge.sum() * PX / 2                                     # the morphological edge is about two pixels wide
check(2, "cutting two glued sheets together gives a partie and a contre-partie with the colours swapped, the saw's kerf left as glue lines",
      swap and abs(gap_area / perimeter - KERF) < 0.12,
      f"colours swapped: {swap}; glue-line area / cut length {gap_area/perimeter:.2f} mm for a {KERF} mm kerf")

# ---------- 3: bevel cutting closes the kerf (ours) ----------
T_VEN = 0.6                                                          # veneer thickness, mm
def bevel_gap(theta_deg, kerf=KERF, t=T_VEN):
    """saw tilted by theta through a two-sheet stack; the top sheet's piece drops into the bottom sheet's hole.
    Section: hole in the bottom sheet spans x in [s, s+w]; the piece from the top sheet is offset by t*tan(theta)."""
    th = np.radians(theta_deg)
    left_wall = lambda z: -z * np.tan(th)                          # the cut leans so the lower sheet's hole is smaller
    piece_right = left_wall(0.0) - kerf / 2                         # edge of the piece in the top sheet
    hole_left = left_wall(t) + kerf / 2                             # edge of the hole in the bottom sheet, one sheet lower
    return hole_left - piece_right                                  # gap seen on the face when the piece is set in
thetas = np.linspace(0, 30, 301); gaps = np.array([bevel_gap(a) for a in thetas])
lin = np.polyfit(np.tan(np.radians(thetas)), gaps, 1)
th_star = float(np.degrees(np.arctan(-lin[1] / lin[0])))
pred = float(np.degrees(np.arctan(KERF / T_VEN)))
check(3, "tilting the saw so tan(theta) = kerf / stack thickness closes the gap between piece and hole",
      abs(gaps[0] - KERF) < 1e-9 and abs(th_star - pred) < 0.5,
      f"gap with an upright saw {gaps[0]:.2f} mm; gap falls to zero at {th_star:.1f} deg, atan(k/t) = {pred:.1f} deg (kerf {KERF} mm, veneer {T_VEN} mm)")

# ---------- 4 and 5: sand shading ----------
def sand_shade(seconds, T_sand=260 + 273.0, n=600, buried=200):
    """a strip of veneer, the bottom `buried` px in hot sand; heat conducts up the veneer and is lost to air."""
    T = np.full(n, 293.0); C = np.zeros(n); alpha, dx, loss = 0.15, 0.02, 0.05
    dt = 0.2 * dx * dx / alpha
    for _ in range(int(seconds / dt)):
        T[:buried] = T_sand
        lap = np.zeros(n); lap[1:-1] = (T[2:] + T[:-2] - 2 * T[1:-1]) / dx ** 2
        T = T + dt * (alpha * lap - loss * (T - 293.0))
        C += dt * 6.0e9 * np.exp(-12000.0 / T) * (1 - C)
    return np.clip(C, 0, 1)
times = [2.0, 4.0, 8.0, 16.0]
bands = []
for s in times:
    C = sand_shade(s); above = C[200:]
    i = int(np.argmax(above < 0.2)); frac = (above[i - 1] - 0.2) / (above[i - 1] - above[i]) if i > 0 else 0
    bands.append(float((i - 1 + frac) * 0.02))                    # interpolated crossing, mm past the sand line
expo = float(np.polyfit(np.log(times), np.log(np.maximum(bands, 1e-6)), 1)[0])
check(4, "the longer a piece sits in the sand, the further the scorch creeps past the sand line: faster than heat spreads (t^0.5), since scorch also builds up with time, but slower than linear",
      all(a < b for a, b in zip(bands, bands[1:])) and 0.5 < expo < 1.0,
      ", ".join(f"{s:g} s: {b:.1f} mm" for s, b in zip(times, bands)) + f"; growth exponent {expo:.2f}")
Cs = sand_shade(6.0)
mono = bool(np.all(np.diff(Cs[200:400]) <= 1e-9))
check(5, "sand shading is darkest at the buried edge and fades smoothly into the piece",
      Cs[199] > 0.8 and mono and Cs[300] < 0.2, f"scorch at the sand line {Cs[199]:.2f}, 0.5 mm up {Cs[225]:.2f}, 2 mm up {Cs[300]:.2f}")

# ---------- 6: bookmatching ----------
leaf = grain(200, 100, 80, period=1.0, seed=3)
book = np.hstack([leaf, leaf[:, ::-1]]); slip = np.hstack([leaf, grain(200, 100, 80, period=1.0, seed=4)])
mirror_c = lambda im: float(np.corrcoef(im[:, :100].ravel(), im[:, 100:][:, ::-1].ravel())[0, 1])
check(6, "bookmatched leaves from one log mirror each other across the joint; leaves from different logs do not",
      mirror_c(book) > 0.99 and mirror_c(slip) < 0.3, f"mirror correlation: bookmatched {mirror_c(book):.3f}, unmatched {mirror_c(slip):.3f}")

# ---------- 7: laser offset ----------
def laser_gap(offset, kerf=0.15):
    return kerf - 2 * offset                                        # each piece grown by the offset on its side
offs = [0.0, 0.025, 0.05, 0.075]
gl = [laser_gap(o) for o in offs]
check(7, "with a laser, offsetting each outline by half the beam width closes the gap between pieces",
      abs(gl[-1]) < 1e-9 and all(a > b for a, b in zip(gl, gl[1:])), "gap " + ", ".join(f"{o} mm offset: {g:.3f} mm" for o, g in zip(offs, gl)) + " (beam 0.15 mm, ours)")

# ---------- 8: balancing veneer ----------
def curvature(layers):
    """classical lamination: layers = list of (thickness mm, E GPa, free strain); returns curvature 1/m"""
    z0 = -sum(t for t, _, _ in layers) / 2; A = B = D = N = M = 0.0
    for t, E, eps in layers:
        z1 = z0 + t
        A += E * (z1 - z0); B += E * (z1 ** 2 - z0 ** 2) / 2; D += E * (z1 ** 3 - z0 ** 3) / 3
        N += E * eps * (z1 - z0); M += E * eps * (z1 ** 2 - z0 ** 2) / 2
        z0 = z1
    e0, k = np.linalg.solve(np.array([[A, B], [B, D]]), np.array([N, M]))
    return k * 1000.0                                               # per metre
EPS = -0.004                                                        # veneer shrinks 0.4% drying out (ours)
k_one = curvature([(T_VEN, 10.0, EPS), (12.0, 4.0, 0.0)])
k_bal = curvature([(T_VEN, 10.0, EPS), (12.0, 4.0, 0.0), (T_VEN, 10.0, EPS)])
m_, n_ = T_VEN / 12.0, 10.0 / 4.0; hh = (T_VEN + 12.0) / 1000.0
tim = 6 * EPS * (1 + m_) ** 2 / (hh * (3 * (1 + m_) ** 2 + (1 + m_ * n_) * (m_ ** 2 + 1 / (m_ * n_))))
check(8, "veneer on one face bows the board (matching Timoshenko's bilayer formula); a balancing veneer on the back cancels it",
      abs(abs(k_one) - abs(tim)) < 0.02 * abs(tim) and abs(k_bal) < 1e-9,
      f"one face {abs(k_one):.3f} 1/m (Timoshenko {abs(tim):.3f}); both faces {abs(k_bal):.1e} 1/m; a 400 mm panel bows {abs(k_one)*0.4**2/8*1000:.2f} mm")

# ---------------- picture: flowers in a vase ----------------
Hp, Wp = 420, 360
woods = {"sycamore": (np.array([0.93, 0.88, 0.76]), 90), "walnut": (np.array([0.42, 0.28, 0.18]), 90),
         "boxwood": (np.array([0.95, 0.86, 0.55]), 0), "ebony": (np.array([0.10, 0.08, 0.07]), 90),
         "green": (np.array([0.45, 0.58, 0.32]), 0), "rose": (np.array([0.78, 0.40, 0.38]), 0)}
canvas = np.zeros((Hp, Wp, 3)); labels = np.zeros((Hp, Wp), np.int32)
pieces = []
def add_piece(mask, wood, angle, shade_from=None):
    pieces.append((mask, wood, angle, shade_from))
yyp, xxp = np.mgrid[0:Hp, 0:Wp].astype(float)
bg = np.ones((Hp, Wp), bool); add_piece(bg, "sycamore", 90)
vase = np.zeros((Hp, Wp), np.uint8)
pts = np.array([[130, 400], [110, 330], [125, 270], [150, 250], [210, 250], [235, 270], [250, 330], [230, 400]], np.int32)
cv2.fillPoly(vase, [pts], 1); add_piece(vase.astype(bool), "walnut", 90)
for k, (x0, y0, x1, y1) in enumerate(((180, 250, 120, 110), (180, 250, 180, 80), (180, 250, 250, 120), (180, 250, 90, 190), (180, 250, 280, 190))):
    st = np.zeros((Hp, Wp), np.uint8); cv2.line(st, (x0, y0), (x1, y1), 1, 4); add_piece(st.astype(bool), "ebony", np.degrees(np.arctan2(y1 - y0, x1 - x0)))
    if k >= 3:
        lf = np.zeros((Hp, Wp), np.uint8); cv2.ellipse(lf, ((x0 + x1) // 2, (y0 + y1) // 2), (34, 12), np.degrees(np.arctan2(y1 - y0, x1 - x0)) + 25, 0, 360, 1, -1)
        add_piece(lf.astype(bool), "green", np.degrees(np.arctan2(y1 - y0, x1 - x0)) + 25)
    else:
        for p in range(6):
            th = p * np.pi / 3 + 0.3 * k
            pe = np.zeros((Hp, Wp), np.uint8)
            cv2.ellipse(pe, (int(x1 + 18 * np.cos(th)), int(y1 + 18 * np.sin(th))), (22, 11), np.degrees(th), 0, 360, 1, -1)
            add_piece(pe.astype(bool), "rose" if k != 1 else "boxwood", np.degrees(th), shade_from=(x1, y1))
        c = np.zeros((Hp, Wp), np.uint8); cv2.circle(c, (x1, y1), 9, 1, -1); add_piece(c.astype(bool), "walnut", 0)
for i, (mask, wood, ang, shade_from) in enumerate(pieces):
    col, _ = woods[wood]
    g = grain(Hp, Wp, ang, period=1.4, seed=i)
    piece = col[None, None, :] * (0.85 + 0.25 * g[..., None])
    if shade_from is not None:                                      # sand shading from the flower's centre outwards
        d = np.hypot(xxp - shade_from[0], yyp - shade_from[1]) * PX
        sc = np.clip(1 - (d - 0.8) / 2.5, 0, 1) ** 1.5
        piece = piece * (1 - 0.55 * sc[..., None])
    canvas[mask] = piece[mask]; labels[mask] = i
lines = cv2.morphologyEx(labels.astype(np.float32), cv2.MORPH_GRADIENT, np.ones((2, 2), np.uint8)) > 0
canvas[lines] = canvas[lines] * 0.45

# ---------- render ----------
fig = plt.figure(figsize=(12.8, 7.2), dpi=100); fig.patch.set_facecolor("#efe9dc")
ax = fig.add_axes([0.01, 0.06, 0.36, 0.88]); ax.imshow(np.clip(canvas, 0, 1)); ax.set_title("flowers in a vase: grain per piece, sand-shaded petals", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.39, 0.52, 0.22, 0.42]); ax.imshow(np.clip(partie, 0, 1)); ax.set_title("partie", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.62, 0.52, 0.22, 0.42]); ax.imshow(np.clip(contre, 0, 1)); ax.set_title("contre-partie", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.87, 0.52, 0.12, 0.42]); ax.imshow(book, cmap="copper", aspect="auto"); ax.set_title("bookmatch", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.42, 0.10, 0.17, 0.30]); ax.plot(thetas, gaps, color="#5a3a20"); ax.axhline(0, color="k", lw=0.5); ax.axvline(pred, color="k", ls=":", lw=0.8)
ax.set_xlabel("saw tilt (deg)", fontsize=7); ax.set_ylabel("gap (mm)", fontsize=7); ax.tick_params(labelsize=6)
ax = fig.add_axes([0.63, 0.10, 0.16, 0.30])
for s in (2.0, 6.0, 16.0): ax.plot(np.arange(600) * 0.02, sand_shade(s), label=f"{s:g} s")
ax.axvline(4.0, color="k", ls=":", lw=0.8); ax.set_xlabel("mm along the piece (sand below 4 mm)", fontsize=7); ax.legend(fontsize=6); ax.tick_params(labelsize=6)
ax = fig.add_axes([0.83, 0.10, 0.15, 0.30]); ax.bar(["one face", "balanced"], [abs(k_one), abs(k_bal)], color=["#7a5030", "#c8a070"])
ax.set_ylabel("curvature (1/m)", fontsize=7); ax.tick_params(labelsize=6)
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
check(9, "render is not blank", float(pix.std()) > 15, f"pixel std {pix.std():.1f}")
el = time.time() - T0
check(10, "runs in reasonable time", el < 300, f"{el:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
