#!/usr/bin/env python3
"""Word cloud layout: pixel-exact word sprites placed along a spiral, collisions tested on a bit board.

The method Jason Davies describes for his d3 word cloud (jasondavies.com/wordcloud/about): start with
the most important word, try it at a seed position near the middle, and while it intersects anything
already placed "move it one step along an increasing spiral". Glyph shapes come from drawing each word
and reading its pixels; placed words are copied into one board covering the whole area, so a candidate
is tested once against that board (not against every word), with 32 pixels packed into each 32-bit
integer. d3-cloud's defaults (its README): Archimedean spiral stretched to the canvas aspect, a
rectangular spiral as the alternative, padding 1, and words that do not fit are dropped (place() returns
null).

  python3 word_cloud.py --out word_cloud.png         # renders and runs the checks (exit 1 on failure)
  python3 word_cloud.py --out wc.png --spiral rectangular --seed 3

Uses the bundled OFL fonts in fonts/. Written from the pages above; no code copied.
"""
import argparse
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "fonts", "SpaceGrotesk[wght].ttf")
MONO = os.path.join(HERE, "fonts", "SpaceMono-Bold.ttf")
BG = (14, 15, 20)
PALETTE = [(240, 190, 90), (120, 200, 210), (235, 120, 95), (180, 200, 120), (200, 160, 230), (230, 225, 210)]

# a hand-made frequency list about creative coding (weights are ours, not counted from any text)
WORDS = """noise 60 shader 55 particles 50 generative 48 sketch 44 p5js 42 processing 40 flowfield 38
three.js 36 fragment 34 vertex 32 pixel 31 palette 30 seed 29 random 28 recursion 27 fractal 26
voronoi 25 boids 24 lsystem 23 plotter 22 glsl 22 canvas 21 loop 21 frame 20 svg 19 gradient 19
perlin 18 simplex 18 attractor 17 tiling 17 symmetry 16 grid 16 circle 15 spiral 15 wave 15 sine 14
easing 14 interaction 14 audio 13 midi 13 sensor 12 camera 12 webgl 12 webgpu 11 compute 11 mesh 11
texture 10 dither 10 glitch 10 ascii 10 type 9 kerning 9 bezier 9 curve 9 lerp 8 hue 8 oklab 8
blend 8 alpha 7 feedback 7 trail 7 mask 7 contour 6 marching 6 cellular 6 automata 6 lenia 5
physarum 5 growth 5 weave 5 knot 5 moire 4 halftone 4 riso 4 pen 4 ink 4 paper 3 print 3 gallery 3
"""


def parse_words(text):
    tok = text.split()
    return [(tok[i], float(tok[i + 1])) for i in range(0, len(tok), 2)]


# ---------------------------------------------------------------- sprites
def word_sprite(word, size, font_path=FONT, rotate=False):
    """Boolean mask of the rendered word (tight box) and the greyscale glyph image."""
    font = ImageFont.truetype(font_path, size)
    l, t, r, b = font.getbbox(word)
    w, h = r - l + 2, b - t + 2
    im = Image.new("L", (w, h), 0)
    ImageDraw.Draw(im).text((1 - l, 1 - t), word, font=font, fill=255)
    a = np.asarray(im)
    if rotate:
        a = np.rot90(a)
    ys, xs = np.nonzero(a > 0)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return a > 0, a


def dilate(mask, p):
    if p <= 0:
        return mask
    H, W = mask.shape
    out = np.zeros((H + 2 * p, W + 2 * p), bool)
    for dy in range(2 * p + 1):
        for dx in range(2 * p + 1):
            out[dy:dy + H, dx:dx + W] |= mask
    return out


# ---------------------------------------------------------------- bit board
class BitBoard:
    """Rows of uint32 words; bit j of word k is pixel x = 32 k + j."""

    def __init__(self, W, H):
        self.W, self.H = W, H
        self.n = (W + 31) // 32
        self.bits = np.zeros((H, self.n), np.uint32)

    @staticmethod
    def pack(mask, x):
        """Pack a mask placed at column x into uint32 words aligned with the board; returns (k0, words)."""
        s = x % 32
        h, w = mask.shape
        total = s + w
        nw = (total + 31) // 32
        row = np.zeros((h, nw * 32), bool)
        row[:, s:s + w] = mask
        packed = np.packbits(row, axis=1, bitorder="little")            # uint8, LSB first
        return x // 32, packed.reshape(h, nw, 4).view("<u4").reshape(h, nw)

    def collides(self, mask, x, y):
        k0, words = self.pack(mask, x)
        h, nw = words.shape
        return bool((self.bits[y:y + h, k0:k0 + nw] & words).any())

    def add(self, mask, x, y):
        k0, words = self.pack(mask, x)
        h, nw = words.shape
        self.bits[y:y + h, k0:k0 + nw] |= words


