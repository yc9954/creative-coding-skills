#!/usr/bin/env python3
"""Phase vocoder: stretch a sound in time without changing its pitch (or shift pitch without changing time) by
re-spacing its short-time Fourier frames and rebuilding each bin's phase so the sines stay continuous.

From the sources: Wikipedia "Phase vocoder" (STFT analysis, modification, inverse STFT; time-scale modification by
moving frames; horizontal coherence across frames vs vertical coherence across bins; Flanagan and Golden 1966,
Griffin and Lim 1984, Laroche and Dolson 1999, Roebel 2003 for onsets). Prusa and Holighaus, "Phase Vocoder Done
Right" (arXiv 2202.07382): analysis hop a_a, synthesis hop a_s, alpha = a_s / a_a; the classical update
phi_s(m, n) = phi_s(m, n-1) + a_s (d_t phi_a)(m, n), with the time derivative from a backward difference wrapped to
the principal argument; phasiness (smearing, echo, loss of presence) from lost vertical coherence; Hann window,
a_s = 1024 at 44.1 kHz. Laroche and Dolson (1999, peak-based pitch shifting): a peak is a bin louder than its two
neighbours on each side; bins in a peak's region share its phase rotation (identity phase locking); fractional
shifts want 75% overlap with a Hann window; pitch shifting = time stretch + resampling.

numpy + Pillow + the standard library.

  python3 phase_vocoder.py --out phase_vocoder.png --wav stretched.wav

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

SR = 22050
N = 2048
HS = N // 4             # synthesis hop: 75% overlap
BG = (14, 15, 20)
WIN = 0.5 - 0.5 * np.cos(2 * math.pi * np.arange(N) / N)     # periodic Hann
BIN_W = 2 * math.pi * np.arange(N // 2 + 1) / N              # bin centre, radians per sample


def princarg(x):
    return x - 2 * math.pi * np.round(x / (2 * math.pi))


def stft(x, hop):
    pad = np.r_[np.zeros(N), x, np.zeros(N)]
    starts = range(0, len(pad) - N, hop)
    return np.array([np.fft.rfft(WIN * pad[s:s + N]) for s in starts])


def istft(X, hop, length, trim=N):
    out = np.zeros(hop * (len(X) - 1) + N)
    wsum = np.zeros_like(out)
    for k, F in enumerate(X):
        out[k * hop:k * hop + N] += WIN * np.fft.irfft(F, N)
        wsum[k * hop:k * hop + N] += WIN ** 2
    out = out / np.maximum(wsum, 1e-8 * wsum.max())
    return out[trim:trim + length]


def peaks_of(mag):
    """Laroche-Dolson rule: louder than two neighbours on each side."""
    m = np.r_[0.0, 0.0, mag, 0.0, 0.0]
    c = m[2:-2]
    return np.where((c > m[:-4]) & (c > m[1:-3]) & (c > m[3:-1]) & (c > m[4:]))[0]


def regions(mag, pk):
    """Each bin -> the peak whose region holds it (boundaries at the lowest bin between peaks)."""
    owner = np.zeros(len(mag), int)
    if len(pk) == 0:
        return np.arange(len(mag)), pk
    bounds = [0]
    for a, b in zip(pk[:-1], pk[1:]):
        bounds.append(a + int(np.argmin(mag[a:b + 1])))
    bounds.append(len(mag))
    for i, p in enumerate(pk):
        owner[bounds[i]:bounds[i + 1]] = p
    return owner, pk


def stretch(x, alpha, lock=False):
    """Time-stretch by alpha (output alpha times longer). lock: identity phase locking around peaks."""
    ha = HS / alpha
    pos = np.arange(0, len(x) + N, ha)
    pad = np.r_[np.zeros(N // 2), x, np.zeros(2 * N)]   # frame k is centred on input sample k * ha
    frames = []
    phi_s = None
    prev_phase = None
    for p in pos:
        i = int(round(p))
        seg = pad[i:i + N]
        F = np.fft.rfft(WIN * seg)
        mag, ph = np.abs(F), np.angle(F)
        if phi_s is None:
            phi_s = ph.copy()
        else:
            ha_now = i - prev_i
            dphi = princarg(ph - prev_phase - BIN_W * ha_now)
            omega = BIN_W + dphi / ha_now            # instantaneous frequency, rad/sample
            phi_new = phi_s + HS * omega
            if lock:
                owner, pk = regions(mag, peaks_of(mag))
                phi_new = phi_new[owner] + ph - ph[owner]
            phi_s = phi_new
        frames.append(mag * np.exp(1j * phi_s))
        prev_phase, prev_i = ph, i
    return istft(np.array(frames), HS, int(round(len(x) * alpha)), trim=N // 2)   # ... and lands on output k * HS


def resample(x, ratio):
    """Linear-interpolation resample: output length len(x) / ratio, reads x at ratio x speed."""
    n = int(len(x) / ratio)
    t = np.arange(n) * ratio
    i = np.minimum(t.astype(int), len(x) - 2)
    f = t - i
    return x[i] * (1 - f) + x[i + 1] * f


def pitch_shift(x, ratio, lock=True):
    return resample(stretch(x, ratio, lock), ratio)[:len(x)]


def fpeak(x, lo, hi):
    w = np.hanning(len(x))
    nfft = 1 << 20
    sp = np.abs(np.fft.rfft(x * w, nfft))
    fr = np.fft.rfftfreq(nfft, 1 / SR)
    m = (fr > lo) & (fr < hi)
    k = int(np.argmax(np.where(m, sp, 0)))
    a, b, c = np.log(sp[k - 1:k + 2])
    return fr[k] + 0.5 * (a - c) / (a - 2 * b + c) * (fr[1] - fr[0])


def tone(f0, seconds, partials=5):
    t = np.arange(int(seconds * SR)) / SR
    return sum(np.sin(2 * math.pi * f0 * h * t + 0.7 * h) / h for h in range(1, partials + 1))


def phrase():
    """Test material: a 1 s chirp, two harmonic notes and three clicks."""
    t = np.arange(SR) / SR
    chirp = np.sin(2 * math.pi * (300 * t + 300 * t * t))
    n1 = tone(330, 0.5) * np.hanning(int(0.5 * SR))
    n2 = tone(440, 0.5) * np.hanning(int(0.5 * SR))
    clicks = np.zeros(int(0.6 * SR))
    for t0 in (0.1, 0.3, 0.5):
        clicks[int(t0 * SR):int(t0 * SR) + 30] = np.hanning(30) * 2
    return np.concatenate([chirp * 0.6, n1 * 0.4, n2 * 0.4, clicks])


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


def spectrogram(x, n=1024, hop=128, fmax=3000):
    win = np.hanning(n)
    S = np.array([np.abs(np.fft.rfft(x[i:i + n] * win)) for i in range(0, len(x) - n, hop)]).T
    fr = np.fft.rfftfreq(n, 1 / SR)
    S = S[fr <= fmax][::-1]
    db = 20 * np.log10(S / S.max() + 1e-9)
    return np.clip((db + 60) / 60, 0, 1)


def to_img(v, colour, size):
    rgb = np.array(BG, float)[None, None] * (1 - v[..., None]) + np.array(colour, float)[None, None] * v[..., None]
    return Image.fromarray(rgb.astype(np.uint8)).resize((size, size), Image.LANCZOS)


def render(out, size=230):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Phase vocoder: frames re-spaced x2, each bin's phase advanced by its own frequency; phase locking keeps bins in step",
            fill=(200, 200, 210))
    x = phrase()
    for k, (y, col, lab) in enumerate(((np.r_[x, np.zeros(len(x))], (120, 200, 240), "original, 2.6 s (same time scale)"),
                                       (stretch(x, 2.0), (230, 110, 100), "classical PV, x2"),
                                       (stretch(x, 2.0, lock=True), (150, 220, 140), "identity phase locking, x2"))):
        im.paste(to_img(spectrogram(y), col, size), (20 + 245 * k, 40))
        dr.text((20 + 245 * k, 284), lab, fill=(180, 180, 190))
    ox = 755
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    t5 = tone(220, 1.0)
    target = np.abs(stft(tone(220, 1.5), HS))[6:-6]
    for y, col in ((stretch(t5, 1.5), (230, 110, 100)), (stretch(t5, 1.5, lock=True), (150, 220, 140))):
        A_ = np.abs(stft(y, HS))[6:-6]
        n_ = min(len(A_), len(target))
        err = np.linalg.norm(A_[:n_] - target[:n_], axis=1) / np.linalg.norm(target[:n_], axis=1)
        lv = np.clip(np.log10(err + 1e-7), -7, 0)
        xs = np.linspace(ox + 4, ox + size - 4, n_)
        dr.line([(a, 40 + 6 - b / 7 * (size - 12)) for a, b in zip(xs, lv)], fill=col, width=2)
    dr.text((ox, 284), "per-frame spectral error, log 1e-7..1", fill=(180, 180, 190))
    im.save(out)
    return im


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="phase_vocoder.png")
    ap.add_argument("--wav", help="also write original, stretched x2 (locked) and pitch-shifted versions here")
    a = ap.parse_args()
    bad = 0
    total = 0

    def check(ok, msg):
        nonlocal bad, total
        total += 1
        print(("OK   " if ok else "FAIL ") + msg)
        bad += not ok

    rng = np.random.default_rng(1)
    x = rng.standard_normal(SR)
    e = float(np.abs(istft(stft(x, HS), HS, len(x)) - x).max())
    e1 = float(np.abs(stretch(x, 1.0) - x).max())
    check(e < 1e-10 and e1 < 1e-9, f"Hann STFT at 75% overlap and back reproduces noise to {e:.0e}; a x1 'stretch' to {e1:.0e}")

    f = 441.3
    s = np.sin(2 * math.pi * f * np.arange(SR) / SR)
    F1, F2 = np.fft.rfft(WIN * s[1000:1000 + N]), np.fft.rfft(WIN * s[1000 + 300:1300 + N])
    k = int(np.argmax(np.abs(F1)))
    om = BIN_W[k] + princarg(np.angle(F2[k]) - np.angle(F1[k]) - BIN_W[k] * 300) / 300
    check(abs(om * SR / (2 * math.pi) - f) < 1e-6, f"instantaneous frequency from the wrapped phase step: {om * SR / (2 * math.pi):.6f} Hz for a {f} Hz sine "
          f"(bin centre {k * SR / N:.2f} Hz)")

    res = []
    for alpha in (0.5, 1.5, 2.0):
        y = stretch(s, alpha, lock=True)
        mid = y[len(y) // 4:3 * len(y) // 4]
        env = np.abs(mid)
        amp = np.array([env[i:i + 200].max() for i in range(0, len(env) - 200, 200)])
        res.append((alpha, len(y) / len(s), fpeak(mid, 300, 600), float(amp.std() / amp.mean())))
    check(all(abs(r[1] - r[0]) < 1e-3 and abs(r[2] / f - 1) < 1e-4 and r[3] < 0.01 for r in res),
          "time stretch keeps pitch and level: " + "; ".join(f"x{r[0]}: length x{r[1]:.3f}, {r[2]:.2f} Hz, ripple {r[3] * 100:.2f}%" for r in res))

    def consistency(y_, alpha_):
        """How far the output's own STFT magnitudes are from the ideal (the input's partials, held longer)."""
        target = tone(220, alpha_ * 1.0)
        A_, B_ = np.abs(stft(y_, HS))[6:-6], np.abs(stft(target, HS))[6:-6]
        n_ = min(len(A_), len(B_))
        return float(np.linalg.norm(A_[:n_] - B_[:n_]) / np.linalg.norm(B_[:n_]))
    t5 = tone(220, 1.0)
    cc, cl = consistency(stretch(t5, 1.5), 1.5), consistency(stretch(t5, 1.5, lock=True), 1.5)
    check(cl < cc and cl < 0.1, f"a 5-partial 220 Hz tone stretched x1.5: spectral error vs the same tone held longer {cc:.3f} classical, {cl:.1e} phase-locked")

    clicks = np.zeros(SR)
    for t0 in (0.2, 0.5, 0.8):
        clicks[int(t0 * SR):int(t0 * SR) + 20] = np.hanning(20)
    def width(y_, t0, scale):
        c = int(t0 * scale * SR)
        seg = y_[c - 2000:c + 2000] ** 2
        cs = np.cumsum(seg) / seg.sum()
        return (np.searchsorted(cs, 0.95) - np.searchsorted(cs, 0.05)) / SR * 1000
    w0 = width(clicks, 0.5, 1)
    w2 = width(stretch(clicks, 2.0, lock=True), 0.5, 2)
    check(w2 > 5 * w0, f"transients smear: a click's 90%-energy width grows from {w0:.1f} ms to {w2:.1f} ms at x2 "
          "(Roebel 2003 and Prusa-Holighaus address onsets)")

    t = np.arange(SR) / SR
    ch = np.sin(2 * math.pi * (300 * t + 300 * t * t))
    y = stretch(ch, 2.0, lock=True)
    pts = []
    for tt in (0.25, 0.5, 0.75):
        fo = fpeak(ch[int(tt * SR) - 1024:int(tt * SR) + 1024], 200, 1000)
        fs_ = fpeak(y[int(2 * tt * SR) - 1024:int(2 * tt * SR) + 1024], 200, 1000)
        pts.append((tt, fo, fs_))
    check(all(abs(p[2] / p[1] - 1) < 0.01 for p in pts),
          "a 300 -> 900 Hz chirp stretched x2 reaches each frequency at twice the time: "
          + ", ".join(f"t {p[0]}: {p[1]:.1f} vs {p[2]:.1f} Hz" for p in pts))

    ps = pitch_shift(s, 1.5)
    fp = fpeak(ps[len(ps) // 4:3 * len(ps) // 4], 400, 900)
    check(len(ps) == len(s) and abs(fp / (1.5 * f) - 1) < 2e-3,
          f"pitch shift = stretch x1.5 then resample (Laroche-Dolson): same length, {fp:.2f} Hz for {1.5 * f:.2f}")

    pk = peaks_of(np.abs(np.fft.rfft(WIN * tone(220, 1.0)[2000:2000 + N])))
    check(len(pk) == 5 and np.allclose(pk * SR / N, 220 * np.arange(1, 6), atol=SR / N),
          f"peak picking (louder than 2 neighbours each side) finds the 5 partials at bins {[int(v) for v in pk]}")

    tmp = tempfile.mkdtemp()
    wp = a.wav or os.path.join(tmp, "p.wav")
    xph = phrase()
    yv = write_wav(wp, np.concatenate([xph, np.zeros(SR // 4), stretch(xph, 2.0, lock=True), np.zeros(SR // 4), pitch_shift(xph, 1.26)]))
    back, sr = read_wav(wp)
    check(sr == SR and len(back) == len(yv) and np.abs(back - yv).max() <= 0.5 / 32767 + 1e-12,
          f"16-bit WAV round trip of the phrase, its x2 stretch and a +4 semitone shift: {len(back)} samples")

    A = np.asarray(render(a.out), float)
    B = np.asarray(render(os.path.join(tmp, "b.png")), float)
    sd = float(A.mean(-1).std())
    check(np.array_equal(A, B) and sd > 10, f"render is deterministic and not blank (stddev {sd:.1f})")
    print(f"{total - bad}/{total} checks passed; wrote {a.out}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
