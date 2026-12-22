"""Build the door iron (assets/models/own/iron): hinges, knobs, locks, bolts and hooks, piece by piece.

  blender -b --factory-startup -P tools/models/iron.py -- [--cache DIR] [--maps] [--only hinge]

The relief and colour come from iron_maps.py; here the same relief is bent into
light meshes, so a bite out of an edge or a sheet of scale also breaks the
outline. What leaves this script are single pieces (one leaf of a hinge, the
barrel, a screw, a cushion of moss); src/world/iron.gd puts them together in
three states, no two alike.

Written in Godot's directions: x right, y up, z towards you, in millimetres.
Every piece has a second, light copy called <name>_far.
"""
import argparse
import math
import os
import pickle
import sys
from concurrent.futures import ThreadPoolExecutor

import bpy
import numpy as np
import OpenImageIO as oiio
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import iron_maps as m      # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--cache", default="", help="keep the worked out charts here between runs")
ap.add_argument("--maps", action="store_true", help="work the charts out again even if they are kept")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "assets", "models", "own", "iron")
SIZE = 1024
SC = bpy.context.scene


# ---------------------------------------------------------------- the sheet

def save(name, a):
    a = np.ascontiguousarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    spec = oiio.ImageSpec(a.shape[1], a.shape[0], a.shape[2], "uint8")
    if a.shape[2] == 4:
        spec.attribute("oiio:UnassociatedAlpha", 1)      # alpha is data, keep it out of the colour
    out = oiio.ImageOutput.create(os.path.join(OUT, name))
    out.open(os.path.join(OUT, name), spec)
    out.write_image(a)
    out.close()


def charts():
    """name -> chart, from the cache when the chart's recipe has not changed."""
    made = {}
    todo = []
    for name, make in m.recipes().items():
        kept = os.path.join(A.cache, name + ".pkl") if A.cache else ""
        if kept and os.path.exists(kept) and not A.maps:
            made[name] = pickle.load(open(kept, "rb"))
        else:
            todo.append((name, make, kept))

    def work(job):
        c = job[1]()
        for heavy in ("x", "y", "col", "rough", "metal", "order", "shade", "gone", "bare", "fresh_at", "green"):
            if hasattr(c, heavy):
                delattr(c, heavy)
        if job[2]:
            with open(job[2] + ".part", "wb") as f:
                pickle.dump(c, f)
            os.replace(job[2] + ".part", job[2])
        return job[0], c
    with ThreadPoolExecutor(3) as pool:
        made.update(pool.map(work, todo))
    print("charts worked out:", [t[0] for t in todo])
    return made


# ---------------------------------------------------------------- meshes

class Piece:
    def __init__(s, name):
        s.name, s.p, s.n, s.t, s.f = name, [], [], [], []

    def add(s, p, n, t, faces):
        """Points, normals, places in the sheet; faces seen from the front run anticlockwise."""
        k = sum(len(q) for q in s.p)
        s.p.append(np.asarray(p, float).reshape(-1, 3))
        s.n.append(np.broadcast_to(np.asarray(n, float), s.p[-1].shape))
        s.t.append(np.asarray(t, float).reshape(-1, 2))
        s.f += [tuple(int(i) + k for i in f) for f in faces]
        return s

    def grid(s, p, n, t, close=False):
        """Rows of points: p[row][column]."""
        p = np.asarray(p, float)
        r, c = p.shape[:2]
        q = [(i * c + j, i * c + (j + 1) % c, (i + 1) * c + (j + 1) % c, (i + 1) * c + j) for i in range(r - 1) for j in range(c if close else c - 1)]
        return s.add(p, np.asarray(n, float).reshape(-1, 3), t, q)

    def build(s):
        p = np.concatenate(s.p) * 0.001
        n = np.concatenate(s.n)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        t = np.concatenate(s.t)
        tris = []
        for f in s.f:
            for k in range(1, len(f) - 1):
                a, b, c = f[0], f[k], f[k + 1]
                if np.linalg.norm(np.cross(p[b] - p[a], p[c] - p[a])) > 1e-12:
                    tris.append((a, b, c))
        turn = lambda q: np.stack([q[:, 0], -q[:, 2], q[:, 1]], 1)       # Godot's directions to Blender's
        me = bpy.data.meshes.new(s.name)
        me.from_pydata(turn(p).tolist(), [], tris)
        uv = me.uv_layers.new(name="UV")
        ids = np.array([l.vertex_index for l in me.loops])
        uv.data.foreach_set("uv", t[ids].ravel())
        me.normals_split_custom_set(turn(n)[ids].tolist())
        ob = bpy.data.objects.new(s.name, me)
        SC.collection.objects.link(ob)
        s.tris = len(tris)
        return ob