# ---------------------------------------------------------------- spirals
def archimedean(W, H, step=0.1):
    """Increasing spiral stretched to the canvas aspect (as d3-cloud does); yields integer offsets."""
    e = W / H
    t = 0.0
    while True:
        r = t
        yield int(round(e * r * math.cos(t))), int(round(r * math.sin(t)))
        t += step


def rectangular(W, H, step=4):
    e = W / H
    x = y = 0
    dx, dy = step, 0
    run = 1
    while True:
        for _ in range(2):
            for _ in range(run):
                yield int(round(x * e)), y
                x += dx
                y += dy
            dx, dy = -dy, dx
        run += 1


def layout(words, W, H, seed=0, spiral="archimedean", padding=1, smin=12, smax=96, rot_p=0.25, font_path=FONT):
    """Place words largest first; returns list of dicts (word, x, y, mask, glyph, size, rotated) or None."""
    rng = np.random.default_rng(seed)
    words = sorted(words, key=lambda w: -w[1])
    wmax, wmin = words[0][1], words[-1][1]
    board = BitBoard(W, H)
    placed = []
    for word, wt in words:
        size = int(round(smin + (smax - smin) * math.sqrt((wt - wmin) / (wmax - wmin + 1e-12))))
        rotated = bool(rng.random() < rot_p) and len(placed) > 0
        mask, glyph = word_sprite(word, size, font_path, rotated)
        pm = dilate(mask, padding)
        h, w = pm.shape
        if w > W or h > H:
            placed.append(None)
            continue
        cx = W / 2 + (rng.random() - 0.5) * W * 0.1
        cy = H / 2 + (rng.random() - 0.5) * H * 0.1
        sign = 1 if rng.random() < 0.5 else -1
        gen = archimedean(W, H) if spiral == "archimedean" else rectangular(W, H)
        result = None
        for dx, dy in gen:
            if abs(dx) > W and abs(dy) > H:  # the spiral has left the canvas on every side: give up
                break
            x = int(round(cx + sign * dx - w / 2))
            y = int(round(cy + dy - h / 2))
            if x < 0 or y < 0 or x + w > W or y + h > H:
                continue
            if not board.collides(pm, x, y):
                board.add(mask, x + padding, y + padding)
                result = dict(word=word, weight=wt, size=size, rotated=rotated, x=x + padding, y=y + padding,
                              mask=mask, glyph=glyph)
                break
        placed.append(result)
    return placed, board


def render(placed, W, H, seed=0):
    rng = np.random.default_rng(seed + 1)
    img = np.zeros((H, W, 3), float) + np.array(BG, float)
    for p in placed:
        if p is None:
            continue
        col = np.array(PALETTE[int(rng.integers(len(PALETTE)))], float)
        h, w = p["mask"].shape
        a = p["glyph"][..., None] / 255.0
        region = img[p["y"]:p["y"] + h, p["x"]:p["x"] + w]
        img[p["y"]:p["y"] + h, p["x"]:p["x"] + w] = region * (1 - a) + col * a
    return Image.fromarray(img.astype(np.uint8))


