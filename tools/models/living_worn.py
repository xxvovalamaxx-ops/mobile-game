"""What they wore, and what the smallest one carried: three coats and a scarf on
the hooks, the shoes in a row, a knitted scarf, a rabbit.

  blender -b --factory-startup -P tools/models/living_worn.py -- [--look DIR] [--draft]

Writes assets/models/own/living/worn.glb. Coats and scarf: origin on the hook,
the wall at z 0, hanging down. Shoes, rabbit, small scarf: middle of the base.
"""
import math
import os
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import home_kit as kit
from home_kit import Shape, V, wob

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
LOOK = ARGS[ARGS.index("--look") + 1] if "--look" in ARGS else ""
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets", "models", "own", "living")
kit.reset()


def wool(base, fleck, seed=0.0, bone=0.0, check=None):
    """Heavy wool: herringbone if `bone`; moths, dust on the shoulders, grey where it hung in the light."""
    def recipe(g):
        fuzz = g.noise(520, 4, 0.7, offset=seed)
        n = g.wide(g.noise(6, 5, 0.6, offset=seed + 1))
        col = g.mix(g.step(fuzz, 0.42, 0.62), base, fleck)
        if bone:
            z = g.math('PINGPONG', g.x * 32.0, 0.5)
            rib = g.sin((g.y * 1.0 + z * 0.045 * 2.0) * bone)
            col = g.shade(col, 0.86 + g.step(rib, -0.3, 0.3) * 0.32)
        if check:
            a = g.step(g.abs(g.sin(g.x * 42.0)), 0.90, 0.94)
            b = g.step(g.abs(g.sin(g.y * 42.0)), 0.90, 0.94)
            col = g.mix(g.max(a, b) * 0.6, col, check)
        moth = g.step(g.cells(26, 'F1', seed + 3), 0.10, 0.075) * g.step(g.noise(4, 3, offset=seed + 5), 0.47, 0.55)
        col = g.mix(moth, col, tuple(b * 0.25 for b in base))
        col = g.shade(col, (0.75 + n * 0.4) * (1.0 - g.crease(0.045) * 0.75))
        fade = g.step(g.z * 6.0 + n * 0.3, 0.5, 1.0)
        col = g.mix(fade * 0.3, col, g.shade((0.16, 0.145, 0.115), 0.8 + fuzz * 0.4))
        top = g.step(g.y * -1.0 + n * 0.10, 0.30, 0.02)          # what settled on the shoulders
        col = g.mix(top * 0.45, col, g.shade(kit.DUST, 0.7 + fuzz * 0.5))
        col = kit.stained(g, col, 0.5, 4.0, seed)
        mould = g.step(g.noise(60, 6, 0.7, offset=seed + 9) * 0.5 + g.noise(5, 3, offset=seed + 11) * 0.5, 0.585, 0.64)
        col = g.mix(mould * 0.5, col, (0.13, 0.135, 0.105))
        return kit.settle(g, col, 0.97, 0.7, fuzz * 0.0012 - moth * 0.0015 + n * 0.0008, seed)
    return recipe


def knit(rows, seed=0.0, pitch=620.0):
    """Hand knitting in stripes: columns of little Vs."""
    def recipe(g):
        lane = g.math('PINGPONG', g.x * pitch / math.tau, 0.5) * 2.0
        vee = g.sin(g.z * pitch * 1.3 + g.y * pitch * 1.3 + lane * 2.4)
        k = g.math('MODULO', g.math('FLOOR', (g.x + 1.0) * 26.0), float(len(rows)))
        col = rows[0]
        for i in range(1, len(rows)):
            col = g.mix(g.step(g.abs(k - float(i)), 0.5, 0.4), col, rows[i])
        n = g.wide(g.noise(14, 5, 0.6, offset=seed))
        col = g.shade(col, (0.62 + vee * 0.18 + lane * 0.25) * (0.75 + n * 0.45) * (1.0 - g.crease(0.02) * 0.6))
        return kit.settle(g, kit.stained(g, col, 0.5, 9, seed), 0.97, 0.5, vee * 0.0006 + lane * 0.0007, seed)
    return recipe


