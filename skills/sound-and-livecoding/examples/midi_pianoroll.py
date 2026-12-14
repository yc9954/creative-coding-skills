"""Piano roll of Standard MIDI Files, one panel per file, one color per track.

    python3 midi_pianoroll.py out.png a.mid [b.mid ...]
    python3 midi_pianoroll.py --notes a.mid      # print (track, start_s, end_s, pitch, vel) rows

Small self-contained SMF reader (format 0/1, running status, tempo map),
so the check needs only numpy + Pillow.
"""
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw


def read_smf(path):
    data = open(path, 'rb').read()
    assert data[:4] == b'MThd', f'{path}: not a MIDI file'
    _, ntrk, division = struct.unpack('>HHH', data[8:14])
    assert not division & 0x8000, 'SMPTE time division not supported'
    pos, tracks = 8 + struct.unpack('>I', data[4:8])[0], []
    for _ in range(ntrk):
        assert data[pos:pos + 4] == b'MTrk'
        end = pos + 8 + struct.unpack('>I', data[pos + 4:pos + 8])[0]
        pos += 8
        t, status, ev = 0, 0, []
        while pos < end:
            v = 0
            while True:
                b = data[pos]; pos += 1; v = (v << 7) | (b & 0x7F)
                if b < 0x80: break
            t += v
            if data[pos] & 0x80:
                status = data[pos]; pos += 1
            if status == 0xFF:
                typ = data[pos]; ln = 0; pos += 1
                while True:
                    b = data[pos]; pos += 1; ln = (ln << 7) | (b & 0x7F)
                    if b < 0x80: break
                if typ == 0x51: ev.append((t, 'tempo', int.from_bytes(data[pos:pos + 3], 'big')))
                pos += ln
            elif status in (0xF0, 0xF7):
                ln = 0
                while True:
                    b = data[pos]; pos += 1; ln = (ln << 7) | (b & 0x7F)
                    if b < 0x80: break
                pos += ln
            else:
                kind = status & 0xF0
                n = 1 if kind in (0xC0, 0xD0) else 2
                a = data[pos:pos + n]; pos += n
                if kind == 0x90 and a[1] > 0: ev.append((t, 'on', a[0], a[1]))
                elif kind == 0x80 or (kind == 0x90 and a[1] == 0): ev.append((t, 'off', a[0]))
        tracks.append(ev)
        pos = end
    # tempo map from all tracks (format 1 keeps it in track 0, Melrose repeats it per track)
    tempos = sorted({(e[0], e[2]) for tr in tracks for e in tr if e[1] == 'tempo'}) or [(0, 500000)]
    if tempos[0][0] != 0: tempos.insert(0, (0, 500000))

    def sec(tick):
        s, (t0, us) = 0.0, tempos[0]
        for t1, us1 in tempos[1:]:
            if t1 >= tick: break
            s += (t1 - t0) * us / division / 1e6; t0, us = t1, us1
        return s + (tick - t0) * us / division / 1e6

    notes = []
    for ti, tr in enumerate(tracks):
        open_ = {}
        for e in tr:
            if e[1] == 'on': open_.setdefault(e[2], []).append((e[0], e[3]))
            elif e[1] == 'off' and open_.get(e[2]):
                t0, vel = open_[e[2]].pop(0)
                notes.append((ti, round(sec(t0), 4), round(sec(e[0]), 4), e[2], vel))
    return sorted(notes, key=lambda n: (n[1], n[0], n[3]))


COLORS = [(244, 162, 97), (42, 157, 143), (233, 196, 106), (231, 111, 81), (138, 177, 125), (130, 160, 220)]


def roll(paths, out, w=960, panel_h=220):
    img = Image.new('RGB', (w, panel_h * len(paths)), (22, 24, 30))
    d = ImageDraw.Draw(img)
    for i, p in enumerate(paths):
        notes = read_smf(p)
        y0 = i * panel_h
        lo, hi = min(n[3] for n in notes) - 2, max(n[3] for n in notes) + 2
        tmax = max(n[2] for n in notes)
        sx = (w - 40) / tmax
        sy = (panel_h - 40) / (hi - lo)
        for s in range(int(tmax) + 1):  # one grid line per second
            x = 20 + s * sx
            d.line([(x, y0 + 26), (x, y0 + panel_h - 14)], fill=(45, 48, 58))
        tracks = sorted({n[0] for n in notes})
        for ti, t0, t1, pitch, vel in notes:
            c = COLORS[tracks.index(ti) % len(COLORS)]
            k = 0.45 + 0.55 * vel / 127
            y = y0 + panel_h - 14 - (pitch - lo) * sy
            d.rectangle([20 + t0 * sx, y - max(4, sy * 0.8), max(21 + t0 * sx, 20 + t1 * sx - 2), y],
                        fill=tuple(int(v * k) for v in c))
        d.text((20, y0 + 8), f'{p.rsplit("/", 1)[-1]}: {len(notes)} notes, {len(tracks)} tracks, {tmax:.2f} s',
               fill=(220, 220, 220))
    img.save(out)
    a = np.asarray(img.convert('L'), dtype=float)
    print(f'{out}: {img.size[0]}x{img.size[1]}, gray stddev {a.std():.1f}')
    assert a.std() >= 3, f'{out} looks blank'


if __name__ == '__main__':
    if sys.argv[1] == '--notes':
        for n in read_smf(sys.argv[2]): print(*n)
    else:
        roll(sys.argv[2:], sys.argv[1])
