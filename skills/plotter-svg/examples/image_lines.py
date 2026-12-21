#!/usr/bin/env python3
"""A picture as plotter lines: Rutt-Etra scan lines and a tone-calibrated squiggle spiral.

  python3 image_lines.py --mode rutt   --out rutt_etra.svg      [--image photo.png]
  python3 image_lines.py --mode spiral --out squiggle_spiral.svg [--image photo.png]
  python3 image_lines.py --selftest                              # 9 checks, about 15 s

Rutt-Etra (after the Rutt/Etra scan processor of the early 1970s, whose "Vasulka effect" fed the video's
brightness into the vertical deflection): every scan line is lifted by gain x brightness, and lines are
drawn front (bottom of the page) to back with a horizon buffer, so a nearer line hides what is behind it.
On paper nothing hides anything, so the hidden parts must be cut out of the paths, ending each cut exactly
where it meets the occluding line.

Squiggle spiral (the "spiral" path finders of DrawingBotV3 and SquiggleCam-style tools): one Archimedean spiral
with track spacing `pitch`, carrying a sine wave across the track whose amplitude follows the darkness. Ink per
area is the wave's arc length per track area, which grows non-linearly with amplitude (a flat track already
draws ink; a tall wave adds about 4 A per wavelength). The example inverts that arc-length curve so the ink
density is linear in darkness; a naive amplitude = darkness mapping is checked against it.
Our own code; no code copied from the tools named above.
"""
import argparse, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import plotsvg as ps  # noqa: E402
from tsp_art import sphere_scene, load_image  # noqa: E402  (procedural test picture, picture loader)


def sampler(dark):
    """Bilinear lookup of a darkness grid with (u, v) in [0, 1] x [0, 1] (v down)."""
    h, w = dark.shape
    def f(u, v):
        x = np.clip(np.asarray(u) * w - 0.5, 0, w - 1); y = np.clip(np.asarray(v) * h - 0.5, 0, h - 1)
        x0 = np.minimum(x.astype(int), w - 2); y0 = np.minimum(y.astype(int), h - 2); fx = x - x0; fy = y - y0
        return ((dark[y0, x0] * (1 - fx) + dark[y0, x0 + 1] * fx) * (1 - fy)
                + (dark[y0 + 1, x0] * (1 - fx) + dark[y0 + 1, x0 + 1] * fx) * fy)
    return f


# ------------------------------------------------------------------------------ Rutt-Etra
def rutt_lines(dark, box, rows=70, gain=14.0, step=0.5):
    """Scan lines in page mm. box = (x0, y0, x1, y1). Brightness (1 - dark) lifts a line by up to gain mm."""
    x0, y0, x1, y1 = box; f = sampler(dark)
    xs = np.arange(x0, x1 + 1e-9, step); u = (xs - x0) / (x1 - x0)
    lines = []
    for k in range(rows):
        yk = y0 + (y1 - y0) * (k + 0.5) / rows
        b = 1 - f(u, np.full_like(u, (yk - y0) / (y1 - y0)))
        lines.append(np.stack([xs, yk - gain * b], 1))
    return lines


def occlude(lines):
    """Front-to-back hidden-line removal on lines sharing the same x samples (page y grows downwards, so the
    front line is the one lowest on the page). A horizon keeps the smallest y drawn so far at each x; a point
    is visible where it lies above it. Cuts end on the horizon, interpolated linearly between samples."""
    order = np.argsort([-l[:, 1].mean() for l in lines])            # bottom of page first
    horizon = np.full(len(lines[0]), np.inf); out = []
    for idx in order:
        p = lines[idx]; xs, ys = p[:, 0], p[:, 1]
        vis = ys < horizon - 1e-9
        seg = []
        for i in range(len(xs)):
            if i > 0 and vis[i] != vis[i - 1]:
                # crossing between i-1 and i: where ys - horizon changes sign (horizon is linear there too)
                d0, d1 = ys[i - 1] - horizon[i - 1], ys[i] - horizon[i]
                t = d0 / (d0 - d1) if np.isfinite(d0) and np.isfinite(d1) else (0.0 if vis[i] else 1.0)
                c = np.array([xs[i - 1] + t * (xs[i] - xs[i - 1]), ys[i - 1] + t * (ys[i] - ys[i - 1])])
                if vis[i - 1]:
                    seg.append(c); out.append(np.array(seg)); seg = []
                else:
                    seg = [c]
            if vis[i]:
                seg.append(p[i])
        if len(seg) >= 2:
            out.append(np.array(seg))
        horizon = np.minimum(horizon, ys)
    return [s for s in out if len(s) >= 2]


