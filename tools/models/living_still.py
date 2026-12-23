"""What stood in the living room the afternoon nobody came back (owner_18_living_room_untouched.jpg):
bookcases, the low table with a book left open, the remote, slippers, the television, a side table with a
plant that died in its pot, washing on the horse.

  blender -b --factory-startup -P tools/models/living_still.py -- [--look DIR] [--draft]

Writes assets/models/own/living/still.glb and its maps. Origins: the middle of the base, front to +z.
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
DARK, MID = (0.040, 0.021, 0.012), (0.078, 0.043, 0.024)


def plastic(tone, seed=0.0, dust=0.8, shine=0.45):
    """Moulded plastic: greasy where fingers were, grey where they were not."""
    def recipe(g):
        n = g.wide(g.noise(18, 5, 0.6, offset=seed))
        col = g.shade(tone, 0.7 + n * 0.5)
        col = g.mix(g.step(g.edge(0.003), 0.4, 0.8) * 0.4, col, tuple(t * 2.2 + 0.02 for t in tone))
        return kit.settle(g, g.shade(col, 1.0 - g.crease(0.006) * 0.6), shine + n * 0.2, dust, g.noise(600, 2) * 0.0001, seed)
    return recipe


def screen(g):
    """A dead tube: black glass with fifty years of dust drawn to it, and streaks where it sweated."""
    run = g.noise(16, 5, 0.6, (1, 0.12, 1), 3)
    film = g.step(run * 0.6 + g.noise(5, 5, 0.6) * 0.4, 0.34, 0.66)
    return {'color': g.mix(film * 0.55, (0.010, 0.011, 0.012), (0.115, 0.108, 0.092)), 'rough': g.lerp(film, 0.12, 0.75)}


def pages(g):
    """Two columns of nothing left to read, foxed brown towards the edges."""
    n = g.wide(g.noise(14, 5, 0.6))
    col = g.shade(g.mix(n, (0.33, 0.27, 0.175), (0.235, 0.18, 0.105)), 0.85 + g.noise(300, 3) * 0.25)
    line = g.step(g.sin(g.z * 900.0), 0.1, 0.5) * g.step(g.noise(260, 2, 0.5, (1, 0.02, 0.35)), 0.40, 0.50)
    inside = g.step(g.abs(g.abs(g.x) - 0.076), 0.056, 0.053) * g.step(g.abs(g.z), 0.088, 0.084) * g.step(g.up, 0.45, 0.7)
    col = g.mix(line * inside * 0.55, col, (0.045, 0.036, 0.028))
    col = kit.stained(g, col, 0.7, 16, 2)
    return kit.settle(g, g.shade(col, 1.0 - g.crease(0.012) * 0.55), 0.95, 0.35)


def book(tone, seed):
    """Cloth over board, the spine bleached, its corners gone; bands where the title was."""
    def recipe(g):
        n = g.noise(500, 3, 0.6, offset=seed)
        wide_ = g.wide(g.noise(26, 5, 0.6, offset=seed + 2))
        col = g.shade(g.mix(wide_ * 0.6, tone, tuple(0.55 * t + 0.045 for t in tone)), 0.75 + n * 0.5)
        band = g.step(g.abs(g.sin(g.y * 58.0 + seed)), 0.985, 0.995) * g.step(g.noise(90, 3, offset=seed), 0.36, 0.5)
        col = g.mix(band * 0.55, col, (0.23, 0.165, 0.07))
        bare = g.step(g.edge(0.004) + g.noise(80, 4, offset=seed) * 0.5, 0.62, 0.8)
        return kit.settle(g, g.mix(bare * 0.7, col, (0.25, 0.19, 0.115)), 0.9, 0.75, n * 0.0002, seed)
    return recipe


def leaves(g):
    """Paper made of a plant: straw where it is thin, brown along the edges, black at the tips."""
    n = g.wide(g.noise(30, 5, 0.65))
    vein = g.noise(240, 3, 0.6, (1, 0.12, 1))
    col = g.mix(n, (0.115, 0.062, 0.027), (0.235, 0.150, 0.066))
    col = g.shade(col, 0.6 + vein * 0.75)
    col = g.mix(g.step(g.noise(13, 4, offset=4), 0.56, 0.7) * 0.6, col, (0.045, 0.026, 0.014))
    return {'color': g.shade(col, 1.0 - g.crease(0.03) * 0.5), 'rough': 0.9, 'height': vein * 0.0006}


def clay(g):
    n = g.wide(g.noise(16, 6, 0.62))
    lime = g.step(g.noise(22, 6, 0.65, (1, 0.5, 1), 5) + g.step(g.y, 0.18, 0.0) * 0.10, 0.52, 0.68)
    col = g.mix(n, (0.155, 0.070, 0.036), (0.225, 0.115, 0.062))
    col = g.mix(lime * 0.75, col, (0.30, 0.265, 0.205))
    return kit.settle(g, g.shade(kit.stained(g, col, 0.6, 9, 3), 1.0 - g.crease(0.02) * 0.6), 0.88, 0.7, lime * 0.0005)


def soil(g):
    n = g.noise(90, 6, 0.75)
    return {'color': g.shade(g.mix(n, (0.030, 0.021, 0.014), (0.105, 0.082, 0.058)), 1.0 - g.crease(0.01) * 0.5), 'rough': 1.0, 'height': n * 0.004}


M = {k: kit.material(k, r, ao) for k, r, ao in (
    ('dx', kit.varnished(DARK, 'x', 0.0, 0.85), 0.25), ('dy', kit.varnished(DARK, 'y', 4.0, 0.7, tide=0.03), 0.25), ('dz', kit.varnished(DARK, 'z', 7.0, 0.9), 0.2),
    ('mx', kit.varnished(MID, 'x', 21.0, 0.95), 0.12), ('my', kit.varnished(MID, 'y', 25.0, 0.7, tide=0.03), 0.12), ('mz', kit.varnished(MID, 'z', 29.0, 0.9), 0.12),
    ('black', plastic((0.018, 0.018, 0.019), 2.0), 0.04), ('key', plastic((0.085, 0.085, 0.082), 5.0, 0.6), 0.01), ('screen', screen, 0.0),
    ('pages', pages, 0.02), ('red', book((0.105, 0.026, 0.020), 1.0), 0.03), ('blue', book((0.030, 0.045, 0.060), 7.0), 0.03), ('green', book((0.040, 0.052, 0.032), 11.0), 0.03), ('ochre', book((0.155, 0.095, 0.035), 15.0), 0.03),
    ('grey', book((0.110, 0.102, 0.088), 19.0), 0.03), ('felt', kit.cloth((0.215, 0.175, 0.115), None, 2.0, 0.7, 0.3, 500), 0.03), ('sole', kit.cloth((0.085, 0.066, 0.046), None, 6.0, 0.8, 0.2, 300), 0.02),
    ('clay', clay, 0.05), ('soil', soil, 0.03), ('leaf', leaves, 0.05), ('brass', kit.tin((0.36, 0.25, 0.10), 0.35, 0.5, 3.0), 0.01), ('iron', kit.tin((0.24, 0.235, 0.22), 0.65, 0.5, 6.0, 0.5), 0.01),
    ('towel', kit.cloth((0.285, 0.255, 0.20), (0.18, 0.075, 0.055), 3.0, 0.6, 0.4, 420, 38.0), 0.06), ('linen', kit.cloth((0.33, 0.31, 0.26), None, 8.0, 0.6, 0.4, 700), 0.06), ('wool', kit.cloth((0.075, 0.095, 0.115), None, 12.0, 0.6, 0.35, 380), 0.06))}


def bookcase():
    """0.98 wide, 1.98 high. The third shelf has sagged under what it carried."""
    s = Shape("bookcase", ['dx', 'dy', 'dz'])
    w, h, d = 0.49, 1.98, 0.29
    for x in (-w, w - 0.022):
        s.box((x, 0, -d / 2), (x + 0.022, h, d / 2), 'dy', 0.0015)
    s.box((-w - 0.012, h - 0.004, -d / 2), (w + 0.012, h + 0.020, d / 2 + 0.014), 'dx', 0.003)
    s.box((-w + 0.022, 0.0, d / 2 - 0.022), (w - 0.022, 0.075, d / 2 - 0.006), 'dx', 0.002)
    s.box((-w + 0.015, 0.02, -d / 2), (w - 0.015, h - 0.005, -d / 2 + 0.006), 'dy', 0.0)
    s.box((-0.004, 0.02, -d / 2 + 0.006), (0.004, h - 0.005, -d / 2 + 0.008), 'dy', 0.0)
    for y, sag in ((0.075, 0.0), (0.470, 0.003), (0.845, 0.006), (1.215, 0.016), (1.585, 0.004)):
        k = 9
        s.loft([[V(-w + 0.022 + (2 * w - 0.044) * i / k, y + q - sag * (1 - (2 * i / k - 1) ** 2), z) for q, z in ((0.0, -d / 2 + 0.006), (0.0, d / 2 - 0.004), (0.004, d / 2 - 0.0005), (0.018, d / 2 - 0.0005), (0.022, d / 2 - 0.004), (0.022, -d / 2 + 0.006))] for i in range(k + 1)], 'dx')
    return s.finish(M, 40)


def one_book(s, lo, size, mat, spin=None):
    """Boards, a rounded spine to +z, and the block of paper set back inside them."""
    x, y, z = lo
    w, h, d = size
    t = 0.0022
    s.box((x, y, z), (x + t, y + h, z + d - 0.002), mat, 0.0006, spin)
    s.box((x + w - t, y, z), (x + w, y + h, z + d - 0.002), mat, 0.0006, spin)
    s.box((x + t * 0.5, y, z + d - 0.0045), (x + w - t * 0.5, y + h, z + d), mat, 0.0016, spin)
    s.box((x + t, y + 0.003, z + 0.004), (x + w - t, y + h - 0.003, z + d - 0.004), 'pages', 0.0, spin)


def row(name, n, seed, tall=0.21, slump=2):
    s = Shape(name, ['pages', 'red', 'blue', 'green', 'ochre', 'grey'])
    r = random.Random(seed)
    x = 0.0
    lean = 0.0
    for i in range(n):
        w, h, d = r.uniform(0.018, 0.042), tall * r.uniform(0.78, 1.05), r.uniform(0.125, 0.160)
        if i >= n - slump:
            lean += r.uniform(0.07, 0.16)
            x += 0.012 + math.sin(lean) * 0.022
        one_book(s, (x, 0, -0.08 + r.uniform(0, 0.012)), (w, h, d), r.choice(['red', 'blue', 'green', 'ochre', 'grey', 'grey']), ((x, 0, 0), (0, 0, 1), lean) if lean else None)
        x += w + 0.0008
    s.warp(lambda px, py, pz: (px - x * 0.5, py, pz))
    return s.finish(M, 40)


def stack(name, n, seed):
    """Lying down, every one a little turned, dust on the top one."""
    from mathutils import Matrix
    s = Shape(name, ['pages', 'red', 'blue', 'green', 'ochre', 'grey'])
    r = random.Random(seed)
    y = 0.0
    for i in range(n):
        before = len(s.bm.verts)
        w, h, d = r.uniform(0.018, 0.038), r.uniform(0.18, 0.23), r.uniform(0.13, 0.16)
        one_book(s, (0, -h / 2, -d / 2), (w, h, d), r.choice(['red', 'blue', 'green', 'ochre', 'grey']))
        s.bm.verts.ensure_lookup_table()
        a = r.uniform(-0.22, 0.22) + 0.02
        for v in list(s.bm.verts)[before:]:
            # kit space is x, -z, y: lie the book on its board, spine to the front
            gx, gy, gz = v.co.x, v.co.z, -v.co.y
            px, py, pz = gy, y + gx, gz
            v.co = V(px * math.cos(a) - pz * math.sin(a), py, px * math.sin(a) + pz * math.cos(a))
        y += w + 0.0006
    return s.finish(M, 40)


def coffee_table():
    s = Shape("coffee_table", ['mx', 'my', 'mz'])
    w, d, h = 1.16 / 2, 0.60 / 2, 0.43
    s.loft([[V(p.x * (1 + o / w), y + 0.0012 * wob(p.x * 3, 0, p.z * 3, 1.0), p.z * (1 + o / d)) for p in kit.rounded(-w, -d, w, d, 0.012, 0, 3)] for o, y in ((-0.006, h - 0.030), (0.0, h - 0.026), (0.0, h - 0.006), (-0.005, h))], 'mx')
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * (w - 0.045), sz * (d - 0.045)
            s.loft([[V(x + a * k, y, z + b * k) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for y, k in ((0.0, 0.022), (0.004, 0.0245), (0.30, 0.029), (h - 0.029, 0.029))], 'my')
        s.box((sx * (w - 0.045) - 0.010, h - 0.095, -d + 0.07), (sx * (w - 0.045) + 0.010, h - 0.029, d - 0.07), 'mz', 0.002)
        s.box((-w + 0.07, h - 0.095, sx * (d - 0.045) - 0.010), (w - 0.07, h - 0.029, sx * (d - 0.045) + 0.010), 'mx', 0.002)
    s.box((-w + 0.045, 0.125, -d + 0.045), (w - 0.045, 0.143, d - 0.045), 'mx', 0.002)
    return s.finish(M, 40)


def side_table():
    s = Shape("side_table", ['mx', 'my', 'mz'])
    w, h = 0.24, 0.50
    s.box((-w, h - 0.022, -w), (w, h, w), 'mx', 0.004)
    for sx in (-1, 1):
        for sz in (-1, 1):
            s.box((sx * (w - 0.03) - 0.017, 0, sz * (w - 0.03) - 0.017), (sx * (w - 0.03) + 0.017, h - 0.02, sz * (w - 0.03) + 0.017), 'my', 0.003)
        s.box((sx * (w - 0.03) - 0.008, h - 0.09, -w + 0.04), (sx * (w - 0.03) + 0.008, h - 0.02, w - 0.04), 'mz', 0.001)
        s.box((-w + 0.04, h - 0.09, sx * (w - 0.03) - 0.008), (w - 0.04, h - 0.02, sx * (w - 0.03) + 0.008), 'mx', 0.001)
    return s.finish(M, 40)


def tv_cabinet():
    s = Shape("tv_cabinet", ['mx', 'my', 'mz', 'black'])
    w, h, d = 0.62, 0.48, 0.20
    s.box((-w, h - 0.024, -d), (w, h, d + 0.01), 'mx', 0.003)
    for x in (-w + 0.004, w - 0.024, -0.010):
        s.box((x, 0.05, -d), (x + 0.020, h - 0.022, d - 0.004), 'my', 0.002)
    s.box((-w + 0.01, 0.05, -d), (w - 0.01, 0.068, d - 0.004), 'mx', 0.002)
    s.box((-w + 0.01, 0.05, -d), (w - 0.01, h - 0.02, -d + 0.005), 'mx', 0.0)
    s.box((0.012, 0.245, -d + 0.01), (w - 0.026, 0.260, d - 0.02), 'mx', 0.001)
    s.box((-w + 0.026, 0.072, d - 0.018), (-0.013, h - 0.028, d - 0.002), 'mx', 0.002, ((-w + 0.026, 0, d), (0, 1, 0), -0.05))
    s.lathe([(0.009, 0), (0.011, 0.008), (0.006, 0.014), (0.0, 0.015)], 'black', 10, (-0.05, 0.28, d))
    for x in (-w + 0.05, w - 0.05):
        for z in (-d + 0.04, d - 0.04):
            s.box((x - 0.02, 0, z - 0.02), (x + 0.02, 0.05, z + 0.02), 'my', 0.004)
    s.box((0.08, 0.262, -0.12), (0.50, 0.318, 0.13), 'black', 0.004)          # the player
    s.box((0.12, 0.281, 0.130), (0.29, 0.299, 0.1315), 'black', 0.001)
    return s.finish(M, 40)


def tv():
    s = Shape("tv", ['black', 'screen'])
    w, h = 0.47, 0.545
    s.loft([kit.rounded(-w, 0.075, w, 0.075 + h, r, z, 4) for r, z in ((0.012, 0.020), (0.012, -0.014))][::-1], 'black')
    s.loft([kit.rounded(-w * k, 0.075 + h * (0.5 - 0.5 * k), w * k, 0.075 + h * (0.5 + 0.5 * k), 0.03, z, 4) for k, z in ((1.0, -0.014), (0.86, -0.045), (0.55, -0.062))][::-1], 'black')
    s.box((-w + 0.026, 0.075 + 0.034, 0.0185), (w - 0.026, 0.075 + h - 0.026, 0.0206), 'screen', 0.0)
    s.box((-0.045, 0.012, -0.035), (0.045, 0.10, -0.010), 'black', 0.004)
    s.loft([[V(p.x, y, p.z) for p in kit.rounded(-0.17 * k, -0.11 * k, 0.17 * k, 0.10 * k, 0.05, 0, 5)] for k, y in ((1.0, 0.0), (1.0, 0.008), (0.94, 0.013))], 'black')
    return s.finish(M, 40)


def open_book():
    """Left face down for nobody: open, a little past the middle, its pages gone to waves."""
    s = Shape("open_book", ['pages', 'red'])
    for side, thick in ((-1, 0.020), (1, 0.013)):
        def leaf(u, v, side=side, thick=thick):
            a = 1 - u if side < 0 else u
            x = side * (0.003 + 0.147 * a)
            y = 0.004 + thick * (1 - 0.10 * a) * min(1.0, (a / 0.13) ** 0.5) + 0.0035 * wob(a * 3, v * 2, side, 1.0) * a + 0.005 * math.exp(-((a - 0.25) / 0.2) ** 2)
            return x, y, 0.106 - 0.212 * v
        s.sheet(leaf, 14, 10, 'pages', 0.0)
        # the block's three cut faces
        n = 14
        for z, turn in ((0.106, 1), (-0.106, -1)):
            for i in range(n):
                a, b = leaf(i / n, 0 if z > 0 else 1), leaf((i + 1) / n, 0 if z > 0 else 1)
                q = [(a[0], 0.0035, z), (b[0], 0.0035, z), (b[0], b[1], z), (a[0], a[1], z)]
                s.face([s.bm.verts.new(V(*p)) for p in (q if turn > 0 else q[::-1])], 'pages')
        for j in range(10):
            e = 0 if side < 0 else 1
            a, b = leaf(e, j / 10), leaf(e, (j + 1) / 10)
            q = [(a[0], 0.0035, a[2]), (b[0], 0.0035, b[2]), (b[0], b[1], b[2]), (a[0], a[1], a[2])]
            s.face([s.bm.verts.new(V(*p)) for p in (q if side > 0 else q[::-1])], 'pages')
        s.box((min(0.002 * side, 0.156 * side), 0.0005, -0.111), (max(0.002 * side, 0.156 * side), 0.0035, 0.111), 'red', 0.0007)
    # Two leaves that never lay down again.
    for lift, seed in ((0.055, 2.0), (0.028, 5.0)):
        s.sheet(lambda u, v, lift=lift, seed=seed: (0.002 + 0.138 * u ** 1.1, 0.023 + lift * math.sin(u * 2.3) + 0.004 * wob(u * 3, v * 3, seed, 1.0), 0.104 - 0.208 * v), 9, 6, 'pages', 0.0004)
    return s.finish(M, 50)


def remote():
    s = Shape("remote", ['black', 'key'])
    s.loft([[V(p.x, y, p.z) for p in kit.rounded(-0.0235 * k, -0.084 * k, 0.0235 * k, 0.084 * k, 0.009, 0, 4)] for k, y in ((0.93, 0.0), (1.0, 0.004), (1.0, 0.013), (0.95, 0.017))], 'black')
    for r in range(8):
        for c in (-1, 0, 1):
            if (r, c) == (3, 1):
                continue
            s.box((c * 0.0135 - 0.0042, 0.0165, -0.066 + r * 0.0165 - 0.0030), (c * 0.0135 + 0.0042, 0.0192, -0.066 + r * 0.0165 + 0.0030), 'key' if r else 'black', 0.0008)
    return s.finish(M, 40)


def slipper(name, side):
    """Felt house shoes, trodden down at the heel."""
    s = Shape(name, ['felt', 'sole'])
    def edge(a):
        z = math.cos(a)
        w = 0.047 + 0.006 * max(z, 0) - 0.005 * math.exp(-((z + 0.25) / 0.3) ** 2)
        return math.sin(a) * w + side * 0.008 * max(z, 0), 0.135 * z
    ring = lambda k, y: [V(edge(math.tau * i / 28)[0] * k, y, edge(math.tau * i / 28)[1] * k) for i in range(28)]
    s.loft([ring(0.94, 0.0), ring(1.0, 0.003), ring(1.0, 0.010), ring(0.95, 0.012)], 'sole')
    def upper(u, v):
        # across the foot by u, by v from the toe back to the instep; as wide as the sole is there
        z = 0.1325 - 0.150 * v
        a = math.acos(max(min(z / 0.135, 1.0), -1.0))
        half, mid = abs(edge(a)[0] - edge(-a)[0]) / 2 + 0.0015, (edge(a)[0] + edge(-a)[0]) / 2
        high = 0.010 + 0.046 * min(v / 0.75, 1.0) ** 0.55 + 0.006 * v
        t = math.pi * u
        tread = 1 - 0.16 * math.exp(-((v - 0.8) / 0.22) ** 2) * math.sin(t)          # flat where nobody's foot is
        return mid - math.cos(t) * half * (1 + 0.05 * math.sin(t)), 0.009 + max(math.sin(t), 0) ** 0.62 * high * tread + 0.0015 * wob(u * 4, v * 4, side, 1.0), z
    s.sheet(lambda u, v: upper(1 - u, v), 16, 12, 'felt', 0.005)
    s.tube([upper(i / 16, 1.0) for i in range(17)], 0.0042, 'felt', 6)
    s.sheet(lambda u, v: ((u - 0.5) * 0.085 * (1 - 0.35 * v * v), 0.012 + 0.018 * math.sin(v * 1.5) * abs(2 * u - 1) ** 2 + 0.014 * v ** 3, -0.02 - 0.108 * v), 8, 8, 'felt', 0.003)
    return s.finish(M, 60)


def dead_plant():
    """Somebody's dragon tree. The canes still stand; every leaf hangs."""
    s = Shape("dead_plant", ['clay', 'soil', 'leaf'])
    s.lathe([(0.002, 0.004), (0.105, 0.004), (0.110, 0.0), (0.114, 0.003), (0.145, 0.205), (0.146, 0.212), (0.160, 0.213), (0.163, 0.219), (0.166, 0.262), (0.162, 0.268), (0.150, 0.268), (0.144, 0.258), (0.140, 0.225)], 'clay', 32)
    s.lathe([(0.141, 0.226), (0.10, 0.232), (0.04, 0.240), (0.002, 0.238)], 'soil', 20)
    r = random.Random(12)
    for cane, (cx, cz, top, lean) in enumerate(((0.02, 0.01, 0.62, 0.05), (-0.055, 0.03, 0.44, -0.10), (0.05, -0.045, 0.50, 0.14), (-0.02, -0.06, 0.30, -0.05))):
        way = r.uniform(0, 6.3)
        path = [(cx + lean * f * f * math.cos(way) + 0.008 * wob(f * 4, cane, 0, 1.0), 0.225 + top * f, cz + lean * f * f * math.sin(way)) for f in [i / 7 for i in range(8)]]
        s.tube(path, [0.0105 - 0.003 * i / 7 for i in range(8)], 'leaf', 7)
        for i in range(26 if cane < 3 else 15):
            f = 1 - 0.55 * (i / 26) ** 1.3
            k = min(int(f * 7), 6)
            q = f * 7 - k
            base = [path[k][j] + (path[k + 1][j] - path[k][j]) * q for j in range(3)]
            a = i * 2.4 + r.uniform(-0.3, 0.3)
            ln, w = r.uniform(0.20, 0.40), r.uniform(0.009, 0.016)
            out = r.uniform(0.35, 0.75) * ln
            twist, seed = r.uniform(-1.4, 1.4), r.uniform(0, 50)
            def leaf(u, v, a=a, ln=ln, w=w, out=out, base=base, twist=twist, seed=seed):
                # up and out for a hand's width, then straight down, curled into a gutter
                x = out * (1 - (1 - v) ** 2.0)
                y = 0.16 * ln * math.sin(min(v * 3.2, math.pi)) - ln * 0.92 * v ** 1.9
                half = w * math.sin(math.pi * (0.06 + 0.94 * v) ** 0.55) * (1 - 0.35 * v)
                t = (u - 0.5) * 2
                turn = twist * v
                sx, sy = math.cos(turn) * t * half, abs(t) * half * 0.8 + math.sin(turn) * t * half
                x += 0.012 * wob(v * 4, seed, 0, 1.0)
                sx += 0.014 * wob(v * 3, 0, seed, 1.0)
                return base[0] + math.cos(a) * x - math.sin(a) * sx, max(base[1] + y + sy, 0.012 + 0.004 * t * t), base[2] + math.sin(a) * x + math.cos(a) * sx
            s.sheet(leaf, 2, 7, 'leaf', 0.0)
    # What let go lies round it.
    for i in range(12):
        a, d, ln, spin = r.uniform(0, 6.3), r.uniform(0.17, 0.235), r.uniform(0.10, 0.20), r.uniform(0, 6.3)
        s.sheet(lambda u, v, a=a, d=d, ln=ln, spin=spin, i=i: (max(min(math.cos(a) * d + math.cos(spin) * (v - 0.5) * ln - math.sin(spin) * (u - 0.5) * 0.018, 0.235), -0.235), 0.003 + 0.010 * abs(math.sin(v * 5 + i)) + 0.004 * abs(u - 0.5), max(min(math.sin(a) * d + math.sin(spin) * (v - 0.5) * ln + math.cos(spin) * (u - 0.5) * 0.018, 0.235), -0.235)), 2, 6, 'leaf', 0.0)
    return s.finish(M, 60, fix=False)


