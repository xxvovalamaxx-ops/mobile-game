"""Shapes for the kitchen that are torn, chipped and swollen by numbers.

A sheet of anything (enamel, laminate, veneer, plaster, paint, tile) is a mask
over a surface: where the mask is positive the sheet is still there. Its outline
is traced from the mask, so it is as ragged as the noise that ate it; it gets
real thickness and a broken edge; and the same mask, handed on as a colour to
the painting step (kitchen_kit.py), says where the dirt and rust belong.

Everything is in the game's axes (x right, y up, z towards the viewer), metres.
Outline tracing follows tools/models/corridor_ceiling.py.
"""
import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

_r = np.random.default_rng(8)
_PERM = _r.permutation(1024)
_A = _r.random(1024) * math.tau
_COS, _SIN = np.cos(_A).astype(np.float32), np.sin(_A).astype(np.float32)
_RA, _RB = _r.random(1024).astype(np.float32), _r.random(1024).astype(np.float32)


# ---------------------------------------------------------------- noise

def _hash(ix, iz, seed):
    return _PERM[(ix + _PERM[(iz + seed * 131) & 1023]) & 1023]


def perlin(x, z, seed=0):
    x, z = np.asarray(x, np.float32), np.asarray(z, np.float32)
    xi, zi = np.floor(x), np.floor(z)
    fx, fz = x - xi, z - zi
    xi, zi = xi.astype(np.int64), zi.astype(np.int64)

    def corner(a, b):
        h = _hash(xi + a, zi + b, seed)
        return _COS[h] * (fx - a) + _SIN[h] * (fz - b)
    u, v = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fz * fz * fz * (fz * (fz * 6 - 15) + 10)
    lo = corner(0, 0) * (1 - u) + corner(1, 0) * u
    hi = corner(0, 1) * (1 - u) + corner(1, 1) * u
    return (lo * (1 - v) + hi * v) * 1.5


def fbm(x, z, freq, octaves=4, seed=0, gain=0.5):
    out, amp, total = 0.0, 1.0, 0.0
    for i in range(octaves):
        out = out + amp * perlin(np.asarray(x) * freq + i * 17.3, np.asarray(z) * freq - i * 9.1, seed + i)
        total += amp
        amp *= gain
        freq *= 2.03
    return out / total


def cells(x, z, size, seed):
    """Nearest cell of a jittered grid: its centre, a number of its own, and how near the crack beside it is."""
    gx, gz = np.floor(x / size), np.floor(z / size)
    best = np.full(np.shape(x), np.inf, np.float32)
    second = best.copy()
    cx, cz, own = np.zeros_like(best), np.zeros_like(best), np.zeros_like(best)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            h = _hash((gx + i).astype(np.int64), (gz + j).astype(np.int64), seed)
            px, pz = (gx + i + 0.05 + 0.9 * _RA[h]) * size, (gz + j + 0.05 + 0.9 * _RB[h]) * size
            d = (x - px) ** 2 + (z - pz) ** 2
            m = d < best
            second = np.where(m, best, np.minimum(second, d))
            best, cx, cz, own = np.where(m, d, best), np.where(m, px, cx), np.where(m, pz, cz), np.where(m, _RA[(h * 7 + 13) & 1023], own)
    return cx, cz, own, (np.sqrt(second) - np.sqrt(best)) * 0.5


def jag(x, z, seed, amount=1.0, scale=1.0):
    """Bend a plan the way cracks bend: long swings, then short straight runs with sharp turns."""
    wx = x + amount * scale * (0.11 * fbm(x, z, 1.3 / scale, 2, seed) + 0.030 * fbm(x, z, 6.0 / scale, 2, seed + 11))
    wz = z + amount * scale * (0.11 * fbm(x, z, 1.3 / scale, 2, seed + 23) + 0.030 * fbm(x, z, 6.0 / scale, 2, seed + 31))
    for size, pull in ((0.095 * scale, 0.50), (0.030 * scale, 0.42)):
        cx, cz, _, _ = cells(wx, wz, size, seed + int(size * 10000))
        wx, wz = wx + pull * amount * (cx - wx), wz + pull * amount * (cz - wz)
    return wx, wz


