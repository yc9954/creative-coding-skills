#!/usr/bin/env python3
"""A small Orca-style grid interpreter written for this repo (no code taken from Orca).

Orca (Hundred Rabbits, MIT) is a 2D language: every letter on the grid is an operator, uppercase ones run
every frame, lowercase ones only when a '*' bang touches them, and the results are written back onto the
grid. Orca makes no sound; ':' sends MIDI notes to other apps. This file runs a subset headlessly so a
patch can be checked without the app, and turns its ':' notes into a list, a .mid file, a WAV and a
picture.

Frame rules mirrored from the Orca desktop source (core/orca.js, operator.js, library.js):
  1. Parse a snapshot of all operators, row by row, left to right. Clear locks and variables.
  2. Run each operator in that order unless its cell is locked; uppercase/specials always, lowercase only
     with a '*' in one of its four neighbours.
  3. After an operator runs, every input/output port cell is locked for the rest of the frame (so values
     next to an operator are data, not operators). A bang output cell is locked too.
  4. Values are base 36: 0-9 then a-z (A-Z read the same); '.' and '*' read as 0.

Supported: A B C D E F G H I J K L M N O P Q S T U V W X Y Z * # : and digits.
Not supported (refused): R (random), % ! ? ; = $ (mono MIDI, CC, pitch bend, UDP, OSC, self commands).

Usage:
  orca_grid.py patch.orca --frames 64 [--out roll.png] [--mid out.mid] [--wav out.wav] [--show N]
  orca_grid.py --selftest
"""
import argparse, math, struct, sys, wave

KEYS = '0123456789abcdefghijklmnopqrstuvwxyz'
SUPPORTED = set('abcdefghijklmnopqstuvwxyz') | set('0123456789') | set('*#:')
NOTE_ORDER = ['C', 'c', 'D', 'd', 'E', 'F', 'f', 'G', 'g', 'A', 'a', 'B']   # lowercase = sharp


def _note_table():
    # Letter -> (note name, octave offset), as Orca's transpose table has it: past G the letters keep
    # counting up the scale (H = A and I = B in the same octave, J = C one octave up, ..., Z = E three up);
    # lowercase are sharps; e, l, s, z (no E#) are F and b, i, p, w (no B#) are C one octave up.
    t = {}
    rows = ('A A0|B B0|C C0|D D0|E E0|F F0|G G0|H A0|I B0|J C1|K D1|L E1|M F1|N G1|O A1|P B1|Q C2|R D2|'
            'S E2|T F2|U G2|V A2|W B2|X C3|Y D3|Z E3|a a0|c c0|d d0|f f0|g g0|h a0|j c1|k d1|m f1|n g1|'
            'o a1|q c2|r d2|t f2|u g2|v a2|x c3|y d3|e F0|l F1|s F2|z F3|b C1|i C1|p C2|w C3')
    for item in rows.split('|'):
        k, v = item.split()
        t[k] = (v[0], int(v[1]))
    return t


NOTE_TABLE = _note_table()


def midi_number(note, octave):
    """Orca note letter + octave digit -> MIDI number (C at octave 3 = 60, A at octave 3 = 69)."""
    if note not in NOTE_TABLE:
        return None
    name, add = NOTE_TABLE[note]
    o = min(8, max(0, octave + add))
    return min(127, max(0, o * 12 + NOTE_ORDER.index(name) + 24))


def value_of(g):
    if not g or g in '.*':
        return 0
    i = KEYS.find(g.lower())
    return i if i >= 0 else 0


def key_of(v):
    return KEYS[v % 36]


