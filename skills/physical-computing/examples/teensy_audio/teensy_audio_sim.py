#!/usr/bin/env python3
"""Teensy Audio Library style block engine, simulated on the host (our own code, not PJRC's).

Models the rules PJRC documents for the Teensy Audio Library, so a patch can be planned and its
AudioMemory sized before any board is plugged in:
  - audio moves in blocks of AUDIO_BLOCK_SAMPLES = 128 int16 samples (about 2.9 ms at 44.1 kHz);
  - every object's update() runs once per block, in the order the objects were created;
  - one output may feed any number of inputs (the block is shared), but an input takes one cord and
    "only the last connection will work";
  - a cord from a later object back to an earlier one works but adds a 1-block delay and holds memory;
  - a missing input reads as NULL, treated as a block of silence; allocate() can fail when the pool
    set by AudioMemory(n) is used up, and the object then sends nothing;
  - receiveReadOnly shares a block, receiveWritable copies it when others still hold it;
  - every block taken must be released; AudioMemoryUsageMax() is the peak, used to size AudioMemory.
Reference counting, the mixer/amp/multiply/envelope/delay maths and the delay's block storage are
this file's own model, not the library's code. It also writes Arduino C++ for the same patch.

Usage:  teensy_audio_sim.py --selftest [--out patch.png] [--cpp patch.ino]
"""
import argparse, math, os, re, shutil, subprocess, sys, tempfile
import numpy as np

BLOCK = 128
FS = 44100
I16 = (-32768, 32767)


class Block:
    __slots__ = ('data', 'ref')

    def __init__(self):
        self.data = np.zeros(BLOCK, np.int16); self.ref = 1


class Pool:
    """AudioMemory(n): a fixed number of blocks, with usage, peak and failure counts."""

    def __init__(self, n):
        self.n, self.used, self.max_used, self.fails = n, 0, 0, 0

    def allocate(self):
        if self.used >= self.n:
            self.fails += 1; return None
        self.used += 1; self.max_used = max(self.max_used, self.used)
        b = Block(); b.data[:] = 12345  # old contents: the object has to write every sample
        return b

    def release(self, b):
        if b is None: return
        b.ref -= 1
        assert b.ref >= 0, 'block released twice'
        if b.ref == 0: self.used -= 1


def sat(x):
    return np.clip(np.rint(x), *I16).astype(np.int16)


class AudioStream:
    n_in, n_out, writable = 0, 1, False
    cpp_class = 'AudioStream'

    def __init__(self, eng, name):
        self.eng, self.name = eng, name
        self.queue = [None] * self.n_in
        eng.add(self)

    # the four calls an update() uses
    def allocate(self): return self.eng.pool.allocate()
    def release(self, b): self.eng.pool.release(b)

    def receive_read_only(self, i):
        b, self.queue[i] = self.queue[i], None
        return b

    def receive_writable(self, i):
        b = self.receive_read_only(i)
        if b is not None and b.ref > 1:
            nb = self.allocate()
            if nb is not None: nb.data[:] = b.data
            self.release(b); b = nb
        return b

    def transmit(self, b, ch=0):
        for dst, inp in self.eng.fanout.get((self, ch), []):
            old = dst.queue[inp]
            if old is not None: self.release(old)  # not read since last time: dropped
            b.ref += 1; dst.queue[inp] = b

    def update(self): pass
    def cpp_init(self): return []


class Waveform(AudioStream):
    """32-bit phase accumulator oscillator (sine, sawtooth, square)."""
    cpp_class = 'AudioSynthWaveform'

    def __init__(self, eng, name, freq=440.0, amp=0.5, shape='sine'):
        super().__init__(eng, name); self.freq, self.amp, self.shape, self.phase = freq, amp, shape, 0
        self.freq0, self.amp0 = freq, amp  # what setup() starts with; loop() may change freq later

    def update(self):
        if self.amp == 0: return
        b = self.allocate()
        if b is None: return
        inc = int(self.freq * 4294967296.0 / FS)
        ph = (self.phase + inc * np.arange(BLOCK, dtype=np.uint64)) % 4294967296
        self.phase = int((self.phase + inc * BLOCK) % 4294967296)
        x = ph / 4294967296.0
        w = {'sine': np.sin(2 * np.pi * x), 'sawtooth': 2 * x - 1, 'square': np.where(x < 0.5, 1.0, -1.0)}[self.shape]
        b.data[:] = sat(w * self.amp * 32767)
        self.transmit(b); self.release(b)

    def cpp_init(self):
        shape = {'sine': 'WAVEFORM_SINE', 'sawtooth': 'WAVEFORM_SAWTOOTH', 'square': 'WAVEFORM_SQUARE'}[self.shape]
        return [f'{self.name}.begin({self.amp0:g}, {self.freq0:g}, {shape});']


