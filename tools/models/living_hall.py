"""What is by the family's front door (owner_17_hall_untouched.jpg): the hooks, the mat for the shoes,
the little chest with a bowl of keys and a pair of sunglasses on it, the lamp, the switch.

  blender -b --factory-startup -P tools/models/living_hall.py -- [--look DIR] [--draft]

Writes assets/models/own/living/hall.glb and its maps. Origins: the middle of the base, front to +z;
what hangs on a wall: the middle of its back; the lamp: where it is screwed to the ceiling.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import home_kit as kit                                             # noqa: E402
from home_kit import Shape, V, wob                                 # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
LOOK = ARGS[ARGS.index("--look") + 1] if "--look" in ARGS else ""
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets", "models", "own", "living")
kit.reset()
MID = (0.074, 0.036, 0.019)


def coir(g):
    """A mat of brown string in a black rubber edge, trodden flat down its middle, grit in every row."""
    n = g.noise(420, 4, 0.7)
    row = g.wide(g.sin(g.z * 620.0) * 0.5 + 0.5)
    lie = g.step(g.abs(g.z) + g.noise(9, 4) * 0.10, 0.20, 0.10)
    col = g.shade(g.mix(g.wide(g.noise(6, 5, 0.6)), (0.066, 0.050, 0.034), (0.115, 0.090, 0.062)), 0.45 + n * 0.6 + row * 0.35)
    col = g.mix(lie * 0.4, col, (0.055, 0.045, 0.034))
    edge = g.max(g.step(g.abs(g.x), 0.548, 0.552), g.step(g.abs(g.z), 0.208, 0.212))
    col = g.mix(edge, col, g.shade((0.026, 0.024, 0.022), 0.8 + n * 0.5))
    mud = g.step(g.noise(14, 6, 0.65, offset=5), 0.55, 0.66)
    col = g.mix(mud * 0.6, col, (0.125, 0.105, 0.078))
    return kit.settle(g, col, 0.97, 0.22, (1.0 - edge) * (n * 0.0016 + row * 0.0010))


def glaze(g):
    """A cream bowl: the glaze crazed brown, rust run down from the keys in it."""
    n = g.wide(g.noise(13, 5, 0.6))
    col = g.mix(n, (0.235, 0.212, 0.160), (0.300, 0.278, 0.220))
    craze = g.step(g.cells(85, 'DISTANCE_TO_EDGE', 2, 0.01), 0.06, 0.0)
    col = g.shade(col, 1.0 - craze * 0.35)
    rust = g.step(g.noise(24, 6, 0.65, (1, 0.22, 1), 4) + g.step(g.y, 0.03, 0.09) * 0.10, 0.55, 0.70)
    col = g.mix(rust * 0.8, col, (0.125, 0.058, 0.026))
    chip = g.step(g.edge(0.004) + g.noise(60, 4, offset=8) * 0.6, 0.80, 0.88)
    col = g.mix(chip, col, (0.18, 0.12, 0.08))
    return kit.settle(g, g.shade(col, 1.0 - g.crease(0.02) * 0.5), 0.30 + n * 0.2 + rust * 0.4, 0.8)


def opal(g):
    """Milk glass with a drift of dust and flies in the bottom, seen from below."""
    n = g.wide(g.noise(10, 5, 0.6))
    low = g.step(g.y, -0.075, -0.105)
    col = g.mix(n, (0.30, 0.285, 0.235), (0.235, 0.21, 0.16))
    col = g.mix(low * (0.5 + 0.5 * g.noise(60, 5)), col, (0.085, 0.066, 0.044))
    return {'color': g.shade(col, 1.0 - g.crease(0.02) * 0.4), 'rough': 0.35 + n * 0.3}


def lens(g):
    smear = g.wide(g.noise(40, 5, 0.6))
    return {'color': g.mix(smear * 0.5, (0.030, 0.018, 0.010), (0.12, 0.10, 0.078)), 'rough': 0.12 + smear * 0.5}


def ivory(g):
    n = g.wide(g.noise(22, 5, 0.6))
    thumb = g.step(g.math('SQRT', g.x * g.x + g.y * g.y), 0.060, 0.025)
    col = g.mix(n * 0.6 + thumb * 0.4, (0.27, 0.245, 0.185), (0.145, 0.112, 0.070))
    return kit.settle(g, g.shade(col, 1.0 - g.crease(0.006) * 0.7), 0.5, 0.6)


M = {k: kit.material(k, r, ao) for k, r, ao in (
    ('mx', kit.varnished(MID, 'x', 3.0, 0.50, 0.85), 0.12), ('my', kit.varnished(MID, 'y', 9.0, 0.7, 1.1, tide=0.04), 0.12), ('mz', kit.varnished(MID, 'z', 14.0, 0.8), 0.12),
    ('px', kit.varnished((0.060, 0.029, 0.016), 'y', 19.0, 0.45, 0.6), 0.08), ('deal', kit.varnished((0.13, 0.085, 0.05), 'x', 31.0, 0.6, 0.4), 0.15),
    ('coir', coir, 0.05), ('glaze', glaze, 0.04), ('opal', opal, 0.06), ('lens', lens, 0.0), ('ivory', ivory, 0.01),
    ('brass', kit.tin((0.36, 0.25, 0.10), 0.4, 0.5, 3.0), 0.01), ('steel', kit.tin((0.30, 0.29, 0.27), 0.6, 0.4, 7.0, 0.4), 0.01), ('iron', kit.tin((0.12, 0.112, 0.10), 0.9, 0.5, 6.0, 0.6), 0.02),
    ('tag', kit.cloth((0.14, 0.035, 0.026), None, 3.0, 0.5, 0.2, 200), 0.01), ('wire', kit.tin((0.30, 0.21, 0.09), 0.25, 0.4, 11.0, 0.35), 0.0))}


def hook(s, x, y, z, bend=0.0):
    """Two arms out of one back plate: a long one for hats, a short one for coats; a ball on each."""
    s.box((x - 0.013, y - 0.045, z), (x + 0.013, y + 0.045, z + 0.0045), 'iron', 0.0018)
    big = [(0, 0.020, 0.004), (0, 0.006, 0.022), (0, 0.010, 0.048), (0, 0.040, 0.072), (0, 0.082, 0.080), (0, 0.108, 0.094)]
    low = [(0, -0.014, 0.004), (0, -0.034, 0.020), (0, -0.040, 0.040), (0, -0.026, 0.054), (0, -0.006, 0.058)]
    for way, r in ((big, 0.0046), (low, 0.0042)):
        pts, radii = kit.eased([(x + px + bend * i * 0.003, y + py, z + pz) for i, (px, py, pz) in enumerate(way)], [r * q for q in [1.3] + [1.0] * (len(way) - 2) + [0.85]], 3)
        s.tube(pts, radii, 'iron', 8)
        tip = pts[-1]
        s.lathe([(0.0014, -0.0082), (0.0062, -0.005), (0.0080, 0.0), (0.0062, 0.005), (0.0014, 0.0082)], 'iron', 10, tip)
    for q in (-0.033, 0.033):
        s.lathe([(0.004, 0.0), (0.0036, 0.001), (0.0004, 0.0016)], 'iron', 8, (x, y + q, z + 0.0045))


def build_hooks():
    s = Shape("hooks", ['mx', 'iron'])
    n = 14
    prof = [(-0.052, 0.0), (-0.052, 0.012), (-0.046, 0.019), (0.046, 0.019), (0.052, 0.012), (0.052, 0.0)]
    s.loft([[V(-0.27 + 0.54 * i / n, y + 0.0010 * wob(i, y * 20, 0, 1.0), z) for y, z in prof] for i in range(n + 1)], 'mx')
    for x, bend in ((-0.18, 0.0), (0.0, 0.5), (0.18, -1.2)):
        hook(s, x, 0.0, 0.019, bend)
    return s.finish(M, 40)


def build_mat():
    """Rubber backed; one corner has curled and stayed so, the near edge is frayed."""
    s = Shape("mat", ['coir'])
    r = random.Random(3)
    def fn(u, v):
        x, z = (u - 0.5) * 1.14, (0.5 - v) * 0.46
        curl = max((x - 0.40) / 0.17, 0) * max((z - 0.08) / 0.15, 0)
        lift = 0.030 * curl ** 1.6
        wave = 0.0035 * max(wob(x * 3, z * 4, 1, 1.0), 0)
        return x - 0.012 * curl, 0.0075 + lift + wave, z - 0.010 * curl
    s.sheet(fn, 34, 14, 'coir', 0.0068)
    return s.finish(M, 50)


def build_chest():
    s = Shape("chest", ['mx', 'my', 'mz', 'px', 'deal', 'brass'])
    w, h, d = 0.28, 0.80, 0.20
    rows = []
    for o, y in ((-0.010, h - 0.028), (0.002, h - 0.022), (0.006, h - 0.014), (0.004, h - 0.004), (-0.002, h)):
        rows.append([V(p.x * (1 + (0.014 + o) / w), y + 0.0014 * wob(p.x * 6, 0, p.z * 6, 1.0), p.z * (1 + (0.014 + o) / d)) for p in kit.rounded(-w, -d, w, d, 0.010, 0, 3)])
    s.loft(rows, 'mx')
    for sx in (-1, 1):
        s.box((sx * w - 0.018 * (sx > 0), 0.0, -d), (sx * w + 0.018 * (sx < 0), h - 0.027, d - 0.002), 'my', 0.0016)
    s.box((-w + 0.018, 0.07, -d), (w - 0.018, h - 0.027, -d + 0.005), 'deal', 0.0)
    s.box((-w + 0.018, 0.07, -d + 0.005), (w - 0.018, 0.086, d - 0.008), 'mx', 0.001)
    s.box((-w + 0.018, 0.625, -d + 0.005), (w - 0.018, 0.640, d - 0.004), 'mx', 0.001)
    s.box((-w + 0.018, h - 0.045, d - 0.022), (w - 0.018, h - 0.027, d - 0.002), 'mx', 0.001)
    # The door below, a panel in a frame; it was never quite shut.
    turn = ((-w + 0.020, 0, d - 0.002), (0, 1, 0), -0.07)
    x0, x1, y0, y1, z0, z1 = -w + 0.021, w - 0.021, 0.090, 0.621, d - 0.020, d - 0.002
    for lo, hi, m in (((x0, y0, z0), (x0 + 0.055, y1, z1), 'my'), ((x1 - 0.055, y0, z0), (x1, y1, z1), 'my'), ((x0 + 0.055, y1 - 0.055, z0), (x1 - 0.055, y1, z1), 'mx'), ((x0 + 0.055, y0, z0), (x1 - 0.055, y0 + 0.070, z1), 'mx'),
                     ((x0 + 0.050, y0 + 0.065, z0 + 0.004), (x1 - 0.050, y1 - 0.050, z0 + 0.010), 'px'), ((x0 + 0.075, y0 + 0.090, z0 + 0.008), (x1 - 0.075, y1 - 0.075, z0 + 0.0145), 'px')):
        s.box(lo, hi, m, 0.0018, turn)
    s.box((-w + 0.030, 0.0, d - 0.040), (w - 0.030, 0.070, d - 0.026), 'mx', 0.002)
    return s.finish(M, 40)


def build_drawer():
    """Origin: the bottom of its face, in the middle; it runs back along -z."""
    s = Shape("chest_drawer", ['mx', 'px', 'deal', 'brass'])
    w, h, d = 0.258, 0.108, 0.345
    s.box((-w, 0.0, -0.018), (w, h, 0.0), 'mx', 0.0022)
    s.box((-w + 0.018, 0.018, -0.001), (w - 0.018, h - 0.018, 0.003), 'px', 0.0022)
    s.box((-w + 0.006, 0.004, -d), (w - 0.006, 0.010, -0.016), 'deal', 0.0)
    for sx in (-1, 1):
        s.box((sx * (w - 0.012) - 0.006, 0.004, -d), (sx * (w - 0.012) + 0.006, h - 0.016, -0.016), 'deal', 0.0)
    s.box((-w + 0.006, 0.004, -d), (w - 0.006, h - 0.022, -d + 0.010), 'deal', 0.0)
    s.lathe([(0.011, 0.0), (0.011, 0.002), (0.005, 0.005), (0.005, 0.012), (0.012, 0.018), (0.013, 0.024), (0.009, 0.029), (0.0004, 0.031)], 'brass', 14, (0, 0, 0))
    knob = [v for v in s.bm.verts if v.co.length < 0.034 and abs(v.co.x) < 0.0135]
    # the lathe stands on y: lay it over so that it points out of the face
    for v in list(s.bm.verts)[-8 * 14:]:
        gx, gy, gz = v.co.x, v.co.z, -v.co.y
        v.co = V(gx, h * 0.5 + gz, 0.003 + gy)
    return s.finish(M, 40)


def key(s, at, turn, tip, ln, metal, r=0.0095):
    """A flat key: bow, shank, bit. `turn` round y, `tip` its slope."""
    c, q = math.cos(turn), math.sin(turn)
    def put(a, up, side):
        x, y = a * math.cos(tip), a * math.sin(tip) + up
        return at[0] + x * c - side * q, at[1] + y, at[2] + x * q + side * c
    ring = [put(math.cos(a) * r - r, 0.0, math.sin(a) * r) for a in [k * math.tau / 12 for k in range(13)]]
    s.tube(ring, 0.0019, metal, 6, 0.75, caps=False)
    s.tube([put(t * ln, 0.0, 0.0) for t in (0.0, 0.5, 1.0)], 0.0021, metal, 6, 0.6)
    for t, w in ((0.72, 0.0065), (0.84, 0.0048), (0.95, 0.0070)):
        s.tube([put(t * ln, 0.0, 0.0), put(t * ln, 0.0, w)], 0.0017, metal, 5, 0.6)


def bunch(s, at, seed, n, rim=0.0125, spread=(0.0, 6.28), slope=0.0):
    r = random.Random(seed)
    s.tube([(at[0] + math.cos(a) * rim, at[1] + 0.002 + slope * 0.01 * math.sin(a), at[2] + math.sin(a) * rim) for a in [k * math.tau / 14 for k in range(15)]], 0.0011, 'steel', 6, caps=False)
    for k in range(n):
        a = spread[0] + (spread[1] - spread[0]) * (k + 0.5) / n + r.uniform(-0.15, 0.15)
        out = (at[0] + math.cos(a) * (rim + 0.016), at[1] + 0.0025 + 0.0026 * (k % 3), at[2] + math.sin(a) * (rim + 0.016))
        key(s, out, a, slope + r.uniform(-0.05, 0.10), r.uniform(0.030, 0.044), r.choice(['brass', 'steel', 'iron']))


def build_bowl():
    s = Shape("bowl", ['glaze', 'brass', 'steel', 'iron', 'tag'])
    s.lathe([(0.002, 0.004), (0.040, 0.004), (0.043, 0.0), (0.047, 0.0), (0.048, 0.008), (0.075, 0.022), (0.103, 0.050), (0.116, 0.080), (0.119, 0.084), (0.1175, 0.0875), (0.113, 0.086), (0.099, 0.054), (0.071, 0.028), (0.040, 0.016), (0.002, 0.015)], 'glaze', 40)
    bunch(s, (-0.012, 0.030, 0.006), 4, 5, slope=0.18)
    bunch(s, (0.028, 0.040, -0.018), 9, 4, slope=0.10, spread=(2.2, 6.0))
    bunch(s, (0.004, 0.049, 0.030), 15, 3, slope=-0.05, spread=(0.2, 2.6))
    s.box((-0.060, 0.050, -0.012), (-0.022, 0.0535, 0.008), 'tag', 0.001, ((-0.04, 0.05, 0), (0, 1, 0.2), 0.5))
    return s.finish(M, 45)


def build_keyring():
    s = Shape("keyring", ['brass', 'steel', 'iron', 'tag'])
    bunch(s, (0, 0.0006, 0), 21, 4, spread=(-0.7, 2.0))
    s.box((-0.062, 0.0006, -0.011), (-0.020, 0.0042, 0.011), 'tag', 0.0012, ((-0.03, 0, 0), (0, 1, 0), 0.25))
    return s.finish(M, 45)


def build_sunglasses():
    """Folded, lying on their lenses' lower edge, as anybody puts them down."""
    s = Shape("sunglasses", ['wire', 'lens', 'iron'])
    def rim(side, k=1.0):
        out = []
        for i in range(24):
            a = math.tau * i / 24
            x, y = math.cos(a) * 0.0285, math.sin(a) * 0.0235
            x += 0.004 * (y < 0) * (-y / 0.0235)
            y -= 0.006 * max(math.cos(a), 0) ** 2 * (y > 0)
            out.append((side * (0.0345 + x * k), 0.0245 + y * k, 0.0035 * math.cos(x * 30)))
        return out
    for side in (-1, 1):
        ring = rim(side)
        s.tube(ring + ring[:1], 0.0012, 'wire', 6, caps=False)
        face = [V(*p) for p in rim(side, 0.98)]
        s.loft([face, [V(p.x * 0.999, p.y - 0.0014, p.z) for p in face]], 'lens')
        s.tube([(side * 0.064, 0.034, 0.002), (side * 0.0695, 0.036, -0.002), (side * 0.0700, 0.036, -0.007)], 0.0014, 'wire', 6)
        z = -0.0075 - 0.0042 * (side > 0)
        s.tube([(side * 0.0700, 0.036, -0.007), (side * 0.045, 0.0350, z - 0.004), (-side * 0.020, 0.0325, z - 0.006), (-side * 0.050, 0.026, z - 0.004), (-side * 0.064, 0.010, z - 0.002)], [0.0012, 0.0012, 0.0012, 0.0021, 0.0024], 'iron' if side > 0 else 'wire', 6)
        s.tube([(side * 0.0085, 0.022, 0.002), (side * 0.010, 0.014, -0.006)], 0.0022, 'wire', 6)
    s.tube([(-0.0075, 0.028, 0.002), (0.0, 0.0305, 0.004), (0.0075, 0.028, 0.002)], 0.0012, 'wire', 6)
    s.tube([(-0.0135, 0.040, 0.001), (0.0, 0.0425, 0.003), (0.0135, 0.040, 0.001)], 0.0012, 'wire', 6)
    # lean back on the folded arms
    a = math.radians(64)
    s.warp(lambda x, y, z: (x, max(y * math.cos(a) - z * math.sin(a) * 1.0 + 0.0012, 0.001) if False else y * math.cos(a) + (-z) * math.sin(a) + 0.0035, -y * math.sin(a) + z * math.cos(a)))
    return s.finish(M, 50)


