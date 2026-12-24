"""What fifty years dropped on the floors: plaster off walls and ceilings, laths, glass, paper, and the dust they were trodden to.

    python tools/models/fallen.py [corridor lobby exam stairs kitchen] [loose]

Every heap has a cause (CAUSES: the bare patches of corridor_walls.py, corridor_ceiling.py, room_walls.py, exam_shell.py,
upper_walls.py). A thing falls under the place it came from; then feet push it aside, so on the ways through the rooms
(WAYS) only crumbs and dust are left and the rest lies along the walls. The pieces are laid down one after another on a map
of heights, so they lie on the floor and on each other.

The great pieces are placed by hand in fallen_great.py, before the small ones are strewn over them.

Writes assets/models/own/fallen/<room>.glb, a few stretches to a room: `big_*`, `small_*`, `film_*` (powder), `glass_0`, and never
seen `shade_0` (what throws their shadows, a finger under each face) and `solid_*` (what a body meets); and loose.glb, the pieces that can be kicked. src/world/fallen.gd shows them, fallen.gdshader colours them:
UV in metres (paper: its place in papers.jpg), UV2 = what it is, how wet, colour = tone / 2, alpha = light that gets to it.
"""
import json
import math
import os
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drifts import OWN, basis, triangles        # noqa: E402

OUT = os.path.join(OWN, "fallen")
PAINT, CHALK, COAT, WOOD, GLASS, PAPER, DUST, GRIME, RIM, BRICK, BOARD, CASING, RUST, LINING = range(14)
CELL = 0.02
# Where src/world/fallen.gd (LOOSE) puts the pieces that can be kicked: nothing but crumbs may lie there.
KEEP = ((5.50, 5.42, 0.23), (2.75, 5.45, 0.12), (3.05, 7.05, 0.16), (2.35, 7.25, 0.12), (9.75, 5.45, 0.21), (9.45, 7.02, 0.2), (12.45, 6.98, 0.12), (8.95, 7.30, 0.12), (14.75, 5.65, 0.16), (12.05, 5.45, 0.19),
        (3.40, 9.95, 0.23), (5.95, 12.35, 0.19), (2.15, 8.85, 0.12), (6.05, 13.05, 0.16), (5.35, 8.75, 0.12), (2.15, 11.2, 0.2), (1.15, 0.55, 0.21), (1.95, 0.75, 0.12), (4.35, 2.15, 0.16), (9.55, 2.65, 0.12), (8.45, 2.95, 0.12))
LEAD = dict(ceiling=(0.205, 0.194, 0.158), sage=(0.158, 0.160, 0.126), dado=(0.105, 0.110, 0.084), pale=(0.185, 0.183, 0.152))

