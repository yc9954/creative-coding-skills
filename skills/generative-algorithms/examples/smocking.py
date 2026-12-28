"""Smocking: fabric gathered to a third of its width on a dot grid, then held by cable and honeycomb stitches.

Source read: Wikipedia, Smocking (embroidery that gathers fabric so it can stretch, used before elastic at cuffs,
bodices and necklines; supple fabric such as cotton or silk lawn; smocking usually reduces fabric to a third of
its width, so you cut about three times the finished width; a grid of dots, gathered with temporary running
stitches into pleats, with cable stitching to stabilise the top and bottom; simple patterns in cable and stem
stitch, more complex ones in honeycomb stitch; iron-on transfer dots by 1880; pleating machines in 16, 24 and
32 rows; a sampler to test tension).

Our models (not the source's): the fabric as a grid of nodes with fixed link lengths relaxed by position-based
dynamics; stitches as distance constraints between dots (cable ties each pleat to the next at the pleat pitch,
honeycomb pulls alternate pairs together on alternate rows); how far a smocked panel can stretch as the shortest
edge-to-edge path through the fabric when stitched dots are joined (Dijkstra).
Run: python smocking.py --out smocking.png
"""
import argparse, sys, time, heapq
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="smocking.png"); args = ap.parse_args()
FAILS = []
NCHECK = 8
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)

DOT = 4                         # nodes between dots along the fabric (dot spacing = 4 links)
NP = 24                         # pleats (dots across)
NX = NP * DOT + 1
ROWSP = 4                       # stitch rows every 4 links down the fabric
NSR = 9                         # stitch rows
NY = (NSR - 1) * ROWSP + 1
A = 1.0                         # link length (fabric units)
PITCH = DOT * A / 3             # gathered pleat pitch: one third, as in the source

def stitches(kind_rows):
    """List of (node a, node b, rest length) for a stitch plan given as ['cable' | 'honey0' | 'honey1'] per stitch row."""
    out = []
    for r, kind in enumerate(kind_rows):
        y = r * ROWSP
        for p in range(NP):
            a, b = p * DOT, (p + 1) * DOT
            if kind == "cable": out.append((y * NX + a, y * NX + b, PITCH))
            elif kind == "honey0" and p % 2 == 0: out.append((y * NX + a, y * NX + b, 0.0))
            elif kind == "honey1" and p % 2 == 1: out.append((y * NX + a, y * NX + b, 0.0))
    return out

# ---------------- 1 and 2. how far a smocked panel can stretch: shortest edge-to-edge path ----------------
def max_width(st):
    """Width at which some edge-to-edge path through the fabric goes taut (fabric links + stitch links)."""
    N = NX * NY; adj = [[] for _ in range(N)]
    for y in range(NY):
        for x in range(NX):
            i = y * NX + x
            for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)):
                xx, yy = x + dx, y + dy
                if 0 <= xx < NX and 0 <= yy < NY:
                    j = yy * NX + xx; w = A * np.hypot(dx, dy)
                    adj[i].append((j, w)); adj[j].append((i, w))
    for a, b, L in st: adj[a].append((b, L)); adj[b].append((a, L))
    dist = np.full(N, np.inf); pq = []
    for y in range(NY): dist[y * NX] = 0; heapq.heappush(pq, (0.0, y * NX))
    while pq:
        d, i = heapq.heappop(pq)
        if d > dist[i]: continue
        for j, w in adj[i]:
            if d + w < dist[j]: dist[j] = d + w; heapq.heappush(pq, (d + w, j))
    return float(min(dist[y * NX + NX - 1] for y in range(NY)))
flat = (NX - 1) * A; gathered = NP * PITCH
honey_rows = ["cable"] + ["honey0" if r % 2 else "honey1" for r in range(1, NSR - 1)] + ["cable"]
w_honey_only = max_width(stitches(["honey0" if r % 2 else "honey1" for r in range(NSR)]))
w_with_cable = max_width(stitches(honey_rows))
check(1, "cable rows lock the top and bottom at the gathered width, while honeycomb alone lets the panel open up",
      abs(w_with_cable - gathered) < 1e-6 and w_honey_only > 1.4 * gathered,
      f"flat {flat:.0f}, gathered {gathered:.0f}; honeycomb rows only stretch to {w_honey_only:.1f} ({w_honey_only / gathered:.1f}x gathered); with cable at top and bottom {w_with_cable:.1f}")

# 2. a honeycomb row ties half the pleat gaps, so the panel opens to (1 - tied share) of the flat width
def tie_plan(every):
    out = []
    for r in range(NSR):
        y = r * ROWSP
        for p in range(NP):
            if p % every == 0: out.append((y * NX + p * DOT, y * NX + (p + 1) * DOT, 0.0))
    return out
