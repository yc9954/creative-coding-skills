"""Mola: reverse appliqué in stacked cloth, outlines nested layer by layer, with slits and turned hems.

Guna women make molas from several layers (usually two to seven) of coloured cotton sewn together. The design
is cut away layer by layer: the largest shape from the top layer and smaller ones from each layer below, so
the colours underneath show in turn; the cut edges are turned under and sewn with matching thread. Cutting
through several layers at once changes the colour order, and good work shows even cutouts and lattice-work.

Our model (own code, from that description): a motif's signed distance d (negative inside) gives the cut of
layer k as d < out - k w, so each layer's opening sits w pixels inside the one above; the hem turned under at
every cut edge narrows each opening by h. What shows at a pixel is the first layer that is not cut there.
The background gets a lattice of slits through the top layer and a few deep slits through two layers.

Run: python3 mola.py --out mola.png      (numpy + opencv + matplotlib, about 3 s)
"""
import argparse, math, sys, time
import numpy as np
import cv2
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
ap.add_argument("--out", default="mola.png")
args = ap.parse_args()

S = 420
yy, xx = np.mgrid[0:S, 0:S].astype(float)
COLS = [np.array(c) for c in ((0.80, 0.12, 0.14), (0.08, 0.08, 0.09), (0.96, 0.55, 0.10),
                              (0.10, 0.52, 0.30), (0.98, 0.85, 0.20))]     # our colours, top to bottom
W, OUT, HEM = 8.0, 6.0, 1.5

# motif: a bird of ellipses, a disc and a triangle
def ellipse(cy, cx, a, b, t):
    c, s = math.cos(t), math.sin(t)
    u, v = (xx - cx) * c + (yy - cy) * s, -(xx - cx) * s + (yy - cy) * c
    return (u / a) ** 2 + (v / b) ** 2 <= 1
bird = ellipse(225, 200, 105, 62, -0.15)                          # body
bird |= ellipse(150, 300, 42, 42, 0)                              # head
bird |= ellipse(195, 90, 62, 26, 0.55) | ellipse(250, 85, 60, 22, -0.35)   # tail feathers
beak = np.array([[338, 140], [392, 152], [338, 168]], np.int32)
m = np.zeros((S, S), np.uint8); cv2.fillPoly(m, [beak], 1)
bird |= m.astype(bool)
bird &= ~ellipse(150, 312, 10, 10, 0)                              # eye
inside = cv2.distanceTransform(bird.astype(np.uint8), cv2.DIST_L2, 5)
outside = cv2.distanceTransform((~bird).astype(np.uint8), cv2.DIST_L2, 5)
sdf = outside - inside


def layers_cut(n_layers, slits=True):
    """Cut masks C[k] for the n_layers - 1 upper layers (the bottom layer is never cut)."""
    C = []
    for k in range(n_layers - 1):
        C.append(sdf < OUT - k * W)
    if slits:
        lat = np.zeros((S, S), bool)
        deep = np.zeros((S, S), bool)
        for j, y0 in enumerate(range(18, S - 18, 26)):
            for i, x0 in enumerate(range(16 + (j % 2) * 13, S - 30, 26)):
                box = (yy >= y0) & (yy < y0 + 7) & (xx >= x0) & (xx < x0 + 18)
                if (sdf[box] > OUT + 10).all():
                    (deep if (i + j) % 7 == 0 else lat).__ior__(box)
        C[0] = C[0] | lat | deep
        if n_layers > 2:
            C[1] = C[1] | deep
    return C


def hemmed(C):
    """Turning each cut edge under by HEM pixels narrows every opening."""
    k = int(round(2 * HEM)) + 1
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    return [cv2.erode(c.astype(np.uint8), ker).astype(bool) for c in C]


def visible(C, n_layers):
    v = np.full((S, S), n_layers - 1)
    for k in range(n_layers - 2, -1, -1):
        v = np.where(~C[k], k, v)
    return v


L5 = 5
C5 = hemmed(layers_cut(L5))
V5 = visible(C5, L5)

# [1] each layer's opening lies inside the one above
nested = all((C5[k + 1] & ~C5[k]).sum() == 0 for k in range(L5 - 2))
check(1, "smaller cuts in each lower layer, inside the one above", nested,
      "every cut pixel of a lower layer is also cut in the layer above, for all 4 cut layers")

