"""A Phidgets VINT sensor (any 0-5 V ratiometric sensor on a hub port: slider, force, light...) to OSC.

VoltageRatioInput reports sensor voltage / supply voltage (0..1), so readings don't drift when the USB
supply sags. The phidget22 library calls our handler on its own thread whenever the ratio changes by more
than the change trigger, at most once per data interval; we smooth with a 1-euro filter and send OSC.

  pip install Phidget22                      # wheel includes the native libphidget22 on Linux x86_64
  python3 examples/phidgets_to_osc.py --hub-port 0 --osc 127.0.0.1:9000 [--serial 123456]
  python3 examples/phidgets_to_osc.py --selftest
The self-test needs no device: it sets up the channel exactly as the real run does, checks that opening
it fails with EPHIDGET_TIMEOUT (nothing attached), then drives the change handler with a synthetic
signal and checks the smoothed OSC stream that arrives on a loopback UDP socket.
"""
import argparse, math, os, socket, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from pclib import OneEuro, osc_message, osc_parse


class Forwarder:
    """Change handler -> 1-euro filter -> OSC. Kept apart from phidget22 so it can be tested."""
    def __init__(self, sock, dest, address, rate_hz):
        self.sock, self.dest, self.address = sock, dest, address
        self.f = OneEuro(rate_hz, min_cutoff=1.0, beta=0.3)

    def __call__(self, ch, ratio):                  # signature phidget22 uses: (channel, voltageRatio)
        v = self.f(max(0.0, min(1.0, ratio)))
        self.sock.sendto(osc_message(self.address, float(v)), self.dest)


def make_channel(hub_port, serial, interval_ms, trigger, handler):
    from Phidget22.Devices.VoltageRatioInput import VoltageRatioInput
    ch = VoltageRatioInput()
    ch.setIsHubPortDevice(True)                     # the sensor itself is the channel, on a hub port
    ch.setHubPort(hub_port)
    if serial: ch.setDeviceSerialNumber(serial)     # pick one hub when several are plugged in
    ch.setOnVoltageRatioChangeHandler(handler)
    # Data interval and change trigger can only be set once attached, so do it in the attach handler.
    def attached(c):
        c.setDataInterval(interval_ms); c.setVoltageRatioChangeTrigger(trigger)
        print(f'attached: hub port {c.getHubPort()}, interval {c.getDataInterval()} ms')
    ch.setOnAttachHandler(attached)
    ch.setOnDetachHandler(lambda c: print('detached (cable pulled?) - phidget22 re-attaches by itself'))
    return ch


def selftest():
    rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); rx.bind(('127.0.0.1', 0)); rx.settimeout(1)
    tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    fwd = Forwarder(tx, rx.getsockname(), '/phidget/slider', 50.0)
    try:
        from Phidget22.PhidgetException import PhidgetException
        from Phidget22.ErrorCode import ErrorCode
        ch = make_channel(0, 0, 20, 0.002, fwd); t0 = time.time()
        try:
            ch.setDataInterval(20); raise AssertionError('setDataInterval worked before attach')
        except PhidgetException as e:
            assert e.code == ErrorCode.EPHIDGET_NOTATTACHED     # why the attach handler sets it
        try:
            ch.openWaitForAttachment(1000); print('a Phidget is attached; use the real run instead'); ch.close()
        except PhidgetException as e:
            assert e.code == ErrorCode.EPHIDGET_TIMEOUT, f'unexpected error {e.code:#x}'
            print(f'phidget22: channel configured, open timed out after {time.time() - t0:.1f} s (no device here, expected)')
            ch.close()
    except ImportError:
        print('SKIPPED phidget22 part (pip install Phidget22)')
    # handler -> filter -> UDP: a slider pushed from 0.2 to 0.8, with sensor noise and one bad spike above 1
    import random
    rnd, sent = random.Random(9), []
    for i in range(100):
        r = (0.2 if i < 40 else 0.8) + rnd.gauss(0, 0.01)
        if i == 70: r = 1.7                                         # out-of-range glitch is clamped
        fwd(None, r); sent.append(r)
    got = []
    for _ in sent:
        kind, addr, args = osc_parse(rx.recv(64)); assert kind == 'msg' and addr == '/phidget/slider'; got.append(args[0])
    assert all(0.0 <= v <= 1.0 for v in got)
    still = got[20:40]; jitter_in = max(sent[20:40]) - min(sent[20:40]); jitter_out = max(still) - min(still)
    assert jitter_out < jitter_in / 2, (jitter_in, jitter_out)
    assert abs(got[60] - 0.8) < 0.03, f'filter should have caught up 20 samples after the move: {got[60]:.3f}'
    print(f'forwarder: {len(got)} OSC messages, still-part jitter {jitter_in:.3f} -> {jitter_out:.3f}, '
          f'settled at {got[60]:.3f} after the move')


def run(a):
    host, port = a.osc.split(':')
    tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    ch = make_channel(a.hub_port, a.serial, a.interval, a.trigger,
                      Forwarder(tx, (host, int(port)), a.address, 1000.0 / a.interval))
    ch.openWaitForAttachment(5000)
    try:
        while True: time.sleep(1)
    except KeyboardInterrupt:
        ch.close()


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--hub-port', type=int, default=0); ap.add_argument('--serial', type=int, default=0)
    ap.add_argument('--interval', type=int, default=20, help='ms between reports')
    ap.add_argument('--trigger', type=float, default=0.002, help='min ratio change that fires the handler')
    ap.add_argument('--osc', default='127.0.0.1:9000'); ap.add_argument('--address', default='/phidget/sensor')
    a = ap.parse_args()
    selftest() if a.selftest else run(a)
