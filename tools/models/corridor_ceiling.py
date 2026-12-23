"""The corridor's ceiling, its beams, and everything fixed up there.

  blender -b --factory-startup -P tools/models/corridor_ceiling.py -- [--part ceiling,services] [--bays 1]

Writes assets/models/own/corridor/ceiling.glb (stands in for the flat ceiling),
services.glb (pipes, fittings, cables, roots, the way out at the far end) and
ceiling_marks.png (stains, hairline cracks, grime: one map for the whole lid).

How it was built, and how it came down. A concrete slab with one mat of ribbed
bars, on concrete beams. Under it battens, laths nailed across them 38 mm apart,
and 15 mm of plaster that hangs on the laths by what squeezed through the gaps.
When the roof let the rain in, the keys rotted: the plaster cracked into plates
and each plate sags its own way. Over one leak laths and all have fallen. Under
the hole in the roof the water got into the steel, the steel swelled, and the
slab itself broke through: that is the hole the sky comes in by. Paint and skim
coat still cling to about half of what is left.

Everything is worked out on a 4 mm grid of the plan (x along the corridor, z
across it), traced to outlines and triangulated, so an edge is where the crack
is and flat plaster costs almost nothing. Lengths are metres, axes are Godot's
(Y up); they are turned to Blender's only when the mesh is made.

room_ceilings.py borrows all of this for the kitchen and the exam room: it sets the
names in capitals below to its own room and calls the same functions.
"""
import argparse
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

ap = argparse.ArgumentParser()
ap.add_argument("--part", default="ceiling,services")
ap.add_argument("--stand", default="", help="folder: write every object by itself instead")
ap.add_argument("--bays", default="", help="only these bays (0..4), to look at one quickly")
A = ap.parse_known_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])[0]
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "models", "own", "corridor")
os.makedirs(OUT, exist_ok=True)

G = 0.004                       # the grid
LID = 3.0                       # height of the flat ceiling this stands in for
THICK = 0.015                   # plaster
BEAMS, HALF = [1.6, 6.0, 10.0, 14.15], 0.16
BAYS = [(0.0, 1.43), (1.77, 5.83), (6.17, 9.83), (10.17, 13.98), (14.32, 16.0)]
WALL_N, WALL_S = 4.7, 7.9       # the faces of the two long walls
Z0, Z1 = WALL_N - 0.08, WALL_S + 0.08       # a little into them
MID = 6.3
RAGGED = 1.0                    # how torn the outline of a bare patch is
SKY_BAY = 2                     # the stretch the hole in the slab is in; none in other rooms
SEED = 0
# Where plaster and laths have fallen and you look up at the battens: x, z, half length, half width.
HOLES = [(5.08, 5.55, 0.42, 0.56)]
# Where the slab itself has gone: the opening cut in building.gd, x0 x1 z0 z1.
SKY = (7.2, 8.5, 5.8, 6.8)
SKY_C = ((SKY[0] + SKY[1]) / 2, (SKY[2] + SKY[3]) / 2)
# Where only the plaster has fallen and the laths show.
BARE = [(4.96, 5.50, 0.62, 0.72), (3.10, 7.50, 0.42, 0.21), (2.35, 4.98, 0.36, 0.20), (6.62, 7.15, 0.30, 0.24), (9.20, 5.10, 0.44, 0.24),
        (9.35, 7.30, 0.34, 0.26), (12.15, 7.20, 0.50, 0.30), (11.2, 5.05, 0.36, 0.22), (15.0, 5.6, 0.35, 0.30)]
# Undersides of the openings' heads: x0, x1, y, z0, z1.
HEADS = [(3.5, 4.6, 2.1, 7.9, 8.1), (6.6, 7.7, 2.1, 7.9, 7.98), (11.0, 12.1, 2.1, 7.9, 8.0)] + [(x, x + 1.1, 2.1, 4.5, 4.7) for x in (3.5, 6.6, 8.5, 12.5)]
JOISTS = [4.90, 5.30, 5.70, 6.10, 6.50, 6.90, 7.30, 7.70]
NEAR = dict(tol=0.0036, ring=0.016, grid=0.15, rows=2, small=0.0011)
FAR = dict(tol=0.0085, ring=0.0, grid=0.45, rows=1, small=0.014)

# What the vertex colour means to hero_ceiling.gdshader:
#   r  a number of its own for every plate, so no two show the same piece of the scan
#   g  how freshly broken: 1 on the crumbled edges
#   b  how open to the room: 0 deep in a hole
#   a  what it is (below)
PLASTER, SKIN, CONCRETE, BRICK = 0.0, 0.33, 0.66, 1.0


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


CEILING = Face((0, LID, 0), (1, 0, 0), (0, 0, 1))        # looks down
END_WALL = Face((15.862, 0, 0), (0, 0, 1), (0, 1, 0))     # looks back down the corridor


def sheet(pile, face, F, o, depth, L, thick=THICK, colour=(0, 0, 1, 0), rows=None, uv=None, rng=None, tol=None, inner=True, both=False):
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
    if both:                # seen from behind as well: something that hangs free
        behind = col.copy()
        behind[:, 1], behind[:, 2] = 0.8, 0.55
        pile.add(face.at(p, d - thick), -n, t[:, [0, 2, 1]], behind, None if uv is None else uv(p))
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


RIB = 0.0150        # hero_services.gdshader draws the shine on the ribs at the same step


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


# ---------------------------------------------------------------- the lid

def holes_at(x, z, list_, seed, amount=1.0):
    """Where something has fallen: never an oval, always two or three falls that ran together."""
    wx, wz = jag(x, z, seed, amount)
    out = np.full(np.shape(x), -9.0, np.float32)
    for i, e in enumerate(list_):
        r = np.random.default_rng(seed * 100 + i)
        for k in range(3):
            f = (1.0, 0.72, 0.55)[k] * (0.86 if k == 0 else 1)
            a = r.uniform(0, 2 * math.pi)
            q = (e[0] + (k > 0) * math.cos(a) * e[2] * 0.62, e[1] + (k > 0) * math.sin(a) * e[3] * 0.62, e[2] * f * r.uniform(0.85, 1.2), e[3] * f * r.uniform(0.85, 1.2))
            out = np.maximum(out, ellipse(wx, wz, q))
    return out


def sky_gap(x, z, grow=0.0):
    """Distance inside (+) or outside (-) the hole through the slab."""
    a, b = np.abs(x - SKY_C[0]) / (0.62 + grow), np.abs(z - SKY_C[1]) / (0.47 + grow)
    return (1 - (a ** 3 + b ** 3) ** (1 / 3)) * (0.5 + grow)


def droop(p):
    """How far the ceiling as a whole has come down here: worst round the holes, nothing at the walls."""
    x, z = p[:, 0], p[:, 1]
    d = 0.0070 + 0.0085 * fbm(x, z, 0.8, 2, 71)
    for e in HOLES:
        d = d + 0.012 * np.exp(-(np.maximum(0, -ellipse(x, z, e)) / 0.16) ** 2)
    d = d + 0.010 * np.exp(-(np.maximum(0, -sky_gap(x, z)) / 0.30) ** 2)
    wall = np.minimum(z - WALL_N, WALL_S - z)
    return d * smooth(-0.02, 0.35, wall) + 0.0012 * fbm(x, z, 9, 2, 72)


def bay_plates(k):
    """Work out the cracks of one bay: which plate every cell belongs to and how each hangs."""
    x0, x1 = BAYS[k]
    o = (x0, Z0)
    gx = np.arange(x0, x1 + G * 0.5, G, dtype=np.float32)
    gz = np.arange(Z0, Z1 + G * 0.5, G, dtype=np.float32)
    X, Z = np.meshgrid(gx, gz, indexing="ij")
    rng = np.random.default_rng(300 + k + SEED)
    wx, wz = jag(X, Z, 40 + k + SEED)
    # Plates are long the way the joists run, so the long cracks lead down the corridor.
    seeds, col = [], 0
    x = x0 - 0.2
    while x < x1 + 0.3:
        rows = max(3, round((Z1 - Z0) / 0.80)) + (col % 2)
        for r in range(rows):
            seeds.append((x + rng.uniform(-0.22, 0.22), Z0 + (r + 0.5) / rows * (Z1 - Z0) + rng.uniform(-0.16, 0.16)))
        x += rng.uniform(0.75, 1.15)
        col += 1
    best = np.full(X.shape, np.inf, np.float32)
    label = np.zeros(X.shape, np.int32)
    for i, s in enumerate(seeds):
        d = np.sqrt(((wx - s[0]) * 0.62) ** 2 + (wz - s[1]) ** 2)
        m = d < best
        best, label = np.where(m, d, best), np.where(m, i, label)
    gap = 0.0002 + 0.0120 * smooth(0.16, 0.85, fbm(X, Z, 1.6, 3, 81)) * (0.35 + 0.9 * smooth(-0.5, 0.6, fbm(X, Z, 9, 2, 82))) + 0.0016 * smooth(-0.2, 0.7, fbm(X, Z, 14, 2, 83))
    bare = holes_at(X, Z, BARE, 60 + k + SEED, RAGGED)
    hole = holes_at(X, Z, HOLES, 65, 0.8)
    if k == SKY_BAY:
        jx, jz = jag(X, Z, 66, 0.9)
        bare = np.maximum(bare, sky_gap(jx, jz, 0.27))
        hole = np.maximum(hole, sky_gap(X, Z, 0.36))
    # Paint and skim: big islands with rounded bays, thinner where the water came.
    leak = np.zeros_like(X)
    for e in HOLES + BARE:
        leak = np.maximum(leak, np.exp(-np.maximum(0, -ellipse(X, Z, e)) / 0.22))
    leak = np.maximum(leak, 0.8 * np.exp(-np.maximum(0, -sky_gap(X, Z, 0.2)) / 0.25))
    keep = 0.20 + fbm(X + 0.25 * fbm(X, Z, 2.0, 2, 90), Z, 1.15, 3, 91) + 0.16 * fbm(X, Z, 7, 3, 92) - 0.42 * leak
    cx, cz = cells(X, Z, 0.045, 93)
    keep = keep + 0.07 * fbm(cx, cz, 13, 1, 94)
    curl = smooth(-0.1, 0.65, fbm(X, Z, 3.1, 2, 95))
    # Distances the map of marks needs: to the nearest crack, and into the paint from its edge.
    split_ = np.zeros(X.shape, bool)
    split_[:-1] |= label[:-1] != label[1:]
    split_[:, :-1] |= label[:, :-1] != label[:, 1:]
    crack = edt(~(split_ | (bare > 0)), reach=0.06)
    skin = np.where(keep > 0, edt(keep > 0, reach=0.05), -edt(keep <= 0, reach=0.05))
    return dict(crack=crack, skin=skin, k=k, o=o, X=X, Z=Z, label=label, seeds=seeds, gap=gap, bare=bare, hole=hole, keep=keep, curl=curl, rng=rng)