def smooth(a, b, x):
    t = np.clip((np.asarray(x) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- masks and outlines

class Grid:
    """A mask over a rectangle: x0..x1 by y0..y1, `g` metres to the cell."""

    def __init__(self, x0, y0, x1, y1, g=0.002, pad=3):
        self.g = g
        self.o = (x0 - pad * g, y0 - pad * g)
        self.nx, self.ny = int(round((x1 - x0) / g)) + 1 + 2 * pad, int(round((y1 - y0) / g)) + 1 + 2 * pad
        self.x, self.y = np.meshgrid(self.o[0] + np.arange(self.nx) * g, self.o[1] + np.arange(self.ny) * g, indexing="ij")
        self.x, self.y = self.x.astype(np.float32), self.y.astype(np.float32)
        self.box = (x0, y0, x1, y1)

    def inside(self, r=0.0):
        """Metres inside the rectangle, corners rounded by r."""
        x0, y0, x1, y1 = self.box
        dx = np.maximum(x0 + r - self.x, self.x - (x1 - r))
        dy = np.maximum(y0 + r - self.y, self.y - (y1 - r))
        return r - (np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) + np.minimum(np.maximum(dx, dy), 0))

    def blob(self, cx, cy, rx, ry, rough=0.35, freq=12.0, seed=0):
        """Metres inside a ragged patch."""
        q = np.sqrt(((self.x - cx) / rx) ** 2 + ((self.y - cy) / ry) ** 2)
        return (1.0 - q + rough * fbm(self.x, self.y, freq, 4, seed)) * min(rx, ry)

    def read(self, F, p):
        u = np.clip((p[:, 0] - self.o[0]) / self.g, 0, self.nx - 1.001)
        v = np.clip((p[:, 1] - self.o[1]) / self.g, 0, self.ny - 1.001)
        i, j = u.astype(int), v.astype(int)
        a, b = u - i, v - j
        return (F[i, j] * (1 - a) + F[i + 1, j] * a) * (1 - b) + (F[i, j + 1] * (1 - a) + F[i + 1, j + 1] * a) * b


def distance(inside, g, reach=0.1):
    """Metres from every cell that is inside to the nearest one that is not."""
    nx, nz = inside.shape
    ix, iz = np.meshgrid(np.arange(nx, dtype=np.float32), np.arange(nz, dtype=np.float32), indexing="ij")
    far = np.float32(1e5)
    sx, sz = np.where(inside, far, ix), np.where(inside, far, iz)
    best = (sx - ix) ** 2 + (sz - iz) ** 2
    step = 2 ** int(math.ceil(math.log2(max(2, reach / g))))
    while step >= 1:
        for i in (-step, 0, step):
            for j in (-step, 0, step):
                if (i == 0 and j == 0) or abs(i) >= nx or abs(j) >= nz:
                    continue
                to = (slice(max(0, i), nx + min(0, i)), slice(max(0, j), nz + min(0, j)))
                fr = (slice(max(0, -i), nx + min(0, -i)), slice(max(0, -j), nz + min(0, -j)))
                cx, cz = sx[fr], sz[fr]
                d = (cx - ix[to]) ** 2 + (cz - iz[to]) ** 2
                m = d < best[to]
                best[to] = np.where(m, d, best[to])
                sx[to], sz[to] = np.where(m, cx, sx[to]), np.where(m, cz, sz[to])
        step //= 2
    return np.minimum(np.sqrt(best) * g, reach)


_CASES = {1: [(0, 3)], 2: [(1, 0)], 4: [(2, 1)], 8: [(3, 2)], 3: [(1, 3)], 6: [(2, 0)], 12: [(3, 1)], 9: [(0, 2)],
          14: [(3, 0)], 13: [(0, 1)], 11: [(1, 2)], 7: [(2, 3)], 5: [(0, 3), (2, 1)], 10: [(1, 0), (3, 2)]}


def contours(F, grid, level=0.0):
    """Closed outlines of F > level, inside on the left."""
    o, g = grid.o, grid.g
    F = np.pad(F - level, 1, constant_values=-1e-3).astype(np.float64)
    F[F == 0] = 1e-9
    nz = F.shape[1]
    s = F > 0
    code = s[:-1, :-1] * 1 + s[1:, :-1] * 2 + s[1:, 1:] * 4 + s[:-1, 1:] * 8
    I, J = np.nonzero((code > 0) & (code < 15))
    after = {}
    for i, j, c in zip(I.tolist(), J.tolist(), code[I, J].tolist()):
        e = ((i * nz + j) * 2, ((i + 1) * nz + j) * 2 + 1, (i * nz + j + 1) * 2, (i * nz + j) * 2 + 1)
        for a, b in _CASES[c]:
            after[e[a]] = e[b]
    loops = []
    while after:
        first, at = after.popitem()
        ids = [first]
        while at != first and at in after:
            ids.append(at)
            at = after.pop(at)
        ids = np.array(ids)
        cell, up = ids // 2, ids % 2
        i, j = cell // nz, cell % nz
        f0, f1 = F[i, j], F[i + (1 - up), j + up]
        t = f0 / (f0 - f1)
        loops.append(np.stack([o[0] + (i - 1 + t * (1 - up)) * g, o[1] + (j - 1 + t * up) * g], 1))
    return loops


def area(p):
    q = np.roll(p, -1, 0)
    return 0.5 * float(np.sum(p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]))


