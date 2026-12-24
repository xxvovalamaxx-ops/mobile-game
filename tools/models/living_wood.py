"""The family's furniture: the table, two chairs that are not twins, the dresser
with everything on it that opens, the coat rack and the small hook below it.

  blender -b --factory-startup -P tools/models/living_wood.py -- [--look DIR] [--draft]

Writes assets/models/own/living/wood.glb. Origins: middle of the base; for doors
the bottom of the hinge edge (they run to +x; the "_r" ones face -z, so turned
half round they hang on the right); for the drawer the bottom of its face.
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

DARK, MID = (0.052, 0.028, 0.016), (0.082, 0.047, 0.027)
PANEL = (0.072, 0.038, 0.020)


def pad(g):
    """Chair seats: a brown patterned cloth worn to its backing where they sat."""
    r = kit.cloth((0.135, 0.062, 0.035), (0.23, 0.165, 0.085), 3.0, 0.75)(g)
    d = g.math('SQRT', g.x * g.x + g.z * g.z)
    sat = g.step(d + (g.noise(30, 5, 0.65) - 0.5) * 0.12, 0.16, 0.05)
    r['color'] = g.mix(sat * 0.6, r['color'], g.shade((0.30, 0.25, 0.17), 0.7 + g.noise(700, 2) * 0.6))
    return r


def deal(g):
    """The inside of furniture: cheap pine nobody varnished, gone brown."""
    grain = g.wide(g.noise(20, 6, 0.6, (0.05, 1, 0.05), 3, 0.5))
    col = g.mix(grain, (0.13, 0.083, 0.046), (0.25, 0.17, 0.10))
    knot = g.step(g.cells(7, 'F1', 5), 0.16, 0.10)
    col = kit.stained(g, g.mix(knot * 0.7, col, (0.06, 0.03, 0.014)), 0.8, 6, 2)
    col = g.shade(col, 1.0 - g.crease(0.12) * 0.75)
    return kit.settle(g, col, 0.92, 0.6, grain * 0.0004)


def blue(g):
    """The low hook's board: nursery blue, chewed at one corner."""
    n = g.noise(40, 6, 0.68)
    bare = g.step(n + g.edge(0.008) * 0.4, 0.60, 0.64)
    col = g.mix(bare, g.shade((0.13, 0.215, 0.25), 0.8 + n * 0.4), (0.24, 0.17, 0.10))
    return kit.settle(g, col, 0.6 + bare * 0.3, 0.5, (1.0 - bare) * 0.0007)


M = {k: kit.material(k, r, ao) for k, r, ao in (
    ('dx', kit.varnished(DARK, 'x', 0.0, tide=0.0), 0.2), ('dy', kit.varnished(DARK, 'y', 4.0, tide=0.035), 0.2), ('dz', kit.varnished(DARK, 'z', 8.0), 0.2),
    ('px', kit.varnished(PANEL, 'x', 13.0), 0.1), ('py', kit.varnished(PANEL, 'y', 17.0), 0.1),
    ('mx', kit.varnished(MID, 'x', 21.0), 0.1), ('my', kit.varnished(MID, 'y', 25.0, tide=0.03), 0.1), ('mz', kit.varnished(MID, 'z', 29.0), 0.1),
    ('pad', pad, 0.06), ('deal', deal, 0.2), ('brass', kit.tin((0.42, 0.29, 0.115), 0.25, 0.45, 3.0), 0.02), ('iron', kit.tin((0.13, 0.12, 0.105), 0.85, 0.5, 6.0, 0.6), 0.02), ('blue', blue, 0.05))}


def moulding(s, x0, x1, y, z, prof, mat):
    """A strip along x whose section is `prof` (out, up); ends mitred by a hair."""
    s.loft([[V(x, y + b, z + a) for a, b in prof] for x in (x0, x1)], mat)


