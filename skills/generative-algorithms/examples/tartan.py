"""Tartan: from a threadcount to woven cloth in 2/2 twill, with solids, blends and the view from afar.

A tartan's sett is a square unit of crossing bands: the warp (lengthwise) and the weft (across) follow the
same colour sequence. Traditional tartan is a 2/2 twill: each weft thread goes over two warp threads and
under two, one thread further along on each pass, which gives the 45 degree ribs. Where a thread crosses
one of its own colour the cloth is solid; where the colours differ they alternate and the eye sees a blend.
So n colours give n solids and n(n-1)/2 blends.

The threadcount writes the colour bands and their thread counts. Most setts are symmetric and reverse at
the two pivots, the first and last bands: "/K4 R24 K24 Y4/" (full count at the pivots), "K/2 R24 K24 Y/2"
(half count at the pivots) and the old style "K4 R24 K24 Y4" all mean the same cloth. An asymmetric sett,
"...K4 R24 K24 Y4...", repeats without reversing.

Everything below (parser, weave, renderer) is our own code.

Run: python3 tartan.py --out tartan.png      (numpy + matplotlib, about 3 s)
"""
import argparse, re, sys, time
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
ap.add_argument("--out", default="tartan.png")
args = ap.parse_args()

HEX = {"K": "101010", "R": "c8102e", "Y": "e8c000", "G": "00563f", "B": "1c2d5a", "W": "f0f0f0",
       "A": "7b9bc8", "N": "7a7a7a"}
SRGB = {k: np.array([int(v[i:i + 2], 16) / 255 for i in (0, 2, 4)]) for k, v in HEX.items()}
LIN = {k: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4) for k, c in SRGB.items()}


def parse(tc):
    """Threadcount -> list of colour letters, one per thread of the full sett."""
    s = tc.strip()
    asym = s.startswith("...")
    s = s.strip(".").strip()
    full_marks = s.startswith("/") and s.endswith("/")
    s = s.strip("/").strip()
    bands = []
    for tok in s.split():
        m = re.fullmatch(r"([A-Z])(/)?(\d+)", tok)
        if not m:
            raise ValueError(f"bad band {tok}")
        bands.append([m.group(1), int(m.group(3)), bool(m.group(2))])
    if asym:
        return [c for c, n, _ in bands for _ in range(n)]
    # half count at a pivot written as K/2: double it to get the full pivot band
    for b in (bands[0], bands[-1]):
        if b[2]:
            b[1] *= 2
    seq = bands + bands[-2:0:-1]          # reverse at the pivots, pivots not repeated
    return [c for c, n, _ in seq for _ in range(n)]


def weave(sett, reps=1):
    """Return warp colour index, weft colour index and the twill (True where warp is on top)."""
    L = len(sett)
    n = L * reps
    idx = np.arange(n)
    warp = np.array([sett[i % L] for i in idx])
    x, y = np.meshgrid(idx, idx)
    warp_top = ((x + y) % 4) < 2
    return warp[x], warp[y], warp_top


def colour(wc, fc, top, lin=True):
    shown = np.where(top, wc, fc)
    table = LIN if lin else SRGB
    out = np.zeros(shown.shape + (3,))
    for k in np.unique(shown):
        out[shown == k] = table[k]
    return out


def to_srgb(lin):
    lin = np.clip(lin, 0, 1)
    return np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * lin ** (1 / 2.4) - 0.055)