# ------------------------------------------------------------------------------ squiggle spiral
def wave_length_ratio(A, lam):
    """Arc length of y = A sin(2 pi x / lam) per unit x (numerical, 64-point Gauss-Legendre per period)."""
    g, wts = np.polynomial.legendre.leggauss(64); t = (g + 1) / 2 * 2 * np.pi
    k = 2 * np.pi * np.asarray(A, float)[..., None] / lam
    return (np.sqrt(1 + (k * np.cos(t)) ** 2) * wts).sum(-1) / 2


def amplitude_for_density(target, a_max, lam, n=400):
    """Invert ink density: amplitude whose length ratio is 1 + target * (ratio(a_max) - 1), target in [0, 1]."""
    A = np.linspace(0, a_max, n); r = wave_length_ratio(A, lam)
    return np.interp(1 + np.asarray(target) * (r[-1] - 1), r, A)


def spiral_path(dark, centre, radius, pitch=1.6, lam=0.9, gap=0.25, ds=0.06, calibrate=True):
    """One continuous squiggle spiral (page mm). Returns the path, the track points and the amplitudes."""
    f = sampler(dark); cx, cy = centre; a_max = (pitch - gap) / 2
    b = pitch / (2 * np.pi)                                    # r = b theta
    s_tot = 0.5 * b * (radius / b * math.sqrt(1 + (radius / b) ** 2) + math.asinh(radius / b))  # arc length to radius
    s = np.arange(0.0, s_tot, ds)
    # invert arc length s(theta) by Newton steps from theta ~ sqrt(2 s / b)
    th = np.sqrt(2 * s / b) + 1e-9
    for _ in range(30):
        g = 0.5 * b * (th * np.sqrt(1 + th * th) + np.arcsinh(th)) - s
        th -= g / (b * np.sqrt(1 + th * th))
    r = b * th
    track = np.stack([cx + r * np.cos(th), cy + r * np.sin(th)], 1)
    normal = np.stack([np.cos(th), np.sin(th)], 1)            # radial direction: across the track
    u = (track[:, 0] - (cx - radius)) / (2 * radius); v = (track[:, 1] - (cy - radius)) / (2 * radius)
    d = np.clip(f(u, v), 0, 1)
    amp = amplitude_for_density(d, a_max, lam) if calibrate else d * a_max
    path = track + (amp * np.sin(2 * np.pi * s / lam))[:, None] * normal
    return path, track, amp, s


