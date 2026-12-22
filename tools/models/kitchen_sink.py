"""The kitchen sink, its tap, and the worktop they sit in.

  blender -b --factory-startup -P tools/models/kitchen_sink.py -- [--draft] [--only sink|worktop] [--preview DIR]

Wall frame: x runs along the wall from the near end of the units, y up, z out from
the wall. `sink`: an enamelled steel sink in its steel frame, the tap standing on its
back ledge, and the skin of the water in it. `worktop`: a stone-grey slab with the
laminate coming off it, and the painted kerb between it and the tiles.

What went wrong, in order: the tap dripped for years, so its plate rusted and the rust
ran over the lip; the waste blocked, so brown water stands in the bowl and left its line;
where the enamel cracked at the lip the steel under it swelled and threw more of it off.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np                                                 # noqa: E402
import kitchen_kit as kit                                          # noqa: E402
from kitchen_form import Body, Grid, cells, contours, distance, fbm, flat, jag, perlin, rect, smooth, thin, turned, unit   # noqa: E402
from kitchen_kit import material                                   # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DRAFT = "--draft" in ARGS
ONLY = ARGS[ARGS.index("--only") + 1] if "--only" in ARGS else ""
PREVIEW = ARGS[ARGS.index("--preview") + 1] if "--preview" in ARGS else ""
OUT = os.path.join(kit.ROOT, "assets", "models", "own", "kitchen")
os.makedirs(OUT, exist_ok=True)
SIZE, SPP = (1024, 6) if DRAFT else (2048, 16)

LONG, DEEP, TOP = 2.98, 0.605, 0.92
SX = 1.50                       # middle of the sink
HOLE = (SX - 0.33, SX + 0.33, 0.185, 0.535)
WATER = 0.803
TX, TZ = SX - 0.045, 0.137      # the tap, on the back ledge

kit.reset()

# ---------------------------------------------------------------- shapes


def sink():
    s = Body("sink")

    def ring(x0, x1, z0, z1, r, y):
        p = rect(x0, -z1, x1, -z0, r, 8, 10)
        return np.stack([p[:, 0], np.full(len(p), y), -p[:, 1]], 1)
    outer = (SX - 0.405, SX + 0.405, 0.078, 0.588)

    def inset(i, r, y):
        return ring(outer[0] + i, outer[1] - i, outer[2] + i, outer[3] - i, max(r - i, 0.004), y)
    frame = [inset(0.0, 0.014, 0.9165), inset(0.0004, 0.014, 0.9235), inset(0.002, 0.014, 0.9268), inset(0.005, 0.014, 0.928), inset(0.0125, 0.014, 0.9282),
             inset(0.0155, 0.02, 0.9268), inset(0.0168, 0.02, 0.9235)]
    rings, mats = list(frame), ["trim"] * (len(frame) - 1) + ["enamel"]
    a, b = np.array((outer[0] + 0.018, outer[1] - 0.018, outer[2] + 0.018, outer[3] - 0.018)), np.array(HOLE)
    for k in np.linspace(0, 1, 6):
        e = a + (b - a) * k
        rings.append(ring(e[0], e[1], e[2], e[3], 0.02 + 0.055 * k, 0.9228 - 0.0035 * smooth(0, 1, k)))
        mats.append("enamel")
    y, i = 0.9193, 0.0

    def hole(i_, y_):
        return ring(HOLE[0] + i_, HOLE[1] - i_, HOLE[2] + i_, HOLE[3] - i_, 0.075, y_)
    lip = 0.021
    for t in np.radians([18, 36, 54, 70, 82]):
        rings.append(hole(lip * math.sin(t), y - lip * (1 - math.cos(t))))
        mats.append("enamel")
    i0, y0 = lip * math.sin(math.radians(82)), y - lip * (1 - math.cos(math.radians(82)))
    for k in np.linspace(0, 1, 7)[1:]:
        rings.append(hole(i0 + 0.013 * k, y0 - 0.102 * k))
        mats.append("enamel")
    i0, y0, f = i0 + 0.013, y0 - 0.102, 0.042
    for t in np.radians([16, 34, 52, 70, 84]):
        rings.append(hole(i0 + f * (1 - math.cos(t)), y0 - f * math.sin(t)))
        mats.append("enamel")
    last, yb = rings[-1], y0 - f
    drain = np.array((SX + 0.03, yb - 0.006, 0.36))
    way = unit(last - drain)
    for k in (0.25, 0.5, 0.75, 0.93):
        rings.append(last * (1 - k) + (drain + way * 0.046) * k + np.array((0, 0.002 * math.sin(k * math.pi), 0)))
        mats.append("enamel")
    for r, dy in ((0.046, 0.0), (0.0445, 0.0018), (0.039, 0.0016), (0.0365, -0.002), (0.034, -0.011), (0.012, -0.012)):
        rings.append(drain + way * np.array((r, 0, r)) + np.array((0, dy, 0)))
        mats.append("trim" if r > 0.03 else "dark")
    R = np.array(rings)
    # Pressed once, leaned on for years: nothing in it is quite flat or straight.
    n = len(frame)
    q = R.reshape(-1, 3)
    push = 0.0016 * fbm(q[:, 0], q[:, 2], 7.0, 3, 5) + 0.0006 * perlin(q[:, 0] * 33, q[:, 2] * 33 + q[:, 1] * 20, 8)
    R[..., 1] += push.reshape(R.shape[:2]) * np.concatenate([np.full(n, 0.6), np.ones(len(R) - n)])[:, None]
    R[n:, :, 0] += (0.0015 * perlin(q[:, 1] * 25, q[:, 2] * 14, 12)).reshape(R.shape[:2])[n:]
    R[n:, :, 2] += (0.0015 * perlin(q[:, 1] * 25, q[:, 0] * 11, 13)).reshape(R.shape[:2])[n:]
    s.loft(R, mats[:len(R) - 1])
    global LIP
    LIP = float(np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=2).mean(1))[len(frame) + 4])
    print("LIP", round(LIP, 4))
    # Strainer bars, and the outside of the bowl for whoever looks into the cupboard.
    for t in (0.4, 1.45, 2.5):
        w = np.array((math.cos(t), 0, math.sin(t))) * 0.036
        s.tube([drain - w + (0, -0.003, 0), drain + (0, -0.0045, 0), drain + w + (0, -0.003, 0)], 0.0021, "trim", 6)
    shell = [hole(-0.006, 0.905), hole(0.004, 0.88), hole(0.014, 0.80), hole(0.03, 0.752), hole(0.10, 0.742)]
    s.loft(shell, "trim", cap1=True, flip=True)
    s.lathe([(0.026, 0.0), (0.026, 0.05), (0.03, 0.05), (0.03, 0.07)], "trim", 14, (drain[0], 0.675, drain[2]))
    s.tube([(drain[0], 0.70, drain[2]), (drain[0], 0.60, drain[2]), (drain[0], 0.555, drain[2] - 0.03), (drain[0], 0.555, drain[2] - 0.10), (drain[0], 0.60, drain[2] - 0.14),
            (drain[0], 0.61, drain[2] - 0.22), (drain[0], 0.61, 0.0)], 0.02, "trim", 12)
    return s


def tap():
    t = Body("tap")
    y0 = 0.9218
    prof = [(0.0, 0.0), (0.0006, 0.0035), (-0.0008, 0.0062), (-0.0042, 0.0082), (-0.0062, 0.0125), (-0.0072, 0.0168), (-0.0092, 0.0198), (-0.0135, 0.0214)]
    rings = []
    for grow, h in prof:
        p = rect(TX - 0.083 - grow, -(TZ + 0.0265 + grow), TX + 0.083 + grow, -(TZ - 0.0265 - grow), 0.0262 + grow, 9, 4)
        rings.append(np.stack([p[:, 0], np.full(len(p), y0 + h), -p[:, 1]], 1))
    R = np.array(rings)
    q = R.reshape(-1, 3)
    R[..., 1] += (0.0004 * perlin(q[:, 0] * 160, q[:, 2] * 160, 3)).reshape(R.shape[:2])
    t.loft(R, "iron", cap1=True)
    base = y0 + 0.0208
    body = [(0.0178, -0.001), (0.0184, 0.0014), (0.018, 0.0034), (0.0156, 0.0052), (0.0132, 0.0078), (0.0136, 0.0112), (0.0158, 0.0165), (0.0166, 0.0225), (0.0158, 0.0285),
            (0.0134, 0.0345), (0.0104, 0.0392), (0.0088, 0.0422), (0.0098, 0.0442), (0.0096, 0.0466), (0.0076, 0.0486)]
    for side, way, seed in ((-1, (-1.0, 0.06, 0.30), 1), (1, (0.90, 0.20, -0.26), 2)):
        x = TX + side * 0.056
        t.lathe(body, "iron", 24, (x, base, TZ), wob=0.0003, seed=seed)
        c = np.array((x, base + 0.0575, TZ))
        t.lathe([(0.0118 * math.sin(a), -0.0118 * math.cos(a)) for a in np.linspace(0.25, math.pi, 11)], "iron", 20, c, wob=0.0003, seed=seed + 4)
        w = unit(np.array(way))
        run = [0.006, 0.0125, 0.0165, 0.024, 0.034, 0.045, 0.055, 0.0625, 0.0675, 0.0705, 0.0718]
        rad = [0.0072, 0.0066, 0.0056, 0.0053, 0.0062, 0.0079, 0.0089, 0.0086, 0.0068, 0.0040, 0.0008]
        t.tube([c + w * r + np.array((0, 0.0025 * math.sin(r * 38), 0)) for r in run], rad, "iron", 16, 0.92, caps=(False, True), wob=0.0003, seed=seed + 8)
    t.lathe([(0.0198, -0.001), (0.0204, 0.0016), (0.0198, 0.0042), (0.0178, 0.0066), (0.0166, 0.0108), (0.0171, 0.0168), (0.0166, 0.0215), (0.0146, 0.0252), (0.0118, 0.0272), (0.0106, 0.0285)],
            "iron", 24, (TX, base, TZ), wob=0.0003, seed=21)
    turn = np.array((math.sin(0.50), 0.0, math.cos(0.50)))
    r, h1 = 0.054, 0.150
    path = [np.array((TX, base + y, TZ)) for y in (0.018, 0.03, 0.045, 0.06, 0.08, 0.1, 0.12, 0.137)]
    for a in np.radians(np.linspace(0, 187, 21)):
        path.append(np.array((TX, base + h1 + r * math.sin(a), TZ)) + turn * r * (1 - math.cos(a)))
    end = unit(path[-1] - path[-2])
    path.append(path[-1] + end * 0.006)
    t.tube(path, 0.0104, "iron", 20, caps=(False, False), wob=0.00035, seed=30)
    tip = path[-1]
    t.lathe([(0.0105, -0.0135), (0.0128, -0.0128), (0.0134, -0.0105), (0.0134, -0.0005), (0.0128, 0.0012), (0.0121, 0.0018), (0.0120, 0.0062), (0.0113, 0.0070), (0.0096, 0.0068), (0.0092, 0.0), (0.0, -0.001)],
            "iron", 22, tip, end, mats=["iron"] * 8 + ["dark"] * 2, wob=0.0002, seed=33)
    print("NOZZLE", (tip + end * 0.007).round(4).tolist())
    return t


def water_skin():
    s = Body("water")
    g = Grid(HOLE[0], -HOLE[3], HOLE[1], -HOLE[2], 0.004, 2)
    F = g.inside(0.075) - 0.02
    s.sheet(F, g, flat((0, WATER, 0), (1, 0, 0), (0, 0, -1)), 0.0, "water", step=0.05, tol=0.0015, ring=0)
    return s


def leaf(body, at, size, turn, seed, bend, lean=(0.0, 0.0)):
    """A dead ivy leaf as it dried: five points, a crooked stalk, its edges rolled up."""
    g = Grid(-size, -size, size, size, size / 34, 2)
    a = np.arctan2(g.x + 0.12 * size * fbm(g.x, g.y, 1.2 / size, 2, seed), g.y + 0.12 * size * fbm(g.x, g.y, 1.2 / size, 2, seed + 5))
    r = 0.47 - 0.28 * np.exp(-((np.abs(a) - math.pi) / 0.30) ** 2)
    rng = np.random.default_rng(seed)
    for where, high, wide in ((0.0, 0.50, 0.42), (1.05, 0.30, 0.38), (-1.05, 0.30, 0.38), (2.15, 0.16, 0.42), (-2.15, 0.16, 0.42)):
        r = r + high * rng.uniform(0.7, 1.05) * np.exp(-((a - where) / wide) ** 2)
    F = r * size - np.hypot(g.x, g.y) + 0.03 * size * fbm(g.x, g.y, 5 / size, 2, seed + 9)
    m = turned(lean[0], turn, lean[1])
    k = rng.uniform(-1, 1, 3)

    def lay(p, d):
        u, v = p[:, 0] / size, p[:, 1] / size
        h = bend * size * (0.55 * u * u * (1 + k[0] * v) + 0.30 * v * v * (1 + k[1] * u) - 0.10 * np.abs(u) + 0.10 * k[2] * np.sin(4.0 * v + 3 * u))
        return np.array(at) + np.stack([p[:, 0] * (1 - 0.2 * bend * np.abs(u)), h + np.reshape(d, -1), -p[:, 1]], 1) @ m.T
    body.sheet(F, g, lay, 0.0004, "leaf", under="leaf", step=size * 0.26, tol=size * 0.022, small=1e-6, ring=0, own=float(rng.random()))
    stalk = [np.array(at) + np.array((k[0] * 0.10 * size * s * s, 0.06 * size * s + 0.0006, 0.16 * size + 0.62 * size * s)) @ m.T for s in (0.0, 0.35, 0.7, 1.0)]
    body.tube(stalk, [0.0010, 0.0008, 0.0008, 0.0012], "leaf", 4)


def litter():
    """What has blown and fallen into the bowl: leaves on the skin of the water, enamel and paint chips, one twig."""
    b = Body("litter")
    y = WATER + 0.0012
    spots = [(-0.17, 0.40, 0.040, 0.7), (-0.10, 0.44, 0.032, 2.2), (0.04, 0.45, 0.044, 4.0), (0.10, 0.405, 0.027, 5.3), (0.21, 0.44, 0.036, 1.2), (0.235, 0.33, 0.030, 3.1), (0.02, 0.27, 0.025, 0.2), (-0.225, 0.29, 0.034, 5.0), (0.16, 0.26, 0.028, 2.7)]
    for k, (x, z, size, turn) in enumerate(spots):
        leaf(b, (SX + x, y + 0.0015 * (k % 3), z), size, turn, 300 + k, 0.35 + 0.28 * (k % 4), ((k % 3 - 1) * 0.09, (k % 2) * 0.08))
    for k, (x, z, size) in enumerate([(-0.04, 0.35, 0.020), (0.13, 0.35, 0.016), (-0.15, 0.31, 0.013), (0.075, 0.30, 0.011), (-0.215, 0.45, 0.017), (0.19, 0.37, 0.010)]):
        flake(b, (SX + x, y, z), size, k * 1.9, 60 + k, "chip", "chip", 0.25 + 0.1 * k)
    b.tube([(SX - 0.13, y + 0.001, 0.36), (SX - 0.07, y + 0.004, 0.385), (SX - 0.015, y + 0.002, 0.40), (SX + 0.05, y + 0.006, 0.43), (SX + 0.085, y + 0.018, 0.47)], [0.0022, 0.0019, 0.0021, 0.0016, 0.0010], "leaf", 6, wob=0.0004)
    # Two on the ledge, where the wind left them.
    leaf(b, (SX + 0.30, 0.9285, 0.145), 0.036, 2.0, 340, 0.9)
    leaf(b, (SX - 0.36, 0.9275, 0.40), 0.030, 4.4, 341, 0.75)
    return b


def worktop():
    w = Body("worktop")
    g = Grid(0.0, -DEEP, LONG, 0.0, 0.0025)
    X, Z = g.x, -g.y
    wx, wy = jag(g.x, g.y, 40, 0.5)
    front = DEEP - Z
    # The front edge has been knocked and has crumbled where it stays wet.
    bite = 0.007 * smooth(0.0, 0.8, fbm(g.x, g.y, 7.0, 4, 50) + 0.45 * fbm(g.x, g.y, 38.0, 3, 51)) + 0.0025
    edge = front - bite
    for cx, rx, rz in ((0.32, 0.075, 0.03), (0.86, 0.035, 0.016), (1.02, 0.12, 0.022), (2.06, 0.055, 0.038), (2.62, 0.10, 0.028), (2.93, 0.09, 0.07)):
        q = np.hypot((g.x - cx) / rx, (-g.y - DEEP) / rz) + 0.30 * fbm(g.x, g.y, 1.1 / rx, 4, 53)
        edge = np.minimum(edge, (q - 1.0) * min(rx, rz))
    whole = np.minimum(np.minimum(edge, np.minimum(X - 0.002, LONG - 0.003 - X)), Z)
    cut = np.maximum(np.abs(X - SX) - 0.392, np.abs(Z - 0.333) - 0.242)
    slab = np.minimum(whole, cut)
    near = distance(slab > 0, g.g, 0.05)
    hollow = 0.0035 * smooth(0.25, 0.7, fbm(g.x, g.y, 6.0, 4, 60))

    def rounded(p):
        k = g.read(near, p)
        f = 1.0 - np.clip(k / 0.010, 0, 1)
        return -0.0065 * f * f - g.read(hollow, p) * smooth(0.0, 0.02, k)
    base = flat((0, 0.88, 0), (1, 0, 0), (0, 0, -1))
    w.sheet(slab, g, base, 0.04, "stone", depth=rounded, step=0.08, tol=0.0016, ring=0.0042, wob=0.0040, fine=0.018)
    # The laminate: gone round the sink, along the front, and wherever a pan stood wet.
    wet = 1.0 - np.clip(np.maximum(np.maximum(np.abs(X - SX) - 0.405, 0) / 0.32, 0), 0, 1)
    F = 0.030 - 0.055 * wet + 0.055 * fbm(wx, wy, 3.1, 4, 70) + 0.012 * fbm(wx, wy, 14, 3, 71)
    F = np.minimum(F, slab - 0.0015 - 0.004 * (1 + fbm(wx, wy, 11, 3, 72)))
    F = np.minimum(F, np.maximum(np.abs(X - SX) - 0.409, np.abs(Z - 0.333) - 0.258))
    for cx, cz, rx, rz in ((2.35, 0.3, 0.16, 0.1), (0.55, 0.45, 0.2, 0.09), (2.8, 0.2, 0.1, 0.12)):
        F = np.minimum(F, -g.blob(cx, -cz, rx, rz, 0.5, 9.0, 90 + int(cx * 10)))
    ld = distance(F > 0, g.g, 0.08)
    up = smooth(-0.1, 0.5, fbm(g.x, g.y, 5.0, 2, 80))

    def curl(p):
        k = 1.0 - np.clip(g.read(ld, p) / 0.045, 0, 1)
        return 0.0405 - 0.04 + 0.016 * g.read(up, p) * k ** 2.4 + 0.0006
    lid = flat((0, 0.92, 0), (1, 0, 0), (0, 0, -1))
    w.sheet(F, g, lid, 0.0016, "laminate", edge="laminate_edge", depth=lambda p: curl(p) - 0.0009, step=0.045, tol=0.0011, ring=0.012, under="laminate_edge",
            lift=lambda p: g.read(up, p) * (1 - np.clip(g.read(ld, p) / 0.045, 0, 1)), own=0.0)
    # Pieces of it that came right away.
    rng = np.random.default_rng(5)
    for k in range(13):
        cx = [2.2, 2.42, 2.3, 2.6, 0.3, 0.7, 2.75, 2.1, 0.9, 2.5, 0.5, 2.86, 0.12][k]
        cz = float(rng.uniform(0.12, 0.5))
        size = float(rng.uniform(0.018, 0.055))
        flake(w, (cx, 0.9215 + 0.002 * rng.random(), cz), size, float(rng.uniform(0, 6.28)), 20 + k, "laminate", "laminate_edge", float(rng.uniform(0.15, 0.6)))
    return w


def flake(body, at, size, turn, seed, mat, edge, bend, thick=0.0014):
    """A torn-off piece lying where it fell: any outline but a neat one, and curled."""
    g = Grid(-size * 1.6, -size * 1.2, size * 1.6, size * 1.2, max(0.0012, size / 40), 2)
    wx, wy = jag(g.x + seed, g.y, seed, 0.9, 0.35)
    F = (1 - np.hypot((wx - seed) / (size * 1.35), wy / (size * 0.85))) * size
    c, s = math.cos(turn), math.sin(turn)
    r = size / max(bend, 0.05)

    def lay(p, d):
        a = p[:, 0] / r
        x, y = np.sin(a) * (r - d), r - np.cos(a) * (r - d)
        return np.stack([at[0] + x * c - p[:, 1] * s, at[1] + y, at[2] - (x * s + p[:, 1] * c)], 1)
    body.sheet(F, g, lay, thick, mat, edge=edge, under=edge, step=size * 0.5, tol=0.0008, small=1e-5, ring=0, own=0.3 + 0.05 * (seed % 9))


def kerb():
    k = Body("kerb")
    high, thick, r = 0.118, 0.032, 0.014
    line = [(0, thick, -0.002), (high - r, thick, high - r)]     # (length along, z, y)
    arc = 0.5 * math.pi * r
    for a in np.linspace(0, 1, 6)[1:]:
        line.append((high - r + arc * a, thick - r + r * math.cos(a * math.pi / 2), high - r + r * math.sin(a * math.pi / 2)))
    line.append((high - r + arc + thick - r, 0.0, high))
    line = np.array(line)
    total = line[-1, 0]

    def wrap(p, d):
        z, y = np.interp(p[:, 1], line[:, 0], line[:, 1]), np.interp(p[:, 1], line[:, 0], line[:, 2])
        a = np.clip((p[:, 1] - (high - r)) / arc, 0, 1) * math.pi / 2
        d = np.reshape(d, -1)
        return np.stack([p[:, 0], TOP + y + np.sin(a) * d, z + np.cos(a) * d], 1)
    g = Grid(0.0, 0.0, LONG, total, 0.002)
    wx, wy = jag(g.x, g.y, 140, 0.6, 0.7)
    full = g.inside(0.0) + 0.0008
    # Broken out along the top here and there, down to the stones in it.
    out = np.full(g.x.shape, -1.0, np.float32)
    for cx, cy, rx, ry in ((0.24, 0.10, 0.10, 0.05), (1.02, 0.115, 0.05, 0.028), (1.66, 0.09, 0.075, 0.055), (2.18, 0.12, 0.13, 0.03), (2.7, 0.05, 0.06, 0.05), (1.32, 0.02, 0.07, 0.03)):
        q = (1.0 - np.hypot((wx - cx) / rx, (wy - cy) / ry)) * min(rx, ry)
        out = np.maximum(out, q)
    gouge = smooth(0.0, 0.012, out) * (0.007 + 0.004 * fbm(g.x, g.y, 40, 3, 150))
    k.sheet(full, g, wrap, 0.0, "stone", depth=lambda p: -g.read(gouge, p) + 0.0007 * perlin(p[:, 0] * 60, p[:, 1] * 60, 7), step=(0.022, 0.013), tol=0.002, ring=0)
    F = np.minimum(full + 0.0002, -out - 0.0015 + 0.004 * fbm(wx, wy, 22, 3, 160))
    F = np.minimum(F, 0.022 + 0.05 * fbm(wx, wy, 4.2, 4, 170) + 0.006 * fbm(wx, wy, 25, 2, 171))
    nd = distance(F > 0, g.g, 0.05)
    up = smooth(0.0, 0.5, fbm(g.x, g.y, 8, 2, 180))
    k.sheet(F, g, wrap, 0.0022, "paint", edge="paint_edge", depth=lambda p: 0.0004 + 0.005 * g.read(up, p) * (1 - np.clip(g.read(nd, p) / 0.018, 0, 1)) ** 2,
            step=(0.05, 0.012), tol=0.0011, ring=0.006, lift=lambda p: g.read(up, p) * (1 - np.clip(g.read(nd, p) / 0.018, 0, 1)))
    return k


# ---------------------------------------------------------------- what each is made of

RUST_DARK, RUST_BROWN, RUST_ORANGE = (0.023, 0.014, 0.010), (0.066, 0.033, 0.018), (0.150, 0.068, 0.024)


def rusting(g, scale=1.0, off=0.0):
    """Colour, height and roughness of iron that has been rusting for fifty years: scabs over pits, orange where it is newest."""
    a = g.wide(g.noise(26 * scale, 6, 0.65, offset=off))
    b = g.wide(g.noise(120 * scale, 5, 0.65, offset=off + 3))
    c = g.wide(g.noise(420 * scale, 3, 0.6, offset=off + 5))
    scab = g.step(a * 0.55 + b * 0.45, 0.42, 0.6)
    col = g.mix(g.step(b * 0.6 + a * 0.5, 0.25, 0.8), RUST_DARK, RUST_BROWN)
    col = g.mix(g.step(b * 0.5 + c * 0.35 + (1.0 - scab) * 0.25, 0.62, 0.85) * 0.75, col, RUST_ORANGE)
    col = g.shade(col, 0.55 + c * 0.7)
    return col, scab * 0.00055 + b * 0.0004 + c * 0.00014, 0.56 + (1.0 - scab) * 0.3 - c * 0.14


def iron(g):
    """The tap: chrome that has let go in flakes, a grey bloom of zinc and lime, rust under all of it."""
    rcol, rh, rr = rusting(g)
    a = g.wide(g.noise(21, 6, 0.62, offset=9))
    f = g.wide(g.noise(95, 6, 0.7, offset=12))
    kept = g.step(a * 0.62 + f * 0.40 + g.edge(0.004) * 0.12 - g.crease(0.010) * 0.55, 0.60, 0.65)
    film = g.step(a * 0.5 + f * 0.5, 0.36, 0.60) * (1.0 - kept)
    smear = g.wide(g.noise(60, 4, stretch=(1, 0.25, 1), offset=30))
    chrome = g.mix(smear, (0.25, 0.24, 0.215), (0.105, 0.095, 0.08))
    col = g.mix(film * 0.55, rcol, (0.125, 0.10, 0.074))
    col = g.mix(kept, col, chrome)
    col = g.mix(g.math('MINIMUM', g.crease(0.008) * 0.9, 0.85), col, (0.016, 0.010, 0.007))
    return dict(color=col, rough=g.lerp(kept, g.lerp(film, rr * 0.72, 0.36), 0.2 + smear * 0.2), metal=kept * 0.92 + film * 0.35,
                height=rh * (1.0 - kept) + kept * 0.00062 - g.step(f, 0.86, 0.95) * kept * 0.0003)


def dark(g):
    return dict(color=(0.01, 0.009, 0.007), rough=0.8)


def trim(g):
    """Stainless strip: dulled, scratched one way, rust creeping in from the crack beside it."""
    rcol, rh, rr = rusting(g, 1.3, 40)
    g.flow()
    line = g.wide(g.fnoise(6, 900, 3, offset=2))
    a = g.wide(g.noise(9, 6, 0.65, offset=17))
    f = g.wide(g.noise(80, 6, 0.7, offset=22))
    bad = g.step(a * 0.55 + f * 0.35 + g.crease(0.012) * 0.45, 0.72, 0.8)
    col = g.mix(a, (0.40, 0.395, 0.37), (0.22, 0.21, 0.185))
    col = g.shade(col, 0.82 + line * 0.3)
    col = g.mix(g.step(a * 0.6 + f * 0.3, 0.45, 0.8) * 0.45, col, (0.13, 0.085, 0.05))
    return dict(color=g.mix(bad, col, rcol), rough=g.lerp(bad, 0.26 + a * 0.2 + line * 0.08, rr), metal=0.92 - bad * 0.8, height=bad * rh + line * 0.00002)


def enamel(g):
    u, v = g.flow()
    y = g.y
    below = v - LIP                         # LIP: where along the profile the bowl begins
    rcol, rh, rr = rusting(g, 1.0, 70)
    n1 = g.wide(g.noise(9, 6, 0.62, offset=3))
    n2 = g.wide(g.noise(46, 6, 0.68, offset=8))
    n3 = g.wide(g.noise(210, 4, 0.6, offset=12))
    bowl = g.step(below, -0.010, 0.012)     # water runs down here; on the flat it only stands
    # Under the tap: everything it dripped came this way first.
    tapside = (1.0 - g.step(g.z, 0.19, 0.24)) * (1.0 - g.step(g.abs(g.x - (TX - 0.03)), 0.05, 0.19))
    # Rust starts where the lip cracked and runs from there, narrower as it goes.
    src = g.wide(g.fnoise(13, 0.0, 3, 0.6, 31))
    src2 = g.wide(g.fnoise(41, 0.0, 3, 0.6, 37))
    length = src * src * src * 0.18 + src2 * src2 * src * 0.20 + tapside * (0.055 + src2 * 0.11) - 0.030
    run = g.step(length - below + (n2 - 0.5) * 0.02, -0.006, 0.02) * g.step(below, -0.012, 0.006) * (0.45 + 0.55 * g.step(n2, 0.2, 0.7))
    core = g.step(length * 0.62 - below + (n2 - 0.5) * 0.03, -0.004, 0.012) * g.step(below, -0.010, 0.006)
    # Where the enamel has gone: round the plate of the tap, at the lip, and one good piece out of the back wall.
    bx, by = (g.x - (SX - 0.02)) / 0.044, (g.y - 0.872) / 0.019
    piece = 1.0 - g.math('SQRT', bx * bx + by * by) + (n1 - 0.5) * 0.9 + (n2 - 0.5) * 0.7 - g.step(g.z, 0.24, 0.26) * 9.0
    ring = 1.0 - g.step(g.abs(below - 0.004), 0.0, 0.03)
    field = n1 * 0.40 + n2 * 0.30 + src * 0.09 * ring * bowl + tapside * 0.17 * g.step(n1, 0.2, 0.6) + ring * 0.03 + g.edge(0.012) * 0.1
    gone = g.max(g.step(field, 0.715, 0.725), g.step(piece, 0.0, 0.035))
    rim = g.max(g.step(field, 0.665, 0.715), g.step(piece, -0.16, 0.0)) * (1.0 - gone)
    # The colour of the enamel itself, and the brown the water put into it.
    col = g.mix(n1, (0.300, 0.282, 0.235), (0.135, 0.118, 0.086))
    craze = (1.0 - g.step(g.cells(26, 'DISTANCE_TO_EDGE', 5, 0.012), 0.0, 0.02)) * g.step(n1, 0.3, 0.7)
    col = g.mix(craze * 0.4 * n1, col, (0.10, 0.07, 0.04))
    level = y + (n1 - 0.5) * 0.012 + (n2 - 0.5) * 0.006
    soak = 1.0 - g.step(level, WATER - 0.004, WATER + 0.018)
    tide = g.step(level, WATER - 0.006, WATER + 0.004) * (1.0 - g.step(level, WATER + 0.006, WATER + 0.022))
    grime = g.lerp(bowl, n2 * 0.6 + n1 * 0.4, g.wide(g.fnoise(26, 5, 6, 0.65, 44)))
    soot = g.wide(g.noise(7, 7, 0.68, offset=58))
    col = g.mix(g.step(soot * 0.75 + n2 * 0.25, 0.32, 0.60) * 0.82, col, (0.074, 0.054, 0.033))
    col = g.mix((0.35 + g.step(below, -0.01, 0.09) * 0.6) * grime, col, (0.080, 0.049, 0.025))
    # What the rust let go of dried on the flat in rings and splashes.
    splash = g.step(n1 * 0.42 + n2 * 0.33 + g.wide(g.noise(19, 5, 0.6, offset=91)) * 0.35, 0.50, 0.70)
    col = g.mix(splash * 0.55, col, g.mix(n2, (0.046, 0.026, 0.014), (0.105, 0.052, 0.023)))
    # Along the steel frame it was never wiped: black there, and orange where the frame weeps.
    bank = (1.0 - g.step(v + (n2 - 0.5) * 0.016, 0.014, 0.034)) * (0.55 + n1 * 0.45)
    col = g.mix(bank * 0.8, col, g.mix(g.step(n1 * 0.6 + n2 * 0.4, 0.45, 0.62), (0.036, 0.025, 0.016), (0.100, 0.046, 0.019)))
    stand = tapside * (1.0 - bowl) * g.step(n1 * 0.45 + n2 * 0.55, 0.22, 0.55)
    col = g.mix(stand * 0.85, col, g.mix(n2, (0.040, 0.021, 0.012), (0.120, 0.052, 0.019)))
    pock = g.cells(75, offset=11)
    pit = (1.0 - g.step(pock, 0.05, 0.13)) * g.step(n1 * 0.5 + src * 0.3 + tapside * 0.3, 0.42, 0.7)
    halo = (1.0 - g.step(pock, 0.10, 0.42)) * g.step(n1 * 0.5 + src * 0.3 + tapside * 0.3, 0.42, 0.7)
    col = g.mix(halo * 0.45, col, (0.115, 0.058, 0.026))
    col = g.mix(run * (0.60 + n2 * 0.40), col, g.mix(n2, (0.066, 0.031, 0.014), (0.138, 0.058, 0.020)))
    col = g.mix(core * 0.88, col, (0.043, 0.021, 0.012))
    col = g.mix(pit * 0.9, col, (0.028, 0.015, 0.010))
    col = g.mix(soak * 0.85, col, g.mix(n2, (0.034, 0.021, 0.011), (0.066, 0.041, 0.021)))
    col = g.mix(tide * 0.7, col, (0.028, 0.017, 0.009))
    col = g.mix(rim * 0.55, col, (0.13, 0.055, 0.022))
    col = g.mix(g.math('MINIMUM', g.crease(0.014) * 0.9 + g.step(n3 * 0.6 + n2 * 0.4, 0.70, 0.8) * 0.5, 0.85), col, (0.04, 0.025, 0.014))
    steel = g.mix(g.step(n2 * 0.6 + n3 * 0.4, 0.35, 0.7), (0.045, 0.040, 0.037), rcol)
    scabby = g.max(core * 0.9, rim * 0.6, pit * 0.7)
    return dict(color=g.mix(gone, col, steel),
                rough=g.lerp(gone, g.min(0.20 + n1 * 0.14 + run * 0.22 + grime * 0.12 + scabby * 0.25, 0.9), 0.55 + n2 * 0.3),
                metal=gone * 0.25,
                height=(1.0 - gone) * 0.0011 + rim * n2 * 0.0007 + g.max(gone, scabby) * rh * 2.2 - craze * 0.00012 + n1 * 0.0003)


def leaf_skin(g):
    """Dead leaf: brown gone black at the edge, veins still pale in it."""
    u, v = g.flow()
    near, _, own, _ = g.mask()
    n1, n2 = g.wide(g.noise(60, 5, 0.65, offset=4)), g.wide(g.noise(330, 4, 0.6, offset=6))
    col = g.mix(own, (0.040, 0.022, 0.011), (0.074, 0.046, 0.021))
    col = g.mix(n1 * 0.7, col, (0.030, 0.020, 0.011))
    rib = 1.0 - g.step(g.abs(u), 0.0002, 0.0009)
    side = 1.0 - g.step(g.abs(g.abs(u) - g.abs(v) * 0.9 - 0.001), 0.0002, 0.0008)
    col = g.mix(g.max(rib, side * 0.6) * 0.45, col, (0.105, 0.074, 0.040))
    return dict(color=g.shade(col, 0.7 + n2 * 0.6), rough=0.42 + n1 * 0.4, height=n2 * 0.0002 - g.max(rib, side) * 0.0002)


def chip(g):
    n = g.wide(g.noise(70, 5, 0.65, offset=2))
    return dict(color=g.mix(n, (0.105, 0.090, 0.066), (0.040, 0.027, 0.016)), rough=0.5, height=n * 0.0002)


def stone(g):
    """Cast slab: sand and grit in cement, blackened wherever the laminate let the water in."""
    r, _, _, side = g.mask()
    big = g.scan("cracked_concrete_wall", "diff", 0.9)
    fine = g.scan("grey_plaster_02", "diff", 0.42, 0.37)
    lum = g.grey(fine)
    n1, n2 = g.wide(g.noise(5, 6, 0.62, offset=3)), g.wide(g.noise(38, 6, 0.68, offset=6))
    grit = g.cells(120, offset=4)
    pebble = g.step(1.0 - grit, 0.62, 0.75) * g.step(n2, 0.35, 0.6)
    col = g.shade(g.times(g.mix(0.5, fine, big), (1.0, 0.97, 0.92)), 0.42 + n1 * 0.55)
    col = g.mix(0.45, col, g.mix(n2, (0.10, 0.095, 0.082), (0.21, 0.20, 0.175)))
    col = g.mix(pebble * side * 0.7, col, g.mix(n1, (0.10, 0.10, 0.10), (0.30, 0.27, 0.22)))
    stain = g.step(g.wide(g.noise(3.1, 6, 0.6, offset=21)), 0.4, 0.75)
    col = g.mix(stain * 0.6, col, (0.045, 0.034, 0.022))
    beside = 1.0 - g.step(g.abs(g.x - SX), 0.40, 0.95)
    rusty = g.step(n1 * 0.45 + n2 * 0.30 + beside * 0.28, 0.50, 0.72)
    col = g.mix(rusty * 0.80, col, g.mix(n2, (0.040, 0.021, 0.011), (0.118, 0.054, 0.022)))
    col = g.mix(g.math('MINIMUM', g.crease(0.03) * 0.9, 0.85), col, (0.03, 0.025, 0.018))
    return dict(color=col, rough=0.92 - stain * 0.3 - rusty * 0.25, height=lum * 0.0016 + pebble * 0.0012 + n2 * 0.0008)


def laminate(g):
    near, lift, own, side = g.mask()
    n1, n2 = g.wide(g.noise(4.4, 7, 0.64, offset=2 )), g.wide(g.noise(33, 6, 0.68, offset=7))
    n3 = g.wide(g.noise(170, 4, 0.6, offset=9))
    crack = (1.0 - g.step(g.cells(8, 'DISTANCE_TO_EDGE', 3, 0.045), 0.0, 0.007)) * g.step(n1 * 0.6 + near * 0.5, 0.36, 0.55)
    fleck = g.step(g.noise(240, 2, offset=1), 0.55, 0.62)
    col = g.mix(n1, (0.30, 0.285, 0.24), (0.17, 0.15, 0.115))
    col = g.mix(fleck * 0.35, col, (0.12, 0.115, 0.10))
    ringx, ringz = g.x - 2.52, g.z - 0.42
    pan = g.math('SQRT', ringx * ringx + ringz * ringz)
    scorch = (1.0 - g.step(g.abs(pan - 0.088), 0.004, 0.016)) * g.step(n2, 0.1, 0.5)
    col = g.mix(scorch * 0.6, col, (0.05, 0.03, 0.017))
    spill = g.step(n1 * 0.7 + n2 * 0.3, 0.46, 0.53)
    col = g.mix(spill * 0.6, col, (0.115, 0.078, 0.045))
    tarry = g.step(g.wide(g.noise(6.5, 7, 0.66, offset=33)) * 0.7 + n2 * 0.3, 0.60, 0.70)
    col = g.mix(tarry * 0.75, col, (0.038, 0.024, 0.014))
    leak = (1.0 - g.step(g.abs(g.x - SX), 0.41, 0.62)) * g.step(n1 * 0.5 + n2 * 0.5, 0.35, 0.65)
    col = g.mix(leak * 0.7, col, (0.085, 0.043, 0.021))
    old = g.step(g.wide(g.noise(2.3, 6, 0.62, offset=47)) * 0.7 + n2 * 0.3, 0.50, 0.62)
    col = g.mix(old * 0.72, col, g.mix(n2, (0.036, 0.021, 0.012), (0.098, 0.050, 0.022)))
    # Water got in at the edge and rose through it; the lifted rim dried out pale.
    col = g.mix(near * (0.45 + n2 * 0.5) * (1.0 - lift * 0.6), col, (0.085, 0.052, 0.027))
    col = g.mix(crack * 0.75, col, (0.03, 0.022, 0.014))
    dust = g.step(n1 * 0.5 + n3 * 0.3 + n2 * 0.3, 0.35, 0.8) * g.step(g.up, 0.6, 0.98)
    col = g.mix(dust * 0.5, col, (0.215, 0.19, 0.145))
    col = g.mix(g.math('MINIMUM', g.crease(0.02) * 0.9, 0.85), col, (0.03, 0.023, 0.015))
    return dict(color=col, rough=g.min(0.38 + dust * 0.5 + near * 0.3 + spill * 0.1, 0.95), height=crack * -0.0005 + n3 * 0.00012 + dust * n2 * 0.0004)


def laminate_edge(g):
    n = g.wide(g.noise(60, 5, 0.65))
    return dict(color=g.mix(n, (0.06, 0.036, 0.02), (0.17, 0.11, 0.062)), rough=0.95, height=n * 0.0004)


def paint(g):
    """Gloss paint on the kerb: cracked down from the top, brown where the wall behind it wept."""
    u, v = g.flow()
    near, lift, own, side = g.mask()
    n1, n2 = g.wide(g.noise(5.2, 7, 0.64, offset=11)), g.wide(g.noise(40, 6, 0.68, offset=14))
    n3 = g.wide(g.noise(200, 4, 0.62, offset=19))
    col = g.mix(n1, (0.335, 0.32, 0.27), (0.20, 0.185, 0.14))
    weep = g.wide(g.fnoise(34, 0.0, 4, 0.65, 51))
    reach = weep * weep * 0.12
    run = g.step(reach - (0.13 - v) + (n2 - 0.5) * 0.03, -0.01, 0.03)
    col = g.mix(run * (0.5 + n2 * 0.4), col, (0.115, 0.066, 0.03))
    foot = 1.0 - g.step(v + (n2 - 0.5) * 0.02, 0.004, 0.034)
    col = g.mix(foot * 0.8, col, (0.05, 0.034, 0.018))
    crack = (1.0 - g.step(g.cells(6.5, 'DISTANCE_TO_EDGE', 7, 0.06), 0.0, 0.007)) * g.step(n1 * 0.6 + near * 0.4 + v * 1.6, 0.42, 0.6)
    col = g.mix(crack * 0.8, col, (0.03, 0.022, 0.015))
    col = g.mix(near * (0.3 + n2 * 0.5), col, (0.12, 0.075, 0.036))
    speck = g.step(n3 * 0.55 + n2 * 0.45, 0.70, 0.78)
    col = g.mix(speck * 0.55, col, (0.045, 0.036, 0.022))
    mould = g.step(n1 * 0.6 + n2 * 0.3 + foot * 0.25, 0.66, 0.8)
    col = g.mix(mould * 0.6, col, (0.035, 0.037, 0.02))
    return dict(color=col, rough=g.min(0.34 + n1 * 0.2 + run * 0.15 + foot * 0.2 + near * 0.2, 0.92), height=crack * -0.0006 + n2 * 0.0004 + speck * 0.0002)


def paint_edge(g):
    n = g.wide(g.noise(80, 4))
    return dict(color=g.mix(n, (0.30, 0.28, 0.225), (0.14, 0.10, 0.06)), rough=0.9)


def build(name, recipes, bodies, weight, extra=(), angle=34):
    mats = {n: material(n, f, 0.09) for n, f in recipes.items()}
    obs = [b.finish(mats, angle) for b in bodies]
    kit.unwrap(obs, weight, 0.0035, 60)
    kit.bake(obs, os.path.join(OUT, name), SIZE, SPP, SIZE // 2, "")
    more = [b.finish({"water": mats[next(iter(mats))]}, 30) for b in extra]
    kit.export(obs + more, os.path.join(OUT, name + ".glb"))
    kit.baked_look(obs, os.path.join(OUT, name), "")
    for o in more:
        o.hide_render = True
    return obs


if ONLY in ("", "sink"):
    a = build("sink", dict(iron=iron, dark=dark, trim=trim, enamel=enamel, leaf=leaf_skin, chip=chip), [sink(), tap(), litter()], {"tap": 1.9, "sink": 1.0, "litter": 1.5}, [water_skin()])
if ONLY in ("", "worktop"):
    b = build("worktop", dict(stone=stone, laminate=laminate, laminate_edge=laminate_edge, paint=paint, paint_edge=paint_edge), [worktop(), kerb()], {"kerb": 1.3}, angle=52)
if PREVIEW:
    os.makedirs(PREVIEW, exist_ok=True)
    kit.look(os.path.join(PREVIEW, "sink_a.jpg"), (SX - 0.20, 1.17, 0.70), (SX + 0.03, 0.965, 0.16), 38, (1344, 756), 32)
    kit.look(os.path.join(PREVIEW, "sink_b.jpg"), (SX + 0.75, 1.35, 0.85), (SX + 0.45, 0.92, 0.25), 32, (1344, 756), 24)
