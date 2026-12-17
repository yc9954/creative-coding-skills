#!/usr/bin/env python3
"""Notch Builder's JavaScript node and exposed parameters, modelled in Python so a show's control logic can be
checked without Notch (commercial, Windows-only, dongle-licensed). Written from the Notch manual (pages listed in
references/sources.md); our own code.

From the manual:
- A JS script may define Init() (once), Update() (every frame) and OnKeyPress(key). Inputs and outputs are globals
  declared on the JavaScript node; globals are not available in Init. UpdateContext gives GlobalTime (timeline
  seconds), LocalTime (time local to the layer), TimeDelta (seconds since the last frame), Layer and Node.
- Document.FindLayer(name) and layer.FindNode(name) return undefined when nothing matches.
- SetFloat / SetInt / SetString take "Group.Property" ("Transform.Position X") and change the value stored in the
  document, so the change persists. SetEnvelopeValue takes the bare property name ("Position X"), applies only at
  run time, does not change the document, and still responds to keyframes and modifiers.
- Exposed properties: data from the media server completely overwrites the property. Each has an exposed name, a
  group, a Unique ID (random by default; properties in different compositions sharing an ID are linked), slider
  min / max, Read Only (hosts may read but not write), a DMX offset and DMX 16 Bit (two channels combined).
  "Export Exposed Properties" writes a CSV of group, property name, UID, min, max and default.
Our reading, not stated on those pages: SetEnvelopeValue replaces the keyframed value for the frames it is called in
and a modifier then adds on top; a DMX value maps linearly from 0..255 (or 0..65535, coarse channel first) onto the
slider range; the DMX channel is the offset plus the property's place in the exposed list, and
properties linked by a shared Unique ID take one set of channels.

Usage:
  python3 notchscript.py --selftest [--out notch.png]
"""
import argparse
import csv
import io
import math
import os
import sys

undefined = None


# ---- document ----------------------------------------------------------------------------------------------
class Node:
    def __init__(self, name, props):
        self.name = name
        self.props = dict(props)          # 'Group.Property' -> stored (document) value
        self.keys = {}                    # 'Group.Property' -> [(t, v)] keyframes
        self.modifiers = {}               # 'Group.Property' -> f(t) added on top
        self.envelope = {}                # bare 'Property' -> run-time value (not saved)

    def _full(self, field):
        if '.' not in field:
            raise KeyError(f'SetFloat needs "Group.Property", got {field!r}')
        if field not in self.props:
            raise KeyError(field)
        return field

    def SetFloat(self, field, v):
        self.props[self._full(field)] = float(v)

    def GetFloat(self, field):
        return self.props[self._full(field)]

    def SetEnvelopeValue(self, field, v):
        if '.' in field:
            raise KeyError(f'SetEnvelopeValue takes the bare property name, got {field!r}')
        if not any(k.split('.', 1)[1] == field for k in self.props):
            raise KeyError(field)
        self.envelope[field] = float(v)

    def evaluate(self, field, t):
        """Value the renderer sees at layer time t."""
        bare = field.split('.', 1)[1]
        if bare in self.envelope:
            v = self.envelope[bare]
        elif field in self.keys:
            v = _keyframe(self.keys[field], t)
        else:
            v = self.props[field]
        return v + (self.modifiers[field](t) if field in self.modifiers else 0.0)


