#!/usr/bin/env python3
"""FM synthesis (Chowning): one sine bends the phase of another, y = sin(2 pi fc t + I sin(2 pi fm t)), and a
whole spectrum appears: components at fc + n fm with amplitudes J_n(I), the Bessel functions of the index.

From Bill Schottstaedt's "An Introduction To FM" (CCRMA): the index I scales the modulator; J_n is nearly 0 until
I reaches n, so about I + 1 sidebands on each side matter and the bandwidth is about 2 fm (I + 1); components
below 0 Hz fold back, adding for cosines and subtracting for sines; a carrier/modulator ratio of 1 puts the
sidebands on harmonics, 0.25 with a 400 Hz carrier gives multiples of 100 Hz, 1.1414 sounds inharmonic; a brass
tone is 400 Hz, ratio 1, index 5 with an envelope on the index; feeding a modulator back into itself gives only
harmonics and turns noisy above about index 1. Wikipedia: Chowning developed it at Stanford from 1967; Yamaha's
DX7 (1983) used phase modulation, mathematically equivalent.

numpy + Pillow + the standard library. Bessel functions come from Bessel's integral, so no scipy is needed.

  python3 fm_synthesis.py --out fm_synthesis.png --wav fm.wav

No code copied (the page's examples are CLM Lisp; these are written fresh in numpy).
"""
import argparse
import math
import os
import sys
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw

SR = 22050
BG = (14, 15, 20)


def bessel_j(n, x, m=4096):
    """J_n(x) = (1/pi) * integral_0^pi cos(n tau - x sin tau) d tau, by the trapezoid rule (exponentially accurate
    for this smooth periodic integrand)."""
    tau = np.linspace(0, math.pi, m + 1)
    f = np.cos(n * tau - np.multiply.outer(np.atleast_1d(x), np.sin(tau)))
    w = np.full(m + 1, math.pi / m)
    w[[0, -1]] *= 0.5
    out = (f * w).sum(-1) / math.pi
    return out if np.ndim(x) else float(out[0])


def fm(fc, fmod, index, seconds, index_env=None):
    t = np.arange(int(seconds * SR)) / SR
    I = index if index_env is None else index * index_env(t / seconds)
    return np.sin(2 * math.pi * fc * t + I * np.sin(2 * math.pi * fmod * t))


def feedback_fm(fc, beta, seconds):
    """One oscillator modulated by its own previous output sample."""
    n = int(seconds * SR)
    y = np.zeros(n)
    w = 2 * math.pi * fc / SR
    prev = 0.0
    for k in range(n):
        prev = math.sin(w * k + beta * prev)
        y[k] = prev
    return y


def components(x, freqs):
    """Least-squares sine and cosine amplitude of each listed frequency."""
    t = np.arange(len(x)) / SR
    M = np.concatenate([np.stack([np.sin(2 * math.pi * f * t), np.cos(2 * math.pi * f * t)], 1) for f in freqs], 1)
    c, *_ = np.linalg.lstsq(M, x, rcond=None)
    return c[0::2], c[1::2]


def envelope(points):
    """CLM-style breakpoints (x0 y0 x1 y1 ...) over 0..100 -> function of u in [0, 1]."""
    xs = np.array(points[0::2], float) / 100.0
    ys = np.array(points[1::2], float)
    return lambda u: np.interp(u, xs, ys)


