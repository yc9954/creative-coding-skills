#!/usr/bin/env python3
"""Wavetable oscillators: table lookup with 1-, 2- and 4-point interpolation, guard points, band-limited
mipmap tables (one per octave) against aliasing, and morphing between tables. Own numpy code.

Puckette, "Theory and Techniques of Electronic Music", section "Interpolation": a table holds one period
of a waveform; for a fractional index x take x0 = floor(x), f = x - x0 and
  1-point:  y[x0]
  2-point:  y[x0] + f (y[x0 + 1] - y[x0])
  4-point: -f(f-1)(f-2)/6 y[x0-1] + (f+1)(f-1)(f-2)/2 y[x0] - (f+1)f(f-2)/2 y[x0+1] + (f+1)f(f-1)/6 y[x0+2]
with guard points copied from the other end so the lookup never wraps. For a sine, the book reports the
error falling about 12 dB per doubling of the table for 2-point and 24 dB for 4-point.

Mipmaps are our own construction: a table for an octave holds only the harmonics that stay below
Nyquist at the top note of that octave, so a sweep never folds partials back; crossfading the two
nearest tables avoids a jump in brightness at octave borders.

    python3 wavetable.py --out wavetable.png [--wav sweep.wav]     (render + 10 checks, exit 1 on failure)
"""
import argparse, math, sys, time, wave
import numpy as np
from PIL import Image, ImageDraw

FS = 48000


def with_guards(table, k):
    """Append guard points: 1 before and 2 after for 4-point, 1 after for 2-point."""
    if k == 4:
        return np.concatenate([table[-1:], table, table[:2]])
    if k == 2:
        return np.concatenate([table, table[:1]])
    return table


def lookup(gtable, n, idx, k):
    """idx in [0, n): fractional table positions. gtable already has guard points for k."""
    x0 = np.floor(idx).astype(int)
    f = idx - x0
    if k == 1:
        return gtable[x0]
    if k == 2:
        return gtable[x0] + f * (gtable[x0 + 1] - gtable[x0])
    a, b, c, d = gtable[x0], gtable[x0 + 1], gtable[x0 + 2], gtable[x0 + 3]   # shifted by the leading guard
    return (-f * (f - 1) * (f - 2) / 6 * a + (f + 1) * (f - 1) * (f - 2) / 2 * b
            - (f + 1) * f * (f - 2) / 2 * c + (f + 1) * f * (f - 1) / 6 * d)


def lookup_wrap(table, idx, k):
    """Reference without guard points: indices wrapped modulo n."""
    n = len(table)
    x0 = np.floor(idx).astype(int)
    f = idx - x0
    y = lambda o: table[(x0 + o) % n]
    if k == 1:
        return y(0)
    if k == 2:
        return y(0) + f * (y(1) - y(0))
    return (-f * (f - 1) * (f - 2) / 6 * y(-1) + (f + 1) * (f - 1) * (f - 2) / 2 * y(0)
            - (f + 1) * f * (f - 2) / 2 * y(1) + (f + 1) * f * (f - 1) / 6 * y(2))


