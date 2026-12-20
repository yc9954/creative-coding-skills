#!/usr/bin/env python3
"""Channel vocoder: split a "voice" (the modulator) into bands, follow each band's level, and impose those levels
on the same bands of a synth (the carrier). The result speaks with the synth's pitch.

From Wikipedia "Vocoder": the voice is split into frequency bands, an envelope follower measures each band's
level, a carrier (noise or a sawtooth, in music a synthesizer) goes through matching band-pass filters whose
levels follow those envelopes; the voice's own pitch is discarded; more bands analyse more accurately, typical
vocoders use 8 to 20 bands (Dudley's voder at the 1939-40 World's Fair had 10); unvoiced sounds (s, f, ch) need a
sibilance channel or noise mixed into the carrier; a good vocoder approximates voice at about 5 kbit/s; a channel
vocoder keeps only amplitudes, not phase (the phase vocoder is the other kind).

The "voice" here is synthetic (no recordings): a gliding pulse train through two moving resonances plus hiss
bursts. Filters are two cascaded two-pole resonators per band (our design), envelopes are full-wave rectify +
one-pole low-pass.

numpy + Pillow + the standard library.

  python3 vocoder.py --out vocoder.png --wav vocoder.wav

No code copied; written fresh.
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


def band_centres(n, lo=120.0, hi=7000.0):
    return np.geomspace(lo, hi, n)


def bank_coeffs(n, lo=120.0, hi=7000.0):
    """Per band: two-pole resonator (1 - z^-2) b / (1 - 2 r cos(th) z^-1 + r^2 z^-2), cascaded twice, with
    bandwidth one band spacing and peak gain 1 (our normalisation)."""
    fc = band_centres(n, lo, hi)
    ratio = (hi / lo) ** (1 / max(n - 1, 1))
    bw = fc * (ratio - 1 / ratio) / 2
    r = np.exp(-math.pi * bw / SR)
    th = 2 * math.pi * fc / SR
    a1 = -2 * r * np.cos(th)
    a2 = r * r
    z = np.exp(1j * th)
    gain = np.abs((1 - z ** -2) / (1 + a1 * z ** -1 + a2 * z ** -2))
    return fc, 1 / gain, a1, a2


def filterbank(x, coeffs):
    """Run every band at once: x (T,) -> (bands, T). Two identical resonators in series per band."""
    fc, b, a1, a2 = coeffs
    nb = len(fc)
    out = np.empty((nb, len(x)))
    w1 = np.zeros(nb)
    w2 = np.zeros(nb)
    u1 = np.zeros(nb)
    u2 = np.zeros(nb)
    x1 = x2 = 0.0
    for n, xn in enumerate(x.tolist()):
        u = b * (xn - x2) - a1 * u1 - a2 * u2
        w = b * (u - u2) - a1 * w1 - a2 * w2
        x2, x1 = x1, xn
        u2, u1 = u1, u
        w2, w1 = w1, w
        out[:, n] = w
    return out


def bank_response(coeffs, freqs):
    fc, b, a1, a2 = coeffs
    z = np.exp(2j * math.pi * np.asarray(freqs) / SR)[None, :]
    H = b[:, None] * (1 - z ** -2) / (1 + a1[:, None] * z ** -1 + a2[:, None] * z ** -2)
    return H ** 2


def follow(bands, tau=0.01):
    """Envelope follower: |x| then a one-pole low-pass with time constant tau, scaled by pi/2 so a sine's
    envelope reads its amplitude (mean of |sin| is 2/pi)."""
    a = math.exp(-1 / (tau * SR))
    env = np.empty_like(bands)
    e = np.zeros(bands.shape[0])
    rect = np.abs(bands) * (math.pi / 2)
    for n in range(bands.shape[1]):
        e = a * e + (1 - a) * rect[:, n]
        env[:, n] = e
    return env


def vocode(modulator, carrier, n=16, noise_mix=0.0, quantize=None, seed=0):
    """quantize=(frame_rate, bits): sample envelopes at frame_rate, log-quantize to bits, hold between frames."""
    c = bank_coeffs(n)
    env = follow(filterbank(modulator, c))
    if quantize:
        fr, bits = quantize
        hop = int(SR / fr)
        frames = env[:, ::hop]
        db = 20 * np.log10(frames + 1e-6)
        lo, hi = -120.0, 6.0
        q = np.round((np.clip(db, lo, hi) - lo) / (hi - lo) * (2 ** bits - 1))
        frames = 10 ** ((q / (2 ** bits - 1) * (hi - lo) + lo) / 20)
        idx = np.minimum(np.arange(env.shape[1]) // hop, frames.shape[1] - 1)
        env = frames[:, idx]
    if noise_mix:
        carrier = carrier + noise_mix * np.random.default_rng(seed).standard_normal(len(carrier)) * np.std(carrier)
    cb = filterbank(carrier, c)
    cenv = follow(cb, tau=0.05)
    return (cb / (cenv + 1e-4) * env).sum(0), env


def saw(f0, n, phase=0.0, top=SR / 2):
    """Band-limited sawtooth; `top` cuts the harmonics off lower (a darker, filtered synth)."""
    t = np.arange(n) / SR
    out = np.zeros(n)
    for h in range(1, int(top // f0) + 1):
        out += (-1) ** (h + 1) * np.sin(2 * math.pi * h * f0 * t + h * phase) / h
    return 2 / math.pi * out


def resonator(x, f, bw):
    """Time-varying two-pole resonance (f, bw arrays in Hz)."""
    r = np.exp(-math.pi * bw / SR)
    a1 = -2 * r * np.cos(2 * math.pi * f / SR)
    a2 = r * r
    y = np.zeros(len(x))
    y1 = y2 = 0.0
    xs = x.tolist()
    for n in range(len(xs)):
        yn = xs[n] * (1 - r[n]) - a1[n] * y1 - a2[n] * y2
        y[n] = yn
        y2, y1 = y1, yn
    return y


def talker(seconds=2.0, seed=4):
    """Synthetic modulator: a pulse train gliding 140 -> 200 Hz through two moving resonances ('formant-like'
    bumps of our choosing), with two hiss bursts above 4 kHz standing in for s sounds."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    f0 = 140 + 60 * t / seconds
    ph = np.cumsum(f0) / SR
    pulses = np.diff(np.floor(ph), prepend=0.0) * 1.0
    f1 = 500 + 300 * np.sin(2 * math.pi * 0.7 * t)
    f2 = 1500 + 700 * np.sin(2 * math.pi * 0.45 * t + 1.0)
    voiced = resonator(pulses, f1, np.full(n, 90.0)) + 0.6 * resonator(pulses, f2, np.full(n, 140.0))
    gate = np.ones(n)
    rng = np.random.default_rng(seed)
    hiss = np.zeros(n)
    for t0 in (0.55, 1.45):
        i0, i1 = int(t0 * SR), int((t0 + 0.18) * SR)
        gate[i0:i1] = 0.0
        burst = rng.standard_normal(i1 - i0)
        X = np.fft.rfft(burst)
        fr = np.fft.rfftfreq(len(burst), 1 / SR)
        X[fr < 4000] = 0
        hiss[i0:i1] = np.fft.irfft(X, len(burst)) * np.hanning(i1 - i0)
    v = voiced * gate
    return v / np.abs(v).max() + 0.5 * hiss / np.abs(hiss).max()