def leather(base, seed=0.0):
    def recipe(g):
        crack = g.step(g.cells(85, 'DISTANCE_TO_EDGE', seed, 0.012), 0.05, 0.0)
        n = g.wide(g.noise(22, 6, 0.65, offset=seed))
        col = g.shade(g.mix(n, base, tuple(b * 2.0 + 0.015 for b in base)), 1.0 - crack * 0.55)
        scuff = g.step(g.edge(0.006) * 0.8 + g.noise(60, 5, 0.7, offset=seed + 3) * 0.8, 0.72, 0.95)
        col = g.mix(scuff * 0.6, col, (0.24, 0.175, 0.115))
        bloom = g.step(g.noise(30, 6, 0.7, offset=seed + 6), 0.58, 0.7)
        col = g.mix(bloom * 0.55, col, (0.19, 0.19, 0.15))
        col = g.shade(col, 1.0 - g.crease(0.03) * 0.7)
        return kit.settle(g, col, 0.55 + bloom * 0.35 + scuff * 0.25, 0.75, n * 0.0008 - crack * 0.001, seed)
    return recipe


def plush(base, seed=0.0):
    """Mohair loved down to the cloth on the belly, the ears and one cheek."""
    def recipe(g):
        fur = g.noise(330, 5, 0.75, (1, 0.6, 1), seed, 0.8)
        n = g.wide(g.noise(17, 5, 0.65, offset=seed + 1))
        col = g.shade(g.mix(n, tuple(b * 0.62 for b in base), base), 0.45 + fur * 1.1)
        bald = g.step(g.noise(20, 5, 0.6, offset=seed + 4) + g.step(g.up, 0.3, 1.0) * 0.03, 0.585, 0.63)
        weave = g.max(g.sin(g.x * 1900.0), g.sin(g.z * 1900.0))
        col = g.mix(bald * 0.85, col, g.shade((0.27, 0.215, 0.145), 0.78 + weave * 0.22))
        col = kit.stained(g, col, 0.9, 11, seed)
        col = g.shade(col, 1.0 - g.crease(0.022) * 0.8)
        return kit.settle(g, col, 0.98, 0.55, fur * 0.0024 * (1.0 - bald * 0.8), seed)
    return recipe


M = {k: kit.material(k, r, ao) for k, r, ao in (
    ('man', wool((0.040, 0.036, 0.031), (0.105, 0.096, 0.082), 1.0, 700.0), 0.10), ('woman', wool((0.085, 0.030, 0.026), (0.150, 0.066, 0.052), 5.0), 0.10),
    ('boy', wool((0.034, 0.042, 0.056), (0.075, 0.085, 0.098), 9.0, 0.0, (0.15, 0.13, 0.09)), 0.08), ('lining', kit.cloth((0.085, 0.066, 0.045), None, 4.0, 0.4), 0.08),
    ('horn', leather((0.030, 0.018, 0.012), 8.0), 0.01), ('fringe', wool((0.120, 0.035, 0.028), (0.20, 0.085, 0.055), 12.0, 0.0, (0.05, 0.05, 0.045)), 0.05),
    ('brown', leather((0.062, 0.032, 0.018), 2.0), 0.05), ('black', leather((0.022, 0.018, 0.016), 14.0), 0.05), ('tan', leather((0.105, 0.052, 0.026), 21.0), 0.05),
    ('sole', leather((0.040, 0.030, 0.022), 31.0), 0.03), ('lace', kit.cloth((0.11, 0.09, 0.065), None, 7.0, 0.5), 0.01), ('dark', leather((0.03, 0.022, 0.016), 17.0), 0.06),
    ('rabbit', plush((0.34, 0.28, 0.20), 3.0), 0.05), ('ear', plush((0.30, 0.185, 0.145), 6.0), 0.03), ('button', kit.tin((0.02, 0.017, 0.015), 0.0, 0.2, 1.0, 0.25), 0.01),
    ('stripes', knit([(0.26, 0.075, 0.05), (0.33, 0.27, 0.17), (0.26, 0.075, 0.05), (0.09, 0.115, 0.12)], 3.0), 0.03))}


# ---------------------------------------------------------------- coats

def lerp(table, y):
    for (y0, *a), (y1, *b) in zip(table, table[1:]):
        if y <= y1:
            k = 0 if y1 == y0 else max((y - y0) / (y1 - y0), 0)
            k = k * k * (3 - 2 * k)
            return [p + (q - p) * k for p, q in zip(a, b)]
    return list(table[-1][1:])