class Grid:
    def __init__(self, text):
        lines = [l.rstrip('\n') for l in text.strip('\n').split('\n')]
        self.h, self.w = len(lines), max(len(l) for l in lines)
        self.cells = [list(l.ljust(self.w, '.')) for l in lines]
        for row in self.cells:
            for g in row:
                if g != '.' and g.lower() not in SUPPORTED:
                    raise ValueError(f'operator {g!r} is not supported by this interpreter')
        self.f, self.locks, self.vars, self.events = 0, set(), {}, []

    # grid access
    def inb(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h

    def at(self, x, y):
        return self.cells[y][x] if self.inb(x, y) else ''

    def put(self, x, y, g):
        if not g or len(g) != 1 or not self.inb(x, y):
            return
        self.cells[y][x] = g if (g == '.' or g.lower() in SUPPORTED) else '.'

    def lock(self, x, y):
        if self.inb(x, y):
            self.locks.add((x, y))

    def text(self):
        return '\n'.join(''.join(r) for r in self.cells)

    # one frame
    def step(self):
        snapshot = [(x, y, self.cells[y][x]) for y in range(self.h) for x in range(self.w)
                    if self.cells[y][x] != '.']
        self.locks, self.vars = set(), {}
        for x, y, g in snapshot:
            if (x, y) in self.locks:
                continue
            passive = g == g.upper()          # uppercase letters, digits and specials
            if passive or self._bang_near(x, y):
                Op(self, x, y, g).run()
        self.f += 1

    def _bang_near(self, x, y):
        return '*' in (self.at(x + 1, y), self.at(x - 1, y), self.at(x, y + 1), self.at(x, y - 1))


class Op:
    def __init__(self, grid, x, y, g):
        self.o, self.x, self.y, self.g = grid, x, y, g
        self.kind = g.lower()
        self.ports = {}            # name -> (dx, dy, opts)

    def port(self, name, dx, dy, **opts):
        self.ports[name] = (dx, dy, opts)
        return self.ports[name]

    def listen(self, p, as_value=False):
        dx, dy, o = p
        g = self.o.at(self.x + dx, self.y + dy)
        if g in ('.', '*', '') and 'default' in o:
            g = o['default']
        if not as_value:
            return g
        return min(o.get('max', 36), max(o.get('min', 0), value_of(g)))

    def out(self, g, p, sensitive=False):
        if g is None or g == '':
            return
        east = self.o.at(self.x + 1, self.y)
        if sensitive and east.isalpha() and east.upper() == east:
            g = g.upper()
        self.o.put(self.x + p[0], self.y + p[1], g)

    def bang(self, on, p):
        self.o.put(self.x + p[0], self.y + p[1], '*' if on else '.')
        self.o.lock(self.x + p[0], self.y + p[1])

    def move(self, dx, dy):
        nx, ny = self.x + dx, self.y + dy
        if not self.o.inb(nx, ny) or self.o.at(nx, ny) != '.':
            self.o.put(self.x, self.y, '*')          # blocked: explode into a bang
            return
        self.o.put(self.x, self.y, '.')
        self.x, self.y = nx, ny
        self.o.put(nx, ny, self.g)
        self.o.lock(nx, ny)

    def run(self):
        k, o, f = self.kind, self.o, self.o.f
        if k == '*':
            o.put(self.x, self.y, '.')
            return
        if k in '0123456789':
            return
        if k in 'ensw':
            self.move(*{'e': (1, 0), 'n': (0, -1), 's': (0, 1), 'w': (-1, 0)}[k])
            return
        if k == '#':
            for xx in range(self.x + 1, o.w + 1):
                o.lock(xx, self.y)
                if o.at(xx, self.y) == '#':
                    break
            o.lock(self.x, self.y)
            return
        result, outp, bang, sens = None, None, False, False
        if k in 'ablmcdfiuz':
            a = self.port('a', -1, 0, **({'min': 1} if k in 'cd' else {'min': 0} if k == 'u' else {}))
            b = self.port('b', 1, 0, **({'min': 1} if k in 'du' else {}))
            outp = self.port('out', 0, 1)
            av, bv = self.listen(a, True), self.listen(b, True)
            sens = k in 'ablmciz'
            if k == 'a': result = key_of(av + bv)
            elif k == 'b': result = key_of(abs(bv - av))
            elif k == 'l': result = key_of(min(av, bv))
            elif k == 'm': result = key_of(av * bv)
            elif k == 'c': result = key_of((f // av) % bv) if bv else None
            elif k == 'd': bang, result = True, (f % (bv * av) == 0 or bv == 1)
            elif k == 'f': bang, result = True, self.listen(a) == self.listen(b)
            elif k == 'u': bang, result = True, ((av * (f + bv - 1)) % bv + av) >= bv
            elif k == 'i':
                cur = self.listen(outp, True)
                result = key_of((cur + av) % bv) if bv else '0'
            elif k == 'z':
                cur, rate, tgt = self.listen(outp, True), av, bv
                step = rate if cur <= tgt - rate else (-rate if cur >= tgt + rate else tgt - cur)
                result = key_of(cur + step)
        elif k == 'h':
            outp = self.port('out', 0, 1)
            o.lock(self.x, self.y + 1)
        elif k in 'jy':
            src = (0, -1) if k == 'j' else (-1, 0)
            d = (0, 1) if k == 'j' else (1, 0)
            val = o.at(self.x + src[0], self.y + src[1])
            if val != k.upper():
                i = 0
                while o.inb(self.x + d[0] * i, self.y + d[1] * i):
                    i += 1
                    if o.at(self.x + d[0] * i, self.y + d[1] * i) != self.g:
                        break
                self.port('in', *src)
                outp = self.port('out', d[0] * i, d[1] * i)
                result = val
        elif k == 'o':
            px, py = self.port('x', -2, 0), self.port('y', -1, 0)
            rx, ry = self.listen(px, True), self.listen(py, True)
            outp = self.port('out', 0, 1)
            result = self.listen(self.port('read', rx + 1, ry))
        elif k == 'x':
            px, py, pv = self.port('x', -2, 0), self.port('y', -1, 0), self.port('val', 1, 0)
            outp = self.port('out', self.listen(px, True), self.listen(py, True) + 1)
            result = self.listen(pv)
        elif k == 't':
            key, ln = self.listen(self.port('key', -2, 0), True), self.listen(self.port('len', -1, 0, min=1), True)
            for i in range(ln):
                o.lock(self.x + i + 1, self.y)
            outp = self.port('out', 0, 1)
            result = self.listen(self.port('val', key % ln + 1, 0))
        elif k == 'p':
            key, ln = self.listen(self.port('key', -2, 0), True), self.listen(self.port('len', -1, 0, min=1), True)
            for i in range(ln):
                o.lock(self.x + i, self.y + 1)
            pv = self.port('val', 1, 0)
            outp = self.port('out', key % ln, 1)
            result = self.listen(pv)
        elif k in 'gq':
            gx, gy = self.listen(self.port('x', -3, 0), True), self.listen(self.port('y', -2, 0), True)
            ln = self.listen(self.port('len', -1, 0, min=1), True)
            for i in range(ln):
                if k == 'g':
                    src, dst = (i + 1, 0), (gx + i, gy + 1)
                else:
                    src, dst = (gx + i + 1, gy), (i - ln + 1, 1)
                p_in, p_out = self.port(f'in{i}', *src), self.port(f'out{i}', *dst)
                self.out(self.listen(p_in), p_out)
        elif k == 'k':
            ln = self.listen(self.port('len', -1, 0, min=1), True)
            for i in range(ln):
                name = o.at(self.x + i + 1, self.y)
                o.lock(self.x + i + 1, self.y)
                if name == '.':
                    continue
                self.port(f'in{i}', i + 1, 0)
                self.out(o.vars.get(name, '.'), self.port(f'out{i}', i + 1, 1))
        elif k == 'v':
            w, r = self.port('write', -1, 0), self.port('read', 1, 0)
            wg, rg = self.listen(w), self.listen(r)
            if wg != '.':
                o.vars[wg] = rg
            elif rg != '.':
                outp = self.port('out', 0, 1)
                result = o.vars.get(rg, '.')
        elif k == ':':
            ch, oc, nt = self.port('ch', 1, 0), self.port('oct', 2, 0, max=8), self.port('note', 3, 0)
            ve, le = self.port('vel', 4, 0, default='f', max=16), self.port('len', 5, 0, default='1', max=32)
            if (o._bang_near(self.x, self.y) and '.' not in (self.listen(ch), self.listen(oc), self.listen(nt))
                    and not self.listen(nt).isdigit() and self.listen(ch, True) <= 15):
                n = midi_number(self.listen(nt), self.listen(oc, True))
                if n:
                    o.events.append({'frame': f, 'channel': self.listen(ch, True), 'note': n,
                                     'velocity': int(self.listen(ve, True) / 16 * 127), 'length': self.listen(le, True)})
        # lock every non-bang port, then write the result
        for name, (dx, dy, _) in self.ports.items():
            if not (bang and name == 'out'):
                o.lock(self.x + dx, self.y + dy)
        if outp is not None:
            if bang:
                self.bang(bool(result), outp)
            else:
                self.out(result, outp, sens)


def run(text, frames):
    g = Grid(text)
    shots = []
    for _ in range(frames):
        g.step()
        shots.append(g.text())
    return g, shots


# ---------------------------------------------------------------- outputs
def write_midi(events, path, frame_ticks=120):
    """Standard MIDI file, format 0, 480 ticks per quarter, one Orca frame = 1/16 note."""
    msgs = []
    for e in events:
        t0, t1 = e['frame'] * frame_ticks, (e['frame'] + max(1, e['length'])) * frame_ticks
        msgs.append((t0, 1, bytes([0x90 | e['channel'], e['note'], max(1, e['velocity'])])))
        msgs.append((t1, 0, bytes([0x80 | e['channel'], e['note'], 0])))
    msgs.sort(key=lambda m: (m[0], m[1]))
    body, last = bytearray(), 0
    def vlq(n):
        out = [n & 0x7F]
        n >>= 7
        while n:
            out.insert(0, (n & 0x7F) | 0x80)
            n >>= 7
        return bytes(out)
    body += vlq(0) + b'\xff\x51\x03' + (500000).to_bytes(3, 'big')     # 120 BPM
    for t, _, m in msgs:
        body += vlq(t - last) + m
        last = t
    body += vlq(0) + b'\xff\x2f\x00'
    with open(path, 'wb') as fh:
        fh.write(b'MThd' + struct.pack('>IHHH', 6, 0, 1, 480) + b'MTrk' + struct.pack('>I', len(body)) + bytes(body))


def read_midi_notes(path):
    """Tiny reader for the files written above: returns [(tick, channel, note)] for note-ons."""
    data = open(path, 'rb').read()
    assert data[:4] == b'MThd'
    i = 14 + 8
    t, notes, status = 0, [], 0
    while i < len(data):
        d = 0
        while True:
            b = data[i]; i += 1
            d = (d << 7) | (b & 0x7F)
            if not b & 0x80:
                break
        t += d
        if data[i] == 0xFF:
            ln = data[i + 2]; i += 3 + ln
            continue
        status, a, b = data[i], data[i + 1], data[i + 2]; i += 3
        if status & 0xF0 == 0x90 and b:
            notes.append((t, status & 0x0F, a))
    return notes


def write_wav(events, path, frames, frame_sec=0.125, sr=22050):
    import numpy as np
    n = int(frames * frame_sec * sr)
    x = np.zeros(n)
    for e in events:
        s = int(e['frame'] * frame_sec * sr)
        L = int(max(1, e['length']) * frame_sec * sr)
        t = np.arange(min(L, n - s)) / sr
        hz = 440 * 2 ** ((e['note'] - 69) / 12)
        env = np.exp(-t * 9) * (e['velocity'] / 127)
        x[s:s + len(t)] += 0.3 * env * (np.sin(2 * np.pi * hz * t) + 0.3 * np.sin(4 * np.pi * hz * t))
    pcm = (np.clip(x, -1, 1) * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())


def render(grid_text, events, frames, path):
    from PIL import Image, ImageDraw, ImageFont
    try:
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', 18)
    except OSError:
        font = ImageFont.load_default()
    rows = grid_text.split('\n')
    cw, ch = 13, 24
    gw, gh = cw * max(len(r) for r in rows) + 40, ch * len(rows) + 40
    notes = sorted({e['note'] for e in events}) or [60]
    lo, hi = min(notes) - 2, max(notes) + 2
    rw, rh = 760, 300
    img = Image.new('RGB', (gw + rw + 30, max(gh, rh) + 60), (12, 12, 14))
    d = ImageDraw.Draw(img)
    for y, r in enumerate(rows):
        for x, g in enumerate(r):
            col = (70, 70, 78) if g == '.' else (255, 214, 90) if g == '*' else (240, 240, 240) if g.isupper() or g in ':#' else (110, 200, 255)
            d.text((20 + x * cw, 20 + y * ch), g, fill=col, font=font)
    ox, oy = gw + 10, 20
    d.rectangle([ox, oy, ox + rw, oy + rh], outline=(60, 60, 70))
    px = rw / frames
    for nn in range(lo, hi + 1):
        yy = oy + rh - (nn - lo + 0.5) * rh / (hi - lo + 1)
        d.line([ox, yy, ox + rw, yy], fill=(26, 26, 32))
    palette = [(255, 120, 90), (90, 200, 160), (140, 150, 255), (240, 200, 80)]
    for e in events:
        yy = oy + rh - (e['note'] - lo + 1) * rh / (hi - lo + 1)
        x0 = ox + e['frame'] * px
        d.rectangle([x0, yy + 2, x0 + max(1, e['length']) * px - 2, yy + rh / (hi - lo + 1) - 2], fill=palette[e['channel'] % 4])
    d.text((ox, oy + rh + 10), f'{len(events)} notes over {frames} frames (channels by colour)', fill=(200, 200, 200), font=font)
    img.save(path)


# ---------------------------------------------------------------- self-test
def bjorklund(k, n):
    """Euclidean rhythm by Bjorklund's algorithm (independent of U's formula)."""
    a, b = [[1]] * k, [[0]] * (n - k)
    while len(b) > 1:
        m = min(len(a), len(b))
        a, b = [a[i] + b[i] for i in range(m)], (a[m:] if len(a) > m else b[m:])
    return [s for g in a + b for s in g]


def selftest():
    def after(text, n):
        return run(text, n)[0]

    def cell(g, x, y):
        return g.cells[y][x]

    checks = 0
    def ok(cond, msg):
        nonlocal checks
        assert cond, msg
        checks += 1

    ok(cell(after('1A2\n...', 1), 1, 1) == '3', 'A adds')
    ok(cell(after('aAB\n...', 1), 1, 1) == 'L', 'A output upper-cased when east input is uppercase')
    ok(cell(after('3B9\n...', 1), 1, 1) == '6', 'B is |b-a|')
    ok(cell(after('4M5\n...', 1), 1, 1) == 'k', 'M 4*5=20 -> k')
    ok(cell(after('7L3\n...', 1), 1, 1) == '3', 'L min')
    for n in range(1, 10):
        ok(cell(after('2C4\n...', n), 1, 1) == key_of(((n - 1) // 2) % 4), f'C frame {n - 1}')
    ok([cell(after('.D3\n...', n), 1, 1) for n in range(1, 7)] == ['*', '.', '.', '*', '.', '.'], 'D bangs every 3')
    ok(cell(after('1F1\n...', 1), 1, 1) == '*' and cell(after('1F2\n...', 1), 1, 1) == '.', 'F equality')
    ok(after('E..', 1).text() == '.E.' and after('E..', 2).text() == '..E', 'E moves east')
    ok(after('E..', 3).text() == '..*' and after('E..', 4).text() == '...', 'E explodes at the edge, bang clears')
    ok(after('e...\n....', 3).text() == 'e...\n....', 'lowercase e waits for a bang')
    ok(after('e...\n*...', 1).text() == '.e..\n....', 'banged e moves once, bang erased')
    ok(cell(after('13Tabc\n......', 1), 2, 1) == 'b', 'T reads key 1 of 3')
    ok(cell(after('12X5\n....\n....\n....', 1), 3, 3) == '5', 'X writes at offset (1,2+1)')
    ok(cell(after('aV5\n.Va\n...', 1), 1, 2) == '5', 'V writes then reads a variable')
    ok(cell(after('1A2\n...', 1), 1, 1) == '3' and after('#1A2#\n.....', 1).cells[1][2] == '.', '# comments out a line')
    g2 = after('1AA3\n....', 1)
    ok(g2.cells[1][1] == 'B' and g2.cells[1][2] == '.', 'an operator on an input port is locked (data)')
    ok(cell(after('12O..\n.....\n....x', 1), 2, 1) == 'x', 'O reads at offset (x+1, y)')
    ok(cell(after('3I9\n.4.', 1), 1, 1) == '7', 'I increments southward operand 4+3')
    ok([cell(after('2Z9\n.0.', n), 1, 1) for n in range(1, 7)] == ['2', '4', '6', '8', '9', '9'], 'Z steps toward target')
    for k, n in [(3, 8), (5, 8), (2, 5), (4, 12)]:
        pat = [int(cell(after(f'{key_of(k)}U{key_of(n)}\n...', f + 1), 1, 1) == '*') for f in range(n)]
        ref = bjorklund(k, n)
        ok(sum(pat) == k and any(pat == ref[r:] + ref[:r] for r in range(n)), f'U{k},{n} is a rotation of E({k},{n})')
    # a bang placed by hand on an earlier cell erases itself before ':' runs, so it sits on the row below
    for txt, want in [(':03C', 60), (':03c', 61), (':04A', 81), (':03E', 64), (':03H', 69), (':03e', 65)]:
        ev = after(txt + '\n*....', 1).events
        ok(len(ev) == 1 and ev[0]['note'] == want and ev[0]['velocity'] == 119, f'{txt} -> MIDI {want}')
    ok(after('*:03C', 1).events == [], 'a bang west of : is erased first (row order) and sends nothing')
    ev = after(':03C9\n*....', 1).events
    ok(ev[0]['velocity'] == int(9 / 16 * 127), 'velocity port 9 -> 71')
    ok(after('.:03C', 3).events == [], ': without a bang sends nothing')
    try:
        Grid('1R9'); ok(False, 'R should be refused')
    except ValueError:
        ok(True, '')
    print(f'selftest: {checks} checks passed')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('patch', nargs='?')
    ap.add_argument('--frames', type=int, default=64)
    ap.add_argument('--out'); ap.add_argument('--mid'); ap.add_argument('--wav')
    ap.add_argument('--show', type=int, help='print the grid after this many frames')
    ap.add_argument('--events', action='store_true', help='print every note event')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    text = open(a.patch).read()
    g, shots = run(text, a.frames)
    if a.show:
        print(shots[a.show - 1])
    if a.events:
        for e in g.events:
            print(e)
    print(f'{a.patch}: {a.frames} frames, {len(g.events)} notes, channels {sorted({e["channel"] for e in g.events})}')
    if a.out:
        render(text.strip('\n'), g.events, a.frames, a.out)
    if a.mid:
        write_midi(g.events, a.mid)
    if a.wav:
        write_wav(g.events, a.wav, a.frames)


if __name__ == '__main__':
    main()
