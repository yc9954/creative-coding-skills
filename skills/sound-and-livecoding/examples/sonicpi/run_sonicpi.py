#!/usr/bin/env python3
"""Runs Sonic Pi 3.x headless (no Qt GUI) and measures what it plays.

Boots JACK with its dummy driver (no sound card) and Sonic Pi's own Ruby server
(/usr/lib/sonic-pi/app/server/ruby/bin/sonic-pi-server.rb, from the apt package sonic-pi-server),
sends code and recording commands over OSC the way the GUI does (spi_osc.py), and reads the WAV that
Sonic Pi's recorder writes. Checks:
  1. tempo: at use_bpm 120 the four ring notes start 0.5 s apart (within 15 ms; real time, so jitter)
  2. pitch: (ring :c4, :e4, :g4, :c5).tick plays 261.6, 329.6, 392.0, 523.3 Hz (within 1.5%)
  3. amp: amp 0.5 gives half the peak of amp 1 (ratio 0.45-0.55)
  4. with_fx :reverb leaves a tail: energy 0.3-1.5 s after the note is >20x the dry note's
  5. randomness: a fresh run's first rand is the same every run; use_random_seed 1234 repeats its
     stream, seed 1235 gives another one, choose() follows the seed
  6. piece.rb (four live_loops kept in step with cue/sync, melody from a seeded choose) is recorded
     twice with seed 2026 and once with seed 7: the same seed gives log spectrograms that correlate
     > 0.9 after alignment, the other seed correlates at least 0.05 less. The first take is drawn as a
     spectrogram to --png.
Sonic Pi records through its own mixer, in real time, as 16-bit WAV, so timing has a few ms of jitter.
Everything this script starts runs in its own process group and is stopped at the end.
Usage: run_sonicpi.py --png out.png [--wav out.wav]
"""
import argparse, os, shutil, signal, subprocess, sys, tempfile, time, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import spi_osc as osc  # noqa: E402

SERVER = '/usr/lib/sonic-pi/app/server/ruby/bin/sonic-pi-server.rb'
fails = 0


def check(ok, msg):
    global fails
    print(('OK   ' if ok else 'FAIL ') + msg)
    if not ok:
        fails += 1


def boot(tmp):
    """Start jackd (dummy) and the Sonic Pi server; return their Popen objects."""
    env = dict(os.environ, HOME=os.path.join(tmp, 'home'),
               PATH='/usr/bin:/bin:' + os.environ.get('PATH', ''))  # Sonic Pi's helpers want the distro ruby
    os.makedirs(env['HOME'])
    procs = []
    if subprocess.run(['pgrep', '-x', 'jackd'], capture_output=True).returncode != 0:
        procs.append(subprocess.Popen(['jackd', '-r', '-d', 'dummy', '-r', '44100', '-p', '1024'],
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                      start_new_session=True, env=env))
        time.sleep(1.5)
    log = open(os.path.join(tmp, 'server.log'), 'w')
    procs.append(subprocess.Popen(['/usr/bin/ruby', SERVER, '-u'], stdout=log, stderr=subprocess.STDOUT,
                                  start_new_session=True, env=env, cwd=tmp))
    for _ in range(120):
        time.sleep(0.5)
        if 'successfully booted' in open(log.name).read():
            return procs
    print(open(log.name).read()[-2000:])
    raise SystemExit('Sonic Pi server did not boot')