# room: its floor (x0, z0, x1, z1, height), the models that cover it, how far they may rise, the water on it (x, z, half x, half z),
# the ways through it (points, half width), what fell where: (x, z, how much, how far it flew, which paint, laths?), where to cut it.
ROOMS = {
    "corridor": dict(floor=(0.1, 4.7, 15.9, 7.9, 0.0), models=("corridor/floor",), leaves="corridor/debris", rise=0.06, damp=0.35, seed=3,
                     water=((7.85, 6.3, 1.05, 0.8), (13.75, 6.95, 0.8, 0.5), (4.40, 6.74, 0.72, 0.36), (4.30, 5.72, 0.46, 0.26)),
                     ways=(([(0.7, 6.3), (15.7, 6.3)], 0.50), ([(4.05, 6.3), (4.05, 8.0)], 0.45), ([(4.05, 6.3), (4.05, 4.6)], 0.42), ([(7.15, 6.2), (7.15, 4.6)], 0.42), ([(9.05, 6.2), (9.05, 4.6)], 0.42), ([(13.05, 6.2), (13.05, 4.6)], 0.42), ([(11.55, 6.4), (11.55, 8.0)], 0.42)),
                     causes=((4.96, 5.50, 1.88, 0.39, "ceiling", 1), (2.95, 7.52, 2.3, 0.23, "ceiling", 1), (2.35, 4.98, 2.2, 0.25, "ceiling", 1), (6.62, 7.15, 1, 0.26, "ceiling", 1), (9.20, 5.10, 1.25, 0.3, "ceiling", 1), (9.35, 7.38, 2.6, 0.24, "ceiling", 1),
                             (12.6, 7.45, 2.3, 0.28, "ceiling", 1), (11.2, 5.05, 1.25, 0.3, "ceiling", 1), (15.0, 5.6, 1.25, 0.34, "ceiling", 1), (7.85, 5.35, 1.5, 0.39, "ceiling", 1), (7.9, 7.35, 1.38, 0.34, "ceiling", 1),
                             (2.36, 4.72, 1.12, 0.24, "sage", 0), (3.2, 4.75, 0.75, 0.17, "sage", 0), (5.95, 4.95, 1, 0.21, "sage", 0), (2.4, 7.85, 1.25, 0.26, "sage", 0), (2.85, 7.85, 1, 0.21, "dado", 0), (5.85, 7.7, 0.88, 0.19, "sage", 0), (8.75, 7.85, 1.25, 0.26, "sage", 0),
                             (9.9, 7.7, 0.88, 0.19, "sage", 0), (13.0, 7.85, 1.12, 0.26, "sage", 0), (11.2, 4.75, 1.12, 0.26, "sage", 0), (15.8, 5.3, 0.75, 0.21, "sage", 1), (15.8, 7.35, 0.88, 0.21, "sage", 1), (14.0, 4.85, 0.62, 0.21, "sage", 0), (0.4, 7.6, 0.62, 0.21, "sage", 0)),
                     paper=((3.0, 5.4, 6, 1.1), (5.1, 7.2, 5, 0.9), (8.9, 5.6, 5, 1.0), (10.6, 7.3, 6, 1.0), (13.0, 5.4, 6, 1.0), (1.3, 7.1, 4, 0.7)), glass=((11.6, 7.2, 34, 0.7), (4.1, 7.6, 10, 0.4)), cuts=(0, (4.3, 8.1, 12.0))),
    "lobby": dict(floor=(0.1, 8.1, 8.9, 13.9, 0.0), models=("lobby/floor",), rise=0.30, damp=0.45, seed=5,
                  water=((3.95, 10.95, 0.85, 0.7), (4.35, 12.2, 0.75, 0.4)), ways=(([(4.5, 13.9), (4.4, 13.0), (2.9, 11.9), (2.7, 10.2), (4.05, 8.9), (4.05, 8.0)], 0.50), ([(4.5, 13.2), (7.2, 11.9)], 0.42)),
                  causes=((8.8, 10.55, 2.75, 0.47, "sage", 1), (8.8, 12.3, 2.38, 0.43, "sage", 1), (8.7, 9.35, 1.5, 0.34, "sage", 1), (8.7, 11.8, 1.12, 0.39, "pale", 1), (0.2, 12.95, 1.38, 0.3, "sage", 0), (0.25, 12.2, 1.25, 0.43, "pale", 0), (0.2, 9.3, 1, 0.26, "sage", 0),
                          (5.72, 8.2, 1.25, 0.28, "sage", 0), (2.1, 8.2, 1.38, 0.28, "sage", 0), (8.35, 8.2, 1, 0.26, "sage", 0), (6.4, 13.8, 1.12, 0.26, "sage", 0), (1.95, 13.7, 0.88, 0.3, "sage", 0), (7.75, 13.7, 1, 0.3, "sage", 0),
                          (2.0, 10.75, 2.2, 0.33, "ceiling", 1), (6.3, 11.5, 2.4, 0.33, "ceiling", 1), (4.4, 9.9, 1.12, 0.39, "ceiling", 1), (1.7, 10.3, 1.4, 0.45, "ceiling", 1), (3.2, 9.0, 1.2, 0.4, "ceiling", 1), (3.5, 12.7, 1.0, 0.4, "ceiling", 0), (5.6, 12.6, 1.5, 0.39, "ceiling", 1), (2.6, 12.9, 1, 0.34, "ceiling", 0)),
                  paper=((5.4, 10.9, 12, 0.9), (6.9, 11.0, 12, 0.9), (3.4, 9.2, 5, 0.8), (3.2, 12.8, 8, 0.8), (1.3, 11.3, 6, 0.7), (6.4, 12.9, 6, 0.9)), glass=((4.55, 10.9, 60, 0.9), (3.6, 13.6, 26, 0.35), (5.4, 13.6, 26, 0.35)), cuts=(0, (3.0, 6.0))),
    "exam": dict(floor=(0.1, -0.8, 5.9, 4.5, 0.0), models=("exam/floor",), rise=0.06, damp=0.35, seed=7, water=((4.85, 3.05, 0.75, 0.6),), ways=(([(4.05, 4.6), (4.0, 3.4), (3.1, 2.4), (2.6, 1.2)], 0.45), ([(3.1, 2.4), (4.6, 1.1)], 0.40)),
                 causes=((0.5, -0.4, 2.25, 0.39, "ceiling", 1), (1.5, 0.25, 1.38, 0.3, "ceiling", 1), (4.9, 3.0, 1.12, 0.3, "ceiling", 1), (5.4, 0.4, 1, 0.3, "ceiling", 0), (0.2, -0.35, 1.5, 0.3, "sage", 0), (2.55, -0.7, 1.12, 0.24, "sage", 0), (5.8, 1.15, 1.12, 0.26, "sage", 0), (2.7, 4.4, 1, 0.26, "sage", 0), (0.2, 1.5, 0.75, 0.21, "sage", 0), (0.2, 3.2, 0.62, 0.21, "sage", 0)),
                 paper=((2.2, 3.1, 9, 0.8), (4.9, 1.7, 7, 0.7), (1.2, 2.2, 5, 0.7)), glass=((3.9, 0.0, 22, 0.5),), cuts=(0, (3.0,))),
    "stairs": dict(floor=(6.1, -0.8, 9.9, 4.5, 0.0), models=("upper/tiles", "upper/stairs"), rise=3.12, damp=0.45, seed=11, water=(), ways=(([(7.0, 4.6), (7.0, 0.2)], 0.34), ([(9.05, 4.6), (9.0, 1.0)], 0.40)),
                   causes=((6.2, 2.55, 1.38, 0.26, "sage", 0), (7.8, 3.75, 1.25, 0.26, "sage", 0), (6.25, 1.3, 0.88, 0.21, "sage", 0), (7.75, 1.55, 0.88, 0.21, "sage", 0), (9.75, 3.1, 1.25, 0.26, "sage", 0), (9.75, 0.6, 1, 0.26, "sage", 0), (8.25, 2.6, 1, 0.26, "sage", 0), (9.1, -0.65, 1.12, 0.26, "sage", 0), (7.0, 4.3, 0.62, 0.26, "ceiling", 0)),
                   paper=((9.0, 2.6, 5, 0.6), (7.0, 4.3, 3, 0.3)), glass=(), cuts=(0, (8.0,)), small=True),
    "kitchen": dict(floor=(9.1, 8.1, 13.3, 13.9, 0.0), models=("kitchen/floor",), rise=0.04, damp=0.5, seed=13, water=((11.9, 10.5, 0.95, 1.3),), ways=(([(11.55, 8.0), (11.2, 9.6), (10.6, 12.3)], 0.42), ([(10.8, 11.4), (13.3, 12.85)], 0.42)),
                    causes=((9.2, 13.5, 1.25, 0.3, "ceiling", 1), (10.0, 11.6, 1.9, 0.38, "ceiling", 1), (11.4, 13.1, 1.5, 0.35, "ceiling", 1), (9.8, 10.2, 1.0, 0.35, "ceiling", 0), (9.2, 11.0, 1, 0.26, "sage", 1), (12.9, 13.6, 1, 0.3, "sage", 0), (9.3, 9.0, 0.75, 0.26, "sage", 0)), paper=((10.3, 9.9, 3, 0.5), (10.6, 11.5, 4, 0.6),), glass=((10.0, 11.0, 14, 0.4),), cuts=(1, (11.0,))),
}


# ---------------------------------------------------------------- the lie of the land

def points(path, start):
    """Where the leaves of a model of ours lie: it keeps them as bare points."""
    raw = open(os.path.join(OWN, path + ".glb"), "rb").read()
    n = struct.unpack("<I", raw[12:16])[0]
    js, blob = json.loads(raw[20:20 + n]), raw[28 + n:]
    out = []
    for nd in js["nodes"]:
        if "mesh" in nd and nd["name"].startswith(start):
            a = js["accessors"][js["meshes"][nd["mesh"]]["primitives"][0]["attributes"]["POSITION"]]
            v = js["bufferViews"][a["bufferView"]]
            out.append(np.frombuffer(blob, np.float32, a["count"] * 3, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, 3) + nd.get("translation", [0, 0, 0]))
    return np.concatenate(out).astype(float)


