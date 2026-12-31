"""Moss, ferns, ivy seedlings, grass, mushrooms and lichen as real shapes (src/world/greens.gd).

  blender -b --factory-startup -P tools/models/greens_atlas.py
  blender -b --factory-startup -P tools/models/greens.py -- [--look=DIR] [--only=fern_a,moss_a]

Writes assets/models/own/greens/greens.glb: every plant three times over, near, middle and far
(`fern_a_0`, `fern_a_1`, `fern_a_2`), in metres, standing on the origin. Everything shares one sheet.

Colour of a corner: r = how much of the room it sees past the rest of the plant, g = how dead,
b = how far it sways, a = how waxy (0: part of a cushion, lit as one soft mass).
"""
import math
import os
import sys

import bpy
import numpy as np

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from greens_atlas import CELLS, ROOT, SIZE

ARGS = dict(a[2:].split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:] if a.startswith("--") and "=" in a) if "--" in sys.argv else {}
OUT = ARGS.get("out", os.path.join(ROOT, "assets", "models", "own", "greens"))
UP = np.array([0.0, 0.0, 1.0])


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def turned(v, axis, angle):
    v, axis = np.asarray(v, float), unit(axis)
    return v * math.cos(angle) + np.cross(axis, v) * math.sin(angle) + axis * np.dot(axis, v) * (1 - math.cos(angle))


class Plant:
    def __init__(self):
        self.v, self.nor, self.uv, self.c, self.f, self.n = [], [], [], [], [], 0

    def grid(self, p, uv, c, normal=None):
        """p (rows, cols, 3); uv the same grid on the sheet, in pixels; c rgba, one or per corner."""
        rows, cols = p.shape[:2]
        if normal is None:
            du = np.gradient(p, axis=1) if cols > 1 else np.zeros_like(p)
            dv = np.gradient(p, axis=0)
            normal = unit(np.cross(du, dv))
        normal = np.asarray(normal)[:, None] if np.ndim(normal) == 2 else normal      # one for each row
        self.v.append(p.reshape(-1, 3))
        self.nor.append(np.broadcast_to(normal, p.shape).reshape(-1, 3))
        self.uv.append(np.asarray(uv, float).reshape(-1, 2) / SIZE)
        self.c.append(np.broadcast_to(c, p.shape[:2] + (4,)).reshape(-1, 4))
        i = (np.arange((rows - 1) * cols).reshape(rows - 1, cols)[:, :-1]).reshape(-1) + self.n
        self.f.append(np.stack([i, i + 1, i + cols + 1], 1))
        self.f.append(np.stack([i, i + cols + 1, i + cols], 1))
        self.n += rows * cols

    def tris(self, p, uv, c, normal, f):
        self.v.append(np.asarray(p, float))
        self.nor.append(np.asarray(normal, float))
        self.uv.append(np.asarray(uv, float) / SIZE)
        self.c.append(np.broadcast_to(c, (len(p), 4)))
        self.f.append(np.asarray(f, int) + self.n)
        self.n += len(p)

    def add(self, other):
        for v, nor, uv, c in zip(other.v, other.nor, other.uv, other.c):
            self.v.append(v), self.nor.append(nor), self.uv.append(uv), self.c.append(c)
        self.f += [f + self.n for f in other.f]
        self.n += other.n

    def count(self):
        return sum(len(f) for f in self.f)

    def object(self, name, mat):
        v, f = np.concatenate(self.v).astype(np.float32), np.concatenate(self.f).astype(np.int32)
        # Drop slivers with no area: rows that close to a point make them.
        face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        # The front of a face is the side its corners' normals say.
        wrong = (face * np.concatenate(self.nor)[f].sum(1)).sum(1) < 0
        f[wrong] = f[wrong][:, ::-1]
        f = f[np.linalg.norm(face, axis=1) > 1e-10]
        me = bpy.data.meshes.new(name)
        me.vertices.add(len(v))
        me.vertices.foreach_set("co", v.ravel())
        me.loops.add(len(f) * 3)
        me.loops.foreach_set("vertex_index", f.ravel())
        me.polygons.add(len(f))
        me.polygons.foreach_set("loop_start", np.arange(0, len(f) * 3, 3, dtype=np.int32))
        me.polygons.foreach_set("use_smooth", np.ones(len(f), dtype=bool))
        me.update(calc_edges=True)
        uv = np.concatenate(self.uv)[f.ravel()]
        uv = np.stack([uv[:, 0], 1 - uv[:, 1]], 1)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.astype(np.float32).ravel())
        a = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.clip(np.concatenate(self.c), 0, 1).astype(np.float32).ravel())
        me.materials.append(mat)
        me.normals_split_custom_set_from_vertices(unit(np.concatenate(self.nor)).astype(np.float32))
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def tube(plant, points, radius, sides, c, cell="stem", around=1.0):
    points = np.asarray(points, float)
    n = len(points)
    radius = np.broadcast_to(np.asarray(radius, float), (n,))
    d = unit(np.gradient(points, axis=0))
    ref = UP if abs(d[0][2]) < 0.8 else np.array([1.0, 0, 0])
    side = []
    s = unit(np.cross(d[0], ref))
    for k in range(n):
        s = unit(s - d[k] * np.dot(s, d[k]))
        side.append(s)
    side = np.array(side)
    other = np.cross(d, side)
    a = np.linspace(0, 2 * math.pi, sides + 1)
    ring = side[:, None] * np.cos(a)[None, :, None] + other[:, None] * np.sin(a)[None, :, None]
    x, y, w, h = CELLS[cell]
    uu, tt = np.meshgrid(x + 2 + (w - 4) * np.linspace(0, around, sides + 1), y + h - 3 - (h - 6) * np.linspace(0, 1, n))
    c = np.asarray(c, float)
    if c.ndim == 2:
        c = c[:, None]
    plant.grid(points[:, None] + ring * radius[:, None, None], np.stack([uu, tt], -1), c, ring)


# ------------------------------------------------------------------ ferns

def leaflet(plant, r, base, along, up, length, cell, steps, seen, dead, sway, curl):
    """One pinna: a strip folded along its rib, drooping and curling at the tip."""
    x, y, w, h = CELLS["pinna%d" % cell]
    along = unit(along)
    side = unit(np.cross(up, along))
    up = np.cross(along, side)
    half = length * h / w * 0.5 * r.uniform(0.92, 1.12)
    s = np.linspace(0, 1, steps + 1)
    bow = r.uniform(-0.05, 0.05)
    roll = r.uniform(-0.35, 0.35)
    mid = np.asarray(base)[None] + along[None] * (length * (s - 0.10 * curl * s ** 3))[:, None] - up[None] * (length * (0.10 * s ** 2 + 0.24 * curl * s ** 3))[:, None] + side[None] * (bow * length * s * s)[:, None]
    q = np.array([-1.0, 0.0, 1.0])
    twist = roll * s
    out = side[None] * np.cos(twist)[:, None] + up[None] * np.sin(twist)[:, None]
    top = up[None] * np.cos(twist)[:, None] - side[None] * np.sin(twist)[:, None]
    # Lobes hang a little from the rib.
    p = mid[:, None] + out[:, None] * (half * q)[None, :, None] - top[:, None] * (np.abs(q) * half * (0.22 + 0.5 * curl))[None, :, None]
    uu, vv = np.meshgrid(y + h / 2 - q * (h / 2 - 1), x + 2 + s * (w - 6))
    c = np.empty((steps + 1, 3, 4))
    c[..., 0] = np.clip(seen * (0.62 + 0.45 * s[:, None]), 0, 1)
    c[..., 1] = np.clip(dead + 0.25 * dead * s[:, None], 0, 1)
    c[..., 2] = sway
    c[..., 3] = 0.40
    n = unit(top[:, None] + out[:, None] * (q * 0.35)[None, :, None] + along[None, None] * 0.12)
    plant.grid(p, np.stack([vv, uu], -1), c, n)


