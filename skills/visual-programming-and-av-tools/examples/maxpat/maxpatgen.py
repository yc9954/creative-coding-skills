#!/usr/bin/env python3
"""Write Max (.maxpat) patches from code, check them, and run a small subset offline.

Cycling '74 publishes no spec for .maxpat; this follows the shape of real Max 6.0.8 patch files:
  {"patcher": {"fileversion": 1, "appversion": {...}, "rect": [x, y, w, h], ...,
               "boxes": [{"box": {"id": "obj-1", "maxclass": "newobj", "text": "cycle~ 220",
                                  "numinlets": 2, "numoutlets": 1, "outlettype": ["signal"],
                                  "patching_rect": [x, y, w, h], ...}}, ...],
               "lines": [{"patchline": {"source": ["obj-1", 0], "destination": ["obj-2", 0],
                                        "hidden": 0, "disabled": 0}}, ...]}}
Inlet and outlet counts come from OBJECTS, a table of what those files declare for each object, so a
generated box says the same as one Max saved. Unknown objects are refused unless counts are given.

`simulate()` reads a .maxpat back and runs the handful of objects in OBJECTS that have a meaning here
(loadbang, message, number/flonum, slider, scale, cycle~, *~, mtof~, ezdac~/dac~) to render audio; this is
our own reading of those objects, not Max.

Usage: maxpatgen.py --selftest [--out patch.png] [--maxpat out.maxpat] [--samples DIR_OF_REAL_MAXPATS]
"""
import argparse, json, math, os, sys
import numpy as np

# maxclass or object name -> (numinlets, numoutlets, outlettype); counts as saved in Max 6.0.8 files
OBJECTS = {
    'comment': (1, 0, []), 'panel': (1, 0, []), 'message': (2, 1, ['']),
    'number': (1, 2, ['int', 'bang']), 'flonum': (1, 2, ['float', 'bang']), 'slider': (1, 1, ['']),
    'kslider': (2, 2, ['int', 'int']), 'nslider': (2, 2, ['int', 'int']),
    'number~': (2, 2, ['signal', 'float']), 'scope~': (2, 0, []), 'ezdac~': (2, 0, []),
    'loadbang': (1, 1, ['bang']), 'makenote': (3, 2, ['float', 'float']), 'noteout': (3, 0, []),
    'pgmout': (2, 0, []), 'ftom': (1, 1, ['']), 'scale': (6, 1, ['']), 'clip': (3, 1, ['']),
    'split': (3, 2, ['int', 'int']), '/': (2, 1, ['float']),  # '/ 127.' (float argument)
    'cycle~': (2, 1, ['signal']), 'mtof~': (1, 1, ['signal']), '*~': (2, 1, ['signal']),
}
UI_CLASSES = {'comment', 'panel', 'message', 'number', 'flonum', 'slider', 'kslider', 'nslider', 'number~',
              'scope~', 'ezdac~'}
PATCHER_DEFAULTS = {  # keys every sample patcher carries besides boxes/lines
    'fileversion': 1, 'appversion': {'major': 6, 'minor': 0, 'revision': 8}, 'bglocked': 0,
    'openinpresentation': 0, 'default_fontsize': 12.0, 'default_fontface': 0, 'default_fontname': 'Arial',
    'gridonopen': 0, 'gridsize': [15.0, 15.0], 'gridsnaponopen': 0, 'statusbarvisible': 2, 'toolbarvisible': 1,
    'boxanimatetime': 200, 'imprint': 0, 'enablehscroll': 1, 'enablevscroll': 1, 'devicewidth': 0.0,
    'description': '', 'digest': '', 'tags': ''}


def object_name(box):
    if box['maxclass'] != 'newobj': return box['maxclass']
    return box.get('text', '').split()[0] if box.get('text') else ''


