"""Tablet (card) weaving: four-hole cards turned forward or back, S and Z threading, twist, and pattern bands.

From the Wikipedia article: square tablets usually have a hole near each corner; warp threads go through the holes;
turning tablets lifts selected threads, either the whole pack, one card at a time, or a set number forward and then
back; differently coloured yarns in different holes, brought to the top by turning, choose the colour that shows;
cards threaded S or Z change the pattern; turning one way only twists the warp and can make the band curl; stripes,
small diamonds and checks come from turning the whole deck, and turning cards one by one allows any pattern.

Our version (own code, own model): a quarter turn per pick, the thread in the top hole is the one that shows, its float
slants one way for S threading and the other for Z, and the card's net quarter turns count its twist. The rule that a
card threaded A A B B can show either colour at every pick by choosing forward or back is our derivation.

Run: python3 tablet_weaving.py --out tablet_weaving.png      (numpy + matplotlib, a few seconds)
"""
import argparse, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection

T0 = time.time()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        FAILS.append(k)

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="tablet_weaving.png")
args = ap.parse_args()

def weave(threads, start, turns):
    """threads: (cards, 4) colour index per hole. start: top hole per card. turns: (picks, cards) of +1 / -1.
    Returns visible colour (picks, cards) and twist per card after every pick."""
    pos = np.array(start) % 4
    vis, twist = [], []
    tw = np.zeros(len(pos), int)
    for row in turns:
        pos = (pos + row) % 4
        tw = tw + row
        vis.append(threads[np.arange(len(pos)), pos]); twist.append(tw.copy())
    return np.array(vis), np.array(twist)

NC = 16
# [1] threaded-in diagonals: four colours, each card's start one hole further on, whole deck turned forward
col4 = np.tile(np.arange(4), (NC, 1))
start = np.arange(NC) % 4
fwd = np.ones((24, NC), int)
vis_d, tw_d = weave(col4, start, fwd)
period = next(p for p in range(1, 24) if np.array_equal(vis_d[p:], vis_d[:-p]))
diag = all(vis_d[r, c] == vis_d[r - 1, (c + 1) % NC] for r in range(1, 24) for c in range(NC))
check(1, "whole-deck forward turning with staggered starts draws a diagonal that repeats every 4 picks", period == 4 and diag,
      f"pattern period {period} picks; each colour moves one card per pick")

# [2] forward then back: the turning point mirrors the pattern into chevrons and diamonds
n = 8
fb = np.concatenate([np.ones((n, NC), int), -np.ones((n, NC), int)] * 2)
vis_fb, tw_fb = weave(col4, start, fb)
mirror = all(np.array_equal(vis_fb[n - 1 - k], vis_fb[n - 1 + k]) for k in range(1, n))
check(2, "turning forward 8 and back 8 mirrors the band about the turning pick", mirror,
      "rows n-1-k and n-1+k match for k = 1..7, so diagonals fold into chevrons")

# [3] twist: forward only keeps growing, forward then back returns to zero
check(3, "forward-only turning builds twist; equal forward and back turns cancel it", tw_d[-1, 0] == 24 and np.all(tw_fb[-1] == 0) and np.abs(tw_fb).max() == n,
      f"net quarter turns per card after 24 picks: forward-only {tw_d[-1, 0]}, forward/back {tw_fb[-1, 0]} (peak {np.abs(tw_fb).max()})")

# [4] S and Z threading slant the floats opposite ways; mirroring threading and colours mirrors the band
def slant(threading):
    return np.where(np.array(threading) == "S", 1, -1)