def build_lamp():
    """A shallow bowl of milk glass on three clips. The flies of ten summers are in it."""
    s = Shape("lamp", ['opal', 'brass', 'ivory'])
    s.lathe([(0.0004, 0.0), (0.055, 0.0), (0.060, -0.004), (0.058, -0.016), (0.020, -0.022), (0.012, -0.030), (0.012, -0.050), (0.0004, -0.050)], 'brass', 20)
    s.lathe([(0.185, -0.046), (0.188, -0.050), (0.186, -0.056), (0.165, -0.082), (0.125, -0.104), (0.070, -0.117), (0.0004, -0.121), (0.0005, -0.117), (0.069, -0.113), (0.123, -0.100), (0.162, -0.078), (0.181, -0.053)], 'opal', 40)
    for k in range(3):
        a = k * math.tau / 3 + 0.4
        s.tube([(math.cos(a) * q, y, math.sin(a) * q) for q, y in ((0.050, -0.012), (0.120, -0.024), (0.178, -0.040), (0.1905, -0.050), (0.183, -0.062))], 0.0028, 'brass', 6)
    s.lathe([(0.012, -0.050), (0.016, -0.058), (0.030, -0.084), (0.022, -0.105), (0.0004, -0.110)], 'ivory', 14)
    return s.finish(M, 45)