def fill(points, border, cut=()):
    """Triangles over a cloud of points inside a closed border (indices into points); none crosses the ring `cut`."""
    edges = [(ring[i], ring[(i + 1) % len(ring)]) for ring in (border, cut) if len(ring) for i in range(len(ring))]
    v, _e, f, orig, _oe, _of = delaunay_2d_cdt([Vector(q) for q in points], edges, [], 1, 1e-5)
    assert len(v) == len(points), "points fell together"
    back = [o[0] for o in orig]
    out = []
    for a, b, c in f:
        a, b, c = back[a], back[b], back[c]
        p, q = np.subtract(points[b], points[a]), np.subtract(points[c], points[a])
        out.append((a, b, c) if p[0] * q[1] - p[1] * q[0] > 0 else (a, c, b))
    return out


def scattered(n, inside, box, weight, seed, apart):
    """Points where there is something to show, none too near another."""
    rng = np.random.default_rng(seed)
    got = []
    for _ in range(n * 60):
        q = np.array([rng.uniform(box[0], box[1]), rng.uniform(box[2], box[3])])
        if inside(q) and weight(q) > rng.random() and all(np.hypot(*(q - g)) > apart for g in got):
            got.append(q)
            if len(got) == n:
                break
    return got


def leaf_border(c, every):
    """The eaten outline of a hinge leaf, anticlockwise from the lower inner corner."""
    u0, u1, h = m.INNER, m.OUTER, m.TALL
    side = []
    for a, b, n in (((u0, 0), (u1 - 1, 0), (0, 1)), ((u1, 1), (u1, h - 1), (-1, 0)), ((u1 - 1, h), (u0, h), (0, -1))):
        a, b = np.array(a, float), np.array(b, float)
        count = max(1, int(round(np.linalg.norm(b - a) / every)))
        for i in range(count + 1):
            side.append((a + (b - a) * i / count, np.array(n, float)))
    pts, out = [], []
    rng = np.random.default_rng(len(side))
    for k, (q, n) in enumerate(side):
        inner = q[0] <= u0 + 1e-6
        if not inner and 0 < k < len(side) - 1:
            along = np.array([n[1], -n[0]])
            q = q + along * rng.uniform(-0.3, 0.3) * every
            if q[0] > u1 - 1 and (q[1] < 1 or q[1] > h - 1):
                q = side[k][0]
        lo, hi = -0.5, 6.0
        for _ in range(24):
            mid = (lo + hi) / 2
            w = q + n * mid
            lo, hi = (mid, hi) if m.inside(w[0], w[1], c.edge) < 0 else (lo, mid)
        pts.append(q + n * hi)
        out.append(-n)
    return np.array(pts), np.array(out)


def leaf_mesh(name, c, near):
    pc = Piece(name)
    border, out = leaf_border(c, 7.0 if near else 60.0)
    if near:
        free = lambda q: q[0] > m.INNER + 1.5 and m.inside(q[0], q[1], c.edge) > 1.6
        relief = lambda q: 0.12 + 0.88 * min(1.0, float(np.ptp(c.height(q[0] + np.array([-1.2, 0, 1.2, 0]), q[1] + np.array([0, -1.2, 0, 1.2])))) / 0.55)
        mid = scattered(56, free, (m.INNER, m.OUTER, 0, m.TALL), relief, 5, 2.6)
        pts = np.concatenate([border, np.array(mid)])
    else:
        pts = border
    z = np.array([float(c.height(u, v)) for u, v in pts])
    k = len(border)
    z[:k] = np.minimum(z[:k], -0.25)
    faces = fill([tuple(q) for q in pts], list(range(k)))
    pc.add(np.c_[pts, z], (0, 0, 1), np.stack(c.uv(pts[:, 0], pts[:, 1], SIZE), 1), faces)
    # The side of the iron: 2.6 mm of rust, drawn on the skirt of the chart.
    far = border + out * 2.1
    n = np.c_[out, np.zeros(k)]
    p = np.stack([np.c_[border, np.full(k, -m.THICK)], np.c_[border, z[:k]]])
    t = np.stack([np.stack(c.uv(far[:, 0], far[:, 1], SIZE), 1), np.stack(c.uv(border[:, 0], border[:, 1], SIZE), 1)])
    pc.grid(p, np.stack([n, n + (0, 0, 0.35)]), t)
    return pc.build()