def _keyframe(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * (t - t0) / (t1 - t0)
    return keys[-1][1]


class Layer:
    def __init__(self, name, start=0.0):
        self.name, self.start, self.nodes = name, start, {}

    def add(self, node):
        self.nodes[node.name] = node
        return node

    def FindNode(self, name):
        return self.nodes.get(name, undefined)


class Document:
    def __init__(self):
        self.layers = {}

    def add(self, layer):
        self.layers[layer.name] = layer
        return layer

    def FindLayer(self, name):
        return self.layers.get(name, undefined)

    def save(self):
        """What a saved project keeps: stored values only."""
        return {(l.name, n.name): dict(n.props) for l in self.layers.values() for n in l.nodes.values()}


# ---- JavaScript node runtime -------------------------------------------------------------------------------
class UpdateContext:
    def __init__(self, global_time, layer, node, dt):
        self.GlobalTime, self.Layer, self.Node, self.TimeDelta = global_time, layer, node, dt
        self.LocalTime = global_time - layer.start


class ScriptNode:
    """Calls Init once, Update every frame, OnKeyPress on key presses. Inputs are visible as globals from the
    first Update on, not in Init."""

    def __init__(self, doc, layer, script, inputs):
        self.doc, self.layer, self.script, self.inputs = doc, layer, script, dict(inputs)
        self.outputs, self.inited, self.calls = {}, False, []

    def frame(self, t, dt, keys=()):
        g = {}
        if not self.inited:
            self.inited = True
            self.calls.append('Init')
            self.script.Init(self.doc, g)
        g.update(self.inputs)
        ctx = UpdateContext(t, self.layer, self, dt)
        self.calls.append('Update')
        self.script.Update(self.doc, g, ctx)
        for k in keys:
            self.calls.append(f'OnKeyPress:{k}')
            self.script.OnKeyPress(self.doc, g, k)
        self.outputs = {k: g[k] for k in g if k.startswith('out')}


# ---- exposed parameters ------------------------------------------------------------------------------------
class Exposed:
    def __init__(self, node, field, name, group, uid, lo, hi, read_only=False, dmx16=False):
        self.node, self.field, self.name, self.group, self.uid = node, field, name, group, uid
        self.lo, self.hi, self.read_only, self.dmx16 = lo, hi, read_only, dmx16
        self.default = node.props[field]


class ExposedNode:
    def __init__(self, dmx_offset=0):
        self.params, self.dmx_offset = [], dmx_offset

    def expose(self, *a, **kw):
        p = Exposed(*a, **kw)
        self.params.append(p)
        return p

    def host_set(self, uid, v):
        """A media server writes by Unique ID; every property sharing the ID takes the value."""
        hit = [p for p in self.params if p.uid == uid]
        if not hit or any(p.read_only for p in hit):
            return False
        for p in hit:
            p.node.props[p.field] = float(v)      # overwrites whatever the project or a script put there
        return True

    def host_get(self, uid):
        return [p.node.props[p.field] for p in self.params if p.uid == uid][0]

    def dmx_channels(self):
        """Channel numbers (1-based) per exposed parameter: one, or two for DMX 16 Bit (coarse, fine)."""
        out, ch = {}, self.dmx_offset + 1
        for p in self.params:
            if p.uid in out:              # linked properties share one value, so one set of channels
                continue
            n = 2 if p.dmx16 else 1
            out[p.uid] = list(range(ch, ch + n))
            ch += n
        return out

    def apply_dmx(self, universe):
        for p in self.params:
            chans = self.dmx_channels()[p.uid]
            if p.dmx16:
                raw, top = universe[chans[0] - 1] * 256 + universe[chans[1] - 1], 65535
            else:
                raw, top = universe[chans[0] - 1], 255
            if not p.read_only:
                p.node.props[p.field] = p.lo + (p.hi - p.lo) * raw / top

    def export_csv(self):
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator='\n')
        w.writerow(['Group', 'Property', 'UID', 'Min', 'Max', 'Default'])
        for p in self.params:
            w.writerow([p.group, p.name, p.uid, p.lo, p.hi, p.default])
        return buf.getvalue()


# ---- a sample show -----------------------------------------------------------------------------------------
class OrbitScript:
    """Each frame: move the plane's run-time Position X on a sine of LocalTime scaled by input 'speed', write
    'outPhase', and on key 'r' reset the stored Position Y with SetFloat."""

    def Init(self, doc, g):
        g['seenSpeedInInit'] = g.get('speed', undefined)

    def Update(self, doc, g, ctx):
        layer = doc.FindLayer('Main')
        if layer is undefined:
            return
        plane = layer.FindNode('Image Plane')
        if plane is undefined:
            return
        phase = ctx.LocalTime * g['speed']
        plane.SetEnvelopeValue('Position X', 2.0 * math.sin(phase))
        g['outPhase'] = phase

    def OnKeyPress(self, doc, g, key):
        if key == 'r':
            doc.FindLayer('Main').FindNode('Image Plane').SetFloat('Transform.Position Y', 0.0)


