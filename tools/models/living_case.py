"""The suitcase on the sofa. The left half was packed by somebody who had time:
shirts folded in thirds. The right half was not.

  blender -b --factory-startup -P tools/models/living_case.py -- [--look DIR] [--draft]

Writes assets/models/own/living/case.glb: "base" and "lid" (each about the hinge
line when shut), "folded", "thrown". Origin of base: middle of its underside.
The lid's origin is the middle of the hinge, y 0 at the rim.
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
W, D, HB, HL, R, T = 0.64, 0.43, 0.135, 0.07, 0.042, 0.005


def fibre(seed=0.0, tone=(0.082, 0.036, 0.018)):
    """Vulcanised fibreboard: a grained brown skin over grey-brown layers, scuffed through on every corner."""
    def recipe(g):
        grain = g.cells(330, 'F1', seed, 0.002)
        n = g.wide(g.noise(6, 6, 0.62, offset=seed))
        col = g.mix(n, tone, tuple(t * 2.1 for t in tone))
        col = g.shade(col, 0.72 + grain * 0.75)
        scar = g.step(g.noise(17, 6, 0.6, (0.12, 1.8, 1.0), seed + 3, 0.7), 0.655, 0.68) + g.step(g.noise(13, 6, 0.6, (1.4, 0.9, 0.1), seed + 8, 0.6), 0.67, 0.69)
        rub = g.step(g.edge(0.018) * 1.6 + g.noise(45, 6, 0.7, offset=seed + 5) * 0.75, 0.78, 0.95)
        col = g.mix(g.math('MINIMUM', scar * 0.7 + rub, 1.0), col, g.mix(grain, (0.16, 0.10, 0.06), (0.30, 0.215, 0.14)))
        bloom = g.step(g.noise(9, 6, 0.6, offset=seed + 12), 0.56, 0.7)
        col = g.mix(bloom * 0.45, col, (0.17, 0.155, 0.115))
        col = g.shade(col, 1.0 - g.crease(0.02) * 0.5)
        return kit.settle(g, col, 0.5 + bloom * 0.3 + rub * 0.35, 0.7, grain * 0.0006 - rub * 0.0005, seed)
    return recipe


def hide(g):
    """Leather on the corners and the handle: dry, split across the bend."""
    grain = g.cells(520, 'F1', 2, 0.002)
    split = g.step(g.cells(70, 'DISTANCE_TO_EDGE', 4, 0.008), 0.06, 0.0)
    n = g.wide(g.noise(30, 5, 0.65))
    col = g.shade(g.mix(n, (0.13, 0.058, 0.026), (0.27, 0.145, 0.07)), 0.75 + grain * 0.6 - split * 0.5)
    col = g.mix(g.step(g.edge(0.006), 0.4, 0.8) * 0.6, col, (0.32, 0.215, 0.12))
    return kit.settle(g, col, 0.62, 0.55, grain * 0.0004 - split * 0.0008)


def lining(seed=0.0):
    """Printed paper: a brown tartan, foxed, blistered, torn off at one corner."""
    def recipe(g):
        a = g.step(g.abs(g.sin(g.x * 74.0)), 0.80, 0.86)
        b = g.step(g.abs(g.sin((g.z + g.y) * 74.0)), 0.80, 0.86)
        c = g.step(g.abs(g.sin(g.x * 74.0 + 0.9)), 0.985, 0.995) + g.step(g.abs(g.sin((g.z + g.y) * 74.0 + 0.9)), 0.985, 0.995)
        col = g.mix((a + b) * 0.4, (0.36, 0.275, 0.165), (0.15, 0.075, 0.04))
        col = g.mix(g.math('MINIMUM', c, 1.0) * 0.6, col, (0.10, 0.12, 0.08))
        col = kit.stained(g, g.shade(col, 0.75 + g.noise(12, 5) * 0.5), 1.0, 8, seed)
        fox = g.step(g.noise(80, 5, 0.65, offset=seed + 2), 0.66, 0.74)
        col = g.mix(fox * 0.6, col, (0.17, 0.085, 0.035))
        gone = g.step(g.noise(7, 6, 0.6, offset=seed + 31, distort=0.4), 0.655, 0.665)
        col = g.mix(gone, col, g.shade((0.21, 0.165, 0.115), 0.7 + g.noise(160, 4) * 0.6))
        col = g.shade(col, 1.0 - g.crease(0.06) * 0.65)
        return kit.settle(g, col, 0.88, 0.45, g.noise(22, 4, offset=9) * 0.0014 - gone * 0.0006, seed)
    return recipe


SHIRTS = {
    'white': ((0.43, 0.40, 0.33), None, 0), 'blue': ((0.085, 0.13, 0.21), (0.17, 0.215, 0.27), 0), 'maroon': ((0.155, 0.034, 0.030), (0.09, 0.022, 0.022), 0),
    'grey': ((0.145, 0.14, 0.13), (0.24, 0.23, 0.205), 0), 'check': ((0.30, 0.245, 0.165), (0.12, 0.055, 0.035), 120.0),
}
M = {'fibre': kit.material('fibre', fibre()), 'hide': kit.material('hide', hide, 0.03), 'lining': kit.material('lining', lining(2.0)),
     'steel': kit.material('steel', kit.tin((0.40, 0.37, 0.30), 0.62, 0.5, 2.0), 0.02), 'thread': kit.material('thread', kit.cloth((0.42, 0.33, 0.2)), 0.02)}
for i, (k, (c1, c2, chk)) in enumerate(SHIRTS.items()):
    M[k] = kit.material(k, kit.cloth(c1, c2, i * 3.0, 0.5, check=chk))


def ring(off, y, w=W, d=D, r=R, seg=5):
    """Round the case, `off` outside its skin."""
    out = []
    for cx, cz, a0 in ((1, 1, 0.0), (-1, 1, 0.5), (-1, -1, 1.0), (1, -1, 1.5)):
        for k in range(seg + 1):
            a = math.pi * (a0 + 0.5 * k / seg)
            out.append((cx * (w / 2 - r) + math.cos(a) * (r + off), y, cz * (d / 2 - r) + math.sin(a) * (r + off)))
    return out


def dent(p, seed):
    x, y, z = p
    return x + 0.0022 * wob(x, y, z, 7, seed), y + 0.0018 * wob(x, y, z, 6, seed + 3), z + 0.0022 * wob(x, y, z, 7, seed + 6)


def shell(s, h, seed):
    """An open tray `h` deep: skin, a steel rim, paper inside."""
    long_ = lambda pts: [q for a, b in zip(pts, pts[1:] + pts[:1]) for q in ([a] if math.dist(a, b) < 0.05 else [tuple(a[i] + (b[i] - a[i]) * k / 6 for i in range(3)) for k in range(6)])]
    prof = [(-0.05, 0.0), (-0.009, 0.0), (-0.0025, 0.003), (0.0, 0.010), (0.0, h * 0.5), (0.0, h - 0.012)]
    rim = [(0.0022, h - 0.012), (0.0026, h - 0.004), (0.001, h), (-T, h), (-T - 0.001, h - 0.006)]
    inn = [(-T, h - 0.006), (-T, h * 0.5), (-T - 0.001, 0.014), (-T - 0.008, 0.007), (-0.05, 0.006)]
    rows = lambda pr: [[V(*dent(p, seed)) for p in long_(ring(o, y))] for o, y in pr]
    s.loft(rows(prof), 'fibre', True, False)
    s.loft(rows(rim), 'steel', False, False)
    s.loft(rows(inn), 'lining', False, True)
    for sx, sz in ((1, 1), (-1, 1), (1, -1), (-1, -1)):          # corner caps, stitched and riveted
        def cap(u, v, sx=sx, sz=sz):
            a = math.pi * 0.5 * (u * 1.9 - 0.45)
            a2 = min(max(a, 0), math.pi / 2)
            past = (a - a2) * 0.055
            top = 0.052 * (1 - 0.32 * abs(u - 0.5) * 2) + 0.002 * wob(u * 5, sx, sz, 1.0)
            y = v * top
            low = max(1 - y / 0.010, 0)
            rr = R + 0.0032 - low * low * 0.005
            x, z = math.cos(a2) * rr - math.sin(a2) * past, math.sin(a2) * rr + math.cos(a2) * past
            return dent((sx * (W / 2 - R + x), y + 0.0004, sz * (D / 2 - R + z)), seed)
        flip = sx * sz > 0
        s.sheet((lambda u, v, c=cap: c(1 - u, v)) if flip else cap, 14, 6, 'hide', 0.0025)
        for u in (0.16, 0.5, 0.84):
            x, y, z = cap(u, 0.72)
            n = V(sx * (1 if u < 0.6 else 0.1), 0, sz * (1 if u > 0.4 else 0.1)).normalized()
            q = V(x, y, z)
            e1 = n.cross(V(0, 1, 0)).normalized()
            s.loft([[q + n * hh + (e1 * math.cos(t) + V(0, 1, 0) * math.sin(t)) * rr for t in [k * math.tau / 7 for k in range(7)]] for hh, rr in ((0.0, 0.0044), (0.0014, 0.0040), (0.0024, 0.002))], 'steel', False, True)


def build_base():
    s = Shape("base", ['fibre', 'steel', 'lining', 'hide', 'thread'])
    shell(s, HB, 1)
    f = D / 2
    for x in (-0.205, 0.205):       # the lower halves of the catches
        s.box((x - 0.027, HB - 0.046, f), (x + 0.027, HB - 0.006, f + 0.0032), 'steel', 0.0014)
        s.box((x - 0.012, HB - 0.040, f + 0.003), (x + 0.012, HB - 0.012, f + 0.0095), 'steel', 0.002)
        s.lathe([(0.006, 0.0), (0.0065, 0.003), (0.004, 0.0045)], 'steel', 9, (x + 0.02, HB - 0.012, f + 0.004))
    for x in (-0.075, 0.075):       # loops and the handle, one stitch from coming off
        s.box((x - 0.016, HB - 0.062, f), (x + 0.016, HB - 0.022, f + 0.003), 'steel', 0.0012)
        s.tube([(x - 0.009, HB - 0.035, f + 0.002), (x - 0.009, HB - 0.039, f + 0.013), (x + 0.009, HB - 0.039, f + 0.013), (x + 0.009, HB - 0.035, f + 0.002)], 0.0022, 'steel', 6)
    pts = [(-0.084 + 0.168 * k / 14, HB - 0.040 - 0.026 * math.sin(math.pi * k / 14) ** 0.6 - 0.004 * k / 14, f + 0.013 + 0.016 * math.sin(math.pi * k / 14)) for k in range(15)]
    s.tube(pts, [0.0055 + 0.0055 * math.sin(math.pi * k / 14) ** 0.5 for k in range(15)], 'hide', 10, 0.72)
    return s.finish(M, 45)


def build_lid():
    """Built shut, upside down on the base; its origin is the hinge."""
    s = Shape("lid", ['fibre', 'steel', 'lining', 'hide', 'thread'])
    shell(s, HL, 9)
    s.warp(lambda x, y, z: (x, HL - y, z))
    f = D / 2
    for x in (-0.205, 0.205):
        s.box((x - 0.016, 0.004, f), (x + 0.016, 0.034, f + 0.003), 'steel', 0.0012)
        s.tube([(x - 0.008, 0.016, f + 0.003), (x - 0.008, -0.002, f + 0.008), (x + 0.008, -0.002, f + 0.008), (x + 0.008, 0.016, f + 0.003)], 0.0016, 'steel', 5)
    # a ruched pocket in the lid, its elastic long gone
    def pocket(u, v):
        x, r = (u - 0.5) * (W - 0.05), v * 0.21
        sag = 0.020 * v * (0.6 + 0.5 * math.sin(u * math.pi)) + 0.0055 * math.sin(u * 95 + 2 * math.sin(v * 3)) * (0.25 + v)
        return x, HL - 0.010 - sag - 0.012 * v * max(0, wob(u * 4, 1, 2, 1.0)), 0.195 - r - 0.022 * v * abs(wob(u * 3, 5, 1, 1.0))
    s.sheet(pocket, 90, 9, 'lining', 0.0009, back='lining')
    s.warp(lambda x, y, z: (x, y, z + D / 2))
    return s.finish(M, 45)


def garment(s, mat, x, z, y, w, d, seed, layers=3):
    """Folded in thirds: one sheet going there, back, and there again."""
    gap, t = 0.0085, 0.0042
    path = []
    for k in range(layers):
        ends = (-d / 2, d / 2) if k % 2 == 0 else (d / 2, -d / 2)
        path += [(ends[0] + (ends[1] - ends[0]) * i / 7, k * gap) for i in range(8)]
        if k < layers - 1:
            path += [(ends[1] + math.copysign(gap * 0.75 * math.sin(math.pi * i / 4), ends[1]), k * gap + gap * i / 4) for i in range(1, 4)]
    n = len(path) - 1

    def fn(u, v):
        k = min(v * n, n - 1e-6)
        i = int(k)
        q, h = (path[i][m] + (path[i + 1][m] - path[i][m]) * (k - i) for m in (0, 1))
        skew = 0.010 * wob(seed, h * 60, 0, 1.0)
        soft = 0.0065 * wob(x + u * 0.5, q * 2, seed, 6.0) + 0.0022 * wob(u, q * 5, seed, 11.0)
        slump = -0.010 * (abs(u - 0.5) * 2) ** 4
        return x + (u - 0.5) * w * (1 + 0.03 * wob(h * 50, seed, 1, 1.0)) + skew, y + h + t + soft + slump, z + q + 0.006 * wob(u * 3, h * 50, seed, 1.0)
    s.sheet(fn, 9, n, mat, t)
    return y + layers * gap + 0.003


def build_folded():
    s = Shape("folded", ['white', 'blue', 'maroon', 'grey', 'check'])
    y = 0.012
    for k, m in enumerate(('grey', 'white', 'check', 'blue')):
        y = garment(s, m, -0.165 + 0.008 * wob(k, 0, 0, 1.0), 0.004 * k - 0.005, y, 0.262 - 0.006 * k, 0.35 - 0.012 * k, k + 1.0)
    garment(s, 'maroon', -0.10, 0.035, y, 0.22, 0.26, 9.0, 3)
    return s.finish(M, 60, fix=False)


def build_thrown():
    """Two shirts and a skirt, thrown in from the wardrobe and pushed down with a flat hand."""
    t = 0.007
    case = [((-0.04, 0.0, -D / 2), (W / 2, 0.012, D / 2)), ((W / 2 - t, 0, -D / 2), (W / 2 + 0.001, HB, D / 2)), ((-0.04, 0, D / 2 - t), (W / 2, HB, D / 2 + 0.001)), ((-0.04, 0, -D / 2 - 0.001), (W / 2, HB, -D / 2 + t)),
            ((-0.30, 0.0, -0.17), (-0.035, 0.125, 0.17)), ((-1, -0.03, -1), (1.2, 0.0, 1))]
    rough = 24 if "--draft" in ARGS else 52
    wave = lambda a, b, h: (lambda u, v: h * (math.sin(u * a) * math.cos(v * b) + 0.5 * math.sin(u * a * 0.6 + v * b * 1.4 + 1)))
    one = kit.drape("t1", M['grey'], 0.56, 0.60, (0.145, 0.10, 0.0), case, 50, 1500, 0.5, rough, 0.04, wave(9, 8, 0.05), 5.0, squeeze=0.6, seed=3, soft=3)
    lo = max(v.co.z for v in one.data.vertices)
    two = kit.drape("t2", M['blue'], 0.60, 0.56, (0.16, lo + 0.05, -0.03), case + [((0.0, 0, -0.17), (0.29, lo * 0.7, 0.17))], 55, 1900, -0.5, rough, 0.04, wave(8, 9, 0.045), 5.0, squeeze=0.62, seed=5, soft=3)
    for o in (one, two):
        kit.thicken(o, 0.0022)
    # The sleeve of the red one never made it over the rim.
    s = Shape("sleeve", ['maroon'])
    way = [(0.10, 0.115, 0.02), (0.13, 0.142, 0.08), (0.155, 0.152, 0.14), (0.166, 0.150, 0.19), (0.172, 0.141, 0.217), (0.176, 0.108, 0.233), (0.180, 0.065, 0.236), (0.188, 0.022, 0.238), (0.197, 0.006, 0.262), (0.203, 0.006, 0.31)]
    fine = [tuple(way[i][m] + (way[i + 1][m] - way[i][m]) * k / 5 for m in range(3)) for i in range(len(way) - 1) for k in range(5)] + [way[-1]]
    s.tube(fine, [0.056 - 0.017 * i / len(fine) for i in range(len(fine))], 'maroon', 18, 0.16, (0, 1, 0.25))
    s.warp(lambda x, y, z: (x + 0.004 * wob(x, y, z, 14, 4), y + 0.0065 * wob(x, y, z, 22, 6), z + 0.0055 * wob(x, y, z, 19, 8)))
    return kit.merge("thrown", [one, two, s.finish(M, 60)])


pieces = [build_base(), build_lid(), build_folded(), build_thrown()]
kit.unwrap(pieces, {"base": 1.1, "lid": 1.0, "folded": 0.72, "thrown": 0.62}, 0.003, 62)
kit.bake(pieces, os.path.join(OUT, "case"), 512 if "--draft" in ARGS else 1024, 12, arm=512)
kit.export(pieces, os.path.join(OUT, "case.glb"))
if LOOK:
    kit.baked_look(pieces, os.path.join(OUT, "case"))
    pieces[1].location = V(0, HB, -D / 2)
    pieces[1].rotation_euler = (-math.radians(104), 0, 0)
    kit.floor()
    kit.look(os.path.join(LOOK, "case_a.jpg"), (0.40, 0.72, 0.95), (0.0, 0.17, -0.05), 33)
    kit.look(os.path.join(LOOK, "case_b.jpg"), (0.36, 0.42, 0.62), (0.13, 0.08, 0.08), 38)
