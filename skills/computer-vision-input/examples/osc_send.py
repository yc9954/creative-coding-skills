#!/usr/bin/env python3
"""Send tracking data as OSC over UDP to TouchDesigner (OSC In CHOP/DAT), Max, Pd, SuperCollider, Processing...
Dependency-free OSC 1.0 encoder (int32 'i', float32 'f', string 's'); `pip install python-osc` is the
usual library if you prefer.

Usage:  osc_send.py --selftest                 # encode -> UDP loopback -> decode, exit 1 on mismatch
        osc_send.py --host 127.0.0.1 --port 7000 track.csv   # replay track.csv (from track_blobs.py) at 30 fps
Messages: /blob/xy <x 0..1> <y 0..1>  (normalised: resolution-independent for the receiver)
          /blob/present <0|1>   /motion <0..1>
"""
import argparse, csv, socket, struct, sys, time


def _pad(b):
    return b + b"\0" * (4 - len(b) % 4)                     # OSC strings: NUL-terminated, 4-byte aligned


def osc_message(address, *args):
    tags, payload = ",", b""
    for v in args:
        if isinstance(v, bool) or isinstance(v, int):
            tags += "i"; payload += struct.pack(">i", int(v))
        elif isinstance(v, float):
            tags += "f"; payload += struct.pack(">f", v)
        else:
            tags += "s"; payload += _pad(str(v).encode())
    return _pad(address.encode()) + _pad(tags.encode()) + payload


def osc_parse(data):
    def rstr(i):
        j = data.index(b"\0", i); s = data[i:j].decode(); return s, (j + 4) & ~3
    addr, i = rstr(0); tags, i = rstr(i); args = []
    for t in tags[1:]:
        if t == "i":
            args.append(struct.unpack(">i", data[i:i + 4])[0]); i += 4
        elif t == "f":
            args.append(struct.unpack(">f", data[i:i + 4])[0]); i += 4
        elif t == "s":
            s, i = rstr(i); args.append(s)
    return addr, args


def selftest():
    rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); rx.bind(("127.0.0.1", 0)); rx.settimeout(2)
    tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sent = [("/blob/xy", 0.25, 0.75), ("/blob/present", 1), ("/label", "visitor"), ("/motion", 0.0125)]
    for m in sent:
        tx.sendto(osc_message(*m), rx.getsockname())
    ok = True
    for m in sent:
        addr, args = osc_parse(rx.recv(1024))
        same = addr == m[0] and all(abs(a - b) < 1e-6 if isinstance(b, float) else a == b for a, b in zip(args, m[1:]))
        print(f"{'OK  ' if same else 'FAIL'} {addr} {args}"); ok &= same
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", nargs="?"); ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=7000); ap.add_argument("--size", default="640x360")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    W, H = map(float, a.size.split("x")); tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    for r in csv.DictReader(open(a.csv)):
        present = int(r["found"])
        tx.sendto(osc_message("/blob/present", present), (a.host, a.port))
        if present:
            tx.sendto(osc_message("/blob/xy", float(r["xs"]) / W, float(r["ys"]) / H), (a.host, a.port))
        tx.sendto(osc_message("/motion", float(r["motion"])), (a.host, a.port))
        time.sleep(1 / 30)


if __name__ == "__main__":
    main()
