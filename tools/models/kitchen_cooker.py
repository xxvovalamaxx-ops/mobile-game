"""The electric cooker at the end of the units, its oven door down.

  blender -b --factory-startup -P tools/models/kitchen_cooker.py -- [--draft] [--preview DIR]

Wall frame (see kitchen_sink.py), standing just past the worktop. White vitreous enamel
on pressed steel: fat burnt on round the rings, brown runs down its side, every folded edge
chipped to black and then to rust, the foot of it eaten through where the floor was wet.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np                                                 # noqa: E402
import kitchen_kit as kit                                          # noqa: E402
from kitchen_form import Body, Grid, fbm, flat, jag, perlin, rect, smooth, turned   # noqa: E402
from kitchen_kit import material                                   # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DRAFT = "--draft" in ARGS
PREVIEW = ARGS[ARGS.index("--preview") + 1] if "--preview" in ARGS else ""
OUT = os.path.join(kit.ROOT, "assets", "models", "own", "kitchen")
os.makedirs(OUT, exist_ok=True)
SIZE, SPP = (1024, 6) if DRAFT else (2048, 14)
X0, X1, Z0, Z1, TOP = 3.085, 3.655, 0.03, 0.60, 0.895
OVEN = (X0 + 0.065, 0.285, X1 - 0.065, 0.665)

kit.reset()


def rotten(g, seed, foot=0.045, chew=0.0):
    """What is left of a pressed panel: holes along the foot, small bites out of its edges."""
    wx, wy = jag(g.x, g.y, seed, 0.4, 0.5)
    F = g.inside(0.003) - 0.0012 * np.maximum(fbm(wx, wy, 50, 3, seed + 1), 0)
    low = g.y - g.box[1]
    F = np.minimum(F, low + 0.012 - foot * smooth(0.05, 0.55, fbm(wx * 1.4, wy, 8, 4, seed + 2)))
    return np.minimum(F, 0.012 + 0.05 * (0.62 - fbm(wx, wy, 13, 3, seed + 3) - 0.5 * (1 - smooth(0.0, 0.10, low)))) - chew


def cooker():
    b = Body("cooker")
    dent = lambda s, k: (lambda p: k * perlin(p[:, 0] * 4.1, p[:, 1] * 4.1, s))
    # Its sides.
    g = Grid(Z0, 0.045, Z1, TOP - 0.012, 0.0025)
    b.sheet(rotten(g, 11), g, flat((X0, 0, 0), (0, 0, 1), (0, 1, 0)), 0.0012, "white", edge="broken", under="broken", depth=lambda p: -0.0012 + dent(3, 0.003)(p) * -1, step=0.05, tol=0.0014, ring=0.006)
    g = Grid(-Z1, 0.045, -Z0, TOP - 0.012, 0.0025)
    b.sheet(rotten(g, 23), g, flat((X1, 0, 0), (0, 0, -1), (0, 1, 0)), 0.0012, "white", edge="broken", under="broken", depth=lambda p: -0.0012 + dent(5, 0.003)(p) * -1, step=0.05, tol=0.0014, ring=0.006)
    # Front: one pressing with the oven's mouth cut in it, a drawer under, the panel of switches over.
    g = Grid(X0, 0.275, X1, 0.70, 0.0022)
    mouth = np.maximum(np.maximum(OVEN[0] - g.x, g.x - OVEN[2]), np.maximum(OVEN[1] - g.y, g.y - OVEN[3]))
    b.sheet(np.minimum(rotten(g, 31, 0.0), mouth + 0.0015 * fbm(g.x, g.y, 40, 3, 32)), g, flat((0, 0, Z1), (1, 0, 0), (0, 1, 0)), 0.0014, "white", edge="broken", under="broken",
            step=0.05, tol=0.0012, ring=0.006)
    g = Grid(X0 + 0.004, 0.05, X1 - 0.004, 0.262, 0.0022)
    b.sheet(rotten(g, 41, 0.05), g, flat((0, 0, Z1 - 0.004), (1, 0, 0), (0, 1, 0)), 0.0014, "white", edge="broken", under="broken", depth=lambda p: dent(7, 0.004)(p) + 0.006 * (p[:, 1] - 0.05), step=0.045, tol=0.0014, ring=0.006)
    b.block((X0 + 0.02, 0.0, Z0 + 0.03), (X1 - 0.02, 0.27, Z1 - 0.03), "soot", 0.002)
    for x in (X0 + 0.03, X1 - 0.03):
        for z in (Z0 + 0.03, Z1 - 0.05):
            b.lathe([(0.016, 0.0), (0.016, 0.012), (0.008, 0.016), (0.008, 0.06)], "iron", 10, (x, 0, z))
    a, c = np.radians(10), 0.163
    g = Grid(X0, 0.0, X1, c, 0.0022)
    lean = np.array((0, math.cos(a), -math.sin(a)))
    b.sheet(rotten(g, 51, 0.0), g, flat((0, 0.712, Z1 + 0.012), (1, 0, 0), lean), 0.0014, "white", edge="broken", under="broken", step=0.05, tol=0.0012, ring=0.006)
    b.block((X0 + 0.001, 0.70, Z1 - 0.03), (X1 - 0.001, 0.713, Z1 + 0.012), "white", 0.003)
    out = np.array((0, math.sin(a), math.cos(a)))
    for i, x in enumerate((0.075, 0.165, 0.285, 0.405, 0.495)):
        at = np.array((X0 + x, 0.712, Z1 + 0.0134)) + lean * 0.085
        b.lathe([(0.021, 0.0), (0.021, 0.0016), (0.017, 0.0022)], "chrome", 18, at, out)
        if i == 3:
            b.lathe([(0.004, 0.0), (0.004, 0.014), (0.0, 0.0145)], "iron", 8, at, out)          # its knob is gone
            continue
        b.lathe([(0.0175, 0.002), (0.0178, 0.008), (0.0155, 0.012), (0.0128, 0.020), (0.0118, 0.0245), (0.0, 0.0255)], "knob", 18, at, out)
        turn = [0.4, 1.9, -0.6, 0.0, 2.7][i]
        w = np.array((math.sin(turn), math.cos(turn) * math.cos(a), -math.cos(turn) * math.sin(a)))
        b.tube([at + out * 0.0225 - w * 0.0125, at + out * 0.026, at + out * 0.0225 + w * 0.0125], [0.0022, 0.0034, 0.0022], "knob", 6)
    # The hob: a shallow tray with a rolled rim.
    rings = []
    for i, r, y in ((0.0, 0.016, TOP - 0.024), (-0.002, 0.018, TOP - 0.012), (0.0, 0.018, TOP - 0.003), (0.005, 0.018, TOP), (0.012, 0.018, TOP - 0.001), (0.018, 0.016, TOP - 0.006), (0.05, 0.014, TOP - 0.007), (0.16, 0.012, TOP - 0.0075)):
        p = rect(X0 - 0.004 + i, -(Z1 + 0.004 - i), X1 + 0.004 - i, -(Z0 - i * 0.4), r, 5, 6)
        rings.append(np.stack([p[:, 0], np.full(len(p), y), -p[:, 1]], 1))
    R = np.array(rings)
    q = R.reshape(-1, 3)
    R[..., 1] += (0.0014 * perlin(q[:, 0] * 7, q[:, 2] * 7, 61)).reshape(R.shape[:2])
    b.loft(R, "hob", cap1=True)
    for i, (x, z, r, turns) in enumerate(((0.155, 0.40, 0.083, 4.0), (0.415, 0.42, 0.066, 3.2), (0.155, 0.185, 0.066, 3.2), (0.42, 0.185, 0.083, 4.0))):
        c = np.array((X0 + x, TOP - 0.0075, z))
        b.lathe([(r + 0.012, 0.0), (r + 0.012, 0.0035), (r + 0.008, 0.0045), (r + 0.004, 0.002), (r * 0.55, -0.006), (0.0, -0.0075)][::1], "chrome", 28, c)
        if i == 1:
            continue                                   # somebody took this ring with them
        tilt = turned(0.10, 0, 0.13) if i == 2 else turned(0.012, 0, -0.01)
        t = np.linspace(0, turns, int(turns * 20))
        rad = 0.012 + (r - 0.012) * t / turns
        path = np.stack([np.cos(t * math.tau) * rad, np.full(len(t), 0.0095), np.sin(t * math.tau) * rad], 1)
        path = np.vstack([path, path[-1] + (0.012, -0.004, 0.006), path[-1] + (0.02, -0.016, 0.02)])
        b.tube(c + path @ tilt.T, 0.0044, "coil", 6, 0.8, up=(0, 1, 0.001))
    # The back: a folded panel with a dead clock in it.
    g = Grid(X0, 0.0, X1, 0.165, 0.0022)
    b.sheet(rotten(g, 71, 0.0), g, flat((0, TOP - 0.006, Z0 + 0.038), (1, 0, 0), (0, 1, 0)), 0.0014, "white", edge="broken", under="broken", step=0.05, tol=0.0012, ring=0.006)
    b.block((X0, TOP - 0.01, Z0), (X1, TOP + 0.158, Z0 + 0.037), "white", 0.004, step=0.1, wob=0.0008)
    b.lathe([(0.041, 0.0), (0.041, 0.006), (0.036, 0.008), (0.034, 0.004), (0.0, 0.003)], "chrome", 26, (X0 + 0.285, TOP + 0.08, Z0 + 0.039), (0, 0, 1), mats=["chrome", "chrome", "chrome", "soot"])
    b.tube([(X0 + 0.285, TOP + 0.08, Z0 + 0.0445), (X0 + 0.30, TOP + 0.098, Z0 + 0.0445)], 0.001, "white", 4)
    b.tube([(X0 + 0.285, TOP + 0.08, Z0 + 0.0445), (X0 + 0.264, TOP + 0.066, Z0 + 0.0445)], 0.001, "white", 4)
    # Inside the oven: black, ribbed, one rack still on its runners and one that is not.
    x0, y0, x1, y1 = OVEN
    deep = [[(x0, y0, Z1), (x1, y0, Z1), (x1, y1, Z1), (x0, y1, Z1)], [(x0 + 0.012, y0 + 0.012, Z1 - 0.02), (x1 - 0.012, y0 + 0.012, Z1 - 0.02), (x1 - 0.012, y1 - 0.012, Z1 - 0.02), (x0 + 0.012, y1 - 0.012, Z1 - 0.02)],
            [(x0 + 0.012, y0 + 0.012, 0.10), (x1 - 0.012, y0 + 0.012, 0.10), (x1 - 0.012, y1 - 0.012, 0.10), (x0 + 0.012, y1 - 0.012, 0.10)]]
    b.loft(deep, "soot", cap1=True, flip=False)
    for y in (0.40, 0.50):
        for x in (x0 + 0.018, x1 - 0.018):
            b.tube([(x, y, 0.14), (x, y, Z1 - 0.03)], 0.004, "soot", 5)
    for y, m in ((0.506, turned(0, 0, 0)), (0.338, turned(0.10, 0.12, 0.17))):
        c = np.array(((x0 + x1) / 2, y, 0.36))
        hw, hd = (x1 - x0) / 2 - 0.022, 0.19
        b.tube([c + np.array(p) @ m.T for p in ((-hw, 0, -hd), (hw, 0, -hd), (hw, 0, hd), (-hw, 0, hd), (-hw, 0, -hd))], 0.0032, "rack", 5, up=(0, 1, 0.01))
        for i in range(13):
            x = -hw + 2 * hw * (i + 1) / 14
            b.tube([c + np.array((x, 0, -hd)) @ m.T, c + np.array((x, 0, hd)) @ m.T], 0.0016, "rack", 4, caps=(False, False))
    # The door, down on its hinges and a little past level.
    w, h, t = X1 - X0 - 0.03, 0.40, 0.034
    m = turned(math.radians(97), 0, 0.015)
    pivot = np.array(((X0 + X1) / 2, 0.279, Z1 + 0.006))

    def hung(p, d):
        q = np.stack([p[:, 0], p[:, 1], np.reshape(d, -1)], 1) if len(np.shape(d)) else np.stack([p[:, 0], p[:, 1], np.full(len(p), d)], 1)
        return pivot + q @ m.T
    g = Grid(-w / 2, 0.0, w / 2, h, 0.0022)
    b.sheet(rotten(g, 81, 0.0), g, lambda p, d: hung(p, np.broadcast_to(d, (len(p),)) + t), 0.0014, "white", edge="broken", step=0.05, tol=0.0012, ring=0.006)
    lin = rect(-w / 2, 0.0, w / 2, h, 0.006, 3, 4)
    sides = np.array([[hung(np.array([p]), np.array([z]))[0] for p in lin] for z in (t, t * 0.5, 0.0)])
    b.loft(sides, "white", flip=True)
    inner = [rect(-w / 2 + i, i, w / 2 - i, h - i, 0.006, 3, 4) for i in (0.0, 0.028, 0.034, 0.16)]
    b.loft(np.array([[hung(np.array([p]), np.array([z]))[0] for p in ring] for ring, z in zip(inner, (0.0, 0.0, -0.012, -0.012))]), "soot", cap1=True, flip=True)
    for x in (-w * 0.34, w * 0.34):
        b.tube([hung(np.array([(x, h - 0.05)]), np.array([t]))[0], hung(np.array([(x, h - 0.05)]), np.array([t + 0.032]))[0]], 0.006, "chrome", 8)
    b.tube([hung(np.array([(x, h - 0.05)]), np.array([t + 0.034]))[0] for x in np.linspace(-w * 0.42, w * 0.42, 5)], 0.0075, "chrome", 10, up=(0.1, 1, 0.3))
    return b


# ---------------------------------------------------------------- what it is made of

def rusty(g, off=0.0):
    a, b, c = g.wide(g.noise(24, 6, 0.65, offset=off)), g.wide(g.noise(110, 5, 0.65, offset=off + 3)), g.wide(g.noise(380, 3, 0.6, offset=off + 5))
    col = g.mix(g.step(b * 0.6 + a * 0.5, 0.25, 0.8), (0.022, 0.014, 0.010), (0.068, 0.034, 0.018))
    col = g.mix(g.step(b * 0.5 + c * 0.45, 0.6, 0.82) * 0.7, col, (0.150, 0.068, 0.024))
    return g.shade(col, 0.65 + c * 0.7), b * 0.0005 + c * 0.0002


def white(g, burnt=False):
    u, v = g.flow()
    near, _, _, side = g.mask()
    n1, n2 = g.wide(g.noise(5.5, 7, 0.64, offset=3)), g.wide(g.noise(42, 6, 0.68, offset=8))
    n3 = g.wide(g.noise(220, 4, 0.62, offset=13))
    rcol, rh = rusty(g, 60)
    foot = 1.0 - g.step(g.y + (n1 - 0.5) * 0.14, 0.05, 0.24)
    field = n1 * 0.34 + n2 * 0.30 + near * 0.26 + foot * 0.24 + g.edge(0.008) * 0.10
    gone = g.step(field, 0.665, 0.68)
    rim = g.step(field, 0.58, 0.67) * (1.0 - gone)
    col = g.mix(n1, (0.345, 0.335, 0.285), (0.215, 0.20, 0.155))
    runs = g.step(g.wide(g.noise(2.2, 6, 0.62, stretch=(11, 0.55, 11), offset=40)) * 0.75 + n1 * 0.3, 0.5, 0.9)
    col = g.mix(runs * 0.62, col, (0.115, 0.074, 0.036))
    col = g.mix(foot * 0.55, col, (0.07, 0.05, 0.03))
    speck = g.step(n3 * 0.5 + n2 * 0.5, 0.68, 0.78)
    col = g.mix(speck * 0.6, col, (0.045, 0.034, 0.02))
    if burnt:
        ring = 1.0
        for x, z, r in ((0.155, 0.40, 0.083), (0.415, 0.42, 0.066), (0.155, 0.185, 0.066), (0.42, 0.185, 0.083)):
            dx, dz = g.x - (X0 + x), g.z - z
            ring = g.min(ring, g.step(g.math('SQRT', dx * dx + dz * dz) - r + (n2 - 0.5) * 0.03, 0.008, 0.05))
        col = g.mix((1.0 - ring) * (0.55 + n2 * 0.4), col, (0.022, 0.014, 0.009))
        col = g.mix(g.step(n1, 0.45, 0.8) * 0.4, col, (0.15, 0.13, 0.095))
    col = g.mix(rim * 0.65, col, (0.095, 0.046, 0.021))
    col = g.mix(g.math('MINIMUM', g.crease(0.025) * 0.85, 0.85), col, (0.022, 0.016, 0.010))
    steel = g.mix(g.step(n2, 0.3, 0.6), (0.024, 0.021, 0.019), rcol)
    return dict(color=g.mix(gone, col, steel), rough=g.lerp(gone, g.min(0.2 + n1 * 0.15 + runs * 0.22 + speck * 0.2 + foot * 0.2, 0.9), 0.88), metal=gone * 0.12,
                height=(1.0 - gone) * 0.0010 + rim * n2 * 0.0006 + gone * rh)


def broken(g):
    col, h = rusty(g, 90)
    return dict(color=col, rough=0.93, height=h)


def soot(g):
    n, f = g.wide(g.noise(14, 6, 0.65)), g.wide(g.noise(90, 5))
    return dict(color=g.mix(g.step(n * 0.6 + f * 0.4, 0.5, 0.75), g.mix(f, (0.009, 0.008, 0.007), (0.024, 0.020, 0.016)), (0.055, 0.030, 0.017)), rough=0.72 + f * 0.25, height=f * 0.0004)


def chrome(g):
    col, h = rusty(g, 20)
    a, f = g.wide(g.noise(30, 6, 0.65)), g.wide(g.noise(150, 5, 0.68))
    bad = g.step(a * 0.55 + f * 0.45 + g.crease(0.006) * 0.2, 0.42, 0.5)
    return dict(color=g.mix(bad, g.mix(a, (0.26, 0.25, 0.22), (0.12, 0.11, 0.09)), col), rough=g.lerp(bad, 0.28 + a * 0.25, 0.88), metal=0.9 - bad * 0.8, height=bad * h)


def knob(g):
    n, f = g.wide(g.noise(60, 5)), g.wide(g.noise(300, 4))
    return dict(color=g.mix(g.step(n, 0.4, 0.8), (0.012, 0.011, 0.010), (0.075, 0.06, 0.042)), rough=0.34 + n * 0.45, height=f * 0.0001)


def coil(g):
    n, f = g.wide(g.noise(50, 5)), g.wide(g.noise(260, 4))
    return dict(color=g.mix(g.step(n * 0.6 + f * 0.4, 0.42, 0.62), (0.017, 0.015, 0.014), g.mix(f, (0.045, 0.024, 0.014), (0.13, 0.062, 0.026))), rough=0.85, height=f * 0.0003)


RECIPES = dict(white=white, hob=lambda g: white(g, True), broken=broken, soot=soot, chrome=chrome, knob=knob, coil=coil, rack=broken, iron=broken)
body = cooker()
used = {p[2] for p in body.parts}
mats = {n: material(n, f, 0.08) for n, f in RECIPES.items() if n in used}
obs = [body.finish(mats, 34)]
kit.unwrap(obs, None, 0.003, 58)
kit.bake(obs, os.path.join(OUT, "cooker"), SIZE, SPP, SIZE // 2, "")
kit.export(obs, os.path.join(OUT, "cooker.glb"))
if PREVIEW:
    os.makedirs(PREVIEW, exist_ok=True)
    kit.baked_look(obs, os.path.join(OUT, "cooker"), "")
    kit.look(os.path.join(PREVIEW, "cooker.jpg"), (2.45, 1.5, 1.75), (3.37, 0.55, 0.45), 32, (1100, 1000), 24)
    kit.look(os.path.join(PREVIEW, "cooker_b.jpg"), (3.1, 1.28, 0.98), (3.37, 0.86, 0.45), 34, (1100, 700), 24)
