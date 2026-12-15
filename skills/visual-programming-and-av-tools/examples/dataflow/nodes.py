"""Node types for the example audio-visual patch (our own designs)."""
import math
from graph import NodeBase, register


@register
class Transport(NodeBase):
    """Source: the patch's clock. `tick()` advances one step (a 16th note at `bpm`)."""
    outputs = ('step', 'seconds')
    state = {'bpm': 120.0}

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.n = 0

    def tick(self):
        self.n += 1
        self.graph.push(self, {'tick'})

    def process(self, changed):
        return {'step': self.n, 'seconds': self.n * 60.0 / self.st['bpm'] / 4}


@register
class Number(NodeBase):
    outputs = ('value',)
    state = {'value': 0.0}

    def process(self, changed):
        return {'value': self.st['value']}


@register
class LFO(NodeBase):
    """Sine low-frequency oscillator over time in seconds; output 0..1."""
    inputs = {'t': 0.0}
    outputs = ('value',)
    state = {'hz': 0.25}

    def process(self, changed):
        return {'value': 0.5 + 0.5 * math.sin(2 * math.pi * self.st['hz'] * self.props['t'])}


@register
class Every(NodeBase):
    """Passes `step // n`: a slower clock (a new value every n steps)."""
    inputs = {'step': 0}
    outputs = ('step',)
    state = {'n': 4}

    def process(self, changed):
        return {'step': self.props['step'] // self.st['n']}


@register
class Arp(NodeBase):
    """Step -> scale degree from a repeating pattern, plus `chord` (shifts the pattern)."""
    inputs = {'step': 0, 'chord': 0}
    outputs = ('degree',)
    state = {'pattern': [0, 2, 4, 7, 4, 2]}

    def process(self, changed):
        p = self.st['pattern']
        return {'degree': p[self.props['step'] % len(p)] + [0, 3, 4, 1][self.props['chord'] % 4]}


@register
class Scale(NodeBase):
    """Scale degree -> MIDI note (degrees wrap into octaves)."""
    inputs = {'degree': 0}
    outputs = ('midi',)
    state = {'root': 57, 'steps': [0, 2, 3, 5, 7, 8, 10]}   # A natural minor

    def process(self, changed):
        s, d = self.st['steps'], self.props['degree']
        return {'midi': self.st['root'] + 12 * (d // len(s)) + s[d % len(s)]}


@register
class CA1D(NodeBase):
    """Elementary cellular automaton: each new `step` value computes one more row."""
    inputs = {'step': 0}
    outputs = ('row',)
    state = {'rule': 90, 'width': 96}

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.reset()

    def reset(self):
        w = self.st['width']
        self.row = tuple(1 if i == w // 2 else 0 for i in range(w))

    def process(self, changed):
        if 'step' in changed:
            r, w, rule = self.row, self.st['width'], self.st['rule']
            self.row = tuple((rule >> (r[(i - 1) % w] * 4 + r[i] * 2 + r[(i + 1) % w])) & 1 for i in range(w))
        return {'row': self.row}


@register
class Canvas(NodeBase):
    """Sink: stacks incoming CA rows into an image, tinted by `hue` (0..1)."""
    inputs = {'row': (), 'hue': 0.0}
    outputs = ()
    state = {'rows': 64}
    sink = True

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.image = []

    def process(self, changed):
        if 'row' in changed and len(self.image) < self.st['rows']:
            self.image.append((self.props['row'], self.props['hue']))


@register
class Synth(NodeBase):
    """Sink: records (time, midi) note events; render() makes a mono float buffer."""
    inputs = {'midi': 0, 't': -1.0}
    outputs = ()
    state = {'wave': 'triangle', 'length': 0.12}
    sink = True

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.notes = []

    def process(self, changed):
        # a new time value is the trigger; the clock pushes `step` (-> midi) before `seconds`,
        # so the midi input already holds this step's note
        if 't' in changed and self.props['t'] >= 0:
            self.notes.append((self.props['t'], self.props['midi']))

    def render(self, sr=22050):
        import numpy as np
        end = max(t for t, _ in self.notes) + self.st['length'] + 0.05
        buf = np.zeros(int(end * sr))
        n = int(self.st['length'] * sr)
        tt = np.arange(n) / sr
        env = np.minimum(1, tt / 0.005) * np.exp(-tt * 18)
        for t, m in self.notes:
            f = 440 * 2 ** ((m - 69) / 12)
            ph = (f * tt) % 1
            w = {'sine': np.sin(2 * np.pi * ph), 'saw': 2 * ph - 1,
                 'triangle': 1 - 4 * np.abs(ph - 0.5)}[self.st['wave']]
            i = int(t * sr)
            buf[i:i + n] += 0.3 * w * env
        return buf
