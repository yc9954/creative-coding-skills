#!/usr/bin/env python3
"""Runs generated Pure Data patches in Pd itself (pd -nogui -batch) and checks what Pd does.

  1. pdpatch.IO: for every object in the table, and for [route freq amp] and [route freq], Pd accepts a
     wire on each outlet/inlet the table lists and reports "connection failed" for the next one, and
     pdpatch.check() flags the same two wires
  2. examples/pd_osc_synth.py's patch, unchanged, with a test harness appended: OSC packets built by
     [oscformat] go into its [oscparse], [tabwrite~] records its [lop~] into a table that [soundfiler] writes at the end. Pd loads it with no connection
     errors; the audio is silent until /amp, then 220 Hz, a glide to 440 Hz that passes 330 Hz half-way
     through its 50 ms, then silent again after /amp 0 and its 30 ms ramp. Each steady level equals
     0.3 * |H(f)| of a one-pole low-pass y += k (x - y), k = 2 pi 4000 / 44100, worked out here
  3. same harness twice -> byte-identical WAV
  4. real UDP: Pd runs the same patch in real time with no audio device; OSC packets that this script
     encodes itself and sends to UDP port 9000 come out of its [route freq amp] (printed by the harness)
  5. a figure of the recorded run is written to --png
Usage: check_pd.py --png out.png [--keep dir]
"""
import argparse, math, os, re, shutil, socket, struct, subprocess, sys, tempfile, time, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pdpatch import IO, Patch, check, records  # noqa: E402

SR = 44100
fails = 0


def ok(cond, msg):
    global fails
    print(('OK   ' if cond else 'FAIL ') + msg)
    fails += 0 if cond else 1


def pd_batch(path, timeout=60):
    r = subprocess.run(['pd', '-nogui', '-batch', '-nosound', '-noprefs', '-stderr', path],
                       capture_output=True, text=True, timeout=timeout)
    return r.stdout + r.stderr


def refused(log):
    """(src, outlet, dst, inlet) of every wire Pd refused, from its 'connection failed' lines."""
    return {tuple(map(int, m)) for m in re.findall(r'(\d+) (\d+) (\d+) (\d+) \([^)]*\) connection failed', log)}


def io_table(tmp):
    """Build one patch per object: the object plus a control source [t a] and a sink [*~] (left inlet takes
    signal or control). Wire every outlet 0..n and inlet 0..n; Pd should refuse only port n."""
    agree = []
    cases = list(IO.items()) + [('route freq amp', (1, 3)), ('route freq', (2, 2))]
    for name, (n_in, n_out) in cases:
        p = Patch()
        x = p.obj(100, 100, name)
        src = p.obj(20, 20, 't a')
        sink = p.obj(20, 200, '*~')
        for o in range(n_out + 1):
            p.connect(x, o, sink, 0)
        for i in range(n_in + 1):
            p.connect(src, 0, x, i)
        q = p.obj(300, 20, 'loadbang'); m = p.msg(300, 50, '; pd quit'); p.connect(q, 0, m, 0)
        f = os.path.join(tmp, 'io.pd'); p.save(f)
        got = refused(pd_batch(f))
        want = {(x, n_out, sink, 0), (src, 0, x, n_in)}
        _, _, probs = check(open(f).read())
        agree.append((name, n_in, n_out, got == want, len(probs) == 2, got))
    bad = [a for a in agree if not (a[3] and a[4])]
    ok(not bad, f'Pd agrees with pdpatch.IO for {len(agree)} objects (each port the table lists is accepted, the next is refused, '
       'and pdpatch.check() flags the same 2 wires)' + ('' if not bad else f'; differs: {[(b[0], sorted(b[5])) for b in bad]}'))


OSC_PORT = 9000


