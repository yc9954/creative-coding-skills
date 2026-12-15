#!/usr/bin/env python3
"""Runs the Csound examples offline with the `csound` command and checks the audio (numpy only).

  1. ../tone.csd: each of its three notes has the scored pitch (220, 330, 440 Hz) within 0.5 Hz
  2. euclid_fm.csd with --smacro:FMTEST=2: foscili with kcps=100, car=5, mod=1 puts energy at 500 +/- 100k Hz,
     and the sideband amplitudes follow the Bessel functions |J_k(2)| (simple FM theory)
     control FMTEST=0: no modulation, the 600 Hz sideband is > 60 dB below the carrier
  3. euclid_fm.csd (the piece): the printed NOTE times are exactly the E(5,16) pattern at 1/8 s per step,
     every pitch is in the A major pentatonic set, and an onset is found in the audio within 12 ms of
     each NOTE time (control: the pattern rotated one step does not match) (envelope rise of 12 dB over 8 ms, refined to the steepest attack sample) with a
     spectral peak at the printed pitch
  4. same SEED -> byte-identical WAV; another SEED -> same rhythm, different pitches
  5. a spectrogram of the piece is written to --png
Usage: check_csound.py --png out.png [--wav out.wav]
"""
import argparse, os, re, subprocess, sys, tempfile, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PIECE = os.path.join(HERE, 'euclid_fm.csd')
TONE = os.path.join(HERE, '..', 'tone.csd')
fails = 0


def check(ok, msg):
    global fails
    print(('OK   ' if ok else 'FAIL ') + msg)
    fails += 0 if ok else 1


def run(csd, wav, *flags):
    r = subprocess.run(['csound', '-d', '-m0', *flags, '-o', wav, csd], capture_output=True, text=True, timeout=120)
    log = re.sub(r'\x1b\[[0-9;]*m|\[m', '', r.stdout + r.stderr)
    if r.returncode != 0 or '0 errors in performance' not in log:
        print(log[-2000:]); raise SystemExit(f'csound failed on {csd}')
    return log


def read(wav):
    with wave.open(wav) as w:
        sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
        x = np.frombuffer(w.readframes(n), dtype='<i2').astype(float) / 32768.0
    return sr, x.reshape(-1, ch)[:, 0]


def peak_hz(seg, sr, lo, hi):
    """Frequency of the largest spectral peak between lo and hi Hz (Hann window, zero-padded, parabolic)."""
    n = 1 << 18
    spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), n))
    f = np.fft.rfftfreq(n, 1 / sr)
    band = np.where((f >= lo) & (f <= hi))[0]
    i = band[np.argmax(spec[band])]
    a, b, c = np.log(spec[i - 1:i + 2] + 1e-12)
    return f[i] + 0.5 * (a - c) / (a - 2 * b + c) * (f[1] - f[0])


def amp_at(seg, sr, hz):
    """Amplitude of a stationary sine at hz (Hann window, coherent gain corrected)."""
    w = np.hanning(len(seg))
    n = 1 << 19
    spec = np.abs(np.fft.rfft(seg * w, n)) * 2 / w.sum()
    f = np.fft.rfftfreq(n, 1 / sr)
    i = np.argmin(np.abs(f - hz))
    return spec[i - 8:i + 9].max()


