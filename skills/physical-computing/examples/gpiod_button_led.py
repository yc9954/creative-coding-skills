"""Button -> LED + OSC on a Linux single-board computer (BeagleBone, Raspberry Pi...)
through the GPIO character device with libgpiod v2 (pip install gpiod; the wheel bundles libgpiod).

Header pin names (P9_12 on a BeagleBone) are not GPIO numbers: find the chip and line offset with
`gpioinfo` (from the gpiod tools package) and pass them here. Lines can also be named, if the board's
device tree names them; `--button` and `--led` accept a name or an offset.

  python3 examples/gpiod_button_led.py --chip /dev/gpiochip1 --button 28 --led 18 --osc 127.0.0.1:9000
  python3 examples/gpiod_button_led.py --selftest
Wiring: button between the pin and GND (internal pull-up, so pressed = low); LED + resistor from the
pin to GND. The kernel debounces and timestamps edges, so a press is never missed by a slow loop.
The self-test has no GPIO chip: it builds the same line settings and checks the press logic on a
scripted list of edge events with bounces.
"""
import argparse, datetime, os, socket, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from pclib import osc_message, osc_parse


def line_config(button, led):
    import gpiod
    from gpiod.line import Bias, Direction, Edge, Value
    return {
        button: gpiod.LineSettings(direction=Direction.INPUT, bias=Bias.PULL_UP, active_low=True,
                                   edge_detection=Edge.BOTH,
                                   debounce_period=datetime.timedelta(milliseconds=10)),
        led: gpiod.LineSettings(direction=Direction.OUTPUT, output_value=Value.INACTIVE),
    }


class Presses:
    """Turns edge events into presses. With active_low the press is a RISING edge of the logical value.
    A rising edge counts only after quiet_ns with no edge at all, which drops both press and release
    bounce (a second guard on top of the kernel debounce, which not every GPIO controller supports)."""
    def __init__(self, quiet_ns=30_000_000): self.quiet, self.last_edge, self.led = quiet_ns, None, False

    def feed(self, rising, ts_ns):
        quiet = self.last_edge is None or ts_ns - self.last_edge >= self.quiet
        self.last_edge = ts_ns
        if not (rising and quiet): return None
        self.led = not self.led
        return self.led                                  # new LED state for this press

    def feed_event(self, ev):                            # a gpiod.EdgeEvent from read_edge_events()
        return self.feed(ev.event_type == ev.Type.RISING_EDGE, ev.timestamp_ns)


def run(a):
    import gpiod
    from gpiod.line import Value
    host, port = a.osc.split(':'); tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    b = int(a.button) if a.button.isdigit() else a.button
    l = int(a.led) if a.led.isdigit() else a.led
    p = Presses()
    with gpiod.request_lines(a.chip, consumer='creative-coding', config=line_config(b, l)) as req:
        print('waiting for presses on', a.chip, 'line', b)
        while True:
            if not req.wait_edge_events(datetime.timedelta(seconds=1)): continue
            for ev in req.read_edge_events():
                state = p.feed_event(ev)
                if state is None: continue
                req.set_value(l, Value.ACTIVE if state else Value.INACTIVE)
                tx.sendto(osc_message('/gpio/button', 1), (host, int(port)))
                tx.sendto(osc_message('/gpio/led', int(state)), (host, int(port)))


def selftest():
    try:
        import gpiod
        from gpiod.line import Edge, Bias, Direction
        cfg = line_config(28, 18)
        assert cfg[28].edge_detection == Edge.BOTH and cfg[28].bias == Bias.PULL_UP and cfg[28].active_low
        assert cfg[18].direction == Direction.OUTPUT
        assert hasattr(gpiod.LineRequest, 'read_edge_events') and hasattr(gpiod.EdgeEvent, 'Type')
        has_chip = any(gpiod.is_gpiochip_device(os.path.join('/dev', f)) for f in os.listdir('/dev') if f.startswith('gpiochip'))
        # the same check with real gpiod.EdgeEvent objects, as read_edge_events() returns them
        T = gpiod.EdgeEvent.Type
        evs = [gpiod.EdgeEvent(T.RISING_EDGE.value if r else T.FALLING_EDGE.value, t * 1_000_000, 28, i, i)
               for i, (r, t) in enumerate([(1, 100), (0, 101), (1, 103), (0, 300), (1, 900)])]
        pe = Presses(); got = [pe.feed_event(e) for e in evs]
        assert got == [True, None, None, None, False], got
        print(f'gpiod {gpiod.__version__}: line settings built, EdgeEvent handling ok; GPIO chip present: {has_chip}'
              + ('' if has_chip else ' (none here, so no hardware run)'))
    except ImportError:
        print('SKIPPED gpiod part (pip install gpiod)')
    ms = 1_000_000
    # (logical rising?, t ms): press with contact bounce, release with bounce, a clean second press and
    # release, then a 2 ms glitch right after that release
    events = [(1, 100), (0, 101), (1, 103), (0, 300), (1, 302), (0, 304), (1, 900), (0, 1100), (1, 1102), (0, 1104)]
    p, states = Presses(), []
    for rising, t in events:
        s = p.feed(bool(rising), t * ms)
        if s is not None: states.append((t, s))
    assert states == [(100, True), (900, False)], states
    rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); rx.bind(('127.0.0.1', 0))
    socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(osc_message('/gpio/led', 1), rx.getsockname())
    assert osc_parse(rx.recv(64)) == ('msg', '/gpio/led', [1])
    print(f'press logic: {len(events)} edges -> {len(states)} presses (bounces rejected), OSC ok')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--chip', default='/dev/gpiochip0'); ap.add_argument('--button', default='0')
    ap.add_argument('--led', default='1'); ap.add_argument('--osc', default='127.0.0.1:9000')
    a = ap.parse_args()
    selftest() if a.selftest else run(a)