class Patch:
    def __init__(self):
        self.boxes, self.lines = [], []

    def add(self, text, counts=None, **extra):
        """'cycle~ 220' makes a newobj; a bare UI class ('flonum', 'message 220', 'comment hi') makes that box."""
        head, _, rest = text.partition(' ')
        maxclass = head if head in UI_CLASSES else 'newobj'
        name = head
        c = counts or OBJECTS.get(name)
        if c is None: raise ValueError(f'unknown object {name!r}: give counts=(inlets, outlets, outlettype)')
        box = {'id': f'obj-{len(self.boxes) + 1}', 'maxclass': maxclass, 'numinlets': c[0], 'numoutlets': c[1],
               'fontname': 'Arial', 'fontsize': 12.0}
        if c[1]: box['outlettype'] = list(c[2])
        if maxclass == 'newobj': box['text'] = text
        elif maxclass in ('message', 'comment') and rest: box['text'] = rest
        box.update(extra)
        self.boxes.append(box)
        return box['id']

    def connect(self, src, outlet, dst, inlet):
        b = {x['id']: x for x in self.boxes}
        s, d = b.get(src), b.get(dst)
        if s is None or d is None: raise ValueError(f'no box {src if s is None else dst}')
        if not 0 <= outlet < s['numoutlets']: raise ValueError(f'{src} ({object_name(s)}) has no outlet {outlet}')
        if not 0 <= inlet < d['numinlets']: raise ValueError(f'{dst} ({object_name(d)}) has no inlet {inlet}')
        if s.get('outlettype', [''])[outlet] == 'signal' and not object_name(d).endswith('~'):
            raise ValueError(f'signal from {object_name(s)} into control-only {object_name(d)}')
        self.lines.append({'source': [src, outlet], 'destination': [dst, inlet], 'hidden': 0, 'disabled': 0})

    def layout(self, x0=30.0, y0=30.0, dx=150.0, dy=60.0):
        """Rows by longest path from a source box (then pulled down next to their destinations), so every cord runs
        downward; columns in creation order."""
        ids = [x['id'] for x in self.boxes]
        depth = {i: 0 for i in ids}
        for _ in ids:
            for ln in self.lines:
                s, d = ln['source'][0], ln['destination'][0]
                depth[d] = max(depth[d], depth[s] + 1)
        for _ in ids:  # then pull each box down to just above its highest destination, so cords stay short
            for i in ids:
                dsts = [ln['destination'][0] for ln in self.lines if ln['source'][0] == i]
                if dsts: depth[i] = max(depth[i], min(depth[d] for d in dsts) - 1)
        col, sizes = {}, {}
        for x in self.boxes:
            w = 20.0 if x['maxclass'] == 'slider' else max(40.0, 7.0 * len(x.get('text', x['maxclass'])) + 14)
            h = 120.0 if x['maxclass'] == 'slider' else 20.0
            sizes[x['id']] = (w, h)
        rows = sorted(set(depth.values()))
        row_h = {r: max(sizes[i][1] for i in ids if depth[i] == r) for r in rows}
        row_y, y = {}, y0
        for r in rows: row_y[r] = y; y += row_h[r] + dy - 20
        for x in self.boxes:
            r = depth[x['id']]; col[r] = col.get(r, -1) + 1
            x['patching_rect'] = [x0 + col[r] * dx, row_y[r], *sizes[x['id']]]

    def to_json(self):
        if any('patching_rect' not in x for x in self.boxes): self.layout()
        right = max(x['patching_rect'][0] + x['patching_rect'][2] for x in self.boxes)
        bottom = max(x['patching_rect'][1] + x['patching_rect'][3] for x in self.boxes)
        p = dict(PATCHER_DEFAULTS); p['rect'] = [100.0, 100.0, right + 60, bottom + 60]
        p['boxes'] = [{'box': x} for x in self.boxes]; p['lines'] = [{'patchline': ln} for ln in self.lines]
        p['dependency_cache'] = []
        return json.dumps({'patcher': p}, indent=1, sort_keys=False)


def _otype(box, o):
    t = box.get('outlettype', [])
    return t[o] if 0 <= o < len(t) else ''


