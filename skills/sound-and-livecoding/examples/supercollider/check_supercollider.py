#!/usr/bin/env python3
"""Renders nrt_pbind.scd with sclang + scsynth in non-realtime mode and checks the audio (numpy, matplotlib).

  1. tone mode: one 440 Hz note at amp 0.25 is 440 +/- 0.1 Hz, peak 0.25 +/- 0.002, silent after its
     release (sustain 1 s + 50 ms)
  2. piece: the 16 printed NOTE starts are exactly 0.001 + the running sum of the dur cell 0.25 0.25 0.5,
     each sustain is dur*legato (0.125 0.125 0.4), and every pitch is C minor pentatonic from C4 over two
     octaves, computed here from MIDI numbers without SuperCollider
  3. audio, OffsetOut: each note's first non-zero sample is exactly floor(start*44100)+1, and it sounds
     for sustain + 50 ms release within 2 ms (control: the sustain cell rotated by one does not fit);
     each note has a spectral peak at its printed pitch.
     Comparison, Out.ar ("block" mode): the same notes start on 64-sample control-block boundaries
  4. same seed -> byte-identical WAV; another seed -> same times, different pitches
  5. a spectrogram is written to --png
sclang will not start as root here (Qt WebEngine refuses root without its sandbox), so as root the
renders run as the unprivileged `nobody` user with a temporary HOME.
Usage: check_supercollider.py --png out.png [--wav out.wav]
"""
import argparse, os, re, shutil, subprocess, sys, tempfile, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCD = os.path.join(HERE, 'nrt_pbind.scd')
SR = 44100
fails = 0


def check(ok, msg):
    global fails
    print(('OK   ' if ok else 'FAIL ') + msg)
    fails += 0 if ok else 1


def run(tmp, name, seed, mode='piece'):
    wav = os.path.join(tmp, name)
    env = dict(os.environ, HOME=tmp, XDG_RUNTIME_DIR=tmp, QT_QPA_PLATFORM='offscreen')
    cmd = ['sclang', SCD, wav, str(seed), mode]
    if os.geteuid() == 0:
        cmd = ['runuser', '-u', 'nobody', '--', 'env', f'HOME={tmp}', f'XDG_RUNTIME_DIR={tmp}',
               'QT_QPA_PLATFORM=offscreen'] + cmd
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180, env=env, cwd=tmp)
    log = r.stdout + r.stderr
    if 'NRT done' not in log or not os.path.exists(wav) or 'ERROR' in log:
        print(log[-3000:]); raise SystemExit(f'sclang failed ({mode})')
    notes = [(float(t), float(f), float(s)) for t, f, s in re.findall(r'NOTE ([\d.]+) ([\d.]+) ([\d.]+)', log)]
    with wave.open(wav) as w:
        assert w.getframerate() == SR and w.getnchannels() == 1 and w.getsampwidth() == 2
        x = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(float) / 32767.0
    return wav, notes, x


def peak_hz(seg, lo, hi):
    n = 1 << 18
    spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), n))
    f = np.fft.rfftfreq(n, 1 / SR)
    band = np.where((f >= lo) & (f <= hi))[0]
    i = band[np.argmax(spec[band])]
    a, b, c = np.log(spec[i - 1:i + 2] + 1e-12)
    return f[i] + 0.5 * (a - c) / (a - 2 * b + c) * (f[1] - f[0])


