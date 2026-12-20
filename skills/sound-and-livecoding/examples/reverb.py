#!/usr/bin/env python3
"""Artificial reverberation: Schroeder allpasses and combs, JCRev, and a feedback delay network (FDN) tuned to a
decay time, with frequency-dependent decay.

From Julius O. Smith's CCRMA reverb material: T60 is the time to decay by 60 dB; a delay line of M samples gets
gain g = 10^(-3 M / (fs T60)); a lossless prototype uses an orthogonal feedback matrix such as the Householder
reflection A = I - (2/N) u u^T (multiply-free when N is a power of 2), so all poles sit on the unit circle; the
Schroeder allpass is (g + z^-N) / (1 + g z^-N) with g typically 0.7, and its impulse response differs from a
feedback comb's by one echo; delay lengths should be mutually prime; late reverb wants 1000+ echoes per second
and at least 0.15 t60 fs samples of total delay (mode density); JCRev chains three allpasses (0.7; 1051, 337, 113)
into four combs (0.733/4999, 0.742/4799, 0.715/5399, 0.697/5801); Jot's first-order tonal correction lets high
frequencies die sooner. Freeverb (public domain, Jezar) uses eight filtered-feedback combs and four allpasses.

numpy + Pillow + the standard library.

  python3 reverb.py --out reverb.png --wav reverb.wav

No code copied; written fresh from the formulas above.
"""
import argparse
import math
import os
import sys
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw

SR = 44100
BG = (14, 15, 20)
DELAYS8 = [1327, 1559, 1801, 2039, 2297, 2557, 2851, 3089]


def allpass(x, M, g):
    """Schroeder allpass (g + z^-M) / (1 + g z^-M), direct form: v = x - g v[n-M], y = g v + v[n-M]."""
    v = np.zeros(len(x) + M)
    y = np.empty(len(x))
    for n in range(len(x)):
        d = v[n]
        vn = x[n] - g * d
        v[n + M] = vn
        y[n] = g * vn + d
    return y


def comb(x, M, g):
    """Feedback comb 1 / (1 - g z^-M): every M samples the echo returns scaled by g."""
    y = np.array(x, float)
    for n in range(M, len(y)):
        y[n] += g * y[n - M]
    return y


def jcrev(x):
    y = x
    for M in (1051, 337, 113):
        y = allpass(y, M, 0.7)
    out = np.zeros(len(x))
    for g, M in ((0.733, 4999), (0.742, 4799), (0.715, 5399), (0.697, 5801)):
        out += comb(y, M, g)
    return out / 4


def householder(N):
    return np.eye(N) - 2.0 / N * np.ones((N, N))


def gains_for(T60, delays, fs=SR):
    return [10 ** (-3 * M / (fs * T60)) for M in delays]


def fdn(x, delays, T60=None, T60_nyq=None, lossless=False, taps=None, fs=SR, return_state=False):
    """N-line FDN with a Householder matrix. Per line: optional one-pole loss filter b0 / (1 - p z^-1) whose
    gain is 10^(-3M/(fs T60)) at DC and 10^(-3M/(fs T60_nyq)) at Nyquist (our solve of Jot's condition).
    Output = sum of line outputs with signs `taps` (default all +1)."""
    N = len(delays)
    if lossless:
        g0 = gp = [1.0] * N
    else:
        g0 = gains_for(T60, delays, fs)
        gp = gains_for(T60_nyq or T60, delays, fs)
    p = [(a - b) / (a + b) for a, b in zip(g0, gp)]
    b0 = [a * (1 - q) for a, q in zip(g0, p)]
    taps = [1.0] * N if taps is None else taps
    bufs = [[0.0] * M for M in delays]
    idx = [0] * N
    lp = [0.0] * N
    out = np.empty(len(x))
    c = 2.0 / N
    xs = x.tolist()
    for n in range(len(xs)):
        outs = []
        for i in range(N):
            v = bufs[i][idx[i]]
            lp[i] = b0[i] * v + p[i] * lp[i]
            outs.append(lp[i])
        s = 0.0
        for i in range(N):
            s += taps[i] * outs[i]
        out[n] = s
        xn = xs[n]
        sh = xn - c * sum(outs)          # Householder: A v = v - (2/N) (sum v) 1, so no matrix product
        for i in range(N):
            bufs[i][idx[i]] = sh + outs[i]
            idx[i] += 1
            if idx[i] == delays[i]:
                idx[i] = 0
    if return_state:
        return out, bufs
    return out


def edc_db(h):
    """Energy decay curve: energy remaining after each sample (backward sum), in dB."""
    e = np.cumsum((h ** 2)[::-1])[::-1]
    return 10 * np.log10(e / e[0] + 1e-300)


