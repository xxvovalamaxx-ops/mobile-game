"""The small things: what the table was laid with, what stood on the dresser and
the sill, the frames, the lamp, and what is worth taking.

  blender -b --factory-startup -P tools/models/living_things.py -- [--look DIR] [--draft]

Writes assets/models/own/living/things.glb. Origin: middle of the base, except
frames (middle of the back, hanging on z 0), the pendant (its hook in the
ceiling) and cutlery (middle, lying along z, business end towards -z).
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
PRINTS = bpy.data.images.load(os.path.join(OUT, "prints_diff_1k.jpg"))


def cell(g, x, y, w, h, u, v):
    """A cell of the prints atlas; u, v run 0..1 from its bottom left."""
    return g.image(PRINTS, (u * w + x) / 1024.0, ((v - 1.0) * h - y) / 1024.0 + 1.0)


def china(seed=0.0, supper=False):
    def recipe(g):
        r = g.math('SQRT', g.x * g.x + g.z * g.z)
        n = g.wide(g.noise(20, 5, 0.6, offset=seed))
        col = g.mix(n, (0.50, 0.465, 0.38), (0.60, 0.57, 0.485))
        craze = g.step(g.cells(130, 'DISTANCE_TO_EDGE', seed, 0.004), 0.035, 0.0)
        col = g.mix(craze * (0.25 + n * 0.5), col, (0.20, 0.135, 0.075))
        a = g.math('ARCTAN2', g.z, g.x)
        # A transfer of cornflowers round the rim, worn off where forks went.
        rim = g.abs(r - 0.107)
        bloom = g.step(rim * 26.0 + g.abs(g.sin(a * 9.0)) * 0.9, 0.42, 0.30)
        stalk = g.step(g.abs(r - 0.107 - g.sin(a * 18.0) * 0.0045), 0.0016, 0.0008)
        kept = g.step(g.noise(30, 4, offset=seed + 5), 0.40, 0.48)
        col = g.mix(bloom * kept * 0.85, col, (0.10, 0.135, 0.24))
        col = g.mix(stalk * kept * 0.8, col, (0.12, 0.155, 0.085))
        band = g.step(g.abs(r - 0.1235), 0.0014, 0.0006) + g.step(g.abs(r - 0.090), 0.0008, 0.0003)
        col = g.mix(g.math('MINIMUM', band, 1.0) * kept * 0.8, col, (0.24, 0.15, 0.055))
        rough = 0.16 + n * 0.12
        h = 0.0
        if supper:           # they were half way through
            edge = r + (g.noise(26, 6, 0.6, offset=seed + 9) - 0.5) * 0.075 + g.step(g.sin(a + seed * 2.0), -0.6, 0.9) * 0.035
            crust = g.step(edge, 0.073, 0.066)
            dark = g.step(edge, 0.060, 0.067) * crust
            col = g.mix(crust * 0.85, col, g.shade(g.mix(g.noise(90, 5, 0.7, offset=seed), (0.055, 0.032, 0.018), (0.17, 0.115, 0.065)), 0.6 + n * 0.6))
            col = g.mix(dark * 0.6, col, (0.03, 0.018, 0.010))
            rough = g.lerp(crust, rough, 0.9)
            h = crust * (0.0006 + g.noise(150, 4, 0.7) * 0.0010)
        chip = g.step(g.edge(0.003) * 0.6 + g.noise(70, 4, 0.7, offset=seed + 14) * 0.7, 0.86, 0.9)
        col = g.mix(chip, col, (0.42, 0.33, 0.22))
        return kit.settle(g, g.shade(col, 1.0 - g.crease(0.02) * 0.5), rough, 0.52, h - craze * 0.00006, seed)
    return recipe


def enamelled(base, rimc, seed=0.0):
    def recipe(g):
        n = g.wide(g.noise(14, 5, 0.6, offset=seed))
        col = g.shade(base, 0.75 + n * 0.35)
        lip = g.step(g.edge(0.004), 0.5, 0.8)
        col = g.mix(lip * 0.8, col, rimc)
        chipn = g.noise(30, 6, 0.65, offset=seed + 4) + g.edge(0.006) * 0.16
        chip = g.step(chipn, 0.70, 0.715)
        halo = g.step(chipn, 0.655, 0.70)
        rust = g.mix(g.noise(200, 4, 0.7), (0.045, 0.018, 0.009), (0.16, 0.062, 0.024))
        col = g.mix(halo * 0.5, col, g.times(col, (0.75, 0.42, 0.2)))
        col = g.mix(chip, col, rust)
        run = g.step(g.noise(44, 4, 0.6, (1, 0.05, 1), seed + 8), 0.60, 0.72) * g.step(chipn, 0.52, 0.62)
        col = g.mix(run * 0.55, col, (0.20, 0.09, 0.035))
        return kit.settle(g, g.shade(col, 1.0 - g.crease(0.03) * 0.5), g.lerp(chip, 0.22 + n * 0.15, 0.95), 0.6, -0.0006 * chip, seed)
    return recipe


def gilt(g):
    """Gold leaf on red clay on plaster: rubbed to the clay on the ridges, plaster where it was knocked."""
    n = g.wide(g.noise(30, 6, 0.65))
    worn = g.step(g.edge(0.004) * 0.9 + n * 0.5, 0.55, 0.95)
    col = g.mix(n, (0.21, 0.135, 0.045), (0.40, 0.275, 0.10))
    col = g.mix(worn * 0.75, col, (0.115, 0.036, 0.021))
    lost = g.step(g.noise(17, 6, 0.6, offset=4), 0.665, 0.675)
    col = g.mix(lost, col, (0.44, 0.40, 0.32))
    col = g.shade(col, 1.0 - g.crease(0.010) * 0.85)
    r = kit.settle(g, col, 0.42 + worn * 0.3 + lost * 0.3, 0.75, n * 0.0005 - lost * 0.0014, 2)
    r['metal'] = (1.0 - worn * 0.8) * (1.0 - lost) * 0.55 * (1.0 - g.step(g.up, 0.3, 0.9) * 0.8)
    return r


def grille(g):
    """Loudspeaker cloth, gold thread in brown, a hand-sized stain."""
    weave = g.sin(g.x * 2600.0) * g.sin(g.y * 2600.0)
    gold = g.step(g.sin((g.x + g.y * 0.0) * 420.0), 0.82, 0.92)
    col = g.shade(g.mix(gold * 0.7, (0.135, 0.085, 0.045), (0.34, 0.25, 0.11)), 0.75 + weave * 0.25)
    return kit.settle(g, g.shade(kit.stained(g, col, 0.9, 9, 1), 1.0 - g.crease(0.02) * 0.6), 0.92, 0.5, weave * 0.0003)


def opal(g):
    """White glass, flashed; dead flies and dust shadow the bowl."""
    n = g.wide(g.noise(9, 5, 0.6))
    a = g.math('ARCTAN2', g.z, g.x)
    col = g.mix(n * 0.5, (0.60, 0.58, 0.49), (0.44, 0.40, 0.30))
    soot = g.step(g.noise(26, 6, 0.65, (1, 0.25, 1), 5), 0.52, 0.72)
    col = g.mix(soot * 0.45, col, (0.19, 0.155, 0.10))
    rose = g.step(g.abs(g.sin(a * 4.0)), 0.30, 0.18) * g.step(g.abs(g.y + 1.005), 0.022, 0.016)
    col = g.mix(rose * 0.4, col, (0.30, 0.13, 0.10))
    col = g.shade(col, 1.0 - g.crease(0.04) * 0.4)
    return kit.settle(g, col, 0.25 + soot * 0.4, 0.8, 0.0, 6)


def coffee(g):
    a = g.math('ARCTAN2', g.x, g.z) / math.tau + 0.5
    pic = cell(g, 0, 704, 512, 128, a, (g.y - 0.004) / 0.122)
    rust = g.step(g.noise(26, 6, 0.68) + g.edge(0.004) * 0.22 + g.step(g.y, 0.022, 0.0) * 0.10, 0.635, 0.665)
    scab = g.mix(g.noise(220, 5, 0.7), (0.04, 0.017, 0.009), (0.17, 0.07, 0.028))
    col = g.mix(rust, pic, scab)
    scuff = g.step(g.noise(60, 5, 0.7, (1, 0.2, 1), 6), 0.66, 0.7)
    col = g.mix(scuff * 0.6 * (1.0 - rust), col, (0.25, 0.235, 0.205))
    r = kit.settle(g, g.shade(col, 1.0 - g.crease(0.008) * 0.6), g.lerp(rust, 0.36, 0.95), 0.6, rust * g.noise(220, 5, 0.7) * 0.001)
    r['metal'] = scuff * 0.5 * (1.0 - rust)
    return r


def blade(g):
    """The one thing in the drawer that was looked after: oiled, and it helped."""
    draw = g.noise(260, 3, 0.6, (0.6, 1, 0.012))
    spot = g.step(g.noise(75, 6, 0.7), 0.655, 0.70)
    col = g.shade((0.50, 0.49, 0.455), 0.55 + draw * 0.75)
    col = g.mix(g.wide(g.noise(14, 5)) * 0.35, col, (0.17, 0.14, 0.10))
    col = g.mix(spot * 0.85, col, (0.075, 0.034, 0.016))
    r = {'color': col, 'rough': 0.24 + draw * 0.2 + spot * 0.5, 'height': draw * 0.00008 - spot * 0.0002}
    r['metal'] = (1.0 - spot) * 0.95
    return r


def wax(g):
    n = g.wide(g.noise(18, 5, 0.6))
    col = g.mix(n, (0.44, 0.36, 0.215), (0.58, 0.51, 0.35))
    soot = g.step(g.noise(130, 5, 0.7), 0.62, 0.7)
    return kit.settle(g, g.shade(g.mix(soot * 0.4, col, (0.13, 0.095, 0.055)), 1.0 - g.crease(0.012) * 0.6), 0.38, 0.55, n * 0.0005, 2)


def clay(g):
    n = g.wide(g.noise(30, 6, 0.65))
    salt = g.step(g.noise(12, 6, 0.62, offset=3), 0.54, 0.66)
    col = g.mix(salt * 0.65, g.shade((0.215, 0.092, 0.05), 0.7 + n * 0.5), (0.40, 0.36, 0.29))
    moss = g.step(g.noise(40, 6, 0.7, offset=8) + g.step(g.y, 0.05, 0.0) * 0.1, 0.62, 0.7)
    col = g.mix(moss * 0.8, col, (0.07, 0.085, 0.032))
    return kit.settle(g, g.shade(col, 1.0 - g.crease(0.03) * 0.5), 0.95, 0.5, n * 0.0006 + moss * 0.0012, 4)


def soil(g):
    n = g.noise(90, 6, 0.75)
    return {'color': g.mix(g.step(g.noise(26, 5, offset=4), 0.55, 0.65) * 0.7, g.mix(n, (0.018, 0.012, 0.008), (0.075, 0.052, 0.032)), (0.06, 0.075, 0.028)), 'rough': 0.98, 'height': n * 0.004}


def books(g):
    u, v = (g.x + 0.128) / 0.256, g.y / 0.205
    pic = cell(g, 320, 832, 256, 160, u, v)
    pages = g.shade((0.40, 0.33, 0.21), 0.55 + g.step(g.sin(g.x * 4200.0), -0.5, 0.5) * 0.35 + g.noise(16, 4) * 0.3)
    top = g.step(g.up, 0.5, 0.8)
    col = g.mix(top, pic, pages)
    col = g.mix(g.step(g.edge(0.004), 0.45, 0.85) * 0.5, col, (0.33, 0.27, 0.18))
    return kit.settle(g, g.shade(kit.stained(g, col, 0.8, 9, 3), 1.0 - g.crease(0.02) * 0.6), 0.85, 0.7, g.noise(300, 3) * 0.0003, 3)


def paper(seed=0.0):
    def recipe(g):
        n = g.wide(g.noise(11, 5, 0.6, offset=seed))
        col = g.mix(n, (0.37, 0.30, 0.19), (0.53, 0.47, 0.34))
        line = g.step(g.sin(g.z * 900.0 + g.noise(60, 2) * 5.0), 0.55, 0.85) * g.step(g.abs(g.z), 0.022, 0.020) * g.step(g.abs(g.x + 0.01), 0.048, 0.044)
        col = g.mix(line * g.step(g.noise(260, 2, 0.5, (1, 1, 0.2), seed), 0.42, 0.52) * 0.7, col, (0.07, 0.06, 0.09))
        layers = g.step(g.sin(g.y * 3600.0), 0.2, 0.8) * (1.0 - g.step(g.abs(g.up), 0.4, 0.7))
        col = g.shade(kit.stained(g, col, 0.9, 10, seed), 1.0 - layers * 0.45)
        return kit.settle(g, g.shade(col, 1.0 - g.crease(0.008) * 0.5), 0.93, 0.45, n * 0.0003, seed)
    return recipe


M = {k: kit.material(k, r, ao) for k, r, ao in (
    ('china', china(1.0), 0.03), ('supper', china(6.0, True), 0.03), ('silver', kit.tin((0.42, 0.395, 0.33), 0.12, 0.35, 5.0, 0.3), 0.01), ('jug', enamelled((0.46, 0.43, 0.34), (0.05, 0.075, 0.12), 2.0), 0.05),
    ('gilt', gilt, 0.02), ('wx', kit.varnished((0.056, 0.030, 0.017), 'x', 31.0, 0.6), 0.03), ('wy', kit.varnished((0.056, 0.030, 0.017), 'y', 35.0, 0.6), 0.03), ('grille', grille, 0.02),
    ('brass', kit.tin((0.40, 0.275, 0.11), 0.3, 0.5, 9.0), 0.015), ('opal', opal, 0.05), ('bead', enamelled((0.35, 0.33, 0.26), (0.35, 0.33, 0.26), 9.0), 0.01), ('coffee', coffee, 0.01),
    ('lid', kit.tin((0.36, 0.32, 0.24), 0.75, 0.6, 12.0), 0.01), ('blade', blade, 0.01), ('grip', kit.varnished((0.040, 0.022, 0.013), 'z', 39.0, 0.3, 0.5), 0.01), ('wax', wax, 0.02), ('string', kit.cloth((0.30, 0.235, 0.14), None, 2.0, 0.3), 0.01),
    ('clay', clay, 0.04), ('soil', soil, 0.03), ('books', books, 0.02), ('paper', paper(3.0), 0.01), ('ribbon', kit.cloth((0.17, 0.035, 0.032), None, 6.0, 0.4), 0.01), ('black', kit.cloth((0.035, 0.030, 0.026), None, 8.0, 0.4), 0.02))}


def lathe(s, prof, mat, n=40, wave=None):
    """Turned about y, with points close enough together to stay round."""
    rows = []
    for r, y in prof:
        ring = []
        for k in range(n):
            a = math.tau * k / n
            q = r * (1 + (wave(a, y) if wave else 0.0))
            ring.append(V(math.cos(a) * q, y + 0.0004 * wob(math.cos(a), math.sin(a), y * 30, 1.0), math.sin(a) * q))
        rows.append(ring)
    s.loft(rows, mat)


def build_plate(name, mat, r=0.126, deep=0.0):
    s = Shape(name, [mat])
    lathe(s, [(0.002, 0.004), (0.060 * r / 0.126, 0.004), (0.068 * r / 0.126, 0.0), (0.072 * r / 0.126, 0.0), (0.075 * r / 0.126, 0.005), (r * 0.80, 0.014 + deep), (r * 0.985, 0.0225 + deep), (r, 0.0245 + deep), (r * 0.995, 0.0262 + deep),
              (r * 0.97, 0.0258 + deep), (r * 0.79, 0.0185 + deep), (r * 0.70, 0.0125 + deep * 0.3), (r * 0.60, 0.0088), (r * 0.3, 0.0080), (0.002, 0.0080)], mat, 44)
    return s.finish(M, 50)


def build_cup():
    s = Shape("cup", ['china'])
    lathe(s, [(0.002, 0.004), (0.020, 0.004), (0.022, 0.0), (0.025, 0.0), (0.026, 0.005), (0.034, 0.014), (0.0405, 0.035), (0.0425, 0.066), (0.0436, 0.069), (0.0425, 0.0702), (0.0405, 0.068), (0.0385, 0.036), (0.031, 0.015), (0.012, 0.0085), (0.002, 0.008)], 'china', 30)
    s.tube(*kit.eased([(0.0395, 0.056, 0), (0.052, 0.060, 0), (0.064, 0.050, 0), (0.063, 0.034, 0), (0.050, 0.022, 0), (0.036, 0.019, 0)], [0.0036, 0.0034, 0.0032, 0.0032, 0.0034, 0.0042], 3), 'china', 8, 1.5)
    return s.finish(M, 50)


def build_tumbler():
    s = Shape("tumbler", ['china'])
    fl = lambda a, y: 0.012 * math.cos(a * 10) * max(0.0, 1 - y / 0.06)
    lathe(s, [(0.002, 0.0), (0.026, 0.0), (0.0285, 0.002), (0.030, 0.03), (0.0335, 0.105), (0.0338, 0.1065), (0.0325, 0.107), (0.0318, 0.105), (0.0285, 0.03), (0.0265, 0.011), (0.002, 0.010)], 'china', 30, fl)
    return s.finish(M, 40)


def build_jug():
    s = Shape("jug", ['jug'])
    def lip(a, y):
        return 0.26 * math.exp(-((a - math.pi) / 0.26) ** 2) * max(0, (y - 0.17) / 0.05) - 0.06 * math.exp(-((abs(a - math.pi) - 0.55) / 0.2) ** 2) * max(0, (y - 0.17) / 0.05)
    lathe(s, [(0.002, 0.003), (0.052, 0.003), (0.055, 0.0), (0.058, 0.0), (0.060, 0.006), (0.071, 0.035), (0.074, 0.070), (0.066, 0.115), (0.051, 0.155), (0.048, 0.180), (0.055, 0.208), (0.0585, 0.215), (0.0575, 0.2185), (0.0545, 0.217), (0.051, 0.205),
              (0.0445, 0.180), (0.0475, 0.155), (0.063, 0.115), (0.071, 0.070), (0.067, 0.035), (0.05, 0.006), (0.002, 0.005)], 'jug', 40, lip)
    s.tube(*kit.eased([(0.050, 0.196, 0), (0.074, 0.206, 0), (0.101, 0.186, 0), (0.106, 0.146, 0), (0.095, 0.105, 0), (0.0685, 0.090, 0)], [0.0055, 0.006, 0.0062, 0.0060, 0.0055, 0.0050], 4), 'jug', 9, 1.7)
    return s.finish(M, 45)


def cutlery(name):
    s = Shape(name, ['silver'])
    def stem(z0, z1, w0, w1, y=0.004, n=10):
        def fn(u, v):
            z = z0 + (z1 - z0) * v
            k = v ** 2.4 if w1 > w0 else v
            w = w0 + (w1 - w0) * k + (0.0016 * math.sin(v * math.pi) if w1 > w0 else 0)
            if v > 0.93:
                w *= math.sqrt(max(1 - ((v - 0.93) / 0.072) ** 2, 0.02))
            return (u - 0.5) * 2 * w, y + 0.0035 * math.sin(v * 3.0) + 0.0009 * math.cos((u - 0.5) * 3), z
        s.sheet(fn, 4, n, 'silver', 0.0021)
    if name == "knife":
        stem(-0.005, 0.105, 0.0056, 0.0078, 0.0045, 9)
        s.sheet(lambda u, v: ((u - 0.35) * 0.0195 * (1 - max(v - 0.8, 0) ** 1.6 * 9 * (u < 0.5)), 0.0052, -0.003 - 0.112 * v), 4, 12, 'silver', 0.0015, )
        s.warp(lambda x, y, z: (x, y, z))
    else:
        stem(-0.022, 0.100, 0.0030, 0.0098)
        if name == "spoon":
            s.sheet(lambda u, v: ((u - 0.5) * 2 * 0.0205 * math.sin(math.pi * (0.06 + 0.90 * v) ** 0.82) ** 0.62, 0.0085 - 0.0085 * math.sin(math.pi * v) * math.cos((u - 0.5) * 2.6), -0.020 - 0.062 * v), 8, 12, 'silver', 0.0014)
        else:
            s.sheet(lambda u, v: ((u - 0.5) * 2 * (0.0040 + 0.0082 * min(v * 1.5, 1) ** 0.7), 0.0060 - 0.0040 * math.sin(math.pi * v), -0.020 - 0.030 * v), 6, 6, 'silver', 0.0015)
            for k in range(4):
                x = -0.0104 + 0.00693 * k
                bend = 0.004 if k == 3 else 0.0
                s.tube([(x, 0.0055, -0.048), (x, 0.0045, -0.062), (x + bend * 0.3, 0.0062, -0.078), (x * 0.96 + bend, 0.0105, -0.092)], [0.0017, 0.0015, 0.0013, 0.0007], 'silver', 5)
    low = min(v.co.z for v in s.bm.verts)
    s.warp(lambda x, y, z: (x, y - low, z))
    return s.finish(M, 45, fix=False)


def build_frame(name, mat, w, h, face, prof, back='paper'):
    """A mitred moulding round an opening w by h. `prof`: (out from the opening, proud of the wall)."""
    s = Shape(name, [mat, back])
    rows = []
    for a, z in prof:
        rows.append([V(sx * (w / 2 + a), sy * (h / 2 + a), z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    fine = []
    for r in rows:
        ring = []
        for a, b in zip(r, r[1:] + r[:1]):
            ring += [a + (b - a) * (k / 8) for k in range(8)]
        fine.append([p + V(0.0009 * wob(p.x * 9, p.z * 9, i, 1.0), 0.0009 * wob(p.x * 9, p.z * 9, i + 5, 1.0), 0.0007 * wob(p.x * 9, p.z * 9, i + 9, 1.0)) for i, p in enumerate(ring)])
    s.loft(fine, mat, False, False)
    s.box((-w / 2 - face * 0.5, -h / 2 - face * 0.5, 0.0), (w / 2 + face * 0.5, h / 2 + face * 0.5, 0.0035), back)
    return s


GILT = [(-0.002, 0.009), (-0.002, 0.014), (0.004, 0.017), (0.007, 0.015), (0.012, 0.0155), (0.026, 0.026), (0.033, 0.033), (0.040, 0.0335), (0.044, 0.029), (0.049, 0.030), (0.053, 0.026), (0.054, 0.0)]
THIN = [(-0.0015, 0.0055), (-0.0015, 0.0095), (0.002, 0.0115), (0.0045, 0.0100), (0.010, 0.0125), (0.0135, 0.0125), (0.0165, 0.0100), (0.0170, 0.0)]


def build_oval():
    s = Shape("frame_oval", ['wy', 'gilt', 'paper'])
    def ring(a, z, n=44):
        return [V(math.cos(t) * (0.105 + a), math.sin(t) * (0.134 + a), z) for t in [k * math.tau / n for k in range(n)]]
    s.loft([ring(a, z) for a, z in ((-0.001, 0.007), (-0.001, 0.012), (0.003, 0.0145), (0.007, 0.0125))], 'gilt', False, False)
    s.loft([ring(a, z) for a, z in ((0.007, 0.0125), (0.012, 0.018), (0.022, 0.0245), (0.031, 0.021), (0.034, 0.013), (0.035, 0.0))], 'wy', False, False)
    s.loft([ring(0.02, 0.0), ring(0.02, 0.0035)], 'paper')
    s.tube([(0.0, 0.165, 0.004), (0.004, 0.172, 0.006), (0.0, 0.180, 0.006), (-0.004, 0.172, 0.006), (0.0, 0.165, 0.004)], 0.0012, 'gilt', 5)
    return s.finish(M, 40)


def stand(s, h, back):
    """The strut on the back of a photograph."""
    s.sheet(lambda u, v: ((u - 0.5) * (0.05 - 0.02 * v), h * 0.25 - h * 0.70 * v, -0.002 - 0.055 * v), 3, 4, back, 0.0025)


def build_photo(name, w, h, prof, mat):
    s = build_frame(name, mat, w, h, 0.016, prof, 'black')
    stand(s, h, 'black')
    return s.finish(M, 35)


def build_radio():
    """A valve set: a bent-ply box, cloth, a dial with the names of cities, one knob lost."""
    s = Shape("radio", ['wx', 'wy', 'grille', 'brass', 'black'])
    w, h, d = 0.38, 0.235, 0.17
    zf = d / 2
    ring = lambda o, z, r=0.032: kit.rounded(-w / 2 + o, 0.012 + o, w / 2 - o, 0.012 + h - o, r, z, 5)
    s.loft([ring(0.004, -zf), ring(0.0, -zf + 0.004), ring(0.0, 0.0), ring(0.0, zf - 0.006), ring(0.003, zf - 0.001), ring(0.007, zf), ring(0.013, zf - 0.001), ring(0.014, zf - 0.009, 0.022)], 'wx', True, False)
    s.loft([ring(0.014, zf - 0.009, 0.022), ring(0.03, zf - 0.0088, 0.012)], 'wx', False, True)
    def cloth_(u, v):
        x, y = (u - 0.5) * 0.335, 0.112 + 0.113 * v
        dent = 0.010 * math.exp(-((x + 0.07) / 0.035) ** 2 - ((y - 0.165) / 0.03) ** 2)
        return x, y, zf - 0.0062 + 0.002 * math.sin(math.pi * u) * math.sin(math.pi * v) - dent
    s.sheet(cloth_, 26, 10, 'grille', 0.0)
    for y in (0.143, 0.172, 0.200):      # fretwork bars
        s.tube([(-0.168, y, zf - 0.0035), (0, y + 0.0008, zf - 0.0025), (0.168, y, zf - 0.0035)], 0.0034, 'brass', 6, 1.0)
    s.box((-0.118, 0.034, zf - 0.010), (0.118, 0.1015, zf - 0.0035), 'brass', 0.002)       # the bezel; the dial itself is a print
    for x, gone in ((-0.148, False), (0.148, True)):
        prof = [(0.0165, 0.0), (0.0165, 0.004), (0.0145, 0.0055), (0.0135, 0.015), (0.012, 0.0175), (0.001, 0.018)] if not gone else [(0.0032, 0.0), (0.0032, 0.013), (0.001, 0.0135)]
        n = 20
        s.loft([[V(x + math.cos(t) * r * (1 + (0.035 * math.cos(t * 10) if 0.004 < z_ < 0.016 and not gone else 0)), 0.066 + math.sin(t) * r, zf - 0.006 + z_) for t in [k * math.tau / n for k in range(n)]] for r, z_ in prof], 'black' if not gone else 'brass', False, True)
    for x in (-0.14, 0.14):
        for z in (-0.055, 0.055):
            s.lathe([(0.012, 0.0), (0.0125, 0.013)], 'black', 10, (x, 0, z))
    s.tube([(-0.12, 0.05, -zf), (-0.16, 0.02, -zf - 0.02), (-0.21, 0.004, -zf - 0.012), (-0.26, 0.004, -zf + 0.03), (-0.25, 0.004, -zf + 0.08)], 0.0028, 'black', 6)
    return s.finish(M, 38)


def build_pendant():
    """Over the table: a brass hook and chain, an opal bowl with a scalloped edge, glass drops, a third of them gone."""
    s = Shape("pendant", ['brass', 'opal', 'bead', 'black'])
    s.lathe([(0.002, -0.05), (0.02, -0.05), (0.045, -0.03), (0.052, -0.006), (0.052, 0.0)], 'brass', 20)
    top = -0.90
    y = -0.05
    i = 0
    while y > top + 0.03:                # links, each a quarter turn from the last
        a = i * math.pi / 2
        pts = [(math.cos(a) * 0.0075 * math.sin(t) , y - 0.0145 - 0.0165 * math.cos(t), math.sin(a) * 0.0075 * math.sin(t)) for t in [k * math.tau / 8 for k in range(9)]]
        s.tube(pts, 0.00165, 'brass', 4, caps=False, up=(math.sin(a), 0.01, -math.cos(a)))
        y -= 0.0262
        i += 1
    s.tube([(0.006 * math.sin(k * 0.9), -0.05 + (top + 0.05) * k / 20, 0.006 * math.cos(k * 0.9)) for k in range(21)], 0.0023, 'black', 5)
    s.lathe([(0.004, top + 0.035), (0.012, top + 0.03), (0.018, top + 0.012), (0.014, top + 0.002), (0.034, top - 0.006), (0.060, top - 0.014), (0.066, top - 0.022), (0.062, top - 0.030), (0.050, top - 0.030)], 'brass', 24)
    n = 72
    rows = []
    prof = [(0.052, 0.0), (0.075, -0.010), (0.118, -0.030), (0.158, -0.062), (0.183, -0.100), (0.194, -0.138), (0.202, -0.158), (0.206, -0.166)]
    prof = prof + [(r - 0.0035, y_ - (0.0008 if k == 0 else 0)) for k, (r, y_) in enumerate(reversed(prof))]
    for r, y_ in prof:
        ring = []
        for k in range(n):
            t = math.tau * k / n
            rib = 0.017 * abs(math.sin(t * 6)) * min(max((r - 0.07) / 0.12, 0), 1)
            low = max(0.0, (-y_ - 0.135) / 0.031)
            ring.append(V(math.cos(t) * r * (1 + rib), top - 0.018 + y_ - 0.013 * low * abs(math.sin(t * 6)) ** 0.7, math.sin(t) * r * (1 + rib)))
        rows.append(ring)
    s.loft(rows, 'opal', False, False)
    for k in range(48):
        if (k * 5) % 13 in (1, 6, 7) or 20 < k < 25:
            continue
        t = math.tau * (k + 0.5) / 48
        r = 0.2035 * (1 + 0.017 * abs(math.sin(t * 6)))
        yb = top - 0.018 - 0.168 - 0.012 * abs(math.sin(t * 6)) ** 0.7
        at = (math.cos(t) * r, yb - 0.034, math.sin(t) * r)
        s.lathe([(0.0008, 0.034), (0.0009, 0.026), (0.0026, 0.022), (0.0009, 0.018), (0.0012, 0.015), (0.0042, 0.006), (0.0030, 0.001), (0.0004, 0.0)], 'bead', 6, at)
    s.lathe([(0.019, top - 0.03), (0.021, top - 0.065), (0.016, top - 0.075)], 'black', 14)
    s.lathe([(0.013, top - 0.070), (0.017, top - 0.088), (0.029, top - 0.115), (0.031, top - 0.132), (0.024, top - 0.150), (0.004, top - 0.160)], 'bead', 18)
    return s.finish(M, 40)


def build_coffee():
    s = Shape("coffee", ['coffee', 'lid'])
    ding = lambda a, y: -0.05 * math.exp(-((a - 4.4) / 0.35) ** 2 - ((y - 0.075) / 0.022) ** 2)
    lathe(s, [(0.002, 0.002), (0.048, 0.002), (0.0495, 0.0), (0.0515, 0.001), (0.0512, 0.004)], 'lid', 36)
    lathe(s, [(0.0505, 0.004), (0.0505, 0.03), (0.0505, 0.055), (0.0505, 0.075), (0.0505, 0.095), (0.0505, 0.126)], 'coffee', 36, ding)
    lathe(s, [(0.0512, 0.112), (0.0535, 0.112), (0.0538, 0.130), (0.0525, 0.133), (0.0480, 0.1335), (0.0465, 0.1315), (0.020, 0.1315), (0.002, 0.131)], 'lid', 36)
    return s.finish(M, 40)


def build_good_knife():
    s = Shape("good_knife", ['blade', 'grip', 'brass'])
    def side(u, v):
        z = -0.010 - 0.195 * v
        belly = 0.040 * (1 - max(v - 0.42, 0) ** 2.1 * 2.6)
        spine = 0.0 - 0.006 * max(v - 0.55, 0) ** 2 * 5
        x = spine + (belly - spine) * u
        return x, 0.0082 - 0.0011 * u, z
    s.sheet(side, 6, 22, 'blade', 0.0017)
    s.box((-0.002, 0.003, -0.013), (0.030, 0.0135, 0.004), 'blade', 0.002)
    rows = []
    for i in range(13):
        v = i / 12
        w = 0.0125 + 0.0025 * math.cos(v * 9) + 0.004 * max(v - 0.75, 0) * 3
        t = 0.0082 + 0.0016 * math.sin(v * 3.1)
        rows.append([V(0.012 + 0.006 * v * v + math.cos(a) * w, 0.0085 + math.sin(a) * t, 0.004 + 0.118 * v) for a in [k * math.tau / 14 for k in range(14)]])
    s.loft(rows, 'grip')
    for v in (0.018, 0.058, 0.098):
        for up in (1, -1):
            s.loft([[V(0.0135 + math.cos(a) * r, 0.0085 + up * h, v + math.sin(a) * r) for a in [k * math.tau / 9 for k in range(9)]] for h, r in ((0.006, 0.0036), (0.0102, 0.0036), (0.0106, 0.001))], 'brass', False)
    return s.finish(M, 40)


def build_candles():
    s = Shape("candles", ['wax', 'string', 'black'])
    r = 0.0105
    for i, (x, y, tilt) in enumerate(((-0.022, r, 0.02), (0.0, r, -0.03), (0.0225, r, 0.05), (-0.011, r * 2.72, -0.05), (0.0115, r * 2.72, 0.02))):
        ln = 0.205 - 0.012 * (i == 2) - 0.03 * (i == 4)
        s.tube([(x + tilt * z, y, z) for z in (-ln / 2, -ln / 2 + 0.004, 0, ln / 2 - 0.008, ln / 2 - 0.001, ln / 2 + 0.002)], [r * 0.95, r, r, r * 0.93, r * 0.6, r * 0.15], 'wax', 14)
        s.tube([(x + tilt * ln / 2, y, ln / 2), (x + tilt * ln / 2 + 0.002, y + 0.003, ln / 2 + 0.008), (x + tilt * ln / 2 + 0.005, y + 0.003, ln / 2 + 0.013)], 0.0011, 'string', 5)
    for z in (-0.035, -0.031, -0.0275):
        hull = [(-0.034, 0.010), (-0.031, 0.022), (-0.012, 0.0405), (0.012, 0.0405), (0.032, 0.022), (0.0345, 0.010), (0.024, -0.0005), (-0.024, -0.0005), (-0.034, 0.010)]
        s.tube([(x, max(y, 0.001), z + 0.002 * math.sin(x * 90)) for x, y in hull], 0.0013, 'string', 5, caps=False)
    s.tube([(0.0, 0.0415, -0.031), (0.013, 0.050, -0.026), (0.020, 0.043, -0.012), (0.004, 0.0425, -0.030), (-0.016, 0.050, -0.022), (-0.020, 0.0425, -0.006)], 0.0013, 'string', 5)
    return s.finish(M, 45)


def build_pot():
    s = Shape("pot", ['clay', 'soil'])
    lathe(s, [(0.002, 0.002), (0.040, 0.002), (0.043, 0.0), (0.045, 0.002), (0.058, 0.085), (0.0585, 0.088), (0.0655, 0.089), (0.068, 0.092), (0.069, 0.112), (0.067, 0.115), (0.061, 0.115), (0.058, 0.111), (0.055, 0.098)], 'clay', 30, lambda a, y: -0.16 * math.exp(-((a - 1.3) / 0.22) ** 2) * max(0, (y - 0.098) / 0.016))
    lathe(s, [(0.056, 0.098), (0.040, 0.103), (0.018, 0.1075), (0.002, 0.107)], 'soil', 22, lambda a, y: 0.03 * math.sin(a * 5))
    return s.finish(M, 45)


def build_books():
    s = Shape("books", ['books'])
    hs = (0.196, 0.178, 0.203, 0.185, 0.165, 0.198, 0.172)
    for k, h in enumerate(hs):
        x = -0.128 + 0.032 * k
        lean = 0.0 if k < 6 else 0.20
        d = 0.066 - 0.007 * ((k * 3) % 4)
        spin = ((x + 0.03, 0, 0), (0, 0, 1), -lean) if lean else None
        s.box((x + 0.001, 0, -d), (x + 0.0315, h, d - 0.004 + 0.004 * ((k * 5) % 3)), 'books', 0.0028, spin)
    return s.finish(M, 40)


def build_letters():
    s = Shape("letters", ['paper', 'ribbon'])
    for k in range(5):
        a, y = 0.05 * wob(k, 0, 0, 2.3), 0.0042 * k
        def env(u, v, a=a, y=y, k=k):
            x, z = (u - 0.5) * 0.148, (v - 0.5) * 0.098
            return x * math.cos(a) - z * math.sin(a), y + 0.0045 + 0.0016 * wob(u * 3, v * 3, k, 1.0) + 0.002 * abs(u - 0.5) ** 2 * k, x * math.sin(a) + z * math.cos(a)
        s.sheet(lambda u, v, f=env: f(u, 1 - v), 6, 4, 'paper', 0.0034)
    for ax in (0, 1):
        ring = [(-0.076, 0.012), (-0.055, 0.0262), (0.055, 0.0262), (0.076, 0.012), (0.06, 0.0004), (-0.06, 0.0004), (-0.076, 0.012)] if ax == 0 else [(-0.052, 0.012), (-0.040, 0.0265), (0.040, 0.0265), (0.052, 0.012), (0.04, 0.0004), (-0.04, 0.0004), (-0.052, 0.012)]
        s.tube([((p, y, 0.004) if ax == 0 else (0.006, y, p)) for p, y in ring], 0.0036, 'ribbon', 6, 0.28, caps=False)
    s.tube([(0.004, 0.027, 0.004), (0.020, 0.036, 0.016), (0.034, 0.030, 0.012), (0.018, 0.028, 0.002), (-0.012, 0.036, -0.010), (-0.026, 0.029, -0.004), (-0.004, 0.028, 0.004)], 0.0034, 'ribbon', 6, 0.35)
    return s.finish(M, 45, fix=False)


pieces = [build_plate("plate", 'china'), build_plate("supper", 'supper'), build_plate("bowl", 'supper', 0.105, 0.012), build_cup(), build_tumbler(), build_jug(), cutlery("fork"), cutlery("knife"), cutlery("spoon"),
          build_frame("frame_gilt", 'gilt', 0.62, 0.465, 0.05, GILT).finish(M, 35), build_oval(), build_photo("photo_big", 0.15, 0.1125, THIN, 'wx'), build_photo("photo_mid", 0.105, 0.105, THIN, 'gilt'), build_photo("photo_small", 0.080, 0.096, THIN, 'wy'),
          build_radio(), build_pendant(), build_coffee(), build_good_knife(), build_candles(), build_pot(), build_books(), build_letters()]
W = {"plate": 1.5, "supper": 1.8, "bowl": 1.5, "cup": 1.6, "tumbler": 0.3, "jug": 1.5, "fork": 2.0, "knife": 2.0, "spoon": 2.0, "frame_gilt": 1.15, "frame_oval": 1.3, "photo_big": 1.7, "photo_mid": 1.7, "photo_small": 1.7, "radio": 1.5,
     "pendant": 1.1, "coffee": 2.4, "good_knife": 2.0, "candles": 1.7, "pot": 1.4, "books": 1.2, "letters": 1.8}
kit.unwrap(pieces, W, 0.0018, 60)
kit.bake(pieces, os.path.join(OUT, "things"), 512 if "--draft" in ARGS else 1024, 14, arm=1024)
kit.export(pieces, os.path.join(OUT, "things.glb"))
if LOOK:
    kit.baked_look(pieces, os.path.join(OUT, "things"))
    spots = {"plate": (-0.45, 0, 0.0), "supper": (-0.15, 0, 0.05), "bowl": (-0.45, 0.027, 0.0), "cup": (-0.30, 0, -0.12), "tumbler": (-0.02, 0, -0.10), "jug": (-0.16, 0, -0.22), "fork": (-0.31, 0, 0.06), "knife": (0.02, 0, 0.06), "spoon": (0.055, 0, 0.06),
             "radio": (0.55, 0, -0.30), "coffee": (0.20, 0, -0.10), "good_knife": (0.20, 0, 0.14), "candles": (0.36, 0, 0.06), "pot": (0.86, 0, -0.2), "books": (1.12, 0, -0.25), "letters": (0.56, 0, 0.06), "pendant": (0.45, 1.75, -0.9),
             "frame_gilt": (-0.35, 0.62, -0.9), "frame_oval": (1.0, 0.62, -0.9), "photo_big": (0.78, 0.07, 0.10), "photo_mid": (0.98, 0.07, 0.08), "photo_small": (1.13, 0.065, 0.12)}
    for o in pieces:
        o.location = V(*spots[o.name])
        if o.name.startswith("photo"):
            o.rotation_euler = (-0.25, 0, 0)
    kit.floor()
    kit.look(os.path.join(LOOK, "things_a.jpg"), (-0.15, 0.50, 0.62), (-0.17, 0.04, -0.03), 34, (800, 640), 28)
    kit.look(os.path.join(LOOK, "things_b.jpg"), (0.55, 0.48, 0.78), (0.52, 0.06, -0.05), 32, (800, 640), 28)
    kit.look(os.path.join(LOOK, "things_c.jpg"), (0.35, 0.95, 0.75), (0.32, 0.66, -0.9), 30, (800, 640), 28)