class Land:
    """Heights on a grid: the floor first, then everything that has come to rest on it."""

    def __init__(self, room):
        x0, z0, x1, z1, y = room["floor"]
        self.x0, self.z0, self.y = x0, z0, y
        self.n, self.m = int((x1 - x0) / CELL) + 1, int((z1 - z0) / CELL) + 1
        h = np.full((self.n, self.m), -9.0)
        rng = np.random.default_rng(1)
        for path in room["models"]:
            t = triangles(path).astype(float)
            nrm = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            size = np.linalg.norm(nrm, axis=1)
            t = t[(np.abs(nrm[:, 1]) > 0.55 * size) & (t[:, :, 1].min(1) > y - 0.09) & (t[:, :, 1].max(1) < y + room["rise"])]
            size = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
            i = np.repeat(np.arange(len(t)), np.ceil(size * 0.5 / (CELL * CELL * 0.18)).astype(int) + 1)
            u, v = rng.random(len(i)), rng.random(len(i))
            flip = u + v > 1
            u, v = np.where(flip, 1 - u, u), np.where(flip, 1 - v, v)
            p = t[i, 0] + u[:, None] * (t[i, 1] - t[i, 0]) + v[:, None] * (t[i, 2] - t[i, 0])
            a, b = ((p[:, 0] - x0) / CELL).astype(int), ((p[:, 2] - z0) / CELL).astype(int)
            ok = (a >= 0) & (a < self.n) & (b >= 0) & (b < self.m)
            np.maximum.at(h, (a[ok], b[ok]), p[ok, 1])
        for _ in range(3):              # a cell no triangle was sampled in takes its neighbours'
            q = np.pad(h, 1, constant_values=-9.0)
            near = np.max([q[1 + i:1 + i + self.n, 1 + j:1 + j + self.m] for i in (-1, 0, 1) for j in (-1, 0, 1)], 0)
            h = np.where(h < -5, near, h)
        self.h = np.where(h < -5, y, h)
        self.floor = self.h.copy()
        if "leaves" in room:             # drifts of leaves lie there already: what fell later lies on them
            p = points(room["leaves"], "leaves")
            a, b = self.cell(p[:, 0], p[:, 2])
            deep = np.zeros_like(self.h)
            np.add.at(deep, (a, b), 1.0)
            deep = sum(np.roll(deep, (i, j), (0, 1)) for i in range(-2, 3) for j in range(-2, 3))
            top = np.full_like(self.h, -9.0)
            for i in range(-1, 2):
                for j in range(-1, 2):
                    np.maximum.at(top, (np.clip(a + i, 0, self.n - 1), np.clip(b + j, 0, self.m - 1)), p[:, 1] + 0.006)
            self.h = np.where(deep > 2, np.maximum(self.h, np.minimum(top, self.h + 0.07)), self.h)

    def cell(self, x, z):
        return np.clip(((np.asarray(x) - self.x0) / CELL).astype(int), 0, self.n - 1), np.clip(((np.asarray(z) - self.z0) / CELL).astype(int), 0, self.m - 1)

    def at(self, x, z, floor=False):
        i, j = self.cell(x, z)
        return (self.floor if floor else self.h)[i, j]

    def rest(self, x, z, pts, stiff=0.6):
        """How a flat thing with these outline points comes to lie there: slopes and height of its underside."""
        h = self.at(x + pts[:, 0], z + pts[:, 1])
        c = self.at(x, z)
        A = np.column_stack([pts, np.ones(len(pts))])
        (a, b, y), *_ = np.linalg.lstsq(A, h, rcond=None)
        steep = math.hypot(a, b)
        if steep > stiff:
            a, b = a * stiff / steep, b * stiff / steep
        over = np.concatenate([h - pts @ (a, b), [c]])
        y = float(np.quantile(over, 0.86))           # one or two corners may dig in: what they lie on is loose too
        return a, b, y

    def cover(self, x, z, pts, a, b, y, thick):
        """From now on things lie on top of this one too."""
        r = np.abs(pts).max() + CELL
        i0, j0 = self.cell(x - r, z - r)
        i1, j1 = self.cell(x + r, z + r)
        gx, gz = np.meshgrid(self.x0 + (np.arange(i0, i1 + 1) + 0.5) * CELL - x, self.z0 + (np.arange(j0, j1 + 1) + 0.5) * CELL - z, indexing="ij")
        inside = np.zeros(gx.shape, bool)
        for (ax, az), (bx, bz) in zip(pts, np.roll(pts, -1, 0)):
            cut = ((az > gz) != (bz > gz)) & (gx < (bx - ax) * (gz - az) / np.where(abs(bz - az) < 1e-9, 1e-9, bz - az) + ax)
            inside ^= cut
        top = a * gx + b * gz + y + thick
        part = self.h[i0:i1 + 1, j0:j1 + 1]
        part[inside] = np.maximum(part[inside], top[inside])


def along(points, x, z):
    """Distance to a line of points."""
    best = 9.0
    for (ax, az), (bx, bz) in zip(points, points[1:]):
        dx, dz = bx - ax, bz - az
        t = min(1.0, max(0.0, ((x - ax) * dx + (z - az) * dz) / max(dx * dx + dz * dz, 1e-9)))
        best = min(best, math.hypot(x - ax - t * dx, z - az - t * dz))
    return best


# ---------------------------------------------------------------- pieces

class Pile:
    def __init__(self):
        self.parts, self.tris = [], 0

    def add(self, P, N, uv, kind, wet, col, shade, T):
        P, T = np.asarray(P, float), np.asarray(T, int).reshape(-1, 3)
        m = len(P)
        C = np.empty((m, 4))
        C[:, :3], C[:, 3] = np.asarray(col, float) * 0.5, shade
        N = np.array(np.broadcast_to(np.asarray(N, float), (m, 3)))
        # Every triangle turned the way its normals look.
        wrong = np.einsum("ij,ij->i", np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), N[T].sum(1)) < 0
        T = np.where(wrong[:, None], T[:, ::-1], T)
        self.parts.append((P, N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None], np.array(np.broadcast_to(np.asarray(uv, float), (m, 2))), np.stack([np.broadcast_to(np.asarray(kind, float), (m,)), np.broadcast_to(np.asarray(wet, float), (m,))], 1), C, T))
        self.tris += len(T)


def outline(rng, size, corners, fine):
    """A broken piece from above: a few straight breaks, each a little crooked. Counter-clockwise, about its middle."""
    an = np.sort((np.arange(corners) + rng.uniform(-0.36, 0.36, corners)) * 2 * np.pi / corners) + rng.uniform(0, 6.283)
    r = rng.uniform(0.62, 1.08, corners)
    p = np.stack([np.cos(an) * r, np.sin(an) * r * rng.uniform(0.55, 0.95)], 1)
    spin = rng.uniform(0, 6.283)
    p = p @ np.array([(math.cos(spin), -math.sin(spin)), (math.sin(spin), math.cos(spin))])
    out = []
    for a, b in zip(p, np.roll(p, -1, 0)):
        d = b - a
        side = np.array((d[1], -d[0]))
        out.append(a)
        for t in np.linspace(0, 1, fine + 2)[1:-1]:
            out.append(a + d * (t + rng.normal(0, 0.05)) + side * rng.normal(0, 0.055))
    out = np.array(out) * size * 0.5
    return out - out.mean(0)


def lay(pts, high, x, z, a, b, y):
    """Points (u, v) at `high` over the underside, in the room."""
    n = np.array((-a, 1.0, -b)) / math.sqrt(1 + a * a + b * b)
    return np.stack([x + pts[:, 0] + n[0] * high, y + pts @ (a, b) + n[1] * high, z + pts[:, 1] + n[2] * high], 1), n