def thin(p, tol):
    """Drop every point of a closed outline the eye would not miss."""
    if len(p) < 6:
        return p
    p = np.roll(p, -int(np.argmin(p[:, 0])), 0)
    b = int(np.argmax(((p - p[0]) ** 2).sum(1)))
    q = np.vstack([p, p[:1]])
    keep = np.zeros(len(q), bool)
    keep[[0, b, len(q) - 1]] = True
    todo = [(0, b), (b, len(q) - 1)]
    while todo:
        i, j = todo.pop()
        if j - i < 2:
            continue
        d = q[j] - q[i]
        n = math.hypot(*d)
        r = q[i + 1:j] - q[i]
        dist = np.abs(r[:, 0] * d[1] - r[:, 1] * d[0]) / n if n > 1e-9 else np.hypot(r[:, 0], r[:, 1])
        k = int(np.argmax(dist))
        if dist[k] > tol:
            keep[i + 1 + k] = True
            todo += [(i, i + 1 + k), (i + 1 + k, j)]
    return q[:-1][keep[:-1]]


def within(p, loops):
    inside = np.zeros(len(p), bool)
    for q in loops:
        r = np.roll(q, -1, 0)
        for k in range(0, len(p), 4000):
            x, z = p[k:k + 4000, 0:1], p[k:k + 4000, 1:2]
            cross = (q[None, :, 1] > z) != (r[None, :, 1] > z)
            with np.errstate(divide="ignore", invalid="ignore"):
                at = q[:, 0] + (z - q[:, 1]) / (r[:, 1] - q[:, 1]) * (r[:, 0] - q[:, 0])
            inside[k:k + 4000] ^= (np.sum(cross & (x < at), 1) % 2).astype(bool)
    return inside


def unit(v):
    v = np.asarray(v, np.float64)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


# ---------------------------------------------------------------- a mesh being built

def flat(origin, e1, e2):
    """A flat place to lay a sheet: at(p, d) with d along e1 x e2."""
    o, a, b = (np.array(q, float) for q in (origin, e1, e2))
    n = np.cross(a, b)
    return lambda p, d: o + p[:, :1] * a + p[:, 1:2] * b + np.reshape(d, (-1, 1)) * n