def t60_from_edc(h, fs=SR, lo=-5.0, hi=-35.0):
    """Fit a line to the EDC between -5 and -35 dB and extrapolate to -60 dB."""
    d = edc_db(h)
    i = np.where((d <= lo) & (d >= hi))[0]
    slope = np.polyfit(i / fs, d[i], 1)[0]
    return -60.0 / slope


def bandpass(x, lo, hi, fs=SR):
    """Zero-phase band filter with a Hann-shaped gain over log frequency from lo to hi. A brick-wall band would
    ring for seconds (sinc tails) and fake a long decay in the low bands."""
    X = np.fft.rfft(x)
    fr = np.fft.rfftfreq(len(x), 1 / fs)
    u = (np.log(np.maximum(fr, 1e-9)) - math.log(lo)) / (math.log(hi) - math.log(lo))
    w = np.where((u > 0) & (u < 1), 0.5 - 0.5 * np.cos(2 * math.pi * np.clip(u, 0, 1)), 0.0)
    return np.fft.irfft(X * w, len(x))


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


def spectrogram(x, n=1024, hop=256, fmax=12000):
    win = np.hanning(n)
    S = np.array([np.abs(np.fft.rfft(x[i:i + n] * win)) for i in range(0, len(x) - n, hop)]).T
    fr = np.fft.rfftfreq(n, 1 / SR)
    S = S[fr <= fmax][::-1]
    db = 20 * np.log10(S / S.max() + 1e-9)
    return np.clip((db + 70) / 70, 0, 1)


def to_img(v, colour, size):
    rgb = np.array(BG, float)[None, None] * (1 - v[..., None]) + np.array(colour, float)[None, None] * v[..., None]
    return Image.fromarray(rgb.astype(np.uint8)).resize((size, size), Image.LANCZOS)


def dry_hits(seconds=2.5, seed=1):
    """Three short noise clicks: the dry signal to send into the reverb."""
    rng = np.random.default_rng(seed)
    x = np.zeros(int(seconds * SR))
    for t in (0.05, 0.3, 0.55):
        i = int(t * SR)
        n = int(0.01 * SR)
        x[i:i + n] += rng.standard_normal(n) * np.exp(-np.arange(n) / (0.002 * SR))
    return x


