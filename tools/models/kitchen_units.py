"""The kitchen's base units and wall cupboards.

  blender -b --factory-startup -P tools/models/kitchen_units.py -- [--draft] [--only base|uppers] [--preview DIR]

Wall frame (see kitchen_sink.py). Two sets: `base` stands under the worktop, `uppers`
hangs over the tiles. `carcass` is the fixed part of each. Every door is a node of its own
with its origin on its hinge, at the foot of its back: x runs away from the hinge (to minus
for a door hinged on its right), so the game can swing it. A door is a board with a thin
veneer glued to it; the steam loosened the glue, the wet floor rotted the foot.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np                                                 # noqa: E402
import kitchen_kit as kit                                          # noqa: E402
from kitchen_form import Body, Grid, distance, fbm, flat, jag, perlin, smooth, turned   # noqa: E402
from kitchen_kit import material                                   # noqa: E402
from mathutils import Matrix                                       # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DRAFT = "--draft" in ARGS
ONLY = ARGS[ARGS.index("--only") + 1] if "--only" in ARGS else ""
PREVIEW = ARGS[ARGS.index("--preview") + 1] if "--preview" in ARGS else ""
OUT = os.path.join(kit.ROOT, "assets", "models", "own", "kitchen")
os.makedirs(OUT, exist_ok=True)
SIZE, SPP = (1024, 6) if DRAFT else (2048, 14)
FRONT, UP_FRONT, T = 0.56, 0.30, 0.016      # where doors begin, and how thick they are

kit.reset()

## name: [set, hinge x, foot y, width, height, hinged on the (1 left, -1 right), standing open by, rot at the foot, handle high or low, seed]
DOORS = {
    "door_1": ["base", 0.012, 0.105, 0.436, 0.575, 1, 0.0, 0.5, 1, 1],
    "door_2": ["base", 0.474, 0.105, 0.535, 0.575, 1, 0.33, 0.7, 1, 2],
    "door_3": ["base", 1.972, 0.105, 0.44, 0.575, -1, 1.12, 0.8, 1, 3],
    "door_4": ["base", 1.992, 0.105, 0.456, 0.575, 1, 0.0, 1.0, 1, 4],
    "door_5": ["base", 2.948, 0.105, 0.476, 0.575, -1, 0.26, 0.8, 1, 5],
    "wall_1": ["uppers", 0.612, 1.775, 0.60, 0.42, -1, 0.0, 0.25, 0, 6],
    "wall_2": ["uppers", 0.628, 1.665, 0.575, 0.53, 1, 1.72, 0.3, 0, 7],
    "wall_3": ["uppers", 1.228, 1.505, 0.43, 0.69, 1, 0.0, 1.3, 0, 8],
    "wall_4": ["uppers", 2.094, 1.505, 0.428, 0.69, -1, 0.10, 0.4, 0, 9],
}
DRAWERS = {"drawer_1": [0.012, 0.436, 11], "drawer_2": [0.474, 0.535, 12], "drawer_4": [1.992, 0.456, 13], "drawer_5": [2.472, 0.476, 14]}

# ---------------------------------------------------------------- shapes


def handle(b, x, y, along, z, long=0.125):
    """A black D-handle on two bolts; one of them has worked loose."""
    ax = np.array((0.0, 1.0, 0.0) if along == "y" else (1.0, 0.0, 0.0))
    c, h, r = np.array((x, y, z)), long * 0.5, 0.010
    out = np.array((0, 0, 1.0))
    path = [c - ax * h - out * 0.002, c - ax * h + out * 0.014]
    path += [c - ax * (h - r + r * math.cos(a)) + out * (0.014 + r * math.sin(a)) for a in np.linspace(0.3, math.pi / 2, 4)]
    path += [c - ax * h * 0.4 + out * 0.0245, c + ax * h * 0.4 + out * 0.0245]
    path += [c + ax * (h - r + r * math.cos(a)) + out * (0.014 + r * math.sin(a)) for a in np.linspace(math.pi / 2, 0.3, 4)]
    path += [c + ax * h + out * 0.014, c + ax * h - out * 0.002]
    b.tube(path, 0.0046, "iron", 8, 0.8, up=(0.3, 0.2, 1), wob=0.0002)
    for s in (-1, 1):
        b.lathe([(0.0085, 0.0), (0.0085, 0.0014), (0.006, 0.0024)], "iron", 10, c + ax * h * s, (0, 0, 1))


def board(name, w, h, side, rot, seed, grip, slot=False):
    """A door or a drawer front, 16 mm of board under a skin of veneer."""
    b = Body(name)
    ox = seed * 1.7                                                # its own piece of the noise
    g = Grid(ox, 0.0, ox + w, h, 0.0022)
    x0 = 0.0 if side > 0 else -w
    wx, wy = jag(g.x, g.y, 200 + seed, 0.5, 0.6)
    inside = g.inside(0.0015)
    foot = g.y
    # The foot of it stood in water: swollen, then soft, then gone.
    eaten = smooth(0.12, 0.6, fbm(wx, wy * 0.35, 7.0, 4, 210 + seed)) * rot * 0.05
    nibble = 0.0012 + 0.0035 * np.maximum(fbm(wx, wy, 26, 3, 220 + seed), 0)
    F = np.minimum(inside - nibble * 0.6, foot - eaten - 0.001)
    if not slot:
        cx, cy = ox + (w if seed % 2 else 0.0), 0.0
        F = np.minimum(F, (np.hypot((wx - cx) / (0.05 + 0.06 * rot), (wy - cy) / (0.03 + 0.07 * rot)) - 1.0) * 0.04)
    if name == "wall_3":
        # Rotted right through beside the handle, where the wet hand of every cook went.
        hole = (np.hypot((wx - ox - w * 0.80) / 0.036, (wy - 0.15) / (0.10 - 0.04 * np.sign(wy - 0.15))) - 1.0) * 0.03
        F = np.minimum(F, hole + 0.012 * fbm(wx, wy * 0.5, 24, 3, 231))
    sag = 0.010 * math.sin(seed * 2.3)
    swell = distance(F > 0, g.g, 0.04)

    def bend(p):
        x, y = p[:, 0] - ox, p[:, 1]
        wet = (1 - smooth(0.0, 0.16, y)) * rot
        k = 1 - np.clip(g.read(swell, p) / 0.02, 0, 1)
        return sag * (y / h) * (y / h - 1) * 4 * (0.3 if slot else 1) + 0.0045 * (x / w - 0.5) ** 2 * math.cos(seed) + 0.0022 * wet * k * (1 + fbm(p[:, 0], y, 40, 2, 9))
    at = flat((x0 - ox, 0, 0), (1, 0, 0), (0, 1, 0))
    b.sheet(F, g, at, T, "core", edge="edge", under="back", depth=bend, step=0.10, tol=0.0013, ring=0.012, own=seed * 0.07, wob=0.0022)
    # The veneer over it: split along the grain, gone where it bubbled, curling at every tear.
    grain = fbm(wx * 6.5, wy * 0.55, 1.6, 4, 240 + seed) + 0.35 * fbm(wx * 30, wy * 1.4, 1.0, 3, 250 + seed)
    low = 1 - smooth(0.02, 0.26 + 0.1 * rot, foot + 0.05 * fbm(wx, wy, 9, 3, 260 + seed))
    V_ = 0.017 + 0.028 * grain - low * 0.030 * (0.35 + rot * 0.55)
    ends = np.minimum(np.minimum(g.x - ox, ox + w - g.x), h - g.y)
    V_ = V_ - 0.010 * (1 - smooth(0.0, 0.035, ends + 0.02 * grain))
    V_ = np.minimum(V_, F - 0.0006 - 0.0025 * np.maximum(fbm(wx, wy, 33, 2, 270 + seed), 0))
    vd = distance(V_ > 0, g.g, 0.05)
    lift = smooth(-0.15, 0.45, fbm(g.x, g.y * 0.6, 7, 2, 280 + seed))

    def curl(p):
        k = 1 - np.clip(g.read(vd, p) / 0.020, 0, 1)
        return bend(p) + T + 0.0002 + 0.0065 * g.read(lift, p) * k ** 2.0
    b.sheet(V_, g, at, 0.0009, "veneer", edge="veneer_edge", depth=curl, step=(0.06, 0.10), tol=0.0012, small=1.2e-4, ring=0.007, own=seed * 0.07,
            lift=lambda p: g.read(lift, p) * (1 - np.clip(g.read(vd, p) / 0.020, 0, 1)), wob=0.0004)
    z = T + float(bend(np.array([[ox + w * 0.5, h * 0.5]]))[0])
    if slot:
        handle(b, w * 0.5, h * 0.52, "x", z, 0.12)
    else:
        hx = (w - 0.042) * side
        handle(b, hx, h - 0.115 if grip else 0.115, "y", T + float(bend(np.array([[ox + (hx - x0), h - 0.115 if grip else 0.115]]))[0]))
        for y in (0.075, h - 0.075):       # hinge cups' plates, on the inside face
            b.block((min(0.004 * side, 0.036 * side), y - 0.02, -0.006), (max(0.004 * side, 0.036 * side), y + 0.02, 0.0), "iron", 0.001)
    return b


def base():
    c = Body("carcass")
    dark, top = "inside", 0.878
    for x in (0.0, 0.452, 1.008, 1.976, 2.456, 2.952):
        c.block((x, 0.0 if x in (0.0, 2.952) else 0.085, 0.006), (x + 0.016, top, FRONT - 0.002), dark, 0.0015, wob=0.0012, seed=int(x * 100), step=0.16)
    c.block((0.0, 0.085, 0.004), (2.968, 0.101, FRONT - 0.004), dark, 0.0015, grain=0, wob=0.002, step=0.14)            # the floor of them
    c.block((0.0, 0.085, 0.002), (2.968, top, 0.008), dark, 0.001, grain=0, step=0.25)                                       # the back
    c.block((0.018, 0.0, FRONT - 0.065), (2.95, 0.086, FRONT - 0.052), "plinth", 0.0015, grain=0, wob=0.002, step=0.08)
    for x0, x1 in ((0.016, 0.452), (0.468, 1.008), (1.992, 2.456), (2.472, 2.952)):       # rails between drawer and door
        c.block((x0, 0.683, FRONT - 0.03), (x1, 0.699, FRONT - 0.002), dark, 0.0015, grain=0)
        c.block((x0, 0.862, FRONT - 0.03), (x1, top, FRONT - 0.002), dark, 0.0015, grain=0)
    # Shelves. The one under the sink has let go at its far end.
    c.block((0.47, 0.37, 0.02), (1.006, 0.384, 0.46), "shelf", 0.0015, grain=0, wob=0.002, step=0.1)
    tip = turned(0.03, 0, -0.10)
    c.block((1.028, 0.365, 0.02), (1.972, 0.381, 0.47), "shelf", 0.0015, tip, (1.028, 0.372, 0.3), 0, wob=0.003, step=0.09)
    c.block((2.474, 0.37, 0.02), (2.95, 0.384, 0.46), "shelf", 0.0015, grain=0, wob=0.002, step=0.1)
    # The steel apron in front of the bowl: a folded sheet, its foot rusted to lace.
    g = Grid(1.026, 0.700, 1.974, 0.874, 0.002)
    wx, wy = jag(g.x, g.y, 330, 0.4, 0.5)
    F = np.minimum(g.inside(0.002), g.y - 0.702 - 0.012 * smooth(0.25, 0.7, fbm(wx * 2.2, wy, 9, 4, 331)))
    F = np.minimum(F, 0.02 + 0.05 * (0.55 - fbm(wx, wy, 11, 3, 332) - 0.35 * (1 - smooth(0.70, 0.75, g.y))))
    dent = Grid(1.026, 0.700, 1.974, 0.874, 0.01)
    c.sheet(F, g, flat((0, 0, FRONT + 0.004), (1, 0, 0), (0, 1, 0)), 0.0014, "apron", edge="apron_edge", under="apron_edge",
            depth=lambda p: 0.0035 * perlin(p[:, 0] * 5, p[:, 1] * 9, 5) - 0.010 * np.exp(-(((p[:, 0] - 1.36) / 0.07) ** 2 + ((p[:, 1] - 0.76) / 0.04) ** 2)), step=0.022, tol=0.0012, ring=0)
    parts = [c]
    for name, (x, w, seed) in DRAWERS.items():
        parts.append(board(name, w, 0.156, 1, 0.12, seed, 1, True))
    return parts


def uppers():
    c = Body("carcass")
    top, z = 2.205, UP_FRONT - 0.002

    def case(x0, x1, y0, y1, shelves, back=True):
        for x in (x0, x1 - 0.015):
            c.block((x, y0, 0.004), (x + 0.015, y1, z), "outside", 0.0015, wob=0.0012, seed=int(x * 50 + 3), step=0.15)
        for y in (y0, y1 - 0.015):
            c.block((x0 + 0.015, y, 0.004), (x1 - 0.015, y + 0.015, z), "outside", 0.0015, grain=0, wob=0.0015, seed=int(y * 40), step=0.12)
        if back:
            c.block((x0 + 0.015, y0 + 0.015, 0.003), (x1 - 0.015, y1 - 0.015, 0.008), "inside", 0.0008, grain=0)
        for y, lean in shelves:
            c.block((x0 + 0.017, y, 0.012), (x1 - 0.017, y + 0.013, z - 0.02), "shelf", 0.0015, turned(0, 0, lean), None, 0, wob=0.0015, seed=int(y * 30), step=0.1)
    case(0.0, 0.62, 1.50, top, [(1.752, 0.0)])
    case(0.62, 1.22, 1.655, top, [(1.93, -0.012)])
    case(1.22, 2.10, 1.50, top, [(1.85, 0.0)])
    # What is left of the shelf that went on under the open one.
    c.block((1.10, 1.50, 0.004), (1.218, 1.652, 0.016), "outside", 0.002, turned(0, 0, 0.05), None, 1, wob=0.002, step=0.05)
    return [c]


# ---------------------------------------------------------------- what they are made of

def wood_grain(g, off=0.0):
    a = g.wide(g.fnoise(14, 1.1, 5, 0.6, 3 + off, 0.6))
    b = g.wide(g.fnoise(95, 3.2, 5, 0.62, 7 + off))
    c = g.wide(g.fnoise(520, 14, 3, 0.6, 11 + off))
    rings = g.sin((g.flow()[0] * 46.0 + a * 9.0 + g.wide(g.fnoise(3, 0.7, 2, 0.5, 19 + off)) * 5.0)) * 0.5 + 0.5
    return a, b, c, g.math('MINIMUM', rings * 0.45 + b * 0.35 + c * 0.25, 1.0)


def veneer(g):
    u, v = g.flow()
    near, lift, own, side = g.mask()
    a, b, c, grain = wood_grain(g)
    n1, n2 = g.wide(g.fnoise(5.5, 3.6, 6, 0.64, 23)), g.wide(g.fnoise(55, 40, 6, 0.68, 29))
    col = g.mix(grain, (0.026, 0.0145, 0.008), (0.100, 0.055, 0.028))
    # The varnish has gone from most of it: grey-tan where it dried, still brown where it was sheltered.
    bare = g.step(n1 * 0.6 + b * 0.25 + n2 * 0.2, 0.42, 0.72)
    col = g.mix(bare * 0.6, col, g.mix(grain, (0.048, 0.033, 0.022), (0.150, 0.107, 0.070)))
    streak = g.step(g.wide(g.fnoise(21, 0.75, 5, 0.62, 41)) * 0.75 + n1 * 0.25, 0.55, 0.85)
    col = g.mix(streak * 0.8, col, (0.014, 0.009, 0.006))
    pores = g.step(c * 0.6 + b * 0.4, 0.58, 0.74)
    col = g.mix(pores * 0.55, col, (0.016, 0.010, 0.006))
    foot = 1.0 - g.step(v + (n1 - 0.5) * 0.22 + (b - 0.5) * 0.08, 0.02, 0.20)
    col = g.mix(foot * 0.85, col, (0.016, 0.012, 0.008))
    mould = g.step(n2 * 0.5 + n1 * 0.35 + foot * 0.4, 0.72, 0.95)
    col = g.mix(mould * 0.5, col, g.mix(n2, (0.045, 0.045, 0.028), (0.10, 0.098, 0.072)))
    split = 1.0 - g.step(g.abs(g.fnoise(62, 1.0, 3, 0.55, 47) - 0.5), 0.0, 0.010)
    split = split * g.step(n1 * 0.5 + b * 0.5, 0.45, 0.6)
    col = g.mix(split * 0.85, col, (0.012, 0.008, 0.005))
    col = g.mix(near * (0.3 + n2 * 0.4) * (1.0 - lift * 0.5), col, (0.026, 0.017, 0.010))
    col = g.mix(lift * near * 0.55, col, (0.20, 0.145, 0.095))
    col = g.mix(g.math('MINIMUM', g.crease(0.012) * 0.8, 0.8), col, (0.015, 0.010, 0.007))
    return dict(color=col, rough=g.min(0.46 + bare * 0.34 + foot * 0.15 + mould * 0.2 - (1.0 - bare) * n1 * 0.08, 0.97),
                height=grain * 0.0003 + b * 0.00022 - pores * 0.00022 - split * 0.0009 + bare * 0.0001)


def core(g):
    """The board under the veneer: glue lines, fibres, and black rot from the foot up."""
    u, v = g.flow()
    a, b, c, grain = wood_grain(g, 50)
    n1, n2 = g.wide(g.fnoise(9, 6, 6, 0.65, 61)), g.wide(g.fnoise(80, 60, 6, 0.68, 67))
    fibre = g.wide(g.fnoise(240, 9, 4, 0.65, 71))
    col = g.mix(fibre, (0.030, 0.019, 0.012), (0.115, 0.077, 0.047))
    col = g.mix(g.step(n1, 0.35, 0.7) * 0.5, col, (0.165, 0.12, 0.078))
    foot = 1.0 - g.step(v + (n1 - 0.5) * 0.18, 0.01, 0.17)
    col = g.mix(foot * 0.85, col, (0.014, 0.011, 0.008))
    col = g.mix(g.step(n2 * 0.6 + n1 * 0.4, 0.5, 0.75) * 0.7, col, (0.022, 0.015, 0.010))
    col = g.mix(g.math('MINIMUM', g.crease(0.010) * 1.1, 0.85), col, (0.012, 0.009, 0.006))
    return dict(color=col, rough=0.95, height=fibre * 0.0007 + n2 * 0.0006)


def edge(g):
    f, n = g.wide(g.noise(170, 4, 0.65, stretch=(1, 0.3, 3))), g.wide(g.noise(24, 5, 0.65))
    col = g.mix(f, (0.024, 0.016, 0.010), (0.12, 0.08, 0.048))
    return dict(color=g.shade(col, 0.6 + n * 0.6), rough=0.96, height=f * 0.0009)


def veneer_edge(g):
    return dict(color=(0.105, 0.068, 0.04), rough=0.9)


def shell(g, light=1.0, off=0.0):
    a, b, c, grain = wood_grain(g, 90 + off)
    n1, n2 = g.wide(g.noise(4.5, 6, 0.64, offset=5 + off)), g.wide(g.noise(38, 6, 0.68, offset=9 + off))
    col = g.shade(g.mix(grain, (0.045, 0.028, 0.017), (0.115, 0.076, 0.046)), light * (0.6 + n1 * 0.5))
    foot = 1.0 - g.step(g.y + (n1 - 0.5) * 0.15, 0.06, 0.22)
    col = g.mix(foot * 0.7, col, (0.017, 0.013, 0.009))
    col = g.mix(g.step(n2 * 0.55 + n1 * 0.45, 0.6, 0.78) * 0.55, col, (0.02, 0.016, 0.010))
    col = g.mix(g.edge(0.004) * 0.35, col, (0.16, 0.115, 0.075))
    dust = g.step(g.up, 0.5, 0.95) * (0.4 + n2 * 0.5)
    col = g.mix(dust * 0.75, col, (0.15, 0.13, 0.098))
    col = g.mix(g.math('MINIMUM', g.crease(0.05) * 0.9, 0.88), col, (0.012, 0.010, 0.007))
    return dict(color=col, rough=g.min(0.62 + n1 * 0.2 + dust * 0.25 + foot * 0.2, 0.97), height=grain * 0.00025 + n2 * 0.0004)


def iron(g):
    a, f = g.wide(g.noise(60, 5, 0.65)), g.wide(g.noise(280, 4))
    bad = g.step(a * 0.7 + f * 0.3 + g.crease(0.006) * 0.4, 0.55, 0.68)
    return dict(color=g.mix(bad, g.mix(f, (0.013, 0.012, 0.011), (0.035, 0.031, 0.027)), g.mix(f, (0.03, 0.016, 0.010), (0.11, 0.05, 0.022))),
                rough=g.lerp(bad, 0.36 + f * 0.15, 0.9), metal=0.25 * (1.0 - bad), height=bad * f * 0.0003)


def apron(g):
    """Duck-egg paint on steel. The sink leaked along its top edge for years."""
    u, v = g.flow()
    near, _, _, side = g.mask()
    n1, n2 = g.wide(g.noise(8, 7, 0.65, offset=4)), g.wide(g.noise(48, 6, 0.68, offset=8))
    n3 = g.wide(g.noise(230, 4, 0.62, offset=12))
    top = v - 0.700
    leak = g.wide(g.fnoise(15, 0.0, 4, 0.62, 3))
    reach = leak * leak * 0.30
    run = g.step(reach - (0.174 - top) + (n2 - 0.5) * 0.05, -0.01, 0.04)
    field = n1 * 0.42 + n2 * 0.30 + run * 0.20 + g.step(top, 0.13, 0.17) * 0.16 + near * 0.16
    rust = g.step(field, 0.60, 0.625)
    halo = g.step(field, 0.50, 0.61) * (1.0 - rust)
    col = g.mix(n1, (0.235, 0.265, 0.232), (0.145, 0.160, 0.130))
    col = g.mix(g.step(n2 * 0.6 + n3 * 0.4, 0.55, 0.8) * 0.45, col, (0.085, 0.075, 0.052))
    col = g.mix(halo * 0.7, col, (0.135, 0.066, 0.028))
    col = g.mix(run * (1.0 - rust) * 0.5, col, (0.11, 0.058, 0.028))
    iron_ = g.mix(g.step(n3 * 0.55 + n2 * 0.45, 0.3, 0.75), (0.026, 0.015, 0.010), (0.092, 0.042, 0.020))
    iron_ = g.mix(g.step(n3 * 0.6 + n1 * 0.4, 0.62, 0.82) * 0.6, iron_, (0.17, 0.076, 0.026))
    return dict(color=g.mix(rust, col, iron_), rough=g.lerp(rust, 0.42 + n1 * 0.2 + halo * 0.2, 0.93), height=(1.0 - rust) * 0.0007 + halo * n2 * 0.0006 + rust * n3 * 0.0006)


def apron_edge(g):
    n = g.wide(g.noise(120, 4))
    return dict(color=g.mix(n, (0.028, 0.016, 0.010), (0.095, 0.044, 0.020)), rough=0.95)


RECIPES = dict(veneer=veneer, veneer_edge=veneer_edge, core=core, edge=edge, back=lambda g: shell(g, 0.8, 30), inside=lambda g: shell(g, 0.75), shelf=lambda g: shell(g, 1.0, 12),
               outside=lambda g: shell(g, 1.25, 20), plinth=lambda g: shell(g, 0.6, 40), iron=iron, apron=apron, apron_edge=apron_edge)

for name, make in (("base", base), ("uppers", uppers)):
    if ONLY and ONLY != name:
        continue
    bodies = make()
    where = {}
    for d, (s, x, y, w, h, side, swing, rot, high, seed) in DOORS.items():
        if s == name:
            bodies.append(board(d, w, h, side, rot, seed, high))
            where[d] = (x, y, FRONT if s == "base" else UP_FRONT, -swing * side)
    for d, (x, w, seed) in DRAWERS.items():
        where[d] = (x, 0.703, FRONT, 0.0)
    used = {p[2] for b in bodies for p in b.parts}
    mats = {n: material(n, f, 0.10) for n, f in RECIPES.items() if n in used}
    obs = [b.finish(mats, 34) for b in bodies]
    # Fronts get the pixels; nobody reads the back of a cupboard.
    kit.unwrap(obs, {"carcass": 0.55}, 0.003, 58)
    kit.bake(obs, os.path.join(OUT, name), SIZE, SPP, SIZE // 2, "")
    kit.export(obs, os.path.join(OUT, name + ".glb"))
    kit.baked_look(obs, os.path.join(OUT, name), "")
    for o in obs:
        if o.name in where:
            x, y, z, turn = where[o.name]
            o.matrix_world = Matrix.Translation(kit.V(x, y, z)) @ Matrix.Rotation(turn, 4, 'Z')
        o.name = name + "_" + o.name
if PREVIEW:
    os.makedirs(PREVIEW, exist_ok=True)
    kit.look(os.path.join(PREVIEW, "units_a.jpg"), (-0.9, 1.65, 2.3), (1.2, 1.05, 0.2), 30, (1344, 900), 24)
    kit.look(os.path.join(PREVIEW, "units_b.jpg"), (1.75, 0.75, 1.35), (2.15, 0.42, 0.5), 34, (1344, 756), 24)
