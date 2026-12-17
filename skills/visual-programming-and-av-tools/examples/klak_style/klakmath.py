#!/usr/bin/env python3
"""KlakMath-style motion helpers in Python: the small maths that Keijiro Takahashi's Unity package KlakMath
(public domain, the Unlicense) gives Unity sketches, ported from a reading of its 2.1.1 source so the ideas run
without Unity. Our own port; nothing here needs Unity.

- xxhash32(data, seed): XXHash32 of one 32-bit word, used as a stateless random number generator: the same
  (seed, index) always gives the same number, so element i of a particle system can ask for "its" random value
  every frame without storing it.
- Hash(seed): floats in a range, points on a circle/sphere, in a disk/ball, as KlakMath's XXHash struct does.
- cds_step((x, v), target, speed, dt): critically damped spring tween (KlakMath CdsTween): follows a moving
  target smoothly, never overshoots from rest, keeps velocity when the target jumps.
- exp_step(x, target, speed, dt): exponential tween (KlakMath ExpTween): lerp(target, x, exp(-speed*dt)), which
  gives the same result at any frame rate, unlike the common x += (target - x) * k per frame.
- noise1(p, seed): KlakMath's 1D gradient noise (gradients from XXHash, a (1 - x^2)^3 falloff); zero at integers.
- from_to(v1, v2): the quaternion that turns v1 onto v2 (KlakMath Rotation.FromTo).

Usage:
  python3 klakmath.py --selftest [--out klak.png]
"""
import argparse
import math
import sys

import numpy as np

P2, P3, P4, P5 = 2246822519, 3266489917, 668265263, 374761393
M32 = 0xFFFFFFFF


def xxhash32(data, seed):
    """XXHash32 of the 4-byte little-endian word `data` (the short-input path of the XXH32 spec)."""
    h = (seed + P5 + 4) & M32
    h = (h + (data & M32) * P3) & M32
    h = (((h << 17) | (h >> 15)) & M32) * P4 & M32
    h ^= h >> 15
    h = h * P2 & M32
    h ^= h >> 13
    h = h * P3 & M32
    h ^= h >> 16
    return h


class Hash:
    """Stateless random numbers keyed by an index (KlakMath's XXHash struct)."""
    def __init__(self, seed):
        self.seed = seed & M32

    def uint(self, i):
        return xxhash32(i & M32, self.seed)

    def float(self, i, lo=0.0, hi=1.0):
        return self.uint(i) / M32 * (hi - lo) + lo

    def on_circle(self, i):
        a = self.float(i, 0, 2 * math.pi)
        return np.array([math.cos(a), math.sin(a)])

    def in_disk(self, i):                       # sqrt keeps the density even over the area
        return self.on_circle(i) * math.sqrt(self.float(i + 0x10000000))

    def on_sphere(self, i):
        phi = self.float(i, 0, 2 * math.pi)
        z = self.float(i + 0x10000000, -1, 1)
        w = math.sqrt(max(0.0, 1 - z * z))
        return np.array([math.cos(phi) * w, math.sin(phi) * w, z])

    def in_sphere(self, i):                     # cube root keeps the density even over the volume
        return self.on_sphere(i) * self.float(i + 0x20000000) ** (1 / 3)


def cds_step(state, target, speed, dt):
    """One step of the critically damped spring; state is (x, v)."""
    x, v = state
    n1 = v - (x - target) * (speed * speed * dt)
    n2 = 1 + speed * dt
    nv = n1 / (n2 * n2)
    return x + nv * dt, nv


def exp_step(x, target, speed, dt):
    k = math.exp(-speed * dt)
    return target + (x - target) * k           # = lerp(target, x, k)


def naive_step(x, target, k):                    # the per-frame "x += (t - x) * k" that depends on fps
    return x + (target - x) * k


def noise1(p, seed):
    """KlakMath Noise.Float: note that it takes int(p) (towards zero) but frac(p) = p - floor(p)."""
    h = Hash(seed)
    i = (int(p) + 0x10000000) & M32
    x = p - math.floor(p)
    k0 = (1 - x * x) ** 3
    k1 = (1 - (1 - x) ** 2) ** 3
    g0, g1 = h.float(i, -1, 1), h.float(i + 1, -1, 1)
    return (k0 * g0 * x + k1 * g1 * (x - 1)) * 2 * 32 / 27


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return np.array([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz])


