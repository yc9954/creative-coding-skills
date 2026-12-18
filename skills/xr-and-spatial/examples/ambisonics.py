"""First-order Ambisonics for installations, domes and 360 video, plus 2-D VBAP for comparison. numpy only.

AmbiX (what YouTube asks for in 360/VR video): ACN channel order W, Y, Z, X with SN3D normalisation,
  W = s,  Y = s sin(az) cos(el),  Z = s sin(el),  X = s cos(az) cos(el)
azimuth 0 = front, counter-clockwise positive (left = +90 deg), elevation positive up.
FuMa (older B-format): order W, X, Y, Z with W scaled by 1/sqrt(2).
Ring decoding follows Zotter & Frank, "Ambisonics" (2019), ch. 4: a sampling decoder over L equally
spaced loudspeakers, optional max-rE weights a_m = cos(pi m / (2(N+1))), the energy vector rE and its
width arccos|rE|; L >= 2N+1 keeps loudness constant, L >= 2N+2 keeps rE constant.
VBAP after Pulkki: the pair of loudspeakers around the source, gains g = L^-1 p, scaled to constant power.
The test signals and the panned-noise render are ours. Not tested: real loudspeakers, headphones/binaural,
YouTube's metadata injector and player.

Usage: python3 ambisonics.py --selftest        python3 ambisonics.py --render out.png
"""
import io
import sys
import wave
import numpy as np

SR = 48000


# ---------------------------------------------------------------- encode / convert / rotate
def encode(sig, az_deg, el_deg=0.0):
    """Mono signal -> AmbiX FOA (4, n), ACN W Y Z X, SN3D. az/el may be arrays (moving source)."""
    s = np.asarray(sig, float)
    a, e = np.radians(az_deg), np.radians(el_deg)
    return np.stack([s, s * np.sin(a) * np.cos(e), s * np.sin(e), s * np.cos(a) * np.cos(e)])


def ambix_to_fuma(b):
    W, Y, Z, X = b
    return np.stack([W / np.sqrt(2), X, Y, Z])


def fuma_to_ambix(f):
    W, X, Y, Z = f
    return np.stack([W * np.sqrt(2), Y, Z, X])


def rotate_yaw(b, deg):
    """Turn the whole sound field counter-clockwise by deg (a head turn is the opposite sign)."""
    W, Y, Z, X = b
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    return np.stack([W, X * s + Y * c, Z, X * c - Y * s])


# ---------------------------------------------------------------- decoders on a horizontal ring
def ring(L, offset=0.0):
    return offset + 360.0 * np.arange(L) / L


def decode_matrix(spk_deg, weighting="basic"):
    """Sampling decoder for a horizontal ring, first order: g_l = (W + 2 a1 (X cos p_l + Y sin p_l)) / L.
    With SN3D's X = cos, Y = sin this equals Zotter & Frank's sqrt(2 pi / L) Y^T diag(a) y."""
    p = np.radians(np.asarray(spk_deg, float)); L = len(p)
    a1 = 1.0 if weighting == "basic" else np.cos(np.pi / 4)     # max-rE, N = 1: cos(pi*1/(2*2))
    D = np.zeros((L, 4))
    D[:, 0] = 1.0 / L
    D[:, 1] = 2 * a1 * np.sin(p) / L
    D[:, 3] = 2 * a1 * np.cos(p) / L
    return D                                                    # Z is ignored by a flat ring


def vbap2d(az_deg, spk_deg):
    """Pulkki 2-D VBAP: find the adjacent pair whose gains are both >= 0, g = L^-1 p, normalise power."""
    spk = np.asarray(spk_deg, float); order = np.argsort(spk % 360); L = len(spk)
    p = np.array([np.cos(np.radians(az_deg)), np.sin(np.radians(az_deg))])
    g = np.zeros(L)
    for k in range(L):
        i, j = order[k], order[(k + 1) % L]
        M = np.array([[np.cos(np.radians(spk[i])), np.cos(np.radians(spk[j]))],
                      [np.sin(np.radians(spk[i])), np.sin(np.radians(spk[j]))]])
        gij = np.linalg.solve(M, p)
        if gij.min() >= -1e-12:
            g[i], g[j] = np.clip(gij, 0, None)
            break
    return g / np.linalg.norm(g)


def vectors(g, spk_deg):
    """Gerzon's velocity vector rV = sum g u / sum g and energy vector rE = sum g^2 u / sum g^2."""
    u = np.stack([np.cos(np.radians(spk_deg)), np.sin(np.radians(spk_deg))], 1)
    rV = (g[:, None] * u).sum(0) / g.sum()
    rE = (g[:, None] ** 2 * u).sum(0) / (g ** 2).sum()
    return rV, rE