def barrel_mesh(name, c, near):
    pc = Piece(name)
    sides = 10 if near else 5
    span = math.radians(300 if near else 220)
    ang = np.linspace(-span / 2, span / 2, sides + 1)
    rng = np.random.default_rng(3)
    rows = [(0.0, 0.0, 0)]
    if near:
        for k, v in enumerate(m.CUTS[1:-1]):
            rows += [(v - 0.95, 0.0, k), (v, -0.95, k), (v + 0.95, 0.0, k + 1)]
    rows.append((m.TALL, 0.0, 4))
    wide = rng.uniform(-0.16, 0.16, 5)                   # five knuckles, never quite the same size, never quite in line
    push = rng.uniform(-0.13, 0.13, (5, 2))
    P, N, T = [], [], []
    for v, dent, k in rows:
        lump = np.array([float(c.height(a * m.PIN, v)) for a in ang]) if near and dent == 0.0 else np.zeros(sides + 1)
        r = m.PIN + dent + (wide[k] + np.clip(lump, -0.3, 0.6) if near else 0.0)
        d = push[k] if near else (0, 0)
        P.append(np.stack([np.sin(ang) * r + d[0], np.full(sides + 1, v), np.cos(ang) * r + d[1]], 1))
        N.append(np.stack([np.sin(ang), np.zeros(sides + 1), np.cos(ang)], 1))
        T.append(np.stack(c.uv(ang * m.PIN, np.full(sides + 1, np.clip(v, 0.1, m.TALL - 0.1)), SIZE), 1))
    pc.grid(np.array(P), np.array(N), np.array(T))
    return pc.build()


def knuckles_mesh(name, c, near):
    """What stays on the frame when a door is carried off: the first, third and fifth knuckle, and their open ends."""
    pc = Piece(name)
    sides = 10 if near else 5
    a = np.linspace(-np.pi, np.pi, sides + 1)
    for k in (0, 2, 4):
        lo, hi = m.CUTS[k] + 0.4, m.CUTS[k + 1] - 0.4
        P, N, T = [], [], []
        for v, dent in ((lo, 0.5), (lo + 1.0, 0.0), (hi - 1.0, 0.0), (hi, 0.5)) if near else ((lo, 0.0), (hi, 0.0)):
            r = m.PIN - dent
            P.append(np.stack([np.sin(a) * r, np.full(sides + 1, v), np.cos(a) * r], 1))
            N.append(np.stack([np.sin(a), np.zeros(sides + 1), np.cos(a)], 1))
            T.append(np.stack(c.uv(a * m.PIN * 0.99, np.full(sides + 1, np.clip(v, 1.5, m.TALL - 1.5)), SIZE), 1))
        pc.grid(np.array(P), np.array(N), np.array(T))
        if near:          # an end: a ring of iron round a black hole
            for v, s in ((lo, -1), (hi, 1)):
                rim = np.stack([np.sin(a) * 6.6, np.full(sides + 1, v), np.cos(a) * 6.6], 1)
                hole = np.stack([np.sin(a) * 3.2, np.full(sides + 1, v - s * 0.8), np.cos(a) * 3.2], 1)
                t = np.stack(c.uv(a * 6.0, np.full(sides + 1, 21.2 + (0.9 if v > 50 else -0.9)), SIZE), 1)
                dark = np.stack(c.uv(a * 6.0, np.full(sides + 1, 21.2), SIZE), 1)
                rows = [rim, hole] if s > 0 else [hole, rim]
                pc.grid(np.array(rows), np.tile([0, s, 0], (2 * (sides + 1), 1)), np.array([t, dark] if s > 0 else [dark, t]))
                q = np.append(hole[:-1], [[0, v - s * 1.6, 0]], 0)
                f = [(i, (i + 1) % sides, sides) for i in range(sides)]
                pc.add(q, (0, s, 0), np.repeat(dark[:1], sides + 1, 0), f if s > 0 else [x[::-1] for x in f])
    return pc.build()


def turned(pc, c, profile, sides, up=True, wobble=0.0, seed=0, axis_y=0.0):
    """A round thing standing on its axis (y): profile = [radius, height, steepness of the normal], mapped from above."""
    ang = np.arange(sides + 1) * 2 * np.pi / sides
    s = 1.0 if up else -1.0
    rng = np.random.default_rng(seed)
    dent = 1 + wobble * np.append(rng.uniform(-1, 1, sides), 0)
    dent[-1] = dent[0]
    P, N, T = [], [], []
    top = max(q[1] for q in profile)
    for r, h, slope in profile:
        P.append(np.stack([np.sin(ang) * r * dent, np.full(sides + 1, axis_y + s * h), np.cos(ang) * r * dent], 1))
        N.append(np.stack([np.sin(ang) * math.cos(slope), np.full(sides + 1, s * math.sin(slope)), np.cos(ang) * math.cos(slope)], 1))
        far = min(r + (top - h) * 0.35, c.w / 2 - 0.2)
        T.append(np.stack(c.uv(np.sin(ang) * far, np.cos(ang) * far, SIZE), 1))
    if up:
        pc.grid(np.array(P), np.array(N), np.array(T))
    else:
        pc.grid(np.array(P)[::-1], np.array(N)[::-1], np.array(T)[::-1])
    return pc


