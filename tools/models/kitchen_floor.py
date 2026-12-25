"""The kitchen's floor: 35 cm stone tiles, as fifty wet years left them.

  blender -b --factory-startup -P tools/models/kitchen_floor.py -- [--draft]

Sixteen master tiles, whole, cracked and broken, are painted once and laid one by one at
true position (metres, the game's axes) through the partition into the pantry. The ground sank
in front of the units: the tiles there went down with it, tipped, and brown water stands on
them. `floor_tiles`, `floor_mud` (what they lay in, seen in every joint and gap) and
`floor_water` (one level sheet: its shore is wherever a tile comes up through it). A corner's
colour says how dirty it is, its alpha how dry.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy                                                         # noqa: E402
import numpy as np                                                 # noqa: E402
import kitchen_kit as kit                                          # noqa: E402
from kitchen_form import Body, Grid, arrays, fbm, flat, jag, smooth, write   # noqa: E402
from kitchen_kit import material                                   # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DRAFT = "--draft" in ARGS
OUT = os.path.join(kit.ROOT, "assets", "models", "own", "kitchen")
SIZE, SPP = (1024, 6) if DRAFT else (2048, 14)
PITCH, SIDE, THICK = 0.355, 0.3505, 0.016
X0, X1, Z0, Z1 = 9.1, 15.9, 8.1, 13.9
PARTITION = 13.4
LEVEL = -0.0056                     # where the water stands
WHOLE, CRACKED, BROKEN = 7, 6, 3

kit.reset()
rng = np.random.default_rng(355)


def ground(x, z):
    """Height of the tops of the tiles: sunk by the units, heaved a little everywhere else."""
    q = np.hypot((x - 12.02) / 0.80, (z - 10.55) / 1.05) + 0.22 * fbm(x, z, 0.8, 3, 3)
    return 0.0002 - 0.0140 * (1 - smooth(0.35, 1.15, q)) + 0.0026 * fbm(x, z, 0.55, 3, 5)


def master(k):
    ox, oz = (k % 4) * 0.42, (k // 4) * 0.42
    b = Body("f%02d" % k)
    g = Grid(ox, oz, ox + SIDE, oz + SIDE, 0.0016)
    wx, wy = jag(g.x, g.y, 800 + k, 0.7, 0.9)
    worn = 0.0012 + 0.0040 * np.maximum(fbm(g.x, g.y, 24, 4, 810 + k), 0)
    full = g.inside(0.006) - worn
    if k % 3 == 1:                  # a corner knocked off
        cx, cy = ox + (SIDE if k % 2 else 0), oz + (SIDE if k % 4 < 2 else 0)
        full = np.minimum(full, np.hypot(wx - cx, wy - cy) - 0.05)
    at = flat((0, 0, 0), (1, 0, 0), (0, 0, -1))
    # flat() wants e1 x e2 up, so the board's second axis runs to minus z.

    def top(p, tilt=(0, 0), lift=0.0, mid=(0, 0)):
        e = np.minimum(np.minimum(p[:, 0] - ox, ox + SIDE - p[:, 0]), np.minimum(p[:, 1] - oz, oz + SIDE - p[:, 1]))
        f = 1 - np.clip(e / 0.012, 0, 1)
        return -0.0030 * f * f + lift + (p[:, 0] - mid[0]) * tilt[0] + (p[:, 1] - mid[1]) * tilt[1] + 0.0009 * fbm(p[:, 0], p[:, 1], 5, 2, 820 + k)
    if k < WHOLE:
        b.sheet(full, g, at, THICK, "stone", edge="side", depth=top, step=0.2, tol=0.0040, ring=0.013, own=rng.random(), wob=0.001, plain=True)
        return b
    n = int(rng.integers(2, 4)) if k < WHOLE + CRACKED else 5
    a0 = rng.uniform(0, 6.28)
    seeds = np.array([(ox + SIDE * (0.5 + 0.34 * math.cos(a0 + i * 6.28 / n + rng.uniform(-0.5, 0.5))), oz + SIDE * (0.5 + 0.34 * math.sin(a0 + i * 6.28 / n + rng.uniform(-0.5, 0.5)))) for i in range(n)])
    d = np.stack([np.hypot(wx - s[0], wy - s[1]) for s in seeds])
    order = np.sort(d, 0)
    who, crack = np.argmin(d, 0), (order[1] - order[0]) * 0.5
    lost = set() if k < WHOLE + CRACKED else {k % n}
    for i in range(n):
        if i in lost:
            continue
        F = np.minimum(full, np.where(who == i, crack, -crack) - (0.0007 if not lost else 0.0018) - 0.002 * np.maximum(fbm(g.x, g.y, 45, 3, 830 + k), 0))
        tilt = rng.normal(0, 0.008 if not lost else 0.016, 2)
        b.sheet(F, g, at, THICK, "stone", edge="side", depth=lambda p, t=tilt, l=rng.uniform(-0.0012, 0.0010), m=seeds[i]: top(p, t, l, m),
                step=0.2, tol=0.0042, small=6e-4, ring=0, own=rng.random(), wob=0.002, plain=k < WHOLE + CRACKED)
    return b


def stone(g):
    near, _, own, side = g.mask()
    scan = g.scan("cracked_concrete_wall", "diff", 1.1)
    lum = g.grey(scan)
    n1, n2 = g.wide(g.noise(4.2, 7, 0.64, offset=3)), g.wide(g.noise(30, 6, 0.68, offset=8))
    n3 = g.wide(g.noise(170, 4, 0.62, offset=13))
    col = g.mix(n1, (0.235, 0.222, 0.190), (0.145, 0.134, 0.110))
    col = g.shade(col, 0.55 + lum * 1.5)
    vein = 1.0 - g.step(g.cells(5.5, 'DISTANCE_TO_EDGE', 3, 0.07), 0.0, 0.010)
    col = g.mix(vein * 0.55 * n1, col, (0.045, 0.035, 0.024))
    mud = g.step(n1 * 0.45 + n2 * 0.25 + near * 0.55, 0.50, 0.85)
    col = g.mix(mud * 0.75, col, g.mix(n2, (0.050, 0.036, 0.022), (0.092, 0.069, 0.045)))
    stain = g.step(g.wide(g.noise(6.5, 6, 0.64, offset=21)), 0.55, 0.75)
    col = g.mix(stain * 0.5, col, (0.060, 0.046, 0.030))
    speck = g.step(n3 * 0.5 + n2 * 0.5, 0.66, 0.78)
    col = g.mix(speck * 0.5, col, (0.040, 0.034, 0.024))
    pit = g.step(n2 * 0.55 + n3 * 0.45, 0.73, 0.8)
    return dict(color=col, rough=g.min(0.52 + mud * 0.35 + n2 * 0.12, 0.96), height=lum * 0.0018 - pit * 0.0009 + mud * n3 * 0.0007 - vein * 0.0006)


def side(g):
    n, f = g.wide(g.noise(26, 6, 0.66)), g.wide(g.noise(150, 4))
    return dict(color=g.shade(g.mix(n, (0.17, 0.155, 0.125), (0.055, 0.042, 0.028)), 0.6 + f * 0.6), rough=0.95, height=f * 0.0008 + n * 0.001)


masters = [master(k) for k in range(WHOLE + CRACKED + BROKEN)]
mats = {n: material(n, f, 0.05) for n, f in dict(stone=stone, side=side).items()}
board = [m.finish(mats, 36) for m in masters]
kit.unwrap(board, None, 0.003, 60)
kit.bake(board, os.path.join(OUT, "floor"), SIZE, SPP, SIZE // 2, "")
made = [arrays(o) for o in board]
for o in board:
    o.hide_render = True

piles = {"floor_tiles": [[], [], [], [], [], 0], "floor_pantry": [[], [], [], [], [], 0]}
uses, left = {}, None
nx, nz = int(math.ceil((X1 - X0) / PITCH)), int(math.ceil((Z1 - Z0) / PITCH))
for j in range(nz):
    for i in range(nx):
        cx, cz = X0 + (i + 0.5) * PITCH, Z0 + (j + 0.5) * PITCH
        pantry = cx > PARTITION
        under = 12.85 < cx < 13.3 and cz < 11.95    # behind the plinth: nobody will ever see it
        sunk = 1 - smooth(0.4, 1.3, math.hypot((cx - 12.02) / 0.8, (cz - 10.55) / 1.05))
        if under or rng.random() < 0.035 + 0.05 * sunk:
            left = None
            continue
        r = rng.random()
        pool = range(WHOLE) if pantry and r > 0.12 else range(WHOLE + CRACKED, WHOLE + CRACKED + BROKEN) if r < 0.09 + 0.08 * sunk else (range(WHOLE, WHOLE + CRACKED) if r < 0.38 + 0.2 * sunk else range(WHOLE))
        m = min(pool, key=lambda q: (uses.get(q, 0) + (4 if q == left else 0), rng.random()))
        left = m
        uses[m] = uses.get(m, 0) + 1
        v, t, uv, fl = made[m]
        q = v - np.array(((m % 4) * 0.42 + SIDE / 2, 0, -((m // 4) * 0.42 + SIDE / 2)))
        turn = (uses[m] % 4) * math.pi / 2 + rng.normal(0, 0.006)
        q = np.stack([q[:, 0] * math.cos(turn) + q[:, 2] * math.sin(turn), q[:, 1], -q[:, 0] * math.sin(turn) + q[:, 2] * math.cos(turn)], 1)
        mid = float(ground(np.array([cx]), np.array([cz]))[0])
        gx = float(ground(np.array([cx + 0.15]), np.array([cz]))[0] - ground(np.array([cx - 0.15]), np.array([cz]))[0]) / 0.3
        gz = float(ground(np.array([cx]), np.array([cz + 0.15]))[0] - ground(np.array([cx]), np.array([cz - 0.15]))[0]) / 0.3
        tilt = rng.normal(0, 0.0050 + 0.006 * sunk, 2) + (gx, gz)
        q[:, 1] += mid - THICK + rng.normal(0, 0.0009) + q[:, 0] * tilt[0] + q[:, 2] * tilt[1]
        q[:, 0] += cx + rng.normal(0, 0.0012)
        q[:, 2] += cz + rng.normal(0, 0.0012)
        # Dirt banked along the walls and the plinth, damp drawn up round the water.
        wall = np.minimum(np.minimum(q[:, 0] - X0, np.where(q[:, 0] > PARTITION, X1, np.where(q[:, 2] < 11.2, 12.82, PARTITION)) - q[:, 0]), np.minimum(q[:, 2] - Z0, Z1 - q[:, 2]))
        dirty = np.clip(0.62 * (1 - smooth(0.0, 0.42, wall)) + 0.45 * smooth(-0.1, 0.6, fbm(q[:, 0], q[:, 2], 0.9, 4, 11)), 0, 0.8)
        wet = 1 - smooth(-0.001, 0.0062, q[:, 1] - LEVEL + 0.0022 * fbm(q[:, 0], q[:, 2], 4.0, 3, 13))
        near = 1 - smooth(0.9, 1.7, np.hypot((q[:, 0] - 12.02) / 0.8, (q[:, 2] - 10.55) / 1.05))
        wet = np.clip(wet * near, 0, 1)
        c = (1 - dirty[:, None] * np.array((0.78, 0.88, 1.0))) * rng.uniform(0.78, 1.0) * np.array((1.0, rng.uniform(0.97, 1.0), rng.uniform(0.92, 1.0)))
        out = piles["floor_pantry" if pantry else "floor_tiles"]
        out[0].append(q)
        out[1].append(t + out[5])
        out[2].append(uv)
        out[3].append(fl)
        out[4].append(np.concatenate([np.clip(c, 0.05, 1), 1 - wet[:, None]], 1))
        out[5] += len(q)
tiles = [write(name, *(np.vstack(part) for part in out[:5])) for name, out in piles.items()]

# The bed, and the water over it.
s = 0.13
gx, gz = np.meshgrid(np.linspace(X0, X1, int((X1 - X0) / s) + 1), np.linspace(Z0, Z1, int((Z1 - Z0) / s) + 1), indexing="ij")
x, z = gx.ravel(), gz.ravel()
y = ground(x, z) - 0.0062 + 0.0030 * fbm(x, z, 4.5, 3, 21)
n = gx.shape[1]
i, j = np.meshgrid(np.arange(gx.shape[0] - 1), np.arange(n - 1), indexing="ij")
a = (i * n + j).ravel()
t = np.vstack([np.stack([a, a + 1, a + n], 1), np.stack([a + 1, a + n + 1, a + n], 1)])
uv = np.stack([x, z], 1)
mud = write("floor_mud", np.stack([x, y, z], 1), t, uv[t], uv[t], None)
ring = np.linspace(0, math.tau, 40, endpoint=False)
wx, wz = 12.02 + np.cos(ring) * 1.02, 10.55 + np.sin(ring) * 1.32
v = np.vstack([np.stack([np.minimum(wx, 12.83), np.full(40, LEVEL), wz], 1), [[12.02, LEVEL, 10.55]]])
t = np.array([(40, (q + 1) % 40, q) for q in range(40)])
water = write("floor_water", v, t, v[t][..., [0, 2]], v[t][..., [0, 2]], None)
kit.pick(tiles + [mud, water])
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "floor.glb"), export_format='GLB', use_selection=True, export_materials='NONE', export_vertex_color='ACTIVE', export_yup=True, export_apply=True)
print("total", sum(len(o.data.polygons) for o in tiles + [mud, water]), "tris")