def ang(v):
    return np.degrees(np.arctan2(v[1], v[0]))


def angdiff(a, b):
    return abs((a - b + 180) % 360 - 180)


# ---------------------------------------------------------------- WAV I/O (stdlib, 16-bit)
def wav_bytes(chans, sr=SR):
    x = np.clip(np.asarray(chans).T, -1, 1)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(x.shape[1]); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((x * 32767).round().astype("<i2").tobytes())
    return buf.getvalue()


def read_wav(data):
    with wave.open(io.BytesIO(data)) as w:
        n, c = w.getnframes(), w.getnchannels()
        return np.frombuffer(w.readframes(n), "<i2").reshape(n, c).T / 32767.0, w.getframerate()


def panned_noise(seconds=4.0, turns=1.0, seed=3):
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    s = rng.normal(0, 0.15, n)
    az = 360.0 * turns * np.arange(n) / n
    return s, az


def rms_frames(x, hop=2400):
    m = x.shape[-1] // hop
    return np.sqrt((x[..., :m * hop].reshape(*x.shape[:-1], m, hop) ** 2).mean(-1))


# ---------------------------------------------------------------- self-test
def selftest():
    res = []

    def chk(name, ok, info=""):
        res.append(bool(ok)); print(f"{'PASS' if ok else 'FAIL'} {name}{': ' + info if info else ''}")

    one = np.ones(1)
    cases = {(0, 0): [1, 0, 0, 1], (90, 0): [1, 1, 0, 0], (180, 0): [1, 0, 0, -1], (0, 90): [1, 0, 1, 0]}
    err = max(np.abs(encode(one, a, e)[:, 0] - v).max() for (a, e), v in cases.items())
    chk("AmbiX gains: front X=1, left Y=1, back X=-1, up Z=1 (ACN W Y Z X, SN3D)", err < 1e-12, f"max err {err:.1e}")
    rng = np.random.default_rng(1)
    b = encode(rng.normal(size=256), rng.uniform(0, 360, 256), rng.uniform(-60, 60, 256))
    f = ambix_to_fuma(b)
    chk("FuMa round trip and W = AmbiX W / sqrt 2, order W X Y Z",
        np.abs(fuma_to_ambix(f) - b).max() < 1e-12 and np.allclose(f[0] * np.sqrt(2), b[0]) and np.allclose(f[1], b[3]),
        "W ratio %.4f" % (b[0, 0] / f[0, 0]))
    r = rotate_yaw(encode(one, 20, 30), 50)
    chk("yaw rotation equals re-encoding at az + 50", np.abs(r - encode(one, 70, 30)).max() < 1e-12
        and abs((rotate_yaw(b, 133) ** 2).sum() - (b ** 2).sum()) < 1e-9, "energy kept")
    spk8 = ring(8, 22.5)
    D, Dm = decode_matrix(spk8), decode_matrix(spk8, "max-rE")
    azs = np.arange(0, 360, 5.0)
    rv, re_b, re_m, dirs = [], [], [], []
    for a in azs:
        g = D @ encode(one, a)[:, 0]; gm = Dm @ encode(one, a)[:, 0]
        v, e = vectors(g, spk8); _, em = vectors(gm, spk8)
        rv.append(np.linalg.norm(v)); re_b.append(np.linalg.norm(e)); re_m.append(np.linalg.norm(em))
        dirs.append(max(angdiff(ang(v), a), angdiff(ang(e), a), angdiff(ang(em), a)))
    rv, re_b, re_m = map(np.array, (rv, re_b, re_m))
    chk("basic decoder on 8 speakers: |rV| = 1, rV and rE point at the source", np.abs(rv - 1).max() < 1e-9 and max(dirs) < 1e-6,
        f"|rV| {rv.min():.6f}..{rv.max():.6f}, worst direction error {max(dirs):.1e} deg")
    chk("|rE| basic 2/3 (48.2 deg wide), max-rE 1/sqrt2 (45 deg), same at every azimuth",
        np.abs(re_b - 2 / 3).max() < 1e-9 and np.abs(re_m - 2 ** -.5).max() < 1e-9,
        f"basic {re_b.mean():.4f} -> {np.degrees(np.arccos(re_b.mean())):.1f} deg, max-rE {re_m.mean():.4f} -> {np.degrees(np.arccos(re_m.mean())):.1f} deg")
    back_b = (D @ encode(one, 0)[:, 0]).min() / (D @ encode(one, 0)[:, 0]).max()
    back_m = (Dm @ encode(one, 0)[:, 0]).min() / (Dm @ encode(one, 0)[:, 0]).max()
    chk("max-rE halves the out-of-phase rear lobe", back_m > back_b and back_m > -0.2,
        f"rear/peak basic {back_b:.3f}, max-rE {back_m:.3f}")
    stats = {}
    for L in (3, 4, 8):
        sp = ring(L); Dl = decode_matrix(sp, "max-rE")
        E, R = [], []
        for a in azs:
            g = Dl @ encode(one, a)[:, 0]; E.append((g ** 2).sum()); R.append(np.linalg.norm(vectors(g, sp)[1]))
        stats[L] = (np.ptp(E) / np.mean(E), np.ptp(R))
    chk("L = 2N+1 = 3 keeps loudness but not rE; L >= 2N+2 = 4 keeps both",
        stats[3][0] < 1e-9 and stats[3][1] > 0.05 and stats[4][1] < 1e-9 and stats[8][1] < 1e-9,
        " ".join(f"L{L}: energy spread {e:.1e}, |rE| spread {r:.3f}" for L, (e, r) in stats.items()))
    vg = np.array([vbap2d(a, spk8) for a in azs])
    vdir = max(angdiff(ang(vectors(g, spk8)[0]), a) for g, a in zip(vg, azs))
    vre = np.array([np.linalg.norm(vectors(g, spk8)[1]) for g in vg])
    chk("VBAP: <= 2 speakers, gains >= 0, power 1, rV exactly at the source",
        (vg > 1e-12).sum(1).max() <= 2 and vg.min() >= 0 and np.abs((vg ** 2).sum(1) - 1).max() < 1e-12 and vdir < 1e-6,
        f"direction error {vdir:.1e} deg")
    on = np.linalg.norm(vectors(vbap2d(22.5, spk8), spk8)[1]); mid = np.linalg.norm(vectors(vbap2d(45.0, spk8), spk8)[1])
    chk("VBAP is sharp on a speaker and wider between (cos 22.5 deg), ambisonics is uniform",
        abs(on - 1) < 1e-12 and abs(mid - np.cos(np.radians(22.5))) < 1e-12 and np.ptp(re_m) < 1e-9,
        f"VBAP |rE| on speaker {on:.3f}, midway {mid:.3f}; max-rE {re_m.min():.3f}..{re_m.max():.3f}")
    s, az = panned_noise()
    data = wav_bytes(encode(s, az) * 0.9)
    foa, sr = read_wav(data)
    corr = lambda c: (c[:192000].reshape(80, 2400) * foa[0, :192000].reshape(80, 2400)).sum(1)   # in phase with W
    y_pk, x_pk = int(np.argmax(corr(foa[1]))), int(np.argmax(corr(foa[3])[:40]))
    chk("4-channel 48 kHz WAV in ACN order: channel 2 (Y) in phase with W at 90 deg, channel 4 (X) at 0 deg",
        foa.shape[0] == 4 and sr == 48000 and abs(y_pk - 20) <= 1 and x_pk <= 1,
        f"Y peak frame {y_pk} of 80 (90 deg = 20), X peak frame {x_pk}")
    out = Dm @ foa
    env = rms_frames(out)
    t_peak = env.argmax(1) * 2400 / SR
    expect = (spk8 % 360) / 360 * 4.0
    lag = np.array([angdiff(tp * 90, e * 90) for tp, e in zip(t_peak, expect)])
    chk("decoded 8-speaker feed: each speaker peaks as the source passes it", lag.max() <= 22.5 / 2 + 4.5,
        f"worst {lag.max():.1f} deg late/early")
    i1, i2 = render(None), render(None)
    arr = np.asarray(i1)
    chk("render deterministic and not blank", np.array_equal(arr, np.asarray(i2)) and arr.std() > 10, f"stddev {arr.std():.1f}")
    print(f"{sum(res)}/{len(res)} checks passed")
    return all(res)


