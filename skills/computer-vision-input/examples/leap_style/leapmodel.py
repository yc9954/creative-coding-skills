"""Leap Motion / Ultraleap style hand data, in plain Python (no controller, no SDK).

What the docs say (Ultraleap LeapC reference: LEAP_HAND, LEAP_DIGIT, LEAP_BONE, the LeapC Guide; Leap
Motion developer guide, Coordinate Systems):
  - a hand has id (kept across frames, a new id after tracking is lost and found again), type (left/right),
    visible_time in microseconds, pinch_distance (index finger to thumb), grab_angle (average angle of the
    fingers to the palm), pinch_strength 0..1 (thumb and ANY other finger), grab_strength 0..1 (the four
    fingers, not the thumb, curled toward the palm), a palm, digits[5] thumb..pinky and an arm bone.
  - a digit has finger_id, bones[4] = metacarpal, proximal, intermediate, distal, and is_extended; the
    thumb's metacarpal has zero length and width and both joints at the same point.
  - a bone has prev_joint (toward the body), next_joint (away from it), width in mm and a rotation.
  - positions are millimetres from the top centre of the device, right-handed, +y up, +z toward the user.
    The InteractionBox normalizes into 0..1 from its bottom-left-back corner (clamped or not), and a 2D
    app maps appX = nx * W, appY = (1 - ny) * H. For a left-handed engine flip z.
  - LeapC gives frames through a message pump (LeapPollConnection); this model only builds the frames.

Our reading (the docs give the meaning, not the formula, so these are ours):
  - pinch_strength from the smallest thumb-tip to fingertip distance, 1 at 10 mm or less, 0 at 70 mm or more;
    grab_angle as the mean summed joint flexion of the four fingers (0..pi), grab_strength = grab_angle / pi;
    is_extended when a finger's summed flexion is under 40 degrees; bone lengths and the curl pose of the
    synthetic hand; the pinch start/end hysteresis (0.8 / 0.6) is an app-side choice, not the SDK's;
    the fixed InteractionBox size here (the real one depends on the field of view and height setting and can
    change every frame, so the guide suggests reusing one box).

  python3 leapmodel.py --selftest [--out leap_hand_model.png]
"""
import argparse, math, sys

BONES = ('metacarpal', 'proximal', 'intermediate', 'distal')
FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky')
LENGTHS = {'thumb': (0, 46, 32, 25), 'index': (68, 39, 23, 18), 'middle': (64, 44, 27, 19),
           'ring': (58, 41, 26, 19), 'pinky': (53, 33, 19, 17)}
WIDTHS = {'thumb': 19, 'index': 18, 'middle': 17.5, 'ring': 16.5, 'pinky': 15}


def add(a, b): return tuple(x + y for x, y in zip(a, b))
def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def mul(a, s): return tuple(x * s for x in a)
def dot(a, b): return sum(x * y for x, y in zip(a, b))
def norm(a): return math.sqrt(dot(a, a))
def unit(a): n = norm(a); return mul(a, 1 / n) if n else (0.0, 0.0, 0.0)
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def lerp(a, b, t): return add(mul(a, 1 - t), mul(b, t))
def angle(a, b): return math.acos(max(-1.0, min(1.0, dot(unit(a), unit(b))))) if norm(a) and norm(b) else 0.0


class Bone:
    def __init__(self, prev_joint, next_joint, width):
        self.prev_joint, self.next_joint, self.width = prev_joint, next_joint, width

    @property
    def length(self): return norm(sub(self.next_joint, self.prev_joint))


class Digit:
    def __init__(self, finger_id, bones):
        self.finger_id, self.bones = finger_id, bones
        for n, b in zip(BONES, bones): setattr(self, n, b)

    def flexion(self):
        ds = [sub(b.next_joint, b.prev_joint) for b in self.bones if b.length > 0]
        return sum(angle(a, b) for a, b in zip(ds, ds[1:]))

    @property
    def is_extended(self): return self.flexion() < math.radians(40)

    @property
    def tip(self): return self.distal.next_joint