def build_coat(name, mat, length, k, seed, buttons=4, belt=False, sleeve=0.60, open_=0.35):
    """Hung by its loop for fifty years: the shoulders have come down round the hook,
    the cloth falls in long tubes, the hem has crept."""
    s = Shape(name, [mat, 'lining', 'horn'])
    # depth down, half width, distance of the front from the wall, how deep the folds are
    prof = [(0.0, 0.028, 0.040, 0.000), (0.035, 0.050, 0.058, 0.003), (0.085, 0.098, 0.085, 0.006), (0.15, 0.158, 0.102, 0.007), (0.26, 0.190, 0.112, 0.009), (0.45, 0.188, 0.112, 0.013), (0.70, 0.205, 0.125, 0.019), (1.10, 0.232, 0.150, 0.027)]
    seg = 64

    def skin(y, a, inner=0.0):
        w, d, fold = lerp(prof, y / k)
        w, d, fold = w * k, d * k, fold * k
        c, z = math.cos(a), math.sin(a)          # a = pi/2 is the front
        flute = math.cos(a * 7 + seed + 0.9 * math.sin(y * 3.1 + seed)) + 0.6 * math.cos(a * 11 - seed * 2 + y * 2.2)
        r = 1 + 0.0
        x = c * (w + fold * flute * 0.75 - inner)
        zz = d * 0.5 + (abs(z) ** 0.8 * math.copysign(1, z)) * (d * 0.5 + (fold * flute if z > 0 else 0.0) - inner)
        sag = 0.012 * wob(x * 5, y * 4, zz * 5, 1.0, seed)
        return x + sag + 0.012 * math.sin(y * 4 + seed) * y, zz + 0.006 * wob(x * 9, y * 9, 2, 1.0, seed)

    def drop(y, a):
        hem = 0.030 * wob(math.cos(a) * 2, math.sin(a) * 2, seed, 1.0) + 0.020 * math.cos(a)
        return -(y + hem * (y / length) ** 3)
    rows = []
    n = 34
    for i in range(n + 1):
        y = length * (i / n) ** 0.9
        rows.append([V(x, drop(y, a), max(z, 0.004)) for a in [math.tau * j / seg for j in range(seg)] for x, z in [skin(y, a)]])
    s.loft(rows, mat, True, False)
    lip = [[V(x, drop(length, a) + up, max(z, 0.006)) for a in [math.tau * j / seg for j in range(seg)] for x, z in [skin(length, a, ins)]] for up, ins in ((0.0, 0.0), (0.001, 0.004), (0.05, 0.007), (0.16, 0.012))]
    s.loft(lip, 'lining', False, True)

    def front(y, across):
        """A point on the front, `across` metres from the middle, just proud of the cloth."""
        w = lerp(prof, y / k)[0] * k
        a = math.acos(max(min(across / max(w, 0.02), 0.96), -0.96))
        x, z = skin(y, a)
        return x, z
    # The overlap down the front: a second thickness with its own edge, falling open at the bottom.
    y0 = 0.14 * k

    def facing(u, v):
        y = y0 + (length - y0 + 0.004) * v
        gape = open_ * max(v - 0.62, 0) ** 1.5
        x, z = front(y, -0.105 * k + 0.135 * k * u)
        return x + gape * 0.25 * u, drop(y, math.pi / 2) - 0.004 * u, z + 0.0055 + gape * 0.22 * u + 0.004 * wob(u * 2, y * 7, seed, 1.0)
    s.sheet(lambda u, v: facing(u, 1 - v), 8, 34, mat, 0.0042, back='lining')
    # Lapels and collar, turned over and curling.
    for sx in (-1, 1):
        def lapel(u, v, sx=sx):
            y = (0.045 + 0.30 * v) * k
            wide = (0.070 - 0.055 * v ** 1.5) * k * (1 + 0.35 * math.exp(-((v - 0.33) / 0.10) ** 2))
            x, z = front(y, sx * (0.012 + 0.018 * (1 - v)) * k + sx * wide * u)
            return x, -y + 0.012 * u * (1 - v), z + 0.0075 + 0.016 * math.sin(u * 2.4) * (1 - 0.6 * v) + 0.004 * wob(u * 3, v * 5, seed + sx, 1.0)
        s.sheet((lambda u, v, f=lapel: f(u, 1 - v)) if sx > 0 else lapel, 7, 14, mat, 0.0040)

    def collar(u, v):
        a = math.pi * (0.5 + 1.72 * (u - 0.5) + 1.0)
        a = math.pi * 1.5 + (u - 0.5) * math.pi * 1.7
        y = 0.012 + 0.074 * v
        x, z = skin((y + 0.012) * k, a)
        out = 0.010 + 0.014 * math.sin(v * 2.6)
        return x + math.cos(a) * out, (-y * k + 0.018 * k * (1 - v)), max(z + math.sin(a) * out * (1 if math.sin(a) > 0 else 0.1), 0.003)
    s.sheet(collar, 30, 6, mat, 0.0040)
    for i in range(buttons):
        if i == 2 and buttons > 3:
            continue
        y = (0.34 + 0.135 * i) * k
        if y > length * 0.85:
            break
        x, z = front(y, -0.045 * k)
        s.loft([[V(x + math.cos(t) * r, -y + math.sin(t) * r, z + 0.013 + h) for t in [q * math.tau / 12 for q in range(12)]] for h, r in ((-0.006, 0.004), (0.0, 0.0125), (0.0025, 0.013), (0.0035, 0.0105), (0.0024, 0.0085), (0.0024, 0.001))], 'horn')
    # Pocket flaps, one tucked half in.
    for sx in (-1, 1):
        def pocket(u, v, sx=sx):
            y = (0.60 + 0.010 * sx) * k + 0.058 * k * v
            x, z = front(y, sx * 0.105 * k + (u - 0.5) * 0.115 * k)
            return x, -y - 0.006 * (u - 0.5) * sx, z + 0.0075 + 0.006 * v * (1 + wob(u * 3, sx, seed, 1.0))
        if length > 0.72 * k:
            s.sheet(lambda u, v, f=pocket: f(u, 1 - v), 8, 3, mat, 0.0040)
    # Sleeves: flat, heavy, broken at the elbow.
    for sx in (-1, 1):
        way = []
        for i in range(17):
            t = i / 16
            y = (0.125 + sleeve * t) * k
            w, d, _ = lerp(prof, y / k)
            bend = math.sin(math.pi * t) * 0.012 - 0.022 * t
            way.append((sx * (w * k * 1.0 + 0.012 + 0.030 * t * k + bend * sx * 0.4), -y, (0.052 + 0.030 * t + 0.022 * math.sin(math.pi * t * 0.9)) * k))
        rings = []
        m = 22
        for i, (cx, cy, cz) in enumerate(way):
            t = i / 16
            rx, rz = (0.050 - 0.004 * t) * k, (0.040 - 0.008 * t) * k
            if i == 0:
                rx, rz = rx * 0.5, rz * 0.6
            ring_ = []
            for j in range(m):
                a = math.tau * j / m
                crease = 0.0065 * math.sin(t * 40 + 3.2 * math.cos(a + seed) + sx) * math.exp(-((t - 0.52) / 0.16) ** 2) + 0.0045 * math.sin(t * 58 + 4 * math.sin(a)) * t ** 4
                ring_.append(V(cx + math.cos(a) * (rx + crease * k) + 0.005 * wob(cy * 8, a, sx, 1.0, seed), cy + 0.004 * math.sin(a * 2 + t * 9), max(cz + math.sin(a) * (rz + crease * k), 0.003)))
            rings.append(ring_)
        s.loft(rings, mat, True, False)
        end, ref = rings[-1], way[-1]
        mid = V(*ref)
        s.loft([[mid + (p - mid) * q + V(0, up, 0) for p in end] for q, up in ((1.0, 0.0), (0.91, 0.002), (0.86, 0.03), (0.8, 0.07))], 'lining', False, True)
    s.tube([(-0.012, -0.012, 0.030 * k), (-0.006, 0.012, 0.024), (0.0, 0.018, 0.020), (0.006, 0.012, 0.024), (0.012, -0.012, 0.030 * k)], 0.0019, 'lining', 6)
    if belt:
        def strap(u, v):
            a = math.pi * (0.04 + 0.92 * u)
            y = 0.47 * k + 0.030 * k * v + 0.010 * math.sin(u * 5)
            x, z = skin(y, a)
            return x * 1.02, -y, z + 0.006
        s.sheet(lambda u, v: strap(1 - u, 1 - v), 34, 2, mat, 0.004)
    return s.finish(M, 70, fix=False)


