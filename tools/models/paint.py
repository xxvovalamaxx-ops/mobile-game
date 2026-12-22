"""Painting surfaces by arithmetic: noise in space, strokes, and turning a mesh's
UV page into points that can be painted one by one. Plain numpy, no Blender."""
import struct
import zlib
from concurrent.futures import ThreadPoolExecutor

import numpy as np

F = np.float32
_CORNERS = [(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)]
_GRADS = np.array([(1, 1, 0), (-1, 1, 0), (1, -1, 0), (-1, -1, 0), (1, 0, 1), (-1, 0, 1), (1, 0, -1), (-1, 0, -1),
                   (0, 1, 1), (0, -1, 1), (0, 1, -1), (0, -1, -1), (1, 1, 0), (-1, 1, 0), (0, -1, 1), (0, -1, -1)], F)


def par(fn, *arrays, chunk=200_000, workers=6):
    """Run fn over slices of the first axis in threads; fn returns one array or a dict of arrays."""
    n = len(arrays[0])
    if n <= chunk:
        return fn(*arrays)
    with ThreadPoolExecutor(workers) as pool:
        out = list(pool.map(lambda i: fn(*(a[i:i + chunk] for a in arrays)), range(0, n, chunk)))
    if isinstance(out[0], dict):
        return {k: np.concatenate([o[k] for o in out]) for k in out[0]}
    return np.concatenate(out)


def _hash(x, y, z, seed):
    h = (x.astype(np.uint32) * np.uint32(0x8da6b343)) ^ (y.astype(np.uint32) * np.uint32(0xd8163841)) ^ (z.astype(np.uint32) * np.uint32(0xcb1ab31f))
    h ^= np.uint32((seed * 0x9E3779B1) & 0xFFFFFFFF)
    h ^= h >> np.uint32(13)
    h *= np.uint32(0x5bd1e995)
    h ^= h >> np.uint32(15)
    h *= np.uint32(0x27d4eb2f)
    return h ^ (h >> np.uint32(14))


def _noise(p, seed):
    c = np.floor(p)
    f = (p - c).astype(F)
    c = c.astype(np.int64)
    w = f * f * f * (f * (f * 6 - 15) + 10)
    out = np.zeros(len(p), F)
    for x, y, z in _CORNERS:
        g = _GRADS[_hash(c[:, 0] + x, c[:, 1] + y, c[:, 2] + z, seed) & np.uint32(15)]
        d = g[:, 0] * (f[:, 0] - x) + g[:, 1] * (f[:, 1] - y) + g[:, 2] * (f[:, 2] - z)
        out += d * (w[:, 0] if x else 1 - w[:, 0]) * (w[:, 1] if y else 1 - w[:, 1]) * (w[:, 2] if z else 1 - w[:, 2])
    return out * 1.5


def noise(p, size, seed=0, octaves=1, gain=0.5):
    """Smooth noise about -1..1 whose lumps are `size` across (same unit as p)."""
    out, amp, total = np.zeros(len(p), F), 1.0, 0.0
    for o in range(octaves):
        out += amp * par(lambda q: _noise(q, seed + 31 * o), p / size * 2 ** o)
        total += amp
        amp *= gain
    return out / total ** 0.7


def _cells(p, seed):
    c = np.floor(p)
    f = (p - c).astype(F)
    c = c.astype(np.int64)
    a, b, who = np.full(len(p), 9, F), np.full(len(p), 9, F), np.zeros(len(p), F)
    for x in (-1, 0, 1):
        for y in (-1, 0, 1):
            for z in (-1, 0, 1):
                h = _hash(c[:, 0] + x, c[:, 1] + y, c[:, 2] + z, seed)
                q = np.stack([(h & np.uint32(1023)), (h >> np.uint32(10)) & np.uint32(1023), (h >> np.uint32(20)) & np.uint32(1023)], 1).astype(F) / 1023
                d = ((q * 0.86 + 0.07 + np.array([x, y, z], F) - f) ** 2).sum(1)
                near = d < a
                b = np.where(near, a, np.minimum(b, d))
                who = np.where(near, (h % np.uint32(4093)).astype(F) / 4093, who)
                a = np.where(near, d, a)
    return {"near": np.sqrt(a), "edge": np.sqrt(b) - np.sqrt(a), "id": who}


def cells(p, size, seed=0):
    """Cell noise: distance to the nearest seed, how far from the seam to the next cell, and a number per cell."""
    return par(lambda q: _cells(q, seed), p / size, chunk=100_000)


def step(v, a, b):
    """Smoothstep from a to b, also downwards."""
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def tint(a, b, t):
    """Mix colours: a and b are (3,) or (..., 3), t has one number per point."""
    a, b = np.asarray(a, F), np.asarray(b, F)
    return a + (b - a) * np.asarray(t, F)[..., None]


