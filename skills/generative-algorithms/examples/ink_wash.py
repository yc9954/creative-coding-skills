"""Ink wash (shuimohua / sumukhwa / suibokuga) brushwork: graded loading, flying white, bleeding on unsized paper.

Sources read: Wikipedia, Ink wash painting (ink ground on an inkstone; tone from ink density and how much the
brush carries; a single stroke can run from deep black to silvery grey; absorbent unsized Xuan paper or washi
shows every stroke and resists a smooth wash; washes worked wet-on-wet; strokes cannot be corrected; wolf-hair
and large wool brushes); Asian Art Museum education sheet, Inking Techniques (dip the tip of a moist brush so
the ink lightens away from the tip; flying white, fei bai, from fast strokes with little moisture; side-ink:
light wash loaded, then the brush's side dipped in darker ink and held obliquely).

Our model: the brush is K bristles across a contact width that grows with pressure; each bristle carries water
and an ink concentration set by the loading (tip dark). Paper is a fibre texture; a bristle touches a fibre
crest only where the texture beats a skim threshold that rises with speed and falls with the bristle's
moisture, so fast dry strokes skip (flying white). Deposits drain the bristles. Wet pigment then spreads on
unsized paper in proportion to the water left (much less on sized silk). All constants are ours.
Run: python ink_wash.py --out ink_wash.png
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="ink_wash.png"); args = ap.parse_args()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)

def paper_texture(h, w, seed=0):
    r = np.random.default_rng(seed)
    t = cv2.GaussianBlur(r.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 1.2)
    f = cv2.GaussianBlur(r.normal(0, 1, (h, w)).astype(np.float32), (0, 0), sigmaX=6, sigmaY=0.8)   # long fibres
    t = 0.4 * t / t.std() + 1.0 * f / f.std()
    return (t - t.min()) / (t.max() - t.min())

class Sheet:
    def __init__(self, h, w, sized=False, seed=0):
        self.P = np.zeros((h, w), np.float32); self.Wt = np.zeros((h, w), np.float32)
        self.tex = paper_texture(h, w, seed); self.sized = sized
    def stroke(self, path, width=14.0, pressure=None, speed=1.0, water=1.0, load="tip", K=None, seed=1, drain=0.003):
        r = np.random.default_rng(seed)
        K = int(4 * width) if K is None else K
        path = np.asarray(path, float); n = len(path)
        pressure = np.ones(n) if pressure is None else np.asarray(pressure, float)
        u = np.gradient(path, axis=0); u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-9
        nrm = np.c_[-u[:, 1], u[:, 0]]
        pos = np.linspace(-0.5, 0.5, K) + r.normal(0, 0.006, K)
        if load == "tip":                     # tip in the middle of an upright brush, lighter towards the heel
            conc = 1.0 - 0.75 * (2 * np.abs(pos)) ** 1.5
        elif load == "side":                  # light wash, the side dipped in dark ink: dark on one edge
            conc = 0.25 + 0.75 * (pos + 0.5) ** 2
        else:
            conc = np.full(K, float(load))
        wk = np.full(K, water) * (0.85 + 0.3 * r.random(K))
        h, w = self.P.shape
        for i in range(n):
            wd = width * (0.4 + 0.6 * pressure[i])
            xs = path[i, 0] + nrm[i, 0] * pos * wd; ys = path[i, 1] + nrm[i, 1] * pos * wd
            ix, iy = np.round(xs).astype(int), np.round(ys).astype(int)
            ok = (ix >= 1) & (ix < w - 1) & (iy >= 1) & (iy < h - 1)
            tex = np.where(ok, self.tex[np.clip(iy, 0, h - 1), np.clip(ix, 0, w - 1)], 0)
            skim = np.clip(0.25 + 0.45 * speed - 0.55 * np.minimum(wk, 1.2), 0, 1)
            touch = ok & (tex > skim) & (wk > 0.02)
            dep = drain * wk * touch * pressure[i] / max(speed, 0.2)
            dep = np.minimum(dep, wk)
            x0f, y0f = np.floor(xs[touch]), np.floor(ys[touch]); fx, fy = xs[touch] - x0f, ys[touch] - y0f
            x0i, y0i = x0f.astype(int), y0f.astype(int)
            for dx, dy, wgt in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):   # bilinear splat
                yy_, xx_ = np.clip(y0i + dy, 0, h - 1), np.clip(x0i + dx, 0, w - 1)
                np.add.at(self.Wt, (yy_, xx_), dep[touch] * wgt)
                np.add.at(self.P, (yy_, xx_), (dep * conc)[touch] * wgt)
            wk = wk - dep
        return wk
    def dry(self):
        """wet pigment spreads in proportion to the water at each spot (much less on sized silk)"""
        reach = 0.15 if self.sized else 1.0
        m = np.clip(cv2.GaussianBlur(self.Wt, (0, 0), 2) * 150 * reach, 0, 1)
        P = self.P * (1 - m) + cv2.GaussianBlur(self.P, (0, 0), 1 + 5 * float(m.max())) * m
        self.ink = 1 - np.exp(-P * 220)
        return self.ink
def line(p0, p1, n=320):
    t = np.linspace(0, 1, n)[:, None]; return np.asarray(p0, float) * (1 - t) + np.asarray(p1, float) * t

H, W = 80, 400
# ---------- 1: loading sets the tone across the stroke ----------
def across(load):
    s = Sheet(H, W, seed=2); s.stroke(line((20, 40), (380, 40)), width=30, load=load, water=1.2, speed=0.5); ink = s.dry()
    prof = ink[22:59, 60:200].mean(1); return prof
pt, ps = across("tip"), across("side")
c, e1, e2 = pt[len(pt) // 2 - 2:len(pt) // 2 + 3].mean(), pt[3:7].mean(), pt[-7:-3].mean()
s1, s2 = ps[3:9].mean(), ps[-9:-3].mean()
check(1, "a tip-loaded upright brush is darkest down the middle of the stroke; a side-loaded oblique brush is dark along one edge",
      c > max(e1, e2) + 0.1 and abs(s2 - s1) > 0.2,
      f"tip load: centre {c:.2f}, edges {e1:.2f}/{e2:.2f}; side load: edges {min(s1,s2):.2f} vs {max(s1,s2):.2f}")

# ---------- 2: one stroke from deep black to silvery grey ----------
s = Sheet(H, W, seed=3); s.stroke(line((10, 40), (390, 40)), width=22, load=1.0, water=1.0, speed=0.4, drain=0.004); ink = s.dry()
start, end = float(ink[30:51, 20:50].mean()), float(ink[30:51, 340:370].mean())
check(2, "as the bristles drain, a single stroke fades from near black to silvery grey",
      start > 0.6 and end < 0.5 * start, f"tone near the start {start:.2f}, near the end {end:.2f}")

# ---------- 3 and 4: flying white ----------
def white_share(speed, water, seed=4):
    s = Sheet(H, W, seed=seed); s.stroke(line((10, 40), (390, 40)), width=26, load=1.0, water=water, speed=speed, drain=0.012 if water < 1 else 0.003); ink = s.dry()
    band = ink[30:51, 30:370]
    return float((band < 0.15).mean()), band, ink
w_wet_slow, _, ink_wet = white_share(0.4, 1.2); w_dry_fast, band_df, ink_dry = white_share(1.2, 0.8)
check(3, "flying white: a fast stroke with little moisture skips over the paper's fibres, a slow wet one does not",
      w_dry_fast > 0.3 and w_wet_slow < 0.08, f"white share inside the stroke: slow and wet {w_wet_slow:.2f}, fast and dry {w_dry_fast:.2f}")
first, last = float((band_df[:, :80] < 0.15).mean()), float((band_df[:, -80:] < 0.15).mean())
check(4, "the white streaks open up along the stroke as the brush runs dry",
      last > first + 0.1, f"white share in the first fifth {first:.2f}, last fifth {last:.2f}")

# ---------- 5: streaks run along the stroke ----------
wb = (band_df[:, -120:] < 0.15).astype(float)
b = wb - wb.mean(0, keepdims=True)                                      # remove the slow change along the stroke
def ac(a, axis, lag):
    return float((a * np.roll(a, lag, axis=axis)).mean() / (a * a).mean())
along, acr = ac(b, 1, 6), ac(b, 0, 2)
check(5, "flying-white streaks are long in the stroke direction and narrow across it",
      along > acr + 0.1, f"correlation 6 px along {along:.2f} vs 2 px across {acr:.2f}")

# ---------- 6: bleeding on unsized paper vs silk ----------
def edge_width(sized, water):
    s = Sheet(H, W, sized=sized, seed=5); s.stroke(line((20, 40), (380, 40)), width=20, load=0.9, water=water, speed=0.4); ink = s.dry()
    prof = ink[:, 100:300].mean(1); p = prof / prof.max()
    top = np.argmax(p > 0.1); top90 = np.argmax(p > 0.9)
    return int(top90 - top), prof
ew_paper, prof_paper = edge_width(False, 1.3); ew_silk, prof_silk = edge_width(True, 1.3); ew_dry, _ = edge_width(False, 0.5)
check(6, "a wet stroke on unsized paper spreads into a soft edge; the same stroke on sized silk, or a drier one, keeps a sharper edge",
      ew_paper > ew_silk and ew_paper > ew_dry, f"10-90% edge: wet on paper {ew_paper} px, wet on silk {ew_silk} px, drier on paper {ew_dry} px")

# ---------- 7: wet-on-wet ----------
def boundary(wet_on_wet):
    s = Sheet(H, W, seed=6)
    for y in range(8, 72, 6): s.stroke(line((20, y), (200, y)), width=10, load=0.25, water=1.4, speed=0.3, seed=y)
    if not wet_on_wet:
        s.Wt[:] = 0                                                       # the first layer has dried: its pigment no longer moves
        first = s.P.copy(); s.P[:] = 0
    for y in range(8, 72, 6): s.stroke(line((200, y), (380, y)), width=10, load=1.0, water=1.4, speed=0.3, seed=100 + y)
    if not wet_on_wet:
        s.dry(); s.P = s.P * 0 + first; ink2 = s.ink
        s.ink = 1 - (1 - ink2) * np.exp(-first * 220)
        ink = s.ink; prof = ink[20:60, 160:240].mean(0)
        lo, hi = prof[16:24].mean(), prof[-12:].mean(); p = (prof - lo) / (hi - lo + 1e-9)
        return int(((p[24:60] > 0.1) & (p[24:60] < 0.9)).sum()), ink        # columns in transition around the join
    ink = s.dry(); prof = ink[20:60, 160:240].mean(0)              # 40 px each side of the join at x = 200
    lo, hi = prof[16:24].mean(), prof[-12:].mean(); p = (prof - lo) / (hi - lo + 1e-9)
    return int(((p[24:60] > 0.1) & (p[24:60] < 0.9)).sum()), ink        # columns in transition around the join
bw, ink_ww = boundary(True); bd, ink_wd = boundary(False)
check(7, "dark ink laid into a still-wet light wash merges across the join; on a dried wash the join stays sharp",
      bw > bd + 1, f"columns between 10% and 90% across the join: wet-on-wet {bw} px, onto a dry wash {bd} px")

# ---------- 8: pressure splays the brush ----------
def width_at(p):
    s = Sheet(H, W, seed=7); s.stroke(line((20, 40), (380, 40)), width=30, load=1.0, water=1.2, speed=0.4, pressure=np.full(320, p)); ink = s.dry()
    return int((ink[:, 100:300].mean(1) > 0.2).sum())
wl, wh = width_at(0.3), width_at(1.0)
check(8, "pressing harder splays the bristles into a wider stroke", wh > 1.4 * wl, f"stroke width {wl} px light vs {wh} px pressed")

# ---------- picture: bamboo-like study ----------
Hp, Wp = 420, 620
pic = Sheet(Hp, Wp, seed=11)
rng = np.random.default_rng(12)
for k, (x0, top) in enumerate(((150, 30), (240, 60), (330, 20))):
    segs = np.linspace(400, top, 6)
    for a, b_ in zip(segs[:-1], segs[1:]):
        pth = line((x0 + 3 * np.sin(a / 40), a - 4), (x0 + 3 * np.sin(b_ / 40), b_ + 4), 120)
        pic.stroke(pth, width=22 - 4 * k, load="side", water=0.9, speed=0.7, drain=0.008, seed=k * 10 + int(a))
for k in range(16):                                               # leaves: pressed in the middle, lifted at both ends
    x0, y0 = 160 + rng.uniform(0, 240), 40 + rng.uniform(0, 200)
    ang = rng.uniform(-0.9, 0.9) + (np.pi if rng.random() < 0.5 else 0)
    L = rng.uniform(70, 110)
    t = np.linspace(0, 1, 140)
    pth = np.c_[x0 + np.cos(ang) * L * t, y0 + np.sin(ang) * L * t + 12 * t ** 2]
    pic.stroke(pth, width=16, load="tip", water=1.0, speed=1.0, pressure=np.sin(np.pi * t) ** 1.5, drain=0.006, seed=200 + k)
pic.stroke(line((380, 380), (600, 300), 260), width=34, load=0.35, water=0.5, speed=1.5, drain=0.004, seed=400)   # dry ground stroke
pink = pic.dry()

# ---------- render ----------
paper = np.array([0.94, 0.92, 0.86]); inkc = np.array([0.06, 0.06, 0.07])
rgbp = lambda ink: paper * (1 - ink[..., None]) + inkc * ink[..., None]
fig = plt.figure(figsize=(12.8, 7.2), dpi=100); fig.patch.set_facecolor("#efe9dc")
ax = fig.add_axes([0.01, 0.25, 0.45, 0.70]); ax.imshow(rgbp(pink)); ax.set_title("bamboo study: side-loaded stems, tip-loaded leaves, a dry flying-white stroke", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.50, 0.80, 0.48, 0.14]); ax.imshow(rgbp(ink_wet)); ax.set_title("slow, wet stroke", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.50, 0.62, 0.48, 0.14]); ax.imshow(rgbp(ink_dry)); ax.set_title("fast, dry stroke: flying white", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.50, 0.44, 0.23, 0.14]); ax.imshow(rgbp(ink_ww)); ax.set_title("wet-on-wet join", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.75, 0.44, 0.23, 0.14]); ax.imshow(rgbp(ink_wd)); ax.set_title("onto a dried wash", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.53, 0.08, 0.20, 0.28])
ax.plot(pt, label="tip-loaded"); ax.plot(ps, label="side-loaded"); ax.set_xlabel("across the stroke (px)", fontsize=7); ax.set_ylabel("tone", fontsize=7); ax.legend(fontsize=6); ax.tick_params(labelsize=6)
ax = fig.add_axes([0.78, 0.08, 0.20, 0.28])
ax.plot(prof_paper, label="unsized paper"); ax.plot(prof_silk, label="sized silk"); ax.set_xlabel("across a wet stroke (px)", fontsize=7); ax.legend(fontsize=6); ax.tick_params(labelsize=6)
ax = fig.add_axes([0.06, 0.05, 0.36, 0.14]); ax.imshow(rgbp(ink), aspect="auto"); ax.set_title("one stroke draining from black to grey", fontsize=7); ax.axis("off")
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
check(9, "render is not blank", float(pix.std()) > 15, f"pixel std {pix.std():.1f}")
el = time.time() - T0
check(10, "runs in reasonable time", el < 300, f"{el:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