thr = ["S"] * (NC // 2) + ["Z"] * (NC // 2)
start_m = np.concatenate([np.arange(NC // 2) % 4, (np.arange(NC // 2)[::-1]) % 4])
vis_m, _ = weave(col4, start_m, fwd)
sl = slant(thr)
check(4, "S on the left half and Z on the right half, with mirrored starts, give a left-right mirrored band", np.array_equal(vis_m, vis_m[:, ::-1]) and np.array_equal(sl, -sl[::-1]),
      "colours match their mirror card and the float slants are opposite")

# [5] a card threaded A A B B can show either colour at every pick by turning forward or back
def plan_double_face(bitmap):
    """Choose +1 / -1 per card per pick so the top hole shows the wanted colour (0 = A, 1 = B). Holes: A A B B."""
    picks, cards = bitmap.shape
    pos = np.zeros(cards, int); turns = np.zeros((picks, cards), int); tw = np.zeros(cards, int)
    colour = np.array([0, 0, 1, 1])
    for r in range(picks):
        for c in range(cards):
            for t in (1, -1):
                if colour[(pos[c] + t) % 4] == bitmap[r, c]:
                    turns[r, c] = t; pos[c] = (pos[c] + t) % 4; tw[c] += t; break
            else:
                raise RuntimeError("no turn shows the wanted colour")
    return turns
rng = np.random.default_rng(9)
rand_bits = rng.integers(0, 2, (60, NC))
aabb = np.tile([0, 0, 1, 1], (NC, 1))
t_rand = plan_double_face(rand_bits)
vis_r, tw_r = weave(aabb, np.zeros(NC, int), t_rand)
check(5, "with A A B B threading any two-colour picture can be woven, one forward or back turn per pick", np.array_equal(vis_r, rand_bits),
      f"a random 60 x {NC} bitmap reproduced exactly")

# [6] a lettered band: the word woven pick by pick, and its twist stays bounded if the plan prefers to undo turns
glyphs = {"C": ["0110", "1001", "1000", "1000", "1001", "0110"], "O": ["0110", "1001", "1001", "1001", "1001", "0110"],
          "D": ["1110", "1001", "1001", "1001", "1001", "1110"], "E": ["1111", "1000", "1110", "1000", "1000", "1111"]}
word = "CODE"
bm = np.zeros((len(word) * 7 + 2, NC), int)
for k, ch in enumerate(word):
    g = np.array([[int(b) for b in row] for row in glyphs[ch]])
    bm[1 + k * 7:1 + k * 7 + 6, 6:10] = g                              # letters stacked along the band, 4 cards wide
t_word = plan_double_face(bm)
vis_w, tw_w = weave(aabb, np.zeros(NC, int), t_word)
unique = all(np.array([0, 0, 1, 1])[(p + 1) % 4] != np.array([0, 0, 1, 1])[(p - 1) % 4] for p in range(4))
check(6, "the word CODE weaves exactly, and with A A B B the picture alone fixes every turn (and so the twist)", np.array_equal(vis_w, bm) and unique,
      f"from every position the forward and back turns show different colours; largest twist: CODE {np.abs(tw_w).max()}, random bitmap {np.abs(tw_r).max()} quarter turns")

# [7] stripes from whole-deck turning: cards threaded in one colour each give lengthwise stripes
solid = np.repeat(np.arange(4)[:, None], 4, 1)[np.arange(NC) % 4]
vis_s, _ = weave(solid, np.zeros(NC, int), fwd)
check(7, "cards threaded all one colour give lengthwise stripes", all(len(set(vis_s[:, c])) == 1 for c in range(NC)) and len(set(vis_s[0])) == 4,
      "every card shows a single colour on every pick")

# [8] checks: two-colour cards (A B A B) flip colour every pick under whole-deck turning
abab = np.tile([0, 1, 0, 1], (NC, 1))
vis_c, _ = weave(abab, np.arange(NC) % 2, fwd)
check(8, "A B A B cards turned together weave a checkerboard", all(vis_c[r, c] != vis_c[r - 1, c] and vis_c[r, c] != vis_c[r, c - 1] for r in range(1, 24) for c in range(1, NC)),
      "each pick and each neighbouring card alternates colour")

# render: each float is a slanted parallelogram, S slanting one way and Z the other
pal = np.array([[0.75, 0.15, 0.15], [0.95, 0.8, 0.3], [0.15, 0.35, 0.6], [0.92, 0.9, 0.85]])
pal2 = np.array([[0.12, 0.12, 0.18], [0.93, 0.88, 0.76]])
def draw(ax, vis, slants, palette, title):
    """slants: per card (S = +1, Z = -1), or per pick and card; turning back reverses the slant."""
    slants = np.broadcast_to(slants, vis.shape)
    polys, cols = [], []
    for r in range(vis.shape[0]):
        for c in range(vis.shape[1]):
            s = 0.35 * slants[r, c]
            polys.append([(c + 0.1 - s, r), (c + 0.9 - s, r), (c + 0.9 + s, r + 1), (c + 0.1 + s, r + 1)])
            cols.append(palette[vis[r, c]])
    ax.add_collection(PolyCollection(polys, facecolors=cols, edgecolors="#00000040", linewidths=0.4))
    ax.set_xlim(-0.6, vis.shape[1] + 0.6); ax.set_ylim(vis.shape[0], 0); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(title, fontsize=10)
fig = plt.figure(figsize=(16, 9), facecolor="#efe9de")
draw(fig.add_axes([0.01, 0.05, 0.18, 0.88]), vis_d, np.ones(NC), pal, "diagonals (forward only)")
draw(fig.add_axes([0.21, 0.05, 0.18, 0.88]), vis_fb, fb, pal, "forward 8, back 8: chevrons")
draw(fig.add_axes([0.41, 0.05, 0.18, 0.88]), vis_m, sl[None, :] * fwd, pal, "S left, Z right: mirrored")
draw(fig.add_axes([0.61, 0.05, 0.18, 0.88]), vis_w, np.ones(NC), pal2, "A A B B cards: the word CODE")
draw(fig.add_axes([0.81, 0.05, 0.18, 0.88]), vis_c, np.ones(NC), pal2, "A B A B: checks")
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
