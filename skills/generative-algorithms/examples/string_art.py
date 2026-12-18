#!/usr/bin/env python3
"""Computational string art: approximate a grayscale image with straight threads between pins on a circle.

Model (after Birsak et al. 2018 and Demoussel et al., Bridges 2022; code written here from the papers'
descriptions):
  - p pins evenly on a circle; a thread is a chord between two pins (p(p-1)/2 of them).
  - the canvas is super-sampled: one thread is one sub-pixel wide, and a target pixel is ss x ss
    sub-pixels, so a pixel can show ss*ss + 1 grey levels even though each thread is all-or-nothing.
  - threads are opaque (or alpha-transparent) and overlapping ones saturate: c <- min(1, c + alpha).
    That clamp makes the fit non-linear; a plain least-squares fit asks for negative and >1 threads.
  - greedy: from the pin the thread is on, add the chord that lowers the (optionally weighted) squared
    error the most, and stop when no chord helps. Looking only at chords from the current pin gives one
    unbroken thread, the way most hand-wound pieces are made (Birsak et al. instead pick from all chords
    and join them afterwards with an Euler path).
  - the popular shortcut scores chords by how dark the target is along them and then lightens the target
    there ("darkest line"); it has no stopping rule of its own.

  python3 string_art.py --out string_art.png
  python3 string_art.py --selftest       # 11 checks
"""
import argparse
import math
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


# ---------------------------------------------------------------- geometry


def pins_on_circle(p, size):
    """Pin positions on a circle filling a size x size canvas (sub-pixel coordinates)."""
    c = (size - 1) / 2
    r = c - 0.5
    a = 2 * math.pi * np.arange(p) / p - math.pi / 2
    return np.stack([c + r * np.cos(a), c + r * np.sin(a)], 1)


def raster_line(x0, y0, x1, y1):
    """DDA with one sample per step of the longer axis: same pixel count as Bresenham."""
    x0, y0, x1, y1 = (int(round(v)) for v in (x0, y0, x1, y1))
    n = max(abs(x1 - x0), abs(y1 - y0)) + 1
    t = np.linspace(0, 1, n)
    xs = np.round(x0 + (x1 - x0) * t).astype(int)
    ys = np.round(y0 + (y1 - y0) * t).astype(int)
    return xs, ys


