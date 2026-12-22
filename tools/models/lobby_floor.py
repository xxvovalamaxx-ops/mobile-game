"""The lobby's floor: terrazzo slabs sixty centimetres square, and the birch that is taking them up.

  blender -b --factory-startup -P tools/models/lobby_floor.py -- [--draft]

Twelve master slabs, whole, cracked and broken, painted once and laid one by one at true
position (metres, the game's axes). The building's flat floor stays under them, two centimetres
down: it is what shows in the joints, and it is the water. Where the ground sank, the slabs went
under it, so a puddle's shore is wherever a slab comes up. Under the skylight the roots have
broken the slabs and tipped them outwards, and leaves and moss have rotted into soil on top.
`slabs_0..3` (four parts of the room), `soil` (the island round the tree). A corner's colour
says how dirty it is, its alpha how dry.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy                                                         # noqa: E402
import numpy as np                                                 # noqa: E402
import kitchen_kit as kit                                          # noqa: E402
from kitchen_form import Body, Grid, arrays, cells, fbm, flat, jag, smooth, write   # noqa: E402
from kitchen_kit import material                                   # noqa: E402

DRAFT = "--draft" in sys.argv
OUT = os.path.join(kit.ROOT, "assets", "models", "own", "lobby")
SIZE, SPP = (1024, 4) if DRAFT else (2048, 10)
PITCH, SIDE, THICK = 0.6, 0.5945, 0.032
X0, X1, Z0, Z1 = 0.1, 8.9, 8.1, 13.9
BIRCH = (5.3, 11.0)
POOLS = [(3.95, 10.95, 0.95, 0.80), (4.35, 10.15, 0.85, 0.58), (4.35, 12.2, 0.8, 0.45)]     # DressLobby.POOL and its neighbours
WHOLE, CRACKED, BROKEN = 5, 4, 3
GAP = 0.68                                                         # how far apart the masters are laid to be painted

kit.reset()
rng = np.random.default_rng(1964)


def sunk(x, z):
    out = np.zeros(np.shape(x))
    for px, pz, rx, rz in POOLS:
        q = np.hypot((x - px) / rx, (z - pz) / rz) + 0.3 * fbm(x, z, 1.3, 3, 3)
        out = np.maximum(out, 1 - smooth(0.55, 1.25, q))
    return out


def ground(x, z):
    """Tops of the slabs over the flat floor: heaved a little, sunk in the pools, lifted by the tree."""
    far = np.hypot(x - BIRCH[0], z - BIRCH[1]) + 0.12 * fbm(x, z, 1.4, 3, 9)
    return 0.0115 + 0.0045 * fbm(x, z, 0.45, 3, 5) - 0.0240 * sunk(x, z) + 0.055 * (1 - smooth(0.35, 1.25, far))


def master(k):
    ox, oz = (k % 4) * GAP, (k // 4) * GAP
    b = Body("f%02d" % k)
    g = Grid(ox, oz, ox + SIDE, oz + SIDE, 0.0022)
    wx, wy = jag(g.x, g.y, 600 + k, 0.8, 0.8)
    worn = 0.0010 + 0.0050 * np.maximum(fbm(g.x, g.y, 18, 4, 610 + k), 0)
    full = g.inside(0.004) - worn
    if k % 3 == 1:
        cx, cy = ox + (SIDE if k % 2 else 0), oz + (SIDE if k % 4 < 2 else 0)
        full = np.minimum(full, np.hypot(wx - cx, wy - cy) - 0.075)
    at = flat((0, 0, 0), (1, 0, 0), (0, 0, -1))

    def top(p, tilt=(0, 0), lift=0.0, mid=(0, 0)):
        e = np.minimum(np.minimum(p[:, 0] - ox, ox + SIDE - p[:, 0]), np.minimum(p[:, 1] - oz, oz + SIDE - p[:, 1]))
        f = 1 - np.clip(e / 0.010, 0, 1)
        return -0.0026 * f * f + lift + (p[:, 0] - mid[0]) * tilt[0] + (p[:, 1] - mid[1]) * tilt[1]
    if k < WHOLE:
        b.sheet(full, g, at, THICK, "stone", edge="side", depth=top, step=0.3, tol=0.0050, ring=0.011, own=rng.random(), wob=0.001, plain=True)
        return b
    n = int(rng.integers(2, 4)) if k < WHOLE + CRACKED else int(rng.integers(5, 7))
    a0 = rng.uniform(0, 6.28)
    seeds = np.array([(ox + SIDE * (0.5 + 0.36 * math.cos(a0 + i * 6.28 / n + rng.uniform(-0.6, 0.6))), oz + SIDE * (0.5 + 0.36 * math.sin(a0 + i * 6.28 / n + rng.uniform(-0.6, 0.6)))) for i in range(n)])
    d = np.stack([np.hypot(wx - s[0], wy - s[1]) for s in seeds])
    order = np.sort(d, 0)
    who, crack = np.argmin(d, 0), (order[1] - order[0]) * 0.5
    lost = set() if k < WHOLE + CRACKED else {k % n}
    for i in range(n):
        if i in lost:
            continue
        F = np.minimum(full, np.where(who == i, crack, -crack) - (0.0008 if not lost else 0.0030) - 0.004 * np.maximum(fbm(g.x, g.y, 30, 3, 630 + k), 0))
        tilt = rng.normal(0, 0.006 if not lost else 0.030, 2)
        b.sheet(F, g, at, THICK, "stone", edge="side", depth=lambda p, t=tilt, l=rng.uniform(-0.002, 0.002) * (1 if not lost else 3), m=seeds[i]: top(p, t, l, m),
                step=0.3, tol=0.0055, small=1e-3, ring=0, own=rng.random(), wob=0.003, plain=k < WHOLE + CRACKED)
    return b


def stone(g):
    """Terrazzo: marble chips of four sizes and three colours in grey cement, ground flat, walked on for twenty years
    and rained on for fifty. The cement has gone back between the chips, so they stand a hair proud."""
    n1, n2 = g.wide(g.noise(3.4, 7, 0.64, offset=3)), g.wide(g.noise(24, 6, 0.68, offset=8))
    n3 = g.wide(g.noise(190, 4, 0.62, offset=13))
    cement = g.shade(g.mix(n1, (0.150, 0.146, 0.126), (0.098, 0.093, 0.078)), 0.75 + n3 * 0.5)
    col, proud = cement, 0.0
    for scale, size, off, light, dark in ((52, 0.33, 2, (0.300, 0.288, 0.250), (0.205, 0.196, 0.165)), (88, 0.31, 21, (0.052, 0.062, 0.050), (0.028, 0.032, 0.027)), (120, 0.33, 43, (0.330, 0.318, 0.280), (0.130, 0.098, 0.070))):
        d = g.cells(scale, 'F1', off, 0.10)
        chip = 1.0 - g.step(d, size, size + 0.07)
        tone = g.wide(g.noise(scale * 0.9, 1, 0.5, offset=off + 5))
        col = g.mix(chip * 0.92, col, g.mix(tone, light, dark))
        proud = g.max(proud, chip)
    vein = 1.0 - g.step(g.cells(4.2, 'DISTANCE_TO_EDGE', 3, 0.08), 0.0, 0.006)
    col = g.mix(vein * 0.7 * n1, col, (0.036, 0.029, 0.021))
    film = g.step(n1 * 0.55 + n2 * 0.35, 0.36, 0.80)                 # dirt trodden and washed into it
    col = g.mix(film * 0.72, col, g.mix(n2, (0.056, 0.047, 0.032), (0.098, 0.085, 0.060)))
    stain = g.step(g.wide(g.noise(5.2, 6, 0.66, offset=21)), 0.56, 0.74)
    col = g.mix(stain * 0.55, col, (0.050, 0.042, 0.028))
    green = g.step(g.wide(g.noise(7.5, 6, 0.68, offset=31)) * 0.75 + n3 * 0.25, 0.62, 0.78)
    col = g.mix(green * 0.5, col, (0.045, 0.047, 0.022))
    pit = g.step(n2 * 0.5 + n3 * 0.5, 0.74, 0.80)
    col = g.shade(col, 1.0 - pit * 0.6)
    return dict(color=col, rough=g.min(0.42 + film * 0.42 + n2 * 0.14 - proud * 0.08, 0.96), height=proud * 0.00035 - pit * 0.0011 + film * n3 * 0.0005 - vein * 0.0009)


def side(g):
    n, f = g.wide(g.noise(26, 6, 0.66)), g.wide(g.noise(150, 4))
    chips = 1.0 - g.step(g.cells(70, 'F1', 5, 0.1), 0.30, 0.38)
    return dict(color=g.mix(chips * 0.5, g.shade(g.mix(n, (0.120, 0.108, 0.086), (0.050, 0.040, 0.028)), 0.6 + f * 0.6), (0.21, 0.20, 0.17)), rough=0.95, height=f * 0.0008 + n * 0.0012)


masters = [master(k) for k in range(WHOLE + CRACKED + BROKEN)]
mats = {n: material(n, f, 0.05) for n, f in dict(stone=stone, side=side).items()}
board = [m.finish(mats, 36) for m in masters]
kit.unwrap(board, None, 0.002, 60)
kit.bake(board, os.path.join(OUT, "floor"), SIZE, SPP, SIZE // 2, "")
made = [arrays(o) for o in board]
for o in board:
    o.hide_render = True

piles = [[[], [], [], [], [], 0] for _ in range(4)]
uses, left = {}, None
nx, nz = int(math.ceil((X1 - X0) / PITCH)), int(math.ceil((Z1 - Z0) / PITCH))
for j in range(nz):
    for i in range(nx):
        cx, cz = X0 + (i + 0.5) * PITCH, Z0 + (j + 0.5) * PITCH
        if cx > X1 + 0.05 or cz > Z1 + 0.05:
            continue
        far = math.hypot(cx - BIRCH[0], cz - BIRCH[1])
        low = float(sunk(np.array([cx]), np.array([cz]))[0])
        if far < 0.30 or rng.random() < 0.015 + 0.03 * low:
            left = None                               # the tree has it, or somebody took it up
            continue
        ruin = 1 - smooth(0.7, 1.6, far)
        r = rng.random()
        pool = range(WHOLE + CRACKED, WHOLE + CRACKED + BROKEN) if r < 0.03 + 0.85 * ruin + 0.10 * low else (range(WHOLE, WHOLE + CRACKED) if r < 0.24 + 0.9 * ruin + 0.25 * low else range(WHOLE))
        m = min(pool, key=lambda q: (uses.get(q, 0) + (4 if q == left else 0), rng.random()))
        left = m
        uses[m] = uses.get(m, 0) + 1
        v, t, uv, fl = made[m]
        q = v - np.array(((m % 4) * GAP + SIDE / 2, 0, -((m // 4) * GAP + SIDE / 2)))
        turn = (uses[m] % 4) * math.pi / 2 + rng.normal(0, 0.003 + 0.07 * ruin)
        q = np.stack([q[:, 0] * math.cos(turn) + q[:, 2] * math.sin(turn), q[:, 1], -q[:, 0] * math.sin(turn) + q[:, 2] * math.cos(turn)], 1)
        mid = float(ground(np.array([cx]), np.array([cz]))[0])
        gx = float(ground(np.array([cx + 0.25]), np.array([cz]))[0] - ground(np.array([cx - 0.25]), np.array([cz]))[0]) / 0.5
        gz = float(ground(np.array([cx]), np.array([cz + 0.25]))[0] - ground(np.array([cx]), np.array([cz - 0.25]))[0]) / 0.5
        tilt = rng.normal(0, 0.0022 + 0.045 * ruin, 2) + np.array((gx, gz)) * (1 + 0.5 * ruin)
        q[:, 1] += mid - THICK + rng.normal(0, 0.0012) + q[:, 0] * tilt[0] + q[:, 2] * tilt[1]
        q[:, 0] += cx + rng.normal(0, 0.0012 + 0.02 * ruin) + 0.05 * ruin * (cx - BIRCH[0])
        q[:, 2] += cz + rng.normal(0, 0.0012 + 0.02 * ruin) + 0.05 * ruin * (cz - BIRCH[1])
        q[:, 0] = np.clip(q[:, 0], X0 - 0.02, X1 + 0.02)
        q[:, 2] = np.clip(q[:, 2], Z0 - 0.02, Z1 + 0.02)
        wall = np.minimum(np.minimum(q[:, 0] - X0, X1 - q[:, 0]), np.minimum(q[:, 2] - Z0, Z1 - q[:, 2]))
        soil = 1 - smooth(0.45, 1.25, np.hypot(q[:, 0] - BIRCH[0], q[:, 2] - BIRCH[1]) + 0.3 * fbm(q[:, 0], q[:, 2], 2.2, 3, 12))
        dirty = np.clip(0.55 * (1 - smooth(0.0, 0.55, wall)) + 0.38 * smooth(-0.1, 0.6, fbm(q[:, 0], q[:, 2], 0.7, 4, 11)) + 0.7 * soil, 0, 0.85)
        # Damp drawn up round the water and under the hole, dry by the walls.
        wet = np.maximum(1 - smooth(-0.002, 0.0100, q[:, 1] + 0.003 * fbm(q[:, 0], q[:, 2], 3.0, 3, 13)), 0.55 * smooth(0.25, 0.7, sunk(q[:, 0], q[:, 2])))
        c = (1 - dirty[:, None] * np.array((0.74, 0.80, 0.98))) * rng.uniform(0.80, 1.0) * np.array((1.0, rng.uniform(0.97, 1.0), rng.uniform(0.92, 1.0)))
        out = piles[(1 if cx > 4.5 else 0) + (2 if cz > 11.0 else 0)]
        out[0].append(q)
        out[1].append(t + out[5])
        out[2].append(uv)
        out[3].append(fl)
        out[4].append(np.concatenate([np.clip(c, 0.05, 1), 1 - np.clip(wet, 0, 1)[:, None]], 1))
        out[5] += len(q)
slabs = [write("slabs_%d" % k, *(np.vstack(part) for part in out[:5])) for k, out in enumerate(piles)]

# Soil the leaves turned into: a low island, torn at its edge, with fingers out along the joints.
b = Body("soil")
g = Grid(BIRCH[0] - 1.35, BIRCH[1] - 1.3, BIRCH[0] + 1.2, BIRCH[1] + 1.35, 0.006)
wx, wy = jag(g.x, g.y, 77, 1.2, 1.0)
r = np.hypot((wx - BIRCH[0]) / 0.92, (wy - BIRCH[1]) / 0.80)
F = (0.80 - r + 0.42 * fbm(wx, wy, 1.5, 4, 78)) * 0.8
joint = np.minimum(np.abs((g.x - X0 + 0.3) % PITCH - 0.3), np.abs((g.y - Z0 + 0.3) % PITCH - 0.3))
F = np.maximum(F, np.minimum((1.25 - r + 0.5 * fbm(wx, wy, 3.2, 3, 79)) * 0.8, 0.020 + 0.014 * fbm(wx, wy, 9, 3, 80) - joint)).astype(np.float32)
top = lambda p: ground(p[:, 0], p[:, 1]) - 0.004 + 0.052 * smooth(0.0, 0.55, g.read(F, p)) + 0.016 * fbm(p[:, 0], p[:, 1], 6.5, 4, 81) * smooth(0.0, 0.1, g.read(F, p))
b.sheet(F, g, lambda p, d: np.stack([p[:, 0], np.reshape(np.broadcast_to(d, (len(p),)), -1), p[:, 1]], 1), 0.006, "soil", depth=top, step=0.045, tol=0.006, small=0.002, ring=0.02, wob=0.004)
soil = b.bare(dict(soil=0), 60)
# Laid out with z as its second axis, it came out facing down.
soil.data.flip_normals()
kit.pick(slabs + [soil])
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "floor.glb"), export_format='GLB', use_selection=True, export_materials='NONE', export_vertex_color='ACTIVE', export_yup=True, export_apply=True)
print("KIT floor", sum(len(o.data.polygons) for o in slabs + [soil]), "tris", os.path.getsize(os.path.join(OUT, "floor.glb")) // 1024, "KB")
