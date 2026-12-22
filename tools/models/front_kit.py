"""What the scripts for the clinic's street side share (front_wall.py, front_stone.py, front_ground.py ...).

Where everything stands, noise, the light of an overcast sky past whatever hangs over a point, worn blocks
of concrete, moss that lies over an edge, and files. Godot metres, Y up. Needs only numpy.
"""
import json
import math
import os
import struct
import subprocess
import zlib

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "models", "own", "front")
TEX = os.path.join(ROOT, "assets", "textures")
SCANS = os.environ.get("FRONT_SCANS", os.path.join(ROOT, "tools", "models", "_scans"))      # 2k scans, see tools/fetch_assets.py

FACE = 14.1                                 # z of the street wall
BACK = 13.925                               # as far back as a window can stand: the rooms' own plaster is behind it
# Openings: centre x, sill y, head y, how much sky the room behind still gets.
LOW = [(1.95, 0.98, 2.42), (7.75, 0.98, 2.42), (11.35, 0.98, 2.42), (14.35, 0.98, 2.42)]
HIGH = [(1.95, 3.92, 5.62), (4.75, 3.92, 5.62), (7.75, 3.92, 5.62), (11.35, 3.92, 5.62), (14.35, 3.92, 5.62)]
WIN = 0.75                                  # half as wide
PORCH = (3.22, 5.78, 2.68)                  # the glazed front: from x, to x, height
CANOPY = ((2.72, 2.84, 14.1), (6.28, 3.05, 15.62))
YARD = -0.18                                # the ground out here; two steps go up to the door
CHEEKS = [((2.84, -0.3, 14.1), (3.16, 0.56, 15.5)), ((5.84, -0.3, 14.1), (6.16, 0.56, 15.5))]
EAVES = ((-0.4, 6.32, 14.05), (16.4, 6.5, 14.56))
TOP = 6.52