class Board:
    def __init__(self, target, pins, ss, min_skip=None):
        """target: darkness in [0, 1] (1 = black), shape (R, R). Canvas is (R*ss)^2 sub-pixels."""
        self.t = np.asarray(target, float)
        self.R = self.t.shape[0]
        self.ss = ss
        S = self.R * ss
        self.S = S
        self.P = pins_on_circle(pins, S)
        self.p = pins
        skip = max(1, pins // 20) if min_skip is None else min_skip
        self.lines = {}
        for i in range(pins):
            for j in range(i + 1, pins):
                d = min(j - i, pins - (j - i))
                if d < skip:
                    continue
                xs, ys = raster_line(*self.P[i], *self.P[j])
                sub = ys * S + xs
                par = (ys // ss) * self.R + (xs // ss)
                self.lines[(i, j)] = (sub, par)

    def chord(self, i, j):
        return self.lines[(min(i, j), max(i, j))]

    def fan(self, pin):
        """All chords from one pin packed together, so a greedy step is a few vector operations."""
        if not hasattr(self, "_fans"):
            self._fans = {}
        if pin not in self._fans:
            keys = [k for k in self.lines if pin in k]
            subs, cand, gpar, gcand, inv, base = [], [], [], [], [], 0
            for ci, k in enumerate(keys):
                sub, par = self.lines[k]
                u, iv = np.unique(par, return_inverse=True)
                subs.append(sub)
                cand.append(np.full(len(sub), ci))
                inv.append(iv + base)
                gpar.append(u)
                gcand.append(np.full(len(u), ci))
                base += len(u)
            self._fans[pin] = (keys, np.concatenate(subs), np.concatenate(cand), np.concatenate(inv),
                               np.concatenate(gpar), np.concatenate(gcand), base)
        return self._fans[pin]

    def render(self, chosen, alpha=1.0):
        c = np.zeros(self.S * self.S)
        for i, j in chosen:
            sub, _ = self.chord(i, j)
            c[sub] = np.minimum(1.0, c[sub] + alpha)
        return self.down(c)

    def down(self, c):
        R, s = self.R, self.ss
        return c.reshape(R, s, R, s).mean((1, 3))


def rms(a, b, w=None):
    d = (a - b) ** 2
    if w is None:
        return float(np.sqrt(d.mean()))
    return float(np.sqrt((w * d).sum() / w.sum()))


def greedy(board, n_max, alpha=1.0, weight=None, start=0, stop=True):
    """Error-driven greedy, one continuous thread: from the pin the thread is on, add the chord that lowers
    the (weighted) squared error most. Returns the chords in order and the RMS error after each one."""
    R, s2 = board.R, board.ss ** 2
    t = board.t.ravel()
    w = np.ones_like(t) if weight is None else np.asarray(weight, float).ravel()
    c = np.zeros(board.S * board.S)
    dark = np.zeros(R * R)
    chosen, errs = [], []
    cur = start
    for _ in range(n_max):
        keys, sub, cand, inv, gpar, gcand, G = board.fan(cur)
        inc = (np.minimum(1.0, c[sub] + alpha) - c[sub]) / s2
        dd = np.bincount(inv, inc, minlength=G)      # several sub-pixels of a chord share a pixel
        e0 = dark[gpar] - t[gpar]
        gain = np.bincount(gcand, w[gpar] * (e0 ** 2 - (e0 + dd) ** 2), minlength=len(keys))
        bi = int(np.argmax(gain))
        if gain[bi] <= 1e-15:
            break
        best = keys[bi]
        sub, par = board.lines[best]
        inc = (np.minimum(1.0, c[sub] + alpha) - c[sub]) / s2
        c[sub] += inc * s2
        np.add.at(dark, par, inc)
        chosen.append(best)
        errs.append(rms(dark.reshape(R, R), board.t, None if weight is None else w.reshape(R, R)))
        cur = best[0] if best[1] == cur else best[1]
    return chosen, errs


def darkest_line(board, n, alpha=1.0, start=0):
    """The common shortcut: pick the chord from the current pin with the darkest mean residual, then
    lighten the residual along it. Runs for a fixed n (no stopping rule)."""
    res = board.t.ravel().copy()
    s2 = board.ss ** 2
    cur, chosen = start, []
    for _ in range(n):
        keys, sub, cand, inv, gpar, gcand, G = board.fan(cur)
        par_el = (sub // board.S // board.ss) * board.R + (sub % board.S) // board.ss
        score = np.bincount(cand, res[par_el], minlength=len(keys)) / np.bincount(cand, minlength=len(keys))
        if chosen and chosen[-1] in keys:
            score[keys.index(chosen[-1])] = -np.inf
        best = keys[int(np.argmax(score))]
        _, par = board.lines[best]
        np.add.at(res, par, -alpha / s2)
        chosen.append(best)
        cur = best[0] if best[1] == cur else best[1]
    return chosen


# ---------------------------------------------------------------- targets


def face_target(R, bright=False):
    """A synthetic portrait-like map (no photos needed). Values are thread density, so the render shows
    light thread on a dark board: high = face, low = eyes and mouth."""
    S = R * 4
    im = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(im)
    d.ellipse([0.18 * S, 0.05 * S, 0.82 * S, 0.45 * S], fill=110)             # hair
    d.ellipse([0.24 * S, 0.18 * S, 0.76 * S, 0.88 * S], fill=190)             # face
    d.ellipse([0.33 * S, 0.40 * S, 0.45 * S, 0.50 * S], fill=20)              # eyes
    d.ellipse([0.55 * S, 0.40 * S, 0.67 * S, 0.50 * S], fill=20)
    d.arc([0.37 * S, 0.55 * S, 0.63 * S, 0.75 * S], 20, 160, fill=30, width=int(0.03 * S))
    d.polygon([(0.5 * S, 0.47 * S), (0.46 * S, 0.62 * S), (0.54 * S, 0.62 * S)], fill=120)
    im = im.filter(ImageFilter.GaussianBlur(S * 0.01)).resize((R, R), Image.LANCZOS)
    a = np.asarray(im, float) / 255
    yy, xx = np.mgrid[0:R, 0:R]
    outside = (xx - (R - 1) / 2) ** 2 + (yy - (R - 1) / 2) ** 2 > ((R - 1) / 2) ** 2
    a[outside] = 0
    return a * (0.35 if bright else 1.0)


# ---------------------------------------------------------------- render

BG = (14, 15, 20)


def panel(dark, size, ink=(236, 232, 220)):
    """Darkness map -> light thread on a dark board (threads read as light here)."""
    a = np.clip(dark, 0, 1)
    rgb = np.array(BG, float) + a[..., None] * (np.array(ink, float) - np.array(BG, float))
    return Image.fromarray(rgb.astype(np.uint8)).resize((size, size), Image.LANCZOS)


def render(out, seed=0):
    rng = np.random.default_rng(seed)
    R, ss, pins = 150, 4, 200
    tgt = face_target(R)
    board = Board(tgt, pins, ss)
    start = int(rng.integers(pins))
    ch1, _ = greedy(board, 6000, alpha=1.0, start=start)
    ch2, _ = greedy(board, 12000, alpha=0.3, start=start)
    W, H, sz = 1000, 340, 300
    img = Image.new("RGB", (W, H), BG)
    img.paste(panel(tgt, sz), (25, 20))
    img.paste(panel(board.render(ch1, 1.0), sz), (350, 20))
    img.paste(panel(board.render(ch2, 0.3), sz), (675, 20))
    d = ImageDraw.Draw(img)
    for k, txt in enumerate(["target", f"opaque thread, {len(ch1)} chords",
                             f"30% thread, {len(ch2)} chords"]):
        d.text((25 + 325 * k, 323), txt, fill=(170, 170, 180))
    img.save(out)
    return img


# ---------------------------------------------------------------- self-test


def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    # 1 pins and chord count
    P = pins_on_circle(64, 400)
    rad = np.hypot(P[:, 0] - 199.5, P[:, 1] - 199.5)
    b0 = Board(np.zeros((40, 40)), 64, 4, min_skip=1)
    check("p pins on a circle give p(p-1)/2 chords", len(b0.lines) == 64 * 63 // 2 and np.ptp(rad) < 1e-9,
          f"{len(b0.lines)} chords for 64 pins; radius spread {np.ptp(rad):.0e}")

    # 2 rasterising: one sample per step of the long axis, 8-connected, endpoints hit
    ok, worst = True, 0
    rng = np.random.default_rng(1)
    for _ in range(200):
        x0, y0, x1, y1 = rng.integers(0, 300, 4)
        xs, ys = raster_line(x0, y0, x1, y1)
        n = max(abs(x1 - x0), abs(y1 - y0)) + 1
        step = np.abs(np.diff(np.stack([xs, ys]), axis=1)).max() if len(xs) > 1 else 0
        ok &= len(xs) == n and step <= 1 and (xs[0], ys[0], xs[-1], ys[-1]) == (x0, y0, x1, y1)
        worst = max(worst, int(step))
    check("each chord is a gap-free line with Bresenham's pixel count", ok,
          f"200 random lines, largest step {worst} px")

    # 3 opaque threads saturate: drawing a chord twice changes nothing; alpha 0.3 stacks then clamps
    b = Board(np.zeros((40, 40)), 48, 4)
    k = next(iter(b.lines))
    once, twice = b.render([k]), b.render([k, k])
    a3, a4 = b.render([k] * 3, 0.3), b.render([k] * 4, 0.3)
    check("overlap clamps: an opaque chord drawn twice is the same image",
          np.array_equal(once, twice) and a3.max() < a4.max() and np.allclose(a4, once),
          f"opaque x1 vs x2 identical; 30% x3 max {a3.max():.3f}, x4 max {a4.max():.3f}, opaque {once.max():.3f}")

    # 4 a linear least-squares fit is not buildable
    tgt = face_target(24)
    bl = Board(tgt, 32, 1, min_skip=1)
    keys = list(bl.lines)
    A = np.zeros((24 * 24, len(keys)))
    for c_, kk in enumerate(keys):
        _, par = bl.lines[kk]
        np.add.at(A[:, c_], par, 1.0)
    x, *_ = np.linalg.lstsq(A, tgt.ravel(), rcond=None)
    bad = float(((x < -1e-6) | (x > 1 + 1e-6)).mean())
    lin_err = rms((A @ x).reshape(24, 24), tgt)
    check("plain least squares asks for negative or >1 threads", bad > 0.2,
          f"{bad:.0%} of {len(keys)} weights outside [0, 1]; its error {lin_err:.3f} is not reachable")

    # 5 super-sampling gives grey levels: ss*ss + 1 possible values per pixel
    tgt = face_target(40)
    lv, nch, er = {}, {}, {}
    for ss in (1, 2, 4):
        bb = Board(tgt, 64, ss)
        ch, e = greedy(bb, 400, start=0)
        img = bb.render(ch)
        lv[ss] = len(np.unique(np.round(img * ss * ss).astype(int)))
        nch[ss], er[ss] = len(ch), rms(img, tgt)
    check("thread one sub-pixel wide: ss x ss sub-pixels give up to ss^2 + 1 greys and a better fit",
          lv[1] <= 2 and lv[2] <= 5 and lv[4] <= 17 and lv[4] > lv[2] and er[4] < er[2] < er[1],
          f"levels {lv[1]}, {lv[2]}, {lv[4]}; chords {nch[1]}, {nch[2]}, {nch[4]}; RMS {er[1]:.3f}, {er[2]:.3f},"
          f" {er[4]:.3f} for ss = 1, 2, 4")

    # 6 the greedy error never goes up and it stops by itself
    bb = Board(face_target(40), 64, 4)
    ch, errs = greedy(bb, 5000, start=0)
    mono = all(b_ <= a_ + 1e-12 for a_, b_ in zip(errs, errs[1:]))
    e0 = rms(np.zeros((40, 40)), bb.t)
    check("error-driven greedy only goes down and stops on its own", mono and len(ch) < 5000 and errs[-1] < 0.6 * e0,
          f"RMS {e0:.3f} -> {errs[-1]:.3f}, stopped after {len(ch)} chords")

    # 7 30% thread: more chords, lower error (Bridges 2022 reports the same direction)
    ch3, errs3 = greedy(bb, 5000, alpha=0.3, start=0)
    check("30% thread uses more chords and fits better than opaque", len(ch3) > len(ch) and errs3[-1] < errs[-1],
          f"opaque {len(ch)} chords RMS {errs[-1]:.3f}; 30% {len(ch3)} chords RMS {errs3[-1]:.3f}")

    # 8 the darkest-line shortcut has no stop; on a pale image it overshoots
    bp = Board(face_target(40, bright=True), 64, 4)
    chg, eg = greedy(bp, 5000, start=0)
    n_fixed = 400
    chd = darkest_line(bp, n_fixed, start=0)
    ed = rms(bp.render(chd), bp.t)
    check("on a pale image the darkest-line shortcut overshoots; the error-driven one stops early",
          len(chg) < n_fixed and ed > eg[-1],
          f"greedy stops at {len(chg)} chords RMS {eg[-1]:.3f}; darkest-line {n_fixed} chords RMS {ed:.3f}"
          f" ({rms(bp.render(chd[:len(chg)]), bp.t):.3f} if cut at the same count)")

    # 9 importance map: weight the eyes, their error drops
    tgt = face_target(40)
    W = np.ones_like(tgt)
    W[16:20, 13:27] = 20.0
    eyes = np.zeros_like(tgt, bool)
    eyes[16:20, 13:27] = True
    chu, _ = greedy(bb, 5000, start=0)
    chw, _ = greedy(bb, 5000, start=0, weight=W)
    eu = rms(bb.render(chu)[eyes], tgt[eyes])
    ew = rms(bb.render(chw)[eyes], tgt[eyes])
    check("an importance map lowers the error where it is high", ew < eu,
          f"eye-band RMS {eu:.3f} unweighted vs {ew:.3f} with weight 20")

    # 10 continuous mode is one thread: each chord starts where the last ended; at most 2 odd pins
    path_ok = True
    cur = 0
    for a_, b_ in ch:
        path_ok &= cur in (a_, b_)
        cur = b_ if a_ == cur else a_
    deg = np.zeros(64, int)
    for a_, b_ in ch:
        deg[a_] += 1
        deg[b_] += 1
    odd = int((deg % 2).sum())
    check("the greedy winds one unbroken thread", path_ok and odd <= 2,
          f"{len(ch)} chords in one path; {odd} pins with odd degree (start and end)")

    # 11 render
    a = render(f"{tmp}/sa_a.png")
    b2 = render(f"{tmp}/sa_b.png")
    A_, B_ = np.asarray(a, float), np.asarray(b2, float)
    sd = float(A_.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A_, B_) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="string_art.png")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    render(a.out, a.seed)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