class Impulse(AudioStream):
    """Test source: one full-scale sample at the start of its first block, NULL after."""
    cpp_class = None

    def __init__(self, eng, name):
        super().__init__(eng, name); self.done = False

    def update(self):
        if self.done: return
        b = self.allocate()
        if b is None: return
        b.data[:] = 0; b.data[0] = 32767; self.done = True
        self.transmit(b); self.release(b)


class Mixer4(AudioStream):
    """Four inputs, one gain each; the first block present is taken writable, the rest read-only."""
    n_in, cpp_class = 4, 'AudioMixer4'

    def __init__(self, eng, name, gains=(1, 1, 1, 1)):
        super().__init__(eng, name); self.gains = list(gains)

    def update(self):
        out = None; acc = None
        for i in range(4):
            if out is None:
                b = self.receive_writable(i)
                if b is None: continue
                out, acc = b, b.data.astype(np.float64) * self.gains[i]
            else:
                b = self.receive_read_only(i)
                if b is None: continue
                acc = acc + b.data.astype(np.float64) * self.gains[i]; self.release(b)
        if out is None: return
        out.data[:] = sat(acc); self.transmit(out); self.release(out)

    def cpp_init(self):
        return [f'{self.name}.gain({i}, {g:g});' for i, g in enumerate(self.gains) if g != 1]


class Amplifier(AudioStream):
    n_in, cpp_class, writable = 1, 'AudioAmplifier', True

    def __init__(self, eng, name, gain=1.0):
        super().__init__(eng, name); self.gain = gain

    def update(self):
        b = self.receive_writable(0)
        if b is None: return
        b.data[:] = sat(b.data.astype(np.float64) * self.gain)
        self.transmit(b); self.release(b)

    def cpp_init(self): return [f'{self.name}.gain({self.gain:g});']


class Envelope(AudioStream):
    """Linear attack/release gate (this file's own simple envelope), applied per sample."""
    n_in, cpp_class, writable = 1, 'AudioEffectEnvelope', True

    def __init__(self, eng, name, attack_ms=5.0, release_ms=120.0):
        super().__init__(eng, name)
        self.attack_ms, self.release_ms, self.level, self.gate = attack_ms, release_ms, 0.0, False

    def note_on(self): self.gate = True
    def note_off(self): self.gate = False

    def update(self):
        b = self.receive_writable(0)
        if b is None: return
        step = 1000.0 / FS / (self.attack_ms if self.gate else self.release_ms)
        target = 1.0 if self.gate else 0.0
        env = np.empty(BLOCK)
        for k in range(BLOCK):
            self.level = min(target, self.level + step) if self.level < target else max(target, self.level - step)
            env[k] = self.level
        b.data[:] = sat(b.data.astype(np.float64) * env)
        self.transmit(b); self.release(b)

    def cpp_init(self): return [f'{self.name}.attack({self.attack_ms:g});', f'{self.name}.release({self.release_ms:g});']


class Delay(AudioStream):
    """Delay line kept as blocks from the pool, so a long delay shows up in AudioMemoryUsage."""
    n_in, cpp_class = 1, 'AudioEffectDelay'

    def __init__(self, eng, name, ms=100.0):
        super().__init__(eng, name)
        self.ms = ms; self.samples = int(round(ms * FS / 1000)); self.hist = []

    def update(self):
        b = self.receive_read_only(0)
        if b is None:
            b = self.allocate()
            if b is not None: b.data[:] = 0
        self.hist.append(b)
        need = self.samples // BLOCK + 2
        while len(self.hist) > need: self.release(self.hist.pop(0))
        cat = np.concatenate([h.data if h is not None else np.zeros(BLOCK, np.int16) for h in self.hist])
        cat = np.concatenate([np.zeros(max(0, need * BLOCK - len(cat)), np.int16), cat])
        start = len(cat) - BLOCK - self.samples
        out = self.allocate()
        if out is None: return
        out.data[:] = cat[start:start + BLOCK]
        self.transmit(out); self.release(out)

    def cpp_init(self): return [f'{self.name}.delay(0, {self.ms:g});']


