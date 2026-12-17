#!/usr/bin/env python3
"""Spout-style frame sharing between two processes on one machine, in the CPU "memory share" mode, using POSIX
shared memory from Python's standard library. Written from Spout2's README and a reading of its sender/receiver
source (BSD-2-Clause) for behaviour only; this is our own code and our own memory layout, not compatible with Spout.

What it follows (Spout's behaviour):
- a sender registers a name in a shared list of sender names; a name already taken gets _1, _2 ... appended;
  releasing the sender removes the name;
- each sender publishes its info (width, height, format, a share "handle", a frame counter, flags);
- a receiver either asks for one sender by name or follows the "active" sender;
- when the sender's handle or name changes (a resize makes a new buffer), the receiver drops its connection,
  reconnects and raises an "updated" flag; it returns no frame until the application has read that flag (and
  re-sized its own image), as in Spout's IsUpdated();
- frame counting: the sender bumps a counter per frame; the receiver reports whether the frame is new and how
  many it skipped;
- an access lock (Spout uses a named mutex; here a file lock) keeps a receiver from reading a half-written frame;
- when the sender closes, the receiver releases itself and, if it asked for that name, waits for it to come back.

Usage:
  python3 memshare.py --selftest [--out strip.png]          # sender runs in a child process
  python3 memshare.py --child NS NAME W H                    # (used by the self-test) a sender driven over stdin
"""
import argparse
import fcntl
import os
import struct
import subprocess
import sys
import time
from multiprocessing import shared_memory

import numpy as np

SLOTS, NAMELEN = 16, 64                          # our limits: 16 senders, names up to 63 bytes
INFO = struct.Struct('<4sIIIIII64s')             # magic, width, height, format, handle, frame, flags, description
CPU_FLAG = 1 << 31                               # like Spout's partner-id top bit: shared through system memory


def _shm(name, size=0, create=False):
    try:
        return shared_memory.SharedMemory(name=name, create=create, size=size, track=False)
    except FileNotFoundError:
        return None


class Lock:                                      # stands in for Spout's named access mutex
    def __init__(self, path):
        self.f = open(path, 'a+')

    def __enter__(self):
        fcntl.flock(self.f, fcntl.LOCK_EX)

    def __exit__(self, *a):
        fcntl.flock(self.f, fcntl.LOCK_UN)


class Names:
    """The shared list of sender names, plus the active sender (slot 0)."""
    def __init__(self, ns):
        self.ns, self.lock = ns, Lock(f'/tmp/{ns}_names.lock')
        with self.lock:
            self.m = _shm(f'{ns}_names') or _shm(f'{ns}_names', (SLOTS + 1) * NAMELEN, create=True)

    def _get(self, i):
        raw = bytes(self.m.buf[i * NAMELEN:(i + 1) * NAMELEN])
        return raw.split(b'\0', 1)[0].decode()

    def _put(self, i, s):
        b = s.encode()[:NAMELEN - 1].ljust(NAMELEN, b'\0')
        self.m.buf[i * NAMELEN:(i + 1) * NAMELEN] = b

    def list(self):
        return [n for n in (self._get(i) for i in range(1, SLOTS + 1)) if n]

    def register(self, wanted):
        with self.lock:
            taken = self.list()
            name, k = wanted, 0
            while name in taken:
                k += 1
                name = f'{wanted}_{k}'
            free = next((i for i in range(1, SLOTS + 1) if not self._get(i)), None)
            if free is None:
                raise RuntimeError('sender list is full')
            self._put(free, name)
            if not self._get(0):
                self._put(0, name)       # the first sender becomes active
            return name

    def release(self, name):
        with self.lock:
            for i in range(1, SLOTS + 1):
                if self._get(i) == name:
                    self._put(i, '')
            if self._get(0) == name:
                rest = self.list()
                self._put(0, rest[0] if rest else '')

    def active(self):
        return self._get(0)

    def set_active(self, name):
        with self.lock:
            self._put(0, name)

    def close(self, unlink=False):
        self.m.close()
        if unlink:
            s = _shm(f'{self.ns}_names')
            if s:
                s.close(); s.unlink()