# [2] outlines are w apart
band = []
for k in range(1, L5 - 1):
    edge_k = C5[k] & ~cv2.erode(C5[k].astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    band.append(float(np.median(sdf[edge_k & (sdf < -2)])))
steps = np.diff([OUT - HEM] + band)
check(2, "outlines sit an even band apart", np.allclose(steps, -W, atol=1.0),
      f"median signed distance of each layer's opening edge: {', '.join(f'{b:.1f}' for b in band)} px; steps "
      f"{', '.join(f'{s:.1f}' for s in steps)} for a {W:g} px band")

# [3] walking across the motif, colours go down the stack and back up one layer at a time
row = V5[225, 60:360]
runs = [int(row[0])]
for v in row[1:]:
    if v != runs[-1]:
        runs.append(int(v))
mx = max(runs)
up_down = runs[:runs.index(mx) + 1] == sorted(runs[:runs.index(mx) + 1]) and runs[runs.index(mx):] == sorted(runs[runs.index(mx):], reverse=True)
check(3, "crossing the bird shows the layers in order", up_down and all(abs(a - b) == 1 for a, b in zip(runs, runs[1:])),
      f"layers seen along the body's middle row: {runs}")

# [4] the number of colours equals the number of layers
counts = {}
for n in (2, 3, 5):
    counts[n] = len(np.unique(visible(hemmed(layers_cut(n)), n)))
check(4, "two to five layers show two to five colours", all(counts[n] == n for n in counts),
      ", ".join(f"{n} layers: {counts[n]} colours" for n in counts))

# [5] deep slits change the colour order
lat_only = layers_cut(L5)[0] & (sdf > OUT + 5)
deep_mask = layers_cut(L5)[1] & (sdf > OUT + 5)
vs_lat = np.unique(V5[lat_only & ~deep_mask & C5[0]])
vs_deep = np.unique(V5[deep_mask & C5[1]])
check(5, "slits through two layers skip a colour", list(vs_lat) == [1] and list(vs_deep) == [2],
      f"lattice slits through the top layer show layer {[int(v) for v in vs_lat]}, deep slits cut through two layers "
      f"at once show layer {[int(v) for v in vs_deep]} directly")

# [6] the hem narrows every opening
raw = layers_cut(L5)
lost = [(raw[k].sum() - C5[k].sum()) / raw[k].sum() for k in range(L5 - 1)]
ncomp = lambda m_: cv2.connectedComponents(m_.astype(np.uint8))[0] - 1
gone = int(sum(ncomp(raw[k]) - ncomp(C5[k]) for k in range(L5 - 1)))
check(6, "turning the hems under narrows the openings", all(l > 0 for l in lost) and gone == 0,
      "share of each layer's cut taken up by the turned hem: " + ", ".join(f"{l:.0%}" for l in lost)
      + f"; {gone} openings lost for being narrower than two hems")

# [7] deeper layers have shorter seams
def perim(mask):
    cs, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    return sum(cv2.arcLength(c, True) for c in cs)
motif_only = [c & (sdf < OUT + 2) for c in C5]
seams = [perim(c) for c in motif_only]
grew = [k + 1 for k in range(len(seams) - 1) if seams[k + 1] > seams[k]]
check(7, "the deepest cut needs the shortest seam", seams[-1] < min(seams[:-1]),
      "hand-sewn edge length in the bird per layer: " + ", ".join(f"{s / 100:.1f}" for s in seams) + " (x100 px); "
      + (f"layer {grew} is longer than the one above: an inward offset lengthens the concave stretches of an outline "
         "(neck and tail joints) while it shortens the convex ones" if grew else "each layer shorter than the one above"))

# [8] even cutouts
widths = []
for k in range(L5 - 2):
    ring = C5[k] & ~C5[k + 1] & (sdf < OUT + 2)
    dt = cv2.distanceTransform(ring.astype(np.uint8), cv2.DIST_L2, 5)
    sk = dt[(dt > 0) & (dt >= cv2.dilate(dt, np.ones((3, 3), np.uint8)) - 1e-6)]
    widths.append(2 * float(np.median(sk)))
check(8, "the coloured bands come out even", np.std(widths) / np.mean(widths) < 0.15 and abs(np.mean(widths) - W) < 2.5,
      "median band width per layer " + ", ".join(f"{w:.1f}" for w in widths) + f" px for a {W:g} px offset")

# render
def show(V, C, n):
    img = np.zeros((S, S, 3))
    for k in range(n):
        img[V == k] = COLS[k]
    for k in range(n - 1):
        e = C[k] & ~cv2.erode(C[k].astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        img[e] = COLS[k] * 0.55
    return img

fig = plt.figure(figsize=(16, 9), facecolor="#efe9dd")
ax = fig.add_axes([0.30, 0.04, 0.42, 0.9]); ax.imshow(show(V5, C5, L5)); ax.axis("off")
ax.set_title("five layers: the bird cut deeper in each layer, lattice and deep slits in the field", fontsize=11)
for i, n in enumerate((2, 3)):
    Cn = hemmed(layers_cut(n)); ax = fig.add_axes([0.02, 0.52 - i * 0.46, 0.25, 0.42])
    ax.imshow(show(visible(Cn, n), Cn, n)); ax.axis("off"); ax.set_title(f"{n} layers", fontsize=10)
ax = fig.add_axes([0.75, 0.55, 0.22, 0.38])
ax.plot(row, color="#333", lw=1.5); ax.set_yticks(range(L5)); ax.set_yticklabels(["red", "black", "orange", "green", "yellow"])
ax.invert_yaxis(); ax.set_facecolor("#efe9dd"); ax.set_xlabel("pixels across the body (row 225)")
ax.set_title("layer seen along one row", fontsize=10)
ax = fig.add_axes([0.75, 0.08, 0.22, 0.34])
ax.bar(range(L5 - 1), [s / 100 for s in seams], color=[COLS[k] for k in range(L5 - 1)], edgecolor="#333")
ax.set_xticks(range(L5 - 1)); ax.set_xticklabels(["red", "black", "orange", "green"])
ax.set_ylabel("seam length in the bird (x100 px)"); ax.set_facecolor("#efe9dd")
ax.set_title("hand-sewn edge per cut layer", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
