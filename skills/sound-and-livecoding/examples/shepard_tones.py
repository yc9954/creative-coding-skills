#!/usr/bin/env python3
"""Shepard tones and the Risset glissando: a pitch that seems to rise forever and never gets higher.

From Wikipedia "Shepard tone": a Shepard tone is a superposition of sine waves separated by octaves, the
loudness of each a raised cosine of its distance in semitones from a peak frequency (Shepard: almost any
smooth curve that fades out at both ends works). Step the whole stack up a semitone twelve times and the
thirteenth tone is the first one again (the Shepard scale); let the partials glide continuously and it is
Jean-Claude Risset's glissando. Two Shepard tones a tritone apart are ambiguous: heard as up by some
listeners and down by others (the tritone paradox).

numpy + Pillow + the standard library; writes a picture and, with --wav, the audio.

  python3 shepard_tones.py --out shepard_tones.png --wav shepard.wav

Written from that page; the envelope width, frequencies and glide rate are our choices. No code copied.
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
FMIN = 27.5          # bottom of the envelope (A0); the stack spans K octaves above it
K = 8                # octaves under the envelope -> top at 7040 Hz
BG = (14, 15, 20)


def envelope(f):
    """Raised cosine over log2 frequency: 0 at FMIN and FMIN 2^K, 1 in the middle."""
    u = np.log2(np.asarray(f, float) / FMIN) / K
    return np.where((u >= 0) & (u <= 1), 0.5 - 0.5 * np.cos(2 * math.pi * u), 0.0)


def partials(step):
    """Frequencies of a Shepard tone `step` semitones above the base (any real step; 12 = one turn)."""
    pc = (step / 12.0) % 1.0
    return FMIN * 2.0 ** (np.arange(K) + pc)


def shepard_tone(step, dur, fade=0.01):
    t = np.arange(int(dur * SR)) / SR
    f = partials(step)
    x = (envelope(f)[:, None] * np.sin(2 * math.pi * f[:, None] * t[None, :])).sum(0)
    n = int(fade * SR)
    ramp = np.ones_like(t)
    if n > 0:
        ramp[:n] = np.linspace(0, 1, n)
        ramp[-n:] = np.linspace(1, 0, n)
    return x * ramp


def shepard_scale(dur=0.35, steps=13, direction=1):
    return np.concatenate([shepard_tone(direction * k, dur) for k in range(steps)])


def risset(seconds, octave_time=6.0, direction=1):
    """Every partial glides up one octave per octave_time; when one leaves the top (silent there) it re-enters
    at the bottom (silent there too). Phase is the running sum of frequency, so nothing clicks."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for k in range(K):
        u = (k + direction * t / octave_time) % K          # position in octaves above FMIN
        f = FMIN * 2.0 ** u
        ph = 2 * math.pi * np.cumsum(f) / SR
        out += envelope(f) * np.sin(ph)
    return out


def naive_scale(dur=0.35, steps=13):
    """An ordinary tone (a few harmonics, no octave wrap) climbing the same 12 semitones, for comparison."""
    out = []
    for k in range(steps):
        t = np.arange(int(dur * SR)) / SR
        f0 = 220 * 2 ** (k / 12)
        out.append(sum(np.sin(2 * math.pi * f0 * h * t) / h for h in range(1, 6)))
    return np.concatenate(out)


def log_centroid(x):
    """Spectral centroid in octaves above FMIN, weighted by magnitude."""
    sp = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    fr = np.fft.rfftfreq(len(x), 1 / SR)
    ok = fr > FMIN
    return float((np.log2(fr[ok] / FMIN) * sp[ok]).sum() / sp[ok].sum())