class Sender:
    def __init__(self, ns, name, w, h, desc='memshare demo'):
        self.ns, self.names = ns, Names(ns)
        self.name = self.names.register(name)
        self.lock = Lock(f'/tmp/{ns}_{self.name}.lock')
        self.info = _shm(f'{ns}_{self.name}_info', INFO.size, create=True)
        self.handle, self.frame, self.buf, self.desc = 0, 0, None, desc
        self._alloc(w, h)

    def _alloc(self, w, h):
        with self.lock:
            if self.buf is not None:
                self.buf.close(); self.buf.unlink()
            self.handle += 1
            self.w, self.h = w, h
            self.buf = _shm(f'{self.ns}_{self.name}_buf{self.handle}', w * h * 4, create=True)
            self._write_info()

    def _write_info(self):
        INFO.pack_into(self.info.buf, 0, b'CCSF', self.w, self.h, 0, self.handle, self.frame, CPU_FLAG,
                       self.desc.encode()[:63])

    def resize(self, w, h):
        self._alloc(w, h)

    def send(self, rgba):
        assert rgba.shape == (self.h, self.w, 4) and rgba.dtype == np.uint8
        with self.lock:                          # nobody reads while we write
            np.ndarray(rgba.shape, np.uint8, self.buf.buf)[:] = rgba
            self.frame += 1
            self._write_info()

    def close(self):
        self.names.release(self.name)
        with self.lock:
            for m in (self.buf, self.info):
                m.close(); m.unlink()
        self.names.close()


class Receiver:
    def __init__(self, ns, name=''):
        self.ns, self.wanted, self.names = ns, name, Names(ns)
        self.connected, self.updated, self.last = None, False, 0
        self.info = self.buf = None
        self.w = self.h = self.handle = 0

    def is_updated(self):                        # reading the flag resets it, as in Spout
        u, self.updated = self.updated, False
        return u

    def _release(self):
        for m in (self.info, self.buf):
            if m is not None:
                m.close()
        self.info = self.buf = None
        self.connected = None

    def _read_info(self, name):
        m = _shm(f'{self.ns}_{name}_info')
        if m is None:
            return None, None
        return m, INFO.unpack_from(m.buf, 0)

    def receive(self):
        """Returns (status, image, missed): status is 'none', 'updated', 'old' or 'new'."""
        name = self.wanted or self.names.active()
        if not name or name not in self.names.list():
            self._release()
            return 'none', None, 0
        if self.connected != name:
            self._release()
        if self.info is None:
            self.info, inf = self._read_info(name)
            if self.info is None:
                return 'none', None, 0
            self.connected, self.handle = name, -1
        lock = Lock(f'/tmp/{self.ns}_{name}.lock')
        with lock:
            try:
                magic, w, h, fmt, handle, frame, flags, desc = INFO.unpack_from(self.info.buf, 0)
            except (ValueError, TypeError):
                self._release()
                return 'none', None, 0
            if handle != self.handle:            # new buffer (first connect or the sender resized)
                if self.buf is not None:
                    self.buf.close()
                self.buf = _shm(f'{self.ns}_{name}_buf{handle}')
                if self.buf is None:
                    self._release()
                    return 'none', None, 0
                self.w, self.h, self.handle, self.updated = w, h, handle, True
                self.last = max(0, frame - 1)    # the frame already in the buffer reads as new once
                return 'updated', None, 0
            if self.updated:                     # the application hasn't read the flag yet
                return 'updated', None, 0
            img = np.ndarray((h, w, 4), np.uint8, self.buf.buf).copy()
        missed = max(0, frame - self.last - 1)
        status = 'new' if frame != self.last else 'old'
        self.last = frame
        return status, img, (missed if status == 'new' else 0)