def qrot(q, v):
    p = qmul(qmul(q, np.array([*v, 0.0])), q * np.array([-1, -1, -1, 1]))
    return p[:3]


def from_to(v1, v2):
    a = np.cross(v1, v2)
    w = math.sqrt(np.dot(v1, v1) * np.dot(v2, v2)) + np.dot(v1, v2)
    q = np.array([*a, w])
    n = np.linalg.norm(q)
    return q / n if n > 1e-12 else np.array([0.0, 0.0, 0.0, 1.0])


def cds_quat_step(state, target, speed, dt):
    q, v = state
    if np.dot(q, target) < 0:                     # take the shorter way round
        target = -target
    x, nv = cds_step((q, v), target, speed, dt)
    return x / np.linalg.norm(x), nv


def run(fn, x0, target, fps, seconds, *a):
    dt, x, out = 1 / fps, x0, [x0]
    for _ in range(int(round(seconds * fps))):
        x = fn(x, target, *a, dt) if fn is exp_step else fn(x, target, *a)
        out.append(x)
    return out


def chase(fps, seconds=3.0, speed=3.5):
    """A point that follows a target which jumps between corners every 0.75 s (CDS spring)."""
    dt, st, path = 1 / fps, (np.array([0.2, 0.2]), np.zeros(2)), []
    corners = [np.array(c) for c in [(0.8, 0.2), (0.8, 0.8), (0.2, 0.8), (0.2, 0.2)]]
    for f in range(int(round(seconds * fps))):
        tgt = corners[int(f * dt / 0.75) % 4]
        st = cds_step(st, tgt, speed, dt)
        path.append(st[0].copy())
    return np.array(path)