def roof(u, v):
    """The carport's roof: u from the house's corner to the right, v from the wall down to the yard. Point and normal."""
    def at(u, v):
        a, b, c, d = (np.array(q) for q in ((9.75, 2.66, 14.45), (13.8, 2.60, 14.45), (9.80, 2.30, 18.45), (13.75, 1.62, 18.30)))
        u, v = np.asarray(u, float)[..., None], np.asarray(v, float)[..., None]
        p = (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v
        return p - np.array([0, 1.0, 0]) * (0.17 * np.sin(np.clip(u, 0, 1) * np.pi) * np.sin(np.clip(v, 0, 1) * np.pi) + 0.05 * np.sin(np.clip(u, 0, 1) * np.pi * 2.4) * v)
    n = np.cross(at(u, np.asarray(v) + 0.01) - at(u, np.asarray(v) - 0.01), at(np.asarray(u) + 0.01, v) - at(np.asarray(u) - 0.01, v))
    return at(u, v), n / np.linalg.norm(n, axis=-1, keepdims=True)


def panes(i, high):
    """One window: its bars and its lights of glass. Returns [(x0, y0, x1, y1)] of the panes, and which cross bars are gone."""
    c, sill, head = (HIGH if high else LOW)[i]
    rng = np.random.default_rng(90 + i + 20 * high)
    xs = [c - WIN + 0.055, c - 0.262, c - 0.212, c + 0.212, c + 0.262, c + WIN - 0.055]
    f = (0.0, 0.37, 0.74, 1.0) if high else (0.0, 0.5, 1.0)
    ys = [sill + 0.065 + (head - sill - 0.12) * v for v in f]
    out, gone = [], []
    for col in range(3):
        for row in range(len(f) - 1):
            out.append((xs[col * 2], ys[row] + 0.016 * (row > 0), xs[col * 2 + 1], ys[row + 1] - 0.016 * (row < len(f) - 2)))
            if row > 0 and rng.random() < 0.2:
                gone.append((col, row))
    return out, gone, xs, ys


def smooth(a, lo, hi):
    t = np.clip((np.asarray(a, np.float32) - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# ---------------------------------------------------------------- noise

LATTICE = np.random.default_rng(3).uniform(-1, 1, (64, 64, 64)).astype(np.float32)


def n3(x, y, z, size, seed=0):
    """Smooth noise in space, -1..1, with bends about `size` metres apart."""
    q = [np.asarray(v, np.float64) / size + seed * o for v, o in zip((x, y, z), (7.13, 3.71, 5.39))]
    i = [np.floor(v).astype(np.int64) for v in q]
    f = [v - k for v, k in zip(q, i)]
    f = [v * v * (3 - 2 * v) for v in f]
    out = 0.0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (f[0] if a else 1 - f[0]) * (f[1] if b else 1 - f[1]) * (f[2] if c else 1 - f[2])
                out = out + w * LATTICE[(i[0] + a) & 63, (i[1] + b) & 63, (i[2] + c) & 63]
    return out


def fbm3(x, y, z, size, octaves=4, seed=0, gain=0.5):
    out, amp, total = 0.0, 1.0, 0.0
    for k in range(octaves):
        out = out + amp * n3(x, y, z, size / 2 ** k, seed + k * 11)
        total += amp
        amp *= gain
    return out / total * 1.6


class Sheet:
    """A flat picture of the world in even cells, with noise made for it. Row 0 is at `lo`."""

    def __init__(self, wide, high, cell, lo):
        self.w, self.h, self.cell, self.lo = wide, high, cell, lo
        self.fx = np.fft.rfftfreq(wide, cell).astype(np.float32)[None, :]
        self.fy = np.fft.fftfreq(high, cell).astype(np.float32)[:, None]
        self.x = (lo[0] + (np.arange(wide, dtype=np.float32) + 0.5) * cell)[None, :]
        self.y = (lo[1] + (np.arange(high, dtype=np.float32) + 0.5) * cell)[:, None]

    def noise(self, big, small, seed, sx=1.0, sy=1.0, slope=1.0):
        """Rough noise from `big` metres down to `small`; `sx`, `sy` stretch it. Mean 0, spread 1."""
        rng = np.random.default_rng(seed)
        f = np.hypot(self.fx * sx, self.fy * sy)
        amp = 1.0 / np.maximum(f, 1.0 / big) ** (1.0 + slope) * np.exp(-(f * small * 0.5) ** 2) * (1 - np.exp(-(f * big) ** 2))
        a = np.fft.irfft2(np.fft.rfft2(rng.standard_normal((self.h, self.w)).astype(np.float32)) * amp, s=(self.h, self.w)).astype(np.float32)
        return (a - a.mean()) / a.std()

    def cells(self, size, seed, warp=0.0, sx=1.0, sy=1.0, middles=False):
        """Cracked plates about `size` across: a value for each, the distance to its edge in metres, and where its middle is."""
        rng = np.random.default_rng(seed)
        gx, gy = self.w * self.cell / (size * sx), self.h * self.cell / (size * sy)
        mx, my = int(gx) + 3, int(gy) + 3
        jx, jy, val = (rng.random((my, mx)).astype(np.float32) for _ in range(3))
        wx, wy = (self.noise(size * 1.5, size * 0.05, seed + 5 + k) * warp for k in (0, 1))
        u = (self.x - self.lo[0]) / (size * sx) + 1 + wx
        v = (self.y - self.lo[1]) / (size * sy) + 1 + wy
        iu, iv = np.floor(u).astype(np.int32), np.floor(v).astype(np.int32)
        d1 = np.full((self.h, self.w), 9.0, np.float32)
        d2, best = d1.copy(), np.zeros_like(d1)
        mu, mv = np.zeros_like(d1), np.zeros_like(d1)
        for oy in (-1, 0, 1):
            for ox in (-1, 0, 1):
                a, b = np.clip(iv + oy, 0, my - 1), np.clip(iu + ox, 0, mx - 1)
                cu, cv = iu + ox + 0.1 + 0.8 * jx[a, b], iv + oy + 0.1 + 0.8 * jy[a, b]
                d = np.hypot(cu - u, cv - v)
                lt = d < d1
                d2 = np.where(lt, d1, np.minimum(d2, d))
                best = np.where(lt, val[a, b], best)
                if middles:
                    mu, mv = np.where(lt, cu, mu), np.where(lt, cv, mv)
                d1 = np.where(lt, d, d1)
        if middles:
            return best, (d2 - d1) * 0.5 * size * min(sx, sy), self.lo[0] + (mu - 1) * size * sx, self.lo[1] + (mv - 1) * size * sy
        return best, (d2 - d1) * 0.5 * size * min(sx, sy)

    def tile(self, img, size, at=(0.0, 0.0), turn=False):
        """Lay a square scan, `size` metres wide, over the sheet."""
        n = img.shape[0]
        u = (self.x + at[0]) / size * n
        v = -(self.y + at[1]) / size * n
        if turn:
            u, v = v, u
        u, v = np.broadcast_arrays(u, v)
        # Averaged down first where the scan is finer than the sheet.
        k = max(1, int(self.cell / (size / n) + 0.35))
        if k > 1:
            m = n // k * k
            img = img[:m, :m].reshape(m // k, k, m // k, k, *img.shape[2:]).mean((1, 3))
            u, v, n = u / k, v / k, n // k
        i, j = np.floor(u).astype(np.int32), np.floor(v).astype(np.int32)
        f, g = (u - i).astype(np.float32), (v - j).astype(np.float32)
        if img.ndim == 3:
            f, g = f[..., None], g[..., None]
        i0, j0, i1, j1 = i % n, j % n, (i + 1) % n, (j + 1) % n
        return (img[j0, i0] * (1 - f) + img[j0, i1] * f) * (1 - g) + (img[j1, i0] * (1 - f) + img[j1, i1] * f) * g


def blur(a, sigma):
    """Gaussian blur of a picture, sigma in cells."""
    if sigma < 0.3:
        return a
    if sigma < 3.0:
        r = int(math.ceil(sigma * 3))
        k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2).astype(np.float32)
        k /= k.sum()
        for ax in (0, 1):
            pad = [(r, r) if i == ax else (0, 0) for i in (0, 1)]
            p = np.pad(a, pad, mode="edge")
            n = a.shape[ax]
            a = sum(k[i] * (p[i:i + n] if ax == 0 else p[:, i:i + n]) for i in range(2 * r + 1))
        return a
    r = max(1, int(round(math.sqrt(4.0 * sigma * sigma + 1.0) - 1) // 2))
    for _ in range(3):
        for ax in (0, 1):
            pad = [(r + 1, r) if i == ax else (0, 0) for i in (0, 1)]
            c = np.cumsum(np.pad(a, pad, mode="edge").astype(np.float64), axis=ax)
            n = a.shape[ax]
            a = ((c[2 * r + 1:2 * r + 1 + n] - c[:n]) if ax == 0 else (c[:, 2 * r + 1:2 * r + 1 + n] - c[:, :n]))
            a = (a / (2 * r + 1)).astype(np.float32)
    return a


# ---------------------------------------------------------------- the light of an overcast sky

def _dirs(count):
    i = np.arange(count) + 0.5
    up = i / count
    ang = i * math.pi * (1 + 5 ** 0.5)
    r = np.sqrt(1 - up * up)
    return np.stack([r * np.cos(ang), up, r * np.sin(ang)], 1).astype(np.float32)


DIRS = _dirs(160)
# Brightest overhead, with the trees all round taking most of what is near the horizon.
SKY = ((1 + 2 * DIRS[:, 1]) / 3 * (0.12 + 0.88 * smooth(DIRS[:, 1], 0.1, 0.55))).astype(np.float32)
BOUNCE = 0.05
OVER = [((-0.1, -1.0, -1.0), (16.1, 6.6, 14.085)), CANOPY, EAVES] + CHEEKS


def sky(p, n, boxes=None, lift=0.015):
    """How much of the light it would get in the open each point still gets, 0..1."""
    p, n = np.asarray(p, np.float32), np.asarray(n, np.float32)
    lo, hi = (np.array([b[k] for b in (OVER if boxes is None else boxes)], np.float32) for k in (0, 1))
    out = np.zeros(len(p), np.float32)
    inv = 1.0 / np.where(np.abs(DIRS) < 1e-5, 1e-5, DIRS)
    for a in range(0, len(p), 8192):
        q = p[a:a + 8192] + n[a:a + 8192] * lift
        w = np.maximum(n[a:a + 8192] @ DIRS.T, 0) * SKY[None, :]
        hit = np.zeros(w.shape, bool)
        for l, h in zip(lo, hi):
            near = np.full(w.shape, 0.0, np.float32)
            far = np.full(w.shape, 1e9, np.float32)
            for ax in range(3):
                t0 = (l[ax] - q[:, ax])[:, None] * inv[None, :, ax]
                t1 = (h[ax] - q[:, ax])[:, None] * inv[None, :, ax]
                near = np.maximum(near, np.minimum(t0, t1))
                far = np.minimum(far, np.maximum(t0, t1))
            hit |= far > near + 0.004
        full = w.sum(1)
        out[a:a + 8192] = ((w * ~hit).sum(1) + BOUNCE * len(DIRS) * 0.2) / (full + BOUNCE * len(DIRS) * 0.2)
    return out


# ---------------------------------------------------------------- solid things

class Mesh:
    """Points with a normal, four bytes of what the shader wants to know, and two uvs."""

    def __init__(self):
        self.p, self.n, self.c, self.uv, self.uv2, self.t = [], [], [], [], [], []
        self.count = 0

    def add(self, p, n, c, t, uv=None, uv2=None):
        p = np.asarray(p, np.float32).reshape(-1, 3)
        self.p.append(p)
        self.n.append(np.broadcast_to(np.asarray(n, np.float32), p.shape))
        self.c.append(np.broadcast_to(np.asarray(c, np.float32), (len(p), 4)))
        self.uv.append(np.zeros((len(p), 2), np.float32) if uv is None else np.broadcast_to(np.asarray(uv, np.float32), (len(p), 2)))
        self.uv2.append(np.zeros((len(p), 2), np.float32) if uv2 is None else np.broadcast_to(np.asarray(uv2, np.float32), (len(p), 2)))
        self.t.append(np.asarray(t, np.int64).reshape(-1, 3) + self.count)
        self.count += len(p)

    def arrays(self):
        return [np.concatenate(a) for a in (self.p, self.n, self.c, self.uv, self.uv2, self.t)]

    def tris(self):
        return sum(len(t) for t in self.t)


def normals(p, t):
    """Smooth ones, big faces counting for more. Triangles run clockwise seen from outside, as Godot and glTF's mirror want."""
    f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    n = np.zeros_like(p)
    for k in range(3):
        np.add.at(n, t[:, k], f)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def grid_tris(nu, nv, flip=False):
    a = (np.arange(nu - 1)[:, None] * nv + np.arange(nv - 1)[None, :]).ravel()
    t = np.stack([a, a + nv, a + nv + 1, a, a + nv + 1, a + 1], 1).reshape(-1, 3)
    return t[:, ::-1] if flip else t


def box_shell(lo, hi, cell, skip=()):
    """The skin of a box in even squares, corners shared. `skip`: faces left out, e.g. (1, -1) for the underside."""
    lo, hi = np.array(lo, float), np.array(hi, float)
    size = hi - lo
    counts = np.maximum((size / cell).round().astype(int), 1)
    pts, tris, base = [], [], 0
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        for side in (-1, 1):
            if (ax, side) in skip:
                continue
            a, b = np.meshgrid(np.linspace(0, 1, counts[u] + 1), np.linspace(0, 1, counts[v] + 1), indexing="ij")
            q = np.zeros((a.size, 3))
            q[:, u], q[:, v], q[:, ax] = a.ravel(), b.ravel(), 0 if side < 0 else 1
            pts.append(q)
            tris.append(grid_tris(counts[u] + 1, counts[v] + 1, side < 0) + base)
            base += len(q)
    pts, tris = np.concatenate(pts), np.concatenate(tris)
    _, first, back = np.unique(np.round(pts * 1e5).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    return lo + pts[first] * size, back.ravel()[tris]


def worn_block(lo, hi, cell=0.03, r=0.02, wear=0.012, seed=0, bites=(), rough=0.0022, skip=(), sag=None):
    """A block of concrete that has stood outside: rounded and knocked at its edges, bitten away where a piece
    has burst off. Returns points, normals, triangles and how freshly broken each point is.
    `bites`: (centre, radius, depth). `sag(p)`: metres to move each point by."""
    p, t = box_shell(lo, hi, cell, skip)
    lo, hi = np.array(lo, float), np.array(hi, float)
    r = min(r, float((hi - lo).min()) * 0.45)
    mid, half = (lo + hi) / 2, (hi - lo) / 2
    core = np.clip(p - mid, -(half - r), half - r)
    for ax, side in skip:                       # cut ends are not rounded
        end = np.abs((p - mid)[:, ax] - side * half[ax]) < 1e-6
        core[end, ax] = (p - mid)[end, ax]
    d = (p - mid) - core
    ln = np.linalg.norm(d, axis=1, keepdims=True)
    n = d / np.maximum(ln, 1e-9)
    second = np.sort(np.abs(d), axis=1)[:, 1] / r
    x, y, z = p.T
    big = fbm3(x, y, z, 0.35, 3, seed)
    fine = fbm3(x, y, z, 0.07, 3, seed + 40)
    away = rough * (big * 1.2 + fine) + wear * second * np.clip(0.25 + 1.1 * fbm3(x, y, z, 0.12, 3, seed + 7), 0, 2.2)
    raw = np.clip(second * smooth(away, wear * 0.7, wear * 1.6), 0, 1)
    out = mid + core + n * np.maximum(r - away[:, None], -0.5)
    for c, rad, deep in bites:
        c = np.array(c, float)
        dist = np.linalg.norm((out - c) * (1.0, 1.0, 1.0), axis=1) * (1 + 0.45 * fbm3(x, y, z, 0.09, 3, seed + 90)) / rad
        cut = np.clip(1 - dist, 0, 1)
        take = deep * smooth(cut, 0.0, 0.32) * (1 + 0.35 * fbm3(x, y, z, 0.035, 2, seed + 91))
        out = out - n * take[:, None]
        raw = np.maximum(raw, smooth(cut, 0.0, 0.12))
    if sag is not None:
        out = out + sag(out)
    return out, normals(out, t), t, raw


def moss_run(path, length, cell, seed, thick=0.022, cover=0.0, hang=0.0, along=(1, 0, 0), start=(0, 0, 0)):
    """Moss lying along a ledge: `path` is the ledge's section, points (out, up) from the wall to the lip and down
    over it; it is swept `length` metres along. Cushions where the noise is high, nothing between; `hang` lets
    it run on down over the lip here and there. Returns points, normals, triangles, height 0..1."""
    path = np.array(path, float)
    seg = np.hypot(*np.diff(path, axis=0).T)
    run = np.concatenate([[0], np.cumsum(seg)])
    nv, nu = max(int(run[-1] / cell), 3) + 1, max(int(length / cell), 3) + 1
    s, v = np.linspace(0, length, nu), np.linspace(0, run[-1], nv)
    oz, oy = np.interp(v, run, path[:, 0]), np.interp(v, run, path[:, 1])
    dz, dy = np.gradient(blur1(oz, 2)), np.gradient(blur1(oy, 2))
    ln = np.maximum(np.hypot(dz, dy), 1e-9)
    nz, ny = -dy / ln, dz / ln
    if ny[:max(nv // 3, 1)].mean() < 0:
        nz, ny = -nz, -ny
    S, V = np.meshgrid(s, v, indexing="ij")
    k = seed * 3.7
    low = fbm3(S, V, k, 0.5, 3, seed)
    lump = 0.6 * np.abs(n3(S, V, k, 0.055, seed + 1)) + 0.4 * np.abs(n3(S, V, k + 3, 0.024, seed + 2))
    # Over the lip it reaches down further here than there.
    lip = run[-1] - hang
    reach = np.clip(0.5 + 0.9 * fbm3(S, 0, k, 0.22, 4, seed + 3), 0.05, 1.0) * hang
    edge = np.where(V > lip, smooth(reach - (V - lip), 0.0, 0.03), 1.0) if hang > 0 else 1.0
    ends = smooth(np.minimum(S, length - S), 0.0, 0.05) * smooth(V, -0.02, 0.05)
    h = thick * (smooth(low + cover, -0.35, 0.75) * (1.15 - 0.55 * lump / 0.5) * edge * ends - 0.10)
    h += 0.0022 * n3(S, V, k, 0.009, seed + 4) * (h > 0)
    P = np.stack([S, oy[None] + ny[None] * h, oz[None] + nz[None] * h], -1).reshape(-1, 3)
    t = grid_tris(nu, nv)
    keep = (h.ravel()[t] > 0.0).sum(1) >= 2
    t = t[keep]
    along = np.array(along, float)
    out = np.array([-along[2], 0, along[0]])
    W = np.array(start, float) + P[:, :1] * along + P[:, 1:2] * np.array([0, 1, 0]) + P[:, 2:3] * out
    used, inv = np.unique(t, return_inverse=True)
    W, t, tone = W[used], inv.reshape(-1, 3), np.clip(h.ravel()[used] / thick, 0, 1)
    n = normals(W, t)
    if (n[:, 1].mean() < 0):
        t, n = t[:, ::-1], -n
    return W, n, t, tone


def blur1(a, k):
    p = np.pad(a, k, mode="edge")
    return np.convolve(p, np.ones(2 * k + 1) / (2 * k + 1), "valid")


def tube(path, radii, sides, squash=None, seed=0):
    """A limb through `path`. Returns points, normals, triangles, uv (round 0..1, metres along)."""
    path = np.asarray(path, float)
    radii = np.broadcast_to(np.asarray(radii, float), (len(path),))
    d = np.gradient(path, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    ref = np.cross(d[0], [0.31, 0.12, 0.94])
    ref /= np.linalg.norm(ref)
    ang = np.linspace(0, 2 * math.pi, sides + 1)
    P, N, U = [], [], []
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    for i in range(len(path)):
        ref = ref - d[i] * (ref @ d[i])
        ref /= max(np.linalg.norm(ref), 1e-9)
        side = np.cross(d[i], ref)
        v = np.cos(ang)[:, None] * ref + np.sin(ang)[:, None] * side
        k = radii[i] if squash is None else radii[i] * squash(ang, run[i])[:, None]
        P.append(path[i] + v * k)
        N.append(v)
        U.append(np.stack([ang / (2 * math.pi), np.full(sides + 1, run[i])], 1))
    t = grid_tris(len(path), sides + 1)
    P, N, U = np.concatenate(P), np.concatenate(N), np.concatenate(U)
    f = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]])
    if (f * N[t[:, 0]]).sum() < 0:
        t = t[:, ::-1]
    return P, N, t, U


# ---------------------------------------------------------------- outlines

def contours(a):
    """Closed outlines of a > 0 in cells (x, y), positive on the left. The border of `a` must be negative."""
    ny, ns = a.shape
    pos = a > 0
    code = (pos[:-1, :-1] * 1 + pos[:-1, 1:] * 2 + pos[1:, 1:] * 4 + pos[1:, :-1] * 8).astype(np.int8)
    jj, ii = np.nonzero((code > 0) & (code < 15))
    c = code[jj, ii]
    ids = np.stack([jj * ns + ii, ny * ns + jj * ns + ii + 1, (jj + 1) * ns + ii, ny * ns + jj * ns + ii], 1)
    table = {1: [(0, 3)], 2: [(1, 0)], 3: [(1, 3)], 4: [(2, 1)], 5: [(0, 1), (2, 3)], 6: [(2, 0)], 7: [(2, 3)], 8: [(3, 2)], 9: [(0, 2)], 10: [(1, 2), (3, 0)], 11: [(1, 2)], 12: [(3, 1)], 13: [(0, 1)], 14: [(3, 0)]}
    fr, to = [], []
    for k, segs in table.items():
        m = c == k
        for p, q in segs:
            fr.append(ids[m, p])
            to.append(ids[m, q])
    nxt = dict(zip(np.concatenate(fr).tolist(), np.concatenate(to).tolist()))
    loops = []
    while nxt:
        start, cur = nxt.popitem()
        loop = [start]
        while cur != start:
            loop.append(cur)
            cur = nxt.pop(cur, start)
        e = np.array(loop)
        vert = e >= ny * ns
        e = np.where(vert, e - ny * ns, e)
        j, i = e // ns, e % ns
        v0 = a[j, i]
        v1 = np.where(vert, a[np.minimum(j + 1, ny - 1), i], a[j, np.minimum(i + 1, ns - 1)])
        t = v0 / (v0 - v1)
        loops.append(np.stack([i + np.where(vert, 0, t), j + np.where(vert, t, 0)], 1))
    return loops


def area(p):
    x, y = p[:, 0], p[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


# ---------------------------------------------------------------- files

def to_srgb(a):
    a = np.clip(a, 0, 1)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * np.power(a, 1 / 2.4) - 0.055)


def to_linear(a):
    return np.where(a <= 0.04045, a / 12.92, np.power((a + 0.055) / 1.055, 2.4)).astype(np.float32)


def read(path, gray=False, size=2048):
    """A picture as numbers 0..1, through ffmpeg."""
    fmt = "gray" if gray else "rgb24"
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", "scale=%d:%d:flags=area" % (size, size), "-f", "rawvideo", "-pix_fmt", fmt, "-"], capture_output=True, stdin=subprocess.DEVNULL, check=True).stdout
    a = np.frombuffer(raw, np.uint8).astype(np.float32) / 255
    return a.reshape(size, size) if gray else a.reshape(size, size, 3)


def scan(name, size=2048):
    """Colour (linear) and height of a scan."""
    rgb = to_linear(read(os.path.join(SCANS, name + "_diff.jpg"), size=size))
    h = read(os.path.join(SCANS, name + "_disp.jpg"), True, size)
    return rgb, h - h.mean()


def write_png(path, img):
    """`img` 0..1, row 0 at the top."""
    img = np.clip(np.asarray(img) * 255 + 0.5, 0, 255).astype(np.uint8)
    h, wd, c = img.shape
    # Each row is kept as its difference from the one above: scans pack twice as well.
    up = np.concatenate([img[:1], img[1:] - img[:-1]]).reshape(h, -1)
    raw = np.concatenate([np.full((h, 1), 2, np.uint8), up], 1).tobytes()

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", wd, h, 8, {1: 0, 3: 2, 4: 6}[c], 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def write_jpg(path, img, q=2):
    img = np.clip(np.asarray(img) * 255 + 0.5, 0, 255).astype(np.uint8)
    h, w, _ = img.shape
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (w, h), "-i", "-", "-q:v", str(q), "-pix_fmt", "yuvj444p", path], input=img.tobytes(), check=True)


STUB = """[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

source_file="res://%s"

[params]

compress/mode=2
compress/high_quality=false
compress/lossy_quality=0.7
compress/hdr_compression=1
compress/normal_map=%d
compress/channel_pack=0
mipmaps/generate=true
mipmaps/limit=-1
roughness/mode=0
roughness/src_normal=""
process/fix_alpha_border=%s
process/premult_alpha=false
process/normal_map_invert_y=false
process/hdr_as_srgb=false
process/hdr_clamp_exposure=false
process/size_limit=0
detect_3d/compress_to=0
"""


def stub(path, normal=False, cut=False):
    """Tell Godot how to pack a picture, unless it has been told."""
    if not os.path.exists(path + ".import"):
        with open(path + ".import", "w", newline="\n") as f:
            f.write(STUB % (os.path.relpath(path, ROOT).replace("\\", "/"), 1 if normal else 2, "true" if cut else "false"))


def write_glb(path, parts, points=()):
    """parts: (name, material, Mesh). Colours are kept in bytes. `points`: names of parts that are only points."""
    mats = sorted({p[1] for p in parts})
    js = {"asset": {"version": "2.0", "generator": "front_kit.py"}, "scene": 0, "scenes": [{"nodes": list(range(len(parts)))}], "nodes": [], "meshes": [],
          "materials": [{"name": m, "doubleSided": True} for m in mats], "accessors": [], "bufferViews": [], "buffers": []}
    blob = bytearray()

    def put(a, ctype, kind, target, norm=False, bounds=False):
        while len(blob) % 4:
            blob.append(0)
        js["bufferViews"].append({"buffer": 0, "byteOffset": len(blob), "byteLength": a.nbytes, "target": target})
        acc = {"bufferView": len(js["bufferViews"]) - 1, "componentType": ctype, "count": len(a), "type": kind}
        if norm:
            acc["normalized"] = True
        if bounds:
            acc["min"], acc["max"] = [float(x) for x in a.min(0)], [float(x) for x in a.max(0)]
        js["accessors"].append(acc)
        blob.extend(a.tobytes())
        return len(js["accessors"]) - 1
    for i, (name, mat, mesh) in enumerate(parts):
        p, n, c, uv, uv2, t = mesh.arrays()
        at = {"POSITION": put(p.astype(np.float32), 5126, "VEC3", 34962, bounds=True), "NORMAL": put(n.astype(np.float32), 5126, "VEC3", 34962)}
        if np.any(uv):
            at["TEXCOORD_0"] = put(uv.astype(np.float32), 5126, "VEC2", 34962)
        if np.any(uv2):
            at["TEXCOORD_1"] = put(uv2.astype(np.float32), 5126, "VEC2", 34962)
        at["COLOR_0"] = put((np.clip(c, 0, 1) * 255 + 0.5).astype(np.uint8), 5121, "VEC4", 34962, True)
        prim = {"attributes": at, "material": mats.index(mat)}
        if name in points:
            prim["mode"] = 0
        else:
            # glTF winds triangles the other way round to our tables, which are written as Godot draws them.
            prim["indices"] = put(t.astype(np.uint32).ravel().reshape(-1, 1), 5125, "SCALAR", 34963)
        js["meshes"].append({"name": name, "primitives": [prim]})
        js["nodes"].append({"name": name, "mesh": i})
    js["buffers"] = [{"byteLength": len(blob) + (-len(blob) % 4)}]
    head = json.dumps(js, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    blob += b"\0" * (-len(blob) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(head) + len(blob)) + struct.pack("<II", len(head), 0x4E4F534A) + head + struct.pack("<II", len(blob), 0x004E4942) + bytes(blob))
    print("%s: %d triangles, %.1f MB" % (os.path.basename(path), sum(m.tris() for _, _, m in parts), os.path.getsize(path) / 1e6))
