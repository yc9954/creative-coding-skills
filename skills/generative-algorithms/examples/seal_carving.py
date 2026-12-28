"""Seal carving (zhuanke / tenkoku / jeongak): carve a mirrored face, ink it with seal paste, press it.

Source read: Wikipedia, Seal (East Asia) (zhuwen / shubun "red characters": the characters are raised and print
red; baiwen / hakubun "white characters": the background prints red; both mixed in one seal; faces carved in
mirror writing; soapstone, jade, horn, wood; silk-based paste of cinnabar, castor oil and silk, firm pressure
over a soft surface; plant-based paste with moxa, light pressure; a pile of felt or paper under the sheet helps
a clear impression; jitsuin need a red perimeter that entirely surrounds the name; jitsuin roughly 1.3 to 2.5 cm).

Our model (micrometres, 0.05 mm pixels): the face is a height field: the carved parts are cut down by a depth,
and the stone's face is not perfectly flat (a gentle warp). Paper pressed over a soft underlay reaches every
part of the face within a compression allowance of the highest point nearby; a hard table gives a small
allowance. Paste sits on the face in a lumpy film and a share of it moves to the paper where the paper touches.
Glyphs are our own squared strokes, not real characters.
Run: python seal_carving.py --out seal_carving.png
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="seal_carving.png"); args = ap.parse_args()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)

PX = 50.0                       # micrometres per pixel
N = 400                         # a 20 mm face
rng = np.random.default_rng(5)

def design(n=N):
    """our squared glyphs, as they should read on paper (1 = stroke); deliberately not mirror-symmetric"""
    m = np.zeros((n, n), np.uint8); s = n / 20.0                      # s px per mm
    pt = lambda x, y: (int(x * s), int(y * s))
    def L(*pts, w=1.3):
        for a, b in zip(pts[:-1], pts[1:]): cv2.line(m, pt(*a), pt(*b), 1, max(int(w * s), 1))
    L((3, 3), (9, 3), (9, 9), (5, 9), (5, 6), (7, 6))                       # spiral hook
    L((3, 12), (9, 12)); L((6, 12), (6, 17)); L((3, 17), (9, 17)); L((3, 14.5), (5, 14.5))
    L((12, 3), (17, 3)); L((14.5, 3), (14.5, 9)); L((12, 9), (17, 6.5))     # a diagonal
    L((12, 12), (12, 17), (17, 17)); L((12, 12), (17, 12), (17, 14.5)); L((14.5, 14.5), (16, 14.5))
    return m.astype(bool)
GLYPH = design()
BORDER = np.zeros((N, N), bool); BORDER[:20, :] = BORDER[-20:, :] = True; BORDER[:, :20] = BORDER[:, -20:] = True
yy, xx = np.mgrid[0:N, 0:N].astype(float)
WARP = 12.0 * ((xx / N - 0.5) ** 2 + 0.7 * (yy / N - 0.3) ** 2) * 4 - 6.0    # face out of flat, um (ours)

def carve(kind, depth=600.0, mirror=True):
    keep = (GLYPH | BORDER) if kind == "zhu" else (~GLYPH)                # what stays at the face
    if kind == "mixed":
        left = xx < N / 2
        keep = np.where(left, GLYPH | BORDER, ~GLYPH)
    if mirror: keep = keep[:, ::-1]
    return np.where(keep, 0.0, -depth) - WARP
def ink(face, thick=12.0, seed=1):
    r = np.random.default_rng(seed)
    lump = cv2.GaussianBlur(r.normal(0, 1, face.shape).astype(np.float32), (0, 0), 3); lump /= lump.std()
    paste = np.clip(thick * (1 + 0.35 * lump), 0, None)
    return np.where(face > face.max() - 60, paste, 0.0)               # the paste pad only meets the top of the face
def press(face, paste, allowance, window=41, take=0.6):
    """returns (print as it reads on paper, paste left on the face). window: how far the paper bends, px"""
    if window is None: top = np.full(face.shape, face.max())               # a rigid backing: one plane for the whole face
    else: top = cv2.dilate(face.astype(np.float32), np.ones((window, window), np.uint8))
    contact = face >= top - allowance
    moved = take * paste * contact
    return moved[:, ::-1], paste - moved                                    # face to face: the print is the face's mirror
def red(moved): return 1 - np.exp(-moved / 4.0)
SOFT, HARD = 40.0, 4.0           # felt underlay vs a hard table, um (ours)

# ---------- 1: the face is carved in mirror writing ----------
face = carve("zhu"); paste = ink(face); moved, _ = press(face, paste, SOFT)
pr = red(moved) > 0.5
corr = lambda a, b: float(np.corrcoef(a.ravel().astype(float), b.ravel().astype(float))[0, 1])
c_right, c_wrong = corr(pr[:, ::-1], GLYPH | BORDER), corr(pr, GLYPH | BORDER)
check(1, "a face carved in mirror writing prints the design the right way round",
      c_wrong > 0.95 and c_right < 0.7, f"print vs design {c_wrong:.3f}; print vs mirrored design {c_right:.3f}")

# ---------- 2: zhuwen and baiwen ----------
fz = carve("zhu"); fb = carve("bai")
pz = red(press(fz, ink(fz), SOFT)[0]) > 0.5; pb = red(press(fb, ink(fb), SOFT)[0]) > 0.5
gl = GLYPH.mean(); inner = ~BORDER
check(2, "zhuwen prints the characters red; baiwen prints the ground red and leaves the characters white",
      abs(pz[inner].mean() - GLYPH[inner].mean()) < 0.05 and abs(pb.mean() - (1 - gl)) < 0.05 and not pb[GLYPH].any(),
      f"red share: zhuwen {pz[inner].mean():.3f} (characters {GLYPH[inner].mean():.3f}), baiwen {pb.mean():.3f} (ground {1-gl:.3f}), baiwen red inside characters {pb[GLYPH].mean():.3f}")

# ---------- 3: carve deep enough for a soft underlay ----------
res3 = {}
for dep in (20, 40, 80, 300):
    f = carve("zhu", depth=dep); p = red(press(f, ink(f), SOFT)[0]) > 0.5
    res3[dep] = float(p[~(GLYPH | BORDER)].mean())
check(3, "over felt, ground cut shallower than the felt's give prints as a smudge; cutting deeper keeps it clean",
      res3[20] > 0.3 and res3[300] < 0.01, ", ".join(f"depth {d} um: ground inked {v:.2f}" for d, v in res3.items()))

# ---------- 4: felt makes up for a face that is not flat ----------
ph = red(press(fz, ink(fz), HARD, window=None)[0]) > 0.5; ps = red(press(fz, ink(fz), SOFT)[0]) > 0.5
want = GLYPH | BORDER
cov_h, cov_s = float(ph[want].mean()), float(ps[want].mean())
check(4, "on a hard table a slightly warped face prints patchy; a pile of felt under the sheet gives a clear impression",
      cov_s > 0.93 and cov_h < 0.8, f"raised strokes printed: hard table {cov_h:.2f}, felt {cov_s:.2f} (face warp {WARP.max()-WARP.min():.0f} um)")

# ---------- 5: paste runs out without re-inking ----------
pst = ink(fz); covs = []
for k in range(5):
    mv, pst = press(fz, pst, SOFT); covs.append(float((red(mv) > 0.5)[want].mean()))
check(5, "pressing again without re-inking gives fainter, broken impressions",
      covs[0] > 0.93 and all(a >= b for a, b in zip(covs, covs[1:])) and covs[-1] < 0.5, "solid share of the strokes: " + ", ".join(f"{c:.2f}" for c in covs))

# ---------- 6: the jitsuin border must close ----------
def ring_closed(prt):
    white = np.pad(~prt, 5, constant_values=True).astype(np.uint8)        # paper round the seal
    _, lab = cv2.connectedComponents(white, connectivity=4)
    return lab[0, 0] not in set(np.unique(lab[40:-40, 40:-40][white[40:-40, 40:-40] > 0]))
pz_any = red(press(fz, ink(fz), SOFT)[0]) > 0.15                         # any visible red
closed = ring_closed(pz_any)
chip = pz_any.copy(); chip[0:20, 180:200] = False                        # a chipped border
open_ = not ring_closed(chip)
check(6, "a zhuwen jitsuin's red border closes round the name; one chip in it opens the ring",
      closed and open_, f"intact border closed: {closed}; chipped border open: {open_}")

# ---------- 7: mixed zhu and bai ----------
fm = carve("mixed"); pm = red(press(fm, ink(fm), SOFT)[0]) > 0.5
lp, rp = pm[:, :N // 2], pm[:, N // 2:]
zl, zr = lp[GLYPH[:, :N // 2]].mean(), rp[GLYPH[:, N // 2:]].mean()
check(7, "a mixed seal prints red characters in one half and white characters in the other",
      zl > 0.93 and zr < 0.05, f"left half characters red {zl:.2f}; right half characters red {zr:.2f}")

# ---------- 8: a lumpy paste shows as mottling ----------
mvz, _ = press(fz, ink(fz, thick=12.0), SOFT); mth, _ = press(fz, ink(fz, thick=3.0), SOFT)
var_thick, var_thin = float(red(mvz)[want].std() / red(mvz)[want].mean()), float(red(mth)[want].std() / red(mth)[want].mean())   # coefficient of variation
mean_thin = float(red(mth)[want].mean())
check(8, "a thin, dry paste prints paler and more mottled than a well-charged one (unclear impressions mean the paste is too dry)",
      mean_thin < float(red(mvz)[want].mean()) and var_thin > var_thick, f"tone {float(red(mvz)[want].mean()):.2f} vs {mean_thin:.2f}; mottling {var_thick:.3f} vs {var_thin:.3f}")

# ---------- render ----------
paper = np.array([0.97, 0.95, 0.90]); cin = np.array([0.80, 0.12, 0.10])
def rgb(moved): a = red(moved)[..., None]; return paper * (1 - a) + cin * a
stone = lambda f: np.clip((f - f.min()) / (f.max() - f.min() + 1e-9), 0, 1)
fig = plt.figure(figsize=(12.8, 7.2), dpi=100); fig.patch.set_facecolor("#efe9dc")
panels = [(stone(fz), "zhuwen face (mirrored)", "gray"), (rgb(press(fz, ink(fz), SOFT)[0]), "zhuwen print, felt", None),
          (rgb(press(fb, ink(fb), SOFT)[0]), "baiwen print, felt", None), (rgb(press(fm, ink(fm), SOFT)[0]), "mixed zhu / bai", None),
          (rgb(press(fz, ink(fz), HARD, window=None)[0]), "zhuwen on a hard table", None), (rgb(press(carve("zhu", 20), ink(carve("zhu", 20)), SOFT)[0]), "ground cut only 20 um", None)]
for i, (im, title, cm) in enumerate(panels):
    ax = fig.add_axes([0.01 + 0.165 * i, 0.50, 0.155, 0.40]); ax.imshow(im, cmap=cm); ax.set_title(title, fontsize=8); ax.axis("off")
pst = ink(fz)
for k in range(4):
    mv, pst = press(fz, pst, SOFT)
    ax = fig.add_axes([0.01 + 0.125 * k, 0.06, 0.115, 0.34]); ax.imshow(rgb(mv)); ax.set_title(f"impression {k+1}, no re-inking", fontsize=7); ax.axis("off")
ax = fig.add_axes([0.56, 0.10, 0.18, 0.28]); ax.plot(list(res3.keys()), list(res3.values()), "o-", color="#a01810")
ax.set_xscale("log"); ax.set_xticks([20, 40, 80, 300]); ax.set_xticklabels(["20", "40", "80", "300"]); ax.minorticks_off(); ax.set_xlabel("ground cut depth (um)", fontsize=7); ax.set_ylabel("ground inked over felt", fontsize=7); ax.tick_params(labelsize=6)
ax = fig.add_axes([0.80, 0.10, 0.18, 0.28]); ax.bar(["hard", "felt"], [cov_h, cov_s], color=["#888", "#a01810"]); ax.set_ylabel("strokes printed", fontsize=7); ax.tick_params(labelsize=6)
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
check(9, "render is not blank", float(pix.std()) > 15, f"pixel std {pix.std():.1f}")
el = time.time() - T0
check(10, "runs in reasonable time", el < 300, f"{el:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