def saw_table(n, harmonics):
    """Band-limited sawtooth: sum_{m<=H} (2/pi) (-1)^(m+1) sin(m t) / m, built by inverse FFT."""
    spec = np.zeros(n // 2 + 1, complex)
    m = np.arange(1, harmonics + 1)
    spec[m] = -1j * (2 / np.pi) * ((-1.0) ** (m + 1)) / m * (n / 2)
    return np.fft.irfft(spec, n)


class Mipmap:
    """One table per octave: table j is used for f0 up to F_LO * 2^(j+1) and keeps harmonics below Nyquist there."""
    F_LO = 20.0

    def __init__(self, n=2048, octaves=11, make=saw_table):
        self.n = n
        self.tops = [self.F_LO * 2 ** (j + 1) for j in range(octaves)]
        self.tables = [with_guards(make(n, max(1, min(n // 2 - 1, int((FS / 2) / top)))), 4) for top in self.tops]
        self.H = [max(1, min(n // 2 - 1, int((FS / 2) / top))) for top in self.tops]

    def render(self, f0, crossfade=True):
        """f0: array of per-sample frequencies (Hz). Returns the signal."""
        phase = np.cumsum(f0 / FS)
        phase -= np.floor(phase)
        idx = phase * self.n
        oct_pos = np.log2(np.maximum(f0, self.F_LO) / self.F_LO)      # table j covers oct_pos in [j, j+1)
        j = np.clip(np.floor(oct_pos).astype(int), 0, len(self.tables) - 1)
        out = np.zeros_like(f0)
        for t in np.unique(j):
            m = j == t
            a = lookup(self.tables[t], self.n, idx[m], 4)
            if crossfade and t + 1 < len(self.tables):
                w = np.clip(oct_pos[m] - t, 0, 1)            # fade toward the duller table across the octave
                b = lookup(self.tables[t + 1], self.n, idx[m], 4)
                a = (1 - w) * a + w * b
            out[m] = a
        return out


def alias_db(sig, f0, fs=FS):
    """Power of everything that is not a harmonic of f0, relative to the total, in dB (Blackman window)."""
    n = len(sig)
    win = np.blackman(n)
    S = np.abs(np.fft.rfft(sig * win)) ** 2
    freqs = np.fft.rfftfreq(n, 1 / fs)
    h = np.round(freqs / f0)
    harm = (np.abs(freqs - h * f0) < 6 * fs / n) & (h >= 1)
    return 10 * math.log10(S[~harm & (freqs > 20)].sum() / S.sum())


def spectrogram(sig, n=1024, hop=256):
    win = np.hanning(n)
    frames = [np.abs(np.fft.rfft(sig[i:i + n] * win)) for i in range(0, len(sig) - n, hop)]
    S = 20 * np.log10(np.array(frames).T + 1e-9)
    return S


def to_img(S, lo=-100.0):
    S = S - S.max()
    t = np.clip((S - lo) / -lo, 0, 1)[::-1]
    r = (255 * np.clip(1.5 * t, 0, 1)).astype(np.uint8)
    g = (255 * np.clip(1.5 * t - 0.5, 0, 1)).astype(np.uint8)
    b = (255 * np.clip(3 * t - 2, 0, 1)).astype(np.uint8)
    return Image.fromarray(np.stack([r, g, b], -1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="wavetable.png")
    ap.add_argument("--wav", default=None)
    args = ap.parse_args()
    t0 = time.time()
    fails = 0

    def check(i, name, ok, info):
        nonlocal fails
        print(f"[{'PASS' if ok else 'FAIL'}] {i}. {name}: {info}")
        fails += 0 if ok else 1

    # 1.-2. RMS error of a sine table vs table size, 1-, 2- and 4-point
    rng = np.random.default_rng(1)
    sizes = [32, 64, 128, 256, 512, 1024]
    errs = {1: [], 2: [], 4: []}
    for n in sizes:
        tab = np.sin(2 * np.pi * np.arange(n) / n)
        x = rng.uniform(0, n, 200000)
        exact = np.sin(2 * np.pi * x / n)
        for k in (1, 2, 4):
            y = lookup(with_guards(tab, k), n, x, k)
            errs[k].append(20 * math.log10(math.sqrt(np.mean((y - exact) ** 2))))
    slope = {k: float(np.mean(np.diff(errs[k]))) for k in errs}
    check(1, "error per table doubling ~ -6 / -12 / -24 dB (1 / 2 / 4 point)",
          abs(slope[1] + 6) < 0.5 and abs(slope[2] + 12) < 0.5 and abs(slope[4] + 24) < 0.6,
          f"mean change per doubling: {slope[1]:.2f}, {slope[2]:.2f}, {slope[4]:.2f} dB")
    e128 = errs[4][sizes.index(128)]
    check(2, "4-point at 128 points matches Puckette's table (-144.7 dB)", abs(e128 + 144.7) < 1.5,
          f"RMS error at 128: 1-pt {errs[1][2]:.1f}, 2-pt {errs[2][2]:.1f}, 4-pt {e128:.1f} dB (RMS of the error, re amplitude 1)")

    # 3. guard points give exactly the wrapped lookup, never touching an index out of range
    tab = saw_table(256, 40)
    x = rng.uniform(0, 256, 50000)
    x[:4] = [0.0, 255.999999, 255.0, 1e-9]
    dmax = max(float(np.abs(lookup(with_guards(tab, k), 256, x, k) - lookup_wrap(tab, x, k)).max()) for k in (1, 2, 4))
    check(3, "guard points = modular indexing", dmax == 0.0, f"max difference over 50k indices incl. the ends: {dmax}")

    # 4. band-limited table: harmonic amplitudes 2/(pi m) up to H, nothing above
    tab = saw_table(2048, 50)
    A = np.abs(np.fft.rfft(tab)) / 1024
    m = np.arange(1, 51)
    herr = float(np.abs(A[1:51] - 2 / (np.pi * m)).max())
    check(4, "table harmonics 2/(pi m) up to H and zero above", herr < 1e-12 and A[51:].max() < 1e-12,
          f"max harmonic error {herr:.1e}; largest component above H {A[51:].max():.1e}")

    # 5. a single full-band table aliases at high notes; the mipmap does not
    mm = Mipmap()
    big = with_guards(saw_table(2048, 1023), 4)
    rows = []
    ok5 = True
    for f0 in (220.0 * 2 ** (7 / 12), 1244.5, 3520.0):
        N = 1 << 16
        ph = (np.arange(N) * f0 / FS) % 1.0
        naive = lookup(big, 2048, ph * 2048, 4)
        mip = mm.render(np.full(N, f0), crossfade=False)
        an, am = alias_db(naive, f0), alias_db(mip, f0)
        ok5 &= am < an - 25 and am < -60
        rows.append(f"{f0:.0f} Hz: one table {an:.1f} dB, mipmap {am:.1f} dB")
    check(5, "mipmapped tables remove aliasing", ok5, "; ".join(rows))

    # 6. phase accumulator in float64: measured frequency equals f0
    f0 = 440.0
    sig = mm.render(np.full(FS * 2, f0))
    zc = np.where((sig[:-1] < 0) & (sig[1:] >= 0))[0]        # saw resets downward; use the sine-like fundamental
    S = np.fft.rfft(sig * np.hanning(len(sig)))
    kpk = int(np.argmax(np.abs(S)))
    a, b, c = np.log(np.abs(S[kpk - 1:kpk + 2]))
    fest = (kpk + 0.5 * (a - c) / (a - 2 * b + c)) * FS / len(sig)
    check(6, "pitch is exact", abs(fest - f0) < 1e-3, f"spectral peak {fest:.5f} Hz for 440 Hz ({len(zc)} upward zero crossings in 2 s)")

    # 7. crossfading between octave tables keeps brightness continuous across a border
    def centroid(x):
        X = np.abs(np.fft.rfft(x * np.hanning(len(x))))
        fr = np.fft.rfftfreq(len(x), 1 / FS)
        return float((fr * X).sum() / X.sum())

    border = Mipmap.F_LO * 2 ** 6          # 1280 Hz, between tables 5 and 6
    jumps = {}
    for cf in (False, True):
        lo_ = centroid(mm.render(np.full(1 << 15, border * 0.999), crossfade=cf))
        hi_ = centroid(mm.render(np.full(1 << 15, border * 1.001), crossfade=cf))
        jumps[cf] = abs(hi_ - lo_)
    check(7, "crossfade removes the brightness step at an octave border", jumps[True] < 0.1 * jumps[False],
          f"spectral-centroid jump across {border:.0f} Hz: {jumps[False]:.0f} Hz without, {jumps[True]:.1f} Hz with crossfade")

    # 8. morphing: a crossfade between two tables gives exactly the mixed harmonic amplitudes
    n = 2048
    t1 = saw_table(n, 30)
    sq = np.fft.irfft(np.where(np.arange(n // 2 + 1) % 2 == 1, 1, 0) * (np.arange(n // 2 + 1) <= 30) *
                      (-1j) * (4 / np.pi) / np.maximum(np.arange(n // 2 + 1), 1) * (n / 2), n)
    w = 0.3
    mix = (1 - w) * t1 + w * sq
    Am = np.abs(np.fft.rfft(mix)) / (n / 2)
    m = np.arange(1, 31)
    pred = np.abs((1 - w) * (2 / np.pi) * ((-1.0) ** (m + 1)) / m + w * np.where(m % 2 == 1, 4 / (np.pi * m), 0))
    check(8, "morph = linear mix of harmonic spectra", float(np.abs(Am[1:31] - pred).max()) < 1e-12,
          f"max harmonic error {np.abs(Am[1:31] - pred).max():.1e} (saw -> square at 30%); third harmonic {Am[3]:.4f}")

    # 9. sweep 20 Hz -> 10 kHz: aliases fold below the note in the one-table version only
    T = 6.0
    tt = np.arange(int(FS * T)) / FS
    f_sweep = 20 * (10000 / 20) ** (tt / T)
    ph = np.cumsum(f_sweep / FS) % 1.0
    sweep_naive = lookup(big, 2048, ph * 2048, 4)
    sweep_mip = mm.render(f_sweep)
    # Gibbs overshoot of a band-limited saw is about 9% of the jump's half-height (peak ~1.18), so leave headroom
    check(9, "6 s sweep renders, finite, peak within the Gibbs overshoot", np.abs(sweep_mip).max() < 1.2 and np.isfinite(sweep_mip).all(),
          f"peak {np.abs(sweep_mip).max():.3f} (mipmap), {np.abs(sweep_naive).max():.3f} (one table); scale by about 0.85 before output")
    if args.wav:
        pcm = (np.clip(np.concatenate([sweep_naive, np.zeros(FS // 2), sweep_mip]) * 0.5, -1, 1) * 32767).astype(np.int16)
        with wave.open(args.wav, "wb") as wf:
            wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(FS); wf.writeframes(pcm.tobytes())

    # 10. render: error vs table size, and spectrograms of both sweeps
    Sa, Sb = spectrogram(sweep_naive), spectrogram(sweep_mip)
    ia = to_img(Sa).resize((520, 300))
    ib = to_img(Sb).resize((520, 300))
    W, H = 520 * 2 + 30, 300 + 260 + 70
    img = Image.new("RGB", (W, H), (14, 14, 18))
    d = ImageDraw.Draw(img)
    img.paste(ia, (10, 30))
    img.paste(ib, (540, 30))
    d.text((12, 10), "sweep 20 Hz - 10 kHz, one full-band table: aliases fold back", fill=(230, 230, 230))
    d.text((542, 10), "same sweep, octave mipmaps with crossfade", fill=(230, 230, 230))
    x0, y0, pw, ph_ = 70, 360, 900, 220
    d.rectangle((x0, y0, x0 + pw, y0 + ph_), outline=(90, 90, 100))
    lo, hi = -230, -10
    cols = {1: (240, 120, 90), 2: (240, 200, 90), 4: (110, 200, 240)}
    for k in (1, 2, 4):
        pts = [(x0 + pw * i / (len(sizes) - 1), y0 + ph_ * (hi - e) / (hi - lo)) for i, e in enumerate(errs[k])]
        d.line(pts, fill=cols[k], width=3)
        d.text((pts[-1][0] + 6, pts[-1][1] - 6), f"{k}-point", fill=cols[k])
    for i, n in enumerate(sizes):
        d.text((x0 + pw * i / (len(sizes) - 1) - 10, y0 + ph_ + 6), str(n), fill=(200, 200, 200))
    for v in (-210, -150, -90, -30):
        yy = y0 + ph_ * (hi - v) / (hi - lo)
        d.text((x0 - 50, yy - 6), f"{v} dB", fill=(200, 200, 200))
    d.text((x0, y0 - 18), "RMS error of sine-table lookup vs table size (points)", fill=(230, 230, 230))
    img.save(args.out)
    arr = np.asarray(img).astype(float)
    check(10, "render", arr.std() > 20, f"{args.out} {W}x{H}, pixel std {arr.std():.1f}")
    print(f"{10 - fails}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
