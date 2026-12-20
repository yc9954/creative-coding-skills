#!/usr/bin/env python3
"""State-variable filter (SVF): two integrators in a loop give lowpass, bandpass and highpass outputs at once, plus
notch and allpass by mixing. The classic Chamberlin digital form and the trapezoidal (bilinear) form side by side.

From Lazzarini and Timoney, "Improving the Chamberlin Digital State Variable Filter" (arXiv 2111.05592):
analog H_hp = s^2 / D, H_bp = K s / D, H_lp = K^2 / D with D = s^2 + (K/Q) s + K^2; Chamberlin's digital SVF has
denominator 1 - (2 - K/Q - K^2) z^-1 + (1 - K/Q) z^-2 with K = 2 sin(pi f / fs), a stability bound attributed to
Dattorro (as we read it: 0 < K < min(Q, 2 - 1/Q, 2Q - 1/Q, (-1/Q + sqrt(8 + 1/Q^2)) / 2)), and its pole frequency drifts high
above fs/4; replacing each integrator by (1 + z^-1)/(1 - z^-1) with K = tan(pi f / fs) gives the bilinear
transform of the analog SVF, with band-reject hp + lp, allpass hp + lp + bp/Q, and bp/Q unity at the centre.
Julius O. Smith's CCRMA SVF tutorial (trapezoidal SVF credited to Simper, stable and exactly tuned at all corner
frequencies; Chamberlin as the historical alternative).

Findings recorded by the checks: the exact stability limit from the poles is K < sqrt(1/Q^2 + 4) - 1/Q (and K < 2Q),
which the bound as we read it does not match (it is negative at Q = 0.7); with the paper's own D, a Butterworth lowpass needs Q = 1/sqrt(2); the stated
Q = sqrt(2) peaks +3 dB at the corner (our check).

numpy + Pillow + the standard library.

  python3 svf.py --out svf.png --wav svf.wav

No code copied; written fresh from the equations above.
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


def chamberlin(x, K, Q):
    """lp += K bp; hp = x - lp - bp/Q; bp += K hp. K and Q may be arrays (per sample)."""
    n = len(x)
    K = np.broadcast_to(np.asarray(K, float), (n,))
    q = 1 / np.broadcast_to(np.asarray(Q, float), (n,))
    lp = bp = 0.0
    out = np.zeros((3, n))
    for i, xi in enumerate(x.tolist()):
        k = K[i]
        lp += k * bp
        hp = xi - lp - q[i] * bp
        bp += k * hp
        out[:, i] = (lp, bp, hp)
        if abs(lp) > 1e12:
            out[:, i:] = np.inf
            break
    return out


def trapezoidal(x, K, Q):
    """Lazzarini-Timoney / bilinear SVF (their Eq. 29 with the Eq. 31 correction), K = tan(pi f / fs)."""
    n = len(x)
    K = np.broadcast_to(np.asarray(K, float), (n,))
    q = 1 / np.broadcast_to(np.asarray(Q, float), (n,))
    s_bp = s_lp = 0.0
    out = np.zeros((3, n))
    for i, xi in enumerate(x.tolist()):
        k, qi = K[i], q[i]
        hp = (xi - (qi + k) * s_bp - s_lp) / (1 + k * qi + k * k)
        bp = k * hp + s_bp
        s_bp = bp + k * hp
        lp = k * bp + s_lp
        s_lp = lp + k * bp
        out[:, i] = (lp, bp, hp)
    return out


def response(y, nfft=1 << 15):
    return np.fft.rfft(y, nfft)


def impulse(n=1 << 15):
    x = np.zeros(n)
    x[0] = 1.0
    return x


def analog(kind, f, fc, Q, warp=False):
    """Analog SVF at frequency f; warp=True evaluates it at the bilinear-mapped s = j tan(pi f / fs)."""
    if warp:
        s = 1j * np.tan(math.pi * np.asarray(f) / SR)
        K = math.tan(math.pi * fc / SR)
    else:
        s = 1j * 2 * math.pi * np.asarray(f)
        K = 2 * math.pi * fc
    D = s * s + K / Q * s + K * K
    return {"lp": K * K / D, "bp": K * s / D, "hp": s * s / D}[kind]


def printed_bound(Q):
    """The stability bound as we read it in the paper (attributed to Dattorro)."""
    q = 1 / Q
    return min(Q, 2 - q, 2 * Q - q, (-q + math.sqrt(8 + q * q)) / 2)


def stable_bound(Q):
    """Jury test on z^2 - (2 - K q - K^2) z + (1 - K q), q = 1/Q (our derivation): |1 - K q| < 1 gives K < 2Q,
    and 1 - a1 + a0 > 0 gives K^2 + 2 q K - 4 < 0, i.e. K < sqrt(q^2 + 4) - q."""
    q = 1 / Q
    return min(2 * Q, math.sqrt(q * q + 4) - q)


def poles_max(K, Q):
    return float(np.abs(np.roots([1, -(2 - K / Q - K * K), 1 - K / Q])).max())


def peak_freq(y):
    nfft = 1 << 18
    sp = np.abs(np.fft.rfft(y, nfft))
    fr = np.fft.rfftfreq(nfft, 1 / SR)
    k = int(np.argmax(sp[1:-1])) + 1
    a, b, c = np.log(sp[k - 1:k + 2])
    return fr[k] + 0.5 * (a - c) / (a - 2 * b + c) * (fr[1] - fr[0])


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
    return np.clip((db + 60) / 60, 0, 1)


def to_img(v, colour, size):
    rgb = np.array(BG, float)[None, None] * (1 - v[..., None]) + np.array(colour, float)[None, None] * v[..., None]
    return Image.fromarray(rgb.astype(np.uint8)).resize((size, size), Image.LANCZOS)


def sweep(seconds=3.0, Q=8.0, seed=2):
    """White noise through a bandpass whose centre sweeps 100 Hz -> 15 kHz -> 100 Hz (exponential)."""
    n = int(seconds * SR)
    u = np.arange(n) / n
    fc = 100 * 150 ** (1 - np.abs(2 * u - 1))
    x = np.random.default_rng(seed).standard_normal(n)
    return trapezoidal(x, np.tan(math.pi * fc / SR), Q)[1] / Q, fc


def render(out, size=230):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "State-variable filter: Chamberlin (K = 2 sin) drifts and goes unstable up high; the trapezoidal form stays exact",
            fill=(200, 200, 210))
    ox = 20
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    fr = np.fft.rfftfreq(1 << 15, 1 / SR)
    fx = lambda v: ox + 4 + math.log(max(v, 20) / 20) / math.log(SR / 2 / 20) * (size - 8)
    fy = lambda db: 44 + (24 - np.clip(db, -48, 24)) / 72 * (size - 8)
    for fc in (500, 4000, 9000):
        for kind, col, Kf in (("ch", (230, 110, 100), 2 * math.sin(math.pi * fc / SR)), ("tr", (150, 220, 140), math.tan(math.pi * fc / SR))):
            y = chamberlin(impulse(), Kf, 5)[0] if kind == "ch" else trapezoidal(impulse(), Kf, 5)[0]
            db = 20 * np.log10(np.abs(response(y)) + 1e-12)
            idx = np.unique(np.geomspace(1, len(fr) - 1, 400).astype(int))
            dr.line([(fx(fr[i]), fy(db[i])) for i in idx], fill=col)
        dr.line([(fx(fc), 40), (fx(fc), 40 + size - 1)], fill=(70, 70, 80))
    dr.text((ox, 284), "lowpass Q 5 at 0.5/4/9 kHz (red Chamberlin)", fill=(180, 180, 190))

    ox = 265
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    targets = np.geomspace(200, 0.3 * SR, 24)
    for kind, col in (("ch", (230, 110, 100)), ("tr", (150, 220, 140))):
        pts = []
        for f in targets:
            if kind == "ch":
                K = 2 * math.sin(math.pi * f / SR)
                if K >= stable_bound(20):
                    continue
                y = chamberlin(impulse(1 << 14), K, 20)[1]
            else:
                y = trapezoidal(impulse(1 << 14), math.tan(math.pi * f / SR), 20)[1]
            err = (peak_freq(y) / f - 1) * 100
            pts.append((ox + 4 + math.log(f / 200) / math.log(0.3 * SR / 200) * (size - 8), 40 + size / 2 - np.clip(err, -10, 10) / 10 * (size / 2 - 8)))
        dr.line(pts, fill=col, width=2)
    dr.line([(ox, 40 + size / 2), (ox + size, 40 + size / 2)], fill=(70, 70, 80))
    dr.text((ox, 284), "peak error % vs f (200 Hz-13 kHz, Q 20)", fill=(180, 180, 190))

    ox = 510
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    Qs = np.geomspace(0.5, 20, 60)
    Ks = np.linspace(0.01, 2.0, 60)
    for i, Q in enumerate(Qs):
        for j, K in enumerate(Ks):
            stable = poles_max(K, Q) < 1
            x0 = ox + 4 + i * (size - 8) / 60
            y0 = 40 + size - 4 - (j + 1) * (size - 8) / 60
            dr.rectangle([x0, y0, x0 + (size - 8) / 60, y0 + (size - 8) / 60], fill=(60, 110, 80) if stable else (110, 50, 50))
    bound = [(ox + 4 + i * (size - 8) / 60 + 2, 40 + size - 4 - stable_bound(Q) / 2.0 * (size - 8)) for i, Q in enumerate(Qs)]
    dr.line(bound, fill=(240, 230, 200), width=2)
    dr.text((ox, 284), "Chamberlin stable (green): K vs Q 0.5-20", fill=(180, 180, 190))

    v, _ = sweep()
    im.paste(to_img(spectrogram(v), (120, 200, 240), size), (755, 40))
    dr.text((755, 284), "noise, bandpass sweep 100 Hz-15 kHz", fill=(180, 180, 190))
    im.save(out)
    return im


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="svf.png")
    ap.add_argument("--wav", help="also write the bandpass sweep and a lowpass sweep over a saw here")
    a = ap.parse_args()
    bad = 0
    total = 0

    def check(ok, msg):
        nonlocal bad, total
        total += 1
        print(("OK   " if ok else "FAIL ") + msg)
        bad += not ok

    K, Q = 0.4, 3.0
    y = chamberlin(impulse(4096), K, Q)
    den = np.array([1, -(2 - K / Q - K * K), 1 - K / Q])
    resid = max(float(np.abs(np.convolve(y[c], den)[3:4096]).max()) for c in range(3))
    check(resid < 1e-12, f"Chamberlin's three outputs all obey the paper's denominator 1 - (2 - K/Q - K^2) z^-1 + (1 - K/Q) z^-2 (residual {resid:.0e})")

    rows = []
    for Q in (0.7, 2.0, 10.0):
        lo, hi = 1e-6, 2.5
        for _ in range(80):
            m = 0.5 * (lo + hi)
            lo, hi = (m, hi) if poles_max(m, Q) < 1 else (lo, m)
        rows.append((Q, 0.5 * (lo + hi), stable_bound(Q), printed_bound(Q)))
    grow = np.abs(chamberlin(impulse(20000), rows[0][2] * 1.01, 0.7)[0][-2000:]).max()
    decay = np.abs(chamberlin(impulse(20000), rows[0][2] * 0.99, 0.7)[0][-2000:]).max()
    check(all(abs(r[1] - r[2]) < 1e-9 for r in rows) and grow > 1e3 and decay < 1e-3 and rows[0][3] < 0,
          "Chamberlin is stable for K < sqrt(1/Q^2 + 4) - 1/Q (Jury test, our derivation), exactly where a pole reaches the unit circle: "
          + ", ".join(f"Q {r[0]}: {r[1]:.6f} vs {r[2]:.6f}" for r in rows)
          + f"; 1% above it the impulse response grows to {grow:.0e}, 1% below it decays to {decay:.0e}. The bound as we read it in the paper gives "
          + ", ".join(f"{r[3]:.4f}" for r in rows) + " (negative at Q 0.7), so check it against the poles")

    errs = {}
    for f in (500, 2000, 8000, 11025, 13000):
        K = 2 * math.sin(math.pi * f / SR)
        errs[f] = (peak_freq(chamberlin(impulse(1 << 15), K, 30)[1]) / f - 1) * 100 if K < stable_bound(30) else None
    check(abs(errs[500]) < 0.1 and errs[2000] < errs[8000] < errs[11025] < errs[13000] and errs[13000] > 1.5,
          "Chamberlin with K = 2 sin(pi f/fs), Q 30: bandpass peak off by " + ", ".join(f"{f} Hz {e:+.2f}%" if e is not None else f"{f} Hz unstable" for f, e in errs.items())
          + " - drifting higher with frequency (the paper flags above fs/4)")

    f = np.fft.rfftfreq(1 << 15, 1 / SR)[1:-1]
    worst = 0.0
    for fc, Q in ((200, 0.7), (3000, 4), (15000, 10), (20000, 0.5)):
        y = trapezoidal(impulse(), math.tan(math.pi * fc / SR), Q)
        for c, kind in enumerate(("lp", "bp", "hp")):
            Hd = response(y[c])[1:-1]
            Ha = analog(kind, f, fc, Q, warp=True)
            worst = max(worst, float(np.abs(Hd - Ha).max()))
    check(worst < 1e-6, f"trapezoidal SVF = bilinear transform of the analog SVF: lp, bp, hp match H(j tan(pi f/fs)) within {worst:.0e} for corners 200 Hz to 20 kHz")

    peaks = [(fc, (peak_freq(trapezoidal(impulse(1 << 16), math.tan(math.pi * fc / SR), 30)[1]) / fc - 1) * 100) for fc in (500, 8000, 13000, 18000)]
    yb = trapezoidal(impulse(40000), math.tan(math.pi * 21000 / SR), 50)
    check(all(abs(e) < 0.05 for _, e in peaks) and np.abs(yb[:, -1000:]).max() < 1e-3,
          "trapezoidal peaks land on the corner: " + ", ".join(f"{fc} Hz {e:+.3f}%" for fc, e in peaks)
          + "; stable even at 21 kHz with Q 50")

    fc, Q = 2000, 3
    y = trapezoidal(impulse(), math.tan(math.pi * fc / SR), Q)
    fr = np.fft.rfftfreq(1 << 15, 1 / SR)
    i0 = int(np.argmin(np.abs(fr - fc)))
    notch = np.abs(response(y[2] + y[0]))
    ap_ = np.abs(response(y[2] + y[0] + y[1] / Q))
    bpn = np.abs(response(y[1] / Q))
    fine = np.abs(analog("bp", fc, fc, Q, warp=True)) / Q
    check(notch[i0] < 0.01 and np.abs(ap_[1:-1] - 1).max() < 1e-6 and abs(fine - 1) < 1e-12,
          f"mixed outputs: notch hp + lp is {notch[i0]:.4f} at 2 kHz, allpass hp + lp + bp/Q has |H| = 1 within {np.abs(ap_[1:-1] - 1).max():.0e}, bp/Q is 1 at the centre")

    g_sqrt2 = 20 * math.log10(abs(analog("lp", 1000.0, 1000.0, math.sqrt(2))))
    g_inv = 20 * math.log10(abs(analog("lp", 1000.0, 1000.0, 1 / math.sqrt(2))))
    check(abs(g_inv + 3.0103) < 1e-3 and abs(g_sqrt2 - 3.0103) < 1e-3,
          f"Butterworth: with D = s^2 + (K/Q) s + K^2 the lowpass is {g_inv:.2f} dB at the corner for Q = 1/sqrt 2 but {g_sqrt2:+.2f} dB for "
          "Q = sqrt 2, the value the paper names (our check)")

    n = SR
    u = np.arange(n) / n
    fc_t = 200 * (2e4 / 200) ** u
    x = np.random.default_rng(1).standard_normal(n)
    ych = chamberlin(x, 2 * np.sin(np.pi * np.minimum(fc_t, 0.49 * SR) / SR), 4)[0]
    ytr = trapezoidal(x, np.tan(np.pi * fc_t / SR), 4)[0]
    blew = not np.all(np.isfinite(ych)) or np.abs(ych).max() > 1e6
    check(blew and np.all(np.isfinite(ytr)) and np.abs(ytr).max() < 50,
          f"a 1 s cutoff sweep 200 Hz -> 20 kHz at Q 4: Chamberlin blows up once K passes {stable_bound(4):.3f} (about "
          f"{SR / math.pi * math.asin(stable_bound(4) / 2):.0f} Hz), the trapezoidal form stays bounded (peak {np.abs(ytr).max():.1f})")

    tmp = tempfile.mkdtemp()
    wp = a.wav or os.path.join(tmp, "s.wav")
    v, _ = sweep()
    t = np.arange(2 * SR) / SR
    saw = 2 * ((110 * t) % 1) - 1
    lpf = trapezoidal(saw, np.tan(np.pi * (300 + 4000 * (0.5 - 0.5 * np.cos(2 * np.pi * 0.5 * t))) / SR), 6)[0]
    yv = write_wav(wp, np.concatenate([v / np.abs(v).max(), np.zeros(SR // 4), lpf / np.abs(lpf).max()]))
    back, sr = read_wav(wp)
    check(sr == SR and len(back) == len(yv) and np.abs(back - yv).max() <= 0.5 / 32767 + 1e-12,
          f"16-bit WAV round trip of the bandpass sweep and a resonant lowpass wah on a saw: {len(back)} samples")

    A = np.asarray(render(a.out), float)
    B = np.asarray(render(os.path.join(tmp, "b.png")), float)
    sd = float(A.mean(-1).std())
    check(np.array_equal(A, B) and sd > 10, f"render is deterministic and not blank (stddev {sd:.1f})")
    print(f"{total - bad}/{total} checks passed; wrote {a.out}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