def build_table():
    s = Shape("table", ['mx', 'my', 'mz'])
    w, d, h = 1.28 / 2, 0.80 / 2, 0.75
    rows = []
    for off, y in ((-0.05, h - 0.024), (-0.004, h - 0.024), (0.0, h - 0.019), (0.0, h - 0.006), (-0.005, h - 0.0005), (-0.05, h)):
        rows.append([V(p.x * (1 + off / w), y + 0.0016 * wob(p.x * 3, 0, p.z * 3, 1.0), p.z * (1 + off / d)) for p in kit.rounded(-w, -d, w, d, 0.03, 0, 4)])
    s.loft(rows, 'mx')
    for z in (-d + 0.055, d - 0.075):
        s.box((-w + 0.09, h - 0.115, z), (w - 0.09, h - 0.024, z + 0.02), 'mx', 0.002)
    for x in (-w + 0.055, w - 0.075):
        s.box((x, h - 0.115, -d + 0.09), (x + 0.02, h - 0.024, d - 0.09), 'mz', 0.002)
    for sx in (-1, 1):
        for sz in (-1, 1):
            cx, cz = sx * (w - 0.07), sz * (d - 0.07)
            r = [(0.029, h - 0.024), (0.029, h - 0.13), (0.024, h - 0.15), (0.0215, 0.35), (0.0165, 0.02), (0.0145, 0.0)]
            s.loft([[V(cx + a * q + sx * (0.02 * (1 - y / h)), y, cz + b * q + sz * (0.012 * (1 - y / h))) for a, b in ((1, .8), (.8, 1), (-.8, 1), (-1, .8), (-1, -.8), (-.8, -1), (.8, -1), (1, -.8))] for q, y in r], 'my')
    return s.finish(M, 40)


def build_chair(name, seed, broken):
    s = Shape(name, ['mx', 'my', 'mz', 'pad'])
    j = lambda k: 0.004 * wob(seed, k, 0, 3.0)
    for sx in (-1, 1):
        lean = 0.012 * (1 if broken and sx > 0 else 0)
        back = [(0.176, 0.0, -0.225), (0.172, 0.15, -0.205), (0.170, 0.33, -0.188), (0.170, 0.45, -0.186), (0.172, 0.58, -0.203), (0.177, 0.72, -0.233), (0.181, 0.845, -0.268)]
        s.tube([(sx * x + j(i) + lean * y, y, z + j(i + 9)) for i, (x, y, z) in enumerate(back)], [0.0128, 0.0145, 0.0165, 0.0175, 0.0160, 0.0145, 0.0125], 'my', 10, 1.25)
        front = [(0.150, 0.438, 0.135), (0.157, 0.36, 0.142), (0.171, 0.20, 0.157), (0.185, 0.03, 0.172), (0.186, 0.0, 0.173)]
        s.tube([(sx * x, y, z) for x, y, z in front], [0.0175, 0.0185, 0.0155, 0.0115, 0.0105], 'my', 10)
        for y, za, zb in ((0.175, -0.203, 0.158), (0.255, -0.197, 0.151)):
            s.tube([(sx * 0.174, y, za), (sx * 0.183, y + j(3), (za + zb) / 2), (sx * (0.186 - (y > 0.2) * 0.012 - 0.012), y, zb)], [0.0075, 0.0105, 0.0075], 'mz', 8)
    for y, z in ((0.225, 0.155), (0.215, -0.200)):
        s.tube([(-0.18, y, z), (0, y + j(4), z), (0.18, y, z)], [0.0075, 0.0105, 0.0075], 'mx', 8)
    # The seat frame: bent round at the front, steamed and glued at the back.
    def rim(off, y):
        out = []
        for k in range(28):
            a = math.tau * k / 28
            q = (abs(math.cos(a)) ** 3.4 + abs(math.sin(a)) ** 3.4) ** (-1 / 3.4)
            x, z = math.cos(a) * q, math.sin(a) * q
            out.append(V(x * (0.205 + 0.012 * z + off), y, z * (0.198 + off) - 0.006))
        return out
    s.loft([rim(-0.045, 0.437), rim(-0.004, 0.437), rim(0.0, 0.441), rim(0.0, 0.460), rim(-0.004, 0.465), rim(-0.028, 0.465), rim(-0.030, 0.458)], 'mx', True, False)
    seat = []
    for k, off in enumerate((-0.0295, -0.034, -0.05, -0.09, -0.14, -0.18, -0.2)):
        up = [0.458, 0.4665, 0.471, 0.4685, 0.462, 0.459, 0.4585][k]
        seat.append([V(p.x, up + 0.003 * wob(p.x * 14, seed, p.y * 14, 1.0) * (k > 0), -p.y) for p in rim(off, 0)])
    s.loft(seat, 'pad', False, True)
    # Crest and lower rail curve round the back; four spindles, or three.
    def rail(y0, y1, z0, z1, bow, t, half):
        def fn(u, v):
            x = (u - 0.5) * 2 * half
            arch = 0.012 * (1 - (2 * u - 1) ** 2) * (1 if y1 > 0.8 else 0.2)
            y = y0 + (y1 - y0) * v + arch * v
            return x, y, z0 + (z1 - z0) * v - bow * (1 - (2 * u - 1) ** 2)
        s.sheet(fn, 12, 3, 'mx', t)
    rail(0.795, 0.862, -0.243, -0.262, 0.028, 0.017, 0.188)
    rail(0.565, 0.595, -0.190, -0.197, 0.020, 0.014, 0.170)
    for k in range(5):
        if broken and k == 3:
            u = (k + 0.5) / 5 - 0.5         # snapped: the stump still sits in the rail
            s.tube([(u * 0.30, 0.59, -0.214), (u * 0.302, 0.618, -0.221), (u * 0.306, 0.628, -0.2235)], [0.0062, 0.0072, 0.0025], 'my', 7)
            continue
        u = (k + 0.5) / 5 - 0.5
        bow = 1 - (2 * u) ** 2
        s.tube([(u * 0.30, 0.588, -0.199 - 0.018 * bow), (u * 0.315, 0.70, -0.224 - 0.021 * bow), (u * 0.33, 0.80, -0.251 - 0.025 * bow)], [0.0058, 0.0082, 0.0055], 'my', 7)
    return s.finish(M, 48)


