"""Kilim slit weave: a weft-faced design where every vertical colour boundary becomes a slit in the cloth.

From the Wikipedia article on kilims: kilims are weft-faced plain weaves (the wefts hide the warps); at a colour
boundary the weft is wound back, so where the boundary is vertical a slit forms between the two colour areas;
slits give sharp designs, while interlocking (to avoid slits) gives a more blurred image; motifs include the hook
and the elibelinde.

Our model (own code): a design is a grid of passes (weft rows) by warps. Between warp i and i+1 a slit runs for as
many consecutive passes as the colour boundary stays there. A stepped diagonal moves the boundary by one warp every
k passes, so its slits are k passes long. Long vertical boundaries can be broken by interlocking the two wefts on a
shared warp every m passes; we render the interlock as the boundary warp alternating colours.

Run: python3 kilim_slit_weave.py --out kilim_slit_weave.png      (numpy + matplotlib, a few seconds)
"""
import argparse, sys, time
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
ap.add_argument("--out", default="kilim_slit_weave.png")
args = ap.parse_args()

def slits(D, interlock=None):
    """List of (warp_gap, first_pass, length). interlock[p, i] True means the wefts lock on that boundary."""
    P, W = D.shape
    edge = D[:, :-1] != D[:, 1:]
    if interlock is not None:
        edge = edge & ~interlock
    out = []
    for i in range(W - 1):
        p = 0
        while p < P:
            if edge[p, i]:
                q = p
                while q < P and edge[q, i]:
                    q += 1
                out.append((i, p, q - p)); p = q
            else:
                p += 1
    return out

