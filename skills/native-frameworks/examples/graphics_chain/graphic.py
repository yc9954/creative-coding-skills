"""graphic.py - a small immutable image-chain engine in the style of AsyncGraphics / PixelKit.

AsyncGraphics (Swift, Metal) and its archived predecessor PixelKit cannot run here (no Swift, no
Metal), so this is our own NumPy model of the same idea, written from their READMEs:

  * a Graphic is an immutable RGBA image; every content call makes one and every effect returns a
    NEW Graphic (AsyncGraphics: `let circle = try await Graphic.circle(...)`,
    `try await a.blended(with: b, blendingMode: .multiply, placement: .fill)`)
  * PixelKit-style coordinates: the frame's HEIGHT is 1.0, the origin is the CENTRE and +y is UP,
    so (0, 0.25) is a quarter of the height above the centre whatever the aspect ratio
  * PixelKit-style operators: a & b = b over a, a + b = add, a * b = multiply, a % b = difference
  * placement when two resolutions differ: fit (letterbox, transparent bars), fill (cover, crop),
    center (no scaling) or stretch
  * rendering at 8 or 16 bits per channel (PixelKit: `PixelKit.main.render.bits`)

Colours are straight (not premultiplied) RGBA floats in 0..1. Run `python3 graphic.py --selftest`
for the checks and `python3 graphic.py --out sheet.png` for the gallery picture.
"""
import argparse
import sys

import numpy as np

MODES = ("over", "add", "multiply", "screen", "difference", "minimum", "maximum", "subtract")
PLACEMENTS = ("fit", "fill", "center", "stretch")


def _rgba(c):
    c = tuple(float(v) for v in c)
    if len(c) == 3:
        c += (1.0,)
    if len(c) != 4:
        raise ValueError("colour needs 3 or 4 components")
    return np.array(c, dtype=np.float32)


def _grid(w, h):
    """PixelKit coordinates of every pixel centre: u right, v up, height == 1, origin centre."""
    xs = (np.arange(w, dtype=np.float32) + 0.5 - w / 2) / h
    ys = -(np.arange(h, dtype=np.float32) + 0.5 - h / 2) / h
    return np.meshgrid(xs, ys)


def _mask_fill(mask, color, background, w, h):
    px = np.empty((h, w, 4), np.float32)
    px[:] = _rgba(background)
    m = mask[..., None]
    px[:] = px * (1 - m) + _rgba(color) * m
    return px