class Body:
    """Triangles with, at every corner, a place in metres on the surface (`flow`:
    u along, v the way water runs) and four numbers for the painter (`mask`)."""

    def __init__(self, name):
        self.name = name
        self.parts = []       # (v, t, material name, flow, mask)

    def tris(self):
        return sum(len(p[1]) for p in self.parts)

    def add(self, v, t, mat, flow=None, mask=(0, 0, 0, 0)):
        v = np.asarray(v, float).reshape(-1, 3)
        t = np.asarray(t, np.int64).reshape(-1, 3)
        if len(t) == 0:
            return
        flow = np.zeros((len(v), 2)) if flow is None else np.asarray(flow, float)
        self.parts.append((v, t, mat, flow, np.broadcast_to(np.asarray(mask, float), (len(v), 4))))

    def loft(self, rings, mat, closed=True, cap0=False, cap1=False, mask=(0, 0, 0, 0), v0=0.0, flip=False):
        """Skin a stack of rings (each n x 3). `mat`: one name, or one per gap."""
        R = np.array(rings, float)
        if closed:
            R = np.concatenate([R, R[:, :1]], 1)
        m, n = R.shape[:2]
        around = np.linalg.norm(np.diff(R, axis=1), axis=2)
        u = np.concatenate([[0], np.cumsum(around.max(0))])
        down = np.linalg.norm(np.diff(R, axis=0), axis=2).mean(1)
        v = np.concatenate([[0], np.cumsum(down)]) + v0
        flow = np.stack(np.meshgrid(v, u, indexing="ij")[::-1], -1).reshape(-1, 2)
        for name in ([mat] if isinstance(mat, str) else sorted(set(mat))):
            t = []
            for i in range(m - 1):
                if not isinstance(mat, str) and mat[i] != name:
                    continue
                a = i * n + np.arange(n - 1)
                t += [np.stack([a, a + 1, a + n], 1), np.stack([a + 1, a + n + 1, a + n], 1)]
            t = np.vstack(t)
            self.add(R.reshape(-1, 3), t[:, ::-1] if flip else t, name, flow, mask if np.ndim(mask) == 1 else np.repeat(np.asarray(mask), n, 0))
        for on, i, turn in ((cap0, 0, True), (cap1, m - 1, False)):
            if on:
                c = R[i, :-1] if closed else R[i]
                k = len(c)
                t = np.stack([np.full(k, k), np.arange(k), (np.arange(k) + 1) % k], 1)
                self.add(np.vstack([c, c.mean(0)]), t[:, ::-1] if turn != flip else t, mat if isinstance(mat, str) else mat[0 if i == 0 else -1],
                         np.vstack([flow[i * n:i * n + k], flow[i * n:i * n + k].mean(0)]), mask if np.ndim(mask) == 1 else mask[i])

    def tube(self, path, radii, mat, sides=12, flatten=1.0, up=(0, 1, 0), caps=(True, True), wob=0.0, mask=(0, 0, 0, 0), seed=0):
        """Sweep a circle, or an oval, along a path. Its frame is carried along, so nothing twists."""
        P = np.array(path, float)
        r = np.broadcast_to(np.asarray(radii, float), (len(P),))
        d = unit(np.gradient(P, axis=0))
        side = np.cross(d[0], up)
        if np.linalg.norm(side) < 0.05:
            side = np.cross(d[0], (0.3, 0.1, 1.0))
        rings = []
        a = np.arange(sides) * math.tau / sides
        for i in range(len(P)):
            side = unit(side - d[i] * np.dot(side, d[i]))
            top = np.cross(side, d[i])
            ring = P[i] + (np.cos(a)[:, None] * side + np.sin(a)[:, None] * top * flatten) * r[i]
            rings.append(ring)
        rings = np.array(rings)
        if wob:
            q = rings.reshape(-1, 3)
            push = perlin(q[:, 0] * 90 + q[:, 2] * 61, q[:, 1] * 90 - q[:, 2] * 47, seed) * wob
            mid = np.repeat(P, sides, 0)
            rings = (q + unit(q - mid) * push[:, None]).reshape(rings.shape)
        self.loft(rings, mat, True, caps[0], caps[1], mask, flip=True)

    def lathe(self, profile, mat, sides=24, at=(0, 0, 0), axis=(0, 1, 0), wob=0.0, mats=None, mask=(0, 0, 0, 0), seed=0, squash=(1.0, 1.0)):
        """Turn (radius, height) pairs round an axis."""
        ax = unit(np.array(axis, float))
        s = unit(np.cross(ax, (0, 0, 1) if abs(ax[2]) < 0.9 else (1, 0, 0)))
        f = np.cross(s, ax)
        a = -np.arange(sides) * math.tau / sides
        rings = []
        for i, (r, h) in enumerate(profile):
            r = max(r, 0.0003)
            k = r * (1.0 + (wob / max(r, 0.004)) * perlin(np.cos(a) * 3.1 + i * 0.37, np.sin(a) * 3.1 + h * 60, seed)) if wob else np.full(sides, r)
            rings.append(np.array(at) + ax * h + (np.cos(a) * k * squash[0])[:, None] * s + (np.sin(a) * k * squash[1])[:, None] * f)
        self.loft(rings, mats or mat, mask=mask)

    def block(self, lo, hi, mat, ch=0.002, turn=None, about=None, grain=1, mask=(0, 0, 0, 0), wob=0.0, seed=0, step=0.0):
        """A box with worn edges. `turn` is a 3x3 matrix about the point `about`; `grain` is the
        axis its wood runs along. With `step` its faces are cut that fine and pushed about by `wob`."""
        lo, hi = np.array(lo, float), np.array(hi, float)
        size, mid = hi - lo, (hi + lo) * 0.5
        ch = min(ch, size.min() * 0.45)
        vs, ts, fl, k = [], [], [], 0
        for ax in range(3):
            b, c = (ax + 1) % 3, (ax + 2) % 3
            for s in (-1, 1):
                def cut(d):
                    n = max(1, int(round(size[d] / step))) if step else 1
                    return np.concatenate([[-size[d] / 2], np.linspace(-size[d] / 2 + ch, size[d] / 2 - ch, n + 1), [size[d] / 2]])
                ub, uc = cut(b), cut(c)
                B, C = np.meshgrid(ub, uc, indexing="ij")
                eb, ec = np.abs(B) > size[b] / 2 - 1e-7, np.abs(C) > size[c] / 2 - 1e-7
                q = np.zeros(B.shape + (3,))
                q[..., b] = B - np.sign(B) * eb * ch * 0.3
                q[..., c] = C - np.sign(C) * ec * ch * 0.3
                q[..., ax] = s * (size[ax] / 2 - (eb | ec) * ch * 0.3)
                q = q.reshape(-1, 3) + mid
                along = grain if ax != grain else b
                across = 3 - ax - along
                fl.append(np.stack([q[:, across], q[:, along]], 1))
                n2 = len(uc)
                i, j = np.meshgrid(np.arange(len(ub) - 1), np.arange(n2 - 1), indexing="ij")
                a0 = (i * n2 + j).ravel()
                t = np.vstack([np.stack([a0, a0 + n2, a0 + 1], 1), np.stack([a0 + 1, a0 + n2, a0 + n2 + 1], 1)])
                ts.append((t if s > 0 else t[:, ::-1]) + k)
                vs.append(q)
                k += len(q)
        q = np.vstack(vs)
        if wob:
            push = wob * (perlin(q[:, 0] * 23 + q[:, 1] * 17, q[:, 2] * 23 - q[:, 1] * 11, seed) + 0.4 * perlin(q[:, 0] * 71 + q[:, 1] * 53, q[:, 2] * 71 - q[:, 1] * 37, seed + 3))
            q = q + unit(q - mid) * push[:, None]
        if turn is not None:
            p = np.array(about if about is not None else mid, float)
            q = p + (q - p) @ np.array(turn).T
        self.add(q, np.vstack(ts), mat, np.vstack(fl), mask)

    def sheet(self, F, grid, at, thick, mat, edge=None, depth=None, step=0.03, tol=0.001, small=2e-4, ring=0.006, own=0.0, under=None, lift=None, seed=0, wob=0.0015, fine=0.0, plain=False):
        """Everything where F > 0, laid on the surface `at(p, d)`, `thick` metres thick with a
        broken edge. `depth(p)` adds to its height. `edge` names the material of the broken side,
        `under` that of the back (none if nobody will see it). Mask: r how near the torn edge is,
        g how far it has lifted (0..1), b `own` or a number per point, a 1 on the broken side.
        `fine`: no stretch of the outline longer than this. `plain`: a cut side, not a crumbled one."""
        loops = [q for q in (thin(c, tol) for c in contours(F, grid) if abs(area(c)) > small) if len(q) > 2]
        if fine:
            for k, q in enumerate(loops):
                way = np.roll(q, -1, 0) - q
                cuts = np.maximum(1, np.ceil(np.hypot(way[:, 0], way[:, 1]) / fine)).astype(int)
                loops[k] = np.vstack([q[i] + way[i] * (np.arange(c) / c)[:, None] for i, c in enumerate(cuts)])
        if not loops:
            return
        pts, edges, k = [], [], 0
        for q in loops:
            pts.append(q)
            edges += [(k + i, k + (i + 1) % len(q)) for i in range(len(q))]
            k += len(q)
        near = distance(F > 0, grid.g, 0.05)
        sx, sy = step if isinstance(step, tuple) else (step, step)
        rings = ring if isinstance(ring, tuple) else (ring,) if ring > 0 else ()     # inner outlines, for an edge that curls
        for k, r in enumerate(rings):
            for c in contours(near - r, grid):
                if abs(area(c)) > small and len(c) > 8:
                    pts.append(thin(c, tol * (2.2 + k)))
        ring = max(rings, default=0.0)
        lo, hi = np.min(np.vstack(loops), 0), np.max(np.vstack(loops), 0)
        gx, gy = np.meshgrid(np.arange(lo[0] + sx * 0.5, hi[0], sx), np.arange(lo[1] + sy * 0.5, hi[1], sy), indexing="ij")
        q = np.stack([gx.ravel(), gy.ravel()], 1)
        q = q + 0.25 * np.stack([sx * perlin(q[:, 0] * 97, q[:, 1] * 97, 3), sy * perlin(q[:, 0] * 97, q[:, 1] * 97, 4)], 1)
        if len(q):
            pts.append(q[grid.read(near, q) > ring + 0.3 * min(sx, sy)])
        pts = np.vstack(pts)
        v, _, f, _, _, _ = delaunay_2d_cdt([Vector(p) for p in pts.tolist()], edges, [], 0, 1e-6, False)
        p = np.array([(a.x, a.y) for a in v])
        t = np.array([a for a in f if len(a) == 3], np.int64).reshape(-1, 3)
        t = t[within(p[t].mean(1), loops)]
        a, b, c = p[t[:, 0]], p[t[:, 1]], p[t[:, 2]]
        turn = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        t = np.where((turn < 0)[:, None], t[:, [0, 2, 1]], t)[np.abs(turn) > 1e-10]
        used, back = np.unique(t, return_inverse=True)
        p, t = p[used], back.reshape(-1, 3)
        d = np.zeros(len(p)) if depth is None else np.broadcast_to(depth(p), (len(p),)).astype(float)
        m = np.zeros((len(p), 4))
        m[:, 0] = 1.0 - smooth(0.0, 0.03, grid.read(near, p))
        m[:, 1] = 0.0 if lift is None else np.clip(lift(p), 0, 1)
        m[:, 2] = own(p) if callable(own) else own
        self.add(at(p, d + thick), t, mat, p, m)
        if under:
            self.add(at(p, d), t[:, ::-1], under, p, m)
        # The broken side, from the face back to what it lay on.
        e = np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
        e = e[~np.isin(e[:, 0] * len(p) + e[:, 1], e[:, 1] * len(p) + e[:, 0])]
        way = p[e[:, 1]] - p[e[:, 0]]
        out = np.zeros_like(p)
        right = unit(np.stack([way[:, 1], -way[:, 0]], 1))
        np.add.at(out, e[:, 0], right)
        np.add.at(out, e[:, 1], right)
        rim, back = np.unique(e, return_inverse=True)
        e, out, q, dq = back.reshape(-1, 2), unit(out[rim]), p[rim], d[rim]
        n = len(rim)
        # Long waves only: a push that changes faster than the outline would fold the side over itself.
        w = lambda up: (perlin(q[:, 0] * 46 + up * thick * 90, q[:, 1] * 46 - up * thick * 60, 9 + seed) + 0.35 * perlin(q[:, 0] * 95 - up * thick * 170, q[:, 1] * 95, 19 + seed)) * wob
        if plain:
            steps = [(0.0, 1.0), (w(0.0), 0.0)]
        elif thick > 0.02:
            steps = [(0.0, 1.0), (0.001 + 0.4 * w(0.93), 0.93), (0.0016 + w(0.74), 0.74), (w(0.52), 0.52), (w(0.3) - 0.001, 0.3), (w(0.1) - 0.002, 0.1), (w(0.0) - 0.004, 0.0)]
        elif thick > 0.0025:
            steps = [(0.0, 1.0), (0.0004 + w(0.5), 0.55), (w(0.0) * -0.8, 0.0)]
        else:
            steps = [(0.0, 1.0), (0.0, 0.0)]
        vs, fl, ms = [], [], []
        for push, up in steps:
            vs.append(at(q + out * np.reshape(push, (-1, 1)), dq + thick * up))
            fl.append(q + out * (1 - up) * thick)
            mm = m[rim].copy()
            mm[:, 3] = 1.0
            ms.append(mm)
        ts = []
        for r in range(len(steps) - 1):
            a0, b0, a1, b1 = e[:, 0] + r * n, e[:, 1] + r * n, e[:, 0] + (r + 1) * n, e[:, 1] + (r + 1) * n
            ts += [np.stack([a0, a1, b0], 1), np.stack([b0, a1, b1], 1)]
        self.add(np.vstack(vs), np.vstack(ts), edge or mat, np.vstack(fl), np.vstack(ms))

    def bare(self, kinds, angle=35):
        """The same shape for a material that is mapped by position: no atlas, but UV in metres (`flow`)
        and a vertex colour that says what it is: r kind, g torn edge, b its own number, a how far lifted."""
        me = self.finish({m: None for m in kinds}, angle)
        old = me.data
        names = sorted({p[2] for p in self.parts})
        n = len(old.loops)
        m = np.zeros(n * 4, np.float32)
        old.color_attributes["mask"].data.foreach_get("color", m)
        m = m.reshape(-1, 4)
        kind = np.zeros(len(old.polygons), np.int32)
        old.polygons.foreach_get("material_index", kind)
        code = np.array([kinds[k] for k in names], np.float32)[np.repeat(kind, 3)] / 8.0
        out = np.stack([code, np.maximum(m[:, 3], m[:, 0] * 0.7), m[:, 2], m[:, 1]], 1)
        old.color_attributes.remove(old.color_attributes["mask"])
        c = old.color_attributes.new("Col", 'FLOAT_COLOR', 'CORNER')
        c.data.foreach_set("color", out.astype(np.float32).ravel())
        old.color_attributes.active_color = c
        old.uv_layers.remove(old.uv_layers["atlas"])
        old.materials.clear()
        old.polygons.foreach_set("material_index", np.zeros(len(old.polygons), np.int32))
        return me

    def finish(self, materials, angle=35):
        """The Blender object: `atlas` UVs still to be laid out, `flow` UVs and `mask` colours in place."""
        V_, T, M, FL, MA, k = [], [], [], [], [], 0
        names = sorted({p[2] for p in self.parts})
        for v, t, mat, flow, mask in self.parts:
            key = np.round(v * 2e4).astype(np.int64)
            _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
            back = back.reshape(-1)
            tt = back[t]
            ok = (tt[:, 0] != tt[:, 1]) & (tt[:, 1] != tt[:, 2]) & (tt[:, 0] != tt[:, 2])
            V_.append(v[first])
            T.append(tt[ok] + k)
            M.append(np.full(ok.sum(), names.index(mat)))
            FL.append(flow[t[ok]].reshape(-1, 2))
            MA.append(mask[t[ok]].reshape(-1, 4))
            k += len(first)
        V_, T, M, FL, MA = np.vstack(V_), np.vstack(T), np.concatenate(M), np.vstack(FL), np.vstack(MA)
        me = bpy.data.meshes.new(self.name)
        me.vertices.add(len(V_))
        me.vertices.foreach_set("co", np.stack([V_[:, 0], -V_[:, 2], V_[:, 1]], 1).astype(np.float32).ravel())
        me.loops.add(len(T) * 3)
        me.loops.foreach_set("vertex_index", T.astype(np.int32).ravel())
        me.polygons.add(len(T))
        me.polygons.foreach_set("loop_start", np.arange(0, len(T) * 3, 3, dtype=np.int32))
        me.polygons.foreach_set("material_index", M.astype(np.int32))
        for name in names:
            me.materials.append(materials[name])
        atlas = me.uv_layers.new(name="atlas")
        me.uv_layers.new(name="flow").data.foreach_set("uv", FL.astype(np.float32).ravel())
        me.uv_layers.active = me.uv_layers["atlas"]
        me.uv_layers["atlas"].active_render = True
        at = me.color_attributes.new("mask", 'FLOAT_COLOR', 'CORNER')
        at.data.foreach_set("color", MA.astype(np.float32).ravel())
        me.update(calc_edges=True)
        me.validate()
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(angle))
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        print("%-14s %6d tris" % (self.name, len(T)))
        return ob