def check_maxpat(doc, table=OBJECTS):
    """Problems in a parsed .maxpat (empty list = clean). Also reports counts that disagree with the table."""
    probs = []
    if list(doc) != ['patcher']: probs.append(f'top level is {list(doc)}, expected only "patcher"')
    p = doc.get('patcher', {})
    boxes = [b.get('box', {}) for b in p.get('boxes', [])]
    ids = [b.get('id') for b in boxes]
    if len(set(ids)) != len(ids): probs.append('duplicate box ids')
    by = {b.get('id'): b for b in boxes}
    for b in boxes:
        for k in ('id', 'maxclass', 'numinlets', 'numoutlets', 'patching_rect'):
            if k not in b: probs.append(f'{b.get("id")}: missing {k}')
        if b.get('numoutlets', 0) and len(b.get('outlettype', [])) != b['numoutlets']:
            probs.append(f'{b.get("id")}: outlettype length {len(b.get("outlettype", []))} != numoutlets {b["numoutlets"]}')
        name = object_name(b) if 'maxclass' in b else ''
        if name in table and b.get('maxclass') in ('newobj', name):
            want = table[name]
            got = (b.get('numinlets'), b.get('numoutlets'), b.get('outlettype', []))
            if got != (want[0], want[1], want[2]): probs.append(f'{b["id"]} {name}: counts {got} != table {want}')
    for ln in p.get('lines', []):
        L = ln.get('patchline', {}); (s, o), (d, i) = L.get('source', [None, -1]), L.get('destination', [None, -1])
        if s not in by or d not in by: probs.append(f'line {s}->{d}: unknown box'); continue
        if not 0 <= o < by[s]['numoutlets']: probs.append(f'line {s}:{o}: no such outlet')
        if not 0 <= i < by[d]['numinlets']: probs.append(f'line {d}:{i}: no such inlet')
        elif _otype(by[s], o) == 'signal' and not object_name(by[d]).endswith('~'):
            probs.append(f'line {s}->{d}: signal into a control-only object')
    return probs


# ---------------------------------------------------------------- offline run of a subset

def simulate(doc, seconds=0.5, sr=44100, ui=None):
    """Run the patch: control messages first (loadbang and UI values), then the signal graph per sample block.
    ui maps box id -> value for slider/number/flonum boxes (as if the user set them)."""
    p = doc['patcher']; boxes = {b['box']['id']: b['box'] for b in p['boxes']}
    lines = [ln['patchline'] for ln in p['lines']]
    out_of = {}
    for L in lines: out_of.setdefault(tuple(L['source']), []).append(tuple(L['destination']))
    sig_in = {}  # (box, inlet) -> list of source boxes (signals add)
    for L in lines:
        if boxes[L['source'][0]].get('outlettype', [''])[L['source'][1]] == 'signal':
            sig_in.setdefault(tuple(L['destination']), []).append(L['source'][0])
    state = {i: {} for i in boxes}   # per-box float inlet values
    log = []

    def args(b):
        return [float(a) for a in b.get('text', '').split()[1:]]

    def send(bid, outlet, value):
        for d, inlet in out_of.get((bid, outlet), []):
            receive(d, inlet, value)

    def receive(bid, inlet, value):
        b = boxes[bid]; name = object_name(b); log.append((bid, inlet, value))
        if name == 'message':
            if value == 'bang' and inlet == 0: send(bid, 0, float(b['text']) if _isnum(b['text']) else b['text'])
        elif name in ('number', 'flonum', 'slider'):
            v = int(value) if name in ('number', 'slider') else float(value); send(bid, 0, v)
        elif name == 'scale':
            a = args(b) + [0, 127, 0, 1][len(args(b)):]
            if inlet == 0: send(bid, 0, a[2] + (float(value) - a[0]) * (a[3] - a[2]) / (a[1] - a[0]))
        else:
            state[bid][inlet] = float(value)

    for bid, b in boxes.items():
        if object_name(b) == 'loadbang': send(bid, 0, 'bang')
    for bid, v in (ui or {}).items(): receive(bid, 0, v)

    n = int(seconds * sr); t = np.arange(n) / sr; cache = {}

    def sig(bid):
        if bid in cache: return cache[bid]
        b = boxes[bid]; name = object_name(b); a = args(b)

        def inlet(i, default):
            srcs = sig_in.get((bid, i))
            if srcs: return sum(sig(s) for s in srcs)
            return np.full(n, state[bid].get(i, default))
        if name == 'cycle~':
            f = inlet(0, a[0] if a else 0.0); y = np.cos(2 * np.pi * np.cumsum(f) / sr - 2 * np.pi * f[0] / sr)
        elif name == '*~':
            y = inlet(0, 0.0) * inlet(1, a[0] if a else 0.0)
        elif name == 'mtof~':
            y = 440.0 * 2 ** ((inlet(0, 0.0) - 69) / 12)
        else:
            raise ValueError(f'simulate: no signal model for {name}')
        cache[bid] = y; return y

    outs = {}
    for bid, b in boxes.items():
        if object_name(b) in ('ezdac~', 'dac~'):
            for ch in (0, 1):
                srcs = sig_in.get((bid, ch), [])
                outs[ch] = outs.get(ch, 0) + (sum(sig(s) for s in srcs) if srcs else np.zeros(n))
    return outs, log, state


