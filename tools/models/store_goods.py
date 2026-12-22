"""Tins and cardboard boxes for the storeroom shelves: seams, rings and beads on the tins, torn labels that stand off the
metal, boxes that went soft in the damp and were crushed by what stood on them.

    blender -b --factory-startup -P tools/models/store_goods.py -- [tins] [boxes]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector

import store_kit as kit
from store_kit import Shape, lerp, smooth, wobble


def atlas(x0, y0, x1, y1, u, v):
    """A place in store_paper: pixels from the top left of the 2048 picture; v runs up."""
    return (lerp(x0, x1, u) / 2048.0, 1.0 - lerp(y1, y0, v) / 2048.0)


# ---------------------------------------------------------------- tins

def tin(name, seed, r=0.042, h=0.112, look=0, left=0.62, swell=0.0, ribs=0, dents=(), rust=0.7, lid=True, curl=0.006, faces=((0.0, 1.0),)):
    s = Shape(name).use("tin")
    rnd = random.Random(seed)

    def out(p):
        """Dents: (angle, height, how wide, how deep)."""
        q = Vector((p.x, 0, p.z))
        if q.length > 1e-4:
            a = math.atan2(p.x, p.z)
            push = wobble((math.sin(a) * 1.2, p.y * 9, math.cos(a) * 1.2), 1.0, seed) * 0.0006
            for da, dy, dw, dd in dents:
                gap = abs((a - da + math.pi) % math.tau - math.pi) * r
                push -= dd * math.exp(-(gap * gap + (p.y - dy) ** 2) / dw ** 2)
            q *= max(0.15, 1 + push / r) if q.length > r * 0.5 else 1.0
        return Vector((q.x, p.y, q.z))

    def worn(p, base):
        return base + 0.2 * wobble((p.x * 30, p.y * 26, p.z * 30), 1.0, seed + 3)
    lip = [(r - 0.0034, 0.0004, 0.95), (r + 0.0018, 0.0, 1), (r + 0.0027, 0.0008, 0.85), (r + 0.0027, 0.003, 0.85), (r + 0.0018, 0.0037, 1), (r + 0.0001, 0.0042, 1)]
    body = []
    steps = 9
    for k in range(steps + 1):
        y = lerp(0.006, h - 0.006, k / steps)
        body.append((r, y, rust + 0.25 * smooth(0.02, 0.0, y) + 0.2 * smooth(h - 0.018, h, y)))
    if ribs:
        body = []
        for k in range(ribs * 4 + 1):
            y = lerp(0.028, h - 0.028, k / (ribs * 4))
            body.append((r - 0.0011 * (1 - math.cos(k * math.pi * 0.5)) * 0.5 * (1 if 0 < k < ribs * 4 else 0), y, rust + 0.12 * (k % 4 == 0)))
        body = [(r, 0.006, 1.0), (r, 0.016, rust)] + body + [(r, h - 0.016, rust), (r, h - 0.006, rust + 0.15)]
    top = [(r + 0.0001, h - 0.0042, 1), (r + 0.0018, h - 0.0037, 1), (r + 0.0027, h - 0.003, 0.85), (r + 0.0027, h - 0.0008, 0.85), (r + 0.0018, h, 0.9), (r + 0.0002, h, 0.95), (r - 0.0007, h - 0.001, 1), (r - 0.001, h - 0.0038, 1)]
    first = len(s.v)
    rows = s.lathe(lip + body + top, 32, rust, out, r)
    for row in rows:
        for i in row:
            w, d, k = s.c[i]
            s.c[i] = (worn(s.v[i], w), d, k)

    def disc(profile, up, dome):
        rows = s.lathe([(q[0], q[1] + dome * max(0.0, 1 - (q[0] / (r - 0.002)) ** 2), q[2]) for q in profile], 32, rust, out, r, 1.0 if up else 0.0)
        for row in rows:
            for i in row:
                s.uv[i] = (s.v[i].x + 0.3, s.v[i].z + 0.1)
                s.c[i] = (worn(s.v[i], s.c[i][0]), s.c[i][1], 0.0)
    t = h - 0.0038
    rings = [(r - 0.001, t, 1), (r - 0.0022, t - 0.0004, 1), (r - 0.0036, t, 0.85), (r - 0.0052, t + 0.0013, 0.5), (r - 0.0072, t + 0.0013, 0.5), (r - 0.0086, t + 0.0001, 0.85)]
    for k, q in enumerate((0.029, 0.0215)):
        rings += [(q, t + 0.0001, 0.75), (q - 0.0013, t + 0.0012, 0.45), (q - 0.0028, t + 0.0012, 0.45), (q - 0.0041, t + 0.0001, 0.8)]
    rings.append((0.0004, t + 0.0002, 0.62))
    if lid:
        disc(rings, True, swell)
    else:
        # Opened with a key long ago: bare inside, the lid still hanging on by a finger's width.
        n0 = len(s.v)
        inner = [(r - 0.001, h - 0.0038, 1), (r - 0.0016, h - 0.005, 1)] + [(r - 0.0014, lerp(h - 0.01, 0.004, k / 8), 0.9) for k in range(9)] + [(0.0004, 0.004, 1)]
        s.lathe(inner, 36, 0.95, out, r)
        q = Shape("lid").use("tin")
        rr = [(max(a - 0.0012 * (1 if a > 0.03 else 0), 0.0004), b - t, c) for a, b, c in rings[1:]]
        rows = q.lathe(rr, 36, 0.9)
        rows = q.lathe([(a, b - 0.0005, 1) for a, b, _ in reversed(rr)], 36, 0.9)
        for i in range(len(q.v)):
            v = q.v[i]
            ang = math.atan2(v.x, v.z)
            jag = 1 + 0.03 * math.sin(ang * 23 + seed) if v.length > r - 0.006 else 1
            q.uv[i] = (v.x, v.z)
            q.v[i] = Vector((v.x * jag, v.y + (v.z / r) ** 2 * 0.004 + wobble((v.x * 40, 0, v.z * 40), 1, seed) * 0.0015, v.z * jag))
        s.add(q, Matrix.Translation((0, h - 0.001, -r + 0.004)) @ Matrix.Rotation(math.radians(-112), 4, 'X') @ Matrix.Translation((0, 0, r - 0.004)))
    base = [(0.0004, 0.0032, 1), (r - 0.006, 0.0032, 1), (r - 0.0034, 0.0004, 1)]
    disc(base, False, 0.0)

    # What is left of the label: it let go along the seam first, and at the edges it curls.
    x0, y0 = (look % 2) * 1024, 1366 + (look // 2) * 341

    def keep(u, v):
        a = u * math.tau
        n = wobble((math.sin(a) * 1.5, v * 1.7, math.cos(a) * 1.5), 1.0, seed + 5, 4) + 0.16 * wobble((math.sin(a) * 5, v * 5, math.cos(a) * 5), 1.0, seed + 6, 2)
        edge = min(v, 1 - v)
        f = left - 0.5 + n * 0.42 + min(edge * 1.3, 0.12) - 0.05
        return max(min(f, (min(u, 1 - u) - 0.004) * 14), -0.5) if edge > 0.0001 or left > 0.9 else f

    def at(u, v):
        a = u * math.tau
        y = lerp(0.0072, h - 0.0072, v)
        lift = 0.0005 + 0.0003 * wobble((u * 20, v * 6, 0), 1.0, seed + 8)
        f = keep(u, v)
        loose = smooth(0.15, 0.75, wobble((math.sin(a) * 1.6, v * 2.4, math.cos(a) * 1.6), 1.0, seed + 9, 2)) if 0.03 < u < 0.97 else 0.0
        lift += curl * loose * max(0.0, 1 - f / 0.22) ** 1.6
        p = out(Vector((math.sin(a) * r, y, math.cos(a) * r)))
        return p + Vector((math.sin(a), 0.12 * math.sin(v * 9), math.cos(a))) * lift
    if left > 0:
        s.sheet(50, 15, keep, at, 0.00035, lambda u, v: atlas(x0 + 6, y0 + 5, x0 + 1018, y0 + 336, u, v),
                lambda u, v: (0.25 + 0.5 * smooth(0.12, 0.0, keep(u, v)), 0.15, 1.0), rim_wear=0.1, jitter=0.12, seed=seed)
    s.finish(angle=50, shade=0.035 if lid else 0.05, rays=28, ground=0.0)


def tins():
    kit.fresh()
    pi = math.pi
    tin("tin_text", 21, look=0, left=0.56, rust=0.8, dents=((1.9, 0.07, 0.02, 0.003),), curl=0.009)
    tin("tin_band", 22, r=0.037, h=0.108, look=1, left=0.86, rust=0.6, swell=0.001, dents=((-1.2, 0.03, 0.012, 0.002),), curl=0.006)
    tin("tin_oval", 23, r=0.043, h=0.118, look=2, left=0.6, rust=0.72, swell=0.0065, curl=0.008)
    tin("tin_round", 24, r=0.045, h=0.116, look=3, left=0.42, rust=0.86, ribs=5, swell=0.002, dents=((0.6, 0.09, 0.022, 0.006), (2.8, 0.03, 0.02, 0.004)), curl=0.01)
    tin("tin_open", 25, look=1, left=0.4, rust=0.92, lid=False, dents=((0.4, 0.06, 0.026, 0.009), (-2.0, 0.1, 0.02, 0.005)), curl=0.008)
    kit.export("tins")


# ---------------------------------------------------------------- boxes

def box(name, seed, size, cells, bulge=0.012, crush=0.0, flaps=(), split=(), lean=(0.0, 0.0), torn=0.0):
    """`flaps`: per side (front, right, back, left) (length, angle up from shut, curl) or None."""
    s = Shape(name).use("card")
    L, H, D = size
    thick = 0.0036

    def soft(p):
        """Sides bow out, the top sinks, the whole leans on whatever it leans on."""
        k = min(max(p.y / H, 0.0), 1.0)
        fx, fz = p.x / (L * 0.5), p.z / (D * 0.5)
        belly = math.sin(k * math.pi) * bulge
        nx = wobble((p.x * 5, p.y * 5, p.z * 5), 1.0, seed)
        q = Vector(p)
        q.x += (math.copysign(1, fx) * smooth(0.6, 1.0, abs(fx)) * belly * (1 - 0.8 * fz * fz)) + lean[0] * p.y + nx * 0.004 * k
        q.z += (math.copysign(1, fz) * smooth(0.6, 1.0, abs(fz)) * belly * (1 - 0.8 * fx * fx)) + lean[1] * p.y + wobble((p.x * 5, p.y * 5, p.z * 5), 1.0, seed + 1) * 0.004 * k
        q.y = p.y - crush * H * k * (0.55 + 0.45 * wobble((p.x * 7, 0, p.z * 7), 1.0, seed + 2)) - k * 0.006 * (1 - max(fx * fx, fz * fz))
        q.y = max(q.y, 0.0005 * (1 + k))
        return q
    ways = [(Vector((1, 0, 0)), Vector((0, 0, 1)), L, D), (Vector((0, 0, -1)), Vector((1, 0, 0)), D, L), (Vector((-1, 0, 0)), Vector((0, 0, -1)), L, D), (Vector((0, 0, 1)), Vector((-1, 0, 0)), D, L)]

    def cell(c, u, v, flip):
        x0, y0 = (c % 3) * 683, (c // 3) * 683
        return atlas(x0 + 4, y0 + 4, x0 + 678, y0 + 678, 1 - u if flip else u, v)
    for k, (along, out, wide, deep) in enumerate(ways):
        c = cells[k]

        def there(u, v, k=k):
            f = 0.3
            f = min(f, (H * (1 - v)) * 8 + 0.004 + torn * (0.35 + wobble((u * 3 + k * 5, 0, 0), 1.0, seed + 4, 4) * 0.9) - torn * 0.9 if torn else 0.3)
            for side, edge, top, width in split:
                if side == k:
                    d = (u if edge == 0 else 1 - u) * wide
                    f = min(f, d - (width * smooth(1 - top, 1.0, v) * (0.55 + 0.6 * wobble((v * 9, k, 0), 1.0, seed + 7, 4)) - 0.0002))
            return f

        def wall(u, v, along=along, out=out, wide=wide, deep=deep, k=k):
            p = along * ((u - 0.5) * wide) + out * (deep * 0.5) + Vector((0, v * H, 0))
            q = soft(p)
            for side, edge, top, width in split:
                if side == k:       # a split corner springs open
                    d = u if edge == 0 else 1 - u
                    q += out * 0.014 * math.exp(-d * 9) * smooth(1 - top, 1.0, v)
            return q
        s.sheet(12, 9, there, wall, thick, lambda u, v, c=c, k=k: cell(c, u, v, k in (1, 2)), lambda u, v: (0.3 * smooth(0.15, 0.0, v), 0.0, 1.0), rim_wear=0.0, jitter=0.2, seed=seed + k)
        flap = flaps[k] if k < len(flaps) else None
        if flap:
            ln, up, bend = flap

            def lid(u, v, along=along, out=out, wide=wide, deep=deep, up=up, bend=bend, ln=ln):
                """Hinged on the top edge; `up` 0 lies shut, 180 hangs open down the outside."""
                hinge = soft(along * ((u - 0.5) * wide * (1 - 0.02 * v)) + out * (deep * 0.5) + Vector((0, H, 0)))
                q = hinge
                steps = 6
                for i in range(steps):
                    t = v * (i + 0.5) / steps
                    a = math.radians(up + bend * t * (1 + 0.4 * wobble((u * 2, seed, 0), 1.0, seed + 11)))
                    q = q + (out * -math.cos(a) + Vector((0, 1, 0)) * math.sin(a)) * (ln * v / steps)
                return q + Vector((0, 1, 0)) * (wobble((u * 3, v * 2, k), 1.0, seed + 12) * 0.004 * v)

            def held(u, v, k=k):
                return min(0.3, (1 - v) * 1.2 + 0.03 + 0.06 * wobble((u * 7, k, 0), 1.0, seed + 13, 4) - 0.02, (min(u, 1 - u) + 0.01 + 0.02 * wobble((v * 6, k, 1), 1.0, seed + 14, 3)) * 2)
            c2 = cells[4 + k % 2]
            s.sheet(11, 6, held, lid, thick * 0.85, lambda u, v, c=c2, k=k, ln=ln, wide=wide: cell(c, u, (0.02 if k < 2 else 0.5) + v * 0.48, k > 1), lambda u, v: (0.2, 0.8, 1.0), rim_wear=0.0, jitter=0.2, seed=seed + 20 + k)
    # The floor of it, and what silt has gathered inside.
    s.sheet(5, 5, lambda u, v: 1, lambda u, v: soft(Vector(((u - 0.5) * (L - 0.006), 0.002, (0.5 - v) * (D - 0.006)))) + Vector((0, 0.003, 0)), 0.003, lambda u, v: cell(cells[5], u, v, False), lambda u, v: (0.6, 0.8, 1.0))
    s.finish(angle=42, shade=0.14, rays=36, ground=0.0)


def boxes():
    kit.fresh()
    # Shut, soft, one corner sprung: the box of the look target.
    box("box_shut", 31, (0.27, 0.215, 0.215), (0, 1, 2, 3, 2, 5), 0.015, 0.05, ((0.108, 2, 8), (0.1, 1, 4), (0.122, 10, 10), (0.1, 1, 5)), ((0, 1, 0.8, 0.016), (1, 0, 0.8, 0.012), (3, 1, 0.4, 0.012)), (0.035, 0.01))
    # Open, flaps lying out.
    box("box_open", 32, (0.26, 0.19, 0.21), (3, 5, 0, 2, 1, 2), 0.013, 0.05, ((0.1, 128, 40), (0.095, 100, 30), (0.1, 70, 25), (0.095, 140, 30)), ((0, 0, 0.5, 0.02),), (-0.02, 0.01))
    # Sat on, wet through, torn down.
    box("box_low", 33, (0.28, 0.17, 0.2), (4, 2, 1, 4, 5, 0), 0.022, 0.32, (None, (0.09, 60, 80), (0.095, 20, 30), None), ((0, 1, 1.0, 0.05), (3, 1, 0.8, 0.03)), (0.05, 0.02), 0.16)
    kit.export("boxes")


# ---------------------------------------------------------------- the dead torch

def torch():
    """A long black aluminium torch lying on its side, lens towards +x, its paint gone from every edge."""
    kit.fresh()
    s = Shape("torch").use("torch")
    B = 0.0172
    # (distance from the lens, radius, wear, knurled)
    line = [(0.0, 0.0255, 1, 0), (0.0, 0.0282, 1, 0), (0.0014, 0.0292, 0.95, 0), (0.0085, 0.0292, 0.55, 0), (0.0092, 0.0286, 0.8, 0), (0.0096, 0.0288, 0.6, 1), (0.0215, 0.0288, 0.6, 1), (0.022, 0.0284, 0.8, 0), (0.0235, 0.0291, 0.9, 0), (0.026, 0.0291, 0.6, 0),
            (0.031, 0.0285, 0.4, 0), (0.04, 0.0262, 0.35, 0), (0.05, 0.0224, 0.4, 0), (0.0575, 0.0199, 0.5, 0), (0.0605, 0.0194, 0.85, 0), (0.0612, 0.0186, 0.9, 0), (0.063, 0.0186, 0.6, 0), (0.0636, 0.0194, 0.9, 0), (0.08, 0.0194, 0.42, 0), (0.105, 0.0194, 0.42, 0), (0.1065, 0.0192, 0.9, 0),
            (0.1072, B, 0.8, 0), (0.1085, B, 0.5, 1), (0.13, B, 0.45, 1), (0.155, B, 0.5, 1), (0.18, B, 0.45, 1), (0.2015, B, 0.5, 1), (0.2025, B, 0.8, 0), (0.2032, 0.0188, 0.95, 0), (0.205, 0.0192, 0.9, 0), (0.222, 0.0192, 0.45, 0), (0.2228, 0.0186, 0.9, 0), (0.224, 0.0186, 0.6, 0), (0.2247, 0.0192, 0.9, 0),
            (0.229, 0.0192, 0.6, 1), (0.238, 0.0192, 0.6, 1), (0.2385, 0.0192, 0.9, 0), (0.2425, 0.0186, 0.95, 0), (0.2437, 0.0165, 0.9, 0), (0.2437, 0.0004, 0.5, 0)]
    n = 40

    def ring(d, rad, wear, kind):
        out = []
        for i in range(n + 1):
            a = math.tau * i / n
            w = wear + 0.3 * wobble((d * 40, math.sin(a) * 1.4, math.cos(a) * 1.4), 1.0, 71)
            out.append(s.p((-d, math.sin(a) * rad, math.cos(a) * rad), (a * 0.019, d), w, 1.0, kind))
        return out
    prev = None
    for q in line:
        if prev and prev[3] != q[3]:          # the knurling starts at a line, it does not fade in
            s.strip([ring(prev[0], prev[1], prev[2], q[3]), ring(q[0], q[1], q[2], q[3])], flip=True)
        elif prev:
            s.strip([ring(*prev), ring(*q)], flip=True)
        prev = q
    # Rubber button in its seat, on the side that ended up on top.
    s.use("rubber")
    turn = Matrix.Translation((-0.085, 0, 0)) @ Matrix.Rotation(-0.7, 4, 'X')
    b = Shape("b").use("rubber")
    b.lathe([(0.0088, 0.0182, 0.9), (0.0088, 0.0199, 0.9), (0.0076, 0.0206, 0.7), (0.0068, 0.0199, 0.3), (0.006, 0.0208, 0.4), (0.003, 0.0215, 0.5), (0.0004, 0.0217, 0.5)], 22)
    for i, v in enumerate(b.v):
        b.v[i] = Vector((v.x * 1.25, v.y, v.z))
    s.add(b, turn)
    # The bowl of the reflector, tarnished, and a cracked glass over it.
    s.use("mirror")
    bowl = [(0.0255, 0.0), (0.0248, 0.003), (0.021, 0.0085), (0.015, 0.0135), (0.008, 0.0165), (0.0036, 0.0172), (0.0036, 0.012), (0.0022, 0.009), (0.0004, 0.0085)]
    rows = []
    for rad, d in bowl:
        rows.append([s.p((-d, math.sin(math.tau * i / 28) * rad, math.cos(math.tau * i / 28) * rad), (i / 28, d * 20), 0.5) for i in range(29)])
    s.strip(rows, flip=True)
    s.use("pane")
    mid = s.p((-0.0012, 0, 0), (0, 0), 0.0, 0.0, 0.0)
    edge = [s.p((-0.0012, math.sin(math.tau * i / 28) * 0.0254, math.cos(math.tau * i / 28) * 0.0254), (math.sin(math.tau * i / 28), math.cos(math.tau * i / 28)), 0.0) for i in range(28)]
    for i in range(28):
        s.face(mid, edge[(i + 1) % 28], edge[i])
    # Resting on its head ring and its tail, so it points a little up at the back.
    tip = Matrix.Rotation(-math.asin((0.0292 - 0.0192) / 0.21), 4, 'Z')
    s.v = [Vector((0.12, 0.0292, 0)) + tip @ v for v in s.v]
    low = min(v.y for v in s.v)
    s.v = [(v - Vector((0, low, 0))) * 1.15 for v in s.v]
    s.finish(angle=38, shade=0.06, rays=32, ground=-0.0005)
    kit.export("torch")


if __name__ == "__main__":
    for job in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) or ("tins", "boxes", "torch"):
        globals()[job]()