def segments(x, floor=1e-4, gap=0.01):
    """(first, last) non-silent sample of each note: runs of |x| > floor split by more than `gap` s of silence."""
    on = np.nonzero(np.abs(x) > floor)[0]
    cut = np.nonzero(np.diff(on) > gap * SR)[0]
    return list(zip(np.r_[on[0], on[cut + 1]], np.r_[on[cut], on[-1]]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--png', required=True)
    ap.add_argument('--wav')
    a = ap.parse_args()
    tmp = tempfile.mkdtemp(prefix='sc-nrt-')
    if os.geteuid() == 0:
        shutil.chown(tmp, 'nobody')

    # 1. test tone
    _, tn, x = run(tmp, 'tone.wav', 1, 'tone')
    seg = x[int(0.2 * SR):int(0.9 * SR)]
    hz = peak_hz(seg, 400, 480)
    tail = np.abs(x[int(1.06 * SR):]).max()
    check(tn == [(0.001, 440.0, 1.0)] and abs(hz - 440) < 0.1 and abs(np.abs(seg).max() - 0.25) < 0.002 and tail < 1e-4,
          f'tone: {hz:.3f} Hz, peak {np.abs(seg).max():.4f}, after the release max {tail:.1e}')

    # 2. the printed score
    wav7, notes, x = run(tmp, 'p7.wav', 7)
    cell = [0.25, 0.25, 0.5]
    starts = 0.001 + np.r_[0, np.cumsum([cell[i % 3] for i in range(15)])]
    sus = [[0.125, 0.125, 0.4][i % 3] for i in range(16)]
    check(len(notes) == 16 and np.allclose([n[0] for n in notes], starts, atol=1e-6)
          and np.allclose([n[2] for n in notes], sus, atol=1e-6),
          f'{len(notes)} NOTE lines: starts = 0.001 + running sum of 0.25 0.25 0.5, sustain = dur*legato')
    allowed = [440 * 2 ** ((60 + d + 12 * o - 69) / 12) for o in (0, 1) for d in (0, 3, 5, 7, 10)]
    check(all(min(abs(f - g) for g in allowed) < 1e-3 for _, f, _ in notes),
          'every pitch is C minor pentatonic, C4 up two octaves (computed from MIDI numbers here)')

    # 3. the audio
    segs = segments(x)
    first = [int(s) for s, _ in segs]
    want = [int(np.floor(t * SR)) + 1 for t, _, _ in notes]
    check(first == want, f'OffsetOut: {len(segs)} notes, first sounding sample = floor(start*44100)+1 for every one'
          + ('' if first == want else f' (got {first[:6]}, want {want[:6]})'))
    lens = [(e - s) / SR for s, e in segs]
    err = [l - (s + 0.05) for l, (_, _, s) in zip(lens, notes)]
    check(len(lens) == 16 and max(abs(e) for e in err) < 0.002,
          f'each note sounds for sustain + 50 ms release (max error {max(abs(e) for e in err) * 1000:.2f} ms)')
    rot = sus[1:] + sus[:1]
    fit = sum(abs(l - (r + 0.05)) < 0.002 for l, r in zip(lens, rot))
    check(fit < 8, f'control: the sustain cell rotated by one fits only {fit}/16 notes')
    ok = 0
    for (t, f, s), (b, _) in zip(notes, segs):
        seg = x[b + int(0.02 * SR):b + int((s - 0.005) * SR)]
        ok += abs(peak_hz(seg, f * 0.97, f * 1.03) - f) < 2
    check(ok == 16, f'{ok}/16 notes have a spectral peak at the printed pitch')
    _, _, xb = run(tmp, 'block.wav', 7, 'block')
    fb = [int(s) for s, _ in segments(xb)]
    check(len(fb) == 16 and all((v - 1) % 64 == 0 for v in fb) and fb != want,
          f'comparison Out.ar: every note starts on a 64-sample block boundary (+1), {fb[1] - want[1]} samples from the OffsetOut start on note 2')

    # 4. determinism
    wav7b, _, _ = run(tmp, 'p7b.wav', 7)
    _, n8, _ = run(tmp, 'p8.wav', 8)
    check(open(wav7, 'rb').read() == open(wav7b, 'rb').read(), 'seed 7 twice: byte-identical WAV')
    check([n[0] for n in n8] == [n[0] for n in notes] and [n[1] for n in n8] != [n[1] for n in notes],
          'seed 8: same starts, different pitches')

    # 5. spectrogram
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 4.2), dpi=100)
    ax.specgram(x + 1e-7 * np.random.default_rng(0).standard_normal(len(x)), NFFT=2048, Fs=SR, noverlap=1792,
                cmap='magma', vmin=-120)
    ax.set_ylim(150, 1800); ax.set_xlim(0, 5.6)
    for t, f, s in notes:
        ax.plot([t, t + s], [f, f], color='#7fffd4', lw=1.4)
    ax.set_xlabel('seconds'); ax.set_ylabel('Hz')
    ax.set_title('nrt_pbind.scd: Pbind rendered with scsynth -N, seed 7 (lines = printed note, sustain)')
    fig.tight_layout(); fig.savefig(a.png); plt.close(fig)
    if a.wav:
        shutil.copy(wav7, a.wav)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'spectrogram -> {a.png}')
    print('supercollider: ALL PASSED' if not fails else f'supercollider: {fails} FAILED')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