def render(out, size=230):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Reverb: Schroeder allpass vs comb, an 8-line Householder FDN tuned by T60, high frequencies dying sooner",
            fill=(200, 200, 210))
    ox = 20
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    imp = np.zeros(1 << 14)
    imp[0] = 1
    for h, col, off in ((comb(imp, 37, 0.7), (230, 110, 100), 0), (allpass(imp, 37, 0.7), (150, 220, 140), 0)):
        sp = np.abs(np.fft.rfft(h))[:1200]
        db = 20 * np.log10(sp)
        xs = np.linspace(ox + 4, ox + size - 4, len(db))
        dr.line(list(zip(xs, 40 + size / 2 - db * (size / 2 - 10) / 12)), fill=col)
    dr.text((ox, 284), "comb (red) vs allpass (green), g 0.7", fill=(180, 180, 190))

    ox = 265
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    imp = np.zeros(int(2.0 * SR))
    imp[0] = 1
    for T, col in ((0.6, (120, 200, 240)), (1.5, (240, 180, 90))):
        h = fdn(imp, DELAYS8, T60=T)
        d = edc_db(h)
        env = 10 * np.log10(np.maximum(h ** 2, 1e-30))
        xs = np.linspace(ox + 4, ox + size - 4, len(d))
        step = 40
        dr.point([(xs[i], 44 - max(env[i] - 0, -80) / 80 * (size - 8)) for i in range(0, len(env), step)], fill=tuple(c // 2 for c in col))
        dr.line([(xs[i], 44 - max(d[i], -80) / 80 * (size - 8)) for i in range(0, len(d), step)], fill=col, width=2)
        dr.line([(ox + 4, 44), (ox + 4 + T / 2.0 * (size - 8), 44 + 60 / 80 * (size - 8))], fill=(90, 90, 100))
    dr.text((ox, 284), "energy decay, T60 0.6 and 1.5 s (dB)", fill=(180, 180, 190))

    wet = fdn(dry_hits(), DELAYS8, T60=2.0, T60_nyq=0.4)
    im.paste(to_img(spectrogram(wet), (200, 130, 230), size), (510, 40))
    dr.text((510, 284), "clicks in, T60 2 s low / 0.4 s high", fill=(180, 180, 190))

    ox = 755
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    imp = np.zeros(int(0.5 * SR))
    imp[0] = 1
    for h, col in ((fdn(imp, DELAYS8, lossless=True), (150, 220, 140)), (jcrev(imp), (240, 180, 90))):
        nz = np.abs(h) > 1e-12
        win = int(0.01 * SR)
        dens = [nz[i:i + win].sum() / 0.01 for i in range(0, len(h) - win, win)]
        xs = np.linspace(ox + 4, ox + size - 4, len(dens))
        dr.line([(a, 40 + size - 6 - min(math.log10(max(b, 1)), 4.7) / 4.7 * (size - 14)) for a, b in zip(xs, dens)], fill=col, width=2)
    yk = 40 + size - 6 - 3 / 4.7 * (size - 14)
    dr.line([(ox + 4, yk), (ox + size - 4, yk)], fill=(90, 90, 100))
    dr.text((ox, 284), "echoes/s (log), line = 1000/s; FDN, JCRev", fill=(180, 180, 190))
    im.save(out)
    return im


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="reverb.png")
    ap.add_argument("--wav", help="also write the dry clicks, the FDN reverb and JCRev here")
    a = ap.parse_args()
    bad = 0
    total = 0

    def check(ok, msg):
        nonlocal bad, total
        total += 1
        print(("OK   " if ok else "FAIL ") + msg)
        bad += not ok

    imp = np.zeros(1 << 16)
    imp[0] = 1
    h_ap = allpass(imp, 37, 0.7)
    mag = np.abs(np.fft.rfft(h_ap))
    energy = float((h_ap ** 2).sum())
    check(np.abs(mag - 1).max() < 1e-9 and abs(energy - 1) < 1e-9 and abs(h_ap[0] - 0.7) < 1e-12
          and abs(h_ap[37] - (1 - 0.49)) < 1e-12 and abs(h_ap[74] - 0.51 * -0.7) < 1e-12,
          f"Schroeder allpass (0.7 + z^-37)/(1 + 0.7 z^-37): |H| = 1 within {np.abs(mag - 1).max():.0e}, energy {energy:.9f}, "
          f"taps g = 0.7 at 0, then (1 - g^2)(-g)^(k-1) every 37 samples (our algebra)")

    h_c = comb(imp, 37, -0.7)
    rebuilt = imp / 0.7 - (1 - 0.49) / 0.7 * h_c
    check(np.abs(rebuilt - h_ap).max() < 1e-12,
          "allpass = (1/g) x direct sound - ((1 - g^2)/g) x the feedback comb 1/(1 + g z^-N): they differ by one echo, the impulse at 0 (our algebra)")

    sp = np.abs(np.fft.rfft(comb(imp, 37, 0.7)))
    ratio = sp.max() / sp.min()
    check(abs(ratio - 1.7 / 0.3) < 1e-6, f"a feedback comb colours: peaks every fs/37 = {SR / 37:.1f} Hz, peak/trough {ratio:.3f} = (1 + g)/(1 - g) for g 0.7")

    A = householder(8)
    orth = float(np.abs(A @ A.T - np.eye(8)).max())
    vals = sorted(set(np.round(A.ravel(), 12)))
    x0 = np.zeros(int(0.3 * SR))
    x0[:300] = np.random.default_rng(3).standard_normal(300)
    _, st1 = fdn(x0[:int(0.1 * SR)], DELAYS8, lossless=True, return_state=True)
    _, st2 = fdn(np.r_[x0[:int(0.1 * SR)], np.zeros(int(0.2 * SR))], DELAYS8, lossless=True, return_state=True)
    e1 = sum(sum(v * v for v in b) for b in st1)
    e2 = sum(sum(v * v for v in b) for b in st2)
    check(orth < 1e-15 and vals == [-0.25, 0.75] and abs(e2 / e1 - 1) < 1e-9,
          f"Householder I - (2/8) 1 1^T is orthogonal ({orth:.0e}) with entries -0.25 and 0.75 only (shift-and-add for N = 8); "
          f"lossless FDN keeps the energy in its delay lines: {e2 / e1:.12f} of it after 0.2 s more")

    imp = np.zeros(int(3.5 * SR))
    imp[0] = 1
    res = []
    for T in (0.6, 1.5, 2.5):
        h = fdn(imp[:int((T * 1.4 + 0.3) * SR)], DELAYS8, T60=T)
        res.append((T, t60_from_edc(h)))
    check(all(abs(m / T - 1) < 0.05 for T, m in res),
          "g = 10^(-3M/(fs T60)) per line sets the decay: measured T60 " + ", ".join(f"{m:.3f} s for {T}" for T, m in res)
          + " (EDC fit -5..-35 dB)")

    h = fdn(imp[:int(2.5 * SR)], DELAYS8, T60=1.8, T60_nyq=0.45)
    lo_t, hi_t = t60_from_edc(bandpass(h, 100, 500)), t60_from_edc(bandpass(h, 9000, 12000))
    z = np.exp(1j * 2 * math.pi * 10500 / SR)
    g0, gp = gains_for(1.8, [2000])[0], gains_for(0.45, [2000])[0]
    p = (g0 - gp) / (g0 + gp)
    gm = abs(g0 * (1 - p) / (1 - p / z))
    pred_hi = -3 * 2000 / (SR * math.log10(gm))
    check(abs(lo_t / 1.8 - 1) < 0.1 and abs(hi_t / pred_hi - 1) < 0.15 and hi_t < lo_t / 2,
          f"one-pole loss filters per line (DC T60 1.8 s, Nyquist 0.45 s): 100-500 Hz decays in {lo_t:.2f} s, 9-12 kHz in {hi_t:.2f} s "
          f"(predicted {pred_hi:.2f} at 10.5 kHz)")

    imp = np.zeros(int(0.6 * SR))
    imp[0] = 1
    hf = fdn(imp, DELAYS8, lossless=True)
    nz = np.abs(hf) > 1e-12
    def dens(h_nz, t0, t1):
        return h_nz[int(t0 * SR):int(t1 * SR)].sum() / (t1 - t0)
    d1, d2, d3 = dens(nz, 0.0, 0.05), dens(nz, 0.1, 0.15), dens(nz, 0.4, 0.45)
    check(d1 < d2 < d3 and d3 > 10000, f"echo density grows: {d1:.0f}, {d2:.0f}, {d3:.0f} echoes/s at 0, 0.1, 0.4 s "
          "(Schroeder: 1000+/s for late reverb, 10,000+ for impulsive sounds)")

    total_delay = sum(DELAYS8)
    check(total_delay >= 0.15 * 2.5 * SR and all(math.gcd(a_, b_) == 1 for i, a_ in enumerate(DELAYS8) for b_ in DELAYS8[i + 1:]),
          f"delays {DELAYS8} are pairwise coprime and total {total_delay} samples >= 0.15 t60 fs = {0.15 * 2.5 * SR:.0f} for T60 2.5 s")

    hj = jcrev(np.r_[1.0, np.zeros(int(4.0 * SR))])
    tj = t60_from_edc(hj)
    pred = [-3 * M / (SR * math.log10(g)) for g, M in ((0.733, 4999), (0.742, 4799), (0.715, 5399), (0.697, 5801))]
    ff = np.zeros(int(1.0 * SR))
    ff[0] = 1
    y = ff
    for M in (1051, 337, 113):
        y = allpass(y, M, 0.7)
    ffc = sum(g * y + np.r_[np.zeros(M), y[:-M]] for g, M in ((0.733, 4999), (0.742, 4799), (0.715, 5399), (0.697, 5801)))
    e_ff = edc_db(ffc)
    t_ff = np.argmax(e_ff < -60) / SR
    check(max(pred) / min(pred) < 1.01 and abs(tj / np.mean(pred) - 1) < 0.1 and t_ff < tj / 2,
          f"JCRev's comb gains are matched to their delays: as feedback combs at 44.1 kHz all four give T60 {', '.join(f'{v:.3f}' for v in pred)} s "
          f"(our finding), the whole reverb {tj:.2f} s; read as feedforward combs (g + z^-N, as one page writes them) the sound is "
          f"60 dB down by {t_ff:.2f} s, so they must feed back")

    wet_l = fdn(dry_hits(), DELAYS8, T60=1.5, taps=[1, -1, 1, -1, 1, -1, 1, -1])
    wet_r = fdn(dry_hits(), DELAYS8, T60=1.5, taps=[1, 1, -1, -1, 1, 1, -1, -1])
    sl = slice(int(0.7 * SR), int(2.0 * SR))
    corr = float(np.corrcoef(wet_l[sl], wet_r[sl])[0, 1])
    check(abs(corr) < 0.2, f"two output tap patterns give a decorrelated stereo tail (correlation {corr:.3f})")

    tmp = tempfile.mkdtemp()
    wp = a.wav or os.path.join(tmp, "r.wav")
    dry = dry_hits()
    wet = fdn(dry, DELAYS8, T60=2.0, T60_nyq=0.5)
    jc = jcrev(dry)
    y = write_wav(wp, np.concatenate([dry / np.abs(dry).max(), wet / np.abs(wet).max(), jc / np.abs(jc).max()]))
    back, sr = read_wav(wp)
    check(sr == SR and len(back) == len(y) and np.abs(back - y).max() <= 0.5 / 32767 + 1e-12,
          f"16-bit WAV round trip of dry clicks, the FDN and JCRev: {len(back)} samples")

    A_ = np.asarray(render(a.out), float)
    B_ = np.asarray(render(os.path.join(tmp, "b.png")), float)
    sd = float(A_.mean(-1).std())
    check(np.array_equal(A_, B_) and sd > 10, f"render is deterministic and not blank (stddev {sd:.1f})")
    print(f"{total - bad}/{total} checks passed; wrote {a.out}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
