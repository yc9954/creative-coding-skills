#!/usr/bin/env python3
"""Runs polyrhythm.ck offline with `chuck --silent` and checks the recorded audio (numpy, matplotlib).

  1. tone mode: a 440 Hz SinOsc at gain 0.5 is recorded at 440 +/- 0.1 Hz with amplitude 0.5 +/- 0.01
  2. clicks mode: two sporked shreds fire Impulse clicks every 1000 and every 1500 samples; the only
     non-zero samples in the file are exactly 1000, 1500, 2000, 3000, 4000, and sample 3000 holds both
     clicks summed (1.0, the shreds land on the same sample); the printed CLICK lines say the same.
     Control: without one extra sample of `now` after the loop, each shred's last click is lost
  3. piece: the printed NOTE samples are exactly k*17640 (3 per 1.2 s bar) and k*13230 (4 per bar),
     every pitch is in C major pentatonic, each voice's frequency band has exactly one onset per note,
     0-2 ms after its printed sample (the length of the attack; control: the grid shifted by half a step
     matches none), and each note has a spectral peak at its printed pitch
  4. same seed -> byte-identical WAV; another seed -> same NOTE samples, different pitches
  5. a spectrogram of the piece is written to --png
Usage: check_chuck.py --png out.png [--wav out.wav]
"""
import argparse, os, re, subprocess, sys, tempfile, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PIECE = os.path.join(HERE, 'polyrhythm.ck')
SR = 44100
fails = 0


def check(ok, msg):
    global fails
    print(('OK   ' if ok else 'FAIL ') + msg)
    fails += 0 if ok else 1


def run(wav, seed, mode='piece'):
    # chuck reads `file.ck:arg1:arg2` as arguments; the paths here have no ':' in them
    r = subprocess.run(['chuck', '--silent', f'--srate:{SR}', f'{PIECE}:{wav}:{seed}:{mode}'],
                       capture_output=True, text=True, timeout=120)
    log = r.stdout + r.stderr
    if r.returncode != 0 or not os.path.exists(wav):
        print(log[-2000:]); raise SystemExit(f'chuck failed ({mode})')
    return log


def read(wav):
    with wave.open(wav) as w:
        assert w.getframerate() == SR and w.getsampwidth() == 2, 'expected 16-bit WAV at 44.1 kHz'
        ch, n = w.getnchannels(), w.getnframes()
        x = np.frombuffer(w.readframes(n), dtype='<i2').astype(float) / 32767.0
    return x.reshape(-1, ch)[:, 0]


def peak_hz(seg, lo, hi):
    n = 1 << 18
    spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), n))
    f = np.fft.rfftfreq(n, 1 / SR)
    band = np.where((f >= lo) & (f <= hi))[0]
    i = band[np.argmax(spec[band])]
    a, b, c = np.log(spec[i - 1:i + 2] + 1e-12)
    return f[i] + 0.5 * (a - c) / (a - 2 * b + c) * (f[1] - f[0])


def amp_at(seg, hz):
    w = np.hanning(len(seg))
    spec = np.abs(np.fft.rfft(seg * w, 1 << 19)) * 2 / w.sum()
    f = np.fft.rfftfreq(1 << 19, 1 / SR)
    i = np.argmin(np.abs(f - hz))
    return spec[i - 8:i + 9].max()


def notes_of(log):
    return [(int(v), int(s), float(f)) for v, s, f in re.findall(r'NOTE (\d) (\d+) ([\d.]+)', log)]