def build_bay(b, L, plaster, wood):
    o, rng = b["o"], np.random.default_rng(500 + b["k"])
    label, near = b["label"], L.get("near", L["rows"] == 2)
    coat = L.get("coat", 0.0026)          # paint and the skim it brought down with it
    for i, seed in enumerate(b["seeds"]):
        pid, off = float(rng.random()), 0.0085 * rng.random()
        tilt = rng.normal(0, 0.0095, 2)
        lip = 0.0035 * rng.random()
        mine = label == i
        if mine.sum() < 200:
            continue
        ii, jj = np.nonzero(mine)
        a0, a1 = max(0, ii.min() - 3), min(label.shape[0], ii.max() + 4)
        b0, b1 = max(0, jj.min() - 3), min(label.shape[1], jj.max() + 4)
        w = (slice(a0, a1), slice(b0, b1))
        ow = (o[0] + a0 * G, o[1] + b0 * G)
        E = edt(np.pad(mine[w], 1, constant_values=True))[1:-1, 1:-1] - 0.5 * G
        F = np.minimum(np.where(mine[w], E - b["gap"][w], -0.004), -b["bare"][w])
        mid = np.array([seed[0], seed[1]])
        if a0 > 0 and a1 < label.shape[0]:
            mid = np.array([ow[0] + (a1 - a0) * G * 0.5, ow[1] + (b1 - b0) * G * 0.5])
        edge = np.minimum(np.maximum(F, 0), 0.2)

        def hang(p, tilt=tilt, off=off, mid=mid, edge=edge, ow=ow, lip=lip):
            wall = smooth(-0.02, 0.3, np.minimum(p[:, 1] - WALL_N, WALL_S - p[:, 1]))
            d = droop(p) + wall * (off + (p - mid) @ tilt) + lip * np.exp(-samp(edge, ow, p) / 0.02)
            return np.clip(d, -0.002, 0.0235)

        sheet(plaster, CEILING, F, ow, hang, L, colour=(pid, 0, 1, PLASTER))
        # What still clings to it.
        S = np.minimum(F - 0.0035, (edt(np.pad(b["keep"][w] > 0, 1, constant_values=False))[1:-1, 1:-1] - 0.5 * G))
        S = np.where(b["keep"][w] > 0, S, -0.004)
        if "craze" in b:            # cracks of its own that the plaster under it does not have
            S = np.minimum(S, b["craze"][w])
        ES = np.minimum(np.maximum(S, 0), 0.2)
        cu = b["curl"][w]

        def cling(p, ES=ES, cu=cu, ow=ow, hang=hang):
            return np.minimum(hang(p) + coat - 0.0004 + 0.0085 * samp(cu, ow, p) * np.exp(-samp(ES, ow, p) / 0.011), 0.0295)

        sheet(plaster, CEILING, S, ow, cling, L, thick=coat, colour=(pid, 0, 1, SKIN), rows=1 if near else 0, tol=L["tol"] * 1.15)

    # Behind it: the laths, dark, seen only through the cracks.
    grain = lambda p: np.stack([p[:, 1] * 1.0, p[:, 0] * 1.0], 1)
    back = dict(L, ring=0.0, grid=0.8, small=0.01)
    sheet(wood, CEILING, -b["hole"] - 0.01, o, lambda p: np.full(len(p), -0.0175), back, colour=(0.3, 0, 0.16, 0), rows=0, tol=0.02, uv=grain)
    if "laths" in b:                      # another room's, nailed up by somebody else
        b["laths"](b, L, wood)
        return
    # Where the plaster is gone they are real, each its own strip, some of them missing.
    zs = np.arange(Z0, Z1, 0.006)
    span = BAYS[b["k"]]
    for x in np.arange(span[0] + 0.02, span[1], 0.039 if near else 0.078):
        wide = 0.0305 if near else 0.05
        r = rng.random(8)
        line = np.stack([np.full(len(zs), x), zs], 1)
        show = (samp(b["bare"], o, line) > -0.03) & (samp(b["hole"], o, line) < 0.0)
        if not show.any():
            continue
        cut = np.flatnonzero(np.diff(np.concatenate([[0], show.astype(int), [0]])))
        for a, c in zip(cut[::2], cut[1::2]):
            za, zc = zs[a], zs[c - 1]
            if zc - za < 0.03 or r[0] < 0.07:
                continue
            at_hole = samp(b["hole"], o, np.array([[x, za - 0.012], [x, zc + 0.012]])) > -0.005
            if at_hole.all():
                continue            # nothing left to hold it up
            for end, broken in enumerate(at_hole):
                stretch = rng.uniform(-0.01, 0.10) if broken else 0.0
                if end == 0:
                    za -= stretch
                else:
                    zc += stretch
            sag = rng.uniform(0.0, 0.006)
            y = LID + 0.0155 - sag
            col = (float(r[1]), 0.0, 0.62, 0)
            d = np.array((0.0, 0.0, 1.0)) if at_hole[1] or not at_hole[0] else np.array((0.0, 0.0, -1.0))
            droops = rng.uniform(0.0, 0.16) if at_hole.any() else 0.0
            d = unit(d + np.array((rng.normal(0, 0.012), -droops, 0)))
            root = np.array((x, y, za if d[2] > 0 else zc))
            n = zc - za
            tp = (0.45, rng.uniform(-0.3, 0.3), rng.uniform(-0.4, 0.4), rng.uniform(-0.02, 0.02)) if at_hole.any() else None
            box(wood, root + d * n * 0.5, (n, 0.0065, wide), col, uv=(r[2] * 5, x * 3 + r[3], 0), turn=basis(d), taper=tp, skip=((0, -1),) if near else ((0, -1), (0, 1), (1, 1)))
    build_cavity(b, L, wood, rng)


def build_cavity(b, L, wood, rng):
    """What is above the holes: joists, a trimmer, the underside of the boards."""
    for h, e in enumerate(HOLES):
        if not BAYS[b["k"]][0] < e[0] < BAYS[b["k"]][1]:
            continue
        x0, x1 = e[0] - e[2] - 0.12, e[0] + e[2] + (0.12 if h == 0 else 0.02)
        x1 = min(x1, BAYS[b["k"]][1] + 0.1)
        for z in JOISTS:
            if abs(z - e[1]) > e[3] + 0.18:
                continue
            tilt = rng.normal(0, 0.006)
            if h == 0 and abs(z - 5.70) < 0.01:
                # The joist over the worst of it has rotted through and hangs.
                box(wood, (x0 + 0.27, 3.058, z), (0.54, 0.088, 0.048), (0.42, 0, 0.55, 0), uv=(0.3, 1.1, 0), turn=basis((1, -0.05, 0.01)), taper=(0.6, -0.35, 0.2, 0.05))
                box(wood, (x1 - 0.16, 3.066, z + 0.004), (0.34, 0.088, 0.048), (0.42, 0, 0.5, 0), uv=(1.3, 1.1, 0), turn=basis((-1, -0.02, 0.0)), taper=(0.55, 0.3, -0.3, -0.06))
                continue
            box(wood, ((x0 + x1) / 2, 3.067, z), (x1 - x0, 0.092, 0.048), (0.42 + tilt * 9, 0, 0.55, 0), uv=(z * 2.7, z, 0), turn=basis((1, tilt, 0)))
        # A cross piece between the joists, and the trimmer that closes the far side.
        if h == 0:
            box(wood, (e[0] + 0.05, 3.070, 5.50), (0.36, 0.07, 0.045), (0.8, 0, 0.5, 0), uv=(0.7, 0.4, 0), turn=basis((0.12, -0.03, 1)))
        box(wood, (x1, 3.066, e[1]), (2 * e[3] + 0.5, 0.094, 0.05), (0.15, 0, 0.62 if h else 0.42, 0), uv=(2.1, 0.9, 0), turn=basis((0, 0, 1)))
        box(wood, (x0, 3.066, e[1]), (2 * e[3] + 0.5, 0.094, 0.05), (0.6, 0, 0.42, 0), uv=(3.3, 0.2, 0), turn=basis((0, 0, 1)))
        if h == 0:
            box(wood, ((x0 + x1) / 2, 3.1215, e[1]), (x1 - x0 + 0.3, 0.002, 2 * e[3] + 0.8), (0.1, 0, 0.12, 0), uv=(0.5, 0.5, 0), skip=((1, 1), (0, 1), (0, -1), (2, 1), (2, -1)))
            z = e[1] - e[3] - 0.3
            while z < e[1] + e[3] + 0.3:
                wide = 0.118
                box(wood, ((x0 + x1) / 2, 3.1165 + rng.uniform(-0.002, 0.002), z), (x1 - x0, 0.004, wide), (float(rng.random()), 0, 0.3, 0),
                    uv=(rng.uniform(0, 4), z * 2, 0), skip=((1, 1), (0, 1), (0, -1)))
                z += wide + rng.uniform(0.003, 0.012)


# ---------------------------------------------------------------- the slabs, broken through

# Each torn slab: middle, half size of the opening at its top, height of its underside, how
# far the break spreads underneath, and whether a flat ceiling still hides behind it there.
SLAB = dict(c=SKY_C, half=(0.62, 0.47), y=3.0, spread=1.0, flat=False, seed=400, count=(560, 150))
ROOF = dict(c=(7.9, 6.3), half=(0.77, 0.77), y=6.2, spread=0.86, flat=True, seed=500, count=(420, 130))


def rim_at(a, h=SLAB):
    """The torn edge at the top of a slab, as a point for each angle."""
    c, d = np.cos(a), np.sin(a)
    r = (np.abs(c / h["half"][0]) ** 3.2 + np.abs(d / h["half"][1]) ** 3.2) ** (-1 / 3.2)
    return np.stack([h["c"][0] + c * r, h["c"][1] + d * r], -1)