class Graphic:
    """Immutable RGBA image. Build with the class methods, transform with the effect methods."""

    __slots__ = ("_px",)

    def __init__(self, px):
        px = np.ascontiguousarray(px, dtype=np.float32)
        if px.ndim != 3 or px.shape[2] != 4:
            raise ValueError("pixels must be H x W x 4")
        px = np.clip(px, 0.0, 1.0)
        px.setflags(write=False)
        object.__setattr__(self, "_px", px)

    def __setattr__(self, *_):
        raise AttributeError("Graphic is immutable; effects return a new Graphic")

    # ---- inspection -------------------------------------------------------------------------
    @property
    def resolution(self):
        return (self._px.shape[1], self._px.shape[0])

    @property
    def pixels(self):
        return self._px  # read-only view

    def pixel(self, u, v):
        """Colour at a PixelKit coordinate (nearest pixel)."""
        w, h = self.resolution
        x = int(np.clip(np.floor(u * h + w / 2), 0, w - 1))
        y = int(np.clip(np.floor(h / 2 - v * h), 0, h - 1))
        return self._px[y, x].copy()

    def rendered(self, bits=8):
        """Quantised integer pixels, uint8 (bits=8) or uint16 (bits=16)."""
        if bits == 8:
            return np.round(self._px * 255).astype(np.uint8)
        if bits == 16:
            return np.round(self._px * 65535).astype(np.uint16)
        raise ValueError("bits must be 8 or 16")

    def image(self, background=None):
        from PIL import Image
        g = self if background is None else Graphic.color(background, self.resolution) & self
        return Image.fromarray(g.rendered(8), "RGBA")

    # ---- content ------------------------------------------------------------------------------
    @classmethod
    def color(cls, color, resolution):
        w, h = resolution
        px = np.empty((h, w, 4), np.float32)
        px[:] = _rgba(color)
        return cls(px)

    @classmethod
    def circle(cls, radius, resolution, position=(0.0, 0.0), color=(1, 1, 1, 1),
               background=(0, 0, 0, 0), softness=None):
        w, h = resolution
        u, v = _grid(w, h)
        d = np.hypot(u - position[0], v - position[1])
        edge = (1.0 / h) if softness is None else max(softness, 1e-6)
        mask = np.clip((radius - d) / edge + 0.5, 0, 1)
        return cls(_mask_fill(mask, color, background, w, h))

    @classmethod
    def rectangle(cls, size, resolution, position=(0.0, 0.0), color=(1, 1, 1, 1),
                  background=(0, 0, 0, 0)):
        w, h = resolution
        u, v = _grid(w, h)
        inside = (np.abs(u - position[0]) <= size[0] / 2) & (np.abs(v - position[1]) <= size[1] / 2)
        return cls(_mask_fill(inside.astype(np.float32), color, background, w, h))

    @classmethod
    def gradient(cls, colors, resolution, direction="vertical"):
        """Linear (bottom to top / left to right) or radial gradient through 2+ colours."""
        w, h = resolution
        u, v = _grid(w, h)
        if direction == "vertical":
            t = v + 0.5
        elif direction == "horizontal":
            t = u / (w / h) + 0.5
        elif direction == "radial":
            t = np.hypot(u, v) / 0.5
        else:
            raise ValueError("direction: vertical, horizontal or radial")
        t = np.clip(t, 0, 1) * (len(colors) - 1)
        stops = np.stack([_rgba(c) for c in colors])
        i = np.minimum(t.astype(int), len(colors) - 2)
        f = (t - i)[..., None]
        return cls(stops[i] * (1 - f) + stops[i + 1] * f)

    @classmethod
    def noise(cls, resolution, seed=0, octaves=4, scale=4.0, colored=False):
        """Value noise, seeded. scale = cells per frame height at the first octave."""
        w, h = resolution
        rng = np.random.default_rng(seed)
        u, v = _grid(w, h)
        chans = 3 if colored else 1
        out = np.zeros((h, w, chans), np.float32)
        amp, total = 1.0, 0.0
        for o in range(octaves):
            s = scale * (2 ** o)
            gx, gy = (u - u.min()) * s, (v - v.min()) * s
            nx, ny = int(gx.max()) + 2, int(gy.max()) + 2
            lattice = rng.random((ny, nx, chans), dtype=np.float32)
            x0, y0 = gx.astype(int), gy.astype(int)
            fx, fy = gx - x0, gy - y0
            fx, fy = (fx * fx * (3 - 2 * fx))[..., None], (fy * fy * (3 - 2 * fy))[..., None]
            a, b = lattice[y0, x0], lattice[y0, x0 + 1]
            c, d = lattice[y0 + 1, x0], lattice[y0 + 1, x0 + 1]
            out += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy)
            total += amp
            amp *= 0.5
        out /= total
        if not colored:
            out = np.repeat(out, 3, axis=2)
        return cls(np.concatenate([out, np.ones((h, w, 1), np.float32)], axis=2))

    # ---- placement and blending -------------------------------------------------------------
    def placed(self, resolution, placement="fit"):
        """Resample this graphic onto another resolution (bilinear), transparent outside."""
        if placement not in PLACEMENTS:
            raise ValueError(f"placement must be one of {PLACEMENTS}")
        sw, sh = self.resolution
        w, h = resolution
        if (sw, sh) == (w, h):
            return self
        if placement == "stretch":
            kx, ky = sw / w, sh / h
        else:
            k = {"fit": min(w / sw, h / sh), "fill": max(w / sw, h / sh), "center": 1.0}[placement]
            kx = ky = 1.0 / k
        xs = (np.arange(w) + 0.5 - w / 2) * kx + sw / 2 - 0.5
        ys = (np.arange(h) + 0.5 - h / 2) * ky + sh / 2 - 0.5
        X, Y = np.meshgrid(xs, ys)
        inside = (X >= -0.5) & (X <= sw - 0.5) & (Y >= -0.5) & (Y <= sh - 0.5)
        X, Y = np.clip(X, 0, sw - 1), np.clip(Y, 0, sh - 1)
        x0, y0 = np.floor(X).astype(int), np.floor(Y).astype(int)
        x1, y1 = np.minimum(x0 + 1, sw - 1), np.minimum(y0 + 1, sh - 1)
        fx, fy = (X - x0)[..., None], (Y - y0)[..., None]
        p = self._px
        out = (p[y0, x0] * (1 - fx) + p[y0, x1] * fx) * (1 - fy) + (p[y1, x0] * (1 - fx) + p[y1, x1] * fx) * fy
        out[~inside] = 0.0
        return Graphic(out)

    def blended(self, other, mode="over", placement="fit"):
        """Blend `other` (the top layer) onto self. `over` is Porter-Duff source-over; the other
        modes combine RGB channel by channel and then sit over self by the top layer's alpha."""
        if mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}")
        top = other.placed(self.resolution, placement)._px
        a, b = self._px, top
        ta = b[..., 3:4]
        if mode == "over":
            ba = a[..., 3:4]
            out_a = ta + ba * (1 - ta)
            rgb = np.where(out_a > 0, (b[..., :3] * ta + a[..., :3] * ba * (1 - ta)) / np.maximum(out_a, 1e-8), 0)
            return Graphic(np.concatenate([rgb, out_a], axis=2))
        x, y = a[..., :3], b[..., :3]
        f = {"add": x + y, "multiply": x * y, "screen": 1 - (1 - x) * (1 - y),
             "difference": np.abs(x - y), "minimum": np.minimum(x, y), "maximum": np.maximum(x, y),
             "subtract": x - y}[mode]
        rgb = x * (1 - ta) + np.clip(f, 0, 1) * ta
        alpha = a[..., 3:4] + ta * (1 - a[..., 3:4])
        return Graphic(np.concatenate([rgb, alpha], axis=2))

    # PixelKit-style operators: left operand is the bottom layer
    def __and__(self, other):
        return self.blended(other, "over")

    def __add__(self, other):
        return self.blended(other, "add")

    def __mul__(self, other):
        return self.blended(other, "multiply")

    def __mod__(self, other):
        return self.blended(other, "difference")

    # ---- effects ------------------------------------------------------------------------------
    def blurred(self, radius):
        """Separable Gaussian blur; radius in PixelKit units (fraction of the height)."""
        sigma = radius * self.resolution[1] / 2.0
        if sigma <= 0:
            return self
        n = int(np.ceil(3 * sigma))
        k = np.exp(-0.5 * (np.arange(-n, n + 1) / sigma) ** 2).astype(np.float32)
        k /= k.sum()
        p = self._px
        rgb = p[..., :3] * p[..., 3:4]  # blur premultiplied so transparent pixels don't darken edges
        stack = np.concatenate([rgb, p[..., 3:4]], axis=2)
        for axis in (0, 1):
            pad = [(0, 0)] * 3
            pad[axis] = (n, n)
            q = np.pad(stack, pad, mode="edge")
            acc = np.zeros_like(stack)
            for i, kv in enumerate(k):
                sl = [slice(None)] * 3
                sl[axis] = slice(i, i + stack.shape[axis])
                acc += kv * q[tuple(sl)]
            stack = acc
        a = stack[..., 3:4]
        rgb = np.where(a > 1e-6, stack[..., :3] / np.maximum(a, 1e-6), 0)
        return Graphic(np.concatenate([rgb, a], axis=2))

    def levels(self, brightness=1.0, contrast=0.0, gamma=1.0, opacity=1.0, inverted=False):
        p = self._px.copy()
        rgb = p[..., :3]
        if inverted:
            rgb = 1 - rgb
        rgb = (rgb - 0.5) * (1 + contrast) + 0.5
        rgb = np.clip(rgb * brightness, 0, 1) ** (1.0 / gamma)
        p[..., :3] = rgb
        p[..., 3] *= opacity
        return Graphic(p)

    def pixelated(self, cells):
        """Average blocks so the frame height holds `cells` blocks."""
        w, h = self.resolution
        s = max(1, int(round(h / cells)))
        p = self._px
        H, W = (h // s) * s, (w // s) * s
        blocks = p[:H, :W].reshape(H // s, s, W // s, s, 4).mean(axis=(1, 3))
        out = p.copy()
        out[:H, :W] = np.repeat(np.repeat(blocks, s, axis=0), s, axis=1)
        return Graphic(out)

    def edge(self, strength=4.0):
        """Sobel edge magnitude of the luminance, as white-on-black with the source alpha."""
        p = self._px
        lum = p[..., :3] @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        q = np.pad(lum, 1, mode="edge")
        gx = (q[:-2, 2:] + 2 * q[1:-1, 2:] + q[2:, 2:]) - (q[:-2, :-2] + 2 * q[1:-1, :-2] + q[2:, :-2])
        gy = (q[2:, :-2] + 2 * q[2:, 1:-1] + q[2:, 2:]) - (q[:-2, :-2] + 2 * q[:-2, 1:-1] + q[:-2, 2:])
        m = np.clip(np.hypot(gx, gy) * strength / 4, 0, 1)
        return Graphic(np.dstack([m, m, m, p[..., 3]]))

    def kaleidoscope(self, divisions=6, mirror=True):
        """Fold the angle around the centre into one wedge and sample it back."""
        w, h = self.resolution
        u, v = _grid(w, h)
        r, a = np.hypot(u, v), np.arctan2(v, u)
        wedge = 2 * np.pi / divisions
        a = np.mod(a, wedge)
        if mirror:
            a = np.where(a > wedge / 2, wedge - a, a)
        su, sv = r * np.cos(a), r * np.sin(a)
        x = np.clip(np.floor(su * h + w / 2), 0, w - 1).astype(int)
        y = np.clip(np.floor(h / 2 - sv * h), 0, h - 1).astype(int)
        return Graphic(self._px[y, x])

    def offset(self, du, dv):
        """Translate in PixelKit units (+dv moves up); wraps around the frame."""
        w, h = self.resolution
        return Graphic(np.roll(self._px, (int(round(-dv * h)), int(round(du * h))), axis=(0, 1)))


# ---------------------------------------------------------------------------------------------
def rgb_venn(res):
    """Three soft circles screen-blended into a colour Venn diagram (centred, y up)."""
    g = Graphic.color((0.04, 0.04, 0.06, 1), res)
    for ang, col in ((90, (1, 0.15, 0.2)), (210, (0.1, 0.9, 0.3)), (330, (0.2, 0.35, 1))):
        t = np.radians(ang)
        c = Graphic.circle(0.22, res, position=(0.13 * np.cos(t), 0.13 * np.sin(t)), color=col)
        g = g.blended(c, "screen")
    return g


def gallery_sheet(path, size=360):
    from PIL import Image, ImageDraw
    res = (size, size)
    venn = rgb_venn(res)
    glow = venn.kaleidoscope(8).blurred(0.04)
    p2 = (venn.kaleidoscope(8) + glow.levels(brightness=0.8))
    noise = Graphic.noise(res, seed=3, octaves=5, scale=3, colored=True)
    p3 = (noise.pixelated(24).edge(6) * Graphic.gradient([(1, 0.4, 0.1), (0.2, 0.6, 1)], res))
    p3 = p3 % venn.levels(opacity=0.6)
    panels = [("circles, screen", venn), ("kaleidoscope + blur glow", p2), ("noise > pixelate > edge * grad", p3)]
    pad, top = 12, 30
    sheet = Image.new("RGB", (pad + len(panels) * (size + pad), size + top + pad), (18, 18, 22))
    d = ImageDraw.Draw(sheet)
    for i, (label, g) in enumerate(panels):
        x = pad + i * (size + pad)
        sheet.paste(g.image(background=(0, 0, 0, 1)).convert("RGB"), (x, top))
        d.text((x, 9), label, fill=(220, 220, 225))
    sheet.save(path)
    return sheet


def selftest():
    fails = []

    def check(name, cond, detail=""):
        print(("OK   " if cond else "FAIL ") + name + (f"  ({detail})" if detail else ""))
        if not cond:
            fails.append(name)

    res = (64, 64)
    A = Graphic.color((0.6, 0.4, 0.2, 1), res)
    B = Graphic.color((0.5, 0.5, 1.0, 1), res)
    exp = {"add": (1.0, 0.9, 1.0), "multiply": (0.3, 0.2, 0.2), "screen": (0.8, 0.7, 1.0),
           "difference": (0.1, 0.1, 0.8), "minimum": (0.5, 0.4, 0.2), "subtract": (0.1, 0.0, 0.0)}
    for m, e in exp.items():
        got = A.blended(B, m).pixel(0, 0)[:3]
        check(f"blend {m} on constants", np.allclose(got, e, atol=1e-5), f"{np.round(got, 3)}")
    half = Graphic.color((1, 0, 0, 0.5), res)
    got = (Graphic.color((0, 0, 1, 1), res) & half).pixel(0, 0)
    check("over with 50% alpha", np.allclose(got, (0.5, 0, 0.5, 1), atol=1e-5), f"{np.round(got, 3)}")
    check("operators = modes", np.array_equal((A + B).pixels, A.blended(B, "add").pixels)
          and np.array_equal((A * B).pixels, A.blended(B, "multiply").pixels)
          and np.array_equal((A % B).pixels, A.blended(B, "difference").pixels))

    wide = Graphic.color((1, 1, 1, 1), (128, 64))
    base = Graphic.color((0, 0, 0, 1), res)
    fit = base.blended(wide, "over", "fit")
    fill = base.blended(wide, "over", "fill")
    check("fit letterboxes a 2:1 top layer (top/bottom bars stay base)",
          fit.pixel(0, 0.45)[0] == 0 and fit.pixel(0, 0)[0] == 1)
    check("fill covers the frame", float(fill.pixels[..., 0].min()) == 1.0)
    tall_stripe = Graphic.rectangle((0.5, 1.0), (128, 64), color=(1, 1, 1, 1))  # middle quarter of a 2:1
    check("fill crops the sides (centre stripe widens)",
          fill.pixel(0, 0)[0] == 1 and base.blended(tall_stripe, "over", "fill").pixel(0.3, 0)[0] == 0)

    dot = Graphic.circle(0.1, res, position=(0, 0.25), color=(1, 1, 1, 1))
    ys, xs = np.nonzero(dot.pixels[..., 3] > 0.5)
    check("y is up: circle at v=+0.25 lands in the upper half", ys.mean() < res[1] / 2, f"row {ys.mean():.1f}")
    check("height is 1: radius 0.1 spans ~0.2 of the height", abs((ys.max() - ys.min() + 1) / 64 - 0.2) < 0.04)
    wide_dot = Graphic.circle(0.25, (200, 100))
    _, wx = np.nonzero(wide_dot.pixels[..., 3] > 0.5)
    check("origin is the centre on a 2:1 frame", abs(wx.mean() - 99.5) < 0.6, f"col {wx.mean():.2f}")

    flat = Graphic.color((0.3, 0.6, 0.9, 1), res)
    check("blur keeps a flat colour flat", np.allclose(flat.blurred(0.1).pixels, flat.pixels, atol=1e-5))
    c = Graphic.circle(0.05, res, background=(0, 0, 0, 1)).blurred(0.08)
    p = c.pixels[..., 0]
    check("blur is symmetric", np.allclose(p, p[::-1, :], atol=1e-5) and np.allclose(p, p[:, ::-1], atol=1e-5))
    check("blur spreads energy", float(p.max()) < 1.0 and float(p[32, 40]) > 0.0)

    grad = Graphic.gradient([(0, 0, 0), (1, 1, 1)], (8, 4096))
    n8 = len(np.unique(grad.rendered(8)[..., 0]))
    n16 = len(np.unique(grad.rendered(16)[..., 0]))
    check("16-bit render keeps more levels than 8-bit", n8 <= 256 < n16, f"{n8} vs {n16} levels")

    before = A.pixels.copy()
    _ = A.levels(brightness=0.2).blurred(0.1).kaleidoscope(5) + B
    immut = np.array_equal(A.pixels, before)
    try:
        A.pixels[0, 0, 0] = 0.0
        immut = False
    except ValueError:
        pass
    try:
        A._px = None
        immut = False
    except AttributeError:
        pass
    check("graphics are immutable", immut)

    n1 = Graphic.noise(res, seed=5)
    check("noise: same seed same pixels, other seed differs",
          np.array_equal(n1.pixels, Graphic.noise(res, seed=5).pixels)
          and not np.array_equal(n1.pixels, Graphic.noise(res, seed=6).pixels))
    k = Graphic.noise((96, 96), seed=1).kaleidoscope(6)
    rot = k.pixels[..., 0]
    u, v = 0.3, 0.1
    t = np.radians(60)
    check("kaleidoscope repeats every wedge",
          np.allclose(k.pixel(u, v), k.pixel(u * np.cos(t) - v * np.sin(t), u * np.sin(t) + v * np.cos(t)), atol=0.08)
          and rot.std() > 0.02)
    px = Graphic.noise(res, seed=2).pixelated(8).pixels
    check("pixelate makes 8x8 blocks", np.all(px[:8, :8] == px[0, 0]) and len(np.unique(px[..., 0])) <= 64)
    e = Graphic.rectangle((0.5, 0.5), res, background=(0, 0, 0, 1)).edge()
    check("edge lights the rectangle outline only", e.pixel(0, 0)[0] == 0 and e.pixel(0.25, 0)[0] > 0.5)
    for bad in (lambda: A.blended(B, "burn"), lambda: A.placed((10, 10), "tile"), lambda: A.rendered(12)):
        try:
            bad()
            check("refuses bad arguments", False)
            break
        except ValueError:
            pass
    else:
        check("refuses bad arguments", True)

    venn = rgb_venn((120, 120))
    check("gallery picture not blank", float(venn.pixels[..., :3].std()) > 0.1)
    check("venn centre is near white (screen of R, G, B)", float(venn.pixel(0, 0)[:3].min()) > 0.8,
          f"{np.round(venn.pixel(0, 0)[:3], 2)}")
    print(f"{len(fails)} failed")
    return 1 if fails else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--out", help="write the 3-panel gallery sheet here")
    ap.add_argument("--size", type=int, default=360)
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.out:
        gallery_sheet(a.out, a.size)
        print("wrote", a.out)
    if not (a.selftest or a.out):
        ap.print_help()
