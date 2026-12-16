#!/usr/bin/env python3
"""Oscilloscope music: draw with a stereo signal. Left channel = X, right channel = Y on a scope in XY
mode, so every sample is a point and the beam draws straight lines between them.

What is in here (numpy + Pillow + the standard library, no audio device needed):
- Lissajous figures (sine on X, sine at another frequency on Y);
- any polyline drawing turned into audio: strokes ordered to shorten the travel between them, resampled to
  constant beam speed (equal brightness), and travel moves given only a few samples so they stay dim;
- a rotating wireframe cube whose route stays on its edges (some edges are drawn twice instead of
  jumping across the face, because an XY signal has no way to switch the beam off);
- a phosphor simulator: brightness at a spot is the time the beam spends there, so it grows as the beam
  slows; renders the WAV back to a picture;
- a first-order high-pass to model an AC-coupled output, which pulls an off-centre figure to the middle.

The pitch you hear is the redraw rate: a figure of N samples repeated at sample rate SR sounds at SR / N Hz.

python3 oscilloscope_music.py --out oscilloscope_music.png [--wav xy.wav]
"""
import argparse
import math
import os
import tempfile
import wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SR = 48000


# ------------------------------------------------------------------ signals
def lissajous(fx, fy, seconds, phase=math.pi / 4, amp=0.8):
    t = np.arange(int(seconds * SR)) / SR
    return np.stack([amp * np.sin(2 * math.pi * fx * t + phase), amp * np.sin(2 * math.pi * fy * t)], 1)


