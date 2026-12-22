"""The storeroom itself: plaster that came away from brick, wallpaper hanging off the back wall, a ceiling of fibre
boards on steel bars half of which are on the floor, a desk with its drawers out and the cabinet that fell on it.

    blender -b --factory-startup -P tools/models/store_room.py -- [walls] [paper] [ceiling] [debris] [desk] [cabinet]

Walls, paper, ceiling and debris are written where they belong in the building (Godot metres).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector

import numpy as np

import store_kit as kit
import store_tex as tex
from store_goods import atlas
from store_kit import Field, Shape, lerp, smooth, wobble
from store_shelf import crumb, plate_of

X0, X1, Z0, Z1 = 10.1, 15.9, -0.8, 4.5       # the room between its flat walls
DROP = 2.62                                  # the hung ceiling
HOLE = (13.75, 1.05)                         # where the slab above has a hole in it
UP = Vector((0, 1, 0))


def move(x, y, z, turn=0.0, axis='Y'):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(turn, 4, axis)


# ---------------------------------------------------------------- plaster and brick

# name: where it starts, along, length, out of the wall, bare places (along, up, half width, half height), how much paint is gone
WALLS = {
    "north": (Vector((X0, 0, Z0)), Vector((1, 0, 0)), X1 - X0, Vector((0, 0, 1)), ((5.45, 1.0, 0.22, 0.75), (5.2, 0.45, 0.4, 0.25), (0.3, 0.3, 0.45, 0.22)), 0.6),
    "south": (Vector((X1, 0, Z1)), Vector((-1, 0, 0)), X1 - X0, Vector((0, 0, -1)), ((0.9, 1.75, 0.3, 0.5), (1.2, 1.2, 0.18, 0.4)), 0.43),
    "west": (Vector((X0, 0, Z1)), Vector((0, 0, -1)), Z1 - Z0, Vector((1, 0, 0)), ((4.75, 2.1, 0.22, 0.4), (4.45, 1.75, 0.38, 0.2), (2.35, 0.6, 0.2, 0.6)), 0.42),
    "east": (Vector((X1, 0, Z0)), Vector((0, 0, 1)), Z1 - Z0, Vector((-1, 0, 0)), ((3.0, 1.55, 0.2, 0.75), (3.15, 1.05, 0.34, 0.25), (0.9, 0.35, 0.45, 0.22)), 0.44),
}
FRONT = 0.024          # face of the plaster, out from the flat wall behind it


def bare(spots, u, y, seed):
    """Above 0 where the plaster still holds."""
    f = 0.5
    for cu, cy, ru, ry in spots:
        d = math.hypot((u - cu) / ru, (y - cy) / ry)
        d += 0.95 * wobble((u * 2.6, y * 2.1, seed), 1.0, seed, 3) + 0.3 * wobble((u * 10, y * 10, seed), 1.0, seed + 1, 3)
        f = min(f, (d - 1.0) * 0.5)
    return f


def bricks(s, r, start, along, out, length, y0, y1, want, depth=0.0, half=False):
    """Courses of brick on the wall face, only where `want(u, y)`; no two alike, a few broken back."""
    pitch = 0.075
    for row in range(int(y0 / pitch), int(y1 / pitch) + 1):
        y = row * pitch
        step = 0.1125 if (row % 4 == 3 or half) else 0.225
        u = -(0.1125 if row % 2 else 0.0)
        while u < length:
            a, b = max(u, 0.0), min(u + step - 0.011, length)
            u += step
            if b - a < 0.03 or not want((a + b) * 0.5, y + 0.03):
                continue
            q = Shape("q").use("brick")
            deep = depth + r.uniform(-0.004, 0.005) - (0.012 if r.random() < 0.16 else 0.0)
            tone = min(max(r.gauss(0.45, 0.22), 0.0), 1.0)
            q.box((0, 0, -0.022), (b - a, 0.064, 0.0), tone, 0.004, 0.5, 0.13)
            keep = [i for i, f in enumerate(q.f) if any(q.v[k].z > -0.02 for k in f)]      # nobody sees its back
            q.f, q.m = [q.f[i] for i in keep], [q.m[i] for i in keep]
            sd = r.random() * 50
            q.v = [v + Vector((0.6, 0.6, 1.0)) * (0.0035 * wobble(v, 24.0, sd)) - Vector((0, 0, 0.009 * max(0.0, wobble(v, 11.0, sd + 9) - 0.45))) for v in q.v]
            q.uv = [(c[0] + sd, c[1] + sd) for c in q.uv]
            q.c = [(min(max(tone + 0.25 * wobble(v, 14.0, sd), 0), 1), 0.7, 0) for v in q.v]
            m = Matrix((along, UP, out)).transposed().to_4x4()
            m.translation = start + along * a + UP * y + out * deep
            s.add(q, m @ Matrix.Rotation(r.gauss(0, 0.008), 4, 'Z'))


CELLS = 0.0075


def wall_fields(name, length, spots, gone, seed):
    """Where the plaster holds, and where the paint on it does, drawn on a grid: both above 0."""
    w, h = int(round(length / CELLS)) + 1, int(round(3.0 / CELLS)) + 1
    s, y = np.meshgrid(np.arange(w) * CELLS, np.arange(h) * CELLS)
    side = max(w, h)

    def grain(beta, sd, lo, hi):
        return tex.fbm(side, side, beta, sd, lo, hi)[:h, :w]
    big, torn, crumbly = grain(1.7, seed * 11, 2, 40), grain(1.25, seed * 11 + 1, 5, 200), grain(0.8, seed * 11 + 2, 25, 300)
    hold = np.full((h, w), 9.0, np.float32)
    for cu, cy, ru, ry in spots:
        d = np.hypot((s - cu) / ru, (y - cy) / ry) * min(ru, ry)
        hold = np.minimum(hold, d - min(ru, ry))
    hold = hold + (torn - 0.5) * 0.24 + (crumbly - 0.5) * 0.05
    if name == "south":
        x = X1 - s
        hold = np.minimum(hold, np.maximum(np.maximum(12.41 - x, x - 13.69), y - 2.19))
    # Paint goes first where water sits: by the floor, under the ceiling, round every hole, and down old runs.
    run = tex.fbm(side, side, 1.3, seed * 11 + 3, 3, 90, (7.0, 1.0))[:h, :w]
    left = big * 0.62 + torn * 0.26 + run * 0.12 - gone
    left = left - 0.3 * np.clip(1 - y / 0.35, 0, 1) - 0.16 * np.clip((y - 2.3) / 0.5, 0, 1) - 0.5 * np.clip(1 - hold / 0.16, 0, 1) + (crumbly - 0.5) * 0.035
    return Field(hold, CELLS), Field(np.minimum(left, (hold - 0.022) * 3), CELLS)


def walls():
    kit.fresh()
    r = random.Random(5)
    for name, (start, along, length, out, spots, gone) in WALLS.items():
        seed = {"north": 1, "south": 2, "west": 3, "east": 4}[name]
        s = Shape("wall_" + name).use("plaster")
        hold, coat = wall_fields(name, length, spots, gone, seed)
        near = Field(tex.blur((coat.a > 0).astype(np.float32), 3.2), CELLS)      # half at a tear, 1 well inside

        def base(u, y):
            swell = 0.0045 * wobble((u * 1.3, y * 1.3, seed), 1.0, seed + 2) + 0.0012 * wobble((u * 7, y * 7, seed), 1.0, seed + 3)
            return FRONT - 0.004 + swell + 0.005 * smooth(0.09, 0.0, hold(u, y))

        def bed(u, y):
            return start + along * u + UP * y + out * base(u, y)

        def skin(u, y):
            """The paint: 2 mm proud, and at a tear it has let go and rolls off the wall."""
            edge = max(0.0, 1 - near(u, y)) * 2
            loose = smooth(0.1, 0.7, wobble((u * 3.1, y * 2.3, seed), 1.0, seed + 9, 2))
            return start + along * u + UP * y + out * (base(u, y) + 0.0024 + (0.003 + 0.02 * loose) * min(1.0, edge) ** 1.7)

        def damp(u, y):
            return smooth(0.75, 0.0, y) * 0.55 + 0.75 * smooth(0.25, 0.9, wobble((u * 0.9, y * 0.22, seed), 1.0, seed + 8))
        s.torn(hold, 0.0042, 0.002, bed, 0.017, lambda u, y: (u + seed * 1.7, y), lambda u, y: (0.12 + 0.6 * smooth(0.03, 0.0, hold(u, y)), damp(u, y), 0.0), 0.2, ((0.03, 3),), 1.0, seed)
        if name != "north":           # the back wall was papered on the bare plaster
            s.torn(coat, 0.0042, 0.003, skin, 0.0022, lambda u, y: (u + seed * 1.7, y), lambda u, y: (0.0, damp(u, y), 1.0), 0.22, ((0.022, 3),), 1.0, seed + 40)
        s.use("mortar")
        for cu, cy, ru, ry in spots:       # the mortar bed behind the bricks
            s.face(*[s.p(start + along * (cu + a * (ru + 0.25)) + UP * max(0.0, min(3.0, cy + b * (ry + 0.25))) + out * 0.0015, (cu + a * ru, cy + b * ry), 0.3, 0.2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        bricks(s, r, start, along, out, length, 0.0, 2.95, lambda u, y, name=name: hold(u, y) < 0.05 and not (name == "south" and 12.3 < X1 - u < 13.8 and y < 2.24), 0.0075)
        # Skirting, where it is still there.
        s.use("veneer")
        u = 0.02
        while u < length - 0.3:
            ln = min(r.uniform(0.9, 1.9), length - u - 0.02)
            x = X1 - u if name == "south" else 0
            clear = name != "south" or x < 12.3 or x - ln > 13.8
            if clear and r.random() < 0.72:
                q = Shape("q").use("veneer")
                q.box((0, 0, 0), (ln - 0.01, 0.12, 0.016), 0.5, 0.003, 0.6, 0.12)
                q.uv = [grain(v.x, v.y + v.z, 1, u) for v in q.v]
                m = Matrix((along, UP, out)).transposed().to_4x4()
                m.translation = start + along * u + out * (FRONT + 0.004 + r.uniform(0, 0.012)) + UP * 0.004
                s.add(q, m @ Matrix.Rotation(r.uniform(-0.012, 0.012), 4, 'Z') @ Matrix.Rotation(r.uniform(0, 0.012), 4, 'Y'))
            u += ln
        # Here and there a whole tongue of paint has torn free and hangs by its upper edge.
        s.use("plaster")
        tries = 0
        for _ in range(9 if name != "north" else 0):
            while tries < 900:
                tries += 1
                cu, cy = r.uniform(0.3, length - 0.3), r.uniform(0.9, 2.5)
                if 0.0 < coat(cu, cy) < 0.05 and coat(cu, cy - 0.06) < 0.0 and hold(cu, cy - 0.2) > 0.05:
                    break
            sd, w, h, roll = r.random() * 90, r.uniform(0.07, 0.2), r.uniform(0.1, 0.3), r.uniform(0.25, 0.9)

            def edge(u, v):
                return min(0.2 + 0.3 * (1 - v), 0.62 - abs(u - 0.5 - 0.25 * (1 - v) * math.sin(sd)) * (1.15 + 0.9 * (1 - v)) - 0.42 * (1 - v) + 0.4 * wobble((u * 3, v * 3, sd), 1.0, sd, 4))

            def hang(u, v):
                t = 1 - v
                q = skin(cu, cy) + along * ((u - 0.5) * w)
                a = roll * t * (1 + 0.5 * wobble((u * 2, 0, sd), 1.0, sd))
                return q - UP * (t * h * math.cos(a * 0.6)) + out * (0.003 + h * t * math.sin(a * 0.6) + 0.008 * wobble((u * 3, v * 3, sd), 1.0, sd))
            s.sheet(7, 7, edge, hang, 0.0016, lambda u, v: (cu + u * w + seed * 1.7, cy - (1 - v) * h), lambda u, v: (0.05, 0.1, 1.0), True, 0.9, None, 0.2, 7)
        s.finish(angle=40, shade=0.3, rays=24, ground=0.0)
    pier()
    kit.export("walls")


def pier():
    """The brick pier by the door, its corner knocked off down to the bricks and the ties."""
    r = random.Random(12)
    s = Shape("pier").use("plaster")
    x0, x1, z0, h = 11.86, 12.31, 4.1, 3.0
    faces = [(Vector((x1, 0, Z1)), Vector((0, 0, -1)), Vector((1, 0, 0)), 0.4), (Vector((x1, 0, z0)), Vector((-1, 0, 0)), Vector((0, 0, -1)), 0.45), (Vector((x0, 0, z0)), Vector((0, 0, 1)), Vector((-1, 0, 0)), 0.4)]
    run = 0.0
    place = {}

    def lost(t, y):
        """The break, on the pier unrolled: worst along the corner by the door."""
        d = math.hypot((t - 0.42) / 0.23, (y - 1.42) / 0.82)
        d2 = math.hypot((t - 0.5) / 0.2, (y - 0.4) / 0.26)
        n = 0.5 * wobble((t * 3.2, y * 3.2, 4), 1.0, 7, 3) + 0.2 * wobble((t * 14, y * 14, 4), 1.0, 8, 3)
        return min(d, d2) - 1 + n
    for start, along, out, wide in faces:
        base = run

        def at(u, v, start=start, along=along, out=out, wide=wide):
            y = v * h
            f = lost(base + u * wide, y)
            return start + along * (u * wide) + UP * y + out * (0.018 + 0.004 * wobble((u * 2, y * 2, base), 1.0, 3) + 0.006 * smooth(0.3, 0.0, f))
        e0, e1 = (0.0 if base < 0.1 else 0.018 / wide), (0.0 if base > 0.8 else 0.018 / wide)      # round a free corner, not into the wall
        s.use("plaster")
        s.sheet(12, 76, lambda u, v, wide=wide: lost(base + u * wide, v * h) * 0.4,
                lambda u, v, at=at, e0=e0, e1=e1: at(lerp(-e0, 1 + e1, u), v), 0.017, lambda u, v, wide=wide: (base + u * wide + 9, v * h),
                lambda u, v, wide=wide: (0.15 + 0.5 * smooth(0.12, 0.0, lost(base + u * wide, v * h)), 0.7 * smooth(1.0, 0.0, v * h) + 0.4 * smooth(0, 0.6, wobble((base + u, v * 2, 9), 1.0, 5)), 0.0), "rim", 1.0, 1.0, 0.3, 3)
        # Two coats of paint still on it, away from the break.
        s.sheet(12, 60, lambda u, v, wide=wide: min(0.3, lost(base + u * wide, v * h) - 0.14, 0.62 - v * 0.12 + 0.75 * wobble(((base + u * wide) * 1.8, v * h * 1.5, 11), 1.0, 4, 4) - 0.42 * smooth(0.35, 0.0, v * h) - 0.35),
                lambda u, v, at=at, e0=e0, e1=e1, out=out, wide=wide: at(lerp(-e0, 1 + e1, u), v) + out * (0.003 + 0.012 * smooth(0.12, 0.0, lost(base + u * wide, v * h) - 0.14) ** 2), 0.002, lambda u, v, wide=wide: (base + u * wide + 9, v * h),
                lambda u, v, wide=wide: (0.0, 0.5 * smooth(0.8, 0.0, v * h) + 0.6 * smooth(0, 0.6, wobble((base + u, v * 2, 9), 1.0, 5)), 1.0), "rim", 1.0, 1.0, 0.25, 5)
        s.use("mortar")
        s.face(*[s.p(start + along * (a * wide) + UP * (b * h) + out * -0.012, (a * wide, b * h), 0.25, 0.1) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))])
        bricks(s, r, start, along, out, wide, 0.0, 2.7, lambda u, y, wide=wide: lost(base + u, y) < 0.22 and not (abs(base + u - 0.4) < 0.09 and r.random() < 0.2), 0.0)
        run += wide
    # Wall ties left bare, and one upright bar they are wired to.
    s.use("bar")
    corner = Vector((x1, 0, z0))
    for y in (0.95, 1.18, 1.41, 1.66, 1.9):
        a = corner + Vector((-0.3, y + r.uniform(-.01, .01), -0.03))
        b = corner + Vector((0.032, y, -0.034))
        c = corner + Vector((0.036, y + r.uniform(-.02, .02), r.uniform(0.12, 0.26)))
        s.tube([a, a.lerp(b, 0.5) + Vector((0, 0.004, -0.008)), b, b.lerp(c, 0.4) + Vector((0.006, 0, 0)), c], 0.0042, 6, 0.95)
    s.tube([corner + Vector((0.03 + 0.006 * math.sin(k * 1.7), 0.62 + k * 0.16, 0.075 + 0.005 * math.cos(k))) for k in range(10)], 0.0058, 7, 0.95)
    # What it shed, heaped at its foot.
    s.use("crumb")
    for _ in range(150):
        a = r.random()
        p = Vector((x1 + abs(r.gauss(0.03, 0.12)), 0, z0 + r.gauss(0.05, 0.15))) if a < 0.6 else Vector((r.uniform(x0, x1), 0, z0 - abs(r.gauss(0.02, 0.09))))
        crumb(s, p, min(0.003 + r.expovariate(1 / 0.008), 0.035), r)
    s.finish(angle=40, shade=0.3, rays=30, ground=0.0)


def grain(a, b, worn, off=0.0):
    """A place in the veneer: `a` metres along the grain, `b` across; `worn` 1 takes the half that lost its varnish."""
    y = 1024 + 512 * worn
    u = (a * 0.62 + off * 0.37) % 1.9
    v = (b * 1.1 + off * 0.53) % 1.9
    u, v = (u if u <= 0.95 else 1.9 - u), (v if v <= 0.95 else 1.9 - v)      # there and back again: no seam, no edge
    return atlas(1024 + 12, y + 12, 2036, y + 500, u / 0.95, v / 0.95)


# ---------------------------------------------------------------- wallpaper

def paper():
    kit.fresh()
    r = random.Random(8)
    s = Shape("paper").use("paper")
    wide = 0.53
    n = int((X1 - X0) / wide)
    for i in range(n + 1):
        u0 = X0 + 0.03 + i * wide
        w = min(wide + 0.004, X1 - 0.03 - u0)
        if w < 0.1:
            continue
        sd = r.random() * 60
        # How each length has failed: from the top, from the foot, or eaten where it hangs.
        way = [0, 2, 1, 0, 1, 2, 0, 1, 0, 2, 1][i % 11]
        crease = r.uniform(1.15, 1.9)
        radius = r.uniform(0.035, 0.08)
        slant = r.uniform(0.5, 1.3) * r.choice((-1, 1))

        def holds(u, v, sd=sd, i=i):
            x, y = (i + u) * wide, v * 2.6
            f = 0.27 + 0.72 * wobble((x * 1.25, y * 0.95, 3), 1.0, 33, 4) + 0.2 * wobble((x * 6, y * 5, 7), 1.0, 34, 3)
            for cu, cy, ru, ry in WALLS["north"][4]:
                f = min(f, math.hypot((x - cu) / ru, (y - cy) / ry) - 1.12 + 0.3 * wobble((x * 3, y * 3, 1), 1.0, 9, 3))
            return min(f, (min(u, 1 - u) + 0.012 + 0.03 * wobble((y * 2.6, i, 0), 1.0, sd, 3)) * 6)

        def hang(u, v, way=way, crease=crease, radius=radius, slant=slant, u0=u0, w=w, sd=sd):
            x, y = u0 + u * w, v * 2.6
            z = Z0 + FRONT + 0.004 + 0.0022 * (1 + wobble((x * 6, y * 3, 0), 1.0, 5))
            if way == 2:
                k = 0.01 * max(0.0, wobble((x * 3, y * 2, 5), 1.0, sd + 2))
                return Vector((x, y, z + k))
            line = crease + slant * (u - 0.5) * w + 0.05 * wobble((u * 2, 0, 0), 1.0, sd)
            ln = (y - line) if way == 0 else (line * 0.62 - y)
            if ln <= 0:
                return Vector((x, y, z))
            rad = radius * (1 + 0.5 * wobble((u * 1.6, 1, 0), 1.0, sd + 1))
            if way == 0:             # fell forward from the top and hangs over itself
                a = min(ln / rad, math.pi * 0.94)
                rest = max(0.0, ln - rad * math.pi * 0.94)
                return Vector((x + rest * 0.12 * slant, line + rad * math.sin(a) - rest * 0.98, z + rad * (1 - math.cos(a)) + rest * 0.05 + 0.012 * wobble((u * 3, ln * 5, 0), 1.0, sd) * min(1, ln * 5)))
            a = min(ln / (rad * 2.2), 1.5)       # the foot of it rolled up off the wall
            rest = max(0.0, ln - rad * 2.2 * 1.5)
            return Vector((x, line * 0.62 - rad * 2.2 * math.sin(a) - rest * 0.07, z + rad * 2.2 * (1 - math.cos(a)) + rest * 0.98 * math.exp(-rest * 2)))
        s.sheet(9, 40, holds, hang, 0.0012, lambda u, v, i=i: atlas(6 + (i % 2) * 508, 1030, 6 + (i % 2) * 508 + 506, 2042, u, (v * 2.6 * 0.94 + i * 0.29) % 2.0 if (v * 2.6 * 0.94 + i * 0.29) % 2.0 <= 1 else 2 - (v * 2.6 * 0.94 + i * 0.29) % 2.0),
                lambda u, v: (0.15, 0.3, 0.0), rim_wear=0.0, jitter=0.15, seed=i)
    s.finish(angle=60, shade=0.18, rays=24)
    kit.export("paper")


# ---------------------------------------------------------------- ceiling

CELL = 0.6
COLS, ROWS = 10, 9            # x from X0 - 0.1, z from Z0 - 0.05


def cell_at(i, j):
    return X0 - 0.1 + i * CELL, Z0 - 0.05 + j * CELL


def hung(x, z):
    """How far the whole grid has come down: worst round the hole."""
    d = math.hypot(x - HOLE[0], z - HOLE[1])
    return -0.13 * math.exp(-(d / 0.75) ** 2) - 0.03 * (1 + wobble((x * 0.5, 0, z * 0.5), 1.0, 4)) * smooth(0.0, 0.6, min(x - X0, X1 - x, z - Z0, Z1 - z))


def ceiling():
    kit.fresh()
    r = random.Random(21)
    bars, boards, rest = Shape("bars").use("tee"), Shape("boards").use("board"), Shape("above").use("void")

    def tee(points, twist=lambda t: 0.0):
        """A pressed T-bar: 24 mm face, 30 mm web."""
        prof = [(-0.012, 0.0), (0.012, 0.0), (0.012, 0.0012), (0.0008, 0.0014), (0.0008, 0.03), (-0.0008, 0.03), (-0.0008, 0.0014), (-0.012, 0.0012)]
        ps = [Vector(p) for p in points]
        rows, run = [], 0.0
        for k, p in enumerate(ps):
            d = (ps[min(k + 1, len(ps) - 1)] - ps[max(k - 1, 0)]).normalized()
            side = UP.cross(d).normalized() * -1
            top = side.cross(d) * 1.0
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
                w = 0.35 + 0.4 * wobble(p * 1.7, 1.0, 3) + 0.35 * smooth(0.9, 0.2, math.hypot(p.x - HOLE[0], p.z - HOLE[1])) + (0.25 if m in (0, 1, 2, 7) else 0)
                row.append(bars.p(p + side * x + top * y, (run, q + ps[0].x), w))
            rows.append(row)
        flip = (ps[-1] - ps[0]).normalized().cross(UP).dot(UP.cross((ps[-1] - ps[0]).normalized())) < 2
        bars.strip(rows, flip=flip)
    gone = {(6, 2), (6, 3), (6, 4), (5, 3), (2, 4), (7, 1), (4, 1), (1, 1), (8, 5), (3, 6), (6, 5)}
    torn = {(5, 2): 0.5, (7, 3): 0.55, (7, 2): 0.7, (3, 1): 0.6, (4, 4): 0.75, (1, 3): 0.6, (8, 1): 0.7, (2, 6): 0.65, (5, 5): 0.7, (0, 5): 0.7, (6, 1): 0.6, (4, 3): 0.8}
    for i in range(COLS + 1):           # main bars run away from the door
        x, _ = cell_at(i, 0)
        if not X0 < x < X1:
            continue
        run = []
        for k in range(int((Z1 - Z0) / 0.15) + 1):
            z = min(Z0 + k * 0.15, Z1)
            run.append(Vector((x + 0.004 * wobble((x, 0, z), 1.0, 6), DROP + hung(x, z), z)))
        near = [k for k, p in enumerate(run) if abs(x - HOLE[0]) < 0.36 and abs(p.z - HOLE[1]) < 0.5]
        if near:                        # one is through, and both ends hang
            a, b = run[:near[0] + 1], run[near[-1]:]
            for q in range(1, 4):
                a.append(a[-1] + Vector((0.02 * q, -0.05 * q, 0.09)))
            b = [b[0] + Vector((-0.05, -0.2, -0.12)), b[0] + Vector((-0.02, -0.08, -0.07))] + b
            tee(a, lambda t: 0.7 * smooth(0.8, 1.0, t))
            tee(b, lambda t: -0.5 * smooth(0.2, 0.0, t))
        else:
            tee(run)
    for j in range(ROWS + 1):
        for i in range(COLS):
            x, z = cell_at(i, j)
            if not (Z0 < z < Z1) or x > X1 - 0.05:
                continue
            a, b = max(x, X0), min(x + CELL, X1)
            open_both = (i, j) in gone and (i, j - 1) in gone
            if open_both and r.random() < 0.75:
                continue
            slip = r.random() < 0.13 or ((i, j) in gone and r.random() < 0.4)
            pts = [Vector((lerp(a, b, t), DROP + 0.001 + hung(lerp(a, b, t), z) - (0.17 * t * t if slip else 0), z + (0.05 * t if slip else 0))) for t in (0, 0.25, 0.5, 0.75, 1)]
            tee(pts, (lambda t: 0.5 * t) if slip else (lambda t: 0.0))
    # The boards.
    for j in range(ROWS):
        for i in range(COLS):
            x, z = cell_at(i, j)
            a, b, c, d = max(x, X0) + 0.004, min(x + CELL, X1) - 0.004, max(z, Z0) + 0.004, min(z + CELL, Z1) - 0.004
            if (i, j) in gone or b - a < 0.05 or d - c < 0.05:
                continue
            sd = r.random() * 80
            wet = r.random()
            belly = r.uniform(0.001, 0.009) if wet < 0.68 else r.uniform(0.02, 0.06)
            left = torn.get((i, j), 0.0)
            drop = r.choice((0, 0, 0, 1)) * r.uniform(0.02, 0.09) if not left else r.uniform(0.02, 0.05)
            corner = (r.choice((0, 1)), r.choice((0, 1)))
            quarter, fu, fv = r.randint(0, 3), r.random() < 0.5, r.random() < 0.5
            pic = 0 if wet < 0.5 else 1

            def at(u, v, a=a, b=b, c=c, d=d, belly=belly, drop=drop, corner=corner, sd=sd, left=left):
                px, pz = lerp(a, b, u), lerp(d, c, v)
                y = DROP + 0.0035 + hung(px, pz) - belly * 16 * u * (1 - u) * v * (1 - v) * (1 + 0.4 * wobble((u * 2, v * 2, sd), 1.0, sd))
                y -= drop * ((u if corner[0] else 1 - u) * (v if corner[1] else 1 - v)) ** 1.5
                if left:
                    y -= 0.16 * smooth(0.25, 1.0, u if corner[0] else 1 - u) ** 2 * (1 - 0.4 * v)
                return Vector((px, y, pz))

            def whole(u, v, left=left, corner=corner, sd=sd):
                if not left:
                    k = (1 - u if corner[0] else u) + (1 - v if corner[1] else v)
                    return min(0.5, (k - 0.12 * (wet > 0.45)) * 2 + 0.25 * wobble((u * 7, v * 7, sd), 1.0, sd, 3) * (wet > 0.45) + (0.02 if wet <= 0.45 else 0))
                t = (u if corner[0] else 1 - u) + 0.35 * ((v if corner[1] else 1 - v) - 0.5)
                return left - t + 0.16 * wobble((u * 3, v * 3, sd), 1.0, sd, 3) + 0.06 * wobble((u * 13, v * 13, sd), 1.0, sd, 3)

            def skin(u, v, quarter=quarter, fu=fu, fv=fv, pic=pic):
                u, v = (1 - u if fu else u), (1 - v if fv else v)
                for _ in range(quarter):
                    u, v = v, 1 - u
                return atlas(pic * 1024 + 6, 6, pic * 1024 + 1018, 1018, u, v)
            fine = 9 if left else (6 if belly > 0.025 or wet > 0.45 else 2)
            mark = len(boards.f)
            boards.sheet(fine, fine, whole, at, 0.013, skin, lambda u, v: (0.1, 0.0, 0.0), True if left or drop > 0.03 else "rim", 0.8, None, 0.2 if left else 0.0, i * 20 + j, 0.0 if left else 0.05)
            # Seen from below: turn it over.
            boards.f[mark:] = [tuple(reversed(f)) for f in boards.f[mark:]]
    # Above it: dark, joists, a slab with a hole, wool hanging down.
    rest.box((X0, 2.955, Z0), (X1, 2.985, Z1), 0.1, 0.0, 0.0, 0.7)
    for k in range(9):
        x = X0 + 0.35 + k * 0.64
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
    rest.use("wool")
    for k in range(9):
        a = r.uniform(0, 6.28)
        cx, cz = hx + math.cos(a) * r.uniform(0.35, 0.8), hz + math.sin(a) * r.uniform(0.3, 0.7)
        ln, w, sd, yaw = r.uniform(0.16, 0.42), r.uniform(0.16, 0.34), r.random() * 50, r.uniform(0, 3.14)
        side = Vector((math.cos(yaw), 0, math.sin(yaw)))
        front = side.cross(UP)

        def tuft(u, v, cx=cx, cz=cz, ln=ln, w=w, sd=sd, side=side, front=front):
            return Vector((cx, 2.9 - (1 - v) * ln, cz)) + side * ((u - 0.5) * w * (0.5 + 0.5 * v)) + front * (0.05 * wobble((u * 3, v * 4, sd), 1.0, sd) + 0.02 * wobble((u * 12, v * 14, sd), 1.0, sd))
        rest.sheet(8, 10, lambda u, v, sd=sd: 0.5 - abs(u - 0.5) + v * 0.15 - 0.1 + 0.4 * wobble((u * 5, v * 4, sd), 1.0, sd, 4), tuft, lambda u, v: 0.018, lambda u, v, ln=ln, w=w: (u * w, v * ln), lambda u, v, sd=sd: (0.5 + 0.4 * wobble((u * 6, v * 6, sd), 1, sd), 0.0, 0.0), rim_wear=0.6, jitter=0.3, seed=k)
    rest.use("cable")
    for x, z, ln in ((11.7, 1.9, 0.42), (14.6, 0.4, 0.6), (12.6, 0.2, 0.3)):
        pts = [Vector((x + 0.02 * math.sin(k), 2.95 - k * (ln + 0.33) / 9, z + 0.012 * math.cos(k * 1.4))) for k in range(10)]
        pts += [pts[-1] + Vector((0.02, -0.02, 0.01)), pts[-1] + Vector((0.05, -0.01, 0.02)), pts[-1] + Vector((0.06, 0.03, 0.02))]
        rest.tube(pts, 0.0035, 6, 0.4)
    bars.finish(angle=30, shade=0.2, rays=16)
    boards.finish(angle=50, shade=0.25, rays=20, among=(bars,))
    rest.finish(angle=45, shade=0.3, rays=16)
    kit.export("ceiling")


# ---------------------------------------------------------------- on the floor

def slab_piece(s, sd, w, d, lift=0.0, pic=0):
    """A piece of ceiling board lying face down or up: 14 mm of pressed fibre, broken where it landed."""
    def edge(u, v):
        square = min(u, v) + 0.02            # two edges are still the factory's
        broke = 1.02 - (u * 0.62 + v * 0.55) + 0.3 * wobble((u * 2.2, v * 2.2, sd), 1.0, sd, 3) + 0.07 * wobble((u * 14, v * 14, sd), 1.0, sd, 3)
        return min(square, broke)

    def at(u, v):
        return Vector(((u - 0.5) * w, 0.015 + lift * u * v + 0.012 * (u - 0.4) ** 2 + 0.003 * wobble((u * 3, v * 3, sd), 1.0, sd), (0.5 - v) * d))
    k = w / 0.6
    s.use("fallen").sheet(10, 10, edge, at, 0.014, lambda u, v: atlas(pic * 1024 + 6, 6, pic * 1024 + 1018, 1018, u * min(k, 1), v * min(d / 0.6, 1)),
                         lambda u, v: (0.25 + 0.3 * wobble((u * 4, v * 4, sd), 1.0, sd), 0.9, 0.0), True, 0.55, None, 0.25, int(sd))


def debris():
    kit.fresh()
    r = random.Random(30)
    s = Shape("debris").use("fallen")
    # Big flat pieces, thickest under the hole and along the right as you come in; the middle was walked clear.
    lying = [(14.2, 1.5, 0.58, 0.56, 0.4), (14.55, 1.95, 0.5, 0.6, 1.9), (13.95, 0.75, 0.6, 0.6, 2.7), (14.6, 0.95, 0.4, 0.5, 0.9), (13.4, 0.35, 0.5, 0.42, 3.9), (12.4, 0.6, 0.42, 0.5, 5.0),
             (11.75, 2.3, 0.46, 0.36, 0.2), (12.1, 1.35, 0.3, 0.34, 1.2), (14.95, 2.9, 0.5, 0.45, 2.2), (15.2, 2.35, 0.36, 0.5, 4.1), (11.3, 3.2, 0.4, 0.34, 3.0), (14.45, 1.62, 0.36, 0.3, 5.5), (13.2, 1.25, 0.24, 0.2, 0.3), (14.9, 1.4, 0.3, 0.24, 1.0)]
    for k, (x, z, w, d, turn) in enumerate(lying):
        q = Shape("q")
        slab_piece(q, 3.0 + k * 2.3, w, d, 0.02 if k % 3 else 0.05, k % 2)
        tip = 0.05 if k in (1, 11) else 0.0
        s.add(q, move(x, 0.002 + (0.018 if k in (1, 11, 9) else 0), z, turn) @ Matrix.Rotation(tip, 4, 'X'))
    s.use("fallen")
    for _ in range(300):
        at_hole = r.random() < 0.6
        x, z = (r.gauss(HOLE[0] + 0.3, 0.75), r.gauss(HOLE[1] + 0.45, 0.8)) if at_hole else (r.uniform(X0 + 0.1, X1 - 0.1), r.uniform(Z0 + 0.1, Z1 - 0.2))
        if not (X0 + 0.06 < x < X1 - 0.06 and Z0 + 0.06 < z < Z1 - 0.1) or (12.45 < x < 13.6 and z > 2.9):
            continue
        q = Shape("q").use("fallen")
        size = min(0.012 + r.expovariate(1 / 0.022), 0.12)
        plate_of(q, (0, 0, 0), size, r, 0.012 if size > 0.03 else 0.006, 0.0, (5, 9), 0.3, 0.6, 0.12, sharp=False, dust=0.8)
        ox, oy = r.uniform(150, 850), r.uniform(150, 850)
        q.uv = [((ox + v.x * 1700) / 2048, 1 - (oy + v.z * 1700) / 2048) for v in q.v]
        s.add(q, move(x, 0.001, z))
    s.use("crumb")
    for _ in range(1000):
        way = r.random()
        if way < 0.45:
            x, z = r.gauss(HOLE[0], 0.6), r.gauss(HOLE[1] + 0.2, 0.6)
        elif way < 0.8:
            side = r.randint(0, 3)
            off = abs(r.gauss(0, 0.16)) + 0.03
            x, z = [(X0 + off, r.uniform(Z0, Z1)), (X1 - off, r.uniform(Z0, Z1)), (r.uniform(X0, X1), Z0 + off), (r.uniform(X0, X1), Z1 - off)][side]
        else:
            x, z = r.uniform(X0, X1), r.uniform(Z0, Z1)
        if X0 + 0.03 < x < X1 - 0.03 and Z0 + 0.03 < z < Z1 - 0.03 and not (12.5 < x < 13.6 and z > 4.2):
            crumb(s, (x, 0, z), min(0.003 + r.expovariate(1 / 0.007), 0.04), r, 0.5)
    for _ in range(90):               # flakes of paint under the walls that shed them
        side = r.randint(0, 2)
        off = abs(r.gauss(0, 0.2)) + 0.03
        x, z = [(X0 + off, r.uniform(Z0, Z1)), (X1 - off, r.uniform(Z0, Z1)), (r.uniform(X0, 12.2), Z1 - off)][side]
        plate_of(s, (x, 0.0005, z), r.uniform(0.01, 0.045), r, 0.0014, r.uniform(0.1, 0.5), (6, 10), r.uniform(0.35, 0.75), 0.9, 0.25, dust=0.4)
    # Timber: a joist end and two lengths of lath.
    s.use("veneer")
    for x, z, ln, wd, th, turn, tip in ((11.35, 1.75, 0.95, 0.09, 0.024, 0.25, 0.0), (11.7, 1.5, 0.6, 0.05, 0.02, -0.4, 0.02), (14.0, 2.35, 0.7, 0.035, 0.008, 0.9, 0.0), (15.3, 0.6, 1.1, 0.1, 0.03, 1.5, 0.0)):
        q = Shape("q").use("veneer")
        q.box((-ln / 2, 0.001, -wd / 2), (ln / 2, th, wd / 2), 0.6, 0.002, 0.8, 0.12)
        sd = r.random() * 9
        q.v = [v + Vector((0, 0, 0)) if abs(v.x) < ln * 0.47 else v + Vector((0.03 * wobble((0, v.y * 60, v.z * 40), 1.0, sd) * math.copysign(1, v.x), 0, 0)) for v in q.v]
        q.uv = [grain(v.x, v.z + v.y, 1, sd) for v in q.v]
        s.add(q, move(x, 0.0, z, turn) @ Matrix.Rotation(tip, 4, 'Z'))
    s.finish(angle=38, shade=0.12, rays=18, ground=0.0)
    for k in range(3):
        q = Shape("slab_%d" % k)
        slab_piece(q, 60.0 + k * 7, [0.52, 0.4, 0.34][k], [0.44, 0.5, 0.3][k], 0.0, k % 2)
        q.finish(angle=38, shade=0.12, rays=18, ground=0.0)
    kit.export("debris")


# ---------------------------------------------------------------- desk and cabinet

def plank(s, lo, hi, worn, along='x', wear=0.4, ch=0.0025, dust=0.8, seed=0.0, cut=0.16, mat="veneer"):
    q = Shape("q").use(mat)
    q.box(lo, hi, wear, ch, dust, cut)
    out = []
    for v in q.v:
        a, b = (v.x, v.z + v.y) if along == 'x' else ((v.y, v.x + v.z) if along == 'y' else (v.z, v.x + v.y))
        out.append(grain(a, b, worn, seed))
    q.uv = out
    s.add(q)


def desk():
    kit.fresh()
    W, D, H = 1.32, 0.66, 0.75
    s = Shape("desk").use("veneer")
    # The top: veneer lifting at the near corner, a bite out of the front edge.
    def top(u, v):
        x, z = (u - 0.5) * (W + 0.05), (0.5 - v) * (D + 0.05)
        return Vector((x, H - 0.006 * (1 - (2 * u - 1) ** 2) + 0.0012 * wobble((x * 5, z * 5, 0), 1.0, 3), z))

    def whole(u, v):
        d = v * (D + 0.05)
        return min(0.5, d - 0.004 - 0.018 * max(0.0, wobble((u * 9, 0, 0), 1.0, 4, 4)) - 0.05 * math.exp(-((u - 0.7) / 0.03) ** 2), (1 - v) + 0.01, min(u, 1 - u) + 0.004)
    s.sheet(26, 13, whole, top, 0.026, lambda u, v: grain(u * W, v * D, 0, 2.0), lambda u, v: (0.3 + 0.4 * smooth(0.06, 0.0, min(u, 1 - u, v, 1 - v)), 1.0, 0.0), True, 0.8, None, 0.1, 1)
    for sx in (-1, 1):       # two pedestals of three drawers, each a carcass of boards
        x0, x1 = (sx * (W / 2 - 0.02), sx * (W / 2 - 0.42))
        a, b = min(x0, x1), max(x0, x1)
        for k, x in enumerate((a, b - 0.018)):
            plank(s, (x, 0.05, -D / 2 + 0.01), (x + 0.018, H - 0.027, D / 2 - 0.02), 1 if (k + sx) % 2 else 0, 'y', seed=k + sx * 2)
        plank(s, (a, 0.05, -D / 2 + 0.005), (b, H - 0.027, -D / 2 + 0.013), 1, 'x', seed=5 + sx)
        plank(s, (a, 0.05, -D / 2 + 0.02), (b, 0.066, D / 2 - 0.02), 0, 'x', seed=6)
        for y in (0.262, 0.478, 0.7):
            plank(s, (a + 0.018, y, -D / 2 + 0.02), (b - 0.018, y + 0.014, D / 2 - 0.022), 0, 'x', seed=y)
        for x in (a + 0.02, b - 0.06):
            for z in (-D / 2 + 0.03, D / 2 - 0.08):
                plank(s, (x, 0.0, z), (x + 0.04, 0.052, z + 0.045), 0, 'y', seed=x)
    plank(s, (-W / 2 + 0.42, 0.62, -D / 2 + 0.01), (W / 2 - 0.42, 0.7, -D / 2 + 0.03), 1, 'x', seed=9)
    s.use("page")
    r = random.Random(9)
    for x, z, w, d, turn in ((-0.32, 0.12, 0.21, 0.297, 0.4), (-0.22, 0.2, 0.21, 0.297, -0.2), (0.12, -0.05, 0.21, 0.297, 1.3), (0.36, 0.17, 0.15, 0.21, 0.1), (-0.5, -0.08, 0.21, 0.297, 2.2)):
        sd = r.random() * 40
        ca, sa = math.cos(turn), math.sin(turn)

        def leafy(u, v, x=x, z=z, w=w, d=d, ca=ca, sa=sa, sd=sd):
            a, b = (u - 0.5) * w, (0.5 - v) * d
            px, pz = x + a * ca + b * sa, z - a * sa + b * ca
            over = max(0.0, pz - 0.35)
            y = H + 0.0015 + 0.006 * (1 + wobble((u * 2, v * 2, sd), 1.0, sd)) * (u * v) ** 0.7 - over * 0.9
            return Vector((px, y, pz - over * 0.5))
        s.sheet(7, 9, lambda u, v, sd=sd: min(u, v, 1 - u, 1 - v) + 0.03 + 0.06 * wobble((u * 4, v * 4, sd), 1.0, sd, 3), leafy, 0.0005, lambda u, v, w=w, d=d, x=x: (u * w + x * 7, v * d), lambda u, v, sd=sd: (0.6 + 0.4 * wobble((u * 3, v * 3, sd), 1.0, sd, 3), 0.8, 0.0), rim_wear=0.2, jitter=0.2, seed=int(sd))
    s.use("crumb")
    for _ in range(140):
        crumb(s, (max(-0.66, min(0.66, r.gauss(0.2, 0.35))), H, max(-0.33, min(0.33, r.gauss(-0.05, 0.16)))), min(0.0015 + r.expovariate(1 / 0.004), 0.022), r, 0.8)
    # Shut drawers on the right; the left ones are the game's (drawer_*), pulled and searched.
    s.finish(angle=30, shade=0.35, rays=30, ground=0.0)
    for k in range(3):
        q = Shape("drawer_%d" % k)
        w, d, h = 0.352, 0.52, [0.176, 0.194, 0.176][k]
        def bow(v, k=k):
            return v
        plank(q, (-w / 2 - 0.004, 0.0, -0.018), (w / 2 + 0.004, h, 0.0), 0, 'x', 0.35, 0.003, 0.4, k * 1.3)
        plank(q, (-w / 2 + 0.03, 0.03, 0.0), (w / 2 - 0.03, h - 0.03, 0.0025), 1, 'x', 0.35, 0.0015, 0.0, k * 2.3)
        for x in (-w / 2, w / 2 - 0.011):
            plank(q, (x, 0.008, -d), (x + 0.011, h - 0.03, -0.018), 1, 'z', 0.4, 0.001, 0.9, k + x)
        plank(q, (-w / 2, 0.008, -d), (w / 2, h - 0.035, -d + 0.011), 1, 'x', 0.4, 0.001, 0.9, k + 7)
        plank(q, (-w / 2, 0.006, -d), (w / 2, 0.012, -0.018), 1, 'x', 0.5, 0.0, 1.0, k + 8)
        q.use("steel")
        q.lathe_at = None
        knob = Shape("knob").use("steel")
        knob.lathe([(0.006, 0.0, 0.8), (0.0055, 0.008, 0.7), (0.0135, 0.014, 0.5), (0.0155, 0.02, 0.45), (0.012, 0.026, 0.5), (0.0004, 0.0275, 0.5)], 14)
        q.add(knob, Matrix.Translation((0, h * 0.5, 0.0025)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
        q.finish(angle=30, shade=0.2, rays=24)
    kit.export("desk")


def cabinet():
    """Four drawers of pressed steel, on its side now: the body dented where it hit, two drawers slid."""
    kit.fresh()
    W, D, H = 0.46, 0.62, 1.32
    s = Shape("cabinet").use("cabinet")

    def dent(p):
        q = Vector(p)
        for cx, cy, cz, rad, amt in ((0.23, 1.1, 0.1, 0.16, 0.035), (-0.23, 0.55, -0.12, 0.2, 0.025), (0.0, 1.32, 0.31, 0.14, 0.03), (0.23, 0.3, 0.25, 0.1, 0.02)):
            f = math.exp(-((p[0] - cx) ** 2 + (p[1] - cy) ** 2 + (p[2] - cz) ** 2) / rad ** 2) * amt
            q -= Vector((math.copysign(f, cx) if abs(cx) > 0.1 else 0, f * 0.6 if cy > 1.2 else 0, math.copysign(f * 0.3, cz)))
        q.x += 0.012 * (q.y / H) * (q.z / D)
        return q + Vector((1, 0, 0)) * (0.0015 * wobble(p, 9.0, 2))

    def panel(a, u, v, nu, nv, wear=0.4, dust=0.0, back=0.0011):
        a, u, v = Vector(a), Vector(u), Vector(v)

        def paint(p, q):
            e = min(p * u.length, (1 - p) * u.length, q * v.length, (1 - q) * v.length)
            here = a + u * p + v * q
            return wear + 0.38 * wobble(here, 3.0, 4) + 0.3 * smooth(0.02, 0.0, e) + 0.35 * smooth(0.18, 0.0, here.y), dust, 0.0
        s.sheet(nu, nv, lambda p, q: 1, lambda p, q: dent(a + u * p + v * q), back, lambda p, q: (p * u.length + a.x, q * v.length + a.y + a.z), paint, True, 1.0)
    x, z = W / 2, D / 2
    panel((x, 0, z), (0, 0, -D), (0, H, 0), 12, 24)                     # right side
    panel((-x, 0, -z), (0, 0, D), (0, H, 0), 12, 24)                    # left side
    panel((x, 0, -z), (-W, 0, 0), (0, H, 0), 8, 18)                     # back
    panel((-x, H, z), (W, 0, 0), (0, 0, -D), 10, 12, 0.5, 0.6)          # top
    panel((-x, 0.03, -z), (W, 0, 0), (0, 0, D), 4, 4, 0.7)              # floor
    for sx in (-1, 1):                                                  # the turned-in front edge
        a = (sx * x, 0, z)
        panel((sx * x - (0.022 if sx > 0 else 0), 0, z), (0.022, 0, 0), (0, H, 0), 2, 18, 0.5)
    pitch = 0.311
    for k in range(5):
        panel((-x + 0.02, 0.026 + k * pitch, z - 0.001), (W - 0.04, 0, 0), (0, 0.02, 0), 6, 1, 0.55)
    s.finish(angle=35, shade=0.3, rays=26, ground=0.0)
    for k in range(2):           # a drawer, its origin at the middle foot of its front; the second is buckled
        d = Shape("file_%d" % k).use("cabinet")
        w, h, ln = W - 0.05, pitch - 0.026, 0.56
        warp = 0.012 if k else 0.0

        def bend(p, warp=warp):
            return Vector((p[0] + warp * (p[1] / h) * 1.2, p[1] + warp * math.sin(p[0] * 9), p[2] - warp * 2 * (p[0] / w) ** 2))

        def skin(a, u, v, nu, nv, wear=0.42, dust=0.0):
            a, u, v = Vector(a), Vector(u), Vector(v)
            d.sheet(nu, nv, lambda p, q: 1, lambda p, q: bend(a + u * p + v * q), 0.0011, lambda p, q: (p * u.length + a.x + k, q * v.length + a.y + a.z),
                    lambda p, q: (wear + 0.35 * wobble(a + u * p + v * q, 4.0, 6 + k) + 0.35 * smooth(0.016, 0.0, min(p * u.length, (1 - p) * u.length, q * v.length, (1 - q) * v.length)), dust, 0.0), True, 1.0)
        skin((-w / 2, 0, 0), (w, 0, 0), (0, h, 0), 12, 8)
        for sx in (-1, 1):
            skin((sx * w / 2, 0, 0) if sx > 0 else (sx * w / 2, 0, -0.018), (0, 0, -0.018 if sx > 0 else 0.018), (0, h, 0), 1, 6, 0.6)
            skin((sx * (w / 2 - 0.012), 0.01, 0), (0, 0, -ln), (0, h - 0.05, 0), 6, 4, 0.55)
        skin((-w / 2, h, 0), (w, 0, 0), (0, 0, -0.018), 10, 1, 0.6)
        skin((-w / 2 + 0.012, 0.01, 0), (w - 0.024, 0, 0), (0, 0, -ln), 5, 6, 0.8, 1.0)
        skin((w / 2 - 0.012, 0.01, -ln), (-w + 0.024, 0, 0), (0, h - 0.09, 0), 5, 3, 0.55)
        # Pull: a bent strip over a dark recess; above it the frame that held a card.
        for y0, y1, z1 in ((0.115, 0.121, 0.022), (0.092, 0.115, 0.022)):
            d.box((-0.055, y0, 0.0), (0.055, y1, z1) if y0 > 0.11 else (0.055, y1, 0.0225), 0.6, 0.002)
            if y0 < 0.11:
                break
        d.box((-0.055, 0.095, 0.019), (0.055, 0.121, 0.0225), 0.62, 0.0012)
        for lo, hi in (((-0.045, 0.185), (0.045, 0.189)), ((-0.045, 0.222), (0.045, 0.226)), ((-0.045, 0.185), (-0.041, 0.226)), ((0.041, 0.185), (0.045, 0.226))):
            d.box((lo[0], lo[1], 0.0), (hi[0], hi[1], 0.003), 0.75, 0.0006)
        d.use("crumb")
        d.face(*[d.p((x, y, 0.0013), (x, y), 0.8) for x, y in ((-0.041, 0.189), (0.041, 0.189), (0.041, 0.222), (-0.041, 0.222))])
        d.finish(angle=35, shade=0.2, rays=22)
    kit.export("cabinet")


if __name__ == "__main__":
    for job in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) or ("walls", "paper", "ceiling", "debris", "desk", "cabinet"):
        globals()[job]()
