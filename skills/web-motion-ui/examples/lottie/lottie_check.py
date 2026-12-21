"""Write a Lottie animation by hand, play it with rlottie, and check every frame against our own
reading of the Lottie 1.0 spec (keyframes, cubic-bezier easing, hold keyframes, transforms,
trim paths, opacity, spatial position tangents).

Lottie is JSON: top level `fr` (fps), `ip`/`op` (first frame, frame where it stops or loops),
`w`/`h`, `layers`. An animated property is {"a": 1, "k": [keyframes]}; a keyframe has `t` (frame),
`s` (value), optional `h: 1` (hold) and easing handles `o` (out of this key) and `i` (into the next)
whose x is time and y is value progress on a cubic bezier from (0,0) to (1,1).

    pip install rlottie-python numpy pillow     # rlottie (LGPL-2.1) is only a dependency here
    python3 lottie_check.py --out /tmp/lottie.png [--json /tmp/anim.json]

Each check isolates one layer, renders all frames with rlottie and measures the pixels
(alpha-weighted centroid, second-moment angle, ink area). Exit code 1 if any check fails.
"""
import argparse, copy, io, json, math, os, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw

W = H = 512
FR, IP, OP = 30, 0, 60

EASE = {"o": {"x": [0.42], "y": [0]}, "i": {"x": [0.58], "y": [1]}}  # CSS ease-in-out
LINEAR = {"o": {"x": [0], "y": [0]}, "i": {"x": [1], "y": [1]}}


def static(v):
    return {"a": 0, "k": v}


def anim(keys):
    return {"a": 1, "k": keys}


def transform(p=(0, 0), a=(0, 0), s=(100, 100), r=0, o=100):
    wrap = lambda v: v if isinstance(v, dict) else static(list(v) if isinstance(v, (list, tuple)) else v)
    return {"a": wrap(a), "p": wrap(p), "s": wrap(s), "r": wrap(r), "o": wrap(o)}


def fill(rgb):
    return {"ty": "fl", "c": static(list(rgb) + [1]), "o": static(100), "r": 1}


def stroke(rgb, w):
    return {"ty": "st", "c": static(list(rgb) + [1]), "o": static(100), "w": static(w), "lc": 1, "lj": 1, "ml": 4}


def group(items):
    return {"ty": "gr", "it": items + [{"ty": "tr", **transform()}]}


def layer(ind, name, shapes, ks):
    return {"ddd": 0, "ind": ind, "ty": 4, "nm": name, "sr": 1, "ks": ks, "ao": 0,
            "shapes": shapes, "ip": IP, "op": OP, "st": 0, "bm": 0}


def build():
    red, blue, gold, green, ink, violet = (0.9, 0.2, 0.25), (0.2, 0.4, 0.95), (0.95, 0.7, 0.1), \
        (0.15, 0.7, 0.45), (0.1, 0.1, 0.15), (0.55, 0.3, 0.85)
    L = []
    # 1 eased dot: out and back, so frame 60 equals frame 0 (seamless loop)
    L.append(layer(1, "eased", [group([{"ty": "el", "p": static([0, 0]), "s": static([40, 40])}, fill(red)])],
                   transform(p=anim([{"t": 0, "s": [80, 70], **EASE}, {"t": 30, "s": [432, 70], **LINEAR},
                                     {"t": 60, "s": [80, 70]}]))))
    # 2 hold keyframes: jumps, no motion in between
    L.append(layer(2, "hold", [group([{"ty": "rc", "p": static([0, 0]), "s": static([36, 36]), "r": static(0)}, fill(blue)])],
                   transform(p=anim([{"t": 0, "s": [80, 150], "h": 1}, {"t": 20, "s": [256, 150], "h": 1},
                                     {"t": 40, "s": [432, 150]}]))))
    # 3 rotation about the anchor, a full turn
    L.append(layer(3, "rotate", [group([{"ty": "rc", "p": static([0, 0]), "s": static([170, 18]), "r": static(0)}, fill(ink)])],
                   transform(p=(130, 300), r=anim([{"t": 0, "s": [0], **LINEAR}, {"t": 60, "s": [360]}]))))
    # 4 trim path drawing a ring
    L.append(layer(4, "trim", [group([{"ty": "el", "p": static([0, 0]), "s": static([150, 150])},
                                      {"ty": "tm", "s": static(0), "e": anim([{"t": 0, "s": [0], **LINEAR}, {"t": 60, "s": [100]}]),
                                       "o": static(0), "m": 1}, stroke(green, 14)])],
                   transform(p=(380, 300))))
    # 5 opacity fade with scale pulse
    L.append(layer(5, "fade", [group([{"ty": "el", "p": static([0, 0]), "s": static([60, 60])}, fill(gold)])],
                   transform(p=(256, 300), o=anim([{"t": 0, "s": [100], **LINEAR}, {"t": 60, "s": [0]}]),
                             s=anim([{"t": 0, "s": [100, 100], **EASE}, {"t": 60, "s": [180, 180]}]))))
    # 6 spatial tangents: the dot travels along a curve, not a straight line
    L.append(layer(6, "spatial", [group([{"ty": "el", "p": static([0, 0]), "s": static([30, 30])}, fill(violet)])],
                   transform(p=anim([{"t": 0, "s": [70, 470], "to": [120, -200], "ti": [-120, -200], **LINEAR},
                                     {"t": 60, "s": [442, 470]}]))))
    return {"v": "5.7.0", "fr": FR, "ip": IP, "op": OP, "w": W, "h": H, "nm": "cc-lottie", "ddd": 0,
            "assets": [], "layers": L}