def frond(r, base, azimuth, length, steep, arch, half, pairs, level, dead=0.0, bare=0.20, kinds=(0, 0, 1, 2), reach=1.0, limp=0.0):
    """A whole leaf of the fern. level 0: every leaflet bent on its own; 1: every leaflet one fold; 2: a strip."""
    plant = Plant()
    r = np.random.default_rng(r.integers(1 << 30))      # the same draw at every level
    steps = 26
    out = np.array([math.cos(azimuth), math.sin(azimuth), 0.0])
    side = np.array([-out[1], out[0], 0.0])
    veer, wobble = r.uniform(-0.5, 0.5), r.uniform(0, 6.28)
    p, pts, tans = np.asarray(base, float).copy(), [], []
    for i in range(steps + 1):
        s = i / steps
        a = steep - arch * s ** 1.35 - limp * max(s - 0.25, 0) * 1.6
        d = out * math.cos(a) + UP * math.sin(a) + side * (veer * s * s + 0.05 * math.sin(s * 7 + wobble))
        d = unit(d)
        pts.append(p.copy()), tans.append(d)
        p = p + d * length / steps
        if p[2] < 0.006 and limp > 0:
            p[2] = 0.006 + 0.004 * math.sin(i)
    pts, tans = np.array(pts), np.array(tans)
    at = lambda s: np.array([np.interp(s * steps, np.arange(steps + 1), pts[:, k]) for k in range(3)])
    tan = lambda s: unit(np.array([np.interp(s * steps, np.arange(steps + 1), tans[:, k]) for k in range(3)]))
    tip_from = 0.90
    swayed = lambda s: min(s, 1.0) ** 2 * (0.35 if limp else 1.0)
    # Light finds the outer part of the clump and little of its heart.
    light = lambda s: 0.20 + 0.80 * np.clip((s - 0.05) / 0.55, 0, 1)
    if level < 2:
        n = 11 if level == 0 else 6
        keep = np.linspace(0, tip_from + 0.03, n)
        col = np.stack([light(keep), np.full(n, dead * 0.6), [swayed(k) for k in keep], np.full(n, 0.15)], 1)
        tube(plant, [at(k) for k in keep], length * 0.0048 * (1 - 0.80 * keep) + 0.0004, 4 if level == 0 else 3, col)
        for i in range(pairs):
            t = (i + 0.35) / pairs
            s = bare + (tip_from + 0.02 - bare) * t
            size = half * reach * (math.sin(math.pi * (0.20 + 0.80 * t) ** 0.85) ** 0.72 * 0.94 + 0.06)
            for sgn in (1, -1):
                missing, jitter, tone, own = r.random(), r.uniform(-0.10, 0.10), r.uniform(0.82, 1.12), r.uniform(-1, 1)
                kind = kinds[r.integers(len(kinds))]
                brown = np.clip(dead + r.uniform(-0.12, 0.12) + (0.45 if missing > 0.93 and dead < 0.3 else 0.0), 0, 1)
                curl = np.clip(r.uniform(0.0, 0.45) + dead * 0.9, 0, 1.4)
                if missing < 0.02 + dead * 0.10:
                    continue
                T = tan(s)
                B = unit(np.cross(T, UP)) if abs(T[2]) < 0.97 else side
                N = np.cross(B, T)
                if N[2] < 0 and not limp:
                    N, B = -N, -B
                a = math.radians(82 - 34 * t) + jitter
                along = T * math.cos(a) + B * sgn * math.sin(a) + N * (0.16 - 0.28 * t + 0.12 * own - 0.35 * dead)
                leaflet(plant, r, at(s + sgn * 0.004), along, N, size * tone, kind, 4 if level == 0 else 1, light(s) * r.uniform(0.80, 1.08), brown, swayed(s), curl)
        lo, hi, n = tip_from, 1.0, 4 if level == 0 else 2
        frac = (0.80, 0.985)
        width = half * reach * 0.34
    else:
        lo, hi, n = bare * 0.8, 1.0, 5
        frac = (0.0, 0.985)
        width = half * reach * 1.02
    # The very end, or the far version of all of it, is cut from a picture of a whole frond.
    x, y, w, h = CELLS["frond1" if dead > 0.6 else "frond0"]
    s = np.linspace(0, 1, n + 1)
    ss = lo + (hi - lo) * s
    mid, T = np.array([at(k) for k in ss]), np.array([tan(k) for k in ss])
    B = unit(np.cross(T, UP) + side * 1e-3)
    N = np.cross(B, T)
    q = np.array([-1.0, 0.0, 1.0])
    p = mid[:, None] + B[:, None] * (width * q)[None, :, None] - N[:, None] * (np.abs(q) * width * 0.16)[None, :, None]
    keep_h = h / 2 - 2 if level == 2 else (h / 2 - 2) * 0.62
    uu, vv = np.meshgrid(y + h / 2 + q * keep_h, x + 4 + (frac[0] + (frac[1] - frac[0]) * s) * (w - 10))
    c = np.empty((n + 1, 3, 4))
    c[..., 0], c[..., 1], c[..., 2], c[..., 3] = np.repeat(np.array([light(k) for k in ss])[:, None], 3, 1) * (0.82 if level == 2 else 1.0), 0.0 if dead > 0.6 else dead, np.repeat(np.array([swayed(k) for k in ss])[:, None], 3, 1), 0.4
    plant.grid(p, np.stack([vv, uu], -1), c, unit(N[:, None] + B[:, None] * (q * 0.3)[None, :, None]))
    return plant


def crozier(r, base, azimuth, height, level):
    """A young frond still rolled up."""
    plant = Plant()
    if level == 2:
        return plant
    out = np.array([math.cos(azimuth), math.sin(azimuth), 0.0])
    turns, size = 1.7, height * 0.13
    n = 9 if level else 22
    pts = [np.asarray(base) + UP * height * s + out * 0.10 * height * s * s for s in np.linspace(0, 1, 5)[:-1]]
    centre = np.asarray(base) + UP * height + out * (0.10 * height + size)
    for s in np.linspace(0, 1, n):
        a = math.pi - s * turns * 2 * math.pi
        rad = size * (1 - 0.80 * s)
        pts.append(centre + out * math.cos(a) * rad + UP * math.sin(a) * rad)
    k = np.linspace(0, 1, len(pts))
    tube(plant, pts, 0.0021 * (1 - 0.5 * k) + 0.0006, 5 if level == 0 else 3, (0.75, 0.05, 0.25, 0.2))
    if level == 0:
        for i in range(5, len(pts) - 1, 1):        # leaflets still folded along the coil
            for sgn in (1, -1):
                d = unit(np.asarray(pts[i + 1]) - pts[i])
                leaflet(plant, r, pts[i], d * 0.7 + np.cross(out, UP) * sgn, np.cross(d, np.cross(out, UP) * sgn), 0.013 * (1.2 - 0.6 * i / len(pts)), 0, 1, 0.8, 0.0, 0.25, 0.5)
    return plant


def pad(plant, r, radius, level):
    """The handful of black humus it stands in: a low, ragged heap."""
    radius *= [1.0, 1.0, 0.7][level]
    sides, rings = [(22, 3), (11, 2), (6, 1)][level]
    a = np.linspace(0, 2 * math.pi, sides + 1)
    ph = r.uniform(0, 6.28, 4)
    ragged = 0.86 + 0.13 * np.sin(a * 2 + ph[0]) + 0.10 * np.sin(a * 3 + ph[1]) + 0.07 * np.sin(a * 5 + ph[2])
    t = np.linspace(0, 1, rings + 1)
    x, y = np.cos(a)[None] * ragged[None] * radius * t[:, None], np.sin(a)[None] * ragged[None] * radius * t[:, None]
    bump = 0.5 + 0.5 * np.sin(x * 330 + ph[0]) * np.cos(y * 290 + ph[1])
    z = radius * 0.13 * (1 - t[:, None] ** 1.6) * (0.55 + 0.8 * bump) - 0.0012 * t[:, None] ** 4
    p = np.stack([x, y, z], -1)
    gx, gy, w, h = CELLS["ground"]
    uv = np.stack([gx + w / 2 + x / 0.16 * w, gy + h / 2 + y / 0.16 * h], -1)
    uv[..., 0], uv[..., 1] = np.clip(uv[..., 0], gx + 3, gx + w - 3), np.clip(uv[..., 1], gy + 3, gy + h - 3)
    c = np.empty(p.shape[:2] + (4,))
    c[..., 0], c[..., 1], c[..., 2], c[..., 3] = (0.40 + 0.42 * bump) * (1 - 0.35 * t[:, None] ** 3), np.clip(0.95 - 0.55 * bump, 0, 1), 0.0, 0.0
    n = unit(np.stack([x / radius * 0.7 + 0.35 * np.cos(x * 330 + ph[0]), y / radius * 0.7 + 0.35 * np.cos(y * 290 + ph[1]), np.ones_like(x)], -1))
    plant.grid(p, uv, c, n)


