"""The kitchen fridge: a rounded, chrome-trimmed thing from the sixties.

  blender -b --factory-startup -P tools/models/build_fridge.py -- [--draft] [--preview DIR]

Writes assets/models/own/fridge/: fridge.glb (two meshes, `body` and `door`) and
three 1k maps for each. Both share one frame, the door's own: the origin is on
the hinge 3 cm off the floor, x runs along the shut door, z points out at you.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitchen_kit as kit                                         # noqa: E402
from kitchen_kit import Shape, V, material, rounded               # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DRAFT = "--draft" in ARGS
PREVIEW = ARGS[ARGS.index("--preview") + 1] if "--preview" in ARGS else ""
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "assets", "models", "own", "fridge")
os.makedirs(OUT, exist_ok=True)

W, BOTTOM, TOP = 0.8, 0.045, 1.77      # the door, in metres
HANDLE = (0.722, 0.93)

kit.reset()

# ---------------------------------------------------------------- what a child drew

wax = {"blue": (0.05, 0.09, 0.3), "red": (0.4, 0.05, 0.04), "black": (0.05, 0.045, 0.04), "green": (0.08, 0.2, 0.06)}
marks = [([(0.08, 0.24), (0.3, 0.215), (0.6, 0.235), (0.93, 0.22)], 0.014, wax["green"]),
         ([(0.2, 0.52), (0.2, 0.86), (0.8, 0.87), (0.81, 0.53)], 0.012, wax["blue"]),
         ([(0.16, 0.85), (0.5, 0.965), (0.86, 0.855), (0.16, 0.85)], 0.012, wax["red"])]
for wx in (0.3, 0.46, 0.62):
    marks.append(([(wx, 0.66), (wx, 0.76), (wx + 0.09, 0.765), (wx + 0.09, 0.655), (wx, 0.66)], 0.008, wax["blue"]))
for i in range(10):       # ten of them in a row, and the eleventh
    fx, fy, fs = 0.1 + i * 0.077, 0.235 + 0.012 * math.sin(i * 2.4), 0.13 + 0.03 * math.sin(i * 1.7)
    c = wax[["black", "red", "blue"][i % 3]]
    head = [(fx + 0.019 * math.cos(a), fy + fs + 0.02 + 0.016 * math.sin(a)) for a in (k * math.tau / 7 for k in range(8))]
    marks += [([(fx, fy + fs), (fx, fy + fs * 0.4)], 0.008, c), ([(fx - 0.022, fy), (fx, fy + fs * 0.4), (fx + 0.024, fy)], 0.008, c),
              ([(fx - 0.034, fy + fs * 0.62), (fx, fy + fs * 0.8), (fx + 0.034, fy + fs * 0.66)], 0.008, c), (head, 0.008, c)]
ex = 0.915
marks += [([(ex, 0.62), (ex - 0.004, 0.4)], 0.02, wax["black"]), ([(ex - 0.03, 0.22), (ex - 0.004, 0.4), (ex + 0.026, 0.22)], 0.015, wax["black"]),
          ([(ex, 0.6), (ex - 0.06, 0.44), (ex - 0.055, 0.25)], 0.012, wax["black"]), ([(ex, 0.6), (ex + 0.045, 0.43), (ex + 0.05, 0.27)], 0.012, wax["black"]),
          ([(ex - 0.012, 0.64), (ex + 0.012, 0.66), (ex - 0.01, 0.675), (ex + 0.01, 0.69)], 0.03, wax["black"]), ("SHH", 0.5, 0.08, 0.13, wax["black"])]
drawing = kit.picture(marks, (0.6, 0.55, 0.4), os.path.join(PREVIEW or OUT, "drawing_tmp.png"))

# ---------------------------------------------------------------- materials


def rusted(g, paint, seam, reach, gloss=0.3, mould=0.0):
    """Enamel over steel. `seam` is how far the nearest seam is, in metres:
    rust starts there, lifts the paint, and bleeds down the face below it."""
    patch = g.wide(g.noise(1.9, 3, 0.5, offset=17.0))
    blotch = g.wide(g.noise(7.5, 7, 0.64))
    fine = g.wide(g.noise(48, 5, 0.6, offset=3.0))
    near = 1.0 - g.step(seam, 0.0, reach)
    field = near * 0.52 + blotch * 0.3 + patch * 0.26 + fine * 0.1 + g.edge(0.012) * 0.12
    core = g.step(field, 0.8, 0.85)
    halo = g.step(field, 0.6, 0.86)
    runs = g.step(g.wide(g.noise(2.0, 6, 0.6, stretch=(11, 0.4, 11), offset=8.0)) * 0.6 + patch * 0.28 + halo * 0.35, 0.56, 1.0)
    chips = g.step(g.noise(19, 6, 0.7, offset=11.0), 0.66, 0.69)
    dirt = g.wide(g.noise(2.6, 7, 0.65, offset=5.0))
    splash = (1.0 - g.step(g.y, 0.0, 0.55)) * g.wide(g.noise(9, 6, 0.65, offset=31.0))
    crease = g.crease(0.05)
    col = g.shade(g.mix(patch * 0.55, paint, (0.4, 0.33, 0.17)), 0.62 + dirt * 0.42)
    col = g.mix(runs * 0.75, col, (0.15, 0.075, 0.028))
    col = g.mix(halo * 0.65, col, (0.19, 0.07, 0.02))
    col = g.mix(g.math('MINIMUM', splash * 0.6 + crease * 0.55, 0.9), col, (0.05, 0.045, 0.026))
    if mould:
        bloom = g.step(g.wide(g.noise(6, 8, 0.7, offset=21.0)) * 0.7 + g.crease(0.14) * 0.5 + patch * 0.2, 0.56, 0.8)
        col = g.mix(bloom * mould, col, (0.012, 0.014, 0.009))
    rust = g.mix(g.step(fine, 0.2, 0.8), (0.035, 0.014, 0.008), g.mix(blotch, (0.09, 0.03, 0.011), (0.21, 0.075, 0.021)))
    bare = g.max(core, chips * 0.9)
    col = g.mix(bare, col, rust)
    rough = g.lerp(bare, g.min(gloss + dirt * 0.22 + halo * 0.3 + runs * 0.2 + splash * 0.3, 0.9), 0.92)
    lift = halo * (1.0 - core) * 0.0012       # paint blistered up round the hole
    height = lift - core * 0.0009 - chips * 0.0005 + core * fine * 0.0014 + dirt * 0.0005
    return dict(color=col, rough=rough, metal=bare * 0.25, height=height)


def door_paint(g):
    seam = g.min(g.x, W - g.x, g.y - BOTTOM, TOP - g.y)
    hx, hy = g.abs(g.x - HANDLE[0]), g.abs(g.y - HANDLE[1])
    grip = g.max(hx - 0.022, hy - 0.24)
    bar = g.max(g.abs(g.y - 1.385) - 0.012, g.x - 0.62)
    below = g.max(hx - 0.03, g.y - 0.69) + (0.69 - g.y) * 0.12        # what ran down from the handle
    d = g.min(seam, g.max(grip, 0.0) * 1.6 + 0.02, g.max(bar, 0.0) * 2.0 + 0.045, g.max(below, 0.0) * 1.5 + 0.03)
    # The bottom edge stood in the wet.
    d = g.min(d, (g.y - BOTTOM) * 0.38)
    return rusted(g, (0.47, 0.49, 0.36), d, 0.15)


def shell_paint(g):
    d = g.min(g.max(-0.05 - g.z, 0.0), (g.y - 0.07) * 0.45, (g.z + 0.78) * 1.3)
    d = g.min(d, (1.77 - g.y) * 0.8 + 0.03)
    return rusted(g, (0.47, 0.49, 0.36), d, 0.15)


def liner(g, door=False):
    d = g.min((g.y - 0.13) * 0.4, 0.04 + g.abs(g.y - 0.55)) if door else g.min((g.y - 0.13) * 0.5, g.max(-0.04 - g.z, 0.0) + 0.02)
    r = rusted(g, (0.4, 0.38, 0.24), d, 0.12, gloss=0.35, mould=0.95)
    # Something was left in here, and it settled.
    tide = 1.0 - g.step(g.y + g.noise(6, 4, offset=4.0) * 0.14, 0.24, 0.27)
    ring = tide * g.step(g.y + g.noise(6, 4, offset=4.0) * 0.14, 0.215, 0.255)
    r['color'] = g.mix(tide * 0.8, r['color'], (0.035, 0.022, 0.009))
    r['color'] = g.mix(ring * 0.7, r['color'], (0.012, 0.009, 0.005))
    r['rough'] = g.lerp(tide, r['rough'], 0.42)
    return r


def chrome(g):
    pit = g.step(g.noise(60, 5, 0.7), 0.56, 0.66)
    cloud = g.noise(9, 5, 0.6, offset=2.0)
    bad = g.max(pit, g.step(cloud + g.crease(0.02) * 0.4, 0.62, 0.72))
    col = g.mix(g.step(cloud, 0.3, 0.7), (0.42, 0.42, 0.38), (0.25, 0.24, 0.2))
    return dict(color=g.mix(bad, col, (0.075, 0.034, 0.016)), rough=g.lerp(bad, 0.16 + cloud * 0.32, 0.9),
                metal=0.9 - bad * 0.75, height=bad * -0.0003 + g.noise(200, 2) * 0.00005)


def alu(g):
    """The ice box flap: thin aluminium, furred white and scratched."""
    fur = g.wide(g.noise(11, 7, 0.7))
    scratch = g.step(g.noise(12, 3, stretch=(0.4, 9, 9), offset=6.0), 0.6, 0.63)
    col = g.mix(fur, (0.13, 0.13, 0.12), (0.3, 0.29, 0.25))
    col = g.mix(g.math('MINIMUM', g.crease(0.03) * 0.9 + g.step(fur, 0.75, 1.0) * 0.4, 1.0), col, (0.07, 0.045, 0.022))
    return dict(color=g.mix(scratch * 0.4, col, (0.4, 0.4, 0.37)), rough=0.45 + fur * 0.4, metal=0.75 - fur * 0.5, height=fur * 0.0005)


def wire(g):
    a = g.noise(14, 6, 0.7)
    good = g.step(a, 0.56, 0.62)
    return dict(color=g.mix(good, g.mix(g.noise(50, 3), (0.03, 0.013, 0.008), (0.17, 0.062, 0.02)), (0.32, 0.31, 0.27)),
                rough=g.lerp(good, 0.92, 0.35), metal=good * 0.7, height=a * 0.0008)


def rubber(g):
    crack = g.step(g.cells(45, 'DISTANCE_TO_EDGE'), 0.0, 0.08)
    a = g.noise(12, 5)
    return dict(color=g.mix(a, (0.012, 0.012, 0.011), (0.05, 0.046, 0.036)), rough=0.85, height=crack * 0.0005)


def bulb(g):
    a = g.noise(30, 4)
    return dict(color=g.mix(a, (0.06, 0.055, 0.04), (0.2, 0.18, 0.12)), rough=0.12 + a * 0.4)


PAPER = (0.255, 0.86, 0.165, 0.215)     # x, y, width, height


def paper(g):
    u, v = (g.x - PAPER[0]) / PAPER[2], (g.y - PAPER[1]) / PAPER[3]
    stain = g.noise(16, 5, 0.6)
    col = g.shade(g.image(drawing, u, v), 0.55 + stain * 0.7)
    edge = g.min(u, 1.0 - u, v, 1.0 - v)
    col = g.mix((1.0 - g.step(edge + stain * 0.12, 0.05, 0.14)) * 0.8, col, (0.16, 0.1, 0.045))
    return dict(color=col, rough=0.95, height=g.noise(25, 3) * 0.0012)


mats = {n: material(n, f) for n, f in dict(door_paint=door_paint, shell_paint=shell_paint, liner=liner, door_liner=lambda g: liner(g, True), alu=alu, chrome=chrome,
                                           wire=wire, rubber=rubber, bulb=bulb, paper=paper).items()}

# ---------------------------------------------------------------- body

b = Shape("body", ["shell_paint", "liner", "chrome", "wire", "rubber", "bulb", "alu"])


def box_ring(inset, z, top=0.115, low=0.045):
    return rounded(inset, 0.07 + inset, W - inset, TOP - inset, [max(low - inset, 0.022)] * 2 + [max(top - inset * 0.8, 0.03)] * 2, z)


outside = [(0.05, -0.78), (0.018, -0.775), (0.004, -0.76), (0.0, -0.735), (0.0, -0.4), (0.0, -0.062), (0.003, -0.05), (0.01, -0.043), (0.02, -0.04)]
inside = [(0.044, -0.04), (0.05, -0.044), (0.055, -0.056), (0.058, -0.3), (0.062, -0.64), (0.07, -0.675), (0.095, -0.69)]
b.loft([box_ring(i, z) for i, z in outside + inside], ["shell_paint"] * len(outside) + ["liner"] * (len(inside) - 1), cap0=False)
# Plinth, its grille, and four feet it no longer stands level on.
b.box((0.05, 0.0, -0.72), (0.75, 0.075, -0.1), "rubber")
for k in range(4):
    b.box((0.08, 0.012 + k * 0.014, -0.101), (0.72, 0.019 + k * 0.014, -0.088), "chrome")
for fx in (0.09, 0.71):
    for fz in (-0.14, -0.68):
        b.lathe([(0.024, -0.03), (0.024, -0.018), (0.012, -0.014), (0.012, 0.01)], "chrome", 8, (fx, 0, fz))
for hy in (0.05, 1.755):       # hinge plates
    b.box((0.004, hy, -0.09), (0.075, hy + 0.012, 0.012), "chrome", 0.003)
# The ice box, its flap hanging open.
b.box((0.09, 1.38, -0.65), (0.71, 1.665, -0.17), "liner", 0.012)
b.box((0.105, 1.392, -0.166), (0.695, 1.652, -0.152), "alu", 0.005, ((0, 1.392, -0.16), (1, 0, 0), 0.34))
b.box((0.33, 1.61, -0.15), (0.47, 1.632, -0.136), "wire", 0.004, ((0, 1.392, -0.16), (1, 0, 0), 0.34))
for k in range(3):
    b.box((0.15, 1.45 + k * 0.045, -0.153), (0.65, 1.458 + k * 0.045, -0.148), "alu", 0, ((0, 1.392, -0.16), (1, 0, 0), 0.34))


def shelf(y, tilt=0.0, drop=0.0):
    """Wire shelf: a rim and bars, one side of it perhaps off its lugs."""
    def at(x, z):
        return (x, y + (x - 0.06) * -tilt + (z + 0.4) * drop, z)
    r = 0.0045
    b.tube([at(0.062, -0.12), at(0.738, -0.12)], r, "wire", 5)
    b.tube([at(0.062, -0.64), at(0.738, -0.64)], r, "wire", 4)
    for sx in (0.066, 0.734):
        b.tube([at(sx, -0.12), at(sx, -0.64)], r, "wire", 4)
    b.tube([at(0.07, -0.38), at(0.73, -0.38)], 0.003, "wire", 3, caps=False)
    for k in range(13):
        x = 0.108 + k * 0.0487
        b.tube([at(x, -0.12), at(x, -0.64)], 0.0026, "wire", 3, caps=False)


shelf(0.884)
shelf(0.497)
shelf(1.215, 0.13, 0.05)
# The salad drawer, stuck half out.
b.box((0.09, 0.14, -0.6), (0.7, 0.33, -0.13), "liner", 0.012)
b.box((0.08, 0.15, -0.135), (0.71, 0.345, -0.105), "liner", 0.01)
b.tube([(0.3, 0.29, -0.105), (0.3, 0.29, -0.085), (0.5, 0.29, -0.085), (0.5, 0.29, -0.105)], 0.007, "chrome", 6)
# The bulb.
b.lathe([(0.03, 0.0), (0.03, 0.006), (0.017, 0.01), (0.017, 0.03)], "rubber", 10, (0.6, 1.345, -0.4))
b.lathe([(0.012, 0.0), (0.013, -0.012), (0.022, -0.034), (0.02, -0.05), (0.011, -0.06), (0.0, -0.063)], "bulb", 10, (0.6, 1.352, -0.4))

# ---------------------------------------------------------------- door

d = Shape("door", ["door_paint", "door_liner", "chrome", "wire", "rubber", "paper"])
FRONT = [(0.0, 0.002), (0.003, 0.018), (0.011, 0.033), (0.026, 0.046), (0.05, 0.055), (0.095, 0.0625), (0.17, 0.068), (0.27, 0.072), (0.36, 0.074)]


def door_ring(inset, z):
    return rounded(inset, BOTTOM + inset, W - inset, TOP - inset,
                   [max(0.05 - inset * 0.45, 0.012)] * 2 + [max(0.12 - inset * 0.42, 0.014)] * 2, z)


def front(x, y):
    """How far the pressed face stands out at a point on it."""
    i = min(x, W - x, y - BOTTOM, TOP - y)
    for (i0, z0), (i1, z1) in zip(FRONT, FRONT[1:]):
        if i <= i1:
            return z0 + (z1 - z0) * max(i - i0, 0) / (i1 - i0)
    return FRONT[-1][1]


back = [(0.17, -0.036), (0.135, -0.036), (0.125, -0.06), (0.105, -0.062), (0.092, -0.056), (0.086, -0.034), (0.074, -0.031),
        (0.07, -0.038), (0.03, -0.038), (0.022, -0.028), (0.006, -0.022)]
d.loft([door_ring(i, z) for i, z in back + FRONT],
       ["door_liner"] * 6 + ["rubber"] * 3 + ["door_paint"] * (len(FRONT) + 1))
# The long bar, ribbed, with the maker's plate riding on it.
xs = [0.05, 0.09, 0.2, 0.35, 0.5, 0.6, 0.635]
for dy, r in ((0.0, 0.0085), (0.0145, 0.0045), (-0.0145, 0.0045)):
    d.tube([(x, 1.385 + dy, front(x, 1.385) + 0.001) for x in xs], [r * k for k in (0.3, 1, 1, 1, 1, 0.8, 0.2)], "chrome", 6)
plate = [(0.0, 0.0), (0.0, 0.006), (0.004, 0.0095), (0.012, 0.0105)]
d.loft([rounded(0.09 + i, 1.42 + i, 0.315 - i, 1.5 - i, max(0.036 - i, 0.01), 0.0655 + z, 4) for i, z in plate], "chrome", False)
d.text("Kolda", 0.066, (0.113, 1.443, 0.0775), "rubber", 0.0012, 0.3, 0.0012)
# The handle: two feet, and a lever you pull with your whole weight.
hx, hy = HANDLE
for fy in (hy - 0.165, hy + 0.165):
    z0 = front(hx, fy) - 0.006
    d.loft([rounded(hx - w, fy - h, hx + w, fy + h, w * 0.9, z, 3) for w, h, z in
            ((0.021, 0.036, z0), (0.02, 0.034, z0 + 0.01), (0.012, 0.02, z0 + 0.018), (0.01, 0.015, z0 + 0.044))], "chrome", False, False)
z0 = front(hx, hy) + 0.034
d.tube([(hx, hy + 0.235, z0 - 0.004), (hx, hy + 0.22, z0), (hx, hy + 0.15, z0 + 0.008), (hx, hy, z0 + 0.013), (hx, hy - 0.15, z0 + 0.008),
        (hx, hy - 0.23, z0), (hx, hy - 0.248, z0 - 0.004)], [0.006, 0.0135, 0.0165, 0.018, 0.0165, 0.0135, 0.006], "chrome", 10, 0.62, (0, 0, 1))
d.tube([(hx, hy + 0.1, z0 + 0.0185), (hx, hy, z0 + 0.0245), (hx, hy - 0.1, z0 + 0.0185)], [0.002, 0.005, 0.002], "rubber", 5, 0.6, (0, 0, 1))
# The drawing and its magnet.
px, py, pw, ph = PAPER
cols, rows = 3, 4
grid = [[d.bm.verts.new(V(px + pw * i / cols, py + ph * j / rows,
                          front(px + pw * i / cols, py + ph * j / rows) + 0.0012 + (0.018 if (i, j) == (cols, 0) else 0.005 if (i in (0, cols) or j == 0) and j < 3 else 0)))
         for i in range(cols + 1)] for j in range(rows + 1)]
sheet = [d.face([grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]], "paper") for j in range(rows) for i in range(cols)]
d.lathe([(0.014, 0.0), (0.014, 0.005), (0.01, 0.008), (0.0, 0.009)], "rubber", 8, (0, 0, 0))
for v in d.bm.verts[-32:]:         # the lathe turns about y; lay the magnet on the door
    v.co = V(v.co.x + px + pw * 0.52, py + ph - 0.02 - (-v.co.y), front(px, py + ph) + 0.001 + v.co.z)
# Shelves on the inside of the door. The lowest let go at one end.
for y, depth, tilt in ((1.27, 0.07, 0.0), (0.86, 0.085, 0.0), (0.42, 0.1, 0.09)):
    spin = ((0.14, y, -0.06), (0, 0, 1), -tilt)
    d.box((0.13, y, -0.06 - depth), (0.67, y + 0.008, -0.052), "door_liner", 0.002, spin)
    d.box((0.13, y, -0.066 - depth), (0.67, y + 0.026, -0.06 - depth), "chrome", 0.002, spin)
    for sx in (0.13, 0.664):
        d.box((sx, y, -0.06 - depth), (sx + 0.006, y + 0.075, -0.052), "door_liner", 0.0, spin)

    def on(x, h):
        return (0.14 + (x - 0.14) * math.cos(tilt) + h * math.sin(tilt), y + h - (x - 0.14) * math.sin(tilt), -0.062 - depth)
    d.tube([on(0.133, 0.07), on(0.667, 0.07)], 0.004, "wire", 5)

body = b.finish(mats, 42)
door = d.finish(mats, 42)
# The paper is a single skin: make sure it faces the room.
flip = [p for p in door.data.polygons if door.data.materials[p.material_index].name == "paper" and p.normal.y > 0]
if flip:
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(door.data)
    bm.faces.ensure_lookup_table()
    bmesh.ops.reverse_faces(bm, faces=[bm.faces[p.index] for p in flip])
    bm.to_mesh(door.data)
    bm.free()

for ob in (body, door):
    kit.unwrap([ob])
    kit.bake([ob], os.path.join(OUT, "fridge_" + ob.name), 512 if DRAFT else 1024, 8 if DRAFT else 32)
kit.export([body, door], os.path.join(OUT, "fridge.glb"))
os.remove(os.path.join(PREVIEW or OUT, "drawing_tmp.png"))

if PREVIEW:
    from mathutils import Matrix
    for ob in (body, door):
        kit.baked_look([ob], os.path.join(OUT, "fridge_" + ob.name))
    kit.look(os.path.join(PREVIEW, "shut.jpg"), (-0.5, 1.55, 2.6), (0.4, 0.88, 0), 40, (700, 900))
    door.matrix_world = Matrix.Rotation(-1.75, 4, 'Z')
    kit.look(os.path.join(PREVIEW, "open.jpg"), (0.55, 1.5, 2.2), (0.3, 0.88, 0), 32, (900, 900))