def plate(pile, rng, land, x, z, size, thick, paint, wet, up=True, fine=2, corners=None, rows=2, skirt=None, stiff=0.6, spot=None, shade=None):
    """A piece of plaster: paint or bare coat on top, a chipped white rim round it, broken sides."""
    pts = outline(rng, size, corners or int(rng.integers(4, 8)), fine)
    n = len(pts)
    a, b, y = spot if spot else land.rest(x, z, pts, stiff)
    y += 0.0008
    land.cover(x, z, pts, a, b, y, thick)
    off = rng.uniform(0, 7, 2)
    out = pts / np.maximum(np.linalg.norm(pts, axis=1), 1e-6)[:, None]
    chip = np.clip(rng.normal(0.004, 0.004, n), 0.0005, 0.02) * min(1.0, size / 0.12) if up else np.zeros(n)
    top = pts - out * chip[:, None]
    ring = np.arange(n)
    turn = np.roll(ring, -1)
    P, nrm = lay(np.concatenate([top, [[0.0, 0.0]]]), thick, x, z, a, b, y)
    tone = np.array(paint) * rng.uniform(0.75, 1.1)
    if shade is not None and size > 0.15:
        shade.add(P - nrm * thick * 0.7, nrm, np.concatenate([top, [[0, 0]]]), CHALK, 0, (0, 0, 0), 1.0, np.stack([ring, turn, np.full(n, n)], 1))
    pile.add(P, nrm, np.concatenate([top, [[0, 0]]]) + off, PAINT if up else COAT, wet, tone if up else np.array((0.2, 0.177, 0.142)) * rng.uniform(0.8, 1.15), 1.0, np.stack([ring, turn, np.full(n, n)], 1))
    if up and size > 0.085:         # where the paint has chipped off its edge the plaster shows white
        A, _ = lay(top, thick, x, z, a, b, y)
        B, _ = lay(pts, thick - np.clip(chip * 0.45, 0.0005, thick * 0.4)[:, None] * 1.0 if False else thick - 0.0018, x, z, a, b, y)
        pile.add(np.concatenate([A, B]), np.concatenate([nrm + 0.3 * np.stack([out[:, 0], 0 * out[:, 0], out[:, 1]], 1)] * 2), np.concatenate([top, pts]) + off, CHALK, wet, (0.235, 0.218, 0.177), 1.0,
                 np.concatenate([np.stack([ring, turn, turn + n], 1), np.stack([ring, turn + n, ring + n], 1)]))
    # The sides: the white finishing coat, and under it the sand and lime.
    face = np.stack([out[:, 0], 0.15 + 0 * out[:, 0], out[:, 1]], 1)
    levels = [(thick - (0.0018 if up and size > 0.085 else 0.0), 1.0, 1.0), (thick * 0.62, 1.0 + 0.10 * rng.random() * min(1, 0.05 / size), 0.85), (0.0, 0.93, 0.35)] if rows == 2 else [(thick - (0.0018 if up and size > 0.085 else 0.0), 1.0, 1.0), (0.0, 0.95, 0.4)]
    around = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(pts, -1, 0) - pts, axis=1))])[:-1]
    for k in range(len(levels) - 1):
        (h0, g0, s0), (h1, g1, s1) = levels[k], levels[k + 1]
        wob = 1 + (rng.normal(0, 0.03, n)[:, None] if h1 > 0 else 0)
        A, _ = lay(pts * g0, h0, x, z, a, b, y)
        B, _ = lay(pts * g1 * wob, h1, x, z, a, b, y)
        pile.add(np.concatenate([A, B]), np.concatenate([face, face]), np.concatenate([np.stack([around, np.full(n, h0)], 1), np.stack([around, np.full(n, h1)], 1)]) + off, CHALK if k == 0 and up else COAT, wet, (0.235, 0.218, 0.177) if k == 0 and up else (0.2, 0.177, 0.142),
                 np.repeat([s0, s1], n), np.concatenate([np.stack([ring, turn, turn + n], 1), np.stack([ring, turn + n, ring + n], 1)]))
    if skirt is not None and size > 0.1:        # dirt washed up against it, and no light under its edge
        wide = 0.022 + 0.03 * rng.random() + 0.5 * thick
        o = pts * 0.94
        q = pts + out * wide
        px, pz = np.concatenate([o, q])[:, 0] + x, np.concatenate([o, q])[:, 1] + z
        py = land.at(px, pz, True) + np.repeat([0.004, 0.0016], n)
        skirt.add(np.stack([px, py, pz], 1), (0, 1, 0), np.concatenate([o, q]) + off, GRIME, np.repeat([0.0, 1.0], n), (0.016, 0.0135, 0.0105), 1.0, np.concatenate([np.stack([ring, turn, turn + n], 1), np.stack([ring, turn + n, ring + n], 1)]))
    return y


def lump(pile, rng, p, size, kind, wet, col, squash=0.62):
    v = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float) * rng.uniform(0.6, 1.15, (6, 1)) + rng.normal(0, 0.14, (6, 3))
    v = v @ basis(np.array((rng.normal(0, 0.4), 1.0, rng.normal(0, 0.4))), rng.uniform(0, 6.3)).T * size * np.array((1.0, squash, 1.0))
    v[:, 1] -= v[:, 1].min() * 0.8
    T = np.array([(0, 2, 4), (4, 2, 1), (1, 2, 5), (5, 2, 0), (0, 4, 3), (4, 1, 3), (1, 5, 3), (5, 0, 3)])
    faces(pile, v + p, T, kind, wet, col, rng)


def crumb(pile, rng, p, size, kind, wet, col):
    an = rng.uniform(0, 6.3) + np.array((0, 2.1, 4.2)) + rng.normal(0, 0.35, 3)
    v = np.concatenate([np.stack([np.cos(an), np.full(3, -0.15), np.sin(an)], 1), [[rng.normal(0, 0.35), rng.uniform(0.4, 1.0), rng.normal(0, 0.35)]]]) * size
    faces(pile, v + p, np.array([(0, 1, 3), (1, 2, 3), (2, 0, 3)]), kind, wet, col, rng)


def faces(pile, P, T, kind, wet, col, rng):
    """Each face its own shade: broken things have edges."""
    Q = P[T].reshape(-1, 3)
    n = np.cross(Q[1::3] - Q[0::3], Q[2::3] - Q[0::3])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    away = np.einsum("ij,ij->i", n, Q.reshape(-1, 3, 3).mean(1) - P.mean(0)) < 0
    n[away] *= -1
    low = (Q[:, 1] - P[:, 1].min()) / max(np.ptp(P[:, 1]), 1e-6)
    pile.add(Q, np.repeat(n, 3, 0), Q[:, [0, 2]] + Q[:, 1:2] + rng.uniform(0, 5), kind, wet, col, 0.45 + 0.55 * low, np.arange(len(Q)))


