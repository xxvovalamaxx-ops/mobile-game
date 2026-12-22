"""Tools for building ruins out of numbers: noise, outlines on a grid, broken sheets,
boards, bars, roots, and writing them to GLB. Used by upper.py.

Taken from corridor_ceiling.py on 22 December (same hands made the slab from below),
kept apart so the two rooms can change without breaking each other.
Lengths are metres and axes are Godot's (Y up); make() turns them to Blender's.
"""
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

G = 0.004                       # the grid
THICK = 0.015                   # plaster
NEAR = dict(tol=0.0036, ring=0.016, grid=0.15, rows=2, small=0.0011)
FAR = dict(tol=0.0085, ring=0.0, grid=0.45, rows=1, small=0.014)

# What the vertex colour means to upper_stone.gdshader:
#   r  a number of its own for every piece, so no two show the same patch of the scan
#   g  how freshly broken: 1 on the crumbled edges
#   b  how open to the room: 0 deep in a hole
#   a  what it is (below)
PLASTER, SKIN, CONCRETE, BRICK = 0.0, 0.33, 0.66, 1.0
# And to upper_iron.gdshader: rgb what it was painted, a how much of it has rusted.
RUST = (0.13, 0.07, 0.04)
ROOT = (0.066, 0.046, 0.030, 0.0)

# ---------------------------------------------------------------- noise

_r = np.random.default_rng(1047)
_PERM = _r.permutation(1024).astype(np.int64)
_COS, _SIN = (f(_r.random(1024) * 2 * math.pi).astype(np.float32) for f in (np.cos, np.sin))
_RA, _RB = _r.random(1024).astype(np.float32), _r.random(1024).astype(np.float32)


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
    """Centre of the nearest cell of a jittered grid: brittle stuff breaks along these."""
    gx, gz = np.floor(x / size), np.floor(z / size)
    best = np.full(np.shape(x), np.inf, np.float32)
    cx, cz = np.zeros_like(best), np.zeros_like(best)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            h = _hash((gx + i).astype(np.int64), (gz + j).astype(np.int64), seed)
            px, pz = (gx + i + 0.05 + 0.9 * _RA[h]) * size, (gz + j + 0.05 + 0.9 * _RB[h]) * size
            d = (x - px) ** 2 + (z - pz) ** 2
            m = d < best
            best, cx, cz = np.where(m, d, best), np.where(m, px, cx), np.where(m, pz, cz)
    return cx, cz


def jag(x, z, seed, amount=1.0):
    """Bend the plan the way cracks bend: long swings, then short straight runs with sharp turns."""
    wx = x + amount * (0.11 * fbm(x, z, 1.3, 2, seed) + 0.030 * fbm(x, z, 6.0, 2, seed + 11))
    wz = z + amount * (0.11 * fbm(x, z, 1.3, 2, seed + 23) + 0.030 * fbm(x, z, 6.0, 2, seed + 31))
    for size, pull in ((0.095, 0.50), (0.030, 0.42)):
        cx, cz = cells(wx, wz, size, seed + int(size * 1000))
        wx, wz = wx + pull * amount * (cx - wx), wz + pull * amount * (cz - wz)
    return wx, wz