def arrays(ob):
    """A finished object back as numbers: corners, triangles, and both UV sets per triangle corner."""
    me = ob.data
    v = np.zeros(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)[:, [0, 2, 1]] * (1, 1, -1)
    t = np.zeros(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", t)
    uv, fl = np.zeros(len(me.loops) * 2, np.float32), np.zeros(len(me.loops) * 2, np.float32)
    me.uv_layers["atlas"].data.foreach_get("uv", uv)
    me.uv_layers["flow"].data.foreach_get("uv", fl)
    return v, t.reshape(-1, 3), uv.reshape(-1, 3, 2), fl.reshape(-1, 3, 2)


def write(name, V_, T, UV, FL, C):
    """A mesh from numbers. `C`: a colour per corner point, rgb or rgba, or None."""
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V_))
    me.vertices.foreach_set("co", np.stack([V_[:, 0], -V_[:, 2], V_[:, 1]], 1).astype(np.float32).ravel())
    me.loops.add(len(T) * 3)
    me.loops.foreach_set("vertex_index", T.astype(np.int32).ravel())
    me.polygons.add(len(T))
    me.polygons.foreach_set("loop_start", np.arange(0, len(T) * 3, 3, dtype=np.int32))
    me.uv_layers.new(name="atlas").data.foreach_set("uv", UV.astype(np.float32).ravel())
    me.uv_layers.new(name="flow").data.foreach_set("uv", FL.astype(np.float32).ravel())
    if C is not None:
        a = me.color_attributes.new("Col", 'FLOAT_COLOR', 'POINT')
        a.data.foreach_set("color", (C if C.shape[1] == 4 else np.concatenate([C, np.ones((len(C), 1))], 1)).astype(np.float32).ravel())
        me.color_attributes.active_color = a
    me.update(calc_edges=True)
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(34))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    print("%-10s %6d tris" % (name, len(T)))
    return ob


def turned(ax=0.0, ay=0.0, az=0.0):
    """Rotation about x, then z, then y (radians)."""
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    X = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Y @ Z @ X


def rect(x0, y0, x1, y1, r, seg=6, side=1):
    """Points round a rounded rectangle, counter-clockwise, `side` pieces to each straight."""
    out = []
    corners = [(x0 + r, y0 + r, math.pi), (x1 - r, y0 + r, 1.5 * math.pi), (x1 - r, y1 - r, 0.0), (x0 + r, y1 - r, 0.5 * math.pi)]
    for i, (cx, cy, a0) in enumerate(corners):
        arc = [(cx + math.cos(a0 + 0.5 * math.pi * k / seg) * r, cy + math.sin(a0 + 0.5 * math.pi * k / seg) * r) for k in range(seg + 1)]
        out += arc
        nx, ny, na = corners[(i + 1) % 4]
        nxt = (nx + math.cos(na) * r, ny + math.sin(na) * r)
        for k in range(1, side):
            f = k / side
            out.append((arc[-1][0] * (1 - f) + nxt[0] * f, arc[-1][1] * (1 - f) + nxt[1] * f))
    return np.array(out)