def tip_mesh(name, c, near, up):
    """The ball at one end of the pin."""
    pc = Piece(name)
    if near:
        prof = [(6.6, 0.0, -0.4), (8.0, 0.7, 0.0), (8.0, 2.0, 0.25), (6.3, 4.6, 0.85), (3.4, 6.0, 1.25), (0.0, 6.5, 1.57)]
        turned(pc, c, prof, 9, up, 0.03, 5 + up, m.TALL if up else 0.0)
    else:
        turned(pc, c, [(7.6, 0.0, 0.0), (6.0, 4.4, 0.8), (0.0, 6.2, 1.57)], 5, up, 0, 0, m.TALL if up else 0.0)
    return pc.build()


def pin_mesh(name, c):
    """The bare pin, seen where it has worked its way up out of the barrel."""
    pc = Piece(name)
    ang = np.linspace(0, 2 * np.pi, 9)
    P = np.array([np.stack([np.sin(ang) * 3.1, np.full(9, v), np.cos(ang) * 3.1], 1) for v in (m.TALL - 2, m.TALL + 10)])
    N = np.array([np.stack([np.sin(ang), 0 * ang, np.cos(ang)], 1)] * 2)
    T = np.array([np.stack(c.uv((ang - np.pi) * 3.1, np.full(9, v), SIZE), 1) for v in (24.0, 36.0)])
    pc.grid(P, N, T)
    return pc.build()


def screw_mesh(name, c, near):
    """A slotted head lying in the plane z = 0, slot along x, its shank behind it."""
    pc = Piece(name)
    R = m.SCREW
    uv = lambda q: np.stack(c.uv(q[:, 0], q[:, 1], SIZE), 1)
    if not near:
        q = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * R * 0.76
        pc.add(np.c_[q, np.full(4, 0.55)], (0, 0, 1), uv(q), [(0, 1, 2, 3)])
        return pc.build()
    w = 0.72
    x = math.sqrt(R * R - w * w)
    a0 = math.atan2(w, x)
    for s in (1, -1):
        arc = np.linspace(a0, math.pi - a0, 6)
        rim = np.c_[np.cos(arc), np.sin(arc)] * R * (s if s > 0 else -1)
        lip = np.array([[-x * 0.5, w], [0, w], [x * 0.5, w]]) * s
        mid = np.array([[0, w + (R - w) * 0.45]]) * s
        q = np.concatenate([rim, lip, mid])
        z = np.array([float(c.height(u, v * 1.18 if abs(v) < 1 else v)) for u, v in q])
        z[:6] = np.minimum(z[:6], 0.05)
        ring = list(range(9))
        pc.add(np.c_[q, z], (0, 0, 1), uv(q), [(9, ring[i], ring[(i + 1) % 9]) for i in range(9)])
        # Down into the slot.
        edge = np.array([rim[5], lip[0], lip[1], lip[2], rim[0]])
        top = np.array([z[5], z[6], z[7], z[8], z[0]])
        P = np.stack([np.c_[edge[[0, 2, 4]], np.full(3, -1.1)], np.c_[edge[[0, 2, 4]], top[[0, 2, 4]]]])
        T = np.stack([uv(edge[[0, 2, 4]] * [1, 0.2]), uv(edge[[0, 2, 4]] * [1, 0.7])])
        if s > 0:
            P, T = P[:, ::-1], T[:, ::-1]
        pc.grid(P[:, ::-1], np.tile([0, -s, 0.6], (6, 1)), T[:, ::-1])
        # The rim, down into the countersink; longer than it needs to be, for the ones that have backed out.
        P = np.stack([np.c_[rim * 0.72, np.full(6, -4.5)], np.c_[rim, z[:6]]])
        N = np.stack([np.c_[rim / R, np.full(6, -0.2)], np.c_[rim / R, np.full(6, 0.4)]])
        T = np.stack([uv(rim * 1.14), uv(rim * 1.0)])
        pc.grid(P, N, T)
    q = np.array([[-x, -w], [x, -w], [x, w], [-x, w]])
    pc.add(np.c_[q, np.full(4, -1.0)], (0, 0, 1), uv(q * [1, 0.3]), [(0, 1, 2, 3)])
    return pc.build()


def disc_mesh(name, c, z, sides=8):
    """A flat round patch: the hole a screw has left."""
    pc = Piece(name)
    a = np.arange(sides) * 2 * np.pi / sides
    q = np.c_[np.cos(a), np.sin(a)] * (m.SCREW + 0.5)
    pc.add(np.c_[q, np.full(sides, z)], (0, 0, 1), np.stack(c.uv(q[:, 0], q[:, 1], SIZE), 1), [tuple(range(sides))])
    return pc.build()