def harness(src, wav, extra_print=False):
    """The generated patch text unchanged, then test boxes appended. Pd numbers every box including the
    comment, so appended boxes start after all of them."""
    recs = records(src)
    n = sum(1 for r in recs if r.split()[:2] in (['#X', 'obj'], ['#X', 'msg'], ['#X', 'floatatom'], ['#X', 'text']))
    idx = {}
    # find the boxes of the patch under test by their text
    i = 0
    for r in recs[1:]:
        f = r.split()
        if f[:2] in (['#X', 'obj'], ['#X', 'msg'], ['#X', 'floatatom'], ['#X', 'text']):
            t = ' '.join(f[4:])
            if t == 'oscparse': idx['parse'] = i
            if t.startswith('lop~'): idx['lop'] = i
            if t.startswith('route'): idx['route'] = i
            i += 1
    add, wires = [], []

    def box(text, kind='obj'):
        add.append(f'#X {kind} 600 {20 + 25 * len(add)} {text};')
        return n + len(add) - 1
    lb = box('loadbang')
    # record into a table and write it with [soundfiler] at the end: [writesf~] hands samples to a disk
    # thread, and in -batch mode (faster than real time) under load that file came out empty once
    box(f'table rec {int(1.4 * SR) // 64 * 64}')
    tw = box('tabwrite~ rec'); sf = box('soundfiler')
    wires += [(lb, 0, tw, 0), (idx['lop'], 0, tw, 0)]
    fmt_f = box('oscformat freq'); fmt_a = box('oscformat amp')
    wires += [(fmt_f, 0, idx['parse'], 0), (fmt_a, 0, idx['parse'], 0)]
    events = [(100, 'a', 0.3), (100, 'f', 220), (600, 'f', 440), (1100, 'a', 0)]
    for ms, which, v in events:
        d = box(f'delay {ms}'); m = box(str(v), 'msg')
        wires += [(lb, 0, d, 0), (d, 0, m, 0), (m, 0, fmt_f if which == 'f' else fmt_a, 0)]
    end = box('delay 1400'); stop = box(f'write -wave -bytes 2 {wav} rec \\; pd quit', 'msg')
    wires += [(lb, 0, end, 0), (end, 0, stop, 0), (stop, 0, sf, 0)]
    if extra_print:
        pf = box('print FREQ'); pa = box('print AMP')
        wires += [(idx['route'], 0, pf, 0), (idx['route'], 1, pa, 0)]
    return src + '\n'.join(add) + '\n' + '\n'.join(f'#X connect {a} {b} {c} {d};' for a, b, c, d in wires) + '\n'


def read(wav):
    with wave.open(wav) as w:
        assert w.getframerate() == SR and w.getnchannels() == 1 and w.getsampwidth() == 2
        return np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(float) / 32767.0


def peak_hz(seg, lo, hi):
    n = 1 << 18
    spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), n))
    f = np.fft.rfftfreq(n, 1 / SR)
    band = np.where((f >= lo) & (f <= hi))[0]
    i = band[np.argmax(spec[band])]
    a, b, c = np.log(spec[i - 1:i + 2] + 1e-12)
    return f[i] + 0.5 * (a - c) / (a - 2 * b + c) * (f[1] - f[0])