def _isnum(s):
    try: float(s); return True
    except ValueError: return False


# ---------------------------------------------------------------- demo patch

def demo_patch():
    """Two sines at a fifth, each through *~ into ezdac~ L/R; a slider sets the gain through scale."""
    P = Patch()
    lb = P.add('loadbang')
    m1 = P.add('message 57'); m2 = P.add('message 64')
    sl = P.add('slider')
    f1 = P.add('mtof~'); f2 = P.add('mtof~')
    sc = P.add('scale 0 127 0. 1.')
    o1 = P.add('cycle~'); o2 = P.add('cycle~')
    fl = P.add('flonum')
    g1 = P.add('*~ 0.2'); g2 = P.add('*~ 0.2')
    dac = P.add('ezdac~')
    P.add('comment the slider sets the level (0-127 -> 0-1)')
    for c in [(lb, 0, m1, 0), (lb, 0, m2, 0), (m1, 0, f1, 0), (m2, 0, f2, 0), (f1, 0, o1, 0), (f2, 0, o2, 0),
              (sl, 0, sc, 0), (sc, 0, fl, 0), (fl, 0, g1, 1), (fl, 0, g2, 1),
              (o1, 0, g1, 0), (o2, 0, g2, 0), (g1, 0, dac, 0), (g2, 0, dac, 1)]:
        P.connect(*c)
    return P, sl


def freq_of(y, sr=44100):
    w = np.abs(np.fft.rfft(y * np.hanning(len(y)))); k = int(np.argmax(w[1:])) + 1
    a, b_, c = np.log(w[k - 1:k + 2] + 1e-12); d = 0.5 * (a - c) / (a - 2 * b_ + c)
    return (k + d) * sr / len(y)


