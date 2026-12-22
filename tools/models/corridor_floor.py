"""The corridor's floor and everything that has ended up on it, as real geometry.

    blender -b --factory-startup -P tools/models/corridor_floor.py

Writes assets/models/own/corridor/floor.glb (tiles, the bed they lie in, stone thresholds: eight 2 m lengths),
debris.glb (soil banks, roots and twigs, and where every leaf and crumb lies, as points) and
assets/textures/corridor_floor/floor_map.png (r water level, g damp, b shade under things, a spilled soil).

All numbers are metres in GODOT's axes: x along the corridor, y up, z across. In the order it happened: the ground
sank, tiles tipped and broke, soil and leaves banked up, roots came through, more leaves fell. Each step lands on
the height map the one before it left, so leaves lie on roots, roots lie on tiles and water finds the low places.
"""
import json
import math
import os
import struct
import zlib

import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MODELS = os.path.join(ROOT, "assets", "models", "own", "corridor")
TEX = os.path.join(ROOT, "assets", "textures", "corridor_floor")
os.makedirs(MODELS, exist_ok=True)
rnd = np.random.default_rng(1964)

X0, X1, Z0, Z1 = 0.0, 16.0, 5.5, 8.0          # the height map covers this
NORTH, SOUTH = 5.6, 7.9                        # faces of the walls
CELL = 0.005
NX, NZ = int(round((X1 - X0) / CELL)), int(round((Z1 - Z0) / CELL))
CHUNK = 2.0
DOORS_N = [(2.4, 3.6), (6.2, 9.8), (12.5, 13.6)]
DOORS_S = [(2.5, 4.5), (11.0, 12.1)]
# Where the ground has sunk: x, z, radius x, radius z, how deep, how far below the rim the water stands.
# The first five are the puddles the game knows about (src/world/hero_floor.gd); the rest are only films.
BASINS = [(7.6, 6.8, 1.05, 0.80, 0.0095, 0.0016), (13.75, 6.95, 0.80, 0.50, 0.0085, 0.0016), (13.15, 7.6, 0.75, 0.42, 0.0075, 0.0014),
    (3.95, 7.14, 0.66, 0.36, 0.0125, 0.0008), (3.75, 6.33, 0.46, 0.27, 0.0105, 0.0008),
    (5.45, 6.80, 0.62, 0.27, 0.0085, 0.0008), (10.35, 6.72, 0.60, 0.30, 0.0050, 0.0014), (1.9, 6.9, 0.45, 0.35, 0.0050, 0.0014),
    (11.7, 7.15, 0.40, 0.25, 0.0050, 0.0014), (15.1, 6.6, 0.35, 0.3, 0.0050, 0.0014)]
MISSING = [(4.45, 7.55), (9.25, 7.25), (11.35, 6.05), (2.05, 6.05)]
# x, z of the tile, how far it slid, turn in degrees, tip in degrees (across x, across z), lift
SLID = [(4.75, 7.25, -0.055, 0.075, 7.0, 0.6, 1.5, 0.0030), (2.35, 6.05, -0.07, 0.02, -6.0, 1.3, 0.3, 0.0025), (9.25, 6.95, 0.03, 0.06, 5.0, 0.2, 1.7, 0.0030)]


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


def radius(x, z, b, rough=0.22):
    return np.hypot((x - b[0]) / b[2], (z - b[1]) / b[3]) + fbm(x, z, 0.5, 2, 61) * rough