W, DL, DU = 1.24, 0.46, 0.31
FACE = DL / 2          # z of the front of the lower half


def build_dresser():
    s = Shape("dresser", ['dx', 'dy', 'dz', 'deal', 'px', 'py'])
    w, b = W / 2, -DL / 2
    t = 0.02
    f = FACE - 0.022        # the doors and drawer faces close flush in front of the frame
    for sx in (-1, 1):
        x = sx * (w - t / 2)
        s.box((x - t / 2, 0.06, b), (x + t / 2, 0.88, FACE), 'dy', 0.0018)
        for z in (b + 0.03, FACE - 0.045):          # feet, one short: it has a folded card under it
            s.loft([[V(sx * (w - 0.05) + a * q, y, z + 0.008 + c * q) for a, c in ((1, 1), (-1, 1), (-1, -1), (1, -1))] for q, y in ((0.016, 0.0), (0.026, 0.055), (0.030, 0.07))], 'dy')
    s.box((-w, 0.06, b), (w, 0.10, FACE - 0.004), 'dx', 0.002)
    s.box((-w + t, 0.10, b), (w - t, 0.875, b + 0.006), 'deal')
    s.box((-w + t, 0.10, b), (w - t, 0.108, f), 'deal')
    s.box((-w + t, 0.38, b), (w - t, 0.395, f - 0.05), 'deal')
    s.box((-w + t, 0.684, b), (w - t, 0.702, FACE - 0.003), 'dx', 0.0015)
    s.box((-0.011, 0.10, b), (0.011, 0.88, FACE - 0.003), 'dy', 0.0015)
    s.box((-w + t, 0.866, b), (w - t, 0.88, FACE - 0.003), 'dx', 0.0015)
    top = []
    for off, y in ((-0.03, 0.88), (0.004, 0.88), (0.011, 0.885), (0.011, 0.892), (0.016, 0.896), (0.016, 0.904), (0.012, 0.908), (-0.03, 0.909)):
        r = kit.rounded(-w - off, b, w + off, FACE + off, 0.004, 0, 1)
        top.append([V(p.x, y - 0.002 * abs(wob(p.x * 4, 0, 1, 1.0)), p.z) for p in r])
    s.loft(top, 'dx')
    # Upper half: brackets, niche, two shelves behind glass, a stepped cornice.
    ub, uf = b, b + DU
    for sx in (-1, 1):
        x = sx * (w - 0.02)
        s.box((x - 0.01, 0.905, ub), (x + 0.01, 1.96, uf), 'dy', 0.0016)
        pts = [(0.0, 0.905), (0.17, 0.905), (0.155, 0.95), (0.12, 0.985), (0.115, 1.03), (0.15, 1.075), (0.17, 1.115), (0.0, 1.115)]
        s.loft([[V(sx * (w - 0.034) + q, y, uf - 0.19 + z) for z, y in pts] for q in (-0.008, 0.008)], 'dy')
    s.box((-w + 0.03, 0.905, ub), (w - 0.03, 1.955, ub + 0.006), 'deal')
    s.box((-w + 0.01, 1.112, ub), (w - 0.01, 1.13, uf), 'dx', 0.0015)
    for y in (1.39, 1.65):
        s.box((-w + 0.03, y, ub), (w - 0.03, y + 0.013, uf - 0.035), 'deal', 0.001)
    s.box((-0.012, 1.13, uf - 0.022), (0.012, 1.94, uf), 'dy', 0.0012)
    s.box((-w + 0.01, 1.935, ub), (w - 0.01, 1.955, uf), 'dx', 0.0015)
    rows = []
    for off, y in ((-0.05, 1.955), (0.002, 1.955), (0.006, 1.965), (0.006, 1.978), (0.016, 1.988), (0.030, 1.997), (0.036, 2.010), (0.036, 2.020), (0.030, 2.024), (-0.05, 2.024)):
        rows.append([V(p.x, p.y * 0 + y, p.z) for p in kit.rounded(-w - off, ub, w + off, uf + off, 0.004, 0, 1)])
    s.loft(rows, 'dx')
    return s.finish(M, 38)


