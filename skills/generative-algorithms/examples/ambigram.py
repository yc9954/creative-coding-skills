"""Ambigrams: words that still read after a half turn or a mirror, measured on real glyphs and on a seven-segment display.

From the Wikipedia article on ambigrams: an ambigram is a calligraphic composition of glyphs that yields a meaning
in more than one orientation; types include rotational (180 degree, "upside-down words"), mirror, figure-ground,
chain, totem and perceptual shift; natural rotational examples are swims, sos, pod, suns, yeah, passed and dollop,
natural mirror examples bud, bid and mom; Hofstadter coined the word; calculator spelling on seven-segment displays
reads 07734 upside down; strobogrammatic numbers such as 69, 96 and 1001 interest ambigram makers.

Our version (own code): glyphs from DejaVu Sans Mono Bold rendered with PIL, each in a fixed cell centred on the
middle of the x-height band, so a half turn keeps lowercase letters on the line (ascenders become descenders).
Letter pairs are scored by IoU of ink. A simple "designed" ambigram ORs each letter with the half-turned letter
that will land on it, which is symmetric by construction; we then test whether each cell still reads as its letter.

Run: python3 ambigram.py --out ambigram.png      (numpy + Pillow + matplotlib, a few seconds)
"""
import argparse, itertools, sys, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont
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
ap.add_argument("--out", default="ambigram.png")
args = ap.parse_args()

# ---------- seven-segment display ----------
#   segments a (top) b (top right) c (bottom right) d (bottom) e (bottom left) f (top left) g (middle)
DIG = {"0": "abcdef", "1": "bc", "2": "abdeg", "3": "abcdg", "4": "bcfg", "5": "acdfg", "6": "acdefg", "7": "abc", "8": "abcdefg", "9": "abcdfg"}
LET = {"h": "cefg", "E": "adefg", "L": "def", "O": "abcdef", "I": "ef", "S": "acdfg", "b": "cdefg", "g": "abcdfg", "Z": "abdeg", "B": "abcdefg"}
ROT = dict(zip("abcdefg", "defabcg"))                        # a half turn swaps top/bottom and left/right
def rot7(s):
    return "".join(sorted(ROT[c] for c in s))
def same7(x, y):
    """Equal shapes; a lone vertical bar counts as the same on either side (it reads as 1 or I either way)."""
    bars = {"bc", "ef"}
    sx, sy = "".join(sorted(x)), "".join(sorted(y))
    return sx == sy or (sx in bars and sy in bars)

# [1] the half turn is an involution and maps digits to digits
inv = all(ROT[ROT[c]] == c for c in ROT)
dmap = {d: next((e for e, s in DIG.items() if same7(rot7(DIG[d]), s)), None) for d in DIG}
check(1, "a half turn swaps segments a/d, b/e, c/f, keeps g, and sends 6 to 9", inv and dmap["6"] == "9" and dmap["9"] == "6" and all(dmap[d] == d for d in "01258"),
      f"digit map {dmap}")

# [2] calculator spelling: 07734 upside down
def upside(s):
    out = ""
    for ch in reversed(s):
        seg = rot7(DIG[ch])
        out += next((l for l, sl in LET.items() if same7(seg, sl)), "?")
    return out
check(2, "07734 turned upside down reads hELLO", upside("07734") == "hELLO", f"07734 -> {upside('07734')}")

# [3] strobogrammatic numbers on a seven-segment display
def strobo(n):
    s = str(n)
    return all(dmap[s[i]] == s[-1 - i] for i in range(len(s)))
ex = {n: strobo(n) for n in (69, 96, 1001, 25, 52, 2552, 1234)}
brute = sum(strobo(n) for n in range(1, 10000))
self_d, pair_d = "01258", {"6": "9", "9": "6"}               # combinatorial count for 1..4 digits, no leading zero
def count(L):
    outer = [(a, b) for a in "0125869" for b in "0125869" if dmap[a] == b]
    half, mid = L // 2, L % 2
    tot = 0
    for combo in itertools.product(outer, repeat=half):
        if half and combo[0][0] == "0":
            continue
        tot += len([m for m in "01258" if not (L == 1 and m == "0")]) if mid else 1
    return tot