def ground(x, z):
    """The face of the tiles if none had tipped."""
    y = -0.0036 + 0.0022 * fbm(x, z, 1.7, 2, 3)
    for b in BASINS:
        y = y - b[4] * (1 - smooth(0.25, 1.25, radius(x, z, b)))
    return y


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
    lost = rnd.integers(0, 4) if rnd.random() < (0.02 if plain else 0.09) else -1
    pts, bevel = [], []
    for s in range(4):
        a, b = c[s], c[(s + 1) % 4]
        d = (b - a) / np.linalg.norm(b - a)
        long = np.linalg.norm(b - a)
        n = np.array([-d[1], d[0]])
        if s == lost:
            r1, r2 = rnd.uniform(0.02, 0.075, 2)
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
        marks = [] if plain else sorted(rnd.uniform(0.15, 0.85, rnd.integers(1, 3)))
        for u in marks:
            pts.append(a + d * long * u + n * abs(rnd.normal(0, 0.0007)))
            bevel.append(rnd.uniform(0.0035, 0.0075))
        if not plain and rnd.random() < 0.30:
            u, w, deep = rnd.uniform(0.15, 0.85), rnd.uniform(0.006, 0.02), rnd.uniform(0.003, 0.011)
            pts += [a + d * (long * u - w), a + d * (long * u - w * 0.2) + n * deep, a + d * (long * u + w * 0.5) + n * deep * 0.7, a + d * (long * u + w)]
            bevel += [0.004, 0.009, 0.008, 0.004]
            order = len(pts) - 4 - len(marks)
            tail = sorted(range(order, len(pts)), key=lambda i: float((pts[i] - a) @ d))
            pts[order:], bevel[order:] = [pts[i] for i in tail], [bevel[i] for i in tail]
    return np.array(pts), np.array(bevel)


def cut(poly):
    """One jagged crack across a piece: from somewhere on its rim to somewhere far round it."""
    seg = np.linalg.norm(np.roll(poly, -1, 0) - poly, axis=1)
    run = np.concatenate([[0], np.cumsum(seg)])
    size = math.sqrt(abs(area(poly)))
    for _ in range(30):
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
        side = np.array([-(b - a)[1], (b - a)[0]]) / far
        k = max(2, int(far / 0.042))
        bow = rnd.normal(0, 0.05) * far
        path = []
        for i in range(1, k + 1):
            u = (i + rnd.uniform(-0.25, 0.25)) / (k + 1)
            path.append(a + (b - a) * u + side * (bow * math.sin(math.pi * u) + rnd.normal(0, 0.0065)))
        path = np.array(path)
        if not inside(inset(poly, 0.004)[0], path[:, 0], path[:, 1]).all():
            continue
        n = len(poly)
        one = [poly[i % n] for i in range(ia + 1, (ib if ib > ia else ib + n) + 1)]
        two = [poly[i % n] for i in range(ib + 1, (ia if ia > ib else ia + n) + 1)]
        p1 = tidy(np.array([a] + one + [b] + list(path[::-1])))
        p2 = tidy(np.array([b] + two + [a] + list(path)))
        if len(p1) > 3 and len(p2) > 3 and min(abs(area(p1)), abs(area(p2))) > 0.0011:
            return p1, p2
    return None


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
    p = np.concatenate([np.column_stack([top[:, 0], y_in, top[:, 1]]), np.column_stack([poly[:, 0], y_out, poly[:, 1]]), np.column_stack([poly[:, 0], y_out - deep, poly[:, 1]])])
    side = np.column_stack([-out[:, 0], np.zeros(n), -out[:, 1]])
    nor = np.concatenate([np.tile(up, (n, 1)) + side * 0.12, side * 0.85 + up * 0.55, side + up * 0.05])
    c, s = math.cos(spin), math.sin(spin)
    q = np.concatenate([top, poly, poly + out * -0.008]) - mid
    uv = np.column_stack([q[:, 0] * c - q[:, 1] * s, q[:, 0] * s + q[:, 1] * c]) / 1.2 + shift
    col = np.ones((3 * n, 4))
    col[:, 0] = tone
    col[:, 1] = np.concatenate([np.ones(n), np.full(n, 0.55), np.zeros(n)])
    col[:, 2] = np.tile(fracture, 3)
    tri = [tuple(t) for t in tessellate_polygon([[Vector((a, b, 0)) for a, b in top]])]
    for i in range(n):
        k = (i + 1) % n
        for r in (0, n):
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