def collar(plant, r, radius, level, thick=1.0):
    """Moss and crumbs about the foot, so nothing grows straight out of a tile."""
    pad(plant, r, radius * 0.95, level)
    if level == 2:
        return
    count = [52, 14][level]
    # Old roots, needles and dead moss fray the edge of the heap: no line where it meets the floor.
    for i in range([44, 14][level]):
        a = i / [44, 14][level] * 2 * math.pi + r.uniform(-0.12, 0.12)
        out = np.array([math.cos(a), math.sin(a), 0.0])
        d = radius * r.uniform(0.62, 0.92)
        moss_card(plant, r, out * d - UP * 0.001, unit(out * r.uniform(0.9, 2.2) + UP), min(radius * 0.32, 0.0105) * r.uniform(0.7, 1.25) * [1, 1.6][level], r.uniform(0.45, 0.95), False, dead=r.uniform(0.55, 1.0) if r.random() < 0.7 else 0.1)
    for i in range(int(count * thick)):
        # Most of it breaks up the edge of the heap; some of it is dead.
        a, d = r.uniform(0, 6.28), radius * (r.uniform(0.62, 0.98) if i % 4 else math.sqrt(r.random())) * (1 + 0.6 * r.random() ** 4)
        moss_card(plant, r, np.array([math.cos(a) * d, math.sin(a) * d * 0.8, -0.002]), unit([math.cos(a) * 0.4, math.sin(a) * 0.4, 1.0]), r.uniform(0.009, 0.016) * [1, 1.5][level], 0.55 + 0.35 * d / radius, i % 3 == 0, dead=0.9 if r.random() < 0.45 else 0.05)


def crown(plant, r, radius, level):
    """The rootstock: a shaggy brown knob of chaff with the broken stalks of other years in it."""
    if level == 2:
        return
    for i in range([46, 14][level]):
        a, k = r.uniform(0, 6.28), r.random()
        out = np.array([math.cos(a), math.sin(a), 0.0])
        at = out * radius * (0.25 + 0.75 * k) + UP * radius * 0.55 * (1 - k * k)
        moss_card(plant, r, at, unit(out * (0.35 + k) + UP * (1.1 - 0.6 * k)), radius * r.uniform(0.55, 0.95) * [1, 1.5][level], 0.75, False, dead=r.uniform(0.75, 1.0))
    for i in range(7):
        a, h, tilt = i * 2.4 + r.uniform(-0.4, 0.4), radius * r.uniform(0.7, 1.7), r.uniform(0.2, 0.9)
        out = np.array([math.cos(a), math.sin(a), 0.0])
        if level == 0:
            p0 = out * radius * 0.5
            tube(plant, [p0, p0 + (out * tilt + UP) * h * 0.5, p0 + (out * tilt * 1.3 + UP) * h], [0.0021, 0.0018, 0.0013], 4, (0.6, 0.75, 0.0, 0.05))


def fern(kind, level):
    r = np.random.default_rng({"a": 11, "b": 12, "c": 13, "d": 14}[kind])
    plant = Plant()
    if kind == "a":        # a grown clump
        for i in range(9):
            old = i >= 7
            a = i * 2.39996 + r.uniform(-0.25, 0.25)
            plant.add(frond(r, [math.cos(a) * 0.012, math.sin(a) * 0.012, 0], a, r.uniform(0.34, 0.46) * (0.9 if old else 1), r.uniform(1.00, 1.32) - 0.05 * i, r.uniform(1.05, 1.45), 0.078, 19, level, dead=0.9 if old else r.uniform(0, 0.12), kinds=(3, 3, 3, 2) if old else (0, 0, 1, 1, 0, 2), limp=1.0 if old else 0.0))
        crown(plant, r, 0.026, level)
        collar(plant, r, 0.065, level, 1.8)
    elif kind == "b":      # young: few fronds, two still rolled
        for i in range(5):
            a = i * 2.39996 + 0.7 + r.uniform(-0.3, 0.3)
            plant.add(frond(r, [math.cos(a) * 0.008, math.sin(a) * 0.008, 0], a, r.uniform(0.17, 0.25), r.uniform(1.0, 1.35), r.uniform(0.8, 1.2), 0.047, 15, level, dead=r.uniform(0, 0.06), kinds=(0, 0, 0, 1)))
        for i in range(2):
            plant.add(crozier(r, [0.006 * (1 - 2 * i), 0.008, 0], 1.0 + 2.4 * i, [0.085, 0.055][i], level))
        crown(plant, r, 0.015, level)
        collar(plant, r, 0.040, level, 1.2)
    elif kind == "c":      # going under: more brown than green
        for i in range(8):
            old = i >= 3
            a = i * 2.39996 + 2.0 + r.uniform(-0.3, 0.3)
            plant.add(frond(r, [math.cos(a) * 0.012, math.sin(a) * 0.012, 0], a, r.uniform(0.26, 0.38), r.uniform(0.7, 1.0) if old else r.uniform(1.0, 1.25), r.uniform(1.1, 1.6), 0.066, 17, level, dead=r.uniform(0.75, 1.0) if old else r.uniform(0.1, 0.3), kinds=(3, 3, 2) if old else (0, 1, 2), limp=r.uniform(0.7, 1.2) if old else 0.0, reach=0.8 if old else 1.0))
        crown(plant, r, 0.026, level)
        collar(plant, r, 0.06, level, 1.6)
    else:                  # rooted in a ledge: everything leans out (+x) and hangs
        for i in range(8):
            a = (i - 3.5) * 0.36 + r.uniform(-0.12, 0.12)
            plant.add(frond(r, [0.0, (i - 3.5) * 0.006, 0], a, r.uniform(0.28, 0.42), r.uniform(0.45, 1.05), r.uniform(1.4, 2.0), 0.070, 18, level, dead=0.85 if i in (1, 6) else r.uniform(0, 0.14), kinds=(3, 2) if i in (1, 6) else (0, 1, 1, 0, 2)))
        crown(plant, r, 0.020, level)
        collar(plant, r, 0.05, level, 1.4)
    return plant


# ------------------------------------------------------------------ moss