def build_scarf():
    s = Shape("scarf", ['fringe'])
    for k, (x0, ln, z0, tw) in enumerate(((-0.045, 0.74, 0.050, 0.5), (0.048, 0.58, 0.062, -0.7))):
        def fall(u, v, x0=x0, ln=ln, z0=z0, tw=tw, k=k):
            y = ln * v
            half = 0.040 + 0.034 * min(v * 3, 1) + 0.010 * math.sin(v * 4 + k)
            q = (u - 0.5) * 2
            fold = 0.017 * math.cos(q * 5.2 + k + 0.8 * math.sin(v * 5)) * (1 - 0.35 * v)
            a = tw * v
            return (x0 * (0.25 + 0.75 * min(v * 5, 1)) + q * half * math.cos(a) - fold * math.sin(a), 0.012 - y + 0.014 * (1 - q * q) * math.exp(-v * 20), z0 + 0.012 * min(v * 5, 1) + fold * math.cos(a) + q * half * math.sin(a) * 0.4)
        s.sheet(lambda u, v, f=fall: f(u, 1 - v), 20, 34, 'fringe', 0.0032)
        for j in range(21):                  # knotted ends, some gone
            if (j * 7 + k) % 9 == 0:
                continue
            p = fall(j / 20, 1.0)
            ln2 = 0.065 + 0.02 * wob(j, k, 0, 3.3)
            dx, dz = 0.012 * wob(j, 1, k, 2.1), 0.010 * wob(j, 5, k, 2.7)
            s.tube([(p[0], p[1] + 0.004, p[2]), (p[0] + dx * 0.4, p[1] - ln2 * 0.5, p[2] + dz * 0.6), (p[0] + dx, p[1] - ln2, p[2] + dz)], [0.0024, 0.0017, 0.0028], 'fringe', 4)
    return s.finish(M, 70, fix=False)