def box(img, k):
    """Mean over k x k blocks (k divides the size)."""
    h, w = img.shape[:2]
    return img[:h - h % k, :w - w % k].reshape(h // k, k, w // k, k, -1).mean((1, 3))


# [1] the three spellings agree
a = parse("/K4 R24 K24 Y4/")
b = parse("K/2 R24 K24 Y/2")
c = parse("K4 R24 K24 Y4")
check(1, "threadcount spellings agree", a == b == c and len(a) == 104 and a.count("Y") == 4,
      f"full-count, half-count and old-style forms give the same {len(a)}-thread sett "
      f"(K {a.count('K')}, R {a.count('R')}, Y {a.count('Y')})")

# [2] symmetric vs asymmetric
def mirror(seq):
    L = len(seq)
    # mirror axis through a thread (p) or between two threads (p - 1/2)
    return any(all(seq[(p + i) % L] == seq[(p - i - h) % L] for i in range(L)) for p in range(L) for h in (0, 1))
asy = parse("...K4 R24 K24 Y4...")
check(2, "pivots mirror the sett, an asymmetric sett does not", mirror(a) and not mirror(asy),
      f"symmetric sett reads the same backwards about its pivot; '...K4 R24 K24 Y4...' ({len(asy)} threads) "
      f"has no mirror point")

# [3] 2/2 twill
wc, fc, top = weave(a, 2)
runs = []
for row in top[:16]:
    r, n = [], 1
    for u, v in zip(row[:-1], row[1:]):
        if u == v: n += 1
        else: r.append(n); n = 1
    runs += r[1:]
shift = all(np.array_equal(np.roll(top[i], -1), top[i + 1]) for i in range(10))
check(3, "2/2 twill: over two, under two, one step per pass", set(runs) == {2} and shift and abs(top.mean() - 0.5) < 1e-9,
      f"every float spans 2 threads, each pick is the one before moved by one thread, warp shows on "
      f"{top.mean():.0%} of crossings")

# [4] solids and blends
same = wc == fc
blk = ~same
img = colour(wc, fc, top)
solid_ok = all(np.allclose(img[same & (wc == k)], LIN[k]) for k in np.unique(wc))
# in each blend block the two colours show half and half
L = len(a)
share = []
for ci in "KRY":
    for cj in "KRY":
        m = (wc == ci) & (fc == cj) & blk
        if m.any():
            share.append((top & m).sum() / m.sum())
check(4, "same colours weave solid, different ones half and half", solid_ok and max(abs(s - 0.5) for s in share) < 1e-9,
      f"{same.mean():.1%} of crossings are solid; in all {len(share)} blend pairings warp shows on exactly 50%")

# [5] n colours give n(n+1)/2 perceived colours
six = parse("/W4 K8 R32 G16 B12 Y2/")
w6, f6, t6 = weave(six)
pairs = {tuple(sorted(p)) for p in zip(w6.ravel(), f6.ravel())}
n6 = len(set(six))
check(5, "six colours give twenty-one", len(pairs) == n6 * (n6 + 1) // 2 == 21 and len(pairs) - n6 == 15,
      f"{n6} colours cross as {len(pairs)} distinct pairs: {n6} solids and {len(pairs) - n6} blends")

# [6] solids touch only at corners
sid = np.where(w6 == f6, w6, "")
bad = 0
for dy, dx in ((0, 1), (1, 0)):
    p, q = sid, np.roll(np.roll(sid, -dy, 0), -dx, 1)
    bad += int(((p != "") & (q != "") & (p != q)).sum())
check(6, "no solid block sits beside another solid", bad == 0,
      f"{bad} edge contacts between differently coloured solids in the six-colour sett (corners only)")

# [7] from afar a blend is the mean of its two colours
far = box(img, 4)
wcb, fcb = wc[::4, ::4], fc[::4, ::4]
uniform = np.ones_like(wcb, bool)
for dy in range(4):
    for dx in range(4):
        uniform &= (wc[dy::4, dx::4] == wcb) & (fc[dy::4, dx::4] == fcb)
err = max(np.abs(far[(wcb == ci) & (fcb == cj) & uniform] - (LIN[ci] + LIN[cj]) / 2).max()
          for ci in "KRY" for cj in "KRY" if ((wcb == ci) & (fcb == cj) & uniform).any())
check(7, "seen from afar a blend is the average of its threads", err < 1e-9,
      f"over every 4 x 4 twill repeat inside a band crossing, the mean linear colour equals the mean of the two "
      f"thread colours (largest error {err:.1e})")

# [8] the square sett: warp and weft can swap
far6 = box(colour(w6, f6, t6), 4)
sym = np.abs(far6 - far6.transpose(1, 0, 2)).max()
check(8, "the sett is square: swapping warp and weft changes nothing from afar", sym < 1e-9,
      f"far view of the six-colour sett mirrors onto itself across the diagonal (largest difference {sym:.1e})")

# render
def thread_render(wc, fc, top, t=4):
    """Each crossing as a t x t cell, the top thread shaded along its edges."""
    base = to_srgb(colour(wc, fc, top))
    out = np.kron(base, np.ones((t, t, 1)))
    edge = np.ones((t, t))
    edge[:, [0, -1]] = 0.72                      # warp on top: dark sides left and right
    edge_w = edge.T                              # weft on top: dark top and bottom
    shade = np.where(np.kron(top, np.ones((t, t)))[..., None],
                     np.tile(edge, top.shape)[..., None], np.tile(edge_w, top.shape)[..., None])
    return out * shade

fig = plt.figure(figsize=(16, 9), facecolor="#efe9dd")
ax = fig.add_axes([0.02, 0.33, 0.3, 0.6])
ax.imshow(thread_render(*weave(six, 2))[: 2 * len(six) * 4 // 2, : 2 * len(six) * 4 // 2]); ax.axis("off")
ax.set_title("/W4 K8 R32 G16 B12 Y2/ woven in 2/2 twill", fontsize=11)
ax = fig.add_axes([0.34, 0.33, 0.3, 0.6])
ax.imshow(to_srgb(box(colour(*weave(six, 3)), 4))); ax.axis("off")
ax.set_title("the same cloth from afar: solids and blends", fontsize=11)
ax = fig.add_axes([0.66, 0.55, 0.15, 0.38])
ax.imshow(thread_render(wc[:52, :52], fc[:52, :52], top[:52, :52], 5)); ax.axis("off")
ax.set_title("/K4 R24 K24 Y4/ close up", fontsize=9)
wa, fa, ta = weave(asy, 3)
ax = fig.add_axes([0.83, 0.55, 0.15, 0.38])
ax.imshow(to_srgb(box(colour(wa, fa, ta), 2))); ax.axis("off")
ax.set_title("...K4 R24 K24 Y4... (no pivot)", fontsize=9)
ax = fig.add_axes([0.66, 0.08, 0.32, 0.36]); ax.axis("off")
cols = sorted(set(six), key="WKRGBY".index)
for i, ci in enumerate(cols):
    for j, cj in enumerate(cols):
        c_ = to_srgb((LIN[ci] + LIN[cj]) / 2)
        ax.add_patch(plt.Rectangle((j, -i), 0.92, 0.92, color=c_, ec="#333" if i == j else "none", lw=1.5))
ax.set_xlim(-0.2, 6.2); ax.set_ylim(-5.2, 1.2); ax.set_aspect("equal")
ax.set_title("6 colours: 6 solids (outlined) + 15 blends = 21", fontsize=9)
ax = fig.add_axes([0.04, 0.06, 0.58, 0.2]); ax.axis("off")
ax.text(0, 0.7, "warp = weft = the sett   |   warp on top where (x + y) mod 4 < 2   |   "
        "same colour crossing: solid   |   different: 50 / 50 blend", fontsize=11)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
