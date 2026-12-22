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

X0, X1, Z0, Z1 = 11.75, 15.9, -0.8, 4.5      # the room between its walls; the west one is a partition of ours
DROP = 2.62                                  # the hung ceiling
HOLE = (13.75, 1.05)                         # where the slab above has a hole in it
UP = Vector((0, 1, 0))


def move(x, y, z, turn=0.0, axis='Y'):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(turn, 4, axis)


# ---------------------------------------------------------------- plaster and brick

# name: where it starts, along, length, out of the wall, bare places (along, up, half width, half height), how much paint is gone
WALLS = {
    "north": (Vector((X0, 0, Z0)), Vector((1, 0, 0)), X1 - X0, Vector((0, 0, 1)), ((3.75, 1.2, 0.2, 0.7), (3.5, 0.4, 0.4, 0.25), (1.55, 2.3, 0.28, 0.2)), 0.6),
    "south": (Vector((X1, 0, Z1)), Vector((-1, 0, 0)), X1 - X0, Vector((0, 0, -1)), ((0.9, 1.75, 0.3, 0.5), (1.2, 1.2, 0.18, 0.4)), 0.43),
    "west": (Vector((X0, 0, Z1)), Vector((0, 0, -1)), Z1 - Z0, Vector((1, 0, 0)), ((4.7, 1.95, 0.25, 0.42), (3.05, 2.25, 0.34, 0.2), (1.1, 0.75, 0.24, 0.6)), 0.45),
    "east": (Vector((X1, 0, Z0)), Vector((0, 0, 1)), Z1 - Z0, Vector((-1, 0, 0)), ((2.1, 1.65, 0.24, 0.7), (2.35, 1.15, 0.36, 0.25), (0.6, 0.6, 0.35, 0.4)), 0.46),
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
    plaster_on(("north", "south", "east"))
    pier()
    kit.export("walls")
    kit.fresh()
    plaster_on(("west",))
    kit.export("partition")


def plaster_on(names):
    r = random.Random(5)
    for name in names:
        start, along, length, out, spots, gone = WALLS[name]
        seed = {"north": 1, "south": 2, "west": 3, "east": 4}[name]
        s = Shape("partition" if name == "west" else "wall_" + name).use("plaster")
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
            return smooth(0.75, 0.0, y) * 0.55 + 0.75 * smooth(0.25, 0.9, wobble((u * 0.9, y * 0.22, seed), 1.0, seed + 8)) + (0.8 if name == "north" else 0.0)
        s.torn(hold, 0.005, 0.004, bed, 0.017, lambda u, y: (u + seed * 1.7, y), lambda u, y: (0.12 + 0.6 * smooth(0.03, 0.0, hold(u, y)), damp(u, y), 0.0), 0.2, ((0.03, 3),), 1.0, seed)
        if name != "north":           # the back wall was papered on the bare plaster
            s.torn(coat, 0.0052, 0.006, skin, 0.0022, lambda u, y: (u + seed * 1.7, y), lambda u, y: (0.0, damp(u, y), 1.0), 0.22, ((0.022, 3),), 1.0, seed + 40)
        s.use("mortar")
        # A bed of mortar behind all of it: any hole in the plaster, however small, must end in a wall.
        beds = ((0.0, 2.15, 0.0, 3.0), (3.5, length, 0.0, 3.0), (2.15, 3.5, 2.12, 3.0)) if name == "south" else ((0.0, length, 0.0, 3.0),)
        for u0, u1, y0, y1 in beds:
            s.face(*[s.p(start + along * u + UP * y + out * 0.0015, (u, y), 0.3, 0.2) for u, y in ((u0, y0), (u1, y0), (u1, y1), (u0, y1))])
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
                q.uv = [grain(v.x + v.z * 0.3, v.y + v.z, 1, u) for v in q.v]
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


def pier():
    """The brick pier by the door, its corner knocked off down to the bricks and the ties."""
    r = random.Random(12)
    s = Shape("pier").use("plaster")
    x0, x1, z0, h = 11.76, 12.31, 4.1, 3.0
    faces = [(Vector((x1, 0, Z1)), Vector((0, 0, -1)), Vector((1, 0, 0)), 0.4), (Vector((x1, 0, z0)), Vector((-1, 0, 0)), Vector((0, 0, -1)), 0.55)]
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
        e0, e1 = (0.0 if base < 0.1 else 0.018 / wide), (0.0 if base > 0.3 else 0.018 / wide)      # round a free corner, not into the wall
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
    length = X1 - X0
    w, h = int(length / CELLS) + 1, int(2.62 / CELLS) + 1
    side = max(w, h)
    x, y = np.meshgrid(np.arange(w) * CELLS, np.arange(h) * CELLS)

    def grain_of(beta, sd, lo, hi):
        return tex.fbm(side, side, beta, sd, lo, hi)[:h, :w]
    big, fine = grain_of(1.9, 91, 1.2, 30), grain_of(1.1, 92, 6, 220)
    left = big * 0.75 + fine * 0.2 - 0.36 - 0.25 * np.clip(1 - y / 0.3, 0, 1)
    # It lets go a length at a time, from the top or a seam, and folds over a crease: [middle, height, half width, lean, how much is bare above, how far it hangs].
    tears = [(1.22, 1.74, 0.25, 0.24, 0.8, 0.66), (1.76, 1.2, 0.2, -0.34, 0.42, 0.46), (2.28, 1.9, 0.26, -0.2, 0.7, 0.86), (2.8, 1.02, 0.23, 0.4, 0.75, 0.4),
             (3.34, 1.98, 0.25, 0.14, 0.6, 0.6), (0.7, 2.02, 0.24, -0.22, 0.5, 0.5), (3.88, 1.36, 0.2, 0.3, 0.55, 0.42)]
    for cx, cy, half, lean, bare_up, _ in tears:
        across = (y - cy) - lean * (x - cx) + (fine - 0.5) * 0.02
        ragged = (fine - 0.5) * 0.16 + (big - 0.5) * 0.3
        along = np.abs(x - cx) - half * (1.0 - 0.45 * np.clip(across / bare_up, 0, 1)) + ragged * np.clip(across * 5, 0, 1)
        left = np.minimum(left, np.maximum(np.maximum(-across, along), across - bare_up + ragged) * 2)
    for cu, cy, ru, ry in WALLS["north"][4]:
        left = np.minimum(left, (np.hypot((x - cu) / ru, (y - cy) / ry) - 1.35 + (fine - 0.5) * 0.4) * 0.4)
    # The lengths part a finger's width where the paste failed.
    seam = np.abs((x + 0.1) % 0.53 - 0.265)
    left = np.minimum(left, (0.262 - seam) * 4 + (big - 0.55) * 0.25)
    keep = Field(left, CELLS)
    near = Field(tex.blur((left > 0).astype(np.float32), 3.0), CELLS)

    def skin(u, v):
        loose = smooth(0.0, 0.6, wobble((u * 2.3, v * 1.7, 3), 1.0, 61, 2))
        return Vector((X0 + u, v, Z0 + FRONT + 0.0045 + 0.002 * wobble((u * 6, v * 3, 0), 1.0, 5) + (0.002 + 0.028 * loose) * min(1.0, 2 * max(0.0, 1 - near(u, v))) ** 1.7))

    def page(u, v):             # metres; the shader finds the place in the atlas, pixel by pixel
        return (u, v)
    s.torn(keep, 0.0045, 0.004, skin, 0.0012, page, lambda u, v: (0.1, 0.0, 0.0), 0.2, ((0.03, 3),), 0.0, 3)
    # The lengths themselves, still held along the crease, fallen forward over it: what you see is their back.
    s.finish(angle=60, shade=0.2, rays=26)
    s = Shape("peels").use("paper")       # apart from the rest: these throw the torch's shadow on the wall
    for k, (cx, cy, half, lean, _, ln) in enumerate(tears):
        ax = Vector((1, lean, 0)).normalized()
        up = Vector((-ax.y, ax.x, 0))
        sd = 11.0 + k * 3.7
        run = half * 2 * math.sqrt(1 + lean * lean)

        def shape(u, v):
            side = min(u, 1 - u)
            tip = 1.0 - 0.5 * abs(u - 0.3 - 0.4 * (k % 2)) - v
            return min(side - 0.02 - 0.32 * v * max(0.0, wobble((v * 2.2, u > 0.5, sd), 1.0, sd, 3) + 0.35), tip * 0.8) + 0.05 * wobble((u * 9, v * 12, sd), 1.0, sd, 3) * min(1.0, v * 5)

        def fall(u, v):
            """Out from the wall along the crease, over, and straight down under its own weight, rolled in at the sides."""
            q = Vector((X0 + cx, cy - 0.012 + 0.022 * wobble((u * 2.3, 1, sd), 1.0, sd, 3), Z0 + FRONT + 0.006)) + ax * ((u - 0.5) * run)
            rad = 0.034 + 0.03 * wobble((u * 1.5, 0, sd), 1.0, sd)
            t = v * ln
            turn = min(t / rad, math.pi * (0.92 + 0.04 * math.sin(sd)))
            rest = max(0.0, t - rad * turn) if turn >= math.pi * 0.85 else 0.0
            q += up * (rad * math.sin(turn)) + Vector((0, 0, 1)) * (rad * (1 - math.cos(turn)))
            down = (-up * 0.35 + Vector((0, -1.0, 0))).normalized()
            q += down * rest
            far = rest / ln
            roll = (0.085 + 0.05 * math.sin(sd * 2 + (3 if u > 0.5 else 0))) * abs(2 * u - 1) ** 2.4 * min(1.0, rest * 4)
            wave = 0.042 * wobble((u * 1.6, v * 2.4, sd), 1.0, sd + 1, 2) + 0.011 * wobble((u * 6, v * 7, sd), 1.0, sd + 2, 2)
            q += Vector((0, 0, 1)) * (roll + wave * min(1.0, rest * 6) + 0.2 * far ** 2.5 + 0.04 * rest)
            q += ax * ((0.5 - u) * roll * 1.4)
            return q
        s.sheet(11, 17, shape, fall, 0.0012, lambda u, v: page(cx + (u - 0.5) * run, cy + v * ln), lambda u, v: (1.0, 0.25, 0.0), rim_wear=1.0, jitter=0.15, seed=k)
    s.finish(angle=60, shade=0.2, rays=26)
    kit.export("paper")


# ---------------------------------------------------------------- ceiling

CELL = 0.6
COLS, ROWS = 7, 9            # x from X0 - 0.1, z from Z0 - 0.05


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
    gone = {(3, 2), (3, 3), (3, 4), (2, 3), (4, 2), (1, 1), (5, 4), (0, 4), (5, 0), (2, 6), (4, 7), (1, 7), (6, 2)}
    # Boards that hold on by one side: (which edge, how steep).
    hangs = {(2, 2): ("x0", 0.95), (4, 3): ("x1", 0.7), (2, 4): ("z1", 0.62), (4, 4): ("x1", 1.15), (1, 3): ("z0", 0.45), (3, 5): ("z1", 0.4), (5, 2): ("x1", 0.55), (3, 1): ("z0", 0.85), (5, 6): ("x1", 0.5), (1, 5): ("x0", 0.7)}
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
            belly = r.uniform(0.002, 0.012) if wet < 0.5 else r.uniform(0.02, 0.07)
            hinge = hangs.get((i, j))
            quarter, fu, fv = r.randint(0, 3), r.random() < 0.5, r.random() < 0.5
            pic = 0 if wet < 0.5 else 1
            bites = [(r.random(), r.choice((0.0, 1.0)), r.uniform(0.05, 0.16)) for _ in range(r.randint(1, 4))]

            def at(u, v):
                px, pz = lerp(a, b, u), lerp(c, d, v)      # this way round it faces the floor and is thick upwards
                y = DROP + 0.0035 + hung(px, pz)
                if not hinge:
                    return Vector((px, y - belly * 16 * u * (1 - u) * v * (1 - v) * (1 + 0.4 * wobble((u * 2, v * 2, sd), 1.0, sd)), pz))
                edge, steep = hinge
                t = {"x0": u, "x1": 1 - u, "z0": v, "z1": 1 - v}[edge]
                size = (b - a) if edge[0] == "x" else (d - c)
                along, down = 0.0, 0.0
                for q in range(6):           # soaked board does not swing like a door, it bends on the way down
                    ang = steep * min(1.0, 0.45 + 0.9 * t * (q + 0.5) / 6) * (1 + 0.12 * wobble((u * 2, v * 2, sd), 1.0, sd))
                    along += math.cos(ang) * t * size / 6
                    down += math.sin(ang) * t * size / 6
                if edge == "x0":
                    px = a + along
                elif edge == "x1":
                    px = b - along
                elif edge == "z0":
                    pz = c + along
                else:
                    pz = d - along
                return Vector((px, y - down, pz))

            def whole(u, v):
                """Crumbled along every edge, bitten at a few, and what hangs has lost its far corner."""
                f = min(u, 1 - u, v, 1 - v) * 1.6 + 0.012 + 0.05 * wobble((u * 8, v * 8, sd), 1.0, sd, 2) - 0.02 * (wet > 0.3)
                for along, side, size in bites:
                    p, q = (u, v) if side else (v, u)
                    f = min(f, math.hypot((p - along) * 0.8, q - (0.0 if along < 0.5 else 1.0)) - size + 0.09 * wobble((u * 7, v * 7, sd), 1.0, sd + 1, 2))
                if hinge:
                    t = {"x0": u, "x1": 1 - u, "z0": v, "z1": 1 - v}[hinge[0]]
                    w = v if hinge[0][0] == "x" else u
                    f = min(f, 1.32 - t - 0.62 * (w if sd % 2 < 1 else 1 - w) + 0.2 * wobble((u * 3, v * 3, sd), 1.0, sd, 4))
                return f

            def skin(u, v):
                u, v = (1 - u if fu else u), (1 - v if fv else v)
                for _ in range(quarter):
                    u, v = v, 1 - u
                return atlas(pic * 1024 + 6, 6, pic * 1024 + 1018, 1018, u, v)
            boards.sheet(9, 9, whole, at, 0.02, skin, lambda u, v: (0.05, 0.0, 0.0), True if hinge else "rim", 0.95, None, 0.18, i * 20 + j, 0.0, 0.0165)
    # Above it: dark, joists, a slab with a hole, wool hanging down.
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
    rest.use("wool")
    for k in range(7):                  # rock wool: a batt that slid through the gap and hangs by its own fibres, thick and frayed
        a, sd = 6.283 * (k + r.uniform(-0.3, 0.3)) / 7, r.random() * 70
        cx, cz = hx + math.cos(a) * r.uniform(0.42, 0.75), hz + math.sin(a) * r.uniform(0.36, 0.66)
        w, h, turn = r.uniform(0.12, 0.3), r.uniform(0.14, 0.38), r.uniform(0, 3.14)
        dx, dz = math.cos(turn), math.sin(turn)

        def fray(u, v):
            return min(min(u, 1 - u) * (1.2 - 0.6 * v), (1 - v) * 0.7) - 0.02 + 0.22 * wobble((u * 3.2, v * 2.6, sd), 1.0, sd, 3) * min(1.0, v * 4) + 0.07 * wobble((u * 14, v * 14, sd), 1.0, sd, 2)

        def droop(u, v):
            n = 0.035 * wobble((u * 2.2, v * 2.2, sd), 1.0, sd + 1, 2) + 0.016 * wobble((u * 8, v * 8, sd), 1.0, sd + 2, 3)
            off = (u - 0.5) * w * (1 - 0.35 * v)
            return Vector((cx + dx * off - dz * n, 2.955 - v * h - 0.03 * abs(math.sin(sd + u * 5)), cz + dz * off + dx * n))
        rest.sheet(9, 11, fray, droop, 0.022, lambda u, v: (u * w + sd, v * h), lambda u, v: (0.35 + 0.6 * wobble((u * 7, v * 7, sd), 1.0, sd, 2), 0.0, 0.0), True, 0.2, None, 0.3, k, 0.0, 0.02)
    rest.use("cable")
    for x, z, ln in ((12.45, 2.35, 0.42), (14.75, 0.5, 0.6), (13.05, 0.15, 0.3)):
        pts = [Vector((x + 0.02 * math.sin(k), 2.95 - k * (ln + 0.33) / 9, z + 0.012 * math.cos(k * 1.4))) for k in range(10)]
        pts += [pts[-1] + Vector((0.02, -0.02, 0.01)), pts[-1] + Vector((0.05, -0.01, 0.02)), pts[-1] + Vector((0.06, 0.03, 0.02))]
        rest.tube(pts, 0.0035, 6, 0.4)
    bars.finish(angle=30, shade=0.2, rays=16)
    boards.finish(angle=50, shade=0.25, rays=20, among=(bars,))
    rest.finish(angle=45, shade=0.3, rays=16)
    kit.export("ceiling")


# ---------------------------------------------------------------- on the floor

def slab_piece(s, sd, w, d, thick=0.02, mat="fallen", pic=0, fine=9, chew=1.0):
    """A piece of what came down: ceiling board 2 cm thick, or a slab of ceiling plaster up to 5. No side of it is straight."""
    # It broke along four or five straight cracks; only the edge itself is crumbled.
    pick = random.Random(int(sd * 100))
    n = 4 if pick.random() < 0.6 else 5
    cracks = [(math.tau * (k + pick.uniform(-0.4, 0.4)) / n + sd, pick.uniform(0.2, 0.55)) for k in range(n)]

    def edge(u, v):
        e = min(off - (u - 0.5) * math.cos(a) - (v - 0.5) * math.sin(a) for a, off in cracks)
        return min(e, min(u, 1 - u, v, 1 - v) + 0.01) + 0.03 * chew * wobble((u * 5, v * 5, sd), 1.0, sd + 1, 3) + 0.014 * wobble((u * 14, v * 14, sd), 1.0, sd, 2)

    def at(u, v):
        return Vector(((u - 0.5) * w, thick + 0.01 * (u - 0.4) ** 2 + 0.004 * wobble((u * 3, v * 3, sd), 1.0, sd), (0.5 - v) * d))
    k, m = min(w / 0.6, 1), min(d / 0.6, 1)
    uv = (lambda u, v: atlas(pic * 1024 + 6, 6, pic * 1024 + 1018, 1018, u * k, v * m)) if mat == "fallen" else (lambda u, v: (u * w + sd, v * d))
    tone = 0.45 + 0.35 * wobble((sd, 1, 1), 1.0, 3)
    s.use(mat).sheet(fine, fine, edge, at, thick, uv, lambda u, v: ((0.2 if mat == "fallen" else tone) + 0.3 * wobble((u * 4, v * 4, sd), 1.0, sd), 0.6, 0.0), True, 0.7 if mat == "fallen" else min(1.0, tone + 0.15), None, 0.22, int(sd * 7), 0.0, thick * 0.83 if mat == "fallen" else thick)


class Ground:
    """How high the floor has grown, on a grid; what falls next lies on it, tilted by what it lies on."""

    def __init__(self):
        self.g = 0.025
        self.a = np.zeros((int((Z1 - Z0) / self.g) + 2, int((X1 - X0) / self.g) + 2))

    def cells(self, x, z, w, d, turn):
        ca, sa = math.cos(turn), math.sin(turn)
        reach = math.hypot(w, d) * 0.5
        i0, i1 = int((x - reach - X0) / self.g), int((x + reach - X0) / self.g) + 1
        j0, j1 = int((z - reach - Z0) / self.g), int((z + reach - Z0) / self.g) + 1
        i, j = np.meshgrid(np.arange(max(i0, 0), min(i1, self.a.shape[1])), np.arange(max(j0, 0), min(j1, self.a.shape[0])))
        px, pz = X0 + i * self.g - x, Z0 + j * self.g - z
        u, v = px * ca - pz * sa, px * sa + pz * ca
        ok = (np.abs(u) < w * 0.46) & (np.abs(v) < d * 0.46)
        return i[ok], j[ok], px[ok], pz[ok]

    def lay(self, x, z, w, d, turn, thick, steep=0.42):
        """Put a flat thing down; gives the transform for a piece whose underside is y = 0."""
        i, j, px, pz = self.cells(x, z, w, d, turn)
        if len(i) < 3:
            return move(x, 0.001, z, turn)
        h = self.a[j, i]
        m = np.stack([px, pz, np.ones(len(i))], 1)
        gx, gz, _ = np.linalg.lstsq(m, h, rcond=None)[0]
        k = min(1.0, steep / max(math.hypot(gx, gz), 1e-6))
        gx, gz = gx * k, gz * k
        lift = float(np.quantile(h - gx * px - gz * pz, 0.93))
        self.a[j, i] = np.maximum(h, lift + gx * px + gz * pz + thick * 0.9)
        n = Vector((-gx, 1, -gz)).normalized()
        return Matrix.Translation((x, lift + 0.001, z)) @ UP.rotation_difference(n).to_matrix().to_4x4() @ Matrix.Rotation(turn, 4, 'Y')

    def __call__(self, x, z):
        i, j = min(max(int((x - X0) / self.g), 0), self.a.shape[1] - 1), min(max(int((z - Z0) / self.g), 0), self.a.shape[0] - 1)
        return float(self.a[j, i])


def heap_spot(r):
    """Where things ended up: swept to both sides by whoever last walked through, thickest on the right under the open ceiling."""
    way = r.random()
    if way < 0.4:
        return X0 + 0.08 + abs(r.gauss(0.32, 0.26)), r.uniform(-0.55, 3.1)
    if way < 0.86:
        return min(X1 - 0.08, 15.05 + r.gauss(0.0, 0.42)), r.triangular(-0.5, 3.7, 1.5)
    return r.uniform(12.4, 14.6), Z0 + 0.1 + abs(r.gauss(0.2, 0.25))


def debris():
    kit.fresh()
    r = random.Random(30)
    s, g = Shape("debris"), Ground()
    lane = lambda x, z, w: 12.72 + w * 0.4 < x < 14.38 - w * 0.4      # a way through is left open
    def ok(x, z, w):
        return X0 + 0.04 + w * 0.35 < x < X1 - 0.04 - w * 0.35 and Z0 + 0.05 + w * 0.3 < z < Z1 - 0.1 - w * 0.3 and not (12.3 < x < 13.75 and z > 3.0)
    made = 0
    # Plaster slabs and boards first, big to small, so the small lie on the big.
    for k in range(900):
        if made >= 62:
            break
        size = lerp(0.58, 0.16, min(made / 50, 1)) * r.uniform(0.75, 1.1)
        x, z = heap_spot(r)
        if not ok(x, z, size) or lane(x, z, -size * 0.8):
            continue
        plaster = r.random() < 0.68
        w, d, turn = size, size * r.uniform(0.6, 0.95), r.uniform(0, 6.28)
        thick = r.uniform(0.022, 0.056) if plaster else 0.022
        q = Shape("q")
        slab_piece(q, 2.0 + made * 1.7, w, d, thick, "slab" if plaster else "fallen", made % 2, 6 if size > 0.3 else 4, 1.0)
        s.add(q, g.lay(x, z, w * 0.85, d * 0.85, turn, thick))
        made += 1
    for _ in range(680):                 # broken bits of both
        x, z = heap_spot(r) if r.random() < 0.72 else (r.uniform(X0 + 0.1, X1 - 0.1), r.uniform(Z0 + 0.1, 4.0))
        size = min(0.012 + r.expovariate(1 / 0.022), 0.1) * (0.6 if lane(x, z, 0) else 1.0)
        if not ok(x, z, size):
            continue
        plaster = r.random() < 0.6
        thick = min(r.uniform(0.2, 0.45) * size, 0.03) if plaster else min(0.02, size * 0.4)
        q = Shape("q").use("slab" if plaster else "fallen")
        plate_of(q, (0, 0, 0), size, r, thick, 0.0, (4, 7), r.uniform(0.0, 0.5), r.uniform(0.0, 0.55), 0.02, sharp=r.random() < 0.6, dust=0.4)
        if not plaster:
            ox, oy = r.uniform(150, 850), r.uniform(150, 850)
            q.uv = [((ox + (v.x + v.y) * 1700) / 2048, 1 - (oy + (v.z + v.y) * 1700) / 2048) for v in q.v]
        s.add(q, g.lay(x, z, size * 1.6, size * 1.2, r.uniform(0, 6.28), thick, 0.7))
    # Paper out of the boxes and the desk: some on top, some half under.
    s.use("page")
    for k in range(10):
        x, z = (r.uniform(12.6, 14.6), r.uniform(-0.2, 3.0)) if k < 6 else heap_spot(r)
        sd = r.random() * 60
        if not ok(x, z, 0.15):
            continue
        q = Shape("q").use("page")
        q.sheet(5, 6, lambda u, v: min(u, 1 - u, v, 1 - v) + 0.05 + 0.09 * wobble((u * 4, v * 4, sd), 1.0, sd, 2), lambda u, v: Vector(((u - 0.5) * 0.21, 0.002 + 0.016 * max(0.0, wobble((u * 1.6, v * 1.6, sd), 1.0, sd, 2)), (0.5 - v) * 0.297)),
                0.0005, lambda u, v: (u * 0.21 + sd, v * 0.297), lambda u, v: (0.25 + 0.5 * wobble((u * 3, v * 3, sd), 1.0, sd, 3), 0.7, 0.0), rim_wear=0.2)
        s.add(q, g.lay(x, z, 0.18, 0.25, r.uniform(0, 6.28), 0.001, 0.6))
    s.use("crumb")
    for _ in range(950):
        x, z = heap_spot(r) if r.random() < 0.75 else (r.uniform(X0, X1), r.uniform(Z0, Z1))
        if X0 + 0.03 < x < X1 - 0.03 and Z0 + 0.03 < z < Z1 - 0.03 and not (12.4 < x < 13.7 and z > 4.1):
            crumb(s, (x, g(x, z), z), min(0.003 + r.expovariate(1 / 0.007), 0.036), r, 0.5)
    # Timber: a board stood against the partition, laths and a joist end in the heaps.
    for x, z, y, ln, wd, th, turn, tip in ((12.02, 3.02, 0.42, 1.0, 0.09, 0.024, 1.25, 1.05), (12.55, 2.72, 0.0, 0.75, 0.07, 0.022, 0.5, 0.0), (14.35, 1.95, 0.0, 0.8, 0.035, 0.008, 0.9, 0.0), (15.0, 0.75, 0.0, 1.05, 0.1, 0.03, 0.25, 0.0), (14.6, 3.1, 0.0, 0.6, 0.035, 0.008, 2.0, 0.0)):
        q = Shape("q").use("veneer")
        q.box((-ln / 2, 0.0, -wd / 2), (ln / 2, th, wd / 2), 0.6, 0.002, 0.8, 0.12)
        sd = r.random() * 9
        q.v = [v if abs(v.x) < ln * 0.47 else v + Vector((0.03 * wobble((0, v.y * 60, v.z * 40), 1.0, sd) * math.copysign(1, v.x), 0, 0)) for v in q.v]
        q.uv = [grain(v.x + v.y * 0.3, v.z + v.y, 1, sd) for v in q.v]
        s.add(q, (move(x, y, z, turn) @ Matrix.Rotation(tip, 4, 'Z')) if tip else g.lay(x, z, ln, wd * 2, turn, th))
    s.finish(angle=38, shade=0.16, rays=20, ground=0.0)
    print("heaps up to %.2f m, in the lane %.3f m" % (g.a.max(), g.a[:, int((12.95 - X0) / g.g):int((14.1 - X0) / g.g)].max()))
    for k in range(4):
        q = Shape("slab_%d" % k)
        slab_piece(q, 60.0 + k * 7, [0.46, 0.38, 0.3, 0.34][k], [0.4, 0.44, 0.26, 0.24][k], [0.02, 0.036, 0.03, 0.02][k], "slab" if k in (1, 2) else "fallen", k % 2)
        q.finish(angle=38, shade=0.12, rays=18, ground=0.0)
    kit.export("debris")


# ---------------------------------------------------------------- desk and cabinet

def plank(s, lo, hi, worn, along='x', wear=0.4, ch=0.0025, dust=0.8, seed=0.0, cut=0.16, mat="veneer"):
    q = Shape("q").use(mat)
    q.box(lo, hi, wear, ch, dust, cut)
    out = []
    for v in q.v:
        a, b = (v.x + v.y * 0.2, v.z + v.y) if along == 'x' else ((v.y + v.z * 0.2, v.x + v.z) if along == 'y' else (v.z + v.y * 0.2, v.x + v.y))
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
