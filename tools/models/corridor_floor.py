"""The corridor's floor and everything that has ended up on it, as real geometry.

    blender -b --factory-startup -P tools/models/corridor_floor.py

Writes assets/models/own/corridor/floor.glb (tiles, the bed they lie in, stone thresholds: eight 2 m lengths),
debris.glb (soil banks, stones, twigs, and where every leaf and crumb lies, as points), roots.glb and
assets/textures/corridor_floor/floor_map.png (r water level, g damp and then depth, b shade under things, a spilled soil).

All numbers are metres in GODOT's axes: x along the corridor, y up, z across. In the order it happened: the ground
sank, tiles tipped and broke, soil and leaves banked up, roots came through, more leaves fell. Each step lands on
the height map the one before it left, so leaves lie on stones, stones lie in mud and water finds the low places.
"""
import json
import math
import os
import struct
import zlib

import bmesh
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MODELS = os.path.join(ROOT, "assets", "models", "own", "corridor")
TEX = os.path.join(ROOT, "assets", "textures", "corridor_floor")
os.makedirs(MODELS, exist_ok=True)
rnd = np.random.default_rng(1964)

# ---------------------------------------------------------------- the place (CORRIDOR.md, second sheet)

X0, X1, Z0, Z1 = 0.0, 16.0, 4.6, 8.0          # the height map covers this
NORTH, SOUTH, MIDDLE = 4.7, 7.9, 6.3           # faces of the walls, and the joint down the middle
TILE = 0.355
DOORS_N = [(3.5, 4.6), (6.6, 7.7), (8.5, 9.6), (12.5, 13.6)]
DOORS_S = [(3.5, 4.6), (6.6, 7.7), (11.0, 12.1)]
WALL = 0.2                                     # how thick: sills lie across it
PILLARS, PILLAR_WIDE, PILLAR_PROUD = [1.6, 6.0, 10.0, 14.15], 0.32, 0.16
CELL = 0.005
NX, NZ = int(round((X1 - X0) / CELL)), int(round((Z1 - Z0) / CELL))
CHUNK = 2.0

# Where the ground has sunk: x, z, radius x, radius z, how deep, how far below the rim the water stands.
# The first five are puddles the game knows about (building.gd, water.gd, hero_floor.gd); the rest are films.
BASINS = [(7.85, 6.3, 1.05, 0.80, 0.0110, 0.0012), (13.75, 6.95, 0.80, 0.50, 0.0085, 0.0014), (13.15, 7.6, 0.75, 0.42, 0.0080, 0.0014),
    (4.40, 6.74, 0.78, 0.40, 0.0125, 0.0008), (4.30, 5.72, 0.52, 0.29, 0.0110, 0.0008),
    (5.35, 6.14, 0.62, 0.25, 0.0085, 0.0008), (3.35, 6.30, 0.42, 0.30, 0.0070, 0.0010), (10.35, 6.2, 0.70, 0.34, 0.0070, 0.0012), (1.9, 6.4, 0.45, 0.35, 0.0055, 0.0014),
    (11.7, 6.9, 0.45, 0.28, 0.0060, 0.0014), (15.1, 6.2, 0.40, 0.3, 0.0055, 0.0014)]
# Roots have come up at the feet of both pillars at x 6: a mound of mud, broken tiles thrown about round it,
# and beside it a hollow where the tiles are gone and the mud holds water. x, z, radius x, radius z, height.
HEAPS = [(6.0, 4.96, 0.60, 0.40, 0.066), (6.0, 7.64, 0.60, 0.40, 0.066)]
HOLLOWS = [(5.42, 5.50, 0.40, 0.25, 0.019), (6.52, 7.08, 0.36, 0.22, 0.017)]
MISSING = [(9.25, 7.25), (11.9, 5.05), (2.4, 5.05), (4.93, 7.55)]
# x, z of the tile, how far it slid, turn in degrees, tip in degrees (across x, across z), lift
SLID = [(5.0, 7.2, -0.06, 0.08, 7.0, 0.6, 1.5, 0.0030), (2.75, 5.05, -0.08, 0.02, -6.0, 1.3, 0.3, 0.0025), (9.25, 6.85, 0.03, 0.07, 5.0, 0.2, 1.7, 0.0030)]


# ---------------------------------------------------------------- numbers

def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


TABLE = np.random.default_rng(7).uniform(-1, 1, (512, 512))


def value(x, z, seed):
    x, z = np.asarray(x, float) + seed * 17.31, np.asarray(z, float) + seed * 9.77
    ix, iz = np.floor(x).astype(int), np.floor(z).astype(int)
    fx, fz = x - ix, z - iz
    fx, fz = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)
    at = lambda i, k: TABLE[(ix + i) % 512, (iz + k) % 512]
    return (at(0, 0) * (1 - fx) + at(1, 0) * fx) * (1 - fz) + (at(0, 1) * (1 - fx) + at(1, 1) * fx) * fz


def fbm(x, z, size, octaves, seed):
    out, gain, total = 0.0, 1.0, 0.0
    for o in range(octaves):
        out = out + value(np.asarray(x) / size * 2 ** o, np.asarray(z) / size * 2 ** o, seed + o * 3) * gain
        total += gain
        gain *= 0.5
    return out / total * 1.6


def radius(x, z, b, rough=0.40):
    return np.hypot((x - b[0]) / b[2], (z - b[1]) / b[3]) + fbm(x, z, 0.55, 3, 61) * rough


def ground(x, z):
    """The face of the tiles if none had tipped."""
    y = -0.0036 + 0.0022 * fbm(x, z, 1.7, 2, 3)
    for b in BASINS:
        y = y - b[4] * (1 - smooth(0.25, 1.25, radius(x, z, b)))
    return y


def hollow(x, z):
    """How far down into one of the muddy hollows, in metres."""
    best = 0.0
    for b in HOLLOWS:
        best = np.maximum(best, (1 - smooth(0.6, 1.2, radius(x, z, b, 0.3))) * b[4])
    return best


def torn(x, z):
    """How badly the roots have thrown the tiles about, 0..1."""
    best = 0.0
    for b in HEAPS:
        best = np.maximum(best, 1 - smooth(0.35, 1.0, np.hypot((x - b[0]) / 1.25, (z - b[1]) / 1.05)))
    for b in HOLLOWS:
        best = np.maximum(best, 0.6 * (1 - smooth(1.1, 1.9, np.hypot((x - b[0]) / b[2], (z - b[1]) / b[3]))))
    return best


def grid():
    x = X0 + (np.arange(NX) + 0.5) * CELL
    z = Z0 + (np.arange(NZ) + 0.5) * CELL
    return np.meshgrid(x, z, indexing="ij")


GX, GZ = grid()


def blur(a, metres):
    """Gaussian on the height grid; the edges repeat."""
    px = metres / CELL
    k = int(px * 2.6) + 1
    g = np.exp(-0.5 * (np.arange(-k, k + 1) / px) ** 2)
    g /= g.sum()
    n = 4096
    for axis in (0, 1):
        pad = [(k, k) if i == axis else (0, 0) for i in range(2)]
        b = np.pad(a, pad, mode="edge")
        n = b.shape[axis] + 2 * k
        f = np.fft.rfft(b, n, axis) * np.fft.rfft(g, n).reshape([-1 if i == axis else 1 for i in range(2)])
        b = np.fft.irfft(f, n, axis)
        a = np.take(b, np.arange(2 * k, 2 * k + a.shape[axis]), axis)
    return a


def at(field, x, z):
    i = np.clip(((np.asarray(x) - X0) / CELL).astype(int), 0, NX - 1)
    k = np.clip(((np.asarray(z) - Z0) / CELL).astype(int), 0, NZ - 1)
    return field[i, k]


# ---------------------------------------------------------------- meshes

class Mesh:
    def __init__(self):
        self.p, self.n, self.uv, self.c, self.t, self.count = [], [], [], [], [], 0

    def add(self, p, n, uv, c, t):
        p = np.asarray(p, float).reshape(-1, 3)
        self.p.append(p)
        self.n.append(np.asarray(n, float).reshape(-1, 3))
        self.uv.append(np.asarray(uv, float).reshape(-1, 2))
        self.c.append(np.asarray(c, float).reshape(-1, 4))
        self.t.append(np.asarray(t, int).reshape(-1, 3) + self.count)
        self.count += len(p)

    def arrays(self):
        p, n, uv, c, t = (np.concatenate(a) for a in (self.p, self.n, self.uv, self.c, self.t))
        n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        face = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
        keep = np.linalg.norm(face, axis=1) > 1e-10
        t, face = t[keep], face[keep]
        back = (face * n[t].sum(1)).sum(1) < 0
        t[back] = t[back][:, [0, 2, 1]]
        return p, n, uv, c, t


