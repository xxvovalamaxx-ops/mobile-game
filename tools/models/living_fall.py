"""What came down at the far end of the family's hall: plaster still holding to its laths, the ash and
gravel that lay between the joists to keep the neighbours quiet, two joists, one of them still up there.

  blender -b --factory-startup -P tools/models/living_fall.py

Pieces and shader are the upper hall's (upper.py): the same roof fell in both places. That script builds
as it is loaded, so only the part of it that defines things is read here.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
with open(os.path.join(HERE, "upper.py"), encoding="utf-8") as f:
    exec(compile(f.read().split("bpy.ops.wm.read_factory_settings")[0].replace("ap.parse_args(", "ap.parse_known_args("), "upper.py", "exec"))

OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), "assets", "models", "own", "living")
bpy.ops.wm.read_factory_settings(use_empty=True)
rng = np.random.default_rng(5501)
# The corner by the outer wall took most of it. Middle, reach along x and z, height of the grit.
MID, REACH, HIGH = (15.38, 7.02), (1.62, 1.42), 0.60
EAST, SOUTH, NORTH = 15.872, 7.872, 4.728


def deep(x, z):
    """Height of the grit above the boards."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    r = np.hypot((x - MID[0]) / REACH[0], (z - MID[1]) / REACH[1]) * (1 + 0.24 * fbm(x, z, 0.9, 3, 61))
    return HIGH * (1 - smooth(0.0, 1.0, r)) ** 0.85 * (0.86 + 0.32 * fbm(x, z, 1.5, 3, 62))


stone, small, wood, iron = Pile(), Pile(), Pile(), Pile()

# The grit: ash, gravel, lime and fifty autumns, washed down into a slope.
step = 0.042
xs, zs = np.arange(MID[0] - REACH[0] * 1.35, EAST + 0.001, step), np.arange(max(MID[1] - REACH[1] * 1.35, NORTH), SOUTH + 0.001, step)
xs[-1], zs[-1] = EAST, SOUTH
X, Z = np.meshgrid(xs, zs, indexing="ij")
X = X + 0.012 * perlin(X * 31, Z * 31, 63) * (X < EAST - 0.03)
Z = Z + 0.012 * perlin(X * 29, Z * 33, 64) * (Z < SOUTH - 0.03)
D = deep(X, Z)
cu, cw = cells(X, Z, 0.075, 65)
Y = D - 0.012 + (0.020 * perlin(cu * 37, cw * 41, 66) + 0.013 * fbm(X, Z, 15, 3, 67)) * np.clip(D / 0.05, 0, 1)
idx = np.arange(X.size).reshape(X.shape)
a, b, c, d = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()
T = np.vstack([np.stack([a, c, b], 1), np.stack([a, d, c], 1)])
V = np.stack([X.ravel(), UP + Y.ravel(), Z.ravel()], 1)
T = T[(V[T][:, :, 1] > UP - 0.004).any(1)]
used, T = np.unique(T, return_inverse=True)
T, V = T.reshape(-1, 3), V[used]
split(stone, V, T, np.tile((0.45, 1.0, 0.72, CONCRETE), (len(V), 1)), 40)


def lay(piece, x, z, turn, up=0.0, pile=stone):
    """Set down at the origin's height above the slope, never through the walls."""
    put(pile, piece, turn, (x, UP + float(deep(x, z)) + up, z))


def slope(x, z):
    """A turn that lays something flat along the slope there."""
    e = 0.12
    gx, gz = float(deep(x + e, z) - deep(x - e, z)) / (2 * e), float(deep(x, z + e) - deep(x, z - e)) / (2 * e)
    return basis((1, gx, 0), (-gx, 1, -gz))


# Plates of plaster as big as they hold together, most of them face down.
for i, (x, z, sx, sz, thick, yaw, tip, over, up) in enumerate((
        (14.62, 6.62, 0.86, 0.62, 0.034, 0.5, 0.10, False, 0.045), (15.20, 7.18, 0.72, 0.60, 0.040, -0.7, -0.38, True, 0.13),
        (14.42, 7.30, 0.58, 0.44, 0.030, 1.9, 0.06, True, 0.035), (15.42, 6.28, 0.66, 0.50, 0.036, 2.7, 0.52, False, 0.15),
        (14.10, 6.86, 0.40, 0.30, 0.028, 0.9, -0.05, False, 0.020), (15.02, 5.86, 0.46, 0.38, 0.030, -1.2, 0.12, True, 0.035),
        (14.86, 7.50, 0.44, 0.34, 0.032, 3.6, 0.72, False, 0.10), (13.86, 7.42, 0.26, 0.20, 0.024, 2.2, 0.03, False, 0.012),
        (14.36, 5.98, 0.28, 0.24, 0.024, 4.4, -0.04, True, 0.013))):
    turn = slope(x, z) @ rot(1, yaw) @ rot(2, tip) @ (rot(0, math.pi) if over else np.eye(3))
    lay(fragment((sx, sz), thick, 1200 + i * 17, tol=0.010, grid=0.14, along=0.030), x, z, turn, up)