# ---- test pattern ----------------------------------------------------------------------------
def pattern(k, w, h):
    """Frame k: rotating bands; the frame number is in every pixel's alpha so a torn frame is visible."""
    y, x = np.mgrid[0:h, 0:w]
    a = k * 0.25
    u = ((x - w / 2) * np.cos(a) + (y - h / 2) * np.sin(a)) / max(w, h)
    band = (np.floor(u * 8) % 2).astype(float)
    hue = (k * 37 % 360) / 60
    col = np.clip([abs(hue - 3) - 1, 2 - abs(hue - 2), 2 - abs(hue - 4)], 0, 1)
    rgb = (0.12 + 0.88 * band[..., None] * col) * 255
    return np.concatenate([rgb.astype(np.uint8), np.full((h, w, 1), k % 256, np.uint8)], -1)


# ---- child sender driven over stdin ----------------------------------------------------------
def child(ns, name, w, h):
    s = Sender(ns, name, w, h)
    print('name', s.name, flush=True)
    for line in sys.stdin:
        cmd = line.split()
        if not cmd:
            continue
        if cmd[0] == 'frame':
            s.send(pattern(int(cmd[1]), s.w, s.h))
        elif cmd[0] == 'burst':                  # write frames start..start+n-1 as fast as possible
            start, n = int(cmd[1]), int(cmd[2])
            for k in range(start, start + n):
                s.send(pattern(k, s.w, s.h))
        elif cmd[0] == 'resize':
            s.resize(int(cmd[1]), int(cmd[2]))
        elif cmd[0] == 'quit':
            break
        print('ok', s.frame, flush=True)
    s.close()
    print('closed', flush=True)