class Peak(AudioStream):
    n_in, n_out, cpp_class = 1, 0, 'AudioAnalyzePeak'

    def __init__(self, eng, name):
        super().__init__(eng, name); self.peak = 0

    def update(self):
        b = self.receive_read_only(0)
        if b is None: return
        self.peak = max(self.peak, int(np.abs(b.data.astype(np.int32)).max())); self.release(b)


class Output(AudioStream):
    """Stand-in for an I2S/DAC output: records what it receives; a NULL block plays as silence."""
    n_in, n_out, cpp_class = 2, 0, 'AudioOutputI2S'

    def __init__(self, eng, name):
        super().__init__(eng, name); self.rec = [[], []]

    def update(self):
        for ch in range(2):
            b = self.receive_read_only(ch)
            self.rec[ch].append(b.data.copy() if b is not None else np.zeros(BLOCK, np.int16))
            self.release(b)

    def channel(self, ch=0): return np.concatenate(self.rec[ch]) if self.rec[ch] else np.zeros(0, np.int16)


class Engine:
    def __init__(self, memory=64):
        self.pool, self.objs, self.fanout, self.inputs, self.cords, self.replaced = Pool(memory), [], {}, {}, [], []

    def add(self, o): self.objs.append(o)

    def connect(self, src, out, dst, inp):
        """AudioConnection(src, out, dst, inp). A second cord into the same input replaces the first."""
        assert out < src.n_out and inp < dst.n_in, f'no port {src.name}:{out} -> {dst.name}:{inp}'
        old = self.inputs.get((dst, inp))
        if old is not None:
            self.fanout[old].remove((dst, inp)); self.replaced.append((old[0].name, dst.name, inp))
            self.cords = [c for c in self.cords if not (c[2] is dst and c[3] == inp)]
        self.inputs[(dst, inp)] = (src, out)
        self.fanout.setdefault((src, out), []).append((dst, inp))
        self.cords.append((src, out, dst, inp))

    def backward_cords(self):
        order = {o: i for i, o in enumerate(self.objs)}
        return [c for c in self.cords if order[c[0]] >= order[c[2]]]

    def update(self, n=1, every_block=None):
        for k in range(n):
            if every_block: every_block(k)
            for o in self.objs: o.update()

    def parked(self):
        return sum(1 for o in self.objs for b in o.queue if b is not None)

    def to_cpp(self, memory=None):
        """Arduino sketch for this patch: one declaration per object, one AudioConnection per cord."""
        L = ['#include <Audio.h>', '', '// objects, in update order']
        for o in self.objs:
            if o.cpp_class is None: raise ValueError(f'{o.name} is a test-only object')
            L.append(f'{o.cpp_class:<22}{o.name};')
        L.append('')
        for i, (s, so, d, di) in enumerate(self.cords, 1):
            L.append(f'AudioConnection          patchCord{i}({s.name}, {so}, {d.name}, {di});')
        L += ['', 'void setup() {', f'  AudioMemory({memory or self.pool.max_used + 4});']
        for o in self.objs: L += ['  ' + s for s in o.cpp_init()]
        L += ['}', '', 'void loop() {', '  // note changes and env noteOn()/noteOff() go here (the simulator does them per block)', '}', '']
        return '\n'.join(L)