def smooth(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def moss_card(plant, r, at, n, size, seen, flat, kind=None, dead=None, lie=None):
    """A few shoots on a card: standing up from the cushion, or a rosette lying on it."""
    turn = r.uniform(0, 6.28)
    n = unit(n)
    ref = unit(np.cross(n, UP if abs(n[2]) < 0.9 else np.array([1.0, 0, 0])))
    side = turned(ref, n, turn)
    if flat:
        name = kind or "star%d" % r.integers(4)
        up = np.cross(n, side)
        lift = n * size * r.uniform(0.38, 0.62)
        tilt = unit(n + (side * r.uniform(-1, 1) + up * r.uniform(-1, 1)) * 0.40)
        side = unit(side - tilt * np.dot(side, tilt))
        up = np.cross(tilt, side)
        k = size * 0.50
        p = np.array([[at + lift - side * k - up * k, at + lift + side * k - up * k], [at + lift - side * k + up * k, at + lift + side * k + up * k]])
        shade = np.array([[seen, seen], [seen, seen]]) * r.uniform(0.70, 1.0)
        nn = unit(n + tilt * 0.25)
    else:
        name = kind or "tuft%d" % r.integers(8)
        grow = unit(n * 1.0 + side * r.uniform(-0.35, 0.35) + np.cross(n, side) * r.uniform(-0.45, 0.45) + UP * 0.25)
        if lie is not None:      # combed over: the light catches the sides of the shoots, not only their ends
            grow = unit(grow * 0.5 + np.asarray(lie))
            side = unit(np.cross(grow, n) + side * 0.35)
        k = size * 0.58
        tall = size * r.uniform(0.85, 1.25)
        low = at - n * size * 0.22
        p = np.array([[low - side * k, low + side * k], [low - side * k + grow * tall, low + side * k + grow * tall]])
        shade = np.array([[0.05, 0.05], [1.0, 1.0]]) * seen * r.uniform(0.70, 1.05)
        nn = unit(n * 0.85 + grow * 0.3 + np.cross(side, grow) * r.uniform(-0.35, 0.35))
    x, y, w, h = CELLS[name]
    if r.random() < 0.5:
        x, w = x + w, -w
    b = 1.5 * np.sign(w)
    uv = np.array([[[x + b, y + h - 1.5], [x + w - b, y + h - 1.5]], [[x + b, y + 1.5], [x + w - b, y + 1.5]]])
    c = np.empty((2, 2, 4))
    c[..., 0], c[..., 1], c[..., 2], c[..., 3] = shade, np.clip(r.normal(0.03, 0.10), 0, 0.7) if dead is None else dead, 0.0, 0.0
    plant.grid(p, uv, c, nn)


class Cushion:
    """A patch as a height over the plane (u, v), then laid on whatever it grows on."""

    def __init__(self, seed, blobs, bounds, rough=0.35, lay=None):
        self.blobs, self.bounds, self.rough, self.lay = np.array(blobs, float), bounds, rough, lay
        r = np.random.default_rng(seed)
        self.wave = [(r.uniform(40, 260), r.uniform(0, 6.28), r.uniform(0, 6.28)) for _ in range(9)]

    def height(self, u, v):
        u, v = np.asarray(u, float), np.asarray(v, float)
        wob = np.zeros_like(u)
        for f, a, ph in self.wave:
            wob = wob + np.sin((u * math.cos(a) + v * math.sin(a)) * f + ph) / (1 + f * 0.012)
        wob = wob / 3.2
        h, self.inside = np.full(u.shape, -1.0), np.full(u.shape, -1.0)
        for x, y, a, b, turn, tall in self.blobs:
            c, s = math.cos(turn), math.sin(turn)
            dx, dy = u - x, v - y
            d = np.hypot((dx * c + dy * s) / a, (-dx * s + dy * c) / b) + wob * self.rough * 0.5
            top = np.where(d < 1, tall * np.sqrt(np.clip(1 - d * d, 0, 1)) * (0.86 + 0.14 * wob), -1.0)
            h, self.inside = np.maximum(h, top), np.maximum(self.inside, 1 - d)
        return h

    def clump(self, u, v):
        """0 to 1: where the shoots stand short or tall."""
        t = np.zeros_like(np.asarray(u, float))
        for f, a, ph in self.wave[:5]:
            t = t + np.sin((np.asarray(u) * math.sin(a) - np.asarray(v) * math.cos(a)) * (f * 0.7 + 90) + ph * 2)
        return np.clip(0.5 + t * 0.24, 0, 1)

    def age(self, u, v):
        """Patches that dried out and browned."""
        t = np.zeros_like(np.asarray(u, float))
        for f, a, ph in self.wave[5:]:
            t = t + np.sin((np.asarray(u) * math.cos(a) + np.asarray(v) * math.sin(a)) * (f * 0.25 + 25) + ph * 3)
        return np.clip(t * 0.22 - 0.12, 0, 0.6)

    def place(self, u, v, h):
        """The point `h` above the surface at (u, v), and the way the surface faces there."""
        if self.lay is not None:
            return self.lay(u, v, h)
        return np.stack([u, v, h], -1), np.broadcast_to(UP, np.shape(u) + (3,))

    def normal(self, u, v):
        e = 0.0025
        h = lambda a, b: np.maximum(self.height(a, b), 0)
        a = self.place(u + e, v, h(u + e, v))[0] - self.place(u - e, v, h(u - e, v))[0]
        b = self.place(u, v + e, h(u, v + e))[0] - self.place(u, v - e, h(u, v - e))[0]
        return unit(np.cross(a, b))


def moss(kind, level):
    seed = {"a": 21, "b": 22, "c": 23, "d": 24, "e": 25}[kind]
    r = np.random.default_rng(seed)
    lay, hang, rough = None, 0.0, 0.45
    if kind == "a":        # a round cushion, several grown into one
        blobs = [(0, 0, 0.050, 0.043, 0.3, 0.030), (0.040, 0.018, 0.034, 0.028, 1.0, 0.022), (-0.036, -0.022, 0.032, 0.030, 0.0, 0.021), (-0.018, 0.036, 0.026, 0.020, 0.5, 0.012), (0.022, -0.038, 0.022, 0.018, 0.0, 0.010), (0.079, 0.004, 0.012, 0.010, 0, 0.006), (-0.074, 0.014, 0.010, 0.012, 0, 0.006)]
        bounds, area = (-0.095, 0.095, -0.07, 0.07), 0.0115
    elif kind == "b":      # a seam: along a skirting, a joint between tiles
        blobs = []
        x = -0.19
        while x < 0.19:
            a = r.uniform(0.018, 0.036)
            blobs.append((x + a * 0.6, r.uniform(-0.006, 0.006), a, r.uniform(0.010, 0.022), r.uniform(-0.3, 0.3), r.uniform(0.006, 0.014)))
            x += a * r.uniform(0.85, 1.55)
        bounds, area = (-0.21, 0.25, -0.035, 0.035), 0.0115
    elif kind == "c":      # a thin torn sheet, thicker where it began
        # It started in a crack and spread from there, more downhill than up.
        blobs, a = [], -0.35
        x, y = -0.12, 0.045
        while x < 0.125:
            a = np.clip(a + r.uniform(-0.55, 0.55), -0.9, 0.7)
            x, y = x + math.cos(a) * 0.017, y + math.sin(a) * 0.013
            fat = r.uniform(0.35, 1.0) ** 1.5 * (1 - (abs(x) / 0.15) ** 2)
            blobs.append((x, y, 0.010 + 0.026 * fat, 0.007 + 0.018 * fat, a + r.uniform(-0.4, 0.4), 0.004 + 0.009 * fat))
            for _ in range(r.integers(0, 4)):
                k = r.random() ** 2
                q = 0.005 + 0.014 * (1 - k) * r.random()
                blobs.append((x + r.normal(0, 0.018), y - 0.012 - 0.085 * k, q, q * r.uniform(0.9, 2.0), r.uniform(-0.4, 0.4), 0.003 + q * 0.35))
        rough = 1.15
        bounds, area = (-0.16, 0.16, -0.13, 0.10), 0.0235
    elif kind == "d":      # over the lip of a ledge: v > 0 lies on top, v < 0 hangs down the face (which looks along -y)
        lip = 0.012

        def lay(u, v, h):
            u, v, h = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float), np.asarray(h, float))
            a = np.clip(-v / lip, 0, math.pi / 2)
            over = np.maximum(-v - lip * math.pi / 2, 0)
            n = np.stack([np.zeros_like(a), -np.sin(a), np.cos(a)], -1)
            y = np.maximum(v, 0) - lip * np.sin(a)
            z = -lip * (1 - np.cos(a)) - over
            return np.stack([u, y, z], -1) + n * h[..., None], n

        blobs = [(0, 0.0, 0.055, 0.042, 0, 0.018), (0.065, 0.006, 0.042, 0.030, 0.2, 0.014), (-0.062, -0.006, 0.040, 0.040, -0.1, 0.015), (-0.034, -0.070, 0.019, 0.074, 0.06, 0.012), (-0.020, -0.120, 0.009, 0.040, 0.1, 0.007), (0.034, -0.060, 0.012, 0.072, -0.12, 0.010), (0.010, -0.050, 0.007, 0.034, 0.1, 0.007), (-0.054, -0.085, 0.006, 0.030, 0.1, 0.006), (-0.080, -0.050, 0.010, 0.040, 0.0, 0.009), (0.080, -0.034, 0.013, 0.034, 0.1, 0.009), (0.054, -0.030, 0.008, 0.026, 0, 0.007), (0.112, 0.012, 0.016, 0.014, 0, 0.007), (-0.106, 0.010, 0.014, 0.016, 0, 0.007)]
        bounds, area, hang = (-0.125, 0.135, -0.165, 0.05), 0.0185, 1.0
    else:                  # crumbs of it, just starting
        blobs = [(r.uniform(-0.07, 0.07), r.uniform(-0.05, 0.05), a, a * r.uniform(0.7, 1.1), r.uniform(0, 3), a * r.uniform(0.40, 0.62)) for a in (0.021, 0.016, 0.013, 0.010, 0.008, 0.007, 0.006, 0.006)]
        bounds, area = (-0.10, 0.10, -0.08, 0.08), 0.0040
    cushion = Cushion(seed, blobs, bounds, rough, lay=lay)
    plant = Plant()

    # The body: a fine sheet of moss from above, sunk at the rim.
    cell = [0.0068, 0.0105, 0.0190][level]
    nu, nv = int((bounds[1] - bounds[0]) / cell) + 2, int((bounds[3] - bounds[2]) / cell) + 2
    u, v = np.meshgrid(np.linspace(bounds[0], bounds[1], nu), np.linspace(bounds[2], bounds[3], nv))
    u = u + r.uniform(-0.28, 0.28, u.shape) * cell
    v = v + r.uniform(-0.28, 0.28, v.shape) * cell
    h = cushion.height(u, v)
    solid = cushion.inside > [0.16, 0.10, 0.0][level]
    # The ring round the solid part is drawn in under it and sunk: the rim is all shoots, never a cut edge.
    grown, near, pull = solid.copy(), np.zeros(u.shape), np.zeros(u.shape + (2,))
    for ax in (0, 1):
        for sh in (1, -1):
            other = np.roll(solid, sh, ax)
            grown |= other
            near += other
            pull += np.roll(np.stack([u, v], -1), sh, ax) * other[..., None]
    ring = grown & ~solid
    mid = pull / np.maximum(near, 1)[..., None]
    u0, v0 = u, v
    u = np.where(ring, u * 0.45 + mid[..., 0] * 0.55, u)
    v = np.where(ring, v * 0.45 + mid[..., 1] * 0.55, v)
    p = cushion.place(u, v, np.where(solid, h * 0.80, -0.0025))[0]
    n = cushion.normal(u0, v0)
    dark = cavity(cushion, u0, v0, np.maximum(h, 0))
    x, y, w, hh = CELLS["ground"]
    # Folded back and forth, so the picture of the moss need not repeat within the sheet.
    fold = lambda t, k: np.abs((t / k) % 2.0 - 1.0)
    uv = np.stack([x + 6 + (w - 12) * fold(u - bounds[0], 0.105), y + 6 + (hh - 12) * fold(v - bounds[2], 0.105)], -1)
    c = np.stack([np.clip(dark * np.where(solid, [0.62, 0.95, 1.25][level], [0.15, 0.3, 0.6][level]), 0, 1), np.clip(cushion.age(u, v) + ring * 0.4, 0, 1), np.zeros(u.shape), np.zeros(u.shape)], -1)
    idx = np.arange(nu * nv).reshape(nv, nu)
    quads = grown[:-1, :-1] & grown[1:, :-1] & grown[:-1, 1:] & grown[1:, 1:] & (solid[:-1, :-1] | solid[1:, :-1] | solid[:-1, 1:] | solid[1:, 1:])
    a, b, d, e = idx[:-1, :-1][quads], idx[:-1, 1:][quads], idx[1:, 1:][quads], idx[1:, :-1][quads]
    used = np.unique(np.concatenate([a, b, d, e]))
    back = np.full(nu * nv, -1)
    back[used] = np.arange(len(used))
    plant.tris(p.reshape(-1, 3)[used], uv.reshape(-1, 2)[used], c.reshape(-1, 4)[used], n.reshape(-1, 3)[used], back[np.concatenate([np.stack([a, b, d], 1), np.stack([a, d, e], 1)])])

    # The shoots: taller in some clumps than in others, a few rosettes looking straight up.
    want, size = [(area / 0.0000085, 0.0118), (area / 0.0000500, 0.0195), (area / 0.0003300, 0.0300)][level]
    if kind == "e":
        size *= 0.72
        want *= 1.7
    want, done, tries = int(want * 0.62), 0, 0
    while done < want and tries < 60000:
        tries += 1
        uu, vv = r.uniform(bounds[0], bounds[1]), r.uniform(bounds[2], bounds[3])
        hh = float(cushion.height(uu, vv))
        if hh < 0:
            continue
        at, n = cushion.place(uu, vv, hh * 0.80)[0], cushion.normal(uu, vv)
        clump = float(cushion.clump(uu, vv))
        k = size * (0.66 + 0.34 * smooth(0, 0.010, hh)) * r.uniform(0.75, 1.2) * (0.72 + 0.62 * clump)
        seen = float(cavity(cushion, uu, vv, max(hh, 0))) * (0.72 + 0.36 * clump)
        old = np.clip(float(cushion.age(uu, vv)) + r.normal(0, 0.07), 0, 1)
        flat = r.random() < (0.05 if level == 0 else 0.25)
        lie = None
        if r.random() < (0.85 if kind == "c" else 0.45):
            a = r.uniform(0, 6.28)
            t = np.cross(n, [math.cos(a), math.sin(a), 0.3])
            lie = unit(t) * r.uniform(0.5, 1.5) + (np.array([0, -0.7, 0]) if kind == "c" else 0) + (np.array([0, 0, -0.8]) if hang and vv < 0 else 0)
        moss_card(plant, r, at, n, k * (0.85 if flat else 1), min(seen, 1), flat, dead=old, lie=lie)
        done += 1
    # The rim: shoots leaning out over the floor, browner and lower, thinning into crumbs.
    if level < 2:
        where = np.argwhere(ring)
        r.shuffle(where)
        for iv, iu in where[:len(where) if level == 0 else len(where)]:
            for _ in range(3 if level == 0 else 1):
                uu, vv = u[iv, iu] + r.normal(0, cell * 0.45), v[iv, iu] + r.normal(0, cell * 0.45)
                out = np.array([u0[iv, iu] - mid[iv, iu, 0], v0[iv, iu] - mid[iv, iu, 1]])
                out = out / max(np.hypot(*out), 1e-6)
                step = 0.004
                a0, face = cushion.place(uu, vv, 0.0)
                a1 = cushion.place(uu + out[0] * step, vv + out[1] * step, 0.0)[0]
                lean = unit(unit(np.asarray(a1) - np.asarray(a0)) * r.uniform(0.5, 1.4) + np.asarray(face))
                moss_card(plant, r, np.asarray(a0), lean, size * r.uniform(0.45, 0.85), r.uniform(0.35, 0.75), r.random() < (0.45 if kind == "c" else 0.25), dead=np.clip(r.uniform(0.0, 0.7), 0, 1))

    # Long strands creep down where it hangs, and out over the edge where it lies flat.
    if level < 2:
        for i in range(int({"a": 0, "b": 4, "c": 40, "d": 105, "e": 0}[kind] * (1 if level == 0 else 0.4))):
            for _ in range(200):
                uu, vv = r.uniform(bounds[0], bounds[1]), r.uniform(bounds[2], bounds[3])
                hh = float(cushion.height(uu, vv))
                if hh > 0 and (not hang or vv < 0.004):
                    break
            at, face = cushion.place(uu, vv, hh * 0.9)
            n = cushion.normal(uu, vv)
            down = unit(-UP + n * r.uniform(0.0, 0.45)) if hang else unit(n - np.asarray(face) * np.dot(n, face) + r.normal(0, 0.35, 3))
            down = unit(down - np.asarray(face) * np.dot(down, face) * (0.75 if not hang else 0.6))
            side = unit(np.cross(face, down))
            long_, half = (0.011 + 0.030 * r.random() ** 2.2) * (1 if level == 0 else 1.5) * (1.0 if hang else 0.6), 0.5
            s = np.linspace(0, 1, 3)
            mid = np.asarray(at)[None] + down[None] * (long_ * s)[:, None] - np.asarray(face)[None] * (0.18 * long_ * s ** 2)[:, None] + np.asarray(face)[None] * 0.0035
            q = np.array([-1.0, 1.0]) * long_ * half
            card = mid[:, None] + side[None, None] * q[None, :, None]
            x, y, w, hh2 = CELLS["strand%d" % r.integers(2)]
            uu2, vv2 = np.meshgrid([x + 1.5, x + w - 1.5], y + 1.5 + (hh2 - 3) * s)
            c = np.empty((3, 2, 4))
            c[..., 0], c[..., 1], c[..., 2], c[..., 3] = np.array([0.20, 0.50, 0.85])[:, None], np.clip(r.normal(0.12, 0.18), 0, 0.7), 0.0, 0.0
            plant.grid(card, np.stack([uu2, vv2], -1), c, unit(n * 0.7 + np.asarray(face) * 0.6))

    # A cushion in fruit.
    if level == 0 and kind in "ad":
        for i in range(7 if kind == "a" else 5):
            for _ in range(200):
                uu, vv = r.uniform(bounds[0], bounds[1]) * 0.6, r.uniform(max(bounds[2], -0.02), bounds[3]) * 0.6
                hh = float(cushion.height(uu, vv))
                if hh > 0.009:
                    break
            at, n = cushion.place(uu, vv, hh * 0.86)[0], cushion.normal(uu, vv)
            side = turned(unit(np.cross(n, [0.3, 0.8, 0.1])), n, r.uniform(0, 6.28))
            grow = unit(n + UP * 0.6)
            x, y, w, hh2 = CELLS["setae"]
            t = r.uniform(0.021, 0.030)
            p = np.array([[at - side * t * 0.5, at + side * t * 0.5], [at - side * t * 0.5 + grow * t, at + side * t * 0.5 + grow * t]])
            plant.grid(p, np.array([[[x + 2, y + hh2 - 2], [x + w - 2, y + hh2 - 2]], [[x + 2, y + 2], [x + w - 2, y + 2]]]), (0.9, 0.0, 0.04, 0.1), unit(n + side * 0.2))
    return plant


