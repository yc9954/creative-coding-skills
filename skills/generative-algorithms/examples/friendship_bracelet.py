"""Friendship bracelets: four knots on a diagonal grid, from candy stripes and chevrons to lettering.

Sources read: Wikipedia, Friendship bracelet (embroidery floss; most knots are half hitches; candy stripe is basic
diagonal stripes on three or more strings; chevron and diamond families; normal bracelets are tied diagonally, alpha
bracelets horizontally; the 1212 pattern uses only forward-backward and backward-forward knots, which allows letters).
BraceletBook tutorials "Bracelet knots" and "How to read normal patterns": a forward knot has the working string start
on the left and end on the right, a backward knot starts on the right and ends on the left, a forward-backward knot
starts and ends on the left, a backward-forward knot starts and ends on the right; the knot shows the working string's
colour; patterns are tied downwards.

Our model (own code, numpy): strings sit in a row; odd rows knot pairs (0,1), (2,3), ..., even rows pairs (1,2),
(3,4), ... (our reading of the diagonal grid); each knot shows one colour and may swap the pair. We tie the classic
patterns, check their symmetries and string paths, and solve the inverse problem: which knots draw a given picture.

Run: python3 friendship_bracelet.py --out friendship_bracelet.png      (numpy + matplotlib, a few seconds)
"""
import argparse, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse

T0 = time.time()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        FAILS.append(k)

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="friendship_bracelet.png")
args = ap.parse_args()

F, B, FB, BF = "F", "B", "FB", "BF"
def knot(left, right, kind):
    """Return (shown colour, new left, new right). The working string's colour shows."""
    if kind == F:  return left, right, left          # working string starts left, ends right
    if kind == B:  return right, right, left         # starts right, ends left
    if kind == FB: return left, left, right          # starts and ends left
    if kind == BF: return right, left, right         # starts and ends right
    raise ValueError(kind)
def pairs(row, n):
    return [(i, i + 1) for i in range(row % 2, n - 1, 2)]
def tie(strings, rows, choose):
    """choose(row, i, left, right) -> knot kind. Returns the grid of shown colours (row, knot) and string paths."""
    s = list(strings); shown = []; ids = list(range(len(s))); paths = [list(ids)]
    for r in range(rows):
        row = []
        for i, j in pairs(r, len(s)):
            kind = choose(r, i, s[i], s[j])
            c, s[i], s[j] = knot(s[i], s[j], kind)
            if kind in (F, B):
                ids[i], ids[j] = ids[j], ids[i]
            row.append(c)
        shown.append(row); paths.append(list(ids))
    return shown, paths

# [1] the four knots behave as the tutorial says
res = {k: knot("red", "blue", k) for k in (F, B, FB, BF)}
check(1, "F and B show the working string and swap the pair; FB and BF show it and leave the pair in place",
      res == {F: ("red", "blue", "red"), B: ("blue", "blue", "red"), FB: ("red", "red", "blue"), BF: ("blue", "red", "blue")},
      "; ".join(f"{k}: shows {v[0]}, order {v[1]},{v[2]}" for k, v in res.items()))

# [2] candy stripe: all forward knots on n strings make diagonal stripes; every string crosses the whole bracelet
n = 8
cols = list("ABCDEFGH")
cand, paths = tie(cols, 32, lambda r, i, a, b: F)
grid = {}
for r, row in enumerate(cand):
    for k, c in enumerate(row):
        x = 2 * k + (r % 2)                        # knot column in half-steps
        grid[(r, x)] = c
diag_ok = all(len({c for (r, x), c in grid.items() if (x - r) % (2 * n) == d}) <= 1 for d in range(2 * n))
first_cross = next(r for r, p in enumerate(paths) if p.index(0) == n - 1)
check(2, "candy stripe (all forward knots) gives one colour per diagonal, and the first string walks to the far edge",
      diag_ok and first_cross == n - 1, f"each of the {2 * n} diagonals single-coloured: {diag_ok}; string 0 reaches the right edge after {first_cross} rows")

# [3] strings are only reordered: after a full cycle the candy stripe comes back to the starting order
cand2, paths2 = tie(cols, 4 * n, lambda r, i, a, b: F)
period = next(r for r in range(1, len(paths2)) if paths2[r] == paths2[0])
check(3, "every row permutes the strings; all-forward knotting returns to the starting order after 2n rows", period == 2 * n and all(sorted(p) == list(range(n)) for p in paths2),
      f"period {period} rows for {n} strings")