def build_tear(L, pile, h, target):
    """A slab comes away in layers: wide where the steel swelled underneath, narrow on top,
    with ledges between. Worked as one skin pulled over that profile, then chipped."""
    near, sd = L["rows"] == 2, h["seed"]
    count, dense = (h["count"][0], 5) if near else (h["count"][1], 2)
    # How far out from the rim, how high, and which layer: 0 underneath .. 3 the top.
    prof = [(0.62, 0.018, 0), (0.46, 0.016, 0), (0.36, 0.013, 0), (0.285, 0.012, 0), (0.262, 0.020, 0.1), (0.250, 0.040, 0.2), (0.242, 0.050, 0.3), (0.215, 0.054, 0.7), (0.150, 0.056, 1), (0.104, 0.059, 1),
            (0.095, 0.080, 1.1), (0.086, 0.100, 1.2), (0.078, 0.116, 1.4), (0.050, 0.122, 1.8), (0.022, 0.126, 2), (0.004, 0.136, 2.1), (-0.006, 0.156, 2.3), (-0.004, 0.180, 2.6),
            (0.004, 0.197, 2.8), (0.030, 0.2035, 3)]
    if h["flat"]:
        prof = [(0.40, -0.004, 0), (0.32, -0.007, 0), (0.275, -0.008, 0)] + [(o, max(y, 0.004), k) for o, y, k in prof[4:]]
    rows = []
    for a, b in zip(prof[:-1], prof[1:]):
        k = max(1, int(dense * math.dist(a[:2], b[:2]) / 0.04))
        rows += [tuple(np.array(a) + (np.array(b) - np.array(a)) * i / k) for i in range(k)]
    rows = np.array(rows + [prof[-1]])
    rows[:, 0] *= h["spread"]
    ang = np.arange(count) * 2 * math.pi / count
    rim = rim_at(ang, h)
    arc = np.cumsum(np.linalg.norm(np.roll(rim, -1, 0) - rim, axis=1))
    way = np.stack([np.cos(ang), np.sin(ang)], 1)
    # Each layer breaks along its own jagged line.
    ring = lambda f, seed: fbm(np.cos(ang) * f * 0.5 + 7, np.sin(ang) * f * 0.5 - 3, 1.0, 3, seed)
    c1, _ = cells(arc, arc * 0, 0.13, sd + 1)
    c2, _ = cells(arc, arc * 0, 0.045, sd + 2)
    layers = np.array([swing * ring(3.4, sd + 10 + i) + chip * perlin(c1 * 17.0, c1 * 0 + i * 3.7, sd + 20 + i) + 0.4 * chip * perlin(c2 * 41.0, c2 * 0 + i * 5.1, sd + 30 + i)
                       for i, (swing, chip) in enumerate(((0.085, 0.045), (0.085, 0.060), (0.070, 0.055), (0.05, 0.04)))])
    if h["flat"]:
        layers[0] = np.minimum(layers[0], 0.0)
    li = np.clip(rows[:, 2], 0, 2.999).astype(int)
    lf = smooth(0.25, 0.75, np.clip(rows[:, 2], 0, 3) - li)
    shift = layers[li] * (1 - lf)[:, None] + layers[np.minimum(li + 1, 3)] * lf[:, None]
    shift[rows[:, 2] >= 2] = np.minimum(shift[rows[:, 2] >= 2], 0.018)        # never past the cut in the shell
    off = rows[:, 0][:, None] + shift * smooth(0.62, 0.34, rows[:, 0])[:, None]
    P = np.zeros((len(rows), count, 3))
    P[..., 0] = rim[None, :, 0] + way[None, :, 0] * off
    P[..., 2] = rim[None, :, 1] + way[None, :, 1] * off
    P[..., 1] = h["y"] + rows[:, 1][:, None]
    # Chip it: flat facets a few centimetres across, each set back and tipped its own way.
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(rows[:, :2], axis=0), axis=1))])
    S, T_ = np.meshgrid(along, arc, indexing="ij")
    N = unit(np.cross(np.roll(P, -1, 1) - np.roll(P, 1, 1), np.gradient(P, axis=0)))
    mid = int(np.argmin(np.abs(rows[:, 2] - 2.3)))
    if N[mid, 0] @ np.array((-way[0, 0], 0, -way[0, 1])) < 0:
        N = -N
    # Shelves first (the profile and its layers), then chunks: worn lumps with creases between
    # them, and a few faces that split off flat. Stones and sand are in the texture.
    def lumps(size, seed):
        """How far into its lump each point is (0 in the crease), and a number for the lump."""
        g1, g2 = np.floor(S / size), np.floor(T_ / size)
        d1, d2, own = np.full(S.shape, 9.0), np.full(S.shape, 9.0), np.zeros(S.shape)
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                h_ = _hash((g1 + i).astype(np.int64), (g2 + j).astype(np.int64), seed)
                d = np.hypot(S - (g1 + i + 0.1 + 0.8 * _RA[h_]) * size, (T_ - (g2 + j + 0.1 + 0.8 * _RB[h_]) * size) * 0.72)
                m = d < d1
                d2 = np.where(m, d1, np.minimum(d2, d))
                own = np.where(m, _RA[(h_ + 77) & 1023], own)
                d1 = np.where(m, d, d1)
        return np.clip((d2 - d1) / size, 0, 1), own

    big, own1 = lumps(0.125, sd + 41)
    mid_, own2 = lumps(0.052, sd + 51)
    crease = 1 - smooth(0.0, 0.30, big)
    move = 0.034 * (own1 - 0.5) + 0.008 * smooth(0.0, 0.30, big) + 0.0062 * smooth(0.0, 0.35, mid_) * (0.2 + own2) - 0.008 * crease
    # Here and there a piece broke off clean, leaving a flat tipped face.
    cx, cz = cells(S, T_, 0.125, sd + 41)
    flat = (0.10 + 0.24 * (own1 > 0.45)) * ((S - cx) * perlin(cx * 23, cz * 29, sd + 5) + (T_ - cz) * perlin(cx * 31, cz * 19, sd + 6))
    move = move + flat + 0.0030 * fbm(S, T_, 26, 3, sd + 43)
    P = P + N * (move * smooth(0.52, 0.30, rows[:, 0])[:, None] * np.where(rows[:, 2] >= 2.8, 0.12, 1.0)[:, None])[..., None]
    P[..., 1] = np.minimum(P[..., 1], h["y"] + 0.2065)
    raw = np.clip(smooth(0.42, 0.27, rows[:, 0])[:, None] * (0.85 + 0.35 * fbm(S, T_, 6, 2, sd + 44)), 0, 1)
    open_ = (0.42 + 0.58 * smooth(0.02, 0.42, big)) * (0.72 + 0.28 * smooth(0.0, 0.4, mid_))
    # The ledge above throws its shade on the break below it.
    open_ = open_ * np.interp(rows[:, 2], [0, 0.15, 0.7, 1.0, 1.15, 1.8, 2.1, 3], [1, 0.95, 0.62, 0.72, 0.95, 0.66, 0.95, 1])[:, None]
    nr = len(rows)
    idx = np.arange(nr * count).reshape(nr, count)
    a, b, c, d = idx[:-1], np.roll(idx, -1, 1)[:-1], np.roll(idx, -1, 1)[1:], idx[1:]
    T = np.vstack([np.stack([a.ravel(), b.ravel(), c.ravel()], 1), np.stack([a.ravel(), c.ravel(), d.ravel()], 1)])
    q = P.reshape(-1, 3)[T]
    if np.sum(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) * N.reshape(-1, 3)[T[:, 0]]) < 0:
        T = T[:, [0, 2, 1]]
    col = np.stack([np.full(nr * count, 0.45), raw.ravel(), open_.ravel(), np.full(nr * count, CONCRETE)], 1)
    # Lumps lying on the ledges and stones that stand out of the break.
    rng = np.random.default_rng(sd + 60)
    inside = np.flatnonzero((rows[:, 2] > 0.1) & (rows[:, 2] < 2.6))
    for i in range((34 if h is SLAB else 14) if near else 0):
        r, c = rng.choice(inside), rng.integers(count)
        size = rng.uniform(0.010, 0.022) if i % 3 else rng.uniform(0.024, 0.045)
        pebble(pile, P[r, c] + N[r, c] * size * 0.10, size, float(rng.random()), rng)
    V, T, col = simplify(P.reshape(-1, 3), T, col, target)
    split(pile, V, T, col, 46)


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


# Tongues of concrete the steel still holds: where round the hole, how deep, broad and thick, how high.
SHELVES = ((0.35, 0.30, 0.20, 0.040, 0.095), (1.15, 0.24, 0.26, 0.034, 0.125), (2.05, 0.34, 0.22, 0.045, 0.085), (2.75, 0.22, 0.30, 0.036, 0.120), (3.45, 0.30, 0.18, 0.042, 0.080), (4.25, 0.26, 0.28, 0.034, 0.128), (4.95, 0.34, 0.20, 0.046, 0.088), (5.75, 0.24, 0.24, 0.038, 0.118))


def build_steel(bars, stone, wood, h, near=True):
    """The mat of bars the slab was cast on, cut and bent where it tore, and what the bars still hold."""
    rng = np.random.default_rng(h["seed"] + 452)

    def bar(axis, at, side, n, bend, y):
        w = h["half"][1 - axis]
        r = h["half"][axis] * max(0.0, 1 - (abs(at - h["c"][1 - axis]) / w) ** 3.2) ** (1 / 3.2)
        s = np.concatenate([[-0.24, -0.10], np.linspace(0, n, 6)])
        p = np.zeros((len(s), 3))
        k = 0 if axis == 0 else 2
        p[:, k] = h["c"][axis] + side * (r - s)
        kink = 0.012 * np.sin(np.maximum(s, 0) * rng.uniform(8, 16) + rng.uniform(0, 6)) * smooth(0, 0.1, s)
        p[:, 2 - k] = at + rng.uniform(-0.035, 0.035) + rng.normal(0, 0.07) * s + rng.normal(0, 0.16) * np.maximum(s, 0) ** 1.5 + kink
        p[:, 1] = h["y"] + y + rng.uniform(-0.006, 0.008) - bend * np.maximum(s, 0) ** 2 + 0.6 * kink
        rebar(bars, p, rng.uniform(0.0072, 0.0104), 6 if near else 4, near and h is SLAB, 0.20)

    if h is SLAB:
        # Across the corridor, and along it one bar's thickness higher.
        for at, side, n, bend in ((7.33, -1, 0.80, 0.02), (7.56, -1, 0.34, 0.9), (7.56, 1, 0.20, -0.3), (7.80, 1, 0.42, 1.0), (7.80, -1, 0.15, 0.4), (8.04, -1, 0.40, 0.5), (8.04, 1, 0.12, 0.0),
                                  (8.29, 1, 0.76, 0.05), (8.29, -1, 0.10, 0.0)):
            bar(1, at, side, n, bend, 0.074)
        for at, side, n, bend in ((5.92, -1, 0.52, 0.45), (5.92, 1, 0.30, 0.1), (6.12, -1, 0.22, 0.3), (6.12, 1, 0.47, 0.8), (6.36, -1, 0.44, 1.1), (6.36, 1, 0.16, 0.0), (6.58, 1, 0.38, 0.35), (6.58, -1, 0.30, 0.2)):
            bar(0, at, side, n, bend, 0.090)
    else:
        for k in range(7):
            for side in (-1, 1):
                if rng.random() < 0.8:
                    bar(1, 7.27 + 0.21 * k, side, rng.uniform(0.08, 0.55), rng.uniform(-0.2, 0.7), 0.074)
                if rng.random() < 0.8:
                    bar(0, 5.67 + 0.21 * k, side, rng.uniform(0.08, 0.50), rng.uniform(-0.2, 0.7), 0.090)
    for a, deep, broad, thick, y in SHELVES if h is SLAB else SHELVES[::2]:
        q = rim_at(np.array([a]), h)[0]
        d = np.array((-math.cos(a), 0, -math.sin(a)))
        shelf(stone, np.array((q[0], h["y"] + y, q[1])) - d * (0.10 if y < 0.1 else 0.05), d, (deep, broad, thick), 0.45, rng)
    if h is SLAB:
        # A length of batten that spanned the hole; the lamp's far chain is still round it.
        box(wood, (8.36, 3.045, 6.02), (0.92, 0.036, 0.085), (0.5, 0, 0.95, 0), uv=(0.7, 0.2, 0), turn=basis((-1, -0.03, 0.05)), taper=(0.75, -0.2, 0.3, 0.04))
        # Laths that hang on by the plaster round the break.
        for x, z, n, d in ((6.90, 5.62, 0.40, (0.80, -0.16, 0.55)), (6.88, 6.12, 0.36, (0.95, -0.26, -0.12)), (6.92, 6.84, 0.44, (0.75, -0.12, -0.62)), (7.62, 7.16, 0.34, (0.2, -0.30, -0.92)), (8.82, 6.62, 0.36, (-0.9, -0.22, -0.2))):
            d = unit(d)
            box(wood, np.array((x, 3.009, z)) + d * n * 0.5, (n, 0.0065, 0.030), (float(rng.random()), 0, 0.95, 0), uv=(rng.uniform(0, 5), rng.uniform(0, 2), 0), turn=basis(d), taper=(0.4, rng.uniform(-0.3, 0.3), rng.uniform(-0.5, 0.5), 0.05))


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


# ---------------------------------------------------------------- beams