# ---------------------------------------------------------------- shoes

def build_shoe(name, mat, ln, shaft, heel, seed, side, cut=0.55, laces=True):
    """One shoe, toe towards +z. `side` 1 is the left foot."""
    s = Shape(name, [mat, 'sole', 'lace', 'dark'])
    seg = 36

    def foot(a, grow=0.0, front=1.0):
        """Outline of the sole at angle a; `front` pulls the toe back towards the ankle."""
        z = math.sin(a)
        t = (z + 1) / 2                       # 0 heel .. 1 toe
        half = (0.112 + 0.085 * math.sin(min(t * 1.25, 1.25) * 1.35) - 0.02 * math.exp(-((t - 0.42) / 0.16) ** 2)) * ln * 1.02
        toe = math.sqrt(max(1 - max((t - 0.70) / 0.30, 0) ** 2.4, 0)) if t > 0.70 else 1.0
        back = math.sqrt(max(1 - max((0.20 - t) / 0.20, 0) ** 2.2, 0)) if t < 0.20 else 1.0
        x = math.copysign(half * toe * back, math.cos(a)) if abs(math.cos(a)) > 1e-3 else 0.0
        x += side * -0.030 * ln * max(t - 0.45, 0) ** 1.5 * 2.2
        zz = z * ln / 2
        if zz > 0:
            zz *= front
        return x * (1 + grow), zz * (1 + grow * 0.45)
    # arrange by even steps along the outline rather than by angle, or the toe gets no points
    angs = [math.tau * (j / seg) for j in range(seg)]
    pt = lambda a, g_, f: foot(math.atan2(math.sin(a) * 1.0, math.cos(a) * 0.55), g_, f)
    curl = lambda z: 0.010 * max(z / (ln / 2) - 0.55, 0) ** 1.5 * 3.0 + 0.0
    s.loft([[V(x, y + curl(z) + (0.0 if z > -ln * 0.12 else 0.0), z) for a in angs for x, z in [pt(a, g_, 1.0)]] for y, g_ in ((heel * 0.72, 0.0), (heel * 0.72, 0.045), (heel, 0.05), (heel + 0.001, 0.0))], 'sole')
    s.loft([[V(x, y, min(z, -ln * 0.16 - 0.002 * y)) for a in angs for x, z in [pt(a, g_, 1.0)]] for y, g_ in ((0.0, 0.0), (0.002, 0.03), (heel * 0.75, 0.03))], 'sole')
    top = heel + 0.052 + shaft
    rows = []
    for y, grow, front, slump in ((heel, 0.02, 1.0, 0), (heel + 0.012, 0.035, 1.0, 0), (heel + 0.026, 0.02, 0.985, 0), (heel + 0.038, -0.04, 0.93, 0), (heel + 0.048, -0.13, 0.80, .2), (heel + 0.060, -0.20, 0.58, .4), (heel + 0.074, -0.24, 0.36, .6)):
        rows.append((min(y, top), grow, front if y < top else front, slump))
    if shaft > 0.03:
        for q in (0.35, 0.7, 1.0):
            rows.append((heel + 0.074 + (shaft - 0.022) * q, -0.25 + 0.05 * q, 0.31 + 0.02 * q, 1.0))
    if not laces:
        rows = rows[:5]
    rings = []
    for y, grow, front, slump in rows:
        r = []
        for a in angs:
            x, z = pt(a, grow, front)
            lean = 0.020 * slump * slump * math.sin(seed * 3)
            wr = 0.0035 * math.sin(y * 260 + 2 * math.sin(a + seed)) * (0.4 + slump) + 0.0025 * wob(x * 20, y * 20, z * 20, 1.0, seed)
            r.append(V(x * (1 + wr * 12) + lean, y + curl(z) * (1 - slump) - (0.012 * slump if z < 0 and shaft > 0.03 else 0) + (0.010 * max(-z / (ln / 2), 0) if not laces else 0), z + wr + 0.006 * slump * math.cos(seed)))
        rings.append(r)
    s.loft(rings, mat, False, False)
    end = rings[-1]
    mid = sum(end, V(0, 0, 0)) / len(end)
    s.loft([[mid + (p - mid) * q + V(0, up, 0) for p in end] for q, up in ((1.0, 0.0), (0.93, 0.0012), (0.89, -0.004), (0.86, -0.045 - shaft * 0.7), (0.5, -0.05 - shaft * 0.75))], 'dark', False, True)
    if laces:
        for i in range(4 + (2 if shaft > 0.03 else 0)):
            y = heel + 0.040 + 0.0145 * i
            z = ln * (0.30 - 0.078 * min(i, 3)) - max(i - 3, 0) * 0.004
            w = 0.018 + 0.002 * i
            for q in (-1, 1):
                s.tube([(-w * q, y, z), (0, y + 0.009, z - 0.002 + 0.006), (w * q, y + 0.010, z - 0.009)], 0.0016, 'lace', 5)
        s.tube([(0.012, heel + 0.092, ln * 0.06), (0.035, heel + 0.075, ln * 0.10), (0.052, heel + 0.035, ln * 0.13), (0.060, 0.004, ln * 0.16), (0.075, 0.003, ln * 0.26)], 0.0016, 'lace', 5)
    return s.finish(M, 48)


