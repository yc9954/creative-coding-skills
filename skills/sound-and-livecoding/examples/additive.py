#!/usr/bin/env python3
"""Additive synthesis: build a timbre by summing sine partials, each with its own frequency, amplitude and envelope.

From the sources: Wikipedia ("a sound synthesis technique that creates timbre by adding sine waves together";
harmonic partials sit on integer multiples of a fundamental, inharmonic ones such as a bell's do not; envelopes
should move slowly next to the partial spacing; an inverse FFT can synthesise bin-centred partials at once;
McAulay-Quatieri analysis turns a sound back into partials). The CCRMA guide lists Risset's bell as 11 partials
at ratios .56 .563 .92 .923 1.19 1.7 2 2.74 3 3.74 4.07 with amplitudes 1 2/3 1 1.8 8/3 1.46 4/3 4/3 1 4/3 1,
higher partials shorter, and harmonic tables for square, sawtooth and triangle. Puckette's book builds the same
bell from 11 partials with frequency f p + d and a quartic attack-decay envelope.

Two findings recorded by the checks: the CCRMA triangle table gives 0.20408 for harmonic 7 where 1/49 = 0.020408,
and its all-positive signs make a different wave from a triangle, which needs alternating signs.

numpy + Pillow + the standard library.

  python3 additive.py --out additive.png --wav bell.wav

No code copied (the guide's examples are Scheme for Snd); written fresh in numpy.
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

BELL_RATIOS = [0.56, 0.563, 0.92, 0.923, 1.19, 1.7, 2.0, 2.74, 3.0, 3.74, 4.07]
BELL_AMPS = [1, 2 / 3, 1, 1.8, 8 / 3, 1.46, 4 / 3, 4 / 3, 1, 4 / 3, 1]


def bank(freqs, amps, t, phases=None):
    """Oscillator bank: sum of a_k sin(2 pi f_k t + phi_k); amps may be arrays over t (envelopes)."""
    out = np.zeros_like(t)
    phases = np.zeros(len(freqs)) if phases is None else phases
    for f, a, p in zip(freqs, amps, phases):
        out += a * np.sin(2 * math.pi * f * t + p)
    return out


def series(kind, f0, t, nyquist=SR / 2):
    """Band-limited classic waves from their Fourier series, every harmonic below Nyquist."""
    n = np.arange(1, int(nyquist // f0) + 1)
    if kind == "saw":
        a = 2 / math.pi * (-1.0) ** (n + 1) / n
    elif kind == "square":
        a = np.where(n % 2 == 1, 4 / (math.pi * n), 0.0)
    elif kind == "triangle":
        a = np.where(n % 2 == 1, 8 / math.pi ** 2 * (-1.0) ** ((n - 1) // 2) / n ** 2, 0.0)
    return bank(n * f0, a, t)


def naive(kind, f0, t):
    ph = (f0 * t) % 1.0
    if kind == "saw":
        return 2 * ((ph + 0.5) % 1.0) - 1
    if kind == "square":
        return np.where(ph < 0.5, 1.0, -1.0)
    return 1 - 4 * np.abs(((ph + 0.25) % 1.0) - 0.5)


def bell(f, dur, t):
    """Risset's bell from the CCRMA ratios and amplitudes: partial k lasts dur (11 - k)/11 with an exponential
    decay to -60 dB and a 5 ms attack."""
    out = np.zeros_like(t)
    for k, (r, a) in enumerate(zip(BELL_RATIOS, BELL_AMPS)):
        d = dur * (11 - k) / 11
        e = np.where(t < 0.005, t / 0.005, np.exp(-6.91 * (t - 0.005) / d))
        out += a * e * np.sin(2 * math.pi * f * r * t)
    return out / sum(BELL_AMPS)


def analytic_env(x):
    X = np.fft.fft(x)
    h = np.zeros(len(x))
    h[0] = 1
    h[1:(len(x) + 1) // 2] = 2
    if len(x) % 2 == 0:
        h[len(x) // 2] = 1
    return np.abs(np.fft.ifft(X * h))


def band(x, lo, hi):
    X = np.fft.rfft(x)
    fr = np.fft.rfftfreq(len(x), 1 / SR)
    X[(fr < lo) | (fr > hi)] = 0
    return np.fft.irfft(X, len(x))


def peaks(x, lo, hi, count):
    """Strongest `count` local maxima of the Hann-windowed spectrum between lo and hi, refined parabolically."""
    nfft = 1 << 20
    sp = np.abs(np.fft.rfft(x * np.hanning(len(x)), nfft))
    fr = np.fft.rfftfreq(nfft, 1 / SR)
    idx = np.where((fr > lo) & (fr < hi))[0]
    loc = idx[(sp[idx] > sp[idx - 1]) & (sp[idx] >= sp[idx + 1])]
    loc = loc[np.argsort(sp[loc])[::-1][:count]]
    out = []
    for k in loc:
        a, b, c = np.log(sp[k - 1:k + 2])
        out.append(fr[k] + 0.5 * (a - c) / (a - 2 * b + c) * (fr[1] - fr[0]))
    return np.sort(out)


def gibbs_constant(m=200000):
    """(2/pi) Si(pi), the limit of a square wave partial sum's peak (Wilbraham-Gibbs), by the midpoint rule."""
    x = (np.arange(m) + 0.5) * math.pi / m
    return 2 / math.pi * float(np.sum(np.sin(x) / x) * math.pi / m)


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