def write_wav(path, x):
    y = np.clip(x / np.abs(x).max() * 0.9, -1, 1)
    q = np.round(y * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(q.tobytes())
    return y


def read_wav(path):
    with wave.open(path, "rb") as w:
        sr = w.getframerate()
        q = np.frombuffer(w.readframes(w.getnframes()), "<i2")
    return q.astype(float) / 32767, sr


def spectrogram(x, n=2048, hop=256, fmin=FMIN, fmax=FMIN * 2 ** K, rows=230):
    """Log-frequency spectrogram (dB) as an array rows x frames."""
    win = np.hanning(n)
    frames = [np.abs(np.fft.rfft(x[i:i + n] * win)) for i in range(0, len(x) - n, hop)]
    S = np.array(frames).T
    fr = np.fft.rfftfreq(n, 1 / SR)
    edges = fmin * (fmax / fmin) ** (np.arange(rows + 1) / rows)
    out = np.zeros((rows, S.shape[1]))
    for r in range(rows):
        sel = (fr >= edges[r]) & (fr < edges[r + 1])
        out[rows - 1 - r] = S[sel].max(0) if sel.any() else S[np.argmin(np.abs(fr - edges[r]))]
    db = 20 * np.log10(out / out.max() + 1e-9)
    return np.clip((db + 60) / 60, 0, 1)


def to_img(v, colour, size):
    rgb = np.array(BG, float)[None, None] * (1 - v[..., None]) + np.array(colour, float)[None, None] * v[..., None]
    return Image.fromarray(rgb.astype(np.uint8)).resize((size, size), Image.LANCZOS)


def render(out, size=230):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Shepard tones: octave-spaced sines under a raised-cosine envelope; the scale climbs and comes back where it started",
            fill=(200, 200, 210))
    im.paste(to_img(spectrogram(shepard_scale(steps=25)), (240, 180, 90), size), (20, 40))
    dr.text((20, 284), "Shepard scale, 24 steps up (log freq)", fill=(180, 180, 190))
    im.paste(to_img(spectrogram(risset(12.0)), (120, 200, 240), size), (265, 40))
    dr.text((265, 284), "Risset glissando, 12 s, 1 octave / 6 s", fill=(180, 180, 190))

    ox = 510
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    us = np.linspace(0, 1, 200)
    env = 0.5 - 0.5 * np.cos(2 * math.pi * us)
    dr.line([(ox + u * (size - 1), 40 + size - 8 - e * (size - 30)) for u, e in zip(us, env)], fill=(90, 90, 110), width=1)
    for step, col in ((0, (240, 180, 90)), (4, (120, 200, 240)), (8, (180, 120, 220))):
        for f in partials(step):
            u = math.log2(f / FMIN) / K
            a = float(envelope(f))
            x = ox + u * (size - 1)
            dr.line([(x, 40 + size - 8), (x, 40 + size - 8 - a * (size - 30))], fill=col, width=2)
    dr.text((ox, 284), "partials of steps 0, 4, 8 under the envelope", fill=(180, 180, 190))

    ox = 755
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    seg = int(0.35 * SR)
    sh = shepard_scale(steps=25)
    cs = [log_centroid(sh[i * seg:(i + 1) * seg]) for i in range(25)]
    cn = [log_centroid(naive_scale(steps=25)[i * seg:(i + 1) * seg]) for i in range(25)]
    lo, hi = min(cs + cn) - 0.2, max(cs + cn) + 0.2
    for vals, col in ((cn, (230, 110, 100)), (cs, (240, 180, 90))):
        pts = [(ox + 8 + i / 24 * (size - 16), 40 + size - 8 - (v - lo) / (hi - lo) * (size - 16)) for i, v in enumerate(vals)]
        dr.line(pts, fill=col, width=2)
    dr.text((ox, 284), "spectral centre: plain scale red, Shepard gold", fill=(180, 180, 190))
    im.save(out)
    return im


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="shepard_tones.png")
    ap.add_argument("--wav", help="also write 13 scale steps and 12 s of glissando here")
    a = ap.parse_args()
    bad = 0

    def check(ok, msg):
        nonlocal bad
        print(("OK   " if ok else "FAIL ") + msg)
        bad += not ok

    f = partials(3)
    check(np.allclose(f[1:] / f[:-1], 2.0) and len(f) == K, f"a Shepard tone is {K} sines an octave apart ({f[0]:.2f} .. {f[-1]:.1f} Hz for step 3)")

    a0, a12 = shepard_tone(0, 0.5), shepard_tone(12, 0.5)
    check(np.abs(a0 - a12).max() < 1e-9, f"the 13th step of the scale is the 1st again: largest sample difference {np.abs(a0 - a12).max():.1e}")

    x = shepard_tone(5, 1.0, fade=0.0)
    tt = np.arange(len(x)) / SR
    M = np.concatenate([np.stack([np.sin(2 * math.pi * fq * tt), np.cos(2 * math.pi * fq * tt)], 1) for fq in partials(5)], 1)
    coef, *_ = np.linalg.lstsq(M, x, rcond=None)
    meas = np.hypot(coef[0::2], coef[1::2])
    check(np.abs(meas - envelope(partials(5))).max() < 1e-6,
          f"each partial's amplitude, fitted back out of the signal, is the raised cosine of its log frequency (max error {np.abs(meas - envelope(partials(5))).max():.1e})")

    seg = int(0.35 * SR)
    sh = shepard_scale(steps=25)
    cs = np.array([log_centroid(sh[i * seg:(i + 1) * seg]) for i in range(25)])
    nv = naive_scale(steps=25)
    cn = np.array([log_centroid(nv[i * seg:(i + 1) * seg]) for i in range(25)])
    check(np.ptp(cs) < 0.35 and abs((cn[12] - cn[0]) - 1.0) < 0.1 and abs(cs[12] - cs[0]) < 1e-6,
          f"the Shepard scale's spectral centre only wobbles ({np.ptp(cs):.2f} octave over 24 steps, back to the same value after 12) while a plain tone climbs {cn[12] - cn[0]:.2f} octave per 12 steps (our measurement)")

    up, down = shepard_tone(0, 0.5), shepard_tone(6, 0.5)
    pa, pb = np.log2(partials(0)), np.log2(partials(6))
    mid = np.all(np.isclose((pb - pa) % 1.0, 0.5))
    check(mid, "tritone pair: every partial of the second tone sits exactly half an octave from the first tone's partials, above and below, so neither direction is shorter (the paradox)")

    T = 12.0
    g = risset(T)
    n = 4096
    w = np.hanning(n)
    s1 = np.abs(np.fft.rfft(g[int(1.0 * SR):int(1.0 * SR) + n] * w))
    s2 = np.abs(np.fft.rfft(g[int(7.0 * SR):int(7.0 * SR) + n] * w))
    corr = float(np.corrcoef(s1, s2)[0, 1])
    s3 = np.abs(np.fft.rfft(g[int(4.0 * SR):int(4.0 * SR) + n] * w))
    corr_half = float(np.corrcoef(s1, s3)[0, 1])
    check(corr > 0.98 and corr_half < 0.6, f"the glissando repeats after one octave time (6 s): spectra 6 s apart correlate {corr:.3f}, 3 s apart only {corr_half:.3f}")

    fr = np.fft.rfftfreq(n, 1 / SR)
    track = []
    for t0 in np.arange(0.5, 2.5, 0.25):
        s = np.abs(np.fft.rfft(g[int(t0 * SR):int(t0 * SR) + n] * w))
        band = (fr > 380) & (fr < 900)
        track.append((t0 + n / 2 / SR, fr[band][np.argmax(s[band])]))
    tt, ff = np.array(track).T
    rate = float(np.polyfit(tt, np.log2(ff), 1)[0])
    check(abs(rate - 1 / 6) < 0.03, f"each partial rises at one octave per 6 s: tracked {rate:.3f} octave/s vs {1 / 6:.3f}")

    tt = np.arange(int(60 * SR)) / SR                 # 60 s: every partial wraps at least once (8 octaves x 6 s)
    worst = 0.0
    wraps = 0
    for k in range(K):
        u = (k + tt / 6.0) % K
        idx = np.nonzero(np.diff(u) < 0)[0]
        wraps += len(idx)
        for i in idx:
            worst = max(worst, float(envelope(FMIN * 2.0 ** u[i])), float(envelope(FMIN * 2.0 ** u[i + 1])))
    check(wraps > 0 and worst < 1e-6, f"no clicks: each of the {wraps} wraps from top to bottom happens where the envelope is silent (largest amplitude at a wrap {worst:.1e})")

    tmp = tempfile.mkdtemp()
    wp = a.wav or os.path.join(tmp, "shepard.wav")
    demo = np.concatenate([shepard_scale(), np.zeros(SR // 4), risset(12.0)])
    y = write_wav(wp, demo)
    back, sr = read_wav(wp)
    check(sr == SR and len(back) == len(y) and np.abs(back - y).max() <= 0.5 / 32767 + 1e-12,
          f"16-bit WAV round trip: {len(back)} samples, max error {np.abs(back - y).max() * 32767:.2f} LSB")

    A = np.asarray(render(a.out), float)
    B = np.asarray(render(os.path.join(tmp, "b.png")), float)
    sd = float(A.mean(-1).std())
    check(np.array_equal(A, B) and sd > 10, f"render is deterministic and not blank (stddev {sd:.1f})")
    print(f"{10 - bad}/10 checks passed; wrote {a.out}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