def moss_mesh(name, c, box, thick, seed, tufts=16, points=20):
    """A cushion in the corner between leaf and barrel: x runs out from the pin, box = (x0, x1, y0, y1)."""
    pc = Piece(name)
    x0, x1, y0, y1 = box
    rng = np.random.default_rng(seed)
    long_ = y1 - y0
    span = lambda v: (x1 - x0) * np.clip(np.sin(np.pi * np.clip((v - y0) / long_, 0, 1)) ** 0.4 * (0.66 + 0.55 * m.noise(np.float32(v), np.float32(3.0), 9.0, seed) + 0.40 * m.noise(np.float32(v), np.float32(9.0), 3.4, seed + 4)), 0.05, 1.25)

    def tall(u, v):
        e = np.clip((u - x0) / np.maximum(span(v), 0.3), 0, 1)
        lump = 0.72 + 0.5 * m.noise(np.float32(u), np.float32(v), 4.2, seed + 1) + 0.22 * m.noise(np.float32(u), np.float32(v), 1.9, seed + 2)
        return thick * np.sqrt(np.clip(1 - e ** 1.7, 0, 1)) * np.clip((span(v) / (x1 - x0)) ** 0.5, 0.2, 1) * lump - 0.25
    vs = np.linspace(y0, y1, 13)
    border = [(x0, v) for v in vs[::-1]] + [(x0 + float(span(v)), v) for v in vs[1:-1] + rng.uniform(-0.8, 0.8, 11)]
    border = [np.array(q) for q in border]
    free = lambda q: x0 + 0.8 < q[0] < x0 + float(span(q[1])) - 0.8
    mid = scattered(points, free, (x0, x1 * 1.2, y0, y1), lambda q: 1.0, seed, 1.7)
    q = np.array(border + mid)
    z = np.array([float(tall(u, v)) for u, v in q])
    z[len(vs):len(border)] = -0.2
    e = 0.5
    n = np.array([(-(float(tall(u + e, v)) - float(tall(u - e, v))) / (2 * e) * 0.8, -(float(tall(u, v + e)) - float(tall(u, v - e))) / (2 * e) * 0.8, 1.0) for u, v in q])
    off = np.array([rng.uniform(1, 33 - (x1 - x0) * 1.3 - 1), rng.uniform(1, max(1.1, 33 - long_))]) - (x0, y0)
    pc.add(np.c_[q, z], n, np.stack(c.uv(np.clip(q[:, 0] + off[0], 0.5, 33.5), np.clip(q[:, 1] + off[1], 0.5, 33.5), SIZE), 1), fill([tuple(w) for w in q], list(range(len(border)))))
    # Fuzz: single shoots, mostly round the rim, so the outline is never a line.
    for i in range(tufts):
        if i % 5 < 3:
            w = np.array(border[len(vs) + rng.integers(0, 11)]) + rng.uniform(-1.8, 1.8, 2) * (0.7, 1.4)
        else:
            v = rng.uniform(y0 + 1, y1 - 1)
            w = np.array([x0 + rng.uniform(0, 1) * float(span(v)), v])
        g = max(float(tall(w[0], w[1])), -0.1)
        a = rng.uniform(0, 2 * np.pi)
        lean = np.array([math.cos(a), math.sin(a)]) * rng.uniform(0.3, 1.1)
        size = rng.uniform(0.8, 1.7)
        side = np.array([-math.sin(a), math.cos(a), 0]) * rng.uniform(0.28, 0.5)
        foot = np.array([w[0], w[1], g - 0.2])
        tip = foot + np.array([lean[0], lean[1], 1.0]) * size * 0.8
        s = rng.uniform(4, 30, 2)
        t = np.stack(c.uv(s[0] + np.array([-0.3, 0.3, 0.0]), s[1] + np.array([0, 0, 0.5]), SIZE), 1)
        pc.add([foot - side, foot + side, tip], np.array([lean[0], lean[1], 1.2]), t, [(0, 1, 2)])
        pc.add([foot + side, foot - side, tip], np.array([lean[0], lean[1], 1.2]), t, [(0, 1, 2)])
    return pc.build()


def hinge(c):
    for kind in ("r", "s"):
        for side in ("a", "b"):
            for far in ("", "_far"):
                leaf_mesh("leaf_%s_%s%s" % (side, kind, far), c["leaf_%s_%s" % (side, kind)], not far)
        for far in ("", "_far"):
            barrel_mesh("barrel_%s%s" % (kind, far), c["barrel_" + kind], not far)
            knuckles_mesh("knuckles_%s%s" % (kind, far), c["barrel_" + kind], not far)
    for far in ("", "_far"):
        tip_mesh("tip_top" + far, c["tip"], not far, True)
        tip_mesh("tip_foot" + far, c["tip"], not far, False)
        for n in range(6):
            if n == 0 or not far:
                screw_mesh("screw_%d%s" % (n, far), c["screw_%d" % n], not far)
    disc_mesh("hole", c["hole"], 0.12)
    pin_mesh("pin", c["barrel_r"])
    # Three cushions; the longest is for the foot of the barrel.
    moss_mesh("moss_0", c["moss"], (5.6, 17.5, 72, 107), 3.0, 21)
    moss_mesh("moss_1", c["moss"], (5.6, 17.0, 3, 40), 3.3, 22)
    moss_mesh("moss_2", c["moss"], (5.6, 11.5, 48, 70), 2.6, 23, 12, 10)


