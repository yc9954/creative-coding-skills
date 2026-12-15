#!/usr/bin/env python3
"""Run examples/livecoding/melody.orca headless and check its notes against closed-form expectations.
Usage: check_orca.py <out.png> <tmpdir>"""
import os, sys, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'examples', 'livecoding'))
import orca_grid as og

png, tmp = sys.argv[1], sys.argv[2]
patch = open(os.path.join(HERE, '..', 'examples', 'livecoding', 'melody.orca')).read()
FR = 64
g, shots = og.run(patch, FR)
ev = g.events

# channel 0: D4 bangs every 4th frame, C (rate 4, mod 4) picks C E G A on the T row
mel = [(e['frame'], e['note']) for e in ev if e['channel'] == 0]
want = [(f, [60, 64, 67, 69][(f // 4) % 4]) for f in range(FR) if f % 4 == 0]
assert mel == want, (mel[:6], want[:6])
# channel 1: U with 3 of 8 is a rotation of Bjorklund's E(3,8), always C at octave 2 (MIDI 48)
hits = [0] * FR
for e in ev:
    if e['channel'] == 1:
        assert e['note'] == 48
        hits[e['frame']] = 1
ref = og.bjorklund(3, 8)
assert any(hits[:8] == ref[r:] + ref[:r] for r in range(8)) and hits == hits[:8] * (FR // 8)
print(f'melody.orca: {len(mel)} melody notes C E G A every 4 frames, '
      f'{sum(hits)} hits = E(3,8) x {FR // 8} bars, as computed without the interpreter')

# MIDI file round trip with our own reader
mid = os.path.join(tmp, 'melody.mid')
og.write_midi(ev, mid)
back = og.read_midi_notes(mid)
assert back == sorted([(e['frame'] * 120, e['channel'], e['note']) for e in ev]), 'midi round trip'
print(f'melody.mid: {len(back)} note-ons read back, {os.path.getsize(mid)} bytes')

wav = os.path.join(tmp, 'melody.wav')
og.write_wav(ev, wav, FR)
w = wave.open(wav); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(float)
print(f'melody.wav: {len(x) / w.getframerate():.2f} s, rms {np.sqrt((x ** 2).mean()):.0f}')
assert np.sqrt((x ** 2).mean()) > 300

# negative controls
ev2 = og.run(patch.replace('.D4', '.d4'), FR)[0].events
assert not [e for e in ev2 if e['channel'] == 0], 'lowercase d needs a bang'
print('control: lowercase d (no bang) -> 0 melody notes')
ev3 = og.run(patch.replace('4TCEGA', '3TCEGA'), FR)[0].events
mel3 = [e['note'] for e in ev3 if e['channel'] == 0]
assert 69 not in mel3 and mel3 != [n for _, n in want]
print(f'control: T length 3 -> A never plays, melody {mel3[:6]} ...')
same = og.run(patch, FR)[1]
assert same == shots, 'deterministic'
og.render(patch.strip('\n'), ev, FR, png)
print(f'render: {png}')
