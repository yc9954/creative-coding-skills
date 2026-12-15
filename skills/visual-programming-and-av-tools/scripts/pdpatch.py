"""Write and check Pure Data (.pd) patches from code.
A .pd file is a list of records '#X obj x y name args;' / '#X msg x y text;' / '#X floatatom ...;' etc.,
with '#N canvas x y w h font;' first. '#X connect src outlet dst inlet;' wires boxes, where src/dst
count object boxes in order of appearance from 0. Comments ('#X text') are placed last by Patch.save()
so the box numbering stays the same whether or not a Pd version counts them.
In the file Pd escapes ',' ';' and '$' with a backslash; msg() does the same."""
import re

class Patch:
    def __init__(self, w=640, h=480, font=12):
        self.header = f'#N canvas 0 50 {w} {h} {font};'
        self.boxes, self.wires, self.comments = [], [], []
    def _add(self, kind, x, y, text):
        self.boxes.append((kind, x, y, text)); return len(self.boxes) - 1
    def obj(self, x, y, text): return self._add('obj', x, y, text)
    def msg(self, x, y, text):
        """Message box. ',' ';' and '$' are escaped the way Pd writes them in a file ($1 -> \\$1)."""
        t = text.replace('$', '\\$').replace(',', ' \\,').replace(';', ' \\;')
        return self._add('msg', x, y, ' '.join(t.split()))
    def floatatom(self, x, y, width=5): return self._add('floatatom', x, y, f'{width} 0 0 0 - - -')
    def text(self, x, y, s): self.comments.append((x, y, s.replace(',', ' \\,').replace(';', ' \\;')))
    def connect(self, a, outlet, b, inlet): self.wires.append((a, outlet, b, inlet))
    def source(self):
        out = [self.header] + [f'#X {k} {x} {y} {t};'.replace(' ;', ';') for k, x, y, t in self.boxes]
        out += [f'#X text {x} {y} {s};' for x, y, s in self.comments]
        out += [f'#X connect {a} {o} {b} {i};' for a, o, b, i in self.wires]
        return '\n'.join(out) + '\n'
    def save(self, path): open(path, 'w').write(self.source())

# Inlet/outlet counts for the vanilla objects used in the examples ('route a b' has one outlet per
# selector plus a reject outlet, and a right inlet only when it has a single selector). Checked against
# Pd 0.54 by scripts/check_pd.py, which wires every port and reads Pd's "connection failed" lines;
# that check found loadbang has no inlet (this table said 1) and 'route freq amp' has one inlet (2).
IO = {'osc~': (2, 1), '*~': (2, 1), 'dac~': (2, 0), 'line~': (2, 1), 'oscparse': (1, 1),
      'list trim': (1, 1), 'mtof': (1, 1), 'loadbang': (0, 1), 'lop~': (2, 1), 'phasor~': (2, 1)}

def records(src):
    body = re.sub(r'\\;', '\0', src)                         # keep escaped semicolons inside records
    return [r.strip().replace('\0', '\\;') for r in body.split(';') if r.strip()]

def check(src):
    """Returns (n_boxes, n_wires, problems). Problems are human-readable strings; [] means OK."""
    recs, probs = records(src), []
    if not recs or not recs[0].startswith('#N canvas'): probs.append('first record must be #N canvas')
    boxes, wires = [], []
    for r in recs[1:]:
        f = r.split()
        if f[:2] == ['#X', 'connect']: wires.append(tuple(map(int, f[2:6])))
        elif len(f) > 1 and f[0] == '#X' and f[1] in ('obj', 'msg', 'floatatom', 'symbolatom'):
            boxes.append((f[1], ' '.join(f[4:])))
    seen = set()
    for a, o, b, i in wires:
        if not (0 <= a < len(boxes) and 0 <= b < len(boxes)): probs.append(f'connect {a} {o} {b} {i}: no such box'); continue
        if (a, o, b, i) in seen: probs.append(f'duplicate connect {a} {o} {b} {i}')
        seen.add((a, o, b, i))
        for idx, port, side in ((a, o, 1), (b, i, 0)):
            kind, text = boxes[idx]
            n = None
            if kind in ('msg', 'floatatom'): n = 1
            elif text.startswith('route '):
                k = len(text.split()) - 1               # number of selectors
                n = k + 1 if side else (2 if k == 1 else 1)
            else:
                for name, io in IO.items():
                    if text == name or text.startswith(name + ' '): n = io[side]
            if n is not None and port >= n:
                probs.append(f'box {idx} ({text or kind}) has {n} {"outlet" if side else "inlet"}(s), wire uses {port}')
    return len(boxes), len(wires), probs
