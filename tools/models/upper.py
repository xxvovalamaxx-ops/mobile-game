"""The upper hall where the roof came down and went on through the floor, and the stairs up to it.

  blender -b --factory-startup -P tools/models/upper.py -- [--part floor,lid,nook,tiles,stairs,balcony,radiator,rubble]

Writes assets/models/own/upper/<part>.glb, placed by src/world/dress_upper.gd.

How it was built, and how it came down. A concrete roof slab, 0.20 thick, on it a coat of
tar and gravel. Fifty years of leaves turned to soil up there and roots found the cracks. Water
got to the steel, the steel swelled and split the slab in sheets, lowest first, so the break is
wide underneath and narrow on top, in ledges. It fell flat on the boards of the hall, broke
into slabs, and the floor under it let go: that lower tear is corridor_ceiling.py's. This
script has what lies on top of it: the boards, nailed to sleepers on the slab, snapped off
round the hole.

Lengths are metres, axes are Godot's (Y up).
"""
import argparse
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import upper_kit as K
from upper_kit import (CONCRETE, NEAR, PLASTER, ROOT, RUST, SKIN, Face, Pile, basis, box, cells, contours, edt, ellipse, export, fbm, hair_roots, hull, jag, make,
                       pebble, perlin, rebar, rot, samp, sheet, smooth, split, thin, tube, unit)

ap = argparse.ArgumentParser()
ap.add_argument("--part", default="floor,lid,nook,tiles,stairs,balcony,radiator,rubble")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets", "models", "own", "upper")
os.makedirs(OUT, exist_ok=True)

UP, TOP = 3.2, 6.2
# The slab's torn top edge, as corridor_ceiling.py leaves it: middle, half length, half width.
HOLE, HALF, POWER = (7.85, 6.3), (0.62, 0.47), 3.2
# The opening in the roof, at its narrowest (the top of the slab).
SKY, SKY_HALF = (8.22, 6.30), (1.62, 1.28)
JOIST = 0.45                    # sleepers under the boards, one every so far along x
WIDE = 0.125                    # a floorboard


def cut(name, slot, pile, wide=3.4, axis=0):
    """One material shared out into stretches of the room, so what is behind you is not drawn
    and what is far off can be simpler."""
    v, n, c, u, t = np.vstack(pile.v), np.vstack(pile.n), np.vstack(pile.c), np.vstack(pile.u), np.vstack(pile.t)
    at = np.floor(v[t].mean(1)[:, axis] / wide).astype(int)
    out = []
    for k in np.unique(at):
        ids, back = np.unique(t[at == k], return_inverse=True)
        p = Pile()
        p.add(v[ids], n[ids], back.reshape(-1, 3), c[ids], u[ids])
        out.append(make("%s_%d" % (name, k), [(slot, p)]))
    return out


def out_of(x, z, c, half, p=POWER):
    """Roughly how far outside a rounded rectangle a point lies (metres; less than 0 inside)."""
    a, b = np.abs(np.asarray(x) - c[0]), np.abs(np.asarray(z) - c[1])
    r = ((a / half[0]) ** p + (b / half[1]) ** p) ** (1 / p)
    return (r - 1) * (half[0] * half[1]) ** 0.5


# ---------------------------------------------------------------- wood
# For upper_wood.gdshader. UV: metres along the grain, metres across from the middle of the piece.
# Vertex colour: r a number of its own (which plank of the scan, how grey), g freshly torn wood,
# b how open to the light, a what it is: 0 bare boards, 0.33 painted, 0.66 the handrail.

BOARD, PAINTED, RAIL = 0.0, 0.33, 0.66


def splinters(pile, at, along, up, w, h, own, rng, kind=BOARD, long=0.13, u0=0.0, n=None):
    """A piece of wood torn across: the fibres let go one by one, each at its own length.
    `at` is the middle of the end the splinters start from, `along` the way they point."""
    along, up = unit(along), unit(up)
    side = unit(np.cross(up, along))
    thickset = h >= 0.028            # a joist or a rail comes apart in slivers, a board in tongues
    n = n or max(5, int(w / (0.0055 if thickset else 0.013)))
    cut = np.sort(np.concatenate([[0, 1], (np.arange(1, n) + rng.uniform(-0.38, 0.38, n - 1)) / n])) * w - w / 2
    swing = rng.uniform(0, 6)
    deep = long * np.clip(0.42 + 0.38 * np.sin(np.arange(n) * 0.9 + swing) + rng.normal(0, 0.26, n), 0.06, 1.25)
    layers = max(1, int(h / (0.0125 if thickset else 0.022)))
    for j in range(layers):
        y0, y1 = (j / layers - 0.5) * h, ((j + 1) / layers - 0.5) * h
        for i in range(n):
            d = deep[i] * (1 if j == 0 else rng.uniform(0.35, 1.1)) * (0.30 + 1.0 * rng.random() ** 1.6 if thickset else 1)
            a, b = cut[i], cut[i + 1]
            mid = a + (b - a) * rng.uniform(0.15, 0.85)
            lift = rng.normal(0, 0.05) * d
            thick = (y1 - y0) * rng.uniform(0.10, 0.45)
            ym = y0 + (y1 - y0) * rng.uniform(0.3, 0.8)
            p = lambda s, x, y: np.array(at) + side * s + along * x + up * y
            v = [p(a, 0, y0), p(b, 0, y0), p(b, 0, y1), p(a, 0, y1),
                 p(a + (mid - a) * 0.35, d * 0.62, y0 + thick * 0.2 + lift * 0.5), p(b + (mid - b) * 0.35, d * 0.62, y0 + thick * 0.2 + lift * 0.5),
                 p(b + (mid - b) * 0.35, d * 0.62, y1 - thick * 0.5 + lift * 0.5), p(a + (mid - a) * 0.35, d * 0.62, y1 - thick * 0.5 + lift * 0.5), p(mid, d, ym + lift)]
            u = np.array([(u0 + q, s) for q, s in ((0, a), (0, b), (0, b), (0, a), (d * .62, a), (d * .62, b), (d * .62, b), (d * .62, a), (d, mid))])
            faces = [(0, 1, 5), (0, 5, 4), (3, 7, 6), (3, 6, 2), (1, 2, 6), (1, 6, 5), (0, 4, 7), (0, 7, 3), (4, 5, 8), (7, 8, 6), (5, 6, 8), (4, 8, 7)]
            v = np.array(v)
            for f in faces:
                q = v[list(f)]
                nn = np.cross(q[1] - q[0], q[2] - q[0])
                if np.linalg.norm(nn) < 1e-12:
                    continue
                if nn @ (q.mean(0) - v[:8].mean(0)) < 0:
                    q, nn, f = q[[0, 2, 1]], -nn, (f[0], f[2], f[1])
                top = f in ((3, 7, 6), (3, 6, 2), (3, 6, 7), (3, 2, 6))
                fresh = np.array([0.35 if k < 4 else 0.85 for k in f]) if top else np.full(3, 0.95)
                if thickset:
                    fresh = fresh * rng.uniform(0.35, 0.9)
                c = np.stack([np.full(3, own), fresh, np.full(3, 0.9), np.full(3, kind)], 1)
                pile.add(q, unit(nn), [(0, 1, 2)], c, u[list(f)])


def plank(pile, x0, x1, z, own, rng, y=UP, wide=WIDE, thick=0.022, cup=0.0, tilt=(0, 0), step=0.42, lift=None, under=False, torn=(False, False), sag=(0, 0), kind=BOARD, long=0.13):
    """One floorboard along x: hollowed by the wet, its edges rounded by feet."""
    w = wide / 2 - rng.uniform(0.0008, 0.0030)
    n = max(2, int(math.ceil((x1 - x0) / step)) + 1)
    xs = np.linspace(x0, x1, n)
    prof = np.array([(-w, -0.0045), (-w + 0.0035, -0.0008), (-w * 0.45, 0), (w * 0.45, 0), (w - 0.0035, -0.0008), (w, -0.0045)])
    side = 0.012 if not under else thick
    cs, vs = [], []
    height = np.zeros(n)
    bow = rng.normal(0, 0.0014, 2)
    for i, x in enumerate(xs):
        f = (x - x0) / max(x1 - x0, 1e-6)
        height[i] = y + bow[0] * math.sin(f * math.pi) + bow[1] * math.sin(f * 2 * math.pi) + tilt[0] * (f - 0.5) * (x1 - x0)
        if lift is not None:
            height[i] += lift(x, z)
        for e, end in enumerate((x1 - x, x - x0)):
            if sag[1 - e]:
                height[i] -= sag[1 - e] * max(0, 1 - end / 0.5) ** 2
    swing = rng.normal(0, 0.0012)
    zmid = z + swing * np.sin(np.linspace(0, math.pi, n))
    rows = []
    for i, x in enumerate(xs):
        up = height[i] + prof[:, 1] + cup * (prof[:, 0] / w) ** 2 + tilt[1] * prof[:, 0]
        rows.append(np.stack([np.full(6, x), up, zmid[i] + prof[:, 0]], 1))
    top = np.array(rows)
    slope = np.gradient(height, xs)
    nz = np.array([-0.85, -0.25, 0, 0, 0.25, 0.85]) - 2 * cup * prof[:, 0] / w ** 2 - tilt[1]
    nrm = unit(np.stack(np.broadcast_arrays(-slope[:, None], 1.0, nz[None, :]), 2))
    uv = np.stack(np.broadcast_arrays(xs[:, None], prof[None, :, 0]), 2)
    col = np.zeros((n, 6, 4))
    col[..., 0], col[..., 3] = own, kind
    col[..., 2] = np.array([0.30, 0.86, 1, 1, 0.86, 0.30])[None]
    idx = np.arange(n * 6).reshape(n, 6)
    a, b, c, d = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()
    pile.add(top.reshape(-1, 3), nrm.reshape(-1, 3), np.vstack([np.stack([a, c, b], 1), np.stack([a, d, c], 1)]), col.reshape(-1, 4), uv.reshape(-1, 2))
    # The sides, down into the dark, and the underside where it can be seen.
    for s, k in ((-1, 0), (1, 5)):
        hi, lo = top[:, k], top[:, k] - (0, side - 0.0045, 0)
        v = np.vstack([hi, lo])
        cc = np.zeros((2 * n, 4))
        cc[:, 0], cc[:, 3] = own, kind
        cc[:n, 2], cc[n:, 2] = 0.30, 0.55 if under else 0.0
        i = np.arange(n - 1)
        t = np.vstack([np.stack([i, i + 1, i + n], 1), np.stack([i + 1, i + n + 1, i + n], 1)])
        pile.add(v, (0, 0, s), t if s > 0 else t[:, [0, 2, 1]], cc, np.vstack([uv[:, k], uv[:, k] + (0, 0.02 * s)]))
    if under:
        v = np.vstack([top[:, 0] - (0, side - 0.0045, 0), top[:, 5] - (0, side - 0.0045, 0)])
        i = np.arange(n - 1)
        t = np.vstack([np.stack([i, i + 1, i + n], 1), np.stack([i + 1, i + n + 1, i + n], 1)])
        pile.add(v, (0, -1, 0), t, (own, 0.1, 0.5, kind), np.vstack([uv[:, 0], uv[:, 5]]))
    for e, i, way in ((0, 0, -1), (1, n - 1, 1)):
        if torn[e]:
            q = (top[i, 2] + top[i, 3]) / 2
            d = np.array((way, way * slope[i], 0.0))
            splinters(pile, q - (0, thick / 2, 0), d, (0, 1, 0), 2 * w, thick * 0.98, own, rng, kind, long, xs[i])
        else:
            hi, lo = top[i], top[i] - (0, side - 0.0045, 0)
            j = np.arange(5)
            t = np.vstack([np.stack([j, j + 1, j + 6], 1), np.stack([j + 1, j + 7, j + 6], 1)])
            pile.add(np.vstack([hi, lo]), (way, 0, 0), t if way < 0 else t[:, [0, 2, 1]], np.vstack([np.tile((own, 0.2, 0.35, kind), (6, 1)), np.tile((own, 0.2, 0.0, kind), (6, 1))]), np.vstack([uv[i], uv[i] + (0.02, 0)]))


def timber(pile, a, b, w, h, own, rng, torn=(False, False), long=0.16, kind=BOARD):
    """A squared piece of wood between two points, worn round at the corners, perhaps snapped."""
    a, b = np.array(a, float), np.array(b, float)
    ax = basis(b - a)
    n = max(2, int(np.linalg.norm(b - a) / 0.30) + 1)
    c = 0.005
    ring = np.array([(-w / 2, -h / 2 + c), (-w / 2, h / 2 - c), (-w / 2 + c, h / 2), (w / 2 - c, h / 2), (w / 2, h / 2 - c), (w / 2, -h / 2 + c), (w / 2 - c, -h / 2), (-w / 2 + c, -h / 2)])
    f = np.linspace(0, 1, n)
    v = np.zeros((n, 8, 3))
    for i in range(n):
        q = ring * (1 + 0.05 * rng.normal(0, 1, (8, 1)))
        v[i] = a + (b - a) * f[i] + ax[:, 2] * q[:, :1] + ax[:, 1] * q[:, 1:2]
    length = np.linalg.norm(b - a)
    vv, nn, tt, uu = [], [], [], []
    for k in range(8):
        j = (k + 1) % 8
        for i in range(n - 1):
            q = np.array([v[i, k], v[i + 1, k], v[i + 1, j], v[i, j]])
            m = unit(np.cross(q[1] - q[0], q[2] - q[0]))
            if m @ (q.mean(0) - v[i:i + 2].reshape(-1, 3).mean(0)) < 0:
                m, order = -m, [(0, 2, 1), (0, 3, 2)]
            else:
                order = [(0, 1, 2), (0, 2, 3)]
            base = len(vv) * 4
            across = [ring[k] @ (1, 1), ring[j] @ (1, 1)]
            vv.append(q)
            nn.append(np.tile(m, (4, 1)))
            tt += [[base + p for p in o] for o in order]
            uu.append([(f[i] * length, across[0]), (f[i + 1] * length, across[0]), (f[i + 1] * length, across[1]), (f[i] * length, across[1])])
    pile.add(np.vstack(vv), np.vstack(nn), tt, (own, 0.0, 0.8, kind), np.clip(np.vstack(uu), -99, 99))
    for e, end, way in ((0, a, a - b), (1, b, b - a)):
        if torn[e]:
            splinters(pile, end, way, ax[:, 1], w, h, own, rng, kind, long, 0.0 if e == 0 else length)
        else:
            i = 0 if e == 0 else n - 1
            t = [(0, k, k + 1) if e else (0, k + 1, k) for k in range(1, 7)]
            q = v[i]
            if np.cross(q[t[0][1]] - q[0], q[t[0][2]] - q[0]) @ way < 0:
                t = [(x, z_, y_) for x, y_, z_ in t]
            pile.add(q, unit(way), t, (own, 0.3, 0.5, kind), ring)


