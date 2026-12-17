#!/usr/bin/env python3
"""A small event-flow engine that follows the rules in the Vuo manual (doc.vuo.org, sections "How events travel
through a node", "How events travel through a composition", "How data travels through a composition" and
"Solving problems with event flow"). Our own code and our own node set; no Vuo code is used.

Rules modelled:
- An event starts at a trigger port and moves forward only. It splits at an output with several cables and a
  node that gets pieces of the same split event waits for all of them, so it executes once per event.
- Data moves only with an event: a cable copies its output's value into the input when an event crosses it.
  An event-only cable carries the event and no data.
- Input ports pass, wall or door events. A node fed only through walls executes but sends no event on; a door
  lets the node decide which outputs fire (Select Output). Trigger ports make new events and never pass on an
  event that arrived through an input.
- A cable can carry one event at most once, so a loop with no wall is an infinite feedback loop and the
  composition is refused. A wall (Hold Value) or a trigger (Spin Off Event) breaks the loop.
- Port actions: Count's Increment / Decrement / Set Count change its stored count.
- Event throttling per trigger: Enqueue waits for the downstream nodes, Drop skips a fire that would wait.

Usage: python3 vuoflow.py --selftest [--out plot.png]
"""
import argparse
import math
import sys

PASS, WALL, DOOR = 'pass', 'wall', 'door'


class InfiniteFeedback(Exception):
    pass


class In:
    def __init__(self, block=PASS, value=None, event_only=False):
        self.block, self.value, self.event_only = block, value, event_only


class Node:
    inputs = {}        # name -> In(...)
    outputs = ()       # data/event outputs
    triggers = ()      # trigger outputs (start new events)
    cost = 0.0         # seconds of work per execution, for throttling

    def __init__(self, name, **values):
        self.name = name
        self.ins = {k: In(v.block, values.get(k, v.value), v.event_only) for k, v in self.inputs.items()}
        unknown = set(values) - set(self.inputs)
        if unknown:
            raise ValueError(f'{name}: unknown inputs {sorted(unknown)}')
        self.out = {k: None for k in (*self.outputs, *self.triggers)}
        self.execs = 0
        self.comp = None

    def v(self, port):
        return self.ins[port].value

    def run(self, fired):
        """Execute for the set of input ports that got this event. Return the outputs that send it on,
        or None for the default (all outputs if any fired port passes events, none if all are walls)."""
        return None


class FireOnDisplayRefresh(Node):
    triggers = ('Requested Frame',)


class FirePeriodically(Node):
    triggers = ('Fired',)


class Sine(Node):
    inputs = {'Time': In(value=0.0), 'Period': In(value=2.0)}
    outputs = ('Value',)

    def run(self, fired):
        self.out['Value'] = math.sin(2 * math.pi * self.v('Time') / self.v('Period'))


class Add(Node):
    inputs = {'A': In(value=0.0), 'B': In(value=0.0)}
    outputs = ('Sum',)

    def run(self, fired):
        self.out['Sum'] = self.v('A') + self.v('B')


class IsGreater(Node):
    inputs = {'A': In(value=0.0), 'B': In(value=0.0)}
    outputs = ('Greater',)

    def run(self, fired):
        self.out['Greater'] = self.v('A') is not None and self.v('A') > self.v('B')


class Count(Node):                     # Increment / Decrement / Set Count are port actions
    inputs = {'Increment': In(value=1), 'Decrement': In(value=1), 'Set Count': In(value=0)}
    outputs = ('Count',)

    def __init__(self, name, **kw):
        super().__init__(name, **kw)
        self.count = 0
        self.out['Count'] = 0

    def run(self, fired):
        for port in ('Set Count', 'Increment', 'Decrement'):      # our order when several fire at once
            if port in fired:
                self.count = (self.v(port) if port == 'Set Count' else
                              self.count + (self.v(port) if port == 'Increment' else -self.v(port)))
        self.out['Count'] = self.count


class HoldValue(Node):                 # Value is walled: it stores, Refresh sends the stored value on
    inputs = {'Refresh': In(event_only=True), 'Value': In(block=WALL)}
    outputs = ('Held Value',)

    def run(self, fired):
        if 'Refresh' in fired:
            self.out['Held Value'] = self.v('Value')


class SelectOutput(Node):              # both inputs are doors: Which picks the output for the event
    inputs = {'Which': In(block=DOOR, value=False), 'In': In(block=DOOR)}
    outputs = ('False Option', 'True Option')

    def run(self, fired):
        if 'In' not in fired:
            return set()
        key = 'True Option' if self.v('Which') else 'False Option'
        self.out[key] = self.v('In')
        return {key}