# a small stand-in header with the same names and argument counts, for a g++ syntax check only
STUB_H = r'''
#pragma once
class AudioStream {};
struct AudioConnection { AudioConnection(AudioStream&, unsigned char, AudioStream&, unsigned char) {} };
#define WAVEFORM_SINE 0
#define WAVEFORM_SAWTOOTH 1
#define WAVEFORM_SQUARE 2
inline void AudioMemory(int) {}
struct AudioSynthWaveform : AudioStream { void begin(float, float, int) {} };
struct AudioMixer4 : AudioStream { void gain(unsigned, float) {} };
struct AudioAmplifier : AudioStream { void gain(float) {} };
struct AudioEffectEnvelope : AudioStream { void attack(float) {} void release(float) {} };
struct AudioEffectDelay : AudioStream { void delay(unsigned char, float) {} };
struct AudioAnalyzePeak : AudioStream {};
struct AudioOutputI2S : AudioStream {};
'''


# ---------------------------------------------------------------- example patch

def demo_patch(memory=64):
    """saw + square -> mixer -> envelope -> delay with feedback -> output; the feedback cord runs backward."""
    e = Engine(memory)
    osc1 = Waveform(e, 'osc1', 110.0, 0.5, 'sawtooth')
    osc2 = Waveform(e, 'osc2', 165.0, 0.3, 'square')
    mix1 = Mixer4(e, 'mix1', (0.6, 0.4, 0, 0))
    env1 = Envelope(e, 'env1', 4.0, 90.0)
    echo = Mixer4(e, 'echo', (1.0, 0.55, 0, 0))   # 0: dry, 1: feedback (from fb, created later)
    dly1 = Delay(e, 'dly1', 180.0)
    fb = Amplifier(e, 'fb', 1.0)
    peak1 = Peak(e, 'peak1')
    out = Output(e, 'i2s1')
    for c in [(osc1, 0, mix1, 0), (osc2, 0, mix1, 1), (mix1, 0, env1, 0), (env1, 0, echo, 0), (echo, 0, dly1, 0),
              (dly1, 0, fb, 0), (fb, 0, echo, 1), (echo, 0, out, 0), (echo, 0, out, 1), (echo, 0, peak1, 0)]:
        e.connect(*c)
    notes = [110.0, 130.81, 146.83, 164.81, 196.0, 164.81, 146.83, 130.81]

    def sketch(k):  # what loop() would do: one note every 0.25 s, gate open for 0.08 s
        t = k * BLOCK / FS; step = int(t / 0.25); inside = t - step * 0.25
        if inside < BLOCK / FS:
            osc1.freq = notes[step % len(notes)]; osc2.freq = osc1.freq * 1.5; env1.note_on()
        elif inside >= 0.08 and env1.gate:
            env1.note_off()
    return e, out, peak1, sketch


# ---------------------------------------------------------------- checks