# ---------------------------------------------------------------- our evaluator (from the spec text)
def bez1(a, b, u):  # cubic bezier from 0 to 1 with control points a, b
    return 3 * (1 - u) ** 2 * u * a + 3 * (1 - u) * u * u * b + u ** 3


def ease(o, i, x):
    """Solve bezier_x(u) = x (x clamped to [0, 1], monotone because handle x is in [0, 1]), return y."""
    ox, oy, ix, iy = o["x"][0], o["y"][0], i["x"][0], i["y"][0]
    lo, hi = 0.0, 1.0
    for _ in range(60):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if bez1(ox, ix, m) < x else (lo, m)
    return bez1(oy, iy, (lo + hi) / 2)


def value(prop, f, spatial="arc"):
    if not prop.get("a"):
        return np.array(prop["k"], float)
    ks = prop["k"]
    if f <= ks[0]["t"]:
        return np.array(ks[0]["s"], float)
    for k0, k1 in zip(ks, ks[1:]):
        if k0["t"] <= f < k1["t"]:
            a, b = np.array(k0["s"], float), np.array(k1["s"], float)
            if k0.get("h"):
                return a
            x = (f - k0["t"]) / (k1["t"] - k0["t"])
            y = ease(k0["o"], k0["i"], x)
            if "to" in k0:  # spatial bezier a -> a+to -> b+ti -> b
                c1, c2 = a + np.array(k0["to"], float), b + np.array(k0["ti"], float)
                curve = lambda u: ((1 - u) ** 3 * a + 3 * (1 - u) ** 2 * u * c1 + 3 * (1 - u) * u * u * c2 + u ** 3 * b)
                if spatial == "param":
                    return curve(y)
                us = np.linspace(0, 1, 4001)
                pts = np.array([curve(u) for u in us])
                s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
                return curve(np.interp(y * s[-1], s, us))
            return a + (b - a) * y
    return np.array(ks[-1]["s"], float)


# ---------------------------------------------------------------- rendering + measuring
def render_frames(doc, frames):
    from rlottie_python import LottieAnimation
    with LottieAnimation.from_data(json.dumps(doc)) as an:
        n = an.lottie_animation_get_totalframe()
        imgs = [np.asarray(an.render_pillow_frame(frame_num=f, width=W, height=H).convert("RGBA"), float) / 255
                for f in frames]
    return n, imgs


def only(doc, name):
    d = copy.deepcopy(doc)
    d["layers"] = [l for l in d["layers"] if l["nm"] == name]
    return d


def centroid(img):
    a = img[..., 3]
    ys, xs = np.mgrid[0:H, 0:W] + 0.5
    m = a.sum()
    return np.array([(a * xs).sum() / m, (a * ys).sum() / m]), m