def bessel_j(k, x, terms=40):
    from math import factorial
    return sum((-1) ** m / (factorial(m) * factorial(m + k)) * (x / 2) ** (2 * m + k) for m in range(terms))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--png', required=True)
    ap.add_argument('--wav')
    a = ap.parse_args()
    tmp = tempfile.mkdtemp(prefix='csound-')

    # 1. tone.csd
    run(TONE, f'{tmp}/tone.wav')
    sr, x = read(f'{tmp}/tone.wav')
    got = [peak_hz(x[int((t + 0.3) * sr):int((t + 0.8) * sr)], sr, 100, 1000) for t in (0, 1, 2)]
    check(all(abs(g - w) < 0.5 for g, w in zip(got, (220, 330, 440))),
          'tone.csd pitches ' + ', '.join(f'{g:.2f}' for g in got) + ' Hz (scored 220, 330, 440)')

    # 2. FM spectrum against Bessel functions
    run(PIECE, f'{tmp}/fm2.wav', '--smacro:FMTEST=2')
    sr, x = read(f'{tmp}/fm2.wav')
    seg = x[int(0.5 * sr):int(1.5 * sr)]
    meas = {k: amp_at(seg, sr, 500 + 100 * k) for k in range(-3, 4)}
    want = {k: 0.3 * abs(bessel_j(abs(k), 2.0)) for k in meas}
    err = max(abs(meas[k] - want[k]) for k in meas)
    check(err < 0.01, 'FM index 2: amplitudes at ' + ', '.join(f'{500 + 100 * k}:{meas[k]:.4f}' for k in sorted(meas))
          + f' match 0.3*|J_k(2)| (max error {err:.4f})')
    run(PIECE, f'{tmp}/fm0.wav', '--smacro:FMTEST=0')
    sr, x0 = read(f'{tmp}/fm0.wav')
    seg0 = x0[int(0.5 * sr):int(1.5 * sr)]
    ratio = 20 * np.log10(amp_at(seg0, sr, 600) / amp_at(seg0, sr, 500))
    check(ratio < -60, f'control FM index 0: 600 Hz sideband {ratio:.1f} dB below the 500 Hz carrier')

    # 3. the piece
    log = run(PIECE, f'{tmp}/p7.wav', '--omacro:SEED=7')
    notes = [(float(t), float(f)) for t, f in re.findall(r'NOTE t=([\d.]+) f=([\d.]+)', log)]
    steps = [b * 16 + s for b in range(4) for s in range(16) if (s * 5) % 16 < 5]
    check([round(t / 0.125) for t, _ in notes] == steps and all(abs(t - round(t / 0.125) * 0.125) < 1e-9 for t, _ in notes),
          f'{len(notes)} NOTE times = E(5,16) steps {steps[:5]}... x 4 bars at 0.125 s')
    allowed = [220 * 2 ** ((d + 12 * o) / 12) for d in (0, 2, 4, 7, 9) for o in (0, 1)]
    check(all(min(abs(f - g) for g in allowed) < 1e-3 for _, f in notes), 'every pitch is in A major pentatonic (2 octaves)')
    sr, x = read(f'{tmp}/p7.wav')
    hop = int(0.002 * sr)
    env = np.array([np.sqrt(np.mean(x[i:i + hop] ** 2)) for i in range(0, len(x) - hop, hop)])
    lg = np.log(env + 1e-3)              # floor at -60 dBFS so the silent tail does not count
    rise = lg[4:] - lg[:-4]              # level change over 8 ms: an attack is +12 dB or more
    onsets = []
    for i in np.argsort(-rise):
        t = i * 0.002
        if rise[i] < np.log(4.0):
            break
        if all(abs(t - o) > 0.1 for o in onsets):
            onsets.append(t)
    onsets.sort()
    # refine each coarse onset to the sample: first sample in the 30 ms before it whose step |x[n+1]-x[n]|
    # reaches half the largest step there (the 4 ms attack has the steepest slope of the note)
    refined = []
    for o in onsets:
        i0, i1 = max(int((o - 0.03) * sr), 0), int((o + 0.012) * sr)
        d = np.abs(np.diff(x[i0:i1]))
        refined.append((i0 + int(np.argmax(d >= 0.5 * d.max()))) / sr)
    onsets = refined
    match = len(onsets) == len(notes) and all(abs(o - t) < 0.012 for o, (t, _) in zip(onsets, notes))
    check(match, f'{len(onsets)} onsets found in the audio, each within 12 ms of its NOTE time (max lag ' + (f'{max(o - t for o, (t, _) in zip(onsets, notes)) * 1000:.1f} ms)' if len(onsets) == len(notes) else '?)')
          + ('' if match else f' got {[round(float(o), 3) for o in onsets]}'))
    rot = [b * 16 + (s + 1) % 16 for b in range(4) for s in range(16) if (s * 5) % 16 < 5]
    hits = sum(any(abs(o - r * 0.125) < 0.012 for o in onsets) for r in rot)
    check(hits < len(rot) // 2, f'control: the same pattern rotated by one step matches only {hits}/{len(rot)} onsets')
    pitch_ok = 0
    for t, f in notes:
        seg = x[int((t + 0.02) * sr):int((t + 0.12) * sr)]
        pitch_ok += abs(peak_hz(seg, sr, f * 0.97, f * 1.03) - f) < 2 and amp_at(seg, sr, f) > 3 * amp_at(seg, sr, f * 2 ** (1 / 12) * 1.03)
    check(pitch_ok == len(notes), f'{pitch_ok}/{len(notes)} notes have a spectral peak at the printed pitch (stronger than a semitone away)')

    # 4. determinism
    run(PIECE, f'{tmp}/p7b.wav', '--omacro:SEED=7')
    log8 = run(PIECE, f'{tmp}/p8.wav', '--omacro:SEED=8')
    n8 = [(float(t), float(f)) for t, f in re.findall(r'NOTE t=([\d.]+) f=([\d.]+)', log8)]
    same = open(f'{tmp}/p7.wav', 'rb').read() == open(f'{tmp}/p7b.wav', 'rb').read()
    check(same, 'SEED=7 twice: byte-identical WAV')
    check([t for t, _ in n8] == [t for t, _ in notes] and [f for _, f in n8] != [f for _, f in notes],
          'SEED=8: same rhythm, different pitch sequence')

    # 5. spectrogram
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 4.2), dpi=100)
    ax.specgram(x + 1e-9, NFFT=2048, Fs=sr, noverlap=1536, cmap='magma', vmin=-120)
    ax.set_ylim(0, 3000); ax.set_xlim(0, len(x) / sr)
    for t, f in notes:
        ax.plot([t, t + 0.12], [f, f], color='#7fffd4', lw=1.2)
    ax.set_xlabel('seconds'); ax.set_ylabel('Hz')
    ax.set_title('euclid_fm.csd: E(5,16) FM bells, SEED=7 (cyan = printed carrier pitch)')
    fig.tight_layout(); fig.savefig(a.png); plt.close(fig)
    if a.wav:
        os.replace(f'{tmp}/p7.wav', a.wav)
    print(f'spectrogram -> {a.png}')
    print('csound: ALL PASSED' if not fails else f'csound: {fails} FAILED')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