# ---------------------------------------------------------------- the rabbit

def build_rabbit():
    """Dropped on its back, one ear under it. Sewn from an old coat's lining and mohair."""
    blobs = []

    def ball(at, r, turn=(0, 0, 0)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18, radius=1)
        o = bpy.context.object
        o.scale = (r[0], r[2], r[1])
        o.rotation_euler = (turn[0], -turn[2], turn[1])
        o.location = V(*at)
        blobs.append(o)
    ball((0.015, 0.047, 0.0), (0.078, 0.048, 0.058), (0, 0, 0.05))
    ball((0.070, 0.044, 0.002), (0.052, 0.045, 0.060))
    ball((-0.102, 0.046, 0.008), (0.050, 0.044, 0.047), (0, 0.3, 0))
    ball((-0.108, 0.058, 0.040), (0.026, 0.022, 0.024))                      # muzzle
    ball((-0.055, 0.044, 0.004), (0.030, 0.034, 0.034))
    for sz, an, ln in ((1, 0.55, 0.054), (-1, 0.95, 0.050)):                   # arms, thrown out
        for i in range(5):
            t = i / 4
            ball((-0.028 + math.cos(an) * -0.01 * i + 0.012 * i, 0.040 - 0.020 * t, sz * (0.048 + ln * 1.15 * t)), (0.0185 + 0.004 * (t > 0.8), 0.0175, 0.022))
    for sz, dx, rise in ((1, 0.082, 0.0), (-1, 0.066, 0.012)):                 # legs, one across the other
        for i in range(6):
            t = i / 5
            ball((0.098 + dx * t, 0.030 - 0.006 * t + rise * math.sin(t * 3), sz * (0.034 + 0.030 * t) + (0.018 * t if sz < 0 else 0)), (0.024, 0.0215, 0.0215 + 0.003 * t))
        ball((0.106 + dx, 0.040 + rise * 0.3, sz * 0.066 + (0.018 if sz < 0 else 0)), (0.018, 0.034, 0.020))
    for sz, sweep in ((1, 0.9), (-1, -0.35)):                                  # long flat ears
        for i in range(9):
            t = i / 8
            a = sweep * (0.4 + 0.8 * t)
            r = 0.013 + 0.0145 * math.sin(math.pi * min(t * 0.82 + 0.18, 1))
            ball((-0.128 - 0.118 * t * math.cos(a), 0.052 - 0.042 * min(t * 1.5, 1) + 0.004 * math.sin(t * 6), 0.010 + sz * 0.020 + 0.118 * t * math.sin(a)), (0.017, 0.0062, r), (0, a, 0))
    kit.pick(blobs)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    ob = bpy.context.object
    for kind, args in (('REMESH', {'mode': 'VOXEL', 'voxel_size': 0.0032}), ('SMOOTH', {'factor': 0.5, 'iterations': 7}), ('DECIMATE', {'ratio': 0.16})):
        m = ob.modifiers.new("m", kind)
        for k, v in args.items():
            setattr(m, k, v)
        bpy.ops.object.modifier_apply(modifier=m.name)
    s = Shape("rabbit", ['rabbit', 'ear', 'button', 'lace'])
    s.bm.from_mesh(ob.data)
    bpy.data.objects.remove(ob)
    s.uv = s.bm.loops.layers.uv.active or s.bm.loops.layers.uv.new("UVMap")
    s.own = s.bm.faces.layers.int.get("own") or s.bm.faces.layers.int.new("own")
    s.bm.normal_update()
    for f in s.bm.faces:
        c = f.calc_center_median()
        f.material_index = 1 if c.x < -0.158 and f.normal.z > 0.75 else 0
    s.warp(lambda x, y, z: (x + 0.0022 * wob(x, y, z, 26, 1), max(y + 0.0026 * wob(x, y, z, 24, 3), 0.0005 + 0.0004 * abs(wob(x, 0, z, 40, 2))), z + 0.0022 * wob(x, y, z, 26, 5)))
    def dome(at, n, r, mat, h=0.45):
        n = V(*n).normalized()
        e = n.cross(V(0, 1, 0.1)).normalized()
        q = n.cross(e)
        s.loft([[V(*at) + n * (r * h * math.sin(p)) + (e * math.cos(t) + q * math.sin(t)) * r * math.cos(p) for t in [k * math.tau / 12 for k in range(12)]] for p in (-0.5, 0.0, 0.5, 1.0, 1.45)], mat)
    dome((-0.124, 0.083, 0.030), (-0.25, 0.85, 0.5), 0.0072, 'button')
    s.tube([(-0.083, 0.083, 0.036), (-0.079, 0.0875, 0.041), (-0.074, 0.083, 0.045), (-0.071, 0.071, 0.054)], 0.0008, 'lace', 5)      # the other eye is thread
    s.tube([(-0.088, 0.0825, 0.032), (-0.078, 0.0825, 0.040)], 0.0009, 'lace', 5)
    for a, b in (((-0.113, 0.0800, 0.052), (-0.103, 0.0795, 0.054)), ((-0.108, 0.0790, 0.054), (-0.1085, 0.070, 0.0625)), ((-0.1085, 0.070, 0.0625), (-0.117, 0.064, 0.0625)), ((-0.1085, 0.070, 0.0625), (-0.100, 0.0645, 0.0640))):
        s.tube([a, tuple((p + q) / 2 + (0.0012 if i == 1 else 0) for i, (p, q) in enumerate(zip(a, b))), b], 0.0011, 'button', 5)
    # A knitted ribbon round the neck, whoever tied it tied it tight.
    s.tube([(-0.057 + 0.004 * math.sin(3 * t), 0.046 + 0.0365 * math.sin(t), 0.004 + 0.0375 * math.cos(t)) for t in [k * math.tau / 24 for k in range(25)]], 0.0042, 'button' if False else 'ear', 6, 0.6)
    return s.finish(M, 75, fix=False)