# ---------------------------------------------------------------- checks
def run_checks(W=1000, H=600, seed=0):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    words = parse_words(WORDS)
    placed, board = layout(words, W, H, seed)
    got = [p for p in placed if p is not None]

    canvas = np.zeros((H, W), np.int16)
    inside = True
    for p in got:
        h, w = p["mask"].shape
        inside &= p["x"] >= 0 and p["y"] >= 0 and p["x"] + w <= W and p["y"] + h <= H
        canvas[p["y"]:p["y"] + h, p["x"]:p["x"] + w] += p["mask"]
    check("no two words share a pixel, all inside the canvas", canvas.max() <= 1 and inside,
          f"{len(got)} of {len(words)} words placed, max coverage {canvas.max()}")

    gap_ok = True
    for i, p in enumerate(got):
        own = np.zeros((H + 2, W + 2), bool)
        h, w = p["mask"].shape
        own[p["y"]:p["y"] + h + 2, p["x"]:p["x"] + w + 2] = dilate(p["mask"], 1)
        others = (canvas > 0).copy()
        others[p["y"]:p["y"] + h, p["x"]:p["x"] + w] &= ~p["mask"]
        gap_ok &= not (own[1:H + 1, 1:W + 1] & others).any()
    check("padding 1 (the d3-cloud default): no two words touch, even diagonally", gap_ok, "every word dilated by 1 px stays clear of the rest")

    sizes = [p["size"] for p in placed if p is not None]
    wts = [p["weight"] for p in placed if p is not None]
    mono = all(s1 >= s2 for (w1, s1), (w2, s2) in zip(zip(wts, sizes), zip(wts[1:], sizes[1:])))
    check("words are placed most important first, font size never falls as weight rises", mono and wts == sorted(wts, reverse=True),
          f"sizes {sizes[0]} .. {sizes[-1]} px for weights {wts[0]:.0f} .. {wts[-1]:.0f} (square-root scale)")

    rng = np.random.default_rng(5)
    agree = 0
    T = 2000
    ref = canvas > 0
    for _ in range(T):
        word, _ = words[int(rng.integers(len(words)))]
        m, _ = word_sprite(word, int(rng.integers(10, 60)))
        h, w = m.shape
        x, y = int(rng.integers(0, W - w)), int(rng.integers(0, H - h))
        agree += board.collides(m, x, y) == bool((ref[y:y + h, x:x + w] & m).any())
    words_per_row = board.n
    check("32-pixel packed collision test agrees with a plain pixel test", agree == T,
          f"{agree}/{T} random probes agree; a board row is {words_per_row} uint32 words for {W} pixels, 32 pixels per AND")

    d = []
    for p in got:
        h, w = p["mask"].shape
        d.append(math.hypot((p["x"] + w / 2 - W / 2) / W, (p["y"] + h / 2 - H / 2) / H))
    check("the largest word sits near the middle, small ones spread out", d[0] < 0.06 and d[0] < np.median(d),
          f"largest word {d[0]:.3f} from the centre (fraction of the canvas), median {np.median(d):.3f}")

    g = archimedean(W, H)
    pts = [next(g) for _ in range(4000)]
    radii = np.array([math.hypot(x / (W / H), y) for x, y in pts])
    smooth = np.maximum.accumulate(radii)
    check("the Archimedean spiral grows steadily and is stretched to the canvas aspect",
          (smooth[-1] - radii[-1]) < 2 and abs(np.ptp([p[0] for p in pts]) / np.ptp([p[1] for p in pts]) - W / H) < 0.1,
          f"radius after 4000 steps {radii[-1]:.0f}, x/y extent {np.ptp([p[0] for p in pts]) / np.ptp([p[1] for p in pts]):.2f} vs aspect {W / H:.2f}")

    placed_r, _ = layout(words, W, H, seed, spiral="rectangular")
    got_r = [p for p in placed_r if p is not None]
    can_r = np.zeros((H, W), np.int16)
    for p in got_r:
        h, w = p["mask"].shape
        can_r[p["y"]:p["y"] + h, p["x"]:p["x"] + w] += p["mask"]
    check("the rectangular spiral also places words without overlap", can_r.max() <= 1 and len(got_r) >= 0.9 * len(got),
          f"{len(got_r)} words placed vs {len(got)} with the Archimedean spiral")

    small, _ = layout(words, 300, 200, seed)
    n_small = sum(p is not None for p in small)
    can_s = np.zeros((200, 300), np.int16)
    for p in small:
        if p is not None:
            h, w = p["mask"].shape
            can_s[p["y"]:p["y"] + h, p["x"]:p["x"] + w] += p["mask"]
    check("on a canvas too small for all words, the ones that do not fit are dropped, never overlapped",
          n_small < len(words) and can_s.max() <= 1, f"300 x 200: {n_small} placed, {len(words) - n_small} dropped")

    rot = [p for p in got if p["rotated"]]
    check("rotated words keep their glyph shape turned 90 degrees",
          len(rot) > 3 and all(p["mask"].shape[0] > p["mask"].shape[1] for p in rot if len(p["word"]) > 3),
          f"{len(rot)} rotated words, all taller than wide")

    fill = (canvas > 0).mean()
    check("ink covers a fair share of the canvas", fill > 0.12, f"{fill:.1%} of pixels are glyph ink (our measurement)")

    a = render(placed, W, H, seed)
    b = render(layout(words, W, H, seed)[0], W, H, seed)
    A, B = np.asarray(a, float), np.asarray(b, float)
    sd = float(A.mean(-1).std())
    check("layout and render are deterministic for a seed and not blank", np.array_equal(A, B) and sd > 10, f"stddev {sd:.1f}")
    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res), a


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="word_cloud.png")
    ap.add_argument("--spiral", choices=["archimedean", "rectangular"], default="archimedean")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--no-checks", action="store_true")
    a = ap.parse_args()
    if a.no_checks or a.spiral != "archimedean" or a.seed != 0:
        placed, _ = layout(parse_words(WORDS), 1000, 600, a.seed, a.spiral)
        render(placed, 1000, 600, a.seed).save(a.out)
        print(f"wrote {a.out}")
        return
    ok, im = run_checks()
    im.save(a.out)
    print(f"wrote {a.out}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