def make_hand(kind='right', palm=(0.0, 200.0, 0.0), curl=0.0, pinch=0.0, pinch_finger=1):
    """Synthetic hand over the device, palm down, fingers toward the screen (-z). curl 0..1 bends the four
    fingers (each joint up to 80 degrees); pinch 0..1 moves the thumb onto the tip of digits[pinch_finger]."""
    side = 1 if kind == 'right' else -1                     # thumb on -x for a right hand
    digits = []
    xs = {'index': -24, 'middle': -4, 'ring': 15, 'pinky': 32}
    for fid, name in enumerate(FINGERS[1:], start=1):
        start = add(palm, (side * xs[name], 0.0, 45.0))
        d, joints, bend = (0.0, 0.0, -1.0), [start], 0.0
        for k, L in enumerate(LENGTHS[name]):
            if k: bend += math.radians(80) * curl                # flex at the 3 joints after the metacarpal
            dk = (0.0, -math.sin(bend), -math.cos(bend))
            joints.append(add(joints[-1], mul(dk, L)))
        digits.append(Digit(fid, [Bone(joints[i], joints[i + 1], WIDTHS[name]) for i in range(4)]))
    base = add(palm, (side * -38.0, -8.0, 30.0))
    open_dir = unit((side * -0.55, -0.15, -0.82))
    j, o = [base, base], [base]
    for L in LENGTHS['thumb'][1:]: o.append(add(o[-1], mul(open_dir, L)))
    target = digits[pinch_finger - 1].tip
    arc = [lerp(base, target, t) for t in (0.45, 0.78, 1.0)]
    arc = [add(p, (0.0, -14.0 * math.sin(math.pi * t), 0.0)) for p, t in zip(arc, (0.45, 0.78, 1.0))]
    for k in range(3): j.append(lerp(o[k + 1], arc[k], pinch))
    thumb = Digit(0, [Bone(j[0], j[1], 0.0)] + [Bone(j[i], j[i + 1], WIDTHS['thumb']) for i in range(1, 4)])
    return Hand(kind, palm, [thumb] + digits)


class Hand:
    def __init__(self, kind, palm, digits):
        self.type, self.palm, self.digits = kind, palm, digits
        for n, d in zip(FINGERS, digits): setattr(self, n, d)
        self.id, self.visible_time = None, 0

    @property
    def pinch_distance(self): return norm(sub(self.thumb.tip, self.index.tip))

    @property
    def pinch_strength(self):
        d = min(norm(sub(self.thumb.tip, f.tip)) for f in self.digits[1:])
        return max(0.0, min(1.0, (70.0 - d) / 60.0))

    @property
    def grab_angle(self): return min(math.pi, sum(f.flexion() for f in self.digits[1:]) / 4)

    @property
    def grab_strength(self): return self.grab_angle / math.pi


class Tracker:
    """Keeps a hand id while it stays visible, gives a new one after a gap; visible_time in microseconds."""
    def __init__(self): self.next_id, self.cur, self.since = 1, None, None

    def frame(self, t_us, hand):
        if hand is None: self.cur = None; return None
        if self.cur is None: self.cur, self.since = self.next_id, t_us; self.next_id += 1
        hand.id, hand.visible_time = self.cur, t_us - self.since
        return hand


class InteractionBox:
    def __init__(self, center=(0.0, 200.0, 0.0), size=(235.0, 235.0, 147.0)):
        self.center, self.size = center, size

    def normalize_point(self, p, clamp=True):
        n = tuple((p[i] - (self.center[i] - self.size[i] / 2)) / self.size[i] for i in range(3))
        return tuple(min(1.0, max(0.0, v)) for v in n) if clamp else n


def to_app2d(n, w=800, h=600): return (n[0] * w, (1 - n[1]) * h)
def to_left_handed(p): return (p[0], p[1], -p[2])


class PinchEvents:
    def __init__(self, on=0.8, off=0.6): self.on, self.off, self.down, self.events = on, off, False, []

    def update(self, t, s):
        if not self.down and s > self.on: self.down = True; self.events.append((t, 'start'))
        elif self.down and s < self.off: self.down = False; self.events.append((t, 'end'))


def pinch_signal(n=400):
    """Pinch closes, wobbles near the threshold, opens: a deterministic test signal."""
    out = []
    for k in range(n):
        u = k / n
        base = 0.0 if u < 0.2 else (u - 0.2) / 0.15 if u < 0.35 else 1.0 if u < 0.6 else 1 - (u - 0.6) / 0.15 if u < 0.75 else 0.0
        out.append(min(1.0, max(0.0, base * 0.88 + 0.07 * math.sin(k * 1.9) + 0.03 * math.sin(k * 5.3))))
    return out