def band_env(x, lo, hi):
    """Amplitude envelope of the lo..hi Hz band: flat FFT mask with Gaussian skirts, then the analytic signal.
    50 ms of silence is padded on both ends so the circular FFT filter cannot smear the end into the start."""
    pad = int(0.05 * SR)
    x = np.concatenate([np.zeros(pad), x, np.zeros(pad)])
    n = len(x)
    f = np.abs(np.fft.fftfreq(n, 1 / SR))
    mask = np.exp(-0.5 * np.maximum(0, np.maximum(lo - f, f - hi)) ** 2 / 40.0 ** 2)
    h = np.zeros(n); h[0] = 1; h[1:(n + 1) // 2] = 2
    if n % 2 == 0:
        h[n // 2] = 1
    return np.abs(np.fft.ifft(np.fft.fft(x) * mask * h))[pad:-pad]


def onsets_of(env, half=0.15, quiet=0.03):
    """Samples where the envelope rises through half the note peak (0.3) after 15 ms below `quiet`."""
    up = np.nonzero((env[1:] >= half) & (env[:-1] < half))[0] + 1
    q = int(0.02 * SR)
    return [int(i) for i in up if env[max(i - q, 0):max(i - q // 4, 0)].max(initial=0.0) < quiet]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--png', required=True)
    ap.add_argument('--wav')
    a = ap.parse_args()
    tmp = tempfile.mkdtemp(prefix='chuck-')

    # 1. test tone
    run(f'{tmp}/tone.wav', 1, 'tone')
    x = read(f'{tmp}/tone.wav')
    seg = x[int(0.2 * SR):int(0.9 * SR)]
    hz, amp = peak_hz(seg, 400, 480), amp_at(seg, 440)
    check(abs(hz - 440) < 0.1 and abs(amp - 0.5) < 0.01, f'tone: {hz:.3f} Hz, amplitude {amp:.4f} (want 440, 0.5)')

    # 2. sample-exact clicks from two shreds
    log = run(f'{tmp}/clicks.wav', 1, 'clicks')
    x = read(f'{tmp}/clicks.wav')
    nz = [int(i) for i in np.nonzero(np.abs(x) > 1e-6)[0]]
    printed = sorted(set(int(s) for s in re.findall(r'CLICK (\d+)', log)))
    check(nz == [1000, 1500, 2000, 3000, 4000] and printed == nz,
          f'clicks: non-zero samples {nz}, printed {printed}')
    check(abs(x[3000] - 1.0) < 1e-3 and all(abs(x[i] - 0.5) < 1e-3 for i in (1000, 1500, 2000, 4000)),
          f'clicks: sample 3000 = {x[3000]:.4f} (both shreds), the others = {x[1000]:.4f}')
    run(f'{tmp}/nohold.wav', 1, 'clicks-nohold')
    y = read(f'{tmp}/nohold.wav')
    nz0 = [int(i) for i in np.nonzero(np.abs(y) > 1e-6)[0]]
    check(nz0 == [1000, 1500, 2000, 3000] and abs(y[3000] - 0.5) < 1e-3,
          f'control without the 1-sample hold: {nz0}, sample 3000 = {y[3000]:.4f} (each shred loses its last click)')

    # 3. the piece
    log = run(f'{tmp}/p7.wav', 7)
    notes = notes_of(log)
    want = sorted([(3, k * 17640) for k in range(9)] + [(4, k * 13230) for k in range(12)], key=lambda v: (v[1], v[0]))
    got = sorted([(v, s) for v, s, _ in notes], key=lambda v: (v[1], v[0]))
    check(got == want, f'{len(notes)} NOTE lines at exactly k*17640 (voice 3) and k*13230 (voice 4) samples')
    allowed = [440 * 2 ** ((m - 69) / 12) for r in (48, 72) for m in (r, r + 2, r + 4, r + 7, r + 9)]
    check(all(min(abs(f - g) for g in allowed) < 1e-3 for _, _, f in notes), 'every pitch is in C major pentatonic')
    x = read(f'{tmp}/p7.wav')
    bands = {3: (110, 250), 4: (480, 950)}   # voice 3 plays 131-220 Hz, voice 4 plays 523-880 Hz
    shift = {3: 8820, 4: 6615}                 # half a step
    for v, (lo, hi) in bands.items():
        ons = onsets_of(band_env(x, lo, hi))
        ts = [s for vv, s, _ in notes if vv == v]
        lags = [o - t for o, t in zip(ons, ts)]
        # the 2 ms (88-sample) attack passes half level about 44 samples after keyOn
        check(len(ons) == len(ts) and all(0 <= d <= 88 for d in lags),
              f'voice {v}: {len(ons)} onsets in the {lo}-{hi} Hz band for {len(ts)} notes, each 0-2 ms after the printed sample (lags {min(lags)}..{max(lags)} samples)')
        hits = sum(any(0 <= o - (t + shift[v]) <= 88 for o in ons) for t in ts)
        check(hits == 0, f'control voice {v}: the grid shifted by half a step matches {hits}/{len(ts)} onsets')
    ok = 0
    for _, s, f in notes:
        seg = x[s + int(0.02 * SR):s + int(0.17 * SR)]
        ok += abs(peak_hz(seg, f * 0.97, f * 1.03) - f) < 2 and amp_at(seg, f) > 3 * amp_at(seg, f * 2 ** (1 / 12) * 1.03)
    check(ok == len(notes), f'{ok}/{len(notes)} notes have a spectral peak at the printed pitch')

    # 4. determinism
    run(f'{tmp}/p7b.wav', 7)
    n8 = notes_of(run(f'{tmp}/p8.wav', 8))
    check(open(f'{tmp}/p7.wav', 'rb').read() == open(f'{tmp}/p7b.wav', 'rb').read(), 'seed 7 twice: byte-identical WAV')
    check([(v, s) for v, s, _ in n8] == [(v, s) for v, s, _ in notes] and [f for *_, f in n8] != [f for *_, f in notes],
          'seed 8: same NOTE samples, different pitches')

    # 5. spectrogram
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 4.2), dpi=100)
    ax.specgram(x + 1e-7 * np.random.default_rng(0).standard_normal(len(x)), NFFT=4096, Fs=SR, noverlap=3584, cmap='magma', vmin=-120)
    ax.set_yscale('symlog', linthresh=100); ax.set_ylim(80, 1400); ax.set_xlim(0, len(x) / SR)
    for v, s, f in notes:
        ax.plot([s / SR, s / SR + 0.18], [f, f], color='#7fffd4' if v == 3 else '#ffd27f', lw=1.4)
    ax.set_xlabel('seconds'); ax.set_ylabel('Hz (log)')
    ax.set_title('polyrhythm.ck: 3 against 4 from two sporked shreds, seed 7 (lines = printed notes)')
    fig.tight_layout(); fig.savefig(a.png); plt.close(fig)
    if a.wav:
        os.replace(f'{tmp}/p7.wav', a.wav)
    print(f'spectrogram -> {a.png}')
    print('chuck: ALL PASSED' if not fails else f'chuck: {fails} FAILED')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
