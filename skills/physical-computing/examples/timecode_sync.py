"""Show-control timecode without a console: SMPTE LTC (the audio timecode on a spare track) and MIDI Time
Code, written from scratch and checked against libltc.

A show runs video, light and sound from one clock. The usual carriers are LTC, an audio signal that any
playback device can put out of a spare channel, and MTC, the same time as MIDI quarter-frame messages.
This file has an LTC encoder and decoder (biphase mark, 80-bit frames, drop-frame counting, reverse and
varispeed play), an MTC quarter-frame encoder and receiver, and an LTC -> MTC bridge.

  python3 examples/timecode_sync.py --out timecode.png [--wav ltc.wav]
  (cross-checks need gcc and libltc: apt install libltc-dev; without them they print SKIPPED)

What the checks pin down:
- Frame bits, parity bit included, equal libltc's encoder for 25 fps and 29.97 drop-frame, and each frame
  starts on the same edge direction (that is what the parity bit is for).
- libltc decodes our audio and we decode libltc's audio, forwards, backwards and at 0.9x / 1.12x speed.
- Drop-frame counting equals libltc's increment over 10 minutes; an hour of 29.97 DF is 107892 frames and
  drifts 3.6 ms from the wall clock, an hour of 30 fps non-drop played at 29.97 is 3.6 s (108 frames) late.
- An MTC time is complete only after 8 quarter frames (2 frames), so a receiver adds 2 frames to what it
  assembled; frames and pieces round-trip through mido's parser; the full-frame SysEx is
  F0 7F 7F 01 01 hr mn sc fr F7 with the rate in bits 5-6 of the hour byte.
"""
import argparse, os, shutil, subprocess, sys, tempfile, wave
import numpy as np
from PIL import Image, ImageDraw

SYNC = [0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1]  # bits 64..79 as sent


