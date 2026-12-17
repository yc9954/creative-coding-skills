#!/usr/bin/env python3
"""A small scene-based show engine in the style of Isadora (TroikaTronix), written from TroikaTronix's support
article on the Activate Scene actor and forum answers on value scaling and scene fades. Our own code and our own
actors; nothing from Isadora is used.

Rules followed (as described by TroikaTronix):
- A show is an ordered Scene List, numbered from 1. One scene is primary; any number of other scenes can be
  activated as secondary scenes and keep running until deactivated.
- Activate Scene: trigger, mode (relative: scene number added to the current scene's number; absolute: the exact
  number), scene, transition (above: drawn over the primary, obscuring it as it fades in; additive), fade (s).
  The primary scene can't be activated; activating an active scene neither resets nor duplicates it.
- Deactivate Scene takes the same inputs and does not check whether its target is active.
- A secondary scene that becomes primary loses its secondary status and stops when you leave it.
- Broadcaster sends only when its value changes; Listeners on the same channel receive it, in any active scene.
- A link between two properties maps the sender's min..max onto the receiver's min..max (both ends need a range);
  an integer property can only hold whole numbers, so a 0..1 integer control gives only 0 or 1.
Our own choices where the sources are silent: a jump fades the old primary out over its fade-out time while the
new one fades in over its fade-in time (linear, overlapping), and values past a receiver's range are clamped.

Usage: python3 sceneshow.py --selftest [--out strip.png]
"""
import argparse
import math
import sys

import numpy as np

W, H, FPS = 320, 180, 30


class Prop:
    def __init__(self, value=0.0, lo=0.0, hi=1.0, kind='float'):
        self.lo, self.hi, self.kind = lo, hi, kind
        self.value = self.coerce(value)

    def coerce(self, v):
        if isinstance(v, str) or v is None:
            return v
        v = min(max(v, self.lo), self.hi)
        return int(round(v)) if self.kind == 'int' else float(v)


class Actor:
    ins, outs = {}, {}                   # name -> (default, lo, hi, kind)
    per_frame = False

    def __init__(self, owner, **values):
        self.scene, self.show = owner, owner.show
        self.i = {k: Prop(values.get(k, d[0]), *d[1:]) for k, d in self.ins.items()}
        self.o = {k: Prop(*d) for k, d in self.outs.items()}
        self.links = {k: [] for k in self.outs}
        owner.actors.append(self)

    def send(self, out, value=None):     # set an output and push it down every link
        p = self.o[out]
        if value is not None:
            p.value = p.coerce(value)
        for dst, name in self.links[out]:
            q = dst.i[name]
            v = p.value
            if isinstance(v, (int, float)) and p.hi > p.lo and (p.lo, p.hi) != (q.lo, q.hi):
                v = q.lo + (v - p.lo) / (p.hi - p.lo) * (q.hi - q.lo)
            q.value = q.coerce(v)
            dst.input_changed(name)

    def input_changed(self, name):
        pass

    def frame(self, t):
        pass

    def enter(self):
        pass


def link(a, out, b, inp):
    a.links[out].append((b, inp))


T = (0, 0, 1, 'int')                     # a trigger port


class EnterSceneTrigger(Actor):
    outs = {'trigger': T}

    def enter(self):
        self.send('trigger', 1)


class TriggerValue(Actor):
    ins = {'value': (0.0, -1e9, 1e9, 'float'), 'trigger': T}
    outs = {'output': (0.0, -1e9, 1e9, 'float')}

    def input_changed(self, name):
        if name == 'trigger':
            self.send('output', self.i['value'].value)


class Counter(Actor):
    ins = {'add': T}
    outs = {'output': (0, 0, 1e9, 'int')}

    def input_changed(self, name):
        self.send('output', self.o['output'].value + 1)


class WaveGenerator(Actor):              # sine, 0..100 like a percentage, at 'frequency' Hz of scene time
    per_frame = True
    ins = {'frequency': (0.5, 0, 100, 'float')}
    outs = {'output': (0.0, 0, 100, 'float')}

    def frame(self, t):
        self.send('output', 50 + 50 * math.sin(2 * math.pi * self.i['frequency'].value * t))


