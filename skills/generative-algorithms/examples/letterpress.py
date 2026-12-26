"""Letterpress simulated from a height map: mirror-reversed sorts, type-high, kiss and deep impression, makeready, over-inking.

From the Wikipedia article: inked raised type is pressed onto paper; individual reusable letters are set in a forme,
locked in a chase with furniture and quoins; type stands exactly 0.918 inch high, while leads, slugs and furniture are
lower and do not print; traditional work aimed for a 'kiss' that leaves no dent, modern work often shows a deep
(debossed) impression, and too much impression damages type and press; makeready adjusts the press for type of uneven
height; badly set rollers fill fine white areas and small serifs with ink.

Our version (own code): sorts rendered mirror-reversed from DejaVu Sans into a height map, lines justified to the chase
width with spaces, a platen pressing paper of given packing, ink transfer where type touches, a deboss depth map, a worn
sort and a makeready underlay, and an ink-squash model for over-inking. That type reads backwards is plain fact of relief
printing; the article does not state it.

Run: python3 letterpress.py --out letterpress.png      (numpy + Pillow + matplotlib, a few seconds)
"""
import argparse, os, sys, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont

T0 = time.time()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        FAILS.append(k)

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="letterpress.png")
args = ap.parse_args()

FONT = next(p for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf") if os.path.exists(p))
TYPE_HIGH = 0.918                                            # inch
LEAD_H, FURN_H = 0.80, 0.70                                  # leads and furniture stand lower (illustrative heights)
SIZE = 44
LINES = ["PRESS ON", "WITH CARE", "AND KISS"]
MEASURE = 520                                                # chase width in px
font = ImageFont.truetype(FONT, SIZE)

def sort_face(ch):
    """The face of one sort: the glyph, mirror-reversed as cut in metal."""
    w = int(font.getlength(ch)) + 2; h = SIZE + 10
    im = Image.new("L", (w, h), 0); ImageDraw.Draw(im).text((1, 0), ch, font=font, fill=255)
    return np.asarray(im.transpose(Image.FLIP_LEFT_RIGHT)) > 128

def set_line(text):
    """Set one line of sorts and justify it to the measure with extra space (as spacing material)."""
    faces = [sort_face(c) for c in text]
    widths = [f.shape[1] for f in faces]
    spaces = [i for i, c in enumerate(text) if c == " "]
    extra = MEASURE - sum(widths)
    for k, i in enumerate(spaces):
        widths[i] += extra // len(spaces) + (1 if k < extra % len(spaces) else 0)
    return faces, widths

# compose the forme: the line order and the letters within each line are reversed, as the compositor sets them
rows = []
for text in LINES:
    faces, widths = set_line(text)
    row_h = SIZE + 10
    row = np.full((row_h, MEASURE), LEAD_H)                  # spacing material below type-high
    x = MEASURE
    for f, w in zip(faces, widths):                           # place right to left so the print reads left to right
        x -= w
        region = row[:, x:x + f.shape[1]]
        region[f[:, :region.shape[1]]] = TYPE_HIGH
    rows.append(row)
lead = np.full((8, MEASURE), LEAD_H)
forme = np.vstack([np.vstack([r, lead]) for r in rows])
forme = np.pad(forme, 30, constant_values=FURN_H)             # furniture around the type, inside the chase
H, W = forme.shape
widths_ok = all(sum(set_line(t)[1]) == MEASURE for t in LINES)

def impress(forme, platen_gap, packing=0.0):
    """Platen comes down to `platen_gap` above the bed. Paper (with packing) touches wherever the forme is higher."""
    surface = platen_gap - packing
    depth = np.clip(forme - surface, 0, None)                 # how far each point pushes into the paper
    contact = forme >= surface - 1e-9
    return contact, depth

def print_sheet(forme, platen_gap, packing=0.0):
    contact, depth = impress(forme, platen_gap, packing)
    return np.fliplr(contact), np.fliplr(depth)               # the sheet is the mirror image of the forme

ref = np.zeros((H, W), bool)                                  # the same lines set the ordinary way, glyphs not reversed, left to right
for i, text in enumerate(LINES):
    faces, widths = set_line(text)
    x, y0 = 30, 30 + i * (SIZE + 10 + 8)
    for c, w in zip(text, widths):
        g = np.fliplr(sort_face(c))
        ref[y0:y0 + g.shape[0], x:x + g.shape[1]] |= g
        x += w

# [1] the forme reads backwards and the print reads forwards
sheet, depth0 = print_sheet(forme, TYPE_HIGH)
iou = lambda a, b: (a & b).sum() / (a | b).sum()
def best_iou(a, b):
    best = 0
    for dy in range(-6, 7):
        for dx in range(-40, 41, 2):
            best = max(best, iou(np.roll(np.roll(a, dy, 0), dx, 1), b))
    return best
iou_print = best_iou(sheet, ref); iou_forme = best_iou(forme >= TYPE_HIGH, ref)
check(1, "the type is set mirror-reversed so the printed sheet reads correctly", iou_print > 0.95 and iou_forme < 0.5,
      f"best overlap with normally set text: print {iou_print:.2f}, forme as seen from above {iou_forme:.2f}")

# [2] leads and furniture never print
check(2, "only type-high faces touch the paper; leads and furniture stay clean", np.array_equal(sheet, np.fliplr(forme >= TYPE_HIGH)),
      f"contact pixels {int(sheet.sum())}; spacing material at {LEAD_H} in and furniture at {FURN_H} in never reached")

# [3] kiss vs deep impression: depth equals over-travel past type-high
depths = {}
for over in (0.0, 0.002, 0.004, 0.008):
    _, dp = print_sheet(forme, TYPE_HIGH - over)
    depths[over] = float(dp.max())
check(3, "a kiss leaves no dent; pushing further debosses by exactly the over-travel", depths[0.0] == 0 and all(abs(depths[o] - o) < 1e-12 for o in depths),
      f"deboss depth (in) by over-travel: {depths}")

# [4] a worn sort sits low: a kiss misses it, a makeready underlay brings it back
worn = forme.copy()
cols = slice(30 + MEASURE - sum(set_line(LINES[0])[1][:1]), 30 + MEASURE)
patch = worn[30:30 + SIZE + 10, cols]
patch[patch >= TYPE_HIGH] = TYPE_HIGH - 0.003
s_worn, _ = print_sheet(worn, TYPE_HIGH)
fixed = worn.copy(); p2 = fixed[30:30 + SIZE + 10, cols]; p2[p2 >= TYPE_HIGH - 0.0031] += 0.003   # paper underlay of 0.003 in
s_fixed, _ = print_sheet(fixed, TYPE_HIGH)
cov = lambda s: int(s[30:30 + SIZE + 10, W - cols.stop:W - cols.start].sum())
check(4, "a sort 0.003 in low prints nothing at a kiss; a 0.003 in makeready underlay restores it", cov(s_worn) == 0 and cov(s_fixed) == cov(sheet) > 0,
      f"ink on the 'P': {cov(sheet)} px normal, {cov(s_worn)} px worn, {cov(s_fixed)} px after makeready")

# [5] over-inking: thick ink squashes outwards and fills small counters (our squash model)
def squash(contact, film):
    r = int(round(film))                                     # ink film thickness in px of spread
    if r <= 0:
        return contact
    out = contact.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dy * dy + dx * dx <= r * r:
                out |= np.roll(np.roll(contact, dy, 0), dx, 1)
    return out
holes = ref.copy()
from collections import deque
def counter_area(img):
    """Count white pixels not connected to the border (the letters' counters)."""
    h, w = img.shape; seen = np.zeros_like(img, bool); q = deque()
    for yy in range(h):
        for xx in (0, w - 1):
            if not img[yy, xx]: q.append((yy, xx)); seen[yy, xx] = True
    for xx in range(w):
        for yy in (0, h - 1):
            if not img[yy, xx] and not seen[yy, xx]: q.append((yy, xx)); seen[yy, xx] = True
    while q:
        yy, xx = q.popleft()
        for ny, nx in ((yy + 1, xx), (yy - 1, xx), (yy, xx + 1), (yy, xx - 1)):
            if 0 <= ny < h and 0 <= nx < w and not img[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True; q.append((ny, nx))
    return int((~img & ~seen).sum())
counters = {f: counter_area(squash(sheet, f)) for f in (0, 1, 2, 3)}
check(5, "too much ink fills the counters (fine white areas)", all(counters[a] > counters[b] for a, b in zip(range(3), range(1, 4))) and counters[3] < 0.4 * counters[0],
      f"counter area (px) by ink spread 0..3 px: {counters} (at 4 px neighbouring letters start to merge)")

# [6] lockup: every line is justified to the same measure
check(6, "every line of sorts and spaces fills the chase measure exactly", widths_ok, f"measure {MEASURE} px for {len(LINES)} lines")

# [7] leads set the line spacing: the printed line pitch equals the sort body plus the lead
prof = sheet.sum(1) > 0
starts = [y for y in range(1, H) if prof[y] and not prof[y - 1]]
pitch = np.diff(starts)
body = SIZE + 10
check(7, "printed lines sit one sort body plus one lead apart", len(starts) == len(LINES) and np.all(np.abs(pitch - (body + lead.shape[0])) <= 1),
      f"line tops at {starts} px, pitch {pitch.tolist()} vs body {body} + lead {lead.shape[0]}")

# [8] the deboss shading appears only on the letters
_, deep = print_sheet(forme, TYPE_HIGH - 0.006)
gy, gx = np.gradient(-deep)
shade = 0.5 + 40 * (gx * 0.6 + gy * 0.8)
edge = np.abs(gx) + np.abs(gy) > 0
near = squash(sheet, 1)
check(8, "debossed shading sits only along the letter edges", edge.sum() > 0 and not np.any(edge & ~near),
      f"{int(edge.sum())} shaded edge pixels, all within 1 px of an inked letter")

# render
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
fig = plt.figure(figsize=(16, 9), facecolor="#efe8dc")
a = fig.add_axes([0.02, 0.52, 0.46, 0.44]); a.imshow(forme, cmap="copper", vmin=FURN_H, vmax=TYPE_HIGH); a.axis("off")
a.set_title("the forme: mirror-reversed sorts at type-high, leads and furniture lower", fontsize=10)
paper = np.ones((H, W, 3)) * [0.96, 0.93, 0.86]
ink = np.array([0.55, 0.08, 0.12])
deep_sheet = np.clip(shade, 0, 1)[..., None] * 0.25 + 0.75
img = paper * deep_sheet
img[sheet] = ink
a = fig.add_axes([0.52, 0.52, 0.46, 0.44]); a.imshow(np.clip(img, 0, 1)); a.axis("off")
a.set_title("the print: reads forwards, deep impression shading", fontsize=10)
a = fig.add_axes([0.02, 0.06, 0.3, 0.38]); a.imshow(np.where(s_worn, 0, 1), cmap="gray"); a.axis("off")
a.set_title("worn 'P' 0.003 in low: missing at a kiss", fontsize=10)
a = fig.add_axes([0.35, 0.06, 0.3, 0.38]); a.imshow(np.where(squash(sheet, 3), 0, 1), cmap="gray"); a.axis("off")
a.set_title("over-inked: counters fill", fontsize=10)
a = fig.add_axes([0.72, 0.1, 0.25, 0.3])
a.plot(list(counters), list(counters.values()), "o-", color="#8c1c26"); a.set_xlabel("ink spread (px)"); a.set_ylabel("open counter area (px)")
a.set_title("counter area vs ink", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
