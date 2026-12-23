"""What wind, feet and falling walls have left along the foot of every wall: dirt, leaves, flakes of paint, grit.

    python tools/models/drifts.py [lobby corridor ...]

One mesh to a room, at most 6,000 triangles, written to assets/models/own/drift/<room>.glb and shown by
src/world/corner_drift.gd with one material (drift.gdshader). It lies thick in the corners, in the lee of
pillars and under every place where the plaster has come down, and thins out along the walls between them.

UV says what a triangle is: leaf 0..1 (its place in leaves_diff.png), dirt 2 + how far out it lies, solid 4.
Colour: rgb half its colour (or tone, for a leaf), a = how much light gets down to it.
"""
import json
import math
import os
import struct
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OWN = os.path.join(ROOT, "assets", "models", "own")
MOST = 5900
UP = 3.2
PILLARS = (1.6, 6.0, 10.0, 14.15)


def ring(x0, z0, x1, z1, north=(), south=(), west=(), east=()):
    """The four walls of a room, each walked with the room on its left hand: (from, to, openings along it)."""
    return [((x0, z0), (x1, z0), north), ((x1, z0), (x1, z1), east), ((x1, z1), (x0, z1), south), ((x0, z1), (x0, z0), west)]


def pillared(x0, z0, x1, z1, north, south, east):
    """The corridor's: round every pillar too."""
    a, b = [(x0, z0)], [(x1, z1)]
    for x in PILLARS:
        a += [(x - 0.16, z0), (x - 0.16, z0 + 0.16), (x + 0.16, z0 + 0.16), (x + 0.16, z0)]
    for x in PILLARS[::-1]:
        b += [(x + 0.16, z1), (x + 0.16, z1 - 0.16), (x - 0.16, z1 - 0.16), (x - 0.16, z1)]
    a.append((x1, z0))
    b.append((x0, z1))
    return [(p, q, north) for p, q in zip(a, a[1:])] + [((x1, z0), (x1, z1), east)] + [(p, q, south) for p, q in zip(b, b[1:])] + [((x0, z1), (x0, z0), ())]


