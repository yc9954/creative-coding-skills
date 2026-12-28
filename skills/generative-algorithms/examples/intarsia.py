"""Intarsia knitting: a chart turned into bobbins (yarn strands), carries, flat vs in the round, argyle.

Source read: Wikipedia, Intarsia (knitting) (colour fields fit together like a jigsaw; only one active colour per
stitch and no yarn carried across the back; each colour area gets its own yarn on a bobbin; a piece is
topologically several disjoint columns of one colour each, so a blue circle on white has one blue and two white
columns; the new colour is brought up under the old one to prevent holes; usually worked flat, turning at each
row end, with special techniques for the round; Fair Isle, slip-stitch and double knitting carry yarn across the
back, intarsia does not; argyle is normally intarsia, with the thin diagonals often added afterwards by Swiss
darning; charts are read from the lower right upward; colour boundaries may drift a few stitches per row).

Our algorithms (not the source's): runs per row linked into strands by column overlap; where the yarn hangs after
each row in flat and circular knitting and how far it must be carried to start the next; a planner that cuts
and starts a new bobbin when a carry would be too long; stranded float lengths for comparison; yarn per bobbin
from our stitch-length and gauge numbers.
Run: python intarsia.py --out intarsia.png
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="intarsia.png"); args = ap.parse_args()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)

def runs_of(row):
    out = []; s = 0
    for i in range(1, len(row) + 1):
        if i == len(row) or row[i] != row[s]: out.append((s, i - 1, int(row[s]))); s = i
    return out

def plan(chart, flat=True, max_carry=None):
    """Link each row's colour runs to strands (bobbins). Returns strands, per-strand carries, count per colour.
    Row 0 is the bottom row, a right-side row knitted right to left; flat knitting alternates direction."""
    H, W = chart.shape
    prev = []                                # (start, end, colour, strand id)
    strands = []                             # colour of each strand
    carries = []                             # (row, strand, stitches)
    for r in range(H):
        rtl = (r % 2 == 0) or not flat       # right-to-left on RS rows; every row in the round
        cur = []; used = set()
        for (s, e, c) in runs_of(chart[r]):
            cand = [p for p in prev if p[2] == c and p[3] not in used and not (p[1] < s or p[0] > e)]
            sid = None
            if cand:
                p = max(cand, key=lambda p: min(e, p[1]) - max(s, p[0]))
                # where the yarn hangs: a right-to-left row leaves it at the run's left end, left-to-right at the right end
                prev_rtl = ((r - 1) % 2 == 0) or not flat
                hang = p[0] if prev_rtl else p[1]
                start = e if rtl else s
                carry = abs(start - hang)
                if not flat and s == 0 and e == W - 1: carry = 0      # a full round just spirals on, nothing to carry
                if max_carry is None or carry <= max_carry:
                    sid = p[3]; used.add(sid); carries.append((r, sid, carry))
            if sid is None:
                sid = len(strands); strands.append(c)            # a new bobbin joins here
            cur.append((s, e, c, sid))
        prev = cur
    per_colour = np.bincount(strands)
    return strands, carries, per_colour

def stranded_floats(chart):
    """Longest float if the same chart were knitted stranded (Fair Isle style): every colour runs the full row."""
    longest = 0
    for row in chart:
        for c in np.unique(row):
            idx = np.nonzero(row == c)[0]
            if len(idx) > 1: longest = max(longest, int(np.diff(idx).max() - 1))
    return longest

# ---------------- 1. the source's example: a blue circle on white ----------------
H, W = 40, 40
yy, xx = np.mgrid[0:H, 0:W]
circle = ((xx - 19.5) ** 2 + (yy - 19.5) ** 2 < 11 ** 2).astype(int)        # 0 white, 1 blue
st, ca, pc = plan(circle)
check(1, "a blue circle on white needs one blue and two white strands: the background splits into two columns around the circle",
      pc[1] == 1 and pc[0] == 2, f"white strands {pc[0]}, blue strands {pc[1]} (the source: one blue column and two white)")

# 2. strands vs connected areas: one connected area can need several bobbins
n_regions = sum(cv2.connectedComponents((circle == c).astype(np.uint8), connectivity=4)[0] - 1 for c in (0, 1))
check(2, "bobbins count columns, not areas: the white is one connected area but two strands",
      len(st) == 3 and n_regions == 2, f"{n_regions} connected colour areas, {len(st)} strands")

# ---------------- 3 and 4. carries: flat vs in the round, and a planner that caps them ----------------
max_flat = max(c for _, _, c in ca)
st_r, ca_r, _ = plan(circle, flat=False)
tot_flat = sum(c for _, _, c in ca); tot_round = sum(c for _, _, c in ca_r)
check(4, "knitted in the round every row starts at the far end of its run, so each yarn must cross its whole patch; turning the work keeps the yarn where the next row begins",
      tot_round > 8 * tot_flat, f"total carry over the circle: {tot_flat} stitches flat vs {tot_round} in the round (longest flat carry {max_flat})")
MAXC = 2
st_c, ca_c, pc_c = plan(circle, max_carry=MAXC)
check(3, "where the boundary drifts more than a couple of stitches a row, the yarn would have to travel; cutting in a new bobbin keeps every carry short",
      max_flat > MAXC and max(c for _, _, c in ca_c) <= MAXC and len(st_c) > len(st),
      f"longest carry {max_flat} stitches unplanned; capped at {MAXC}: longest {max(c for _, _, c in ca_c)}, bobbins {len(st)} -> {len(st_c)}")

# ---------------- 5. argyle: diamonds in intarsia, diagonals better added afterwards ----------------
AH, AW = 72, 48
ay, ax_ = np.mgrid[0:AH, 0:AW]
D = 24                                                       # diamond width in stitches; 36 rows tall
cxx = ax_ % D
u = np.abs(cxx - D / 2 + 0.5) / (D / 2); v = np.abs((ay % 36) - 18 + 0.5) / 18
argyle = np.where(u + v <= 1.0, np.where(((ax_ // D) + (ay // 36)) % 2 == 0, 1, 2), 0)
# diagonal lines through the diamond corners (the thin argyle lines)
diag = (np.abs(((ax_ * 36 / D) - ay) % 36) < 1.2) | (np.abs(((ax_ * 36 / D) + ay) % 36) < 1.2)
argyle_lines = np.where(diag, 3, argyle)
st_a, _, pc_a = plan(argyle); st_al, _, pc_al = plan(argyle_lines)
check(5, "knitting argyle's thin diagonals in would need a bobbin for nearly every short line segment, which is why they are darned on afterwards",
      len(st_al) > 3 * len(st_a), f"diamonds alone: {len(st_a)} bobbins; with the diagonals knitted in: {len(st_al)} ({int(pc_al[3]) if len(pc_al) > 3 else 0} just for the lines)")

# ---------------- 6. stranded vs intarsia: floats ----------------
fl_circle = stranded_floats(circle); fl_arg = stranded_floats(argyle)
check(6, "the same charts knitted stranded would leave long floats across the back; intarsia carries no yarn across",
      fl_circle >= 10 and fl_arg >= 10,
      f"longest stranded float: circle {fl_circle} stitches, argyle {fl_arg} stitches; intarsia carries nothing behind other colours")

# ---------------- 7. yarn per bobbin ----------------
GAUGE_ST = 20 / 4                                            # our gauge: 20 stitches per 4 in -> 5 per inch
YARN_PER_ST = 3.2 / GAUGE_ST                                 # our yarn per stitch: about 3.2 stitch widths, in inches
def strand_stitch_counts(chart):
    H, W = chart.shape; prev = []; counts = []
    for r in range(H):
        rtl = r % 2 == 0; cur = []; used = set()
        for (s, e, c) in runs_of(chart[r]):
            cand = [p for p in prev if p[2] == c and p[3] not in used and not (p[1] < s or p[0] > e)]
            if cand:
                p = max(cand, key=lambda p: min(e, p[1]) - max(s, p[0])); sid = p[3]; used.add(sid)
            else:
                sid = len(counts); counts.append(0)
            counts[sid] += e - s + 1; cur.append((s, e, c, sid))
        prev = cur
    return np.array(counts)
cnts = strand_stitch_counts(argyle)
yards = cnts * YARN_PER_ST / 36 + 6 / 36 * 2                 # plus two 6 in tails
check(7, "each bobbin needs only a few yards, as knitters wind them",
      0.3 < np.median(yards) < 10 and yards.max() < 30,
      f"argyle panel {AW} x {AH} stitches: {len(cnts)} bobbins, median {np.median(yards):.1f} yd, largest {yards.max():.1f} yd")

# ---------------- render: a knitted argyle panel with darned diagonals ----------------
SW, SH = 12, 9                                               # stitch width and height in px (stitches are wider than tall)
pal = np.array([[0.90, 0.86, 0.76], [0.20, 0.36, 0.30], [0.58, 0.20, 0.22], [0.85, 0.70, 0.25]])
def fabric(chart, overlay=None):
    Hc, Wc = chart.shape; img = np.ones((Hc * SH + SH, Wc * SW, 3)) * 0.15
    for r in range(Hc):
        y0 = (Hc - 1 - r) * SH                               # row 0 at the bottom
        for c in range(Wc):
            colr = pal[chart[r, c]]
            if overlay is not None and overlay[r, c]: colr = pal[3]
            x0 = c * SW
            for leg, sgn in ((0, 1), (1, -1)):
                pts = np.array([[x0 + SW / 2, y0 + SH * 1.9], [x0 + (0.05 if leg == 0 else 0.95) * SW, y0 + 0.1 * SH],
                                [x0 + (0.45 if leg == 0 else 0.55) * SW, y0 + 0.1 * SH]], np.int32)
                shade = 0.85 if leg == 0 else 1.0
                cv2.fillConvexPoly(img, pts, tuple(float(v) * shade for v in colr), cv2.LINE_AA)
    return np.clip(img, 0, 1)
fab = fabric(argyle, overlay=diag)

# 8. the fabric reproduces the chart: sample each stitch centre and classify by nearest palette colour
samp = np.array([[fab[(AH - 1 - r) * SH + int(SH * 0.9), c * SW + SW // 4] for c in range(AW)] for r in range(AH)])
cls = np.argmin(((samp[..., None, :] - pal[None, None] * 0.85) ** 2).sum(-1), axis=-1)
truth = np.where(diag, 3, argyle)
acc = float((cls == truth).mean())
check(8, "the rendered knitting reads back as the chart, stitch for stitch", acc > 0.97, f"{acc:.1%} of stitches match the chart colour")

fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor="#ece8e0")
ax = fig.add_axes([0.01, 0.04, 0.36, 0.90]); ax.imshow(fab); ax.set_title("argyle: diamonds knitted in intarsia, diagonals darned on", fontsize=8); ax.axis("off")
def strand_map(chart, max_carry=None):
    H, W = chart.shape; out = np.zeros((H, W), int); prev = []; n = 0
    for r in range(H):
        rtl = r % 2 == 0; cur = []; used = set()
        for (s, e, c) in runs_of(chart[r]):
            cand = [p for p in prev if p[2] == c and p[3] not in used and not (p[1] < s or p[0] > e)]
            sid = None
            if cand:
                p = max(cand, key=lambda p: min(e, p[1]) - max(s, p[0]))
                hang = p[0] if (r - 1) % 2 == 0 else p[1]; start = e if rtl else s
                if max_carry is None or abs(start - hang) <= max_carry: sid = p[3]; used.add(sid)
            if sid is None: sid = n; n += 1
            out[r, s:e + 1] = sid; cur.append((s, e, c, sid))
        prev = cur
    return out
cmap = plt.cm.tab20
ax = fig.add_axes([0.39, 0.52, 0.18, 0.42]); ax.imshow(strand_map(circle) % 20, cmap=cmap, origin="lower", interpolation="nearest")
ax.set_title(f"circle: {len(st)} strands (1 blue, 2 white)", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.59, 0.52, 0.18, 0.42]); ax.imshow(strand_map(circle, MAXC) % 20, cmap=cmap, origin="lower", interpolation="nearest")
ax.set_title(f"carries capped at {MAXC}: {len(st_c)} bobbins", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.80, 0.52, 0.18, 0.42]); ax.imshow(strand_map(argyle_lines) % 20, cmap=cmap, origin="lower", interpolation="nearest")
ax.set_title(f"diagonals knitted in: {len(st_al)} bobbins", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.42, 0.10, 0.24, 0.32])
rows = np.arange(H); cf = np.zeros(H); cr = np.zeros(H)
for r, _, c in ca: cf[r] += c
for r, _, c in ca_r: cr[r] += c
ax.plot(rows, cf, color="#2a5a48", label="flat (turned)"); ax.plot(rows, cr, color="#9a3030", label="in the round")
ax.set_xlabel("row of the circle chart", fontsize=7); ax.set_ylabel("stitches of carry", fontsize=7); ax.legend(fontsize=6); ax.tick_params(labelsize=6)
ax.set_title("why intarsia is knitted flat", fontsize=8)
ax = fig.add_axes([0.73, 0.10, 0.24, 0.32]); ax.hist(yards, bins=15, color="#2a5a48"); ax.set_xlabel("yards per bobbin (argyle panel)", fontsize=7)
ax.tick_params(labelsize=6); ax.set_title("winding bobbins", fontsize=8)
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
check(9, "render is not blank", float(pix.std()) > 15, f"pixel std {pix.std():.1f}")
el = time.time() - T0
check(10, "runs in reasonable time", el < 300, f"{el:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