formula = sum(count(L) for L in range(1, 5))
check(3, "69, 96 and 1001 read the same upside down; on segments 2 and 5 turn into themselves (2552 works); brute force matches the count", ex[69] and ex[96] and ex[1001] and ex[2552] and not ex[1234] and brute == formula,
      f"{ex}; numbers below 10000: brute force {brute}, combinatorial {formula}")

# ---------- real glyphs ----------
F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 64)
asc, desc = F.getmetrics()
CW = int(F.getlength("m"))
xb = F.getbbox("x")
CY = (xb[1] + xb[3]) / 2                                       # centre of the x-height band
CH = asc + desc + 80
def glyph(ch):
    im = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(im).text((0, 40), ch, font=F, fill=255)
    a = np.asarray(im) > 127
    return np.roll(a, int(round(CH / 2 - (40 + CY))), 0)
def rot(a):
    return a[::-1, ::-1]
def iou(a, b):
    return float((a & b).sum() / max((a | b).sum(), 1))
LOW = "abcdefghijklmnopqrstuvwxyz"
G = {c: glyph(c) for c in LOW}
MR = np.array([[iou(rot(G[a]), G[b]) for b in LOW] for a in LOW])
MM = np.array([[iou(G[a][:, ::-1], G[b]) for b in LOW] for a in LOW])
best_r = {a: LOW[MR[i].argmax()] for i, a in enumerate(LOW)}
best_m = {a: LOW[MM[i].argmax()] for i, a in enumerate(LOW)}

# [4] the classic half-turn pairs come out of the pixels
want = {"b": "q", "q": "b", "d": "p", "p": "d", "n": "u", "u": "n", "s": "s", "o": "o", "x": "x", "z": "z"}
check(4, "half-turn pairs b-q, d-p, n-u and self-pairs s, o, x, z are the best pixel matches", all(best_r[k] == v for k, v in want.items()),
      ", ".join(f"{k}->{best_r[k]} {MR[LOW.index(k), LOW.index(best_r[k])]:.2f}" for k in want))

# [5] mirror pairs
wantm = {"b": "d", "d": "b", "p": "q", "q": "p", "o": "o", "u": "u", "v": "v", "w": "w", "x": "x", "m": "m"}
check(5, "mirror pairs b-d, p-q and self-mirrors o, u, v, w, x, m are the best matches", all(best_m[k] == v for k, v in wantm.items()),
      ", ".join(f"{k}->{best_m[k]} {MM[LOW.index(k), LOW.index(best_m[k])]:.2f}" for k in wantm))

def score_rot(w):
    return min(iou(rot(G[w[i]]), G[w[len(w) - 1 - i]]) for i in range(len(w)))
def score_mir(w):
    return min(iou(G[w[i]][:, ::-1], G[w[len(w) - 1 - i]]) for i in range(len(w)))

# [6] the article's natural rotational ambigrams: some work in plain type, some need designed letters
words = ["sos", "pod", "suns", "passed", "swims", "dollop", "yeah"]
controls = ["cat", "tree", "apple", "house"]
sc = {w: score_rot(w) for w in words + controls}
plain = [w for w in words if sc[w] >= 0.6]
check(6, "sos, pod, suns and passed already work in plain type; swims, dollop, yeah and the controls do not", set(plain) == {"sos", "pod", "suns", "passed"} and all(sc[w] < 0.6 for w in controls),
      ", ".join(f"{w} {sc[w]:.2f}" for w in words + controls) + " (weakest pair IoU)")

# [7] mirror words from the article
scm = {w: score_mir(w) for w in ("bud", "bid", "mom", "cat", "rug")}
check(7, "bud and mom read in a mirror; cat and rug do not", scm["bud"] > 0.6 and scm["mom"] > 0.6 and scm["cat"] < 0.6 and scm["rug"] < 0.6,
      ", ".join(f"{w} {v:.2f}" for w, v in scm.items()))

# [8] a designed ambigram: OR each letter with the half-turned letter that lands on it, then see if it still reads
def design(w):
    n = len(w)
    return [G[w[i]] | rot(G[w[n - 1 - i]]) for i in range(n)]
def rank(cell, ch):
    s = {c: iou(cell, G[c]) for c in LOW}
    return sorted(s, key=s.get, reverse=True).index(ch)