# floor: its height and the model that covers it. leaf, flake, grit: how much of each. falls: where plaster came down (x, z, how much).
ROOMS = {
    "lobby": dict(y=0.0, floor="lobby/floor", leaf=1.0, flake=0.7, grit=0.8, wet=0.4, paint=(0.23, 0.23, 0.19), walls=ring(0.1, 8.1, 8.9, 13.9, north=((3.34, 4.76),), south=((3.79, 5.21),)),
                  falls=((8.9, 10.55, 1.0), (8.9, 12.3, 0.9), (8.9, 9.35, 0.5), (8.9, 11.8, 0.4), (0.1, 12.95, 0.6), (0.1, 9.3, 0.4), (5.72, 8.1, 0.7), (2.1, 8.1, 0.7), (8.35, 8.1, 0.5), (6.4, 13.9, 0.5))),
    "corridor": dict(y=0.0, floor="corridor/floor", leaf=0.75, flake=0.6, grit=0.7, wet=0.6, paint=(0.2, 0.2, 0.16),
                     walls=pillared(0.1, 4.7, 15.9, 7.9, ((3.5, 4.6), (6.6, 7.7), (8.5, 9.6), (12.5, 13.6)), ((3.5, 4.6), (6.6, 7.7), (11.0, 12.1)), ((5.6, 7.0),)),
                     falls=((2.36, 4.7, 0.6), (3.2, 4.7, 0.9), (11.2, 4.7, 0.6), (2.36, 7.9, 0.7), (8.75, 7.9, 0.8), (13.0, 7.9, 0.6), (5.95, 4.9, 0.8), (9.9, 4.9, 0.7), (9.9, 7.7, 0.7))),
    "exam": dict(y=0.0, floor="exam/floor", leaf=0.8, flake=0.8, grit=0.8, wet=0.4, paint=(0.21, 0.21, 0.17), walls=ring(0.1, -0.8, 5.9, 4.5, south=((3.5, 4.6),)), falls=((0.1, -0.2, 1.0), (1.6, -0.8, 0.7), (3.6, -0.8, 0.5))),
    "kitchen": dict(y=0.0, floor="kitchen/floor", leaf=0.6, flake=0.8, grit=0.7, wet=0.7, paint=(0.22, 0.22, 0.18),
                    walls=ring(9.1, 8.1, 13.3, 13.9, north=((11.0, 12.1),), east=((12.3, 13.4),)) + ring(13.5, 8.1, 15.9, 13.9, west=((12.3, 13.4),)), falls=((9.1, 13.6, 0.7), (13.1, 8.1, 0.5))),
    "store": dict(y=0.0, floor="", leaf=0.45, flake=1.0, grit=1.0, wet=0.4, paint=(0.13, 0.125, 0.095), walls=ring(11.77, -0.78, 15.88, 4.48, south=((12.5, 13.6),)),
                  falls=((11.77, 1.45, 0.9), (11.77, 3.4, 0.8), (11.77, -0.2, 0.7), (15.88, 1.3, 0.8), (15.88, -0.2, 0.6), (15.4, -0.78, 0.8), (13.3, -0.78, 0.6), (15.0, 4.48, 0.6))),
    "stairs": dict(y=0.0, floor="upper/tiles", leaf=0.7, flake=0.8, grit=0.8, wet=0.6, paint=(0.2, 0.2, 0.16),
                   walls=[((8.1, 0.25), (6.1, 0.25), ()), ((6.1, 0.25), (6.1, -0.8), ()), ((6.1, -0.8), (9.9, -0.8), ()), ((9.9, -0.8), (9.9, 4.5), ()), ((9.9, 4.5), (8.1, 4.5), ((8.5, 9.6),)), ((8.1, 4.5), (8.1, 0.25), ())],
                   falls=((9.9, 3.1, 0.7), (7.2, -0.8, 0.8), (8.1, 1.4, 0.6))),
    "upper": dict(y=UP, floor="upper/floor", leaf=0.9, flake=0.8, grit=0.9, wet=0.5, paint=(0.2, 0.2, 0.16),
                  walls=[((0.1, 7.95), (0.1, 4.7), ()), ((0.1, 4.7), (6.1, 4.7), ((2.4, 3.6),)), ((6.1, -0.8), (9.9, -0.8), ()), ((9.9, -0.8), (9.9, 4.7), ()), ((10.1, 4.7), (10.1, 7.9), ((6.2, 7.3),)), ((10.1, 7.9), (9.0, 7.9), ())],
                  falls=((4.75, 4.7, 0.9), (5.6, 4.7, 0.5), (0.1, 6.55, 1.0), (9.9, 1.6, 0.7), (6.8, -0.8, 0.6), (10.1, 5.35, 0.8), (9.6, 7.9, 0.5))),
    "ward": dict(y=UP, floor="ward/floor", leaf=0.65, flake=1.0, grit=0.9, wet=0.3, paint=(0.17, 0.185, 0.15), walls=ring(0.11, -0.79, 5.89, 4.49, south=((2.4, 3.6),)),
                 falls=((0.11, 3.0, 1.0), (0.11, 1.35, 0.7), (4.7, -0.79, 0.9), (0.75, -0.79, 0.4), (5.89, 2.25, 0.7), (4.58, 4.49, 0.7))),
    # The flat was shut: fifty years of dust and what the ceiling shed, hardly a leaf.
    "flat_hall": dict(y=UP, floor="", leaf=0.06, flake=0.7, grit=0.5, wet=0.0, paint=(0.24, 0.2, 0.14), walls=ring(10.3, 4.7, 15.9, 7.9, north=((11.5, 12.6),), south=((11.0, 12.1),), west=((6.2, 7.3),)), falls=()),
    "flat_bed": dict(y=UP, floor="", leaf=0.1, flake=0.7, grit=0.5, wet=0.0, paint=(0.24, 0.2, 0.14), walls=ring(10.1, -0.8, 15.9, 4.5, south=((11.5, 12.6),)), falls=()),
    "flat_living": dict(y=UP, floor="", leaf=0.1, flake=0.6, grit=0.5, wet=0.0, paint=(0.24, 0.2, 0.14), walls=ring(9.1, 8.1, 15.9, 13.9, north=((11.0, 12.1),)), falls=()),
}
CASING = 0.13            # how far a door's casing stands out to each side


# ---------------------------------------------------------------- the floor under it