def write_glb(path, meshes):
    """[(name, material, mode, positions, normals, uvs, colours, triangles or None)] straight to a file."""
    blob, views, acc, out, nodes, mats = b"", [], [], [], [], []

    def put(a, kind, comp, target, bounds=False, norm=False):
        nonlocal blob
        raw = a.tobytes()
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(raw), "target": target})
        blob += raw + b"\0" * (-len(raw) % 4)
        e = {"bufferView": len(views) - 1, "componentType": comp, "count": len(a) if kind != "SCALAR" else a.size, "type": kind}
        if bounds:
            e["min"], e["max"] = a.min(0).tolist(), a.max(0).tolist()
        if norm:
            e["normalized"] = True
        acc.append(e)
        return len(acc) - 1

    for name, mat, p, n, uv, c, t in meshes:
        if mat not in mats:
            mats.append(mat)
        prim = {"attributes": {"POSITION": put(p.astype("<f4"), "VEC3", 5126, 34962, True), "NORMAL": put(n.astype("<f4"), "VEC3", 5126, 34962),
            "TEXCOORD_0": put(uv.astype("<f4"), "VEC2", 5126, 34962), "COLOR_0": put((np.clip(c, 0, 1) * 255 + 0.5).astype(np.uint8), "VEC4", 5121, 34962, False, True)},
            "material": mats.index(mat), "mode": 0 if t is None else 4}
        if t is not None:
            prim["indices"] = put(t.astype("<u4").reshape(-1), "SCALAR", 5125, 34963)
        out.append({"name": name, "primitives": [prim]})
        nodes.append({"name": name, "mesh": len(out) - 1})
    doc = json.dumps({"asset": {"version": "2.0", "generator": "corridor_floor.py"}, "scene": 0, "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes,
        "meshes": out, "materials": [{"name": m} for m in mats], "accessors": acc, "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}).encode()
    doc += b" " * (-len(doc) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(doc) + len(blob)) + struct.pack("<II", len(doc), 0x4E4F534A) + doc + struct.pack("<II", len(blob), 0x004E4942) + blob)
    print("wrote", os.path.basename(path), len(blob) // 1024, "KB")


def chunk_of(x):
    return int(np.clip(x // CHUNK, 0, (X1 - X0) / CHUNK - 1))


# ---------------------------------------------------------------- tiles

def inside(poly, x, z):
    """Which points lie in a polygon (even-odd)."""
    hit = np.zeros(np.shape(x), bool)
    q = np.roll(poly, -1, 0)
    for (ax, az), (bx, bz) in zip(poly, q):
        if az == bz:
            continue
        hit ^= ((az > z) != (bz > z)) & (x < (bx - ax) * (z - az) / (bz - az) + ax)
    return hit


def area(poly):
    q = np.roll(poly, -1, 0)
    return 0.5 * float((poly[:, 0] * q[:, 1] - q[:, 0] * poly[:, 1]).sum())


def inset(poly, by):
    """Move every corner inwards, never past its neighbours. `poly` runs counter-clockwise."""
    prev, nxt = np.roll(poly, 1, 0), np.roll(poly, -1, 0)
    a, b = poly - prev, nxt - poly
    la, lb = np.linalg.norm(a, axis=1, keepdims=True), np.linalg.norm(b, axis=1, keepdims=True)
    na = np.stack([-a[:, 1], a[:, 0]], 1) / np.maximum(la, 1e-6)
    nb = np.stack([-b[:, 1], b[:, 0]], 1) / np.maximum(lb, 1e-6)
    m = na + nb
    m /= np.maximum((m * m).sum(1, keepdims=True), 0.5) * 0.5
    return poly + m * np.broadcast_to(np.asarray(by).reshape(-1, 1), (len(poly), 1)), (na + nb) * 0.5


def tidy(poly, least=0.004):
    keep = [poly[0]]
    for q in poly[1:]:
        if np.hypot(*(q - keep[-1])) > least:
            keep.append(q)
    if np.hypot(*(keep[-1] - keep[0])) < least:
        keep.pop()
    return np.array(keep)


def outline(x0, x1, z0, z1, plain):
    """A cut stone: straight sides that have lost a little, a chip here and there, perhaps a corner."""
    gap = rnd.uniform(0.0018, 0.0036, 4)
    j = lambda: rnd.uniform(-0.0012, 0.0012, 2)
    c = [np.array(p) + j() for p in ((x0 + gap[0], z0 + gap[1]), (x1 - gap[2], z0 + gap[1]), (x1 - gap[2], z1 - gap[3]), (x0 + gap[0], z1 - gap[3]))]
    lost = rnd.integers(0, 4) if rnd.random() < (0.02 if plain else 0.20) else -1
    pts, bevel = [], []
    for s in range(4):
        a, b = c[s], c[(s + 1) % 4]
        d = (b - a) / np.linalg.norm(b - a)
        long = np.linalg.norm(b - a)
        n = np.array([-d[1], d[0]])
        if s == lost:
            r1, r2 = 0.014 + 0.075 * rnd.random(2) ** 1.6
            before = (c[s - 1] - a) / np.linalg.norm(c[s - 1] - a)
            p, q = a + before * r1, a + d * r2
            m = (p + q) / 2
            pts += [p, p * 0.6 + q * 0.4 + rnd.normal(0, 0.003, 2), m * 0.3 + q * 0.7 + rnd.normal(0, 0.003, 2), q]
            bevel += [0.003] * 4
        else:
            # The corner itself is rounded.
            r = rnd.uniform(0.004, 0.010)
            before = (c[s - 1] - a) / np.linalg.norm(c[s - 1] - a)
            pts += [a + before * r, a + d * r]
            bevel += [rnd.uniform(0.005, 0.009)] * 2
        far = x0 > 8.5            # seen from the far end only, or in passing
        marks = [] if plain else sorted(rnd.uniform(0.15, 0.85, 1 if far else rnd.integers(1, 3)))
        for u in marks:
            pts.append(a + d * long * u + n * abs(rnd.normal(0, 0.0014)))
            bevel.append(rnd.uniform(0.0035, 0.0075))
        if not plain and rnd.random() < (0.2 if far else 0.38):
            u, w, deep = rnd.uniform(0.15, 0.85), rnd.uniform(0.007, 0.026), rnd.uniform(0.003, 0.014)
            pts += [a + d * (long * u - w), a + d * (long * u - w * 0.2) + n * deep, a + d * (long * u + w * 0.5) + n * deep * 0.7, a + d * (long * u + w)]
            bevel += [0.004, 0.009, 0.008, 0.004]
            order = len(pts) - 4 - len(marks)
            tail = sorted(range(order, len(pts)), key=lambda i: float((pts[i] - a) @ d))
            pts[order:], bevel[order:] = [pts[i] for i in tail], [bevel[i] for i in tail]
    return np.array(pts), np.array(bevel)


def stout(poly):
    """1 for a circle, near 0 for a sliver."""
    return 12.566 * abs(area(poly)) / np.linalg.norm(np.roll(poly, -1, 0) - poly, axis=1).sum() ** 2


def cut(poly, before):
    """One jagged crack across a piece, from its rim to somewhere far round it. `before`: how the earlier ones ran."""
    seg = np.linalg.norm(np.roll(poly, -1, 0) - poly, axis=1)
    run = np.concatenate([[0], np.cumsum(seg)])
    size = math.sqrt(abs(area(poly)))
    for attempt in range(60):
        ua = rnd.uniform(0, run[-1])
        ub = (ua + run[-1] * rnd.uniform(0.34, 0.66)) % run[-1]
        ia, ib = np.searchsorted(run, ua, "right") - 1, np.searchsorted(run, ub, "right") - 1
        if ia == ib:
            continue
        a = poly[ia] + (poly[(ia + 1) % len(poly)] - poly[ia]) * (ua - run[ia]) / seg[ia]
        b = poly[ib] + (poly[(ib + 1) % len(poly)] - poly[ib]) * (ub - run[ib]) / seg[ib]
        far = np.linalg.norm(b - a)
        if far < size * 0.7:
            continue
        way = (b - a) / far
        if any(abs(float(way @ w)) > 0.72 + attempt * 0.003 for w in before):
            continue
        side = np.array([-way[1], way[0]])
        k = max(2, int(far / 0.042))
        bow = rnd.normal(0, 0.05) * far
        path = []
        for i in range(1, k + 1):
            u = (i + rnd.uniform(-0.25, 0.25)) / (k + 1)
            path.append(a + (b - a) * u + side * (bow * math.sin(math.pi * u) + rnd.normal(0, 0.0085)))
        path = np.array(path)
        if not inside(inset(poly, 0.004)[0], path[:, 0], path[:, 1]).all():
            continue
        n = len(poly)
        one = [poly[i % n] for i in range(ia + 1, (ib if ib > ia else ib + n) + 1)]
        two = [poly[i % n] for i in range(ib + 1, (ia if ia > ib else ia + n) + 1)]
        p1 = tidy(np.array([a] + one + [b] + list(path[::-1])))
        p2 = tidy(np.array([b] + two + [a] + list(path)))
        if len(p1) > 3 and len(p2) > 3 and min(abs(area(p1)), abs(area(p2))) > 0.0011 and min(stout(p1), stout(p2)) > 0.36:
            before.append(way)
            return p1, p2
    return None


notes = []                                    # places worth a close look, for tests/stand_floor.gd
tops = np.full((NX, NZ), -0.03)              # height of whatever lies uppermost
floor_parts = [Mesh() for _ in range(8)]
broken = 0
pieces = 0


def lay(poly, bevel, plane, tone, spin, shift, fracture, deep=0.0115):
    """One stone: a flat cap, a worn edge, its side going down into the dirt."""
    global pieces
    mid = poly.mean(0)
    height = lambda q: plane[0] + plane[1] * (q[:, 0] - plane[3]) + plane[2] * (q[:, 1] - plane[4])
    up = np.array([-plane[1], 1.0, -plane[2]])
    top, out = inset(poly, bevel)
    if area(top) < 0.0002:
        top, out = inset(poly, 0.001)
    drop = (bevel * rnd.uniform(0.28, 0.5, len(poly))) if not fracture.any() else bevel * 0.45
    n = len(poly)
    y_in, y_out = height(top), height(poly) - drop
    rings = [np.column_stack([top[:, 0], y_in, top[:, 1]]), np.column_stack([poly[:, 0], y_out, poly[:, 1]])]
    thick = deep > 0.02
    if thick:
        ledge = poly + out * -rnd.uniform(-0.0035, 0.0055, (n, 1))
        rings.append(np.column_stack([ledge[:, 0], y_out - deep * rnd.uniform(0.25, 0.55, n), ledge[:, 1]]))
    rings.append(np.column_stack([poly[:, 0], y_out - deep, poly[:, 1]]))
    p = np.concatenate(rings)
    side = np.column_stack([-out[:, 0], np.zeros(n), -out[:, 1]])
    nor = np.concatenate([np.tile(up, (n, 1)) + side * 0.12, side * 0.85 + up * 0.55] + ([side + up * rnd.uniform(-0.3, 0.5, (n, 1))] if thick else []) + [side + up * 0.05])
    # A fresh break has a hard lip: its rim faces up like the rest of the stone.
    nor[n:2 * n] = np.where(fracture[:, None] > 0, up + side * 0.2, nor[n:2 * n])
    c, s = math.cos(spin), math.sin(spin)
    q = np.concatenate([top, poly] + ([poly - out * deep * 0.45] if thick else []) + [poly - out * deep]) - mid
    uv = np.column_stack([q[:, 0] * c - q[:, 1] * s, q[:, 0] * s + q[:, 1] * c]) / 1.2 + shift
    layers = 4 if thick else 3
    col = np.ones((layers * n, 4))
    col[:, 0] = tone
    col[:, 1] = np.concatenate([np.ones(n), np.full(n, 0.55)] + ([np.full(n, 0.42), np.full(n, 0.12)] if thick else [np.zeros(n)]))
    col[:, 2] = np.tile(fracture, layers)
    tri = [tuple(t) for t in tessellate_polygon([[Vector((a, b, 0)) for a, b in top]])]
    for i in range(n):
        k = (i + 1) % n
        for r in range(0, (layers - 1) * n, n):
            tri += [(r + i, r + k, r + n + k), (r + i, r + n + k, r + n + i)]
    floor_parts[chunk_of(mid[0])].add(p, nor, uv, col, tri)
    pieces += 1
    lo, hi = poly.min(0), poly.max(0)
    i0, i1 = max(int((lo[0] - X0) / CELL), 0), min(int((hi[0] - X0) / CELL) + 2, NX)
    k0, k1 = max(int((lo[1] - Z0) / CELL), 0), min(int((hi[1] - Z0) / CELL) + 2, NZ)
    gx, gz = GX[i0:i1, k0:k1], GZ[i0:i1, k0:k1]
    face = plane[0] + plane[1] * (gx - plane[3]) + plane[2] * (gz - plane[4])
    tops[i0:i1, k0:k1] = np.where(inside(poly, gx, gz), np.maximum(tops[i0:i1, k0:k1], face), tops[i0:i1, k0:k1])


def banked(x, z):
    """How far under the leaves this is: tiles down there can be simple."""
    return float(bank_height(np.array([x]), np.array([z]))[0]) > 0.012


def run_of(table, x):
    return np.interp(x, [t[0] for t in table], [t[1] for t in table])


# How much has banked up along each wall, 0..1. Most lies before the first doors, spilling across their near
# corners, and round the pillars; a doorway people used keeps its middle clear.
SIDE_N = [(0, .5), (1.4, .55), (1.9, .8), (2.6, 1.0), (3.35, 1.0), (3.6, .85), (3.95, .5), (4.3, .15), (4.55, .12), (4.75, .7), (5.2, .95), (6.5, .8), (6.65, .25), (7.0, .1), (7.65, .1),
    (7.8, .65), (8.4, .5), (8.55, .1), (9.55, .1), (9.75, .7), (10.3, .85), (11.2, .6), (12.4, .45), (12.55, .03), (13.55, .03), (13.8, .6), (14.6, .85), (16, .85)]
SIDE_S = [(0, .4), (1.3, .5), (2.0, .7), (2.8, 1.0), (3.35, 1.0), (3.6, .85), (3.95, .5), (4.3, .15), (4.5, .12), (4.75, .75), (5.3, 1.0), (6.4, .85), (6.6, .55), (7.6, .5), (7.9, .6), (9.0, .6),
    (9.8, .85), (10.5, .65), (10.9, .15), (12.1, .05), (12.4, .4), (13.1, .2), (14.0, .6), (15.0, .8), (16, .85)]
KEPT_CLEAR = [(10.5, 4.94, 0.16), (0.68, 7.5, 0.35), (9.35, 7.6, 0.25), (12.0, 5.1, 0.09), (2.6, 4.88, 0.10)]     # things that stand on the tiles


def bank_height(x, z):
    """Mud and leaf mould above the tiles. 0 = none."""
    best = np.zeros(np.shape(x))
    for table, d, seed in ((SIDE_N, z - (NORTH - 0.03), 81), (SIDE_S, (SOUTH + 0.03) - z, 91)):
        much = run_of(table, x)
        wide = (0.10 + 0.80 * much) * (1 + 0.42 * fbm(x, z * 0.6, 0.62, 3, seed))
        k = np.clip(1 - np.maximum(d, 0) / np.maximum(wide, 0.03), 0, 1)
        h = (0.008 + 0.046 * much) * k ** 1.25 * (1 + 0.55 * fbm(x, z, 0.24, 3, seed + 5))
        best = np.maximum(best, np.where(much > 0.04, h, 0))
    for b in HEAPS:
        r = radius(x, z, b, 0.30)
        best = np.maximum(best, b[4] * np.clip(1 - r / 1.55, 0, 1) ** 1.1 * (1 + 0.45 * fbm(x, z, 0.2, 3, 97)))
    for b in HOLLOWS:
        best = best * smooth(0.85, 1.35, radius(x, z, b, 0.3))
    for cx, cz, r in KEPT_CLEAR:
        best = best * (0.35 + 0.65 * smooth(0.5, 1.5, np.hypot(x - cx, z - cz) / r))
    return best


def edges():
    """Where the joints run: a tile's width apart, one of them down the middle."""
    xs = [0.03] + [0.1 + TILE * i for i in range(1, 45)] + [15.97]
    zs = [NORTH - 0.04] + [MIDDLE + TILE * i for i in range(-4, 5)] + [SOUTH + 0.04]
    return np.array(xs), np.array(zs)


def tiles():
    global broken
    xs, zs = edges()
    holes = []
    for i in range(len(xs) - 1):
        for k in range(len(zs) - 1):
            x0, x1, z0, z1 = xs[i], xs[i + 1], zs[k], zs[k + 1]
            cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
            within = lambda p: x0 <= p[0] < x1 and z0 <= p[1] < z1
            if any(within(m) for m in MISSING):
                holes.append((x0, x1, z0, z1))
                continue
            plain = banked(cx, cz)
            poly, bevel = outline(x0, x1, z0, z1, plain)
            tip = np.clip(rnd.normal(0, 0.0085, 2), -0.024, 0.024)
            g = float(ground(cx, cz))
            e = 0.06
            slope = np.array([float(ground(cx + e, cz) - ground(cx - e, cz)), float(ground(cx, cz + e) - ground(cx, cz - e))]) / (2 * e)
            steady = 0.13 if any(radius(cx, cz, b, 0.0) < 1.45 for b in BASINS) else 1.0
            tip *= steady
            plane = [g + steady * float(np.clip(rnd.normal(0, 0.0014), -0.003, 0.003)), slope[0] * 0.8 + tip[0], slope[1] * 0.8 + tip[1], cx, cz]
            tone, spin, shift = rnd.random(), rnd.uniform(0, 6.283), rnd.uniform(0, 1, 2)
            slid = next((s for s in SLID if within(s)), None)
            if slid is not None:
                a = math.radians(slid[4])
                rot = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
                poly = (poly - (cx, cz)) @ rot.T + (cx + slid[2], cz + slid[3])
                plane = [g + slid[7] + 0.002, math.tan(math.radians(slid[5])), math.tan(math.radians(slid[6])), cx + slid[2], cz + slid[3]]
            limit = 0.0165 if slid is not None else 0.0048
            y = plane[0] + plane[1] * (poly[:, 0] - plane[3]) + plane[2] * (poly[:, 1] - plane[4])
            plane[0] -= max(0.0, float(y.max()) - limit)
            if plain and float(bank_height(np.array([cx]), np.array([cz]))[0]) > 0.034:
                continue        # nobody will ever see this one
            in_pool = any(radius(cx, cz, b, 0.0) < 1.1 for b in BASINS)
            wild = float(torn(cx, cz))
            chance = max(0.03 if plain else (0.34 if in_pool or 3.0 < cx < 7.0 else 0.22), wild * 1.6)
            if slid is not None or rnd.random() > chance:
                if any(radius(cx, cz, h, 0.1) < 1.0 for h in HOLLOWS):
                    continue
                by_hole = any(abs(cx - q[0]) + abs(cz - q[1]) < TILE * 1.5 for q in MISSING)
                lay(poly, bevel, plane, tone, spin, shift, np.zeros(len(poly)), 0.030 if wild > 0.02 or by_hole else 0.0115)
                continue
            broken += 1
            parts, ways = [poly], []
            for _ in range(rnd.choice([3, 4, 5]) if wild > 0.25 else rnd.choice([1, 2, 2, 3, 4, 5])):
                parts.sort(key=lambda q: -abs(area(q)))
                got = cut(parts[0], ways)
                if got is not None:
                    parts = list(got) + parts[1:]
            if len(parts) > 2 and 2.5 < cx < 8 and wild < 0.05:
                notes.append(("cracked tile", round(cx, 2), round(cz, 2), len(parts), "wet" if in_pool else ""))
            old = np.concatenate([poly, poly[:1]])
            for part in parts:
                # Its rim is old where it is the tile's own edge, sharp and fresh along the crack.
                seg = old[1:] - old[:-1]
                rel = part[:, None] - old[None, :-1]
                u = np.clip((rel * seg).sum(2) / np.maximum((seg * seg).sum(1), 1e-9), 0, 1)
                near = np.linalg.norm(rel - seg * u[..., None], axis=2).min(1)
                fresh = (near > 0.0012).astype(float)
                part = inset(part, np.where(fresh > 0, rnd.uniform(0.0010, 0.0034), 0.0002))[0]
                m = part.mean(0)
                small = abs(area(part)) < 0.012
                if rnd.random() < (0.10 if small else 0.0) + 0.45 * wild or any(radius(m[0], m[1], h, 0.1) < 1.0 for h in HOLLOWS):
                    continue
                turn = rnd.normal(0, (0.012 if small else 0.004) + 0.12 * wild)
                rot = np.array([[math.cos(turn), -math.sin(turn)], [math.sin(turn), math.cos(turn)]])
                part = (part - m) @ rot.T + m + (m - (cx, cz)) * rnd.uniform(0, 0.014 + 0.12 * wild)
                sink = steady ** 0.5 * abs(rnd.normal(0, 0.0024 if small else 0.0013)) + 0.007 * wild * rnd.random()
                own = plane.copy()
                own[0] = plane[0] + plane[1] * (m[0] - plane[3]) + plane[2] * (m[1] - plane[4]) - sink
                loose = steady ** 0.5
                own[1] += rnd.normal(0, (0.018 if small else 0.009) * loose + 0.06 * wild)
                own[2] += rnd.normal(0, (0.018 if small else 0.009) * loose + 0.06 * wild)
                own[3], own[4] = m
                y = own[0] + own[1] * (part[:, 0] - m[0]) + own[2] * (part[:, 1] - m[1])
                own[0] -= max(0.0, float(y.max()) - 0.0058 - 0.008 * wild)
                lay(part, np.where(fresh > 0, 0.0009, rnd.uniform(0.004, 0.007)), own, tone, spin, shift + (m - (cx, cz)) @ np.array([[math.cos(spin), math.sin(spin)], [-math.sin(spin), math.cos(spin)]]) / 1.2, fresh, 0.030 if wild > 0.1 else 0.0115)
    return holes


def bed_height(x, z):
    wild, low = torn(x, z), hollow(x, z)
    return ground(x, z) - 0.0066 + 0.0026 * fbm(x, z, 0.33, 2, 21) - 0.007 * wild - low + (0.007 * wild + 0.66 * low) * fbm(x, z, 0.13, 3, 27)


def bed(holes):
    """Sand and dirt under the tiles: it fills the joints and shows where one is gone."""
    def patch(xs, zs, y):
        gx, gz = np.meshgrid(xs, zs, indexing="ij")
        gy = y(gx, gz)
        e = 0.02
        nor = np.stack([-(y(gx + e, gz) - y(gx - e, gz)) / (2 * e), np.ones_like(gx), -(y(gx, gz + e) - y(gx, gz - e)) / (2 * e)], -1)
        idx = np.arange(gx.size).reshape(gx.shape)
        quad = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
        mids = np.stack([gx, gz], -1).reshape(-1, 2)[quad].mean(1)
        return np.stack([gx, gy, gz], -1).reshape(-1, 3), nor.reshape(-1, 3), quad, mids

    tops[:] = np.maximum(tops, bed_height(GX, GZ))
    ex, ez = edges()
    ez = np.concatenate([[Z0], ez[1:-1], [Z1]])
    halves = lambda e: np.sort(np.concatenate([e, (e[1:] + e[:-1]) / 2]))
    p, n, quad, mids = patch(halves(ex), halves(ez), bed_height)
    # Round the roots the mud is a thing to look at, not just filling.
    near = [(ex[13], ex[20], Z0, ez[4]), (ex[13], ex[20], ez[6], Z1)]
    for x0, x1, z0, z1 in near:
        gone = (mids[:, 0] > x0) & (mids[:, 0] < x1) & (mids[:, 1] > z0) & (mids[:, 1] < z1)
        quad, mids = quad[~gone], mids[~gone]
        hp, hn, hq, hm = patch(np.linspace(x0, x1, 46), np.linspace(z0, z1, 25), bed_height)
        hq = hq[bank_height(hm[:, 0], hm[:, 1]) < 0.02]
        add_bed(hp, hn, hq)
    for x0, x1, z0, z1 in holes:
        if any(a < (x0 + x1) / 2 < b and c < (z0 + z1) / 2 < d for a, b, c, d in near):
            continue
        gone = (mids[:, 0] > x0) & (mids[:, 0] < x1) & (mids[:, 1] > z0) & (mids[:, 1] < z1)
        quad, mids = quad[~gone], mids[~gone]
        rim = lambda x, z: smooth(0, 0.035, np.minimum(np.minimum(x - x0, x1 - x), np.minimum(z - z0, z1 - z)))
        low = lambda x, z: bed_height(x, z) - rim(x, z) * (0.0045 + 0.0055 * fbm(x, z, 0.075, 3, 25))
        hp, hn, hq, _ = patch(np.linspace(x0, x1, 11), np.linspace(z0, z1, 11), low)
        add_bed(hp, hn, hq)
        i0, i1, k0, k1 = (int(round(v / CELL)) for v in (x0 - X0, x1 - X0, z0 - Z0, z1 - Z0))
        here = tops[i0:i1, k0:k1]
        own = here <= bed_height(GX[i0:i1, k0:k1], GZ[i0:i1, k0:k1]) + 1e-6
        here[own] = low(GX[i0:i1, k0:k1], GZ[i0:i1, k0:k1])[own]
    which = np.clip((mids[:, 0] // CHUNK).astype(int), 0, 7)
    for c in range(8):
        add_bed(p, n, quad[which == c], c)


def add_bed(p, n, quad, c=None):
    used, inv = np.unique(quad, return_inverse=True)
    inv = inv.reshape(-1, 4)
    q = p[used]
    col = np.zeros((len(q), 4))
    col[:, 1] = 0.5
    tri = np.concatenate([inv[:, [0, 1, 2]], inv[:, [0, 2, 3]]])
    floor_parts[chunk_of(q[:, 0].mean()) if c is None else c].add(q, n[used], q[:, [0, 2]] / 1.2, col, tri)


def thresholds():
    """A worn stone sill in each doorway, hollowed where people stepped."""
    for doors, zc in ((DOORS_N, NORTH - WALL / 2), (DOORS_S, SOUTH + WALL / 2)):
        for d0, d1 in doors:
            count = max(1, int(round((d1 - d0) / 1.1)))
            for s in range(count):
                a = d0 - 0.03 + (d1 - d0 + 0.06) * s / count + 0.0015
                b = d0 - 0.03 + (d1 - d0 + 0.06) * (s + 1) / count - 0.0015
                stations = np.sort(np.concatenate([[a, a + 0.004, b - 0.004, b], np.linspace(a, b, 12)[1:-1] + rnd.uniform(-0.02, 0.02, 10)]))
                half = WALL / 2 + 0.024
                sink, lean = rnd.uniform(0, 0.0010), rnd.normal(0, 0.0008)
                rows = []
                for i, x in enumerate(stations):
                    u = (x - d0) / (d1 - d0)
                    step = math.exp(-((u - 0.5) / 0.30) ** 2)
                    top = 0.0180 - sink + lean * (x - a) / (b - a) - 0.0034 * step - (0.004 if i in (0, len(stations) - 1) else 0)
                    chip = [max(0.0, rnd.normal(-0.004, 0.008)) for _ in range(2)]
                    prof = [(-half - 0.002 + chip[0], -0.012), (-half + chip[0], top - 0.009 - chip[0] * 0.5), (-half + 0.007 + chip[0] * 1.5, top - 0.0022), (-half + 0.022 + chip[0], top),
                        (0, top - 0.0016 * step), (half - 0.022 - chip[1], top), (half - 0.007 - chip[1] * 1.5, top - 0.0022), (half - chip[1], top - 0.009 - chip[1] * 0.5), (half + 0.002 - chip[1], -0.012)]
                    rows.append([(x, y, zc + z) for z, y in prof])
                p = np.array(rows)
                w = p.shape[1]
                flat = p.reshape(-1, 3)
                nz = np.tile([-1.0, -0.9, -0.35, 0, 0, 0, 0.35, 0.9, 1.0], (len(rows), 1))
                ny = np.tile([0.1, 0.45, 1, 1, 1, 1, 1, 0.45, 0.1], (len(rows), 1))
                nor = np.stack([np.zeros_like(nz), ny, nz], -1).reshape(-1, 3)
                idx = np.arange(len(flat)).reshape(len(rows), w)
                q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
                col = np.zeros((len(flat), 4))
                col[:, 0] = rnd.uniform(0.3, 0.9)
                col[:, 1] = np.tile([0, 0.6, 0.9, 1, 1, 1, 0.9, 0.6, 0], len(rows))
                col[:, 3] = 0.5
                run = np.concatenate([np.zeros((len(rows), 1)), np.cumsum(np.linalg.norm(np.diff(p[:, :, 1:], axis=1), axis=2), axis=1)], 1)
                uv = np.column_stack([flat[:, 0] - a, run.reshape(-1)]) / 1.2 + rnd.uniform(0, 1, 2)
                floor_parts[chunk_of((a + b) / 2)].add(flat, nor, uv, col, np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]))
                near = (GX > a) & (GX < b) & (np.abs(GZ - zc) < half)
                tops[near] = np.maximum(tops[near], 0.0145)


# ---------------------------------------------------------------- what came later

debris = []          # (name, material, Mesh)


def banks():
    f = lambda a, b: ground(a, b) + bank_height(a, b) * (1 + 0.30 * fbm(a, b, 0.09, 3, 33)) - 0.0035
    parts = {c: Mesh() for c in range(8)}
    rects = [(5.0, 7.0, NORTH - 0.03, 5.75), (5.0, 7.0, 6.85, SOUTH + 0.03)]
    for step, rect in ((0.055, None), (0.034, rects[0]), (0.034, rects[1])):
        x0, x1, z0, z1 = rect or (0.05, 15.96, NORTH - 0.03, SOUTH + 0.03)
        xs, zs = np.linspace(x0, x1, int((x1 - x0) / step) + 1), np.linspace(z0, z1, int((z1 - z0) / step) + 1)
        gx, gz = np.meshgrid(xs, zs, indexing="ij")
        jx, jz = rnd.uniform(-0.25, 0.25, gx.shape) * step, rnd.uniform(-0.25, 0.25, gx.shape) * step
        jz[:, [0, -1]] = 0
        jx[[0, -1]] = 0
        gx, gz = gx + jx, gz + jz
        h = bank_height(gx, gz)
        y = np.where(h > 0.0005, f(gx, gz), ground(gx, gz) - 0.012)
        e = 0.015
        nor = np.stack([-(f(gx + e, gz) - f(gx - e, gz)) / (2 * e), np.ones_like(gx), -(f(gx, gz + e) - f(gx, gz - e)) / (2 * e)], -1)
        idx = np.arange(gx.size).reshape(gx.shape)
        quad = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
        quad = quad[h.reshape(-1)[quad].max(1) > 0.003]
        p = np.stack([gx, y, gz], -1).reshape(-1, 3)
        mid = p[quad].mean(1)
        if rect is None:
            hidden = np.zeros(len(quad), bool)
            for a, b, c, d in rects:
                hidden |= (mid[:, 0] > a) & (mid[:, 0] < b) & (mid[:, 2] > c) & (mid[:, 2] < d)
            quad, mid = quad[~hidden], mid[~hidden]
        heart = np.zeros_like(h)
        for b in HEAPS:
            heart = np.maximum(heart, 1 - smooth(0.2, 1.1, radius(gx, gz, b, 0.35)))
        col = np.stack([np.clip(h / 0.05, 0, 1), np.clip(0.5 + 0.5 * fbm(gx, gz, 0.4, 2, 35), 0, 1), heart, np.ones_like(h)], -1).reshape(-1, 4)
        which = (mid[:, 0] // CHUNK).astype(int).clip(0, 7)
        for c in range(8):
            q = quad[which == c]
            if len(q):
                used, inv = np.unique(q, return_inverse=True)
                inv = inv.reshape(-1, 4)
                parts[c].add(p[used], nor.reshape(-1, 3)[used], p[used][:, [0, 2]], col[used], np.concatenate([inv[:, [0, 1, 2]], inv[:, [0, 2, 3]]]))
    for c, m in parts.items():
        debris.append(("soil_%d" % c, "soil", m))
    high = bank_height(GX, GZ)
    tops[:] = np.where(high > 0.004, np.maximum(tops, f(GX, GZ)), tops)


leaf_mask = np.zeros((NX, NZ))


def stones(places):
    """Broken concrete and bits of tile lying in the mud: angular, half sunk. (x, z, spread, how many, largest)"""
    parts = {}
    for cx, cz, spread, count, largest in places:
        for _ in range(count):
            x, z = cx + rnd.normal(0, spread), cz + rnd.normal(0, spread * 0.7)
            x, z = min(max(x, 0.15), 15.85), min(max(z, NORTH + 0.03), SOUTH - 0.03)
            size = 0.022 + (largest - 0.022) * rnd.random() ** 1.8
            slab = rnd.random() < 0.4
            tall = 0.024 / size if slab else rnd.uniform(0.55, 0.9)
            q = rnd.normal(0, 1, (13, 3))
            q /= np.linalg.norm(q, axis=1, keepdims=True)
            q = np.sign(q) * np.abs(q) ** 0.75 * [1, min(tall, 0.9), rnd.uniform(0.6, 0.95)] * size * 0.5
            a, b = rnd.uniform(0, 6.283), rnd.normal(0, 0.25)
            q = q @ np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]]) @ np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
            w = max(int(size * 0.3 / CELL), 1)
            i, k = int((x - X0) / CELL), int((z - Z0) / CELL)
            s = np.s_[max(i - w, 0):i + w + 1, max(k - w, 0):k + w + 1]
            y = float(np.median(tops[s])) - q[:, 1].min() * rnd.uniform(0.35, 0.8)
            q = q + [x, y, z]
            bm = bmesh.new()
            vs = [bm.verts.new(v) for v in q]
            hull = bmesh.ops.convex_hull(bm, input=vs)
            bmesh.ops.delete(bm, geom=list({v for v in hull["geom_interior"] + hull["geom_unused"] if isinstance(v, bmesh.types.BMVert)}), context="VERTS")
            if size > 0.035:
                bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True, fractal=0.0)
                bmesh.ops.triangulate(bm, faces=bm.faces[:])
                for v in bm.verts:
                    v.co += (v.co - Vector(q.mean(0))) * rnd.normal(-0.01, 0.075)
            tri = np.array([[tuple(v.co) for v in f.verts] for f in bm.faces if len(f.verts) == 3])
            bm.free()
            n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            n *= np.sign((n * (tri.mean(1) - q.mean(0))).sum(1))[:, None]
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
            # Edges a little rounded, so it is not cut from paper.
            flat = np.repeat(n, 3, 0) * 0.8 + 0.4 * (tri.reshape(-1, 3) - q.mean(0)) / size
            col = np.tile([rnd.random(), 0, 0, 1], (len(flat), 1))
            parts.setdefault(chunk_of(x), Mesh()).add(tri.reshape(-1, 3), flat, tri.reshape(-1, 3)[:, [0, 2]], col, np.arange(len(flat)).reshape(-1, 3))
            tops[s] = np.maximum(tops[s], q[:, 1].max() - 0.15 * size)
            leaf_mask[s] = 1
    for c, m in parts.items():
        debris.append(("stones_%d" % c, "stones", m))


wood = [Mesh() for _ in range(8)]
wood_mask = np.zeros((NX, NZ))


def tube(path, radii, sides, tone, rest=None):
    path = np.asarray(path)
    along = np.gradient(path, axis=0)
    along /= np.maximum(np.linalg.norm(along, axis=1, keepdims=True), 1e-9)
    right = np.cross(along, [0, 1, 0])
    right /= np.maximum(np.linalg.norm(right, axis=1, keepdims=True), 1e-6)
    up = np.cross(right, along)
    a = np.linspace(0, 2 * math.pi, sides + 1)
    ring = right[:, None] * np.cos(a)[None, :, None] + up[:, None] * np.sin(a)[None, :, None]
    dist = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    # Old wood is fluted, not round: strands that wind slowly along it.
    twist = dist[:, None] * rnd.uniform(-5, 5) + rnd.uniform(0, 6)
    lumpy = 1 + 0.13 * np.sin(2 * a[None] + twist) + 0.09 * np.sin(3 * a[None] - twist * 1.3) + rnd.normal(0, 0.05, (len(path), sides + 1))
    lumpy[:, -1] = lumpy[:, 0]
    p = path[:, None] + ring * (radii[:, None] * lumpy)[..., None]
    uv = np.stack([np.broadcast_to(a / 6.283, p.shape[:2]), np.broadcast_to(dist[:, None], p.shape[:2])], -1)
    idx = np.arange(len(path) * (sides + 1)).reshape(len(path), sides + 1)
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    col = np.ones((idx.size, 4))
    col[:, 0] = tone
    heart = sum(np.exp(-((path[:, 0] - b[0]) / 0.42) ** 2 - ((path[:, 2] - b[1]) / 0.34) ** 2) for b in HEAPS)
    col[:, 1] = np.repeat(np.clip(heart, 0, 1), sides + 1)
    foot = path[:, 1] if rest is None else rest
    col[:, 2] = np.clip((p[..., 1] - foot[:, None]) / 0.03, 0, 1).reshape(-1)
    wood[chunk_of(path[:, 0].mean())].add(p, ring, uv, col, np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]))
    # It takes up room for whatever falls next.
    for (x, y, z), r in zip(path, radii):
        w = max(int(r * 1.3 / CELL), 1)
        i, k = int((x - X0) / CELL), int((z - Z0) / CELL)
        s = np.s_[max(i - w, 0):i + w + 1, max(k - w, 0):k + w + 1]
        tops[s] = np.maximum(tops[s], y + r * 0.6)
        wood_mask[s] = np.maximum(wood_mask[s], min(1.0, r / 0.006))