def render(path):
    from PIL import Image, ImageDraw
    W, H, PW = 1040, 260, 260
    img = Image.new('RGB', (W, H), (16, 16, 20))
    d = ImageDraw.Draw(img)

    def box(k):
        x0 = k * PW
        d.rectangle([x0 + 8, 8, x0 + PW - 8, H - 8], outline=(60, 60, 70))
        return x0 + 12, 12, PW - 24, H - 24

    # 1: tween curves at 30 and 240 fps (cds, exp, naive)
    ox, oy, w, h = box(0)
    for fn, col, args in [(exp_step, (90, 200, 255), (5.0,)), (naive_step, (255, 120, 90), (0.15,))]:
        for fps, step in [(30, 1), (240, 8)]:
            ys = run(fn, 0.0, 1.0, fps, 1.0, *args)[::step]
            pts = [(ox + i / 30 * w, oy + h - y * h) for i, y in enumerate(ys)]
            d.line(pts, fill=col if fps == 30 else tuple(c // 2 for c in col), width=2)
    for fps in (30, 240):
        st, pts = (0.0, 0.0), []
        for f in range(fps + 1):
            pts.append((ox + f / fps * w, oy + h - st[0] * h))
            st = cds_step(st, 1.0, 8.0, 1 / fps)
        d.line(pts, fill=(140, 255, 140) if fps == 30 else (70, 130, 70), width=2)
    # 2: 1D gradient noise, three seeds
    ox, oy, w, h = box(1)
    for s, col in [(1, (255, 210, 90)), (2, (200, 120, 255)), (3, (90, 255, 200))]:
        pts = [(ox + i, oy + h / 2 - noise1(i / w * 6, s) * h * 0.45) for i in range(w)]
        d.line(pts, fill=col, width=2)
    # 3: hashed points in a disk (index -> point, no stored state)
    ox, oy, w, h = box(2)
    hs = Hash(7)
    for i in range(1500):
        p = hs.in_disk(i)
        c = int(120 + 135 * hs.float(i + 0x30000000))
        cx, cy = ox + w / 2 + p[0] * w * 0.48, oy + h / 2 + p[1] * h * 0.48
        d.rectangle([cx - 1, cy - 1, cx + 1, cy + 1], fill=(c, c // 2 + 60, 255))
    # 4: spring chasing a jumping target
    ox, oy, w, h = box(3)
    pts = chase(60)
    for j in range(1, len(pts)):
        t = j / len(pts)
        d.line([(ox + pts[j - 1][0] * w, oy + pts[j - 1][1] * h), (ox + pts[j][0] * w, oy + pts[j][1] * h)],
               fill=(int(80 + 175 * t), int(200 - 80 * t), 255), width=2)
    img.save(path)
    return img


def selftest(out):
    res = []

    def ok(name, cond, info=''):
        res.append(bool(cond))
        print(('PASS ' if cond else 'FAIL ') + name + (f' ({info})' if info else ''))

    # 1 hash matches XXH32 of the 4-byte word (vectors computed with the xxhash package 4.1.0)
    vec = {(7, 0): 3867920632, (0xcafe, 12345): 3932015269}
    good = all(xxhash32(d, s) == v for (d, s), v in vec.items())
    try:
        import xxhash
        good = good and all(xxhash32(d, s) == xxhash.xxh32_intdigest(d.to_bytes(4, 'little'), s)
                            for d in range(0, 2 ** 32, 2 ** 32 // 997) for s in (0, 1, 0xDEADBEEF))
        how = 'checked against the xxhash package on 2991 inputs'
    except ImportError:
        how = 'stored vectors only (xxhash package not installed)'
    ok('xxhash32 equals XXH32 of the 4-byte little-endian word', good, how)
    # 2 stateless: same index, same number; floats spread evenly
    h = Hash(42)
    fs = np.array([h.float(i) for i in range(20000)])
    hist = np.histogram(fs, bins=10, range=(0, 1))[0]
    ok('Hash.float is stateless and even (10 bins of 20000)', h.float(123) == Hash(42).float(123)
       and fs.min() >= 0 and fs.max() <= 1 and hist.min() > 1850 and hist.max() < 2150,
       f'bins {hist.min()}..{hist.max()}')
    # 3 disk/sphere sampling: the sqrt and cube root keep the density even
    rd = np.array([np.linalg.norm(h.in_disk(i)) for i in range(20000)])
    rs = np.array([np.linalg.norm(h.in_sphere(i)) for i in range(20000)])
    on = np.array([np.linalg.norm(h.on_sphere(i)) for i in range(2000)])
    fd, fsph = (rd < 0.5).mean(), (rs < 0.5).mean()
    ok('in_disk has 1/4 of points inside r 0.5, in_sphere 1/8, on_sphere unit length',
       abs(fd - 0.25) < 0.01 and abs(fsph - 0.125) < 0.01 and np.abs(on - 1).max() < 1e-9,
       f'{fd:.3f}, {fsph:.3f}')
    # 4 exp tween is frame-rate independent; the naive lerp is not
    e30, e240 = run(exp_step, 0.0, 1.0, 30, 0.2, 5.0)[-1], run(exp_step, 0.0, 1.0, 240, 0.2, 5.0)[-1]
    n30, n240 = run(naive_step, 0.0, 1.0, 30, 0.2, 0.15)[-1], run(naive_step, 0.0, 1.0, 240, 0.2, 0.15)[-1]
    ok('exp tween after 0.2 s is the same at 30 and 240 fps; per-frame lerp(0.15) is not',
       abs(e30 - e240) < 1e-12 and abs(e30 - (1 - math.exp(-1))) < 1e-12 and abs(n30 - n240) > 0.05,
       f'exp {e30:.6f} / {e240:.6f}, naive {n30:.4f} / {n240:.4f}')
    # 5 CDS from rest: no overshoot, close to the analytic spring, converges with smaller steps
    def cds_at(fps, t=0.5, w=8.0):
        st = (0.0, 0.0)
        for _ in range(int(round(t * fps))):
            st = cds_step(st, 1.0, w, 1 / fps)
        return st
    exact = 1 - (1 + 8 * 0.5) * math.exp(-8 * 0.5)
    errs = [abs(cds_at(f)[0] - exact) for f in (30, 120, 480)]
    st, peak = (0.0, 0.0), 0.0
    for _ in range(600):
        st = cds_step(st, 1.0, 8.0, 1 / 60)
        peak = max(peak, st[0])
    ok('CDS from rest never overshoots and approaches x(t) = 1 - (1 + wt) e^-wt as dt shrinks',
       peak <= 1.0 + 1e-12 and errs[0] > errs[1] > errs[2] and errs[2] < 2e-3,
       'error at t 0.5: ' + ', '.join(f'{e:.4f}' for e in errs) + f' (30/120/480 fps), peak {peak:.6f}')
    # 6 CDS keeps velocity across a target jump (no hard corner), exp does not
    st = (0.0, 0.0)
    for _ in range(20):
        st = cds_step(st, 1.0, 6.0, 1 / 60)
    v_before = st[1]
    st2 = cds_step(st, -1.0, 6.0, 1 / 60)
    x = 0.0
    for _ in range(20):
        x_prev, x = x, exp_step(x, 1.0, 6.0, 1 / 60)
    xe = exp_step(x, -1.0, 6.0, 1 / 60)
    ok('when the target jumps backwards the spring still moves forward for a frame, exp reverses at once',
       v_before > 0 and st2[0] > st[0] and xe < x, f'spring v {v_before:.3f} -> {st2[1]:.3f}')
    # 7 noise: zero at integers, bounded, smooth, seeded
    xs = np.linspace(0, 50, 50001)
    ns = np.array([noise1(p, 3) for p in xs])
    ints = max(abs(noise1(float(k), 3)) for k in range(50))
    jump = np.abs(np.diff(ns)).max()
    ok('noise1 is 0 at integers, inside [-1, 1], continuous, and seeds differ',
       ints < 1e-12 and np.abs(ns).max() <= 1 and jump < 0.01 and noise1(2.5, 3) != noise1(2.5, 4),
       f'max |n| {np.abs(ns).max():.3f}, max step {jump:.4f}')
    # 8 the published code truncates int(p) but floors frac(p): (-1, 0) repeats (0, 1)
    ok('for negative input the cell from (0, 1) repeats: noise1(-0.3) == noise1(0.7)',
       abs(noise1(-0.3, 5) - noise1(0.7, 5)) < 1e-12 and abs(noise1(-1.3, 5) - noise1(0.7, 5)) > 1e-6,
       f'{noise1(-0.3, 5):.4f} vs {noise1(0.7, 5):.4f}')
    # 9 from_to turns v1 onto v2; quaternion CDS takes the short way
    rng = np.random.default_rng(1)
    worst = 0.0
    for _ in range(200):
        a, b = rng.normal(size=3), rng.normal(size=3)
        r = qrot(from_to(a, b), a)
        worst = max(worst, np.linalg.norm(r / np.linalg.norm(r) - b / np.linalg.norm(b)))
    q0, tgt = np.array([0.0, 0.0, 0.0, 1.0]), -from_to(np.array([1.0, 0, 0]), np.array([0, 1.0, 0]))
    st = (q0, np.zeros(4))
    for _ in range(240):
        st = cds_quat_step(st, tgt, 8.0, 1 / 60)
    ang = 2 * math.acos(min(1.0, abs(float(np.dot(st[0], tgt)))))
    ok('from_to maps v1 onto v2 (200 random pairs); quaternion spring reaches a -q target',
       worst < 1e-9 and ang < 1e-3, f'worst {worst:.1e}, final angle {ang:.1e} rad')
    # 10 render is deterministic and not blank
    a = np.asarray(render(out)).astype(float)
    b = np.asarray(render(out + '.again.png')).astype(float)
    import os
    os.remove(out + '.again.png')
    ok('render repeats exactly and is not blank', (a == b).all() and a.std() > 10, f'stddev {a.std():.1f}')
    print(f'{sum(res)}/{len(res)} checks passed')
    return all(res)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--out', default='klak_math.png')
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest(a.out) else 1)
    render(a.out)
    print(a.out)