def lath(pile, rng, land, x, z, long, wet, yaw=None):
    """A split lath, snapped: grey outside, its ends pulled out into splinters."""
    yaw = rng.uniform(0, 3.14) if yaw is None else yaw
    way, side = np.array((math.cos(yaw), math.sin(yaw))), np.array((-math.sin(yaw), math.cos(yaw)))
    wide, thick = 0.0125 * rng.uniform(0.8, 1.15), 0.0058 * rng.uniform(0.8, 1.2)
    line = np.array([way * long * t for t in (-0.5, -0.17, 0.17, 0.5)])
    a, b, y = land.rest(x, z, line, 0.45)
    slope = float(np.array((a, b)) @ way)
    a, b = way * slope
    body = [(-0.5 + 0.05 * rng.random() + e, w) for e, w in ((0.0, -1.0),)]
    stations = [-0.5 + rng.uniform(0.02, 0.1), -0.15, 0.2, 0.5 - rng.uniform(0.02, 0.1)]
    P = []
    bow = rng.normal(0, 0.012, 4) * long
    for t, w in zip(stations, bow):
        for s, h in ((-1, 0), (1, 0), (1, 1), (-1, 1)):
            q = way * long * t + side * (wide * s + w)
            P.append((x + q[0], y + 0.001 + q @ (a, b) + thick * h, z + q[1]))
    for e, t in ((-0.5, stations[0]), (0.5, stations[-1])):       # two splinters to an end
        for s in (-0.6, 0.55):
            q = way * long * (e * rng.uniform(0.94, 1.08)) + side * wide * s
            P.append((x + q[0], y + 0.001 + q @ (a, b) + thick * rng.uniform(0.2, 0.9), z + q[1]))
    P = np.array(P)
    T = []
    for k in range(3):
        for i in range(4):
            j = (i + 1) % 4
            T += [(k * 4 + i, k * 4 + j, k * 4 + 4 + j), (k * 4 + i, k * 4 + 4 + j, k * 4 + 4 + i)]
    for end, tips in ((0, (16, 17)), (12, (18, 19))):
        T += [(end, end + 3, tips[0]), (end + 1, end + 2, tips[1]), (end + 3, end + 2, tips[0]), (end + 2, tips[1], tips[0]), (end, end + 1, tips[1])]
    Q = P[np.array(T)].reshape(-1, 3)
    n = np.cross(Q[1::3] - Q[0::3], Q[2::3] - Q[0::3])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    mid = np.stack([np.interp((Q.reshape(-1, 3, 3).mean(1)[:, [0, 2]] - (x, z)) @ way, [-long, long], [-long, long])], 1) * np.array([[way[0], 0, way[1]]]) + (x, 0, z)
    mid[:, 1] = P[:16, 1].mean() + (mid[:, [0, 2]] - (x, z)) @ (a, b)
    out = np.einsum("ij,ij->i", n, Q.reshape(-1, 3, 3).mean(1) - mid) < 0
    n[out] *= -1
    uv = np.stack([(Q[:, [0, 2]] - (x, z)) @ way, (Q[:, [0, 2]] - (x, z)) @ side + Q[:, 1]], 1) + rng.uniform(0, 9)
    ends = np.repeat(np.arange(len(T)) >= 24, 3)
    col = np.where(ends[:, None], (0.2, 0.158, 0.108), np.array((0.105, 0.09, 0.07)) * rng.uniform(0.7, 1.3))
    pile.add(Q, np.repeat(n, 3, 0), uv, WOOD, wet, col, np.where(Q[:, 1] < y + (Q[:, [0, 2]] - (x, z)) @ (a, b) + thick * 0.4, 0.5, 1.0), np.arange(len(Q)))
    ring = np.array([way * long * 0.5 + side * wide, -way * long * 0.5 + side * wide, -way * long * 0.5 - side * wide, way * long * 0.5 - side * wide])
    land.cover(x, z, ring, a, b, y, thick)


def shard(pile, rng, land, x, z, size, wet):
    """Window glass, three millimetres: dark, with a green edge."""
    pts = outline(rng, size, int(rng.integers(3, 6)), 0)
    if rng.random() < 0.6:
        pts = pts * (1.0, rng.uniform(0.35, 0.8))
    n = len(pts)
    a, b, y = land.rest(x, z, pts, 0.35)
    a, b = a + rng.normal(0, 0.015), b + rng.normal(0, 0.015)
    y += 0.0008
    ring, off = np.arange(n), rng.uniform(0, 5, 2)
    P, nrm = lay(pts, 0.003, x, z, a, b, y)
    pile.add(P, nrm, pts + off, GLASS, wet, (0.02, 0.027, 0.024), 1.0, [(0, i, i + 1) for i in range(1, n - 1)])
    out = pts / np.maximum(np.linalg.norm(pts, axis=1), 1e-6)[:, None]
    B, _ = lay(pts, 0.0, x, z, a, b, y)
    turn = np.roll(ring, -1)
    pile.add(np.concatenate([P, B]), np.concatenate([np.stack([out[:, 0], 0.4 + 0 * out[:, 0], out[:, 1]], 1)] * 2), np.concatenate([pts, pts]) + off, RIM, wet, (0.13, 0.2, 0.165), 1.0, np.concatenate([np.stack([ring, turn, turn + n], 1), np.stack([ring, turn + n, ring + n], 1)]))


SIZES = {0: (0.148, 0.21), 1: (0.21, 0.297), 2: (0.148, 0.21), 3: (0.21, 0.297), 4: (0.21, 0.297), 5: (0.21, 0.297), 6: (0.225, 0.31), 7: (0.21, 0.297)}