def root(x, z, heading, r0, length, depth, y0=None):
    """It feels its way along the ground, thins, forks down to threads, and lies on whatever is there."""
    step = 0.032 if r0 > 0.009 else 0.045
    n = max(int(length / step), 4)
    turn, xs, zs, rs, goal = 0.0, [x], [z], [], heading
    knots = rnd.uniform(0, 1, 3)
    forks = []
    sway, wave = rnd.uniform(0, 6.283), rnd.uniform(9, 15)
    for i in range(n):
        u = i / n
        r = r0 * (1 - u) ** 0.85 + 0.0013
        # Swollen where a branch came off long ago.
        knot = sum(math.exp(-((u - k) / 0.022) ** 2) for k in knots) if r0 > 0.012 else 0
        rs.append(r * (1 + 0.12 * math.sin(i * 0.7 + r0 * 900) + 0.08 * math.sin(i * 1.9) + 0.24 * knot))
        turn = turn * 0.7 + rnd.normal(0, 0.17 if r0 > 0.008 else 0.30)
        heading += turn * 0.55 + 0.16 * math.sin(sway + i * step * wave) + (goal - heading) * 0.16
        x, z = x + math.cos(heading) * step, z + math.sin(heading) * step
        z = min(max(z, NORTH + 0.02), SOUTH - 0.02)
        xs.append(x)
        zs.append(z)
        if depth > 0 and r > 0.0028 and u > 0.08 and rnd.random() < step * (4.2 if r0 > 0.02 else (3.4 if r0 > 0.008 else 1.6)):
            forks.append((x, z, heading + rnd.choice([-1, 1]) * rnd.uniform(0.4, 1.0), r * rnd.uniform(0.34, 0.66), length * (1 - u) * rnd.uniform(0.35, 0.8), i))
    rs.append(0.0008)
    xs, zs, rs = np.array(xs), np.array(zs), np.array(rs)
    for _ in range(3 if r0 > 0.02 else 1):
        for a in (xs, zs, rs):
            a[1:-1] = a[1:-1] * 0.5 + (a[:-2] + a[2:]) * 0.25
    rest = at(blur_tops, xs, zs)
    y = np.minimum(np.maximum(rest, at(tops, xs, zs)), rest + 0.035) + rs * 0.62
    # Stiff wood bridges the dips instead of following them.
    for _ in range(int(3 + r0 * 300)):
        y[1:-1] = np.maximum(y[1:-1], (y[:-2] + y[2:]) * 0.5 - 0.0004)
    y += np.maximum(0, np.sin(np.linspace(0, 1, len(y)) * 9 + r0 * 700)) * rs * 0.6
    if y0 is not None:
        k = min(4, len(y) - 1)
        y[:k] = np.linspace(y0, y[k], k + 1)[:k]
    path = np.column_stack([xs, y, zs])
    if len(path) > 3:
        tube(path, rs, 12 if r0 > 0.026 else (8 if r0 > 0.014 else (5 if r0 > 0.0075 else (4 if r0 > 0.005 else 3))), rnd.uniform(0.3, 0.8), rest)
    for fx, fz, fh, fr, fl, i in forks:
        root(fx, fz, fh, fr, max(fl, 0.12), depth - 1, y[min(i + 1, len(y) - 1)])