# How much has banked up along each wall, 0..1. Nothing stays in a doorway; most lies past the first doors.
SIDE_N = [(0, .5), (1.3, .45), (1.7, .7), (2.2, .75), (2.42, .12), (3.55, .10), (3.8, .62), (4.4, .95), (5.3, 1.0), (6.0, .95), (6.35, .25), (7.2, .06), (9.0, .08), (9.75, .25), (10.1, .6),
    (10.9, .7), (11.8, .35), (12.4, .3), (12.6, .02), (13.5, .02), (13.8, .4), (14.6, .7), (16, .8)]
SIDE_S = [(0, .35), (1.2, .5), (1.8, .4), (2.35, .3), (2.55, .05), (4.35, .06), (4.7, .7), (5.2, 1.0), (6.1, .95), (6.8, .6), (7.7, .32), (8.6, .5), (9.4, .7), (10.3, .4), (10.9, .1), (12.1, .05),
    (12.4, .3), (13.1, .12), (14.0, .4), (15.0, .6), (16, .7)]
KEPT_CLEAR = [(5.2, 5.84, 0.16), (0.68, 7.5, 0.35), (9.35, 7.6, 0.25), (6.1, 7.5, 0.09), (12.9, 5.9, 0.09), (4.15, 5.75, 0.12)]


def bank_height(x, z):
    """Leaf mould banked against the walls, above the tiles. 0 = none."""
    best = np.zeros(np.shape(x))
    for table, d, seed in ((SIDE_N, z - (NORTH - 0.03), 81), (SIDE_S, (SOUTH + 0.03) - z, 91)):
        much = run_of(table, x)
        wide = (0.10 + 0.66 * much) * (1 + 0.42 * fbm(x, z * 0.6, 0.62, 3, seed))
        high = 0.012 + 0.062 * much
        k = np.clip(1 - d / np.maximum(wide, 0.03), 0, 1)
        h = high * k ** 1.25 * (1 + 0.55 * fbm(x, z, 0.24, 3, seed + 5))
        best = np.maximum(best, np.where(much > 0.04, h, 0))
    for cx, cz, r in KEPT_CLEAR:
        best = best * (0.35 + 0.65 * smooth(0.5, 1.5, np.hypot(x - cx, z - cz) / r))
    return best


def tiles():
    global broken
    xs = [0.03] + [0.4 + 0.3 * i for i in range(52)] + [15.97]
    zs = [5.56, 5.9, 6.2, 6.5, 6.8, 7.1, 7.4, 7.7, 7.94]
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
            steady = 0.7 if any(radius(cx, cz, b, 0.0) < 0.9 for b in BASINS) else 1.0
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
            chance = 0.03 if plain else (0.36 if in_pool or 2.0 < cx < 7.0 else 0.22)
            if slid is not None or rnd.random() > chance:
                lay(poly, bevel, plane, tone, spin, shift, np.zeros(len(poly)))
                continue
            broken += 1
            parts = [poly]
            for _ in range(rnd.choice([1, 2, 2, 3, 4, 5])):
                parts.sort(key=lambda q: -abs(area(q)))
                got = cut(parts[0])
                if got is not None:
                    parts = list(got) + parts[1:]
            old = np.concatenate([poly, poly[:1]])
            for part in parts:
                # Its rim is old where it is the tile's own edge, sharp and fresh along the crack.
                seg = old[1:] - old[:-1]
                rel = part[:, None] - old[None, :-1]
                u = np.clip((rel * seg).sum(2) / np.maximum((seg * seg).sum(1), 1e-9), 0, 1)
                near = np.linalg.norm(rel - seg * u[..., None], axis=2).min(1)
                fresh = (near > 0.0012).astype(float)
                part = inset(part, np.where(fresh > 0, rnd.uniform(0.0008, 0.0026), 0.0002))[0]
                m = part.mean(0)
                small = abs(area(part)) < 0.012
                if small and rnd.random() < 0.10:
                    continue
                turn = rnd.normal(0, 0.012 if small else 0.004)
                rot = np.array([[math.cos(turn), -math.sin(turn)], [math.sin(turn), math.cos(turn)]])
                part = (part - m) @ rot.T + m + (m - (cx, cz)) * rnd.uniform(0, 0.014)
                sink = abs(rnd.normal(0, 0.0024 if small else 0.0013))
                own = plane.copy()
                own[0] = plane[0] + plane[1] * (m[0] - plane[3]) + plane[2] * (m[1] - plane[4]) - sink
                own[1] += rnd.normal(0, 0.018 if small else 0.009)
                own[2] += rnd.normal(0, 0.018 if small else 0.009)
                own[3], own[4] = m
                y = own[0] + own[1] * (part[:, 0] - m[0]) + own[2] * (part[:, 1] - m[1])
                own[0] -= max(0.0, float(y.max()) - 0.0058)
                lay(part, np.where(fresh > 0, rnd.uniform(0.0012, 0.0024), rnd.uniform(0.004, 0.007)), own, tone, spin, shift + (m - (cx, cz)) @ np.array([[math.cos(spin), math.sin(spin)], [-math.sin(spin), math.cos(spin)]]) / 1.2, fresh)
    return holes