# [4] chevron: forward knots on the left half, backward knots on the right half, mirrored colours -> a V
mirror = list("ABCDDCBA")
chev, _ = tie(mirror, 16, lambda r, i, a, b: F if i < n // 2 - 1 else (B if i > n // 2 - 1 else FB))
sym = all(row == row[::-1] for r, row in enumerate(chev) if r % 2 == 0)
check(4, "chevron: forward knots left, backward knots right, centre knot not swapping; every full row reads the same backwards",
      sym, f"rows 0, 2, 4, ...: {[''.join(row) for row in chev[:6:2]]}")

# [5] alpha-style lettering with only FB and BF knots: two alternating colours draw any 1-bit picture exactly
from PIL import Image, ImageDraw, ImageFont
word = "FRIENDS"
m = 16                                               # strings; the knot of pair (i, i+1) sits at column i, 0..m-2
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
img = Image.new("L", (int(font.getlength(word)) + 8, m - 1), 0)
ImageDraw.Draw(img).text((4, -3), word, fill=255, font=font)
bitmap = (np.asarray(img).T[:, ::-1] > 110).astype(int)   # rows run down the bracelet; the word reads sideways
# the strings alternate fg/bg, so every pair holds one of each colour
def letter_knots(r, i, a, b):
    want = "fg" if bitmap[r, i] else "bg"
    return FB if a == want else BF
strings2 = ["fg", "bg"] * (m // 2)
lett, paths3 = tie(strings2, bitmap.shape[0], letter_knots)
match = np.mean([lett[r][k] == ("fg" if bitmap[r, pairs(r, m)[k][0]] else "bg") for r in range(bitmap.shape[0]) for k in range(len(lett[r]))])
check(5, "with only FB and BF knots and two alternating colours, every knot can show either colour: the picture comes out exactly and no string moves",
      match == 1.0 and all(p == paths3[0] for p in paths3), f"{match * 100:.1f}% of knots match the picture; string order unchanged over {bitmap.shape[0]} rows")

# [6] the same picture with only F and B knots: every knot swaps, so equal colours meet and some cells become impossible
same_pair = [0]
def greedy_fb(r, i, a, b):
    want = "fg" if bitmap[r, i] else "bg"
    if a == b: same_pair[0] += 1
    return F if a == want else B
lett2, paths4 = tie(strings2, bitmap.shape[0], greedy_fb)
match2 = np.mean([lett2[r][k] == ("fg" if bitmap[r, pairs(r, m)[k][0]] else "bg") for r in range(bitmap.shape[0]) for k in range(len(lett2[r]))])
check(6, "with only F and B knots (greedy), swaps bring two strings of one colour together and those knots cannot show the other colour",
      match2 < 1.0 and same_pair[0] > 0, f"{match2 * 100:.1f}% of knots match; {same_pair[0]} knots met a same-colour pair (FB/BF lettering: 100%, 0)")

# [7] diamonds: a chevron followed by an inverted chevron gives a pattern symmetric left-right and top-bottom
half = 2 * (n // 2) - 1
def diamond(r, i, a, b):
    up = (r // half) % 2 == 0
    centre = i == n // 2 - 1
    if centre: return FB
    left = i < n // 2 - 1
    return (F if left else B) if up else (B if left else F)
dia, _ = tie(list("ABCDDCBA"), 2 * half, diamond)
lr = all(row == row[::-1] for row in dia)
check(7, "diamond (chevron then inverted chevron) reads the same left to right as right to left in every row", lr,
      f"{len(dia)} rows; first rows {[''.join(row) for row in dia[:3]]}")

# [8] knots per row alternate n/2 and n/2 - 1 on our grid, so 2 rows tie n - 1 knots
counts = [len(pairs(r, n)) for r in range(6)]
check(8, "on the diagonal grid rows alternate n/2 and n/2 - 1 knots (n - 1 per two rows)", counts == [n // 2, n // 2 - 1] * 3,
      f"{n} strings: knots per row {counts}")

# ---------- render ----------
PAL = {"A": "#e63946", "B": "#f4a261", "C": "#2a9d8f", "D": "#264653", "E": "#e9c46a", "F": "#8ab17d", "G": "#6d597a", "H": "#b56576",
       "fg": "#1d3557", "bg": "#f1faee"}
def draw(ax, shown, title, nstr):
    for r, row in enumerate(shown):
        for k, c in enumerate(row):
            x = 2 * k + 1 + (r % 2)
            ax.add_patch(Ellipse((x, -r), 1.7, 1.25, color=PAL[c], ec="#333", lw=0.4))
    ax.set_xlim(-0.5, nstr + 0.5); ax.set_ylim(-len(shown), 1); ax.set_aspect("equal"); ax.set_axis_off(); ax.set_title(title, fontsize=10)
fig = plt.figure(figsize=(16, 9), facecolor="#fbf7ef")
draw(fig.add_axes([0.01, 0.05, 0.14, 0.88]), cand[:24], "candy stripe", n)
draw(fig.add_axes([0.16, 0.05, 0.14, 0.88]), chev, "chevron", n)
draw(fig.add_axes([0.31, 0.05, 0.14, 0.88]), dia + dia, "diamonds", n)
ax = fig.add_axes([0.47, 0.05, 0.12, 0.88])
draw(ax, lett, "FB/BF lettering", m)
ax = fig.add_axes([0.63, 0.1, 0.34, 0.8])
P = np.array(paths2[:2 * n + 1])
for s in range(n):
    ax.plot([list(p).index(s) for p in P], -np.arange(len(P)), color=PAL[cols[s]], lw=3)
ax.set_title("string paths in a candy stripe: each string crosses and comes back", fontsize=10); ax.set_xlabel("position"); ax.set_ylabel("row")
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