def selftest(samples=None):
    fails = []

    def check(ok, msg):
        print(('OK   ' if ok else 'FAIL ') + msg)
        if not ok: fails.append(msg)

    P, sl = demo_patch(); text = P.to_json(); doc = json.loads(text)
    pb = doc['patcher']
    check(list(doc) == ['patcher'] and pb['fileversion'] == 1 and len(pb['boxes']) == 14 and len(pb['lines']) == 14,
          f'demo .maxpat: one top-level "patcher", fileversion 1, {len(pb["boxes"])} boxes, {len(pb["lines"])} patchlines')
    probs = check_maxpat(doc)
    check(not probs, f'checker finds nothing wrong in the generated file {probs[:3]}')
    keys_ok = all(set(PATCHER_DEFAULTS) <= set(pb) for _ in [0]) and all(set(ln['patchline']) == {'source', 'destination', 'hidden', 'disabled'} for ln in pb['lines'])
    check(keys_ok, 'patcher carries the keys the sample files have; patchlines have source/destination/hidden/disabled')

    # layout: no overlaps, every cord runs downward
    R = {b['box']['id']: b['box']['patching_rect'] for b in pb['boxes']}
    over = [(a, b) for a in R for b in R if a < b and not (R[a][0] + R[a][2] <= R[b][0] or R[b][0] + R[b][2] <= R[a][0]
                                                          or R[a][1] + R[a][3] <= R[b][1] or R[b][1] + R[b][3] <= R[a][1])]
    down = all(R[L['patchline']['destination'][0]][1] > R[L['patchline']['source'][0]][1] for L in pb['lines'])
    check(not over and down, f'layout: {len(over)} overlapping boxes, every cord runs from a higher box to a lower one: {down}')

    # refusals
    errs = []
    for bad in [lambda q: q.add('reverb~ 3'), lambda q: q.connect(q.add('cycle~ 1'), 1, q.add('ezdac~'), 0),
                lambda q: q.connect(q.add('cycle~ 1'), 0, q.add('ezdac~'), 2),
                lambda q: q.connect(q.add('cycle~ 1'), 0, q.add('number'), 0)]:
        try: bad(Patch()); errs.append(None)
        except ValueError as e: errs.append(str(e))
    check(all(errs), f'refused: {errs}')
    broken = json.loads(text); broken['patcher']['lines'].append({'patchline': {'source': ['obj-8', 0], 'destination': ['obj-4', 0], 'hidden': 0, 'disabled': 0}})
    bx = {b['box']['id']: b['box'] for b in broken['patcher']['boxes']}
    bx['obj-10']['outlettype'] = []          # flonum: 2 outlets, no types
    bx['obj-9']['numinlets'] = 3             # cycle~ saved with the wrong inlet count
    pr = check_maxpat(broken)
    check(any('signal into a control-only' in x for x in pr) and any('outlettype length' in x for x in pr)
          and any('!= table' in x for x in pr) and len(pr) == 4,
          f'checker flags a signal cord into slider, a missing outlettype and a cycle~ with 3 inlets ({len(pr)} problems)')

    # simulation of the file read back
    outs, log, _ = simulate(json.loads(text), 0.5, ui={sl: 64})
    L, Rr = outs[0], outs[1]
    fL, fR = freq_of(L), freq_of(Rr); g = 64 / 127
    check(abs(fL - 220.0) < 0.05 and abs(fR - 329.628) < 0.05,
          f'read back and run: left {fL:.3f} Hz (MIDI 57 = 220), right {fR:.3f} Hz (MIDI 64 = 329.628)')
    check(abs(np.abs(L).max() - g) < 1e-3 and abs(np.abs(Rr).max() - g) < 1e-3,
          f'slider 64 -> scale 0 127 0. 1. -> {g:.4f}; the flonum replaces *~ 0.2 on both channels (peak {np.abs(L).max():.4f})')
    q, _, _ = simulate(json.loads(text), 0.5)
    check(abs(np.abs(q[0]).max() - 0.2) < 1e-3, f'without touching the slider the *~ argument 0.2 holds (peak {np.abs(q[0]).max():.4f})')
    check(P.to_json() == text and demo_patch()[0].to_json() == text, 'same patch writes the same bytes twice')

    if samples:
        names = sorted(f for f in os.listdir(samples) if f.endswith('.maxpat'))
        seen, bad = 0, []
        for f in names:
            d = json.load(open(os.path.join(samples, f)))
            for b in d['patcher']['boxes']:
                b = b['box']; nm = object_name(b)
                if nm in OBJECTS and b['maxclass'] in ('newobj', nm): seen += 1
            pr = check_maxpat(d); bad += [f'{f}: {x}' for x in pr]
        check(not bad and seen > 0, f'{len(names)} real .maxpat files from Max 6.0.8: {seen} boxes of known objects, all counts agree, '
              f'no structural problems {bad[:3]}')
    return fails


# ---------------------------------------------------------------- picture