def strokes(shape, lines, wrap=False):
    """Draw lines [(points in pixels (n, 2) as x, y; widths (n,) in pixels; strength)]. Keeps the strongest."""
    out = np.zeros(shape, F)
    h, w = shape
    for pts, wide, power in lines:
        for i in range(len(pts) - 1):
            a, b, wa, wb = pts[i], pts[i + 1], wide[i], wide[i + 1]
            r = max(wa, wb) + 1.5
            x0, x1 = int(np.floor(min(a[0], b[0]) - r)), int(np.ceil(max(a[0], b[0]) + r)) + 1
            y0, y1 = max(int(np.floor(min(a[1], b[1]) - r)), 0), min(int(np.ceil(max(a[1], b[1]) + r)) + 1, h)
            if not wrap:
                x0, x1 = max(x0, 0), min(x1, w)
            if x1 <= x0 or y1 <= y0:
                continue
            y, x = np.mgrid[y0:y1, x0:x1].astype(F)
            d = b - a
            t = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / max(d @ d, 1e-6), 0, 1)
            gap = np.hypot(x - a[0] - t * d[0], y - a[1] - t * d[1]) - (wa + (wb - wa) * t) * 0.5
            v = np.clip(0.5 - gap, 0, 1) * power
            cols = np.arange(x0, x1) % w
            out[y0:y1, cols] = np.maximum(out[y0:y1, cols], v)
    return out


def raster(uv, values, size):
    """uv (T,3,2) in 0..1, values (T,3,K): what each texel of the page sees. Returns (size,size,K) and a mask."""
    k = values.shape[2]
    page, seen = np.zeros((size * size, k), F), np.zeros(size * size, bool)
    q = uv * size - 0.5
    lo, hi = np.floor(q.min(1)).astype(int), np.ceil(q.max(1)).astype(int) + 1
    span = (hi - lo).max(1)
    area = (q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 2, 0] - q[:, 0, 0]) * (q[:, 1, 1] - q[:, 0, 1])
    done = np.abs(area) < 1e-9
    for box in (4, 8, 16, 32, 64, 128, 256, 512, 1024):
        pick = np.nonzero(~done & (span <= box))[0]
        done[pick] = True
        gy, gx = np.mgrid[0:box, 0:box].reshape(2, -1)
        for part in np.array_split(pick, max(1, len(pick) * box * box // 3_000_000 + 1)):
            if not len(part):
                continue
            x, y = lo[part, 0][:, None] + gx, lo[part, 1][:, None] + gy
            a, b, c = q[part, 0], q[part, 1], q[part, 2]
            w1 = ((x - a[:, :1]) * (c[:, 1:] - a[:, 1:]) - (c[:, :1] - a[:, :1]) * (y - a[:, 1:])) / area[part][:, None]
            w2 = ((b[:, :1] - a[:, :1]) * (y - a[:, 1:]) - (x - a[:, :1]) * (b[:, 1:] - a[:, 1:])) / area[part][:, None]
            hit = (w1 >= -1e-4) & (w2 >= -1e-4) & (w1 + w2 <= 1 + 1e-4) & (x >= 0) & (y >= 0) & (x < size) & (y < size)
            t, j = np.nonzero(hit)
            w1, w2 = w1[t, j][:, None], w2[t, j][:, None]
            v = values[part[t]]
            at = y[t, j] * size + x[t, j]
            page[at] = v[:, 0] * (1 - w1 - w2) + v[:, 1] * w1 + v[:, 2] * w2
            seen[at] = True
    return page.reshape(size, size, k), seen.reshape(size, size)


def bleed(img, mask, rounds=14):
    """Grow the painted islands into the gaps so no seam shows when the texture is made smaller."""
    img, mask = img.copy(), mask.copy()
    if img.ndim == 2:
        return bleed(img[..., None], mask, rounds)[..., 0]
    for i in range(rounds):
        total, count = np.zeros_like(img), np.zeros(mask.shape, F)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            m = np.roll(mask, (dy, dx), (0, 1))
            total += np.roll(img, (dy, dx), (0, 1)) * m[..., None]
            count += m
        new = ~mask & (count > 0)
        img[new] = total[new] / count[new][:, None]
        mask |= new
    if (~mask).any():
        img[~mask] = img[mask].mean(0)
    return img


def shrink(img, n=2):
    h, w = img.shape[0] // n, img.shape[1] // n
    return img.reshape(h, n, w, n, -1).mean((1, 3)).reshape((h, w) + img.shape[2:])


def to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c < 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def png(path, img):
    """img (h, w, 3) in 0..1 with row 0 at the bottom, as UV pages count."""
    a = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)[::-1]
    h, w = a.shape[:2]
    raw = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, -1)], 1).tobytes()
    def part(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress(raw, 7)) + part(b"IEND", b""))