# ---------------------------------------------------------------- render
def render(out):
    from PIL import Image, ImageDraw
    W, H = 1000, 340
    img = Image.new("RGB", (W, H), (14, 15, 20)); dr = ImageDraw.Draw(img)
    dr.text((14, 10), "First-order Ambisonics (AmbiX) vs VBAP on an 8-speaker ring", fill=(220, 220, 230))
    spk = ring(8, 22.5); one = np.ones(1); src = 40.0
    cx, cy, R = 150, 175, 110                               # 1. speaker gains for one source
    dr.ellipse([cx - R, cy - R, cx + R, cy + R], outline=(60, 60, 75))
    sets = [("basic", decode_matrix(spk) @ encode(one, src)[:, 0], (90, 170, 255)),
            ("max-rE", decode_matrix(spk, "max-rE") @ encode(one, src)[:, 0], (150, 240, 130)),
            ("VBAP", vbap2d(src, spk), (255, 170, 70))]
    for k, (name, g, col) in enumerate(sets):
        g = g / np.abs(g).max()
        for p, gi in zip(spk, g):
            a = np.radians(p); off = (k - 1) * 0.05
            x0, y0 = cx - 0.25 * R * np.sin(a + off), cy - 0.25 * R * np.cos(a + off)
            x1, y1 = cx - (0.25 + 0.7 * abs(gi)) * R * np.sin(a + off), cy - (0.25 + 0.7 * abs(gi)) * R * np.cos(a + off)
            dr.line([(x0, y0), (x1, y1)], fill=col if gi >= 0 else (230, 80, 110), width=3)
        dr.text((20 + k * 85, 300), name, fill=col)
    a = np.radians(src)
    dr.ellipse([cx - R * np.sin(a) - 5, cy - R * np.cos(a) - 5, cx - R * np.sin(a) + 5, cy - R * np.cos(a) + 5], fill=(255, 240, 120))
    for p in spk:
        q = np.radians(p); dr.rectangle([cx - R * np.sin(q) - 4, cy - R * np.cos(q) - 4, cx - R * np.sin(q) + 4, cy - R * np.cos(q) + 4], fill=(200, 200, 210))
    dr.text((40, 30), "gains for a source at 40 deg (up = front, red = negative)", fill=(170, 170, 185))
    X0, X1, Y0, Y1 = 320, 615, 60, 270                       # 2. |rE| over azimuth
    dr.rectangle([X0, Y0, X1, Y1], outline=(60, 60, 75))
    azs = np.arange(0, 361, 2.0)
    curves = [("VBAP 8", [np.linalg.norm(vectors(vbap2d(t, spk), spk)[1]) for t in azs], (255, 170, 70)),
              ("max-rE 8", [np.linalg.norm(vectors(decode_matrix(spk, 'max-rE') @ encode(one, t)[:, 0], spk)[1]) for t in azs], (150, 240, 130)),
              ("max-rE 3", [np.linalg.norm(vectors(decode_matrix(ring(3), 'max-rE') @ encode(one, t)[:, 0], ring(3))[1]) for t in azs], (230, 80, 110)),
              ("basic 8", [np.linalg.norm(vectors(decode_matrix(spk) @ encode(one, t)[:, 0], spk)[1]) for t in azs], (90, 170, 255))]
    for k, (name, v, col) in enumerate(curves):
        pts = [(X0 + (X1 - X0) * t / 360, Y1 - (Y1 - Y0) * r) for t, r in zip(azs, v)]
        dr.line(pts, fill=col, width=2); dr.text((X0 + 5 + k * 74, Y1 + 8), name, fill=col)
    dr.text((X0, 36), "|rE| on a 0..1 scale (1 = sharp) vs source azimuth 0..360", fill=(170, 170, 185))
    s, az = panned_noise()                                    # 3. decoded feeds over time
    env = rms_frames(decode_matrix(spk, "max-rE") @ encode(s, az))
    env = env / env.max()
    X0, Y0, cw, ch = 680, 60, 300 / env.shape[1], 210 / 8
    for i in range(8):
        for j in range(env.shape[1]):
            v = env[i, j]
            dr.rectangle([X0 + j * cw, Y0 + i * ch, X0 + (j + 1) * cw, Y0 + (i + 1) * ch - 2],
                         fill=(int(30 + 200 * v), int(40 + 180 * v ** 2), int(60 + 120 * v)))
        dr.text((X0 - 34, Y0 + i * ch + 6), f"{spk[i]:.0f}", fill=(170, 170, 185))
    dr.text((X0, 36), "8 decoded feeds, noise circling once in 4 s", fill=(170, 170, 185))
    dr.text((X0, Y0 + 220), "time ->", fill=(170, 170, 185))
    if out:
        img.save(out)
    return img


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(0 if selftest() else 1)
    if "--render" in sys.argv:
        p = sys.argv[sys.argv.index("--render") + 1]; render(p); print("wrote", p)