pred = {e: (1 - 1 / e) * flat for e in (2, 3, 4)}
got = {e: max_width(tie_plan(e)) for e in (2, 3, 4)}
check(2, "each stitched row can open only as far as its untied pleats allow: tying every 2nd, 3rd or 4th pleat gap leaves 1/2, 2/3, 3/4 of the flat width",
      all(abs(got[e] - pred[e]) < 1e-6 for e in got),
      ", ".join(f"every {e}: {got[e]:.0f} (predicted {pred[e]:.0f})" for e in got) + f" of flat {flat:.0f}")

# 3. tension sampler: slack in each honeycomb stitch adds stretch
slack_w = []
for s in (0.0, 0.5, 1.0):
    st = [(a, b, s) for a, b, L in stitches(["honey0" if r % 2 else "honey1" for r in range(NSR)])]
    slack_w.append(max_width(st))
check(3, "stitch tension matters, which is why smockers test it on a sampler: looser honeycomb stitches give more stretch",
      slack_w[0] < slack_w[1] < slack_w[2], f"stitch slack 0 / 0.5 / 1 link: stretch to {', '.join(f'{w:.1f}' for w in slack_w)}")

# ---------------- 4. the smocked panel itself: position-based relaxation ----------------
rng = np.random.default_rng(2)
gx, gy = np.meshgrid(np.arange(NX), np.arange(NY))
pos = np.zeros((NY, NX, 3))
pos[..., 0] = gx * PITCH / DOT                               # gathered to a third
depth = np.sqrt(np.maximum(A ** 2 - (PITCH / DOT) ** 2, 0))
tri = np.abs((gx % DOT) - DOT / 2)                            # each pleat: two links back, two links forward
pos[..., 2] = (DOT / 2 - tri) * depth + 0.02 * rng.normal(size=(NY, NX))
pos[..., 1] = gy * A
P = pos.reshape(-1, 3)
links = []
for y in range(NY):
    for x in range(NX):
        i = y * NX + x
        if x + 1 < NX: links.append((i, i + 1, A))
        if y + 1 < NY: links.append((i, i + NX, A))
        if x + 1 < NX and y + 1 < NY: links.append((i, i + NX + 1, A * np.sqrt(2) * 0.995)); links.append((i + 1, i + NX, A * np.sqrt(2) * 0.995))
links = np.array(links); st_all = np.array(stitches(honey_rows))
cons = np.vstack([links, st_all])
I = cons[:, 0].astype(int); J = cons[:, 1].astype(int); L0 = cons[:, 2]
is_st = np.r_[np.zeros(len(links), bool), np.ones(len(st_all), bool)]
deg = np.bincount(np.r_[I, J], minlength=len(P)).astype(float)
for it in range(8000):                                       # Jacobi position-based dynamics, averaged per node
    d = P[J] - P[I]; ln = np.linalg.norm(d, axis=1) + 1e-9
    corr = (ln - L0) / ln * 0.5
    delta = d * (corr * np.where(is_st, 2.0, 1.0))[:, None]
    acc = np.zeros_like(P); np.add.at(acc, I, delta); np.add.at(acc, J, -delta)
    P += 1.5 * acc / deg[:, None]
pos = P.reshape(NY, NX, 3)
d = P[J] - P[I]; ln = np.linalg.norm(d, axis=1)
st_err = float(np.abs(ln[is_st] - L0[is_st]).max()); fab_err = float(np.abs(ln[~is_st][: len(links)] / L0[~is_st][: len(links)] - 1).max())
ax_links = np.array([(i, j) for i, j, L in links if abs(L - A) < 1e-9]).astype(int)
ax_err = float(np.abs(np.linalg.norm(P[ax_links[:, 1]] - P[ax_links[:, 0]], axis=1) / A - 1).max())
ax_all = np.abs(np.linalg.norm(P[ax_links[:, 1]] - P[ax_links[:, 0]], axis=1) / A - 1)
check(4, "relaxed, every stitch holds and the cloth is hardly stretched: the shape comes from folding, with a little give only where stitches pull",
      st_err < 0.06 and ax_err < 0.08 and np.median(ax_all) < 0.01,
      f"worst stitch error {st_err:.3f} links; warp and weft link strain median {np.median(ax_all):.2%}, worst {ax_err:.1%}")