def roots():
    """A first set of roots, in a file of its own (roots.glb): they lie on the finished floor and nothing rests on
    them, so another set can take their place without touching anything else here."""
    global blur_tops
    blur_tops = blur(tops, 0.02)
    # As thick as an arm where they leave the pillar, fanned out over the tiles; then the lesser ones elsewhere.
    n, s = NORTH + PILLAR_PROUD + 0.01, SOUTH - PILLAR_PROUD - 0.01
    for x, z, h, r, l, up in [(5.80, n - 0.06, 2.80, 0.031, 1.05, 0.03), (6.21, n - 0.06, 0.40, 0.026, 0.55, 0.03), (6.13, n, 0.85, 0.034, 1.25, 0.05), (5.88, n, 2.20, 0.043, 1.60, 0.06), (6.05, n, 1.30, 0.040, 1.45, 0.09),
            (5.96, n, 1.75, 0.050, 1.80, 0.11),
            (5.80, s + 0.06, -2.85, 0.030, 1.10, 0.03), (6.20, s + 0.06, -0.35, 0.026, 0.9, 0.03), (6.12, s, -0.95, 0.036, 1.30, 0.05), (5.87, s, -2.35, 0.046, 1.70, 0.06), (6.03, s, -1.50, 0.036, 1.25, 0.09),
            (5.95, s, -1.95, 0.049, 1.75, 0.11),
            (1.75, n - 0.1, 0.6, 0.016, 0.7, None), (9.86, n, 1.9, 0.026, 1.0, 0.03), (10.1, n, 1.0, 0.020, 0.8, 0.02), (9.9, s, -1.9, 0.022, 0.9, 0.02), (14.3, n, 1.1, 0.024, 1.0, 0.03), (14.0, s, -2.0, 0.020, 0.8, 0.02)]:
        root(x, z, h, r, l, 3, None if up is None else float(at(tops, x, z)) + up)


