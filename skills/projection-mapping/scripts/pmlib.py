"""Small, dependency-light projection-mapping toolkit (numpy only; Pillow for I/O in examples).

homography(src, dst)      normalized DLT, 4+ point pairs -> 3x3 H with dst ~ H @ src
apply_h(H, pts)           map Nx2 points
warp_to_output(img, H, out_w, out_h)   render content (content-space image) into projector space
css_matrix3d(H)           CSS transform for corner-pinning a DOM element (transform-origin: 0 0)
blend_weights(x, p, a, gamma)          Paul Bourke edge-blend ramp with gamma compensation
graycode_patterns(w, h) / graycode_decode(...)   structured-light correspondences projector<->camera
ransac_homography(...)    robust fit for noisy correspondences
"""
import numpy as np


def _normalize(pts):
    pts = np.asarray(pts, float)
    c = pts.mean(0)
    s = np.sqrt(2) / np.mean(np.linalg.norm(pts - c, axis=1))
    T = np.array([[s, 0, -s * c[0]], [0, s, -s * c[1]], [0, 0, 1]])
    return (np.c_[pts, np.ones(len(pts))] @ T.T)[:, :2], T


def homography(src, dst):
    """Least-squares homography (Hartley-normalized DLT). src, dst: Nx2, N >= 4."""
    a, Ta = _normalize(src)
    b, Tb = _normalize(dst)
    rows = []
    for (x, y), (u, v) in zip(a, b):
        rows.append([-x, -y, -1, 0, 0, 0, u * x, u * y, u])
        rows.append([0, 0, 0, -x, -y, -1, v * x, v * y, v])
    _, _, vt = np.linalg.svd(np.asarray(rows))
    Hn = vt[-1].reshape(3, 3)
    H = np.linalg.inv(Tb) @ Hn @ Ta
    return H / H[2, 2]


def apply_h(H, pts):
    p = np.c_[np.asarray(pts, float), np.ones(len(pts))] @ H.T
    return p[:, :2] / p[:, 2:3]


def warp_to_output(img, H, out_w, out_h, background=0):
    """img: HxWxC float/uint8 in content space. H maps content px -> output px.
    Inverse-maps every output pixel and samples bilinearly (what a GPU corner-pin does)."""
    img = np.asarray(img, float)
    if img.ndim == 2:
        img = img[..., None]
    Hi = np.linalg.inv(H)
    ys, xs = np.mgrid[0:out_h, 0:out_w]
    src = apply_h(Hi, np.c_[xs.ravel() + 0.5, ys.ravel() + 0.5]) - 0.5
    sx, sy = src[:, 0], src[:, 1]
    h, w = img.shape[:2]
    inside = (sx >= 0) & (sy >= 0) & (sx <= w - 1) & (sy <= h - 1)
    x0 = np.clip(np.floor(sx).astype(int), 0, w - 2); y0 = np.clip(np.floor(sy).astype(int), 0, h - 2)
    fx = np.clip(sx - x0, 0, 1)[:, None]; fy = np.clip(sy - y0, 0, 1)[:, None]
    top = img[y0, x0] * (1 - fx) + img[y0, x0 + 1] * fx
    bot = img[y0 + 1, x0] * (1 - fx) + img[y0 + 1, x0 + 1] * fx
    out = top * (1 - fy) + bot * fy
    out[~inside] = background
    return out.reshape(out_h, out_w, -1)


def css_matrix3d(H):
    """CSS matrix3d (column-major) for an element whose own pixel box is the content space.
    Use with `transform-origin: 0 0; transform: matrix3d(...)`."""
    H = H / H[2, 2]
    m = [H[0, 0], H[1, 0], 0, H[2, 0],
         H[0, 1], H[1, 1], 0, H[2, 1],
         0, 0, 1, 0,
         H[0, 2], H[1, 2], 0, H[2, 2]]
    return 'matrix3d(' + ','.join(f'{v:.10g}' for v in m) + ')'


def blend_weights(x, p=2.0, a=0.5, gamma=2.2):
    """Edge-blend ramp after Paul Bourke. x in [0,1] across the overlap (0 = start of overlap on the
    projector that fades IN). Returns the pixel multiplier (already gamma-compensated)."""
    x = np.clip(np.asarray(x, float), 0, 1)
    f = np.where(x < 0.5, a * (2 * x) ** p, 1 - (1 - a) * (2 * (1 - x)) ** p)
    return f ** (1.0 / gamma)


def _gray(n):
    return n ^ (n >> 1)


def graycode_patterns(w, h):
    """Column and row Gray-code bit-planes (MSB first) plus their inverses.
    Returns list of (kind, bit, inverted, image uint8 HxW)."""
    pats = []
    for kind, size in (('col', w), ('row', h)):
        bits = int(np.ceil(np.log2(size)))
        idx = np.arange(size)
        g = _gray(idx)
        for b in range(bits - 1, -1, -1):
            line = ((g >> b) & 1).astype(np.uint8) * 255
            img = np.tile(line, (h, 1)) if kind == 'col' else np.tile(line[:, None], (1, w))
            pats.append((kind, b, False, img))
            pats.append((kind, b, True, 255 - img))
    return pats


def graycode_decode(captures, patterns, min_contrast=20):
    """captures: list of camera images (float, same order as patterns). Returns (col, row, valid) per camera pixel."""
    out = {}
    valid = None
    for kind in ('col', 'row'):
        planes = [(p[1], c) for p, c in zip(patterns, captures) if p[0] == kind and not p[2]]
        inv = {p[1]: c for p, c in zip(patterns, captures) if p[0] == kind and p[2]}
        code = None
        for b, img in planes:
            diff = img - inv[b]
            bit = (diff > 0).astype(np.int64)
            ok = np.abs(diff) >= min_contrast
            valid = ok if valid is None else (valid & ok)
            code = bit if code is None else (code << 1) | bit
        # gray -> binary
        n = code.copy(); shift = code >> 1
        while shift.any():
            n ^= shift; shift >>= 1
        out[kind] = n
    return out['col'], out['row'], valid


def ransac_homography(src, dst, iters=500, thresh=1.5, seed=0):
    rng = np.random.default_rng(seed)
    src = np.asarray(src, float); dst = np.asarray(dst, float)
    best = None
    for _ in range(iters):
        i = rng.choice(len(src), 4, replace=False)
        try:
            H = homography(src[i], dst[i])
        except np.linalg.LinAlgError:
            continue
        err = np.linalg.norm(apply_h(H, src) - dst, axis=1)
        inl = err < thresh
        if best is None or inl.sum() > best.sum():
            best = inl
    return homography(src[best], dst[best]), best