def selftest():
    res = []
    def ck(name, ok): res.append(ok); print(('PASS ' if ok else 'FAIL ') + name)

    op, fist = make_hand(), make_hand(curl=1.0)
    ck('open hand: pinch %.2f grab %.2f, all 5 digits extended' % (op.pinch_strength, op.grab_strength),
       op.pinch_strength == 0 and op.grab_strength < 0.05 and all(d.is_extended for d in op.digits))
    ck('fist: grab_strength %.2f, no finger extended' % fist.grab_strength,
       fist.grab_strength > 0.9 and not any(d.is_extended for d in fist.digits[1:]))
    seq = [make_hand(pinch=p) for p in (0, 0.25, 0.5, 0.75, 1.0)]
    ds, ss = [h.pinch_distance for h in seq], [h.pinch_strength for h in seq]
    ck('pinch: distance falls %s mm, strength rises to 1' % [round(d) for d in ds],
       all(a > b for a, b in zip(ds, ds[1:])) and all(a <= b for a, b in zip(ss, ss[1:])) and ss[-1] == 1.0 and ss[0] == 0.0)
    t = op.thumb.metacarpal
    ck('thumb metacarpal: zero length and width, joints equal; other metacarpals > 0',
       t.length == 0 and t.width == 0 and t.prev_joint == t.next_joint and all(d.metacarpal.length > 0 for d in op.digits[1:]))
    ck('each bone starts where the previous one ends (all digits, open and fist)', all(
       a.next_joint == b.prev_joint for h in (op, fist) for d in h.digits for a, b in zip(d.bones, d.bones[1:])))
    ck('digits[] are thumb..pinky with finger_id 0..4', [d.finger_id for d in op.digits] == [0, 1, 2, 3, 4]
       and op.digits[0] is op.thumb and op.digits[4] is op.pinky)
    mid = make_hand(pinch=1.0, pinch_finger=2)
    ck('thumb on the middle fingertip: pinch_strength %.2f but index pinch_distance %.0f mm'
       % (mid.pinch_strength, mid.pinch_distance), mid.pinch_strength == 1.0 and mid.pinch_distance > 15)
    tr, ids, vts = Tracker(), [], []
    for k in range(30):
        h = tr.frame(k * 16667, None if 10 <= k < 14 else make_hand())
        if h: ids.append(h.id); vts.append(h.visible_time)
    ck('id kept while visible, new id after a gap, visible_time restarts (us)', ids[:10] == [1] * 10 and
       ids[10:] == [2] * 16 and vts[9] == 9 * 16667 and vts[10] == 0)
    box = InteractionBox()
    lo = sub(box.center, mul(box.size, 0.5)); hi = add(box.center, mul(box.size, 0.5))
    out = add(hi, (50, 50, 50))
    ck('normalize_point: corners 0 and 1, clamped inside, unclamped past 1',
       box.normalize_point(lo) == (0, 0, 0) and box.normalize_point(hi) == (1, 1, 1)
       and box.normalize_point(out) == (1, 1, 1) and all(v > 1 for v in box.normalize_point(out, clamp=False)))
    c2 = to_app2d(box.normalize_point(box.center)); up = to_app2d(box.normalize_point(add(box.center, (0, 50, 0))))
    ck('2D app map: box centre -> (400, 300), hand up -> smaller appY', c2 == (400.0, 300.0) and up[1] < c2[1])
    ck('right-handed axes (x cross y = +z toward the user); left-handed engine flips z',
       cross((1, 0, 0), (0, 1, 0)) == (0, 0, 1) and to_left_handed((1, 2, 3)) == (1, 2, -3)
       and op.index.tip[2] < op.palm[2])
    sig = pinch_signal()
    raw = PinchEvents(0.7, 0.7); hy = PinchEvents()
    for k, s in enumerate(sig): raw.update(k, s); hy.update(k, s)
    nr = sum(1 for e in raw.events if e[1] == 'start'); nh = sum(1 for e in hy.events if e[1] == 'start')
    ck('wobbling pinch: one threshold gives %d starts, 0.8/0.6 hysteresis gives %d' % (nr, nh), nr > 3 and nh == 1)
    lh = make_hand('left')
    ck('left hand mirrors the right in x', all(abs(a.tip[0] + b.tip[0]) < 1e-9 and a.tip[1:] == b.tip[1:]
       for a, b in zip(lh.digits, op.digits)))
    return res