def frame(s, w, h, stile, t, across, up):
    """Stiles and rails, front face at z 0, `t` thick, bottom left at the origin."""
    s.box((0.001, 0.001, -t), (stile, h - 0.001, 0), up, 0.0016)
    s.box((w - stile, 0.001, -t), (w - 0.001, h - 0.001, 0), up, 0.0016)
    s.box((stile, 0.001, -t), (w - stile, stile, -0.0004), across, 0.0014)
    s.box((stile, h - stile, -t), (w - stile, h - 0.001, -0.0004), across, 0.0014)


def knob(s, x, y, key=False):
    s.lathe([(0.013, 0.0), (0.013, 0.0016), (0.006, 0.0032), (0.005, 0.010), (0.0095, 0.015), (0.0115, 0.020), (0.009, 0.0245), (0.002, 0.026)], 'brass', 12)
    n = 12 * 8
    s.bm.verts.ensure_lookup_table()
    for v in list(s.bm.verts)[-n:]:
        gx, gy, gz = v.co.x, v.co.z, -v.co.y
        v.co = V(x + gx, y + gz, gy)
    if key:
        s.box((x - 0.007, y - 0.055, 0), (x + 0.007, y - 0.025, 0.0014), 'brass', 0.001)
        s.tube([(x, y - 0.038, 0.0), (x, y - 0.038, 0.020)], 0.0019, 'brass', 6)
        s.tube([(x + 0.0085 * math.cos(a), y - 0.038 + 0.0085 * math.sin(a), 0.026) for a in [k * math.tau / 10 for k in range(11)]], 0.0017, 'brass', 5, caps=False)


def build_door(name, mirrored):
    s = Shape(name, ['px', 'py', 'brass', 'deal'])
    w, h = 0.585, 0.578
    frame(s, w, h, 0.062, 0.021, 'px', 'py')
    rows = []
    for off, z in ((0.0, -0.0135), (0.004, -0.0125), (0.026, -0.0045), (0.030, -0.0035), (0.06, -0.0035)):
        rows.append(kit.rounded(0.060 + off, 0.060 + off, w - 0.060 - off, h - 0.060 - off, 0.0015, z, 1))
    s.loft(rows, 'py', False, True)
    s.box((0.05, 0.05, -0.019), (w - 0.05, h - 0.05, -0.0145), 'deal')
    knob(s, w - 0.031, 0.35, not mirrored)
    if mirrored:
        s.warp(lambda x, y, z: (x, y, -z))
    return s.finish(M, 38)