def naive(poly, n):
    """Same number of samples on every segment: what you get from interpolating vertex to vertex."""
    poly = np.asarray(poly, float); segs = len(poly) - 1; per = max(1, n // segs)
    out = [poly[i] + (poly[i + 1] - poly[i]) * k / per for i in range(segs) for k in range(per)]
    return np.array(out)


def constant_speed(poly, n):
    """n samples spaced evenly along the polyline's length (constant beam speed)."""
    poly = np.asarray(poly, float)
    seg = np.linalg.norm(np.diff(poly, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    u = np.linspace(0, s[-1], n, endpoint=False)
    return np.stack([np.interp(u, s, poly[:, 0]), np.interp(u, s, poly[:, 1])], 1)


def order_strokes(strokes):
    """Greedy: from the current pen point take the nearest stroke end, reversing a stroke if needed."""
    rest = [np.asarray(s, float) for s in strokes]; out = [rest.pop(0)]
    while rest:
        p = out[-1][-1]
        d = [(np.linalg.norm(s[0] - p), i, False) for i, s in enumerate(rest)] + \
            [(np.linalg.norm(s[-1] - p), i, True) for i, s in enumerate(rest)]
        _, i, rev = min(d)
        s = rest.pop(i); out.append(s[::-1] if rev else s)
    return out


def travel(strokes, closed=True):
    t = sum(np.linalg.norm(strokes[i + 1][0] - strokes[i][-1]) for i in range(len(strokes) - 1))
    return t + (np.linalg.norm(strokes[0][0] - strokes[-1][-1]) if closed else 0)


def draw_strokes(strokes, n, jump_samples=2):
    """One frame of n samples: strokes at constant speed, each travel move in `jump_samples` samples.
    Returns the samples and a mask of which samples are travel."""
    lens = [np.linalg.norm(np.diff(s, axis=0), axis=1).sum() for s in strokes]
    budget = n - jump_samples * len(strokes)
    parts, mask = [], []
    want = np.array(lens) / sum(lens) * budget
    ks = np.maximum(2, np.floor(want).astype(int))
    for i in np.argsort(-(want - np.floor(want)))[: budget - ks.sum()]:   # largest remainders get the rest
        ks[i] += 1
    for i, s in enumerate(strokes):
        k = int(ks[i])
        parts.append(constant_speed(s, k)); mask.append(np.zeros(k, bool))
        a, b = s[-1], strokes[(i + 1) % len(strokes)][0]
        j = a + (b - a) * (np.arange(1, jump_samples + 1) / (jump_samples + 1))[:, None]
        parts.append(j); mask.append(np.ones(jump_samples, bool))
    xy = np.concatenate(parts)
    return xy - xy.mean(0), np.concatenate(mask)          # zero mean: survives an AC-coupled output


# a tiny stroke font of our own (unit box, y up)
GLYPHS = {
    'X': [[(0, 0), (1, 1)], [(0, 1), (1, 0)]],
    'Y': [[(0, 1), (0.5, 0.5), (1, 1)], [(0.5, 0.5), (0.5, 0)]],
    'O': [[(0.5, 0), (1, 0.3), (1, 0.7), (0.5, 1), (0, 0.7), (0, 0.3), (0.5, 0)]],
    'S': [[(1, 0.85), (0.75, 1), (0.2, 1), (0, 0.8), (0.1, 0.55), (0.9, 0.45), (1, 0.2), (0.8, 0), (0.2, 0), (0, 0.15)]],
    'C': [[(1, 0.85), (0.75, 1), (0.25, 1), (0, 0.75), (0, 0.25), (0.25, 0), (0.75, 0), (1, 0.15)]],
}


def text_strokes(text, size=0.34, gap=0.12):  # size and gap in scope half-widths
    w = len(text) * size + (len(text) - 1) * gap; x0 = -w / 2; out = []
    for i, ch in enumerate(text):
        for st in GLYPHS[ch]:
            out.append([(x0 + i * (size + gap) + x * size, (y - 0.5) * size * 1.6) for x, y in st])
    return [np.array(s) for s in out]


CUBE_V = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
CUBE_E = [(a, b) for a in range(8) for b in range(a + 1, 8) if np.abs(CUBE_V[a] - CUBE_V[b]).sum() == 2]


def edge_route(edges, start=0):
    """Vertex sequence that walks every edge, moving between undrawn edges along drawn ones (no jumps)."""
    adj = {v: [] for e in edges for v in e}
    for a, b in edges: adj[a].append(b); adj[b].append(a)
    todo = {frozenset(e) for e in edges}; route = [start]
    while todo:
        v = route[-1]
        nxt = [w for w in adj[v] if frozenset((v, w)) in todo]
        if nxt:
            w = min(nxt); todo.discard(frozenset((v, w))); route.append(w); continue
        prev = {v: None}; q = [v]                      # BFS to the nearest vertex with an undrawn edge
        while q:
            u = q.pop(0)
            if any(frozenset((u, w)) in todo for w in adj[u]): break
            for w in adj[u]:
                if w not in prev: prev[w] = u; q.append(w)
        path = []
        while u != v: path.append(u); u = prev[u]
        route += path[::-1]
    return route


def project(v3, ang):
    a, b = ang, 0.6 * ang + 0.4
    ry = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    p = v3 @ ry.T @ rx.T
    f = 3.5 / (p[:, 2] + 5.0)
    return np.stack([p[:, 0] * f, p[:, 1] * f], 1) * 0.55


def highpass(x, fc):
    """First-order RC high-pass, the usual model of an AC-coupled output."""
    a = 1 / (1 + 2 * math.pi * fc / SR); y = np.zeros_like(x); prev_x = prev_y = 0.0
    for i, v in enumerate(x):
        prev_y = a * (prev_y + v - prev_x); prev_x = v; y[i] = prev_y
    return y


# ------------------------------------------------------------------ wav + phosphor
def write_wav(path, xy):
    q = np.round(np.clip(xy, -1, 1) * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(q.tobytes())


def read_wav(path):
    with wave.open(path) as w:
        sr, n = w.getframerate(), w.getnframes()
        return np.frombuffer(w.readframes(n), '<i2').reshape(-1, 2).astype(float) / 32767, sr


def phosphor(xy, size=400, sub=8):
    """Each sample interval spends 1/SR s; spread it over the line to the next sample, so a slow beam
    leaves more light per pixel than a fast one."""
    a, b = xy[:-1], xy[1:]
    t = (np.arange(sub) + 0.5) / sub
    pts = (a[:, None, :] + (b - a)[:, None, :] * t[None, :, None]).reshape(-1, 2)
    px = np.clip(((pts[:, 0] + 1) / 2 * (size - 1)).round().astype(int), 0, size - 1)
    py = np.clip(((1 - pts[:, 1]) / 2 * (size - 1)).round().astype(int), 0, size - 1)
    img = np.zeros((size, size)); np.add.at(img, (py, px), 1.0 / sub)
    return img


def to_rgb(e, hi):
    g = np.clip(np.log1p(e / hi * 40) / math.log1p(40), 0, 1)
    rgb = np.stack([g * 120 + g ** 3 * 135, g * 255, g * 90 + g ** 3 * 165], -1)
    im = Image.fromarray(rgb.astype(np.uint8))
    glow = im.filter(ImageFilter.GaussianBlur(3))
    return Image.fromarray(np.maximum(np.asarray(im), (np.asarray(glow) * 0.8).astype(np.uint8)))


def brightness_at(img, xy, size):
    px = np.clip(((xy[:, 0] + 1) / 2 * (size - 1)).round().astype(int), 0, size - 1)
    py = np.clip(((1 - xy[:, 1]) / 2 * (size - 1)).round().astype(int), 0, size - 1)
    return sum(np.roll(np.roll(img, dy, 0), dx, 1)[py, px] for dy in (-1, 0, 1) for dx in (-1, 0, 1))


# ------------------------------------------------------------------ checks + render
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='oscilloscope_music.png')
    ap.add_argument('--wav', default=None, help='also write the 4 s stereo demo here')
    a = ap.parse_args()
    bad = 0

    def check(ok, msg):
        nonlocal bad
        print(('OK   ' if ok else 'FAIL ') + msg); bad += not ok

    # 1. Lissajous: L and R carry their own frequencies; 2:3 ratio closes after one 1/gcd period
    fx, fy = 200.0, 300.0
    lj = lissajous(fx, fy, 1.0)
    spec_l, spec_r = np.abs(np.fft.rfft(lj[:, 0])), np.abs(np.fft.rfft(lj[:, 1]))
    check(np.argmax(spec_l) == 200 and np.argmax(spec_r) == 300, 'Lissajous 2:3: left channel peaks at 200 Hz, right at 300 Hz (1 Hz FFT bins)')
    per = int(SR / math.gcd(200, 300))
    same = lambda k: np.abs(lj[k:k + per] - lj[:per]).max() < 1e-9
    check(same(per) and not any(same(k) for k in range(1, per)),
          f'the 2:3 figure repeats after {per} samples (1/100 s = 1/gcd(200, 300)) and at no shorter shift')

    # 2. pitch = redraw rate
    strokes = order_strokes(text_strokes('XY', size=0.62, gap=0.22))
    frame, jm = draw_strokes(strokes, 400, jump_samples=2)
    sig = np.tile(frame, (120, 1))                     # 1 s
    sp = np.abs(np.fft.rfft(sig[:, 0]))
    peaks = np.nonzero(sp > sp.max() * 1e-3)[0]
    check(len(frame) == 400 and np.all(peaks % 120 == 0) and peaks.min() == 120,
          f'a 400-sample figure repeated at {SR} Hz sounds at 120 Hz: every spectral line above -60 dB is a multiple of 120 Hz ({len(peaks)} lines; the frame is shifted to zero mean, so no DC line)')

    # 3. constant speed: equal sample spacing along the path
    sq = [(-0.6, -0.6), (0.6, -0.6), (0.6, -0.5), (-0.6, -0.5), (-0.6, 0.6), (0.6, 0.6), (-0.6, -0.6)]
    raw, even = naive(sq, 600), constant_speed(sq, 600)
    cv = lambda p: np.std(np.linalg.norm(np.diff(p, axis=0), axis=1)) / np.mean(np.linalg.norm(np.diff(p, axis=0), axis=1))
    check(cv(raw) > 0.3 and cv(even) < 0.05, f'beam speed spread (std/mean of step length): {cv(raw):.2f} with equal samples per segment, {cv(even):.3f} resampled by length (what is left: chords cut the corners)')

    # 4. phosphor brightness follows speed
    size = 400
    ir, ie = phosphor(np.tile(raw, (4, 1)), size), phosphor(np.tile(even, (4, 1)), size)
    seg_mid = lambda p: np.array([(np.array(sq[i]) + sq[i + 1]) / 2 for i in range(len(sq) - 1)])
    br, be = brightness_at(ir, seg_mid(sq), size), brightness_at(ie, seg_mid(sq), size)
    check(br.max() / br.min() > 5 and be.max() / be.min() < 1.5,
          f'phosphor (3x3 sum) at each segment middle, brightest/dimmest: {br.max() / br.min():.1f}x with equal samples per segment, {be.max() / be.min():.2f}x at constant speed')

    # 5. stroke order and dim travel moves
    raw_strokes = text_strokes('CSOXY', size=0.34)
    t0, t1 = travel(raw_strokes), travel(order_strokes(raw_strokes))
    check(t1 <= t0, f'greedy stroke order: travel {t0:.2f} -> {t1:.2f} (scope widths/2) for CSOXY')
    img = phosphor(np.tile(frame, (4, 1)), size)
    on = brightness_at(img, frame[~jm], size); off = brightness_at(img, frame[jm], size)
    ratio = np.median(off) / np.median(on)
    check(ratio < 0.5, f'travel moves in 2 samples each stay dim: median phosphor on travel {ratio:.0%} of the strokes\' (the beam cannot be switched off)')

    # 6. cube: route covers all 12 edges and never leaves them
    route = edge_route(CUBE_E)
    on_edges = all(frozenset((route[i], route[i + 1])) in {frozenset(e) for e in CUBE_E} for i in range(len(route) - 1))
    covered = {frozenset((route[i], route[i + 1])) for i in range(len(route) - 1)} == {frozenset(e) for e in CUBE_E}
    check(on_edges and covered and len(route) - 1 <= 16,
          f'cube route: {len(route) - 1} edge moves cover all 12 edges, every move along an edge ({len(route) - 1 - 12} drawn twice, none jump)')

    # 7. AC coupling: an off-centre figure drifts to the middle, a centred one does not
    circ = constant_speed([(math.cos(t), math.sin(t)) for t in np.linspace(0, 2 * math.pi, 65)], 400) * 0.3
    off_c = np.tile(circ + [0.4, 0.0], (240, 1))[:, 0]; cen = np.tile(circ, (240, 1))[:, 0]
    h_off, h_cen = highpass(off_c, 5.0), highpass(cen, 5.0)
    last = slice(-400, None)
    drift_off = abs(h_off[last].mean() - off_c[last].mean()); drift_cen = abs(h_cen[last].mean() - cen[last].mean())
    check(drift_off > 0.3 and drift_cen < 0.01,
          f'a 5 Hz high-pass (AC coupling model): after 2 s a figure 0.4 right of centre has slid {drift_off:.2f} back, a centred one {drift_cen:.3f}')

    # 8. WAV round trip of the 4 s demo
    demo = [lissajous(200, 300, 1.0)]
    demo.append(np.tile(frame, (120, 1)))
    route_pts = lambda ang: constant_speed(project(CUBE_V, ang)[route], 800)
    for k in range(120):                                   # 2 s of cube, 60 redraws/s, 800 samples each
        demo.append(route_pts(k * 2 * math.pi / 240))
    xy = np.concatenate(demo)
    tmp = tempfile.mkdtemp(); wp = a.wav or os.path.join(tmp, 'xy.wav')
    write_wav(wp, xy)
    back, sr = read_wav(wp)
    check(sr == SR and back.shape == xy.shape and np.abs(back - xy).max() <= 0.5 / 32767 + 1e-12,
          f'16-bit stereo WAV round trip: {len(back)} frames, max error {np.abs(back - xy).max() * 32767:.2f} LSB')

    # render: 4 scope screens from the WAV read back
    panels = [('Lissajous 2:3 (200 Hz on X, 300 Hz on Y)', back[: SR // 100 * 4]),
              ('equal samples per segment: bright where slow', np.tile(raw, (4, 1))),
              ('same path at constant speed', np.tile(even, (4, 1))),
              ('text XY, 120 redraws/s, dim 2-sample travel', back[SR: SR + 1600])]
    cube_frames = [route_pts(k * 2 * math.pi / 240) for k in (0, 3, 6)]
    panels.append(('cube on its edges, 3 frames of persistence', np.concatenate(cube_frames)))
    weights = [0.35, 0.6, 1.0]
    W, H, S = 1220, 330, 220
    im = Image.new('RGB', (W, H), (238, 236, 230)); d = ImageDraw.Draw(im); ink = (40, 40, 40)
    d.text((14, 10), 'Oscilloscope music: left channel = X, right channel = Y; phosphor simulated from the samples', fill=ink)
    for i, (title, pts) in enumerate(panels):
        if i == 4:
            e = sum(w * phosphor(f, S) for w, f in zip(weights, cube_frames))
        else:
            e = phosphor(pts, S)
        scr = to_rgb(e, np.percentile(e[e > 0], 99))
        x0 = 14 + i * 241
        im.paste(scr, (x0, 60)); d.rectangle([x0 - 1, 59, x0 + S, 60 + S], outline=(90, 90, 90))
        for k in range(1, 4):
            d.line([(x0 + k * S // 4, 60), (x0 + k * S // 4, 60 + S)], fill=(30, 50, 40))
            d.line([(x0, 60 + k * S // 4), (x0 + S, 60 + k * S // 4)], fill=(30, 50, 40))
        words, line, rows = title.split(), '', []
        for w in words:
            if len(line) + len(w) > 34: rows.append(line); line = w
            else: line = (line + ' ' + w).strip()
        rows.append(line)
        for r, t in enumerate(rows): d.text((x0, 288 + 14 * r), t, fill=ink)
    im.save(a.out)
    print('wrote', a.out)
    print('oscilloscope_music:', 'all checks passed' if not bad else f'{bad} FAILED')
    raise SystemExit(1 if bad else 0)


if __name__ == '__main__':
    main()