class SpinOffEvent(Node):              # the incoming event stops here; a new one starts from the trigger
    inputs = {'Spin Off': In(event_only=True)}
    triggers = ('Spun Off',)

    def run(self, fired):
        self.comp.schedule(self.comp.now, self, 'Spun Off', None, after_current=True)
        return set()


class Recorder(Node):                  # records every execution: (time, fired ports, input values)
    inputs = {'A': In(), 'B': In(), 'C': In(), 'E': In(event_only=True)}
    outputs = ('Done',)

    def __init__(self, name, **kw):
        super().__init__(name, **kw)
        self.log = []

    def run(self, fired):
        self.log.append((self.comp.now, tuple(sorted(fired)), {k: self.v(k) for k in sorted(fired)}))


class Composition:
    def __init__(self):
        self.nodes, self.cables = {}, []
        self.queue, self.now, self.seq = [], 0.0, 0
        self.throttle, self.busy_until = {}, {}
        self.stats = {}

    def add(self, node):
        if node.name in self.nodes:
            raise ValueError(f'duplicate node {node.name}')
        node.comp = self
        self.nodes[node.name] = node
        return node

    def cable(self, src, sport, dst, dport, event_only=False):
        s, d = self.nodes[src], self.nodes[dst]
        if sport not in s.out:
            raise ValueError(f'{src} has no output {sport}')
        if dport not in d.ins:
            raise ValueError(f'{dst} has no input {dport}')
        self.cables.append((s, sport, d, dport, event_only or d.ins[dport].event_only))

    def check(self):
        """Refuse a loop that an event could travel round: edges go from a node to the nodes its
        non-trigger outputs feed through ports that are not walls (doors count, they may pass)."""
        edges = {n: set() for n in self.nodes.values()}
        for s, sp, d, dp, _ in self.cables:
            if sp not in s.triggers and d.ins[dp].block != WALL:
                edges[s].add(d)
        state = {}

        def visit(n, path):
            state[n] = 1
            for m in edges[n]:
                if state.get(m) == 1:
                    cyc = path[path.index(m):] + [m] if m in path else [n, m]
                    raise InfiniteFeedback(' -> '.join(x.name for x in cyc))
                if m not in state:
                    visit(m, path + [m])
            state[n] = 2
        for n in edges:
            if n not in state:
                visit(n, [n])
        self.edges = edges

    # --- one event ---------------------------------------------------------------------------
    def _event(self, trig, port, value):
        trig.out[port] = value
        reach, todo = set(), [trig]                  # nodes this event could reach
        while todo:
            n = todo.pop()
            for s, sp, d, dp, _ in self.cables:
                if s is n and (s is trig and sp == port or s is not trig and sp not in s.triggers) and d not in reach:
                    reach.add(d)
                    if d.ins[dp].block != WALL:
                        todo.append(d)
        order, seen = [], set()                      # topological order inside the reach

        def topo(n):
            seen.add(n)
            for s, sp, d, dp, _ in self.cables:
                if s is n and sp not in s.triggers and d in reach and d not in seen and d.ins[dp].block != WALL:
                    topo(d)
            order.append(n)
        for n in sorted(reach, key=lambda x: x.name):
            if n not in seen:
                topo(n)
        order.reverse()
        live = {(id(trig), port)}                    # outputs carrying this event
        cost = 0.0
        for n in order:
            fired = set()
            for s, sp, d, dp, eo in self.cables:
                if d is n and (id(s), sp) in live:
                    fired.add(dp)
                    if not eo:
                        n.ins[dp].value = s.out[sp]  # data moves only with the event
            if not fired:
                continue
            n.execs += 1
            cost += n.cost
            emit = n.run(fired)
            if emit is None:
                emit = set(n.outputs) if any(n.ins[p].block == PASS for p in fired) else set()
            live |= {(id(n), o) for o in emit}
        return cost

    # --- triggers, time and throttling -------------------------------------------------------
    def schedule(self, t, node, port, value=None, after_current=False):
        self.seq += 1
        self.queue.append((t, 1 if after_current else 0, self.seq, node, port, value))

    def run(self, until=math.inf):
        self.check()
        while self.queue:
            self.queue.sort(key=lambda e: e[:3])
            if self.queue[0][0] > until:
                break
            t, _, _, node, port, value = self.queue.pop(0)
            key = (node.name, port)
            mode = self.throttle.get(key, 'enqueue')
            st = self.stats.setdefault(key, {'fired': 0, 'done': 0, 'dropped': 0, 'max_latency': 0.0})
            st['fired'] += 1
            busy = self.busy_until.get(key, -math.inf)
            if mode == 'drop' and t < busy - 1e-12:
                st['dropped'] += 1
                continue
            start = max(t, busy)
            self.now = t
            cost = self._event(node, port, value if value is not None else t)
            self.busy_until[key] = start + cost
            st['done'] += 1
            st['max_latency'] = max(st['max_latency'], start + cost - t)