# ---------------------------------------------------------------- broken concrete

def broken_wall(pile, loops, y0, y1, seed, own=0.45, rough=1.0, open_=(0.6, 0.95), rows=None, along=0.024, flip=False, angle=38, facets=None):
    """The face a slab breaks along: facets a hand across, chips a finger across, sharp creases.
    `loops` are outlines in plan with the solid on their left."""
    for li, q in enumerate(loops):
        seg = np.roll(q, -1, 0) - q
        n = np.maximum(1, np.round(np.linalg.norm(seg, axis=1) / along).astype(int))
        pts = np.vstack([q[i] + seg[i] * (np.arange(n[i])[:, None] / n[i]) for i in range(len(q))])
        m = len(pts)
        if m < 6:
            continue
        r = rows or max(2, int(round((y1 - y0) / 0.021)))
        arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]) + li * 31.7
        tang = unit(np.roll(pts, -1, 0) - np.roll(pts, 1, 0))
        out = np.stack([tang[:, 1], -tang[:, 0]], 1)             # away from the solid
        S, H = np.meshgrid(arc, np.linspace(0, 1, r + 1), indexing="ij")
        hh = H * (y1 - y0)
        move = np.zeros_like(S)
        for size, deep, sd in facets or ((0.11, 0.024, 0), (0.042, 0.010, 7)):
            cx, cz = cells(S + 0.3 * size * perlin(S / size, hh / size, seed + sd), hh, size, seed + sd)
            tip = (S - cx) * perlin(cx * 23, cz * 29, seed + sd + 1) + (hh - cz) * perlin(cx * 31, cz * 19, seed + sd + 2)
            move += rough * (deep * perlin(cx * 17, cz * 13, seed + sd + 3) + 0.42 * tip)
        move += rough * 0.0022 * perlin(S * 60, hh * 60, seed + 9)
        # Edges crumble back, the lower one more.
        move -= rough * (0.007 * np.exp(-((1 - H) / 0.16) ** 2) + 0.010 * np.exp(-(H / 0.16) ** 2)) * (0.6 + 0.8 * perlin(S * 9, S * 0, seed + 11))
        jitter = 0.35 * (y1 - y0) / r * perlin(S * 40, hh * 40, seed + 12) * (H > 0) * (H < 1)
        v = np.stack([pts[:, 0][:, None] + out[:, 0][:, None] * move, y0 + hh + jitter, pts[:, 1][:, None] + out[:, 1][:, None] * move], 2)
        c = np.zeros((m, r + 1, 4))
        c[..., 0], c[..., 3] = own, CONCRETE
        c[..., 1] = np.clip(0.9 + 0.3 * perlin(S * 5, hh * 5, seed + 13), 0, 1)
        c[..., 2] = np.clip(open_[0] + (open_[1] - open_[0]) * smooth(0, 0.7, H) + 6 * np.minimum(move, 0.0), 0.12, 1)
        idx = np.arange(m * (r + 1)).reshape(m, r + 1)
        a, b, e, d = idx[:, :-1].ravel(), np.roll(idx, -1, 0)[:, :-1].ravel(), np.roll(idx, -1, 0)[:, 1:].ravel(), idx[:, 1:].ravel()
        t = np.vstack([np.stack([a, e, b], 1), np.stack([a, d, e], 1)])
        V = v.reshape(-1, 3)
        w = V[t]
        fn = np.cross(w[:, 1] - w[:, 0], w[:, 2] - w[:, 0])
        o3 = np.stack([out[:, 0], 0 * out[:, 0], out[:, 1]], 1)
        if np.sum(fn[:len(a)].reshape(m, r, 3).sum(1) * o3) < 0:
            t = t[:, [0, 2, 1]]
        split(pile, V, t, c.reshape(-1, 4), angle)


def lumps(p, seed, big=0.010, small=0.004):
    """Relief of a face concrete came away from flat: shallow facets."""
    x, z = p[:, 0], p[:, 1]
    cx, cz = cells(x + 0.05 * perlin(x * 7, z * 7, seed), z + 0.05 * perlin(x * 7, z * 7, seed + 1), 0.17, seed)
    return big * perlin(cx * 11, cz * 13, seed + 2) + 0.05 * ((x - cx) * perlin(cx * 23, cz * 29, seed + 3) + (z - cz) * perlin(cx * 31, cz * 17, seed + 4)) + small * fbm(x, z, 14, 3, seed + 5)


def fragment(size, thick, seed, tol=0.006, grid=0.07, along=0.022):
    """A piece of slab lying flat, its middle at the origin: cast face down, roof side up, broken all round."""
    out = Pile()
    g = 0.006
    n = [int(s * 1.5 / g) + 8 for s in size]
    o = (-n[0] * g / 2, -n[1] * g / 2)
    X, Z = np.meshgrid(o[0] + np.arange(n[0]) * g, o[1] + np.arange(n[1]) * g, indexing="ij")
    rng = np.random.default_rng(seed)
    wx, wz = X + 0.05 * fbm(X, Z, 3.0, 3, seed + 1) + 0.012 * perlin(X * 22, Z * 22, seed + 3), Z + 0.05 * fbm(X, Z, 3.0, 3, seed + 2) + 0.012 * perlin(X * 22, Z * 22, seed + 4)
    for s_, pull in ((0.05, 0.45), (0.02, 0.3)):
        cx, cz = cells(wx, wz, s_, seed + 5)
        wx, wz = wx + pull * (cx - wx), wz + pull * (cz - wz)
    F = np.full(X.shape, 9.0)
    k = rng.integers(5, 8)
    for a in (np.arange(k) + rng.uniform(-0.3, 0.3, k)) * 2 * math.pi / k:
        d = np.array((math.cos(a), math.sin(a)))
        reach = 0.5 / max(abs(d[0]) / size[0], abs(d[1]) / size[1]) * rng.uniform(0.80, 1.04)
        F = np.minimum(F, reach - wx * d[0] - wz * d[1])
    loops = [thin(q, 0.004) for q in contours(F, o, g) if abs(K.area(q)) > 0.004]
    broken_wall(out, loops, -thick / 2, thick / 2, seed + 20, own=float(rng.random()), along=along, open_=(0.7, 0.95))
    L = dict(NEAR, grid=grid, ring=0.012, tol=tol)
    old, K.G = K.G, g
    for f, n_, kind in ((Face((0, -thick / 2, 0), (1, 0, 0), (0, 0, 1)), 1, CONCRETE), (Face((0, thick / 2, 0), (0, 0, 1), (1, 0, 0)), 1, CONCRETE)):
        FF, oo = (F, o) if f.n[1] < 0 else (F.T, (o[1], o[0]))
        kw = dict(g=g)
        flat(out, f, FF, oo, lambda p, s=seed + (3 if f.n[1] < 0 else 9): lumps(p, s, 0.002, 0.0016) if f.n[1] < 0 else lumps(p, s, 0.005, 0.003), L, (float(rng.random()), 0.0, 0.95, kind), g)
    if rng.random() < 0.75:
        # Plaster still on part of what was the ceiling.
        P = np.minimum(F - 0.010, 0.16 * fbm(X, Z, 2.2, 3, seed + 31) + 0.012)
        flat(out, Face((0, -thick / 2 - 0.009, 0), (1, 0, 0), (0, 0, 1)), P, o, lambda p: 0.0 * p[:, 0], L, (float(rng.random()), 0.0, 1.0, SKIN), g, rows=1, thick=0.011)
    K.G = old
    return out


def flat(pile, face, F, o, depth, L, colour, g, rows=0, thick=0.012):
    """sheet() for a grid of another size: it takes its cell from the kit."""
    keep = contours.__defaults__, samp.__defaults__
    contours.__defaults__, samp.__defaults__ = (g, 0.0), (g,)
    try:
        sheet(pile, face, F, o, depth, L, thick=thick, colour=colour, rows=rows)
    finally:
        contours.__defaults__, samp.__defaults__ = keep


def put(pile, piece, turn, at, tint=None):
    """Lay a piece made at the origin where it came to rest."""
    if not piece.count:
        return
    v, n = np.vstack(piece.v) @ np.asarray(turn).T + np.array(at, float), np.vstack(piece.n) @ np.asarray(turn).T
    c = np.vstack(piece.c)
    if tint is not None:
        c = c * [1, 1, tint, 1]
    pile.add(v, n, np.vstack(piece.t), c, np.vstack(piece.u))


def rock(pile, at, size, rng, detail=2):
    """A lump of concrete: clean breaks, dull corners."""
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1.0)
    v = np.array([q.co for q in bm.verts])
    t = np.array([[q.index for q in f.verts] for f in bm.faces])
    bm.free()
    for _ in range(4 + detail * 2):
        d = unit(rng.normal(0, 1, 3))
        v = v - np.maximum(v @ d - rng.uniform(0.35, 0.72), 0)[:, None] * d
    own = float(rng.random())
    v = v * (1 + 0.07 * perlin(v[:, 0] * 3.1 + own * 9, v[:, 1] * 3.1 + v[:, 2] * 2.3, 15))[:, None] * np.array((1, rng.uniform(0.5, 0.9), rng.uniform(0.65, 1.0))) * size
    turn = rot(1, rng.uniform(0, 6.3)) @ rot(0, rng.normal(0, 0.5)) @ rot(2, rng.normal(0, 0.4))
    v = v @ turn.T
    low = v[:, 1].min()
    split(pile, v + np.array(at) - (0, low + size * 0.12, 0), t, np.tile((own, float(rng.choice([1.0, 1.0, 0.25])), 0.95, CONCRETE), (len(v), 1)), 30)


def crumb(pile, at, size, rng, kind=None):
    """What you hear under your boots."""
    if kind is None:
        kind = CONCRETE if rng.random() < 0.6 else PLASTER
    pts = unit(rng.normal(0, 1, (8, 3))) * size * rng.uniform(0.7, 1.0, (8, 1)) * (1, 0.75, 1)
    hull(pile, pts, (float(rng.random()), float(rng.uniform(0.3, 1.0)), 0.9, kind), (0, 0), centre=np.array(at) + (0, size * 0.28, 0))


# ---------------------------------------------------------------- the floor of boards

def lift(x, z):
    """Boards ride up over the crumbled lip of the slab."""
    return 0.0125 * math.exp(-max(0.0, float(out_of(x, z, HOLE, HALF))) / 0.20)


def reach(z, back):
    """Half the length of the hole along this line of boards, `back` further out than the slab's edge."""
    h = (HALF[0] + back, HALF[1] + back)
    f = 1 - (abs(z - HOLE[1]) / h[1]) ** POWER
    return h[0] * f ** (1 / POWER) if f > 0 else 0.0


# Short lengths gone from elsewhere: which line (by z), from x, to x.
GONE = [(5.55, 5.62, 6.32), (5.68, 5.85, 6.30), (7.18, 3.10, 3.72), (4.80, 8.95, 9.65), (6.93, 9.10, 9.58), (2.05, 8.9, 9.4), (7.55, 1.2, 1.62)]


