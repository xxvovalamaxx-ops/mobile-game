"""Everything in the kitchen and the storeroom that is not the fridge.

  blender -b --factory-startup -P tools/models/build_kitchenware.py -- [--draft] [--only units|furniture|ware] [--preview DIR]

Three sets, each one GLB of loose pieces sharing one 1k atlas, so a whole room of
them is a single draw call:
  units: cupboard doors, the drawer front, sink, wall tap, dish rack, lamp, hooks
  furniture: the formica table, a tube-steel chair, the dresser
  ware:  crockery, kettle, tins, jars, cartons, dust sheets, the calendar
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy                                                        # noqa: E402
import kitchen_kit as kit                                         # noqa: E402
from kitchen_kit import Shape, V, material, rounded               # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DRAFT = "--draft" in ARGS
ONLY = ARGS[ARGS.index("--only") + 1] if "--only" in ARGS else ""
PREVIEW = ARGS[ARGS.index("--preview") + 1] if "--preview" in ARGS else ""
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "assets", "models", "own", "kitchenware")
os.makedirs(OUT, exist_ok=True)
SIZE, SPP = (512, 8) if DRAFT else (1024, 32)

kit.reset()
rng = random.Random(1047)

# ---------------------------------------------------------------- materials


def painted(off, wet=0.16, sideways=False, base=(0.40, 0.42, 0.33)):
    """Brush paint on wood: crazed, chipped off every edge, swollen at the foot."""
    def recipe(g):
        s = (0.5, 3.2, 3.2) if sideways else (3.2, 0.5, 3.2)
        grain = g.wide(g.noise(24, 5, 0.6, stretch=(0.12, 2.2, 2.2) if sideways else (2.2, 0.12, 2.2), offset=off))
        flake = g.wide(g.noise(6.0, 7, 0.66, stretch=s, offset=off + 3))
        patch = g.wide(g.noise(2.6, 3, offset=off + 9))
        foot = 1.0 - g.step(g.y, 0.0, wet)
        field = g.edge(0.011) * 0.4 + flake * 0.47 + patch * 0.24 + foot * 0.26 + grain * 0.05
        bare = g.step(field, 0.6, 0.635)
        rim = g.step(field, 0.53, 0.6) * (1.0 - bare)
        craze = 1.0 - g.step(g.cells(38, 'DISTANCE_TO_EDGE', off), 0.0, 0.05)
        dirt = g.wide(g.noise(4.5, 7, 0.65, offset=off + 14))
        runs = g.step(g.wide(g.noise(2.4, 5, stretch=(9, 0.4, 9), offset=off + 5)) + patch * 0.25, 0.72, 1.15)
        col = g.shade(g.mix(patch * 0.6, base, (0.36, 0.34, 0.2)), 0.55 + dirt * 0.45)
        col = g.mix(rim * 0.5, col, (0.45, 0.43, 0.34))
        col = g.mix(craze * 0.35 * patch, col, (0.08, 0.07, 0.045))
        col = g.mix(runs * 0.55, col, (0.09, 0.07, 0.035))
        col = g.mix(g.math('MINIMUM', g.crease(0.045) * 1.0 + foot * 0.45, 0.88), col, (0.035, 0.032, 0.018))
        wood = g.shade(g.mix(grain, (0.05, 0.03, 0.017), (0.16, 0.105, 0.06)), 0.55 + dirt * 0.6)
        return dict(color=g.mix(bare, col, wood), rough=g.lerp(bare, 0.42 + dirt * 0.35, 0.95),
                    height=(1.0 - bare) * 0.0011 + rim * 0.0006 - craze * 0.0003 + grain * bare * 0.0009)
    return recipe


def rust(g):
    a, f = g.wide(g.noise(20, 6, 0.65)), g.wide(g.noise(90, 3))
    good = g.step(a, 0.62, 0.8)
    return dict(color=g.mix(good, g.mix(f, (0.035, 0.015, 0.008), (0.17, 0.06, 0.02)), (0.3, 0.29, 0.25)),
                rough=g.lerp(good, 0.9, 0.3), metal=0.2 + good * 0.65, height=a * 0.0008)


def steel(g):
    dirt = g.wide(g.noise(9, 7, 0.65))
    lime = g.step(g.wide(g.noise(14, 7, 0.7, offset=5)) + g.crease(0.06) * 0.5, 0.72, 1.0)
    pit = g.step(g.wide(g.noise(55, 4, 0.7, offset=9)) + g.crease(0.03) * 0.25, 0.93, 1.05)
    deep = g.step(-1.0 * g.y + g.noise(8, 4) * 0.05, 0.125, 0.16)
    ribs = g.step(g.x, 0.33, 0.36) * g.step(g.y, -0.03, -0.012)
    wave = g.sin(g.z * (math.tau / 0.036))
    col = g.mix(dirt, (0.2, 0.2, 0.18), (0.36, 0.36, 0.33))
    col = g.mix(lime * 0.6, col, (0.34, 0.32, 0.25))
    col = g.mix(pit, col, (0.1, 0.042, 0.016))
    col = g.mix(deep * 0.92, col, (0.018, 0.017, 0.008))
    return dict(color=col, rough=g.min(0.24 + dirt * 0.22 + lime * 0.3 + pit * 0.4, 0.95), metal=0.85 - 0.6 * g.max(pit, lime, deep),
                height=ribs * wave * 0.0022 + lime * 0.0004)


def enamelware(base, off):
    def recipe(g):
        chip = g.step(g.edge(0.0025) * 0.4 + g.wide(g.noise(17, 6, 0.7, offset=off)) * 0.62, 0.72, 0.76)
        dirt = g.wide(g.noise(10, 6, 0.65, offset=off + 4))
        dust = g.step(g.up, 0.2, 0.95) * 0.55
        col = g.mix(g.math('MINIMUM', g.crease(0.03) * 0.8 + dirt * 0.3, 0.9), base, (0.06, 0.05, 0.03))
        col = g.mix(dust, col, (0.17, 0.15, 0.11))
        rst = g.mix(g.wide(g.noise(70, 3)), (0.025, 0.012, 0.008), (0.15, 0.055, 0.02))
        return dict(color=g.mix(chip, col, rst), rough=g.max(0.2 + dirt * 0.25, g.max(dust, chip) * 0.9), height=(1.0 - chip) * 0.0006)
    return recipe


def labelled(word, off):
    def recipe(g):
        r = enamelware((0.42, 0.36, 0.22), 30.0 + off)(g)
        lab = g.image(labels[word], (g.x + 0.055) / 0.11, (g.y - 0.02) / 0.10)
        front = g.step(g.z, 0.02, 0.03)
        fade = g.step(g.wide(g.noise(24, 5, offset=off)), 0.15, 0.6)
        r['color'] = g.mix(Val_dark(g, lab) * front * (0.45 + fade * 0.5), r['color'], (0.05, 0.02, 0.015))
        return r
    return recipe


def Val_dark(g, col):
    n = g.node('ShaderNodeSeparateColor')
    g.put(n.inputs[0], col)
    return (1.0 - g.step(kit.Val(g, n.outputs[0]), 0.1, 0.4)) * col.alpha


def preserve(inside, off, level=0.7, height=0.17):
    """A glass jar painted as if it were see-through: what is left in it, the
    empty top, and the dust on its shoulders."""
    def recipe(g):
        fill = 1.0 - g.step(g.y / height + g.noise(18, 3, offset=off) * 0.12, level + 0.03, level + 0.06)
        lumps = g.wide(g.cells(34, offset=off))
        murk = g.wide(g.noise(16, 5, offset=off))
        col = g.mix(fill, g.mix(murk, (0.035, 0.045, 0.035), (0.11, 0.12, 0.09)), g.shade(inside, 0.35 + lumps * 0.5 + murk * 0.5))
        dust = g.math('MINIMUM', g.step(g.up, -0.1, 0.9) + g.wide(g.noise(12, 6, 0.7, offset=off + 7)) * 0.3, 1.0)
        col = g.mix(dust * 0.55, col, (0.17, 0.15, 0.105))
        return dict(color=col, rough=0.07 + dust * 0.75, metal=0.0)
    return recipe


def lid(g):
    r = rust(g)
    r['color'] = g.mix(g.step(g.up, 0.4, 0.9) * 0.4, r['color'], (0.2, 0.17, 0.12))
    return r


def carton(off):
    def recipe(g):
        wet = 1.0 - g.step(g.y + g.noise(5, 5, offset=off) * 0.2, 0.13, 0.2)
        line = g.step(g.y + g.noise(5, 5, offset=off) * 0.2, 0.165, 0.19) * wet
        a = g.wide(g.noise(7, 7, 0.62, offset=off))
        mould = g.step(g.wide(g.noise(15, 7, 0.7, offset=off + 6)) + wet * 0.35, 0.85, 1.05)
        col = g.shade(g.mix(a, (0.25, 0.17, 0.095), (0.36, 0.27, 0.17)), 0.62 + a * 0.3)
        tape = (1.0 - g.step(g.abs(g.x), 0.024, 0.026)) * g.step(g.noise(11, 4, offset=off + 2), 0.42, 0.46)
        col = g.mix(tape * 0.6, col, (0.2, 0.12, 0.045))
        word = g.image(stencil, (g.x + 0.15) / 0.3, (g.y - 0.08 - off * 0.0) / 0.15)
        col = g.mix(Val_dark(g, word) * g.step(g.z, 0.08, 0.1) * 0.75, col, (0.04, 0.032, 0.028))
        col = g.mix(wet * 0.6, col, (0.07, 0.045, 0.024))
        col = g.mix(line * 0.55, col, (0.03, 0.02, 0.011))
        col = g.mix(g.math('MINIMUM', mould * 0.7 + g.crease(0.05) * 0.8, 0.92), col, (0.03, 0.03, 0.019))
        col = g.mix(g.step(g.up, 0.5, 0.95) * 0.35, col, (0.26, 0.24, 0.18))
        return dict(color=col, rough=0.95 - tape * 0.35, height=a * 0.003 + g.edge(0.006) * -0.0008)
    return recipe


def linen(g):
    a = g.wide(g.noise(3.2, 7, 0.62))
    weave = g.noise(130, 2)
    stain = g.step(g.wide(g.noise(2.4, 6, 0.6, offset=12)), 0.55, 0.62)
    ring = stain * (1.0 - g.step(g.wide(g.noise(2.4, 6, 0.6, offset=12)), 0.62, 0.74))
    spots = g.step(g.wide(g.noise(26, 6, 0.7, offset=3)) + (1.0 - g.step(g.y, 0.0, 0.3)) * 0.2, 0.86, 1.0)
    col = g.shade(g.mix(a, (0.24, 0.225, 0.18), (0.4, 0.385, 0.32)), 0.75 + weave * 0.4)
    col = g.mix(stain * 0.4, col, (0.2, 0.14, 0.07))
    col = g.mix(ring * 0.45, col, (0.11, 0.07, 0.03))
    col = g.mix(g.math('MINIMUM', spots * 0.55 + g.crease(0.09) * 0.75, 0.9), col, (0.05, 0.045, 0.03))
    return dict(color=col, rough=0.98, height=weave * 0.0006 + g.noise(20, 5) * 0.004)


def news(g):
    lines = g.step(g.sin(g.y * (math.tau / 0.006) + g.noise(9) * 6.0), -0.2, 0.6)
    a = g.wide(g.noise(9, 6))
    col = g.shade(g.mix(a, (0.17, 0.13, 0.075), (0.3, 0.25, 0.16)), 0.55 + lines * 0.45)
    return dict(color=g.mix(g.crease(0.03) * 0.7, col, (0.04, 0.03, 0.018)), rough=0.97, height=lines * 0.001)


def wax(g):
    a = g.wide(g.noise(25, 5))
    col = g.mix(a, (0.34, 0.29, 0.18), (0.2, 0.17, 0.1))
    return dict(color=g.mix(g.step(g.up, 0.6, 1.0) * 0.5, col, (0.06, 0.05, 0.03)), rough=0.5 + a * 0.3)


def clay(g):
    a, m = g.wide(g.noise(14, 6)), g.step(g.wide(g.noise(8, 6, offset=4)), 0.55, 0.75)
    col = g.mix(a, (0.17, 0.065, 0.034), (0.26, 0.12, 0.07))
    return dict(color=g.mix(m * 0.75, col, (0.06, 0.075, 0.03)), rough=0.95, height=a * 0.0008)


def soil(g):
    a = g.wide(g.noise(40, 5, 0.7))
    return dict(color=g.mix(a, (0.012, 0.009, 0.006), (0.05, 0.036, 0.022)), rough=1.0, height=a * 0.004)


def tube(g):
    """Chromed tube: bright where hands kept it so, rust freckles and rusty feet."""
    a, f = g.wide(g.noise(26, 6, 0.65)), g.wide(g.noise(95, 3))
    foot = 1.0 - g.step(g.y, 0.0, 0.2)
    bad = g.step(a * 0.75 + f * 0.2 + foot * 0.5, 0.68, 0.8)
    col = g.mix(a, (0.4, 0.4, 0.37), (0.24, 0.235, 0.2))
    return dict(color=g.mix(bad, col, g.mix(f, (0.035, 0.015, 0.008), (0.15, 0.055, 0.02))), rough=g.lerp(bad, 0.2 + a * 0.25, 0.9),
                metal=0.88 - bad * 0.7, height=bad * 0.0004)


def ply(g):
    """Varnished beech ply: the varnish has gone milky, the edge is opening up."""
    grain = g.wide(g.noise(20, 5, 0.6, stretch=(0.15, 1, 3.5)))
    a = g.wide(g.noise(5, 6, 0.6, offset=4))
    worn = g.step(g.edge(0.012) * 0.5 + g.wide(g.noise(9, 7, 0.68, offset=9)) * 0.6, 0.66, 0.74)
    dust = g.step(g.up, 0.5, 1.0) * (0.12 + a * 0.42)
    col = g.shade(g.mix(grain, (0.1, 0.043, 0.018), (0.2, 0.1, 0.045)), 0.6 + a * 0.5)
    col = g.mix(worn, col, (0.17, 0.125, 0.08))
    col = g.mix(g.crease(0.03) * 0.8, col, (0.025, 0.015, 0.008))
    return dict(color=g.mix(dust, col, (0.21, 0.185, 0.14)), rough=g.max(0.32 + a * 0.2, g.max(worn, dust) * 0.95), height=grain * 0.0002 - worn * 0.0005)


MUG, DISH = (0.13, 0.13), (-0.27, 0.2)       # where things stood on the table


def formica(g):
    """Pale laminate under half a century of dust. The rings are from mugs, the
    clean smear is where a sleeve went across it."""
    fleck = g.wide(g.noise(70, 3, 0.6))
    a = g.wide(g.noise(4, 7, 0.65))
    b = g.wide(g.noise(12, 7, 0.68, offset=6))
    col = g.mix(fleck * 0.5, (0.43, 0.41, 0.34), (0.3, 0.29, 0.24))
    for rx, rz, rr in ((MUG[0] + 0.03, MUG[1] - 0.02, 0.041), (-0.05, -0.2, 0.041), (0.42, 0.05, 0.04), (0.47, 0.085, 0.041)):
        dist = g.math('SQRT', (g.x - rx) * (g.x - rx) + (g.z - rz) * (g.z - rz))
        ring = (1.0 - g.step(g.abs(dist - rr), 0.001, 0.0045)) * g.step(b, 0.1, 0.5)
        col = g.mix(ring * 0.9, col, (0.06, 0.03, 0.012))
    lifted = g.step(g.edge(0.012) * 0.6 + g.wide(g.noise(7, 6, 0.65, offset=15)) * 0.5, 0.86, 0.9)
    col = g.mix(g.step(a + b * 0.3, 0.5, 1.0) * 0.8, col, (0.13, 0.095, 0.05))
    spill = g.step(g.wide(g.noise(3.1, 6, 0.62, offset=27)), 0.62, 0.66)       # something ran out of a cup and dried
    col = g.mix(spill * 0.7, col, (0.075, 0.045, 0.02))
    dust = 0.12 + g.step(b * 0.6 + a * 0.5, 0.2, 0.9) * 0.55
    col = g.mix(dust, col, (0.25, 0.225, 0.17))
    return dict(color=g.mix(lifted, col, (0.06, 0.04, 0.024)), rough=g.max(0.35 + dust * 0.75, lifted * 0.95), height=lifted * -0.0008 + b * 0.0003)


def pane(g):
    """Ribbed glass in the dresser, seen as what it is now: grey dust and a dark behind it."""
    a = g.wide(g.noise(8, 7, 0.68))
    wave = g.sin(g.x * (math.tau / 0.016))
    wipe = g.step(g.wide(g.noise(3, 5, stretch=(1, 0.5, 1), offset=5)), 0.55, 0.8)
    col = g.mix(a * 0.7 + 0.1, (0.02, 0.024, 0.02), (0.15, 0.145, 0.11))
    return dict(color=g.mix(wipe * 0.7, col, (0.018, 0.022, 0.018)), rough=0.14 + a * 0.5 * (1.0 - wipe), height=wave * 0.0012)


def shade_green(g):
    r = enamelware((0.05, 0.075, 0.035), 61.0)(g)
    inner = g.step(-1.0 * g.up, 0.0, 0.2)
    r['color'] = g.mix(inner, r['color'], g.mix(g.wide(g.noise(9, 6)), (0.33, 0.31, 0.23), (0.14, 0.09, 0.04)))
    return r


def print_page(g):
    u, v = (g.x + 0.135) / 0.27, (g.y + 0.39) / 0.39
    a = g.wide(g.noise(9, 6, 0.6))
    col = g.shade(g.image(calendar, u, v), 0.5 + a * 0.5)
    low = 1.0 - g.step(v + a * 0.2, 0.12, 0.3)
    return dict(color=g.mix(low * 0.75, col, (0.12, 0.075, 0.034)), rough=0.95, height=a * 0.0015)


# ---------------------------------------------------------------- units


def build_units():
    mats = {n: material(n, f) for n, f in dict(
        paint_a=painted(0.0), paint_b=painted(40.0, 0.22), paint_c=painted(83.0, 0.34), paint_d=painted(120.0, 0.05, True),
        rust=rust, steel=steel, shade=shade_green, bulb=pane).items()}
    obs = []
    for name, paint, w, h in (("door_a", "paint_a", 0.56, 0.68), ("door_b", "paint_b", 0.56, 0.68), ("door_c", "paint_c", 0.56, 0.68), ("drawer", "paint_d", 0.85, 0.3)):
        s = Shape(name, [paint, "rust"])
        # Origin on the lower left corner of the back: that is the hinge side.
        rail = 0.075 if h > 0.4 else 0.045
        steps = [(0.0, 0.0), (0.0, 0.014), (0.004, 0.018), (rail, 0.018), (rail + 0.005, 0.006), (rail + 0.012, 0.005)]
        s.loft([rounded(i, i, w - i, h - i, 0.0015, z, 1) for i, z in steps], paint, cap0=False)
        if h > 0.4:
            for hy in (0.09, h - 0.13):        # hinges
                s.box((-0.004, hy, 0.012), (0.03, hy + 0.045, 0.0205), "rust")
            grip = [(w - 0.036, h * 0.62, 0.016), (w - 0.036, h * 0.62, 0.042), (w - 0.036, h * 0.78, 0.042), (w - 0.036, h * 0.78, 0.016)]
        else:
            grip = [(w * 0.4, h * 0.53, 0.012), (w * 0.4, h * 0.53, 0.042), (w * 0.6, h * 0.53, 0.042), (w * 0.6, h * 0.53, 0.012)]
        s.tube(grip, 0.0062, "rust", 6)
        obs.append(s.finish(mats, 30))
    # Sink: origin in the middle of the bowl, level with the worktop.
    s = Shape("sink", ["steel", "rust"])

    def ring(i, y, r):
        return [V(p.x, y, p.z) for p in rounded(-0.275 + i, -0.2 + i, 0.275 - i, 0.2 - i, r, 0, 4)]
    s.loft([ring(i, y, r) for i, y, r in ((-0.012, 0.004, 0.066), (0.0, 0.004, 0.06), (0.008, -0.002, 0.058), (0.014, -0.02, 0.055), (0.02, -0.14, 0.05),
                                          (0.032, -0.16, 0.045), (0.06, -0.168, 0.03), (0.17, -0.171, 0.02))], "steel", False)
    s.lathe([(0.034, -0.169), (0.03, -0.166), (0.022, -0.168), (0.0, -0.169)], "rust", 10)
    # Its rim, as four strips round the hole, and the draining board.
    for lo, hi in (((-0.335, -0.006, -0.27), (0.335, 0.004, -0.19)), ((-0.335, -0.006, 0.19), (0.335, 0.004, 0.27)),
                   ((-0.335, -0.006, -0.19), (-0.262, 0.004, 0.19)), ((0.262, -0.006, -0.19), (0.335, 0.004, 0.19))):
        s.box(lo, hi, "steel")
    s.box((0.335, -0.006, -0.27), (0.9, 0.004, 0.27), "steel")
    s.box((0.335, 0.004, -0.27), (0.9, 0.012, -0.258), "steel")
    s.box((-0.335, 0.004, -0.27), (0.9, 0.05, -0.262), "steel")
    obs.append(s.finish(mats, 38, False))
    # Tap: a mixer on the wall, origin where it meets the tiles, one handle gone.
    s = Shape("tap", ["steel", "rust"])
    for sx in (-0.075, 0.075):
        s.tube([(sx, 0, 0), (sx, 0, 0.012)], 0.026, "steel", 9, 1.0, (0, 1, 0))
        s.tube([(sx, 0, 0.01), (sx, 0, 0.062)], 0.0125, "steel", 7)
        s.tube([(sx, -0.02, 0.062), (sx, 0.045, 0.062)], [0.018, 0.015], "steel", 8, 1.0, (1, 0, 0))
    s.tube([(-0.075, 0, 0.062), (0.075, 0, 0.062)], 0.0135, "steel", 8)
    s.tube([(-0.075, 0.04, 0.062), (-0.075, 0.075, 0.062)], 0.006, "rust", 6, 1.0, (1, 0, 0))
    s.tube([(0.075, 0.04, 0.062), (0.075, 0.07, 0.062)], 0.008, "rust", 6, 1.0, (1, 0, 0))
    s.tube([(0.038, 0.072, 0.062), (0.112, 0.072, 0.062)], [0.0075, 0.0075], "steel", 6)
    s.tube([(0.075, 0.072, 0.025), (0.075, 0.072, 0.099)], [0.0075, 0.0075], "steel", 6)
    s.tube([(0, 0.0, 0.062), (0, 0.11, 0.066), (0, 0.17, 0.085), (0, 0.195, 0.13), (0, 0.185, 0.185), (0, 0.15, 0.212), (0, 0.115, 0.216)],
           [0.0115] * 6 + [0.0135], "steel", 8, 1.0, (1, 0, 0))
    obs.append(s.finish(mats, 45))
    # Dish rack: bent wire, still holding the washing-up.
    s = Shape("rack", ["rust"])
    for y, k in ((0.012, 0.0), (0.115, 0.018)):
        x, z = 0.2 + k, 0.14 + k
        s.tube([(-x, y, -z), (x, y, -z), (x, y, z), (-x, y, z), (-x, y, -z)], 0.0035, "rust", 4, 1.0, (0, 1, 0))
    for i in range(12):
        x = -0.187 + i * 0.034
        s.tube([(x * 1.09, 0.115, -0.158), (x, 0.012, -0.14), (x, 0.012, 0.14), (x * 1.09, 0.115, 0.158)], 0.0022, "rust", 3, 1.0, (1, 0, 0), False)
    for i in range(4):
        z = -0.1 + i * 0.066
        for sx in (-1, 1):
            s.tube([(sx * 0.2, 0.012, z), (sx * 0.218, 0.115, z * 1.12)], 0.0022, "rust", 3, 1.0, (0, 0, 1), False)
    obs.append(s.finish(mats, 60))
    # Pendant: origin at the ceiling rose end of the shade, where the flex goes in.
    s = Shape("pendant", ["shade", "rust", "bulb"])
    s.lathe([(0.012, 0.0), (0.02, -0.004), (0.024, -0.05), (0.036, -0.06), (0.042, -0.1), (0.075, -0.125), (0.15, -0.165), (0.205, -0.225), (0.21, -0.24),
             (0.202, -0.232), (0.146, -0.172), (0.07, -0.135), (0.03, -0.125), (0.0, -0.124)], "shade", 24)
    s.lathe([(0.016, -0.12), (0.016, -0.155), (0.013, -0.158), (0.034, -0.2), (0.032, -0.222), (0.016, -0.237), (0.0, -0.24)], "bulb", 10,
            mats=["rust", "rust", "bulb", "bulb", "bulb", "bulb"])
    obs.append(s.finish(mats, 40))
    s = Shape("hooks", ["paint_a", "rust"])   # a rail, origin in the middle of its back
    s.box((-0.31, -0.04, 0), (0.31, 0.04, 0.018), "paint_a", 0.004)
    for i in range(4):
        x = -0.225 + i * 0.15
        s.box((x - 0.011, -0.028, 0.017), (x + 0.011, 0.028, 0.021), "rust")
        s.tube([(x, 0.0, 0.018), (x, -0.012, 0.045), (x, -0.004, 0.066), (x, 0.016, 0.07)], [0.0055, 0.005, 0.0045, 0.0065], "rust", 5, 1.0, (1, 0, 0))
        s.tube([(x, 0.012, 0.018), (x, 0.04, 0.05), (x, 0.062, 0.056)], [0.005, 0.0045, 0.0065], "rust", 5, 1.0, (1, 0, 0))
    obs.append(s.finish(mats, 45))
    kit.unwrap(obs, {"tap": 1.5, "sink": 0.9, "pendant": 0.9, "door_a": 1.15, "door_b": 1.15, "door_c": 1.15}, 0.005, 50)
    return obs


def build_furniture():
    mats = {n: material(n, f) for n, f in dict(tube=tube, ply=ply, formica=formica, pane=pane, rust=rust,
                                               paint=painted(200.0, 0.2, False, (0.42, 0.41, 0.31))).items()}
    obs = []
    # Table: laminate on board, a ribbed metal edge, four tapered steel legs.
    s = Shape("table", ["formica", "tube", "ply", "rust"])

    def slab(i, y, r=0.07):
        return [V(p.x, y, p.z) for p in rounded(-0.75 + i, -0.45 + i, 0.75 - i, 0.45 - i, r - i, 0, 4)]
    s.loft([slab(0.03, 0.722), slab(0.004, 0.722), slab(0.0, 0.7245), slab(0.0, 0.732), slab(0.004, 0.7345), slab(0.0, 0.737), slab(0.0, 0.745),
            slab(0.004, 0.7475), slab(0.0, 0.75), slab(0.001, 0.7575), slab(0.006, 0.76)], "tube", False, False)
    s.loft([slab(0.006, 0.76), slab(0.02, 0.76)], "formica", False, True)
    s.loft([slab(0.03, 0.722)], "ply", True, False)
    s.box((-0.62, 0.665, -0.33), (0.62, 0.722, -0.315), "tube")
    s.box((-0.62, 0.665, 0.315), (0.62, 0.722, 0.33), "tube")
    s.box((-0.62, 0.665, -0.33), (-0.605, 0.722, 0.33), "tube")
    s.box((0.605, 0.665, -0.33), (0.62, 0.722, 0.33), "tube")
    for lx in (-1, 1):
        for lz in (-1, 1):
            s.tube([(lx * 0.62, 0.722, lz * 0.325), (lx * 0.665, 0.02, lz * 0.37)], [0.021, 0.013], "tube", 8, 1.0, (1, 0, 0))
            s.lathe([(0.017, 0.0), (0.019, 0.004), (0.017, 0.03)], "rust", 8, (lx * 0.666, 0, lz * 0.371))
    obs.append(s.finish(mats, 35, True, True))
    # Chair: bent tube, two pieces of moulded ply.
    s = Shape("chair", ["tube", "ply", "rust"])
    for lx in (-1, 1):
        s.tube([(lx * 0.19, 0.012, 0.2), (lx * 0.178, 0.4, 0.165), (lx * 0.172, 0.435, 0.13), (lx * 0.17, 0.44, -0.13), (lx * 0.17, 0.46, -0.17),
                (lx * 0.165, 0.62, -0.2), (lx * 0.155, 0.83, -0.245)], 0.0115, "tube", 7, 1.0, (1, 0, 0))
        s.tube([(lx * 0.17, 0.44, -0.08), (lx * 0.18, 0.4, -0.13), (lx * 0.195, 0.012, -0.235)], 0.0115, "tube", 7, 1.0, (1, 0, 0))
        for z, x in ((0.2, 0.19), (-0.235, 0.195)):
            s.lathe([(0.015, 0.0), (0.015, 0.022)], "rust", 7, (lx * x, 0, z))
    s.tube([(-0.17, 0.428, 0.1), (0.17, 0.428, 0.1)], 0.009, "tube", 6)
    s.tube([(-0.17, 0.428, -0.1), (0.17, 0.428, -0.1)], 0.009, "tube", 6)

    def sheet(x0, x1, rows, thick, corner):
        """Ply bent across its width; rows are (y, z, edge narrowing)."""
        cols = 7
        faces = []
        for side in (0, 1):
            ring = []
            for y, z, n in rows:
                line = []
                for i in range(cols):
                    t = -1 + 2 * i / (cols - 1)
                    bend = corner * t * t
                    flat = abs(rows[-1][0] - rows[0][0]) < 0.1
                    line.append(V(t * (x1 - x0) * 0.5 * n, y + (bend if flat else 0) - (thick if flat and side else 0), z + (0 if flat else bend + (thick if side else 0))))
                ring.append([s.bm.verts.new(p) for p in line])
            faces.append(ring)
        top, low = faces
        m = len(rows)
        for j in range(m - 1):
            for i in range(cols - 1):
                s.face([top[j][i], top[j][i + 1], top[j + 1][i + 1], top[j + 1][i]], "ply")
                s.face([low[j][i], low[j + 1][i], low[j + 1][i + 1], low[j][i + 1]], "ply")
        rim = [(0, i) for i in range(cols)] + [(j, cols - 1) for j in range(1, m)] + [(m - 1, i) for i in range(cols - 2, -1, -1)] + [(j, 0) for j in range(m - 2, 0, -1)]
        for (a, b), (c, e) in zip(rim, rim[1:] + rim[:1]):
            s.face([top[a][b], low[a][b], low[c][e], top[c][e]], "ply")
    sheet(-0.2, 0.2, [(0.449, 0.215, 0.86), (0.459, 0.2, 0.95), (0.463, 0.1, 1.0), (0.46, -0.05, 1.0), (0.463, -0.165, 0.95), (0.466, -0.18, 0.86)], 0.011, 0.012)
    sheet(-0.19, 0.19, [(0.645, -0.21, 0.84), (0.66, -0.212, 0.95), (0.74, -0.23, 1.0), (0.835, -0.252, 0.95), (0.85, -0.255, 0.84)], 0.01, 0.028)
    obs.append(s.finish(mats, 35))
    # Dresser: drawers and doors below, glass above. Origin at the floor, middle of its back.
    s = Shape("dresser", ["paint", "pane", "rust", "ply"])
    s.box((-0.56, 0.06, 0.0), (0.56, 0.87, 0.42), "paint", 0.004)
    s.box((-0.53, 0.0, 0.02), (0.53, 0.06, 0.38), "paint")
    s.box((-0.6, 0.87, 0.0), (0.6, 0.9, 0.46), "ply", 0.006)
    for sx in (-1, 1):
        x0, x1 = (-0.545, -0.008) if sx < 0 else (0.008, 0.545)
        for y0, y1, rail in ((0.72, 0.85, 0.028), (0.09, 0.705, 0.07)):
            z = 0.42
            s.loft([rounded(x0 + i, y0 + i, x1 - i, y1 - i, 0.0015, z + dz, 1) for i, dz in ((0, 0), (0, 0.014), (0.004, 0.018), (rail, 0.018), (rail + 0.005, 0.007), (rail + 0.012, 0.006))], "paint", cap0=False)
        kx = sx * 0.05
        s.lathe([(0.008, 0.0), (0.008, 0.012), (0.017, 0.02), (0.014, 0.027), (0.0, 0.03)], "rust", 8, (0, 0, 0))
        for v in s.bm.verts[-40:]:              # knobs turn about y: lay them over
            v.co = V(v.co.x + kx, 0.56 - (-v.co.y), 0.437 + v.co.z)
        mid = (x0 + x1) * 0.5
        s.tube([(mid - 0.045, 0.785, 0.42), (mid - 0.045, 0.785, 0.452), (mid + 0.045, 0.785, 0.452), (mid + 0.045, 0.785, 0.42)], 0.005, "rust", 5)
    # The open niche and the glazed top, hollow so the plates can be seen.
    for lo, hi in (((-0.56, 0.9, 0.0), (0.56, 1.98, 0.014)), ((-0.56, 0.9, 0.014), (-0.538, 1.98, 0.28)), ((0.538, 0.9, 0.014), (0.56, 1.98, 0.28)),
                   ((-0.538, 1.2, 0.014), (0.538, 1.222, 0.27)), ((-0.538, 1.58, 0.014), (0.538, 1.594, 0.24)), ((-0.56, 1.96, 0.0), (0.56, 1.98, 0.28))):
        s.box(lo, hi, "paint")
    s.box((-0.6, 1.98, 0.0), (0.6, 2.0, 0.32), "paint", 0.004)
    s.box((-0.585, 2.0, 0.0), (0.585, 2.03, 0.305), "paint", 0.004)

    def glazed(x0, x1, hinge, swing):
        spin = ((hinge, 0, 0.28), (0, 1, 0), swing)
        for lo, hi in (((x0, 1.225, 0.28), (x0 + 0.05, 1.955, 0.3)), ((x1 - 0.05, 1.225, 0.28), (x1, 1.955, 0.3)), ((x0 + 0.05, 1.225, 0.28), (x1 - 0.05, 1.285, 0.3)),
                       ((x0 + 0.05, 1.905, 0.28), (x1 - 0.05, 1.955, 0.3))):
            s.box(lo, hi, "paint", 0.0025, spin)
        s.box((x0 + 0.05, 1.285, 0.287), (x1 - 0.05, 1.905, 0.291), "pane", 0, spin)
        kx = x1 - 0.025 if hinge == x0 else x0 + 0.025
        s.box((kx - 0.008, 1.52, 0.299), (kx + 0.008, 1.545, 0.32), "rust", 0.003, spin)
    glazed(-0.545, -0.004, -0.545, 0.0)
    glazed(0.004, 0.545, 0.545, 0.75)           # this one never did stay shut
    obs.append(s.finish(mats, 35))
    kit.unwrap(obs, {"table": 1.0, "chair": 1.25, "dresser": 0.8}, 0.004, 50)
    return obs


# ---------------------------------------------------------------- ware


def flap(s, a, b, out, length, droop, mat):
    """One flap of a carton, folding out along the edge from a to b."""
    rings = []
    ox, oz = out
    for k in range(4):
        t = k / 3
        drop = droop * t * t * length
        reach = length * t * (1.0 - 0.25 * droop * t)
        up = 0.35 * length * t * (1.0 - t)
        rings.append([V(p[0] + ox * reach, p[1] + up - drop + h, p[2] + oz * reach) for p, h in ((a, 0), (b, 0), (b, 0.004), (a, 0.004))])
    s.loft(rings, mat)


def build_carton(name, mats, mat, w, d, h, sag, top):
    s = Shape(name, [mat])
    n = 4                                      # points along each side

    def ring(y, inset, bulge):
        out = []
        corners = [(-1, 1), (1, 1), (1, -1), (-1, -1)]
        for c in range(4):
            (ax, az), (bx, bz) = corners[c], corners[(c + 1) % 4]
            nx, nz = [(0, 1), (1, 0), (0, -1), (-1, 0)][c]
            for k in range(n):
                t = k / n
                b = bulge * math.sin(math.pi * t) * (0.6 + 0.8 * wob[c])
                x = (ax + (bx - ax) * t) * (w * 0.5 - inset) + nx * b
                z = (az + (bz - az) * t) * (d * 0.5 - inset) + nz * b
                dip = sag * (0.35 * wob[c] + 0.65 * wob[(c + 1) % 4]) * (y / h) ** 2 * 0.09
                out.append(V(x + lean[0] * y, y - dip, z + lean[1] * y))
        return out
    wob = [rng.random() for _ in range(4)]
    lean = (rng.uniform(-0.12, 0.12) * sag, rng.uniform(-0.1, 0.1) * sag)
    ys = [0.0, 0.12, 0.4, 0.75, 1.0]
    out = [ring(y * h, 0.0, sag * 0.045 * math.sin(math.pi * min(y * 1.15, 1.0))) for y in ys]
    if top == "open":
        inn = [ring(y * h, 0.004, sag * 0.045 * math.sin(math.pi * min(y * 1.15, 1.0))) for y in reversed(ys[1:])] + [ring(0.012, 0.004, 0.0)]
        s.loft(out + inn, mat)
        e = [out[-1][0], out[-1][n], out[-1][2 * n], out[-1][3 * n]]
        g = [(p.x, p.z, -p.y) for p in e]
        flap(s, g[0], g[1], (0, 1), d * 0.48, 1.1, mat)
        flap(s, g[1], g[2], (1, 0), d * 0.48, 0.25, mat)
        flap(s, g[2], g[3], (0, -1), d * 0.48, 0.5, mat)
        flap(s, g[3], g[0], (-1, 0), d * 0.48, 1.3, mat)
    else:
        dipped = [ring(h - sag * 0.02, w * 0.12, 0.0), ring(h - sag * 0.065, w * 0.26, 0.0)]
        s.loft(out + dipped, mat)
        # One flap that has let go of its tape.
        g = [(p.x, p.z + 0.002, -p.y) for p in (out[-1][0], out[-1][n])]
        flap(s, g[0], g[1], (0.1, -0.8), d * 0.45, -0.25, mat)
    return s.finish(mats, 35)


def drape(name, mats, w, d, at, turn, solids, frames, faces, pin=None, res=46):
    """Let a real sheet fall over some boxes and keep where it comes to rest."""
    sc = bpy.context.scene
    made = []
    for lo, hi in solids:
        bpy.ops.mesh.primitive_cube_add(size=1)
        c = bpy.context.object
        a, b = V(*lo), V(*hi)
        c.location = (a + b) * 0.5
        c.scale = [abs(b[i] - a[i]) for i in range(3)]
        bpy.ops.object.transform_apply(location=True, scale=True)
        bpy.ops.object.modifier_add(type='COLLISION')
        c.collision.thickness_outer = 0.008
        c.collision.cloth_friction = 25
        made.append(c)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=res, y_subdivisions=res, size=1)
    ob = bpy.context.object
    for v in ob.data.vertices:
        x, y = v.co.x * w, v.co.y * d
        c, s = math.cos(turn), math.sin(turn)
        v.co = V(at[0] + x * c - y * s, at[1] + rng.uniform(0, 0.012), at[2] - (x * s + y * c))
    mod = ob.modifiers.new("cloth", 'CLOTH')
    st = mod.settings
    st.quality, st.mass, st.air_damping = 8, 0.25, 2.0
    st.tension_stiffness = st.compression_stiffness = 12
    st.shear_stiffness, st.bending_stiffness = 6, 0.12
    mod.collision_settings.distance_min = 0.006
    mod.collision_settings.collision_quality = 4
    mod.collision_settings.use_self_collision = True
    mod.collision_settings.self_distance_min = 0.006
    if pin:
        group = ob.vertex_groups.new(name="pin")
        group.add([v.index for v in ob.data.vertices if pin(v.co.x, v.co.z, -v.co.y)], 1.0, 'REPLACE')
        st.vertex_group_mass = "pin"
    sc.frame_start, sc.frame_end = 1, frames
    mod.point_cache.frame_end = frames
    for f in range(1, frames + 1):
        sc.frame_set(f)
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    for c in made:
        bpy.data.objects.remove(c)
    sc.frame_set(1)
    out = bpy.data.objects.new(name, me)
    sc.collection.objects.link(out)
    dec = out.modifiers.new("d", 'DECIMATE')
    dec.ratio = min(1.0, faces / (len(me.polygons) * 2))
    kit.pick([out])
    bpy.ops.object.modifier_apply(modifier="d")
    tri = out.modifiers.new("t", 'TRIANGULATE')
    bpy.ops.object.modifier_apply(modifier=tri.name)
    me = out.data
    me.materials.clear()
    me.materials.append(mats["linen"])
    me.shade_smooth()
    up = sum(p.normal.z * p.area for p in me.polygons)
    if up < 0:
        me.flip_normals()
    return out


def build_ware():
    mats = {n: material(n, f) for n, f in dict(
        white=enamelware((0.42, 0.42, 0.36), 2.0), blue=enamelware((0.05, 0.1, 0.13), 14.0), china=enamelware((0.44, 0.42, 0.35), 50.0), salt=labelled("SALT", 0.0), tea=labelled("TEA", 9.0), sugar=labelled("SUGAR", 23.0),
        amber=preserve((0.36, 0.125, 0.018), 0.0, 0.78), dark=preserve((0.055, 0.028, 0.016), 20.0, 0.62), green=preserve((0.075, 0.08, 0.026), 44.0, 0.5, 0.12),
        lid=lid, rust=rust, carton_a=carton(0.0), carton_b=carton(31.0), carton_c=carton(77.0), linen=linen, news=news, wax=wax, clay=clay, soil=soil,
        page=print_page).items()}
    obs = []

    def done(s, angle=40):
        obs.append(s.finish(mats, angle))

    s = Shape("plates", ["china"])             # a stack, not quite straight
    prof = [(0.0, 0.0), (0.07, 0.0)]
    for k in range(5):
        y = k * 0.0085
        prof += [(0.118, y + 0.012), (0.12, y + 0.016), (0.106, y + 0.0165)]
    s.lathe(prof + [(0.075, 0.041), (0.0, 0.04)], "china", 18)
    done(s, 30)
    s = Shape("plate", ["china"])
    s.lathe([(0.0, 0.0), (0.068, 0.0), (0.118, 0.013), (0.12, 0.017), (0.08, 0.008), (0.0, 0.006)], "china", 18)
    done(s, 30)
    s = Shape("shard", ["china"])              # what is left of another
    s.lathe([(0.012, 0.0), (0.068, 0.0), (0.118, 0.013), (0.12, 0.017), (0.08, 0.008), (0.012, 0.006)], "china", 6, sweep=1.7)
    done(s, 30)
    s = Shape("bowl", ["blue"])
    s.lathe([(0.0, 0.004), (0.035, 0.0), (0.04, 0.008), (0.07, 0.035), (0.085, 0.066), (0.089, 0.068), (0.086, 0.063), (0.066, 0.034), (0.036, 0.014), (0.0, 0.012)], "blue", 16)
    done(s, 40)
    s = Shape("cup", ["white"])
    s.lathe([(0.0, 0.0), (0.032, 0.0), (0.038, 0.01), (0.04, 0.072), (0.043, 0.075), (0.037, 0.072), (0.034, 0.012), (0.0, 0.01)], "white", 14)
    s.tube([(0.038, 0.06, 0), (0.058, 0.06, 0), (0.066, 0.045, 0), (0.06, 0.026, 0), (0.037, 0.018, 0)], 0.0046, "white", 5, 0.6, (0, 0, 1), False)
    done(s, 45)
    s = Shape("kettle", ["white", "rust", "blue"])
    s.lathe([(0.0, 0.0), (0.088, 0.0), (0.1, 0.01), (0.106, 0.035), (0.1, 0.075), (0.08, 0.112), (0.056, 0.13), (0.052, 0.136), (0.056, 0.14), (0.04, 0.15), (0.012, 0.157), (0.0, 0.158)], "white", 20)
    s.lathe([(0.006, 0.155), (0.006, 0.166), (0.014, 0.172), (0.013, 0.182), (0.0, 0.187)], "blue", 8)
    s.tube([(0.08, 0.05, 0), (0.115, 0.075, 0), (0.132, 0.11, 0), (0.152, 0.138, 0), (0.163, 0.141, 0)], [0.026, 0.019, 0.013, 0.011, 0.011], "white", 9, 1.0, (0, 0, 1))
    s.tube([(0.07, 0.115, 0), (0.078, 0.2, 0), (0.05, 0.235, 0), (0.0, 0.246, 0), (-0.05, 0.235, 0), (-0.078, 0.2, 0), (-0.07, 0.115, 0)], [0.004, 0.004, 0.0075, 0.009, 0.0075, 0.004, 0.004], "rust", 6, 0.7, (0, 0, 1), False)
    done(s, 45)
    for word in ("salt", "tea", "sugar"):
        s = Shape("tin_" + word, [word, "lid"])
        s.lathe([(0.0, 0.0), (0.052, 0.0), (0.055, 0.004), (0.055, 0.128)], word, 14)
        s.lathe([(0.0565, 0.124), (0.0565, 0.142), (0.05, 0.148), (0.012, 0.15), (0.012, 0.162), (0.0, 0.164)], "lid", 14)
        done(s, 35)
    for name, mat, r, h in (("jar_amber", "amber", 0.048, 0.17), ("jar_dark", "dark", 0.048, 0.17), ("jar_green", "green", 0.04, 0.12)):
        s = Shape(name, [mat, "lid"])
        s.lathe([(0.0, 0.004), (r * 0.8, 0.0), (r, 0.008), (r, h * 0.68), (r * 0.93, h * 0.78), (r * 0.74, h * 0.86), (r * 0.74, h * 0.9)], mat, 14)
        s.lathe([(r * 0.8, h * 0.875), (r * 0.82, h * 0.985), (r * 0.74, h), (0.0, h * 0.995)], "lid", 14)
        done(s, 40)
    s = Shape("candles", ["wax", "soil"])      # they had the lamps, and each other
    s.lathe([(0.0, 0.0), (0.085, 0.0), (0.078, 0.005), (0.04, 0.008), (0.0, 0.009)], "wax", 14)
    for cx, cz, cr, ch in ((0.0, 0.0, 0.02, 0.075), (0.042, 0.02, 0.018, 0.034), (-0.034, 0.032, 0.019, 0.05), (-0.01, -0.044, 0.018, 0.022)):
        s.lathe([(cr * 1.5, 0.004), (cr * 1.05, 0.012), (cr, ch * 0.7), (cr * 1.06, ch), (cr * 0.7, ch - 0.006), (0.0, ch - 0.01)], "wax", 9, (cx, 0, cz))
        s.tube([(cx, ch - 0.012, cz), (cx + 0.002, ch + 0.008, cz)], 0.0016, "soil", 3)
    done(s, 50)
    s = Shape("fork", ["lid"])                 # lies along z, tines away from you
    s.box((-0.0045, 0.0, 0.0), (0.0045, 0.0025, 0.1), "lid")
    s.box((-0.0115, 0.0, -0.035), (0.0115, 0.0025, 0.002), "lid")
    for i in range(4):
        s.box((-0.0115 + i * 0.0063, 0.001, -0.08), (-0.0075 + i * 0.0063, 0.003, -0.034), "lid")
    done(s, 30)
    s = Shape("knife", ["lid", "soil"])
    s.box((-0.007, 0.0, 0.0), (0.007, 0.008, 0.095), "soil", 0.002)
    s.box((-0.008, 0.002, -0.115), (0.008, 0.004, 0.001), "lid")
    done(s, 30)
    s = Shape("towel", ["linen"])              # hung on a hook by its corner
    cols, rows = 6, 7
    grid = []
    for j in range(rows + 1):
        t = j / rows
        half = 0.012 + 0.14 * min(t * 1.6, 1.0) ** 0.7
        grid.append([s.bm.verts.new(V(-half + 2 * half * i / cols, -0.5 * t - 0.09 * t * abs(i / cols - 0.45), 0.03 + 0.024 * math.sin(i * 2.1 + 0.6 * t) * min(t * 3, 1.0)))
                     for i in range(cols + 1)])
    for j in range(rows):
        for i in range(cols):
            s.face([grid[j][i], grid[j + 1][i], grid[j + 1][i + 1], grid[j][i + 1]], "linen")
    obs.append(s.finish(mats, 80, False))
    s = Shape("flowerpot", ["clay", "soil"])
    s.lathe([(0.0, 0.0), (0.055, 0.0), (0.078, 0.115), (0.086, 0.117), (0.088, 0.145), (0.078, 0.146), (0.074, 0.122)], "clay", 16)
    s.lathe([(0.076, 0.12), (0.05, 0.128), (0.0, 0.131)], "soil", 16)
    done(s, 35)
    s = Shape("papers", ["news"])              # a bundle, tied, going to pulp
    rings, y = [], 0.0
    for k in range(9):
        jx, jz, sp = rng.uniform(-0.008, 0.008), rng.uniform(-0.008, 0.008), rng.uniform(-0.006, 0.006)
        for yy in (y, y + 0.014):
            rings.append(rounded(-0.15 - sp + jx, -0.105 + jz, 0.15 + sp + jx, 0.105 + jz, 0.004, 0, 1))
            rings[-1] = [V(p.x, yy + 0.006 * math.sin(p.x * 9) * k / 8, p.z) for p in rings[-1]]
        y += 0.0155
    s.loft(rings, "news")
    done(s, 30)
    obs.append(build_carton("carton_open", mats, "carton_a", 0.42, 0.31, 0.29, 0.75, "open"))
    obs.append(build_carton("carton_shut", mats, "carton_b", 0.44, 0.33, 0.31, 1.0, "shut"))
    obs.append(build_carton("carton_low", mats, "carton_c", 0.46, 0.34, 0.2, 1.7, "shut"))
    s = Shape("calendar", ["page", "rust"])    # origin on its nail
    cols, rows = 3, 5
    grid = [[s.bm.verts.new(V(-0.13 + 0.26 * i / cols, -0.015 - 0.365 * j / rows, 0.004 + (0.05 * (j / rows) ** 3 * (i / cols) ** 1.5) + 0.006 * math.sin(i * 1.3 + j)))
             for i in range(cols + 1)] for j in range(rows + 1)]
    for j in range(rows):
        for i in range(cols):
            s.face([grid[j][i], grid[j + 1][i], grid[j + 1][i + 1], grid[j][i + 1]], "page")
    s.box((-0.135, -0.022, 0.0), (0.135, -0.004, 0.012), "rust")
    s.box((-0.004, -0.006, 0.0), (0.004, 0.004, 0.02), "rust")
    s2 = s.finish(mats, 60, False)
    if sum(p.normal.y for p in s2.data.polygons if p.material_index == 0) > 0:
        s2.data.flip_normals()
    obs.append(s2)
    floor = ((-2, -0.2, -2), (2, 0.0, 2))
    fr = 45 if DRAFT else 90
    # Over a stack of crates, and over whatever stood on one of the shelves.
    obs.append(drape("sheet_stack", mats, 1.5, 1.35, (0.05, 0.8, 0.03), 0.35, [floor, ((-0.31, 0, -0.22), (0.31, 0.5, 0.22)), ((-0.2, 0.5, -0.2), (0.24, 0.74, 0.18))], fr, 950))
    obs.append(drape("sheet_shelf", mats, 1.02, 1.05, (0.0, 0.26, 0.26), 0.0,
                     [((-0.52, -0.04, -0.25), (0.52, 0.0, 0.2)), ((-0.36, 0, -0.12), (-0.16, 0.2, 0.08)), ((0.02, 0, -0.1), (0.14, 0.13, 0.04)), ((0.24, 0, -0.14), (0.42, 0.17, 0.1))],
                     fr, 800, lambda x, y, z: z < -0.21))
    kit.unwrap(obs, {"sheet_stack": 0.5, "sheet_shelf": 0.5, "carton_open": 0.62, "carton_shut": 0.72, "carton_low": 0.66, "calendar": 1.6, "tin_salt": 1.5, "tin_tea": 1.5, "tin_sugar": 1.5,
                     "papers": 0.8, "kettle": 1.4, "jar_amber": 1.3, "jar_dark": 1.3, "jar_green": 1.3, "plates": 1.0, "cup": 1.2, "candles": 1.2, "towel": 0.6, "fork": 1.2, "knife": 1.2}, 0.004, 60)
    return obs


tmp = PREVIEW or OUT
for name in ("units", "furniture", "ware"):
    if ONLY and ONLY != name:
        continue
    if name == "ware":
        ink = (0.05, 0.045, 0.04)
        red = (0.36, 0.05, 0.035)
        page = [("OCTOBER", 0.5, 0.86, 0.15, red)] + [([(0.06, 0.82), (0.94, 0.82)], 0.006, ink)]
        for k in range(31):
            cx, cy = 0.12 + (k + 3) % 7 * 0.127, 0.72 - (k + 3) // 7 * 0.125
            page.append((str(k + 1), cx, cy, 0.085, red if (k + 3) % 7 == 6 else ink))
            if k < 16:               # crossed off, until one day nobody did
                page.append(([(cx - 0.05, cy - 0.01), (cx + 0.05, cy + 0.055)], 0.007, (0.12, 0.05, 0.04)))
        page += [([(0.08, 0.055), (0.92, 0.055)], 0.004, ink), ([(0.08, 0.035), (0.7, 0.035)], 0.004, ink)]
        calendar = kit.picture(page, (0.52, 0.48, 0.35), os.path.join(tmp, "cal_tmp.png"), (400, 580))
        dark = (0.02, 0.02, 0.02)
        labels = {word: kit.picture([(word, 0.5, 0.42, size, dark), ([(0.1, 0.3), (0.9, 0.3)], 0.025, dark), ([(0.1, 0.8), (0.9, 0.8)], 0.025, dark)],
                                    (0.9, 0.9, 0.9), os.path.join(tmp, "lab_tmp_%s.png" % word), (256, 230)) for word, size in (("SALT", 0.36), ("TEA", 0.4), ("SUGAR", 0.29))}
        stencil = kit.picture([("FRAGILE", 0.5, 0.62, 0.23, (0.02, 0.02, 0.02)), ("NO 7  24 PCS", 0.5, 0.2, 0.12, (0.02, 0.02, 0.02))], (0.9, 0.9, 0.9), os.path.join(tmp, "ste_tmp.png"), (512, 256))
    obs = {"units": build_units, "furniture": build_furniture, "ware": build_ware}[name]()
    kit.bake(obs, os.path.join(OUT, name), SIZE, SPP)
    kit.export(obs, os.path.join(OUT, name + ".glb"))
    if PREVIEW:
        kit.baked_look(obs, os.path.join(OUT, name))
        if name == "units":
            spots = [(-1.3, 0), (-0.65, 0), (0.0, 0), (0.7, 0.75), (1.0, 0.3), (1.0, 0.45), (1.6, 0.3), (-0.9, 1.25), (0.0, 1.0)]
            for o, (x, y) in zip(obs, spots):
                o.location = V(x, y, 0)
            kit.look(os.path.join(PREVIEW, "units.jpg"), (0.2, 1.3, 2.7), (0.1, 0.5, 0), 32, (1500, 900))
        elif name == "furniture":
            for o, x in zip(obs, (-0.9, 0.35, 1.3)):
                o.location = V(x, 0, 0)
            kit.look(os.path.join(PREVIEW, "furniture.jpg"), (0.2, 1.55, 3.4), (0.15, 0.75, 0), 32, (1500, 900))
        else:
            x = -1.55
            for i, o in enumerate(obs):
                small = i < 19
                o.location = V(x, 0.0, 0.55 if small else -0.35)
                x += 0.18 if small else (0.62 if i < 22 else 0.9)
                if i == 18:
                    x = -1.5
                if o.name == "calendar":
                    o.location = V(0.42, 0.55, -0.3)
                if o.name == "sheet_shelf":
                    o.location = V(1.75, 0.85, -0.4)
            kit.look(os.path.join(PREVIEW, "ware.jpg"), (0.1, 1.35, 3.0), (0.1, 0.25, 0), 30, (1700, 950))
    for o in obs:
        bpy.data.objects.remove(o)
for f in ("cal_tmp.png", "lab_tmp_SALT.png", "lab_tmp_TEA.png", "lab_tmp_SUGAR.png", "ste_tmp.png"):
    if os.path.exists(os.path.join(tmp, f)):
        os.remove(os.path.join(tmp, f))