# --- the demo composition: sample and hold, routed by sign ----------------------------------------
def demo(seconds=4.0, fps=30, period=0.25):
    c = Composition()
    for n in (FireOnDisplayRefresh('frame'), FirePeriodically('tick'), Sine('sine', Period=2.0), HoldValue('hold'),
              IsGreater('positive', B=0.0), SelectOutput('route'), Recorder('raw'), Recorder('held')):
        c.add(n)
    c.cable('frame', 'Requested Frame', 'sine', 'Time')
    c.cable('sine', 'Value', 'raw', 'A')
    c.cable('sine', 'Value', 'hold', 'Value')
    c.cable('tick', 'Fired', 'hold', 'Refresh')
    c.cable('hold', 'Held Value', 'positive', 'A')
    c.cable('hold', 'Held Value', 'route', 'In')
    c.cable('positive', 'Greater', 'route', 'Which')
    c.cable('route', 'True Option', 'held', 'A')
    c.cable('route', 'False Option', 'held', 'B')
    for j in range(int(seconds * fps)):
        c.schedule(j / fps, c.nodes['frame'], 'Requested Frame', j / fps)
    for k in range(int(round(seconds / period))):
        c.schedule(k * period + 0, c.nodes['tick'], 'Fired', None, after_current=True)
    c.run()
    return c


def render(c, path, seconds=4.0):
    from PIL import Image, ImageDraw
    W, H = 960, 320
    im = Image.new('RGB', (W, H), (18, 18, 24))
    d = ImageDraw.Draw(im)
    X = lambda t: 20 + (W - 40) * t / seconds
    Y = lambda v: H / 2 - v * 120
    d.line([(20, H / 2), (W - 20, H / 2)], fill=(60, 60, 72))
    for t, _, vals in c.nodes['raw'].log:
        d.ellipse([X(t) - 2, Y(vals['A']) - 2, X(t) + 2, Y(vals['A']) + 2], fill=(110, 130, 170))
    held = c.nodes['held'].log
    for i, (t, fired, vals) in enumerate(held):
        t2 = held[i + 1][0] if i + 1 < len(held) else seconds
        v = vals.get('A', vals.get('B'))
        col = (240, 150, 60) if 'A' in fired else (60, 200, 180)
        d.line([(X(t), Y(v)), (X(t2), Y(v))], fill=col, width=4)
        if i + 1 < len(held):
            nv = held[i + 1][2].get('A', held[i + 1][2].get('B'))
            d.line([(X(t2), Y(v)), (X(t2), Y(nv))], fill=(90, 90, 100), width=1)
        d.ellipse([X(t) - 5, H - 22, X(t) + 5, H - 12], fill=col)
    im.save(path)