def build_floor():
    wood, stone, metal = Pile(), Pile(), Pile()
    rng = np.random.default_rng(3201)
    z = -0.86 + WIDE / 2
    while z < 8.06:
        x0, x1 = (0.07, 10.17) if z > 4.56 else ((6.07, 9.97) if z < 0.25 else (8.07, 9.97))
        cuts = [x0]
        while cuts[-1] < x1 - 1.0:
            cuts.append(round((cuts[-1] + rng.uniform(1.1, 3.3)) / JOIST) * JOIST)
        cuts = [c for c in cuts if c < x1 - 0.4] + [x1]
        for a, b in zip(cuts[:-1], cuts[1:]):
            own, cup = float(rng.random()), rng.uniform(0.0003, 0.0022)
            parts = [(a + 0.0012, b - 0.0012, False, False)]
            # The hole, each board broken off where it was weakest.
            mid, west, east = HOLE[0], reach(z, rng.choice([-0.05, 0.02, 0.07, 0.13, 0.24]) + rng.uniform(-0.05, 0.05)), reach(z, rng.choice([-0.06, 0.02, 0.06, 0.12, 0.30]) + rng.uniform(-0.05, 0.05))
            holes = [(mid - west, mid + east)] if west + east > 0.02 else []
            holes += [(g[1] + rng.uniform(-0.05, 0.05), g[2] + rng.uniform(-0.05, 0.05)) for g in GONE if abs(g[0] - z) < WIDE / 2]
            for h0, h1 in holes:
                new = []
                for p0, p1, t0, t1 in parts:
                    if h1 <= p0 or h0 >= p1:
                        new.append((p0, p1, t0, t1))
                        continue
                    if h0 - p0 > 0.12:
                        new.append((p0, h0, t0, True))
                    if p1 - h1 > 0.12:
                        new.append((h1, p1, True, t1))
                parts = new
            for p0, p1, t0, t1 in parts:
                near = min(abs(p0 - mid), abs(p1 - mid)) < 1.6 and abs(z - HOLE[1]) < 1.2 or t0 or t1
                rot_ = [rng.uniform(0.0, 0.045) if t and rng.random() < 0.55 else 0.0 for t in (t0, t1)]
                # Now and then an end has sprung its nails.
                up = rng.uniform(-0.0016, 0.0016) + (0.004 if rng.random() < 0.08 else 0)
                plank(wood, p0, p1, z, own, rng, y=UP - 0.0015 + up, cup=cup, tilt=(rng.normal(0, 0.0006), rng.normal(0, 0.012)), step=0.17 if near else 0.5,
                      lift=lift, under=near, torn=(t0, t1), sag=rot_, long=rng.uniform(0.07, 0.20))
        z += WIDE
    # Sleepers, where they show: round the hole and where boards have gone.
    for x in (6.75, 7.20, 7.65, 8.10, 8.55, 9.00):
        h = HALF[1] * max(0.0, 1 - (abs(x - HOLE[0]) / HALF[0]) ** POWER) ** (1 / POWER) if abs(x - HOLE[0]) < HALF[0] else 0.0
        own = float(rng.random())
        y = 3.1525
        if h == 0:
            timber(wood, (x, y, 5.35), (x + rng.normal(0, 0.01), y, 7.25), 0.052, 0.046, own, rng)
            continue
        # Rotted through over the hole: stumps that reach out and hang.
        for s, n in ((-1, {7.65: 0.17, 8.10: -0.06}.get(x, 0.0)), (1, {7.65: -0.05, 8.10: 0.24}.get(x, 0.0))):
            end = HOLE[1] + s * (h - n)
            timber(wood, (x, y + 0.004, HOLE[1] + s * 1.05), (x + rng.normal(0, 0.012), y - 0.10 * max(n, 0), end), 0.052, 0.046, own, rng, torn=(False, True), long=rng.uniform(0.10, 0.20))
    for g in GONE:
        for x in np.arange(math.ceil(g[1] / JOIST) * JOIST, g[2] + 0.1, JOIST):
            timber(wood, (x, 3.1525, g[0] - 0.16), (x, 3.1525, g[0] + 0.16), 0.052, 0.046, float(rng.random()), rng)
    # One board still hangs into the hole by its last nail.
    hang = Pile()
    plank(hang, 0.0, 0.62, 0.0, 0.37, rng, y=0.0, step=0.12, under=True, torn=(False, True), cup=0.002, long=0.16)
    put(wood, hang, basis((0.42, -0.86, 0.10)), (7.30, 3.19, 5.98))

    # What the boards lie on: the slab, under fifty years of what fell through the gaps.
    bed(stone)
    # Crumbs and lumps along the edge, and nails that kept their hold.
    for i in range(240):
        a = rng.uniform(0, 2 * math.pi)
        d = abs(rng.normal(0, 0.30)) + 0.02
        c, s = math.cos(a), math.sin(a)
        r = (abs(c / HALF[0]) ** POWER + abs(s / HALF[1]) ** POWER) ** (-1 / POWER) + d
        x, zz = HOLE[0] + c * r, HOLE[1] + s * r
        size = rng.uniform(0.004, 0.012) if i % 9 else rng.uniform(0.014, 0.030)
        crumb(stone, (x, UP + lift(x, zz) - 0.001, zz), size, rng)
    for i in range(64):
        a = rng.uniform(0, 2 * math.pi)
        c, s = math.cos(a), math.sin(a)
        r = (abs(c / HALF[0]) ** POWER + abs(s / HALF[1]) ** POWER) ** (-1 / POWER) + 0.03 + abs(rng.normal(0, 0.13))
        x, zz = HOLE[0] + c * r, HOLE[1] + s * r
        size = float(np.clip(0.017 * math.exp(rng.normal(0, 0.5)), 0.010, 0.046))
        rock(stone, (x, UP + lift(x, zz) - 0.004, zz), size, rng, 2 if size > 0.022 else 1)
    obs = cut("boards", "wood", wood) + [make("bed", [("stone", stone)])]
    export(os.path.join(OUT, "floor.glb"), obs)


def bed(pile):
    """The slab as the boards leave it bare, heaped up at the broken edge to meet the tear below."""
    n = 260
    ang = np.arange(n) * 2 * math.pi / n
    c, s = np.cos(ang), np.sin(ang)
    r0 = (np.abs(c / HALF[0]) ** POWER + np.abs(s / HALF[1]) ** POWER) ** (-1 / POWER)
    offs = np.array([0.012, 0.004, 0.000, 0.010, 0.026, 0.046, 0.070, 0.098, 0.13, 0.17, 0.22, 0.29, 0.38, 0.48, 0.62])
    # The lip crumbled in bites, no two the same.
    arc = ang * 0.62
    q1, q2 = cells(c * 0.62, s * 0.5, 0.115, 620), cells(c * 0.62, s * 0.5, 0.043, 621)
    bite = 0.050 + 0.055 * fbm(c * 0.62, s * 0.5, 2.4, 3, 622) + 0.050 * perlin(q1[0] * 31, q1[1] * 37, 623) + 0.022 * perlin(q2[0] * 41, q2[1] * 29, 624)
    v = np.zeros((n, len(offs), 3))
    for j, d in enumerate(offs):
        r = r0 + d + np.clip(bite, 0.004, 0.16) * float(smooth(0.45, 0.0, d))
        x, z = HOLE[0] + c * r, HOLE[1] + s * r
        near = float(smooth(0.35, 0.0, d))
        cx, cz = cells(x, z, 0.062, 612)
        wob = 0.012 * fbm(x, z, 14, 3, 611) + near * (0.013 * perlin(cx * 37, cz * 41, 613) + 0.10 * ((x - cx) * perlin(cx * 23, cz * 29, 615) + (z - cz) * perlin(cx * 31, cz * 17, 616)))
        y = 3.2005 - 0.062 * smooth(0.03, 0.24, d + 0.07 * fbm(x, z, 5, 2, 614)) + wob * float(smooth(-0.01, 0.03, d))
        if j < 2:
            y = np.full(n, (3.115, 3.165)[j]) + 0.010 * perlin(arc * 40, arc * 0 + j, 617)
        v[:, j] = np.stack([x, y, z], 1)
    k = len(offs)
    idx = np.arange(n * k).reshape(n, k)
    a, b, e, d = idx[:, :-1].ravel(), np.roll(idx, -1, 0)[:, :-1].ravel(), np.roll(idx, -1, 0)[:, 1:].ravel(), idx[:, 1:].ravel()
    t = np.vstack([np.stack([a, b, e], 1), np.stack([a, e, d], 1)])
    V = v.reshape(-1, 3)
    q = V[t]
    if np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[:, 1].sum() < 0:
        t = t[:, [0, 2, 1]]
    col = np.zeros((n, k, 4))
    col[..., 0], col[..., 3] = 0.45, CONCRETE
    col[..., 1] = 1 - 0.55 * smooth(0.15, 0.5, offs)[None, :]
    col[..., 2] = (1 - 0.45 * smooth(0.05, 0.3, offs)[None, :]) * np.where(np.arange(k) < 2, 0.55, 1.0)[None, :]
    split(pile, V, t, col.reshape(-1, 4), 32)
    # And flat beyond, only ever seen as a line of dark between two boards.
    o = np.array([HOLE[0], HOLE[1]])
    for x0, z0, x1, z1 in ((0.0, 4.55, HOLE[0] - 1.05, 8.09), (HOLE[0] + 1.05, 4.55, 10.2, 8.09), (HOLE[0] - 1.05, 4.55, HOLE[0] + 1.05, HOLE[1] - 0.90), (HOLE[0] - 1.05, HOLE[1] + 0.90, HOLE[0] + 1.05, 8.09),
                           (6.0, -0.88, 10.0, 0.25), (8.0, 0.25, 10.0, 4.55)):
        pile.add([(x0, 3.134, z0), (x1, 3.134, z0), (x1, 3.134, z1), (x0, 3.134, z1)], (0, 1, 0), [(0, 2, 1), (0, 3, 2)], (0.45, 0.0, 0.25, CONCRETE))


# ---------------------------------------------------------------- the lid of the hall, and the sky

# Where plaster has come off the slab: x, z, half length, half width.
# Facets of the big break: a forearm, a hand, a thumb across.
FACES = ((0.30, 0.060, 0), (0.125, 0.034, 3), (0.048, 0.011, 7))
SHED = [(5.35, 5.35, 0.60, 0.42), (2.1, 7.1, 0.75, 0.38), (3.9, 6.5, 0.36, 0.30), (0.9, 5.2, 0.40, 0.34), (8.9, 2.4, 0.46, 0.60), (7.0, -0.35, 0.50, 0.28), (6.9, 2.9, 0.42, 0.7), (4.9, 7.55, 0.5, 0.22)]
# The break, from the ceiling up: bottom, top, how far back from the narrowest part, how ragged.
# The cover under the steel spalled off first and furthest; the rest let go in one break a hand and a half high.
LEDGES = [(0.000, 0.034, 0.17, 1.25), (0.034, 0.200, 0.00, 1.0)]


def tear(X, Z, seed, amount):
    """Outside (+) of the torn opening, worked the way slabs crack: long swings, then blocks."""
    wx = X + amount * (0.20 * fbm(X, Z, 0.9, 2, seed) + 0.05 * fbm(X, Z, 4.0, 2, seed + 5))
    wz = Z + amount * (0.20 * fbm(X, Z, 0.9, 2, seed + 9) + 0.05 * fbm(X, Z, 4.0, 2, seed + 14))
    for size, pull in ((0.24, 0.55), (0.085, 0.42), (0.032, 0.30)):
        cx, cz = cells(wx, wz, size, seed + int(size * 1000))
        wx, wz = wx + pull * min(amount, 1) * (cx - wx), wz + pull * min(amount, 1) * (cz - wz)
    return out_of(wx, wz, SKY, SKY_HALF, 2.8)


def plates(pile, X, Z, o, g, room, y, seeds, shed_at, gone, rng):
    """Plaster under a slab, cracked into plates that hang each their own way, with paint curling
    off them. `room` is how far inside the walls a place is, `gone` where nothing is left (+)."""
    wx, wz = jag(X, Z, 640)
    best, label = np.full(X.shape, np.inf, np.float32), np.zeros(X.shape, np.int32)
    for i, s in enumerate(seeds):
        d = np.sqrt(((wx - s[0]) * 0.7) ** 2 + (wz - s[1]) ** 2)
        m = d < best
        best, label = np.where(m, d, best), np.where(m, i, label)
    shed = np.full(X.shape, -9.0, np.float32)
    for i, e in enumerate(shed_at):
        for k in range(3):
            a = rng.uniform(0, 6.3)
            q = (e[0] + (k > 0) * math.cos(a) * e[2] * 0.6, e[1] + (k > 0) * math.sin(a) * e[3] * 0.6, e[2] * (1, .7, .55)[k], e[3] * (1, .7, .55)[k])
            shed = np.maximum(shed, ellipse(wx, wz, q))
    bare = np.maximum(shed, gone)
    gap = 0.0004 + 0.009 * smooth(0.1, 0.8, fbm(X, Z, 1.6, 3, 651)) + 0.0016 * smooth(-0.2, 0.7, fbm(X, Z, 14, 2, 652))
    keep = 0.16 + fbm(X + 0.25 * fbm(X, Z, 2.0, 2, 655), Z, 1.05, 3, 656) + 0.16 * fbm(X, Z, 7, 3, 657) - 0.5 * np.exp(-np.maximum(0, -bare) / 0.25)
    curl = smooth(-0.1, 0.65, fbm(X, Z, 3.1, 2, 658))
    PL = dict(NEAR, tol=0.0085, ring=0.022, grid=0.42, rows=1, small=0.004)
    face = Face((0, y, 0), (1, 0, 0), (0, 0, 1))
    for i in range(len(seeds)):
        mine = label == i
        if mine.sum() < 200:
            continue
        ii, jj = np.nonzero(mine)
        w = (slice(max(0, ii.min() - 3), ii.max() + 4), slice(max(0, jj.min() - 3), jj.max() + 4))
        ow = (o[0] + w[0].start * g, o[1] + w[1].start * g)
        E = edt(np.pad(mine[w], 1, constant_values=True), g)[1:-1, 1:-1] - 0.5 * g
        F = np.minimum(np.minimum(np.where(mine[w], E - gap[w], -0.004), -bare[w]), room[w])
        if (F > 0).sum() < 60:
            continue
        pid, off, turn = float(rng.random()), 0.013 + 0.006 * rng.random(), rng.normal(0, 0.006, 2)
        mid = np.array(seeds[i])
        near = lambda p, b=bare[w], ow=ow: np.exp(-np.maximum(0, -samp(b, ow, p, g)) / 0.10)
        hang = lambda p, off=off, turn=turn, mid=mid, near=near: np.clip(off + (p - mid) @ turn + 0.010 * near(p) + 0.0015 * fbm(p[:, 0], p[:, 1], 6, 2, 661), 0.008, 0.030)
        flat(pile, face, F, ow, hang, PL, (pid, 0, 1, PLASTER), g, rows=1, thick=0.013)
        S = np.where(keep[w] > 0, np.minimum(F - 0.006, edt(np.pad(keep[w] > 0, 1, constant_values=False), g)[1:-1, 1:-1] - 0.5 * g), -0.004)
        if (S > 0).sum() < 60:
            continue
        ES, cu = np.minimum(np.maximum(S, 0), 0.2), curl[w]
        cling = lambda p, ES=ES, cu=cu, hang=hang, ow=ow: hang(p) + 0.0024 + 0.011 * samp(cu, ow, p, g) * np.exp(-samp(ES, ow, p, g) / 0.014)
        flat(pile, face, S, ow, cling, PL, (pid, 0, 1, SKIN), g, rows=1, thick=0.003)