def paper(pile, rng, land, x, z, wet, which=None):
    """A sheet on the floor. Wet, it has taken the shape of the tiles; dry, its corners have come up."""
    which = int(rng.choice([0, 0, 1, 2, 2, 3, 4, 5, 6, 7, 7])) if which is None else which
    w, h = SIZES[which]
    if rng.random() < 0.18:         # torn across
        cut = rng.uniform(0.4, 0.75)
    else:
        cut = 1.0
    nx, nz = 4, 6
    yaw = rng.uniform(0, 6.283)
    c, s = math.cos(yaw), math.sin(yaw)
    u, v = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, cut, nz), indexing="ij")
    px, pz = (u - 0.5) * w, (v - cut * 0.5) * h
    X, Z = x + px * c - pz * s, z + px * s + pz * c
    under = land.at(X, Z)
    flat = np.maximum(under, np.median(under)) if wet < 0.5 else under
    for _ in range(1 if wet > 0.5 else 3):         # paper spans what it cannot follow
        q = np.pad(flat, 1, mode="edge")
        flat = np.maximum(flat, (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) / 4)
    lift = (1 - min(1, wet * 1.3))
    curl = np.zeros(u.shape)
    for ku, kv in ((0, 0), (1, 0), (0, 1), (1, 1)):
        if rng.random() < 0.6:
            d = np.clip(1 - np.hypot((u - ku) * w, (v / cut - kv) * h * cut) / rng.uniform(0.07, 0.15), 0, 1)
            curl = np.maximum(curl, d ** 1.7 * rng.uniform(0.01, 0.055))
    fold = 0.007 * np.abs(np.sin(u * 3.1 + rng.uniform(0, 3)) * np.cos(v * 4 + rng.uniform(0, 3)))
    Y = flat + 0.0014 + curl * (0.12 + 0.88 * lift) + fold * (0.15 + lift)
    Y += np.where((px / w) ** 2 > 0.2, 0.0004, 0)
    P = np.stack([X, Y, Z], 2)
    du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1)
    N = np.cross(dv, du)
    N[N[..., 1] < 0] *= -1
    face = which if rng.random() < 0.72 else 7          # some lie on their face
    uv = np.stack([(face % 4 + np.clip(u, 0.004, 0.996)) / 4, (face // 4 + np.clip(v, 0.004, 0.996)) / 2], 2)
    idx = np.arange(nx * nz).reshape(nx, nz)
    T = np.concatenate([np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:]], -1).reshape(-1, 3), np.stack([idx[:-1, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 3)])
    pile.add(P.reshape(-1, 3), N.reshape(-1, 3), uv.reshape(-1, 2), PAPER, wet, np.full(3, rng.uniform(0.7, 1.0)), 1.0, T)
    i, j = land.cell(X, Z)
    land.h[i, j] = np.maximum(land.h[i, j], Y)


def ball(pile, rng, land, x, z, size, wet):
    """A sheet somebody crumpled."""
    g = (1 + 5 ** 0.5) / 2
    v = [np.array(q, float) for q in ((-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1))]
    v = [q / np.linalg.norm(q) for q in v]
    t = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    mids, nt = {}, []

    def mid(a, b):
        k = (min(a, b), max(a, b))
        if k not in mids:
            q = v[a] + v[b]
            v.append(q / np.linalg.norm(q))
            mids[k] = len(v) - 1
        return mids[k]
    for a, b, c in t:
        ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
        nt += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
    p = np.array(v) * np.where(np.arange(len(v)) < 12, rng.uniform(0.75, 1.15, len(v)), rng.uniform(0.6, 1.02, len(v)))[:, None] * size * np.array((1.0, 0.72 - 0.25 * wet, rng.uniform(0.7, 1.0)))
    p = p @ basis(np.array((0.0, 1.0, 0.0)), rng.uniform(0, 6.3)).T
    y = float(land.at(x, z))
    p[:, 1] += y - p[:, 1].min() - 0.003
    p[:, 0] += x
    p[:, 2] += z
    T = np.array(nt)
    Q = p[T].reshape(-1, 3)
    n = np.cross(Q[1::3] - Q[0::3], Q[2::3] - Q[0::3])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    away = np.einsum("ij,ij->i", n, Q.reshape(-1, 3, 3).mean(1) - p.mean(0)) < 0
    n[away] *= -1
    N = np.repeat(n, 3, 0)
    face = int(rng.choice([0, 2, 3, 7, 7]))
    uv = np.stack([(face % 4 + 0.5 + (Q[:, 0] - x) * 2.0) / 4, (face // 4 + 0.5 + (Q[:, 2] - z + Q[:, 1] - y) * 1.6) / 2], 1)
    low = np.clip((Q[:, 1] - y) / size, 0, 1)
    pile.add(Q, N, uv, PAPER, wet, np.full(3, 0.85), 0.35 + 0.65 * low, np.arange(len(Q)))
    ring = np.stack([np.cos(np.arange(8) * 0.785), np.sin(np.arange(8) * 0.785)], 1) * size * 0.7
    land.cover(x, z, ring, 0, 0, y, size)


def dust(pile, rng, land, x, z, rx, rz, yaw, col, wet):
    """Plaster trodden to powder: thick in the middle, grains further out. Follows the floor."""
    k, rings = 18, (0.0, 0.33, 0.66, 1.0)
    c, s = math.cos(yaw), math.sin(yaw)
    edge = 1 + 0.2 * np.sin(np.arange(k) * 2 * np.pi / k * 2 + rng.uniform(0, 6)) + rng.normal(0, 0.09, k)
    P, uv, t = [], [], []
    for r in rings:
        for i in range(1 if r == 0 else k):
            a = i * 2 * np.pi / k
            u, v = math.cos(a) * rx * r * edge[i], math.sin(a) * rz * r * edge[i]
            px, pz = x + u * c - v * s, z + u * s + v * c
            P.append((px, float(land.at(px, pz, True)) + 0.0022, pz))
            uv.append((u, v))
            t.append(r)
    T = [(0, 1 + i, 1 + (i + 1) % k) for i in range(k)]
    for r in range(2):
        for i in range(k):
            a, b = 1 + r * k + i, 1 + r * k + (i + 1) % k
            T += [(a, a + k, b + k), (a, b + k, b)]
    P = np.array(P)
    x0, z0 = land.x0 + 0.03, land.z0 + 0.03
    P[:, 0], P[:, 2] = np.clip(P[:, 0], x0, x0 + land.n * CELL - 0.06), np.clip(P[:, 2], z0, z0 + land.m * CELL - 0.06)
    pile.add(P, (0, 1, 0), np.array(uv) + rng.uniform(0, 9, 2), DUST, t, np.array(col) * (1 - 0.4 * wet), 1.0, T)


# ---------------------------------------------------------------- a room

def build(name):
    import fallen_great
    room = ROOMS[name]
    rng = np.random.default_rng(room["seed"] * 101)
    land = Land(room)
    x0, z0, x1, z1, _ = room["floor"]
    big, small, film, shade, glass = Pile(), Pile(), Pile(), Pile(), Pile()
    solid, busy = [], []
    only_small = room.get("small", False)          # on stairs nothing bigger stays lying
    if only_small:
        big = small

    def trodden(x, z):
        return max(math.exp(-(along(p, x, z) / wide) ** 4) for p, wide in room["ways"])

    def wet_at(x, z):
        w = room["damp"] * 0.5
        for cx, cz, rx, rz in room["water"]:
            w = max(w, 1.0 - max(0.0, (math.hypot((x - cx) / rx, (z - cz) / rz) - 0.9) / 0.55))
        return float(np.clip(w + rng.normal(0, 0.08), 0, 1))

    def in_water(x, z):
        return any(math.hypot((x - cx) / rx, (z - cz) / rz) < 0.86 for cx, cz, rx, rz in room["water"])

    def fall(cause, size, tries=14):
        """Where a piece of that size ended up: under its hole, and if that is on somebody's way, pushed off it."""
        cx, cz, _much, flew = cause[:4]
        for _ in range(tries):
            x, z = cx + rng.normal(0, flew), cz + rng.normal(0, flew)
            for _ in range(5):                    # each passing foot moves it a little further
                t = trodden(x, z)
                if t < 0.25 or rng.random() > t * min(1.0, size / 0.05):
                    break
                step = min(((along(p, x, z), p) for p, _w in room["ways"]), key=lambda q: q[0])[1]
                e = 0.02
                gx, gz = along(step, x + e, z) - along(step, x - e, z), along(step, x, z + e) - along(step, x, z - e)
                g = math.hypot(gx, gz) or 1.0
                x, z = x + gx / g * rng.uniform(0.12, 0.35) + rng.normal(0, 0.05), z + gz / g * rng.uniform(0.12, 0.35) + rng.normal(0, 0.05)
            r = size * 0.5 + 0.02
            if not (x0 + r < x < x1 - r and z0 + r < z < z1 - r):
                x, z = min(max(x, x0 + r + 0.03 * rng.random()), x1 - r - 0.03 * rng.random()), min(max(z, z0 + r + 0.03 * rng.random()), z1 - r - 0.03 * rng.random())
            if trodden(x, z) > 0.55 and size > 0.05:
                continue
            if any(math.hypot(x - kx, z - kz) < kr + size * 0.45 for kx, kz, kr in KEEP):
                continue
            if size > 0.05 and any(math.hypot(x - kx, z - kz) < kr for kx, kz, kr in busy):
                continue
            return x, z
        return None

    causes = list(room["causes"])
    # The powder first, and in the way of feet it has been drawn out along the way.
    for c in causes:
        x, z = c[0], c[1]
        if not in_water(x, z) and not only_small:
            dust(film, rng, land, x, z, 0.3 + 0.22 * c[2], 0.24 + 0.18 * c[2], rng.uniform(0, 3), (0.215, 0.198, 0.158), wet_at(x, z))
            way, d = min(((p, along(p, x, z)) for p, _w in room["ways"]), key=lambda q: q[1])
            if d < 1.3:
                (ax, az), (bx, bz) = min(zip(way, way[1:]), key=lambda q: along(q, x, z))
                t = np.clip(((x - ax) * (bx - ax) + (z - az) * (bz - az)) / max((bx - ax) ** 2 + (bz - az) ** 2, 1e-9), 0.05, 0.95)
                px, pz = ax + t * (bx - ax), az + t * (bz - az)
                if not in_water(px, pz):
                    dust(film, rng, land, px, pz, 0.55 + 0.3 * c[2], 0.34, math.atan2(bz - az, bx - ax), (0.165, 0.152, 0.122), wet_at(px, pz))
    # The great pieces, each by hand; they bring small stuff of their own.
    fallen_great.place(dict(name=name, room=room, rng=rng, land=land, big=big, film=film, shade=shade, glass=glass, solid=solid, busy=busy, causes=causes, wet=wet_at))
    total = sum(c[2] for c in causes)
    # Then what broke: by its number of pieces mostly crumbs, by its weight mostly plates.
    jobs = []
    for c in causes:
        much = c[2]
        flat = 0 if only_small else 1
        jobs += [("plate", c, float(np.clip(0.20 * math.exp(rng.normal(0, 0.45)), 0.10, 0.56))) for _ in range(int(round(6 * much * flat)))]
        jobs += [("chip", c, float(np.clip(0.055 * math.exp(rng.normal(0, 0.35)), 0.028, 0.095))) for _ in range(int(round(12 * much)))]
        jobs += [("lump", c, float(np.clip(0.017 * math.exp(rng.normal(0, 0.4)), 0.009, 0.04))) for _ in range(int(round(14 * much)))]
        jobs += [("brick", c, float(np.clip(0.034 * math.exp(rng.normal(0, 0.4)), 0.012, 0.06))) for _ in range(int(round((0 if c[5] else 5) * much)))]
        jobs += [("lath", c, float(np.clip(0.26 * math.exp(rng.normal(0, 0.5)), 0.08, 0.62)) * (0.5 if only_small else 1)) for _ in range(int(round((6 if c[5] else 0) * much)))]
    order = rng.permutation(len(jobs))
    for i in order:
        kind, c, size = jobs[i]
        got = fall(c, size)
        if got is None:
            continue
        x, z = got
        wet = wet_at(x, z)
        paint = LEAD[c[4]]
        if kind == "plate":
            plate(big, rng, land, x, z, size, float(np.clip(rng.normal(0.017, 0.004) + 0.022 * max(0.0, size - 0.12), 0.009, 0.034)), paint, wet, rng.random() < 0.62, 1 if size < 0.3 else 2, None, 1 if size < 0.18 else 2, film if size > 0.15 else None, shade=shade)
        elif kind == "chip":
            plate(small, rng, land, x, z, size, float(np.clip(rng.normal(0.008, 0.003), 0.003, 0.014)), paint, wet, rng.random() < 0.6, 0 if size < 0.06 else 1, None, 1)
        elif kind == "lump":
            lump(small, rng, np.array((x, float(land.at(x, z)), z)), size, CHALK if rng.random() < 0.55 else COAT, wet, np.array((0.29, 0.273, 0.226) if rng.random() < 0.55 else (0.19, 0.168, 0.135)) * rng.uniform(0.7, 1.1))
        elif kind == "brick":
            lump(big if size > 0.03 else small, rng, np.array((x, float(land.at(x, z)), z)), size, BRICK, wet, np.array((0.16, 0.076, 0.05)) * rng.uniform(0.7, 1.15), 0.7)
        else:
            lath(big, rng, land, x, z, size, wet)
    for cx, cz, count, spread in room["glass"]:
        for _ in range(count):
            x, z = cx + rng.normal(0, spread * 0.55), cz + rng.normal(0, spread * 0.55)
            if x0 + 0.06 < x < x1 - 0.06 and z0 + 0.06 < z < z1 - 0.06 and not in_water(x, z):
                size = float(np.clip(0.032 * math.exp(rng.normal(0, 0.75)), 0.008, 0.17))
                if trodden(x, z) > 0.4:
                    size *= 0.45
                shard(small, rng, land, x, z, size, wet_at(x, z))
    for cx, cz, count, spread in room["paper"]:
        for _ in range(count):
            for _ in range(8):
                x, z = cx + rng.normal(0, spread * 0.6), cz + rng.normal(0, spread * 0.6)
                if x0 + 0.19 < x < x1 - 0.19 and z0 + 0.19 < z < z1 - 0.19:
                    wet = wet_at(x, z)
                    if any(math.hypot(x - kx, z - kz) < kr + 0.16 for kx, kz, kr in KEEP):
                        continue
                    if trodden(x, z) > 0.5:
                        wet = max(wet, 0.75)              # trodden flat
                    if rng.random() < 0.13 and trodden(x, z) < 0.4:
                        ball(big, rng, land, x, z, rng.uniform(0.032, 0.06), wet)
                    else:
                        paper(big, rng, land, x, z, wet)
                    break
    # And over and between everything the crumbs, thinner the further from any hole.
    area = (x1 - x0) * (z1 - z0)
    for i in range(int(area * 9) + int(26 * total)):
        if i % 3:
            c = causes[rng.choice(len(causes), p=[q[2] / total for q in causes])]
            x, z = c[0] + rng.normal(0, c[3] * 1.5), c[1] + rng.normal(0, c[3] * 1.5)
        else:
            x, z = rng.uniform(x0, x1), rng.uniform(z0, z1)
        if not (x0 + 0.02 < x < x1 - 0.02 and z0 + 0.02 < z < z1 - 0.02) or in_water(x, z) or rng.random() < 0.6 * trodden(x, z):
            continue
        size = float(np.clip(0.0058 * math.exp(rng.normal(0, 0.5)), 0.0024, 0.015)) * (1 - 0.4 * trodden(x, z))
        luck = rng.random()
        kind, col = (CHALK, (0.29, 0.273, 0.226)) if luck < 0.5 else ((COAT, (0.18, 0.16, 0.128)) if luck < 0.9 else (BRICK, (0.15, 0.072, 0.048)))
        crumb(small, rng, np.array((x, float(land.at(x, z)), z)), size, kind, wet_at(x, z), np.array(col) * rng.uniform(0.6, 1.1))
    axis, cuts = room["cuts"]
    parts = []
    for called, pile in (("big", None if only_small else big), ("small", small), ("film", film), ("shade", shade), ("glass", glass)):
        groups = {}
        for part in pile.parts if pile else ():
            groups.setdefault(0 if called in ("shade", "glass") else int(np.searchsorted(cuts, part[0][:, 0 if axis == 0 else 2].mean())), []).append(part)
        for k in sorted(groups):
            parts.append(("%s_%d" % (called, k), join(groups[k])))
    for i, (kind, P) in enumerate(solid):
        n = len(P)
        parts.append(("solid_%s_%d" % (kind, i), [P, np.tile((0.0, 1.0, 0.0), (n, 1)), np.zeros((n, 2)), np.zeros((n, 2)), np.zeros((n, 4)), np.array([(0, k, k + 1) for k in range(1, n - 1)])]))
    write(name, parts)


def join(parts):
    out, k = [[], [], [], [], [], []], 0
    for part in parts:
        for i in range(5):
            out[i].append(part[i])
        out[5].append(part[5] + k)
        k += len(part[0])
    return [np.concatenate(q) for q in out]


# ---------------------------------------------------------------- the pieces that can be kicked: about their own foot

class Flat:
    """A level floor for them to be made on."""
    def rest(self, x, z, pts, stiff=0):
        return 0.0, 0.0, 0.0

    def cover(self, *_):
        pass

    def at(self, x, z, floor=False):
        return np.zeros(np.shape(x)) if np.ndim(x) else 0.0


def loose():
    out = []
    for called, size, thick, paint, up, seed in (("lump", 0.15, 0.036, "sage", True, 4), ("shard", 0.24, 0.015, "ceiling", True, 9), ("slab_a", 0.38, 0.019, "ceiling", True, 21), ("slab_b", 0.33, 0.021, "sage", False, 33), ("slab_c", 0.29, 0.016, "sage", True, 40)):
        rng = np.random.default_rng(seed)
        pile = Pile()
        plate(pile, rng, Flat(), 0.0, 0.0, size, thick, LEAD[paint], 0.15, up, 3, 6, 2)
        out.append((called, join(pile.parts)))
    rng = np.random.default_rng(77)
    pile = Pile()                       # half a brick: broken across, mortar on one side
    w, h, d = 0.118, 0.065, 0.115
    P = np.array([(x * w / 2, y * h, z * d / 2) for x in (-1, 1) for y in (0, 1) for z in (-1, 1)], float)
    P[[4, 5, 6, 7], 0] += rng.uniform(-0.022, 0.016, 4)
    P += rng.normal(0, 0.0014, P.shape)
    faces(pile, P, np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]), BRICK, 0.15, (0.16, 0.076, 0.05), rng)
    for _ in range(14):
        a = rng.uniform(-1, 1, 2)
        lump(pile, rng, np.array((a[0] * w * 0.42, h - 0.002, a[1] * d * 0.42)), rng.uniform(0.006, 0.016), CHALK, 0.1, (0.24, 0.225, 0.185), 0.4)
    out.append(("brick", join(pile.parts)))
    rng = np.random.default_rng(5)
    pile = Pile()
    lath(pile, rng, Flat(), 0.0, 0.0, 0.52, 0.1, 0.0)
    out.append(("lath", join(pile.parts)))
    write("loose", out)


def write(name, parts):
    js = {"asset": {"version": "2.0", "generator": "fallen.py"}, "scene": 0, "scenes": [{"nodes": list(range(len(parts)))}], "nodes": [], "meshes": [], "materials": [{"name": "fallen", "doubleSided": True}], "accessors": [], "bufferViews": [], "buffers": []}
    blob = bytearray()

    def put(a, ctype, kind, target, norm=False):
        js["bufferViews"].append({"buffer": 0, "byteOffset": len(blob), "byteLength": a.nbytes, "target": target})
        acc = {"bufferView": len(js["bufferViews"]) - 1, "componentType": ctype, "count": len(a), "type": kind}
        if norm:
            acc["normalized"] = True
        if kind == "VEC3":
            acc["min"], acc["max"] = [float(x) for x in a.min(0)], [float(x) for x in a.max(0)]
        js["accessors"].append(acc)
        blob.extend(a.tobytes())
        return len(js["accessors"]) - 1
    for i, (called, (P, N, uv, uv2, C, T)) in enumerate(parts):
        assert np.isfinite(P).all() and np.isfinite(N).all(), called
        at = {"POSITION": put(P.astype(np.float32), 5126, "VEC3", 34962), "NORMAL": put(N.astype(np.float32), 5126, "VEC3", 34962), "TEXCOORD_0": put(uv.astype(np.float32), 5126, "VEC2", 34962),
              "TEXCOORD_1": put(uv2.astype(np.float32), 5126, "VEC2", 34962), "COLOR_0": put(np.clip(C * 255 + 0.5, 0, 255).astype(np.uint8), 5121, "VEC4", 34962, True)}
        js["meshes"].append({"name": called, "primitives": [{"attributes": at, "indices": put(T.astype(np.uint32).ravel(), 5125, "SCALAR", 34963), "material": 0}]})
        js["nodes"].append({"name": called, "mesh": i})
    js["buffers"] = [{"byteLength": len(blob)}]
    head = json.dumps(js, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name + ".glb"), "wb") as fh:
        fh.write(struct.pack("<III", 0x46546C67, 2, 28 + len(head) + len(blob)) + struct.pack("<II", len(head), 0x4E4F534A) + head + struct.pack("<II", len(blob), 0x004E4942) + bytes(blob))
    print("%-9s %6d triangles, %.1f MB  %s" % (name, sum(len(p[1][5]) for p in parts), len(blob) / 1e6, ", ".join("%s %d" % (c, len(m[5])) for c, m in parts)), flush=True)


if __name__ == "__main__":
    import fallen                 # as the module that fallen_great.py builds with
    for each in sys.argv[1:] or list(ROOMS) + ["loose"]:
        fallen.loose() if each == "loose" else fallen.build(each)