res, pair_ok, pair_fail = {}, [], []
for w in ("swims", "dollop", "yeah", "code", "claude", "lace"):
    cells = design(w)
    assert all((rot(cells[i]) == cells[len(w) - 1 - i]).all() for i in range(len(w)))
    reads = [rank(c, w[i]) == 0 for i, c in enumerate(cells)]
    res[w] = "".join(ch if ok else "_" for ch, ok in zip(w, reads))
    for i, ok in enumerate(reads):
        (pair_ok if ok else pair_fail).append(MR[LOW.index(w[i]), LOW.index(w[len(w) - 1 - i])])
natural_ok = all("_" not in res[w] for w in ("swims", "dollop", "yeah"))
check(8, "OR-ing each letter with its half-turned partner makes swims, dollop and yeah read both ways; code, claude and lace lose letters", natural_ok and all("_" in res[w] for w in ("code", "claude", "lace")) and np.mean(pair_fail) < np.mean(pair_ok),
      f"cells that still read: {res}; mean pair IoU {np.mean(pair_ok):.2f} where they read vs {np.mean(pair_fail):.2f} where they do not")

# ---------- render ----------
def word_img(cells):
    return np.concatenate(cells, 1)
fig = plt.figure(figsize=(16, 9), facecolor="#f4efe6")
ws = ["sos", "pod", "suns", "swims", "dollop", "yeah", "code"]
for r, w in enumerate(ws):
    plainw = word_img([G[c] for c in w]); des = word_img(design(w))
    for j, (img, t) in enumerate(((plainw, "plain"), (rot(plainw), "plain, half turn"), (des, "OR design"), (rot(des), "design, half turn"))):
        ax = fig.add_axes([0.07 + j * 0.12, 0.86 - r * 0.125, 0.11, 0.1])
        ax.imshow(~img, cmap="gray", aspect="auto"); ax.set_xticks([]); ax.set_yticks([])
        for s in ax.spines.values():
            s.set_color("#c8bfae")
        if r == 0:
            ax.set_title(t, fontsize=9)
        if j == 0:
            ax.set_ylabel(f"{w}\n{sc.get(w, score_rot(w)):.2f}", rotation=0, ha="right", va="center", fontsize=9)
ax = fig.add_axes([0.56, 0.45, 0.2, 0.44])
ax.imshow(MR, cmap="magma"); ax.set_xticks(range(26)); ax.set_yticks(range(26))
ax.set_xticklabels(list(LOW), fontsize=6); ax.set_yticklabels(list(LOW), fontsize=6)
ax.set_title("IoU of half-turned letter (row) vs letter (column)", fontsize=9)
ax = fig.add_axes([0.79, 0.45, 0.2, 0.44])
ax.imshow(MM, cmap="viridis"); ax.set_xticks(range(26)); ax.set_yticks(range(26))
ax.set_xticklabels(list(LOW), fontsize=6); ax.set_yticklabels(list(LOW), fontsize=6)
ax.set_title("IoU of mirrored letter vs letter", fontsize=9)
SEGXY = {"a": ((0.2, 0.8), (1.0, 1.0)), "b": ((0.8, 0.8), (1.0, 0.55)), "c": ((0.8, 0.8), (0.45, 0.0)), "d": ((0.2, 0.8), (0.0, 0.0)),
         "e": ((0.2, 0.2), (0.45, 0.0)), "f": ((0.2, 0.2), (1.0, 0.55)), "g": ((0.2, 0.8), (0.5, 0.5))}
def seg_draw(ax, segs, x0, col):
    for s in "abcdefg":
        (x1, x2), (y1, y2) = SEGXY[s]
        ax.plot([x0 + x1, x0 + x2], [y1, y2], lw=7, color=col if s in segs else "#e3dccf", solid_capstyle="round")
ax = fig.add_axes([0.56, 0.08, 0.43, 0.28]); ax.set_axis_off(); ax.set_aspect("equal")
for k, ch in enumerate("07734"):
    seg_draw(ax, DIG[ch], k * 1.25, "#c43b2f")
for k, ch in enumerate(reversed("07734")):
    seg_draw(ax, rot7(DIG[ch]), k * 1.25 + 7, "#2f5fa8")
ax.set_xlim(-0.3, 13.5); ax.set_ylim(-0.3, 1.3)
ax.set_title(f"seven segments: 07734 and the same display upside down ({upside('07734')})", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