def twigs():
    """Dead twigs, blown in with the leaves."""
    want = np.clip(bank_height(GX, GZ) * 40, 0, 1) + 0.05
    for x, z in scatter(want, 45):
        near = 1.4 < x < 7.0
        size = rnd.uniform(0.10, 0.34)
        ang = rnd.uniform(0, 6.283)
        k = 5
        u = np.linspace(-0.5, 0.5, k)
        bend = rnd.normal(0, 0.05) * size
        xs, zs = x + math.cos(ang) * u * size - math.sin(ang) * bend * (1 - 4 * u * u), z + math.sin(ang) * u * size + math.cos(ang) * bend * (1 - 4 * u * u)
        zs = np.clip(zs, NORTH + 0.01, SOUTH - 0.01)
        r = rnd.uniform(0.0016, 0.0042)
        y = at(tops, xs, zs)
        fit = np.polyfit(u, y, 1)
        line = np.polyval(fit, u)
        line += max(0, (y - line).max()) + r * 0.7
        tube(np.column_stack([xs, line, zs]), np.linspace(r, r * 0.45, k), 4 if near else 3, rnd.uniform(0.2, 0.9))
        for _ in range(rnd.integers(1, 4)):
            i = rnd.integers(1, k - 1)
            a2, l2 = ang + rnd.choice([-1, 1]) * rnd.uniform(0.4, 0.9), size * rnd.uniform(0.15, 0.4)
            v = np.linspace(0, 1, 3)
            tube(np.column_stack([xs[i] + np.cos(a2) * v * l2, line[i] + v * rnd.uniform(0, 0.012), np.clip(zs[i] + np.sin(a2) * v * l2, NORTH, SOUTH)]), np.linspace(r * 0.6, r * 0.25, 3), 3, rnd.uniform(0.2, 0.9))
    keep_wood("twigs")