def build_glazed(name, mirrored):
    s = Shape(name, ['px', 'py', 'brass'])
    w, h = 0.585, 0.80
    frame(s, w, h, 0.042, 0.019, 'px', 'py')
    s.box((w / 2 - 0.007, 0.042, -0.017), (w / 2 + 0.007, h - 0.042, -0.002), 'py', 0.002)
    for y in (0.29, 0.535):
        s.box((0.042, y - 0.007, -0.0165), (w - 0.042, y + 0.007, -0.0025), 'px', 0.002)
    knob(s, w - 0.021, 0.30)
    if mirrored:
        s.warp(lambda x, y, z: (x, y, -z))
    return s.finish(M, 38)


def build_drawer():
    """Its face is at z 0, the box runs back. Dovetailed once; one side has let go a little."""
    s = Shape("drawer", ['px', 'deal', 'brass'])
    w, h, d = 0.584, 0.158, 0.40
    rows = [kit.rounded(-w / 2 + o, o, w / 2 - o, h - o, 0.0015, z, 1) for o, z in ((0.0, -0.019), (0.0, -0.005), (0.003, -0.0015), (0.010, 0.0), (0.012, -0.002), (0.05, -0.002))]
    s.loft(rows, 'px', True, True)
    for sx in (-1, 1):
        x = sx * (w / 2 - 0.021)
        s.box((x - 0.006, 0.012, -d), (x + 0.006, h - 0.022, -0.018), 'deal', 0.0012, spin=((x, 0.1, -0.02), (0, 1, 0), 0.012 if sx > 0 else 0.0))
    s.box((-w / 2 + 0.016, 0.016, -d), (w / 2 - 0.016, h - 0.030, -d + 0.011), 'deal', 0.0012)
    s.box((-w / 2 + 0.02, 0.014, -d + 0.004), (w / 2 - 0.02, 0.020, -0.018), 'deal')
    for sx in (-1, 1):          # bail pulls
        x = sx * 0.155
        s.box((x - 0.040, h / 2 - 0.013, -0.0025), (x + 0.040, h / 2 + 0.017, -0.0004), 'brass', 0.0009)
        for q in (-0.028, 0.028):
            s.box((x + q - 0.004, h / 2 + 0.002, -0.001), (x + q + 0.004, h / 2 + 0.010, 0.009), 'brass', 0.0014)
        hang = [(x - 0.028, h / 2 + 0.006, 0.007), (x - 0.029, h / 2 - 0.008, 0.011), (x - 0.018, h / 2 - 0.019, 0.013), (x, h / 2 - 0.022, 0.0135), (x + 0.018, h / 2 - 0.019, 0.013), (x + 0.029, h / 2 - 0.008, 0.011), (x + 0.028, h / 2 + 0.006, 0.007)]
        s.tube(hang, [0.0021, 0.0025, 0.0030, 0.0034, 0.0030, 0.0025, 0.0021], 'brass', 7)
    return s.finish(M, 38)


def hook(s, x, y, z, k=1.0, bend=0.0):
    """Cast iron: a big arm up for hats, a small one down for coats."""
    s.box((x - 0.011 * k, y - 0.035 * k, z), (x + 0.011 * k, y + 0.035 * k, z + 0.004), 'iron', 0.0015)
    big = [(0, 0.012, 0.003), (0, 0.004, 0.026), (0, 0.012, 0.050), (0, 0.040, 0.066), (0, 0.062, 0.070)]
    low = [(0, -0.012, 0.003), (0, -0.030, 0.018), (0, -0.036, 0.034), (0, -0.024, 0.046), (0, -0.010, 0.047)]
    for way, r in ((big, 0.0042), (low, 0.0038)):
        s.tube([(x + px * k + bend * i * 0.004, y + py * k, z + pz * k) for i, (px, py, pz) in enumerate(way)], [r * k * q for q in (1.25, 1.0, 1.0, 1.0, 0.9)], 'iron', 7)
        tip = way[-1]
        s.lathe([(0.0012, -0.007), (0.0052, -0.004), (0.0066, 0.0), (0.0052, 0.004), (0.0012, 0.007)], 'iron', 8, (x + bend * 0.016, y + tip[1] * k, z + tip[2] * k))
    for q in (-0.026, 0.026):
        s.box((x - 0.0035, y + q * k - 0.0035, z + 0.004), (x + 0.0035, y + q * k + 0.0035, z + 0.0056), 'iron', 0.001)