def bed_height(x, z):
    return ground(x, z) - 0.0066 + 0.0026 * fbm(x, z, 0.33, 2, 21)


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
    xs = np.concatenate([[0.02, 0.1], 0.1 + 0.15 * np.arange(1, 106), [15.98]])
    zs = np.array([5.5, 5.6, 5.75, 5.9, 6.05, 6.2, 6.35, 6.5, 6.65, 6.8, 6.95, 7.1, 7.25, 7.4, 7.55, 7.7, 7.9, 8.0])
    p, n, quad, mids = patch(xs, zs, bed_height)
    for x0, x1, z0, z1 in holes:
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
    for doors, zc in ((DOORS_N, 5.5), (DOORS_S, 8.0)):
        for d0, d1 in doors:
            count = max(1, int(round((d1 - d0) / 1.1)))
            for s in range(count):
                a = d0 - 0.03 + (d1 - d0 + 0.06) * s / count + 0.0015
                b = d0 - 0.03 + (d1 - d0 + 0.06) * (s + 1) / count - 0.0015
                stations = np.sort(np.concatenate([[a, a + 0.004, b - 0.004, b], np.linspace(a, b, 12)[1:-1] + rnd.uniform(-0.02, 0.02, 10)]))
                half = 0.119
                sink, lean = rnd.uniform(0, 0.0018), rnd.normal(0, 0.0012)
                rows = []
                for i, x in enumerate(stations):
                    u = (x - d0) / (d1 - d0)
                    step = math.exp(-((u - 0.5) / 0.30) ** 2)
                    top = 0.0172 - sink + lean * (x - a) / (b - a) - 0.0042 * step - (0.004 if i in (0, len(stations) - 1) else 0)
                    chip = [max(0.0, rnd.normal(-0.006, 0.006)) for _ in range(2)]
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
                uv = np.column_stack([flat[:, 0] - a, flat[:, 2] - zc]) / 1.2 + rnd.uniform(0, 1, 2)
                floor_parts[chunk_of((a + b) / 2)].add(flat, nor, uv, col, np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]))
                near = (GX > a) & (GX < b) & (np.abs(GZ - zc) < half)
                tops[near] = np.maximum(tops[near], 0.0145)


# ---------------------------------------------------------------- what came later

debris = []          # (name, material, Mesh)