def keep_wood(name):
    for c in range(8):
        if wood[c].count:
            debris.append(("%s_%d" % (name, c), "bark", wood[c]))
        wood[c] = Mesh()


def scatter(weight, count):
    """Random spots, as likely as `weight` says."""
    w = weight * ((GZ > NORTH + 0.005) & (GZ < SOUTH - 0.005) & (GX > 0.12) & (GX < 15.88))
    for px in PILLARS:
        w = w * ~((np.abs(GX - px) < PILLAR_WIDE / 2) & ((GZ < NORTH + PILLAR_PROUD) | (GZ > SOUTH - PILLAR_PROUD)))
    cum = np.cumsum(w.reshape(-1))
    at_ = np.searchsorted(cum, rnd.uniform(0, cum[-1], count))
    i, k = np.unravel_index(np.minimum(at_, w.size - 1), w.shape)
    return np.column_stack([X0 + (i + rnd.uniform(0, 1, count)) * CELL, Z0 + (k + rnd.uniform(0, 1, count)) * CELL])


# What grew nearby, cell by cell of leaves_diff.png: share of the fall, length in metres.
KINDS = [(0.27, 0.090), (0.20, 0.086), (0.13, 0.066), (0.08, 0.092), (0.09, 0.106), (0.14, 0.088), (0.04, 0.086), (0.05, 0.114)]