def render(out):
    from PIL import Image, ImageDraw
    W, H = 1000, 340
    im = Image.new('RGB', (W, H), (14, 16, 22)); d = ImageDraw.Draw(im)
    poses = [('open', make_hand()), ('pinch', make_hand(pinch=1.0)), ('fist', make_hand(curl=1.0))]
    cols = [(240, 150, 90), (120, 200, 255), (140, 230, 150), (230, 200, 110), (210, 140, 230)]
    for i, (name, h) in enumerate(poses):
        ox, oy = 95 + i * 160, 175
        d.text((ox - 60, 12), '%s  pinch %.2f grab %.2f' % (name, h.pinch_strength, h.grab_strength), fill=(200, 200, 210))
        P = lambda p: (ox + p[0] * 0.9, oy + p[2] * 0.9 - (p[1] - 200) * 0.25)   # top view, slight tilt
        d.ellipse([ox - 4, oy - 4, ox + 4, oy + 4], outline=(160, 160, 170))
        for f, c in zip(h.digits, cols):
            for b in f.bones:
                if b.length: d.line([P(b.prev_joint), P(b.next_joint)], fill=c, width=3)
            d.ellipse([P(f.tip)[0] - 3, P(f.tip)[1] - 3, P(f.tip)[0] + 3, P(f.tip)[1] + 3], fill=c)
    d.text((35, 318), 'top view (x right, -z up the page); thumb metacarpal has zero length', fill=(150, 150, 160))
    # pinch strength trace with hysteresis events
    x0, x1, y0, y1 = 520, 980, 40, 170
    d.text((x0, 12), 'pinch_strength, events with 0.8 / 0.6 hysteresis', fill=(200, 200, 210))
    sig = pinch_signal(); n = len(sig); hy = PinchEvents(); raw = PinchEvents(0.7, 0.7)
    for k, s in enumerate(sig): hy.update(k, s); raw.update(k, s)
    X = lambda k: x0 + (x1 - x0) * k / (n - 1); Y = lambda s: y1 - (y1 - y0) * s
    for v, c in ((0.8, (240, 120, 90)), (0.6, (120, 220, 140))): d.line([(x0, Y(v)), (x1, Y(v))], fill=c)
    d.line([(X(k), Y(s)) for k, s in enumerate(sig)], fill=(250, 210, 90), width=2)
    for evs, yy, c in ((hy.events, 182, (120, 220, 140)), (raw.events, 194, (240, 120, 90))):
        st = None
        for k, e in evs:
            if e == 'start': st = k
            elif st is not None: d.rectangle([X(st), yy, X(k), yy + 6], fill=c); st = None
    d.text((x0, 204), 'green: hysteresis (1 pinch)   red: single 0.7 threshold', fill=(150, 150, 160))
    # palm path mapped into an 800x600 app through the InteractionBox
    bx0, by0, bw, bh = 600, 228, 160, 100
    d.rectangle([bx0, by0, bx0 + bw, by0 + bh], outline=(110, 110, 125))
    box = InteractionBox(); pts = []
    for k in range(120):
        a = k / 120 * 2 * math.pi
        p = (90 * math.cos(a), 200 + 90 * math.sin(2 * a), 0.0)
        ax, ay = to_app2d(box.normalize_point(p)); pts.append((bx0 + ax / 800 * bw, by0 + ay / 600 * bh))
    d.line(pts + pts[:1], fill=(120, 200, 255), width=2)
    d.text((bx0 + bw + 10, by0 + 40), 'palm figure-8\nin an 800x600 app', fill=(150, 150, 160))
    im.save(out)
    return im


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--selftest', action='store_true'); ap.add_argument('--out')
    a = ap.parse_args()
    if a.selftest:
        r = selftest()
        if a.out:
            import os
            from PIL import ImageStat
            im1 = render(a.out); im2 = render(a.out + '.2.png')
            same = im1.tobytes() == im2.tobytes(); os.remove(a.out + '.2.png')
            sd = max(ImageStat.Stat(im1).stddev)
            print(('PASS ' if same else 'FAIL ') + 'render is deterministic'); r.append(same)
            print(('PASS ' if sd > 10 else 'FAIL ') + 'render is not blank (stddev %.1f)' % sd); r.append(sd > 10)
        print('%d/%d checks passed' % (sum(r), len(r)))
        sys.exit(0 if all(r) else 1)
    elif a.out: render(a.out)