def build_rack():
    """Origin: the middle of its back, at the height of the hooks."""
    s = Shape("rack", ['dx', 'dz', 'iron'])
    s.box((-0.43, -0.065, 0.0), (0.43, 0.065, 0.018), 'dx', 0.004)
    s.box((-0.45, 0.115, 0.0), (0.45, 0.131, 0.20), 'dx', 0.003)
    for x in (-0.36, 0.36):
        s.loft([[V(x + q, y, z) for z, y in ((0.0, -0.03), (0.018, -0.03), (0.03, 0.05), (0.10, 0.098), (0.17, 0.104), (0.17, 0.116), (0.0, 0.116))] for q in (-0.008, 0.008)], 'dz')
    for k, x in enumerate((-0.27, -0.09, 0.09, 0.27)):
        hook(s, x, 0.0, 0.018, 1.0, (0, 0.4, 0, -1.5)[k])
    return s.finish(M, 40)


def build_low_hook():
    s = Shape("low_hook", ['blue', 'iron'])
    s.loft([kit.rounded(-0.055 + o, -0.06 + o, 0.055 - o, 0.06 - o, 0.03, z, 5) for o, z in ((0.0, 0.0), (0.0, 0.010), (0.004, 0.014))], 'blue')
    hook(s, 0.0, 0.0, 0.014, 0.72)
    return s.finish(M, 40)


pieces = [build_table(), build_chair("chair_a", 1.0, False), build_chair("chair_b", 2.0, True), build_dresser(), build_door("door_l", False), build_door("door_r", True),
          build_glazed("glazed_l", False), build_glazed("glazed_r", True), build_drawer(), build_rack(), build_low_hook()]
kit.unwrap(pieces, {"table": 0.8, "chair_a": 1.15, "chair_b": 1.15, "dresser": 0.82, "drawer": 1.1, "low_hook": 1.3}, 0.0022, 50)
kit.bake(pieces, os.path.join(OUT, "wood"), 512 if "--draft" in ARGS else 1024, 12, arm=1024)
kit.export(pieces, os.path.join(OUT, "wood.glb"))
if LOOK:
    kit.baked_look(pieces, os.path.join(OUT, "wood"))
    spots = {"table": (0, 0, -0.2), "chair_a": (0.35, 0, 0.62), "chair_b": (-0.75, 0, 0.55), "dresser": (1.75, 0, -0.5), "drawer": (1.2, 0, 0.45), "rack": (-0.95, 1.55, -0.9), "low_hook": (-0.95, 0.98, -0.9),
             "door_l": (1.75 - 0.605, 0.104, -0.5 + FACE), "glazed_l": (1.75 - 0.6, 1.132, -0.5 - DL / 2 + DU), "door_r": (1.75 + 0.605, 0.104, -0.5 + FACE), "glazed_r": (1.75 + 0.6, 1.132, -0.5 - DL / 2 + DU)}
    for o in pieces:
        o.location = V(*spots[o.name])
        if o.name.endswith("_r"):
            o.rotation_euler = (0, 0, math.pi)
        if o.name == "glazed_l":
            o.rotation_euler = (0, 0, -0.5)
    pieces[1].rotation_euler = (0, 0, 2.7)
    kit.floor()
    kit.look(os.path.join(LOOK, "wood_a.jpg"), (0.6, 1.5, 2.6), (0.6, 0.75, 0), 24, (960, 640), 24)
    kit.look(os.path.join(LOOK, "wood_b.jpg"), (1.35, 1.1, 0.75), (1.7, 0.85, -0.4), 30, (640, 640), 24)
    kit.look(os.path.join(LOOK, "wood_c.jpg"), (-0.45, 0.85, 1.25), (-0.72, 0.55, 0.5), 36, (640, 640), 24)
