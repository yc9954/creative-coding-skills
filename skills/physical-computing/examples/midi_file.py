"""Writes a Standard MIDI File with our tiny writer (pclib.smf_format0) and reads it back with mido
(pip install mido): a rising arpeggio for a projection cue track plus a CC fade."""
import sys, os, mido
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from pclib import smf_format0

out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else '/tmp/cue.mid'
notes = [60, 64, 67, 72, 76, 79, 84]          # C major arpeggio; one note per eighth (240 ticks @ 480 tpb)
ev = []
for k, n in enumerate(notes):
    ev += [(240 * k, 0x90, n, 96), (240 * k + 200, 0x80, n, 0)]
ev += [(60 * k, 0xB0, 1, 127 * k // 27) for k in range(28)]          # mod wheel CC1 ramp 0..127
data = smf_format0(ev, ticks_per_beat=480, tempo_us=500000)            # 120 bpm
open(out, 'wb').write(data)

mf = mido.MidiFile(out)
assert mf.type == 0 and mf.ticks_per_beat == 480 and len(mf.tracks) == 1
ons = [m.note for m in mf.tracks[0] if m.type == 'note_on' and m.velocity > 0]
ccs = [m.value for m in mf.tracks[0] if m.type == 'control_change']
tempo = [m.tempo for m in mf.tracks[0] if m.type == 'set_tempo'][0]
print(f'{os.path.basename(out)}: {len(data)} bytes, mido reads {len(ons)} notes {ons}, {len(ccs)} CC values '
      f'{ccs[0]}..{ccs[-1]}, tempo {mido.tempo2bpm(tempo):.0f} bpm, length {mf.length:.3f} s')
assert ons == notes and ccs == sorted(ccs) and ccs[-1] == 127 and abs(mf.length - (240 * 6 + 200) / 960) < 1e-9
print('midi_file: OK')
