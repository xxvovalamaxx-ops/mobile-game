"""The sofa: rolled arms, buttoned back, two seat cushions, one of them split at
the corner where the children climbed on it. And a loose embroidered cushion.

  blender -b --factory-startup -P tools/models/living_sofa.py -- [--look DIR] [--draft]

Writes assets/models/own/living/sofa.glb ("sofa", "cushion"). Origin: middle of
the base, the front towards +z.
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import home_kit as kit
from home_kit import Shape, V, wob

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
LOOK = ARGS[ARGS.index("--look") + 1] if "--look" in ARGS else ""
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets", "models", "own", "living")
kit.reset()


def flowers(g, u, v, cw, ch):
    """Rows of a five-petalled flower with leaves, as wide as a hand, every other row shifted."""
    fr = lambda a: g.math('FRACT', a)
    row = g.math('FLOOR', v / ch)
    col = u / cw + g.math('MODULO', row, 2.0) * 0.5
    x, y = (fr(col) - 0.5) * cw, (fr(v / ch) - 0.5) * ch
    r = g.math('SQRT', x * x + y * y)
    a = g.math('ARCTAN2', y, x)
    petal = 0.024 + g.math('COSINE', a * 5.0) * 0.007
    flower = g.step(r - petal, 0.002, -0.002)
    heart = g.step(r, 0.008, 0.006)
    x2, y2 = g.abs(x) - 0.040, g.abs(y) - 0.026
    lu, lv = x2 * 0.8 + y2 * 0.6, y2 * 0.8 - x2 * 0.6
    leaf = g.step(g.math('SQRT', lu * lu * 0.16 + lv * lv), 0.0075, 0.006)
    stem = g.step(g.abs(y - g.sin(x * 50.0) * 0.007), 0.0026, 0.0016) * g.step(g.abs(x), 0.055, 0.05)
    return flower, heart, g.max(leaf, stem)


def velvet(top=False, seed=0.0, sat=0.0):
    """Cut velvet: the pile is gone wherever anybody ever sat, leant or picked."""
    def recipe(g):
        flower, heart, leaf = flowers(g, g.x + g.z * (0.0 if top else 1.0), g.z if top else g.y, 0.13, 0.115)
        n = g.wide(g.noise(8, 5, 0.6, offset=seed))
        col = g.mix(n, (0.074, 0.047, 0.027), (0.125, 0.084, 0.048))
        col = g.mix(leaf * 0.8, col, (0.088, 0.092, 0.05))
        col = g.mix(flower * 0.85, col, (0.235, 0.135, 0.075))
        col = g.mix(heart * 0.8, col, (0.28, 0.21, 0.10))
        nap = g.noise(650, 3, 0.6, offset=seed)
        crush = g.wide(g.noise(24, 5, 0.65, (1, 0.5, 1), seed + 4))
        col = g.shade(col, 0.62 + nap * 0.35 + crush * 0.42)
        bald = g.step(g.noise(11, 6, 0.65, offset=seed + 7) + g.edge(0.03) * 0.12 + sat, 0.60, 0.68)
        warp_ = g.step(g.sin((g.x + g.z) * 1400.0), -0.4, 0.6) * 0.3 + 0.7
        col = g.mix(bald * 0.8, col, g.shade((0.265, 0.215, 0.14), warp_ * (0.7 + nap * 0.5)))
        col = kit.stained(g, col, 0.8, 4.0, seed)
        mould = g.step(g.noise(52, 6, 0.7, offset=seed + 9) * 0.5 + g.noise(4, 3, offset=seed + 10) * 0.5, 0.57, 0.63)
        col = g.mix(mould * 0.6, col, (0.10, 0.105, 0.075))
        col = g.shade(col, 1.0 - g.crease(0.07) * 0.75)
        return kit.settle(g, col, 0.88 + bald * 0.08, 0.62, (1.0 - bald) * nap * 0.0009 + crush * 0.0011 * (1.0 - bald), seed)
    return recipe


def stuffing(g):
    n = g.noise(120, 6, 0.75, (1, 0.4, 1), 2, 1.5)
    return kit.settle(g, g.shade(g.mix(g.noise(20, 4), (0.17, 0.11, 0.06), (0.36, 0.29, 0.19)), 0.35 + n * 1.2), 0.98, 0.3, n * 0.004)


def needlework(g):
    """Cross-stitch: a house, a tree, done by a patient hand; faded except at the seams."""
    q = 210.0
    sx, sy = g.math('FLOOR', g.x * q) / q, g.math('FLOOR', g.z * -q) / q
    house = g.step(g.abs(sx + 0.03), 0.046, 0.045) * g.step(g.abs(sy + 0.035), 0.036, 0.035)
    roof = g.step(g.abs(sx + 0.03) + (sy - 0.0) * 1.1, 0.061, 0.060) * g.step(sy, -0.001, 0.001)
    door = g.step(g.abs(sx + 0.03), 0.0105, 0.010) * g.step(g.abs(sy + 0.052), 0.019, 0.018)
    crown = g.step(g.math('SQRT', (sx - 0.075) * (sx - 0.075) + (sy - 0.02) * (sy - 0.02)), 0.036, 0.035)
    trunk = g.step(g.abs(sx - 0.075), 0.0065, 0.006) * g.step(g.abs(sy + 0.043), 0.028, 0.027)
    ring_ = g.max(g.abs(sx), g.abs(sy))
    band = g.step(g.abs(ring_ - 0.152), 0.0085, 0.008) * g.step(g.sin((sx + sy) * 190.0), -0.1, 0.1)
    col = g.mix(house, (0.30, 0.255, 0.175), (0.26, 0.10, 0.06))
    for m, c in ((roof, (0.12, 0.05, 0.035)), (door, (0.07, 0.045, 0.03)), (crown, (0.10, 0.12, 0.055)), (trunk, (0.10, 0.06, 0.035)), (band, (0.24, 0.10, 0.06))):
        col = g.mix(m, col, c)
    cross = g.max(g.sin(g.x * q * math.tau * 0.5 + g.z * q * math.tau * 0.5), g.sin(g.x * q * math.tau * 0.5 - g.z * q * math.tau * 0.5))
    n = g.wide(g.noise(9, 5, 0.6))
    col = g.shade(col, (0.62 + n * 0.35) * (0.78 + cross * 0.22))
    col = kit.stained(g, col, 0.8, 7, 4)
    return kit.settle(g, g.shade(col, 1.0 - g.crease(0.03) * 0.5), 0.96, 0.55, cross * 0.0007)


M = {k: kit.material(k, r, ao) for k, r, ao in (
    ('front', velvet(False, 0.0), 0.2), ('seat', velvet(True, 6.0, 0.045), 0.15), ('back', velvet(False, 12.0), 0.15), ('piping', kit.cloth((0.085, 0.05, 0.03), None, 3.0, 0.5), 0.03),
    ('wood', kit.varnished((0.052, 0.026, 0.014), 'y', 2.0, 0.55, 1.2, 0.02), 0.08), ('stuffing', stuffing, 0.04), ('spring', kit.tin((0.2, 0.19, 0.17), 0.95, 0.3, 1.0, 0.6), 0.02),
    ('needle', needlework, 0.05), ('plain', kit.cloth((0.115, 0.062, 0.04), None, 5.0, 0.5), 0.05))}


def pillow(s, mat, at, w, h, d, square=5.0, puff=0.45, rows=15, seg=52, fn=None, pipe=None, seed=1.0):
    """A stuffed box: corners that pull, faces that swell, a seam round it."""
    def ring(phi, grow=0.0):
        c = abs(math.cos(phi)) ** 0.30
        y = math.copysign(abs(math.sin(phi)) ** 0.75, phi) * h / 2
        out = []
        for k in range(seg):
            a = math.tau * k / seg
            q = (abs(math.cos(a)) ** square + abs(math.sin(a)) ** square) ** (-1 / square)
            ear = 1 + 0.035 * (abs(math.sin(2 * a)) ** 6)
            x, z = math.cos(a) * q * c * ear * (w / 2 + grow), math.sin(a) * q * c * ear * (d / 2 + grow)
            yy = y * (0.60 + puff * (1 - min(1, (abs(x) / (w / 2)) ** 3 + (abs(z) / (d / 2)) ** 3)))
            p = (at[0] + x + 0.004 * wob(x * 8, y * 4, z * 8, 1.0, seed), at[1] + yy + 0.004 * wob(x * 9, 1, z * 9, 1.0, seed + 2), at[2] + z + 0.004 * wob(x * 8, y * 4, z * 8, 1.0, seed + 4))
            out.append(fn(*p) if fn else p)
        return out
    s.loft([[V(*p) for p in ring(-math.pi / 2 + math.pi * (i + 0.12) / (rows - 0.76))] for i in range(rows)], mat)
    for phi in (pipe or ()):
        r = ring(phi, 0.0035)
        s.tube(r + r[:1], 0.0042, 'piping', 6, caps=False)


def build_sofa():
    s = Shape("sofa", ['front', 'seat', 'back', 'piping', 'wood', 'stuffing', 'spring'])
    # The front rail and the body under the cushions, slumped between the legs.
    def body(u, v):
        x = (u - 0.5) * 1.66
        y = 0.165 + 0.175 * v
        return x, y - 0.010 * math.sin(math.pi * u) * (1 - v), 0.395 + 0.014 * math.sin(math.pi * v) + 0.004 * wob(x * 6, v * 2, 0, 1.0)
    s.sheet(body, 34, 6, 'front', 0.0)
    s.sheet(lambda u, v: ((u - 0.5) * 1.66, 0.335 + 0.004 * wob(u * 9, v * 4, 1, 1.0), 0.40 - 0.70 * v), 20, 6, 'seat', 0.0)
    s.tube([((k / 24 - 0.5) * 1.66, 0.166 - 0.010 * math.sin(math.pi * k / 24), 0.399) for k in range(25)], 0.0048, 'piping', 6)
    # Two cushions. The right one took the weight of everybody who ever sat by the window.
    def slump(deep, cx, cz):
        def fn(x, y, z):
            k = math.exp(-(((x - cx) / 0.25) ** 2 + ((z - cz) / 0.21) ** 2))
            front = math.exp(-((z - 0.40) / 0.06) ** 2) * 0.012
            return x, y - (deep * k + front) * max((y - 0.33) / 0.16, 0) + 0.0045 * abs(wob(x * 5, z * 11, cx, 1.0)) * k, z
        return fn
    pillow(s, 'seat', (-0.413, 0.425, 0.085), 0.824, 0.19, 0.67, 6.0, 0.5, 13, 56, slump(0.030, -0.38, 0.10), (-0.62, 0.62), 1.0)
    pillow(s, 'seat', (0.414, 0.420, 0.090), 0.822, 0.18, 0.67, 6.0, 0.5, 13, 56, slump(0.058, 0.42, 0.12), (-0.62, 0.62), 5.0)
    # The back: buttoned, and it remembers shoulders.
    buttons = [(-0.66 + 0.33 * k, 0.72) for k in range(5)] + [(-0.495 + 0.33 * k, 0.575) for k in range(4)]
    def back(u, v):
        x = (u - 0.5) * 1.68
        a = min(v / 0.62, 1.0)
        lift = 0.030 * (1 - (2 * u - 1) ** 2) ** 0.7
        y = 0.42 + a * (0.375 + lift)
        z = -0.205 - 0.075 * a
        puff = 0.050 * math.sin(math.pi * min(a * 0.86 + 0.14, 1.0)) ** 0.6
        for bx, by in buttons:
            r = math.hypot(x - bx, (y - by) * 1.05)
            puff -= 0.045 * math.exp(-(r / 0.034) ** 1.25)
            dx, dy = abs(abs(x - bx) - abs(y - by) * 1.14), abs(y - by)       # pleats run from button to button
            if dy < 0.145 and abs(x - bx) < 0.165:
                puff -= 0.013 * math.exp(-(dx / 0.012) ** 2) * (1 - dy / 0.16)
        z += puff + 0.004 * wob(x * 7, y * 7, 2, 1.0)
        if v > 0.62:                 # over the top rail and down behind
            t = (v - 0.62) / 0.38
            ang = math.pi * min(t * 1.6, 1.0)
            cy, cz, r = 0.795 + lift, -0.325, 0.045
            if t < 0.625:
                y, z = cy + math.sin(ang) * r * 1.1, cz + math.cos(ang) * r + puff * (1 - t * 1.6)
            else:
                y, z = cy - (t - 0.625) / 0.375 * 0.62, cz - r - 0.004
        return x, y, z
    s.sheet(back, 96, 46, 'back', 0.0)
    for bx, by in buttons:
        if (bx, by) == buttons[2]:
            continue                 # pulled off, long before; the thread is still there
        x, y, z = min((back(u / 96, v / 92) for u in range(97) for v in range(56)), key=lambda p: math.hypot(p[0] - bx, p[1] - by))
        s.loft([[V(bx + math.cos(a) * r, by + math.sin(a) * r, z + h) for a in [k * math.tau / 10 for k in range(10)]] for h, r in ((0.0, 0.0115), (0.0045, 0.0115), (0.008, 0.008), (0.0092, 0.003))], 'piping', False)
    # Rolled arms, faced with a carved scroll.
    for sx in (-1, 1):
        prof = [(0.828, 0.19), (0.826, 0.34), (0.824, 0.47), (0.820, 0.52)] + [(0.892 - 0.076 * math.cos(a), 0.560 + 0.076 * math.sin(a)) for a in [math.radians(q) for q in range(-10, 231, 20)]] + [(0.922, 0.47), (0.926, 0.36), (0.926, 0.19)]
        prof = [prof[0]] + [p for p in prof[1:]]
        ringz = []
        for k in range(15):
            z = -0.385 + 0.775 * k / 14
            q = 1 + 0.05 * math.sin(math.pi * k / 14)
            worn = 0.012 * math.exp(-((z - 0.22) / 0.12) ** 2)
            ring_ = []
            for i, (x, y) in enumerate(prof):
                cx, cy = 0.875, 0.56
                yy = cy + (y - cy) * q - worn * max(0, (y - 0.60) / 0.04)
                xx = cx + (x - cx) * q
                pleat = 0.0035 * math.sin(i * 3.1 + 1) * math.exp(-(0.39 - z) / 0.05)
                ring_.append(V(sx * (xx + 0.003 * wob(x * 9, y * 9, z * 6, 1.0, sx) + pleat), yy + 0.003 * wob(y * 9, z * 7, 3, 1.0, sx), z))
            ringz.append(ring_ if sx > 0 else ring_)
        s.loft(ringz, 'front', True, True)
        cx, cy = 0.875, 0.56
        steps = [(0.985, 0.387), (1.0, 0.396), (1.0, 0.406), (0.965, 0.411), (0.90, 0.411), (0.875, 0.405), (0.78, 0.405), (0.745, 0.412), (0.66, 0.412), (0.62, 0.404)]
        s.loft([[V(sx * (cx + (x - cx) * k), (cy - 0.03) + (y - cy + 0.03) * (k if y > 0.45 else 0.55 + 0.45 * k), z) for x, y in prof] for k, z in steps], 'wood', False, True)
        # the volute: a raised spiral ending in a boss
        spiral = [(sx * (0.892 - (0.052 - 0.0125 * a / math.pi) * math.cos(a)), 0.560 + (0.052 - 0.0125 * a / math.pi) * math.sin(a), 0.4125) for a in [k * 0.42 - 0.4 for k in range(26)]]
        s.tube(spiral, [0.0065 - 0.0001 * k for k in range(26)], 'wood', 7)
        s.loft([[V(sx * 0.892 + math.cos(a) * r, 0.560 + math.sin(a) * r, 0.405 + h) for a in [k * math.tau / 12 for k in range(12)]] for h, r in ((0.0, 0.014), (0.010, 0.013), (0.014, 0.008), (0.015, 0.002))], 'wood', False)
        for z in (0.33, -0.33):
            s.lathe([(0.012, 0.0), (0.017, 0.004), (0.021, 0.02), (0.016, 0.034), (0.026, 0.060), (0.034, 0.088), (0.029, 0.110), (0.034, 0.122), (0.034, 0.170)], 'wood', 12, (sx * 0.845, 0, z))
    s.box((-0.80, 0.155, -0.36), (0.80, 0.175, 0.37), 'stuffing', 0.004)
    # The split corner: horsehair pushing out, a flap of velvet, one spring that got away.
    import random
    rnd = random.Random(4)
    for k in range(11):
        a, r = rnd.uniform(0, 6.3), rnd.uniform(0.0, 0.05)
        c = (0.66 + math.cos(a) * r * 1.7, 0.440 + rnd.uniform(-0.012, 0.03), 0.412 + abs(math.sin(a)) * r * 0.35)
        size = rnd.uniform(0.016, 0.032)
        rows = []
        for i in range(6):
            phi = -1.5 + 3.0 * i / 5
            rows.append([V(c[0] + math.cos(t) * math.cos(phi) * size * (1.3 + 0.5 * wob(k, t, phi, 1.0)), c[1] + math.sin(phi) * size * (0.8 + 0.4 * wob(k, phi, t, 1.0)), c[2] + math.sin(t) * math.cos(phi) * size * (1 + 0.5 * wob(t, k, phi, 1.0))) for t in [q * math.tau / 9 for q in range(9)]])
        s.loft(rows, 'stuffing')
    s.sheet(lambda u, v: (0.60 + 0.13 * u, 0.462 - 0.052 * v - 0.012 * wob(u * 5, v, 1, 1.0) * v, 0.425 + 0.030 * math.sin(v * 2.6) + 0.010 * wob(u * 4, v * 2, 3, 1.0)), 10, 7, 'front', 0.0014, back='plain' if 'plain' in s.mats else 'piping')
    coil = [(0.735 + math.cos(a) * (0.022 + 0.0012 * a), 0.415 + 0.0062 * a + 0.004 * math.sin(a), 0.428 + math.sin(a) * (0.018 + 0.001 * a)) for a in [k * 0.5 for k in range(32)]]
    s.tube(coil, 0.0017, 'spring', 5)
    return s.finish(M, 50)


def build_cushion():
    s = Shape("cushion", ['needle', 'plain', 'piping'])
    s.mats[0] = 'needle'
    pillow(s, 'needle', (0, 0.075, 0), 0.40, 0.19, 0.40, 7.0, 0.62, 15, 52, None, (0.0,), 9.0)
    for f in s.bm.faces:
        if f.calc_center_median().z < 0.07 and f.material_index == 0:
            f.material_index = 1
    low = min(v.co.z for v in s.bm.verts)
    s.warp(lambda x, y, z: (x, max(y - low, 0) + 0.018 * math.exp(-((x + 0.02) / 0.09) ** 2 - ((z - 0.02) / 0.09) ** 2) * (-1 if y - low > 0.07 else 0), z))
    return s.finish(M, 60)


pieces = [build_sofa(), build_cushion()]
kit.unwrap(pieces, {"cushion": 1.15}, 0.0025, 60)
kit.bake(pieces, os.path.join(OUT, "sofa"), 512 if "--draft" in ARGS else 1024, 12, arm=512)
kit.export(pieces, os.path.join(OUT, "sofa.glb"))
if LOOK:
    kit.baked_look(pieces, os.path.join(OUT, "sofa"))
    pieces[1].location = V(-0.62, 0.475, -0.02)
    pieces[1].rotation_euler = (math.radians(58), 0, 0.3)
    kit.floor()
    kit.look(os.path.join(LOOK, "sofa_a.jpg"), (0.75, 1.45, 2.0), (0.1, 0.42, 0), 30, (960, 640), 24)
    kit.look(os.path.join(LOOK, "sofa_b.jpg"), (0.95, 0.80, 1.15), (0.66, 0.46, 0.35), 35, (640, 640), 24)
    kit.look(os.path.join(LOOK, "sofa_c.jpg"), (-0.35, 0.95, 0.75), (-0.62, 0.55, -0.05), 32, (640, 640), 24)
