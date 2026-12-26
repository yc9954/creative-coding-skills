"""Calligrams: text laid out so the words themselves draw a picture of what they say.

From the Wikipedia article: a calligram arranges words into a thematically related image, using typeface or
handwriting along curved or non-parallel lines or in shaped paragraphs; Apollinaire's Calligrammes is the best-known
collection.

Our version (own code, own text): justified shaped paragraphs that fill a heart and a circle by scanning the mask
band by band, a font size chosen by binary search so the text fits once, text along an Archimedean spiral spaced
by glyph advance, and slanted 'rain' lines at varying angles. Uses Pillow with the DejaVu Sans font.

Run: python3 calligram.py --out calligram.png      (numpy + Pillow + matplotlib, a few seconds)
"""
import argparse, math, os, sys, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

T0 = time.time()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        FAILS.append(k)

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="calligram.png")
args = ap.parse_args()

FONT = next(p for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf") if os.path.exists(p))
TEXT = ("every beat of a heart is a small promise kept and a door left open for the next one "
        "we draw the shape with the words and the words take the shape back so reading and seeing "
        "become the same act and a page turns into a picture that still says what it means ") * 2
WORDS = TEXT.split()
S = 520

def heart_mask(n):
    y, x = np.mgrid[0:n, 0:n]
    X = (x - n / 2) / (n * 0.36); Y = -(y - n * 0.45) / (n * 0.36)
    return (X ** 2 + Y ** 2 - 1) ** 3 - X ** 2 * Y ** 3 < 0

def circle_mask(n):
    y, x = np.mgrid[0:n, 0:n]
    return (x - n / 2) ** 2 + (y - n / 2) ** 2 < (n * 0.44) ** 2

def layout(mask, words, size, justify=True):
    """Fill the mask band by band. Returns placements [(x, y, word)] and the number of words placed."""
    font = ImageFont.truetype(FONT, size)
    asc, desc = font.getmetrics(); lh = asc + desc
    sp = font.getlength(" ")
    out, wi = [], 0
    for top in range(0, mask.shape[0] - lh, lh):
        band = mask[top:top + lh].all(0)                     # columns inside for the whole line height
        cols = np.flatnonzero(np.diff(np.concatenate([[0], band.astype(int), [0]])))
        for a, b in zip(cols[::2], cols[1::2]):
            width = b - a - 2
            line, w = [], 0.0
            while wi + len(line) < len(words):
                ww = font.getlength(words[wi + len(line)])
                if w + (sp if line else 0) + ww > width:
                    break
                w += (sp if line else 0) + ww; line.append(words[wi + len(line)])
            if not line:
                continue
            gap = sp
            if justify and len(line) > 1 and wi + len(line) < len(words):
                gap = sp + (width - w) / (len(line) - 1)
            x = a + 1
            for word in line:
                out.append((x, top, word)); x += font.getlength(word) + gap
            wi += len(line)
            if wi >= len(words):
                return out, wi, font
    return out, wi, font

def render(places, font, n):
    im = Image.new("L", (n, n), 0); d = ImageDraw.Draw(im)
    for x, y, w in places:
        d.text((x, y), w, font=font, fill=255)
    return np.asarray(im) > 96

def fit_size(mask, words):
    lo, hi = 4, 60
    while lo < hi:
        mid = (lo + hi + 1) // 2
        _, placed, _ = layout(mask, words, mid)
        if placed == len(words):
            lo = mid
        else:
            hi = mid - 1
    return lo

H = heart_mask(S); C = circle_mask(S)
size = fit_size(H, WORDS)
pl, placed, font = layout(H, WORDS, size)
FILL = WORDS * 10                                            # calligram fill: keep repeating the text until the shape is full
pf, _, _ = layout(H, FILL, size)
ink = render(pf, font, S)

# [1] the whole text fits once at the chosen size and not at one point larger
_, placed_up, _ = layout(H, WORDS, size + 1)
check(1, "binary search picks the largest font size that fits the whole text in the heart", placed == len(WORDS) and placed_up < len(WORDS),
      f"{len(WORDS)} words at {size} px; {placed_up} fit at {size + 1} px")

# [2] the words stay in order
check(2, "the words appear in reading order", [w for _, _, w in pl] == WORDS, "placement order equals the source text")

# [3] no ink outside the shape
outside = (ink & ~H).sum() / max(ink.sum(), 1)
check(3, "no letter pixel falls outside the heart", outside == 0, f"{ink.sum()} ink pixels, {outside:.4%} outside")

# [4] the text reads as the shape: closing the ink gives back the heart, not the circle
blob = Image.fromarray((ink * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.MinFilter(9))
blob = np.asarray(blob) > 0
iou = lambda a, b: (a & b).sum() / (a | b).sum()
check(4, "the blurred text silhouette matches the heart better than a circle", iou(blob, H) > 0.75 and iou(blob, H) > iou(blob, C) + 0.1,
      f"IoU with heart {iou(blob, H):.2f}, with circle {iou(blob, C):.2f}")

# [5] justified lines end at the right edge of their span
lh = sum(font.getmetrics())
spans_ok = spans = 0
for y in sorted({yy for _, yy, _ in pf}):
    band = H[y:y + lh].all(0)
    cols = np.flatnonzero(np.diff(np.concatenate([[0], band.astype(int), [0]])))
    for a, b in zip(cols[::2], cols[1::2]):
        ws = [(x, w) for x, yy, w in pf if yy == y and a <= x < b]
        if len(ws) > 1:
            spans += 1
            spans_ok += abs(max(x + font.getlength(w) for x, w in ws) - (b - 1)) < 1.0
check(5, "justified lines end on the right edge of the shape", spans_ok == spans and spans > 5, f"{spans_ok}/{spans} multi-word line pieces end within 1 px of the edge")

# [6] ink is spread evenly down the shape (no big empty bands)
ys = sorted({yy for _, yy, _ in pf})
rows = [ink[y:y + lh].sum() / max(H[y:y + lh].all(0).sum() * lh, 1) for y in ys]
check(6, "ink density stays even from line to line", np.std(rows) / np.mean(rows) < 0.25,
      f"{len(rows)} lines, ink fraction mean {np.mean(rows):.2f}, relative spread {np.std(rows) / np.mean(rows):.2f}")

# [7] spiral text: glyph centres spaced by their advances along an Archimedean spiral
def spiral(text, n, size, b=6.0):
    font = ImageFont.truetype(FONT, size)
    im = Image.new("L", (n, n), 0)
    th, pts = 6.0, []
    for ch in text:
        adv = font.getlength(ch) or size * 0.3
        r = b * th
        x, y = n / 2 + r * math.cos(th), n / 2 + r * math.sin(th)
        g = Image.new("L", (size * 2, size * 2), 0)
        ImageDraw.Draw(g).text((size * 0.5, size * 0.4), ch, font=font, fill=255)
        g = g.rotate(-math.degrees(th) - 90, resample=Image.BICUBIC, center=(size * 0.5 + adv / 2, size))
        im.paste(255, (int(x - size * 0.5 - adv / 2), int(y - size)), g)
        pts.append((x, y, adv))
        th += adv / math.hypot(b * th, b)                    # arc length ds = sqrt(r^2 + b^2) dtheta
        if b * th > n * 0.47:
            break
    return np.asarray(im), pts
sp_img, pts = spiral(TEXT, S, 15)
d = [math.dist(p[:2], q[:2]) / p[2] for p, q in zip(pts, pts[1:]) if p[2] > 3]
check(7, "spiral letters sit one advance apart along the curve", abs(np.median(d) - 1) < 0.05 and np.percentile(d, 95) < 1.12,
      f"{len(pts)} glyphs; chord / advance median {np.median(d):.3f}, 95th percentile {np.percentile(d, 95):.3f}")

# [8] rain: non-parallel slanted lines of letters
def rain(text, n, size):
    font = ImageFont.truetype(FONT, size)
    im = Image.new("L", (n, n), 0); angles = []
    rng = np.random.default_rng(5)
    words = text.split(); wi = 0
    for k in range(9):
        x0 = 30 + k * 55; ang = 70 + rng.uniform(-8, 8); angles.append(ang)
        s = 0.0
        while s < n * 0.95 and wi < len(words) * 3:
            for ch in words[wi % len(words)] + " ":
                x = x0 + s * math.cos(math.radians(ang)); y = 10 + s * math.sin(math.radians(ang))
                if y > n - size:
                    break
                g = Image.new("L", (size * 2, size * 2), 0)
                ImageDraw.Draw(g).text((size * 0.5, size * 0.4), ch, font=font, fill=255)
                g = g.rotate(-ang, resample=Image.BICUBIC)
                im.paste(255, (int(x - size), int(y - size)), g)
                s += font.getlength(ch)
            wi += 1
            if y > n - size:
                break
    return np.asarray(im), angles
rain_img, angles = rain(TEXT, S, 14)
check(8, "rain lines run at different slants (non-parallel)", np.ptp(angles) > 6 and rain_img.sum() > 0,
      f"line angles {[round(a, 1) for a in angles]} degrees")

# render
cl, cplaced, cfont = layout(C, FILL, size)
cink = render(cl, cfont, S)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
fig = plt.figure(figsize=(16, 9), facecolor="#f7f1e8")
for i, (img, t, cmap) in enumerate(((ink, f"heart: the text repeated at {size} px, justified", "Reds"),
                                     (cink, "circle: the same text", "Blues"),
                                     (sp_img > 96, "spiral: letters spaced by advance", "Greens"),
                                     (rain_img > 96, "rain: slanted, non-parallel lines", "Purples"))):
    a = fig.add_axes([0.01 + i * 0.25, 0.08, 0.23, 0.8])
    a.imshow(np.where(img, 0.95, 0.0), cmap=cmap, vmin=0, vmax=1); a.axis("off"); a.set_title(t, fontsize=11)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