def build_small_scarf():
    s = Shape("small_scarf", ['stripes'])
    w, d, gap, t = 0.20, 0.115, 0.0125, 0.0068
    path = []
    for k in range(4):
        e = (-d / 2, d / 2) if k % 2 == 0 else (d / 2, -d / 2)
        path += [(e[0] + (e[1] - e[0]) * i / 6, k * gap) for i in range(7)]
        if k < 3:
            path += [(e[1] + math.copysign(gap * 0.7 * math.sin(math.pi * i / 4), e[1]), k * gap + gap * i / 4) for i in range(1, 4)]
    n = len(path) - 1

    def fn(u, v):
        k = min(v * n, n - 1e-6)
        i = int(k)
        q, h = (path[i][m] + (path[i + 1][m] - path[i][m]) * (k - i) for m in (0, 1))
        return (u - 0.5) * w * (1 + 0.05 * wob(h * 60, 0, 1, 1.0)) + 0.008 * wob(h * 60, 3, 0, 1.0), h + t + 0.005 * wob(u * 4, q * 14, h * 20, 1.0), q
    s.sheet(fn, 16, n, 'stripes', t)
    for j in range(12):
        p = fn(j / 11, 1.0)
        s.tube([(p[0], p[1] - 0.003, p[2]), (p[0] + 0.004 * wob(j, 0, 0, 3), p[1] - 0.012, p[2] - 0.016), (p[0] + 0.01 * wob(j, 2, 0, 3), max(p[1] - 0.036, 0.004), p[2] - 0.026)], 0.0021, 'stripes', 4)
    return s.finish(M, 60, fix=False)