def cavity(cushion, u, v, h):
    """Where cushions meet it is dark: compare the height here with the ground round about."""
    around = np.zeros(np.shape(u))
    for a in np.linspace(0, 2 * math.pi, 7)[:-1]:
        around = around + np.maximum(cushion.height(u + math.cos(a) * 0.011, v + math.sin(a) * 0.011), 0) / 6
    return np.clip(0.60 + (h - around) * 95, 0.12, 1.0)


# ------------------------------------------------------------------ grass

def grass(kind, level):
    r = np.random.default_rng({"a": 31, "b": 32, "c": 33}[kind])
    plant = Plant()
    count, tall, foot, dry = {"a": (64, 0.13, 0.018, 0.35), "b": (74, 0.24, 0.024, 0.5), "c": (66, 0.46, 0.034, 0.72)}[kind]
    share, steps, fat = [(1, 6, 1.0), (0.45, 3, 1.7), (0.34, 2, 2.6)][level]
    for i in range(count):
        a, d = r.uniform(0, 6.28), foot * math.sqrt(r.random())
        h = tall * r.uniform(0.45, 1.1) * (1.15 - 0.4 * d / foot)
        lean = r.uniform(0.05, 0.45) + 0.45 * d / foot
        bend, turn = r.uniform(0.3, 1.5), a + r.uniform(-0.7, 0.7)
        kink, kinked = r.uniform(0.45, 0.8), r.random() < 0.16
        wide = r.uniform(0.0011, 0.0024) * (1.15 if kind != "a" else 0.9)
        strip = 2 if r.random() < dry * 0.55 else (1 if r.random() < dry else 0)
        tone, roll = r.uniform(0.75, 1.0), r.uniform(-0.9, 0.9)
        if r.random() > share:
            continue
        s = np.linspace(0, 1, steps + 1)
        ang = math.pi / 2 - lean - bend * s ** 1.6 * 0.75 - (1.6 * smooth(kink, kink + 0.08, s) if kinked else 0)
        out = np.array([math.cos(turn), math.sin(turn), 0.0])
        d3 = out[None] * np.cos(ang)[:, None] + UP[None] * np.sin(ang)[:, None]
        mid = np.array([math.cos(a) * d, math.sin(a) * d, -0.003])[None] + np.concatenate([np.zeros((1, 3)), np.cumsum((d3[1:] + d3[:-1]) / 2 * h / steps, 0)])
        mid[:, 2] = np.maximum(mid[:, 2], -0.003 + 0.006 * s)
        side0 = np.array([-out[1], out[0], 0.0])
        nn = np.cross(d3, side0[None])
        side = unit(side0[None] * np.cos(roll * s)[:, None] + nn * np.sin(roll * s)[:, None])
        w = wide * fat * np.clip(1.0 - s ** 2.4, 0.03, 1) * (0.7 + 0.3 * np.minimum(s / 0.2, 1))
        x, y, cw, ch = CELLS["blade%d" % strip]
        lo = r.uniform(0, 0.4)
        p = mid[:, None] + side[:, None] * (w[:, None] * np.array([-1.0, 1.0])[None])[..., None]
        uu, vv = np.meshgrid([x + 2 + lo * cw, x + 2 + (lo + 0.5) * cw], y + ch - 4 - (ch - 8) * s)
        c = np.empty((steps + 1, 2, 4))
        c[..., 0] = (0.16 + 0.84 * np.clip(s * h / tall * 2.0, 0, 1))[:, None] * tone
        c[..., 1], c[..., 2], c[..., 3] = 0.0, (np.minimum(s * h / 0.35, 1.0) ** 2)[:, None], 0.3
        n = unit(np.cross(side, d3) + out[None] * 0.25)
        plant.grid(p, np.stack([uu, vv], -1), c, n)
    if kind == "c" and level < 2:      # last year's flowering stalks
        for i in range(6):
            a, h = r.uniform(0, 6.28), r.uniform(0.44, 0.60)
            out = np.array([math.cos(a), math.sin(a), 0.0])
            s = np.linspace(0, 1, 7 if level == 0 else 4)
            pts = out[None] * (0.01 + h * (0.10 * s + 0.24 * s ** 3))[:, None] + UP[None] * (h * (s - 0.10 * s ** 3))[:, None]
            col = np.stack([0.2 + 0.8 * s, np.zeros_like(s), np.minimum(s * h / 0.35, 1) ** 2, np.full_like(s, 0.2)], 1)
            tube(plant, pts, 0.0009 - 0.0004 * s, 3, col, "blade2")
            seeds = 26 if level == 0 else 9
            for k in range(seeds):
                t = 0.72 + 0.28 * k / seeds
                at = np.array([np.interp(t, s, pts[:, j]) for j in range(3)])
                b = k * 2.39996
                d = unit(np.array([math.cos(b) * 0.7, math.sin(b) * 0.7, 1.1]) + out * 0.3)
                ln, wd = (0.0085, 0.0011) if level == 0 else (0.014, 0.0022)
                side = unit(np.cross(d, [0.2, 0.9, 0.3]))
                p = np.array([[at, at], [at + d * ln * 0.45 - side * wd, at + d * ln * 0.45 + side * wd], [at + d * ln, at + d * ln]])
                x, y, cw, ch = CELLS["blade2"]
                uu, vv = np.meshgrid([x + 6, x + 22], [y + 200, y + 170, y + 140])
                plant.grid(p, np.stack([uu, vv], -1), (1.0, 0.25, min(h * t / 0.35, 1) ** 2, 0.2), unit(d * 0.3 + np.cross(side, d)))
    collar(plant, r, foot * 1.8, level, 1.0)
    return plant