def write_wav(path, x):
    y = np.clip(x / np.abs(x).max() * 0.9, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(np.round(y * 32767).astype("<i2").tobytes())
    return y


def read_wav(path):
    with wave.open(path, "rb") as w:
        sr = w.getframerate()
        q = np.frombuffer(w.readframes(w.getnframes()), "<i2")
    return q.astype(float) / 32767, sr


def spectrogram(x, n=2048, hop=128, fmax=5000, rows=230):
    win = np.hanning(n)
    S = np.array([np.abs(np.fft.rfft(x[i:i + n] * win)) for i in range(0, len(x) - n, hop)]).T
    fr = np.fft.rfftfreq(n, 1 / SR)
    S = S[fr <= fmax][::-1]
    db = 20 * np.log10(S / S.max() + 1e-9)
    return np.clip((db + 70) / 70, 0, 1)


def to_img(v, colour, size):
    rgb = np.array(BG, float)[None, None] * (1 - v[..., None]) + np.array(colour, float)[None, None] * v[..., None]
    return Image.fromarray(rgb.astype(np.uint8)).resize((size, size), Image.LANCZOS)


BRASS = envelope([0, 0, 20, 1, 40, 0.6, 90, 0.5, 100, 0])


def render(out, size=230):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "FM synthesis: sin(2 pi fc t + I sin(2 pi fm t)) has sidebands fc +- n fm with amplitudes J_n(I)",
            fill=(200, 200, 210))
    sweep = fm(1000, 100, 8.0, 4.0, index_env=lambda u: u)
    im.paste(to_img(spectrogram(sweep, fmax=2400), (240, 180, 90), size), (20, 40))
    dr.text((20, 284), "fc 1000, fm 100, index 0 -> 8 over 4 s", fill=(180, 180, 190))

    ox = 265
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    xs = np.linspace(0, 10, 200)
    cols = [(240, 180, 90), (150, 220, 140), (120, 200, 240), (200, 130, 230), (230, 110, 100)]
    ymap = lambda v: 40 + size / 2 - v * (size / 2 - 8)
    dr.line([(ox, ymap(0)), (ox + size, ymap(0))], fill=(50, 52, 62))
    for n, col in enumerate(cols):
        J = bessel_j(n, xs)
        dr.line([(ox + x / 10 * (size - 1), ymap(v)) for x, v in zip(xs, J)], fill=col, width=2)
        for I in (1.0, 3.0, 5.0, 7.0, 9.0):
            up, uc = components(fm(1000, 100, I, 0.2), [1000 + n * 100])
            a = float(np.hypot(up[0], uc[0])) * np.sign(bessel_j(n, I))
            x0, y0 = ox + I / 10 * (size - 1), ymap(a)
            dr.ellipse([x0 - 3, y0 - 3, x0 + 3, y0 + 3], outline=(255, 255, 255))
    dr.text((ox, 284), "J0..J4 vs index; circles = measured", fill=(180, 180, 190))

    ox = 510
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    for row, (fc, ratio, col) in enumerate(((400, 1.0, (240, 180, 90)), (400, 0.25, (150, 220, 140)), (400, 1.1414, (120, 200, 240)))):
        x = fm(fc, fc * ratio, 3.0, 1.0)
        sp = np.abs(np.fft.rfft(x * np.hanning(len(x))))
        fr = np.fft.rfftfreq(len(x), 1 / SR)
        sp = sp / sp.max()
        base = 40 + (row + 1) * size / 3 - 6
        for f, a in zip(fr[fr < 2400], sp[fr < 2400]):
            if a > 0.02:
                xx = ox + 4 + f / 2400 * (size - 8)
                dr.line([(xx, base), (xx, base - a * (size / 3 - 14))], fill=col)
    dr.text((ox, 284), "ratio 1, 0.25 and 1.1414 (fc 400, I 3)", fill=(180, 180, 190))

    brass = fm(400, 400, 5.0, 1.0, index_env=BRASS) * BRASS(np.arange(SR) / SR)
    im.paste(to_img(spectrogram(brass, n=1024, hop=48, fmax=5000), (200, 130, 230), size), (755, 40))
    dr.text((755, 284), "brass: 400 Hz, ratio 1, index 5 x envelope", fill=(180, 180, 190))
    im.save(out)
    return im


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="fm_synthesis.png")
    ap.add_argument("--wav", help="also write the brass, woodwind, bassoon and clarinet notes here")
    a = ap.parse_args()
    bad = 0
    total = 0

    def check(ok, msg):
        nonlocal bad, total
        total += 1
        print(("OK   " if ok else "FAIL ") + msg)
        bad += not ok

    table = {(0, 1): 0.765, (1, 1): 0.440, (2, 1): 0.115, (0, 2): 0.224, (1, 2): 0.577, (2, 2): 0.353,
             (0, 3): -0.260, (1, 3): 0.339, (2, 3): 0.486}
    err = max(abs(bessel_j(n, x) - v) for (n, x), v in table.items())
    check(err < 0.0006, f"Bessel's integral reproduces the page's table (J0..J2 at index 1, 2, 3) to {err:.4f}")

    x = fm(1000, 100, 2.0, 1.0)
    ns = list(range(-6, 7))
    s, c = components(x, [1000 + n * 100 for n in ns])
    want = [(-1) ** abs(n) * bessel_j(abs(n), 2.0) if n < 0 else bessel_j(n, 2.0) for n in ns]
    check(np.abs(s - np.array(want)).max() < 1e-9 and np.abs(c).max() < 1e-9,
          f"the component at fc + n fm has amplitude J_n(I), and J_-n = (-1)^n J_n below the carrier (worst error {np.abs(s - np.array(want)).max():.1e})")

    worst = 1.0
    for I in (1, 2, 3, 5, 8, 10):
        xx = fm(2000, 50, I, 1.0)
        sp = np.abs(np.fft.rfft(xx)) ** 2
        fr = np.fft.rfftfreq(len(xx), 1 / SR)
        inside = sp[np.abs(fr - 2000) <= 50 * (I + 1) + 1].sum() / sp.sum()
        worst = min(worst, inside)
    check(worst > 0.98, f"Carson's rule: the band fc +- fm (I + 1) holds at least {worst * 100:.2f}% of the power for I = 1..10 (page: about 99%)")

    def on_grid(xx, step):
        sp = np.abs(np.fft.rfft(xx))
        fr = np.fft.rfftfreq(len(xx), 1 / SR)
        strong = fr[sp > sp.max() * 0.01]
        return np.all(np.abs(strong / step - np.round(strong / step)) < 1e-6)
    h1 = on_grid(fm(400, 400, 3.0, 1.0), 400)
    h2 = on_grid(fm(400, 100, 3.0, 1.0), 100)
    h3 = on_grid(fm(400, 400 * 1.1414, 3.0, 1.0), 20) or on_grid(fm(400, 400 * 1.1414, 3.0, 1.0), 400)
    check(h1 and h2 and not h3, "ratio 1 lands every component on multiples of 400 Hz, ratio 0.25 on multiples of 100 Hz, ratio 1.1414 on no 20 Hz or 400 Hz grid (inharmonic)")

    I = 3.0
    xr = fm(100, 100, I, 1.0)
    ks = list(range(1, 9))
    s, c = components(xr, [k * 100 for k in ks])
    pred = [bessel_j(k - 1, I) - (-1) ** (k + 1) * bessel_j(k + 1, I) for k in ks]
    check(np.abs(s - np.array(pred)).max() < 1e-9, f"fc = fm = 100 Hz: sidebands below 0 Hz fold back and subtract (sine), A_k = J_(k-1) - (-1)^(k+1) J_(k+1) (our algebra; worst error {np.abs(s - np.array(pred)).max():.1e})")

    t = np.arange(SR) / SR
    dev = 300.0
    inst = 1000 + dev * np.cos(2 * math.pi * 100 * (t + 0.5 / SR))
    phase_fm = 2 * math.pi * np.concatenate([[0.0], np.cumsum(inst)[:-1]]) / SR
    y_fm = np.sin(phase_fm)
    y_pm = np.sin(2 * math.pi * 1000 * t + (dev / 100) * np.sin(2 * math.pi * 100 * t))
    d = float(np.abs(y_fm - y_pm).max())
    check(d < 1e-3, f"frequency modulation with deviation 300 Hz, integrated sample by sample, is phase modulation with index 300/100 = 3 (DX7-style); max difference {d:.1e}")

    def off_harmonic(y, f0):
        y = y[SR // 2:]
        sp = np.abs(np.fft.rfft(y * np.hanning(len(y)))) ** 2
        fr = np.fft.rfftfreq(len(y), 1 / SR)
        near = np.abs(fr / f0 - np.round(fr / f0)) * f0 < 6
        return float(sp[~near].sum() / sp.sum())
    o_low, o_high = off_harmonic(feedback_fm(441, 0.8, 1.5), 441), off_harmonic(feedback_fm(441, 3.0, 1.5), 441)
    def h2(beta):
        y = feedback_fm(441, beta, 1.5)[SR // 2:SR // 2 + SR]
        sp = np.abs(np.fft.rfft(y))
        return float(sp[882] / sp[441])
    r05, r15 = h2(0.5), h2(1.5)
    check(o_low < 1e-6 and o_high > 0.1 and r05 < r15 and abs(r15 - 0.5) < 0.05,
          f"feedback FM: index 0.8 stays on harmonics (off-harmonic power {o_low:.1e}), index 3 turns noisy ({o_high:.2f}); "
          f"2nd/1st harmonic grows {r05:.3f} -> {r15:.3f} at index 1.5, a sawtooth's 1/2 (our measurement, one-sample feedback)")

    br = fm(400, 400, 5.0, 1.0, index_env=BRASS)
    frames = range(0, SR - 1024, 512)
    cent = []
    idx = []
    for i in frames:
        seg = br[i:i + 1024] * np.hanning(1024)
        sp = np.abs(np.fft.rfft(seg))
        fr = np.fft.rfftfreq(1024, 1 / SR)
        cent.append(float((fr * sp).sum() / sp.sum()))
        idx.append(float(BRASS((i + 512) / SR)))
    r = float(np.corrcoef(cent, idx)[0, 1])
    check(r > 0.9, f"Chowning's brass: brightness follows the index envelope (centroid vs envelope correlation {r:.3f})")

    tmp = tempfile.mkdtemp()
    wp = a.wav or os.path.join(tmp, "fm.wav")
    wood = envelope([0, 0, 6, 0.5, 10, 1, 90, 1, 100, 0])
    clar = envelope([0, 0, 25, 1, 75, 1, 100, 0])
    notes = [fm(400, 400, 5.0, 0.8, BRASS) * BRASS(np.linspace(0, 1, int(0.8 * SR))),
             fm(900, 300, 2.0, 0.8, wood) * wood(np.linspace(0, 1, int(0.8 * SR))),
             fm(500, 100, 1.5, 0.8, wood) * wood(np.linspace(0, 1, int(0.8 * SR))),
             fm(900, 600, 2.0, 0.8, clar) * clar(np.linspace(0, 1, int(0.8 * SR)))]
    y = write_wav(wp, np.concatenate(notes))
    back, sr = read_wav(wp)
    check(sr == SR and len(back) == len(y) and np.abs(back - y).max() <= 0.5 / 32767 + 1e-12,
          f"16-bit WAV round trip of brass, woodwind, bassoon and clarinet notes (the page's settings): {len(back)} samples")

    A = np.asarray(render(a.out), float)
    B = np.asarray(render(os.path.join(tmp, "b.png")), float)
    sd = float(A.mean(-1).std())
    check(np.array_equal(A, B) and sd > 10, f"render is deterministic and not blank (stddev {sd:.1f})")
    print(f"{total - bad}/{total} checks passed; wrote {a.out}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
