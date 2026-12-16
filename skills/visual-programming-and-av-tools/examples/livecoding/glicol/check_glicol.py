#!/usr/bin/env python3
"""Runs the Glicol scenes through glicol-render (the `glicol` crate, no audio device) and checks the audio (numpy only).

  1. tone440: `sin 440 >> mul 0.5` peaks at 440 Hz (within 0.5 Hz) with peak 0.5, and left == right
  2. saw_lpf vs saw: `lpf 400.0 1.0` cuts the 10th harmonic (2200 Hz) by more than 20 dB and keeps the
     220 Hz fundamental within 6 dB
  3. live edit: tone660 is handed to the engine at 0.7 s at 120 bpm, but 440 Hz keeps playing until the
     2.0 s bar line, then 660 Hz plays (switch within 6 ms of the bar); no click: the largest sample-to-sample
     step around the switch is no bigger than anywhere else in the 660 Hz part
  4. a typo (`mull`) is refused: the engine returns error code 1 (parse) and the old 440 Hz sound keeps
     playing past the bar line at the same level
  5. seq: `seq 60 _ 67 _ 72 _ _ 64` gives onsets at 0, 1/4, 1/2 and 7/8 of each 2 s bar (within 12 ms)
     with pitches 261.6, 392.0, 523.3, 329.6 Hz (within 1%), i.e. 261.63 * 2^((midi-60)/12)
  6. choose: the same seed gives byte-identical audio, another seed different audio; every note is one
     of 60 62 64 67 69 72, and each note equals what a 10-line model predicts: choose draws a new value
     once per 128-sample block from a hashed counter (seed + block index, the integer noise of the dasp
     crate that Glicol uses), and seq reads it at the step's sample. The model explains why seed 2026
     plays ten C4s in a row from 1.75 s: the hash happens to land low at those blocks, it is not a bug
  7. ../glicol.glicol (the snippet in the skill): 440 Hz carrier whose loudness follows 0.5 + 0.3 sin(2 pi t),
     so its 10 ms peak envelope moves between 0.2 and 0.8 with a 1 s period
  8. piece.glicol: same seed identical, other seed different, finite, peak < 1; its spectrogram goes to --png
Usage: check_glicol.py --bin path/to/glicol-render --png out.png
"""
import argparse, os, re, subprocess, sys, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCENES = os.path.join(HERE, 'scenes')
SR = 44100
fails = 0


def check(ok, msg):
    global fails
    print(('OK   ' if ok else 'FAIL ') + msg)
    fails += 0 if ok else 1


def render(binp, out, secs, bpm, seed, scene, edit=None):
    cmd = [binp, out, str(secs), str(bpm), str(seed), os.path.join(SCENES, scene)]
    cmd[-1] = os.path.normpath(cmd[-1])
    if edit:
        cmd += [str(edit[0]), os.path.join(SCENES, edit[1])]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise SystemExit(f'glicol-render failed: {r.stderr}')
    x = np.fromfile(out, dtype='<f4').reshape(-1, 2)
    return x, r.stderr


def peak_hz(seg, lo, hi):
    """Frequency of the largest spectral peak between lo and hi Hz (Hann window, zero-padded, parabolic)."""
    n = 1 << 18
    spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), n))
    f = np.fft.rfftfreq(n, 1 / SR)
    band = np.where((f >= lo) & (f <= hi))[0]
    i = band[np.argmax(spec[band])]
    a, b, c = np.log(spec[i - 1:i + 2] + 1e-12)
    return f[i] + 0.5 * (a - c) / (a - 2 * b + c) * (f[1] - f[0])


def amp_at(seg, hz):
    w = np.hanning(len(seg))
    n = 1 << 19
    spec = np.abs(np.fft.rfft(seg * w, n)) * 2 / w.sum()
    f = np.fft.rfftfreq(n, 1 / SR)
    i = np.argmin(np.abs(f - hz))
    return spec[i - 8:i + 9].max()


def db(r):
    return 20 * np.log10(r)


def onsets(x, hop=441, on=0.3, off=0.05):
    """Onset times from a 10 ms peak envelope: a block above `on` after a block below `off`,
    refined to the first sample in that block whose |x| exceeds half the block peak."""
    env = np.array([np.abs(x[i:i + hop]).max() for i in range(0, len(x) - hop, hop)])
    out = []
    for k in range(len(env)):
        if env[k] > on and (k == 0 or env[k - 1] < off):
            s = k * hop
            if k > 0:  # the attack may start in the quiet block before
                s = (k - 1) * hop
            blk = np.abs(x[s:s + 2 * hop])
            out.append((s + int(np.argmax(blk > 0.5 * blk.max()))) / SR)
    return out


def pitches(x, ts, dur=0.04, lo=100, hi=1200):
    return [peak_hz(x[int(t * SR):int((t + dur) * SR)], lo, hi) for t in ts]