def smooth(a, b, x):
    t = np.clip((np.asarray(x) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ellipse(x, z, e):
    """Roughly the distance inside (+) or outside (-) an ellipse."""
    return (1 - np.sqrt(((x - e[0]) / e[2]) ** 2 + ((z - e[1]) / e[3]) ** 2)) * min(e[2], e[3])


# ---------------------------------------------------------------- grids and outlines

def edt(inside, g=G, reach=0.25):
    """Metres from every cell that is inside to the nearest one that is not (jump flooding)."""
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


def samp(F, o, p, g=G):
    """Read a grid (whose first cell is at o) at points p, blending between cells."""
    u = np.clip((p[:, 0] - o[0]) / g, 0, F.shape[0] - 1.001)
    v = np.clip((p[:, 1] - o[1]) / g, 0, F.shape[1] - 1.001)
    i, j = u.astype(int), v.astype(int)
    a, b = u - i, v - j
    return (F[i, j] * (1 - a) + F[i + 1, j] * a) * (1 - b) + (F[i, j + 1] * (1 - a) + F[i + 1, j + 1] * a) * b


_CASES = {1: [(0, 3)], 2: [(1, 0)], 4: [(2, 1)], 8: [(3, 2)], 3: [(1, 3)], 6: [(2, 0)], 12: [(3, 1)], 9: [(0, 2)],
          14: [(3, 0)], 13: [(0, 1)], 11: [(1, 2)], 7: [(2, 3)], 5: [(0, 3), (2, 1)], 10: [(1, 0), (3, 2)]}


def contours(F, o, g=G, level=0.0):
    """Closed outlines of F > level, inside on the left."""
    F = np.pad(F - level, 1, constant_values=-1e-3).astype(np.float64)
    F[F == 0] = 1e-9
    nx, nz = F.shape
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
    """Douglas-Peucker on a closed outline."""
    if len(p) < 6:
        return p
    a = int(np.argmin(p[:, 0]))
    p = np.roll(p, -a, 0)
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


# ---------------------------------------------------------------- collecting triangles

class Pile:
    """Triangles of one material, with a normal, a colour and two numbers at every corner."""

    def __init__(self):
        self.v, self.n, self.t, self.c, self.u, self.count = [], [], [], [], [], 0

    def add(self, v, n, t, c, u=None):
        v = np.asarray(v, np.float64).reshape(-1, 3)
        if len(v) == 0 or len(t) == 0:
            return
        self.v.append(v)
        self.n.append(np.broadcast_to(np.asarray(n, np.float64), v.shape))
        self.t.append(np.asarray(t, np.int64).reshape(-1, 3) + self.count)
        self.c.append(np.broadcast_to(np.asarray(c, np.float64), (len(v), 4)))
        self.u.append(np.zeros((len(v), 2)) if u is None else np.broadcast_to(np.asarray(u, np.float64), (len(v), 2)))
        self.count += len(v)

    def tris(self):
        return sum(len(t) for t in self.t)


def unit(v):
    v = np.asarray(v, np.float64)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


class Face:
    """A flat face of the room: two directions along it and the way it looks (e1 x e2)."""

    def __init__(self, origin, e1, e2):
        self.o, self.e1, self.e2 = (np.array(a, float) for a in (origin, e1, e2))
        self.n = np.cross(self.e1, self.e2)

    def at(self, p, d):
        return self.o + p[:, :1] * self.e1 + p[:, 1:2] * self.e2 + np.asarray(d).reshape(-1, 1) * self.n

    def normal(self, dx, dz):
        return unit(self.n - np.asarray(dx).reshape(-1, 1) * self.e1 - np.asarray(dz).reshape(-1, 1) * self.e2)




def sheet(pile, face, F, o, depth, L, thick=THICK, colour=(0, 0, 1, 0), rows=None, uv=None, rng=None, tol=None, inner=True):
    """Everything where F > 0 as a sheet with real broken edges. `depth(p)` is how
    far it hangs into the room."""
    rows = L["rows"] if rows is None else rows
    tol = tol or L["tol"]
    loops = [q for q in (thin(c, tol) for c in contours(F, o) if abs(area(c)) > L["small"]) if len(q) > 2]
    if not loops:
        return
    pts, edges, k = [], [], 0
    for q in loops:
        pts.append(q)
        edges += [(k + i, k + (i + 1) % len(q)) for i in range(len(q))]
        k += len(q)
    if inner:
        if L["ring"] > 0 and rows > 0:
            for c in contours(F, o, level=L["ring"]):
                if abs(area(c)) > L["small"] and len(c) > 8:
                    pts.append(thin(c, tol * 2.2))
        lo, hi = np.min(np.vstack(loops), 0), np.max(np.vstack(loops), 0)
        s = L["grid"]
        gx, gz = np.meshgrid(np.arange(lo[0] + s * 0.5, hi[0], s), np.arange(lo[1] + s * 0.5, hi[1], s), indexing="ij")
        q = np.stack([gx.ravel(), gz.ravel()], 1)
        q = q + 0.3 * s * np.stack([perlin(q[:, 0] * 9.7, q[:, 1] * 9.7, 3), perlin(q[:, 0] * 9.7, q[:, 1] * 9.7, 4)], 1)
        if len(q):
            pts.append(q[samp(F, o, q) > L["ring"] + 0.33 * s])
    pts = np.vstack(pts)
    v, _, f, _, _, _ = delaunay_2d_cdt([Vector(p) for p in pts.tolist()], edges, [], 0, 1e-5, False)
    p = np.array([(a.x, a.y) for a in v])
    t = np.array([a for a in f if len(a) == 3], np.int64).reshape(-1, 3)
    t = t[within(p[t].mean(1), loops)]
    a, b, c = p[t[:, 0]], p[t[:, 1]], p[t[:, 2]]
    turn = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    t = np.where((turn < 0)[:, None], t[:, [0, 2, 1]], t)[np.abs(turn) > 1e-9]
    used, back = np.unique(t, return_inverse=True)
    p, t = p[used], back.reshape(-1, 3)
    h = 0.003
    d = depth(p)
    dx = (depth(p + [h, 0]) - depth(p - [h, 0])) / (2 * h)
    dz = (depth(p + [0, h]) - depth(p - [0, h])) / (2 * h)
    lim = np.maximum(1.0, np.hypot(dx, dz) / 0.8)
    n = face.normal(dx / lim, dz / lim)
    col = np.tile(np.array(colour, float), (len(p), 1))
    pile.add(face.at(p, d), n, t, col, None if uv is None else uv(p))
    if rows == 0:
        return
    # The broken edge, from the visible face back to the laths.
    e = np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    key = e[:, 0] * len(p) + e[:, 1]
    e = e[~np.isin(key, e[:, 1] * len(p) + e[:, 0])]
    way = p[e[:, 1]] - p[e[:, 0]]
    out = np.zeros_like(p)
    right = unit(np.stack([way[:, 1], -way[:, 0]], 1))
    np.add.at(out, e[:, 0], right)
    np.add.at(out, e[:, 1], right)
    rim, back = np.unique(e, return_inverse=True)
    e, out, q, dq = back.reshape(-1, 2), unit(out[rim]), p[rim], d[rim]
    m = len(rim)
    wob = perlin(q[:, 0] * 71, q[:, 1] * 71, 9)
    side = out[:, :1] * face.e1 + out[:, 1:2] * face.e2
    steps = [(0.0, 0.0, 0.75)]
    if rows == 2:
        steps.append((0.0016 + 0.0012 * wob, min(0.003, thick * 0.3), 0.15))
    steps.append((-0.002 + 0.004 * wob if rows == 2 else 0.0, thick, -0.1))
    vs, ns, cs = [], [], []
    for i, (push, back_, lean) in enumerate(steps):
        vs.append(face.at(q + out * np.reshape(push, (-1, 1)), dq - back_))
        ns.append(unit(side + lean * face.n))
        cc = np.tile(np.array(colour, float), (m, 1))
        cc[:, 1] = 1.0
        cc[:, 2] *= 1.0 if i < len(steps) - 1 else 0.45
        cs.append(cc)
    ts = []
    for r in range(len(steps) - 1):
        a0, b0, a1, b1 = e[:, 0] + r * m, e[:, 1] + r * m, e[:, 0] + (r + 1) * m, e[:, 1] + (r + 1) * m
        ts += [np.stack([a0, a1, b0], 1), np.stack([b0, a1, b1], 1)]
    v = np.vstack(vs)
    pile.add(v, np.vstack(ns), np.vstack(ts), np.vstack(cs), None if uv is None else np.tile(uv(q), (len(steps), 1)))


def box(pile, centre, size, colour, uv=(0, 0), turn=None, taper=None, skip=()):
    """A box. `turn` is a 3x3 whose columns are its axes; `taper` squeezes and shifts the +x end."""
    turn = np.eye(3) if turn is None else np.asarray(turn, float)
    h = np.array(size, float) / 2
    for ax in range(3):
        for s in (-1, 1):
            if (ax, s) in skip:
                continue
            a, b = (ax + 1) % 3, (ax + 2) % 3
            q = np.zeros((4, 3))
            q[:, ax] = s
            q[:, a] = [-1, 1, 1, -1]
            q[:, b] = [-1, -1, 1, 1]
            if taper is not None:
                end = q[:, 0] > 0
                q[end, 1:] = q[end, 1:] * taper[0] + np.array(taper[1:3])
                q[end, 0] += q[end, 2] * taper[3]
            n = np.zeros(3)
            n[ax] = s
            v = (q * h) @ turn.T + np.array(centre, float)
            t = [(0, 1, 2), (0, 2, 3)] if s > 0 else [(0, 2, 1), (0, 3, 2)]
            c = np.array(colour, float)
            if uv is not None and len(np.shape(uv)) == 1 and len(uv) == 3:      # wood: metres along and across the grain
                w = q * h
                u = np.stack([w[:, 0] + uv[0], (w[:, 1] if ax != 1 else w[:, 2]) + (0.0 if ax != 2 else 0.013) + uv[1]], 1)
            else:
                u = uv
            pile.add(v, turn @ n, t, c, u)


def basis(x, up=(0, 1, 0)):
    """Axes whose first one points along x and whose second is as near `up` as it can be."""
    x = unit(x)
    z = np.cross(x, up)
    if np.linalg.norm(z) < 1e-4:
        z = np.cross(x, (0, 0, 1))
    z = unit(z)
    return np.stack([x, np.cross(z, x), z], 1)


def tube(pile, path, r, sides, colour, uv, cap=False, inside=False, wob=0.0):
    """A round bar along a path; r may change along it."""
    path = np.asarray(path, float)
    r = np.broadcast_to(np.asarray(r, float), len(path))
    d = unit(np.gradient(path, axis=0))
    ref = np.array((0, 1, 0)) if abs(d[0][1]) < 0.9 else np.array((1, 0, 0))
    u = unit(np.cross(d[0], ref))
    v, n = [], []
    for i in range(len(path)):
        u = unit(u - d[i] * np.dot(u, d[i]))
        w = np.cross(d[i], u)
        a = np.arange(sides) * 2 * math.pi / sides
        ring = np.cos(a)[:, None] * u + np.sin(a)[:, None] * w
        rr = r[i] * (1 + wob * perlin(a * 1.7 + i * 3.1, a * 0 + i * 1.3, 5))
        v.append(path[i] + ring * np.reshape(rr, (-1, 1)))
        n.append(ring)
    t = []
    for i in range(len(path) - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            t += [(a, b, a + sides), (b, b + sides, a + sides)]
    t = np.array(t)
    v, n = np.vstack(v), np.vstack(n)
    c = np.asarray(colour, float)
    if c.ndim == 2:
        c = np.repeat(c, sides, 0)
    pile.add(v, n, t, c, uv)
    if inside:
        pile.add(v, -n, t[:, [0, 2, 1]], np.asarray(colour, float) * [0.35, 0.35, 0.35, 1], uv)
    if cap:
        cc = c if c.ndim == 1 else c[0]
        for i, s in ((0, -1), (len(path) - 1, 1)):
            ring = v[i * sides:(i + 1) * sides]
            tt = [(0, k, k + 1) if s > 0 else (0, k + 1, k) for k in range(1, sides - 1)]
            pile.add(ring, d[i] * s, tt, cc, uv)


RIB = 0.0150        # upper_iron.gdshader draws the shine on the ribs at the same step


def rebar(pile, path, r=0.0078, sides=8, ribs=True, bare=0.0):
    """Ribbed steel, ribs and all: they stand a millimetre proud, slanted, two to the inch. The first
    UV tells the shader how far along and round the bar it is, moved out to 10 and beyond."""
    path = np.asarray(path, float)
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    if ribs:
        pitch = RIB
        at = np.arange(0, along[-1], pitch)
        at = at[at > bare]
        high = np.concatenate([np.zeros(1), np.tile([0.0, 1.0, 1.0, 0.0], len(at)) * 0.0014])
        at = np.concatenate([[0.0], (at[:, None] + pitch * np.array([0.04, 0.30, 0.52, 0.80])).ravel()])
        high, at = high[at < along[-1]], at[at < along[-1]]
    else:
        at, high = along, np.zeros(len(along))
    q = np.stack([np.interp(at, along, path[:, k]) for k in range(3)], 1)
    d = unit(np.gradient(q, axis=0))
    u = unit(np.cross(d[0], (0, 1, 0) if abs(d[0][1]) < 0.9 else (1, 0, 0)))
    v, n, uv = [], [], []
    a = np.arange(sides + 1) * 2 * math.pi / sides
    for i in range(len(q)):
        u = unit(u - d[i] * np.dot(u, d[i]))
        ring = np.cos(a)[:, None] * u + np.sin(a)[:, None] * np.cross(d[i], u)
        # Rust has eaten some of it thinner and swollen the rest.
        worn = smooth(-0.45, 0.35, perlin(np.cos(a) * 0.6 + 9, np.sin(a) * 0.6 + at[i] * 13, 6))
        rr = r * (1 + 0.24 * perlin(np.cos(a) * 0.9 + 3, np.sin(a) * 0.9 + at[i] * 17, 5) + 0.10 * perlin(np.cos(a) * 2 + 5, np.sin(a) * 2 + at[i] * 70, 7)) + high[i] * (0.55 + 0.45 * np.abs(np.sin(a))) * worn
        slant = 0.0062 * np.cos(a) if ribs else 0.0
        v.append(q[i] + ring * rr[:, None] + d[i] * np.reshape(slant * np.ones(sides + 1), (-1, 1)))
        n.append(ring)
        uv.append(np.stack([10 + np.full(sides + 1, at[i]), np.arange(sides + 1) / sides], 1))
    t = []
    for i in range(len(q) - 1):
        for k in range(sides):
            a_, b_ = i * (sides + 1) + k, i * (sides + 1) + k + 1
            t += [(a_, b_, a_ + sides + 1), (b_, b_ + sides + 1, a_ + sides + 1)]
    V = np.vstack(v)
    N = np.vstack(n)
    if ribs:            # let the ribs shade: normals from the shape itself
        T = np.array(t)
        fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        N2 = np.zeros_like(V)
        for k in range(3):
            np.add.at(N2, T[:, k], fn)
        N = unit(unit(N2) + 0.25 * N)
    pile.add(V, N, t, (*RUST, 1.0), np.vstack(uv))
    for i, way in ((0, -1), (len(q) - 1, 1)):
        tt = [(0, k, k + 1) if way > 0 else (0, k + 1, k) for k in range(1, sides - 1)]
        pile.add(v[i][:-1], d[i] * way, tt, (*RUST, 1.0), (0.9, 0.2))


def hull(pile, points, colour, uv, turn=None, centre=(0, 0, 0)):
    """The convex shell round some points, flat faces: broken stone."""
    bm = bmesh.new()
    for p in points:
        bm.verts.new(p)
    bmesh.ops.convex_hull(bm, input=bm.verts, use_existing_faces=False)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    turn = np.eye(3) if turn is None else turn
    c0 = np.mean(points, 0)
    for f in bm.faces:
        q = np.array([v.co for v in f.verts])
        n = np.cross(q[1] - q[0], q[2] - q[0])
        if np.dot(n, q.mean(0) - c0) < 0:
            q, n = q[[0, 2, 1]], -n
        pile.add(q @ turn.T + np.array(centre), turn @ unit(n), [(0, 1, 2)], colour, uv)
    bm.free()


def rot(axis, a):
    c, s = math.cos(a), math.sin(a)
    m = np.eye(3)
    i, j = [(1, 2), (2, 0), (0, 1)][axis]
    m[i, i], m[i, j], m[j, i], m[j, j] = c, -s, s, c
    return m


# ---------------------------------------------------------------- broken stone, roots

def pebble(pile, at, size, own, rng):
    """A stone: rounded, one or two sides knocked flat."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2 if size > 0.02 else 1, radius=1.0)
    v = np.array([q.co for q in bm.verts])
    t = np.array([[q.index for q in f.verts] for f in bm.faces])
    bm.free()
    for _ in range(3):
        d = unit(rng.normal(0, 1, 3))
        over = np.maximum(v @ d - rng.uniform(0.45, 0.8), 0)
        v = v - over[:, None] * d
    v = v * (1 + 0.16 * perlin(v[:, 0] * 1.7 + own * 9, v[:, 1] * 1.7 + v[:, 2], 15))[:, None] * (size, size * rng.uniform(0.55, 0.85), size * rng.uniform(0.7, 1))
    v = v @ (rot(1, rng.uniform(0, 6)) @ rot(0, rng.normal(0, 0.6))).T + at
    split(pile, v, t, np.tile((own, 1.0, 0.95, CONCRETE), (len(v), 1)), 42)


def shelf(pile, at, way, size, own, rng):
    """A tongue of one layer: flat above and below, snapped off all round. `way` points into the hole."""
    n = 15
    a = np.arange(n) * 2 * math.pi / n + rng.uniform(-0.12, 0.12, n)
    r = rng.uniform(0.72, 1.06, n)
    q = np.stack([np.cos(a) * r * size[0] / 2, np.sin(a) * r * size[1] / 2], 1)
    rings, y0 = [], size[2] / 2
    for f, y in ((0.0, -y0), (0.55, -y0 * 1.02), (0.93, -y0 * 0.86), (1.0, -y0 * 0.30), (0.97, y0 * 0.35), (0.90, y0), (0.5, y0 * 1.04), (0.0, y0)):
        w = f + (0.045 * rng.normal(0, 1, n) if f > 0.6 else 0)
        rings.append(np.stack([q[:, 0] * w, y + 0.004 * rng.normal(0, 1, n) * (f > 0), q[:, 1] * w], 1))
    v = np.vstack(rings)
    k = np.arange(n)
    j = (k + 1) % n
    t = np.vstack([np.vstack([np.stack([i * n + k, i * n + n + k, i * n + j], 1), np.stack([i * n + j, i * n + n + k, i * n + n + j], 1)]) for i in range(len(rings) - 1)])
    fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    t = t[np.linalg.norm(fn, axis=1) > 1e-9]
    if np.sum(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]) * v[t].mean(1)) < 0:
        t = t[:, [0, 2, 1]]
    turn = np.stack([way, (0, 1, 0), np.cross(way, (0, 1, 0))], 1) @ rot(2, rng.uniform(-0.16, 0.04)) @ rot(0, rng.normal(0, 0.07))
    split(pile, v @ turn.T + np.array(at), t, np.tile((own, 1.0, 0.95, CONCRETE), (len(v), 1)), 40)


def hair_roots(pile, at, n, long, rng, spread=0.05, near=True):
    """A bunch of roots that found the hole and went on down, looking for water."""
    at = np.array(at, float)
    for i in range(n if near else n // 3):
        big = i < max(2, n // 9)
        thick = rng.uniform(0.0036, 0.0078) if big else 0.0026 * rng.random() ** 2 + 0.0008
        length = long * (rng.uniform(0.7, 1.05) if big else rng.uniform(0.25, 0.9))
        k = max(7, int(length / (0.030 if big else 0.042))) if near else 4
        p = [at + (rng.normal(0, spread), rng.uniform(-0.01, 0.05), rng.normal(0, spread))]
        d = np.array((rng.normal(0, 0.30), -0.8, rng.normal(0, 0.30)))
        turn, curl = np.zeros(3), 0.17 if big else 0.22
        for j in range(k - 1):
            turn = turn * 0.72 + rng.normal(0, curl, 3) * (1, 0.4, 1)         # bends run on for a while before they change
            d = unit(d * 0.70 + turn * 0.60 + np.array((0, -0.42, 0)))
            p.append(p[-1] + d * length / k)
        shade = rng.uniform(0.55, 1.5)
        c = (ROOT[0] * shade, ROOT[1] * shade, ROOT[2] * shade, 0)
        fat = thick * np.linspace(1, 0.30, k) ** 1.3 * (1 + 0.22 * np.array([float(perlin(j * 0.9, i * 3.3, 14)) for j in range(k)]))
        tube(pile, p, fat * (1 if near else 1.6), (6 if big else 3) if near else 3, c, (0.95, 0), wob=0.25)
        if near:
            for j in range(2, k - 1):
                if rng.random() < (0.55 if big else 0.16):
                    e = unit(np.array((rng.normal(0, 1), -0.5, rng.normal(0, 1))))
                    m = rng.uniform(0.03, 0.14) if big else rng.uniform(0.015, 0.05)
                    q = p[j]
                    tube(pile, [q, q + e * m * 0.4, q + e * m * 0.7 - (0, m * 0.22, 0), q + e * m * 0.85 - (0, m * 0.55, 0)], fat[j] * np.array([0.45, 0.3, 0.22, 0.1]), 3, c, (0.95, 0))
    # The earth they still hold.
    if near:
        for _ in range(7):
            size = rng.uniform(0.010, 0.030)
            pts = unit(rng.normal(0, 1, (10, 3))) * (size, size * 0.8, size)
            hull(pile, pts, (0.052, 0.042, 0.030, 0.0), (0.98, 0.0), centre=at + (rng.normal(0, spread * 0.8), rng.uniform(0.0, 0.05), rng.normal(0, spread * 0.8)))


def simplify(V, T, col, target):
    me = bpy.data.meshes.new("dense")
    me.from_pydata(V.tolist(), [], T.tolist())
    at = me.attributes.new("c", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", col.astype(np.float32).ravel())
    ob = bpy.data.objects.new("dense", me)
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new("d", "DECIMATE")
    mod.ratio = min(1.0, target / len(T))
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    ev.calc_loop_triangles()
    v = np.zeros(len(ev.vertices) * 3, np.float32)
    ev.vertices.foreach_get("co", v)
    t = np.zeros(len(ev.loop_triangles) * 3, np.int32)
    ev.loop_triangles.foreach_get("vertices", t)
    c = np.zeros(len(ev.vertices) * 4, np.float32)
    ev.attributes["c"].data.foreach_get("color", c)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return v.reshape(-1, 3).astype(float), t.reshape(-1, 3), c.reshape(-1, 4).astype(float)


def split(pile, V, T, col, angle, uv=None):
    """Round where it is round, sharp where it breaks."""
    q = V[T]
    fn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    size = np.linalg.norm(fn, axis=1, keepdims=True)
    unit_n = fn / np.maximum(size, 1e-12)
    lim = math.cos(math.radians(angle))
    round_ = [[] for _ in V]
    for i, t in enumerate(T.tolist()):
        for a in t:
            round_[a].append(i)
    made, v, n, c, t2 = {}, [], [], [], []
    for i, t in enumerate(T.tolist()):
        tri = []
        for a in t:
            fs = [f for f in round_[a] if unit_n[f] @ unit_n[i] > lim]
            nn = unit(fn[fs].sum(0))
            key = (a, tuple(np.round(nn, 2)))
            if key not in made:
                made[key] = len(v)
                v.append(V[a])
                n.append(nn)
                c.append(col[a])
            tri.append(made[key])
        t2.append(tri)
    pile.add(np.array(v), np.array(n), np.array(t2), np.array(c), uv)


# ---------------------------------------------------------------- writing it out

def make(name, piles):
    """One object, one surface per material."""
    piles = [(m, p) for m, p in piles if p.count]
    v = np.vstack([np.vstack(p.v) for _, p in piles])
    n = np.vstack([np.vstack(p.n) for _, p in piles])
    c = np.vstack([np.vstack(p.c) for _, p in piles])
    u = np.vstack([np.vstack(p.u) for _, p in piles])
    t, slot, k = [], [], 0
    for i, (_, p) in enumerate(piles):
        t.append(np.vstack(p.t) + k)
        slot.append(np.full(len(t[-1]), i))
        k += p.count
    t, slot = np.vstack(t), np.concatenate(slot)
    q = v[t]
    good = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1) > 1e-10
    t, slot = t[good], slot[good]
    turn = lambda a: np.stack([a[:, 0], -a[:, 2], a[:, 1]], 1)
    me = bpy.data.meshes.new(name)
    me.from_pydata(turn(v).tolist(), [], t.tolist())
    for m, _ in piles:
        me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
    me.polygons.foreach_set("material_index", slot.astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(t), bool))
    at = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.clip(c, 0, 1).astype(np.float32).ravel())
    me.color_attributes.active_color = at
    uv = me.uv_layers.new(name="UVMap")
    # glTF counts V from the top.
    flat = u[t.ravel()]
    uv.data.foreach_set("uv", np.stack([flat[:, 0], 1 - flat[:, 1]], 1).astype(np.float32).ravel())
    me.normals_split_custom_set_from_vertices(unit(turn(n)).tolist())
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    print("  %-16s %6d triangles  %s" % (name, len(t), ", ".join("%s %d" % (m, p.tris()) for m, p in piles)))
    return ob


def export(path, obs):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_vertex_color="ACTIVE", export_all_vertex_colors=False,
                              export_materials="EXPORT", export_animations=False, export_yup=True)
    print("wrote", path, "%d kB" % (os.path.getsize(path) // 1024))