w_top = float(pos[0, -1, 0] - pos[0, 0, 0]); w_mid = float(np.ptp(pos[NY // 2, :, 0]))
check(5, "at rest the panel is about a third of the flat fabric, so you cut three times the finished width",
      abs(w_top / flat - 1 / 3) < 0.03, f"width at the cable rows {w_top:.1f} of {flat:.0f} ({w_top / flat:.2f}); mid-panel {w_mid:.1f} ({w_mid / flat:.2f})")

# 6. honeycomb cells: on each stitch row the pleat gaps alternate shut/open, the pattern shifts by one pleat on the next row,
# and halfway between rows the gaps even out, which is the diamond (honeycomb) cell
tied, opened, mid_ratio, flips = [], [], [], 0
for r in range(1, NSR - 1):
    xs_ = pos[r * ROWSP, ::DOT, 0]; g = np.diff(xs_)
    kind = honey_rows[r]; shut = (np.arange(NP) % 2 == 0) if kind == "honey0" else (np.arange(NP) % 2 == 1)
    tied += list(g[shut]); opened += list(g[~shut])
    if r < NSR - 2:
        gm = np.diff(pos[r * ROWSP + ROWSP // 2, ::DOT, 0]); mid_ratio.append(float(np.median(gm[shut]) / np.median(gm[~shut])))
tied, opened = np.array(tied), np.array(opened)
check(6, "honeycomb stitches turn straight pleats into cells: on each stitch row alternate gaps close, the next row closes the others, and halfway between rows the gaps even out",
      np.abs(tied).max() < 0.1 * opened.mean() and 0.4 < np.mean(mid_ratio) < 2.5,
      f"on stitch rows, tied gaps {np.abs(tied).max():.2f} at most vs open gaps {opened.mean():.2f} on average; halfway between rows the two gaps compare {np.mean(mid_ratio):.2f} to 1")

# ---------------- render ----------------
S = 9                                                        # px per gathered unit
W_img = int((pos[..., 0].max() - pos[..., 0].min()) * S * 1.0) + 40
H_img = int(pos[..., 1].max() * S * 1.0) + 40
img = np.ones((H_img, W_img, 3)) * np.array([0.93, 0.91, 0.87])
quads = []
for y in range(NY - 1):
    for x in range(NX - 1):
        q = [pos[y, x], pos[y, x + 1], pos[y + 1, x + 1], pos[y + 1, x]]
        n = np.cross(q[1] - q[0], q[3] - q[0]); n /= np.linalg.norm(n) + 1e-9
        if n[2] < 0: n = -n
        quads.append((np.mean([p[2] for p in q]), q, n))
quads.sort(key=lambda t: t[0])
Ld = np.array([-0.5, -0.4, 0.77]); Ld /= np.linalg.norm(Ld)
base = np.array([0.55, 0.70, 0.86])
x0 = pos[..., 0].min()
for zc, q, n in quads:
    pts = np.array([[(p[0] - x0) * S + 20, p[1] * S + 20 - p[2] * S * 0.35] for p in q], np.int32)
    sh = 0.35 + 0.65 * max(0.0, float(n @ Ld))
    cv2.fillConvexPoly(img, pts, tuple(float(v) for v in base * sh), cv2.LINE_AA)
for a, b, L in st_all:
    p = P[int(a)]; c = (int((p[0] - x0) * S + 20), int(p[1] * S + 20 - p[2] * S * 0.35))
    cv2.circle(img, c, 3, (0.75, 0.15, 0.25) if L == 0 else (0.15, 0.25, 0.55), -1, cv2.LINE_AA)
img = np.clip(img, 0, 1)

fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor="#eeebe5")
ax = fig.add_axes([0.01, 0.06, 0.48, 0.88]); ax.imshow(img); ax.set_title("smocked panel: cable rows top and bottom (blue), honeycomb between (red)", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.55, 0.58, 0.18, 0.34])
dots = np.zeros((NY, NX)); dots[::ROWSP, ::DOT] = 1
ax.imshow(dots, cmap="Greys", interpolation="nearest")
for a, b, L in st_all:
    ya, xa = divmod(int(a), NX); yb, xb = divmod(int(b), NX)
    ax.plot([xa, xb], [ya, yb], color="#b02040" if L == 0 else "#203a80", lw=1.2)
ax.set_title("stitch plan on the dot grid (flat fabric)", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.79, 0.58, 0.18, 0.34]); ax.bar(["gathered", "honeycomb\n+cable", "honeycomb\nonly", "flat"], [gathered, w_with_cable, w_honey_only, flat], color=["#888", "#203a80", "#b02040", "#ccc"])
ax.set_ylabel("width (links)", fontsize=7); ax.tick_params(labelsize=6); ax.set_title("how far it stretches", fontsize=8)
ax = fig.add_axes([0.56, 0.10, 0.18, 0.32]); ks = list(got); ax.bar([f"1/{e}" for e in ks], [got[e] for e in ks], color="#b02040"); ax.plot([f"1/{e}" for e in ks], [pred[e] for e in ks], "k_", ms=20)
ax.axhline(flat, color="k", ls=":", lw=0.8); ax.set_xlabel("share of pleat gaps tied in each row", fontsize=7); ax.set_ylabel("max width", fontsize=7); ax.tick_params(labelsize=6); ax.set_title("stretch vs stitches", fontsize=8)
ax = fig.add_axes([0.80, 0.10, 0.17, 0.32]); ax.imshow(pos[..., 2], cmap="bone", aspect="auto"); ax.set_title("fold depth (flat coordinates)", fontsize=8); ax.axis("off")
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
check(7, "render is not blank", float(pix.std()) > 15, f"pixel std {pix.std():.1f}")
el = time.time() - T0
check(8, "runs in reasonable time", el < 300, f"{el:.0f} s")
print(f"{NCHECK - len(FAILS)}/{NCHECK} checks passed")
sys.exit(1 if FAILS else 0)