def choose_model(seed, block, notes):
    """Which item `choose` outputs in a given 128-sample block (dasp_signal::Noise, 1-D integer hash noise)."""
    m = (1 << 64) - 1
    k = seed + block
    x = ((k << 13) & m) ^ k
    v = (x * (((x * x) & m) * 15731 + 789221) + 1376312589) & m
    n = 1.0 - (v & 0x7fffffff) / 1073741824.0
    i = int((n * 0.5 + 0.5) * len(notes))
    return notes[0 if i == len(notes) else i]


def midi_hz(m):
    return 261.63 * 2 ** ((m - 60) / 12)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bin', required=True)
    ap.add_argument('--png', required=True)
    a = ap.parse_args()
    tmp = tempfile.mkdtemp(prefix='glicol_')
    r = lambda name, *args, **kw: render(a.bin, f'{tmp}/{name}.f32', *args, **kw)

    # 1. tone
    x, _ = r('tone', 1, 120, 1, 'tone440.glicol')
    s = x[SR // 4:]
    f = peak_hz(s[:, 0], 100, 2000)
    check(abs(f - 440) < 0.5, f'tone440: peak at {f:.2f} Hz (440)')
    check(abs(np.abs(s).max() - 0.5) < 0.005, f'tone440: peak level {np.abs(s).max():.4f} (0.5)')
    check(np.array_equal(x[:, 0], x[:, 1]), 'tone440: left == right')

    # 2. low-pass
    saw, _ = r('saw', 1, 120, 1, 'saw.glicol')
    lp, _ = r('saw_lpf', 1, 120, 1, 'saw_lpf.glicol')
    seg = slice(SR // 4, SR)
    h10 = db(amp_at(lp[seg, 0], 2200) / amp_at(saw[seg, 0], 2200))
    h1 = db(amp_at(lp[seg, 0], 220) / amp_at(saw[seg, 0], 220))
    check(h10 < -20, f'lpf 400: 10th harmonic (2200 Hz) changed by {h10:.1f} dB (< -20)')
    check(abs(h1) < 6, f'lpf 400: fundamental (220 Hz) changed by {h1:.1f} dB (within 6)')

    # 3. live edit lands on the bar line
    x, err = r('edit', 3, 120, 1, 'tone440.glicol', edit=(0.7, 'tone660.glicol'))
    m = re.search(r'edit handed to engine at sample (\d+)', err)
    handed = int(m.group(1)) / SR if m else -1
    check(abs(handed - 0.7) < 0.01, f'edit: code handed to the engine at {handed:.3f} s (0.7)')
    y = x[:, 0]
    f_before = peak_hz(y[int(1.4 * SR):int(1.98 * SR)], 100, 2000)
    f_after = peak_hz(y[int(2.02 * SR):int(2.9 * SR)], 100, 2000)
    check(abs(f_before - 440) < 1, f'edit: still {f_before:.1f} Hz between 1.4 and 1.98 s (old code)')
    check(abs(f_after - 660) < 1, f'edit: {f_after:.1f} Hz after 2.02 s (new code)')
    up = np.where((y[:-1] < 0) & (y[1:] >= 0))[0]
    per = np.diff(up)
    k = int(np.argmax(per < 83))  # periods: ~100 samples at 440 Hz, ~67 at 660 Hz
    t_sw = up[k] / SR
    check(abs(t_sw - 2.0) < 0.006, f'edit: pitch switches at {t_sw:.4f} s (bar line 2.0 s at 120 bpm)')
    d = np.abs(np.diff(y))
    near = d[int(1.99 * SR):int(2.01 * SR)].max()
    later = d[int(2.1 * SR):int(2.9 * SR)].max()
    check(near <= later * 1.05, f'edit: largest step near the switch {near:.4f} vs {later:.4f} later (no click)')

    # 4. typo
    x, err = r('typo', 3, 120, 1, 'tone440.glicol', edit=(0.7, 'typo.glicol'))
    codes = re.findall(r'engine error code (\d+)', err)
    check(codes[:1] == ['1'], f'typo: engine error codes {sorted(set(codes))} (1 = parse error)')
    y = x[:, 0]
    f_after = peak_hz(y[int(2.1 * SR):int(2.9 * SR)], 100, 2000)
    lvl = np.abs(y[int(2.1 * SR):]).max()
    check(abs(f_after - 440) < 1 and abs(lvl - 0.5) < 0.005,
          f'typo: old sound keeps playing after the bar ({f_after:.1f} Hz, peak {lvl:.3f})')

    # 5. seq
    x, _ = r('seq', 4, 120, 1, 'seq.glicol')
    y = x[:, 0]
    ts = onsets(y)
    want = [b * 2 + p * 2 for b in (0, 1) for p in (0, 0.25, 0.5, 0.875)]
    ok = len(ts) == len(want) and all(abs(t - w) < 0.012 for t, w in zip(ts, want))
    check(ok, f'seq: onsets {[round(t, 3) for t in ts]} (want {want})')
    hz = pitches(y, ts)
    exp = [midi_hz(m) for m in (60, 67, 72, 64)] * 2
    ok = len(hz) == len(exp) and all(abs(h / e - 1) < 0.01 for h, e in zip(hz, exp))
    check(ok, f'seq: pitches {[round(float(h), 1) for h in hz]} (want {[round(e, 1) for e in exp[:4]]} x2)')

    # 6. choose
    c1, _ = r('c1', 4, 120, 2026, 'choose.glicol')
    c2, _ = r('c2', 4, 120, 2026, 'choose.glicol')
    c7, _ = r('c7', 4, 120, 7, 'choose.glicol')
    check(np.array_equal(c1, c2), 'choose: same seed -> byte-identical audio')
    check(np.abs(c1 - c7).max() > 0.1, f'choose: seed 7 differs (max diff {np.abs(c1 - c7).max():.2f})')
    y = c1[:, 0]
    ts = onsets(y)
    allowed = {60, 62, 64, 67, 69, 72}
    notes = [int(round(60 + 12 * np.log2(h / 261.63))) for h in pitches(y, ts)]
    check(len(ts) >= 12 and set(notes) <= allowed and len(set(notes)) > 1,
          f'choose: {len(ts)} notes, midi {notes} all in {sorted(allowed)}')
    steps = [round(t / 0.25) for t in ts]
    model = [choose_model(2026, s * 11025 // 128, [60, 62, 64, 67, 69, 72]) for s in steps]
    check(notes == model, f'choose: every note matches the block-hash model ({sum(a == b for a, b in zip(notes, model))}/{len(notes)})')
    y7 = c7[:, 0]
    t7 = onsets(y7)
    n7 = [int(round(60 + 12 * np.log2(h / 261.63))) for h in pitches(y7, t7)]
    m7 = [choose_model(7, round(t / 0.25) * 11025 // 128, [60, 62, 64, 67, 69, 72]) for t in t7]
    check(len(n7) >= 12 and n7 == m7, f'choose: seed 7 notes {n7} match the model too')

    # 7. the skill's snippet
    x, _ = r('snippet', 3, 120, 1, '../../glicol.glicol')
    y = x[:, 0]
    f = peak_hz(y[SR // 4:], 100, 2000)
    env = np.array([np.abs(y[i:i + 441]).max() for i in range(0, len(y) - 441, 441)])
    tt = np.arange(len(env)) * 0.01 + 0.005
    model = 0.5 + 0.3 * np.sin(2 * np.pi * tt)
    err = np.abs(env - model).max()
    check(abs(f - 440) < 1 and err < 0.03 and abs(env.min() - 0.2) < 0.02 and abs(env.max() - 0.8) < 0.02,
          f'snippet glicol.glicol: {f:.1f} Hz, envelope {env.min():.3f}..{env.max():.3f}, max error vs 0.5+0.3 sin(2 pi t) {err:.3f}')

    # 8. piece
    p1, _ = r('p1', 8, 120, 2026, 'piece.glicol')
    p2, _ = r('p2', 8, 120, 2026, 'piece.glicol')
    p7, _ = r('p7', 8, 120, 7, 'piece.glicol')
    check(np.isfinite(p1).all() and 0.05 < np.abs(p1).max() < 1, f'piece: finite, peak {np.abs(p1).max():.3f} (< 1)')
    check(np.array_equal(p1, p2), 'piece: same seed -> byte-identical audio')
    check(np.abs(p1 - p7).max() > 0.1, 'piece: seed 7 gives a different melody')

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    y = p1.mean(axis=1)
    fig, ax = plt.subplots(figsize=(9, 4.2), dpi=100)
    ax.specgram(y + 1e-9, NFFT=2048, Fs=SR, noverlap=1536, cmap='magma', vmin=-120)
    ax.set_ylim(0, 3000); ax.set_xlim(0, len(y) / SR)
    for b in range(5):
        ax.axvline(b * 2, color='#7fffd4', lw=0.8, alpha=0.6)
    ax.set_xlabel('seconds'); ax.set_ylabel('Hz')
    ax.set_title('piece.glicol via the glicol crate, seed 2026, 120 bpm (cyan = bar lines)')
    fig.tight_layout(); fig.savefig(a.png); plt.close(fig)
    print(f'spectrogram -> {a.png}')
    for fn in os.listdir(tmp):
        os.remove(os.path.join(tmp, fn))
    os.rmdir(tmp)
    print('glicol: ALL PASSED' if not fails else f'glicol: {fails} FAILED')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