def horse():
    """The clothes horse by the window: the washing has been dry for fifty years."""
    s = Shape("horse", ['iron', 'towel', 'linen', 'wool'])
    w = 0.50
    rails = []
    for side in (-1, 1):
        for x in (-w, w):
            s.tube([(x, 0.008, side * 0.30), (x, 0.92, -side * 0.055)], 0.0075, 'iron', 7)
        for y in (0.92, 0.70, 0.46):
            z = side * (0.30 - 0.355 * (y / 0.92)) * 1.0
            rails.append((y, z))
            s.tube([(-w, y, z), (0, y - 0.004, z), (w, y, z)], 0.0048, 'iron', 6)
        s.tube([(-w - 0.02, 0.010, side * 0.30), (w + 0.02, 0.010, side * 0.30)], 0.0075, 'iron', 7)
    def over(x0, x1, y, z, front, back, mat, seed, thick=0.003, nu=18):
        """Folded over a rail: down the front of it `front`, down behind `back`, with the folds it dried in."""
        full = front + back
        def fn(u, v):
            q = v * full - back
            x = x0 + (x1 - x0) * u
            wave = 0.016 * math.sin(u * 9.0 + seed) * min(abs(q) / 0.15, 1.0) + 0.012 * wob(u * 4, q * 3, seed, 1.0) * min(abs(q) / 0.1, 1.0)
            r = 0.0068
            if abs(q) < r * 1.57:
                a = q / r
                return x, y + math.cos(a) * r, z + math.sin(a) * r
            way = 1 if q > 0 else -1
            fall = abs(q) - r * 1.57
            pinch = 1 - 0.07 * min(fall / 0.3, 1.0)
            return (x0 + x1) / 2 + (x - (x0 + x1) / 2) * pinch + 0.010 * wob(u * 2, fall * 5, seed + 3, 1.0), y - fall, z + way * (r + 0.004) + wave * 0.8 + way * 0.010 * min(fall / 0.2, 1.0)
        s.sheet(lambda u, v: fn(1 - u, v), nu, 22, mat, thick)
    over(-0.44, 0.02, 0.92, 0.055, 0.46, 0.34, 'towel', 1.0, 0.004)
    over(0.09, 0.45, 0.92, 0.055, 0.30, 0.42, 'linen', 4.0)
    over(-0.40, -0.10, 0.70, -0.030 + 0.06, 0.24, 0.20, 'wool', 7.0)
    over(-0.02, 0.10, 0.70, 0.030, 0.17, 0.02, 'wool', 9.0, 0.003, 6)
    over(0.14, 0.26, 0.70, 0.030, 0.16, 0.03, 'wool', 12.0, 0.003, 6)
    return s.finish(M, 60)