def render(path):
    from PIL import Image, ImageDraw, ImageFont
    P, sl = demo_patch(); doc = json.loads(P.to_json())
    outs, _, _ = simulate(doc, 0.05, ui={sl: 64})
    W, H = 1200, 820; img = Image.new('RGB', (W, H), (232, 232, 228)); d = ImageDraw.Draw(img)
    try: f = ImageFont.truetype('DejaVuSans.ttf', 13); fb = ImageFont.truetype('DejaVuSans-Bold.ttf', 15)
    except OSError: f = fb = ImageFont.load_default()
    d.text((20, 12), 'Generated .maxpat (14 boxes, 14 patchlines), drawn from its patching_rect values', fill=(30, 30, 30), font=fb)
    boxes = {b['box']['id']: b['box'] for b in doc['patcher']['boxes']}
    ox, oy, s = 20, 40, 1.0

    def port(b, i, n, top):
        x, y, w, h = b['patching_rect']; px = x + (w - 8) * (i / max(1, n - 1)) + 4 if n > 1 else x + 4
        return ox + px * s, oy + (y if top else y + h) * s
    for L in doc['patcher']['lines']:
        L = L['patchline']; sb, db = boxes[L['source'][0]], boxes[L['destination'][0]]
        a = port(sb, L['source'][1], sb['numoutlets'], False); b_ = port(db, L['destination'][1], db['numinlets'], True)
        if sb.get('outlettype', [''])[L['source'][1]] == 'signal':
            d.line([a, b_], fill=(40, 40, 40), width=4); d.line([a, b_], fill=(230, 200, 40), width=2)
        else:
            d.line([a, b_], fill=(60, 60, 60), width=2)
    for b in boxes.values():
        x, y, w, h = b['patching_rect']; r = [ox + x * s, oy + y * s, ox + (x + w) * s, oy + (y + h) * s]
        cls = b['maxclass']
        if cls == 'comment':
            d.text((r[0], r[1] + 2), b.get('text', ''), fill=(70, 70, 70), font=f); continue
        fill = {'message': (205, 205, 205), 'slider': (200, 210, 220), 'flonum': (190, 200, 215), 'ezdac~': (180, 190, 205)}.get(cls, (250, 250, 250))
        d.rectangle(r, fill=fill, outline=(40, 40, 40), width=1)
        lab = b.get('text') or {'flonum': '0.504', 'slider': '', 'ezdac~': 'dac'}.get(cls, cls)
        d.text((r[0] + 4, r[1] + 3), lab, fill=(20, 20, 20), font=f)
        if cls == 'slider':
            ky = r[3] - (r[3] - r[1]) * 64 / 127; d.rectangle([r[0] + 2, ky - 3, r[2] - 2, ky + 3], fill=(60, 80, 120))
        for i in range(b['numinlets']):
            px, py = port(b, i, b['numinlets'], True); d.rectangle([px - 4, py, px + 4, py + 3], fill=(60, 60, 60))
        for i in range(b['numoutlets']):
            px, py = port(b, i, b['numoutlets'], False); d.rectangle([px - 4, py - 3, px + 4, py], fill=(60, 60, 60))
    top = 560; d.text((20, top - 24), 'simulate() on the file read back: ezdac~ left (220 Hz) and right (329.6 Hz), first 50 ms, slider at 64',
                      fill=(30, 30, 30), font=f)
    for ch, col in ((0, (40, 90, 170)), (1, (200, 80, 40))):
        y = outs[ch]; pts = [(20 + i * (W - 40) / len(y), top + 120 - y[i] * 200) for i in range(len(y))]
        d.line(pts, fill=col, width=2)
    d.line([(20, top + 120), (W - 20, top + 120)], fill=(150, 150, 150))
    img.save(path); print('wrote', path)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true'); ap.add_argument('--out'); ap.add_argument('--maxpat'); ap.add_argument('--samples')
    a = ap.parse_args()
    if a.selftest:
        f = selftest(a.samples)
        if f: print(f'{len(f)} check(s) failed'); sys.exit(1)
        print('maxpatgen: all checks passed')
    if a.maxpat: open(a.maxpat, 'w').write(demo_patch()[0].to_json()); print('wrote', a.maxpat)
    if a.out: render(a.out)