# --- self-test -----------------------------------------------------------------------------------
def selftest():
    res = []

    def ok(name, cond, info=''):
        res.append((bool(cond), name, info))

    # 1 split and join: one event reaches Add through two paths, Add runs once per event
    c = Composition()
    for n in (FirePeriodically('t'), Sine('s1', Period=4.0), Sine('s2', Period=8.0), Add('add'), Recorder('r')):
        c.add(n)
    c.cable('t', 'Fired', 's1', 'Time'); c.cable('t', 'Fired', 's2', 'Time')
    c.cable('s1', 'Value', 'add', 'A'); c.cable('s2', 'Value', 'add', 'B'); c.cable('add', 'Sum', 'r', 'A')
    for t in (0.5, 1.0, 1.5):
        c.schedule(t, c.nodes['t'], 'Fired', t)
    c.run()
    want = [math.sin(2 * math.pi * t / 4) + math.sin(2 * math.pi * t / 8) for t in (0.5, 1.0, 1.5)]
    got = [v['A'] for _, _, v in c.nodes['r'].log]
    ok('a split event joins: Add runs once per event with both new values',
       c.nodes['add'].execs == 3 and all(abs(a - b) < 1e-12 for a, b in zip(got, want)), f"Add ran {c.nodes['add'].execs}x for 3 events")

    # 2 wall: an event only on Hold Value's Value executes it but sends nothing on
    c = Composition()
    for n in (FirePeriodically('t'), FirePeriodically('r'), HoldValue('h', Value=0), Recorder('out')):
        c.add(n)
    c.cable('t', 'Fired', 'h', 'Value'); c.cable('r', 'Fired', 'h', 'Refresh'); c.cable('h', 'Held Value', 'out', 'A')
    c.schedule(1.0, c.nodes['t'], 'Fired', 7.0); c.schedule(2.0, c.nodes['t'], 'Fired', 9.0)
    c.run()
    mid = (c.nodes['h'].execs, len(c.nodes['out'].log))
    before = (c.nodes['h'].ins['Value'].value, c.nodes['out'].ins['A'].value)
    c.schedule(3.0, c.nodes['r'], 'Fired', None); c.run()
    ok('a wall: Hold Value executes but the event stops, Refresh sends the stored value',
       mid == (2, 0) and c.nodes['out'].log[-1][2]['A'] == 9.0, f'after 2 Value events: {mid[0]} runs, {mid[1]} sent; refresh sends 9.0')

    # 3 data travels only with events: an upstream change behind a wall does not reach the input
    ok('data moves only with an event: before the refresh the input behind the wall is still empty',
       before == (9.0, None), f'Hold Value input {before[0]}, downstream input {before[1]}')

    # 4 event-only cable: the event arrives, its data does not
    c = Composition()
    for n in (FirePeriodically('t'), Count('cnt'), Recorder('r', B=5)):
        c.add(n)
    c.cable('t', 'Fired', 'cnt', 'Increment', event_only=True); c.cable('cnt', 'Count', 'r', 'B', event_only=True)
    for t in (0, 1, 2):
        c.schedule(t, c.nodes['t'], 'Fired', 100.0)
    c.run()
    ok('an event-only cable carries no data: Count steps by its own 1, the recorder keeps its 5',
       c.nodes['cnt'].count == 3 and all(v['B'] == 5 for _, _, v in c.nodes['r'].log), f"count {c.nodes['cnt'].count}")

    # 5 port actions on Count
    c = Composition()
    c.add(FirePeriodically('i')); c.add(FirePeriodically('d')); c.add(FirePeriodically('s')); c.add(Count('cnt'))
    c.cable('i', 'Fired', 'cnt', 'Increment', event_only=True); c.cable('d', 'Fired', 'cnt', 'Decrement', event_only=True)
    c.cable('s', 'Fired', 'cnt', 'Set Count')
    seq = []
    for t, trig, val in ((0, 'i', None), (1, 'i', None), (2, 'i', None), (3, 'd', None), (4, 's', 10), (5, 'i', None)):
        c.schedule(t, c.nodes[trig], 'Fired', val)
    for t in range(6):
        c.run(until=t)
        seq.append(c.nodes['cnt'].count)
    ok('Count port actions: +1 +1 +1 -1, Set Count 10, +1', seq == [1, 2, 3, 2, 10, 11], str(seq))

    # 6 door: Select Output runs only one branch; a join after both branches still runs once
    c = Composition()
    for n in (FirePeriodically('t'), IsGreater('gt', B=0.5), SelectOutput('sel'), Add('yes', B=100), Add('no', B=-100), Recorder('join')):
        c.add(n)
    c.cable('t', 'Fired', 'gt', 'A'); c.cable('t', 'Fired', 'sel', 'In'); c.cable('gt', 'Greater', 'sel', 'Which')
    c.cable('sel', 'True Option', 'yes', 'A'); c.cable('sel', 'False Option', 'no', 'A')
    c.cable('yes', 'Sum', 'join', 'A'); c.cable('no', 'Sum', 'join', 'B'); c.cable('t', 'Fired', 'join', 'E')
    for t, v in ((0, 0.9), (1, 0.1), (2, 0.7)):
        c.schedule(t, c.nodes['t'], 'Fired', v)
    c.run()
    log = [(f, tuple(round(x, 6) for x in vals.values() if x is not None)) for _, f, vals in c.nodes['join'].log]
    ok('a door routes each event to one branch; the join after it runs once per event',
       (c.nodes['yes'].execs, c.nodes['no'].execs, c.nodes['join'].execs) == (2, 1, 3)
       and [f for f, _ in log] == [('A', 'E'), ('B', 'E'), ('A', 'E')], f'yes 2, no 1, join 3: {log}')

    # 7 infinite feedback refused; a wall or a trigger breaks the loop
    c = Composition()
    c.add(FirePeriodically('t')); c.add(Add('a')); c.add(Add('b'))
    c.cable('t', 'Fired', 'a', 'A'); c.cable('a', 'Sum', 'b', 'A'); c.cable('b', 'Sum', 'a', 'B')
    try:
        c.check(); refused = ''
    except InfiniteFeedback as e:
        refused = str(e)
    c2 = Composition()
    c2.add(FirePeriodically('t')); c2.add(Add('a')); c2.add(HoldValue('h'))
    c2.cable('t', 'Fired', 'a', 'A'); c2.cable('a', 'Sum', 'h', 'Value'); c2.cable('h', 'Held Value', 'a', 'B')
    c2.cable('t', 'Fired', 'h', 'Refresh')
    c2.check()
    ok('a loop with no wall is refused as infinite feedback; Hold Value in the loop is accepted', bool(refused), refused)

    # 8 a finite loop through Spin Off Event: 5 separate events, the first event stops at the trigger
    c = Composition()
    for n in (FirePeriodically('go'), Count('cnt'), IsGreater('more', B=0), SelectOutput('sel'), SpinOffEvent('spin'), Recorder('r')):
        c.add(n)
    c.nodes['more'].ins['B'].value = 4.5
    c.cable('go', 'Fired', 'cnt', 'Increment', event_only=True); c.cable('spin', 'Spun Off', 'cnt', 'Increment', event_only=True)
    c.cable('cnt', 'Count', 'r', 'A'); c.cable('cnt', 'Count', 'more', 'A'); c.cable('cnt', 'Count', 'sel', 'In')
    c.cable('more', 'Greater', 'sel', 'Which'); c.cable('sel', 'False Option', 'spin', 'Spin Off')
    c.schedule(0, c.nodes['go'], 'Fired')
    c.run()
    st = c.stats
    ok('a loop through Spin Off Event counts to 5 as 5 events: 1 from the trigger, 4 spun off',
       [v['A'] for _, _, v in c.nodes['r'].log] == [1, 2, 3, 4, 5] and st[('spin', 'Spun Off')]['done'] == 4
       and st[('go', 'Fired')]['done'] == 1, f"counts {[v['A'] for _, _, v in c.nodes['r'].log]}")

    # 9 throttling: a 60 Hz trigger with 25 ms of work for 1 s
    def throttled(mode):
        c = Composition()
        c.add(FirePeriodically('t')); r = c.add(Recorder('slow')); r.cost = 0.025
        c.cable('t', 'Fired', 'slow', 'E'); c.throttle[('t', 'Fired')] = mode
        for k in range(60):
            c.schedule(k / 60, c.nodes['t'], 'Fired')
        c.run()
        return c.stats[('t', 'Fired')]
    enq, drp = throttled('enqueue'), throttled('drop')
    want_lat = 60 * 0.025 - 59 / 60                  # the last event finishes at 1.5 s, it fired at 59/60 s
    ok('Enqueue runs all 60 and falls behind; Drop runs every second fire with no lag',
       enq['done'] == 60 and abs(enq['max_latency'] - want_lat) < 1e-9 and drp['done'] == 30 and drp['dropped'] == 30
       and abs(drp['max_latency'] - 0.025) < 1e-12,
       f"enqueue 60 done, max latency {enq['max_latency']*1000:.1f} ms; drop {drp['done']} done, {drp['dropped']} dropped")

    # 10 the demo: sample-and-hold values equal sin at the newest frame time, routed by sign
    c = demo()
    held = c.nodes['held'].log
    want = []
    for k in range(16):
        tf = math.floor(k * 0.25 * 30 + 1e-9) / 30
        want.append(math.sin(2 * math.pi * tf / 2.0))
    got = [vals.get('A', vals.get('B')) for _, _, vals in held]
    signs = ['A' in f for _, f, _ in held]
    ok('demo: 16 held samples equal sin at the newest frame time, routed by sign',
       len(held) == 16 and all(abs(a - b) < 1e-12 for a, b in zip(got, want)) and signs == [w > 0 for w in want]
       and c.nodes['raw'].execs == 120 and c.nodes['sine'].execs == 120 and c.nodes['hold'].execs == 136,
       f"{sum(signs)} positive, {16 - sum(signs)} not; sine ran 120x, hold 136x (120 walled + 16 refresh)")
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
        render(demo(), a.out)
        print('wrote', a.out)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