def banks():
    step = 0.05
    xs = np.arange(0.05, 15.96, step)
    zs = np.arange(5.57, 7.94, step)
    gx, gz = np.meshgrid(xs, zs, indexing="ij")
    jx, jz = rnd.uniform(-0.013, 0.013, gx.shape), rnd.uniform(-0.013, 0.013, gx.shape)
    jz[:, [0, -1]] = 0
    gx, gz = gx + jx, gz + jz
    h = bank_height(gx, gz)
    lump = 0.006 * fbm(gx, gz, 0.09, 2, 33) * np.clip(h / 0.02, 0, 1)
    y = np.where(h > 0.0005, ground(gx, gz) + h + lump - 0.0035, ground(gx, gz) - 0.012)
    e = 0.02
    f = lambda a, b: bank_height(a, b) + ground(a, b) + 0.006 * fbm(a, b, 0.09, 2, 33) * np.clip(bank_height(a, b) / 0.02, 0, 1)
    nor = np.stack([-(f(gx + e, gz) - f(gx - e, gz)) / (2 * e), np.ones_like(gx), -(f(gx, gz + e) - f(gx, gz - e)) / (2 * e)], -1)
    idx = np.arange(gx.size).reshape(gx.shape)
    quad = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    quad = quad[h.reshape(-1)[quad].max(1) > 0.003]
    p = np.stack([gx, y, gz], -1).reshape(-1, 3)
    col = np.stack([np.clip(h / 0.05, 0, 1), np.clip(0.5 + 0.5 * fbm(gx, gz, 0.4, 2, 35), 0, 1), np.zeros_like(h), np.ones_like(h)], -1).reshape(-1, 4)
    which = (p[quad].mean(1)[:, 0] // CHUNK).astype(int).clip(0, 7)
    for c in range(8):
        q = quad[which == c]
        if not len(q):
            continue
        used, inv = np.unique(q, return_inverse=True)
        inv = inv.reshape(-1, 4)
        m = Mesh()
        m.add(p[used], nor.reshape(-1, 3)[used], p[used][:, [0, 2]], col[used], np.concatenate([inv[:, [0, 1, 2]], inv[:, [0, 2, 3]]]))
        debris.append(("soil_%d" % c, "soil", m))
    high = bank_height(GX, GZ)
    tops[:] = np.where(high > 0.004, np.maximum(tops, ground(GX, GZ) + high - 0.0035), tops)


wood = [Mesh() for _ in range(8)]
wood_mask = np.zeros((NX, NZ))


def tube(path, radii, sides, tone):
    path = np.asarray(path)
    along = np.gradient(path, axis=0)
    along /= np.maximum(np.linalg.norm(along, axis=1, keepdims=True), 1e-9)
    right = np.cross(along, [0, 1, 0])
    right /= np.maximum(np.linalg.norm(right, axis=1, keepdims=True), 1e-6)
    up = np.cross(right, along)
    a = np.linspace(0, 2 * math.pi, sides + 1)
    ring = right[:, None] * np.cos(a)[None, :, None] + up[:, None] * np.sin(a)[None, :, None]
    lumpy = 1 + rnd.normal(0, 0.09, (len(path), sides + 1))
    lumpy[:, -1] = lumpy[:, 0]
    p = path[:, None] + ring * (radii[:, None] * lumpy)[..., None]
    dist = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    uv = np.stack([np.broadcast_to(a / 6.283, p.shape[:2]), np.broadcast_to(dist[:, None], p.shape[:2])], -1)
    idx = np.arange(len(path) * (sides + 1)).reshape(len(path), sides + 1)
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    col = np.ones((idx.size, 4))
    col[:, 0] = tone
    wood[chunk_of(path[:, 0].mean())].add(p, ring, uv, col, np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]))
    # It takes up room for whatever falls next.
    for (x, y, z), r in zip(path, radii):
        w = max(int(r * 1.3 / CELL), 1)
        i, k = int((x - X0) / CELL), int((z - Z0) / CELL)
        s = np.s_[max(i - w, 0):i + w + 1, max(k - w, 0):k + w + 1]
        tops[s] = np.maximum(tops[s], y + r * 0.6)
        wood_mask[s] = np.maximum(wood_mask[s], min(1.0, r / 0.006))