def build_nook():
    """The ceiling of the corner under the landing and the walkway: the wettest plaster in the house."""
    pile, iron = Pile(), Pile()
    g, y = 0.008, 3.0
    rng = np.random.default_rng(3000)
    o = (6.02, -0.86)
    X, Z = np.meshgrid(np.arange(o[0], 10.0, g, dtype=np.float32), np.arange(o[1], 4.6, g, dtype=np.float32), indexing="ij")
    room = np.minimum(np.minimum(np.where(Z > 0.235, X - 8.07, X - 6.07), 9.98 - X), np.minimum(Z + 0.83, 4.53 - Z)).astype(np.float32)
    old, K.G = K.G, g
    flat(pile, Face((0, y - 0.0005, 0), (1, 0, 0), (0, 0, 1)), room, o, lambda p: 0.0016 * fbm(p[:, 0], p[:, 1], 6, 2, 731), dict(NEAR, tol=0.006, ring=0.02, grid=0.35, small=0.002), (0.45, 0.0, 0.8, CONCRETE), g)
    seeds = [(x + rng.uniform(-0.2, 0.2), z_ + rng.uniform(-0.2, 0.2)) for x in np.arange(6.4, 10.2, 0.8) for z_ in np.arange(-0.6, 4.6, 0.8)]
    gone = [(7.1, -0.3, 0.75, 0.34), (9.2, 0.9, 0.55, 0.42), (8.6, 3.3, 0.34, 0.60), (9.6, 4.1, 0.30, 0.25)]
    plates(pile, X, Z, o, g, room, y, seeds, gone, np.full(X.shape, -9.0, np.float32), rng)
    K.G = old
    for e in gone[:3]:
        for k in (-1, 0, 1):
            q = np.linspace(-1, 1, 8) * e[2] * 0.8
            rebar(iron, np.stack([e[0] + q, y + 0.002 - 0.016 * np.cos(q * 4) * (k == 0), np.full(8, e[1] + k * 0.13) + 0.004 * np.sin(q * 20)], 1), 0.0075, 6, k == 0)
    hair_roots(iron, (6.9, y - 0.01, -0.35), 4, 0.5, rng, 0.06)
    hair_roots(iron, (6.9, y - 0.01, -0.35), 40, 0.45, rng, 0.14, near=False)
    hair_roots(iron, (9.3, y - 0.01, 0.85), 30, 0.35, rng, 0.12, near=False)
    export(os.path.join(OUT, "nook.glb"), [make("nook", [("stone", pile), ("iron", iron)])])


def felt(pile, edge, behind, wide, drop, rng):
    """A tongue of roofing felt over the broken edge: stiff, cockled, torn to a point here and there."""
    edge, behind = (np.array((q[0], TOP + 0.212, q[1])) for q in (edge, behind))
    inward = unit(edge - behind)
    side = np.cross(inward, (0, 1, 0))
    n, m = 9, 10
    s_ = np.linspace(-0.5, 0.5, n)
    long = drop * np.clip(0.75 + 0.45 * perlin(s_ * 5.3 + drop * 9, s_ * 0 + wide * 7, 51), 0.25, 1.2)
    long[0] *= 0.45
    long[-1] *= 0.55
    v, c = np.zeros((n, m, 3)), np.zeros((n, m, 4))
    for i in range(n):
        for j in range(m):
            f = j / (m - 1) * (0.17 + long[i])
            if f < 0.17:
                q = behind + inward * (f + 0.01) + (0, 0.004 * math.sin(f * 40 + i), 0)
            else:
                g_ = f - 0.17
                bend = min(1.0, g_ / 0.07)
                q = behind + inward * (0.18 + 0.045 * bend - 0.05 * max(0, g_ - 0.1) + 0.035 * math.sin(g_ * 11 + s_[i] * 7)) + (0, -g_ * (0.25 + 0.75 * bend), 0)
            v[i, j] = q + side * (s_[i] * wide * (1 - 0.35 * max(0, f - 0.17) / max(drop, 0.1))) + inward * 0.02 * perlin(s_[i] * 9, f * 13, 52)
            c[i, j] = np.array((0.030, 0.029, 0.026, 0)) * (0.7 + 0.6 * float(perlin(s_[i] * 21, f * 25, 53) + 0.5))
    idx = np.arange(n * m).reshape(n, m)
    a, b, d, e = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()
    t = np.vstack([np.stack([a, b, d], 1), np.stack([a, d, e], 1)])
    V, C = v.reshape(-1, 3), np.clip(c.reshape(-1, 4), 0, 1)
    hard(pile, V, t, C, np.tile((0.92, 0.0), (len(V), 1)), 60)
    hard(pile, V + (0, -0.003, 0) - inward * 0.003, t[:, [0, 2, 1]], C, np.tile((0.92, 0.0), (len(V), 1)), 60)


def build_radiator():
    """Under the west wall: nine sections of cast iron, and the pipe that fed them from the floor to the roof."""
    iron = Pile()
    rng = np.random.default_rng(9)
    paint = lambda: (0.115, 0.118, 0.100, float(np.clip(rng.normal(0.46, 0.10), 0.3, 0.8)))
    x, z0 = 0.225, 5.42
    for i in range(9):
        z = z0 + i * 0.062
        for dx in (-0.045, 0.045):          # two columns to a section, waisted in the middle
            f = np.linspace(0, 1, 9)
            tube(iron, np.stack([x + dx + 0 * f, UP + 0.13 + 0.50 * f, z + 0 * f], 1), 0.0185 + 0.006 * np.abs(f * 2 - 1) ** 3, 9, paint(), (0.62, 0.35))
        for y in (0.125, 0.640):
            f = np.linspace(-1, 1, 7)
            tube(iron, np.stack([x + 0.066 * f, UP + y + 0.012 * np.sign(y - 0.4) * (1 - f ** 2), z + 0 * f], 1), 0.0215 * np.sqrt(np.clip(1 - (0.9 * f) ** 6, 0.1, 1)), 9, paint(), (0.62, 0.35), cap=True)
            tube(iron, [(x, UP + y, z - 0.031), (x, UP + y, z + 0.031)], 0.0245, 10, paint(), (0.62, 0.35))
        if i in (0, 8):
            for dx in (-0.045, 0.045):
                tube(iron, [(x + dx, UP + 0.11, z), (x + dx * 1.1, UP + 0.0, z)], [0.016, 0.021], 8, paint(), (0.62, 0.35))
    rust = (0.10, 0.105, 0.09, 0.72)
    zp = z0 + 9 * 0.062 + 0.12
    for y, dx in ((0.125, 0.0), (0.640, 0.05)):
        tube(iron, [(x, UP + y, z0 + 8 * 0.062 + 0.03), (x, UP + y, zp - 0.03 + dx), (x - 0.02, UP + y + 0.01, zp + dx), (0.150, UP + y + 0.02, zp + dx)], 0.0135, 9, rust, (0.62, 0.3))
    tube(iron, [(x, UP + 0.640, zp - 0.07), (x, UP + 0.640, zp - 0.02)], 0.024, 6, rust, (0.6, 0.3), cap=True)           # the valve, its wheel long gone
    tube(iron, [(x, UP + 0.640, zp - 0.045), (x, UP + 0.700, zp - 0.045)], [0.011, 0.008], 8, rust, (0.6, 0.3), cap=True)
    for dx in (0.0, 0.05):
        f = np.linspace(0, 1, 14)
        tube(iron, np.stack([0.150 + 0.004 * np.sin(f * 5), UP - 0.02 + 3.0 * f, np.full(14, zp + dx)], 1), 0.0165, 10, rust, (0.62, 0.3))
        for y in (0.35, 1.45, 2.55):
            tube(iron, [(0.150, UP + y - 0.012, zp + dx), (0.150, UP + y + 0.012, zp + dx)], 0.021, 10, rust, (0.62, 0.3), cap=True)
    export(os.path.join(OUT, "radiator.glb"), [make("radiator", [("iron", iron)])])


def build_tiles():
    """The floor of the nook: 35 cm stone tiles laid in 1962, lifted by the frost and swum apart."""
    stone = Pile()
    rng = np.random.default_rng(62)
    size = 0.355

    def piece(q, own, y, lean, turn_):
        q = np.asarray(q, float)
        mid = q.mean(0)
        out = lambda k: mid + (q - mid) * (1 - k / np.maximum(np.linalg.norm(q - mid, axis=1, keepdims=True), 0.02))
        n = len(q)
        rows = []
        for k, h in ((0.0015, -0.016), (0.0015, -0.0045), (0.0035, -0.0012), (0.0080, 0.0)):
            r = out(k)
            d = r - mid
            c, s_ = math.cos(turn_), math.sin(turn_)
            r = mid + np.stack([d[:, 0] * c - d[:, 1] * s_, d[:, 0] * s_ + d[:, 1] * c], 1)
            rows.append(np.stack([r[:, 0], y + h + (r - mid) @ lean, r[:, 1]], 1))
        v = np.vstack(rows + [[[mid[0], y + 0.0004, mid[1]]]])
        j = np.arange(n)
        k = (j + 1) % n
        t = np.vstack([np.vstack([np.stack([i * n + j, i * n + n + j, i * n + n + k], 1), np.stack([i * n + j, i * n + n + k, i * n + k], 1)]) for i in range(3)] + [np.stack([3 * n + j, np.full(n, 4 * n), 3 * n + k], 1)])
        w = v[t]
        if np.cross(w[:, 1] - w[:, 0], w[:, 2] - w[:, 0])[-n:, 1].sum() < 0:
            t = t[:, [0, 2, 1]]
        c = np.zeros((len(v), 4))
        c[:, 0], c[:, 3] = own, CONCRETE
        c[:n, 2], c[n:2 * n, 2], c[2 * n:3 * n, 2], c[3 * n:, 2] = 0.1, 0.35, 0.75, 1.0
        split(stone, v, t, c, 30)

    for ix in range(12):
        for iz in range(16):
            x0, z0 = 6.03 + ix * size, -0.86 + iz * size
            if z0 > 0.2 and x0 < 7.95 or x0 > 9.95:
                continue
            q = np.array([(x0, z0), (x0 + size, z0), (x0 + size, z0 + size), (x0, z0 + size)]) + rng.normal(0, 0.0012, (4, 2))
            own, y = float(rng.random()), rng.normal(-0.001, 0.0022)
            lean, turn_ = rng.normal(0, 0.006, 2), rng.normal(0, 0.006)
            luck = rng.random()
            if luck < 0.06:
                continue                # gone: the screed shows
            if luck < 0.34:             # broken across, once or twice
                parts = [q]
                for _ in range(1 if luck < 0.22 else 2):
                    k = int(rng.integers(len(parts)))
                    parts[k:k + 1] = halve(parts[k], rng)
                for p in parts:
                    piece(p, own, y + rng.normal(0, 0.0025), lean + rng.normal(0, 0.010, 2), turn_ + rng.normal(0, 0.012))
            else:
                piece(q, own, y, lean, turn_)
    stone.add([(5.95, -0.013, -0.95), (10.05, -0.013, -0.95), (10.05, -0.013, 4.62), (5.95, -0.013, 4.62)], (0, 1, 0), [(0, 2, 1), (0, 3, 2)], (0.3, 1.0, 0.45, PLASTER))
    for i in range(260):
        side = rng.random()
        x = 8.12 + abs(rng.normal(0, 0.18)) if side < 0.5 else 9.88 - abs(rng.normal(0, 0.18))
        z = rng.uniform(-0.75, 4.45)
        if side > 0.9:
            x, z = rng.uniform(6.2, 9.8), -0.78 + abs(rng.normal(0, 0.15))
        r = float(np.clip(0.008 * math.exp(rng.normal(0, 0.7)), 0.004, 0.045))
        rock(stone, (x, 0.0, z), r, rng, 1) if r > 0.017 else crumb(stone, (x, 0.0, z), r, rng)
    export(os.path.join(OUT, "tiles.glb"), [make("tiles", [("stone", stone)])])


def halve(q, rng):
    """Two pieces of a convex tile, along a crack through near its middle."""
    c = q.mean(0) + rng.normal(0, 0.04, 2)
    a = rng.uniform(0, math.pi)
    d = np.array((math.cos(a), math.sin(a)))
    side = (q - c) @ np.array((-d[1], d[0]))
    out = ([], [])
    for i in range(len(q)):
        j = (i + 1) % len(q)
        out[0 if side[i] >= 0 else 1].append(q[i])
        if side[i] * side[j] < 0:
            p = q[i] + (q[j] - q[i]) * side[i] / (side[i] - side[j])
            out[0].append(p)
            out[1].append(p)
    return [np.array(o) for o in out if len(o) > 2]