def lighter(ob, most):
    """Fewer cuts, where the cloth hangs straight."""
    if len(ob.data.polygons) > most:
        kit.pick([ob])
        m = ob.modifiers.new("fewer", 'DECIMATE')
        m.ratio = most / len(ob.data.polygons)
        bpy.ops.object.modifier_apply(modifier=m.name)
    return ob


pieces = [build_coat("coat_man", 'man', 1.06, 1.0, 1.3, 5), build_coat("coat_woman", 'woman', 0.98, 0.90, 4.1, 4, True, 0.58, 0.5), build_coat("coat_boy", 'boy', 0.60, 0.70, 7.7, 4, False, 0.55, 0.2),
          build_scarf(), build_shoe("boot_l", 'brown', 0.295, 0.085, 0.026, 1.0, 1), build_shoe("boot_r", 'brown', 0.295, 0.075, 0.026, 2.4, -1),
          build_shoe("shoe_l", 'black', 0.245, 0.0, 0.034, 3.0, 1, laces=False), build_shoe("shoe_r", 'black', 0.245, 0.0, 0.034, 4.2, -1, laces=False),
          build_shoe("small_l", 'tan', 0.215, 0.012, 0.018, 5.0, 1), build_shoe("small_r", 'tan', 0.215, 0.012, 0.018, 6.1, -1), build_rabbit(), build_small_scarf()]
for o in pieces:
    lighter(o, 5400 if o.name.startswith("coat") else 6000)
kit.unwrap(pieces, {"coat_man": 0.62, "coat_woman": 0.62, "coat_boy": 0.62, "scarf": 0.62, "rabbit": 1.7, "small_scarf": 1.1, "boot_l": 0.95, "boot_r": 0.95}, 0.002, 62)
kit.bake(pieces, os.path.join(OUT, "worn"), 512 if "--draft" in ARGS else 1024, 12, arm=512)
kit.export(pieces, os.path.join(OUT, "worn.glb"))
if LOOK:
    kit.baked_look(pieces, os.path.join(OUT, "worn"))
    spots = {"coat_man": (-0.55, 1.62, -0.5), "coat_woman": (0.0, 1.62, -0.5), "coat_boy": (0.5, 1.62, -0.5), "scarf": (0.85, 1.62, -0.5), "boot_l": (-0.7, 0, 0.0), "boot_r": (-0.57, 0, 0.03), "shoe_l": (-0.35, 0, 0), "shoe_r": (-0.25, 0, 0.02),
             "small_l": (0.0, 0, 0), "small_r": (0.1, 0, 0.01), "rabbit": (0.5, 0, 0.35), "small_scarf": (0.85, 0, 0.2)}
    for o in pieces:
        o.location = V(*spots[o.name])
    kit.floor()
    kit.look(os.path.join(LOOK, "worn_a.jpg"), (0.15, 1.35, 1.75), (0.1, 1.08, -0.5), 30, (960, 640), 24)
    kit.look(os.path.join(LOOK, "worn_b.jpg"), (-0.05, 0.62, 0.75), (-0.32, 0.03, 0.0), 32, (640, 640), 24)
    kit.look(os.path.join(LOOK, "worn_c.jpg"), (0.42, 0.42, 0.78), (0.48, 0.03, 0.35), 34, (640, 640), 24)