# ---------------------------------------------------------------- the other pieces

def rows_border(name, every):
    """A plate's eaten outline, anticlockwise. Every one of them is one stretch of iron at any height."""
    w, h = m.PLATES[name][:2]

    def reach(at, step):
        lo, hi = 0.0, max(w, h)
        for _ in range(26):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if m.plate_sdf(name, *(np.array(at) + np.array(step) * mid)) > 0 else (lo, mid)
        return lo
    low, high = -reach((0, 0), (0, -1)), reach((0, 0), (0, 1))
    n = max(1, int(round((high - low - 3.2) / every)))
    rng = np.random.default_rng(len(name))
    vs = np.linspace(low + 1.6, high - 1.6, n + 1)
    vs[1:-1] += rng.uniform(-0.3, 0.3, n - 1) * every
    vs = np.concatenate([[low + 0.12], vs, [high - 0.12]])
    right = np.array([(reach((0, v), (1, 0)), v) for v in vs])
    left = np.array([(-reach((0, v), (-1, 0)), v) for v in vs])
    pts = np.concatenate([right, left[::-1]])
    nxt, prv = np.roll(pts, -1, 0), np.roll(pts, 1, 0)
    d = nxt - prv
    out = np.stack([d[:, 1], -d[:, 0]], 1)
    return pts, out / np.linalg.norm(out, axis=1, keepdims=True)


def plate_mesh(name, c, near, points, side=None, hole=None):
    """A plate with its face in z = 0. `side`: another chart for a deep edge. `hole`: middle, width, height."""
    pc = Piece(name + ("" if near else "_far"))
    thick = m.PLATES[name][2]
    border, out = rows_border(name, 7.5 if near else 200.0)
    k = len(border)
    w, h = m.PLATES[name][:2]
    pts = [tuple(q) for q in border]
    if hole and near:
        a, b, hw, hh = hole
        cut = [(a - hw / 2, b - hh / 2), (a + hw / 2, b - hh / 2), (a + hw / 2, b + hh / 2), (a - hw / 2, b + hh / 2)]
        within = lambda q, e=0.0: abs(q[0] - a) < hw / 2 + e and abs(q[1] - b) < hh / 2 + e
        pts += cut
    else:
        cut, within = [], lambda q, e=0.0: False
    if near and points:
        relief = lambda q: 0.10 + 0.90 * min(1.0, float(np.ptp(c.height(q[0] + np.array([-1.4, 0, 1.4, 0]), q[1] + np.array([0, -1.4, 0, 1.4])))) / 0.6)
        pts += [tuple(q) for q in scattered(points, lambda q: m.plate_sdf(name, q[0], q[1]) > 1.8 and not within(q, 1.5), (-w / 2, w / 2, -h / 2, h / 2), relief, 9, 3.0)]
    q = np.array(pts)
    z = np.array([float(c.height(u, v)) for u, v in q])
    z[:k] = np.minimum(z[:k], -0.25)
    z[k:k + len(cut)] = 0.0
    faces = fill(pts, list(range(k)), list(range(k, k + len(cut))))
    if cut:
        faces = [f for f in faces if not within(np.mean([pts[i] for i in f], 0), -0.01)]
    pc.add(np.c_[q, z], (0, 0, 1), np.stack(c.uv(q[:, 0], q[:, 1], SIZE), 1), faces)
    if cut:
        r = np.array(cut + cut[:1])
        P = np.stack([np.c_[r, np.zeros(5)], np.c_[r, np.full(5, -thick + 0.15)]])
        inward = np.array([(0, 1), (-1, 0), (0, -1), (1, 0)])
        t = np.stack(c.uv(r[:, 0], r[:, 1], SIZE), 1)
        for i in range(4):
            pc.grid(P[:, i:i + 2], np.tile([*inward[i], 0.3], (4, 1)), np.stack([t[i:i + 2]] * 2))
        pc.add(np.c_[np.array(cut), np.full(4, -thick + 0.2)], (0, 0, 1), np.stack(c.uv(np.array(cut)[:, 0], np.array(cut)[:, 1], SIZE), 1), [(0, 1, 2, 3)])
    loop = np.r_[np.arange(k), 0]
    n = np.c_[out, np.zeros(k)][loop]
    P = np.stack([np.c_[border, np.full(k, -thick)][loop], np.c_[border, z[:k]][loop]])
    if side is None:
        far = border + out * 2.1
        t = np.stack([np.stack(c.uv(far[:, 0], far[:, 1], SIZE), 1)[loop], np.stack(c.uv(border[:, 0], border[:, 1], SIZE), 1)[loop]])
        pc.grid(P, np.stack([n, n + (0, 0, 0.35)]), t)
    else:
        for i in range(k):
            two = [i, (i + 1) % k]
            a, b = border[two[0]], border[two[1]]
            flat = 0 if abs(b[0] - a[0]) > abs(b[1] - a[1]) else 1
            u = border[two][:, flat]
            face = (out[two[0]] + out[two[1]]) * 0.5
            t = np.stack([np.stack(side.uv(u, np.full(2, 0.2), SIZE), 1), np.stack(side.uv(u, np.full(2, 19.8), SIZE), 1)])
            pc.grid(P[:, i:i + 2], np.tile([*face, 0.0], (4, 1)), t)
    return pc.build()