def build():
    doc = Document()
    main = doc.add(Layer('Main', start=2.0))
    plane = main.add(Node('Image Plane', {'Transform.Position X': 0.0, 'Transform.Position Y': 0.5,
                                          'Transform.Rotation Z': 0.0, 'Colour.Alpha': 1.0}))
    plane.keys['Transform.Rotation Z'] = [(0.0, 0.0), (4.0, 360.0)]
    plane.modifiers['Transform.Position X'] = lambda t: 0.25 * math.sin(7 * t)
    second = doc.add(Layer('Second'))
    logo = second.add(Node('Logo', {'Colour.Alpha': 0.3, 'Transform.Scale': 1.0}))
    ex = ExposedNode(dmx_offset=100)
    ex.expose(plane, 'Colour.Alpha', 'Plane Alpha', 'Look', 'uid-alpha', 0.0, 1.0)
    ex.expose(logo, 'Colour.Alpha', 'Logo Alpha', 'Look', 'uid-alpha', 0.0, 1.0)     # linked by shared UID
    ex.expose(plane, 'Transform.Position Y', 'Plane Height', 'Motion', 'uid-y', -2.0, 2.0, dmx16=True)
    ex.expose(logo, 'Transform.Scale', 'Logo Scale', 'Motion', 'uid-scale', 0.0, 4.0, read_only=True)
    return doc, main, plane, logo, ex


def run(frames=150, fps=30.0):
    doc, main, plane, logo, ex = build()
    sn = ScriptNode(doc, main, OrbitScript(), {'speed': 1.5})
    rows = []
    for i in range(frames):
        t = 2.0 + i / fps
        sn.frame(t, 1 / fps)
        lt = t - main.start
        rows.append((lt, plane.evaluate('Transform.Position X', lt), plane.evaluate('Transform.Rotation Z', lt)))
    return rows


