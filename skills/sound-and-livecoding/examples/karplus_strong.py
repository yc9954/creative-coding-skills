#!/usr/bin/env python3
"""Karplus-Strong plucked strings, offline in numpy (Web Audio's DelayNode cannot loop shorter than 128 frames,
so high notes need an AudioWorklet; this renders them to a WAV instead).

Ben Lynn's notes: fill the first N samples with noise, then y[n] = (y[n-N] + y[n-N-1]) / 2; it sounds like a
string plucked at fs / (N + 1/2), the averaging is a one-zero lowpass H(z) = (1 + z^-1)/2 whose response at
z = e^{2ia} is e^{-ia} cos a, so high partials die first; a loss factor rho < 1 shortens the note, a stretch
weight S (y = rho ((1 - S) y[n-N] + S y[n-N-1])) changes the decay, and an allpass C x[n] + x[n-1] - C y[n-1]
corrects the tuning. Julius Smith's Extended Karplus-Strong page adds a pick-position comb 1 - z^-floor(beta N + 1/2)
and a pick-direction lowpass (1 - p)/(1 - p z^-1) on the excitation. Wikipedia: the delay for a fundamental F0
is D = Fs / F0; the original used noise bursts and a gain below 1.

  python3 karplus_strong.py --out karplus_strong.png --wav pluck.wav

Our derivations, checked below: the loop delay with stretch S is N + S samples; each partial loses the factor
rho |(1 - S) + S e^{-i w}| per period; the tuning allpass with C = (1 - d)/(1 + d) adds about d samples at low
frequencies. No code copied.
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


def excitation(N, seed=0, beta=None, p=0.0):
    """Noise burst of N samples, zero mean; optional pick-position comb and pick-direction lowpass."""
    x = np.random.default_rng(seed).uniform(-1, 1, N)
    x -= x.mean()
    if beta is not None:
        m = int(math.floor(beta * N + 0.5))
        x = x - np.roll(x, m)                            # circular: the burst is one period of the loop
    if p > 0:
        y = np.zeros(N)
        prev = 0.0
        for i in range(N):
            prev = (1 - p) * x[i] + p * prev
            y[i] = prev
        x = y
    return x


def pluck(N, seconds, rho=0.996, S=0.5, seed=0, beta=None, p=0.0):
    """Block-vectorised loop: a block of N new samples needs only samples at least N back."""
    n = int(seconds * SR)
    y = np.zeros(n + N + 1)
    y[1:N + 1] = excitation(N, seed, beta, p)           # y[0] is the conventional y[-1] = 0
    i = N + 1
    while i < len(y):
        j = min(i + N, len(y))
        y[i:j] = rho * ((1 - S) * y[i - N:j - N] + S * y[i - N - 1:j - N - 1])
        i = j
    return y[1:n + 1]


def pluck_loop(N, seconds, rho=0.996, S=0.5, seed=0):
    """The same recurrence one sample at a time (reference for the vectorised version)."""
    n = int(seconds * SR)
    y = [0.0] + list(excitation(N, seed))
    for k in range(N + 1, n + 1):
        y.append(rho * ((1 - S) * y[k - N] + S * y[k - N - 1]))
    return np.array(y[1:n + 1])


def pluck_tuned(freq, seconds, rho=0.996, seed=0):
    """Hit an exact frequency: integer delay N plus the averager's half sample, the rest made up by a first-order
    allpass C x[n] + x[n-1] - C y[n-1] with C = (1 - d)/(1 + d) (d in [0.1, 1.1) to keep C away from -1)."""
    total = SR / freq
    N = int(math.floor(total - 0.5 - 0.1))
    d = total - 0.5 - N
    C = allpass_coef(d, 2 * math.pi * freq / SR)
    n = int(seconds * SR)
    buf = list(excitation(N, seed))
    out = []
    xa_prev = 0.0                               # allpass input one sample ago
    ya_prev = 0.0                               # allpass output one sample ago
    avg_prev = 0.0
    for k in range(n):
        v = buf[k]                               # read N samples back (buffer grows)
        out.append(v)
        a = 0.5 * (v + avg_prev)
        avg_prev = v
        ya = C * a + xa_prev - C * ya_prev
        xa_prev, ya_prev = a, ya
        buf.append(rho * ya)
    return np.array(out), N, d, C


def allpass_delay(C, w):
    """Phase delay in samples of (C + z^-1)/(1 + C z^-1) at angular frequency w."""
    z = np.exp(-1j * w)
    return -np.angle((C + z) / (1 + C * z)) / w


def allpass_coef(d, w):
    """C whose allpass has phase delay d at w: start from (1 - d)/(1 + d) (exact as w -> 0) and bisect."""
    lo, hi = -0.99, 0.99                                   # delay falls as C rises
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if allpass_delay(mid, w) > d:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def pitch(x, fmin=50, fmax=2000):
    """Rough fundamental from the autocorrelation, then the frequency that maximises the Hann-windowed DTFT
    magnitude near it (golden-section search). Parabolic autocorrelation interpolation alone is biased unless
    the period sits near a half sample."""
    f0 = pitch_ac(x, fmin, fmax)
    t = np.arange(len(x)) / SR
    xw = x * np.hanning(len(x))
    mag = lambda f: abs((xw * np.exp(-2j * math.pi * f * t)).sum())
    a, b = f0 * 0.99, f0 * 1.01
    g = (math.sqrt(5) - 1) / 2
    c, d = b - g * (b - a), a + g * (b - a)
    fc, fd = mag(c), mag(d)
    for _ in range(70):
        if fc > fd:
            b, d, fd = d, c, fc
            c = b - g * (b - a)
            fc = mag(c)
        else:
            a, c, fc = c, d, fd
            d = a + g * (b - a)
            fd = mag(d)
    return 0.5 * (a + b)


def pitch_ac(x, fmin=50, fmax=2000):
    """Fundamental by autocorrelation with parabolic peak refinement."""
    x = x - x.mean()
    n = len(x)
    F = np.fft.rfft(x, 2 * n)
    ac = np.fft.irfft(F * np.conj(F))[:n]
    lo, hi = int(SR / fmax), int(SR / fmin)
    k = lo + int(np.argmax(ac[lo:hi]))
    a, b, c = ac[k - 1], ac[k], ac[k + 1]
    return SR / (k + 0.5 * (a - c) / (a - 2 * b + c))


def partial_amp(x, f):
    """Amplitude of the component at f (least-squares fit of a sine and a cosine)."""
    t = np.arange(len(x)) / SR
    M = np.stack([np.sin(2 * math.pi * f * t), np.cos(2 * math.pi * f * t)], 1)
    c, *_ = np.linalg.lstsq(M, x, rcond=None)
    return float(np.hypot(*c))


def decay_per_period(x, f, period, frames=8, win=None):
    """Fit the log amplitude of partial f over successive windows; return the factor per period (in samples)."""
    win = win or int(4 * period)
    starts = np.arange(frames) * win
    amps = [partial_amp(x[s:s + win], f) for s in starts]
    slope = np.polyfit(starts, np.log(amps), 1)[0]
    return math.exp(slope * period)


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


def spectrogram(x, n=2048, hop=128, fmax=3000, rows=230):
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
    dr.text((20, 14), "Karplus-Strong: a noise burst circulating in a delay line through a two-point average sounds like a plucked string",
            fill=(200, 200, 210))
    N = 100
    x = pluck(N, 2.0)
    ox = 20
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    env = np.array([np.abs(c).max() for c in np.array_split(x, size)])
    for i, e in enumerate(env):
        dr.line([(ox + i, 40 + size / 2 - e * (size / 2 - 6)), (ox + i, 40 + size / 2 + e * (size / 2 - 6))], fill=(240, 180, 90))
    dr.text((ox, 284), f"N = {N}: {SR / (N + 0.5):.1f} Hz, 2 s, rho 0.996", fill=(180, 180, 190))

    im.paste(to_img(spectrogram(x), (120, 200, 240), size), (265, 40))
    dr.text((265, 284), "spectrogram: high partials die first", fill=(180, 180, 190))

    ox = 510
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    f0 = SR / (N + 0.5)
    period = N + 0.5
    for k, col in zip((1, 3, 6, 10), ((240, 180, 90), (150, 220, 140), (120, 200, 240), (200, 130, 230))):
        f = k * f0
        win = int(4 * period)
        pts = []
        for j in range(0, size, 4):
            s = int(j / size * (len(x) - win))
            a = partial_amp(x[s:s + win], f)
            pts.append((ox + j, min(40 + size - 2, 40 + size - 6 - (20 * math.log10(a + 1e-9) + 70) / 70 * (size - 12))))
        dr.line(pts, fill=col, width=2)
        pred = 0.996 * abs(math.cos(math.pi * f / SR))
        a0 = partial_amp(x[:win], f)
        line = [(ox + j, min(40 + size - 2, 40 + size - 6 - (20 * math.log10(a0 * pred ** (j / size * (len(x) - win) / period) + 1e-9) + 70) / 70 * (size - 12))) for j in range(0, size, 4)]
        dr.line(line, fill=(90, 90, 100), width=1)
    dr.text((ox, 284), "partials 1, 3, 6, 10 in dB; grey = predicted", fill=(180, 180, 190))

    ox = 755
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    for beta, col in ((None, (110, 110, 130)), (0.25, (240, 180, 90))):
        xb = pluck(N, 0.3, beta=beta, seed=3)
        amps = [partial_amp(xb[:int(6 * period)], k * f0) for k in range(1, 17)]
        mx = max(amps)
        for k, a in enumerate(amps, 1):
            x0 = ox + 8 + (k - 1) * (size - 16) / 16 + (5 if beta else 0)
            hgt = (20 * math.log10(a / mx + 1e-9) + 50) / 50 * (size - 16)
            dr.rectangle([x0, 40 + size - 8 - max(hgt, 0), x0 + 4, 40 + size - 8], fill=col)
    dr.text((ox, 284), "harmonics 1-16; gold: picked at 1/4", fill=(180, 180, 190))
    im.save(out)
    return im


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="karplus_strong.png")
    ap.add_argument("--wav", help="also write a short melody of tuned plucks here")
    a = ap.parse_args()
    bad = 0
    total = 0

    def check(ok, msg):
        nonlocal bad, total
        total += 1
        print(("OK   " if ok else "FAIL ") + msg)
        bad += not ok

    N = 100
    fv = pluck(N, 1.0)
    fl = pluck_loop(N, 1.0)
    check(np.abs(fv - fl).max() < 1e-12, f"block-vectorised loop equals the sample-by-sample recurrence (max difference {np.abs(fv - fl).max():.1e})")

    errs = []
    for n_ in (50, 100, 200):
        f = pitch(pluck(n_, 1.0, rho=0.999))
        errs.append(abs(f / (SR / (n_ + 0.5)) - 1))
    check(max(errs) < 0.001, f"pitch is fs / (N + 1/2) for N = 50, 100, 200 (worst relative error {max(errs):.1e})")

    fS = pitch(pluck(100, 1.0, rho=0.999, S=0.2))
    check(abs(fS / (SR / 100.2) - 1) < 0.001, f"stretch S = 0.2 moves the loop delay to N + S: {fS:.2f} Hz vs fs / 100.2 = {SR / 100.2:.2f} (our derivation)")

    x = pluck(N, 2.0)
    f0 = SR / (N + 0.5)
    pred = [0.996 * abs(math.cos(math.pi * k * f0 / SR)) for k in (1, 5, 10)]
    meas = [decay_per_period(x, k * f0, N + 0.5) for k in (1, 5, 10)]
    check(max(abs(m - p) for m, p in zip(meas, pred)) < 0.002,
          "each partial loses rho |cos(pi f / fs)| per period: " + ", ".join(f"k={k}: {m:.4f} vs {p:.4f}" for k, m, p in zip((1, 5, 10), meas, pred)))

    pS = 0.996 * abs(0.8 + 0.2 * np.exp(-1j * 2 * math.pi * 10 * f0 / SR))
    xs = pluck(N, 2.0, S=0.2)
    mS = decay_per_period(xs, 10 * SR / (N + 0.2), N + 0.2)
    check(abs(mS - pS) < 0.003, f"with S = 0.2 the 10th partial lasts longer: {mS:.4f} per period vs rho |0.8 + 0.2 e^-iw| = {pS:.4f} (S = 0.5 gives {pred[2]:.4f})")

    per = [float((x[i:i + N] ** 2).sum()) for i in range(N, len(x) - N, N)]
    check(all(b <= a * 1.02 for a, b in zip(per, per[1:])) and per[-1] < 0.05 * per[0],
          f"energy per period never grows (the loop gain stays below 1) and falls {per[0] / per[-1]:.0f}x over 2 s")

    period = N + 0.5
    xb = pluck(N, 0.3, beta=0.25, seed=3)
    x0 = pluck(N, 0.3, seed=3)
    amp = lambda sig, k: partial_amp(sig[:int(6 * period)], k * f0)
    r4 = amp(xb, 4) / np.mean([amp(xb, 3), amp(xb, 5)])
    r4_plain = amp(x0, 4) / np.mean([amp(x0, 3), amp(x0, 5)])
    check(r4 < 0.15 and r4_plain > 0.3, f"pick position 1/4 (comb 1 - z^-25 on the burst, applied circularly) nearly removes harmonic 4: {r4:.3f} of its neighbours vs {r4_plain:.2f} for a plain pluck")

    cent = lambda sig: float((np.fft.rfftfreq(len(sig), 1 / SR) * np.abs(np.fft.rfft(sig))).sum() / np.abs(np.fft.rfft(sig)).sum())
    c0, c1 = cent(pluck(N, 0.5, seed=4)), cent(pluck(N, 0.5, seed=4, p=0.6))
    check(c1 < 0.8 * c0, f"pick-direction lowpass p = 0.6 darkens the pluck: spectral centroid {c0:.0f} -> {c1:.0f} Hz")

    xt, Nt, d, C = pluck_tuned(440.0, 1.0, rho=0.999)
    ft = pitch(xt)
    fu = SR / (Nt + 0.5)
    check(abs(ft / 440 - 1) < 0.0002 and abs(fu / 440 - 1) > 0.005 and abs(allpass_delay((1 - d) / (1 + d), 1e-4) - d) < 1e-6,
          f"the allpass (C = {C:.4f} for d = {d:.3f} at 440 Hz; (1 - d)/(1 + d) = {(1 - d) / (1 + d):.4f} is exact only as f -> 0) tunes N = {Nt} to {ft:.3f} Hz; without it {fu:.2f} Hz (our derivation)")

    tmp = tempfile.mkdtemp()
    wp = a.wav or os.path.join(tmp, "pluck.wav")
    notes = [220.0, 261.63, 329.63, 392.0, 440.0, 523.25, 659.26, 880.0]
    mel = np.concatenate([pluck_tuned(f, 0.45, rho=0.995, seed=i)[0] for i, f in enumerate(notes)])
    y = write_wav(wp, mel)
    back, sr = read_wav(wp)
    check(sr == SR and len(back) == len(y) and np.abs(back - y).max() <= 0.5 / 32767 + 1e-12, f"16-bit WAV round trip of an 8-note melody: {len(back)} samples")

    A = np.asarray(render(a.out), float)
    B = np.asarray(render(os.path.join(tmp, "b.png")), float)
    sd = float(A.mean(-1).std())
    check(np.array_equal(A, B) and sd > 10, f"render is deterministic and not blank (stddev {sd:.1f})")
    print(f"{total - bad}/{total} checks passed; wrote {a.out}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