class Broadcaster(Actor):
    ins = {'channel': (1, 1, 999, 'int'), 'value': (0.0, -1e9, 1e9, 'float')}

    def __init__(self, owner, **v):
        super().__init__(owner, **v)
        self.last, self.sent = None, 0

    def input_changed(self, name):
        v = self.i['value'].value
        if name == 'value' and v != self.last:          # transmits only when the value changes
            self.last, self.sent = v, self.sent + 1
            for sc in self.show.running():
                for a in sc.actors:
                    if isinstance(a, Listener) and a.i['channel'].value == self.i['channel'].value:
                        a.send('value', v)


class Listener(Actor):
    ins = {'channel': (1, 1, 999, 'int')}
    outs = {'value': (0.0, -1e9, 1e9, 'float')}


class SceneControl(Actor):
    ins = {'trigger': T, 'mode': ('absolute', 0, 0, 'str'), 'scene': (1, -999, 999, 'int'),
           'transition': ('above', 0, 0, 'str'), 'fade': (0.0, 0, 60, 'float')}

    def target(self):
        n = self.i['scene'].value
        return self.scene.number() + n if self.i['mode'].value == 'relative' else n


class ActivateScene(SceneControl):
    def input_changed(self, name):
        if name == 'trigger':
            self.show.activate(self.target(), self.i['transition'].value, self.i['fade'].value)


class DeactivateScene(SceneControl):
    def input_changed(self, name):
        if name == 'trigger':
            self.show.deactivate(self.target(), self.i['fade'].value)


class Jump(SceneControl):
    def input_changed(self, name):
        if name == 'trigger':
            self.show.jump(self.target())


class Shape(Actor):                      # draws a disc; x, y, size in percent of the stage
    ins = {'x': (50.0, 0, 100, 'float'), 'y': (50.0, 0, 100, 'float'), 'size': (20.0, 0, 100, 'float'),
           'hue': (0.0, 0, 360, 'float'), 'ring': (0, 0, 1, 'int')}

    def draw(self, img):
        yy, xx = np.mgrid[0:H, 0:W]
        cx, cy = self.i['x'].value / 100 * W, self.i['y'].value / 100 * H
        r = self.i['size'].value / 100 * H / 2
        d = np.hypot(xx + 0.5 - cx, yy + 0.5 - cy)
        a = np.clip(r - d + 0.5, 0, 1) if not self.i['ring'].value else np.clip(2.5 - np.abs(d - r), 0, 1)
        h = self.i['hue'].value / 60
        col = np.clip([abs(h - 3) - 1, 2 - abs(h - 2), 2 - abs(h - 4)], 0, 1)
        img[..., :3] = img[..., :3] * (1 - a[..., None]) + col * a[..., None]
        img[..., 3] = np.maximum(img[..., 3], a)


class Scene:
    def __init__(self, show, name, fade_in=0.0, fade_out=0.0):
        self.show, self.name, self.fade_in, self.fade_out = show, name, fade_in, fade_out
        self.actors, self.local = [], 0.0
        show.scenes.append(self)

    def number(self):
        return self.show.scenes.index(self) + 1

    def layer(self):
        img = np.zeros((H, W, 4))
        for a in self.actors:
            if isinstance(a, Shape):
                a.draw(img)
        return img


class Run:                               # a running scene: role, level and where the level is heading
    def __init__(self, scene, role, transition='above'):
        self.scene, self.role, self.transition = scene, role, transition
        self.level, self.rate, self.target = 0.0, 0.0, 1.0

    def fade_to(self, target, seconds):
        self.target = target
        self.rate = math.inf if seconds <= 0 else 1.0 / seconds
        if seconds <= 0:
            self.level = target