# ---- render ------------------------------------------------------------------------------------------------
def render(out):
    from PIL import Image, ImageDraw
    W, H = 1000, 340
    im = Image.new('RGB', (W, H), (16, 16, 22))
    d = ImageDraw.Draw(im)
    d.text((12, 8), 'Notch model: JS Update drives SetEnvelopeValue + modifier | exposed param via DMX 8 vs 16 bit',
           fill=(230, 230, 230))
    # left: the plane's path over 5 s (x from script + modifier, rotation from keyframes)
    rows = run()
    ox, oy, sx = 250, 190, 80
    for i, (lt, x, rz) in enumerate(rows):
        a = math.radians(rz)
        cx, cy = ox + sx * x, oy - 100 + 200 * i / len(rows)
        r = 9
        pts = [(cx + r * math.cos(a + k * math.pi / 2), cy + r * math.sin(a + k * math.pi / 2)) for k in range(4)]
        shade = 80 + int(170 * i / len(rows))
        d.polygon(pts, outline=(shade, 120, 255 - shade // 2))
    d.line([ox, 70, ox, 300], fill=(70, 70, 80))
    d.text((60, 310), 'plane: x = env 2 sin(1.5 t) + modifier, rotation from keys', fill=(200, 200, 200))
    # right: DMX input sweep mapped to Plane Height (-2..2): 8-bit staircase vs 16-bit
    px, py, pw, ph = 560, 60, 410, 240
    d.rectangle([px, py, px + pw, py + ph], outline=(90, 90, 100))
    for bits, col in ((8, (240, 170, 70)), (16, (90, 200, 160))):
        pts = []
        for i in range(0, 401):
            f = 0.48 + 0.04 * i / 400              # zoom into 4 % of the range to show the steps
            top = 255 if bits == 8 else 65535
            raw = round(f * top)
            v = -2 + 4 * raw / top
            pts.append((px + pw * i / 400, py + ph - ph * (v - (-2 + 4 * 0.48)) / (4 * 0.04)))
        d.line(pts, fill=col, width=2)
    d.text((px, py - 16), 'Plane Height from DMX, zoom on 4% of the fader: 8-bit (orange) vs 16-bit (green)',
           fill=(200, 200, 200))
    im.save(out)


# ---- selftest ----------------------------------------------------------------------------------------------
def selftest(out):
    import numpy as np
    from PIL import Image
    res = []

    def check(name, ok, info=''):
        res.append(bool(ok))
        print(('PASS ' if ok else 'FAIL ') + name + (f'  [{info}]' if info else ''))

    doc, main, plane, logo, ex = build()
    script = OrbitScript()
    sn = ScriptNode(doc, main, script, {'speed': 1.5})
    sn.frame(2.0, 1 / 30)
    sn.frame(2.0 + 1 / 30, 1 / 30, keys=['r'])
    sn.frame(2.0 + 2 / 30, 1 / 30)
    check('Init once, Update every frame, OnKeyPress after that frame\'s Update',
          sn.calls == ['Init', 'Update', 'Update', 'OnKeyPress:r', 'Update'])

    seen = {}

    class Probe(OrbitScript):
        def Init(self, doc, g):
            seen['init'] = g.get('speed', undefined)

        def Update(self, doc, g, ctx):
            seen.setdefault('upd', g['speed'])
            seen.setdefault('ctx', []).append((ctx.GlobalTime, ctx.LocalTime, ctx.TimeDelta))
    pn = ScriptNode(doc, main, Probe(), {'speed': 1.5})
    for i in range(30):
        pn.frame(2.0 + i / 30, 1 / 30)
    c = seen['ctx']
    check('globals: input not visible in Init, visible in Update', seen['init'] is undefined and seen['upd'] == 1.5)
    check('UpdateContext: LocalTime = GlobalTime - layer start; TimeDelta 1/30',
          all(abs(lt - (gt - 2.0)) < 1e-12 and abs(dt - 1 / 30) < 1e-12 for gt, lt, dt in c))
    check('FindLayer / FindNode give undefined for a missing name',
          doc.FindLayer('Nope') is undefined and main.FindNode('Nope') is undefined
          and main.FindNode('Image Plane') is plane)
    try:
        plane.SetFloat('Position X', 1)
        bad1 = False
    except KeyError:
        bad1 = True
    try:
        plane.SetEnvelopeValue('Transform.Position X', 1)
        bad2 = False
    except KeyError:
        bad2 = True
    check('SetFloat needs "Group.Property", SetEnvelopeValue the bare name', bad1 and bad2)

    saved = doc.save()[('Main', 'Image Plane')]
    check('SetFloat persists in the saved document; SetEnvelopeValue does not',
          saved['Transform.Position Y'] == 0.0 and saved['Transform.Position X'] == 0.0
          and plane.envelope['Position X'] != 0.0)
    lt = 1.0
    plane.SetEnvelopeValue('Position X', 1.3)
    check('run-time value: envelope value plus modifier; keyframes drive an untouched property',
          abs(plane.evaluate('Transform.Position X', lt) - (1.3 + 0.25 * math.sin(7))) < 1e-12
          and abs(plane.evaluate('Transform.Rotation Z', lt) - 90.0) < 1e-12)

    plane.SetFloat('Colour.Alpha', 0.2)                    # a script writes an exposed property...
    ok_set = ex.host_set('uid-alpha', 0.75)                # ...and the media server's data wins
    check('host write by Unique ID overwrites the property and every linked one',
          ok_set and plane.props['Colour.Alpha'] == 0.75 and logo.props['Colour.Alpha'] == 0.75)
    check('Read Only: host may read, not write', not ex.host_set('uid-scale', 2.0)
          and ex.host_get('uid-scale') == 1.0)

    chans = ex.dmx_channels()
    uni = [0] * 512
    uni[chans['uid-alpha'][0] - 1] = 128
    uni[chans['uid-y'][0] - 1], uni[chans['uid-y'][1] - 1] = 0x80, 0x00
    uni[chans['uid-scale'][0] - 1] = 255
    ex.apply_dmx(uni)
    step8, step16 = 4 / 255, 4 / 65535
    check('DMX: offset 100 starts at 101, linked UIDs share a channel, 16 Bit takes coarse+fine (257x finer)',
          chans == {'uid-alpha': [101], 'uid-y': [102, 103], 'uid-scale': [104]}
          and abs(plane.props['Colour.Alpha'] - 128 / 255) < 1e-12 and logo.props['Colour.Alpha'] == 128 / 255
          and abs(plane.props['Transform.Position Y'] - (-2 + 4 * 32768 / 65535)) < 1e-12
          and logo.props['Transform.Scale'] == 1.0 and abs(step8 / step16 - 257) < 1e-9, f'{chans}')

    rows = list(csv.reader(io.StringIO(ex.export_csv())))
    check('CSV export: header and one row per exposed property with min, max, default',
          rows[0] == ['Group', 'Property', 'UID', 'Min', 'Max', 'Default'] and len(rows) == 5
          and rows[3] == ['Motion', 'Plane Height', 'uid-y', '-2.0', '2.0', '0.5'])

    render(out)
    render(out + '.again.png')
    x = np.asarray(Image.open(out)).astype(float)
    same = (np.asarray(Image.open(out + '.again.png')) == np.asarray(Image.open(out))).all()
    os.remove(out + '.again.png')
    check('render is deterministic and not blank', same and x.std() > 10, f'stddev {x.std():.1f}')
    print(f'{sum(res)}/{len(res)} checks passed')
    return all(res)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--out', default='notch.png')
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest(a.out) else 1)
    render(a.out)
