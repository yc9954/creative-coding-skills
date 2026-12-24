"""Runs knot_beads.gd in Godot 3.5 (xvfb + GLES3) and checks the renders against numbers worked out here.

  python3 -I check_godot.py --png out.png

Checks: every BEAD line matches the knot formula; in the top-down orthographic render each visible bead
centre lands where the camera maths puts it and shows its instance colour (and we say whether Godot
wrote it as-is or sRGB-encoded); bead radii match 0.12*scale in pixels; the INSTANCE_ID pulse matches
1 + 0.25 sin(t - 0.26*i) (the reversed instance order does not); with MultiMesh colours off every bead is
white; a mirrored camera mapping does not fit; seed 7 twice gives identical pixels, seed 8 keeps the
positions and changes scale and colour. Exit status is the number of failed checks."""
import argparse, math, os, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, ORTHO, COUNT, R0 = 640, 480, 7.0, 96, 0.12
PX = H / ORTHO                      # pixels per world unit (keep_aspect = KEEP_HEIGHT)
fails = 0


def ok(cond, msg):
    global fails
    print(('OK   ' if cond else 'FAIL ') + msg)
    fails += 0 if cond else 1


def run(out, mode, seed, phase_t=1.0):
    cmd = ['xvfb-run', '-a', '-s', '-screen 0 1024x768x24', 'godot3', '--path', HERE, '--video-driver', 'GLES3',
           '--audio-driver', 'Dummy', '--resolution', f'{W}x{H}', '-s', 'knot_beads.gd', '--',
           out, mode, str(seed), str(phase_t)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    log = r.stdout + r.stderr
    if not os.path.exists(out):
        # Mesa's llvmpipe JIT died with "Illegal instruction" on one cloud host (2026-12-24); softpipe is the
        # slower non-JIT software rasteriser and renders the same scene.
        print('note: no image from the default GL driver (' + (log.strip().splitlines() or ['no output'])[-1] + '); retrying with GALLIUM_DRIVER=softpipe')
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=300, env=dict(os.environ, GALLIUM_DRIVER='softpipe'))
        log = r.stdout + r.stderr
    beads = [tuple(map(float, l.split()[1:])) for l in log.splitlines() if l.startswith('BEAD ')]
    return r.returncode, log, np.array(beads), np.asarray(Image.open(out).convert('RGB')).astype(float)


def knot(t):
    r = 2.0 + 0.8 * math.cos(3.0 * t)
    return r * math.cos(2.0 * t), 0.8 * math.sin(3.0 * t), r * math.sin(2.0 * t)


def srgb(c):
    c = np.asarray(c)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def centres(beads, mirror=False):
    sx = -1 if mirror else 1
    return np.stack([W / 2 + sx * beads[:, 1] * PX, H / 2 + beads[:, 2] * PX], 1)


def visible(beads, radii):
    """Beads whose centre (and a 2 px ring round it) no nearer bead covers. Camera looks down -y."""
    c, ys = centres(beads), np.array([knot(2 * math.pi * i / COUNT)[1] for i in range(COUNT)])
    out = []
    for i in range(COUNT):
        d = np.hypot(*(c - c[i]).T)
        if not np.any((d < radii + 2) & (ys > ys[i]) & (np.arange(COUNT) != i)):
            out.append(i)
    return out


def isolated(beads, radii):
    c = centres(beads)
    out = []
    for i in range(COUNT):
        d = np.hypot(*(c - c[i]).T); d[i] = 1e9
        if np.all(d > radii + radii[i] + 3):
            out.append(i)
    return out