def band_energy(x, edges):
    sp = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    fr = np.fft.rfftfreq(len(x), 1 / SR)
    return np.array([sp[(fr >= a) & (fr < b)].sum() for a, b in zip(edges[:-1], edges[1:])])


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


def spectrogram(x, n=1024, hop=128, fmax=8000):
    win = np.hanning(n)
    S = np.array([np.abs(np.fft.rfft(x[i:i + n] * win)) for i in range(0, len(x) - n, hop)]).T
    fr = np.fft.rfftfreq(n, 1 / SR)
    S = S[fr <= fmax][::-1]
    db = 20 * np.log10(S / S.max() + 1e-9)
    return np.clip((db + 60) / 60, 0, 1)


def to_img(v, colour, size):
    rgb = np.array(BG, float)[None, None] * (1 - v[..., None]) + np.array(colour, float)[None, None] * v[..., None]
    return Image.fromarray(rgb.astype(np.uint8)).resize((size, size), Image.LANCZOS)


def chord(n):
    return saw(110, n) + saw(138.59, n, 0.3) + saw(164.81, n, 0.7)


def render(out, size=230):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Channel vocoder: the voice's band levels shape a synth chord; the result keeps the chord's pitch",
            fill=(200, 200, 210))
    ox = 20
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    c = bank_coeffs(16)
    f = np.geomspace(60, 10000, 400)
    H = np.abs(bank_response(c, f))
    fx = lambda v: ox + 4 + math.log(v / 60) / math.log(10000 / 60) * (size - 8)
    for k in range(16):
        db = np.clip(20 * np.log10(H[k] + 1e-12), -40, 0)
        col = (120 + 8 * k, 200 - 4 * k, 240 - 8 * k)
        dr.line([(fx(a), 44 - b / 40 * (size - 8)) for a, b in zip(f, db)], fill=col)
    dr.text((ox, 284), "16 bands, 120 Hz - 7 kHz (dB)", fill=(180, 180, 190))
    m = talker()
    car = chord(len(m))
    out_, _ = vocode(m, car, 16, noise_mix=0.15)
    for i, (x, col, lab) in enumerate(((m, (120, 200, 240), "modulator: synthetic 'voice'"),
                                       (car, (150, 220, 140), "carrier: A minor saw chord"),
                                       (out_, (240, 180, 90), "vocoded, 16 bands + 15% noise"))):
        ox = 265 + 245 * i
        im.paste(to_img(spectrogram(x), col, size), (ox, 40))
        dr.text((ox, 284), lab, fill=(180, 180, 190))
    im.save(out)
    return im


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="vocoder.png")
    ap.add_argument("--wav", help="also write modulator, carrier and vocoded result here")
    a = ap.parse_args()
    bad = 0
    total = 0

    def check(ok, msg):
        nonlocal bad, total
        total += 1
        print(("OK   " if ok else "FAIL ") + msg)
        bad += not ok

    c = bank_coeffs(16)
    H = np.abs(bank_response(c, c[0]))
    peak_err = float(np.abs(np.diag(H) - 1).max())
    f = np.geomspace(200, 6000, 600)
    tot = 10 * np.log10((np.abs(bank_response(c, f)) ** 2).sum(0))
    ripple = float(tot.max() - tot.min())
    check(peak_err < 1e-12 and ripple < 4.0, f"16 log-spaced bands (Wikipedia: 8 to 20 typical): each peaks at 1 on its centre ({peak_err:.0e}); "
          f"summed power ripples {ripple:.2f} dB from 200 Hz to 6 kHz")

    x = np.r_[np.zeros(SR // 10), np.sin(2 * math.pi * 1000 * np.arange(SR // 2) / SR)]
    e = follow(x[None, :], tau=0.01)[0]
    on = SR // 10
    t63 = (np.argmax(e[on:] >= (1 - math.exp(-1)) * 1.0) / SR)
    steady = e[on + SR // 5:]
    check(abs(t63 - 0.01) < 0.0015 and abs(steady.mean() - 1) < 0.01 and (steady.max() - steady.min()) < 0.05,
          f"envelope follower (rectify, one-pole 10 ms, x pi/2): a 1 kHz sine of amplitude 1 reads {steady.mean():.3f}, "
          f"reaches 63% in {t63 * 1000:.1f} ms, ripple {steady.max() - steady.min():.3f}")

    m = talker()
    n = len(m)
    car = saw(110, n)
    out, env = vocode(m, car, 16)
    sp = np.abs(np.fft.rfft(out[SR // 4:] * np.hanning(n - SR // 4))) ** 2
    fr = np.fft.rfftfreq(n - SR // 4, 1 / SR)
    near = np.abs(fr / 110 - np.round(fr / 110)) * 110 < 4
    on_grid = float(sp[near].sum() / sp.sum())
    check(on_grid > 0.98, f"the voice's pitch (140 -> 200 Hz) is discarded: {on_grid * 100:.2f}% of the output's power sits on the 110 Hz carrier's harmonics")

    ca = bank_coeffs(24)
    def levels(x):
        L = 20 * np.log10(follow(filterbank(x, ca), tau=0.02)[:, SR // 10:] + 1e-6)
        return L - L.max(0)
    Lm = levels(m)
    active = Lm > -30
    res = {}
    for nb in (4, 8, 16, 32):
        o, _ = vocode(m, saw(110, n), nb, noise_mix=0.3)
        Lo = levels(o)
        res[nb] = (float(np.abs(Lm - Lo)[active].mean()), float(np.corrcoef(Lm[active], Lo[active])[0, 1]))
    errs = [res[nb][0] for nb in (4, 8, 16, 32)]
    check(errs[0] > errs[1] > errs[2] > errs[3] and errs[2] < 7.0,
          "more bands follow the voice more closely: re-analysed with 24 other bands, the output's band levels differ from the "
          "voice's by " + ", ".join(f"{res[nb][0]:.2f} dB ({nb} bands)" for nb in (4, 8, 16, 32))
          + f"; level correlation {res[4][1]:.2f} -> {res[32][1]:.2f} (a 110 Hz carrier has gaps between harmonics)")

    hi_band = lambda x: band_energy(x, np.array([0, 4000, SR / 2]))
    seg = slice(int(0.57 * SR), int(0.71 * SR))
    def hiss_share(x):
        e_ = hi_band(x[seg])
        return e_[1] / e_.sum()
    dark = saw(110, n, top=3000)
    o_plain, _ = vocode(m, dark, 16)
    o_noise, _ = vocode(m, dark, 16, noise_mix=0.3)
    s_m, s_p, s_n = hiss_share(m), hiss_share(o_plain), hiss_share(o_noise)
    check(s_m > 0.9 and s_p < 0.2 and s_n > 0.5,
          f"an 's' (hiss above 4 kHz): {s_m * 100:.0f}% of the voice's power is high; a saw carrier with nothing above 3 kHz gives {s_p * 100:.0f}%, "
          f"with 30% noise mixed in {s_n * 100:.0f}% (Wikipedia: unvoiced sounds need noise in the carrier)")

    oc, _ = vocode(m, chord(n), 16)
    sp = np.abs(np.fft.rfft(oc[SR // 4:] * np.hanning(n - SR // 4)))
    fr = np.fft.rfftfreq(n - SR // 4, 1 / SR)
    strong = fr[(sp > 0.2 * sp.max()) & (fr < 1500)]
    roots = [110, 138.59, 164.81]
    ok_c = all(min(abs(f_ / r - round(f_ / r)) * r for r in roots) < 3 for f_ in strong)
    hit = [any(abs(f_ - h * r) < 3 for f_ in strong for h in range(1, 14)) for r in roots]
    check(ok_c and all(hit), f"a chord carrier makes the voice sing the chord: all {len(strong)} strong peaks below 1.5 kHz are harmonics of A, C#, E "
          "and each note is present")

    o16, env16 = vocode(m, saw(110, n), 16)
    oq, envq = vocode(m, saw(110, n), 16, quantize=(50, 8))
    sl = slice(SR // 10, n)
    lr = lambda v: 20 * np.log10(v[:, sl] + 1e-4)
    r_env = float(np.corrcoef(lr(env16).ravel(), lr(envq).ravel())[0, 1])
    bitrate = 16 * 50 * 8
    check(r_env > 0.95 and bitrate == 6400,
          f"16 bands x 50 frames/s x 8 bits = {bitrate / 1000:.1f} kbit/s of envelope data (Wikipedia: a good vocoder needs about 5); "
          f"quantised envelopes correlate {r_env:.3f} with the full ones in dB")

    tmp = tempfile.mkdtemp()
    wp = a.wav or os.path.join(tmp, "v.wav")
    final, _ = vocode(m, chord(n), 16, noise_mix=0.15)
    y = write_wav(wp, np.concatenate([m / np.abs(m).max(), chord(n) / 3, final / np.abs(final).max()]))
    back, sr = read_wav(wp)
    check(sr == SR and len(back) == len(y) and np.abs(back - y).max() <= 0.5 / 32767 + 1e-12,
          f"16-bit WAV round trip of the voice, the chord and the vocoded chord: {len(back)} samples")

    A = np.asarray(render(a.out), float)
    B = np.asarray(render(os.path.join(tmp, "b.png")), float)
    sd = float(A.mean(-1).std())
    check(np.array_equal(A, B) and sd > 10, f"render is deterministic and not blank (stddev {sd:.1f})")
    print(f"{total - bad}/{total} checks passed; wrote {a.out}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