def selftest():
    fails = []

    def check(ok, msg):
        print(('OK   ' if ok else 'FAIL ') + msg)
        if not ok: fails.append(msg)

    ms = BLOCK / FS * 1000
    check(abs(ms - 2.902) < 0.001, f'one block = {BLOCK} samples = {ms:.3f} ms at {FS} Hz ("approx 2.9 ms")')

    # sine frequency and level
    e = Engine(8); w = Waveform(e, 'w', 440.0, 0.5); o = Output(e, 'o'); e.connect(w, 0, o, 0)
    e.update(344)
    x = o.channel(0).astype(np.float64); f = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    fpk = np.argmax(f) * FS / len(x)
    check(abs(fpk - 440) < 2 and abs(np.abs(x).max() - 16383) <= 2,
          f'sine 440 Hz measured {fpk:.1f} Hz, peak {int(np.abs(x).max())} (0.5 of full scale)')

    # fan-out shares, writable receivers copy
    e = Engine(8); w = Waveform(e, 'w'); p = [Peak(e, f'p{i}') for i in range(3)]
    for q in p: e.connect(w, 0, q, 0)
    e.update(10); shared = e.pool.max_used
    def with_amp(amp_first):
        e = Engine(8); w = Waveform(e, 'w')
        if amp_first: a = Amplifier(e, 'a', 0.5)
        p = [Peak(e, f'p{i}') for i in range(2)]
        if not amp_first: a = Amplifier(e, 'a', 0.5)
        o = Output(e, 'o')
        for q in p: e.connect(w, 0, q, 0)
        e.connect(w, 0, a, 0); e.connect(a, 0, o, 0); e.update(10)
        return e.pool.max_used, e.pool.used
    first, last = with_amp(True), with_amp(False)
    check(shared == 1 and first == (2, 0) and last == (1, 0),
          f'one output into 3 read-only inputs: peak use {shared} block (shared); a writable amp updated before the '
          f'two peaks copies ({first[0]} blocks), after them it gets the last reference and copies nothing ({last[0]})')

    # fan-in: last cord wins
    e = Engine(8); w1 = Waveform(e, 'w1', 300.0); w2 = Waveform(e, 'w2', 1000.0); o = Output(e, 'o')
    e.connect(w1, 0, o, 0); e.connect(w2, 0, o, 0); e.update(100)
    x = o.channel(0).astype(np.float64); fpk = np.argmax(np.abs(np.fft.rfft(x))) * FS / len(x)
    check(abs(fpk - 1000) < 5 and e.replaced == [('w1', 'o', 0)] and len(e.cords) == 1,
          f'two cords into one input: only the last works ({fpk:.0f} Hz heard), replaced cord reported')

    # unconnected inputs are silence
    e = Engine(8); m = Mixer4(e, 'm'); o = Output(e, 'o'); e.connect(m, 0, o, 0); e.update(5)
    check(not o.channel(0).any() and e.pool.max_used == 0, 'mixer with no inputs sends nothing; the output plays silence, 0 blocks used')

    # forward, backward and two backward hops
    def impulse_at(order):
        e = Engine(8); objs = {}
        for name in order:
            objs[name] = Impulse(e, name) if name == 'imp' else Output(e, name) if name == 'out' else Amplifier(e, name)
        chain = ['imp', 'a', 'b', 'out']
        for s, d in zip(chain, chain[1:]): e.connect(objs[s], 0, objs[d], 0)
        e.update(6); y = objs['out'].channel(0)
        return int(np.argmax(y != 0)) if y.any() else -1, len(e.backward_cords())
    lat = {tuple(o): impulse_at(o) for o in (['imp', 'a', 'b', 'out'], ['imp', 'b', 'a', 'out'], ['out', 'b', 'a', 'imp'])}
    check([v for v in lat.values()] == [(0, 0), (128, 1), (384, 3)],
          f'impulse delay vs creation order: in order {lat[("imp","a","b","out")][0]}, one cord backward '
          f'{lat[("imp","b","a","out")][0]}, all three backward {lat[("out","b","a","imp")][0]} samples')

    # feedback loop through a backward cord: taps every 128 samples, halving
    e = Engine(8); imp = Impulse(e, 'imp'); m = Mixer4(e, 'm', (1, 0.5, 0, 0)); o = Output(e, 'o'); a = Amplifier(e, 'a', 1.0)
    e.connect(imp, 0, m, 0); e.connect(m, 0, o, 0); e.connect(m, 0, a, 0); e.connect(a, 0, m, 1)
    e.update(8); y = o.channel(0); taps = [int(y[128 * k]) for k in range(6)]
    want = [32767]
    for _ in range(5): want.append(int(np.rint(want[-1] * 0.5)))
    rest = np.delete(y[:768], [128 * k for k in range(6)])
    check(taps == want and not rest.any() and e.parked() == 1,
          f'feedback mixer<-amp (amp created later): taps {taps} at 128-sample steps; 1 block parked in the loop')

    # AudioMemory sizing: the measured peak is exactly enough
    e, out, _, sketch = demo_patch(256); e.update(400, sketch); need = e.pool.max_used
    clean = out.channel(0)
    res = {}
    for n in (need, need - 1, 3):
        e2, out2, _, sk2 = demo_patch(n); e2.update(400, sk2)
        res[n] = (e2.pool.fails, int(np.sum(np.any(out2.channel(0).reshape(-1, BLOCK) != clean.reshape(-1, BLOCK), axis=1))))
    check(res[need] == (0, 0) and res[need - 1][0] > 0 and res[need - 1][1] > 0 and res[3][1] > res[need - 1][1],
          f'demo patch AudioMemoryUsageMax = {need}: AudioMemory({need}) 0 failed allocations, '
          f'{need - 1}: {res[need - 1][0]} failures and {res[need - 1][1]} changed blocks, 3: {res[3][1]} changed blocks')

    # no leaks: between updates only parked blocks and the delay's history are in use
    e, out, _, sketch = demo_patch(256); e.update(400, sketch)
    dly = next(o for o in e.objs if isinstance(o, Delay))
    held = e.parked() + sum(1 for h in dly.hist if h is not None)
    check(e.pool.used == held and held == dly.samples // BLOCK + 2 + 1,
          f'no leaked blocks: {e.pool.used} in use = {e.parked()} parked on the backward cord + {len(dly.hist)} in the 180 ms delay')

    # saturation, not wrap-around
    e = Engine(8); w1 = Waveform(e, 'w1', 100.0, 1.0); w2 = Waveform(e, 'w2', 100.0, 1.0)
    m = Mixer4(e, 'm'); o = Output(e, 'o'); e.connect(w1, 0, m, 0); e.connect(w2, 0, m, 1); e.connect(m, 0, o, 0); e.update(20)
    y = o.channel(0).astype(np.int32); x = np.sin(2 * np.pi * np.arange(len(y)) * 100 / FS)
    check(y.max() == 32767 and y.min() == -32768 and not np.any((x > 0.1) & (y < 0)),
          'two full-scale sines summed: clipped at 32767/-32768, never wrapped to the other sign')

    # delay length and the memory it holds
    e = Engine(64); imp = Impulse(e, 'imp'); d = Delay(e, 'd', 100.0); o = Output(e, 'o')
    e.connect(imp, 0, d, 0); e.connect(d, 0, o, 0); e.update(60); y = o.channel(0)
    check(int(np.argmax(y != 0)) == 4410 and np.count_nonzero(y) == 1 and len(d.hist) == 4410 // BLOCK + 2,
          f'100 ms delay: impulse comes out at sample {int(np.argmax(y != 0))} (4410), the line holds {len(d.hist)} blocks')

    # generated C++
    e, out, _, sketch = demo_patch(256); e.update(400, sketch); cpp = e.to_cpp()
    cords = re.findall(r'AudioConnection\s+patchCord(\d+)\((\w+), (\d), (\w+), (\d)\);', cpp)
    decl = re.findall(r'^(Audio\w+)\s+(\w+);', cpp, re.M)
    ok = len(cords) == len(e.cords) == 10 and [int(c[0]) for c in cords] == list(range(1, 11)) and len(decl) == len(e.objs) \
        and f'AudioMemory({e.pool.max_used + 4});' in cpp
    msg = f'sketch: {len(decl)} objects declared in update order, patchCord1..{len(cords)}, AudioMemory({e.pool.max_used}+4)'
    if shutil.which('g++'):
        with tempfile.TemporaryDirectory() as t:
            open(os.path.join(t, 'Audio.h'), 'w').write(STUB_H)
            open(os.path.join(t, 'patch.cpp'), 'w').write(cpp)
            r = subprocess.run(['g++', '-fsyntax-only', '-std=c++17', '-I', t, os.path.join(t, 'patch.cpp')], capture_output=True, text=True)
        ok &= r.returncode == 0; msg += '; g++ -fsyntax-only against a stand-in header passes' + ('' if r.returncode == 0 else ': ' + r.stderr[:300])
    else:
        msg += '; g++ not found, syntax check skipped'
    check(ok, msg)

    # determinism
    a = demo_patch(256); a[0].update(300, a[3]); b = demo_patch(256); b[0].update(300, b[3])
    check(np.array_equal(a[1].channel(0), b[1].channel(0)), 'demo patch renders the same twice')
    return fails