def shutdown(procs):
    for p in reversed(procs):
        try:
            os.killpg(p.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    time.sleep(1)
    for p in reversed(procs):
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        p.wait()


def record(code, tmp, name, done_marker, max_wait, tail):
    out = os.path.join(tmp, name + '.out')
    wav = os.path.join(tmp, name + '.wav')
    osc.start_recording()
    time.sleep(0.3)
    osc.run_code(code.replace('__OUT__', out))
    t0 = time.time()
    while not os.path.exists(out) and time.time() - t0 < max_wait:
        time.sleep(0.1)
    time.sleep(tail)
    osc.stop_all()
    osc.stop_recording()
    time.sleep(0.5)
    osc.save_recording(wav)
    for _ in range(50):
        time.sleep(0.1)
        if os.path.exists(wav) and os.path.getsize(wav) > 1000:
            break
    time.sleep(0.5)
    txt = open(out).read() if os.path.exists(out) else None
    return txt, read_wav(wav)


def read_wav(path):
    with wave.open(path) as w:
        sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
        assert w.getsampwidth() == 2, 'expected 16-bit'
        x = np.frombuffer(w.readframes(n), dtype=np.int16).reshape(-1, ch)
    return sr, x.astype(float).mean(axis=1) / 32768.0


def onsets(x, sr, thresh, min_gap=0.15):
    env = np.abs(x)
    hop = int(0.002 * sr)
    frames = np.array([env[i:i + hop].max() for i in range(0, len(env) - hop, hop)])
    on, last = [], -1e9
    for i in range(1, len(frames)):
        if frames[i] >= thresh and frames[i - 1] < thresh and (i - last) * hop / sr > min_gap:
            on.append(i * hop / sr)
            last = i
    return on


def peak_hz(seg, sr):
    f = np.fft.rfft(seg * np.hanning(len(seg)), n=len(seg) * 8)
    return np.argmax(np.abs(f)) * sr / (len(seg) * 8)


def logspec(x, sr, nfft=2048, hop=512):
    w = np.hanning(nfft)
    frames = np.array([np.abs(np.fft.rfft(x[i:i + nfft] * w)) for i in range(0, len(x) - nfft, hop)])
    hz = np.fft.rfftfreq(nfft, 1 / sr)
    return np.log10(frames[:, (hz > 80) & (hz < 2500)] + 1e-6)


def spec_corr(a, b, sr, seconds=8.0, hop=512):
    """Pearson correlation of two recordings' log spectrograms over `seconds`, after aligning them
    on the lag (within +-0.5 s) that best matches their frame-energy envelopes."""
    A, B = logspec(a, sr), logspec(b, sr)
    ea, eb = A.mean(axis=1), B.mean(axis=1)
    n = int(seconds * sr / hop)
    sa = int(np.argmax(ea > ea.min() + 0.5 * (ea.max() - ea.min())))
    best, lag = -2, 0
    for L in range(-int(0.5 * sr / hop), int(0.5 * sr / hop) + 1):
        sb = sa + L
        if sb < 0 or sb + n > len(eb) or sa + n > len(ea):
            continue
        c = np.corrcoef(ea[sa:sa + n], eb[sb:sb + n])[0, 1]
        if c > best:
            best, lag = c, L
    return float(np.corrcoef(A[sa:sa + n].ravel(), B[sa + lag:sa + lag + n].ravel())[0, 1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--png', required=True)
    ap.add_argument('--wav')
    a = ap.parse_args()
    if not os.path.exists(SERVER) or not shutil.which('jackd'):
        raise SystemExit('needs apt packages sonic-pi-server and jackd2')
    tmp = tempfile.mkdtemp(prefix='spi-')
    procs = boot(tmp)
    try:
        run_checks(tmp, a)
    finally:
        shutdown(procs)
        shutil.rmtree(tmp, ignore_errors=True)
    print('ALL SONIC PI CHECKS PASSED' if fails == 0 else f'{fails} SONIC PI CHECK(S) FAILED')
    sys.exit(1 if fails else 0)


def run_checks(tmp, a):
    code = open(os.path.join(HERE, 'checks.rb')).read()
    txt1, (sr, x) = record(code, tmp, 'checks1', None, 40, 1.0)
    txt2, _ = record(code, tmp, 'checks2', None, 40, 0.2)
    check(txt1 is not None and txt2 is not None, 'checks.rb ran to its end twice (File.write reached)')
    if txt1 is None or txt2 is None:
        return
    peak = np.abs(x).max()
    on = onsets(x, sr, peak * 0.05)
    print('onsets (s):', ' '.join(f'{t:.3f}' for t in on))
    # the reverb tail of the last note crosses the threshold again, so only the first 8 onsets are notes
    check(len(on) >= 8, f'at least 8 onsets found in the recording (got {len(on)})')
    if len(on) < 8:
        return
    on = on[:8]
    beats = np.array([0, 1, 2, 3, 5, 6, 8, 12]) * 0.5
    check(np.all(np.abs(np.array(on) - on[0] - beats) < 0.03), 'the 8 notes sit on beats 0 1 2 3 5 6 8 12 (within 30 ms)')
    gaps = np.diff(on[:4])
    check(np.all(np.abs(gaps - 0.5) < 0.015), f'tempo: ring notes 0.5 s apart at bpm 120 (gaps {np.round(gaps, 4)})')
    want = [261.63, 329.63, 392.00, 523.25]
    got = [peak_hz(x[int(t * sr) + 200:int(t * sr) + 200 + int(0.15 * sr)], sr) for t in on[:4]]
    check(all(abs(g / w - 1) < 0.015 for g, w in zip(got, want)), f'pitch: ring/tick C4 E4 G4 C5 -> {np.round(got, 1)} Hz')
    p1 = np.abs(x[int(on[4] * sr):int((on[4] + 0.3) * sr)]).max()
    p2 = np.abs(x[int(on[5] * sr):int((on[5] + 0.3) * sr)]).max()
    check(0.45 < p2 / p1 < 0.55, f'amp: amp 0.5 / amp 1 peak ratio {p2 / p1:.3f}')

    def tail(t):
        s = x[int((t + 0.3) * sr):int((t + 1.5) * sr)]
        return float(np.mean(s ** 2))
    dry, wet = tail(on[6]), tail(on[7])
    check(wet > 20 * dry and wet > 1e-7, f'reverb tail energy wet/dry = {wet / max(dry, 1e-12):.0f}x')
    r1, r2 = eval(txt1), eval(txt2)  # our own File.write output: a Ruby array literal of floats and ints
    first, seeded, again, other, picks = r1
    print('first rand', first, 'seeded', seeded, 'picks', picks)
    check(r1[0] == r2[0], f'a fresh run starts from the same seed: first rand {first} in both runs')
    check(seeded == again and r1[1] == r2[1], 'use_random_seed 1234 repeats the same rand stream (within and across runs)')
    check(seeded != other, 'use_random_seed 1235 gives a different stream')
    check(r1[4] == r2[4] and all(p in (60, 62, 64, 67, 69) for p in picks), f'choose() follows the seed: {picks}')

    piece = open(os.path.join(HERE, 'piece.rb')).read()
    t1, (sr, y) = record(piece, tmp, 'piece1', None, 30, 0.6)
    t2, (_, y2) = record(piece, tmp, 'piece2', None, 30, 0.6)
    t3, (_, y3) = record(piece.replace('use_random_seed 2026', 'use_random_seed 7'), tmp, 'piece3', None, 30, 0.6)
    check(t1 == t2 == t3 == 'done', 'piece.rb reached beat 16 three times (seed 2026 twice, seed 7 once)')
    o1 = onsets(y, sr, np.abs(y).max() * 0.1, 0.2)
    c_same, c_other = spec_corr(y, y2, sr), spec_corr(y, y3, sr)
    check(c_same > 0.9, f'piece: same seed -> log spectrograms correlate {c_same:.3f} after alignment')
    check(c_other < c_same - 0.05, f'control: seed 7 -> correlation {c_other:.3f} (lower than {c_same:.3f})')
    if a.wav:
        with wave.open(a.wav, 'w') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
            w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes())
    i0 = max(int(o1[0] * sr) - int(0.1 * sr), 0) if o1 else 0
    seg = y[i0:i0 + int(8.5 * sr)]
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(10, 4.2), dpi=110)
    ax.specgram(seg + 1e-9, NFFT=2048, Fs=sr, noverlap=1536, cmap='magma', vmin=-130)
    ax.set_ylim(0, 2500)
    ax.set_xlabel('seconds'); ax.set_ylabel('Hz')
    ax.set_title('Sonic Pi 3.2 (headless server + JACK dummy): seeded live_loops, hollow pad + pretty_bell + sine pulse')
    fig.tight_layout(); fig.savefig(a.png); plt.close(fig)
    print(f'spectrogram -> {a.png}')


if __name__ == '__main__':
    main()