def root(x, z, heading, r0, length, depth, y0=None):
    """It feels its way along the ground, thins, forks, and lies on whatever is there."""
    step = 0.034 if r0 > 0.008 else 0.045
    n = max(int(length / step), 4)
    turn, xs, zs, rs = 0.0, [x], [z], []
    forks = []
    for i in range(n):
        u = i / n
        r = r0 * (1 - u) ** 0.75 + 0.0013
        rs.append(r * (1 + 0.10 * math.sin(i * 1.7 + r0 * 900)))
        turn = turn * 0.72 + rnd.normal(0, 0.16)
        heading += turn * 0.55
        x, z = x + math.cos(heading) * step, z + math.sin(heading) * step
        z = min(max(z, NORTH + 0.02), SOUTH - 0.02)
        xs.append(x)
        zs.append(z)
        if depth > 0 and u > 0.12 and rnd.random() < (0.17 if r0 > 0.008 else 0.10):
            forks.append((x, z, heading + rnd.choice([-1, 1]) * rnd.uniform(0.45, 1.05), r * rnd.uniform(0.5, 0.75), length * (1 - u) * rnd.uniform(0.35, 0.75), i))
    rs.append(0.0008)
    xs, zs, rs = np.array(xs), np.array(zs), np.array(rs)
    rest = at(blur_tops, xs, zs)
    y = np.maximum(rest, at(tops, xs, zs)) + rs * 0.55
    # Stiff wood bridges the dips instead of following them.
    for _ in range(6):
        y[1:-1] = np.maximum(y[1:-1], (y[:-2] + y[2:]) * 0.5 - 0.0004)
    y += np.maximum(0, np.sin(np.linspace(0, 1, len(y)) * 9 + r0 * 700)) * r0 * 0.5
    if y0 is not None:
        y[:4] = np.linspace(y0, y[3], 4)
    path = np.column_stack([xs, y, zs])
    if len(path) > 3:
        tube(path, rs, 7 if r0 > 0.014 else (5 if r0 > 0.007 else (4 if r0 > 0.0045 else 3)), rnd.uniform(0.3, 0.8))
    for fx, fz, fh, fr, fl, i in forks:
        root(fx, fz, fh, fr, max(fl, 0.10), depth - 1, y[min(i + 1, len(y) - 1)])


def roots():
    global blur_tops
    blur_tops = blur(tops, 0.02)
    n, s = NORTH + 0.05, SOUTH - 0.05
    for x, z, h, r, l in [(4.55, n, 1.35, 0.030, 1.15), (5.35, n, 1.95, 0.036, 1.45), (5.75, n, 1.25, 0.024, 1.0), (4.25, n, 0.7, 0.017, 0.8), (6.0, n, 2.4, 0.018, 0.9),
            (5.15, s, -2.05, 0.027, 1.10), (5.85, s, -2.35, 0.034, 1.40), (6.4, s, -1.8, 0.022, 0.95), (5.4, s - 0.05, -1.1, 0.016, 0.8),
            (1.75, n, 0.6, 0.015, 0.6), (10.3, n, 1.2, 0.024, 0.9), (10.8, n, 1.9, 0.016, 0.7), (9.3, s, -1.4, 0.020, 0.8), (14.3, n, 1.1, 0.022, 0.9), (15.2, s, -2.0, 0.019, 0.8)]:
        root(x, z, h, r, l, 3)
    # Dead twigs, blown in with the leaves.
    want = np.clip(bank_height(GX, GZ) * 40, 0, 1) + 0.05
    for x, z in scatter(want, 60):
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
    for c in range(8):
        if wood[c].count:
            debris.append(("wood_%d" % c, "bark", wood[c]))


