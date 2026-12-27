"""Drypoint: a needle scratch throws up a burr; the burr holds ink, prints a soft dense line and wears off.

Source read: Wikipedia, Drypoint. Everything numeric below (burr share, wiper and paper radii, wear per
impression, ink-to-tone law) is our own model, not a measured property of copper or ink.

Cross-section model (micrometres, 1-D across a line):
  metal   narrow V scratch whose depth follows the hand pressure weakly, with a curled lip of metal (the
          burr) beside it, its height 1.4 x depth x cos(needle angle): an upright needle leaves almost none.
  wiping  the tarlatan pad rides on the burr tips and cannot reach what lies under a parabola of radius
          R_WIPE, so ink stays in the grey closing of the metal: in the groove and in a tent around the burr.
  print   damp paper is softer than the pad (radius R_PAPER); where the inked surface comes within a
          compression allowance of the paper, the paper pulls ink up to a depth that grows with pressure.
  wear    each impression crushes a fixed height off every burr (scaled by press pressure); steel-facing
          hardens the plate (our factor 20).
Untested: the source's feathery line with a white centre (burr on both sides) and the effect of wiping
along versus across a line; our pad-and-paper model prints a two-sided burr as one dark band.
Run: python drypoint.py --out drypoint.png
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="drypoint.png"); args = ap.parse_args()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)

DX = 2.0
X = np.arange(-600, 600 + DX, DX)
R_WIPE = 300.0           # tarlatan pad radius (ours)
R_PAPER = 150.0          # damp paper radius (ours)
TAKE = 0.8               # share of the reachable ink that goes to the paper (ours)
PULL = 5.0               # micrometres of ink column the paper can pull at press pressure 1 (ours)
WEAR = 0.4               # micrometres of burr height crushed per impression at press pressure 1 (fitted, check 5)

D2 = (X[:, None] - X[None, :]) ** 2
def closing(s, R):
    """Grey closing by a parabolic tip of radius R: what a tool coming from above cannot get under."""
    g = D2 / (2 * R)
    dil = (s[None, :] - g).max(1)
    return (dil[None, :] + g).min(1)

def cut(depth_max=15.0, hand=1.0, angle=35.0, sides="one", etched=False):
    """Plate cross-section; returns metal height and a dict describing the burr(s)."""
    if etched:                                   # acid-bitten groove: U shape, no burr
        w, d = 50.0, 30.0
        m = -d * np.clip(1 - (np.abs(X) / w) ** 4, 0, 1)
        return m, []
    depth = depth_max * hand ** 0.3
    w = depth * 0.4                              # fine needle: a narrow, shallow scratch
    m = -depth * np.clip(1 - np.abs(X) / w, 0, None)
    h = 1.4 * depth * np.cos(np.radians(angle))  # curled lip of metal; upright needle -> almost none (ours)
    sgns = [1] if sides == "one" else [1, -1]
    burrs = [dict(side=s, x0=w, h=h / np.sqrt(len(sgns)), base=max(h / np.sqrt(len(sgns)), 1e-6)) for s in sgns]
    return m, burrs

def burr_surface(m, burrs):
    out = m.copy()
    for b in burrs:
        if b["h"] <= 0: continue
        u = (b["side"] * X - b["x0"]) / b["base"]       # 0..1 across the ridge, outward
        on = (u >= 0) & (u <= 1)
        ridge = b["h"] * np.clip(np.where(u < 0.3, u / 0.3, (1 - u) / 0.7), 0, None)
        out = np.where(on, np.maximum(out, ridge), out)
    return out

def ink_after_wipe(metal):
    return np.maximum(closing(metal, R_WIPE) - metal, 0)

def print_line(metal, ink, press=1.0):
    surf = metal + ink
    paper = closing(surf, R_PAPER)
    contact = surf >= paper - 2.0 * press
    moved = TAKE * np.minimum(ink, PULL * press) * contact
    moved = np.convolve(moved, np.exp(-0.5 * (np.arange(-6, 7) * DX / 4.0) ** 2) / np.exp(-0.5 * (np.arange(-6, 7) * DX / 4.0) ** 2).sum(), "same")
    return 1 - np.exp(-moved / 3.0), moved

def line_weight(tone):             # integrated darkness across the line, in micrometres of black
    return float(tone.sum() * DX)

def profile(depth_max=15.0, hand=1.0, angle=35.0, sides="one", press=1.0, etched=False, wear=0.0):
    m, burrs = cut(depth_max, hand, angle, sides, etched)
    for b in burrs: b["h"] = max(b["h"] - wear, 0.0); b["base"] = max(b["base"], 1e-6)
    metal = burr_surface(m, burrs)
    ink = ink_after_wipe(metal)
    tone, moved = print_line(metal, ink, press)
    return metal, ink, tone

lw = lambda **k: line_weight(profile(**k)[2])

# ---------- 1: needle angle sets the line weight much more than hand pressure ----------
ang = {a: line_weight(profile(angle=a)[2]) for a in (20, 35, 50, 65, 85)}
hp = {h: line_weight(profile(hand=h)[2]) for h in (0.5, 1.0, 2.0)}
ra = max(ang.values()) / min(ang.values()); rh = max(hp.values()) / min(hp.values())
check(1, "the printed line weight follows the needle angle far more than the hand pressure",
      ra > 2.5 and rh < 1.5 and ang[20] > ang[50] > ang[85],
      f"angle 20..85 deg: {', '.join(f'{v:.0f}' for v in ang.values())} um (x{ra:.1f}); hand 0.5..2: {', '.join(f'{v:.0f}' for v in hp.values())} um (x{rh:.2f})")

# ---------- 2: the burr is what prints: burred line vs the bare scratch ----------
mb, ib, tb = profile(angle=30)
mn, inn, tn = profile(angle=88)
wid = lambda t: float((t > 0.5).sum() * DX)
check(2, "a line with burr prints darker and wider than the same scratch made with an upright needle (almost no burr)",
      line_weight(tb) > 2.5 * line_weight(tn) and wid(tb) > wid(tn),
      f"weight {line_weight(tb):.0f} vs {line_weight(tn):.0f} um, width over half-black {wid(tb):.0f} vs {wid(tn):.0f} um, ink held {ib.sum()*DX:.0f} vs {inn.sum()*DX:.0f} um^2")

# ---------- 3: the burr holds the ink, mostly outside the groove ----------
mh, ih, th = profile(angle=20)
gw = 15.0 * 0.4
outside = float(ih[np.abs(X) > gw].sum() / ih.sum())
check(3, "wiping leaves far more ink around a big burr than around a small one, and most of it lies outside the scratch",
      ih.sum() > 4 * inn.sum() and outside > 0.5,
      f"ink held: needle at 20 deg {ih.sum()*DX:.0f} um^2, upright {inn.sum()*DX:.0f} um^2; share outside the groove {outside:.2f}")

# ---------- 4: the paper takes only the top of the ink; pressure adds little once it reaches the burr ----------
pl = {p: lw(angle=30, press=p) for p in (0.3, 0.6, 1.0, 2.0, 4.0)}
check(4, "line weight rises with press pressure and then levels off",
      pl[0.3] < pl[1.0] and pl[4.0] < 1.3 * pl[1.0],
      "pressure 0.3..4: " + ", ".join(f"{v:.0f}" for v in pl.values()) + " um")

# ---------- 5: the burr wears: about 10 to 20 good impressions ----------
def life(angle, depth, wear_step, press=1.0, keep=0.8, nmax=400):
    w0 = lw(angle=angle, depth_max=depth, press=press)
    for n in range(1, nmax + 1):
        if lw(angle=angle, depth_max=depth, press=press, wear=wear_step * press * (n - 1)) < keep * w0:
            return n - 1
    return nmax
heavy = life(25, 18, WEAR); light = life(45, 7, WEAR)
check(5, "a heavy burred line keeps 80% of its weight for 10 to 20 impressions (wear rate fitted); a light line goes sooner",
      10 <= heavy <= 20 and light < heavy,
      f"heavy line {heavy} impressions, light line {light}")

# ---------- 6: press pressure and steel-facing change edition size ----------
hard = life(25, 18, WEAR, press=2.0)
steel = life(25, 18, WEAR / 20)
check(6, "pressing harder wears the burr sooner; a steel-faced plate (our hardness factor 20) lasts far longer",
      hard < heavy and steel > 5 * heavy,
      f"good impressions: pressure 1 -> {heavy}, pressure 2 -> {hard}, steel-faced -> {steel}")

# ---------- picture: drypoint hatching with a few etched lines (Rembrandt mixed both) ----------
PX = 15.0                                         # micrometres per pixel
H, W = 420, 560
prof_cache = {}
def prof(angle, depth, sides, etched, wear):
    key = (angle, depth, sides, etched, round(wear, 2))
    if key not in prof_cache:
        m, burrs = cut(depth, 1.0, angle, sides, etched)
        for b in burrs: b["h"] = max(b["h"] - wear, 0.0)
        metal = burr_surface(m, burrs); ink = ink_after_wipe(metal)
        _, moved = print_line(metal, ink, 1.0)
        prof_cache[key] = moved
    return prof_cache[key]

rng = np.random.default_rng(3)
strokes = []
def add(pts, angle=30, depth=40, sides="one", etched=False):
    strokes.append((np.array(pts, float), angle, depth, sides, etched))
# etched outlines: horizon and tree trunk
xs = np.linspace(10, W - 10, 40)
add(np.c_[xs, 300 + 18 * np.sin(xs / 90)], etched=True)
add([(300, 300), (296, 220), (305, 150)], etched=True); add([(318, 300), (314, 220), (318, 150)], etched=True)
# drypoint: foliage scribbles (heavy burr), sky hatching (light), ground hatching
for k in range(120):
    cx, cy = 310 + rng.normal(0, 55), 130 + rng.normal(0, 38)
    a = rng.uniform(0, np.pi); L = rng.uniform(10, 26)
    add([(cx - L * np.cos(a), cy - L * np.sin(a)), (cx, cy + rng.normal(0, 4)), (cx + L * np.cos(a), cy + L * np.sin(a))],
        angle=rng.uniform(18, 35), depth=rng.uniform(13, 20), sides="both" if k % 4 == 0 else "one")
for y in range(20, 120, 9):
    add([(20, y), (200 - y, y + 6)], angle=60, depth=7)
for k in range(40):
    x0 = 20 + 13 * k; add([(x0, 318 + 4 * np.sin(k)), (x0 + 40, 400)], angle=28, depth=16)
    if k % 2: add([(x0 + 40, 322), (x0, 405)], angle=40, depth=12)

def render(wear, h=H, w=W, only=None):
    acc = np.zeros((h, w))
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    for pts, angle, depth, sides, etched in strokes:
        if only is not None and etched != only: continue
        mv = prof(angle, depth, sides, etched, wear)
        R = int(600 / PX) + 1
        x0, y0 = int(max(pts[:, 0].min() - R, 0)), int(max(pts[:, 1].min() - R, 0))
        x1, y1 = int(min(pts[:, 0].max() + R, w)), int(min(pts[:, 1].max() + R, h))
        if x1 <= x0 or y1 <= y0: continue
        px, py = xx[y0:y1, x0:x1], yy[y0:y1, x0:x1]
        best = np.full(px.shape, np.inf); sgn = np.ones(px.shape)
        for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
            vx, vy = bx - ax, by - ay; L2 = vx * vx + vy * vy + 1e-9
            t = np.clip(((px - ax) * vx + (py - ay) * vy) / L2, 0, 1)
            dx, dy = px - (ax + t * vx), py - (ay + t * vy)
            d = np.hypot(dx, dy); cr = np.sign(vx * dy - vy * dx + 1e-12)
            upd = d < best; best = np.where(upd, d, best); sgn = np.where(upd, cr, sgn)
        sd = sgn * best * PX
        acc[y0:y1, x0:x1] += np.interp(sd, X, mv, left=0, right=0)      # overlapping strokes add ink
    return 1 - np.exp(-acc / 3.0)

img1 = render(0.0)
img30 = render(WEAR * 29)
etched_mask = np.zeros((H, W), np.uint8)
cv2.polylines(etched_mask, [np.c_[xs, 300 + 18 * np.sin(xs / 90)].astype(np.int32)], False, 1, 3)
dry_only = render(0.0, only=False)
etched_mask[dry_only > 0.02] = 0                 # keep etched pixels no drypoint ink reaches
dry_mask = (img1 > 0.3) & (etched_mask == 0)
e1, e30 = float(img1[etched_mask > 0].mean()), float(img30[etched_mask > 0].mean())
d1_, d30 = float(img1[dry_mask].mean()), float(img30[dry_mask].mean())
check(7, "after 30 impressions the drypoint hatching has faded while the etched lines on the same plate print as before",
      d30 < 0.6 * d1_ and abs(e30 - e1) < 0.02,
      f"drypoint strokes {d1_:.2f} -> {d30:.2f}; etched horizon {e1:.2f} -> {e30:.2f}")

# ---------- 8: hatching density sets the tone ----------
def patch(gap):
    global strokes
    keep = strokes; strokes = []
    for y in range(10, 110, gap): add([(10, y), (110, y + 8)], angle=30, depth=15)
    img = render(0.0, h=120, w=120)[20:100, 20:100]; strokes = keep
    return float(img.mean())
tones = {g: patch(g) for g in (30, 20, 13, 8)}
vals = list(tones.values())
check(8, "closer hatching prints a darker tone, step by step",
      all(a < b for a, b in zip(vals, vals[1:])) and vals[-1] > 2 * vals[0],
      ", ".join(f"spacing {g*PX:.0f} um: {v:.2f}" for g, v in tones.items()))

# ---------- render ----------
fig = plt.figure(figsize=(12.8, 7.2), dpi=100); fig.patch.set_facecolor("#efe9dc")
ax = fig.add_axes([0.01, 0.30, 0.32, 0.64]); ax.imshow(1 - img1, cmap="gray", vmin=0, vmax=1); ax.set_title("1st impression", fontsize=9); ax.axis("off")
ax = fig.add_axes([0.34, 0.30, 0.32, 0.64]); ax.imshow(1 - img30, cmap="gray", vmin=0, vmax=1); ax.set_title("30th impression: burr worn, etched lines remain", fontsize=9); ax.axis("off")
ax = fig.add_axes([0.70, 0.62, 0.28, 0.30])
for (m, i, t, lab, col) in [(mh, ih, th, "needle at 20 deg", "C3"), (mb, ib, tb, "needle at 30 deg", "C0"), (mn, inn, tn, "upright needle", "C2")]:
    ax.plot(X, m, color=col, lw=1, label=lab); ax.fill_between(X, m, m + i, color=col, alpha=0.3)
ax.set_xlim(-200, 200); ax.set_title("plate section, ink after wiping (um)", fontsize=8); ax.legend(fontsize=6); ax.tick_params(labelsize=6)
ax = fig.add_axes([0.70, 0.30, 0.28, 0.24])
for (t, lab, col) in [(th, "20 deg", "C3"), (tb, "30 deg", "C0"), (tn, "upright", "C2")]:
    ax.plot(X, t, color=col, label=lab)
ax.set_xlim(-200, 200); ax.set_title("printed tone across the line", fontsize=8); ax.legend(fontsize=6); ax.tick_params(labelsize=6)
ax = fig.add_axes([0.05, 0.06, 0.40, 0.18])
ns = np.arange(0, 60, 2)
w0 = lw(angle=25, depth_max=18)
ax.plot(ns + 1, [lw(angle=25, depth_max=18, wear=WEAR * n) / w0 for n in ns], label="copper")
ax.plot(ns + 1, [lw(angle=25, depth_max=18, wear=WEAR / 20 * n) / w0 for n in ns], label="steel-faced")
ax.axhline(0.8, color="k", lw=0.5, ls=":"); ax.set_xlabel("impression", fontsize=7); ax.set_ylabel("line weight", fontsize=7); ax.legend(fontsize=6); ax.tick_params(labelsize=6)
ax = fig.add_axes([0.55, 0.06, 0.40, 0.18])
angs = list(ang.keys()); ax.bar([str(a) for a in angs], [ang[a] for a in angs], color="#555")
ax.set_xlabel("needle angle to the plate (deg)", fontsize=7); ax.set_ylabel("line weight (um)", fontsize=7); ax.tick_params(labelsize=6)
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
check(9, "render is not blank", float(pix.std()) > 15, f"pixel std {pix.std():.1f}")
el_ = time.time() - T0
check(10, "runs in reasonable time", el_ < 300, f"{el_:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
