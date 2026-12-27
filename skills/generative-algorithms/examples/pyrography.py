"""Pyrography: burning a drawing into wood with a hot tip; tone from temperature, dwell, tip and grain.

Source read: Wikipedia, Pyrography (solid-point burners at a fixed temperature, wire-nib burners with variable
temperature, tone from tip type, temperature and how the iron is applied, grain can push the pen off its path,
burn slower along the grain, softwood burns faster and needs less heat than hardwood, light fine-grained
hardwoods such as basswood are common because their grain is not obtrusive, avoid over-charring).

Our model (not measured wood data): the wood surface is a 2-D sheet (0.1 mm cells) with heat diffusing
faster along the grain than across it and a loss into the depth; the tip holds its contact disc at the
tip temperature; char grows by first-order Arrhenius kinetics dC/dt = A exp(-E / R T) (1 - C). Softwood and
earlywood char faster (larger A) than hardwood and latewood; pine has strong early/late bands, basswood
almost none. Tone on the board is the char fraction.
Run: python pyrography.py --out pyrography.png
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="pyrography.png"); args = ap.parse_args()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)

DX = 0.1                 # mm per cell
ALPHA = 0.15             # mm^2/s thermal diffusivity across the grain (ours)
ANISO = 2.0              # along-grain / across-grain diffusivity (ours)
LOSS = 0.4               # 1/s, heat lost into the board's depth and the air (ours)
E_R = 9000.0             # activation energy over R, kelvin (ours)
AMB = 293.0
WOODS = {               # pre-exponential factor for earlywood / latewood, band period (mm)
    "basswood": dict(A_early=8.0e5, A_late=7.2e5, period=1.2),
    "pine":     dict(A_early=2.0e6, A_late=4.8e5, period=2.0),
    "maple":    dict(A_early=4.0e5, A_late=3.6e5, period=1.0),
}
DT = 0.2 * DX * DX / (ALPHA * ANISO)

class Board:
    def __init__(self, h, w, wood="basswood", grain="x"):
        self.T = np.full((h, w), AMB); self.C = np.zeros((h, w))
        p = WOODS[wood]; self.grain = grain
        y = np.arange(h)[:, None] * DX if grain == "x" else np.arange(w)[None, :] * DX
        late = (np.mod(y, p["period"]) / p["period"]) > 0.65                 # bands lie along the grain
        self.A = np.broadcast_to(np.where(late, p["A_late"], p["A_early"]), (h, w)).copy()
        self.late = np.broadcast_to(late, (h, w)).copy()
    def step(self, tip=None):
        T = self.T
        p = np.pad(T, 1, mode="edge")
        lap_x = (p[1:-1, 2:] + p[1:-1, :-2] - 2 * T) / DX ** 2
        lap_y = (p[2:, 1:-1] + p[:-2, 1:-1] - 2 * T) / DX ** 2
        ax, ay = (ALPHA * ANISO, ALPHA) if self.grain == "x" else (ALPHA, ALPHA * ANISO)
        T = T + DT * (ax * lap_x + ay * lap_y - LOSS * (T - AMB))
        if tip is not None:
            (cx, cy), r, Ttip = tip
            hh, ww = T.shape
            yy, xx = np.ogrid[:hh, :ww]
            disc = (xx - cx) ** 2 + (yy - cy) ** 2 <= (r / DX) ** 2
            T[disc] = Ttip
        self.T = T
        self.C += DT * self.A * np.exp(-E_R / T) * (1 - self.C)
        np.clip(self.C, 0, 1, out=self.C)
    def cool(self, seconds=1.0):
        for _ in range(int(seconds / DT)): self.step()

def stroke(board, p0, p1, speed, Ttip_c, r=0.3, dwell_start=0.0, cool=0.8):
    """move the tip from p0 to p1 (mm) at speed (mm/s); temperatures in Celsius."""
    Ttip = Ttip_c + 273.0
    p0, p1 = np.array(p0, float), np.array(p1, float)
    L = np.linalg.norm(p1 - p0); n = max(int(L / speed / DT), 1)
    for _ in range(int(dwell_start / DT)): board.step(((p0 / DX), r, Ttip))
    for i in range(n + 1):
        q = p0 + (p1 - p0) * i / n
        board.step(((q / DX), r, Ttip))
    board.cool(cool)

def line_stats(C, row, x0, x1):
    seg = C[:, int(x0 / DX):int(x1 / DX)]
    prof = seg.mean(1)
    width = float((prof > 0.05).sum() * DX)                # width where the wood is visibly scorched (5% char)
    return float(seg[int(row / DX)].mean()), width

H, W = 60, 160                                     # 6 x 16 mm test boards

# ---------- 1: slower strokes burn darker and wider ----------
res1 = {}
for v in (1.0, 2.0, 4.0, 8.0):
    b = Board(H, W, "basswood"); stroke(b, (2, 3), (14, 3), v, 450)
    res1[v] = line_stats(b.C, 3, 5, 11)
tones = [res1[v][0] for v in (1.0, 2.0, 4.0, 8.0)]; widths = [res1[v][1] for v in (1.0, 2.0, 4.0, 8.0)]
check(1, "pulling the pen slower burns a darker and wider line",
      all(a > b for a, b in zip(tones, tones[1:])) and widths[0] > widths[-1],
      ", ".join(f"{v:g} mm/s: tone {t:.2f}, width {w:.2f} mm" for v, t, w in zip((1, 2, 4, 8), tones, widths)))

# ---------- 2: temperature matters more than time ----------
def tone_at(Tc, v, wood="basswood", grain="x"):
    b = Board(H, W, wood, grain); stroke(b, (2, 3), (14, 3), v, Tc); return line_stats(b.C, 3, 5, 11)[0]
t400, t450, t400slow = tone_at(400, 4.0), tone_at(450, 4.0), tone_at(400, 2.0)
check(2, "a wire-nib burner turned up 50 C darkens a line more than pulling at half the speed",
      t450 - t400 > t400slow - t400 > 0,
      f"400 C at 4 mm/s {t400:.2f}; 450 C at 4 mm/s {t450:.2f}; 400 C at 2 mm/s {t400slow:.2f}")

# ---------- 3: a dot spreads along the grain ----------
b = Board(80, 80, "basswood")
for _ in range(int(1.2 / DT)): b.step(((40, 40), 0.3, 480 + 273))
b.cool(0.8)
m = b.C > 0.05
ys, xs = np.nonzero(m)
aspect = (xs.max() - xs.min() + 1) / (ys.max() - ys.min() + 1)
check(3, "a held dot burns an oval stretched along the grain, since heat runs faster along the fibres",
      aspect > 1.15, f"burnt dot {(xs.max()-xs.min()+1)*DX:.2f} mm along vs {(ys.max()-ys.min()+1)*DX:.2f} mm across (x{aspect:.2f})")

# ---------- 4: softwood needs less heat ----------
target = tone_at(450, 3.0, "maple")
lo, hi = 300.0, 450.0
for _ in range(18):
    mid = (lo + hi) / 2
    if tone_at(mid, 3.0, "pine") < target: lo = mid
    else: hi = mid
check(4, "softwood burns faster: pine reaches the tone of maple at 450 C with a cooler tip",
      450 - hi > 15, f"maple 450 C tone {target:.2f}; pine matches it at {hi:.0f} C ({450-hi:.0f} C cooler)")

# ---------- 5: obtrusive grain: stripes across pine, little across basswood ----------
def stripe(wood):
    b = Board(H, W, wood, grain="y")                  # grain runs down the board: the stroke crosses the bands
    stroke(b, (2, 3), (14, 3), 3.0, 430)
    row = b.C[int(3 / DX), int(3 / DX):int(13 / DX)]
    return float(row.std() / row.mean()), row
s_pine, row_pine = stripe("pine"); s_bass, row_bass = stripe("basswood")
check(5, "a stroke across pine's bands prints light and dark stripes; across basswood it stays even",
      s_pine > 3 * s_bass and s_pine > 0.15, f"tone variation along the stroke: pine {s_pine:.2f}, basswood {s_bass:.2f}")

# ---------- 6: shading by speed ----------
b = Board(H, W, "basswood")
for k, v in enumerate((0.8, 1.5, 3.0, 6.0, 12.0)):
    stroke(b, (1 + 3 * k, 1), (1 + 3 * k, 5), v, 450, cool=0.3)
shade = [float(b.C[int(2 / DX):int(4 / DX), int((1 + 3 * k) / DX) - 3:int((1 + 3 * k) / DX) + 4].mean()) for k in range(5)]
check(6, "a scale of five strokes from slow to fast gives five separate tones",
      all(a > b_ + 0.03 for a, b_ in zip(shade, shade[1:])), "tones " + ", ".join(f"{s:.2f}" for s in shade))

# ---------- 7: pressing harder widens the contact and the line ----------
def press_width(load):
    r = 0.3 * load ** (1 / 3)                           # Hertz-like contact radius (ours)
    b = Board(H, W, "basswood"); stroke(b, (2, 3), (14, 3), 3.0, 450, r=r)
    return line_stats(b.C, 3, 5, 11)
(w1t, w1), (w8t, w8) = press_width(1.0), press_width(8.0)
check(7, "pressing harder spreads the tip's contact and burns a wider line at the same speed",
      w8 > 1.3 * w1, f"light {w1:.2f} mm (tone {w1t:.2f}), eight times the load {w8:.2f} mm (tone {w8t:.2f})")

# ---------- 8: landing the pen before moving leaves a blob ----------
b = Board(H, W, "basswood"); stroke(b, (3, 3), (14, 3), 4.0, 450, dwell_start=0.5)
blob = float(b.C[int(3 / DX), int(3 / DX)])
mid_ = float(b.C[int(3 / DX), int(8 / DX):int(10 / DX)].mean())
bw = float((b.C[:, int(3 / DX)] > 0.05).sum() * DX); mw = float((b.C[:, int(9 / DX)] > 0.05).sum() * DX)
check(8, "resting the hot tip half a second before moving burns a dark blob at the start of the line",
      blob > mid_ + 0.1 and bw >= mw, f"start {blob:.2f} ({bw:.1f} mm wide) vs mid-stroke {mid_:.2f} ({mw:.1f} mm)")

# ---------- picture: a small burnt drawing on basswood and pine ----------
def drawing(wood):
    b = Board(140, 220, wood, grain="x")
    rng = np.random.default_rng(4)
    # leaf outline, slow
    t = np.linspace(0, np.pi, 14)
    up = np.c_[3 + 15 * t / np.pi, 7 - 4.5 * np.sin(t)]; dn = np.c_[3 + 15 * t[::-1] / np.pi, 7 + 4.5 * np.sin(t[::-1])]
    pts = np.vstack([up, dn])
    for a, c in zip(pts[:-1], pts[1:]): stroke(b, a, c, 3.0, 440, cool=0.05)
    stroke(b, (2, 7), (18, 7), 2.5, 440, cool=0.05)
    for k in range(1, 7):                              # veins, faster and cooler
        x0 = 3 + 2.1 * k
        for s in (-1, 1): stroke(b, (x0, 7), (x0 + 1.6, 7 + s * 3.4 * np.sin(np.pi * (x0 - 3) / 15)), 5.0, 420, cool=0.05)
    for k in range(18):                               # shading hatch, varied speed
        y = 1.0 + 0.3 * k; stroke(b, (16.5, y), (21, y + 1), 1.5 + 0.4 * k, 430, cool=0.05)
    b.cool(0.5)
    return b.C
art_b, art_p = drawing("basswood"), drawing("pine")
def wood_rgb(C, wood):
    base = np.array([0.93, 0.85, 0.70]) if wood == "basswood" else np.array([0.92, 0.80, 0.58])
    late_dark = 0.03 if wood == "basswood" else 0.12
    y = np.arange(C.shape[0])[:, None] * DX
    p = WOODS[wood]["period"]; late = ((np.mod(y, p) / p) > 0.65).astype(float)
    wood_c = base[None, None, :] * (1 - late_dark * late)[..., None]
    char = np.array([0.18, 0.09, 0.04])
    return wood_c * (1 - C[..., None]) + char * C[..., None]

# ---------- render ----------
fig = plt.figure(figsize=(12.8, 7.2), dpi=100); fig.patch.set_facecolor("#efe9dc")
ax = fig.add_axes([0.01, 0.52, 0.38, 0.42]); ax.imshow(np.broadcast_to(wood_rgb(art_b, "basswood"), art_b.shape + (3,))); ax.set_title("basswood: fine grain, even burn", fontsize=9); ax.axis("off")
ax = fig.add_axes([0.01, 0.06, 0.38, 0.42]); ax.imshow(np.broadcast_to(wood_rgb(art_p, "pine"), art_p.shape + (3,))); ax.set_title("pine: same strokes, banded and darker", fontsize=9); ax.axis("off")
ax = fig.add_axes([0.45, 0.58, 0.24, 0.34])
ax.plot((1, 2, 4, 8), tones, "o-", label="tone"); ax2 = ax.twinx(); ax2.plot((1, 2, 4, 8), widths, "s--", color="C1", label="width mm")
ax.set_xscale("log"); ax.set_xticks([1, 2, 4, 8]); ax.set_xticklabels(["1", "2", "4", "8"]); ax.minorticks_off(); ax.set_xlabel("pen speed (mm/s)", fontsize=7); ax.set_title("speed vs tone and width (450 C)", fontsize=8); ax.tick_params(labelsize=6); ax2.tick_params(labelsize=6)
ax = fig.add_axes([0.75, 0.58, 0.23, 0.34])
bb = Board(80, 80, "basswood")
for _ in range(int(1.2 / DT)): bb.step(((40, 40), 0.3, 480 + 273))
ax.imshow(1 - bb.C[25:55, 25:55], cmap="copper", vmin=0, vmax=1); ax.set_title("held dot: heat runs along the grain (x)", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.45, 0.10, 0.24, 0.34])
xx_ = np.arange(row_pine.size) * DX
ax.plot(xx_, row_pine, label="pine"); ax.plot(xx_, row_bass, label="basswood")
ax.set_xlabel("mm along a stroke across the grain", fontsize=7); ax.set_ylabel("char", fontsize=7); ax.legend(fontsize=6); ax.tick_params(labelsize=6)
ax = fig.add_axes([0.75, 0.10, 0.23, 0.34]); ax.bar([f"{v:g}" for v in (0.8, 1.5, 3, 6, 12)], shade, color="#6b3d1e")
ax.set_xlabel("speed mm/s (shading scale)", fontsize=7); ax.tick_params(labelsize=6)
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
check(9, "render is not blank", float(pix.std()) > 15, f"pixel std {pix.std():.1f}")
el = time.time() - T0
check(10, "runs in reasonable time", el < 300, f"{el:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