KINDS_ARE = ["beech", "rotten beech", "birch", "linden", "oak", "elm", "willow", "maple"]
fallen = []


def leaves(count, first=0.0, last=1.0):
    b = bank_height(GX, GZ)
    rim = blur((b > 0.004).astype(float), 0.10)
    busy = 0.5 + 0.7 * smooth(1.6, 2.4, GX) * (1 - smooth(6.8, 8.2, GX))
    clump = np.clip(0.5 + 0.9 * fbm(GX, GZ, 0.45, 2, 71), 0.05, 1.6)
    stray = blur((b > 0.004).astype(float), 0.28)
    # Single leaves on the mud of the mounds, drifts where the walls are bare.
    want = (np.clip(b / 0.012, 0, 1) * 0.95 * (0.6 + 0.4 * clump) + rim * 0.34 * clump + stray * 0.26 * clump ** 2 + 0.024 * clump ** 2
        + 0.10 * np.clip(blur(wood_mask, 0.03), 0, 1)) * busy * (1 - 0.30 * torn(GX, GZ))
    spots = scatter(want, count)
    deep = at(b, spots[:, 0], spots[:, 1])
    kinds = rnd.choice(8, count, p=np.array([k[0] for k in KINDS]) / sum(k[0] for k in KINDS))
    rows = []
    for n, (x, z) in enumerate(spots):
        age = first + (last - first) * n / count      # 0 fell first and lies deepest
        kind = int(kinds[n])
        if age < 0.45 and rnd.random() < 0.45:
            kind = 1
        size = KINDS[kind][1] * rnd.uniform(0.72, 1.22)
        yaw = rnd.uniform(0, 6.283)
        w = max(int(size * 0.36 / CELL), 2)
        i, k = int((x - X0) / CELL), int((z - Z0) / CELL)
        s = np.s_[max(i - w, 0):min(i + w + 1, NX), max(k - w, 0):min(k + w + 1, NZ)]
        t = tops[s]
        px, pz = GX[s] - x, GZ[s] - z
        a, c = px * math.cos(yaw) + pz * math.sin(yaw), -px * math.sin(yaw) + pz * math.cos(yaw)
        foot = (a / (size * 0.27)) ** 2 + (c / (size * 0.42)) ** 2 < 1
        if foot.sum() < 6:
            continue
        # A plane through what is under it, then as far up as it needs to clear most of that.
        m = np.column_stack([px[foot], pz[foot], np.ones(foot.sum())])
        fit = np.linalg.lstsq(m, t[foot], rcond=None)[0]
        over = t[foot] - m @ fit
        in_bank = deep[n] > 0.006
        level = float(at(water, x, z))
        y = fit[2] + np.quantile(over, 0.85) + 0.0012
        wet = float(min(at(damp, x, z) * 2, 1))
        afloat = y < level + 0.001
        loose = 0.0 if afloat else (1.0 if in_bank else 0.35 * (1 - 0.6 * wet))
        if afloat:
            # Half sunk: one side under, the rest curling out of it.
            fit[:2] = rnd.normal(0, 0.05, 2)
            y, wet = level - rnd.uniform(0.0005, 0.0055), 1.0
        lean = rnd.normal(0, 0.30 * loose + 0.015, 2)
        slope = np.clip(fit[:2], -0.8, 0.8) + lean
        y += np.abs(lean).max() * size * 0.16
        nor = np.array([-slope[0], 1.0, -slope[1]])
        nor /= np.linalg.norm(nor)
        dry = 1 - 0.75 * wet
        curl = float(np.clip(rnd.normal(0.25, 0.85), -1.1, 2.0)) * (0.35 + 0.65 * loose) * (0.55 + 0.45 * dry)
        fold = abs(float(rnd.normal(0.30, 0.28))) * (0.4 + 0.6 * loose) * (0.5 + 0.5 * dry)
        if rnd.random() < 0.38:
            nor_flip = 1.0          # lies face down
        else:
            nor_flip = 0.0
        rows.append([x, y, z, *nor, yaw / 6.283185, size, kind / 8 + 1 / 16, (np.clip(curl, -1.5, 2.5) + 1.5) / 4, min(fold, 1.2) / 1.2, 1.0, wet, nor_flip])
        plane = m @ fit
        lift = np.where(np.abs(t[foot] - plane) < 0.02, plane + (y - fit[2]) + 0.0022 * loose, t[foot])
        t[foot] = np.maximum(t[foot], np.minimum(lift, t[foot] + 0.009))
        leaf_mask[s] = np.maximum(leaf_mask[s], foot * (0.65 if in_bank else 1.0))
    fallen.extend(rows)