def scatter(weight, count):
    """Random spots, as likely as `weight` says."""
    w = weight * ((GZ > NORTH + 0.005) & (GZ < SOUTH - 0.005) & (GX > 0.12) & (GX < 15.88))
    cum = np.cumsum(w.reshape(-1))
    at_ = np.searchsorted(cum, rnd.uniform(0, cum[-1], count))
    i, k = np.unravel_index(np.minimum(at_, w.size - 1), w.shape)
    return np.column_stack([X0 + (i + rnd.uniform(0, 1, count)) * CELL, Z0 + (k + rnd.uniform(0, 1, count)) * CELL])


# What grew nearby, cell by cell of leaves_diff.png: share of the fall, length in metres.
KINDS = [(0.24, 0.078), (0.20, 0.074), (0.13, 0.052), (0.09, 0.088), (0.10, 0.100), (0.13, 0.076), (0.05, 0.082), (0.06, 0.112)]
leaf_mask = np.zeros((NX, NZ))


def leaves(count):
    b = bank_height(GX, GZ)
    rim = blur((b > 0.004).astype(float), 0.10)
    busy = 0.45 + 0.75 * smooth(1.2, 2.0, GX) * (1 - smooth(6.6, 8.0, GX))
    clump = np.clip(0.5 + 0.9 * fbm(GX, GZ, 0.45, 2, 71), 0.05, 1.6)
    stray = blur((b > 0.004).astype(float), 0.26)
    want = (np.clip(b / 0.012, 0, 1) * 0.9 + rim * 0.42 * clump + stray * 0.22 * clump ** 2 + 0.022 * clump ** 2 + 0.10 * np.clip(blur(wood_mask, 0.03), 0, 1)) * busy
    spots = scatter(want, count)
    deep = at(b, spots[:, 0], spots[:, 1])
    kinds = rnd.choice(8, count, p=np.array([k[0] for k in KINDS]) / sum(k[0] for k in KINDS))
    rows = []
    for n, (x, z) in enumerate(spots):
        age = n / count                     # 0 fell first and lies deepest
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
        wet = float(at(damp, x, z))
        afloat = y < level + 0.001
        loose = 0.0 if afloat else (1.0 if in_bank else 0.35 * (1 - 0.6 * wet))
        if afloat:
            fit[:2] = 0
            y, wet = level + 0.0009, 1.0
        lean = rnd.normal(0, 0.30 * loose + 0.015, 2)
        slope = np.clip(fit[:2], -0.8, 0.8) + lean
        y += np.abs(lean).max() * size * 0.16
        nor = np.array([-slope[0], 1.0, -slope[1]])
        nor /= np.linalg.norm(nor)
        dry = 1 - 0.75 * wet
        curl = float(np.clip(rnd.normal(0.25, 0.85), -1.1, 2.0)) * (0.25 + 0.75 * loose) * dry
        fold = abs(float(rnd.normal(0.30, 0.28))) * (0.3 + 0.7 * loose) * (0.35 + 0.65 * dry)
        if rnd.random() < 0.38:
            nor_flip = 1.0          # lies face down
        else:
            nor_flip = 0.0
        rows.append([x, y, z, *nor, yaw / 6.283185, size, kind / 8 + 1 / 16, (np.clip(curl, -1.5, 2.5) + 1.5) / 4, min(fold, 1.2) / 1.2, 1.0, wet, nor_flip])
        plane = m @ fit
        lift = np.where(np.abs(t[foot] - plane) < 0.02, plane + (y - fit[2]) + 0.0022 * loose, t[foot])
        t[foot] = np.maximum(t[foot], np.minimum(lift, t[foot] + 0.009))
        leaf_mask[s] = np.maximum(leaf_mask[s], foot * (0.65 if in_bank else 1.0))
    rows = np.array(rows)
    # Light only gets to the ones on top.
    over = blur(tops, 0.018)
    rows[:, 11] = np.clip(np.exp(-np.clip(at(over, rows[:, 0], rows[:, 2]) - rows[:, 1] + 0.001, 0, 1) / 0.0085), 0.22, 1)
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
    for doors, near in ((DOORS_N, GZ < 6.75), (DOORS_S, GZ >= 6.75)):
        for d0, d1 in doors:
            door |= (GX > d0) & (GX < d1) & near
    want = np.exp(-d / 0.11) * patchy * np.where(door, 0.12, 1) * np.where(b > 0.02, 0.25, 1) + 0.004
    for x, z in MISSING:
        want += 0.35 * np.exp(-((GX - x) ** 2 + (GZ - z) ** 2) / 0.03)
    spots = scatter(want, count)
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