def build_switch():
    s = Shape("switch", ['ivory', 'iron'])
    s.loft([kit.rounded(-0.038 + o, -0.058 + o, 0.038 - o, 0.058 - o, 0.006, z, 3) for o, z in ((0.0, 0.0), (0.0, 0.005), (0.003, 0.008))], 'ivory')
    s.box((-0.006, -0.014, 0.0075), (0.006, 0.014, 0.0095), 'iron', 0.0005)
    s.box((-0.0045, -0.002, 0.008), (0.0045, 0.011, 0.018), 'ivory', 0.0012, ((0, 0, 0.008), (1, 0, 0), -0.35))
    for y in (-0.041, 0.041):
        s.lathe([(0.004, 0.0), (0.0004, 0.001)], 'iron', 8, (0, y, 0.0082))
    return s.finish(M, 40)


pieces = [build_hooks(), build_mat(), build_chest(), build_drawer(), build_bowl(), build_keyring(), build_sunglasses(), build_lamp(), build_switch()]
kit.unwrap(pieces, {"mat": 0.9, "chest": 0.85, "chest_drawer": 0.85, "bowl": 1.7, "keyring": 2.6, "sunglasses": 3.0, "hooks": 1.4, "switch": 1.8}, 0.0025, 55)
kit.bake(pieces, os.path.join(OUT, "hall"), 512 if "--draft" in ARGS else 1024, 12, arm=1024)
kit.export(pieces, os.path.join(OUT, "hall.glb"))
if LOOK:
    kit.baked_look(pieces, os.path.join(OUT, "hall"))
    spots = {"hooks": (-0.75, 1.0, -0.3), "mat": (-0.75, 0, 0.25), "chest": (0.35, 0, 0), "chest_drawer": (0.35, 0.643, 0.262), "bowl": (0.25, 0.80, -0.05), "keyring": (0.48, 0.80, 0.05), "sunglasses": (0.36, 0.80, 0.12), "lamp": (1.05, 1.1, 0), "switch": (-0.25, 1.0, -0.3)}
    for o in pieces:
        o.location = V(*spots[o.name])
    kit.floor()
    kit.look(os.path.join(LOOK, "hall_a.jpg"), (0.2, 1.45, 2.4), (0.05, 0.55, 0), 28, (1000, 640), 24)
    kit.look(os.path.join(LOOK, "hall_b.jpg"), (0.45, 1.20, 0.62), (0.34, 0.82, 0.02), 38, (900, 640), 32)