def knob_mesh(name, front, side, near):
    """Neck and ball on the Z axis, the foot in z = 0."""
    pc = Piece(name)
    prof = m.KNOB if near else \
        [(10.0, 0.0), (8.5, 14.0), (25.5, 27.0), (26.5, 40.0), (0.0, 54.0)]
    q = np.array(prof)
    d = np.gradient(q, axis=0)
    steep = np.arctan2(-d[:, 0], d[:, 1])              # 0 faces sideways, a quarter turn faces out
    steep[-1] = math.pi / 2
    run = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    turn = next(i for i, p in enumerate(prof) if p[1] > 40.5) if near else 3
    sides = 20 if near else 6
    a = np.linspace(-np.pi, np.pi, sides + 1)

    def rows(ids, uv):
        P = np.array([np.stack([np.sin(a) * q[i, 0], np.cos(a) * q[i, 0], np.full(sides + 1, q[i, 1])], 1) for i in ids])
        N = np.array([np.stack([np.sin(a) * math.cos(steep[i]), np.cos(a) * math.cos(steep[i]), np.full(sides + 1, math.sin(steep[i]))], 1) for i in ids])
        pc.grid(P[:, ::-1], N[:, ::-1], np.array([uv(i) for i in ids])[:, ::-1])
    rows(range(0, turn + 1), lambda i: np.stack(side.uv(a / np.pi * 74.5, np.full(sides + 1, min(run[i], 61.5)), SIZE), 1))
    rows(range(turn, len(prof)), lambda i: np.stack(front.uv(np.sin(a) * q[i, 0], np.cos(a) * q[i, 0], SIZE), 1))
    return pc.build()


def tube(pc, c, path, radius, sides, flat=1.0, u_span=None, v0=2.0, ball=0.0):
    """A bar swept along a path; the chart runs round it (u) and along it (v). ball: radius of a ball at its end."""
    path = np.array(path, float)
    d = np.gradient(path, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    x = np.array([1.0, 0, 0]) if abs(d[0][0]) < 0.9 else np.array([0, 0, 1.0])
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    a = np.linspace(-np.pi, np.pi, sides + 1)
    P, N, T = [], [], []

    def ring(at, side, up, r, v, lean=0.0, ahead=None):
        n = np.outer(np.sin(a), side) + np.outer(np.cos(a), up) / flat
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        P.append(at + np.outer(np.sin(a), side) * r + np.outer(np.cos(a), up) * r * flat)
        N.append(n * math.cos(lean) + (ahead if ahead is not None else d[0]) * math.sin(lean))
        T.append(np.stack(c.uv(a / np.pi * (c.w / 2 - 0.3), np.full(sides + 1, min(v, c.h - 0.4)), SIZE), 1))
    for i in range(len(path)):
        side = x - d[i] * np.dot(x, d[i])
        side /= np.linalg.norm(side)
        up = np.cross(side, d[i])
        ring(path[i], side, up, radius[i], v0 + run[i])
    if ball:
        for lean, k in ((-0.5, 0.45), (0.0, 1.0), (0.6, 1.6), (1.15, 1.93), (1.57, 2.0)):
            ring(path[-1] + d[-1] * ball * k, side, up, ball * max(math.cos(lean), 0.0), v0 + run[-1] + ball * k, lean, d[-1])
    else:
        ring(path[-1], side, up, radius[-1] * 0.98, v0 + run[-1] + 0.5, 1.2, d[-1])
        ring(path[-1], side, up, 0.0, v0 + run[-1] + radius[-1], 1.57, d[-1])
    pc.grid(np.array(P), np.array(N), np.array(T))
    return pc


def bezier(p, n):
    t = np.linspace(0, 1, n)[:, None]
    p = np.array(p, float)
    return (1 - t) ** 3 * p[0] + 3 * t * (1 - t) ** 2 * p[1] + 3 * t * t * (1 - t) * p[2] + t ** 3 * p[3]


def strap(pc, c, v, wide, near):
    """The loop a bolt slides through: up from the plate, over the bar and down. Bar along y at z = 5.4, x = 0."""
    n = 8 if near else 3
    a = np.linspace(-np.pi / 2, np.pi / 2, n - 1)
    arc = np.stack([np.sin(a) * 6.3, np.cos(a) * 6.3 + 5.4], 1)
    foot = [(-9.5, 0.4), (-6.6, 1.2)] if near else [(-9.5, 0.4)]
    arc = np.concatenate([foot, arc[1:-1], [(-x, z) for x, z in foot[::-1]]])
    d = np.gradient(arc, axis=0)
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(arc, axis=0), axis=1))]
    k = len(arc)
    uv = lambda e: np.stack(c.uv(run * 0.8 - 13.0, np.full(k, 60.0 + v * 0.2 + e), SIZE), 1)
    up = lambda y, r=0.0: np.stack([arc[:, 0] - nrm[:, 0] * r, np.full(k, y), arc[:, 1] - nrm[:, 1] * r], 1)
    N = np.stack([nrm[:, 0], np.zeros(k), nrm[:, 1]], 1)
    pc.grid(np.stack([up(v - wide / 2), up(v + wide / 2)]), np.stack([N, N]), np.stack([uv(0), uv(wide)]))
    if near:
        pc.grid(np.stack([up(v + wide / 2), up(v + wide / 2, 1.5)]), np.tile([0, 1.0, 0.2], (2 * k, 1)), np.stack([uv(wide), uv(wide + 1.5)]))
        pc.grid(np.stack([up(v - wide / 2, 1.5), up(v - wide / 2)]), np.tile([0, -1.0, 0.2], (2 * k, 1)), np.stack([uv(-1.5), uv(0)]))
    return pc