def settle():
    rows = np.array(fallen)
    # Light only gets to the ones on top.
    over = blur(tops, 0.018)
    rows[:, 11] = np.clip(np.exp(-np.clip(at(over, rows[:, 0], rows[:, 2]) - rows[:, 1] + 0.001, 0, 1) / 0.0085), 0.22, 1)
    alone = [(float(np.sort(np.hypot(rows[:, 0] - r[0], rows[:, 2] - r[2]))[1]), r) for r in rows if 2.8 < r[0] < 8 and 5.4 < r[2] < 7.2 and r[1] > float(at(water, r[0], r[2])) + 0.002]
    for near, r in sorted(alone, key=lambda v: -v[0])[:12]:
        notes.append(("leaf", KINDS_ARE[int(r[8] * 8)], round(r[0], 2), round(r[2], 2), "face down" if r[13] else "", "wet %.1f" % r[12]))
    for c in range(8):
        r = rows[np.clip((rows[:, 0] // CHUNK).astype(int), 0, 7) == c]
        # uv: turn and size, both 0..1; colour: which leaf, curl, fold, shade. How wet, and which face is up, ride on the turn.
        flag = np.round(r[:, 12] * 7) + 8 * r[:, 13]
        uv = np.column_stack([r[:, 6], r[:, 7] * 4 + 0])
        debris.append(("leaves_%d" % c, "points", (r[:, :3], r[:, 3:6], np.column_stack([flag + np.clip(uv[:, 0], 0, 0.999), r[:, 7]]), r[:, 8:12])))
    print("leaves", len(rows), "in 2 m lengths:", [int((rows[:, 0] // 2 == c).sum()) for c in range(8)])


def crumbs(count):
    """What the walls and broken tiles have shed: plaster, flakes of paint, chips of stone."""
    b = bank_height(GX, GZ)
    d = np.minimum(GZ - NORTH, SOUTH - GZ)
    patchy = np.clip(fbm(GX, GZ * 0.3, 0.7, 2, 77) + 0.35, 0, 1.4)
    door = np.zeros((NX, NZ), bool)
    for doors, near in ((DOORS_N, GZ < MIDDLE), (DOORS_S, GZ >= MIDDLE)):
        for d0, d1 in doors:
            door |= (GX > d0) & (GX < d1) & near
    want = np.exp(-d / 0.11) * patchy * np.where(door, 0.12, 1) * np.where(b > 0.02, 0.25, 1) + 0.004
    for x, z in MISSING:
        want += 0.35 * np.exp(-((GX - x) ** 2 + (GZ - z) ** 2) / 0.03)
    spots = scatter(want, count)
    spots = spots[at(tops, spots[:, 0], spots[:, 1]) > at(water, spots[:, 0], spots[:, 1])]
    count = len(spots)
    size = 0.0035 + 0.030 * rnd.random(count) ** 3.6
    kind = rnd.choice([0, 1, 2], count, p=[0.55, 0.27, 0.18])     # plaster, paint, stone
    y = at(tops, spots[:, 0], spots[:, 1])
    squash = np.where(kind == 1, 0.06, rnd.uniform(0.35, 0.8, count))
    tilt = rnd.normal(0, 0.16, (count, 2))
    nor = np.column_stack([tilt[:, 0], np.ones(count), tilt[:, 1]])
    nor /= np.linalg.norm(nor, axis=1, keepdims=True)
    size = np.where(kind == 1, size * 1.3, size)
    p = np.column_stack([spots[:, 0], y + size * squash * 0.25, spots[:, 1]])
    for c in range(8):
        k = np.clip((p[:, 0] // CHUNK).astype(int), 0, 7) == c
        col = np.column_stack([kind[k] / 3 + 1 / 6, squash[k], rnd.random(k.sum()), np.clip(0.55 + 3 * np.minimum(p[k, 2] - NORTH, SOUTH - p[k, 2]), 0.5, 1)])
        debris.append(("crumbs_%d" % c, "points", (p[k], nor[k], np.column_stack([rnd.random(k.sum()), size[k]]), col)))
    for x, y_, z in p[size > 0.008]:
        i, j = int((x - X0) / CELL), int((z - Z0) / CELL)
        leaf_mask[max(i - 1, 0):i + 2, max(j - 1, 0):j + 2] = 1


LOWEST = -0.032            # where the scale of the water level in the map starts; it spans 4 cm


def water_maps():
    """Where the water stands and how far the damp has crept out of it."""
    level = np.full((NX, NZ), LOWEST)
    over = np.full((NX, NZ), -0.05)            # water above the ground as if it had no tiles: this draws the outline
    face = ground(GX, GZ)
    ragged = 0.0016 * fbm(GX, GZ, 0.20, 3, 51)
    wet = np.zeros((NX, NZ))
    for b in BASINS:
        rim = [float(ground(b[0] + b[2] * 1.02 * math.cos(a), b[1] + b[3] * 1.02 * math.sin(a))) for a in np.linspace(0, 6.283, 24, endpoint=False)]
        stands = float(np.quantile(rim, 0.3)) - b[5]
        r = radius(GX, GZ, b)
        out = np.maximum(r - 1.15, 0) * (b[2] + b[3]) * 0.5
        level = np.maximum(level, stands - out * 0.035)
        over = np.maximum(over, np.where(r < 1.7, stands - face + ragged, -0.05))
        wet = np.maximum(wet, 1 - smooth(0.0, 0.42, out + 0.10 * fbm(GX, GZ, 0.22, 2, 41)))
    for b in HOLLOWS:
        r = radius(GX, GZ, b, 0.3)
        out = np.maximum(r - 1.05, 0) * (b[2] + b[3]) * 0.5
        level = np.maximum(level, float(ground(b[0], b[1])) - b[4] * 0.52 - out * 0.05)
        wet = np.maximum(wet, 1 - smooth(0.05, 0.55, out + 0.12 * fbm(GX, GZ, 0.2, 2, 47)))
    wet = np.maximum(wet, 0.62 * torn(GX, GZ))
    lane = np.exp(-((GZ - MIDDLE + 0.2 * fbm(GX, GZ * 0, 2.5, 2, 43)) / 0.85) ** 4)
    wet = np.maximum(wet, lane * smooth(-0.15, 0.45, fbm(GX, GZ, 0.85, 3, 45) + 0.40 * np.exp(-((GX - 4.4) / 1.5) ** 2)) * 0.8)
    for b in HOLLOWS:
        r = radius(GX, GZ, b, 0.3)
        over = np.maximum(over, np.where(r < 1.25, 0.004 - 0.012 * np.clip(r - 0.9, 0, 1) + ragged, -0.05))
    # One channel holds both: up to a half how damp the stone is, past that how deep the water, from 2 mm short of it.
    wet = np.maximum(wet, np.exp(-np.clip(-0.002 - over, 0, 1) / 0.0022))
    return level, np.where(over > -0.002, 0.5 + 0.5 * np.clip((over + 0.002) / 0.012, 0, 1), 0.5 * np.clip(wet, 0, 0.995))


def save_map():
    b = bank_height(GX, GZ) * ((GZ > NORTH - 0.03) & (GZ < SOUTH + 0.03))
    soil = np.clip(np.maximum(blur((b > 0.003).astype(float), 0.07) * 1.15, np.maximum(0.85 * smooth(0.1, 0.75, torn(GX, GZ)), np.clip(blur(wood_mask, 0.028) * 1.25, 0, 0.9))) + 0.35 * np.exp(-np.abs(np.minimum(GZ - NORTH, SOUTH - GZ)) / 0.10), 0, 1)
    under = np.clip(blur(leaf_mask * (b < 0.012), 0.007), 0, 1)
    woody = np.clip(blur(wood_mask, 0.010) * 1.3, 0, 1)
    wall = 0.72 + 0.28 * smooth(0.0, 0.38, np.minimum(GZ - NORTH, SOUTH - GZ))
    shade = (1 - 0.62 * under) * (1 - 0.7 * woody) * (1 - 0.55 * np.clip(blur(b, 0.035) / 0.02, 0, 1)) * wall
    out = np.stack([np.clip((water - LOWEST) / 0.04, 0, 1), np.clip(damp, 0, 1), np.clip(shade, 0, 1), soil], -1)
    # 5 mm down to 7.8 mm.
    w, h = 2048, 436
    i = ((np.arange(w) + 0.5) / w * NX).astype(int)
    k = ((np.arange(h) + 0.5) / h * NZ).astype(int)
    img = (out[np.ix_(i, k)].transpose(1, 0, 2) * 255 + 0.5).astype(np.uint8)
    raw = np.concatenate([np.zeros((h, 1), np.uint8), img.reshape(h, -1)], 1).tobytes()
    data = b"\x89PNG\r\n\x1a\n"
    for tag, body in ((b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)), (b"IDAT", zlib.compress(raw, 9)), (b"IEND", b"")):
        data += struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body))
    with open(os.path.join(TEX, "floor_map.png"), "wb") as f:
        f.write(data)
    under_water = (water - tops > 0.0002) & (b < 0.004)
    print("under water: %.2f m2, deepest %.1f mm; highest tile %.1f mm" % (under_water.sum() * CELL * CELL, float(((water - tops) * under_water).max()) * 1000, 1000 * float(max(m.arrays()[0][:, 1].max() for m in floor_parts))))


holes = tiles()
bed(holes)
print("tiles: %d pieces, %d tiles broken, %d gone" % (pieces, broken, len(holes)))
thresholds()
water, damp = water_maps()
banks()
leaves(3900, 0.0, 0.55)
stones([(5.45, 5.02, 0.20, 17, 0.13), (6.35, 5.0, 0.18, 9, 0.11), (5.5, 7.58, 0.20, 15, 0.13), (6.45, 7.6, 0.18, 9, 0.11), (5.35, 5.5, 0.27, 14, 0.055), (6.5, 7.05, 0.24, 11, 0.055),
    (10.2, 4.95, 0.3, 7, 0.09), (9.8, 7.65, 0.3, 6, 0.08), (2.7, 4.95, 0.5, 6, 0.07), (14.4, 5.0, 0.3, 8, 0.10), (15.5, 6.6, 0.3, 14, 0.13)])
twigs()
leaves(3000, 0.55, 1.0)
settle()
crumbs(1300)
save_map()
out = []
for c, m in enumerate(floor_parts):
    p, n, uv, col, t = m.arrays()
    out.append(("floor_%d" % c, "floor", p, n, uv, col, t))
print("floor triangles", [len(m[6]) for m in out], sum(len(m[6]) for m in out))
write_glb(os.path.join(MODELS, "floor.glb"), out)


def ship(path):
    out = []
    for name, mat, m in debris:
        if mat == "points":
            out.append((name, mat, *m, None))
        else:
            p, n, uv, col, t = m.arrays()
            out.append((name, mat, p, n, uv, col, t))
    kinds = sorted({m[0].split("_")[0] for m in out if m[6] is not None})
    print(path, "triangles", {k: sum(len(m[6]) for m in out if m[0].startswith(k)) for k in kinds})
    write_glb(os.path.join(MODELS, path), out)
    debris.clear()


ship("debris.glb")
roots()
keep_wood("roots")
ship("roots.glb")

for n in notes:
    print("look:", *n)