def spectrogram(x, n=4096, hop=256, fmax=2400):
    win = np.hanning(n)
    S = np.array([np.abs(np.fft.rfft(x[i:i + n] * win)) for i in range(0, len(x) - n, hop)]).T
    fr = np.fft.rfftfreq(n, 1 / SR)
    S = S[fr <= fmax][::-1]
    db = 20 * np.log10(S / S.max() + 1e-9)
    return np.clip((db + 70) / 70, 0, 1)


def to_img(v, colour, size):
    rgb = np.array(BG, float)[None, None] * (1 - v[..., None]) + np.array(colour, float)[None, None] * v[..., None]
    return Image.fromarray(rgb.astype(np.uint8)).resize((size, size), Image.LANCZOS)


def render(out, size=230):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Additive synthesis: sums of sine partials - Fourier series, band limiting, Risset's bell",
            fill=(200, 200, 210))
    ox = 20
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    t = np.linspace(0, 2, 800, endpoint=False)
    cols = [(120, 200, 240), (150, 220, 140), (240, 180, 90), (200, 130, 230)]
    for N, col in zip((1, 3, 9, 41), cols):
        y = series("square", 1.0, t, nyquist=N + 0.5)
        dr.line([(ox + 4 + u / 2 * (size - 8), 40 + size / 2 - v * (size / 2 - 22)) for u, v in zip(t, y)], fill=col)
    dr.text((ox, 284), "square from 1, 2, 5, 21 odd harmonics", fill=(180, 180, 190))

    ox = 265
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    tt = np.arange(SR) / SR
    for x, col, off in ((naive("saw", 1760, tt), (230, 110, 100), 0), (series("saw", 1760, tt), (150, 220, 140), 0)):
        sp = np.abs(np.fft.rfft(x * np.hanning(SR)))
        db = np.clip(20 * np.log10(sp / sp.max() + 1e-12), -120, 0)
        fr = np.fft.rfftfreq(SR, 1 / SR)
        xs = ox + fr[::6] / (SR / 2) * (size - 1)
        dr.line(list(zip(xs, 44 - db[::6] / 120 * (size - 8))), fill=col)
    dr.text((ox, 284), "1760 Hz saw: naive (red) vs additive", fill=(180, 180, 190))

    b = bell(500, 4.0, np.arange(int(4.5 * SR)) / SR)
    im.paste(to_img(spectrogram(b), (240, 180, 90), size), (510, 40))
    dr.text((510, 284), "Risset bell at 500 Hz, 4 s", fill=(180, 180, 190))

    ox = 755
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    sl = slice(int(0.1 * SR), int(2.6 * SR))
    for row, ((lo, hi), col) in enumerate((((270, 290), (120, 200, 240)), ((450, 470), (200, 130, 230)))):
        e = analytic_env(band(b, lo, hi))[sl]
        i = np.arange(len(e))
        e = e / np.exp(np.polyval(np.polyfit(i, np.log(e + 1e-12), 1), i))
        e = e / e.max()
        top = 40 + row * size / 2 + 8
        dr.line([(ox + 4 + u / len(e) * (size - 8), top + (1 - v) * (size / 2 - 20)) for u, v in zip(i[::150], e[::150])], fill=col, width=2)
    dr.text((ox, 284), "pair envelopes / decay: 1.5 Hz beats", fill=(180, 180, 190))
    im.save(out)
    return im


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="additive.png")
    ap.add_argument("--wav", help="also write a band-limited saw, square, triangle and three bells here")
    a = ap.parse_args()
    bad = 0
    total = 0

    def check(ok, msg):
        nonlocal bad, total
        total += 1
        print(("OK   " if ok else "FAIL ") + msg)
        bad += not ok

    t = np.linspace(0, 1, 20000, endpoint=False)
    errs = {}
    for kind in ("saw", "square", "triangle"):
        ref = naive(kind, 1.0, t)
        errs[kind] = [float(np.sqrt(np.mean((series(kind, 1.0, t, nyquist=N + 0.5) - ref) ** 2))) for N in (16, 64, 256)]
    slope = {k: math.log(v[0] / v[2]) / math.log(16) for k, v in errs.items()}
    check(abs(slope["saw"] - 0.5) < 0.05 and abs(slope["square"] - 0.5) < 0.05 and abs(slope["triangle"] - 1.5) < 0.1,
          "Fourier series converge to the waves: RMS error falls as N^-" + f"{slope['saw']:.2f} (saw), N^-{slope['square']:.2f} (square), "
          f"N^-{slope['triangle']:.2f} (triangle): jumps converge slowly, corners fast")

    g = gibbs_constant()
    tt = np.linspace(0, 0.02, 20001)
    peak = float(series("square", 1.0, tt, nyquist=2000.5).max())
    check(abs(g - 1.178980) < 1e-5 and abs(peak - g) < 2e-3,
          f"Gibbs: the square's partial sum peaks at {peak:.4f} with 1000 odd harmonics; (2/pi) Si(pi) = {g:.6f}, "
          f"an overshoot of {(g - 1) / 2 * 100:.2f}% of the jump that never goes away")

    tt = np.arange(SR) / SR
    def off_grid(x, f0):
        sp = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
        fr = np.fft.rfftfreq(len(x), 1 / SR)
        near = np.abs(fr / f0 - np.round(fr / f0)) * f0 < 8
        return float(sp[~near].sum() / sp.sum())
    o_naive, o_add = off_grid(naive("saw", 1760, tt), 1760), off_grid(series("saw", 1760, tt), 1760)
    check(o_naive > 1e-3 and o_add < 1e-10, f"a naive 1760 Hz sawtooth aliases ({o_naive * 100:.2f}% of power off the harmonic grid); "
          f"the additive one stops at harmonic {int(SR / 2 // 1760)} and has {o_add:.1e}")

    ccrma = {1: 1, 3: 0.1111, 5: 0.04, 7: 0.20408}
    ok_tab = all(abs(ccrma[n] - 1 / n ** 2) < 1e-4 for n in (1, 3, 5))
    typo = abs(ccrma[7] - 10 / 49) < 1e-5 and abs(1 / 49 - 0.020408) < 1e-6
    tq = np.linspace(0, 1, 4000, endpoint=False)
    alt = bank([1, 3, 5, 7], [1, -1 / 9, 1 / 25, -1 / 49], tq)
    pos = bank([1, 3, 5, 7], [1, 1 / 9, 1 / 25, 1 / 49], tq)
    tri = naive("triangle", 1.0, tq) * math.pi ** 2 / 8
    e_alt = float(np.abs(alt - tri).max())
    e_pos = float(np.abs(pos - tri).max())
    tail = sum(1 / k ** 2 for k in range(9, 200001, 2))
    check(ok_tab and typo and abs(e_alt - tail) < 0.002 and e_pos > 0.15,
          f"CCRMA triangle table: 1, .1111, .04 are 1/n^2, but harmonic 7 reads 0.20408 (1/49 = 0.020408); signs must alternate: "
          f"+-+- odd harmonics 1..7 reach the triangle within {e_alt:.3f} (the missing tail, sum 1/n^2 from 9, is {tail:.3f}), all-positive ones miss by {e_pos:.3f}")

    n = np.arange(1, 13)
    amps = 1 / n
    t1 = np.arange(SR) / SR
    rng = np.random.default_rng(1)
    x0 = bank(n * 100, amps, t1)
    xr = bank(n * 100, amps, t1, phases=rng.uniform(0, 2 * math.pi, 12))
    s0, sr_ = np.abs(np.fft.rfft(x0)), np.abs(np.fft.rfft(xr))
    crest = (np.abs(x0).max() / np.sqrt(np.mean(x0 ** 2)), np.abs(xr).max() / np.sqrt(np.mean(xr ** 2)))
    check(np.abs(s0 - sr_).max() < 1e-8 * s0.max() and abs(crest[0] - crest[1]) > 0.2,
          f"phases change the wave, not the spectrum: same 12 magnitudes, crest factor {crest[0]:.2f} (sine phases) vs {crest[1]:.2f} (random)")

    N = 4096
    ks = np.array([37, 74, 111, 150, 333])
    am = np.array([1.0, 0.5, 0.33, 0.2, 0.1])
    ph = np.array([0.0, 1.0, 2.0, 0.5, 2.5])
    X = np.zeros(N // 2 + 1, complex)
    X[ks] = am * N / 2 * np.exp(1j * (ph - math.pi / 2))
    y_ifft = np.fft.irfft(X, N)
    y_bank = bank(ks * SR / N, am, np.arange(N) / SR, phases=ph)
    e = float(np.abs(y_ifft - y_bank).max())
    check(e < 1e-12, f"inverse-FFT synthesis: one 4096-point IFFT equals the 5-oscillator bank for bin-centred partials (max difference {e:.1e})")

    f = 500.0
    tb = np.arange(int(4.5 * SR)) / SR
    b = bell(f, 4.0, tb)
    beats = []
    for lo, hi in ((270, 290), (450, 470)):
        env_ = analytic_env(band(b, lo, hi))[int(0.1 * SR):int(2.0 * SR)]
        env_ = env_ / np.exp(np.polyval(np.polyfit(np.arange(len(env_)), np.log(env_ + 1e-12), 1), np.arange(len(env_))))
        sp = np.abs(np.fft.rfft((env_ - env_.mean()) * np.hanning(len(env_)), 1 << 20))
        fr = np.fft.rfftfreq(1 << 20, 1 / SR)
        m = (fr > 0.3) & (fr < 5)
        beats.append(float(fr[m][np.argmax(sp[m])]))
    check(all(abs(bt - 0.003 * f) < 0.05 for bt in beats),
          f"Risset's close pairs beat at 0.003 f: .56/.563 and .92/.923 at 500 Hz swell at {beats[0]:.2f} and {beats[1]:.2f} Hz (1.50 predicted)")

    def centroid(x):
        sp = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
        fr = np.fft.rfftfreq(len(x), 1 / SR)
        return float((fr * sp).sum() / sp.sum())
    c_early, c_late = centroid(b[int(0.05 * SR):int(0.55 * SR)]), centroid(b[int(2.5 * SR):int(3.0 * SR)])
    check(c_early > 1.3 * c_late, f"higher partials die sooner, so the bell darkens: centroid {c_early:.0f} Hz at 0.05 s, {c_late:.0f} Hz at 2.5 s")

    steady = bank(np.array(BELL_RATIOS) * 1000, BELL_AMPS, np.arange(4 * SR) / SR)
    found = peaks(steady, 400, 4500, 11)
    want = np.sort(np.array(BELL_RATIOS) * 1000)
    err = float(np.abs(found - want).max())
    check(len(found) == 11 and err < 0.05, f"analysis back to partials: 11 spectral peaks of a 4 s steady bell at 1 kHz match the ratios within {err:.3f} Hz (3 Hz apart pairs resolved)")

    tmp = tempfile.mkdtemp()
    wp = a.wav or os.path.join(tmp, "a.wav")
    t2 = np.arange(SR) / SR
    parts = [series(k, 220, t2) * np.minimum(1, np.minimum(t2, 1 - t2) / 0.02) for k in ("saw", "square", "triangle")]
    parts += [bell(fb, 3.0, np.arange(int(3.2 * SR)) / SR) for fb in (400, 600, 900)]
    y = write_wav(wp, np.concatenate([p / np.abs(p).max() for p in parts]))
    back, sr = read_wav(wp)
    check(sr == SR and len(back) == len(y) and np.abs(back - y).max() <= 0.5 / 32767 + 1e-12,
          f"16-bit WAV round trip of three band-limited waves and three bells: {len(back)} samples")

    A = np.asarray(render(a.out), float)
    B = np.asarray(render(os.path.join(tmp, "b.png")), float)
    sd = float(A.mean(-1).std())
    check(np.array_equal(A, B) and sd > 10, f"render is deterministic and not blank (stddev {sd:.1f})")
    print(f"{total - bad}/{total} checks passed; wrote {a.out}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