# ------------------------------------------------------------------------------ checks
def selftest():
    ok_all = True
    def check(ok, msg):
        nonlocal ok_all
        ok_all &= bool(ok)
        print(("PASS " if ok else "FAIL ") + msg)
    dark = sphere_scene(160, 160, 1)
    box = (10, 10, 190, 190)

    # 1. every scan line sits gain x brightness above its row
    raw = rutt_lines(dark, box, rows=40, gain=14.0)
    f = sampler(dark); worst = 0.0
    for k, l in enumerate(raw):
        yk = 10 + 180 * (k + 0.5) / 40
        b = 1 - f((l[:, 0] - 10) / 180, np.full(len(l), (yk - 10) / 180))
        worst = max(worst, np.abs(l[:, 1] - (yk - 14 * b)).max())
    check(worst < 1e-12, f"40 scan lines: every vertex at row - 14 mm x brightness (max error {worst:.1e})")

    # 2. horizon visibility = brute force against every nearer line
    vis_lines = occlude(raw)
    order = np.argsort([-l[:, 1].mean() for l in raw]); mism = 0; total = 0
    vis_mask = []
    for n, idx in enumerate(order):
        front = np.min([raw[j][:, 1] for j in order[:n]], 0) if n else np.full(len(raw[idx]), np.inf)
        bf = raw[idx][:, 1] < front - 1e-9
        vis_mask.append(bf.sum())
    kept = sum(len(s) for s in vis_lines)
    # every kept original vertex must be brute-force visible
    allpts = {}
    for n, idx in enumerate(order):
        front = np.min([raw[j][:, 1] for j in order[:n]], 0) if n else np.full(len(raw[idx]), np.inf)
        for i, (x, y) in enumerate(raw[idx]):
            allpts[(round(x, 6), round(y, 9))] = y < front[i] - 1e-9
    for s in vis_lines:
        for x, y in s:
            key = (round(x, 6), round(y, 9))
            if key in allpts:
                total += 1; mism += not allpts[key]
    check(mism == 0 and total == sum(vis_mask),
          f"hidden-line removal: {total} kept sample points, all visible by brute force against every nearer line, "
          f"and none of the {sum(vis_mask)} brute-force-visible points lost ({100 * (1 - total / sum(len(l) for l in raw)):.1f}% hidden)")

    # 3. cut ends lie on the occluding outline, and no two kept pieces cross
    xs = raw[0][:, 0]; ends_err = 0.0
    # end points that are not sample points must sit on the horizon of the nearer lines
    hor_by_line = {}
    acc = np.full(len(xs), np.inf)
    for idx in order:
        hor_by_line[idx] = acc.copy(); acc = np.minimum(acc, raw[idx][:, 1])
    for s in vis_lines:
        for x, y in (s[0], s[-1]):
            if abs((x - xs[0]) / 0.5 - round((x - xs[0]) / 0.5)) > 1e-9:      # a cut end between samples
                # find which line it came from: the one whose horizon passes through it
                best = min(abs(np.interp(x, xs, hor_by_line[idx]) - y) for idx in order[1:])
                ends_err = max(ends_err, best)
    def crosses(a, b):
        if a[:, 0].max() < b[:, 0].min() or b[:, 0].max() < a[:, 0].min() or \
           a[:, 1].max() < b[:, 1].min() or b[:, 1].max() < a[:, 1].min():
            return False
        for i in range(len(a) - 1):
            p, r = a[i], a[i + 1] - a[i]
            q, sv = b[:-1], b[1:] - b[:-1]
            den = r[0] * sv[:, 1] - r[1] * sv[:, 0]; ok = np.abs(den) > 1e-12
            t = ((q[:, 0] - p[0]) * sv[:, 1] - (q[:, 1] - p[1]) * sv[:, 0]) / np.where(ok, den, 1)
            uu = ((q[:, 0] - p[0]) * r[1] - (q[:, 1] - p[1]) * r[0]) / np.where(ok, den, 1)
            if np.any(ok & (t > 1e-6) & (t < 1 - 1e-6) & (uu > 1e-6) & (uu < 1 - 1e-6)):
                return True
        return False
    nx_after = sum(crosses(a, b) for i, a in enumerate(vis_lines) for b in vis_lines[i + 1:])
    nx_raw = sum(crosses(raw[i], raw[j]) for i in range(len(raw)) for j in range(i + 1, min(i + 4, len(raw))))
    check(ends_err < 1e-6 and nx_after == 0 and nx_raw > 0,
          f"cut ends on the nearer line's outline (max off {ends_err:.1e} mm); the {len(vis_lines)} kept pieces cross 0 times, "
          f"while {nx_raw} pairs of uncut lines (up to 3 rows apart) cross")

    # 4. spiral: the tracks are pitch apart and the squiggles never touch the next turn
    path, track, amp, s = spiral_path(dark, (100, 100), 90, pitch=1.6, gap=0.25)
    r = np.hypot(track[:, 0] - 100, track[:, 1] - 100); th = np.unwrap(np.arctan2(track[:, 1] - 100, track[:, 0] - 100))
    spacing = np.interp(th[th > 2 * np.pi][:2000] - 2 * np.pi, th, r)
    dr = r[th > 2 * np.pi][:2000] - spacing
    check(np.abs(dr - 1.6).max() < 1e-6 and amp.max() <= (1.6 - 0.25) / 2 + 1e-12,
          f"spiral tracks 1.6 mm apart (max error {np.abs(dr - 1.6).max():.1e}); largest amplitude {amp.max():.3f} <= "
          f"(pitch - gap) / 2 = 0.675, so neighbouring turns stay >= 0.25 mm apart")

    # 5. arc length per unit x of a sine: flat = 1, then towards 4 A / lambda
    lam = 0.9; A = np.array([0.0, 0.1, 0.3, 0.675])
    rr = wave_length_ratio(A, lam)
    xx = np.linspace(0, lam, 200001); brute = [np.hypot(np.diff(xx), np.diff(a * np.sin(2 * np.pi * xx / lam))).sum() / lam for a in A]
    check(np.abs(rr - brute).max() < 1e-6,
          "sine arc length per unit length for A = 0, 0.1, 0.3, 0.675 mm (lambda 0.9): " +
          ", ".join(f"{v:.4f}" for v in rr) + f" (polyline with 200000 segments agrees to {np.abs(rr - brute).max():.1e})")

    # 6. tone: measured ink per area vs darkness, calibrated vs naive amplitude
    res = {}
    for cal in (True, False):
        pth, trk, am, ss = spiral_path(dark, (100, 100), 90, calibrate=cal)
        seg = np.hypot(*np.diff(pth, axis=0).T)
        cells = 12; hist_len = np.zeros((cells, cells)); hist_n = np.zeros((cells, cells)); dsum = np.zeros((cells, cells))
        mid = 0.5 * (trk[1:] + trk[:-1])
        ci = np.clip(((mid - 10) / 180 * cells).astype(int), 0, cells - 1)
        dd = sampler(dark)((mid[:, 0] - 10) / 180, (mid[:, 1] - 10) / 180)
        np.add.at(hist_len, (ci[:, 1], ci[:, 0]), seg); np.add.at(hist_n, (ci[:, 1], ci[:, 0]), np.hypot(*np.diff(trk, axis=0).T))
        np.add.at(dsum, (ci[:, 1], ci[:, 0]), dd * np.hypot(*np.diff(trk, axis=0).T))
        m = hist_n > 50
        ink = hist_len[m] / hist_n[m]; tone = dsum[m] / hist_n[m]
        A_ = np.stack([tone, np.ones_like(tone)], 1); fit, *_ = np.linalg.lstsq(A_, ink, rcond=None)
        resid = ink - A_ @ fit
        res[cal] = (np.sqrt((resid ** 2).mean()) / (ink.max() - ink.min()), 1 - (resid ** 2).sum() / ((ink - ink.mean()) ** 2).sum())
    check(res[True][0] < res[False][0] and res[True][1] > 0.99,
          f"ink length per track length vs local darkness over 12 x 12 cells: calibrated amplitude R^2 {res[True][1]:.4f} "
          f"(RMS off a line {100 * res[True][0]:.1f}% of the range), naive amplitude = darkness R^2 {res[False][1]:.4f} "
          f"({100 * res[False][0]:.1f}%)")

    # 7. the spiral is one path: no pen lifts
    d = ps.Drawing(200, 200); d.add(path); st = d.optimize()
    check(st["after"]["paths"] == 1,
          f"squiggle spiral: 1 continuous path, {st['after']['draw_mm'] / 1000:.1f} m of ink at 90 mm radius, no pen-up travel")

    # 8. an image file works too (here: the procedural picture saved and read back)
    import tempfile
    from PIL import Image
    with tempfile.TemporaryDirectory() as td:
        pth = os.path.join(td, "in.png"); Image.fromarray(((1 - dark) * 255).astype(np.uint8)).save(pth)
        back = load_image(pth, 160, 160)
    check(np.abs(back - dark).max() <= 1 / 255 + 1e-9, f"--image path: a saved picture comes back within {np.abs(back - dark).max() * 255:.2f}/255")

    # 9. drawing time estimate at 25 mm/s pen-down
    dr_ = ps.Drawing(200, 200); dr_.add_many(occlude(rutt_lines(dark, box))); st2 = dr_.optimize()
    check(st2["after"]["draw_mm"] > 0, f"plot length: Rutt-Etra {st2['after']['draw_mm'] / 1000:.1f} m in {st2['after']['paths']} paths "
          f"({st2['after']['draw_mm'] / 25 / 60:.0f} min at 25 mm/s), spiral {st['after']['draw_mm'] / 1000:.1f} m "
          f"({st['after']['draw_mm'] / 25 / 60:.0f} min)")
    return ok_all


def build(out, mode, image=None, seed=1):
    dark = load_image(image, 240, 240) if image else sphere_scene(240, 240, seed)
    d = ps.Drawing("a4")                                   # 210 x 297 mm portrait
    d.layer(1, "black", "#111111", 0.3)
    if mode == "rutt":
        d.add_many(occlude(rutt_lines(dark, (15, 50, 195, 245), rows=80, gain=16.0)))
    else:
        path, *_ = spiral_path(dark, (105, 148), 92)
        d.add(path)
    return d.save(out, merge_tol=0.0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=["rutt", "spiral"], default="rutt")
    ap.add_argument("--out", default="image_lines.svg")
    ap.add_argument("--image", default=None)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    print(json.dumps(build(a.out, a.mode, a.image, a.seed)))


if __name__ == "__main__":
    main()
