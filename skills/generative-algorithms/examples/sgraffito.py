"""Sgraffito: scratch through coloured coats to reveal the layer beneath (facades, slipware, scratch art).

Source read: Wikipedia, Sgraffito (plaster tinted in contrasting colours applied in layers to a moistened
surface and the top scratched away; two contrasting slips on unfired pottery; painting variants; Italian
facades of the 15th and 16th centuries mostly weathered away; Bavaria, Engadin, Transylvania; the 1890 to 1915
revival; geometric xysta on the houses of Pyrgi, Chios).

Our model: a stack of coats with thicknesses t_k; a V tool with half-angle theta (from the vertical) and a flat
tip w0 cuts depth d along a path, so the cut depth at distance r is d - max(0, r - w0/2) / tan(theta) and the
colour seen is the coat at that depth. Weathering removes a noisy depth from everything; cutting a set coat
spalls chips off the groove edge as a percolation from the edge (our stand-in for brittle chipping).
Run: python sgraffito.py --out sgraffito.png
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="sgraffito.png"); args = ap.parse_args()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)

COATS = [("lime white", 1.0, (0.93, 0.91, 0.85)), ("red", 1.5, (0.66, 0.27, 0.20)), ("grey base", 99.0, (0.38, 0.38, 0.40))]
TOPS = np.cumsum([0] + [c[1] for c in COATS[:-1]])          # depth where each coat starts
COLS = np.array([c[2] for c in COATS])
def coat_at(depth):
    return np.clip(np.searchsorted(TOPS, depth, side="right") - 1, 0, len(COATS) - 1)
def cut_depth(r, d, theta_deg, w0=0.2):
    return np.maximum(d - np.maximum(np.abs(r) - w0 / 2, 0) / np.tan(np.radians(theta_deg)), 0)

# ---------- 1: the middle coat shows as an outline whose width is its thickness times tan(theta) ----------
R = np.arange(-6, 6, 0.005)                                   # mm, a section across a straight groove
def section(d, th, w0=0.2):
    return coat_at(cut_depth(R, d, th, w0))
res = []
for th in (30, 45, 60):
    k = section(3.5, th)
    band = float((k == 1).sum() * 0.005 / 2)                 # per side
    res.append((th, band, COATS[1][1] * np.tan(np.radians(th))))
check(1, "a V cut through to the base shows the middle coat as an outline, each side as wide as its thickness x tan(theta)",
      all(abs(b - p) < 0.02 for _, b, p in res),
      ", ".join(f"{th} deg: {b:.3f} mm (pred {p:.3f})" for th, b, p in res))

# ---------- 2: visible line width grows with depth ----------
res2 = []
for d in (1.4, 2.0, 3.0):
    k = section(d, 45)
    vis = float((k >= 1).sum() * 0.005)
    res2.append((d, vis, 2 * (d - COATS[0][1]) * np.tan(np.radians(45)) + 0.2))
check(2, "pressing deeper with the same V tool widens the coloured line by 2 x (depth - top coat) x tan(theta)",
      all(abs(v - p) < 0.02 for _, v, p in res2) and res2[0][1] < res2[1][1] < res2[2][1],
      ", ".join(f"depth {d} mm: {v:.2f} mm (pred {p:.2f})" for d, v, p in res2))

# ---------- 3: a cut that stops in the middle coat shows one colour, deeper shows two ----------
k_shallow, k_deep = section(1.8, 45), section(3.5, 45)
cols_s, cols_d = set(np.unique(k_shallow)) - {0}, set(np.unique(k_deep)) - {0}
check(3, "stopping inside the middle coat reveals only red; cutting to the base reveals grey edged with red",
      cols_s == {1} and cols_d == {1, 2},
      f"shallow cut shows {[COATS[i][0] for i in sorted(cols_s)]}, deep cut shows {[COATS[i][0] for i in sorted(cols_d)]}")

# ---------- picture plate: a geometric facade band ----------
PX = 0.25                                                     # mm per pixel
H, W = 240, 400
yy, xx = np.mgrid[0:H, 0:W].astype(float)
def dist_to_segments(segs):
    best = np.full((H, W), 1e9)
    for (ax_, ay), (bx, by) in segs:
        vx, vy = bx - ax_, by - ay; L2 = vx * vx + vy * vy + 1e-9
        t = np.clip(((xx - ax_) * vx + (yy - ay) * vy) / L2, 0, 1)
        best = np.minimum(best, np.hypot(xx - (ax_ + t * vx), yy - (ay + t * vy)))
    return best * PX
PERIOD = 40                                                    # px between motifs (10 mm)
segs_deep, fills = [], np.zeros((H, W), bool)
for x0 in range(0, W + PERIOD, PERIOD):
    segs_deep += [((x0, 40), (x0 + PERIOD / 2, 10)), ((x0 + PERIOD / 2, 10), (x0 + PERIOD, 40))]   # zigzag frieze
    segs_deep += [((x0, 200), (x0 + PERIOD / 2, 230)), ((x0 + PERIOD / 2, 230), (x0 + PERIOD, 200))]
    tri = np.array([[x0 + 8, 160], [x0 + PERIOD / 2, 70], [x0 + PERIOD - 8, 160]], np.int32)
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [tri], 1); fills |= m.astype(bool)
segs_deep += [((0, 50), (W, 50)), ((0, 190), (W, 190))]
depth = cut_depth(dist_to_segments(segs_deep), 3.2, 40)
depth = np.where(fills, np.maximum(depth, 1.8), depth)        # triangles scraped flat into the red coat
plate_k = coat_at(depth)

# ---------- 4: the facade pattern repeats at the motif spacing ----------
row = (plate_k[120] > 0).astype(float); row -= row.mean()
ac = np.correlate(row, row, "full")[row.size - 1:]; ac /= ac[0]
peak = int(np.argmax(ac[10:]) + 10)
check(4, "the scraped facade band repeats at its motif spacing",
      abs(peak - PERIOD) <= 1 and ac[peak] > 0.8, f"autocorrelation peak at {peak} px ({peak*PX:.1f} mm) for a {PERIOD} px motif, height {ac[peak]:.2f}")

# ---------- 5: weathering: a thin top coat loses the design first ----------
rng = np.random.default_rng(3)
noise = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 3); noise /= noise.std()
def weather(t1, years, rate=0.012):
    tops = np.array([0, t1, t1 + COATS[1][1]])
    out = []
    for yr in years:
        e = np.maximum(rate * yr * (1 + 0.5 * noise), 0)
        kk = np.clip(np.searchsorted(tops, np.minimum(depth + e, 99), side="right") - 1, 0, 2)
        img = COLS[kk]
        inside, outside = plate_k > 0, plate_k == 0
        out.append(float(np.abs(img[inside].mean(0) - img[outside].mean(0)).sum()))
    return np.array(out)
years = np.arange(0, 301, 10)
cthin, cthick = weather(0.5, years), weather(1.0, years)
def t50(c):
    i = np.argmax(c < 0.5 * c[0]); return float(years[i]) if c[i] < 0.5 * c[0] else np.inf
r50 = t50(cthick) / t50(cthin)
check(5, "weathering wears the top coat away: a coat half as thick loses half its contrast in about half the years",
      t50(cthin) < t50(cthick) and 1.5 < r50 < 2.6, f"50% contrast lost after {t50(cthin):.0f} years (0.5 mm top) vs {t50(cthick):.0f} years (1.0 mm), ratio {r50:.2f} (our rate 0.012 mm/year)")

# ---------- 6 and 7: scratching a set coat chips the edge ----------
def chips(hardness, n_edge=400, depth_cells=40, seed=0):
    r = np.random.default_rng(seed)
    gone = np.zeros((depth_cells, n_edge), bool)
    sizes = []
    for x in range(n_edge):
        if r.random() >= hardness * 0.5: continue          # this edge cell spalls
        stack = [(0, x)]; size = 0
        while stack:
            y, xx_ = stack.pop()
            if not (0 <= y < depth_cells and 0 <= xx_ < n_edge) or gone[y, xx_]: continue
            gone[y, xx_] = True; size += 1
            for dy, dx in ((1, 0), (0, 1), (0, -1), (-1, 0)):
                if r.random() < 0.62 * hardness: stack.append((y + dy, xx_ + dx))
        sizes.append(size)
    rag = float(gone.sum() / n_edge)                        # cells lost per unit of edge
    return (float(np.mean(sizes)) if sizes else 0.0), rag, gone
c3, r3, g3 = chips(0.3); c6, r6, g6 = chips(0.6); c9, r9, g9 = chips(0.8)
check(6, "chips get much bigger as the coat sets (a percolation from the edge, our model)",
      c6 > 2 * c3 and c9 > 4 * c6, f"mean chip size (cells): soft 0.3 -> {c3:.1f}, 0.6 -> {c6:.1f}, set 0.8 -> {c9:.1f}")
check(7, "the cut edge of a set coat is far more ragged than one cut while the plaster is still soft",
      r9 > 10 * r3, f"area chipped off per edge cell: 0.3 -> {r3:.2f}, 0.6 -> {r6:.2f}, 0.8 -> {r9:.2f}")

# ---------- 8: slipware: a scratch through white slip on a red body, glaze darkens both ----------
SLIP = [("white slip", 0.4, (0.92, 0.88, 0.78)), ("red body", 99.0, (0.62, 0.32, 0.20))]
tops_s = np.array([0, 0.4]); cols_s_ = np.array([s[2] for s in SLIP])
pot_depth = cut_depth(dist_to_segments([((60, 60), (340, 60)), ((60, 60), (200, 200)), ((340, 60), (200, 200))]), 0.7, 35)
pk = np.clip(np.searchsorted(tops_s, pot_depth, side="right") - 1, 0, 1)
glaze = np.array([0.95, 0.85, 0.55])                          # amber lead-style glaze tint (ours)
pot = cols_s_[pk] * glaze
lum = pot @ np.array([0.3, 0.59, 0.11])
cr = float(lum[pk == 0].mean() / lum[pk == 1].mean())
check(8, "on slipware the scratched lines read dark against the slip even under a tinted glaze",
      cr > 1.4, f"slip/line luminance ratio under glaze {cr:.2f}; line width {float((pk[:, 200] == 1).sum() * PX):.2f} mm at the top stroke")

# ---------- render ----------
plate_rgb = COLS[plate_k]
shade = np.clip(1 - 0.08 * np.gradient(depth, axis=0) / PX - 0.04 * np.gradient(depth, axis=1) / PX, 0.75, 1.15)
plate_rgb = np.clip(plate_rgb * shade[..., None], 0, 1)
e200 = np.maximum(0.012 * 60 * (1 + 0.5 * noise), 0)
old = COLS[np.clip(np.searchsorted(TOPS, np.minimum(depth + e200, 99), side="right") - 1, 0, 2)]
fig = plt.figure(figsize=(12.8, 7.2), dpi=100); fig.patch.set_facecolor("#efe9dc")
ax = fig.add_axes([0.01, 0.52, 0.46, 0.42]); ax.imshow(plate_rgb); ax.set_title("facade band: V cuts to the base, triangles scraped into the red coat", fontsize=9); ax.axis("off")
ax = fig.add_axes([0.01, 0.06, 0.46, 0.42]); ax.imshow(old); ax.set_title("the same band after 60 years of weathering (our rate)", fontsize=9); ax.axis("off")
ax = fig.add_axes([0.52, 0.60, 0.22, 0.32])
for th, col in ((30, "C0"), (60, "C1")):
    ax.plot(R, -cut_depth(R, 3.5, th), color=col, label=f"V {th} deg")
for t_ in TOPS[1:]: ax.axhline(-t_, color="k", lw=0.5, ls=":")
ax.set_xlim(-5, 5); ax.set_ylim(-4, 0.3); ax.set_title("groove sections through the coats (mm)", fontsize=8); ax.legend(fontsize=6); ax.tick_params(labelsize=6)
ax = fig.add_axes([0.78, 0.60, 0.20, 0.32]); ax.imshow(pot); ax.set_title("slipware under glaze", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.53, 0.10, 0.20, 0.36])
ax.plot(years, cthin / cthin[0], label="0.5 mm top coat"); ax.plot(years, cthick / cthick[0], label="1.0 mm top coat")
ax.set_xlabel("years", fontsize=7); ax.set_ylabel("design contrast", fontsize=7); ax.legend(fontsize=6); ax.tick_params(labelsize=6)
ax = fig.add_axes([0.77, 0.10, 0.22, 0.36])
sep = np.full((3, g3.shape[1]), 0.6)
edge = np.vstack([1.0 - g3[:20], sep, 1.0 - g6[:20], sep, 1.0 - g9[:20]])
ax.imshow(edge[:, :200], cmap="gray", vmin=0, vmax=1, aspect="auto"); ax.set_title("cut edge: soft, half-set, set", fontsize=8); ax.axis("off")
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
check(9, "render is not blank", float(pix.std()) > 15, f"pixel std {pix.std():.1f}")
el = time.time() - T0
check(10, "runs in reasonable time", el < 300, f"{el:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