pieces = [bookcase(), row("row_a", 9, 3), row("row_b", 6, 8, 0.225), row("row_c", 7, 21, 0.19, 3), stack("stack_a", 4, 5), stack("stack_b", 3, 17), coffee_table(), side_table(), tv_cabinet(), tv(), open_book(), remote(),
          slipper("slipper_l", -1), slipper("slipper_r", 1), dead_plant(), horse()]
kit.unwrap(pieces, {"bookcase": 0.62, "tv_cabinet": 0.62, "tv": 0.62, "coffee_table": 0.95, "side_table": 0.6, "open_book": 1.7, "remote": 1.5, "horse": 0.8, "dead_plant": 0.9, "slipper_l": 1.2, "slipper_r": 1.2, "row_a": 0.9, "row_b": 0.9, "row_c": 0.9, "stack_a": 0.9, "stack_b": 0.9}, 0.002, 55)
kit.bake(pieces, os.path.join(OUT, "still"), 512 if "--draft" in ARGS else 2048, 10, arm=1024)
kit.export(pieces, os.path.join(OUT, "still.glb"))
if LOOK:
    kit.baked_look(pieces, os.path.join(OUT, "still"))
    spots = {"bookcase": (-0.2, 0, -0.9), "row_a": (-0.40, 1.237, -0.9), "row_b": (0.05, 0.867, -0.9), "row_c": (-0.35, 0.492, -0.9), "stack_a": (0.05, 1.237, -0.9), "stack_b": (-0.42, 0.867, -0.9), "coffee_table": (0.0, 0, 0.35), "side_table": (1.0, 0, -0.75),
             "tv_cabinet": (-1.75, 0, -0.6), "tv": (-1.75, 0.48, -0.6), "open_book": (0.22, 0.43, 0.38), "remote": (-0.30, 0.43, 0.30), "slipper_l": (-0.95, 0, 0.75), "slipper_r": (-0.82, 0, 0.80), "dead_plant": (1.0, 0.50, -0.75), "horse": (2.1, 0, -0.4)}
    for o in pieces:
        o.location = V(*spots[o.name])
    kit.floor()
    kit.look(os.path.join(LOOK, "still_a.jpg"), (0.3, 1.55, 3.3), (0.1, 0.75, -0.3), 24, (1200, 720), 24)
    kit.look(os.path.join(LOOK, "still_b.jpg"), (0.1, 0.95, 1.25), (0.0, 0.42, 0.40), 32, (800, 600), 24)
    kit.look(os.path.join(LOOK, "still_c.jpg"), (1.5, 1.35, 0.75), (1.2, 0.75, -0.7), 28, (800, 600), 24)