def angle(img):
    a = img[..., 3]
    ys, xs = np.mgrid[0:H, 0:W] + 0.5
    m = a.sum()
    cx, cy = (a * xs).sum() / m, (a * ys).sum() / m
    sxx, syy, sxy = (a * (xs - cx) ** 2).sum(), (a * (ys - cy) ** 2).sum(), (a * (xs - cx) * (ys - cy)).sum()
    return math.degrees(0.5 * math.atan2(2 * sxy, sxx - syy)) % 180


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="lottie_check.png")
    ap.add_argument("--json", default=None, help="also write the animation JSON here")
    a = ap.parse_args()
    doc = build()
    ok = True

    def check(n, cond, msg):
        nonlocal ok
        print(("PASS" if cond else "FAIL"), n, msg)
        ok &= bool(cond)

    frames = list(range(IP, OP))
    req = all(k in doc for k in ("v", "fr", "ip", "op", "w", "h", "layers"))
    nframes, _ = render_frames(doc, [0])
    check(1, req and nframes == OP - IP + 1,
          f"top-level fields present; rlottie reports {nframes} frames for ip {IP}, op {OP} (it counts op itself, "
          f"so a loop whose op frame repeats frame ip shows that pose twice: play ip..op-1)")

    L = {l["nm"]: l for l in doc["layers"]}
    # 2-3 eased position + seamless loop
    _, imgs = render_frames(only(doc, "eased"), frames + [OP])
    errs = [np.linalg.norm(centroid(im)[0] - value(L["eased"]["ks"]["p"], f)) for f, im in zip(frames, imgs)]
    lin = [np.linalg.norm(centroid(im)[0] - (np.array([80, 70]) + (352 * min(f, 60 - f) / 30) * np.array([1, 0])))
           for f, im in zip(frames, imgs)]
    check(2, max(errs) < 0.05 and max(lin) > 20,
          f"eased dot follows our cubic-bezier easing within {max(errs):.4f} px over {len(frames)} frames "
          f"(plain linear would be off by up to {max(lin):.1f} px)")
    d_loop = np.abs(imgs[0] - imgs[-1]).max()
    check(3, d_loop == 0, f"frame {OP} (op) renders identical to frame 0 ({d_loop:.3f} max diff): the loop is seamless")

    # 4 hold keyframes
    _, imgs = render_frames(only(doc, "hold"), frames)
    xs = np.array([centroid(im)[0][0] for im in imgs])
    pred = np.array([value(L["hold"]["ks"]["p"], f)[0] for f in frames])
    jumps = int((np.abs(np.diff(xs)) > 1).sum())
    check(4, np.abs(xs - pred).max() < 0.05 and jumps == 2,
          f"hold keyframes: x within {np.abs(xs - pred).max():.4f} px of prediction, {jumps} jumps (at frames 20 and 40), still in between")

    # 5 rotation: clockwise degrees about the anchor
    _, imgs = render_frames(only(doc, "rotate"), frames)
    errs = []
    for f, im in zip(frames, imgs):
        want = (6 * f) % 180  # screen y down: clockwise on screen = positive atan2 angle
        got = angle(im)
        errs.append(min(abs(got - want), 180 - abs(got - want)))
    cen = max(np.linalg.norm(centroid(im)[0] - np.array([130, 300])) for im in imgs)
    check(5, max(errs) < 0.3 and cen < 0.05,
          f"rotation: bar angle within {max(errs):.3f} deg of 6 deg/frame clockwise, centre stays put ({cen:.4f} px)")

    # 6 trim path: ink grows linearly with the end percentage
    _, imgs = render_frames(only(doc, "trim"), frames)
    ink = np.array([im[..., 3].sum() for im in imgs])
    full = math.pi * 2 * 75 * 14  # ring length x stroke width
    e = np.array([value(L["trim"]["shapes"][0]["it"][1]["e"], f)[0] for f in frames]) / 100
    fit = np.polyfit(e[5:], ink[5:], 1)
    resid = np.abs(np.polyval(fit, e[5:]) - ink[5:]).max() / ink.max()
    check(6, abs(fit[0] / full - 1) < 0.01 and resid < 0.005 and abs(fit[1]) < 10,
          f"trim path: ink = {fit[0]:.0f} x end {fit[1]:+.0f} px (ring area {full:.0f}, slope off by {abs(fit[0]/full-1)*100:.2f}%, "
          f"butt caps so no offset), worst residual {resid*100:.2f}%")

    # 7 opacity + scale
    _, imgs = render_frames(only(doc, "fade"), frames)
    aerr, serr = [], []
    for f, im in zip(frames, imgs):
        o = value(L["fade"]["ks"]["o"], f)[0] / 100
        sc = value(L["fade"]["ks"]["s"], f)[0] / 100
        al = im[..., 3]
        aerr.append(al.max() - o)
        if o > 0.1:
            serr.append(abs(al.sum() / al.max() / (math.pi * (30 * sc) ** 2) - 1))
    check(7, max(abs(x) for x in aerr) <= 4 / 255 and max(serr) < 0.01,
          f"opacity: peak alpha within {max(abs(x) for x in aerr)*255:.1f}/255 of the keyed value "
          f"({'never above it' if max(aerr) <= 0 else 'sometimes above it'}, mean {np.mean(aerr)*255:+.1f}/255); eased scale gives the disc area within {max(serr)*100:.2f}%")

    # 8 spatial tangents: which parametrisation does the player use?
    _, imgs = render_frames(only(doc, "spatial"), frames)
    got = np.array([centroid(im)[0] for im in imgs])
    arc = np.array([value(L["spatial"]["ks"]["p"], f, "arc") for f in frames])
    par = np.array([value(L["spatial"]["ks"]["p"], f, "param") for f in frames])
    ea, ep = np.linalg.norm(got - arc, axis=1).max(), np.linalg.norm(got - par, axis=1).max()
    straight = np.abs(got[:, 1] - 470).max()
    check(8, ea < 3 and ep > 10 and straight > 100,
          f"spatial tangents bend the path ({straight:.0f} px off the straight line); rlottie matches "
          f"{'nearly constant speed along the curve' if ea < ep else 'the raw bezier parameter'} "
          f"(arc-length error {ea:.3f} px, raw-parameter error {ep:.3f} px)")
    spatial_mode = "arc" if ea < ep else "param"

    # 9 the whole composition: every layer at once, sampled frames non-blank and deterministic
    sample = [0, 15, 30, 45]
    _, full_imgs = render_frames(doc, sample)
    _, again = render_frames(doc, sample)
    same = all(np.array_equal(x, y) for x, y in zip(full_imgs, again))
    check(9, same and all(im[..., 3].std() > 0.05 for im in full_imgs),
          "full composition: 4 sampled frames have ink and render byte-identical twice")

    # picture
    pic = picture(doc, full_imgs, sample, got)
    pic.save(a.out)
    if a.json:
        with open(a.json, "w") as fh:
            json.dump(doc, fh, indent=1)
    print(f"lottie_check: {len(doc['layers'])} layers, {OP - IP} frames at {FR} fps, spatial = {spatial_mode} -> {a.out}")
    sys.exit(0 if ok else 1)


def picture(doc, imgs, sample, path):
    tile = 300
    pic = Image.new("RGB", (tile * 4 + 50, tile + 70), (247, 245, 240))
    d = ImageDraw.Draw(pic)
    for k, (f, im) in enumerate(zip(sample, imgs)):
        rgba = (np.clip(im, 0, 1) * 255).astype(np.uint8)
        fr = Image.fromarray(rgba, "RGBA")
        bg = Image.new("RGBA", fr.size, (247, 245, 240, 255))
        bg.alpha_composite(fr)
        bg = bg.resize((tile, tile), Image.LANCZOS)
        x = 10 + k * (tile + 10)
        pic.paste(bg.convert("RGB"), (x, 40))
        sc = tile / W  # measured path of the spatial-tangent dot, drawn as a dotted trail
        for px, py in path[::2]:
            cx, cy = x + px * sc, 40 + py * sc
            d.ellipse([cx - 1, cy - 1, cx + 1, cy + 1], fill=(150, 110, 210))
        d.rectangle([x, 40, x + tile - 1, 40 + tile - 1], outline=(200, 196, 188))
        d.text((x + 4, 18), f"frame {f}", fill=(60, 60, 70))
    return pic


if __name__ == "__main__":
    main()