class Show:
    def __init__(self):
        self.scenes, self.runs, self.t, self.cues, self.log = [], [], 0.0, [], []

    def running(self):
        return [r.scene for r in self.runs]

    def find(self, scene):
        return next((r for r in self.runs if r.scene is scene), None)

    def primary(self):
        return next((r.scene for r in self.runs if r.role == 'primary' and r.target > 0), None)

    def _enter(self, run):
        run.scene.local = 0.0
        for a in run.scene.actors:
            a.enter()

    def start(self, number):
        r = Run(self.scenes[number - 1], 'primary')
        r.fade_to(1, 0)
        self.runs.append(r)
        self._enter(r)

    def jump(self, number):
        if not 1 <= number <= len(self.scenes):
            self.log.append(f'jump to {number}: no such scene')
            return
        new, old = self.scenes[number - 1], self.primary()
        if new is old:
            return
        if old is not None:
            r = self.find(old)
            r.role = 'leaving'
            r.fade_to(0, old.fade_out)
        r = self.find(new)
        if r is not None and r.role == 'secondary':
            r.role = 'primary'           # loses its secondary status, keeps running, no new enter
            r.fade_to(1, 0)
        else:
            if r is not None:
                self.runs.remove(r)
            r = Run(new, 'primary')
            r.fade_to(1, new.fade_in)
            self.runs.append(r)
            self._enter(r)
        self.log.append(f'jump {old.name if old else None} -> {new.name}')

    def activate(self, number, transition='above', fade=0.0):
        if not 1 <= number <= len(self.scenes):
            self.log.append(f'activate {number}: no such scene')
            return
        sc = self.scenes[number - 1]
        r = self.find(sc)
        if r is not None and r.role == 'primary':
            self.log.append(f'activate {sc.name}: refused, it is the primary scene')
            return
        if r is not None and r.role == 'secondary' and r.target > 0:
            self.log.append(f'activate {sc.name}: already active')
            return
        if r is None:
            r = Run(sc, 'secondary', transition)
            self.runs.append(r)
            self._enter(r)
        r.role, r.transition = 'secondary', transition
        r.fade_to(1, fade)
        self.log.append(f'activate {sc.name}')

    def deactivate(self, number, fade=0.0):
        if not 1 <= number <= len(self.scenes):
            return
        r = self.find(self.scenes[number - 1])
        if r is None:                    # not checked by Isadora: nothing happens, no warning
            return
        r.fade_to(0, fade)
        self.log.append(f'deactivate {r.scene.name}')

    def at(self, t, fn):
        self.cues.append((t, fn))

    def step(self, dt=1 / FPS):
        for t, fn in sorted(self.cues, key=lambda c: c[0]):
            if self.t <= t < self.t + dt - 1e-9:
                fn()
        for r in list(self.runs):
            r.level += max(-r.rate * dt, min(r.rate * dt, r.target - r.level)) if r.rate != math.inf else r.target - r.level
            if r.level <= 0 and r.target == 0:
                self.runs.remove(r)
        for r in self.runs:
            for a in r.scene.actors:
                if a.per_frame:
                    a.frame(r.scene.local)
            r.scene.local += dt
        self.t += dt

    def stage(self):
        out = np.zeros((H, W, 3))
        for r in self.runs:              # primary and leaving primary: linear crossfade over black
            if r.role in ('primary', 'leaving'):
                L = r.scene.layer()
                out += L[..., :3] * L[..., 3:] * r.level
        for r in self.runs:
            if r.role == 'secondary':
                L = r.scene.layer()
                a = L[..., 3:] * r.level
                out = out + L[..., :3] * a if r.transition == 'additive' else out * (1 - a) + L[..., :3] * a
        return np.clip(out, 0, 1)


def demo():
    s = Show()
    bg = Scene(s, 'AMBIENT')             # meant to run as a secondary scene, first in the list
    w = WaveGenerator(bg, frequency=0.25)
    sh = Shape(bg, y=85, size=18, hue=200, ring=1)
    link(w, 'output', sh, 'x')           # 0..100 onto 0..100
    Scene(s, 'BLACKOUT')
    pre = Scene(s, 'PRESHOW', fade_in=0, fade_out=1.0)
    Shape(pre, x=50, y=45, size=55, hue=30)
    e = EnterSceneTrigger(pre)
    act = ActivateScene(pre, mode='absolute', scene=1, transition='additive', fade=1.0)
    link(e, 'trigger', act, 'trigger')
    a1 = Scene(s, 'ACT 1', fade_in=1.0, fade_out=0.5)
    w1 = WaveGenerator(a1, frequency=0.4)
    d = Shape(a1, x=30, y=45, size=40, hue=120)
    link(w1, 'output', d, 'y')
    d.i['y'].lo, d.i['y'].hi = 25, 65    # the receiving property's range: the wave's 0..100 lands in 25..65
    a2 = Scene(s, 'ACT 2', fade_in=0.5, fade_out=0)
    Shape(a2, x=70, y=45, size=60, hue=300, ring=1)
    Shape(a2, x=70, y=45, size=20, hue=300)
    s.start(3)
    s.at(1.0, lambda: s.jump(4))
    s.at(3.5, lambda: s.jump(5))
    return s