# ------------------------------------------------------------------ ivy seedlings

def blade_leaf(plant, r, base, along, up, size, cell, steps, seen, dead, sway):
    """An ivy leaf on its stalk end: folded along the midrib, lobes drooping."""
    x, y, w, h = CELLS["ivy%d" % cell]
    along = unit(along)
    side = unit(np.cross(along, up))
    up = np.cross(side, along)
    foot = 72 / 192.0
    q, s = np.linspace(-1, 1, 5 if steps > 1 else 3), np.linspace(0, 1, steps + 1)
    fold, droop, cup = r.uniform(0.10, 0.42), r.uniform(0.05, 0.40), r.uniform(-0.15, 0.2)
    yy = (s - foot)
    p = np.asarray(base)[None, None] + along[None, None] * (size * yy)[:, None, None] + side[None, None] * (size * 0.5 * q)[None, :, None]
    lift = fold * np.abs(q)[None] * 0.5 - droop * (yy[:, None] ** 2) - 0.32 * np.abs(q)[None] ** 3 * 0.5 + cup * np.abs(q)[None] * yy[:, None]
    p = p + up[None, None] * (size * lift)[..., None]
    uu, vv = np.meshgrid(x + w / 2 + q * (w / 2 - 1.5), y + h - 1.5 - s * (h - 3))
    c = np.empty(p.shape[:2] + (4,))
    c[...] = (seen, dead, sway, 0.60)
    c[..., 0] *= (0.8 + 0.2 * s)[:, None]
    plant.grid(p, np.stack([uu, vv], -1), c)


