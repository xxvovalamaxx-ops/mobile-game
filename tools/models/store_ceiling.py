"""The storeroom's hung ceiling: a straight grid of pressed steel T-bars, 60 by 60 cm, and in it
mineral-fibre tiles. A tile is stiff: dry it lies flat, soaked it bellies a centimetre or two, then
its edge crumbles, it slips off one flange and tips, or it snaps. It never folds. Above it the
dark: joists, the hole in the slab, rock wool.

    blender -b --factory-startup -P tools/models/store_ceiling.py

Writes assets/models/own/store/ceiling.glb where it belongs in the building (Godot metres);
bars, boards and above keep the names DressStore asks for. Also store_tile_diff.jpg and _nor.jpg, the tiles' faces.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh
import numpy as np
from mathutils import Matrix, Vector

import store_kit as kit
import store_tex as tex
from store_goods import atlas
from store_kit import Field, Shape, lerp, smooth, wobble
from store_room import DROP, HOLE, UP, X0, X1, Z0, Z1, move

CELL = 0.6
COLS, ROWS = 7, 9            # x from X0 - 0.1, z from Z0 - 0.05
TILE = 0.595
# Tiles that are gone, tipped (which edge still holds, how steep in radians) or snapped (where the break
# starts and ends along two sides, which part stayed). (column, row) from the north-west corner.
GONE = {(3, 2), (3, 3), (2, 3), (4, 2), (1, 1), (5, 4), (0, 4), (2, 6), (4, 7), (5, 0)}
TIPPED = {(2, 2): ("x0", 0.16), (4, 3): ("x1", 0.24), (3, 4): ("z1", 0.46), (5, 2): ("x1", 0.12), (1, 5): ("x0", 0.20), (3, 1): ("z0", 0.88), (5, 6): ("z1", 0.10), (6, 5): ("x1", 0.15)}
SNAPPED = {(4, 4): (0.62, 0.35, 1), (1, 3): (0.30, 0.55, -1), (2, 5): (0.75, 0.52, 1), (6, 3): (0.40, 0.66, 1), (3, 6): (0.35, 0.20, -1), (4, 1): (0.55, 0.80, 1)}


def cell_at(i, j):
    return X0 - 0.1 + i * CELL, Z0 - 0.05 + j * CELL


def hung(x, z):
    """The grid was levelled with a string. Only round the hole have the wires let go."""
    d = math.hypot((x - HOLE[0]) * 0.8, z - HOLE[1])
    return -0.052 * math.exp(-(d / 0.62) ** 2) * smooth(0.0, 0.5, min(x - X0, X1 - x)) + 0.003 * wobble((x * 0.7, 0, z * 0.7), 1.0, 4)


def tee(bars, points, twist=lambda t: 0.0, web=0.03):
    """A pressed T-bar: 24 mm face, 30 mm web, white once."""
    prof = [(-0.012, 0.0), (0.012, 0.0), (0.012, 0.0012), (0.0008, 0.0014), (0.0008, web), (-0.0008, web), (-0.0008, 0.0014), (-0.012, 0.0012)]
    ps = [Vector(p) for p in points]
    rows, run = [], 0.0
    for k, p in enumerate(ps):
        d = (ps[min(k + 1, len(ps) - 1)] - ps[max(k - 1, 0)]).normalized()
        side = UP.cross(d).normalized() * -1
        top = side.cross(d)
        if top.y < 0:
            top = -top
        a = twist(k / max(1, len(ps) - 1))
        side, top = side * math.cos(a) + top * math.sin(a), top * math.cos(a) - side * math.sin(a)
        if k:
            run += (p - ps[k - 1]).length
        row, q = [], 0.0
        for m, (x, y) in enumerate(prof + prof[:1]):
            if m:
                q += math.hypot(x - prof[m - 1][0], y - prof[m - 1][1])
            w = 0.10 + 0.45 * wobble(p * 1.7, 1.0, 3) + 0.34 * smooth(1.1, 0.2, math.hypot(p.x - HOLE[0], p.z - HOLE[1])) + (0.2 if m in (0, 1, 2, 7) else 0)
            row.append(bars.p(p + side * x + top * y, (run, q + ps[0].x), w))
        rows.append(row)
    bars.strip(rows, flip=True)


def grid(bars, r):
    for i in range(COLS + 1):           # main bars run away from the door
        x, _ = cell_at(i, 0)
        if not X0 < x < X1:
            continue
        run = [Vector((x, DROP + hung(x, z), z)) for z in [min(Z0 + k * 0.2, Z1) for k in range(int((Z1 - Z0) / 0.2) + 2)]]
        near = [k for k, p in enumerate(run) if abs(x - HOLE[0]) < 0.36 and abs(p.z - HOLE[1]) < 0.35]
        if near:                        # one is through: its ends have dropped, straight, from the last wire that holds
            a, b = run[:near[0]], run[near[-1] + 1:]
            a += [a[-1] + Vector((0.004, -0.035, 0.16)), a[-1] + Vector((0.012, -0.105, 0.33))]
            b = [b[0] + Vector((-0.010, -0.060, -0.21)), b[0] + Vector((-0.002, -0.018, -0.10))] + b
            tee(bars, a, lambda t: 0.35 * smooth(0.8, 1.0, t))
            tee(bars, b, lambda t: -0.25 * smooth(0.2, 0.0, t))
        else:
            tee(bars, run)
    for j in range(ROWS + 1):           # cross bars clip in between them
        for i in range(COLS):
            x, z = cell_at(i, j)
            if not (Z0 < z < Z1) or x > X1 - 0.05:
                continue
            a, b = max(x, X0), min(x + CELL, X1)
            free = (i, j) in GONE and (i, j - 1) in GONE
            if free and r.random() < 0.6:
                continue
            slip = 0.0
            if free or ((i, j) in GONE and r.random() < 0.25):          # one end has unclipped: it hangs straight from the other
                slip = r.uniform(0.10, 0.30)
            pts = [Vector((lerp(a, b, t), DROP + 0.0006 + hung(lerp(a, b, t), z) - slip * t * CELL, z)) for t in (0.0, 0.5, 1.0)]
            tee(bars, pts, (lambda t: 0.25) if slip else (lambda t: 0.0), 0.024)
    # The angle screwed to the walls that carries the edge.
    for p, q, d in ((Vector((X0, 0, Z0)), Vector((X1, 0, Z0)), Vector((0, 0, 1))), (Vector((X1, 0, Z1)), Vector((X0, 0, Z1)), Vector((0, 0, -1))),
                    (Vector((X0, 0, Z1)), Vector((X0, 0, Z0)), Vector((1, 0, 0))), (Vector((X1, 0, Z0)), Vector((X1, 0, Z1)), Vector((-1, 0, 0)))):
        rows, n = [], 14
        for k in range(n + 1):
            c = p.lerp(q, k / n) + d * 0.030
            w = 0.18 + 0.45 * wobble(c * 1.3, 1.0, 8)
            y = DROP - 0.001 + 0.004 * wobble(c * 1.1, 1.0, 9)
            ln = (q - p).length * k / n
            rows.append([bars.p(c + d * o + UP * (y + h), (ln, u), w) for o, h, u in ((0.0, 0.024, 0.0), (0.0, 0.0, 0.024), (0.024, 0.0, 0.048), (0.024, 0.0015, 0.05))])
        bars.strip(rows)


def tile(s, i, j, r):
    """One tile: a square with a soft crumbled edge, flat, bellied, tipped or snapped."""
    x, z = cell_at(i, j)
    a, b, c, d = max(x, X0 + 0.031), min(x + CELL, X1 - 0.031), max(z, Z0 + 0.031), min(z + CELL, Z1 - 0.031)
    if b - a < 0.06 or d - c < 0.06:
        return
    pad = (CELL - TILE) / 2
    a, b, c, d = a + pad, b - pad, c + pad, d - pad
    w, h, sd = b - a, d - c, r.random() * 80
    wet = r.random() + 0.35 * math.exp(-math.hypot((a + b) / 2 - HOLE[0], (c + d) / 2 - HOLE[1]) / 0.8)
    belly = r.uniform(0.001, 0.005) if wet < 0.55 else r.uniform(0.010, 0.026)
    tipped, snapped = TIPPED.get((i, j)), SNAPPED.get((i, j))
    if tipped or snapped:
        belly *= 0.4
    # The outline, on a 4 mm grid.
    g = 0.004
    m = 3
    ny, nx = int(h / g) + 2 * m + 2, int(w / g) + 2 * m + 2
    V, U = np.mgrid[0:ny, 0:nx].astype(float)
    U, V = (U - m) * g, (V - m) * g
    rough = np.array([[wobble((q * 0.09, p * 0.09, sd), 1.0, sd, 3) for q in range(0, nx, 3)] for p in range(0, ny, 3)])
    rough = np.kron(rough, np.ones((3, 3)))[:ny, :nx]
    slow = np.array([[wobble((q * 0.10, p * 0.10, sd + 9), 1.0, sd, 2) for q in range(0, nx, 6)] for p in range(0, ny, 6)])
    slow = np.kron(slow, np.ones((6, 6)))[:ny, :nx]
    f = np.minimum(np.minimum(U, w - U), np.minimum(V, h - V)) + 0.0006 - 0.0045 * np.clip(rough + 0.15, 0, 1) * (1.4 if wet > 0.55 else 0.7)
    for _ in range(r.choice((0, 0, 1, 1, 2))):          # a corner knocked off when it was lifted in or out
        cu, cv, size = r.choice((0.0, w)), r.choice((0.0, h)), r.uniform(0.025, 0.075)
        f = np.minimum(f, (np.abs(U - cu) * r.uniform(0.7, 1.4) + np.abs(V - cv)) - size + 0.012 * rough)
    if snapped:                                      # across it: nearly straight, with a few steps
        p0, p1 = Vector((0.0, snapped[0] * h)), Vector((w, snapped[1] * h))
        t = (p1 - p0).normalized()
        off = (V - p0.y) * t.x - (U - p0.x) * t.y
        f = np.minimum(f, snapped[2] * (off + 0.030 * slow + 0.012 * rough))
    quarter, fu, fv = r.randint(0, 3), r.random() < 0.5, r.random() < 0.5
    pic = r.choice((0, 0, 1)) if wet < 0.55 else r.choice((1, 2, 3, 2))
    turn = r.uniform(-0.006, 0.006) if not tipped else r.uniform(-0.03, 0.03)      # none sits quite square in its frame
    low = [hung(px, pz) for px, pz in ((a, c), (b, c), (a, d), (b, d))]

    def at(s_, y_):
        u, v = min(max((s_ - m * g) / w, 0), 1), min(max((y_ - m * g) / h, 0), 1)
        px, pz = a + u * w, c + v * h
        px, pz = px - turn * (pz - (c + d) / 2), pz + turn * (px - (a + b) / 2)
        # It rests on four flanges, so it follows their corners, not every bend of the bars.
        y = DROP + 0.0032 + lerp(lerp(low[0], low[1], u), lerp(low[2], low[3], u), v)
        y -= belly * math.sin(math.pi * u) * math.sin(math.pi * v)
        if tipped:
            edge, steep = tipped
            t = {"x0": u, "x1": 1 - u, "z0": v, "z1": 1 - v}[edge]
            size = w if edge[0] == "x" else h
            back = t * size * (1 - math.cos(steep))
            y -= t * size * math.sin(steep)
            px += {"x0": -back, "x1": back}.get(edge, 0.0)
            pz += {"z0": -back, "z1": back}.get(edge, 0.0)
        return Vector((px, y, pz))

    def skin(s_, y_):
        u, v = min(max((s_ - m * g) / w, 0), 1), min(max((y_ - m * g) / h, 0), 1)
        u, v = u * w / TILE, v * h / TILE
        u, v = (1 - u if fu else u), (1 - v if fv else v)
        for _ in range(quarter):
            u, v = v, 1 - u
        return atlas(pic % 2 * 1024 + 6, pic // 2 * 1024 + 6, pic % 2 * 1024 + 1018, pic // 2 * 1024 + 1018, u, v)

    first = len(s.f)
    s.torn(Field(f, g), 0.0022, 0.004, at, 0.016, skin, lambda s_, y_: (0.05, 0.0, 0.0), 0.16 if belly > 0.006 else 0.3, (), 0.95, int(sd * 10))
    if tipped or snapped:            # its back shows: grey pulp with fifty years of dust on it
        for face in [q for q in s.f[first:] if len(q) == 3]:
            n = (s.v[face[1]] - s.v[face[0]]).cross(s.v[face[2]] - s.v[face[0]]).normalized() * 0.016
            s.face(*[s.p(s.v[k] - n, s.uv[k], 0.7, 0.9, 0.0) for k in reversed(face)])


def tuft(s, at, size, squash, seed):
    """Rock wool: a lump of a batt that has slid through a gap, torn into tongues that point down."""
    r = random.Random(int(seed * 100))
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    ids, tips = [], []
    for q in bm.verts:
        p = Vector(q.co)
        k = 1 + 0.42 * wobble(p * 1.6 + Vector((seed, 0, 0)), 1.0, seed, 3) + 0.34 * wobble(p * 6.5, 1.0, seed + 1, 3)
        p = Vector((p.x * squash[0], p.y * squash[1], p.z * squash[2])) * size * k
        p.y -= 0.5 * size * max(0.0, -q.co.y) ** 2 * (1 + 1.4 * wobble(q.co * 4, 1.0, seed + 2))
        ids.append(s.p(Vector(at) + p, (p.x * 2 + seed, p.y * 2 + p.z * 2), 0.30 + 0.6 * wobble(q.co * 5, 1.0, seed, 2), 0.0, 0.0))
        if q.co.y < 0.1:
            tips.append(Vector(at) + p)
    bm.verts.index_update()
    for f in bm.faces:
        s.face(*[ids[q.index] for q in f.verts])
    bm.free()
    for _ in range(30):
        p = r.choice(tips)
        out = (p - Vector(at)).normalized()
        d = (Vector((out.x, 0, out.z)) * 0.5 + Vector((r.uniform(-0.4, 0.4), -1.0, r.uniform(-0.4, 0.4)))).normalized()
        side = d.cross(Vector((r.uniform(-1, 1), 0.2, r.uniform(-1, 1)))).normalized()
        long, wide = r.uniform(0.03, 0.12) * size / 0.12, r.uniform(0.006, 0.018)
        for flip in (1, -1):
            rows = []
            for k in range(4):
                t = k / 3
                c = p - d * 0.01 + d * long * t + Vector((math.sin(k * 1.9 + seed), 0, math.cos(k * 1.3 + seed))) * 0.010 * t
                rows.append([s.p(c + side * wide * o * (1 - t * 0.92), (o * 0.02 + seed, t * long * 2), 0.5, 0.0, 0.0) for o in (-1, 1)])
            s.strip(rows, flip=flip > 0)


def pictures():
    """Four tiles, 60 cm each: pressed pulp with pinholes and worm tracks under one coat of white. What
    leaks through dries from the rim inwards and leaves its rings; where it leaked for years the face came away."""
    F, n = np.float32, 1024
    full, high = np.zeros((2 * n, 2 * n, 3), F), np.zeros((2 * n, 2 * n), F)
    y, x = np.mgrid[0:n, 0:n].astype(F) / n
    for pic, (leaks, flaked, tone) in enumerate(((((0.92, 0.12, 0.16),), 0.0, 1.0), (((0.30, 0.62, 0.27), (0.95, 0.90, 0.20)), 0.0, 0.94), (((0.58, 0.40, 0.44), (0.42, 0.56, 0.26), (0.05, 0.05, 0.22)), 0.30, 0.82), (((0.72, 0.74, 0.30), (0.10, 0.45, 0.17)), 0.62, 0.90))):
        sd = 2300 + pic * 37
        pulp, slow = tex.fbm(n, n, 0.5, sd, 30, 500), tex.fbm(n, n, 1.7, sd + 1, 1, 60)
        pin, big = tex.cells(n, n, 84, sd + 2, 0.8)
        holes = tex.step(0.23, 0.13, pin + big * 0.10)
        tracks = tex.step(0.026, 0.010, np.abs(tex.fbm(n, n, 0.9, sd + 3, 14, 52) - 0.5)) * tex.step(0.52, 0.66, tex.fbm(n, n, 0.5, sd + 4, 24, 60))
        deep = np.maximum(holes, tracks)
        col = np.array((0.300, 0.293, 0.262), F) * (tone * (0.80 + 0.34 * slow) * (0.95 + 0.10 * pulp))[..., None]
        wander = (tex.fbm(n, n, 2.1, sd + 5, 1, 40) - 0.5) * 0.30 + (tex.fbm(n, n, 1.4, sd + 6, 6, 200) - 0.5) * 0.035
        for cx, cy, rad in leaks:
            d = np.hypot(x - cx, y - cy) + wander * rad * 2.2
            inside = tex.step(rad + 0.004, rad - 0.012, d)
            col *= 1 - inside[..., None] * np.array((0.16, 0.26, 0.42), F) * (0.55 + 0.45 * np.clip(d / rad, 0, 1))[..., None]
            for k, (at_, dark) in enumerate(((1.0, 0.70), (0.86, 0.34), (0.66, 0.42), (0.40, 0.22))):       # each time it dried a little smaller
                rim = np.exp(-((d - rad * at_) / (0.0045 + 0.002 * k)) ** 2) + 0.35 * np.exp(-(np.clip(rad * at_ - d, 0, 1) / 0.028) ** 2) * (d < rad * at_)
                col = tex.mix(col, np.array((0.105, 0.066, 0.036), F), np.clip(rim * dark * (0.5 + 0.8 * slow), 0, 0.85))
            spots = tex.step(0.63, 0.80, tex.fbm(n, n, 0.7, sd + 8, 16, 260)) * inside * tex.step(0.45, 0.75, tex.fbm(n, n, 1.5, sd + 9, 2, 60))
            col = tex.mix(col, np.array((0.030, 0.031, 0.024), F), spots * 0.75)
        face = np.zeros((n, n), F)
        if flaked:                                  # one or two sheets of the face, not freckles
            cx, cy, rad = leaks[0]
            face = tex.step(0.0, 0.006, flaked * 0.42 - np.hypot(x - cx, y - cy) + (tex.fbm(n, n, 1.9, sd + 10, 2, 220) - 0.5) * 0.62)
            lip = np.clip(tex.blur(face, 5) - 0.0, 0, 1) * (1 - face)
            col *= (1 - 0.35 * lip)[..., None]
            col = tex.mix(col, tex.ramp(pulp, [(0, (0.090, 0.079, 0.060)), (1, (0.205, 0.185, 0.146))]), face)
        col *= (1 - 0.72 * deep * (1 - 0.5 * face))[..., None]
        edge = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y))
        col *= (0.62 + 0.38 * tex.step(0.0, 0.030, edge + (slow - 0.5) * 0.02))[..., None]
        oy, ox = (pic // 2) * n, (pic % 2) * n
        full[oy:oy + n, ox:ox + n] = col
        high[oy:oy + n, ox:ox + n] = pulp * 1.6 - deep * 7 - face * 7 + np.clip(tex.blur(face, 3), 0, 1) * 2
    tex.save(os.path.join(kit.OUT, "store_tile_diff.jpg"), tex.srgb(full))
    tex.save(os.path.join(kit.OUT, "store_tile_nor.jpg"), tex.normal(high, 0.5)[::2, ::2])


def above(rest, r):
    """The dark above it: joists, a slab with a hole, laths over the hole, wool, cut cables."""
    rest.box((X0, 2.955, Z0), (X1, 2.985, Z1), 0.1, 0.0, 0.0, 0.7)
    for k in range(6):
        x = X0 + 0.3 + k * 0.66
        if abs(x - HOLE[0]) < 0.3:
            continue
        rest.box((x, 2.83, Z0), (x + 0.05, 2.96, Z1), 0.35 + 0.2 * r.random(), 0.004, 0.0, 0.9)
    rest.use("sky")
    hx, hz = HOLE

    def ragged(k, grow=0.0):
        a = k / 28 * math.tau
        q = 0.36 + grow + 0.13 * wobble((math.cos(a) * 1.4, math.sin(a) * 1.4, 0), 1.0, 5, 4)
        return Vector((hx + math.cos(a) * q * 1.15, 0, hz + math.sin(a) * q * 0.85))
    mid = rest.p((hx, 2.952, hz))
    ring = [rest.p(ragged(k) + UP * 2.952) for k in range(28)]
    for k in range(28):
        rest.face(mid, ring[k], ring[(k + 1) % 28])
    rest.use("crumb")
    lip = [[rest.p(ragged(k, g) + UP * (y + 0.02 * wobble((k * 1.3, g * 9, 1), 1.0, 2)), (k * 0.09, g + y), 0.3 + 0.4 * r.random()) for k in range(29)] for g, y in ((0.2, 2.952), (0.13, 2.925), (0.05, 2.9), (0.0, 2.905), (-0.012, 2.952))]
    for k in range(5):
        lip[k][28] = rest.p(rest.v[lip[k][0]], (28 * 0.09, 0), 0.4)
    rest.strip(lip, flip=True)
    rest.use("lath")
    for k in range(7):                 # laths over the hole, some snapped
        z = hz - 0.33 + k * 0.105
        a, b = hx - 0.62, hx + 0.62
        if k in (2, 3, 5):
            cut = r.uniform(-0.28, 0.02)
            q = Shape("q").use("lath")
            q.box((0, 0, 0), (0.5 + cut, 0.007, 0.03), 0.5, 0.0, 0.0, 0.15)
            rest.add(q, move(a, 2.925, z) @ Matrix.Rotation(r.uniform(-0.5, -0.1), 4, 'Z'))
            a = hx + r.uniform(0.0, 0.25)
        q = Shape("q").use("lath")
        q.box((0, 0, 0), (b - a, 0.007, 0.03), 0.5, 0.0, 0.0, 0.2)
        rest.add(q, move(a, 2.93, z, r.uniform(-0.05, 0.05)))
    # The batts lay on the tiles. Where those fell, the wool came through at the edge of the gap or caught on a bar.
    rest.use("wool")
    for x, z, y, size, squash in ((13.42, 0.72, 2.60, 0.150, (1.2, 0.75, 0.8)), (14.12, 1.34, 2.58, 0.135, (0.8, 0.9, 1.1)), (13.36, 1.42, 2.66, 0.120, (1.0, 0.6, 1.2)), (14.30, 0.70, 2.67, 0.110, (1.2, 0.55, 0.8)),
                                  (12.40, 0.02, 2.67, 0.120, (0.9, 0.55, 1.2)), (15.02, 1.86, 2.66, 0.110, (0.8, 0.6, 1.1)), (13.10, 3.05, 2.66, 0.105, (1.2, 0.55, 0.9)), (14.35, 3.62, 2.67, 0.100, (1.0, 0.5, 1.1))):
        tuft(rest, (x, y, z), size, squash, x * 7 + z)
    rest.use("cable")
    for x, z, ln in ((12.45, 2.35, 0.42), (14.75, 0.5, 0.6), (13.05, 0.15, 0.3)):
        pts = [Vector((x + 0.02 * math.sin(k), 2.95 - k * (ln + 0.33) / 9, z + 0.012 * math.cos(k * 1.4))) for k in range(10)]
        pts += [pts[-1] + Vector((0.02, -0.02, 0.01)), pts[-1] + Vector((0.05, -0.01, 0.02)), pts[-1] + Vector((0.06, 0.03, 0.02))]
        rest.tube(pts, 0.0035, 6, 0.4)


def main():
    kit.fresh()
    r = random.Random(21)
    bars, boards, rest = Shape("bars").use("tee"), Shape("boards").use("board"), Shape("above").use("void")
    grid(bars, r)
    for j in range(ROWS):
        for i in range(COLS):
            if (i, j) not in GONE:
                tile(boards, i, j, r)
    above(rest, r)
    bars.finish(angle=30, shade=0.2, rays=16)
    boards.finish(angle=50, shade=0.25, rays=20, among=(bars,))
    rest.finish(angle=45, shade=0.3, rays=16)
    kit.export("ceiling")
    pictures()


if __name__ == "__main__":
    main()