def lozenge(P, W, k, cy=None, cx=None, half=None, c_in=1, c_out=0):
    """Diamond whose edge moves one warp every k passes (stepped diagonal)."""
    cy = P // 2 if cy is None else cy; cx = W // 2 if cx is None else cx
    half = min(cx, (P // 2) // k) - 1 if half is None else half
    D = np.full((P, W), c_out)
    for p in range(P):
        w = half - abs(p - cy) // k
        if w >= 0:
            D[p, cx - w: cx + w + 1] = c_in
    return D

def interlock_every(D, m):
    """Lock every vertical boundary once every m passes along each slit run."""
    P, W = D.shape
    L = np.zeros((P, W - 1), bool)
    for i, p0, n in slits(D):
        for p in range(p0 + m, p0 + n, m):
            L[p, i] = True
    return L

def pieces(D, interlock=None):
    """How many separate pieces the cloth falls into if each slit runs the whole height (warps cut at the ends)."""
    P, W = D.shape
    full = {i for i, p0, n in slits(D, interlock) if n == P}
    comp = 1 + len(full)
    return comp

# [1] a vertical stripe: two slits as long as the stripe
S = np.zeros((40, 20), int); S[:, 8:12] = 2
sl = slits(S)
check(1, "a vertical stripe gives two slits the height of the stripe", sorted((i, n) for i, _, n in sl) == [(7, 40), (11, 40)], f"slits {sl}")

# [2] stepped diagonals: slit length equals the step height
res = {}
for k in (1, 2, 3, 4, 6):
    D = lozenge(97, 41, k)
    lens = [n for *_, n in slits(D)]
    res[k] = (max(lens), min(lens[1:-1]) if len(lens) > 2 else min(lens))
ok2 = all(res[k][0] == 2 * k - 1 and res[k][1] == k for k in res)
check(2, "a diagonal stepping one warp every k passes has slits k passes long, 2k-1 at the side tips", ok2,
      ", ".join(f"k={k}: longest {res[k][0]}, typical {res[k][1]}" for k in res) + " (the widest row of a lozenge is 2k-1 passes tall, so its side tips are the longest slits)")

# [3] interlocking every m passes caps the slit length at m
caps = {}
for m in (3, 5, 8):
    L = interlock_every(S, m)
    caps[m] = (max(n for *_, n in slits(S, L)), int(L.sum()))
check(3, "interlocking every m passes caps the slits at m", all(caps[m][0] <= m for m in caps),
      ", ".join(f"m={m}: longest {caps[m][0]} with {caps[m][1]} interlocks" for m in caps))

# [4] a full-height slit splits the cloth; one interlock is enough to hold it together
check(4, "a full-height stripe without interlocks falls into 3 pieces; with interlocks it is 1", pieces(S) == 3 and pieces(S, interlock_every(S, 5)) == 1,
      f"pieces {pieces(S)} vs {pieces(S, interlock_every(S, 5))}")

# [5] the design: a column of hooked lozenges, symmetric both ways
P, W = 161, 81
K = 2
def design():
    D = np.full((P, W), 0)                                     # madder red ground
    D[:, :4] = 3; D[:, -4:] = 3                               # side borders
    c = P // 2
    for p in range(P):                                         # border zigzag: moves one warp every 2 passes
        q = abs(p - c) // 2
        z = 5 + (q % 6 if (q // 6) % 2 == 0 else 5 - q % 6)
        D[p, 4:z] = 4; D[p, W - z:W - 4] = 4
    x0 = W // 2
    for cy in (c - 52, c, c + 52):
        for half, col in ((12, 1), (8, 2), (3, 0)):
            L = lozenge(P, W, K, cy=cy, half=half, c_in=col, c_out=-1)
            D[L >= 0] = L[L >= 0]
        for s in (-1, 1):                                      # hooks on the side tips of the outer lozenge
            for side in (-1, 1):
                xt = x0 + side * 13
                for j in range(3):
                    D[cy + s * (2 + j), xt + side * j] = 2
                    D[cy + s * (2 + j), xt + side * (j + 1)] = 2
    D[0:2] = 3; D[-2:] = 3
    return D
D = design()
check(5, "the motif is mirror-symmetric left-right and top-bottom", np.array_equal(D, D[:, ::-1]) and np.array_equal(D, D[::-1]),
      f"left-right {np.array_equal(D, D[:, ::-1])}, top-bottom {np.array_equal(D, D[::-1])}")

# [6] slits in the design are short except the long straight border edges, which we interlock
sd = slits(D)
long_ = [s for s in sd if s[2] > 2 * K]
Ld = interlock_every(D, 6)
sd2 = slits(D, Ld)
check(6, "after interlocking the straight edges every 6 passes no slit is longer than 6", max(n for *_, n in sd2) <= 6 and len(long_) > 0,
      f"{len(sd)} slits, {len(long_)} longer than {2 * K} passes (longest {max(n for *_, n in sd)}); after {int(Ld.sum())} interlocks the longest is {max(n for *_, n in sd2)}")

# [7] the stepped parts need no interlocks: every slit longer than 2K-1 lies on a straight border edge
segs = 1 + (D[:, :-1] != D[:, 1:]).sum(1)                     # weft segments (bobbins) per pass, for the plot
gaps = sorted({i for i, _, n in sd if n > 6})
mid = max(n for i, _, n in sd if i not in (3, W - 5))
check(7, "only the two straight border edges have slits over 6 passes; the stepped motifs stay short", gaps == [3, W - 5] and mid <= 6,
      f"slits over 6 passes on warp gaps {gaps}; longest elsewhere {mid} passes (zigzag turns and hook ends)")

# render: each cell is a weft bump over a warp; slits are dark gaps; interlocked warps alternate colours
PAL = np.array([[0.62, 0.14, 0.12], [0.93, 0.85, 0.66], [0.14, 0.22, 0.42], [0.12, 0.10, 0.10], [0.85, 0.62, 0.18]])
CW, CH = 6, 3
def render(D, L=None):
    P, W = D.shape
    img = np.zeros((P * CH, W * CW, 3))
    yy, xx = np.mgrid[0:CH, 0:CW]
    bump = 0.75 + 0.25 * np.cos((xx - CW / 2 + 0.5) / CW * np.pi)  # rounded weft over each warp
    for p in range(P):
        off = (p % 2) * CW // 2
        b = np.roll(bump, off, axis=1) * (0.9 + 0.1 * np.cos((yy - CH / 2 + 0.5) / CH * np.pi))
        for w in range(W):
            img[p * CH:(p + 1) * CH, w * CW:(w + 1) * CW] = PAL[D[p, w]] * b[..., None]
    edge = D[:, :-1] != D[:, 1:]
    if L is not None:
        for p, i in zip(*np.where(L)):                        # interlock: the two wefts share the boundary warp
            img[p * CH:(p + 1) * CH, (i + 1) * CW - 1:(i + 1) * CW + 1] = PAL[D[p, i + (p % 2)]]
        edge = edge & ~L
    for p, i in zip(*np.where(edge)):
        img[p * CH:(p + 1) * CH, (i + 1) * CW - 1:(i + 1) * CW + 1] *= 0.15
    return img
IMG = render(D, Ld)

# [8] the render shows the design: the centre of each cell has the design colour
cen = IMG[CH // 2::CH, CW // 2::CW]
match = np.mean(np.argmin(((cen[..., None, :] / 0.9 - PAL[None, None]) ** 2).sum(-1), -1) == D)
check(8, "the woven render reproduces the design cell for cell", match > 0.999, f"{100 * match:.2f}% of cells")

# render the sheet
fig = plt.figure(figsize=(16, 9), facecolor="#efe7da")
a = fig.add_axes([0.02, 0.04, 0.34, 0.9]); a.imshow(IMG, interpolation="nearest", aspect=CW / CH * W / P * P * CH / (W * CW)); a.set_axis_off()
a.set_title("our kilim: stepped lozenges (k=2), straight edges interlocked every 6 passes", fontsize=10)
z = IMG[60 * CH:90 * CH, 20 * CW:50 * CW]
a = fig.add_axes([0.38, 0.5, 0.3, 0.44]); a.imshow(z, interpolation="nearest"); a.set_axis_off(); a.set_title("detail: dark gaps are slits", fontsize=10)
a = fig.add_axes([0.38, 0.06, 0.3, 0.38])
SS = render(S); SL = render(S, interlock_every(S, 5))
a.imshow(np.concatenate([SS, np.ones((SS.shape[0], 12, 3)), SL], 1), interpolation="nearest"); a.set_axis_off()
a.set_title("vertical stripe: one long slit each side (left) vs interlocked every 5 passes (right)", fontsize=9)
a = fig.add_axes([0.73, 0.56, 0.25, 0.36])
for k in (1, 2, 4, 6):
    lens = [n for *_, n in slits(lozenge(97, 41, k))]
    a.hist(lens, bins=np.arange(0.5, 8.5), alpha=0.6, label=f"step every {k}")
a.set_xlabel("slit length (passes)"); a.set_ylabel("slits"); a.legend(fontsize=8); a.set_title("lozenge slits vs step height", fontsize=10)
a = fig.add_axes([0.73, 0.08, 0.25, 0.34])
a.plot(segs, lw=0.8, color="#3a3a3a"); a.set_xlabel("pass"); a.set_ylabel("weft segments (bobbins)"); a.set_title("bobbins in use per pass", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sdv = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sdv > 15, f"pixel std {sdv:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
