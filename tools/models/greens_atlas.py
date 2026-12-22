"""The one sheet everything green is cut from: fern pinnae and whole fronds, moss shoots, ivy
seedling leaves, grass, mushroom skins and lichen (src/world/greens.gd, tools/models/greens.py).

  blender -b --factory-startup -P tools/models/greens_atlas.py -- [--out=DIR] [--samples=48]

Leaves are modelled leaflet by leaflet with a colour on every corner, laid out in their cells and
photographed from above on the processor. Grass, caps and lichen are painted by formula.

Writes greens_a.png (colour, cut-out) and greens_m.png (normal x, normal y, light through, cavity).
"""
import math
import os
import sys

import bpy
import numpy as np

ARGS = dict(a[2:].split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:] if a.startswith("--") and "=" in a) if "--" in sys.argv else {}
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = ARGS.get("out", os.path.join(ROOT, "assets", "models", "own", "greens"))
SIZE = 1024
R = np.random.default_rng(1986)

# x, y, width, height in pixels from the top left. greens.py reads these too.
CELLS = {
    "pinna0": (0, 0, 384, 96), "pinna1": (0, 96, 384, 96), "pinna2": (0, 192, 384, 96), "pinna3": (0, 288, 384, 96),
    "frond0": (384, 0, 512, 192), "frond1": (384, 192, 512, 192),
    "blade0": (896, 0, 32, 384), "blade1": (928, 0, 32, 384), "blade2": (960, 0, 32, 384), "stem": (992, 0, 32, 384),
    **{"tuft%d" % i: (128 * (i % 4), 384 + 128 * (i // 4), 128, 128) for i in range(8)},
    **{"star%d" % i: (512 + 128 * (i % 2), 384 + 128 * (i // 2), 128, 128) for i in range(4)},
    "ground": (768, 384, 256, 256),
    **{"ivy%d" % i: (192 * (i % 2), 640 + 192 * (i // 2), 192, 192) for i in range(4)},
    **{"lichen%d" % i: (384 + 192 * (i % 2), 640 + 192 * (i // 2), 192, 192) for i in range(4)},
    "cap0": (768, 640, 128, 128), "cap1": (768, 768, 128, 128), "gills": (768, 896, 128, 128),
    "strand0": (896, 640, 128, 128), "strand1": (896, 768, 128, 128), "setae": (896, 896, 128, 128),
}


# ------------------------------------------------------------------ a soup of coloured grids

class Soup:
    def __init__(self):
        self.v, self.c, self.t, self.f, self.n = [], [], [], [], 0

    def grid(self, p, c, thin):
        """p: (rows, cols, 3) in cell units, c: (rows, cols, 3) or one colour, thin: light let through."""
        rows, cols = p.shape[:2]
        self.v.append(p.reshape(-1, 3))
        self.c.append(np.broadcast_to(c, p.shape).reshape(-1, 3))
        self.t.append(np.broadcast_to(np.asarray(thin, float), (rows, cols)).reshape(-1))
        i = np.arange((rows - 1) * cols).reshape(rows - 1, cols)[:, :-1].reshape(-1) + self.n
        self.f.append(np.stack([i, i + 1, i + cols + 1, i + cols], 1))
        self.n += rows * cols

    def place(self, other, cell, turn=0.0):
        x, y, w, h = CELLS[cell]
        for p, c, t in other:
            q = p * (1.0 / SIZE)
            q[..., 0] += x / SIZE
            q[..., 1] += 1.0 - (y + h) / SIZE
            self.grid(q, c, t)

    def object(self, name):
        me = bpy.data.meshes.new(name)
        v, f = np.concatenate(self.v), np.concatenate(self.f)
        me.vertices.add(len(v))
        me.vertices.foreach_set("co", v.astype(np.float32).ravel())
        me.loops.add(len(f) * 4)
        me.loops.foreach_set("vertex_index", f.astype(np.int32).ravel())
        me.polygons.add(len(f))
        me.polygons.foreach_set("loop_start", np.arange(0, len(f) * 4, 4, dtype=np.int32))
        me.polygons.foreach_set("use_smooth", np.ones(len(f), dtype=bool))
        me.update(calc_edges=True)
        col = np.concatenate([np.concatenate(self.c), np.concatenate(self.t)[:, None]], 1)
        a = me.attributes.new("paint", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", col.astype(np.float32).ravel())
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def leaf(base, along, up, length, width, curl=0.0, rows=5, cols=3, fold=0.25, tip=0.55, profile=None):
    """A blade from `base`: returns its (rows, cols, 3) corners. `up` is roughly its upper face."""
    along, up = unit(np.asarray(along, float)), np.asarray(up, float)
    side = unit(np.cross(along, up))
    face = np.cross(side, along)
    s = np.linspace(0, 1, rows)
    w = width * np.sin(np.pi * np.clip(s, 0.02, 1) ** tip) if profile is None else width * profile(s)
    q = np.linspace(-1, 1, cols)
    mid = np.asarray(base)[None] + along[None] * (length * s)[:, None] + face[None] * (curl * length * s * s)[:, None]
    return mid[:, None] + side[None, None] * (w[:, None] * q[None])[..., None] + face[None, None] * (fold * w[:, None] * np.abs(q)[None])[..., None]


def drops(parts, count, small, large, on=None):
    """Beads of water sitting on what is already there. Light let through = 1 marks them as water for the shader."""
    grids = [q for q in parts if q[0].shape[0] > 3 and q[0].shape[1] > 2][:on]
    out = []
    a, k = np.linspace(0, 2 * math.pi, 13), np.linspace(0, 1, 6)
    for i in range(count):
        p, c, _ = grids[R.integers(len(grids))]
        row, col = R.integers(1, p.shape[0] - 1), R.integers(1, p.shape[1] - 1)
        rad = small + (large - small) * R.random() ** 3
        dome = np.stack([np.sin(k * math.pi / 2)[:, None] * np.cos(a)[None] * rad, np.sin(k * math.pi / 2)[:, None] * np.sin(a)[None] * rad * R.uniform(0.85, 1.2), np.cos(k * math.pi / 2)[:, None] * rad * 0.7 * np.ones((1, 13))], -1)
        tone = np.broadcast_to(c, p.shape)[row, col]
        out.append((p[row, col] + np.array([0, 0, 0.4]) + dome, tone * 0.80, 1.0))
    return parts + out


# ------------------------------------------------------------------ fern

GREEN = np.array([0.046, 0.058, 0.015])
DARK = np.array([0.022, 0.031, 0.009])
VEIN = np.array([0.072, 0.082, 0.030])
RUST = np.array([0.125, 0.062, 0.024])
DEAD = np.array([0.150, 0.092, 0.042])


def pinnule(base, along, up, length, width, tone, brown, bend):
    """One lobe of a leaflet, with a midrib, side veins pressed in and a toothed edge."""
    rows, cols = 21, 9
    s = np.linspace(0, 1, rows)
    q = np.linspace(-1, 1, cols)
    # Oblong, rounded at the end, a little hooked towards the tip of the leaflet.
    prof = np.clip(1.0 - np.clip((s - 0.30) / 0.71, 0, 1) ** 2.1, 0, 1) ** 0.75 * (0.90 + 0.10 * np.minimum(s / 0.3, 1))
    prof *= 1.0 + 0.13 * (np.abs(((s * 6.5) % 1.0) - 0.35) * -2 + 0.7) * np.clip(s * 3, 0, 1)
    along, up = unit(np.asarray(along, float)), np.asarray(up, float)
    side = unit(np.cross(along, up))
    face = np.cross(side, along)
    mid = np.asarray(base)[None] + along[None] * (length * s)[:, None] + side[None] * (bend * length * s ** 2)[:, None] - face[None] * (0.16 * length * s ** 2)[:, None]
    w = width * prof
    veins = np.cos((s[:, None] * 7.0 - np.abs(q)[None] * 1.6) * 2 * np.pi)
    lift = 0.10 * width * (veins * 0.5 * np.abs(q)[None] ** 0.5) - 0.30 * width * np.abs(q)[None] ** 2.2 + 0.06 * width * (1 - np.exp(-np.abs(q)[None] * 6))
    p = mid[:, None] + side[None, None] * (w[:, None] * q[None])[..., None] + face[None, None] * lift[..., None]
    rib = np.exp(-(np.abs(q)[None] * 5.0) ** 2) * (1 - 0.6 * s[:, None])
    c = tone[None, None] * (0.86 + 0.20 * veins + 0.10 * R.normal(size=(rows, cols)))[..., None]
    c = c * (1 - 0.6 * rib[..., None]) + VEIN * 0.6 * rib[..., None]
    rim = np.clip(brown * 1.6 * (s[:, None] ** 2 * 0.8 + np.abs(q)[None] ** 4 * 0.5) + brown - 0.55 + 0.25 * R.normal(size=(rows, 1)), 0, 1)
    c = c * (1 - rim[..., None]) + RUST * rim[..., None]
    return p, np.clip(c, 0.004, 1), 0.75 - 0.45 * rib


def pinna(length, half, count, tone, brown=0.0, lost=0.0, droop=0.0, z=0.0):
    """A leaflet of a frond lying along +x from the origin, in pixels."""
    out = []
    lean = R.uniform(-0.02, 0.02)
    line = lambda t: np.array([length * t, lean * length * math.sin(t * 3.0), z - droop * length * t * t])
    for i in range(count):
        t = (i + 0.5) / (count + 0.6)
        size = half * (1.0 - t ** 2.1) ** 0.85 * (0.86 + 0.14 * min(t / 0.12, 1.0)) + half * 0.05
        for sgn in (1, -1):
            if R.random() < lost:
                continue
            a = math.radians(74 - 30 * t + R.uniform(-5, 5))
            at = line(t + sgn * 0.12 / count)
            along = np.array([math.cos(a), sgn * math.sin(a), R.uniform(-0.12, 0.05)])
            up = np.array([R.uniform(-0.16, 0.16), R.uniform(-0.16, 0.16), 1.0])
            shade = tone * R.uniform(0.82, 1.16) * np.array([1 + R.uniform(-0.06, 0.12), 1.0, 1.0])
            cut = size * (R.uniform(0.92, 1.06) if R.random() > lost * 0.6 else R.uniform(0.35, 0.8))
            out.append(pinnule(at, along, up, cut, length / count * 0.50 * (1.0 - 0.30 * t), shade, brown * R.uniform(0.6, 1.3) + 0.3 * lost, -sgn * 0.17))
    s = np.linspace(0, 1, 24)
    mid = np.stack([line(k) for k in s])
    # The green wing that joins the lobes, and the rib over it.
    wing = half * 0.085 * (1 - s ** 2) + 0.8
    q = np.linspace(-1, 1, 3)
    p = mid[:, None] + np.stack([np.zeros((24, 3)), wing[:, None] * q[None], np.full((24, 3), -0.6)], -1)
    out.append((p, tone * 0.9, 0.6))
    rib = 1.7 * (1 - 0.75 * s)
    p = mid[:, None] + np.stack([np.zeros((24, 5)), rib[:, None] * np.linspace(-1, 1, 5)[None], 1.4 * np.sqrt(1 - np.linspace(-1, 1, 5) ** 2)[None] * np.ones((24, 1))], -1)
    out.append((p, np.array([0.075, 0.070, 0.030]) * (1 - brown * 0.4), 0.15))
    return out


def shift(parts, dx, dy, turn=0.0, scale=1.0, dz=0.0):
    c, s = math.cos(turn), math.sin(turn)
    out = []
    for p, col, t in parts:
        q = np.empty_like(p)
        q[..., 0] = (p[..., 0] * c - p[..., 1] * s) * scale + dx
        q[..., 1] = (p[..., 0] * s + p[..., 1] * c) * scale + dy
        q[..., 2] = p[..., 2] * scale + dz
        out.append((q, col, t))
    return out


def frond(length, half, pairs, dead):
    out = []
    for i in range(pairs):
        t = (i + 0.6) / (pairs + 0.8)
        size = half * (math.sin(math.pi * (0.16 + 0.84 * t) ** 0.8) ** 0.8) * (1 - 0.15 * t) + 2.0
        for sgn in (1, -1):
            if dead and R.random() < 0.12:
                continue
            a = math.radians(80 - 36 * t + R.uniform(-4, 4) - (R.uniform(0, 26) if dead else 0))
            tone = (DEAD if dead else GREEN) * R.uniform(0.75, 1.2)
            one = pinna(size, size * 0.175 * (0.62 if dead else 1.0) + 0.6, 12, tone, 0.8 if dead else R.uniform(0, 0.25), 0.12 if dead else 0.01)
            out += shift(one, length * (t + sgn * 0.004), 0.0, sgn * a, 1.0, R.uniform(-3, 3))
    s = np.linspace(0, 1, 30)
    q = np.linspace(-1, 1, 5)
    w = 2.4 * (1 - 0.8 * s)
    p = np.stack([np.repeat((length * s)[:, None], 5, 1), w[:, None] * q[None], 5 + np.sqrt(1 - q ** 2)[None] * w[:, None]], -1)
    out.append((p, np.array([0.080, 0.060, 0.028]), 0.1))
    return out


# ------------------------------------------------------------------ moss

MOSS_ROOT = np.array([0.017, 0.011, 0.006])
MOSS_MID = np.array([0.038, 0.043, 0.012])
MOSS_TIP = np.array([0.122, 0.128, 0.030])


def moss_colour(t, k):
    c = MOSS_ROOT + (MOSS_MID - MOSS_ROOT) * np.clip(t / 0.5, 0, 1)
    return (c + (MOSS_TIP - MOSS_MID) * np.clip((t - 0.45) / 0.55, 0, 1) ** 1.5) * k


def shoot(base, lean, height, reach, leaves, k, z):
    """One upright moss shoot seen from the side: narrow leaves in a spiral, open below, closed at the tip."""
    out = []
    turn = R.uniform(0, 6.28)
    dirn = np.array([math.sin(lean), math.cos(lean), 0.0])
    bow = R.uniform(-0.18, 0.18)
    side = np.array([dirn[1], -dirn[0], 0.0])
    path = lambda t: np.array([base[0], base[1], z]) + dirn * height * t + side * bow * height * t * t
    for i in range(leaves):
        t = 0.05 + 0.95 * i / leaves
        turn += 2.39996
        open_ = math.radians(68 - 46 * max(t - 0.55, 0) / 0.45 + R.uniform(-10, 10))
        ring = side * math.cos(turn) + np.array([0, 0, 1.0]) * math.sin(turn)
        along = dirn * math.cos(open_) + ring * math.sin(open_)
        size = reach * (0.62 + 0.45 * math.sin(math.pi * min(t * 0.9 + 0.1, 1))) * R.uniform(0.8, 1.2)
        p = leaf(path(t), along, ring * -math.sin(0.6) + dirn, size, size * 0.15, curl=R.uniform(-0.05, 0.42), fold=0.5)
        s = np.linspace(0, 1, 5)[:, None, None]
        c = moss_colour(t, k * R.uniform(0.75, 1.25)) * (0.72 + 0.65 * s)
        out.append((p, np.broadcast_to(c, p.shape), 0.85))
    s = np.linspace(0, 1, 8)
    mid = np.stack([path(t) for t in s])
    q = np.linspace(-1, 1, 3)
    p = mid[:, None] + side[None, None] * (reach * 0.05 * q)[None, :, None]
    out.append((p, MOSS_ROOT * 1.6, 0.1))
    return out


def tuft(cell_seed, tall):
    out = []
    count = 11
    for i in range(count):
        x = 64 + (i - (count - 1) / 2) * 9.2 + R.uniform(-5, 5)
        edge = 1 - abs(x - 64) / 64
        h = (tall * (0.62 + 0.5 * edge)) * R.uniform(0.72, 1.12)
        out += shoot((x, 2.0), (x - 64) / 64 * 0.30 + R.uniform(-0.14, 0.14), min(h, 112), R.uniform(13, 19), 44, R.uniform(0.75, 1.2), R.uniform(-22, 22))
    return out


def star(cx, cy, reach, k, z):
    """The same shoot from above: a rosette."""
    out = []
    turn = R.uniform(0, 6.28)
    lean = np.array([R.uniform(-0.3, 0.3), R.uniform(-0.3, 0.3), 1.0])
    for i in range(30):
        t = i / 29.0
        turn += 2.39996
        rise = math.radians(4 + 66 * t ** 1.4 + R.uniform(-6, 6))
        ring = np.array([math.cos(turn), math.sin(turn), 0.0])
        along = ring * math.cos(rise) + unit(lean) * math.sin(rise)
        size = reach * (1.0 - 0.45 * t) * R.uniform(0.85, 1.15)
        p = leaf((cx, cy, z + t * reach * 0.35), along, unit(lean) * math.cos(rise) - ring * math.sin(rise), size, size * 0.115, curl=R.uniform(-0.25, 0.1), fold=0.5)
        s = np.linspace(0, 1, 5)[:, None, None]
        c = moss_colour(0.48 + 0.50 * t, k * R.uniform(0.8, 1.2)) * (0.80 + 0.45 * s)
        out.append((p, np.broadcast_to(c, p.shape), 0.8))
    return out


def stars(count, reach, spread):
    out = []
    for i in range(count):
        a = 2.39996 * i + R.uniform(-0.3, 0.3)
        r = spread * math.sqrt((i + 0.4) / count) * R.uniform(0.88, 1.08)
        out += star(64 + math.cos(a) * r, 64 + math.sin(a) * r, reach * R.uniform(0.75, 1.2) * (1.05 - 0.3 * r / 64), R.uniform(0.7, 1.15), R.uniform(0, 14))
    return out


def ground():
    p = np.zeros((2, 2, 3))
    p[:, :, 0], p[:, :, 1], p[:, :, 2] = [[0, 256], [0, 256]], [[0, 0], [256, 256]], -14
    out = [(p, MOSS_ROOT * 0.7, 0.0)]
    n = 27
    for i in range(n):
        for j in range(n):
            x, y = (i + R.uniform(0.1, 0.9)) * 256 / n, (j + R.uniform(0.1, 0.9)) * 256 / n
            patch = 0.75 + 0.35 * math.sin(x * 0.045 + 1.0) * math.cos(y * 0.038)
            out += star(x, y, R.uniform(8.5, 13.0), patch * R.uniform(0.62, 1.08), R.uniform(-9, 3))
    # Keep every leaf inside its cell: the neighbours are other plants.
    return [(np.concatenate([np.clip(q[..., :2], 1, 255), q[..., 2:]], -1), c, t) for q, c, t in out]


def strand(kind):
    """Moss that creeps and hangs: a stem with side branches, all clothed in small overlapping leaves."""
    out = []

    def clothe(a, b, reach, k, sag):
        n = max(int(np.linalg.norm(b - a) / (reach * 0.17)), 5)
        d = unit(b - a)
        side = np.array([-d[1], d[0], 0.0])
        for i in range(n):
            t = i / n
            at = a + (b - a) * t + side * sag * math.sin(t * 3.14)
            for sgn in (1, -1):
                along = d * math.cos(0.75) + side * sgn * math.sin(0.75) + np.array([0, 0, R.uniform(-0.2, 0.5)])
                size = reach * R.uniform(0.75, 1.2) * (1.05 - 0.45 * t)
                p = leaf(at, along, (0, 0, 1.0), size, size * 0.20, curl=R.uniform(-0.3, 0.1), fold=0.4)
                out.append((p, moss_colour(0.35 + 0.62 * t, k * R.uniform(0.75, 1.25)), 0.85))

    for m in range(4 if kind == 0 else 5):
        x = 64 + (m - 1.7) * 22 + R.uniform(-7, 7)
        a = np.array([x, 124.0, R.uniform(-8, 8)])
        b = np.array([np.clip(x + R.uniform(-14, 14), 8, 120), R.uniform(5, 62), a[2]])
        k = R.uniform(0.75, 1.15)
        clothe(a, b, 5.2, k, 3.0)
        count = 19
        for i in range(count):
            t = (i + 0.5) / count
            sgn = 1 if i % 2 else -1
            at = a + (b - a) * t
            size = 21 * (1 - 0.6 * t) * R.uniform(0.35, 1.15)
            to = at + np.array([sgn * math.sin(0.85) * size, -math.cos(0.85) * size, R.uniform(-4, 6)])
            to[0], to[1] = np.clip(to[0], 6, 122), max(to[1], 5)
            clothe(at, to, 4.3, k * R.uniform(0.8, 1.15), sgn * -1.5)
    return out


def setae():
    """What stands above a cushion in fruit: thin red stalks, each with its capsule."""
    out = []
    for i in range(5):
        x = 14 + i * 24 + R.uniform(-6, 6)
        h = R.uniform(70, 112)
        bow = R.uniform(-12, 12)
        s = np.linspace(0, 1, 16)
        w = 1.5 - 0.5 * s
        mid = np.stack([x + bow * s ** 2, 1 + h * s, np.zeros(16)], -1)
        q = np.linspace(-1, 1, 3)
        p = mid[:, None] + np.stack([w[:, None] * q[None], np.zeros((16, 3)), np.repeat((1 - q ** 2)[None], 16, 0)], -1)
        c = np.array([0.110, 0.030, 0.012]) * (0.7 + 0.6 * s[:, None, None])
        out.append((p, np.broadcast_to(c, p.shape), 0.3))
        nod = np.array([0.55 * np.sign(bow), 0.8, 0.0])
        cap = leaf(mid[-1] - unit(nod) * 1.0, nod, (0, 0, 1.0), 13, 3.1, fold=-0.9, rows=8, cols=5, tip=0.62)
        s = np.linspace(0, 1, 8)[:, None, None]
        out.append((cap, np.broadcast_to(np.array([0.105, 0.070, 0.022]) * (1.1 - 0.7 * s ** 3), cap.shape), 0.2))
    return out


# ------------------------------------------------------------------ ivy seedling leaves

def ivy(kind):
    """A young ivy leaf: three soft lobes, pale palmate veins, the blade quilted between them. Stalk at the bottom."""
    lobes = [[(0, 1.0, 0.50), (1.02, 0.80, 0.44), (-1.05, 0.77, 0.44), (2.05, 0.54, 0.50), (-2.08, 0.56, 0.50)],
             [(0, 1.0, 0.62), (0.98, 0.76, 0.55), (-0.95, 0.80, 0.55), (2.0, 0.60, 0.60), (-2.0, 0.58, 0.60)],
             [(0, 1.0, 0.44), (1.08, 0.84, 0.40), (-1.02, 0.82, 0.40), (2.12, 0.54, 0.46), (-2.1, 0.50, 0.46)],
             [(0, 1.0, 0.55), (1.0, 0.72, 0.46), (-1.0, 0.80, 0.46), (2.05, 0.56, 0.5), (-2.05, 0.52, 0.5)]][kind]
    nt, nr = 181, 44
    th = np.linspace(-math.pi, math.pi, nt)
    rad = np.zeros(nt)
    for a, r, w in lobes:
        rad = np.maximum(rad, r * np.exp(-np.abs((th - a) / w) ** 1.22 * 0.66))
    web = 0.62 * (0.84 + 0.16 * np.cos(th))
    rad = (rad ** 5 + web ** 5) ** 0.2
    rad *= 1 - 0.62 * np.exp(-((np.abs(th) - math.pi) / 0.30) ** 2)
    rad *= 1 + 0.012 * np.sin(th * 23 + kind) + 0.010 * np.sin(th * 41)
    if kind >= 2:
        for k in range(5 if kind == 2 else 3):       # something has been at it
            a = R.uniform(-2.4, 2.4)
            rad *= 1 - R.uniform(0.12, 0.30) * np.exp(-((th - a) / R.uniform(0.05, 0.13)) ** 2)
    s = np.linspace(0, 1, nr)
    x = np.sin(th)[None] * (rad[None] * s[:, None])
    y = np.cos(th)[None] * (rad[None] * s[:, None])
    # Distance to the nearest main vein, and side veins off each.
    vein, fine = np.zeros_like(x), np.zeros_like(x)
    quilt = np.zeros_like(x)
    for a, r, w in lobes:
        along = x * math.sin(a) + y * math.cos(a)
        off = np.abs(x * math.cos(a) - y * math.sin(a))
        on = (along > 0) * np.clip((r * 1.0 - along) / 0.2, 0, 1)
        vein = np.maximum(vein, on * np.exp(-(off / (0.020 * (1.15 - along))) ** 2))
        near = on * np.exp(-(off / 0.30) ** 2)
        wave = np.cos((along - off * 0.75) * 34.0)
        fine = np.maximum(fine, near * np.clip(wave - 0.72, 0, 1) / 0.28 * np.clip(off / 0.04, 0, 1))
        quilt += near * (0.5 - 0.5 * wave) * 0.009
    z = quilt - vein * 0.022 - 0.10 * (s[:, None] ** 2) * rad[None] ** 2 + 0.05 * np.sin(th * 3 + kind)[None] * s[:, None] ** 3
    base = np.array([[0.021, 0.031, 0.009], [0.031, 0.042, 0.011], [0.018, 0.026, 0.009], [0.076, 0.058, 0.016]][kind])
    blot = 0.5 + 0.5 * np.sin(x * 9 + 3 * np.sin(y * 7 + kind)) * np.cos(y * 11 + 2 * np.sin(x * 6))
    c = base[None, None] * (0.78 + 0.35 * blot + 0.10 * R.normal(size=x.shape))[..., None]
    pale = np.array([0.054, 0.066, 0.026]) if kind != 3 else np.array([0.050, 0.070, 0.022])
    c += (pale - c) * np.clip(vein * 0.85 + fine * 0.30, 0, 1)[..., None]
    if kind >= 2:
        rot = np.clip((s[:, None] ** 3 * (0.6 + 0.8 * np.sin(th * 2.2 + 1.0)[None]) - (0.42 if kind == 3 else 0.62)) * 3.5 + 0.2 * R.normal(size=x.shape), 0, 1)
        c += (np.array([0.095, 0.050, 0.020]) - c) * rot[..., None]
    scale = 92.0
    p = np.stack([96 + x * scale, 72 + y * scale * 1.18, z * scale], -1)
    p[..., 1] = np.clip(p[..., 1], 3, 188)
    # Sheen of its own is left to the shader; only the light it lets through is kept here.
    return [(p, np.clip(c, 0.004, 1), np.clip(0.8 - vein * 0.6, 0, 1))]


# ------------------------------------------------------------------ painted by formula

def value_noise(w, h, step, seed):
    r = np.random.default_rng(seed)
    gx, gy = int(math.ceil(w / step)) + 2, int(math.ceil(h / step)) + 2
    g = r.random((gy, gx))
    x, y = np.arange(w) / step, np.arange(h) / step
    xi, yi = x.astype(int), y.astype(int)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), (fy * fy * (3 - 2 * fy))[:, None]
    a = g[yi][:, xi] * (1 - fx) + g[yi][:, xi + 1] * fx
    b = g[yi + 1][:, xi] * (1 - fx) + g[yi + 1][:, xi + 1] * fx
    return a * (1 - fy) + b * fy


def fbm(w, h, step, seed, octaves=4):
    out, amp, total = np.zeros((h, w)), 1.0, 0.0
    for i in range(octaves):
        out += amp * value_noise(w, h, max(step / 2 ** i, 1.0), seed + i * 17)
        total += amp
        amp *= 0.55
    return out / total


def blade(kind):
    """Root at the bottom of the strip, tip at the top."""
    w, h = 32, 384
    x = (np.arange(w) + 0.5) / w * 2 - 1
    t = 1 - (np.arange(h) + 0.5) / h
    veins = np.cos(x[None] * 26) * 0.5 + 0.5
    grain = fbm(w, h * 1, 5, 400 + kind)
    long_ = value_noise(w, h, 40, 420 + kind)
    if kind == 3:       # the rib of a frond or the stem of a weed: brown and scaly at the foot
        c = np.array([0.055, 0.032, 0.016]) + (np.array([0.050, 0.047, 0.020]) - np.array([0.055, 0.032, 0.016])) * np.clip(t * 2.2 - 0.3, 0, 1)[:, None, None]
        c = c * (0.55 + 0.9 * grain)[..., None]
        high = 0.9 * (1 - x[None] ** 2) + 0.8 * grain
        return c, np.ones((h, w)), high, np.full((h, w), 0.1)
    green, straw = np.array([0.046, 0.056, 0.014]), np.array([0.140, 0.104, 0.052])
    dry = np.clip([t * 1.6 - 1.05, t * 1.5 - 0.35, t * 0.3 + 0.85][kind] + (long_.mean(1) - 0.5) * 1.1, 0, 1)
    foot = np.clip(1 - t / 0.16, 0, 1)
    c = green + (straw - green) * dry[:, None, None]
    c = c + (np.array([0.060, 0.045, 0.024]) - c) * (foot[:, None, None] * 0.85)
    c = c * (0.72 + 0.30 * veins + 0.35 * (grain - 0.5))[..., None]
    spots = np.clip((fbm(w, h, 7, 460 + kind) - 0.62) * 9, 0, 1)
    c = c + (np.array([0.055, 0.030, 0.014]) - c) * (spots * 0.7)[..., None]
    return c, np.ones((h, w)), veins * 0.7 - np.abs(x)[None] * 0.8, np.full((h, w), 0.7)


def disc(size):
    a = (np.arange(size) + 0.5) / size * 2 - 1
    x, y = np.meshgrid(a, -a)
    return x, y, np.hypot(x, y), np.arctan2(y, x)


def cap(kind):
    """A little bonnet from above: dark in the middle, lined to the rim where the gills show through."""
    x, y, r, a = disc(128)
    wob = 0.012 * np.sin(a * 7 + kind) + 0.01 * np.sin(a * 13)
    lines = 0.5 + 0.5 * np.cos(a * (46 if kind == 0 else 38) + 0.8 * np.sin(a * 5))
    mid, edge = [(np.array([0.045, 0.029, 0.018]), np.array([0.130, 0.102, 0.070])), (np.array([0.085, 0.042, 0.016]), np.array([0.150, 0.098, 0.050]))][kind]
    k = np.clip((r + wob - 0.12) / 0.75, 0, 1) ** 1.1
    c = mid + (edge - mid) * k[..., None]
    c = c * (1 - 0.42 * lines * np.clip(r * 1.6 - 0.45, 0, 1))[..., None]
    mott = fbm(128, 128, 18, 500 + kind)
    c = c * (0.70 + 0.6 * mott)[..., None]
    c = c * (1 - 0.45 * np.clip((r - 0.93) / 0.07, 0, 1))[..., None]
    high = 1.0 * lines * np.clip(r * 1.6 - 0.45, 0, 1) + mott
    return c, np.ones((128, 128)), high, 0.35 + 0.4 * k


def gills():
    x, y, r, a = disc(128)
    n = np.where(r > 0.5, 72, 36)
    lines = 0.5 + 0.5 * np.cos(a * n)
    c = np.array([0.215, 0.175, 0.125]) * (0.28 + 0.72 * lines)[..., None] * (0.55 + 0.45 * r)[..., None]
    return c, np.ones((128, 128)), lines * 1.5, np.full((128, 128), 0.4)


def lichen(kind):
    """A crust that has grown outward for fifty years: lobed at the rim, cracked into plates, dying in the middle."""
    x, y, r, a = disc(192)
    n1 = fbm(192, 192, 46, 600 + kind * 7)
    n2 = fbm(192, 192, 13, 640 + kind * 7)
    n3 = fbm(192, 192, 26, 680 + kind * 7)
    size = np.zeros((192, 192)) - 1.0
    ring = np.zeros((192, 192))
    spots = [[(0.04, 0.02, 0.62)], [(-0.30, 0.22, 0.40), (0.40, -0.28, 0.30), (0.30, 0.52, 0.18), (-0.45, -0.52, 0.10)], [(0.05, -0.05, 0.56)],
             [(-0.42, 0.42, 0.22), (0.36, 0.30, 0.28), (-0.10, -0.42, 0.32), (0.62, -0.50, 0.12), (-0.66, -0.24, 0.10), (0.10, 0.70, 0.07)]][kind]
    for px, py, pr in spots:
        dx, dy = x - px, y - py
        d, b = np.hypot(dx, dy), np.arctan2(dy, dx)
        lobes = 0.05 * np.sin(b * 9 + 7 * n1) + 0.05 * np.sin(b * 21 + 11 * n2)
        edge = pr * (1 + lobes) + (n1 - 0.5) * 0.55 * pr ** 0.5 + (n3 - 0.5) * 0.30 * pr ** 0.5 - d
        ring = np.where(edge > size, d / pr, ring)
        size = np.maximum(size, edge)
    # Grains rather than plates: a jittered lattice, blurred so that no crack runs like a drawn line.
    r2 = np.random.default_rng(700 + kind)
    m = 58
    pts = (np.stack(np.meshgrid(np.arange(m), np.arange(m)), -1).reshape(-1, 2) + r2.random((m * m, 2)) * 1.5) * (192 / (m - 1.0)) - 4
    gy, gx = np.mgrid[0:192, 0:192]
    d2 = (gx[..., None] - pts[None, None, :, 0].astype(np.float32)) ** 2 + (gy[..., None] - pts[None, None, :, 1].astype(np.float32)) ** 2
    which = np.argmin(d2, -1)
    dome = 1 - np.sqrt(np.min(d2, -1)) / 3.2
    crack = np.clip(0.35 + 0.9 * dome + (n2 - 0.5) * 0.9, 0, 1)
    tone = (0.62 + 0.45 * n1 + 0.35 * n3) * (0.88 + 0.24 * np.random.default_rng(710 + kind).random(m * m)[which])
    body = [np.array([0.190, 0.195, 0.140]), np.array([0.165, 0.175, 0.125]), np.array([0.150, 0.092, 0.036]), np.array([0.135, 0.142, 0.072])][kind]
    c = body * tone[..., None]
    pale = np.clip(1 - size / 0.07, 0, 1)
    c = c + (body * 1.25 - c) * (pale * 0.6)[..., None]
    heart = np.clip((0.42 - ring + (n1 - 0.5) * 0.7) * 3.2, 0, 1)
    c = c + (np.array([0.085, 0.082, 0.062]) - c) * (heart * 0.75)[..., None]
    fruit = np.clip((fbm(192, 192, 6, 660 + kind) - 0.66) * 14, 0, 1) * np.clip(size / 0.12, 0, 1)
    dot = np.array([0.045, 0.028, 0.018]) if kind != 2 else np.array([0.20, 0.075, 0.02])
    c = c + (dot - c) * (fruit * 0.8)[..., None]
    c = c * (1 - (1 - crack) * 0.62)[..., None]
    alpha = np.clip((size - heart * 0.10 * (n2 > 0.52) + (n2 - 0.5) * 0.09) * 26 + 0.5, 0, 1)
    alpha *= 1 - np.clip((heart - 0.35) * 5, 0, 1) * np.clip((n3 - 0.47) * 14, 0, 1)
    alpha *= np.clip((0.985 - np.maximum(np.abs(x), np.abs(y))) * 40, 0, 1)
    high = crack * 2.4 + fruit * 1.0
    return c, alpha, high, np.zeros((192, 192))


# ------------------------------------------------------------------ the photograph

def pass_material(ob, kind):
    mat = bpy.data.materials.new(kind)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    em, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs[0])
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "paint"
    if kind == "colour":
        nt.links.new(attr.outputs["Color"], em.inputs[0])
    elif kind == "normal":
        geo, mad = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath")
        mad.operation = "MULTIPLY_ADD"
        mad.inputs[1].default_value = mad.inputs[2].default_value = (0.5, 0.5, 0.5)
        nt.links.new(geo.outputs["Normal"], mad.inputs[0])
        nt.links.new(mad.outputs[0], em.inputs[0])
    else:
        ao, mix = nt.nodes.new("ShaderNodeAmbientOcclusion"), nt.nodes.new("ShaderNodeCombineColor")
        ao.samples = 6
        ao.inputs["Distance"].default_value = 0.016
        nt.links.new(ao.outputs["AO"], mix.inputs[0])
        nt.links.new(attr.outputs["Alpha"], mix.inputs[1])
        nt.links.new(mix.outputs[0], em.inputs[0])
    ob.data.materials.clear()
    ob.data.materials.append(mat)


def photograph(ob, kind, samples):
    pass_material(ob, kind)
    sc = bpy.context.scene
    sc.cycles.samples = samples
    path = os.path.join(bpy.app.tempdir, "greens_%s.exr" % kind)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(path)
    px = np.empty(SIZE * SIZE * 4, np.float32)
    im.pixels.foreach_get(px)
    px = px.reshape(SIZE, SIZE, 4)[::-1].copy()
    a = px[..., 3:4]
    px[..., :3] = np.where(a > 0.002, px[..., :3] / np.maximum(a, 0.002), 0)
    return px


def spread(rgb, alpha, cells):
    """Bleed colour out past the cut-out inside each cell, so that no mip level shows a dark rim."""
    for x, y, w, h in cells:
        c, a = rgb[y:y + h, x:x + w], (alpha[y:y + h, x:x + w] > 0.35).astype(np.float32)
        if a.sum() == 0:
            continue
        acc, have = c * a[..., None], a.copy()
        for i in range(24):
            blur, hits = acc.copy(), have.copy()
            for ax in (0, 1):
                for sh in (1, -1):
                    blur += np.roll(acc, sh, ax)
                    hits += np.roll(have, sh, ax)
            grow = (have == 0) & (hits > 0)
            acc[grow] = (blur / np.maximum(hits, 1)[..., None])[grow]
            have[grow] = 1
        mean = (c * a[..., None]).sum((0, 1)) / a.sum()
        rgb[y:y + h, x:x + w] = np.where(have[..., None] > 0, acc, mean)


def save(name, px):
    im = bpy.data.images.new(name, SIZE, SIZE, alpha=True, float_buffer=False)
    im.colorspace_settings.name = "Non-Color"
    im.alpha_mode = "CHANNEL_PACKED"
    im.pixels.foreach_set(np.clip(px, 0, 1)[::-1].astype(np.float32).ravel())
    im.filepath_raw = os.path.join(OUT, name + ".png")
    im.file_format = "PNG"
    im.save()
    print("saved", im.filepath_raw)


def main():
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    soup = Soup()
    mid = 48.0
    for i, (tone, brown, lost, half, count) in enumerate([(GREEN, 0.10, 0.0, 43, 21), (DARK * 1.45, 0.05, 0.01, 38, 24), (GREEN * np.array([1.25, 1.0, 0.9]), 0.42, 0.09, 41, 21), (DEAD, 0.75, 0.07, 27, 22)]):
        soup.place(shift(drops(pinna(374, half, count, tone, brown, lost), [26, 18, 8, 0][i], 1.0, 2.8), 4, mid), "pinna%d" % i)
    soup.place(shift(frond(500, 90, 21, False), 4, 96), "frond0")
    soup.place(shift(frond(500, 74, 20, True), 4, 96), "frond1")
    for i in range(8):
        soup.place(drops(tuft(i, [88, 104, 74, 96, 110, 82, 66, 100][i]), 7, 1.0, 2.0), "tuft%d" % i)
    for i in range(4):
        soup.place(stars([24, 19, 30, 15][i], [17, 20, 15, 21][i], [52, 50, 54, 46][i]), "star%d" % i)
    soup.place(ground(), "ground")
    for i in range(2):
        soup.place(strand(i), "strand%d" % i)
    soup.place(setae(), "setae")
    for i in range(4):
        soup.place(drops(ivy(i), [34, 26, 20, 8][i], 1.1, 4.6), "ivy%d" % i)
    ob = soup.object("sheet")
    print("faces", len(ob.data.polygons))

    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 0
    sc.cycles.filter_width = 1.1
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = SIZE
    sc.render.image_settings.file_format = "OPEN_EXR"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.image_settings.color_depth = "32"
    sc.view_settings.view_transform = "Raw"
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 1.0
    cam.data.clip_end = 5.0
    cam.location = (0.5, 0.5, 1.0)
    sc.collection.objects.link(cam)
    sc.camera = cam
    n = int(ARGS.get("samples", 48))
    colour, normal, depth = photograph(ob, "colour", n), photograph(ob, "normal", n), photograph(ob, "depth", n)
    alpha = colour[..., 3].copy()
    rgb, nrm = colour[..., :3].copy(), normal[..., :3].copy()
    cavity, thin = depth[..., 0].copy(), depth[..., 1].copy()

    painted = [("blade%d" % i, blade(i)) for i in range(3)] + [("stem", blade(3)), ("cap0", cap(0)), ("cap1", cap(1)), ("gills", gills())]
    painted += [("lichen%d" % i, lichen(i)) for i in range(4)]
    for name, (c, a, high, let) in painted:
        x, y, w, h = CELLS[name]
        gy, gx = np.gradient(high * np.ones_like(a))
        v = unit(np.stack([-gx, gy, np.full_like(gx, 1.1)], -1))
        rgb[y:y + h, x:x + w], alpha[y:y + h, x:x + w] = c, a
        nrm[y:y + h, x:x + w] = v * 0.5 + 0.5
        cavity[y:y + h, x:x + w], thin[y:y + h, x:x + w] = 1.0, let
    cells = list(CELLS.values())
    spread(rgb, alpha, cells)
    spread(nrm, alpha, cells)
    both = np.stack([cavity, thin, thin], -1)
    spread(both, alpha, cells)
    srgb = np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * np.clip(rgb, 0, 1) ** (1 / 2.4) - 0.055)
    # A thin stalk covers less and less of a pixel in the smaller mip levels: start a little fat.
    save("greens_a", np.dstack([srgb, np.clip(alpha * 1.25, 0, 1)]))
    save("greens_m", np.dstack([nrm[..., 0], nrm[..., 1], both[..., 1], both[..., 0]]))


if __name__ == "__main__":
    main()