class Child:
    def __init__(self, ns, name, w, h):
        self.p = subprocess.Popen([sys.executable, os.path.abspath(__file__), '--child', ns, name, str(w), str(h)],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.name = self.p.stdout.readline().split()[1]

    def cmd(self, s, wait=True):
        self.p.stdin.write(s + '\n'); self.p.stdin.flush()
        return self.p.stdout.readline().strip() if wait else None

    def wait(self):
        return self.p.stdout.readline().strip()

    def quit(self):
        self.p.stdin.write('quit\n'); self.p.stdin.flush()
        out = self.p.stdout.readline().strip()
        self.p.wait(10)
        return out


def ready(r):
    st, img, m = r.receive()
    if st == 'updated':
        r.is_updated()
        st, img, m = r.receive()
    return st, img, m


def strip(ns):
    a = Child(ns, 'strip', 240, 135)
    r = Receiver(ns, 'strip')
    frames = []
    for k in (3, 9, 17, 26):
        a.cmd(f'frame {k}')
        st, img, _ = ready(r)
        frames.append(img)
    a.quit()
    r._release(); r.names.close()
    return frames


def cleanup(ns):
    for f in os.listdir('/dev/shm'):
        if f.startswith(ns):
            try:
                os.unlink('/dev/shm/' + f)
            except OSError:
                pass
    for f in os.listdir('/tmp'):
        if f.startswith(ns) and f.endswith('.lock'):
            os.unlink('/tmp/' + f)


def selftest():
    res = []

    def ok(name, cond, info=''):
        res.append((bool(cond), name, info))

    ns = f'ccsms{os.getpid()}'
    try:
        a, b = Child(ns, 'stage', 320, 180), Child(ns, 'stage', 64, 64)
        names = Names(ns)
        lst = names.list()
        ok('a second sender named "stage" becomes "stage_1"; the first one is active', (a.name, b.name) == ('stage', 'stage_1')
           and lst == ['stage', 'stage_1'] and names.active() == 'stage', f'{lst}, active {names.active()}')

        r = Receiver(ns, 'stage')
        st0, _, _ = r.receive()
        a.cmd('frame 5')
        st1, img, _ = ready(r)
        exp = pattern(5, 320, 180)
        ok('receiver connects (updated first), then gets frame 5 from the other process pixel for pixel',
           st0 == 'updated' and st1 == 'new' and np.array_equal(img, exp), f'{st0}, {st1}')

        st2, _, _ = r.receive()
        a.cmd('frame 6'); a.cmd('frame 7'); a.cmd('frame 8')
        st3, img3, missed = r.receive()
        ok('no new frame reads as old; after 3 sends the receiver gets the last one and counts 2 missed',
           st2 == 'old' and st3 == 'new' and missed == 2 and np.array_equal(img3, pattern(8, 320, 180)), f'{st2}, {st3}, missed {missed}')

        a.cmd('resize 160 90'); a.cmd('frame 9')
        s4, im4, _ = r.receive()
        s5, im5, _ = r.receive()
        upd = r.is_updated()
        s6, im6, _ = r.receive()
        ok('after the sender resizes, the receiver returns no frame until is_updated() is read, then 160x90',
           s4 == 'updated' and im4 is None and s5 == 'updated' and upd and s6 == 'new' and im6.shape == (90, 160, 4)
           and np.array_equal(im6, pattern(9, 160, 90)), f'{s4}, {s5}, {upd}, {s6} {None if im6 is None else im6.shape}')

        ra = Receiver(ns)                        # no name: follows the active sender
        b.cmd('frame 42')
        names.set_active('stage_1')
        st, img, _ = ready(ra)
        ok('a receiver with no name follows the active sender (switched to stage_1, 64x64)',
           st == 'new' and img.shape == (64, 64, 4) and img[0, 0, 3] == 42, f'{st}, {None if img is None else img.shape}')

        b.quit()
        s7, _, _ = ra.receive()
        lst2 = names.list()
        ok('when stage_1 closes its name leaves the list, "stage" becomes active and the unnamed receiver moves to it',
           s7 == 'updated' and ra.connected == 'stage' and lst2 == ['stage'] and names.active() == 'stage',
           f'{s7}, now on {ra.connected}, {lst2}')

        a.quit()
        s8, _, _ = r.receive()
        a2 = Child(ns, 'stage', 100, 50)
        a2.cmd('frame 77')
        s9, im9, _ = ready(r)
        ok('a receiver asking for "stage" waits through the close and picks up the new "stage" (100x50)',
           s8 == 'none' and s9 == 'new' and im9.shape == (50, 100, 4) and im9[0, 0, 3] == 77, f'{s8}, {s9}')

        a2.cmd('burst 0 400', wait=False)        # write 400 frames as fast as possible while we read
        reads, torn, seen = 0, 0, set()
        t0 = time.time()
        while time.time() - t0 < 20:
            st, img, _ = r.receive()
            if st == 'new':
                reads += 1
                al = img[..., 3]
                torn += int(al.min() != al.max())
                seen.add(int(al[0, 0]))
            if r.last >= 401:                    # 1 frame before the burst + 400
                break
        done = a2.wait()
        ok('400 frames written while reading: every frame received is whole (one frame id in all pixels)',
           reads > 0 and torn == 0 and done.startswith('ok'), f'{reads} frames read, {torn} torn')
        a2.quit()
        r._release(); ra._release()

        s1, s2 = strip(ns), strip(ns)
        ok('the gallery strip (frames 3, 9, 17, 26 sent across processes) repeats exactly and is not blank',
           all(np.array_equal(x, y) for x, y in zip(s1, s2)) and all(int(f[..., :3].std()) > 10 for f in s1))
        left = [f for f in os.listdir('/dev/shm') if f.startswith(ns) and 'names' not in f]
        ok('every closed sender removed its shared memory', not left, str(left))
        names.close()
    finally:
        cleanup(ns)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--out')
    ap.add_argument('--child', nargs=4, metavar=('NS', 'NAME', 'W', 'H'))
    a = ap.parse_args()
    if a.child:
        ns, name, w, h = a.child
        child(ns, name, int(w), int(h))
        return
    bad = 0
    if a.selftest:
        for good, name, info in selftest():
            print(f"{'PASS' if good else 'FAIL'} {name}" + (f' ({info})' if info else ''))
            bad += not good
        print('all checks passed' if not bad else f'{bad} check(s) failed')
    if a.out:
        from PIL import Image
        ns = f'ccsout{os.getpid()}'
        try:
            frames = strip(ns)
        finally:
            cleanup(ns)
        gap = np.full((135, 4, 3), 30, np.uint8)
        parts = []
        for f in frames:
            parts += [f[..., :3], gap]
        Image.fromarray(np.concatenate(parts[:-1], 1)).save(a.out)
        print('wrote', a.out)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