def build_lid():
    plaster, iron, roots = Pile(), Pile(), Pile()
    g = 0.008
    rng = np.random.default_rng(6200)
    x0, x1, z0, z1 = 0.04, 10.2, -0.84, 8.02
    o = (x0, z0)
    X, Z = np.meshgrid(np.arange(x0, x1, g, dtype=np.float32), np.arange(z0, z1, g, dtype=np.float32), indexing="ij")
    room = np.minimum(np.where(Z > 4.57, X - 0.07, X - 6.07), 0.5)
    room = np.where(Z > 4.57, np.minimum(np.minimum(X - 0.07, 10.18 - X), 8.0 - Z), np.minimum(np.minimum(X - 6.07, 9.97 - X), Z + 0.82)).astype(np.float32)
    old = K.G
    K.G = g
    gaps = [tear(X, Z, 700, l[3]) - l[2] - 0.05 * fbm(X, Z, 2.4, 2, 720 + i) for i, l in enumerate(LEDGES)]
    # A strip along the walls always held, so the break closes on itself.
    gaps = [np.maximum(q, 0.075 + 0.030 * i + 0.03 * fbm(X, Z, 3.0, 2, 725 + i) - room) for i, q in enumerate(gaps)]
    for i in range(1, len(LEDGES)):
        gaps[i] = np.maximum(gaps[i], gaps[i - 1] + 0.012)       # each sheet reaches further than the one below it
    L = dict(NEAR, tol=0.006, ring=0.02, grid=0.13, small=0.002)
    # The ledges: what you see of the underside of each, then the face it broke along.
    for i, (y0, y1, _, _) in enumerate(LEDGES):
        F = np.minimum(gaps[i], room + 0.05)
        if i:
            F = np.minimum(F, 0.05 - gaps[i - 1])
            flat(plaster, Face((0, TOP + y0, 0), (1, 0, 0), (0, 0, 1)), F, o, lambda p, s=730 + i * 10: lumps(p, s, 0.012, 0.005), L, (0.2 + 0.2 * i, 0.85, 0.62, CONCRETE), g)
        else:
            flat(plaster, Face((0, TOP + 0.001, 0), (1, 0, 0), (0, 0, 1)), F, o, lambda p: 0.0016 * fbm(p[:, 0], p[:, 1], 6, 2, 731), dict(L, grid=0.30), (0.45, 0.0, 0.9, CONCRETE), g)
        loops = [thin(q, 0.005) for q in contours(np.minimum(gaps[i], 9), o, g) if abs(K.area(q)) > 0.004]
        loops = [q for q in loops if np.ptp(q[:, 0]) < 5]
        broken_wall(plaster, loops, TOP + y0, TOP + y1, 740 + i * 20, own=0.3 + 0.15 * i, along=0.034 if i else 0.040, rows=8 if i else 2, open_=(0.50, 0.92) if i else (0.4, 0.6), facets=FACES if i else None)
    # Something dark behind them, or the cracks between the ledges would show the sky.
    flat(plaster, Face((0, TOP + 0.200, 0), (1, 0, 0), (0, 0, 1)), gaps[-1] - 0.012, o, lambda p: 0.0 * p[:, 0], dict(L, grid=0.9, tol=0.012, ring=0), (0.4, 1.0, 0.10, CONCRETE), g)
    for i in range(1, len(LEDGES)):
        flat(plaster, Face((0, TOP + LEDGES[i][0] + 0.012, 0), (1, 0, 0), (0, 0, 1)), np.minimum(gaps[i] - 0.030, 0.20 - gaps[i]), o, lambda p: 0.0 * p[:, 0], dict(L, grid=0.9, tol=0.012, ring=0), (0.4, 1.0, 0.16, CONCRETE), g)
    # The tar and gravel on top, and the soil: a dark ragged lip.
    G5 = np.maximum(tear(X, Z, 790, 0.9) + 0.05 + 0.04 * fbm(X, Z, 5, 3, 791), gaps[-1] + 0.006)
    flat(plaster, Face((0, TOP + 0.206, 0), (1, 0, 0), (0, 0, 1)), np.minimum(G5, 0.07 - gaps[-1]), o, lambda p: 0.006 * fbm(p[:, 0], p[:, 1], 18, 2, 792) + 0.012 * smooth(0.02, -0.05, samp(gaps[-1], o, p, g)), L, (0.9, 1.0, 0.7, PLASTER), g, rows=1, thick=0.022)

    seeds = [(x + rng.uniform(-0.25, 0.25), z_ + rng.uniform(-0.2, 0.2)) for x in np.arange(0.4, 10.4, 1.0) for z_ in np.arange(4.95, 8.1, 0.78)]
    seeds += [(x + rng.uniform(-0.25, 0.25), z_ + rng.uniform(-0.2, 0.2)) for x in np.arange(6.4, 10.2, 0.95) for z_ in np.arange(-0.5, 4.6, 0.85)]
    plates(plaster, X, Z, o, g, room, TOP, seeds, SHED, 0.20 + 0.22 * fbm(X, Z, 1.7, 3, 650) - gaps[0], rng)
    K.G = old

    # Steel: the mat the slab was cast on, both ways, torn out of the edge and bent down by what fell.
    def rim(a, back):
        c, s = math.cos(a), math.sin(a)
        r = ((abs(c) / SKY_HALF[0]) ** 2.8 + (abs(s) / SKY_HALF[1]) ** 2.8) ** (-1 / 2.8) + back
        return SKY[0] + c * r, SKY[1] + s * r

    def bar(axis, at, side, n, bend, y):
        k = 0 if axis == 0 else 1
        half = SKY_HALF[k] * max(0.0, 1 - (abs(at - SKY[1 - k]) / SKY_HALF[1 - k]) ** 2.8) ** (1 / 2.8)
        s = np.concatenate([[-0.42, -0.15], np.linspace(0, n, 7)])
        p = np.zeros((len(s), 3))
        p[:, 0 if k == 0 else 2] = SKY[k] + side * (half - s)
        p[:, 2 if k == 0 else 0] = at + rng.normal(0, 0.05) * s + rng.normal(0, 0.10) * np.maximum(s, 0) ** 1.6 + 0.014 * np.sin(np.maximum(s, 0) * rng.uniform(6, 13) + rng.uniform(0, 6)) * smooth(0, 0.15, s)
        p[:, 1] = TOP + y - bend * np.maximum(s, 0) ** 2 + 0.008 * np.sin(np.maximum(s, 0) * 9 + at)
        rebar(iron, p, rng.uniform(0.0075, 0.0105), 5, False, 0.2)

    for x in np.arange(SKY[0] - 1.45, SKY[0] + 1.5, 0.24):
        for side in (-1, 1):
            if rng.random() < 0.78:
                bar(1, x + rng.uniform(-0.03, 0.03), side, rng.choice([0.12, 0.22, 0.38, 0.62, 0.95]) * rng.uniform(0.8, 1.2), rng.uniform(-0.05, 0.65), 0.060)
    for z_ in np.arange(SKY[1] - 1.12, SKY[1] + 1.15, 0.24):
        for side in (-1, 1):
            if rng.random() < 0.78:
                bar(0, z_ + rng.uniform(-0.03, 0.03), side, rng.choice([0.14, 0.24, 0.42, 0.70, 1.05]) * rng.uniform(0.8, 1.2), rng.uniform(-0.05, 0.55), 0.078)
    # Two bars still cross from side to side, bowed by the fall.
    s = np.linspace(-1, 1, 15)
    rebar(iron, np.stack([SKY[0] - 0.62 + 0.06 * s, TOP + 0.07 - 0.30 * (1 - s ** 2) + 0.02 * np.sin(s * 9), SKY[1] + s * 1.42], 1), 0.0095, 6, False)
    rebar(iron, np.stack([SKY[0] + s * 1.80, TOP + 0.085 - 0.16 * (1 - s ** 2), SKY[1] + 0.52 + 0.10 * s ** 2], 1), 0.0095, 6, False)
    # Bars bared in the ceiling where the plaster shed, and rust that stained what is left.
    for e in SHED[:3] + SHED[4:5]:
        for k in (-1, 1):
            q = np.linspace(-1, 1, 7) * e[2] * 0.75
            rebar(iron, np.stack([e[0] + q, TOP - 0.002 - 0.012 * np.cos(q * 5) * (k > 0), np.full(7, e[1] + k * 0.11) + 0.004 * np.sin(q * 20)], 1), 0.0072, 5, False)
    for a, n, long in ((0.5, 24, 0.75), (1.9, 30, 1.05), (3.6, 30, 0.95), (4.5, 18, 0.7), (5.4, 28, 1.0)):
        x, z_ = rim(a, 0.02)
        hair_roots(roots, (x, TOP + 0.12, z_), n // 6, long, rng, 0.05)
        hair_roots(roots, (x, TOP + 0.12, z_), n * 2, long * 0.9, rng, 0.10, near=False)
    # Roofing felt, tar on jute: it did not break, it tore, and hangs over the edge in tongues.
    for a, wide, drop in ((0.15, 0.42, 0.34), (0.75, 0.22, 0.18), (1.45, 0.50, 0.26), (2.05, 0.30, 0.42), (2.95, 0.55, 0.30), (3.75, 0.26, 0.16), (4.25, 0.44, 0.38), (4.95, 0.30, 0.22), (5.65, 0.60, 0.30)):
        felt(roots, rim(a, 0.0), rim(a, 0.16), wide, drop, rng)
    # Battens the ceiling was nailed to, and laths across them, snapped where the plaster went.
    timbers = Pile()
    for i in range(34):
        a = rng.uniform(0, 2 * math.pi)
        big = i % 7 == 0
        x, z_ = rim(a, rng.uniform(0.24, 0.34))
        d = unit(np.array((SKY[0] - x, 0, SKY[1] - z_)) + (rng.normal(0, 0.8), rng.normal(-0.10, 0.10) * (1 if big else 1.6), rng.normal(0, 0.8)))
        n_ = rng.uniform(0.25, 0.75) if big else rng.uniform(0.14, 0.42)
        p0 = np.array((x, TOP - 0.004, z_))
        timber(timbers, p0 - d * 0.12, p0 + d * n_, 0.046 if big else 0.028, 0.030 if big else 0.0065, float(rng.random()), rng, torn=(False, True), long=0.09)
    # Woody roots that crossed the opening's lip looking for water.
    for a, long in ((1.2, 1.0), (3.2, 0.9), (5.0, 1.1), (4.1, 0.7)):
        x, z_ = rim(a, 0.25)
        q = np.array((x, TOP + 0.22, z_))
        d = unit(np.array((SKY[0] - x, 0.0, SKY[1] - z_)))
        p, turn = [q], np.zeros(3)
        for j in range(26):
            turn = turn * 0.6 + rng.normal(0, 0.42, 3)
            down = -0.15 if j < 6 else -1.0
            d = unit(d * 0.72 + 0.5 * turn + np.array((0, down * 0.45, 0)))
            p.append(p[-1] + d * long / 22)
        tube(roots, p, 0.013 * np.linspace(1, 0.12, 27) * (1 + 0.15 * np.sin(np.arange(27) * 1.7)), 7, (ROOT[0] * 0.55, ROOT[1] * 0.55, ROOT[2] * 0.55, 0), (0.95, 0), wob=0.45)
    obs = cut("lid", "stone", plaster) + [make("bars", [("iron", iron)]), make("roots", [("iron", roots)]), make("laths", [("wood", timbers)])]
    export(os.path.join(OUT, "lid.glb"), obs)


# ---------------------------------------------------------------- the stairs

STEPS, BOTTOM, HEAD = 16, 4.5, 0.25
RUN = (BOTTOM - HEAD) / STEPS
RISE = UP / STEPS
LEFT, RIGHT = 6.1, 7.9
NO_STEEL = {1, 4, 5, 9, 12}      # steps that lost their nosing,
SNAPPED = {3: (0.0, 1.05), 7: (0.62, 1.8), 10: (0.0, 0.70), 14: (0.35, 1.8)}      # those that kept a length of it (from, to, across the step),
SPRUNG = 8                       # and one that is letting go


def tread_wear(x):
    """Two lines of feet: up on the right, down by the rail."""
    return 0.0125 * np.exp(-((x - 6.72) / 0.20) ** 2) + 0.0100 * np.exp(-((x - 7.38) / 0.24) ** 2)


def build_stairs():
    stone, iron, wood, grit = Pile(), Pile(), Pile(), Pile()
    rng = np.random.default_rng(1600)
    xs = np.linspace(LEFT - 0.03, RIGHT + 0.03, 92)
    for i in range(STEPS + 1):
        z0, y0, y1 = BOTTOM - RUN * i, RISE * i - 0.03, RISE * (i + 1) - 0.03
        z1 = z0 - RUN
        if i == STEPS:                      # the edge of the landing, two fingers up
            y0, y1, z1 = UP - 0.034, UP, z0 - 0.13
        kept = SNAPPED.get(i, (0.0, 1.8))
        steel = i not in NO_STEEL
        under = np.where((xs - LEFT > kept[0] + 0.02) & (xs - LEFT < kept[1] - 0.02), 1.0, 0.0) if steel else 0.0 * xs
        w = tread_wear(xs) * (0.8 + 0.4 * rng.random()) * (1.0 - 0.55 * under)
        high = y1 - y0
        # Corners go first, then wherever something heavy was dragged.
        cx, _ = cells(xs + 0.02 * perlin(xs * 13, xs * 0, 30 + i), xs * 0 + i, 0.10, 40 + i)
        chip = np.maximum(0, perlin(cx * 31, cx * 0 + i * 3.1, 50 + i) - (0.02 + 0.55 * under)) * (0.066 - 0.042 * under)
        chip += (0.004 + 0.004 * perlin(xs * 40, xs * 0, 60 + i)) * (chip > 0)
        n2 = lambda f, s: perlin(xs * f, xs * 0 + i * 1.7, s)
        prof = [(z0 + 0.001 * n2(9, 70), np.full_like(xs, y0 - 0.006), 0.30, 0.0), (z0 + 0.002 * n2(9, 71), np.full_like(xs, y0 + high * 0.12), 0.62, 0.0), (z0 + 0.0022 * n2(9, 72), np.full_like(xs, y0 + high * 0.5), 0.85, 0.0),
                (z0 + 0.002 * n2(9, 73) - chip * 0.35, y1 - 0.036 - chip * 0.9, 0.85, 0.5), (z0 + 0.010 - chip * 0.9, y1 - 0.030 - chip * 0.55, 0.92, 1.0), (z0 + 0.012 - chip * 1.2, y1 - 0.010 - w * 0.9 - chip * 0.55, 1.0, 1.0),
                (z0 + 0.006 - w * 0.4 - chip * 1.35, y1 - 0.0022 - w - chip * 0.30, 1.0, 1.0), (z0 - 0.006 - w * 0.6 - chip * 1.6, y1 - w * 0.98, 1.0, 0.6), (np.minimum(z0 - 0.050, z0 - 0.012 - chip * 1.9), y1 - w * 0.75, 1.0, 0.0),
                (z0 - RUN * 0.55 if i < STEPS else z0 - 0.08, y1 - w * 0.30 + 0.0012 * n2(5, 74), 0.95, 0.0), (z1 + 0.02, y1 + 0.001 * n2(7, 75), 0.62, 0.0), (z1 - 0.004, y1 + 0.004, 0.25, 0.0)]
        v = np.stack([np.stack([xs, np.broadcast_to(y, xs.shape), np.broadcast_to(z, xs.shape)], 1) for z, y, _, _ in prof], 1)
        k = len(prof)
        c = np.zeros((len(xs), k, 4))
        c[..., 0], c[..., 3] = 0.12 + 0.05 * i, CONCRETE
        for j, p in enumerate(prof):
            c[:, j, 1] = p[3] * np.minimum(1, chip / 0.006)
            c[:, j, 2] = p[2] * (1 - 0.55 * np.exp(-np.minimum(xs - LEFT, RIGHT - xs).clip(0) / 0.05))
        if steel:
            sunk = under * ((xs > LEFT + 0.07) & (xs < RIGHT - 0.07))
            v[:, 4:8, 1] -= 0.0050 * sunk[:, None]
            v[:, 3:7, 2] -= 0.0050 * sunk[:, None]
        silt = np.maximum(0, 0.010 + 0.016 * fbm(xs, xs * 0 + i * 2.3, 3.1, 3, 77) + 0.020 * np.exp(-np.minimum(xs - LEFT, RIGHT - xs).clip(0) / 0.13))
        v[:, -2, 2] += 0.018 + silt * 0.9
        v[:, -1, 1] += silt
        idx = np.arange(len(xs) * k).reshape(len(xs), k)
        a, b, e, d = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()
        split(stone, v.reshape(-1, 3), np.vstack([np.stack([a, b, e], 1), np.stack([a, e, d], 1)]), c.reshape(-1, 4), 34)
        if steel:
            nosing(iron, i, z0, y1, rng, kept)
        # Grit in the corners, and what came down from the ceiling.
        if i < STEPS:
            litter_step(grit, i, y1, z0, z1, rng)
    # A painted band up both walls, kicked and swollen.
    for wall, face in ((0, Face((LEFT, 0, 0), (0, 1, 0), (0, 0, 1))), (1, Face((RIGHT, 0, 0), (0, 0, 1), (0, 1, 0)))):
        g = 0.006
        ys, zs = np.arange(-0.05, 3.62, g, dtype=np.float32), np.arange(0.10, 4.52, g, dtype=np.float32)
        P, Q = np.meshgrid(ys, zs, indexing="ij")
        line = (BOTTOM - Q) / RUN * RISE
        F = np.minimum(np.minimum(line + 0.335 - P, P - (line - 0.12)), np.minimum(Q - 0.13, 4.50 - Q))
        F = np.minimum(F, 0.07 - 0.20 * smooth(0.25, 0.75, fbm(P * 1.0, Q, 1.7, 3, 81 + wall)) - 0.05 * fbm(P, Q, 9, 3, 83 + wall))
        L = dict(NEAR, tol=0.004, ring=0.014, grid=0.16, rows=2, small=0.002)
        FF, o = (F, (ys[0], zs[0])) if wall == 0 else (F.T, (zs[0], ys[0]))
        flat(stone, face, FF, o, lambda p: 0.013 + 0.0014 * fbm(p[:, 0], p[:, 1], 4, 2, 85), L, (0.62, 0.0, 0.92, PLASTER), g, rows=2, thick=0.014)
        S = np.minimum(F - 0.004, 0.05 + 0.16 * fbm(P, Q, 2.6, 3, 87 + wall))
        S = S if wall == 0 else S.T
        flat(stone, face, S, o, lambda p: 0.0156 + 0.004 * smooth(0.1, 0.7, fbm(p[:, 0], p[:, 1], 5, 2, 89)), dict(L, rows=1), (0.62, 0.0, 0.95, SKIN), g, rows=1, thick=0.0026)
    build_handrail(wood, iron, rng)
    build_guard(wood, iron, rng)
    # The flight's shadow, for a hundredth of its price.
    plain = Pile()
    for i in range(STEPS):
        z0 = BOTTOM - RUN * i
        box(plain, (7.0, RISE * (i + 1) / 2 - 0.022, z0 - RUN / 2 - 0.004), (1.8, RISE * (i + 1), RUN), (0.5, 0, 1, CONCRETE), skip=((0, 1), (0, -1), (1, -1), (2, -1)))
    shade = make("shade", [("stone", plain)])
    # A plank to cap the low wall beside the flight.
    cap = Pile()
    plank(cap, -2.13, 2.13, 0.0, 0.71, rng, y=0.0, wide=0.235, thick=0.030, step=0.3, under=True, cup=-0.0015, kind=PAINTED)
    put(wood, cap, rot(1, math.pi / 2), (8.0, UP + 1.029, 2.375))
    export(os.path.join(OUT, "stairs.glb"), [make("flight", [("stone", stone)]), make("grit", [("stone", grit)]), make("nosings", [("iron", iron)]), make("guard", [("wood", wood)]), shade])


def fallen(side, i):
    """How much of the wall lies on this step at its left (0) or right (1) end, 0..1."""
    return (0.45 * math.exp(-((i - 5.5) / 1.8) ** 2) + 0.7 * math.exp(-((i - 11.5) / 1.6) ** 2), 1.0 * math.exp(-((i - 3.2) / 2.3) ** 2) + 0.55 * math.exp(-((i - 10.5) / 1.7) ** 2))[side]


def litter_step(pile, i, y1, z0, z1, rng):
    """Plaster comes off the walls and lies where it landed: a drift against each wall, higher at the back
    of the tread, and slabs of it that slid until something stopped them. Feet and water keep the middle."""
    for side in (0, 1):
        much = fallen(side, i)
        wall, way = (LEFT, 1.0) if side == 0 else (RIGHT, -1.0)
        reach_ = 0.12 + 0.46 * much
        high = 0.018 + 0.085 * much
        # The drift itself: grit and dust, a height field over half the tread.
        nx, nz = 12, 7
        fx, fz = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, nz), indexing="ij")
        x = wall + way * fx * reach_ * (1 + 0.25 * perlin(fz * 3.1, fz * 0 + i * 1.7 + side, 91))
        z = z1 + 0.002 + fz * (RUN - 0.020) * (0.55 + 0.45 * much)
        cx, cz = cells(x, z, 0.045, 92 + i)
        lump = 0.010 * perlin(cx * 31, cz * 37, 93 + i) + 0.006 * perlin(x * 60, z * 60, 94)
        y = y1 - 0.004 + (high * (1 - fx) ** 1.3 * (1 - 0.75 * fz) + lump * (0.35 + much)) * np.clip(4 * (1 - fx), 0, 1) * np.clip(5 * (1 - fz), 0, 1)
        idx = np.arange(nx * nz).reshape(nx, nz)
        a, b, c, d = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()
        t = np.vstack([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
        v = np.stack([x, y, z], 2).reshape(-1, 3)
        w = v[t]
        if np.cross(w[:, 1] - w[:, 0], w[:, 2] - w[:, 0])[:, 1].sum() < 0:
            t = t[:, [0, 2, 1]]
        split(pile, v, t, np.tile((0.35, 0.8, 0.70, PLASTER), (len(v), 1)), 45)
        for _ in range(int(5 + 26 * much)):
            f = min(1.35, abs(rng.normal(0, 0.55)))
            q = np.array((wall + way * (0.012 + f * reach_), 0, z1 + rng.uniform(0.012, RUN - 0.02)))
            top = high * max(0, 1 - f) ** 1.3 * (1 - 0.75 * (q[2] - z1) / RUN)
            size = float(np.clip(0.0085 * math.exp(rng.normal(0, 0.6)), 0.004, 0.036))
            if size > 0.016:
                rock(pile, (q[0], y1 + top - 0.003, q[2]), size, rng, 1)
            else:
                crumb(pile, (q[0], y1 + top - 0.002, q[2]), size, rng)
        # Plates of plaster with their paint still on, lying as they slid.
        for _ in range(rng.binomial(3, min(1, 0.15 + 0.7 * much))):
            size = rng.uniform(0.06, 0.17)
            piece = scale_of_plaster(size, rng)
            f = rng.uniform(0.1, 0.9)
            lean = rng.uniform(0.05, 0.55) * way
            at = (wall + way * (size * 0.45 + f * reach_ * 0.6), y1 + 0.010 + high * (1 - f) * 0.7 + abs(math.sin(lean)) * size * 0.32, z1 + RUN * rng.uniform(0.35, 0.70))
            put(pile, piece, rot(2, -lean) @ rot(0, rng.normal(0, 0.22)) @ rot(1, rng.uniform(0, 6.3)), at)


def scale_of_plaster(size, rng):
    """One plate off the wall: brown coat below, skim and paint on top, broken edges."""
    out = Pile()
    n = rng.integers(7, 11)
    a = np.sort(np.arange(n) + rng.uniform(-0.35, 0.35, n)) * 2 * math.pi / n
    r = size * 0.5 * rng.uniform(0.62, 1.1, n)
    q = np.stack([np.cos(a) * r, np.sin(a) * r * rng.uniform(0.6, 0.95)], 1)
    own, thick, up = float(rng.random()), rng.uniform(0.008, 0.016), rng.random() < 0.7
    ring = lambda k, y: np.stack([q[:, 0] * k, np.full(n, y) + 0.0012 * rng.normal(0, 1, n), q[:, 1] * k], 1)
    v = np.vstack([ring(0.93, 0), ring(1.0, thick * 0.4), ring(0.985, thick), ring(0.96, thick), [[0, 0, 0]], [[0, thick + 0.0015, 0]]])
    j = np.arange(n)
    k = (j + 1) % n
    t = [(0 * n + j, 1 * n + j, 1 * n + k), (0 * n + j, 1 * n + k, 0 * n + k), (1 * n + j, 2 * n + j, 2 * n + k), (1 * n + j, 2 * n + k, 1 * n + k), (2 * n + j, 3 * n + j, 3 * n + k), (2 * n + j, 3 * n + k, 2 * n + k)]
    t = np.vstack([np.stack([np.broadcast_to(z, n) for z in f], 1) for f in t] + [np.stack([3 * n + j, np.full(n, 4 * n + 1), 3 * n + k], 1), np.stack([j, k, np.full(n, 4 * n)], 1)])
    w = v[t]
    if np.sum(np.cross(w[:, 1] - w[:, 0], w[:, 2] - w[:, 0]) * (w.mean(1) - (0, thick / 2, 0))) < 0:
        t = t[:, [0, 2, 1]]
    c = np.tile((own, 1.0, 0.9, PLASTER), (len(v), 1))
    c[3 * n:4 * n] = c[4 * n + 1] = (own, 0.0, 1.0, SKIN)
    if not up:
        v = v * (1, -1, 1) + (0, thick, 0)
        t = t[:, [0, 2, 1]]
    split(out, v, t, c, 40)
    return out


def nosing(pile, i, z0, y1, rng, kept=(0.0, 1.8)):
    """An angle of ribbed steel let into the edge: bright where feet go, rust where they do not."""
    x0, x1 = LEFT + max(kept[0], 0.055 + rng.uniform(0, 0.02)), LEFT + min(kept[1], 1.745 - rng.uniform(0, 0.02))
    xs = np.linspace(x0, x1, max(5, int((x1 - x0) * 8.5)))
    # (z, y) from the foot of the front leaf round to the back of the top one, with three grooves.
    prof = [(0.0125, -0.0290), (0.0155, -0.0280), (0.0155, -0.0020), (0.0130, 0.0012), (0.0085, 0.0022), (0.0040, 0.0022), (0.0030, 0.0006), (0.0010, 0.0006), (0.0000, 0.0022), (-0.0060, 0.0022), (-0.0070, 0.0006), (-0.0090, 0.0006),
            (-0.0100, 0.0022), (-0.0160, 0.0022), (-0.0170, 0.0006), (-0.0190, 0.0006), (-0.0200, 0.0022), (-0.0265, 0.0020), (-0.0275, -0.0030)]
    w = tread_wear(xs)
    lift = np.zeros_like(xs)
    if i == SPRUNG:
        lift = 0.030 * np.maximum(0, (xs - 7.30) / 0.5) ** 1.8
    if i == 13:
        lift = 0.010 * np.maximum(0, (6.55 - xs) / 0.4) ** 1.5
    if kept[0] > 0:         # torn off: the end that is left curls up
        lift = lift + 0.022 * np.maximum(0, 1 - (xs - x0) / 0.24) ** 2
    if kept[1] < 1.8:
        lift = lift + 0.018 * np.maximum(0, 1 - (x1 - xs) / 0.20) ** 2
    worn = np.clip(w / 0.0115, 0, 1)
    v, n_, c, u = [], [], [], []
    for j, (z, y) in enumerate(prof):
        shine = worn * (1.0 if 2 <= j <= 17 and y > 0.0 else 0.35)
        yy = y1 + y - w * 0.45 * (1 if j > 1 else 0.3) + lift * (1 + 6 * (z + 0.0275)) - 0.0008 * worn * (y > 0.001)
        v.append(np.stack([xs, yy, z0 + z - w * 0.12 + 0 * xs], 1))
        dark = 0.45 if y < 0.001 and 5 < j < 17 else 1.0
        c.append(np.stack([0.16 * dark + 0 * xs, 0.155 * dark + 0 * xs, 0.145 * dark + 0 * xs, np.clip(0.98 - 0.72 * shine + 0.12 * (dark < 1), 0.03, 1)], 1))
        u.append(np.stack([0.62 - 0.36 * shine, 0.9 * np.ones_like(xs)], 1))
    v = np.stack(v, 1)
    k = len(prof)
    idx = np.arange(len(xs) * k).reshape(len(xs), k)
    a, b, e, d = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()
    hard(pile, v.reshape(-1, 3), np.vstack([np.stack([a, b, e], 1), np.stack([a, e, d], 1)]), np.stack(c, 1).reshape(-1, 4), np.stack(u, 1).reshape(-1, 2), 30)
    for s, col in ((0, -1), (len(xs) - 1, 1)):
        q = v[s]
        t = [(0, m, m + 1) for m in range(1, k - 1)]
        pile.add(q, (col, 0, 0), t if col < 0 else [(a_, c_, b_) for a_, b_, c_ in t], (*RUST, 1.0), (0.9, 0.2))
    for j, x in enumerate(np.linspace(x0 + 0.06, x1 - 0.06, 6)):
        if rng.random() < 0.12 or (i == SPRUNG and j == 5):
            continue
        y = float(np.interp(x, xs, y1 - w * 0.45 + lift)) + 0.0024
        screw(pile, (x, y, z0 - 0.013 - float(np.interp(x, xs, w)) * 0.12), (0, 1, 0), 0.0052, rng, float(np.interp(x, xs, worn)))


def hard(pile, V, T, col, uv, angle):
    """split() that keeps the numbers in the first UV."""
    tmp = Pile()
    both = np.concatenate([col, uv], 1)
    q = V[T]
    fn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    un = fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    lim = math.cos(math.radians(angle))
    round_ = [[] for _ in V]
    for i, t in enumerate(T.tolist()):
        for a in t:
            round_[a].append(i)
    made, v, n, c, t2 = {}, [], [], [], []
    for i, t in enumerate(T.tolist()):
        tri = []
        for a in t:
            nn = unit(fn[[f for f in round_[a] if un[f] @ un[i] > lim]].sum(0))
            key = (a, tuple(np.round(nn, 2)))
            if key not in made:
                made[key] = len(v)
                v.append(V[a])
                n.append(nn)
                c.append(both[a])
            tri.append(made[key])
        t2.append(tri)
    c = np.array(c)
    pile.add(np.array(v), np.array(n), np.array(t2), c[:, :4], c[:, 4:])


def screw(pile, at, up, r, rng, bright=0.0):
    """A slotted screw head, turned however the last man left it."""
    ax = basis(unit(np.cross(up, (0.3, 0.2, 0.9))), up)
    a = np.arange(10) * 2 * math.pi / 10
    turn = rng.uniform(0, math.pi)
    colour = (0.17, 0.165, 0.15, 0.95 - 0.6 * bright)
    at, up = np.array(at, float), unit(up)
    ring = lambda rr, h: at + up * h + (np.cos(a)[:, None] * ax[:, 0] + np.sin(a)[:, None] * ax[:, 2]) * rr
    v = np.vstack([ring(r, 0), ring(r * 0.82, r * 0.22), [at + up * r * 0.27]])
    t = []
    for k in range(10):
        j = (k + 1) % 10
        t += [(k, j, k + 10), (j, j + 10, k + 10), (k + 10, j + 10, 20)]
    n = np.vstack([unit(ring(r, 0) - at + up * r), np.tile(up, (11, 1))])
    q = v[np.array(t)]
    if np.cross(q[0, 1] - q[0, 0], q[0, 2] - q[0, 0]) @ up < 0:
        t = [(x, z, y) for x, y, z in t]
    pile.add(v, n, t, colour, (0.5, 0.9))
    d, s = math.cos(turn) * ax[:, 0] + math.sin(turn) * ax[:, 2], -math.sin(turn) * ax[:, 0] + math.cos(turn) * ax[:, 2]
    q = np.array([at + up * r * 0.285 + d * r * 0.8 * m + s * r * 0.11 * l for m, l in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    t = [(0, 1, 2), (0, 2, 3)]
    if np.cross(q[1] - q[0], q[2] - q[0]) @ up < 0:
        t = [(0, 2, 1), (0, 3, 2)]
    pile.add(q, up, t, (0.010, 0.009, 0.008, 0.0), (0.95, 0))


# The section of the rail: a mopstick, round on top, flat underneath with a groove for the thumb.
SECTION = [(0.0, 0.0270), (0.0105, 0.0250), (0.0190, 0.0190), (0.0240, 0.0100), (0.0250, 0.0), (0.0235, -0.0080), (0.0195, -0.0125), (0.0195, -0.0170), (0.0160, -0.0225), (0.0080, -0.0235)]
SECTION = SECTION + [(-x, y) for x, y in SECTION[:0:-1]]


def rail(pile, path, own, rng, torn=(False, False), wear=None, cap=(True, True)):
    path = np.asarray(path, float)
    d = unit(np.gradient(path, axis=0))
    sec = np.array(SECTION)
    m = len(sec)
    v, c, u = [], [], []
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    for i in range(len(path)):
        side = unit(np.cross(d[i], (0, 1, 0)))
        up = np.cross(side, d[i])
        s = sec * (1 + 0.012 * perlin(np.arange(m) * 0.7, np.arange(m) * 0 + along[i] * 3.0, 21))[:, None]
        # Fifty years of palms before the end: flattened a little on top.
        s[:, 1] = np.where(s[:, 1] > 0.02, s[:, 1] - 0.0016, s[:, 1])
        v.append(path[i] + side * s[:, :1] + up * s[:, 1:2])
        w = 1.0 if wear is None else wear(along[i] / along[-1])
        # g holds how polished: most on top and on the side away from the wall.
        g = np.clip(smooth(-0.010, 0.018, sec[:, 1]) * (0.72 + 0.28 * np.sign(sec[:, 0]) * (path[0][0] < 7)), 0, 1) * w
        c.append(np.stack([np.full(m, own), g, np.where(sec[:, 1] < -0.012, 0.55, 1.0), np.full(m, RAIL)], 1))
        u.append(np.stack([np.full(m, along[i]), np.arctan2(sec[:, 0], sec[:, 1]) * 0.028], 1))
    v = np.stack(v)
    n = len(path)
    idx = np.arange(n * m).reshape(n, m)
    a, b, e, f = idx[:-1].ravel(), idx[1:].ravel(), np.roll(idx, -1, 1)[1:].ravel(), np.roll(idx, -1, 1)[:-1].ravel()
    T = np.vstack([np.stack([a, b, e], 1), np.stack([a, e, f], 1)])
    V = v.reshape(-1, 3)
    q = V[T]
    fn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    if np.sum(fn * (q.mean(1) - np.tile(np.repeat(path[:-1], m, 0), (2, 1)))) < 0:
        T = T[:, [0, 2, 1]]
    # The seam of the unrolled scan runs along the flat underneath.
    hard(pile, V, T, np.vstack(c), np.vstack(u), 40)
    for e_, i, way in ((0, 0, -1), (1, n - 1, 1)):
        if torn[e_]:
            splinters(pile, path[i], d[i] * way, np.cross(unit(np.cross(d[i], (0, 1, 0))), d[i]), 0.040, 0.040, own, rng, BOARD, 0.14, along[i])
        elif cap[e_]:
            t = [(0, k, k + 1) for k in range(1, m - 1)]
            qq = v[i]
            if np.cross(qq[1] - qq[0], qq[2] - qq[0]) @ (d[i] * way) < 0:
                t = [(x, z, y) for x, y, z in t]
            pile.add(qq, d[i] * way, t, (own, 0.1, 0.8, RAIL), sec)


def bracket(pile, at, wall, rng, loose=0.0):
    """Cast iron: a round plate on the wall, an arm that swings out and up, a saddle under the rail."""
    at = np.array(at, float)
    out = np.array((1.0 if wall < at[0] else -1.0, 0, 0))
    foot = np.array((wall + out[0] * loose, at[1] - 0.085 - loose * 0.8, at[2]))
    paint = (0.060, 0.064, 0.058, 0.62)
    for r0, r1, x0, x1 in ((0.034, 0.034, 0.0, 0.005), (0.034, 0.029, 0.005, 0.0085), (0.029, 0.013, 0.0085, 0.0100)):
        tube(pile, [foot + out * x0, foot + out * x1], [r0, r1], 18, paint, (0.62, 0.35), cap=x1 > 0.009)
    for a in (0.7, 0.7 + math.pi):
        screw(pile, foot + out * 0.0086 + (0, math.cos(a) * 0.022, math.sin(a) * 0.022), out, 0.0048, rng)
    f = np.linspace(0, 1, 11)
    reach_ = abs(at[0] - foot[0])
    arm = np.stack([foot[0] + out[0] * (0.006 + (reach_ - 0.006) * np.sin(f * math.pi / 2) ** 1.1), foot[1] + (at[1] - 0.030 - foot[1]) * (1 - np.cos(f * math.pi / 2)) ** 1.25, np.full(11, at[2])], 1)
    tube(pile, arm, 0.0082 - 0.0016 * np.sin(f * math.pi), 10, paint, (0.62, 0.35))
    slope = unit(np.array((0, RISE, -RUN)))
    ax = basis(slope)
    box(pile, arm[-1] + (0, 0.004, 0), (0.105, 0.0042, 0.026), paint, (0.62, 0.35), turn=ax)
    for s in (-1, 1):
        screw(pile, arm[-1] + slope * 0.036 * s - ax[:, 1] * -0.0018 + ax[:, 1] * -0.0002, -ax[:, 1], 0.0042, rng)


def build_handrail(wood, iron, rng):
    """Up the left wall: a steel tube, painted once a year, worn through on top by hands, then rust. A piece
    of the roof hit it half way up: it is bent out of line there, and its bracket is out of the wall."""
    x = LEFT + 0.078
    y = lambda z: (BOTTOM - z) / RUN * RISE + 0.92
    z = np.concatenate([[4.86, 4.80, 4.70], np.linspace(4.58, 0.34, 58), [0.26, 0.18, 0.08, 0.0, -0.06]])
    p = np.stack([np.full(len(z), x), np.where(z > 4.6, y(4.60) + 0.004, np.where(z < 0.3, y(0.30) + 0.02, y(z))), z], 1)
    p[0, 0] -= 0.055            # both ends turn in to the wall
    p[1, 0] -= 0.012
    p[-1, 0] -= 0.055
    p[-2, 0] -= 0.012
    hit = np.exp(-(np.abs(z - 2.02) / 0.34) ** 1.6)
    p[:, 0] += 0.085 * hit
    p[:, 1] -= 0.115 * hit + 0.010 * np.sin(z * 2.1)
    ring = 14
    a_ = np.arange(ring) * 2 * math.pi / ring
    d = unit(np.gradient(p, axis=0))
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    v, c, u = [], [], []
    for i in range(len(p)):
        side = unit(np.cross(d[i], (0, 1, 0)))
        up = np.cross(side, d[i])
        # Dented where it was struck, swollen with scale underneath.
        dent = 1 - 0.30 * hit[i] ** 3 * np.clip(np.sin(a_), 0, 1) ** 2
        scab = 1 + 0.045 * np.clip(perlin(np.cos(a_) * 1.5 + 3, np.sin(a_) * 1.5 + along[i] * 9, 31) + 0.25 * -np.sin(a_), 0, 1)
        r = 0.0212 * dent * scab
        v.append(p[i] + (np.cos(a_)[:, None] * side + np.sin(a_)[:, None] * up) * r[:, None])
        held = smooth(0.05, 0.75, np.sin(a_) + 0.35 * np.cos(a_))          # where palms ran: on top, on the open side
        rust = np.clip(0.50 + 0.42 * held + 0.35 * hit[i] - 0.16 * smooth(0.2, 0.9, -np.sin(a_)) + 0.25 * perlin(np.full(ring, along[i] * 1.7), a_ * 0.4, 32), 0.2, 1)
        c.append(np.stack([np.full(ring, 0.105), np.full(ring, 0.118), np.full(ring, 0.098), rust], 1))
        u.append(np.stack([0.62 - 0.22 * held, np.full(ring, 0.3)], 1))
    idx = np.arange(len(p) * ring).reshape(len(p), ring)
    a, b, e, f = idx[:-1].ravel(), idx[1:].ravel(), np.roll(idx, -1, 1)[1:].ravel(), np.roll(idx, -1, 1)[:-1].ravel()
    T = np.vstack([np.stack([a, b, e], 1), np.stack([a, e, f], 1)])
    V = np.vstack(v)
    q = V[T]
    fn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    if np.sum(fn * (q.mean(1) - np.tile(np.repeat(p[:-1], ring, 0), (2, 1)))) < 0:
        T = T[:, [0, 2, 1]]
    hard(iron, V, T, np.vstack(c), np.vstack(u), 60)
    for zz, loose in ((4.30, 0.0), (3.35, 0.0), (2.30, 0.070), (1.35, 0.0), (0.50, 0.0)):
        i = int(np.argmin(np.abs(p[:, 2] - zz)))
        bracket(iron, p[i], LEFT, rng, loose)


def build_guard(wood, iron, rng):
    """The boarded guard at the head of the well: posts, rails, tongue and groove, one board out."""
    for x in (6.10, 7.0, 7.94):
        timber(wood, (x, UP - 0.02, 4.6), (x + rng.normal(0, 0.004), UP + 1.0, 4.6), 0.082, 0.082, float(rng.random()), rng, kind=PAINTED)
    p = np.stack([np.linspace(6.02, 8.02, 9), UP + 1.02 + 0.003 * np.sin(np.arange(9)), np.full(9, 4.6)], 1)
    rail(wood, p, 0.55, rng, wear=lambda f: 0.35)
    for y in (UP + 0.10, UP + 0.93):
        timber(wood, (6.05, y, 4.6), (7.99, y, 4.6), 0.040, 0.085, float(rng.random()), rng, kind=PAINTED)
    x = 6.16
    while x < 7.92:
        w = 0.092
        if not (6.93 < x < 7.07 or 7.32 < x < 7.45):
            y0, y1 = UP + 0.13 - rng.uniform(0, 0.05), UP + 0.95
            piece = Pile()
            broken = 7.45 <= x < 7.55
            plank(piece, 0, (y1 - y0) * (0.55 if broken else 1), 0, float(rng.random()), rng, y=0, wide=w, thick=0.016, step=0.3, under=True, cup=rng.uniform(-0.002, 0.002), kind=PAINTED, torn=(False, broken))
            lean = rng.normal(0, 0.005)
            turn = np.stack([(lean, 1, 0), (0, 0, -1), (-1, lean, 0)], 1)
            put(wood, piece, turn, (x, y0, 4.576 + rng.uniform(-0.002, 0.002)))
        x += w + 0.002


# ---------------------------------------------------------------- what came down

def heap_at(r, high):
    """How deep the grit lies this far out from the middle of a heap (1 = its edge)."""
    return high * 0.75 * (1 - float(smooth(0, 1, r)))


def build_balcony():
    """The rail over the lobby: flat steel, welded in 1964, painted green until it mattered to nobody.
    A slab of the roof slid against it by the heap: posts lean out there, pickets are gone or bent.
    And the edge of the slab under it, the way the lobby sees it."""
    iron, stone, wood = Pile(), Pile(), Pile()
    rng = np.random.default_rng(1964)
    paint = lambda: (0.055, 0.066, 0.050, float(np.clip(rng.normal(0.60, 0.13), 0.35, 0.95)))
    hit = lambda x: math.exp(-(abs(x - 5.35) / 0.62) ** 2)
    out = lambda x, y: 8.0 + 0.23 * hit(x) * ((y - UP) / 1.0) ** 1.3 + 0.006 * math.sin(x * 1.9)
    low = lambda x, y: y - 0.075 * hit(x) * (y - UP)

    def stick(pts, w, h, colour, uv=(0.62, 0.35)):
        """A square bar through some points."""
        pts = np.array(pts, float)
        for a, b in zip(pts[:-1], pts[1:]):
            d = b - a
            box(iron, (a + b) / 2, (np.linalg.norm(d) + 0.002, h, w), colour, uv, turn=basis(d, (0, 0, 1) if abs(unit(d)[1]) > 0.8 else (0, 1, 0)))

    xs = np.linspace(0.12, 8.98, 62)
    for y, w, h in ((1.000, 0.045, 0.008), (0.895, 0.032, 0.008), (0.115, 0.032, 0.008)):
        stick([(x, low(x, UP + y), out(x, UP + y)) for x in xs], w, h, paint())
    posts = np.arange(0.14, 9.0, 1.105)
    for x in posts:
        stick([(x, UP - 0.01, 8.0)] + [(x, low(x, UP + y), out(x, UP + y)) for y in (0.35, 0.7, 1.0)], 0.034, 0.034, paint())
        box(iron, (x, UP + 0.004, 8.0), (0.095, 0.008, 0.095), (*RUST, 0.95), (0.62, 0.3))
        for s in (-1, 1):
            screw(iron, (x + 0.032 * s, UP + 0.008, 8.0 + 0.032), (0, 1, 0), 0.0085, rng)
    x = 0.14
    while x < 8.9:
        x += 0.1105
        if np.min(np.abs(posts - x)) < 0.03 or rng.random() < 0.05 + 0.42 * hit(x):
            continue
        bow, side = rng.normal(0, 0.004) + 0.07 * hit(x) * rng.random(), rng.normal(0, 0.003) + 0.05 * hit(x) * rng.normal()
        loose = rng.random() < 0.04 + 0.25 * hit(x)
        top = 0.62 if loose else 0.895
        stick([(x, UP + 0.115, 8.0), (x + side, low(x, UP + 0.4), out(x, UP + 0.4) + bow), (x + side * (3 if loose else 1), low(x, UP + 0.65), out(x, UP + 0.65) + bow * (2.2 if loose else 1)), (x + (side * 5 if loose else 0), low(x, UP + top), out(x, UP + top) + (bow * 3 if loose else 0))], 0.0125, 0.0125, paint())
    # The wooden grip on top: what is left of it, in lengths, one hanging by a screw.
    for x0, x1, ends in ((0.12, 2.35, (False, True)), (2.42, 4.62, (True, True)), (6.20, 8.98, (True, False))):
        q = np.linspace(x0, x1, max(4, int((x1 - x0) / 0.25)))
        p = np.array([(x, low(x, UP + 1.0) + 0.028, out(x, UP + 1.0)) for x in q])
        rail(wood, p, float(rng.random()), rng, torn=ends, wear=lambda f: 0.75)
    p = np.array([(4.75 + 0.62 * f, low(5.0, UP + 1.0) - 0.02 - 0.50 * f, out(5.0, UP + 1.0) + 0.03 + 0.05 * f) for f in np.linspace(0, 1, 5)])
    rail(wood, p, 0.77, rng, torn=(True, True), wear=lambda f: 0.6)
    # The slab's edge: a drip mould, plaster off it in lengths, steel bared, lime hanging where it drips.
    g = 0.008
    X, Y = np.meshgrid(np.arange(0.08, 9.02, g, dtype=np.float32), np.arange(2.90, 3.225, g, dtype=np.float32), indexing="ij")
    whole = np.minimum(np.minimum(X - 0.10, 8.98 - X), np.minimum(Y - 2.985, 3.196 - Y))
    face = Face((0, 0, 8.098), (1, 0, 0), (0, 1, 0))
    L = dict(NEAR, tol=0.006, ring=0.02, grid=0.16, rows=1, small=0.002)
    flat(stone, face, whole + 0.004, (0.08, 2.90), lambda p: 0.004 + lumps(p, 33, 0.008, 0.004), L, (0.4, 1.0, 0.75, CONCRETE), g)
    lost = 0.16 * fbm(X, Y * 0.6, 1.5, 3, 34) + 0.05 * fbm(X, Y, 9, 2, 35) + 0.10 * np.exp(-((X - 5.35) / 0.7) ** 2) - 0.035
    flat(stone, face, np.minimum(whole + 0.003, -lost), (0.08, 2.90), lambda p: 0.021 + 0.004 * fbm(p[:, 0], p[:, 1], 3, 2, 36), L, (0.55, 0.0, 0.95, PLASTER), g, rows=1, thick=0.017)
    flat(stone, face, np.minimum(whole - 0.004, np.minimum(-lost - 0.012, 0.02 + 0.2 * fbm(X, Y, 2.7, 3, 37))), (0.08, 2.90), lambda p: 0.0245 + 0.006 * smooth(0.1, 0.7, fbm(p[:, 0], p[:, 1], 5, 2, 38)), L, (0.55, 0.0, 1.0, SKIN), g, rows=1, thick=0.003)
    for y in (3.045, 3.14):
        for a, b in ((4.72, 6.05), (1.3, 1.9), (7.4, 7.95)):
            q = np.linspace(a, b, 9)
            rebar(iron, np.stack([q, y + 0.006 * np.sin(q * 7), 8.108 + 0.012 * np.sin((q - a) / (b - a) * math.pi)], 1), 0.0075, 6, False)
    for i in range(70):
        x = rng.uniform(0.2, 8.9)
        n_ = 0.02 + 0.10 * rng.random() ** 3
        tube(stone, [(x, 2.992, 8.105), (x + rng.normal(0, 0.002), 2.992 - n_ * 0.6, 8.106), (x + rng.normal(0, 0.003), 2.992 - n_, 8.106)], [0.0042, 0.0026, 0.0008], 5, (0.8, 0.0, 1.0, PLASTER), (0, 0))
    export(os.path.join(OUT, "balcony.glb"), [make("railing", [("iron", iron), ("wood", wood)]), make("edge", [("stone", stone)])])


def build_rubble():
    stone, iron, wood, small = Pile(), Pile(), Pile(), Pile()
    rng = np.random.default_rng(5500)

    def slab_at(size, thick, seed, turn, at, bars=0):
        put(stone, fragment(size, thick, seed, tol=0.009, grid=0.12, along=0.032), turn, at)
        for k in range(bars):
            # Steel that tore out of its end.
            z = (k - (bars - 1) / 2) * size[1] * 0.42 + rng.uniform(-0.03, 0.03)
            n = rng.uniform(0.12, 0.42)
            s = np.linspace(0, 1, 7)
            way = -1 if (k + seed) % 2 else 1
            p = np.stack([way * (size[0] * 0.40 + s * (n + 0.08)), -thick * 0.2 + rng.uniform(-0.25, 0.25) * s ** 2 * n, z + rng.uniform(-0.3, 0.3) * s ** 2 * n], 1)
            rebar(iron, p @ np.asarray(turn).T + np.array(at), 0.0082, 5, k == 0)

    # West of the hole, against the balcony: the roof came down in four pieces and went no further.
    slab_at((1.10, 0.78), 0.165, 901, rot(1, 0.35) @ rot(2, 0.30) @ rot(0, -0.10), (5.55, UP + 0.27, 7.26), 3)
    slab_at((0.86, 0.60), 0.170, 902, rot(1, -0.70) @ rot(2, -0.14) @ rot(0, 0.12), (4.92, UP + 0.115, 7.42), 2)
    slab_at((0.62, 0.50), 0.130, 903, rot(1, 1.30) @ rot(0, 1.12), (5.98, UP + 0.24, 7.58), 1)
    slab_at((0.50, 0.40), 0.100, 904, rot(1, 2.0) @ rot(2, 0.10) @ rot(0, 0.08), (5.80, UP + 0.048, 6.78), 0)
    # East, in the corner by the apartment.
    slab_at((0.66, 0.46), 0.150, 905, rot(1, 0.12) @ rot(0, -0.42), (9.62, UP + 0.17, 7.68), 2)
    slab_at((0.42, 0.34), 0.110, 906, rot(1, -0.5) @ rot(2, 0.16), (9.18, UP + 0.055, 7.74), 0)
    # And under the lip of the stairs' guard.
    slab_at((0.40, 0.30), 0.090, 907, rot(1, 0.4) @ rot(2, -0.10), (6.62, UP + 0.045, 4.90), 0)
    heaps = [((5.45, 7.30), (0.62, 0.38), 130, 0.20), ((9.60, 7.68), (0.34, 0.18), 50, 0.13), ((6.70, 4.86), (0.40, 0.10), 9, 0.04), ((9.55, 5.0), (0.35, 0.2), 6, 0.02)]
    for (cx, cz), (rx, rz), n, high in heaps:
        for i in range(n):
            a, r = rng.uniform(0, 6.3), math.sqrt(rng.random())
            x, z = cx + math.cos(a) * r * rx * 1.15, cz + math.sin(a) * r * rz * 1.15
            size = float(np.clip(0.028 * math.exp(rng.normal(0, 0.62)), 0.014, 0.105))
            z = min(z, 7.90 - size)
            x = min(x, 10.10 - size)
            rock(stone if size > 0.05 else small, (x, UP + heap_at(r * 0.80, high) - size * 0.2, z), size, rng, 3 if size > 0.085 else 2 if size > 0.03 else 1)
        for i in range(n * 4):
            a, r = rng.uniform(0, 6.3), abs(rng.normal(0, 0.72))
            x, z = cx + math.cos(a) * r * rx * 1.7, cz + math.sin(a) * r * rz * 1.9
            if not (0.15 < x < 10.1 and 4.74 < z < 7.93) or out_of(x, z, HOLE, HALF) < 0.1:
                continue
            crumb(small, (x, UP + (heap_at(r * 1.12, high) if high > 0.1 else 0), z), rng.uniform(0.004, 0.013) if i % 6 else rng.uniform(0.013, 0.024), rng)
    # Grit the heaps lie in: low mounds that take the edge off the boards.
    for (cx, cz), (rx, rz), n, high in heaps[:2]:
        m, k = 72, 14
        a = np.arange(m) * 2 * math.pi / m
        v = np.zeros((m, k, 3))
        for j in range(k):
            f = (j / (k - 1)) ** 0.8
            wob = 1 + 0.22 * fbm(np.cos(a) * 1.3 + cx, np.sin(a) * 1.3 + cz, 1.6, 3, 45)
            x, z = cx + np.cos(a) * f * rx * 1.45 * wob, np.clip(cz + np.sin(a) * f * rz * 1.5 * wob, 4.74, 7.94)
            x = np.minimum(x, 10.12)
            cu, cw = cells(x, z, 0.07, 47)
            rough = 0.016 * perlin(cu * 37, cw * 41, 48) + 0.012 * fbm(x, z, 16, 3, 46)
            v[:, j] = np.stack([x, UP + 0.003 + heap_at(f, high) + rough * min(1, 3 * (1 - f)) - 0.014 * (f > 0.99), z], 1)
        idx = np.arange(m * k).reshape(m, k)
        p, q, e, d = idx[:, :-1].ravel(), np.roll(idx, -1, 0)[:, :-1].ravel(), np.roll(idx, -1, 0)[:, 1:].ravel(), idx[:, 1:].ravel()
        t = np.vstack([np.stack([p, q, e], 1), np.stack([p, e, d], 1)])
        V = v.reshape(-1, 3)
        w = V[t]
        if np.cross(w[:, 1] - w[:, 0], w[:, 2] - w[:, 0])[:, 1].sum() < 0:
            t = t[:, [0, 2, 1]]
        split(stone, V, t, np.tile((0.45, 1.0, 0.72, CONCRETE), (len(V), 1)), 38)
    # A length of roof timber in it, and a board levered up.
    timber(wood, (4.35, UP + 0.05, 6.95), (6.05, UP + 0.46, 7.52), 0.085, 0.115, 0.23, rng, torn=(True, True), long=0.22)
    timber(wood, (9.15, UP + 0.03, 7.45), (10.02, UP + 0.33, 7.80), 0.060, 0.080, 0.81, rng, torn=(True, False), long=0.15)
    export(os.path.join(OUT, "rubble.glb"), [make("heaps", [("stone", stone), ("wood", wood), ("iron", iron)]), make("small", [("stone", small)])])
    # And pieces a hand can lift: each its own object, made at the origin, resting on y 0.
    obs = []
    for i, size in enumerate((0.055, 0.070, 0.048, 0.085, 0.062)):
        p = Pile()
        r2 = np.random.default_rng(5600 + i)
        rock(p, (0, size * 0.12, 0), size, r2, 2)
        obs.append(make("lump_%d" % i, [("stone", p)]))
    export(os.path.join(OUT, "lumps.glb"), obs)


bpy.ops.wm.read_factory_settings(use_empty=True)
for part in A.part.split(","):
    {"floor": build_floor, "lid": build_lid, "nook": build_nook, "stairs": build_stairs, "balcony": build_balcony, "radiator": build_radiator, "tiles": build_tiles, "rubble": build_rubble}[part]()