# Laths: in bundles where they are still nailed, single where they sprang loose.
for (x, z, yaw, tip, n, long) in ((14.78, 6.34, 0.42, 0.42, 7, 0.95), (15.28, 6.86, -0.95, 0.75, 6, 0.80), (14.30, 7.12, 1.75, 0.16, 5, 0.70), (15.30, 7.52, 0.2, 0.55, 5, 0.6)):
    q = slope(x, z) @ rot(1, yaw) @ rot(2, tip)
    for k in range(n):
        ln = long * rng.uniform(0.45, 1.0)
        p = Pile()
        plank(p, -ln * 0.45, ln * 0.55, 0, float(rng.random()), rng, y=0, wide=0.028, thick=0.0075, step=0.3, under=True, cup=0.0, torn=(True, True), long=0.05)
        lay(p, x + 0.0, z, q @ rot(1, rng.normal(0, 0.06)) @ rot(2, rng.normal(0, 0.05)), 0.05, wood) if k == 0 else put(wood, p, q @ rot(1, rng.normal(0, 0.07)) @ rot(2, rng.normal(0, 0.05)), np.array((x, UP + float(deep(x, z)) + 0.05, z)) + q @ np.array((rng.normal(0, 0.05), rng.normal(0, 0.006), (k - n / 2) * 0.042)))
for i in range(26):
    r, t = abs(rng.normal(0, 0.62)), rng.uniform(1.7, 5.2)
    x, z = float(np.clip(MID[0] + math.cos(t) * r * 2.0, 13.35, EAST - 0.3)), float(np.clip(MID[1] + math.sin(t) * r * 1.8, NORTH + 0.3, SOUTH - 0.3))
    ln = float(np.clip(0.30 * math.exp(rng.normal(0, 0.55)), 0.08, 0.85))
    p = Pile()
    plank(p, -ln / 2, ln / 2, 0, float(rng.random()), rng, y=0, wide=0.028, thick=0.0075, step=0.3, under=True, cup=0.0, torn=(True, True), long=0.05)
    lay(p, x, z, slope(x, z) @ rot(1, rng.uniform(0, 6.3)) @ rot(2, rng.normal(0, 0.10)) @ rot(0, rng.normal(0, 0.12)), 0.012 + 0.01 * rng.random(), wood)

# The joists. One broke in the middle: a half of it hangs from the dark and stands on its splinters.
timber(wood, (15.10, UP + 3.12, 6.10), (14.46, UP + 0.20, 7.04), 0.066, 0.165, 0.31, rng, torn=(False, True), long=0.30)
timber(wood, (13.92, UP + 0.075, 6.30), (15.70, UP + 0.70, 7.42), 0.066, 0.160, 0.64, rng, torn=(True, True), long=0.26)
# Roof boards that came with them.
for x, z, yaw, tip, ln, wide in ((14.95, 6.72, 2.4, 0.30, 0.95, 0.142), (15.35, 7.36, 0.9, -0.36, 0.70, 0.128), (14.2, 7.55, 0.15, 0.07, 0.62, 0.135)):
    p = Pile()
    plank(p, -ln / 2, ln / 2, 0, float(rng.random()), rng, y=0, wide=wide, thick=0.022, step=0.3, under=True, cup=0.004, torn=(True, True))
    lay(p, x, z, slope(x, z) @ rot(1, yaw) @ rot(2, tip), 0.07, wood)
# The conduit that fed the lamp.
s = np.linspace(0, 1, 14)
tube(iron, np.stack([14.05 + 0.75 * s, UP + 0.05 + deep(14.05 + 0.75 * s, 7.18 - 0.5 * s) + 0.16 * np.sin(s * 2.7) ** 2, 7.18 - 0.5 * s + 0.09 * np.sin(s * 5)], 1), 0.0085, 6, (*RUST, 0.95), (0.62, 0.3))

# Lumps and crumbs, thick on the slope and thin across the boards.
for i in range(150):
    t, r = rng.uniform(0, 6.3), math.sqrt(rng.random()) * 1.12
    x, z = MID[0] + math.cos(t) * r * REACH[0], MID[1] + math.sin(t) * r * REACH[1]
    size = float(np.clip(0.026 * math.exp(rng.normal(0, 0.66)), 0.013, 0.115))
    if x > EAST - size or not NORTH + size < z < SOUTH - size:
        continue
    rock(stone if size > 0.05 else small, (x, UP + float(deep(x, z)) - size * 0.2, z), size, rng, 3 if size > 0.085 else 2 if size > 0.034 else 1)
for i in range(620):
    t, r = rng.uniform(0, 6.3), abs(rng.normal(0, 0.80))
    x, z = MID[0] + math.cos(t) * r * REACH[0], MID[1] + math.sin(t) * r * REACH[1]
    if x > EAST - 0.02 or not NORTH + 0.02 < z < SOUTH - 0.02 or x < 13.0:
        continue
    crumb(small, (x, UP + max(float(deep(x, z)) - 0.004, 0.0), z), rng.uniform(0.004, 0.013) if i % 6 else rng.uniform(0.013, 0.026), rng)

export(os.path.join(OUT, "fall.glb"), [make("fall", [("stone", stone), ("wood", wood), ("iron", iron)]), make("fall_small", [("stone", small)])])
for name, p in (("stone", stone), ("wood", wood), ("iron", iron), ("small", small)):
    print("fall %-6s %6d tris" % (name, sum(len(t) for t in p.t)))
# For whoever plants or drops leaves on it: heights every 20 cm, HeroLiving.HEAP.
print("HEAP", [int(round(float(deep(13.2 + 0.2 * i, 4.8 + 0.2 * k)) * 100)) for i in range(14) for k in range(16)])