def seedling(kind, level):
    """Ivy that came up from a dropped berry or crept in under the door."""
    r = np.random.default_rng({"a": 41, "b": 42, "c": 43}[kind])
    plant = Plant()
    stems = {"a": [(0.3, 0.115, 1.25, 7), (2.6, 0.075, 1.1, 5), (4.6, 0.050, 0.9, 4)], "b": [(0.0, 0.26, 0.42, 11), (2.9, 0.16, 0.36, 7), (1.6, 0.06, 1.1, 4)], "c": [(1.0, 0.055, 1.35, 4)]}[kind]
    for a, length, steep, leaves in stems:
        out = np.array([math.cos(a), math.sin(a), 0.0])
        n = 9
        pts, p, veer = [], np.array([math.cos(a) * 0.004, math.sin(a) * 0.004, -0.002]), 0.0
        for i in range(n + 1):
            s = i / n
            pts.append(p.copy())
            veer += r.uniform(-0.35, 0.35)
            d = turned(out, UP, veer * 0.6)
            e = steep * (1 - 0.9 * s) if steep < 0.8 else steep - 0.55 * s
            if steep < 0.8 and s > 0.75:
                e = 0.7
            p = p + unit(d * math.cos(e) + UP * math.sin(e)) * length / n
            p[2] = max(p[2], 0.0035)
        pts = np.array(pts)
        s = np.linspace(0, 1, n + 1)
        if level < 2:
            keep = np.arange(0, n + 1, 1 if level == 0 else 3)
            col = np.stack([0.35 + 0.5 * s, 0.1 * s, 0.5 * (pts[:, 2] / 0.12) ** 2, np.full(n + 1, 0.2)], 1)
            tube(plant, pts[keep], (0.0013 - 0.0006 * s[keep]) * (1 if level == 0 else 1.3), 4 if level == 0 else 3, col[keep])
        for i in range(leaves):
            t = (i + 0.9) / (leaves + 0.15)
            at = np.array([np.interp(t, s, pts[:, k]) for k in range(3)])
            b = a + (math.pi / 2 if i % 2 else -math.pi / 2) + r.uniform(-0.6, 0.6) if i < leaves - 1 else a
            stalk = r.uniform(0.010, 0.026) * (1.25 - 0.6 * t)
            d = unit(np.array([math.cos(b), math.sin(b), 0]) + out * 0.35 + UP * r.uniform(0.35, 1.0))
            tip = at + d * stalk
            size = r.uniform(0.026, 0.046) * (1.15 - 0.62 * t) * (1.2 if kind == "b" else 1.0)
            cell = [0, 1, 0, 2, 1, 3][r.integers(6)] if t < 0.75 else r.integers(2)
            seen, dead = 0.55 + 0.45 * np.clip(tip[2] / 0.05, 0, 1), np.clip(r.normal(0.0, 0.10), 0, 0.5)
            sway = 0.5 * min(tip[2] / 0.12, 1.2) ** 2
            flat = unit(np.array([d[0], d[1], 0]) + UP * r.uniform(-0.45, 0.25))
            face = unit(UP + np.array([r.uniform(-0.35, 0.35), r.uniform(-0.35, 0.35), 0]))
            if level == 0:
                bow = (at + tip) / 2 + UP * stalk * 0.15
                tube(plant, [at, bow, tip], 0.00055, 3, (seen * 0.8, 0.0, sway, 0.2))
            if level == 2 and i % 2:
                continue
            blade_leaf(plant, r, tip, flat, face, size * 1.75 * (1.25 if level == 2 else 1), cell, [4, 2, 1][level], seen * r.uniform(0.85, 1.05), dead, sway)
    collar(plant, r, 0.020 if kind != "b" else 0.032, level, 0.45)
    return plant


# ------------------------------------------------------------------ mushrooms

def mushroom(plant, r, base, lean, height, cap, flat, skin, level):
    sides, rings = [(14, 6), (8, 3), (5, 2)][level]
    d = unit(np.array([math.cos(lean), math.sin(lean), 0]) * r.uniform(0.05, 0.45) + UP)
    bow = unit(np.array([math.cos(lean), math.sin(lean), 0]))
    s = np.linspace(0, 1, [6, 4, 2][level])
    pts = np.asarray(base)[None] + d[None] * (height * s)[:, None] + bow[None] * (0.16 * height * np.sin(s * 2.6))[:, None] * r.uniform(-1, 1)
    top = pts[-1]
    axis = unit(pts[-1] - pts[-2] + UP * height * 0.05) if level < 2 else d
    x, y, w, h = CELLS["stem"]
    tube(plant, pts, cap * (0.085 + 0.03 * (1 - s) ** 3) + 0.0003, [6, 4, 3][level], np.stack([0.25 + 0.6 * s, np.zeros_like(s) + 0.15, s * 0, np.full_like(s, 0.25)], 1), "blade2")
    e1 = unit(np.cross(axis, [0.3, 0.9, 0.2]))
    e2 = np.cross(axis, e1)
    a = np.linspace(0, 2 * math.pi, sides + 1)
    ragged = 1 + 0.07 * np.sin(a * 3 + r.uniform(0, 6)) + 0.045 * np.sin(a * 7 + r.uniform(0, 6))
    split = r.uniform(0, 6.28)
    ragged = ragged * (1 - 0.20 * np.exp(-((a - split) / 0.16) ** 2)) if r.random() < 0.5 else ragged
    ragged[-1] = ragged[0]
    ring = e1[None] * np.cos(a)[:, None] + e2[None] * np.sin(a)[:, None]
    t = np.linspace(0, 1, rings + 1)
    # Bell when young, a plate when old, a small boss in the middle either way.
    fall = cap * ((1.05 - 0.85 * flat) * t ** 2.3 + 0.10 * (1 - np.exp(-(t / 0.22) ** 2))) - cap * 0.12 * flat * smooth(0.7, 1, t) * 1.0
    rad = cap * t * (1 - 0.10 * (1 - flat) * t ** 3)
    crown = top + axis * cap * (0.62 - 0.35 * flat)
    p = crown[None, None] + ring[None] * (rad[:, None] * (1 + (ragged[None] - 1) * t[:, None] ** 2))[..., None] - axis[None, None] * fall[:, None, None]
    cx, cy, cw, ch = CELLS["cap%d" % skin]
    uu, vv = cx + cw / 2 + np.cos(a)[None] * t[:, None] * (cw / 2 - 2), cy + ch / 2 - np.sin(a)[None] * t[:, None] * (ch / 2 - 2)
    slope = np.gradient(fall, rad + np.arange(rings + 1) * 1e-7)
    n = unit(axis[None, None] + ring[None] * np.clip(slope, -0.5, 4)[:, None, None])
    wet = np.full(t.shape, 0.9)
    plant.grid(p, np.stack([uu, vv], -1), np.stack([np.full_like(t, 1.0), t * 0, t * 0, wet], 1)[:, None], n)
    # Underneath: gills running up to the stem.
    if level < 2:
        inner = 2 if level else 3
        t = np.linspace(1, 0.10, inner)
        under = np.interp(t, np.linspace(0, 1, rings + 1), fall)
        wide = np.interp(t, np.linspace(0, 1, rings + 1), rad)
        q = crown[None, None] + ring[None] * (wide[:, None] * (1 + (ragged[None] - 1) * t[:, None] ** 2))[..., None] - axis[None, None] * (under + cap * (0.015 + 0.20 * (1 - t ** 2)))[:, None, None]
        gx, gy, gw, gh = CELLS["gills"]
        uu, vv = gx + gw / 2 + np.cos(a)[None] * t[:, None] * (gw / 2 - 2), gy + gh / 2 - np.sin(a)[None] * t[:, None] * (gh / 2 - 2)
        plant.grid(q, np.stack([uu, vv], -1), np.stack([0.30 * t + 0.05, t * 0, t * 0, t * 0 + 0.25], 1)[:, None], unit(-axis[None, None] + ring[None] * 0.3 * np.ones((inner, 1, 1))))