# ---------- timecode arithmetic ----------
def tc_to_frames(tc, fps, df):
    h, m, s, f = tc; nom = round(fps)
    n = ((h * 60 + m) * 60 + s) * nom + f
    if df:  # two frame numbers skipped every minute except each tenth
        mins = h * 60 + m
        n -= 2 * (mins - mins // 10)
    return n


def frames_to_tc(n, fps, df):
    nom = round(fps)
    if df:
        per10 = 17982                    # frames in 10 minutes at 29.97 DF (10*60*30 - 9*2)
        d, r = divmod(n, per10)
        n += 18 * d + (2 * ((r - 2) // 1798) if r > 1 else 0)
    f = n % nom; s = n // nom % 60; m = n // (nom * 60) % 60; h = n // (nom * 3600) % 24
    return (h, m, s, f)


# ---------- LTC frame bits ----------
def ltc_bits(tc, fps, df, user=0):
    h, m, s, f = tc
    b = [0] * 80
    def put(pos, width, val):
        for i in range(width): b[pos + i] = (val >> i) & 1
    put(0, 4, f % 10); put(8, 2, f // 10); b[10] = 1 if df else 0
    put(16, 4, s % 10); put(24, 3, s // 10)
    put(32, 4, m % 10); put(40, 3, m // 10)
    put(48, 4, h % 10); put(56, 2, h // 10)
    for k, pos in enumerate((4, 12, 20, 28, 36, 44, 52, 60)): put(pos, 4, (user >> (4 * k)) & 15)
    b[64:80] = SYNC
    par = 59 if round(fps) == 25 else 27       # polarity correction bit
    b[par] = 0
    if (80 - sum(b)) % 2: b[par] = 1           # make the number of zeros even
    return b


def bits_to_tc(b):
    v = lambda pos, w: sum(b[pos + i] << i for i in range(w))
    return (v(56, 2) * 10 + v(48, 4), v(40, 3) * 10 + v(32, 4), v(24, 3) * 10 + v(16, 4), v(8, 2) * 10 + v(0, 4)), b[10]


# ---------- LTC audio ----------
def ltc_encode(start_tc, n_frames, fps, df, rate=48000, amp=0.5):
    """Biphase mark: a transition at every bit start, and one in the middle of a 1."""
    n0 = tc_to_frames(start_tc, fps, df)
    half = rate / (fps * 160.0)                    # samples per half bit (fractional is fine)
    edges, starts, t, lvl = [], [], 0.0, -1
    for k in range(n_frames):
        starts.append(t)
        for bit in ltc_bits(frames_to_tc(n0 + k, fps, df), fps, df):
            edges.append(t); t += half
            if bit: edges.append(t)
            t += half
    total = int(round(t)); out = np.empty(total, np.float64)
    idx = np.round(np.array(edges + [t])).astype(int)
    for i in range(len(idx) - 1):
        lvl = -lvl; out[idx[i]:idx[i + 1]] = lvl
    return out * amp, np.array(starts)


def ltc_decode(x, rate):
    """Zero crossings -> interval classes -> bits -> frames ending in the sync word (forward) or
    beginning with the reversed sync word (backward). Tracks speed from the long intervals."""
    s = np.signbit(x)
    zc = np.nonzero(s[1:] != s[:-1])[0]
    # linear interpolation of the crossing instant
    a, b = x[zc], x[zc + 1]
    tz = zc + np.where(b != a, a / (a - b), 0.5)
    iv = np.diff(tz)
    if len(iv) < 20: return []
    T = np.percentile(iv, 90)                      # a full bit (zeros dominate LTC)
    bits, bt, pend = [], [], None
    for k, d in enumerate(iv):
        if d > 0.75 * T:
            bits.append(0); bt.append(tz[k]); pend = None; T = 0.9 * T + 0.1 * d
        else:
            if pend is None: pend = tz[k]
            else: bits.append(1); bt.append(pend); pend = None; T = 0.9 * T + 0.1 * 2 * d
    bt.append(tz[-1])
    frames, rev_sync = [], SYNC[::-1]
    for i in range(80, len(bits) + 1):
        win = bits[i - 80:i]
        if win[64:80] == SYNC:
            tc, dfb = bits_to_tc(win)
            frames.append(dict(tc=tc, df=dfb, start=bt[i - 80], end=bt[i], reverse=False, bits=win))
        elif win[:16] == rev_sync:
            fw = win[::-1]
            tc, dfb = bits_to_tc(fw)
            frames.append(dict(tc=tc, df=dfb, start=bt[i - 80], end=bt[i], reverse=True, bits=fw))
    return frames


def covers(dec, full):
    """A finite clip loses the frames at its very ends (bit 0 needs the edge before it, bit 79 the one
    after), so a clip is made one guard frame longer on each side: every inner frame must be decoded,
    in order, and nothing else may appear."""
    i = full.index(dec[0]) if dec and dec[0] in full else -1
    return i >= 0 and dec == full[i:i + len(dec)] and full[1:-1] == [t for t in dec if t in full[1:-1]]


def write_wav(path, x, rate):
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())


def resample(x, speed):
    n = int(len(x) / speed)
    return np.interp(np.arange(n) * speed, np.arange(len(x)), x)


# ---------- MTC ----------
RATE_CODE = {24: 0, 25: 1, 29.97: 2, 30: 3}


def mtc_quarter_frames(tc, rate_code, backward=False):
    h, m, s, f = tc
    nib = [f & 15, f >> 4, s & 15, s >> 4, m & 15, m >> 4, h & 15, (h >> 4) | (rate_code << 1)]
    order = range(7, -1, -1) if backward else range(8)
    return [bytes([0xF1, (p << 4) | nib[p]]) for p in order]


def mtc_full_frame(tc, rate_code):
    h, m, s, f = tc
    return bytes([0xF0, 0x7F, 0x7F, 0x01, 0x01, (rate_code << 5) | h, m, s, f, 0xF7])


class MTCReceiver:
    def __init__(self): self.nib, self.seen = [0] * 8, set()
    def feed(self, msg):
        p, v = msg[1] >> 4, msg[1] & 15
        self.nib[p] = v; self.seen.add(p)
        if p == 7 and len(self.seen) == 8:
            n = self.nib; self.seen = set()
            return ((n[7] & 1) << 4 | n[6], n[5] << 4 | n[4], n[3] << 4 | n[2], n[1] << 4 | n[0]), (n[7] >> 1) & 3
        return None


# ---------- libltc reference ----------
def build_ref(tmp):
    if not shutil.which('gcc') or not os.path.exists('/usr/include/ltc.h'): return None
    exe = os.path.join(tmp, 'ltc_ref')
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'timecode', 'ltc_ref.c')
    r = subprocess.run(['gcc', '-O2', '-o', exe, src, '-lltc'], capture_output=True, text=True)
    return exe if r.returncode == 0 else None


def ref_decode(exe, x, apv):
    pcm = (np.clip(x, -1, 1) * 32767).astype('<i2').tobytes()
    out = subprocess.run([exe, 'decode', str(apv)], input=pcm, capture_output=True).stdout.decode().split('\n')
    res = []
    for line in out:
        if not line: continue
        p = line.split()
        res.append(dict(start=int(p[0]), end=int(p[1]), tc=tuple(map(int, p[2:6])), df=int(p[6]), reverse=int(p[7]), bits=[int(c) for c in p[8]]))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='timecode.png'); ap.add_argument('--wav')
    args = ap.parse_args()
    fails = []
    def check(ok, msg):
        print(('OK   ' if ok else 'FAIL ') + msg)
        if not ok: fails.append(msg)
    R = 48000
    tmp = tempfile.mkdtemp(prefix='ltc_'); ref = build_ref(tmp)
    if not ref: print('SKIPPED libltc cross-checks (need gcc and libltc-dev)')

    # timecode arithmetic
    rt = all(frames_to_tc(tc_to_frames(frames_to_tc(n, 29.97, True), 29.97, True), 29.97, True) == frames_to_tc(n, 29.97, True)
             and tc_to_frames(frames_to_tc(n, 29.97, True), 29.97, True) == n for n in range(0, 107892 * 2, 7))
    check(rt, 'drop-frame frames <-> timecode round-trips over 2 hours (every 7th frame)')
    hour = tc_to_frames((1, 0, 0, 0), 29.97, True)
    drift_df = hour / (30000 / 1001) - 3600; drift_nd = 108000 / (30000 / 1001) - 3600
    check(hour == 107892 and abs(drift_df + 0.0036) < 1e-4 and abs(drift_nd - 3.6) < 1e-6,
          f'1 h of 29.97 DF = {hour} frames, {drift_df * 1000:+.1f} ms from the wall clock; 30 fps non-drop played at 29.97: {drift_nd:+.2f} s (108 frames)')
    seq = [frames_to_tc(tc_to_frames((0, 0, 59, 28), 29.97, True) + i, 29.97, True) for i in range(4)]
    check(seq == [(0, 0, 59, 28), (0, 0, 59, 29), (0, 1, 0, 2), (0, 1, 0, 3)] and
          frames_to_tc(tc_to_frames((0, 9, 59, 29), 29.97, True) + 1, 29.97, True) == (0, 10, 0, 0),
          '00:00:59;29 -> 00:01:00;02 (frames 0 and 1 dropped), 00:09:59;29 -> 00:10:00;00 (tenth minute kept)')
    if ref:
        out = subprocess.run([ref, 'incr', '30', '0', '1', '0', '0', '0', '0', '18000'], capture_output=True, text=True).stdout.split()
        mine = ['%02d:%02d:%02d:%02d' % frames_to_tc(i, 29.97, True) for i in range(18000)]
        check(out == mine, f'own drop-frame counter equals libltc ltc_frame_increment over {len(out)} frames (10 min)')

    # LTC bits vs libltc's encoder
    for fps, df, std, tc0, label in ((25, False, 1, (10, 0, 0, 0), '25 fps'), (29.97, True, 0, (0, 0, 59, 20), '29.97 DF')):
        n = 30
        mine = [ltc_bits(frames_to_tc(tc_to_frames(tc0, fps, df) + i, fps, df), fps, df) for i in range(n)]
        check(all((80 - sum(b)) % 2 == 0 for b in mine), f'{label}: every frame has an even number of zeros (parity bit {59 if fps == 25 else 27})')
        if ref:
            pre = frames_to_tc(tc_to_frames(tc0, fps, df) - 1, fps, df)
            r = subprocess.run([ref, 'encode', str(R), str(30000 / 1001 if df else fps), str(std), *map(str, pre), str(n + 2)], capture_output=True)
            rb = [[int(c) for c in l] for l in r.stderr.decode().split()][1:-1]
            check(rb == mine, f'{label}: our 80-bit frames equal libltc encoder frames for {n} frames from %02d:%02d:%02d:%02d' % tc0)
            lib_audio = (np.frombuffer(r.stdout, np.uint8).astype(float) - 128) / 128
            got = ltc_decode(lib_audio, R)
            full = [frames_to_tc(tc_to_frames(tc0, fps, df) + i, fps, df) for i in range(-1, n + 1)]
            check(covers([g['tc'] for g in got], full), f'{label}: our decoder reads libltc audio: all {n} inner frames ({len(got)} decoded), in order')

    # our audio: forward, reverse, varispeed; decoded by us and by libltc
    tc0, fps, df, n = (1, 0, 59, 0), 29.97, True, 90
    x, starts = ltc_encode(frames_to_tc(tc_to_frames(tc0, fps, df) - 1, fps, df), n + 2, fps, df, R)
    full = [frames_to_tc(tc_to_frames(tc0, fps, df) + i, fps, df) for i in range(-1, n + 1)]
    want = full[1:-1]
    if args.wav: write_wav(args.wav, x, R)
    got = ltc_decode(x, R)
    check(covers([g['tc'] for g in got], full) and all(g['df'] == 1 for g in got), f'our decoder reads our 29.97 DF audio: all {n} frames ({len(got)} decoded with the guard frames)')
    first_edge = [np.sign(x[int(round(s)) + 2]) for s in starts]
    check(len(set(first_edge)) == 1, f'every frame starts on the same edge ({"rising" if first_edge[0] > 0 else "falling"}): the parity bit keeps the sync word in phase')
    apv = int(round(R / fps))
    if ref:
        lib = ref_decode(ref, x, apv)
        gb = {g['tc']: g['bits'] for g in got}
        check(covers([l['tc'] for l in lib], full) and all(l['bits'] == gb[l['tc']] for l in lib if l['tc'] in gb),
              f'libltc decodes our audio: all {n} frames ({len(lib)} decoded), bits identical to ours')
        err = [abs(l['start'] - starts[full.index(l['tc'])]) for l in lib]
        check(max(err) <= 2, f'libltc off_start within {max(err):.1f} samples of our frame starts')
    xr = x[::-1].copy()
    gr = ltc_decode(xr, R)
    check(covers([g['tc'] for g in gr], full[::-1]) and all(g['reverse'] for g in gr),
          f'played backwards: {len(gr)} frames, descending, flagged reverse (sync word arrives as 1011111111111100)')
    if ref:
        lr = ref_decode(ref, xr, apv)
        check(covers([l['tc'] for l in lr], full[::-1]) and all(l['reverse'] for l in lr), f'libltc also reads the reversed audio as reverse: {len(lr)} frames')
    for sp in (0.9, 1.12):
        xs = resample(x, sp)
        gs = [g['tc'] for g in ltc_decode(xs, R)]
        ok = covers(gs, full)
        msg = f'varispeed {sp}x: our decoder {len(gs)}'
        if ref:
            ls = [l['tc'] for l in ref_decode(ref, xs, apv)]
            ok = ok and covers(ls, full); msg += f', libltc {len(ls)}'
        check(ok, msg + f' frames decoded, all {n} inner frames in order')

    # MTC
    import mido
    rc = RATE_CODE[29.97]
    recv, assembled = MTCReceiver(), []
    stream = []
    for i in range(0, n, 2):                      # quarter frames are sent over 2 frames
        for q in mtc_quarter_frames(want[i], rc): stream.append((i, q))
    for i, q in stream:
        r = recv.feed(q)
        if r: assembled.append((i, r))
    ok = all(tc == want[i] and code == rc for i, (tc, code) in assembled)
    check(ok and len(assembled) == n // 2, f'MTC: {len(stream)} quarter frames assemble {len(assembled)} times, each = the time at its piece 0')
    late = [frames_to_tc(tc_to_frames(tc, fps, df) + 2, fps, df) == want[i + 2] for i, (tc, _) in assembled if i + 2 < n]
    check(all(late), 'the assembled time is complete 2 frames after piece 0, so a receiver shows it + 2 frames')
    parsed = [mido.Message.from_bytes(list(q)) for _, q in stream[:8]]
    check(all(m.type == 'quarter_frame' and m.frame_type == p and m.frame_value == q[1] & 15 for p, (m, (_, q)) in enumerate(zip(parsed, stream[:8]))),
          'mido parses our F1 bytes as quarter_frame with the same piece and nibble')
    ff = mtc_full_frame((1, 0, 0, 0), RATE_CODE[25])
    check(ff.hex(' ') == 'f0 7f 7f 01 01 21 00 00 00 f7' and mido.Message.from_bytes(list(ff)).type == 'sysex',
          'full-frame 01:00:00:00 at 25 fps = F0 7F 7F 01 01 21 00 00 00 F7 (hour byte = rate 01 << 5 | 1)')
    back, rb2 = MTCReceiver(), None
    for q in mtc_quarter_frames((1, 2, 3, 4), rc, backward=True):
        rb2 = back.feed(q) or rb2
    # backward order ends on piece 0; this receiver completes on piece 7, which then comes first, so feed twice
    for q in mtc_quarter_frames((1, 2, 3, 4), rc, backward=True):
        rb2 = back.feed(q) or rb2
    check(rb2 == ((1, 2, 3, 4), rc), 'backward quarter frames (pieces 7..0) still assemble the same time')

    # LTC -> MTC bridge: decode the audio, send quarter frames timed from each decoded frame start
    bridge, recv2 = [], MTCReceiver()
    for k, g in enumerate(got):
        if k % 2: continue
        dur = (g['end'] - g['start']) / 4
        for j, q in enumerate(mtc_quarter_frames(g['tc'], rc)):
            bridge.append((g['start'] + j * dur, q))
    shown = []
    for t, q in bridge:
        r = recv2.feed(q)
        if r: shown.append((t, frames_to_tc(tc_to_frames(r[0], fps, df) + 2, fps, df)))
    # the time is complete when piece 7 has been received, a quarter frame after it is sent: 2 frames after
    # piece 0, which is exactly where the displayed frame (assembled + 2) starts in the audio
    q = (starts[1] - starts[0]) / 4
    errs = [abs(starts[full.index(tc)] - (t + q)) / (4 * q) for t, tc in shown if tc in full]
    ok = len(errs) == len(shown) and max(errs) < 0.05
    check(ok and len(shown) >= n // 2, f'LTC -> MTC bridge: {len(shown)} displayed times (+2 frames) land on that frame\'s start in the audio (worst {max(errs) * 100:.1f}% of a frame)')

    render(x, starts, got, gr, want, stream, args.out, R, fps)
    print('wrote', args.out)
    shutil.rmtree(tmp, ignore_errors=True)
    if fails: print(f'{len(fails)} check(s) failed'); sys.exit(1)
    print('timecode_sync: all checks passed')


def render(x, starts, got, gr, want, stream, path, R, fps):
    W, H = 1200, 660
    img = Image.new('RGB', (W, H), (250, 250, 247)); d = ImageDraw.Draw(img)
    ink, grid, warm, cool, green = (40, 40, 40), (225, 225, 220), (214, 96, 40), (90, 120, 200), (46, 140, 90)
    # 1. one LTC frame: waveform with bits, sync word shaded
    x0, y0, x1, y1 = 30, 40, 1170, 200
    d.text((x0, 14), 'LTC, one 29.97 DF frame (01:00:59;00) at 48 kHz: biphase mark, a 1 has a mid-bit transition; sync word shaded', fill=ink)
    a, b = int(round(starts[0])), int(round(starts[1]))
    sx = lambda i: x0 + (x1 - x0) * (i - a) / (b - a)
    bitw = (b - a) / 80
    d.rectangle([sx(a + 64 * bitw), y0, x1, y1], fill=(236, 230, 214))
    pts = [(sx(i), (y0 + y1) / 2 - x[i] * 140) for i in range(a, b)]
    d.line(pts, fill=warm, width=2)
    for k, bit in enumerate(got[0]['bits']):
        cx = sx(a + (k + 0.5) * bitw)
        d.text((cx - 3, y1 + 4), str(bit), fill=ink if k < 64 else (150, 90, 40))
    for k, lab in ((0, 'frame'), (16, 'secs'), (32, 'mins'), (48, 'hours'), (64, 'sync')):
        d.text((sx(a + k * bitw) + 2, y0 - 2), lab, fill=(120, 120, 120))
    # 2. decoded frame numbers vs audio position: forward and reversed
    x0, y0, x1, y1 = 30, 260, 580, 620
    d.rectangle([x0, y0, x1, y1], outline=grid)
    d.text((x0 + 6, y0 + 6), 'decoded frame vs audio position: forward (orange), reversed (blue)', fill=ink)
    n = len(want); L = len(x)
    px = lambda s: x0 + 10 + (x1 - x0 - 20) * s / L
    py = lambda k: y1 - 10 - (y1 - y0 - 40) * k / (n - 1)
    for k, g in enumerate(got): d.ellipse([px(g['start']) - 2, py(k) - 2, px(g['start']) + 2, py(k) + 2], fill=warm)
    for k, g in enumerate(gr): d.ellipse([px(g['start']) - 2, py(n - 1 - k) - 2, px(g['start']) + 2, py(n - 1 - k) + 2], fill=cool)
    # 3. MTC quarter frames: piece numbers over the first 8 frames
    x0, y0, x1, y1 = 620, 260, 1170, 620
    d.rectangle([x0, y0, x1, y1], outline=grid)
    d.text((x0 + 6, y0 + 6), 'MTC: 4 quarter frames per frame, a full time every 2 frames', fill=ink)
    cw = (x1 - x0 - 20) / 32
    for j, (i, q) in enumerate(stream[:32]):
        p = q[1] >> 4
        bx = x0 + 10 + j * cw
        d.rectangle([bx + 1, y1 - 30 - p * 36, bx + cw - 1, y1 - 30], fill=green if p == 7 else cool)
        d.text((bx + cw / 2 - 3, y1 - 24), str(p), fill=ink)
    for k in range(0, 8, 2):
        d.text((x0 + 10 + k * 4 * cw, y0 + 26), '%02d:%02d:%02d;%02d' % want[k], fill=ink)
    img.save(path)


if __name__ == '__main__':
    main()