# ---------------------------------------------------------------- picture

def render(path, seconds=2.0):
    from PIL import Image, ImageDraw, ImageFont
    nblk = int(seconds * FS / BLOCK)
    e, out, peak, sketch = demo_patch(256)
    usage = []
    e.update(nblk, lambda k: (sketch(k), usage.append(e.pool.used)))
    y = out.channel(0).astype(np.float64) / 32768
    W, H = 1200, 900
    img = Image.new('RGB', (W, H), (14, 16, 22)); d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype('DejaVuSans.ttf', 15); small = ImageFont.truetype('DejaVuSans.ttf', 12)
    except OSError:
        font = small = ImageFont.load_default()
    d.text((24, 16), f'Teensy Audio style patch, simulated in {BLOCK}-sample blocks at {FS} Hz '
           f'(AudioMemoryUsageMax {e.pool.max_used})', fill=(230, 232, 240), font=font)
    # patch diagram: objects left to right in update order
    xs = {o: 40 + i * 128 for i, o in enumerate(e.objs)}; yb = 70
    for o in e.objs:
        d.rounded_rectangle([xs[o], yb, xs[o] + 116, yb + 44], 6, outline=(120, 170, 255), width=2, fill=(24, 30, 44))
        d.text((xs[o] + 8, yb + 6), o.name, fill=(230, 232, 240), font=font)
        d.text((xs[o] + 8, yb + 26), (o.cpp_class or '').replace('Audio', ''), fill=(140, 150, 170), font=small)
    back = set(map(id, e.backward_cords()))
    for c in e.cords:
        s, _, t, inp = c; x0, x1 = xs[s] + 116, xs[t]
        if id(c) in back:
            x0, x1 = xs[s] + 52, xs[t] + 52; yy = yb + 44 + 22
            d.line([(x0, yb + 44), (x0, yy), (x1, yy), (x1, yb + 44)], fill=(255, 140, 90), width=2)
        else:
            mid = yb + 22 if xs[t] - xs[s] == 128 else yb - 12 - 6 * inp
            if mid == yb + 22: d.line([(x0, mid), (x1, mid)], fill=(140, 220, 160), width=2)
            else: d.line([(xs[s] + 60, yb), (xs[s] + 60, mid), (xs[t] + 30 + 10 * inp, mid), (xs[t] + 30 + 10 * inp, yb)], fill=(140, 220, 160), width=2)
    d.text((40, yb + 76), 'green: forward cords (same block)   orange: backward cord echo <- fb (one block later)',
           fill=(150, 160, 180), font=small)
    # waveform
    top, h = 190, 220; d.text((24, top - 22), f'i2s1 left channel, {seconds:g} s', fill=(200, 205, 215), font=font)
    n = len(y); cols = W - 80
    for i in range(cols):
        seg = y[i * n // cols:(i + 1) * n // cols]
        d.line([(40 + i, top + h / 2 - seg.max() * h / 2), (40 + i, top + h / 2 - seg.min() * h / 2)], fill=(120, 200, 255))
    # spectrogram
    top2, h2 = 450, 300; d.text((24, top2 - 22), 'spectrogram 0-2 kHz: notes every 250 ms, echoes 180 ms after each', fill=(200, 205, 215), font=font)
    nfft, hop = 2048, 256; win = np.hanning(nfft)
    frames = [np.abs(np.fft.rfft(y[k:k + nfft] * win)) for k in range(0, n - nfft, hop)]
    S = 20 * np.log10(np.array(frames).T[:int(2000 * nfft / FS)] + 1e-6); S = np.clip((S - S.max() + 60) / 60, 0, 1) ** 1.6
    sp = Image.fromarray((np.stack([S ** 1.5 * 255, S * 200, 90 + S * 165], -1)[::-1]).astype(np.uint8)).resize((cols, h2))
    img.paste(sp, (40, top2))
    # memory use per block
    top3, h3 = 790, 80; d.text((24, top3 - 22), 'blocks in use at the start of each update (AudioMemoryUsage)', fill=(200, 205, 215), font=font)
    mx = max(usage) or 1
    pts = [(40 + i * cols / len(usage), top3 + h3 - u * h3 / mx) for i, u in enumerate(usage)]
    d.line(pts, fill=(255, 200, 90), width=2); d.text((W - 330, top3), f'{usage[-1]} between updates, peak {e.pool.max_used} during one', fill=(255, 200, 90), font=small)
    img.save(path)
    print('wrote', path, f'(peak level {peak.peak}, max blocks {e.pool.max_used})')
    return img


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true'); ap.add_argument('--out'); ap.add_argument('--cpp')
    a = ap.parse_args()
    if a.selftest:
        f = selftest()
        if f: print(f'{len(f)} check(s) failed'); sys.exit(1)
        print('teensy_audio_sim: all checks passed')
    if a.out: render(a.out)
    if a.cpp:
        e, out, _, sk = demo_patch(256); e.update(400, sk); open(a.cpp, 'w').write(e.to_cpp()); print('wrote', a.cpp)