def measured_radius(img, cx, cy, r):
    k = int(r + 4)
    x0, y0 = int(round(cx)) - k, int(round(cy)) - k
    win = img[max(y0, 0):y0 + 2 * k + 1, max(x0, 0):x0 + 2 * k + 1]
    return math.sqrt((win.max(2) > 127).sum() / math.pi)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--png'); a = ap.parse_args()
    tmp = tempfile.mkdtemp(prefix='godot3-')
    res = {}
    for name, mode, seed in [('piece', 'piece', 7), ('flat', 'flat', 7), ('flat2', 'flat', 7), ('flat8', 'flat', 8),
                             ('pulse', 'pulse', 7), ('nocolor', 'nocolor', 7)]:
        res[name] = run(os.path.join(tmp, name + '.png'), mode, seed)
    rc_ok = all(r[0] == 0 and len(r[2]) == COUNT and r[3].shape == (H, W, 3) and 'ERROR' not in r[1]
                for r in res.values())
    ok(rc_ok, f'6 Godot runs exit 0, each prints {COUNT} BEAD lines and saves a {W}x{H} PNG, no ERROR in the log')
    if not rc_ok:
        for k, r in res.items(): print(k, r[0], r[1][-800:])
        sys.exit(1)

    beads = res['flat'][2]
    exp = np.array([knot(2 * math.pi * i / COUNT) for i in range(COUNT)])
    err = max(np.abs(beads[:, 1] - exp[:, 0]).max(), np.abs(beads[:, 2] - exp[:, 2]).max())
    ok(err < 2e-6 and np.allclose(beads[:, 0], np.arange(COUNT)),
       f'BEAD x,z match the (2,3) torus knot worked out here (max error {err:.1e})')
    ok(beads[:, 3].min() >= 0.8 and beads[:, 3].max() <= 1.6, f'scales in [0.8, 1.6] '
       f'({beads[:, 3].min():.3f}..{beads[:, 3].max():.3f})')

    img = res['flat'][3]
    radii = R0 * beads[:, 3] * PX
    vis = visible(beads, radii)
    c = centres(beads)
    got = np.array([img[int(round(c[i, 1])), int(round(c[i, 0]))] for i in vis]) / 255
    col = beads[vis][:, 4:7]
    e_lin, e_srgb = np.abs(got - col).max(), np.abs(got - srgb(col)).max()
    ok(min(e_lin, e_srgb) <= 2.5 / 255 and max(e_lin, e_srgb) > 20 / 255,
       f'{len(vis)} unblocked bead centres show the instance colour from COLOR: max error {e_lin * 255:.1f}/255 '
       f'as written, {e_srgb * 255:.1f}/255 sRGB-encoded, so Godot 3 GLES3 wrote it '
       f'{"sRGB-encoded (instance colours are linear)" if e_srgb < e_lin else "as-is"}')
    cm = centres(beads, mirror=True)
    inb = [i for i in vis if 0 <= cm[i, 0] < W]
    hit_m = sum(img[int(round(cm[i, 1])), int(round(cm[i, 0]))].max() > 127 for i in inb)
    ok(hit_m < 0.5 * len(inb), f'control: with x mirrored only {hit_m}/{len(inb)} predicted centres land on a bead')

    iso = isolated(beads, radii)
    rm = np.array([measured_radius(img, c[i, 0], c[i, 1], radii[i]) for i in iso])
    e_r = np.abs(rm - radii[iso]).max()
    ok(len(iso) >= 10 and e_r < 0.8, f'{len(iso)} isolated beads: measured radius within {e_r:.2f} px of '
       f'0.12*scale*{PX:.2f} px ({radii[iso].min():.1f}..{radii[iso].max():.1f} px)')

    pimg = res['pulse'][3]
    pulse = lambda order: 1 + 0.25 * np.sin(1.0 - 0.26 * order)
    pr = radii * pulse(np.arange(COUNT))
    rev = radii * pulse(COUNT - 1 - np.arange(COUNT))
    iso_p = isolated(beads, np.maximum(pr, rev))
    rmp = np.array([measured_radius(pimg, c[i, 0], c[i, 1], pr[i]) for i in iso_p])
    e_p = np.abs(rmp - pr[iso_p]).max()
    fit_rev = int((np.abs(rmp - rev[iso_p]) < 0.8).sum())
    fit_none = int((np.abs(rmp - radii[iso_p]) < 0.8).sum())
    ok(len(iso_p) >= 8 and e_p < 0.8 and fit_rev < len(iso_p) / 2 and fit_none < len(iso_p) / 2,
       f'pulse: {len(iso_p)} isolated beads match 1 + 0.25 sin(1 - 0.26*INSTANCE_ID) within {e_p:.2f} px; '
       f'controls: the reversed instance order fits {fit_rev}/{len(iso_p)}, no pulse fits {fit_none}/{len(iso_p)}')

    nimg = res['nocolor'][3]
    wc = np.array([nimg[int(round(c[i, 1])), int(round(c[i, 0]))] for i in vis])
    ok(np.all(wc >= 254), f'control: MultiMesh colours off -> all {len(vis)} unblocked centres are white '
       f'({int(wc.min())}..{int(wc.max())}: COLOR = 1, and the sRGB step rounds 1.0 to 254)')

    ok(np.array_equal(res['flat'][3], res['flat2'][3]), 'seed 7 twice: identical pixels')
    b8 = res['flat8'][2]
    ok(np.allclose(b8[:, 1:3], beads[:, 1:3]) and not np.allclose(b8[:, 3:], beads[:, 3:])
       and not np.array_equal(res['flat8'][3], img), 'seed 8: same positions, different scales and colours, different image')

    piece = res['piece'][3]
    ok(piece.std() > 10 and (piece.max(2) > 60).mean() > 0.03, f'lit perspective render is not blank '
       f'(stddev {piece.std():.1f}, {100 * (piece.max(2) > 60).mean():.1f}% of pixels lit)')

    if a.png:
        fig = Image.new('RGB', (2 * W, H + 28), (16, 16, 20))
        fig.paste(Image.fromarray(piece.astype(np.uint8)), (0, 28))
        fl = Image.fromarray(img.astype(np.uint8)); d = ImageDraw.Draw(fl)
        for i in vis:
            x, y = c[i]; d.line([(x - 3, y), (x + 3, y)], fill=(255, 255, 255)); d.line([(x, y - 3), (x, y + 3)], fill=(255, 255, 255))
        fig.paste(fl, (W, 28))
        d = ImageDraw.Draw(fig)
        d.text((8, 8), 'Godot 3.5 MultiMesh knot beads (GLES3, xvfb): lit perspective', fill=(230, 230, 230))
        d.text((W + 8, 8), 'unshaded top view; crosses = centres predicted here', fill=(230, 230, 230))
        fig.save(a.png); print('figure ->', a.png)
    print('godot3:', 'ALL PASSED' if fails == 0 else f'{fails} FAILED')
    sys.exit(fails)


main()