def block(pc, c, a, b, u, v):
    """A plain bar of iron from corner a to corner b, coloured from round (u, v) in the chart."""
    a, b = np.array(a, float), np.array(b, float)
    for axis in range(3):
        i, j = (axis + 1) % 3, (axis + 2) % 3
        for s in (0, 1):
            q = np.array([a, a, a, a])
            q[:, axis] = b[axis] if s else a[axis]
            q[[1, 2], i], q[[2, 3], j] = b[i], b[j]
            n = np.zeros(3)
            n[axis] = 1 if s else -1
            t = np.stack(c.uv(u + (q[:, i] - a[i]) * 0.9, v + (q[:, j] - a[j]) * 0.9, SIZE), 1)
            pc.add(q, n, t, [(0, 1, 2, 3) if s else (3, 2, 1, 0)])
    return pc


def others(c):
    for near in (True, False):
        far = "" if near else "_far"
        plate_mesh("keyplate", c["keyplate"], near, 60)
        plate_mesh("lock", c["lock"], near, 120, side=c["lock_side"])
        plate_mesh("strike", c["strike"], near, 46, hole=m.STRIKE_HOLE)
        plate_mesh("bolt", c["bolt"], near, 40)
        plate_mesh("keeper", c["keeper"], near, 10)
        plate_mesh("hook", c["hook"], near, 36)
        knob_mesh("knob" + far, c["knob_front"], c["knob_side"], near)
        # The tongue of the lock: runs out along +x from the case's edge.
        block(Piece("tongue" + far), c["rod"], (0, -9, -6.5), (17, 9, 6.5), -12, 30).build()
        # The bar of the bolt, along y about the origin, with its handle.
        pc = tube(Piece("bar" + far), c["rod"], [(0, -50, 0), (0, -17, 0), (0, 17, 0), (0, 50, 0)] if near else [(0, -50, 0), (0, 50, 0)], [4.6] * (4 if near else 2), 10 if near else 4)
        if near:
            tube(pc, c["rod"], [(0, -20, 3), (0, -20, 9)], [3.0, 2.6], 8, ball=5.0, v0=50)
        pc.build()
        strap(Piece("strap" + far), c["rod"], 0.0, 9.0, near).build()
        pc = Piece("arms" + far)
        n, sides = (8, 8) if near else (4, 4)
        for path, r0, r1, ball in (([(0, 14, -1), (0, 2, 24), (0, 6, 54), (0, 40, 56)], 6.6, 4.0, 5.8), ([(0, -14, -1), (0, -27, 16), (0, -30, 38), (0, -8, 37)], 5.6, 3.5, 4.8)):
            tube(pc, c["arm"], bezier(path, n), np.linspace(r0, r1, n), sides, 1.15, ball=ball if near else 0.0)
        pc.build()


bpy.ops.wm.read_factory_settings(use_empty=True)
SC = bpy.context.scene
os.makedirs(OUT, exist_ok=True)
if A.cache:
    os.makedirs(A.cache, exist_ok=True)
C = charts()
used = m.pack(list(C.values()), SIZE)
print("sheet: %d of %d rows used" % (used, SIZE))
alb, nrm, orm = m.paint_sheet(list(C.values()), SIZE)
save("iron_albedo.png", np.concatenate([m.srgb(alb[..., :3]), alb[..., 3:]], -1))
save("iron_normal.png", nrm * 0.5 + 0.5)
save("iron_orm.png", orm)
hinge(C)
others(C)
for ob in SC.objects:
    print("  %-16s %4d tris" % (ob.name, len(ob.data.polygons)))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "iron.glb"), export_format="GLB", export_materials="NONE", export_yup=True, export_apply=False)
print("iron done")
