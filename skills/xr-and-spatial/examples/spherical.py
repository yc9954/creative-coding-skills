"""Shared spherical-image math (numpy). Conventions (right-handed, +y up, front = +z):
  direction d = (cos(lat) sin(lon), sin(lat), cos(lat) cos(lon)); lon in [-pi, pi) grows to the right (+x).
  Equirect pixel (u, v): lon = 2*pi*(u+0.5)/W - pi, lat = pi/2 - pi*(v+0.5)/H  (top row = up).
  Cube faces: F(+z) R(+x) B(-z) L(-x) U(+y) D(-y); face image x -> 'right', y -> 'down'."""
import numpy as np

# name: (forward, right, up) - face pixel (a, b) in [-1, 1]^2 looks along forward + a*right - b*up
FACES = {"F": ((0, 0, 1), (1, 0, 0), (0, 1, 0)), "R": ((1, 0, 0), (0, 0, -1), (0, 1, 0)),
         "B": ((0, 0, -1), (-1, 0, 0), (0, 1, 0)), "L": ((-1, 0, 0), (0, 0, 1), (0, 1, 0)),
         "U": ((0, 1, 0), (1, 0, 0), (0, 0, -1)), "D": ((0, -1, 0), (1, 0, 0), (0, 0, 1))}
FACES = {k: tuple(np.array(v, float) for v in b) for k, b in FACES.items()}


def lonlat_to_dir(lon, lat):
    return np.stack([np.cos(lat) * np.sin(lon), np.sin(lat), np.cos(lat) * np.cos(lon)], -1)


def dir_to_lonlat(d):
    d = d / np.linalg.norm(d, axis=-1, keepdims=True)
    return np.arctan2(d[..., 0], d[..., 2]), np.arcsin(np.clip(d[..., 1], -1, 1))


def equirect_dirs(W, H):
    u, v = np.meshgrid(np.arange(W) + 0.5, np.arange(H) + 0.5)
    return lonlat_to_dir(2 * np.pi * u / W - np.pi, np.pi / 2 - np.pi * v / H)


def face_dirs(face, N):
    fwd, right, up = FACES[face]
    a, b = np.meshgrid((np.arange(N) + 0.5) / N * 2 - 1, (np.arange(N) + 0.5) / N * 2 - 1)
    d = fwd + a[..., None] * right - b[..., None] * up
    return d / np.linalg.norm(d, axis=-1, keepdims=True)


def bilinear(img, x, y, wrap_x=False):
    """Sample img (H, W, C) at float pixel coords (pixel centres at i + 0.5). Clamp y; wrap or clamp x."""
    H, W = img.shape[:2]
    x, y = x - 0.5, y - 0.5
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - x0)[..., None], (y - y0)[..., None]
    xs = [np.mod(x0, W), np.mod(x0 + 1, W)] if wrap_x else [np.clip(x0, 0, W - 1), np.clip(x0 + 1, 0, W - 1)]
    ys = [np.clip(y0, 0, H - 1), np.clip(y0 + 1, 0, H - 1)]
    return ((img[ys[0], xs[0]] * (1 - fx) + img[ys[0], xs[1]] * fx) * (1 - fy)
            + (img[ys[1], xs[0]] * (1 - fx) + img[ys[1], xs[1]] * fx) * fy)


def sample_equirect(eq, d):
    H, W = eq.shape[:2]
    lon, lat = dir_to_lonlat(d)
    return bilinear(eq, (lon + np.pi) / (2 * np.pi) * W, (np.pi / 2 - lat) / np.pi * H, wrap_x=True)


def sample_cubemap(faces, d):
    """faces: dict name -> (N, N, C). Picks the face by the dominant axis of d."""
    N = next(iter(faces.values())).shape[0]
    out = np.zeros(d.shape[:-1] + (next(iter(faces.values())).shape[2],))
    ax, sgn = np.argmax(np.abs(d), -1), np.sign(np.take_along_axis(d, np.argmax(np.abs(d), -1)[..., None], -1)[..., 0])
    for name, (fwd, right, up) in FACES.items():
        k = int(np.argmax(np.abs(fwd)))
        m = (ax == k) & (sgn == fwd[k])
        if not m.any():
            continue
        dm = d[m]; den = dm @ fwd
        a, b = (dm @ right) / den, -(dm @ up) / den
        out[m] = bilinear(faces[name], (a + 1) / 2 * N, (b + 1) / 2 * N)
    return out


def scene(d):
    """Analytic test environment as a function of view direction -> linear RGB in 0..1:
    sky gradient, sun, soft-checker ground, coloured markers at the six cube axes, latitude lines."""
    lon, lat = dir_to_lonlat(d)
    t = np.clip(d[..., 1], 0, 1)[..., None]
    sky = (1 - t) * np.array([0.85, 0.9, 1.0]) + t * np.array([0.15, 0.35, 0.8])
    gx, gz = d[..., 0] / np.minimum(d[..., 1], -1e-3), d[..., 2] / np.minimum(d[..., 1], -1e-3)
    chk = 0.5 + 0.5 * np.tanh(4 * np.sin(np.pi * gx) * np.sin(np.pi * gz))
    ground = (0.25 + 0.5 * chk)[..., None] * np.array([0.55, 0.5, 0.4])
    col = np.where((d[..., 1] < 0)[..., None], ground, sky)
    sun = np.exp(-np.sum((d - lonlat_to_dir(0.6, 0.5)) ** 2, -1) / 0.004)[..., None]
    col = col + sun * np.array([1.0, 0.85, 0.5])
    marks = {(0, 0, 1): (1, 0.1, 0.1), (1, 0, 0): (0.1, 0.8, 0.1), (0, 0, -1): (0.1, 0.3, 1),
             (-1, 0, 0): (1, 0.9, 0.1), (0, 1, 0): (1, 1, 1), (0, -1, 0): (0.9, 0.2, 0.9)}
    for v, c in marks.items():
        w = np.exp(-np.sum((d - np.array(v, float)) ** 2, -1) / 0.01)[..., None]
        col = col * (1 - w) + w * np.array(c)
    dist = np.abs(((np.degrees(lat) + 7.5) % 15) - 7.5)             # soft lines every 15 deg of latitude
    line = np.exp(-(dist / 0.35) ** 2)[..., None]
    return np.clip(col * (1 - 0.4 * line), 0, 1)