def mushrooms(kind, level):
    r = np.random.default_rng({"a": 51, "b": 52}[kind])
    plant = Plant()
    if kind == "a":        # bonnets, grey-brown, on thin stems out of rotten wood
        for i in range(9):
            a, d = r.uniform(0, 6.28), 0.026 * math.sqrt(r.random())
            old = r.random()
            mushroom(plant, r, [math.cos(a) * d, math.sin(a) * d, -0.003], a + r.uniform(-0.5, 0.5), r.uniform(0.022, 0.058) * (0.7 + 0.5 * old), r.uniform(0.0042, 0.0098) * (0.6 + 0.7 * old), old * 0.7, 0, level)
        collar(plant, r, 0.034, level, 1.0)
    else:                  # a tight troop, tan, older ones opened flat
        for i in range(13):
            a, d = i * 2.4, 0.0085 * math.sqrt(i)
            old = r.uniform(0.2, 1.0)
            mushroom(plant, r, [math.cos(a) * d, math.sin(a) * d, -0.003], a, r.uniform(0.018, 0.036) * (1.1 - 0.25 * d / 0.03), r.uniform(0.0070, 0.0135) * (0.55 + 0.6 * old), old, 1, level)
        collar(plant, r, 0.036, level, 0.9)
    return plant


# ------------------------------------------------------------------ lichen

def lichen(kind, level):
    """Crusts lying on the stone: flat, so only their outline and relief matter."""
    r = np.random.default_rng({"a": 61, "b": 62, "c": 63}[kind])
    plant = Plant()
    cells, count, span, sizes = {"a": ((0, 1), 9, 0.16, (0.030, 0.105)), "b": ((3, 1), 12, 0.20, (0.020, 0.080)), "c": ((2,), 7, 0.10, (0.014, 0.050))}[kind]
    put = []
    for i in range(count):
        size = sizes[0] + (sizes[1] - sizes[0]) * (1 - i / count) ** 1.6 * r.uniform(0.8, 1.1)
        for _ in range(60):
            at = np.array([r.normal(0, 0.5), r.normal(0, 0.5)]) * span
            if all(np.hypot(*(at - q)) > (size + k) * 0.42 for q, k in put):
                break
        put.append((at, size))
        a = r.uniform(0, 6.28)
        u, v = np.array([math.cos(a), math.sin(a), 0]) * size / 2, np.array([-math.sin(a), math.cos(a), 0]) * size / 2 * r.uniform(0.8, 1.1)
        o = np.array([at[0], at[1], 0.0012 + 0.0002 * i])
        x, y, w, h = CELLS["lichen%d" % cells[r.integers(len(cells))]]
        if level == 2 and i > 4:
            continue
        plant.grid(np.array([[o - u - v, o + u - v], [o - u + v, o + u + v]]), np.array([[[x + 1, y + h - 1], [x + w - 1, y + h - 1]], [[x + 1, y + 1], [x + w - 1, y + 1]]]), (r.uniform(0.75, 1.0), r.uniform(0, 0.15), 0, 0.02), UP)
    return plant


PLANTS = {
    **{"fern_" + k: (fern, k) for k in "abcd"}, **{"moss_" + k: (moss, k) for k in "abcde"}, **{"grass_" + k: (grass, k) for k in "abc"},
    **{"ivy_" + k: (seedling, k) for k in "abc"}, **{"mushroom_" + k: (mushrooms, k) for k in "ab"}, **{"lichen_" + k: (lichen, k) for k in "abc"},
}


# ------------------------------------------------------------------ a look at them, on the processor

def look_material():
    mat = bpy.data.materials.new("greens")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    folder = ARGS.get("sheet", OUT)
    sheet, maps = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeTexImage")
    sheet.image = bpy.data.images.load(os.path.join(folder, "greens_a.png"))
    maps.image = bpy.data.images.load(os.path.join(folder, "greens_m.png"))
    maps.image.colorspace_settings.name = "Non-Color"
    maps.image.alpha_mode = "CHANNEL_PACKED"
    col, sep, mix = nt.nodes.new("ShaderNodeVertexColor"), nt.nodes.new("ShaderNodeSeparateColor"), nt.nodes.new("ShaderNodeMix")
    col.layer_name = "Color"
    mix.data_type = "RGBA"
    nt.links.new(col.outputs[0], sep.inputs[0])
    nt.links.new(sep.outputs[1], mix.inputs["Factor"])
    nt.links.new(sheet.outputs[0], mix.inputs[6])
    mix.inputs[7].default_value = (0.11, 0.065, 0.03, 1)
    seen = nt.nodes.new("ShaderNodeVectorMath")
    seen.operation = "SCALE"
    nt.links.new(mix.outputs[2], seen.inputs[0])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(sep.outputs[0], mul.inputs[0])
    nt.links.new(maps.outputs[1], mul.inputs[1])
    nt.links.new(mul.outputs[0], seen.inputs["Scale"])
    skin = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(seen.outputs[0], skin.inputs["Base Color"])
    skin.inputs["Roughness"].default_value = 0.6
    cut, clear = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent")
    step = nt.nodes.new("ShaderNodeMath")
    step.operation = "GREATER_THAN"
    step.inputs[1].default_value = 0.5
    nt.links.new(sheet.outputs[1], step.inputs[0])
    nt.links.new(step.outputs[0], cut.inputs[0])
    nt.links.new(clear.outputs[0], cut.inputs[1])
    nt.links.new(skin.outputs[0], cut.inputs[2])
    nt.links.new(cut.outputs[0], out.inputs[0])
    return mat


def look(folder, made):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = int(ARGS.get("samples", 40))
    sc.cycles.use_denoising = True
    sc.cycles.transparent_max_bounces = 24
    sc.render.resolution_x, sc.render.resolution_y = 900, 640
    sc.view_settings.view_transform = "AgX"
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.6, 0.62, 1)
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.10
    floor = bpy.data.meshes.new("floor")
    floor.from_pydata([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [], [(0, 1, 2, 3)])
    stone = bpy.data.materials.new("stone")
    stone.use_nodes = True
    stone.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.20, 0.19, 0.16, 1)
    stone.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8
    floor.materials.append(stone)
    sc.collection.objects.link(bpy.data.objects.new("floor", floor))
    lamp = bpy.data.lights.new("torch", "SPOT")
    lamp.energy, lamp.spot_size, lamp.shadow_soft_size, lamp.color = 14, 1.4, 0.012, (1, 0.95, 0.85)
    lamp_ob = bpy.data.objects.new("torch", lamp)
    sc.collection.objects.link(lamp_ob)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.angle_y = math.radians(45)
    cam.data.sensor_fit = "VERTICAL"
    cam.data.clip_start = 0.01
    sc.collection.objects.link(cam)
    sc.camera = cam
    from mathutils import Vector
    for name, ob in made.items():
        if ARGS.get("level", "0") != name[-1]:
            continue
        for other in made.values():
            other.hide_render = other is not ob
        box = np.array(ob.bound_box)
        size = np.linalg.norm(box.max(0) - box.min(0))
        mid = Vector((box.max(0) + box.min(0)) / 2)
        away = max(size * 1.05, 0.16) * float(ARGS.get("zoom", 1))
        from_ = Vector((0.15, -0.82, 0.52)).normalized()
        cam.location = mid + from_ * away
        cam.rotation_euler = (-from_).to_track_quat("-Z", "Y").to_euler()
        at = mid + Vector((-0.75, -0.45, 0.50)).normalized() * away * 1.3
        lamp_ob.location = at
        lamp_ob.rotation_euler = (mid - at).to_track_quat("-Z", "Y").to_euler()
        lamp.energy = 22 * (away * 1.3) ** 2 * 4
        sc.render.filepath = os.path.join(folder, "look_%s.png" % name)
        bpy.ops.render.render(write_still=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    only = [o for o in ARGS.get("only", "").split(",") if o]
    mat = look_material()
    made = {}
    for name, (make, kind) in PLANTS.items():
        if only and not any(name.startswith(o) for o in only):
            continue
        row = []
        for level in range(3):
            plant = make(kind, level)
            made["%s_%d" % (name, level)] = plant.object("%s_%d" % (name, level), mat)
            row.append("%d/%d" % (plant.count(), plant.n))
        print("GREEN %-11s tris/verts  %s" % (name, "   ".join(row)))
    if "look" in ARGS:
        look(ARGS["look"], made)
    if not only:
        os.makedirs(OUT, exist_ok=True)
        bare = bpy.data.materials.new("greens")
        for ob in made.values():
            ob.data.materials.clear()
            ob.data.materials.append(bare)
            ob.hide_render = False
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "greens.glb"), export_format="GLB", export_yup=True, export_apply=False, export_normals=True, export_tangents=False,
            export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_animations=False, export_image_format="NONE", export_materials="EXPORT")
        print("GREEN saved", os.path.getsize(os.path.join(OUT, "greens.glb")) // 1024, "KB")


if __name__ == "__main__":
    main()