def run_strip(times=(0.5, 1.5, 3.0, 4.5)):
    s, frames = demo(), []
    for T in times:
        while s.t < T - 1e-9:
            s.step()
        frames.append(s.stage())
    return frames


def to_png(frames, path):
    from PIL import Image
    gap = np.full((H, 4, 3), 0.15)
    parts = []
    for f in frames:
        parts += [f, gap]
    Image.fromarray((np.concatenate(parts[:-1], 1) * 255 + 0.5).astype(np.uint8)).save(path)


def selftest():
    res = []

    def ok(name, cond, info=''):
        res.append((bool(cond), name, info))

    # 1 relative and absolute targets
    s = Show()
    for n in 'ABCD':
        Scene(s, n)
    rel = ActivateScene(s.scenes[1], mode='relative', scene=1)
    ab = ActivateScene(s.scenes[1], mode='absolute', scene=1)
    ok('relative +1 from scene 2 targets 3, absolute 1 targets 1', (rel.target(), ab.target()) == (3, 1),
       f'{rel.target()}, {ab.target()}')

    # 2 the primary can't be activated; activating an active scene doesn't reset it
    s.start(2)
    s.activate(2)
    c = Counter(s.scenes[2])
    s.activate(3)
    c.send('output', 0)
    for _ in range(3):
        c.input_changed('add')
    loc = None
    for _ in range(10):
        s.step()
    loc = s.scenes[2].local
    s.activate(3)
    ok('activating the primary is refused; re-activating an active scene keeps its state and clock',
       'refused' in s.log[0] and s.log[-1].endswith('already active') and c.o['output'].value == 3 and s.scenes[2].local == loc,
       f"log {s.log}, counter {c.o['output'].value}, clock {loc:.3f}")

    # 3 a secondary keeps running across jumps of the primary
    s.jump(4); s.jump(1)
    for _ in range(30):
        s.step()
    sec = s.find(s.scenes[2])
    ok('a secondary scene keeps running while the primary jumps 2 -> 4 -> 1', sec and sec.role == 'secondary'
       and abs(s.scenes[2].local - (40 / FPS)) < 1e-9, f'clock {s.scenes[2].local:.3f} s after 40 frames')

    # 4 a secondary that becomes primary loses its status and stops when left
    s.jump(3)
    became = s.find(s.scenes[2]).role
    s.jump(1)
    for _ in range(2):
        s.step()
    ok('jumping to an active secondary makes it primary; leaving it then stops it',
       became == 'primary' and s.find(s.scenes[2]) is None and s.scenes[2].local > 1.3,
       f'role {became}, running after leaving: {s.find(s.scenes[2]) is not None}')

    # 5 Deactivate Scene doesn't check its target
    s = Show()
    for n in 'ABCD':
        Scene(s, n)
    s.start(1)
    s.activate(3)
    dz = DeactivateScene(s.scenes[0], mode='relative', scene=1)    # aimed at 2 by mistake
    dz.input_changed('trigger')
    s.step()
    ok('Deactivate aimed at an inactive scene does nothing and the intended scene stays active',
       s.find(s.scenes[2]) is not None and not any('deactivate' in x for x in s.log), str([x for x in s.log]))

    # 6 Broadcaster transmits only on change, to Listeners in any running scene
    s = Show()
    A, B = Scene(s, 'A'), Scene(s, 'B')
    b = Broadcaster(A, channel=7)
    L = Listener(B, channel=7)
    L2 = Listener(B, channel=8)
    s.start(1); s.activate(2)
    got = []
    tv = TriggerValue(A)
    link(tv, 'output', b, 'value')
    for v in (1, 1, 2, 2, 2, 5):
        tv.i['value'].value = v
        tv.input_changed('trigger')
        got.append(L.o['value'].value)
    ok('Broadcaster sends 3 times for 1,1,2,2,2,5; channel 7 hears them, channel 8 does not',
       b.sent == 3 and got == [1, 1, 2, 2, 2, 5] and L2.o['value'].value == 0, f'sent {b.sent}, heard {got}')

    # 7 link scaling: sender range onto receiver range; an int 0..1 control gives only 0 or 1
    s = Show(); A = Scene(s, 'A')
    src = TriggerValue(A); src.o['output'] = Prop(0, 0, 1)
    dst = Shape(A); dst.i['size'].lo, dst.i['size'].hi = 10, 30
    link(src, 'output', dst, 'size')
    mapped = []
    for v in (0, 0.5, 1, 1.5):
        src.send('output', v)
        mapped.append(dst.i['size'].value)
    isrc = TriggerValue(A); isrc.o['output'] = Prop(0, 0, 1, 'int')
    fsrc = TriggerValue(A); fsrc.o['output'] = Prop(0, 0, 1)
    d2, d3 = Shape(A), Shape(A)
    for d_ in (d2, d3):
        d_.i['x'].lo, d_.i['x'].hi = 0, 100
    link(isrc, 'output', d2, 'x'); link(fsrc, 'output', d3, 'x')
    xi, xf = set(), set()
    for k in range(21):
        isrc.send('output', k / 20); fsrc.send('output', k / 20)
        xi.add(d2.i['x'].value); xf.add(round(d3.i['x'].value, 6))
    ok('0..1 maps to 10..30 (0 -> 10, 0.5 -> 20, 1 -> 30, 1.5 clamped to 30); an int 0..1 sender gives 2 values, float 21',
       mapped == [10, 20, 30, 30] and xi == {0.0, 100.0} and len(xf) == 21, f'{mapped}, int {sorted(xi)}, float {len(xf)}')

    # 8 crossfade: halfway through a 1 s fade-out/1 s fade-in the stage is the average of the two scenes
    s = Show(); A, B = Scene(s, 'A', fade_out=1.0), Scene(s, 'B', fade_in=1.0)
    Shape(A, x=30, size=50, hue=0); Shape(B, x=70, size=50, hue=240)
    s.start(1); fa = s.stage()
    s.jump(2)
    for _ in range(15):
        s.step()
    mid = s.stage()
    for _ in range(20):
        s.step()
    fb = s.stage()
    err = np.abs(mid - 0.5 * fa - 0.5 * fb).max()
    ok('15 of 30 frames into the crossfade the stage equals half of each scene; A is gone after the fade',
       err < 1e-9 and s.find(A) is None, f'max error {err:.1e}')

    # 9 Enter Scene Trigger fires once per entry
    s = Show(); A, B = Scene(s, 'A'), Scene(s, 'B')
    e = EnterSceneTrigger(B); c = Counter(B); link(e, 'trigger', c, 'add')
    s.start(1); s.activate(2); s.activate(2); s.jump(2); s.jump(1); s.jump(2)
    ok('Enter Scene Trigger: activate, re-activate, become primary, leave, jump back fires 2 times',
       c.o['output'].value == 2, f"count {c.o['output'].value}")

    # 10 demo: the secondary scene started by PRESHOW's Enter Scene Trigger survives both jumps
    s = demo()
    roles = []
    for T in (0.5, 2.0, 4.5):
        while s.t < T - 1e-9:
            s.step()
        roles.append(sorted((r.scene.name, r.role) for r in s.runs))
    frames = run_strip()
    ok('demo: AMBIENT runs additive under PRESHOW, ACT 1 and ACT 2; the strip is not blank and repeats exactly',
       all(('AMBIENT', 'secondary') in r for r in roles) and min(f.std() for f in frames) > 0.03
       and all(np.array_equal(a, b) for a, b in zip(frames, run_strip())), str(roles[-1]))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--out')
    a = ap.parse_args()
    bad = 0
    if a.selftest:
        for good, name, info in selftest():
            print(f"{'PASS' if good else 'FAIL'} {name}" + (f' ({info})' if info else ''))
            bad += not good
        print('all checks passed' if not bad else f'{bad} check(s) failed')
    if a.out:
        to_png(run_strip(), a.out)
        print('wrote', a.out)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