def build_beam(k, L, pile, bars):
    """A concrete beam, rendered and painted once. The arrises have blown off where
    the steel inside rusted and swelled."""
    xb, near = BEAMS[k], L["rows"] == 2
    w, low, top = HALF + 0.022, 2.69, 3.03
    fine = np.array([0.0, 0.004, 0.009, 0.015, 0.022, 0.030, 0.039, 0.049, 0.061, 0.076, 0.096, 0.122])
    up = np.concatenate([fine, [0.17, 0.23, 0.29, 0.34]])
    half = np.concatenate([fine, [0.154]])
    # (corner it hangs from, distance from that corner, on the side or underneath)
    prof = [(-1, t, 0) for t in up[::-1]] + [(-1, t, 1) for t in half[1:]] + [(0, 0.0, 1)] + [(1, t, 1) for t in half[:0:-1]] + [(1, t, 0) for t in up]
    zz = np.arange(WALL_N - 0.01, WALL_S + 0.012, 0.012)
    rng = np.random.default_rng(700 + k)
    V = np.zeros((len(prof), len(zz), 3))
    raw = np.zeros((len(prof), len(zz)))
    cz1, _ = cells(zz, zz * 0 + 3.3 * k, 0.09, 120 + k)
    cz2, _ = cells(zz, zz * 0 + 5.1 * k, 0.026, 130 + k)
    for i, (c, t, under) in enumerate(prof):
        side = c if c != 0 else -1
        n1 = fbm(cz1, cz1 * 0 + side * 4.7, 2.3, 2, 140 + k)
        blow = smooth(0.10, 0.60, n1) * 0.060
        leg = 0.0045 + 0.004 * np.abs(perlin(zz * 31, zz * 0 + side, 8)) + blow * (0.85 + 0.3 * perlin(cz2 * 40, cz2 * 0 + side, 9))
        if c == 0:
            leg = leg * 0
        tt = t * (1 + 0.16 * perlin(zz * 24, zz * 0 + i * 0.9 + side * 7, 10))
        m = tt < leg
        x_in = np.where(m, (leg - tt) / 2, 0.0)
        y_in = np.where(m, (leg + tt) / 2, t)
        if under:
            x_in, y_in = np.where(m, y_in, t), np.where(m, (leg - tt) / 2, 0.0)
        bite = np.where(m & (blow > 0.004), (0.16 + 0.22 * perlin(zz * 47, zz * 0 + i * 0.7, 11)) * leg, 0.0)
        micro = 0.0016 * fbm(zz, zz * 0 + i * 0.05, 14, 2, 150 + k)
        x_in, y_in = x_in + bite, y_in + bite
        x_in, y_in = (x_in + micro * (1 - under), y_in + micro * under)
        xx = xb + (side * (w - x_in) if c != 0 else 0.0)
        V[i] = np.stack([np.broadcast_to(xx, zz.shape), np.minimum(low + (y_in if c != 0 else micro + 0 * zz), top), zz], 1)
        raw[i] = np.where(m & (leg > 0.012), 1.0, 0.0)
        if c != 0 and not under and t == 0.0:
            for run in np.split(np.arange(len(zz)), np.flatnonzero(np.diff((blow > 0.020).astype(int))) + 1):
                if blow[run[0]] > 0.020 and len(run) > 4:
                    a, b_ = zz[run[0]] - 0.05, zz[run[-1]] + 0.05
                    s = np.linspace(a, b_, max(4, int((b_ - a) / 0.05)))
                    bow = 0.004 * np.sin((s - a) / (b_ - a) * math.pi)
                    p = np.stack([xb + side * (w - 0.0165 + bow), low + 0.0165 - bow, s], 1)
                    rebar(bars, p, 0.0075, 6 if near else 4, near)
                    for q in np.arange(a + 0.07, b_ - 0.03, 0.17) if near else []:        # links round the main bar
                        tube(bars, [(xb + side * (w - 0.012), low + 0.10, q), (xb + side * (w - 0.010), low + 0.014, q), (xb + side * (w - 0.03), low + 0.0095, q), (xb + side * (w - 0.11), low + 0.012, q)],
                             0.0035, 4, (0.12, 0.06, 0.035, 1.0), (0.9, 0.2))
    nu, nz = raw.shape
    idx = np.arange(nu * nz).reshape(nu, nz)
    a, b, c, d = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()
    T = np.vstack([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    col = np.stack([np.full(nu * nz, 0.17 + 0.2 * k), raw.ravel(), np.ones(nu * nz), np.full(nu * nz, CONCRETE)], 1)
    V, T, col = simplify(V.reshape(-1, 3), T, col, 3000 if near else 480)
    split(pile, V, T, col, 38)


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


# ---------------------------------------------------------------- stains, hairlines, grime: one map

def marks(bays, name="ceiling_marks", spread=(0.0, 4.55, 16.0, 3.5), size=(2048, 448), walls=(0.1, 15.9), wet=(), leaky=30, lines=44, piped=True):
    """`spread`: where the map lies (x, z, length, width); `walls`: the room's ends along x."""
    (w, h), (xlo, zlo, wide, deep) = size, spread
    g = wide / w
    x = xlo + (np.arange(w, dtype=np.float32) + 0.5) * g
    z = zlo + (np.arange(h, dtype=np.float32) + 0.5) * deep / h
    X, Z = np.meshgrid(x, z, indexing="ij")
    ends = (walls[0] + 0.1, walls[1] - 0.1)
    sides = (WALL_N + 0.1, WALL_S - 0.1)
    sky = [(*SKY_C, 0.75, 0.60)] if SKY_BAY >= 0 else []
    rng = np.random.default_rng(41)
    bx, bz = X + 0.14 * fbm(X, Z, 2.2, 3, 201), Z + 0.14 * fbm(X, Z, 2.2, 3, 202)
    # Water: round the holes, along the pipe, and a few leaks of its own.
    leaks = [(e[0], e[1], e[2] + 0.42, e[3] + 0.34, 1.0) for e in HOLES + sky] + [(e[0], e[1], e[2] + 0.2, e[3] + 0.2, 0.75) for e in BARE] + list(wet)
    for _ in range(leaky):
        s = rng.uniform(0.10, 0.42)
        leaks.append((rng.uniform(*ends), rng.uniform(*sides), s * rng.uniform(1, 1.8), s, rng.uniform(0.35, 0.95)))
    water = np.zeros_like(X)
    for e in leaks:
        r = np.sqrt(((bx - e[0]) / e[2]) ** 2 + ((bz - e[1]) / e[3]) ** 2)
        water = np.maximum(water, e[4] * np.clip(1.15 - r, 0, 1) ** 0.7)
    if piped:
        water = np.maximum(water, 0.75 * smooth(0.36, 0.0, WALL_S - bz) * smooth(-0.35, 0.35, fbm(X, Z * 0, 0.9, 2, 203)))
    water = np.clip(water + 0.10 * fbm(X, Z, 5, 3, 204), 0, 1)
    # Hairlines: they start at a crack or a corner, wander along the joists and fork.
    line = np.zeros((w, h), bool)

    def walk(px, pz, a, n, depth):
        for i in range(n):
            a += rng.normal(0, 0.10) + (rng.uniform(0.5, 1.2) * rng.choice([-1, 1]) if rng.random() < 0.16 else 0)
            for _ in range(4):
                px += math.cos(a) * g * 0.8
                pz += math.sin(a) * g * 0.8
                i0, j0 = int((px - xlo) / g), int((pz - zlo) / (deep / h))
                if not (0 <= i0 < w and 0 <= j0 < h):
                    return
                line[i0, j0] = True
            if depth < 2 and rng.random() < 0.035:
                walk(px, pz, a + rng.choice([-1, 1]) * rng.uniform(0.5, 1.2), int(n * 0.5), depth + 1)

    for _ in range(lines):
        walk(rng.uniform(*ends), rng.uniform(sides[0] - 0.05, sides[1] + 0.05), rng.choice([0, math.pi]) + rng.normal(0, 0.6), int(rng.uniform(15, 60)), 0)
    for e in HOLES + BARE + [(q[0], q[1], 0.88, 0.75) for q in sky]:
        for a in np.linspace(0, 2 * math.pi, 7)[:-1] + rng.uniform(0, 1):
            walk(e[0] + math.cos(a) * e[2] * 1.02, e[1] + math.sin(a) * e[3] * 1.02, a + rng.normal(0, 0.3), int(rng.uniform(12, 40)), 0)
    hair = edt(~line, g, 0.06)
    paint, under = np.full(X.shape, -0.05, np.float32), np.zeros_like(X)
    q = np.stack([X.ravel(), Z.ravel()], 1)
    for b in bays:
        m = (X >= BAYS[b["k"]][0]) & (X <= BAYS[b["k"]][1])
        hair[m] = np.minimum(hair[m], samp(b["crack"], b["o"], q[m.ravel()]))
        paint[m] = samp(b["skin"], b["o"], q[m.ravel()])
        if "under" in b:
            under[m] = samp(b["under"], b["o"], q[m.ravel()])
    hair, paint = np.clip(hair / 0.04, 0, 1), np.clip(0.5 + paint / 0.08, 0, 1)
    # Fifty years of dust and cobweb where the lid meets walls and beams.
    edge = np.minimum(np.minimum(X - walls[0], walls[1] - X), np.minimum(Z - WALL_N, WALL_S - Z))
    for b in BEAMS:
        edge = np.minimum(edge, np.abs(X - b) - HALF - 0.02)
    edge = np.maximum(edge + 0.07 * fbm(X, Z, 3, 3, 206), 0)
    grime = np.clip(np.exp(-edge / 0.17) * 0.85 + 0.28 * smooth(0.1, 0.8, fbm(X, Z, 1.4, 4, 205)), 0, 1)
    grime = np.maximum(grime, 0.80 * under)
    px = np.stack([water, hair, grime, paint], 2).transpose(1, 0, 2)[::-1]
    img = bpy.data.images.new("marks", w, h, alpha=True, is_data=True)
    img.alpha_mode = "CHANNEL_PACKED"
    img.pixels.foreach_set(px.astype(np.float32).ravel())
    img.filepath_raw = os.path.join(OUT, name + ".png")
    img.file_format = "PNG"
    img.save()


def concrete():
    """Broken concrete, half a metre of it, repeating: stones of three sizes standing out of sandy paste."""
    n, wide = 1024, 0.48
    ax = (np.arange(n, dtype=np.float32) + 0.5) / n
    U, V = np.meshgrid(ax, ax, indexing="ij")
    wrap = lambda f, seed: sum(0.5 ** k * _wrapped(U, V, f * 2 ** k, seed + k) for k in range(4)) / 1.9
    height = 0.0016 * wrap(9, 900) + 0.0007 * wrap(60, 910)
    paste = np.array((0.158, 0.150, 0.128)) * (0.80 + 0.55 * np.clip(wrap(6, 920) + 0.5, 0, 1))[..., None] * (0.82 + 0.40 * np.clip(wrap(120, 930) + 0.5, 0, 1))[..., None]
    col = paste
    palette = np.array([(0.205, 0.200, 0.185), (0.120, 0.122, 0.120), (0.255, 0.235, 0.195), (0.190, 0.140, 0.090), (0.070, 0.070, 0.072), (0.165, 0.160, 0.145)])
    for count, share, tall, seed in ((90, 0.75, 0.0011, 950), (42, 0.62, 0.0026, 960), (17, 0.55, 0.0056, 970)):
        gu, gv = np.floor(U * count), np.floor(V * count)
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                k = _hash(((gu + i) % count).astype(np.int64), ((gv + j) % count).astype(np.int64), seed)
                here = _RA[(k + 311) & 1023] < share
                du, dv = U * count - (gu + i + 0.2 + 0.6 * _RA[k]), V * count - (gv + j + 0.2 + 0.6 * _RB[k])
                a = _RA[(k + 57) & 1023] * math.pi
                x, y = du * np.cos(a) + dv * np.sin(a), (dv * np.cos(a) - du * np.sin(a)) * (1.05 + 0.75 * _RB[(k + 91) & 1023])
                # Not round: a stone has five or six dull corners.
                th = np.arctan2(y, x)
                r = np.hypot(x, y) / (0.30 + 0.24 * _RB[(k + 19) & 1023]) * (1 + 0.10 * np.cos(th * 3 + k) + 0.07 * np.cos(th * 5 + k * 1.7))
                dome = np.where(here & (r < 1), np.sqrt(np.clip(1 - r ** 2.6, 0, 1)), 0) * tall * (0.6 + 0.6 * _RA[(k + 5) & 1023])
                top = dome - tall * 0.12 + 0.35 * height
                m = (dome > 0) & (top > height)
                height = np.where(m, top, height)
                tone = palette[k % len(palette)] * (0.80 + 0.4 * _RB[(k + 33) & 1023])[..., None] * (0.90 + 0.25 * np.clip(wrap(40, 940) + 0.5, 0, 1))[..., None]
                col = np.where(m[..., None], tone * 0.72 + paste * 0.28, col)
    low = height
    for k in (2, 4, 8):
        low = (np.roll(low, k, 0) + np.roll(low, -k, 0) + np.roll(low, k, 1) + np.roll(low, -k, 1) + low) / 5
    shade = np.clip(1 + (height - low) * 520, 0.42, 1.12)
    col = np.clip(col * shade[..., None], 0, 1)
    step = wide / n
    nx, ny = -(np.roll(height, -1, 0) - np.roll(height, 1, 0)) / (2 * step), -(np.roll(height, -1, 1) - np.roll(height, 1, 1)) / (2 * step)
    k = 1 / np.sqrt(nx ** 2 + ny ** 2 + 1)
    # In the picture V runs down; Godot's normal maps count green upwards.
    normal = np.stack([nx * k * 0.5 + 0.5, -ny * k * 0.5 + 0.5, k * 0.5 + 0.5], 2)
    srgb = np.where(col <= 0.0031308, col * 12.92, 1.055 * np.maximum(col, 1e-6) ** (1 / 2.4) - 0.055)
    for name, a in (("broken_concrete_diff", srgb), ("broken_concrete_nor_gl", normal)):
        img = bpy.data.images.new(name, n, n, alpha=False, is_data=name.endswith("gl"))
        px = np.dstack([a.transpose(1, 0, 2)[::-1], np.ones((n, n))])
        img.pixels.foreach_set(px.astype(np.float32).ravel())
        img.filepath_raw = os.path.join(OUT, name + ".jpg")
        img.file_format = "JPEG"
        img.save(quality=93)


def _wrapped(u, v, f, seed):
    """Noise that meets itself at the edges of the tile."""
    x, z = u * f, v * f
    xi, zi = np.floor(x), np.floor(z)
    fx, fz = x - xi, z - zi
    a, b = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fz * fz * fz * (fz * (fz * 6 - 15) + 10)

    def corner(i, j):
        h = _hash(((xi + i) % f).astype(np.int64), ((zi + j) % f).astype(np.int64), seed)
        return _COS[h] * (fx - i) + _SIN[h] * (fz - j)

    return 1.5 * ((corner(0, 0) * (1 - a) + corner(1, 0) * a) * (1 - b) + (corner(0, 1) * (1 - a) + corner(1, 1) * a) * b)


# ---------------------------------------------------------------- pipes, fittings, wires
# Vertex colour for hero_services.gdshader: rgb what it was painted, a how much of it has
# rusted. The first UV is not a place: x is roughness, y how much it is still metal.

PAINT = (0.205, 0.210, 0.180)
ENAMEL = (0.150, 0.162, 0.150)
RUST = (0.13, 0.07, 0.04)
GLASS = (0.120, 0.128, 0.124, 0.0)
CABLE = (0.035, 0.034, 0.031, 0.0)
ROOT = (0.066, 0.046, 0.030, 0.0)
PIPE_Y, PIPE_Z, PIPE_R = 2.622, 7.668, 0.056
FLANGES = [2.10, 5.25, 8.60, 11.30, 13.45]
WEEPS = 5.25
HANGERS = [0.70, 2.60, 4.50, 6.45, 8.25, 9.60, 10.55, 12.35, 13.75, 15.20]


def ring_x(pile, x, y, z, prof, sides, colour, uv):
    """A turned part round a pipe that runs along x: prof is (offset, radius) pairs."""
    for (a, ra), (b, rb) in zip(prof[:-1], prof[1:]):
        an = np.arange(sides) * 2 * math.pi / sides
        d = np.stack([an * 0, np.cos(an), np.sin(an)], 1)
        n = unit(d * (b - a) + np.array((ra - rb, 0, 0))) if abs(b - a) + abs(ra - rb) > 0 else d
        p0, p1 = np.array((x + a, y, z)) + d * ra, np.array((x + b, y, z)) + d * rb
        k = np.arange(sides)
        j = (k + 1) % sides
        t = np.vstack([np.stack([k, j, k + sides], 1), np.stack([j, j + sides, k + sides], 1)])
        q = np.vstack([p0, p1])
        fn = np.cross(q[t[0, 1]] - q[t[0, 0]], q[t[0, 2]] - q[t[0, 0]])
        if fn @ n[0] < 0:
            t = t[:, [0, 2, 1]]
        pile.add(q, np.vstack([n, n]), t, colour, uv)


def pipe_at(x):
    """The pipe has settled between its hangers."""
    near = min(abs(x - h) for h in HANGERS)
    return PIPE_Y - 0.010 * float(smooth(0, 0.9, near)) + 0.006 * math.sin(x * 0.9)


def build_pipes(piles, near=True):
    rng = np.random.default_rng(811)
    for x0, x1, pile in piles:
        xs = np.arange(math.ceil(x0 / 0.27) * 0.27, x1, 0.27)
        xs = np.concatenate([[x0], xs[(xs > x0 + 0.05) & (xs < x1 - 0.05)], [x1]])
        path = np.stack([xs, [pipe_at(x) for x in xs], np.full(len(xs), PIPE_Z)], 1)
        rust = [0.52 + 0.4 * sum(math.exp(-((x - f) / 0.35) ** 2) for f in FLANGES) + 0.12 * float(perlin(x * 1.3, 0.0, 2)) for x in xs]
        tube(pile, path, PIPE_R, 14 if near else 7, np.array([(*PAINT, min(1.0, r)) for r in rust]), (0.72, 0.3), wob=0.012)
        for f in FLANGES:
            if not x0 <= f < x1:
                continue
            y = pipe_at(f)
            for s in (-1, 1):
                gap = 0.004 if f != WEEPS else 0.009
                p = [(s * gap, 0.050), (s * gap, 0.094), (s * (gap + 0.004), 0.097), (s * (gap + 0.013), 0.097), (s * (gap + 0.016), 0.094), (s * (gap + 0.018), 0.067), (s * (gap + 0.045), 0.058)]
                ring_x(pile, f, y, PIPE_Z, p if near else [p[1], p[4]], 16 if near else 8, (*RUST, 0.95), (0.85, 0.35))
            ring_x(pile, f, y, PIPE_Z, [(-0.005, 0.082), (0.005, 0.082)], 12, (0.03, 0.028, 0.025, 0.1), (0.9, 0.0))
            for i in range(6 if near else 0):
                a = i * math.pi / 3 + 0.3
                c = np.array((0, math.cos(a), math.sin(a))) * 0.081 + (f, y, PIPE_Z)
                tube(pile, [c - (0.034, 0, 0), c + (0.034, 0, 0)], 0.0055, 5, (*RUST, 1.0), (0.85, 0.4), cap=True)
                for s in (-1, 1):
                    tube(pile, [c + (s * 0.017, 0, 0), c + (s * 0.028, 0, 0)], 0.0105, 6, (*RUST, 1.0), (0.85, 0.4), cap=True)
            # What the joint wept: a beard of rust and lime underneath.
            for i in range(0 if not near else 6 if f == WEEPS else 2):
                q = np.array((f + rng.uniform(-0.03, 0.03), y - 0.092, PIPE_Z + rng.uniform(-0.025, 0.025)))
                n = rng.uniform(0.015, 0.050) if f == WEEPS else rng.uniform(0.008, 0.022)
                w = rng.uniform(0.004, 0.009)
                k = np.linspace(0, 1, 6)
                tube(pile, np.stack([q[0] + 0.004 * np.sin(k * 5 + i), q[1] + 0.012 - (n + 0.012) * k, q[2] + 0.003 * np.cos(k * 4 + i)], 1), w * (1 - 0.8 * k ** 0.8) * (1 + 0.25 * np.sin(k * 14 + i)), 6, (0.135, 0.085, 0.048, 0.55), (0.7, 0.0), cap=True)
        for x in HANGERS:
            if not x0 <= x < x1:
                continue
            y = pipe_at(x)
            # A strap round the pipe and an angle iron back to the wall.
            ring_x(pile, x, y, PIPE_Z, [(-0.019, 0.055), (-0.019, 0.0605), (0.019, 0.0605), (0.019, 0.055)], 14, (*RUST, 0.85), (0.8, 0.4))
            tip = rng.normal(0, 0.03)
            box(pile, (x, y + 0.069, PIPE_Z + 0.105), (0.036, 0.005, 0.30), (*PAINT, 0.8), (0.75, 0.4), turn=rot(0, tip))
            if not near:
                continue
            box(pile, (x + 0.0165, y + 0.05, PIPE_Z + 0.12), (0.004, 0.036, 0.25), (*PAINT, 0.8), (0.75, 0.4), turn=rot(0, tip))
            box(pile, (x, y + 0.03, 7.884), (0.05, 0.13, 0.006), (*PAINT, 0.75), (0.75, 0.4))
            for s in (-1, 1):
                tube(pile, [(x, y + 0.03 + s * 0.045, 7.884), (x, y + 0.03 + s * 0.045, 7.874)], 0.008, 6, (*RUST, 1.0), (0.85, 0.4), cap=True)
        # Paint and scale lifting off in curls.
        for _ in range(int((x1 - x0) * 11) if near else 0):
            f = FLANGES[rng.integers(len(FLANGES))] if rng.random() < 0.5 else rng.uniform(x0, x1)
            x = f + rng.normal(0, 0.28)
            if not x0 < x < x1:
                continue
            a, s = rng.uniform(0, 2 * math.pi), rng.uniform(0.008, 0.022)
            r0 = np.array((0, math.cos(a), math.sin(a)))
            tn = np.array((0, -math.sin(a), math.cos(a)))
            p = np.array((x, pipe_at(x), PIPE_Z))
            ax = np.array((1.0, 0, 0))
            q = [p + r0 * (PIPE_R + 0.0005) + ax * s * -0.6, p + r0 * (PIPE_R + 0.0005) + ax * s * 0.7, p + r0 * (PIPE_R + 0.003) + tn * s * 0.6 + ax * s * 0.5,
                 p + r0 * (PIPE_R + 0.003) + tn * s * 0.5 - ax * s * 0.5, p + r0 * (PIPE_R + 0.010) + tn * s * 1.0 + ax * s * 0.1]
            tt = [(0, 1, 2), (0, 2, 3), (3, 2, 4)]
            for flip in (1, -1):
                pile.add(q, r0 * flip, tt if flip * np.dot(np.cross(q[1] - q[0], q[2] - q[0]), r0) > 0 else [(a_, c_, b_) for a_, b_, c_ in tt], (*(PAINT if rng.random() < 0.5 else RUST), 0.45), (0.8, 0.1))
        # Two conduits higher up, pinned to the wall, going through the beams.
        for y, z, r, drop in ((2.925, 7.857, 0.0125, 0.004), (2.888, 7.861, 0.0095, 0.010)):
            xs = np.linspace(x0, x1, max(2, int((x1 - x0) / (0.24 if near else 1.2))) + 1)
            p = np.stack([xs, y - drop * np.abs(np.sin(xs * 2.1)), np.full(len(xs), z)], 1)
            tube(pile, p, r, 7 if near else 4, (0.22, 0.225, 0.20, 0.5), (0.7, 0.35))
        for x in np.arange(0.4, 15.8, 0.82):
            if near and x0 <= x < x1 and min(abs(x - b) for b in BEAMS) > HALF + 0.03:
                box(pile, (x, 2.906, 7.870), (0.017, 0.082, 0.030), (*RUST, 0.9), (0.8, 0.4))


def build_fitting(pile, turn, at, tubes, bar=1.26, near=True):
    """A twin-tube fitting: a box for the gear, a folded reflector under it, lamp holders, and what
    is left of the tubes. Local axes: x along it, y up, hung from y = 0."""
    at = np.array(at, float)
    into = lambda p: np.asarray(p, float) @ turn.T + at
    # Across it, going round: up one flared side of the reflector, over the box, down the other, and back underneath.
    shell = [(-0.128, -0.100), (-0.128, -0.082), (-0.070, -0.050), (-0.062, -0.048), (-0.062, 0.0), (0.062, 0.0), (0.062, -0.048), (0.070, -0.050), (0.128, -0.082), (0.128, -0.100),
             (0.122, -0.100), (0.121, -0.085), (0.066, -0.055), (-0.066, -0.055), (-0.121, -0.085), (-0.122, -0.100)]
    m = 27 if near else 3
    xs = np.linspace(-bar / 2, bar / 2, m)
    for i, (z0, y0) in enumerate(shell):
        z1, y1 = shell[(i + 1) % len(shell)]
        # Knocked about: the thin lips are dented, the box hardly.
        loose = lambda z, y: 0.0045 * smooth(0.066, 0.12, abs(z)) * perlin(xs * 5.1, xs * 0 + (3 if z > 0 else 8), 12) + 0.003 * np.sin(xs * 2.4)
        n = unit(np.array((0, z1 - z0, y0 - y1)))
        n = n if i < 9 else -n * (1 if i in (9, 15) else 1)
        b0, b1 = loose(z0, y0), loose(z1, y1)
        v = np.stack([np.stack([xs, y0 + b0, np.full(m, z0) + b0 * 0.7], 1), np.stack([xs, y1 + b1, np.full(m, z1) + b1 * 0.7], 1)], 1).reshape(-1, 3)
        mid = np.array(((z0 + z1) / 2, (y0 + y1) / 2))
        out = np.array((0, 1.0, 0)) if i == 4 else np.array((0, 0, np.sign(mid[0]))) if i < 9 else np.array((0, -1.0, 0))
        if i in (1, 2, 6, 7):
            out = np.array((0, 0.8, 0.6 * np.sign(mid[0])))
        if n @ out < 0:
            n = -n
        t = []
        for k in range(m - 1):
            a = k * 2
            t += [(a, a + 1, a + 2), (a + 1, a + 3, a + 2)]
        t = np.array(t)
        if np.cross(v[t[0, 1]] - v[t[0, 0]], v[t[0, 2]] - v[t[0, 0]]) @ n < 0:
            t = t[:, [0, 2, 1]]
        # Rust: from the seams along both edges of every fold, from the end caps, and in runs down from them.
        q0, q1 = v[0::2], v[1::2]
        cuts = (0.0, 0.16, 0.5, 0.84, 1.0) if near and math.hypot(z1 - z0, y1 - y0) > 0.03 else (0.0, 1.0)
        vv = np.stack([q0 + (q1 - q0) * f for f in cuts], 1).reshape(-1, 3)
        x = 1 - np.abs(xs) / (bar / 2)                                           # 0 at the caps
        cap_ = np.exp(-x / 0.055) * 0.62 + np.exp(-x / 0.20) * 0.16
        seam = {0: 0.52, 8: 0.52, 9: 0.55, 15: 0.55}.get(i, 0.30)
        runs = np.clip(perlin(xs * 9.0, xs * 0 + i * 2.3, 13), 0, 1) * 0.42
        rust = []
        for f in cuts:
            side = seam * (math.exp(-f / 0.10) + math.exp(-(1 - f) / 0.10))
            rust.append(np.clip(0.06 + cap_ + side + runs * (1 - abs(f - 0.3)), 0, 0.98))
        w = len(cuts)
        t2 = []
        flip = t[0][1] != 1
        for k in range(m - 1):
            for j in range(w - 1):
                a, b_ = k * w + j, (k + 1) * w + j
                t2 += [(a, a + 1, b_), (a + 1, b_ + 1, b_)] if not flip else [(a, b_, a + 1), (a + 1, b_, b_ + 1)]
        c = np.concatenate([np.tile(ENAMEL, (len(vv), 1)), np.stack(rust, 1).reshape(-1, 1)], 1)
        pile.add(into(vv), turn @ n, t2, c, (0.5, 0.15))
    for s in (-1, 1):
        x = s * (bar / 2 + 0.0015)
        p = [(x, y_, z_) for z_, y_ in shell[:10]]
        for way in (1, -1):
            # As a small grid, so the rust can keep to the rim, the corners and the bolt.
            ys = np.linspace(-0.100, 0.0, 7 if near else 3)
            half = np.interp(ys, [-0.100, -0.082, -0.050, -0.048, 0.0], [0.128, 0.128, 0.070, 0.062, 0.062])
            us = np.linspace(-1, 1, 9 if near else 3)
            q = np.array([(x + way * 0.0012, y_, u_ * h_) for y_, h_ in zip(ys, half) for u_ in us])
            rim = np.minimum(np.minimum(-q[:, 1], q[:, 1] + 0.100), np.repeat(half, len(us)) - np.abs(q[:, 2]))
            bolt = np.hypot(q[:, 1] + 0.024, q[:, 2])
            below = (np.abs(q[:, 2]) < 0.018) * (q[:, 1] < -0.024) * 0.35
            a_ = np.clip(0.10 + 0.70 * np.exp(-np.maximum(rim, 0) / 0.010) + 0.62 * np.exp(-bolt / 0.013) + below, 0, 0.98)
            t = [f for r in range(len(ys) - 1) for k in range(len(us) - 1) for f in ((r * len(us) + k, r * len(us) + k + 1, (r + 1) * len(us) + k), (r * len(us) + k + 1, (r + 1) * len(us) + k + 1, (r + 1) * len(us) + k))]
            a, b, c = t[0]
            if np.cross(q[b] - q[a], q[c] - q[a])[0] * way < 0:
                t = [(f[0], f[2], f[1]) for f in t]
            pile.add(into(q), turn @ np.array((way, 0, 0.0)), t, np.concatenate([np.tile(ENAMEL, (len(q), 1)), a_[:, None]], 1), (0.5, 0.15))
        tube(pile, into([(x, -0.024, 0), (x + s * 0.009, -0.024, 0)]), 0.0085, 6, (*RUST, 1.0), (0.85, 0.4), cap=True)
        ring = [(x + s * 0.0014, -0.024 + math.cos(w) * 0.014, math.sin(w) * 0.014) for w in np.arange(9) * math.pi / 4]
        if near:
            tube(pile, into(ring), 0.0022, 4, (*RUST, 1.0), (0.85, 0.4))
        for z in (-0.056, 0.056):
            box(pile, into((s * (bar / 2 - 0.016), -0.074, z)), (0.022, 0.040, 0.036), (0.22, 0.21, 0.17, 0.10), (0.6, 0.0), turn=turn)
    y = -0.083
    for z, runs in zip((-0.056, 0.056), tubes):
        for a, b, jag_a, jag_b in runs:           # from, to, and whether each end is smashed
            sides = 14 if near else 6
            an = np.arange(sides) * 2 * math.pi / sides
            ring = np.stack([an * 0, np.cos(an), np.sin(an)], 1)
            for flip in (1, -1):
                p0, p1 = ring * 0.0185 + (a, y, z), ring * 0.0185 + (b, y, z)
                if jag_a:
                    p0[:, 0] += 0.045 * _RA[(np.arange(sides) * 7 + int(a * 99)) & 1023] + 0.03 * np.abs(np.sin(an * 1.5))
                if jag_b:
                    p1[:, 0] -= 0.055 * _RB[(np.arange(sides) * 5 + int(b * 99)) & 1023] + 0.04 * np.abs(np.cos(an * 1.5))
                k = np.arange(sides)
                j = (k + 1) % sides
                t = np.vstack([np.stack([k, j, k + sides], 1), np.stack([j, j + sides, k + sides], 1)])
                q = np.vstack([p0, p1])
                if np.cross(q[t[0, 1]] - q[t[0, 0]], q[t[0, 2]] - q[t[0, 0]]) @ ring[0] * flip < 0:
                    t = t[:, [0, 2, 1]]
                if flip < 0 and not (jag_a or jag_b):
                    continue
                g = np.array(GLASS) * ((1, 1, 1, 1) if flip > 0 else (0.7, 0.7, 0.66, 1))
                pile.add(into(q), np.vstack([ring, ring]) @ turn.T * flip, t, g, (0.16 if flip > 0 else 0.7, 0.0))
            for x, bad in ((a, jag_a), (b, jag_b)):
                if not bad:
                    s = 1 if x > 0 else -1
                    tube(pile, into([(x - s * 0.024, y, z), (x + s * 0.001, y, z)]), 0.0194, sides, (0.24, 0.235, 0.21, 0.46), (0.5, 0.5), cap=True)
                    # The tube has blackened next to its cathode.
                    tube(pile, into([(x - s * 0.075, y, z), (x - s * 0.024, y, z)]), [0.01855, 0.0187], sides, (0.115, 0.115, 0.105, 0.0), (0.2, 0.0))
    return into


def chain(pile, a, b, near=True):
    """Welded links, every second one turned a quarter."""
    a, b = np.array(a, float), np.array(b, float)
    d, pitch = unit(b - a), 0.0275
    if not near:
        tube(pile, [a, b], 0.0055, 4, (0.10, 0.055, 0.032, 1.0), (0.85, 0.4))
        return
    m = basis(d, (1, 0, 0))
    for i in range(int(np.linalg.norm(b - a) / pitch) + 1):
        w = 0.25 * math.sin(i * 1.7)
        side = (m[:, 1] if i % 2 else m[:, 2]) * math.cos(w) + (m[:, 2] if i % 2 else -m[:, 1]) * math.sin(w)
        c = a + d * pitch * i
        an = np.arange(11) * 2 * math.pi / 10
        # A long link, not a ring: straight sides.
        p = [c + d * (math.sin(q) * 0.0085 + math.copysign(0.0070, math.sin(q)) * min(1, abs(math.sin(q)) * 4)) + side * math.cos(q) * 0.0095 for q in an]
        tube(pile, p, 0.0033, 5, (0.10, 0.055, 0.032, 1.0), (0.85, 0.4))


def hang_wire(a, b, slack, n=14):
    a, b = np.array(a, float), np.array(b, float)
    t = np.linspace(0, 1, n)[:, None]
    p = a * (1 - t) + b * t
    p[:, 1] -= slack * 4 * (t * (1 - t))[:, 0]
    return p


def build_lamp(pile, near=True):
    """Under the hole one still swings from its two chains, one tube broken, its wires pulled out."""
    e = 1.26 / 2 - 0.028
    turn = basis((0.93, 0.20, 0.30)) @ rot(0, 0.10)
    into = build_fitting(pile, turn, (7.80, 2.50, 6.02), [[(-e, -0.10, 0, 1), (0.02, 0.17, 1, 1)][:1], [(-e, e, 0, 0)]], near=near)
    for x, top in ((-0.52, (7.33, 3.066, 5.86)), (0.50, (8.24, 3.030, 6.155))):
        foot = into([(x, 0.004, 0.0)])[0]
        tube(pile, [foot - turn[:, 1] * 0.010, foot + turn[:, 1] * 0.012], 0.006, 6, (*RUST, 1.0), (0.85, 0.4), cap=True)
        chain(pile, foot + turn[:, 1] * 0.012, top, near)
    rng = np.random.default_rng(823)
    for i in range(7):
        a = into([(-0.575 + 0.010 * i, -0.058, -0.035 + 0.010 * i)])[0]
        c = [(0.10, 0.03, 0.02, 0.0), (0.03, 0.03, 0.03, 0.0), (0.06, 0.05, 0.03, 0)][i % 3]
        k = np.linspace(0, 1, 11)
        n, r, w = rng.uniform(0.10, 0.27), rng.uniform(0.006, 0.022), rng.uniform(4, 9)
        tube(pile, np.stack([a[0] + r * np.sin(k * w + i) * k + 0.02 * k * rng.normal(), a[1] + 0.012 - n * k, a[2] + r * np.cos(k * w * 0.8) * k], 1), 0.0015, 4, c, (0.6, 0))
    tube(pile, hang_wire(into([(0.60, -0.02, 0.0)])[0], (8.70, 3.02, 6.30), 0.17, 14), 0.0036, 5, CABLE, (0.65, 0))
    tube(pile, hang_wire((7.10, 3.02, 6.30), into([(-0.60, -0.02, 0.0)])[0], 0.20, 14), 0.0034, 5, CABLE, (0.65, 0))


def old_cable(pile, a, b, slack, rng, sides=7):
    """Three wires in a rubber sheath that has gone hard and split where it was bent."""
    p = hang_wire(a, b, slack, 22)
    p = p + np.stack([p[:, 0] * 0, 0.004 * np.sin(np.arange(22) * 1.3), 0.006 * np.sin(np.arange(22) * 0.8)], 1) * smooth(0, 3, np.minimum(np.arange(22), 21 - np.arange(22)))[:, None]
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    at = lambda s: np.array([np.interp(s, along, p[:, k]) for k in range(3)])
    cuts, s = [], rng.uniform(0.15, 0.45) * along[-1]
    while s < along[-1] - 0.1:
        cuts.append((s, s + rng.uniform(0.012, 0.050)))
        s += rng.uniform(0.35, 0.9)
    start = 0.0
    for c0, c1 in cuts + [(along[-1], along[-1])]:
        q = np.unique(np.concatenate([[start, start + 0.004], along[(along > start + 0.01) & (along < c0 - 0.01)], [c0 - 0.004, c0]]))
        lift = np.where((q < start + 0.002) & (start > 0) | (q > c0 - 0.002) & (c1 > c0), 1.22, 1.0)         # the ends curl back
        tube(pile, [at(x) for x in q], 0.0060 * lift, sides, CABLE, (0.62, 0), cap=True, wob=0.10)
        for i, c in enumerate(((0.11, 0.035, 0.022, 0), (0.05, 0.055, 0.065, 0), (0.15, 0.13, 0.085, 0))):
            if c1 > c0:
                w = np.array([(0, 0.0024 * math.cos(i * 2.1 + x * 60), 0.0024 * math.sin(i * 2.1 + x * 60)) for x in np.linspace(c0 - 0.004, c1 + 0.004, 5)])
                tube(pile, [at(x) + o for x, o in zip(np.linspace(c0 - 0.004, c1 + 0.004, 5), w)], 0.0017, 4, c, (0.5, 0))
        start = c1


def build_electrics(pile_at, near=True):
    e = 1.26 / 2 - 0.028
    # The one overhead still sits straight; one of its tubes is smashed.
    build_fitting(pile_at(2.5), basis((1, 0.004, 0.010)), (2.52, 2.982, MID), [[(-e, e, 0, 0)], [(-e, -0.22, 0, 1), (e - 0.10, e, 1, 0)]], near=near)
    # A third, further on; one of its tubes is gone.
    build_fitting(pile_at(11.3), basis((1, 0.0, -0.012)), (11.30, 2.982, MID + 0.02), [[], [(-e, e, 0, 0)]], near=near)
    # The conduits that fed them, up the wall and across the lid, with their boxes.
    for x, zend in ((2.94, MID + 0.07), (6.52, 6.9), (11.75, MID + 0.08)):
        p = pile_at(x)
        tube(p, [(x, 2.925, 7.857), (x, 2.952, 7.846), (x, 2.959, 7.80), (x + 0.004, 2.960, 7.1), (x, 2.962, zend)], 0.0098, 7 if near else 4, (0.24, 0.24, 0.21, 0.45), (0.7, 0.35))
        tube(p, [(x, 2.925, 7.878), (x, 2.925, 7.838)], 0.034, 10 if near else 6, (0.24, 0.24, 0.21, 0.55), (0.65, 0.3), cap=True)
        for z in (7.62, 7.08):
            box(p, (x, 2.966, z), (0.05, 0.014, 0.017), (*RUST, 0.9), (0.8, 0.4))
    # The cable somebody ran later, clipped to the pipe brackets and long since slack.
    posts = [(1.80, 2.56), (4.50, 2.55), (6.45, 2.50), (8.25, 2.56), (10.55, 2.53), (12.35, 2.56), (14.13, 2.54), (15.82, 2.45)]
    for i, (a, b) in enumerate(zip(posts[:-1], posts[1:])):
        p = pile_at((a[0] + b[0]) / 2)
        if not near:
            tube(p, hang_wire((a[0], a[1], 7.728), (b[0], b[1], 7.728), [0.09, 0.20, 0.12, 0.27, 0.14, 0.20, 0.10][i], 9), 0.0064, 3, CABLE, (0.62, 0))
            continue
        old_cable(p, (a[0], a[1], 7.728), (b[0], b[1], 7.728), [0.09, 0.20, 0.12, 0.27, 0.14, 0.20, 0.10][i], np.random.default_rng(880 + i))
        # Tied up to the bracket with a twist of iron wire.
        w = np.arange(9) * math.pi / 4
        tube(p, np.stack([a[0] + 0.004 * np.sin(w * 0.5), a[1] + 0.012 + 0.020 * np.cos(w), 7.728 + 0.009 * np.sin(w)], 1), 0.0014, 4, (*RUST, 1.0), (0.85, 0.3))
        tube(p, [(a[0], a[1] + 0.03, 7.728), (a[0], pipe_at(a[0]) - PIPE_R, 7.70)], 0.0014, 4, (*RUST, 1.0), (0.85, 0.3))
    # One that crossed the break and still does, and one that crosses low near the end.
    tube(pile_at(7.8), hang_wire((7.02, 3.02, 6.98), (8.72, 3.02, 6.82), 0.34, 20 if near else 9), 0.0036, 5 if near else 3, CABLE, (0.65, 0))
    tube(pile_at(13.0), hang_wire((13.55, 2.93, 4.72), (13.2, 2.90, 7.86), 0.24, 22 if near else 9), 0.005, 5 if near else 3, CABLE, (0.62, 0))


# ---------------------------------------------------------------- what hangs out of the holes

def root(pile, at, length, r, rng, depth=0, lean=(0, 0)):
    n = max(5, int(length / 0.05))
    p, d = [np.array(at, float)], np.array((lean[0], -1.0, lean[1]))
    for i in range(n - 1):
        d = unit(d + np.array((rng.normal(0, 0.24), -0.20, rng.normal(0, 0.24))))
        p.append(p[-1] + d * length / n)
    rr = r * np.linspace(1, 0.22, n) * (1 + 0.12 * rng.normal(0, 1, n))
    shade = rng.uniform(0.7, 1.3)
    tube(pile, p, rr, 5 if r > 0.003 else 3, (ROOT[0] * shade, ROOT[1] * shade, ROOT[2] * shade, 0), (0.95, 0))
    if depth < 2:
        for i in range(2, n - 1):
            if rng.random() < (0.30 if depth == 0 else 0.15):
                root(pile, p[i], length * rng.uniform(0.12, 0.38), r * 0.45, rng, depth + 1, lean=rng.normal(0, 0.9, 2))


def slab_piece(pile, at, turn, size, pid, rng, kind=PLASTER, thick=0.014):
    """A loose plate of plaster, both faces, broken all round. Local: y is its thickness, painted face down."""
    n = 13
    a = np.sort(rng.uniform(0, 2 * math.pi / n * 0.7, n) + np.arange(n) * 2 * math.pi / n)
    r = rng.uniform(0.72, 1.08, n)
    q = np.stack([np.cos(a) * r * size[0] / 2, np.sin(a) * r * size[1] / 2], 1)
    into = lambda y, s=1.0: np.stack([q[:, 0] * s, np.full(n, y), q[:, 1] * s], 1) @ turn.T + np.array(at, float)
    fan = np.array([(0, i, i + 1) for i in range(1, n - 1)])
    pile.add(into(-thick / 2), turn @ (0, -1, 0), fan, (pid, 0, 1, kind))
    pile.add(into(thick / 2, 0.95), turn @ (0, 1, 0), fan[:, [0, 2, 1]], (pid, 1, 0.8, PLASTER))
    k = np.arange(n)
    j = (k + 1) % n
    out = np.stack([np.cos(a), a * 0, np.sin(a)], 1)
    v = np.vstack([into(-thick / 2), into(thick / 2, 0.95)])
    t = np.vstack([np.stack([k, k + n, j], 1), np.stack([j, k + n, j + n], 1)])
    if np.cross(v[t[0, 1]] - v[t[0, 0]], v[t[0, 2]] - v[t[0, 0]]) @ (turn @ out[0]) < 0:
        t = t[:, [0, 2, 1]]
    pile.add(v, np.vstack([out, out]) @ turn.T, t, (pid, 1, 0.9, PLASTER))


def build_hanging(metal, stone, wood, hole, near=True):
    """Broken laths, plates held by their horsehair, roots that came down looking for water."""
    rng = np.random.default_rng(830 + hole)
    if hole == 0:
        laths = [(4.80, 5.16, 0.10, -0.55, 0.83, 0.26), (4.96, 6.02, -0.12, -0.78, -0.62, 0.21), (5.28, 5.12, 0.05, -0.92, 0.38, 0.30), (5.36, 5.98, 0.15, -0.42, -0.9, 0.24),
                 (5.40, 5.20, -0.03, -0.30, 0.95, 0.26), (5.05, 6.06, 0.2, -0.25, -0.95, 0.30)]
        plates = [(5.44, 2.950, 5.66, 0.10, -0.30, 0.3, 0.36, 0.28), (4.72, 2.962, 6.00, 0.24, 0.16, 1.1, 0.24, 0.20), (5.24, 2.940, 5.02, 0.45, 0.1, 0.4, 0.24, 0.18)]
    else:
        laths = []
        plates = [(6.96, 2.965, 5.62, 0.10, 0.26, 0.5, 0.34, 0.26), (8.72, 2.955, 6.95, -0.24, -0.24, 0.9, 0.36, 0.26), (7.30, 2.955, 7.12, -0.34, 0.12, 0.2, 0.30, 0.22)]
    for x, z, dx, dy, dz, n in laths:
        d = unit((dx, dy, dz))
        box(wood, np.array((x, 3.012, z)) + d * n * 0.5, (n, 0.0065, 0.030), (float(rng.random()), 0, 0.85, 0), uv=(rng.uniform(0, 5), rng.uniform(0, 2), 0), turn=basis(d), taper=(0.3, rng.uniform(-0.3, 0.3), rng.uniform(-0.5, 0.5), 0.05))
    for x, y, z, pitch, roll, yaw, sx, sz in plates:
        turn = rot(1, yaw) @ rot(0, pitch) @ rot(2, roll)
        slab_piece(stone, (x, y, z), turn, (sx, sz), float(rng.random()), rng, SKIN if rng.random() < 0.6 else PLASTER)
        for _ in range(5 if near else 0):
            q = np.array((x + rng.uniform(-0.08, 0.08), y, z + rng.uniform(-0.06, 0.06)))
            tube(metal, [q, q + (rng.normal(0, 0.01), 3.02 - y, rng.normal(0, 0.01))], 0.0012, 3, (*ROOT[:3], 0), (0.9, 0))
    if hole == 0:
        e = HOLES[0]
        for _ in range(10 if near else 4):
            a, rr = rng.uniform(0, 2 * math.pi), rng.uniform(0.35, 0.98)
            long = rng.uniform(0.22, 0.85) if rng.random() < 0.6 else rng.uniform(0.1, 0.3)
            root(metal, (e[0] + math.cos(a) * e[2] * rr, 3.10, e[1] + math.sin(a) * e[3] * rr), long, rng.uniform(0.0022, 0.0062), rng, depth=0 if near else 2, lean=rng.normal(0, 0.3, 2))
        hair_roots(metal, (5.40, 3.02, 5.92), 16, 0.45, rng, 0.03, near)
    else:
        for (x, z), n, long in BUNCHES:
            hair_roots(metal, (x, 3.045, z), n, long, rng, 0.034, near)


BUNCHES = (((7.22, 5.88), 46, 0.62), ((8.49, 6.02), 34, 0.50), ((8.32, 6.76), 42, 0.70), ((7.42, 6.82), 24, 0.36), ((7.92, 5.75), 18, 0.30))


# ---------------------------------------------------------------- the way out at the far end

DOOR_Z, DOOR_W, DOOR_H = 6.30, 1.40, 2.20


def build_doorway(stone, wood, metal, near=True):
    rng = np.random.default_rng(840)
    z0, z1 = 5.02, 7.58
    o = (z0, 0.0)
    a, y = np.arange(z0, z1 + 0.001, G, dtype=np.float32), np.arange(0.0, 2.84, G, dtype=np.float32)
    A_, Y = np.meshgrid(a, y, indexing="ij")
    wa, wy = jag(A_, Y, 850, 0.55)
    # Inside the opening: + . Its top corner on the right has been torn away.
    door = np.minimum(DOOR_W / 2 - np.abs(wa - DOOR_Z), DOOR_H - wy)
    door = np.maximum(door, ellipse(wa, wy, (6.94, 2.20, 0.26, 0.20)))
    door = np.maximum(door, ellipse(wa, wy, (5.60, 1.20, 0.10, 0.24)) * 0.7)
    # Plaster: gone in big bites round the opening, ragged on the outside where it meets the wall's own.
    wa2, wy2 = jag(A_, Y, 860)
    bite = -door - 0.018 - 0.075 * smooth(-0.05, 0.6, fbm(A_, Y, 1.9, 3, 861))
    for e in ((7.17, 1.36, 0.15, 0.25), (5.44, 1.24, 0.14, 0.22), (6.72, 2.36, 0.24, 0.09)):
        bite = np.minimum(bite, -ellipse(wa2, wy2, e))
    reach = 0.34 + 0.20 * fbm(wa2, wy2, 1.6, 2, 862)
    rim = np.minimum(reach + door, 0.25)
    rim = np.where(wy2 < 0.4, np.minimum(rim, 0.3), rim)
    whole = np.minimum(bite, rim)
    best, label = np.full(A_.shape, np.inf, np.float32), np.zeros(A_.shape, np.int32)
    seeds = [(rng.uniform(5.1, 7.5), rng.uniform(0.1, 2.75)) for _ in range(19)]
    for i, s in enumerate(seeds):
        d = np.hypot(wa2 - s[0], wy2 - s[1])
        m = d < best
        best, label = np.where(m, d, best), np.where(m, i, label)
    L = dict(NEAR, tol=0.0035, grid=0.14, small=0.0015) if near else dict(FAR, tol=0.014, small=0.006)
    for i in range(len(seeds)):
        mine = (label == i) & (whole > 0)
        if mine.sum() < 150:
            continue
        F = np.where(mine, edt(np.pad(mine, 1, constant_values=False))[1:-1, 1:-1] - 0.002 - 0.004 * rng.random(), -0.004)
        off = 0.030 + 0.006 * rng.random()
        pid, E, lift = float(rng.random()), np.minimum(np.maximum(F, 0), 0.2), rng.uniform(0.0, 0.010)
        sheet(stone, END_WALL, F, o, lambda p: off + lift * np.exp(-samp(E, o, p) / 0.03) + 0.002 * fbm(p[:, 0], p[:, 1], 7, 2, 863), L, thick=0.022, colour=(pid, 0, 1, PLASTER))
        S = np.minimum(F - 0.004, 0.11 * (0.12 + fbm(A_, Y, 2.1, 3, 864)))
        sheet(stone, END_WALL, S, o, lambda p: off + 0.003 + lift * np.exp(-samp(E, o, p) / 0.03) + 0.002 * fbm(p[:, 0], p[:, 1], 7, 2, 863), L, thick=0.003, colour=(pid, 0, 1, SKIN), rows=1 if near else 0)
    # The bricks behind it. Course by course; those at the opening are broken or gone.
    row, yy = 0, 0.0
    while yy < 2.78:
        z = z0 - (row % 2) * 0.115
        while z < z1 - 0.01:
            q = np.array([[np.clip(z + 0.1075, z0 + 0.01, z1 - 0.01), yy + 0.033]])
            d = float(samp(door, o, q)[0])
            r = float(samp(rim, o, q)[0])
            shown = float(samp(whole, o, q)[0]) < 0.05
            if d < 0.02 and r > 0.05 and shown and near:
                size = np.array((0.215, 0.065, 0.035 + 0.006 * rng.random()))
                c = np.array((z + 0.1075, yy + 0.033))
                if d > -0.10:
                    # Snapped off at the edge, toothed by courses.
                    cut = rng.uniform(0.25, 0.75)
                    size[0] *= cut
                    c[0] += (0.215 * (1 - cut) / 2) * (1 if c[0] > DOOR_Z else -1)
                shade = rng.random()
                h = size / 2
                pts = []
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        for sz in (-1, 1):
                            j = rng.uniform(0.80, 1.0, 3) if d > -0.10 else rng.uniform(0.94, 1.0, 3)
                            b = 0.006
                            pts += [(sx * h[0] * j[0], sy * (h[1] - b), sz * (h[2] - b)), (sx * (h[0] - b) * j[0], sy * h[1] * j[1], sz * (h[2] - b)), (sx * (h[0] - b) * j[0], sy * (h[1] - b), sz * h[2])]
                hull(stone, np.array(pts), (float(shade), 0.0, 0.8, BRICK), (0, 0), turn=np.array([(0, 0, -1), (0, 1, 0), (1, 0, 0)], float).T @ np.eye(3), centre=(15.858, c[1], c[0]))
            z += 0.225
        yy += 0.075
        row += 1
    # Mortar behind the bricks.
    sheet(stone, END_WALL, np.minimum(-door - 0.006, rim + 0.02), o, lambda p: np.full(len(p), 0.012) + 0.003 * fbm(p[:, 0], p[:, 1], 11, 2, 865), dict(L, ring=0.0, grid=0.3), thick=0.012, colour=(0.5, 0.35, 0.55, CONCRETE), rows=1, tol=0.006)
    # What is left of the door frame: one jamb and half of the head.
    box(wood, (15.812, 1.06, 5.585), (2.12, 0.062, 0.05), (0.2, 0, 1, 0), uv=(0.4, 0.3, 0), turn=basis((0.004, 1, 0.012), (1, 0, 0)), taper=(0.9, 0.1, 0.1, 0.08))
    box(wood, (15.812, 2.175, 6.02), (0.92, 0.058, 0.05), (0.5, 0, 1, 0), uv=(1.4, 0.6, 0), turn=basis((0.02, -0.10, 1), (0, 1, 0)), taper=(0.35, 0.4, -0.5, 0.10))
    box(wood, (15.815, 0.98, 7.015), (1.90, 0.058, 0.048), (0.7, 0, 1, 0), uv=(2.4, 0.1, 0), turn=basis((-0.02, 1, 0.035), (1, 0, 0)), taper=(0.3, -0.5, 0.4, 0.12))
    # Steel left sticking out of the torn side.
    for z, yy, n, bow in ((7.14, 1.50, 0.30, 0.05), (7.16, 1.35, 0.34, -0.06), (7.15, 1.21, 0.27, 0.03), (5.47, 1.34, 0.28, 0.05), (5.46, 1.18, 0.24, -0.03)):
        s = np.linspace(0, 1, 8)
        way = -1 if z > DOOR_Z else 1
        p = np.stack([15.832 - 0.05 * s ** 2, yy + bow * s ** 2, z + way * (s - 0.35) * n], 1)
        rebar(metal, p, 0.0068, 6 if near else 4, near)
    for z in (7.11, 7.22, 5.42):
        rebar(metal, [(15.836, 1.04, z), (15.838, 1.32, z + 0.004), (15.834, 1.66, z)], 0.0055, 5 if near else 4, False)
    # Rubble, below the knee: a core so no light leaks through, bricks and plaster on top.
    n = 18
    for i in range(n):
        z = DOOR_Z - DOOR_W / 2 + (i + 0.5) / n * DOOR_W
        top = 0.33 + 0.06 * math.sin(i * 1.9) + rng.uniform(-0.04, 0.04)
        pts = np.array([(rng.uniform(-0.02, 0.02) + a_ * 0.11, b_ * top, c_ * 0.075 + rng.uniform(-0.02, 0.02)) for a_, b_ in ((1, 0), (-1.5, 0), (-0.9, 0.45), (1, 1), (-0.1, 0.9)) for c_ in (-1, 1)])
        hull(stone, pts, (float(rng.random()), 0.6, 0.6, CONCRETE), (0, 0), centre=(15.78, 0.0, z))
    for i in range(96 if near else 30):
        f = rng.random()
        out = rng.random() ** 1.5
        x = 15.83 - 0.27 * out
        top = max(0.0, 0.40 * (1 - out) ** 0.8) * rng.uniform(0.55, 1.05)
        z = rng.uniform(DOOR_Z - DOOR_W / 2 - 0.05, DOOR_Z + DOOR_W / 2 + 0.05)
        turn = rot(1, rng.uniform(0, 6.3)) @ rot(0, rng.normal(0, 0.45)) @ rot(2, rng.normal(0, 0.45))
        if f < 0.34:
            h = np.array((0.1075, 0.0325, 0.051)) * (1, 1, 1)
            h[0] *= rng.uniform(0.35, 1.0)
            pts = np.array([(sx * h[0] * rng.uniform(0.86, 1), sy * h[1] * rng.uniform(0.88, 1), sz * h[2] * rng.uniform(0.88, 1)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1) for _ in range(2)])
            hull(stone, pts, (float(rng.random()), 0.15, 0.95, BRICK), (0, 0), turn=turn, centre=(x, top + 0.02, z))
        elif f < 0.72:
            s = rng.uniform(0.03, 0.10)
            pts = rng.normal(0, 1, (11, 3))
            pts = unit(pts) * (s, s * 0.62, s * 0.85)
            hull(stone, pts, (float(rng.random()), 0.9, 0.95, CONCRETE), (0, 0), turn=turn, centre=(x, top + s * 0.3, z))
        else:
            slab_piece(stone, (x, top + 0.02, z), turn, (rng.uniform(0.1, 0.26), rng.uniform(0.08, 0.18)), float(rng.random()), rng, SKIN)
    for c, d, n in (((15.70, 0.25, 6.20), (0.25, 0.32, 0.9), 0.86), ((15.72, 0.30, 6.66), (-0.35, 0.26, -0.9), 0.62), ((15.70, 0.56, 5.42), (0.10, 0.93, 0.26), 1.15)):
        box(wood, c, (n, 0.022, 0.09), (float(rng.random()), 0, 1, 0), uv=(rng.uniform(0, 4), 0.3, 0), turn=basis(d), taper=(0.7, 0.2, -0.3, 0.06))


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


def stretches(name, build):
    """Make one stretch of services twice: as it is, and light enough to be seen from far off."""
    obs = []
    for word, near in (("near", True), ("far", False)):
        m, st, w = Pile(), Pile(), Pile()
        build(m, st, w, near)
        obs.append(make("%s_%s" % (name, word), [("metal", m), ("plaster", st), ("timber", w)]))
    return obs


def broken_slab(m, st, w, near):
    build_steel(m, st, w, SLAB, near)
    build_hanging(m, st, w, 1, near)
    build_lamp(m, near)


def broken_roof(m, st, w, near):
    build_tear(NEAR if near else FAR, st, ROOF, 5200 if near else 900)
    build_steel(m, st, w, ROOF, near)
    rng = np.random.default_rng(871)
    for a, n, long in ((0.6, 14, 0.5), (2.2, 18, 0.7), (3.9, 12, 0.45), (5.1, 16, 0.6)):
        q = rim_at(np.array([a]), ROOF)[0]
        hair_roots(m, (q[0], 6.25, q[1]), n, long, rng, 0.05, near)


def stand(folder):
    """Every object by itself, near the origin, to be looked at close up (tests/ceiling_stand.gd)."""
    os.makedirs(folder, exist_ok=True)

    def alone(name, build, at):
        m, st, w = Pile(), Pile(), Pile()
        build(m, st, w)
        for p in (m, st, w):
            p.v = [v - np.array(at, float) for v in p.v]
        export(os.path.join(folder, name + ".glb"), [make(name, [("metal", m), ("plaster", st), ("timber", w)])])

    rng = np.random.default_rng(5)
    s = np.linspace(-0.4, 0.4, 9)
    alone("bar", lambda m, st, w: (rebar(m, np.stack([s, -0.10 * np.maximum(s, 0) ** 2, s * 0], 1)), rebar(m, np.stack([s * 0 + 0.02, s * 0 + 0.016, s], 1))), (0, 0, 0))
    alone("roots", lambda m, st, w: hair_roots(m, (0, 0, 0), 34, 0.60, rng, 0.034), (0, 0, 0))
    alone("lamp", lambda m, st, w: build_lamp(m), (7.80, 2.50, 6.02))
    alone("straight_lamp", lambda m, st, w: build_fitting(m, np.eye(3), (0, 0, 0), [[(-0.602, 0.602, 0, 0)], [(-0.602, -0.22, 0, 1), (0.502, 0.602, 1, 0)]]), (0, 0, 0))
    alone("pipe", lambda m, st, w: build_pipes([(4.2, 5.9, m)]), (5.0, PIPE_Y, PIPE_Z))
    alone("cable", lambda m, st, w: old_cable(m, (-0.8, 0, 0), (0.8, 0.02, 0), 0.18, np.random.default_rng(884), 9), (0, 0, 0))


def main():
    parts = A.part.split(",")
    only = [int(i) for i in A.bays.split(",")] if A.bays else range(len(BAYS))
    if A.stand:
        stand(os.path.abspath(A.stand))
        return
    # One pile per stretch of corridor, so what is behind the camera is not drawn; and each twice.
    cuts = [0.1, 1.77, 6.17, 10.17, 15.9]
    metal = {near: [Pile() for _ in cuts[1:]] for near in (True, False)}
    at_ = lambda near: lambda x: metal[near][max(0, min(len(cuts) - 2, sum(x >= c for c in cuts) - 1))]
    if "ceiling" in parts:
        obs, bays = [], [bay_plates(k) for k in range(len(BAYS))]
        marks(bays)
        concrete()
        # One mesh a stretch: the engine works out its simpler versions, and the light bake must
        # not meet two copies of one surface. The torn edge is by itself, since it throws shadows.
        for k in only:
            p, w = Pile(), Pile()
            build_bay(bays[k], NEAR, p, w)
            if k < len(BEAMS):
                build_beam(k, NEAR, p, metal[True][min(k, len(cuts) - 2)])
                build_beam(k, FAR, Pile(), metal[False][min(k, len(cuts) - 2)])
            if k == 2:
                tear = Pile()
                build_tear(NEAR, tear, SLAB, 9500)
                obs.append(make("slab_edge", [("plaster", tear)]))
            # The heads of the openings, wherever the flat shell had a face of its own there.
            for x0, x1, y, za, zb in HEADS:
                if BAYS[k][0] - 0.3 < (x0 + x1) / 2 < BAYS[k][1] + 0.3:
                    box(p, ((x0 + x1) / 2, y - 0.0015, (za + zb) / 2), (x1 - x0, 0.002, zb - za), (0.4, 0, 0.8, CONCRETE), skip=((1, 1),))
            obs.append(make("lid_%d" % k, [("plaster", p), ("timber", w)]))
        export(os.path.join(OUT, "ceiling.glb"), obs)
    if "services" in parts:
        obs = []
        for near in (True, False):
            if "ceiling" not in parts:
                for k in range(len(BEAMS)):
                    build_beam(k, NEAR if near else FAR, Pile(), metal[near][min(k, len(cuts) - 2)])
            build_pipes([(a, b, m) for a, b, m in zip(cuts[:-1], cuts[1:], metal[near])], near)
            build_electrics(at_(near), near)
            obs += [make("services_%d_%s" % (i, "near" if near else "far"), [("metal", m)]) for i, m in enumerate(metal[near])]
        obs += stretches("torn", lambda m, st, w, near: build_hanging(m, st, w, 0, near))
        obs += stretches("slab", broken_slab)
        obs += stretches("way_out", lambda m, st, w, near: build_doorway(st, w, m, near))
        export(os.path.join(OUT, "services.glb"), obs)
        export(os.path.join(OUT, "roof.glb"), stretches("roof", broken_roof))


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    main()
