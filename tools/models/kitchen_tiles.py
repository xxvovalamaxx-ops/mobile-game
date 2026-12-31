"""The kitchen's wall tiles: 15 cm, cream, crazed, each its own piece on a bed of mortar.

  blender -b --factory-startup -P tools/models/kitchen_tiles.py -- [--draft] [--preview DIR]

Thirty master tiles are made and painted once: whole ones, cracked ones whose halves
have slipped, and ones with a corner gone. The walls are then laid with them, one by one,
mirrored now and then so no two neighbours match, a few left out where the damp got
behind them. `wall` is the partition behind the units, `far` the stretch on the end
wall (its own frame: x from the corner), `bed` and `bed_far` the mortar, `chip_*` the
pieces that fell.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy                                                         # noqa: E402
import numpy as np                                                 # noqa: E402
import kitchen_kit as kit                                          # noqa: E402
from kitchen_form import Body, Grid, arrays, cells, fbm, flat, jag, perlin, smooth, write   # noqa: E402
from kitchen_kit import material                                   # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DRAFT = "--draft" in ARGS
PREVIEW = ARGS[ARGS.index("--preview") + 1] if "--preview" in ARGS else ""
OUT = os.path.join(kit.ROOT, "assets", "models", "own", "kitchen")
os.makedirs(OUT, exist_ok=True)
SIZE, SPP = (1024, 6) if DRAFT else (2048, 14)

PITCH, SIDE, BED, THICK = 0.152, 0.1492, 0.0062, 0.0068
JOINT = 0.0092                 # how far out the grout stands
WHOLE, CRACKED, BROKEN, CHIPS = 12, 10, 8, 12

kit.reset()
rng = np.random.default_rng(1504)

# ---------------------------------------------------------------- the masters


def master(k):
    """Tile number k on the painting board."""
    ox, oy = (k % 6) * 0.2, (k // 6) * 0.2
    b = Body("m%02d" % k)
    g = Grid(ox, oy, ox + SIDE, oy + SIDE, 0.0008)
    full = g.inside(0.0022) + 0.0003 * fbm(g.x, g.y, 60, 2, k)
    at = flat((0, 0, 0), (1, 0, 0), (0, 1, 0))

    def pillow(p, tilt=(0, 0), lift=0.0, mid=(0, 0)):
        e = np.minimum(np.minimum(p[:, 0] - ox, ox + SIDE - p[:, 0]), np.minimum(p[:, 1] - oy, oy + SIDE - p[:, 1]))
        f = 1 - np.clip(e / 0.0042, 0, 1)
        return -0.0014 * f * f + lift + (p[:, 0] - mid[0]) * tilt[0] + (p[:, 1] - mid[1]) * tilt[1]
    if k < WHOLE:
        b.sheet(full, g, at, THICK, "glaze", edge="biscuit", depth=pillow, step=0.09, tol=0.0007, ring=0.0045, own=rng.random(), wob=0.0002)
        return b
    # Two to five pieces: cracks swing, then snap straight.
    n = int(rng.integers(2, 4 if k < WHOLE + CRACKED else 6))
    wx, wy = jag(g.x * 1.0, g.y * 1.0, 300 + k, 0.55, 0.45)
    ang = rng.uniform(0, 6.28)
    seeds = np.array([(ox + SIDE * (0.5 + 0.36 * math.cos(ang + i * 6.28 / n + rng.uniform(-0.5, 0.5))), oy + SIDE * (0.5 + 0.36 * math.sin(ang + i * 6.28 / n + rng.uniform(-0.5, 0.5)))) for i in range(n)])
    d = np.stack([np.hypot(wx - s[0], wy - s[1]) for s in seeds])
    order = np.sort(d, 0)
    who, crack = np.argmin(d, 0), (order[1] - order[0]) * 0.5
    gap = 0.0002 if k < WHOLE + CRACKED else 0.0004
    lost = set()
    if k >= WHOLE + CRACKED:
        # A corner or a side is on the floor.
        ex = [np.hypot(s[0] - ox - (0.0 if k % 2 else SIDE), s[1] - oy - (SIDE if k % 3 else 0.0)) for s in seeds]
        lost.add(int(np.argmin(ex)))
        if k % 4 == 3 and n > 3:
            lost.add(int(np.argsort(ex)[1]))
    for i in range(n):
        if i in lost:
            continue
        chewed = 0.0009 * np.maximum(fbm(g.x, g.y, 130, 3, 40 + k), 0) + (0.0012 * np.maximum(fbm(g.x, g.y, 60, 3, 70 + k), 0) if lost else 0)
        F = np.minimum(full, np.where(who == i, crack, -crack) - gap - chewed)
        tilt = rng.normal(0, 0.007 if not lost else 0.012, 2)
        b.sheet(F, g, at, THICK, "glaze", edge="biscuit", depth=lambda p, t=tilt, l=rng.uniform(-0.0004, 0.0007), m=seeds[i]: pillow(p, t, l, m),
                step=0.09, tol=0.0012, small=6e-5, ring=0.005, own=rng.random(), wob=0.0006)
    return b


def chip(k):
    """A fallen piece, finished on both sides, lying flat with its middle at the origin of its place on the board."""
    ox, oy = 1.3 + (k % 4) * 0.13, (k // 4) * 0.13
    b = Body("chip_%d" % k)
    size = float(rng.uniform(0.022, 0.056))
    g = Grid(ox - size * 1.5, oy - size * 1.5, ox + size * 1.5, oy + size * 1.5, 0.0009)
    F = np.full(g.x.shape, 1.0, np.float32)
    wx, wy = jag(g.x, g.y, 500 + k, 0.3, 0.3)
    a0 = rng.uniform(0, 6.28)
    m = int(rng.integers(3, 6))
    for i in range(m):              # snapped off along a few nearly straight lines
        a = a0 + i * 6.28 / m + rng.uniform(-0.3, 0.3)
        F = np.minimum(F, size * rng.uniform(0.55, 1.0) - (wx - ox) * math.cos(a) - (wy - oy) * math.sin(a))
    b.sheet(F, g, flat((0, 0, 0), (1, 0, 0), (0, 1, 0)), THICK, "glaze", edge="biscuit", under="biscuit", step=0.05, tol=0.0012, small=2e-5, ring=0, own=rng.random(), wob=0.0008)
    return b, (ox, oy)


# ---------------------------------------------------------------- what they are made of

def glaze(g):
    near, _, own, side = g.mask()
    n1, n2 = g.wide(g.noise(9, 6, 0.62, offset=3)), g.wide(g.noise(52, 6, 0.66, offset=8))
    n3 = g.wide(g.noise(260, 4, 0.6, offset=13))
    big = g.wide(g.noise(3.3, 3, 0.5, offset=31))
    # Crazing: the glaze shrank, dirt found every line of it. Some tiles hardly, some all over.
    c1 = 1.0 - g.step(g.cells(30, 'DISTANCE_TO_EDGE', 2, 0.012), 0.0, 0.016)
    c2 = 1.0 - g.step(g.cells(95, 'DISTANCE_TO_EDGE', 5, 0.003), 0.0, 0.035)
    craze = g.math('MINIMUM', c1 * g.step(big, 0.25, 0.6) + c2 * g.step(big, 0.55, 0.85) * 0.6, 1.0)
    col = g.mix(n1, (0.415, 0.40, 0.335), (0.325, 0.305, 0.24))
    # Brown came through the cracks from the wall behind, and ran.
    seep = g.step(n1 * 0.55 + n2 * 0.25 + near * 0.32, 0.55, 0.95)
    runs = g.step(g.wide(g.noise(2.6, 6, 0.62, stretch=(13, 1.1, 1), offset=40)) * 0.7 + n1 * 0.35, 0.62, 0.95)
    col = g.mix(seep * 0.66, col, (0.150, 0.098, 0.047))
    col = g.mix(runs * 0.55, col, (0.14, 0.098, 0.052))
    col = g.mix(craze * (0.35 + n2 * 0.4), col, (0.062, 0.044, 0.026))
    soot = g.step(n2 * 0.5 + n3 * 0.25 + n1 * 0.35, 0.62, 0.82)
    col = g.mix(soot * 0.55, col, (0.072, 0.052, 0.030))
    col = g.mix(g.step(near, 0.72, 1.0) * (0.45 + n2 * 0.5), col, (0.05, 0.038, 0.023))
    # Glaze popped off in shells, down to the biscuit.
    pop = g.step(n2 * 0.6 + n3 * 0.2 + near * 0.13, 0.775, 0.79)
    col = g.mix(pop, col, (0.24, 0.185, 0.125))
    return dict(color=col, rough=g.min(0.15 + n1 * 0.08 + seep * 0.22 + runs * 0.18 + soot * 0.35 + pop * 0.6, 0.95),
                height=(1.0 - pop) * 0.0007 - craze * 0.00018 + n1 * 0.0005 + soot * n3 * 0.00025)


def biscuit(g):
    n, f = g.wide(g.noise(40, 5, 0.62)), g.wide(g.noise(210, 4))
    col = g.mix(n, (0.27, 0.215, 0.15), (0.14, 0.10, 0.063))
    return dict(color=g.shade(col, 0.7 + f * 0.5), rough=0.95, height=f * 0.0004 + n * 0.0004)


# ---------------------------------------------------------------- laying them

def dirt(x, y, seed, low, damp):
    """How much the wall around a point has darkened its tiles, as a colour to multiply by."""
    big = smooth(-0.35, 0.55, fbm(x, y * 0.6, 1.5, 4, seed))
    runs = smooth(0.05, 0.6, fbm(x * 9, y * 0.7, 1.0, 4, seed + 7))
    foot = 1 - smooth(0.0, 0.11, y - low + 0.02 * fbm(x, y, 14, 2, seed + 9))
    k = np.clip(0.30 * big + 0.28 * runs + 0.42 * foot + damp * 0.4, 0, 0.8)
    green = np.clip(damp * 1.1 + foot * 0.25 * big, 0, 1)
    tone = 1 - k[:, None] * np.array((0.80, 0.92, 1.12))
    return np.clip(tone * (1 - green[:, None] * np.array((0.20, 0.12, 0.28))), 0.06, 1)


def lay(name, bed_name, cols, rows, x0, y0, skip, damp, seed, gone, broken_at=()):
    """rows of tiles from (x0, y0). `skip(i, j)`: no wall there. `gone(i, j)`: chance a tile is missing."""
    r = np.random.default_rng(seed)
    out = [[], [], [], [], []]
    bed = [[], [], []]
    k, bk, left = 0, 0, None
    uses = {}
    for j in range(rows):
        for i in range(cols):
            if skip(i, j):
                continue
            cx, cy = x0 + i * PITCH, y0 + j * PITCH
            miss = r.random() < gone(i, j) and (i, j) not in broken_at
            kind = r.random()
            if (i, j) in broken_at or (not miss and kind < 0.17):
                pool = range(WHOLE + CRACKED, WHOLE + CRACKED + BROKEN)
            elif kind < 0.44:
                pool = range(WHOLE, WHOLE + CRACKED)
            else:
                pool = range(WHOLE)
            m = min(pool, key=lambda q: (uses.get(q, 0) + (3 if q == left else 0), r.random()))
            partial = m >= WHOLE + CRACKED
            # The bed: a flat of grout under a tile that holds, a hollow where one has gone.
            n = 9 if miss or partial else 1
            gx, gy = np.meshgrid(np.linspace(0, PITCH, n + 1), np.linspace(0, PITCH, n + 1), indexing="ij")
            px, py = cx + gx.ravel() - 0.0014, cy + gy.ravel() - 0.0014
            d = np.full(len(px), JOINT)
            if n > 1:
                e = np.minimum(np.minimum(gx, PITCH - gx), np.minimum(gy, PITCH - gy)).ravel()
                d = JOINT - smooth(0.0, 0.017, e) * (0.0045 + 0.0035 * smooth(-0.3, 0.5, fbm(px, py, 14, 3, seed + 3))) + 0.0011 * fbm(px, py, 70, 2, seed + 4) * (e > 0.001)
            a = (np.arange(n)[:, None] * (n + 1) + np.arange(n)[None, :]).ravel()
            bed[0].append(np.stack([px, py, d], 1))
            bed[1].append(np.vstack([np.stack([a, a + n + 1, a + 1], 1), np.stack([a + 1, a + n + 1, a + n + 2], 1)]) + bk)
            bed[2].append(np.stack([px, py], 1))
            bk += len(px)
            if miss:
                left = None
                continue
            left = m
            uses[m] = uses.get(m, 0) + 1
            v, t, uv, fl = made[m]
            q = v - np.array(((m % 6) * 0.2 + SIDE / 2, (m // 6) * 0.2 + SIDE / 2, 0))
            if uses[m] % 2 == 0:
                q, t, uv, fl = q * (-1, 1, 1), t[:, ::-1], uv[:, ::-1], fl[:, ::-1]
            s = r.normal(0, 0.0035)
            q = np.stack([q[:, 0] * math.cos(s) - q[:, 1] * math.sin(s), q[:, 0] * math.sin(s) + q[:, 1] * math.cos(s), q[:, 2]], 1)
            tilt = r.normal(0, 0.006, 2)
            q[:, 2] += BED + r.uniform(-0.0006, 0.0009) + q[:, 0] * tilt[0] + q[:, 1] * tilt[1]
            q[:, 0] += cx + SIDE / 2 + r.normal(0, 0.0005)
            q[:, 1] += cy + SIDE / 2 + r.normal(0, 0.0005)
            c = dirt(q[:, 0], q[:, 1], seed, y0, damp(q[:, 0], q[:, 1])) * r.uniform(0.84, 1.0)
            out[0].append(q)
            out[1].append(t + k)
            out[2].append(uv)
            out[3].append(fl)
            out[4].append(c)
            k += len(q)
    ob = write(name, np.vstack(out[0]), np.vstack(out[1]), np.vstack(out[2]), np.vstack(out[3]), np.vstack(out[4]))
    fl = np.vstack(bed[2])
    t = np.vstack(bed[1])
    back = write(bed_name, np.vstack(bed[0]), t, fl[t], fl[t], None)
    return [ob, back]


masters = [master(k) for k in range(WHOLE + CRACKED + BROKEN)]
chips = [chip(k) for k in range(CHIPS)]
mats = {n: material(n, f, 0.03) for n, f in dict(glaze=glaze, biscuit=biscuit).items()}
board = [b.finish(mats, 34) for b in masters] + [b.finish(mats, 34) for b, _ in chips]
kit.unwrap(board, None, 0.0025, 60)
kit.bake(board, os.path.join(OUT, "tiles"), SIZE, SPP, SIZE // 2, "")
made = [arrays(o) for o in board[:len(masters)]]
fallen = []
for (b, (ox, oy)), o in zip(chips, board[len(masters):]):
    v, t, uv, fl = arrays(o)
    v = v - np.array((ox, oy, THICK / 2))
    # Lying down: its face is up.
    fallen.append(write(b.name + "_", np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1), t, uv, fl, None))
    fallen[-1].name = b.name.replace("chip_", "piece_")

COLS = 28
walls = lay("wall", "bed", COLS, 6, -0.1, 1.0435 - 3 * PITCH, lambda i, j: j < 3 and i < 21,
            lambda x, y: smooth(2.3, 2.75, x) * (1 - smooth(2.95, 3.6, x)) * smooth(1.1, 1.6, y + 0.1 * fbm(x, y, 5, 3, 9)) * 0.6,
            77, lambda i, j: 0.07 + (0.16 if i > 15 else 0.0) + (0.1 if j == 5 else 0.0) - (0.2 if j == 3 and 7 < i < 13 else 0), {(12, 3), (9, 4), (11, 5), (13, 4)})
walls += lay("far", "bed_far", 9, 3, 0.002, 1.0435, lambda i, j: False, lambda x, y: smooth(0.35, 1.1, x) * 0.8, 91, lambda i, j: 0.10 + 0.09 * i, {(1, 1), (3, 0)})
for o in board:
    o.hide_render = True
kit.pick(walls + fallen)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "tiles.glb"), export_format='GLB', use_selection=True, export_materials='NONE', export_vertex_color='ACTIVE',
                          export_yup=True, export_apply=True)
print("total", sum(len(o.data.polygons) for o in walls + fallen), "tris")
if PREVIEW:
    os.makedirs(PREVIEW, exist_ok=True)
    for o in walls + fallen:
        o.data.materials.append(None)
    kit.baked_look(walls + fallen, os.path.join(OUT, "tiles"), "")
    kit.look(os.path.join(PREVIEW, "tiles.jpg"), (1.2, 1.3, 0.75), (1.6, 1.25, 0.0), 32, (1344, 756), 24)