def inst_freq(x):
    n = len(x)
    X = np.fft.fft(x); h = np.zeros(n); h[0] = 1; h[1:(n + 1) // 2] = 2
    if n % 2 == 0: h[n // 2] = 1
    z = np.fft.ifft(X * h)
    return np.abs(z), np.diff(np.unwrap(np.angle(z))) * SR / (2 * np.pi)


def osc_packet(addr, value):
    def pad(b): return b + b'\0' * (4 - len(b) % 4)
    return pad(addr.encode()) + pad(b',f') + struct.pack('>f', value)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--png', required=True)
    ap.add_argument('--keep')
    a = ap.parse_args()
    tmp = tempfile.mkdtemp(prefix='pd-')

    # 1. inlet/outlet table against Pd
    io_table(tmp)

    # 2. the generated OSC synth, run in Pd
    synth = os.path.join(tmp, 'osc_synth.pd')
    subprocess.run([sys.executable, os.path.join(HERE, '..', 'examples', 'pd_osc_synth.py'), '--out', synth],
                   check=True, capture_output=True)
    src = open(synth).read()
    wav = os.path.join(tmp, 'run.wav')
    h = os.path.join(tmp, 'harness.pd'); open(h, 'w').write(harness(src, wav))
    log = pd_batch(h)
    ok('connection failed' not in log and 'error' not in log.lower() and os.path.exists(wav),
       'Pd loads the generated patch + harness with no connection failures or errors')
    x = read(wav)
    on = np.nonzero(np.abs(x) > 1e-6)[0]
    blk = lambda sec: int(sec * SR) // 64 * 64             # start of the 64-sample block that holds that time
    ok(blk(0.1) < on[0] <= blk(0.1) + 64,
       f'silent until /amp at 100 ms (sample {int(0.1 * SR)}): first non-zero sample {on[0]}, i.e. the ramp starts '
       f'with the 64-sample block that holds that time ({blk(0.1)})')
    k = 2 * math.pi * 4000 / SR
    H = lambda f: abs(k / (1 - (1 - k) * np.exp(-2j * math.pi * f / SR)))
    for lo, hi, f in ((0.2, 0.55, 220), (0.7, 1.05, 440)):
        seg = x[int(lo * SR):int(hi * SR)]
        hz = peak_hz(seg, f * 0.9, f * 1.1)
        amp = np.sqrt(2) * np.sqrt(np.mean(seg ** 2))
        ok(abs(hz - f) < 0.05 and abs(amp - 0.3 * H(f)) < 0.0001 and abs(amp - 0.3) > 0.0001,
           f'{lo}-{hi} s: {hz:.3f} Hz, amplitude {amp:.5f} (0.3*|H({f})| = {0.3 * H(f):.5f}; without the low-pass it would be 0.30000)')
    env, fi = inst_freq(x)
    mid = blk(0.6) + int(0.025 * SR)                      # line~ starts with the block that holds 600 ms
    fm = np.median(fi[mid - 44:mid + 44])
    ok(abs(fm - 330) < 3, f'glide 220 -> 440 Hz over 50 ms: {fm:.1f} Hz half-way through (linear in Hz: 330)')
    rel = blk(1.1) + int(0.03 * SR) + 1
    tail = np.abs(x[rel:]).max()
    ok(tail < 1e-6, f'silent again after /amp 0 and its 30 ms ramp (max {tail:.1e} from sample {rel})')
    # 3. determinism
    wav2 = os.path.join(tmp, 'run2.wav')
    h2 = os.path.join(tmp, 'harness2.pd'); open(h2, 'w').write(harness(src, wav2)); pd_batch(h2)
    ok(open(wav, 'rb').read()[44:] == open(wav2, 'rb').read()[44:], 'second run: identical samples')

    # 4. real UDP into [netreceive -u -b 9000]
    live = os.path.join(tmp, 'live.pd')
    stub = src.replace(r'\; pd dsp 1;', r'\; pd dsp 0;')   # no audio device here; DSP is not needed for this part
    open(live, 'w').write(harness(stub, os.path.join(tmp, 'live.wav'), extra_print=True).replace('delay 1400', 'delay 3000'))
    pr = subprocess.Popen(['pd', '-nogui', '-nosound', '-noprefs', '-stderr', live], stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True)
    time.sleep(1.2)
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    for addr, v in (('/freq', 330.0), ('/amp', 0.25), ('/freq', 523.25)):
        s.sendto(osc_packet(addr, v), ('127.0.0.1', OSC_PORT)); time.sleep(0.05)
    s.close()
    out, _ = pr.communicate(timeout=20)
    got = re.findall(r'(FREQ|AMP): ([\d.]+)', out)
    udp = [(k, float(v)) for k, v in got if not (k == 'AMP' and float(v) in (0.3, 0.0)) and not (k == 'FREQ' and float(v) in (220.0, 440.0))]
    ok(udp == [('FREQ', 330.0), ('AMP', 0.25), ('FREQ', 523.25)],
       f'UDP OSC sent by this script to port {OSC_PORT} reaches [route freq amp]: {udp}')

    # 5. figure
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    tt = np.arange(len(x)) / SR
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 4.6), dpi=100, sharex=True)
    ax1.plot(tt, x, lw=0.4, color='#3a6ea5'); ax1.set_ylabel('sample')
    ax1.set_title('pd_osc_synth patch run in Pd 0.54 (pd -batch), OSC /amp /freq from the harness, recorded by tabwrite~')
    sel = env[1:] > 0.05
    ax2.plot(tt[1:][sel], fi[sel], '.', ms=0.6, color='#c0392b'); ax2.set_ylim(0, 500)
    ax2.set_ylabel('Hz (instantaneous)'); ax2.set_xlabel('seconds')
    for v in (100, 600, 1100):
        for ax in (ax1, ax2): ax.axvline(v / 1000, color='gray', lw=0.6, ls='--')
    fig.tight_layout(); fig.savefig(a.png); plt.close(fig)
    if a.keep:
        os.makedirs(a.keep, exist_ok=True); shutil.copy(h, a.keep); shutil.copy(wav, a.keep)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'figure -> {a.png}')
    print('pd: ALL PASSED' if not fails else f'pd: {fails} FAILED')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