def water_maps():
    """Where the water stands and how far the damp has crept out of it."""
    level = np.full((NX, NZ), -0.02)
    wet = np.zeros((NX, NZ))
    for b in BASINS:
        rim = [float(ground(b[0] + b[2] * 1.02 * math.cos(a), b[1] + b[3] * 1.02 * math.sin(a))) for a in np.linspace(0, 6.283, 24, endpoint=False)]
        stands = float(np.quantile(rim, 0.3)) - b[5]
        r = radius(GX, GZ, b)
        out = np.maximum(r - 1.15, 0) * (b[2] + b[3]) * 0.5
        level = np.maximum(level, stands - out * 0.035)
        wet = np.maximum(wet, 1 - smooth(0.0, 0.42, out + 0.10 * fbm(GX, GZ, 0.22, 2, 41)))
    lane = np.exp(-((GZ - 6.8 + 0.2 * fbm(GX, GZ * 0, 2.5, 2, 43)) / 0.62) ** 4)
    wet = np.maximum(wet, lane * smooth(-0.15, 0.45, fbm(GX, GZ, 0.85, 3, 45) + 0.35 * np.exp(-((GX - 4.2) / 1.3) ** 2)) * 0.8)
    return level, wet


def save_map():
    b = bank_height(GX, GZ) * ((GZ > NORTH - 0.03) & (GZ < SOUTH + 0.03))
    soil = np.clip(blur((b > 0.003).astype(float), 0.07) * 1.15 + 0.35 * np.exp(-np.abs(np.minimum(GZ - NORTH, SOUTH - GZ)) / 0.10), 0, 1)
    under = np.clip(blur(leaf_mask * (b < 0.012), 0.007), 0, 1)
    woody = np.clip(blur(wood_mask, 0.010) * 1.3, 0, 1)
    wall = 0.72 + 0.28 * smooth(0.0, 0.38, np.minimum(GZ - NORTH, SOUTH - GZ))
    shade = (1 - 0.62 * under) * (1 - 0.7 * woody) * (1 - 0.55 * np.clip(blur(b, 0.035) / 0.02, 0, 1)) * wall
    out = np.stack([np.clip((water + 0.02) / 0.03, 0, 1), np.clip(damp, 0, 1), np.clip(shade, 0, 1), soil], -1)
    # 5 mm down to 7.8 mm.
    w, h = 2048, 320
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
roots()
leaves(5300)
crumbs(1300)
save_map()
out = []
for c, m in enumerate(floor_parts):
    p, n, uv, col, t = m.arrays()
    out.append(("floor_%d" % c, "floor", p, n, uv, col, t))
print("floor triangles", [len(m[6]) for m in out], sum(len(m[6]) for m in out))
write_glb(os.path.join(MODELS, "floor.glb"), out)
out = []
for name, mat, m in debris:
    if mat == "points":
        out.append((name, mat, *m, None))
    else:
        p, n, uv, col, t = m.arrays()
        out.append((name, mat, p, n, uv, col, t))
print("debris triangles", {k: sum(len(m[6]) for m in out if m[0].startswith(k)) for k in ("soil", "wood")})
write_glb(os.path.join(MODELS, "debris.glb"), out)