def triangles(path):
    """All triangles of a model of ours: they lie where they stand in the building."""
    raw = open(os.path.join(OWN, path + ".glb"), "rb").read()
    n = struct.unpack("<I", raw[12:16])[0]
    js, blob = json.loads(raw[20:20 + n]), raw[28 + n:]

    def read(i):
        a, v = js["accessors"][i], js["bufferViews"][js["accessors"][i]["bufferView"]]
        kind = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[a["componentType"]]
        wide = {"VEC3": 3, "SCALAR": 1}[a["type"]]
        return np.frombuffer(blob, kind, a["count"] * wide, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, wide)
    out = []
    for m in js["meshes"]:
        for p in m["primitives"]:
            v = read(p["attributes"]["POSITION"])
            out.append(v[read(p["indices"]).ravel().astype(int)].reshape(-1, 3, 3))
    return np.concatenate(out)


class Ground:
    def __init__(self, room):
        self.y = room["y"]
        self.sure = room["floor"] == "" or self.y < 1.0         # there is a flat floor under the model
        if room["floor"]:
            t = triangles(room["floor"])
            n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            flat = np.abs(n[:, 1]) > 0.8 * np.linalg.norm(n, axis=1)
            t = t[flat & (np.abs(t[:, :, 1].mean(1) - self.y) < 0.07)]
            self.t, self.lo, self.hi = t, t[:, :, [0, 2]].min(1), t[:, :, [0, 2]].max(1)
        else:
            self.t = None

    def at(self, x, z):
        """Height of the floor there, or None where it has gone."""
        if self.t is None:
            return self.y
        k = np.flatnonzero((self.lo[:, 0] <= x) & (self.hi[:, 0] >= x) & (self.lo[:, 1] <= z) & (self.hi[:, 1] >= z))
        best = None
        for a, b, c in self.t[k]:
            d = (b[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (b[2] - a[2])
            if abs(d) < 1e-9:
                continue
            u = ((x - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (z - a[2])) / d
            v = ((b[0] - a[0]) * (z - a[2]) - (x - a[0]) * (b[2] - a[2])) / d
            if u >= -1e-6 and v >= -1e-6 and u + v <= 1 + 1e-6:
                y = a[1] + u * (b[1] - a[1]) + v * (c[1] - a[1])
                best = y if best is None else max(best, y)
        return best if best is not None else (self.y if self.sure else None)


# ---------------------------------------------------------------- the pieces

class Heap:
    def __init__(self):
        self.P, self.N, self.UV, self.C, self.T, self.n, self.tris = [], [], [], [], [], 0, 0

    def add(self, P, N, uv, col, shade, T):
        P = np.asarray(P, float)
        m = len(P)
        self.P.append(P)
        self.N.append(np.broadcast_to(np.asarray(N, float), (m, 3)))
        self.UV.append(np.broadcast_to(np.asarray(uv, float), (m, 2)))
        c = np.empty((m, 4))
        c[:, :3], c[:, 3] = np.asarray(col, float) * 0.5, shade
        self.C.append(c)
        self.T.append(np.asarray(T, int).reshape(-1, 3) + self.n)
        self.n += m
        self.tris += len(self.T[-1])


ROWS, WIDTHS = np.array([0.0, 0.2, 0.62, 1.0]), np.array([0.0, 1.0, 0.92, 0.0])


def leaf(rng):
    """One dead leaf in its own space: stalk at z 0, folded along its midrib and curled (after hero_litter.gdshader)."""
    curl, fold, odd = rng.normal(0.0, 0.75), abs(rng.normal(0.25, 0.3)), rng.uniform(-1, 1)
    pts, uv = [], []
    for z, w in zip(ROWS, WIDTHS):
        for x in ((0.0,) if w == 0 else (-0.5 * w, 0.0, 0.5 * w)):
            side = -1 if x < 0 else 1
            lift = fold * (1 + 0.25 * side * odd) + abs(x) * (0.7 + z) * fold * 1.6
            u, y = side * abs(x) * math.cos(lift), abs(x) * math.sin(lift) + math.sin(z * 10 + odd * 20 + side) * abs(x) * 0.09
            k = curl if abs(curl) > 0.05 else 0.05
            th = (z - 0.45) * k * (0.75 + 0.5 * z)
            pts.append((u + math.sin(th) * odd * 0.12, 1 / k - math.cos(th) * (1 / k - y), math.sin(th) * (1 / k - y)))
            uv.append((0.5 + x, 1 - z))
    T = [(0, 2, 1), (0, 3, 2), (1, 2, 5), (1, 5, 4), (2, 3, 6), (2, 6, 5), (4, 5, 7), (5, 6, 7)]
    return np.array(pts), np.array(uv), np.array(T)


def basis(up, yaw):
    up = up / np.linalg.norm(up)
    ahead = np.array((math.sin(yaw), 0.0, math.cos(yaw)))
    side = np.cross(up, ahead)
    side /= np.linalg.norm(side)
    return np.stack([side, up, np.cross(side, up)], 1)


def smooth_normals(P, T):
    n = np.zeros_like(P)
    f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    for c in range(3):
        np.add.at(n, T[:, c], f)
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    return n if n[:, 1].sum() >= 0 else -n


def flat_faces(heap, P, T, uv, col, shade):
    """Each face its own shade: broken things have edges."""
    Q = P[T].reshape(-1, 3)
    n = np.cross(Q[1::3] - Q[0::3], Q[2::3] - Q[0::3])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    mid = P.mean(0)
    turn = np.einsum("ij,ij->i", n, Q.reshape(-1, 3, 3).mean(1) - mid) < 0
    n[turn] *= -1
    heap.add(Q, np.repeat(n, 3, 0), uv, col, shade, np.arange(len(Q)))


# ---------------------------------------------------------------- a room

class Run:
    """One straight stretch of wall foot."""
    def __init__(self, a, b, holes):
        self.a, self.b = np.array(a, float), np.array(b, float)
        d = self.b - self.a
        self.long = float(np.hypot(*d))
        self.dir = d / self.long
        self.inn = np.array((-self.dir[1], self.dir[0]))         # into the room
        axis = 0 if abs(d[0]) > abs(d[1]) else 1
        self.holes = [tuple(sorted(((p - self.a[axis]) * np.sign(d[axis]) + e for p, e in ((lo, 0), (hi, 0))))) for lo, hi in holes if min(a[axis], b[axis]) - 1e-6 <= lo and hi <= max(a[axis], b[axis]) + 1e-6]

    def spot(self, s, d):
        p = self.a + self.dir * s + self.inn * d
        return float(p[0]), float(p[1])

    def open(self, s, wide=CASING):
        return any(lo - wide < s < hi + wide for lo, hi in self.holes)


def wave(rng, long, step):
    """Slow noise along a wall, about -1..1."""
    x = np.linspace(0, 1, max(3, int(long / step) + 2))
    y = rng.uniform(-1, 1, len(x))
    return lambda s: float(np.interp(s / max(long, 1e-6), x, y))


def build(name):
    room = ROOMS[name]
    rng = np.random.default_rng(sum(map(ord, name)) * 7)
    ground, heap = Ground(room), Heap()
    runs = [Run(*w) for w in room["walls"]]
    k = len(runs)
    for i, r in enumerate(runs):          # which of its ends run into another wall
        turn = lambda p, q: p.dir[0] * q.dir[1] - p.dir[1] * q.dir[0]
        before, after = runs[i - 1], runs[(i + 1) % k]
        r.start = 1.0 if np.hypot(*(before.b - r.a)) < 0.05 and turn(before, r) > 0.5 else 0.0
        r.end = 1.0 if np.hypot(*(after.a - r.b)) < 0.05 and turn(r, after) > 0.5 else 0.0
        if min(before.long, r.long) < 0.4:
            r.start *= 0.6
        if min(after.long, r.long) < 0.4:
            r.end *= 0.6
        r.slow, r.quick = wave(rng, r.long, 0.7), wave(rng, r.long, 0.16)
        r.falls = [(float(np.dot(np.array((x, z)) - r.a, r.dir)), much) for x, z, much in room["falls"] if abs(np.dot(np.array((x, z)) - r.a, r.inn)) < 0.12]

    def piled(r, s):
        """How much lies at the foot of the wall there: 1 is a full corner."""
        a = 0.2 + 0.16 * r.slow(s) + 0.10 * r.quick(s)
        a += 1.35 * (r.start * math.exp(-(s / 0.38) ** 1.2) + r.end * math.exp(-((r.long - s) / 0.38) ** 1.2))
        return max(0.05, a + sum(0.5 * much * math.exp(-((s - at) / 0.3) ** 2) for at, much in r.falls))

    # Dirt first: a wedge in the joint, dark at the wall, breaking up into specks further out.
    dark, dusty = np.array((0.020, 0.0165, 0.012)), np.array((0.075, 0.066, 0.05)) * (1 - 0.45 * room["wet"])
    step = 0.09 if sum(r.long for r in runs) < 30 else 0.115
    for r in runs:
        n = max(1, int(round(r.long / step)))
        at, last = [], None
        for i in range(n + 1):
            s = r.long * i / n
            a = piled(r, s)
            floor = [ground.at(*r.spot(min(max(s, 0.03), r.long - 0.03), d)) for d in (0.05, 0.12)]
            if r.open(s, 0.10) or None in floor:
                last = None
                continue
            y, high, wide = max(floor), 0.008 + 0.022 * min(a, 1.6), 0.07 + 0.2 * min(a, 1.6) + 0.03 * r.quick(s)
            P, N, uv, C = [], [], [], []
            for d, h, t, mix in ((0.006, 1.0, 0.0, 0.0), (0.045, 0.72, 0.12, 0.25), (0.045 + wide * 0.4, 0.24, 0.5, 0.8), (0.045 + wide, 0.0, 1.0, 1.0)):
                # At a corner the two wedges are mitred, or one would stick out of the other.
                x, z = r.spot(min(max(s, d * (r.start > 0)), r.long - d * (r.end > 0)), d)
                P.append((x, y + 0.0015 + high * h, z))
                N.append((r.inn[0] * 0.5 * (1 - t), 1.0, r.inn[1] * 0.5 * (1 - t)))
                uv.append((2.0 + t, s))
                C.append(dark * (1 - mix) + dusty * mix)
            base = heap.n
            N = np.array(N)
            heap.add(P, N / np.linalg.norm(N, axis=1)[:, None], uv, C, np.array((0.35, 0.6, 0.9, 1.0)), np.zeros((0, 3)))
            if last is not None:
                heap.T.append(np.array([q for j in range(3) for q in ((last + j, last + j + 1, base + j + 1), (last + j, base + j + 1, base + j))]))
                heap.tris += 6
            last = base

    # Everything that lies on it, each piece where it would have come to rest.
    spots, odds = [], []
    for i, r in enumerate(runs):
        for s in np.arange(0.02, r.long, 0.04):
            if not r.open(s, 0.03):
                spots.append((i, s))
                odds.append(piled(r, s) ** 1.9)
    odds = np.array(odds) / np.sum(odds)

    def somewhere(spread, by_falls=False):
        for _ in range(200):
            i, s = spots[rng.choice(len(spots), p=odds)]
            r = runs[i]
            if by_falls and room["falls"]:
                near = [(q, f) for q in runs for f in q.falls]
                r, (s, much) = near[rng.integers(len(near))]
                if rng.random() > much:
                    continue
                s = s + rng.normal(0, 0.2)
            s = s + rng.uniform(-0.03, 0.03)
            d = 0.035 + rng.exponential(spread * (0.5 + min(piled(r, min(max(s, 0), r.long)), 1.6)))
            if not (0.03 < s < r.long - 0.03) or r.open(s, 0.0) or d > 0.7:
                continue
            if (r.start and s < 0.03) or (r.end and s > r.long - 0.03):
                continue
            x, z = r.spot(s, d)
            y = ground.at(x, z)
            if y is not None:
                a = piled(r, s)
                return r, d, a, np.array((x, y + 0.002 + (0.008 + 0.022 * min(a, 1.6)) * max(0.0, 1 - d / (0.05 + 0.1 * a)) ** 1.5, z))
        return None

    room_left = MOST - heap.tris
    want = {"leaf": 330 * room["leaf"], "twig": 10 * room["leaf"], "flake": 230 * room["flake"], "chunk": 34 * room["grit"] * min(1.0, len(room["falls"]) / 4), "grit": 260 * room["grit"]}
    cost = {"leaf": 8, "twig": 12, "flake": 4.5, "chunk": 8, "grit": 4}
    share = min(1.0, room_left / sum(want[q] * cost[q] for q in want))
    paint = np.array(room["paint"])
    wetness = 1 - 0.35 * room["wet"]

    for _ in range(int(want["chunk"] * share)):          # lumps of plaster and corners of brick, where they came down
        got = somewhere(0.09, True)
        if got:
            r, d, a, p = got
            size = float(np.clip(0.017 * math.exp(rng.normal(0, 0.45)), 0.008, 0.042))
            v = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float) * rng.uniform(0.6, 1.15, (6, 1)) + rng.normal(0, 0.12, (6, 3))
            v = v @ basis(np.array((rng.normal(0, 0.4), 1.0, rng.normal(0, 0.4))), rng.uniform(0, 6.3)).T * size * np.array((1.0, 0.62, 1.0))
            T = np.array([(0, 2, 4), (4, 2, 1), (1, 2, 5), (5, 2, 0), (0, 4, 3), (4, 1, 3), (1, 5, 3), (5, 0, 3)])
            col = np.array((0.15, 0.07, 0.046)) if rng.random() < 0.28 else np.array((0.19, 0.173, 0.137)) * rng.uniform(0.6, 1.1)
            p[1] += size * 0.35
            flat_faces(heap, v + p, T, (4.0, rng.random()), col * wetness, 0.85)
    for _ in range(int(want["grit"] * share)):
        got = somewhere(0.13, rng.random() < 0.45)
        if got:
            r, d, a, p = got
            size = float(np.clip(0.0052 * math.exp(rng.normal(0, 0.5)), 0.0022, 0.016))
            an = rng.uniform(0, 6.3) + np.array((0, 2.1, 4.2)) + rng.normal(0, 0.3, 3)
            v = np.concatenate([np.stack([np.cos(an), np.full(3, -0.3), np.sin(an)], 1), [[rng.normal(0, 0.3), 1.0, rng.normal(0, 0.3)]]]) * size
            luck = rng.random()
            col = np.array((0.15, 0.07, 0.046)) if luck < 0.14 else (np.array((0.15, 0.137, 0.108)) if luck < 0.5 else np.array((0.075, 0.069, 0.058))) * rng.uniform(0.55, 1.1)
            flat_faces(heap, v + p, np.array([(0, 1, 3), (1, 2, 3), (2, 0, 3), (0, 1, 2)]), (4.0, rng.random()), col * wetness, 0.9)
    for _ in range(int(want["flake"] * share)):          # shells of paint, curled, some with the plaster side up
        got = somewhere(0.12, rng.random() < 0.4)
        if got:
            r, d, a, p = got
            n = int(rng.integers(4, 6))
            size = float(np.clip(0.017 * math.exp(rng.normal(0, 0.5)), 0.006, 0.052))
            an = np.sort(rng.uniform(0, 6.283, n)) + rng.uniform(0, 6.28)
            rad = rng.uniform(0.55, 1.15, n)
            v = np.stack([np.cos(an) * rad, rng.uniform(0.05, 0.42, n), np.sin(an) * rad * rng.uniform(0.6, 1.0)], 1)
            v = np.concatenate([v, [[0.0, 0.0, 0.0]]]) * size * (1, 1 if rng.random() < 0.6 else -1, 1)
            lean = np.array((rng.normal(0, 0.18), 1.0, rng.normal(0, 0.18)))
            if d < 0.06 and size > 0.018:
                lean += np.array((r.inn[0], 0, r.inn[1])) * rng.uniform(0.2, 1.4)
            v = v @ basis(lean, rng.uniform(0, 6.3)).T
            v[:, 1] += 0.0015 - v[:, 1].min()
            T = np.array([(j, (j + 1) % n, n) for j in range(n)])
            col = (paint * rng.uniform(0.7, 1.15) if rng.random() < 0.6 else np.array((0.2, 0.18, 0.14)) * rng.uniform(0.6, 1.1)) * wetness
            heap.add(v + p, smooth_normals(v, T), (4.0, rng.random()), col, np.where(np.arange(n + 1) == n, 0.75, 1.0), T)
    for _ in range(int(want["twig"] * share)):
        got = somewhere(0.12)
        if got:
            r, d, a, p = got
            long, thin = rng.uniform(0.06, 0.24), rng.uniform(0.0014, 0.0034)
            yaw = math.atan2(r.dir[0], r.dir[1]) + rng.normal(0, 0.5)
            way, side = np.array((math.sin(yaw), 0, math.cos(yaw))), np.array((math.cos(yaw), 0, -math.sin(yaw)))
            mids = [p + way * long * t + side * long * b + np.array((0, thin + h, 0)) for t, b, h in ((-0.5, 0, 0.001), (0.05, rng.normal(0, 0.07), 0.006), (0.5, 0, 0.002))]
            v = np.array([m + (side * math.cos(q) + np.array((0, 1, 0)) * math.sin(q)) * thin * w for m, w in zip(mids, (1.0, 0.85, 0.4)) for q in (0.5, 2.6, 4.7)])
            T = np.array([t for j in (0, 3) for q in range(3) for t in ((j + q, j + 3 + q, j + 3 + (q + 1) % 3), (j + q, j + 3 + (q + 1) % 3, j + (q + 1) % 3))])
            heap.add(v, np.repeat(np.array([(0, 1.0, 0)]), 9, 0), (4.0, 0.5), np.array((0.062, 0.047, 0.034)) * rng.uniform(0.7, 1.3), 0.9, T)
    for k_ in range(int(want["leaf"] * share)):           # the last to come, on top of all the rest
        got = somewhere(0.13)
        if got:
            r, d, a, p = got
            v, uv, T = leaf(rng)
            size = float(np.clip(0.066 * math.exp(rng.normal(0, 0.26)), 0.035, 0.11))
            lean = np.array((rng.normal(0, 0.22), 1.0, rng.normal(0, 0.22)))
            if d < 0.09:                  # blown up against the board
                lean += np.array((r.inn[0], 0, r.inn[1])) * rng.uniform(0.0, 1.5)
            v = v @ basis(lean, rng.uniform(0, 6.3)).T * size
            v[:, 1] += 0.0025 * rng.random() - v[:, 1].min() * (0.75 if rng.random() < 0.7 else 1.0)
            v[:, 1] = np.maximum(v[:, 1], 0.001)
            q = v + p
            back = 0.036 - ((q[:, [0, 2]] - r.a) @ r.inn).min()             # nor into the wall
            q[:, [0, 2]] += r.inn * max(0.0, back)
            for near, on in ((r.start, 1), (r.end, -1)):
                if near:
                    s = (q[:, [0, 2]] - r.a) @ r.dir
                    over = 0.036 - (s.min() if on > 0 else r.long - s.max())
                    q[:, [0, 2]] += r.dir * on * max(0.0, over)
            cell = int(rng.integers(8))
            uv = (np.array((cell % 4, cell // 4)) + uv) * (0.25, 0.5)
            under = rng.random() < 0.4
            tone = np.array((1.0, 0.93, 0.83)) * rng.uniform(0.55, 1.05) * wetness * (0.86 if under else 1.0)
            heap.add(q, smooth_normals(q, T), uv, tone, 0.6 + 0.4 * min(1.0, k_ / max(1.0, want["leaf"] * share * 0.6)), T)
    save(name, heap)


def save(name, h):
    P, N, uv, C, T = np.concatenate(h.P), np.concatenate(h.N), np.concatenate(h.UV), np.concatenate(h.C), np.concatenate([t for t in h.T if len(t)])
    # Every triangle turned the way its normals look, or the torch would light it from behind.
    wrong = np.einsum("ij,ij->i", np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), N[T].sum(1)) < 0
    T[wrong] = T[wrong][:, ::-1]
    assert len(T) <= 6000 and np.isfinite(P).all()
    js = {"asset": {"version": "2.0", "generator": "drifts.py"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"name": "drift", "mesh": 0}], "materials": [{"name": "drift", "doubleSided": True}], "accessors": [], "bufferViews": [], "buffers": []}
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
    at = {"POSITION": put(P.astype(np.float32), 5126, "VEC3", 34962), "NORMAL": put(N.astype(np.float32), 5126, "VEC3", 34962), "TEXCOORD_0": put(uv.astype(np.float32), 5126, "VEC2", 34962),
          "COLOR_0": put(np.clip(C * 255 + 0.5, 0, 255).astype(np.uint8), 5121, "VEC4", 34962, True)}
    js["meshes"] = [{"name": "drift", "primitives": [{"attributes": at, "indices": put(T.astype(np.uint32).ravel(), 5125, "SCALAR", 34963), "material": 0}]}]
    js["buffers"] = [{"byteLength": len(blob)}]
    head = json.dumps(js, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    os.makedirs(os.path.join(OWN, "drift"), exist_ok=True)
    with open(os.path.join(OWN, "drift", name + ".glb"), "wb") as fh:
        fh.write(struct.pack("<III", 0x46546C67, 2, 28 + len(head) + len(blob)) + struct.pack("<II", len(head), 0x4E4F534A) + head + struct.pack("<II", len(blob), 0x004E4942) + bytes(blob))
    print("%-12s %5d triangles, %3d KB, from %s to %s" % (name, len(T), (len(head) + len(blob)) // 1024, P.min(0).round(2), P.max(0).round(2)))


if __name__ == "__main__":
    for each in sys.argv[1:] or ROOMS:
        build(each)
