"""The birch in the lobby: the first tree to find any hole in any roof.

    blender -b --factory-startup -P tools/models/lobby_birch.py

Fifteen years old, nine centimetres through, seven metres tall because it had to be. It leans out
of the ivy's shade and straightens under the hole. `wood`: trunk with its knots, split black foot
and curls of loose bark, two suckers from the same root, boughs, twigs, and the roots that lie on
top of the floor. `leaves`: every leaf its own blade, folded at the rib. True position, the game's
metres. Corner colours, wood: r 0 white bark .. 1 brown, g how black, b 1 on the inside of a curl,
a shade; leaves: r how far it swings, g phase, b tone, a how much light reaches it.
Also draws leaf_birch.png, four leaves by plain maths. Writes assets/models/own/lobby/birch.glb.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy                                                         # noqa: E402
import numpy as np                                                 # noqa: E402
import kitchen_kit as kit                                          # noqa: E402
from kitchen_form import fbm, perlin, smooth, unit, write          # noqa: E402

OUT = os.path.join(kit.ROOT, "assets", "models", "own", "lobby")
FOOT = np.array((5.3, 0.055, 11.0))
LIGHT = np.array((4.9, 8.6, 11.2))
HOLE = (3.12, 5.88, 10.12, 12.38)
TOP = 6.12
kit.reset()
rng = np.random.default_rng(1978)
V, T, UV, C, count = [], [], [], [], 0
part, starts = "trunk", {}                       # trunk (throws the shadow), crown, roots: each steps down by its own distance


def add(v, t, uv, c):
    global count
    starts.setdefault(part, []).append(len(V))
    V.append(v)
    T.append(np.asarray(t) + count)
    UV.append(np.asarray(uv)[np.asarray(t)])
    C.append(np.broadcast_to(c, (len(v), 4)).astype(float))
    count += len(v)


def curve(pts, step):
    p = np.array(pts, float)
    out = []
    for i in range(len(p) - 1):
        a, b, c, d = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, len(p) - 1)]
        n = max(1, int(round(np.linalg.norm(c - b) / step)))
        for t in np.arange(n) / n:
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [p[-1]])


def tube(path, radius, sides, colour, shape=None, v0=0.0):
    """`shape(angle, length along)` adds to the radius. Returns the frame of every ring."""
    n = len(path)
    d = unit(np.gradient(path, axis=0))
    side = np.cross(d[0], (0, 0, 1.0) if abs(d[0][2]) < 0.8 else (1.0, 0, 0))
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    ang = np.linspace(0, math.tau, sides + 1)
    rings, uvs, frames = [], [], []
    wide = float(np.max(radius)) * math.tau
    wraps = max(1, round(wide / 0.4))              # the scan is 40 cm wide and has to meet itself
    for i in range(n):
        side = side - d[i] * (side @ d[i])
        side /= np.linalg.norm(side)
        up = np.cross(side, d[i])
        r = radius[i] + (shape(ang, np.full_like(ang, run[i])) if shape else 0.0)
        rings.append(path[i] + (np.cos(ang) * r)[:, None] * side + (np.sin(ang) * r)[:, None] * up)
        uvs.append(np.stack([ang / math.tau * wraps, np.full_like(ang, (v0 + run[i]) / 0.4)], 1))
        frames.append((side, up, d[i]))
    v, uv = np.vstack(rings), np.vstack(uvs)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(sides), indexing="ij")
    a = (i * (sides + 1) + j).ravel()
    w = sides + 1
    add(v, np.vstack([np.stack([a, a + w, a + 1], 1), np.stack([a + 1, a + w, a + w + 1], 1)]), uv, colour(v, run) if callable(colour) else colour)
    return run, frames


# ---------------------------------------------------------------- the trunk

trunk = curve([FOOT + (0.0, -0.05, 0.0), FOOT + (-0.028, 0.35, 0.0), FOOT + (-0.01, 1.15, 0.02), FOOT + (0.10, 2.05, 0.03), FOOT + (0.19, 3.05, 0.06), FOOT + (0.18, 4.15, 0.12), FOOT + (0.07, 5.25, 0.2), FOOT + (-0.04, 6.25, 0.27), FOOT + (-0.03, 6.62, 0.29)], 0.03)
height = trunk[:, 1] - trunk[0, 1]
base = 0.050 * (1 - height / 7.4) ** 0.8 + 0.034 * np.exp(-height / 0.10)
knots = [(float(h), float(rng.uniform(0, math.tau)), float(rng.uniform(0.6, 1.2))) for h in (0.52, 0.86, 1.07, 1.33, 1.52, 1.69, 1.83, 2.02, 2.2, 2.37, 2.55, 2.8)]
low = height < 2.9


def bark(a, s):
    out = 0.0042 * np.exp(-s / 0.14) * 3.0 * np.cos(a * 5 + 0.7 + s * 2) + 0.0016 * perlin(np.cos(a) * 2.2 + 5, np.sin(a) * 2.2 + s * 2.4, 3)
    out = out + 0.0007 * smooth(0.1, 0.5, perlin(a * 1.1, s * 58, 7))                      # welts running round it
    split = smooth(0.62, 0.10, s + 0.12 * perlin(a * 1.5, s * 3, 9))
    out = out - 0.0085 * split * smooth(0.05, 0.45, perlin(np.cos(a) * 5.0 + s * 3.0, np.sin(a) * 5.0 + s * 9.0, 11))   # the old foot, split in blocks
    for h, w, k in knots:
        da = np.abs((a - w + math.pi) % math.tau - math.pi) * 0.05
        q = np.hypot(da / 0.020, (s - h) / 0.017) / k
        out = out + 0.0062 * k * np.exp(-q * q) - 0.0060 * k * np.exp(-(q / 0.42) ** 2)
    return out


def white(v, run):
    k = np.repeat(run, len(v) // len(run))
    ang = np.tile(np.linspace(0, math.tau, len(v) // len(run)), len(run))
    black = smooth(0.70, 0.12, k + 0.16 * perlin(ang * 1.5, k * 3, 9))
    for h, w, s in knots:                          # a black eyebrow over every scar
        da = np.abs((ang - w + math.pi) % math.tau - math.pi) * 0.05
        up = k - h
        black = np.maximum(black, 0.95 * np.exp(-((np.abs(up + da * 0.55) / 0.011) ** 2)) * (da < 0.046 * s))
        black = np.maximum(black, np.exp(-(np.hypot(da, up) / (0.011 * s)) ** 2))
    return np.stack([smooth(3.6, 6.4, k) * 0.7, np.clip(black, 0, 1), np.zeros_like(k), np.ones_like(k)], 1)


run, frames = tube(trunk[low], base[low], 26, white, bark)
top = np.concatenate([[trunk[low][-1]], trunk[~low][2::4], [trunk[-1]]])
tube(top, np.interp(top[:, 1], trunk[:, 1], base), 12, lambda v, r: white(v, r + 2.9), None, 2.9)

# Curls of loose bark, still on by one edge.
for k in range(46):
    h = rng.uniform(0.45, 2.75)
    i = int(np.searchsorted(run, h)) - 1
    side, up, d = frames[i]
    a0, wide, tall = rng.uniform(0, math.tau), rng.uniform(0.02, 0.07), rng.uniform(0.006, 0.030)
    way, r = rng.choice((-1, 1)), base[low][i] + 0.0012
    n = 7
    s = np.linspace(0, 1, n)
    a = a0 + way * s * wide / r * 0.55
    off = 0.0004 + (0.030 * wide / 0.05) * s ** 2.2
    back = way * -0.4 * s ** 3 * wide / r
    rows = []
    for e in (-0.5, 0.5):
        z = tall * e * (1 - 0.55 * s ** 2) + 0.004 * np.sin(s * 5 + k)
        rows.append(trunk[low][i] + (np.cos(a + back) * (r + off))[:, None] * side + (np.sin(a + back) * (r + off))[:, None] * up + z[:, None] * d)
    v = np.vstack(rows)
    j = np.arange(n - 1)
    t = np.vstack([np.stack([j, j + 1, j + n], 1), np.stack([j + 1, j + n + 1, j + n], 1)])
    add(v, t if way > 0 else t[:, ::-1], np.stack([np.tile(s * wide / 0.4, 2) + k * 0.37, np.repeat([0, tall / 0.4], n) + k * 0.61], 1), (0.15, 0.0, 1.0, 1.0))

# ---------------------------------------------------------------- everything that grows out of it

LV, LT, LUV, LC, lcount = [], [], [], [], 0


def leaf(at, way, face, size, phase):
    """A blade in four triangles, folded along the rib and drooping at the tip."""
    global lcount
    y = way / np.linalg.norm(way)
    x = np.cross(y, face)
    x /= max(np.linalg.norm(x), 1e-6)
    z = np.cross(x, y)
    fold, droop = rng.uniform(0.10, 0.34), rng.uniform(0.05, 0.32)
    pts = [(0, 0, 0), (-0.45, 0.10, fold * 0.40), (-0.45, 0.47, fold * 0.36 - droop * 0.2), (0.45, 0.10, fold * 0.40), (0.45, 0.47, fold * 0.36 - droop * 0.2), (0, 1.0, -droop)]
    tris = np.array([(0, 2, 1), (0, 5, 2), (0, 3, 4), (0, 4, 5)])
    v = np.array([at + (p[0] * x + p[1] * y + p[2] * z) * size for p in pts])
    kind = rng.choice(4, p=(0.46, 0.34, 0.14, 0.06))
    uv = np.array([(0.5 + p[0], p[1]) for p in pts])
    uv = np.stack([(kind + 0.02 + uv[:, 0] * 0.96) / 4, 0.01 + uv[:, 1] * 0.98], 1)
    LV.append(v)
    LT.append(tris + lcount)
    LUV.append(uv[tris])
    LC.append(np.tile((rng.uniform(0.35, 1.0), phase % 1.0, rng.random(), 1.0), (6, 1)) * np.array([[s, 1, 1, 1] for s in (0.2, 0.4, 0.7, 0.4, 0.7, 1.0)]))
    lcount += 6


def inside(p):
    return p[1] < TOP or (HOLE[0] < p[0] < HOLE[1] and HOLE[2] < p[2] < HOLE[3])


def twig(at, way, long, r, phase):
    n = max(2, int(long / 0.06))
    p, d = at.copy(), way / np.linalg.norm(way)
    pts = [p.copy()]
    for i in range(n):
        d = unit(d + rng.normal(0, 0.17, 3) + np.array((0, -0.10, 0)))
        p = p + d * long / n
        if not inside(p):
            break
        pts.append(p.copy())
        for k in range(rng.integers(4, 6)):
            s = np.cross(d, (0, 1.0, 0)) * (1 if (i + k) % 2 else -1)
            out = d * 0.55 + s * 0.8 + np.array((0, rng.uniform(-0.95, 0.05), 0)) + rng.normal(0, 0.2, 3)
            leaf(p - d * rng.random() * long / n + unit(out) * rng.uniform(0.002, 0.014), out, np.array((0, 1.0, 0)) + rng.normal(0, 0.5, 3) + 0.4 * unit(LIGHT - p), rng.uniform(0.019, 0.035), phase + rng.random() * 0.12)
    if len(pts) > 1:
        q = np.array(pts)
        tube(q, np.linspace(r, 0.0007, len(q)), 3, (1.0, 0.0, 0.0, 1.0))


def bough(at, way, long, r):
    n = max(3, int(long / 0.085))
    p, d = at.copy(), unit(way)
    phase = rng.random()
    pts = [p.copy()]
    for i in range(n):
        s = (i + 1) / n
        d = unit(d + 0.07 * unit(LIGHT - p) + np.array((0, -0.10 * s, 0)) + rng.normal(0, 0.085, 3))
        p = p + d * long / n
        if not inside(p):
            break
        pts.append(p.copy())
        if s > 0.18:
            for k in range(1 + (rng.random() < 0.35)):
                turn = np.cross(d, (0, 1.0, 0)) * (1 if (i + k) % 2 else -1)
                twig(p, d * 0.75 + turn * rng.uniform(0.5, 1.0) + np.array((0, rng.uniform(-0.25, 0.3), 0)), rng.uniform(0.10, 0.30) * (1.15 - 0.5 * s), r * 0.42, phase)
    q = np.array(pts)
    if len(q) > 2:
        rad = np.linspace(r, 0.0012, len(q))
        rad[0] *= 1.7                             # the collar where it leaves the wood
        tube(q, rad, 6 if r > 0.004 else 4, (1.0, 0.0, 0.0, 1.0))


part = "crown"
turn = 0.6
for i in range(0, len(trunk), 5):
    h = trunk[i, 1]
    if h < 1.95 or i > len(trunk) - 4:
        continue
    turn += 2.4 + rng.normal(0, 0.3)
    if rng.random() < 0.30:
        continue
    long = np.interp(h, (1.9, 3.4, 4.6, 6.6), (0.42, 0.80, 0.95, 0.40)) * rng.uniform(0.6, 1.2)
    if math.cos(turn) < -0.3 and h < 3.6:
        long *= 0.6                                # the side people pass on, and the ivy's shade
    bough(trunk[i], np.array((math.cos(turn), rng.uniform(0.4, 1.0), math.sin(turn))), long, 0.0035 + base[i] * 0.16)
bough(trunk[-1], np.array((0.1, 1.0, 0.0)), 0.5, 0.005)
for pts, r in (([(-0.07, -0.02, -0.05), (-0.17, 0.65, -0.09), (-0.21, 1.5, -0.14), (-0.27, 2.5, -0.08), (-0.22, 3.5, 0.02)], 0.017), ([(0.08, -0.02, -0.07), (0.20, 0.55, -0.13), (0.26, 1.25, -0.11), (0.30, 1.85, -0.04)], 0.0105)):
    q = curve([FOOT + p for p in pts], 0.09)
    part = "trunk"
    tube(q, np.linspace(r, 0.003, len(q)), 8, (1.0, 0.15, 0.0, 1.0))
    part = "crown"
    for i in range(int(len(q) * 0.42), len(q), 2):
        turn += 2.4
        bough(q[i], np.array((math.cos(turn), 0.7, math.sin(turn))), rng.uniform(0.18, 0.42), 0.0034)

# Roots over the mound: down off the trunk, then along, in and out of the soil, over the slabs they broke, forking.
im = bpy.data.images.load(os.path.join(OUT, "mound.png"))          # lobby_floor.py: 3.6 m from (3.5, 9.2), white is 48 cm
im.colorspace_settings.name = "Non-Color"
px = im.size[0]
MOUND = np.array(im.pixels[:], np.float32).reshape(px, px, -1)[::-1, :, 0] * 0.48
for _ in range(3):                                # a root does not follow every clod
    MOUND = (np.roll(MOUND, 1, 0) + np.roll(MOUND, -1, 0) + np.roll(MOUND, 1, 1) + np.roll(MOUND, -1, 1) + 2 * MOUND) / 6


def floor_at(x, z):
    i, j = (np.clip(int((v - o) / 3.6 * px), 0, px - 1) for v, o in ((x, 3.5), (z, 9.2)))
    return float(MOUND[j, i])


def root(at, heading, long, r, level=0):
    n = max(4, int(long / 0.045))
    p = at.copy()
    pts, rad = [], []
    for i in range(n + 1):
        s = i / n
        pts.append(p.copy())
        rad.append(r * (1 - s) ** 0.7 + 0.0012)
        heading += rng.normal(0, 0.16)
        p = p + np.array((math.cos(heading), 0, math.sin(heading))) * long / n
        far = math.hypot(p[0] - FOOT[0], p[2] - FOOT[2])
        p[1] = floor_at(p[0], p[2]) + 0.13 * math.exp(-max(far - 0.05, 0) / 0.09) * (level == 0) + 0.016 * math.sin(s * 9 + heading) + rad[-1] * 0.10 - 0.012 * s
        if level < 2 and 2 < i < n - 3 and rng.random() < 0.13:
            root(p, heading + rng.choice((-1, 1)) * rng.uniform(0.5, 1.0), (1 - s) * long * rng.uniform(0.45, 0.9), rad[-1] * 0.7, level + 1)
    lump = lambda a, s: rad[0] * 0.16 * perlin(np.cos(a) * 1.7 + s * 9, np.sin(a) * 1.7 + s * 3, 21)
    tube(np.array(pts), np.array(rad), 9 if level == 0 else 6, (1.0, 0.45, 0.0, 1.0), lump)


part = "roots"
for k in range(10):
    a = k * math.tau / 10 + rng.normal(0, 0.18)
    root(FOOT + (math.cos(a) * 0.045, floor_at(FOOT[0], FOOT[2]) + 0.12, math.sin(a) * 0.045), a, rng.uniform(0.7, 1.7), rng.uniform(0.016, 0.034))


# ---------------------------------------------------------------- the leaf, drawn

def leaves_png():
    n = 512
    img = np.zeros((n, n * 4, 4))
    y, x = np.mgrid[0:n, 0:n]
    u, v = (x + 0.5) / n - 0.5, 1 - (y + 0.5) / n       # v runs from the stalk up to the tip
    tones = [((0.034, 0.044, 0.019), 0.0), ((0.042, 0.048, 0.021), 0.25), ((0.070, 0.058, 0.022), 0.6), ((0.052, 0.036, 0.019), 0.9)]
    for k, (tone, sick) in enumerate(tones):
        s = np.clip((v - 0.13) / 0.85, 0, 1)             # the blade starts above its stalk
        half = 0.415 * np.sin(np.pi * np.clip(s, 0, 1) ** 0.58) ** 0.86 * (1 - 0.30 * s) * (1 + 0.05 * fbm(v * 1.0, u * 0 + k, 2.0, 2, k))
        rib = np.abs(u) / np.maximum(half, 1e-4)
        vein = (v - 0.62 * np.abs(u)) * 13.5
        tooth = np.abs(vein * 1.0 % 1.0 - 0.72) * 0.050 + np.abs(vein * 4 % 1.0 - 0.7) * 0.016
        edge = half * (1 - tooth * 1.9) - np.abs(u)
        inside_ = np.clip(edge * n / 1.5, 0, 1) * (v > 0.13)
        stalk = np.clip((0.0085 - np.abs(u - 0.010 * np.sin(v * 9))) * n / 1.5, 0, 1) * (v < 0.17)
        a = np.maximum(inside_, stalk)
        side = np.abs((vein + 0.5) % 1.0 - 0.5) / 13.5
        lines = np.maximum(np.clip(1 - np.abs(u) / 0.0065, 0, 1), 0.75 * np.clip(1 - side / 0.0034, 0, 1) * (rib < 0.97))
        net = perlin(u * 90, v * 90, 5 + k)
        blot = smooth(0.25 - 0.4 * sick, 0.7 - 0.3 * sick, fbm(u, v, 3.2, 4, 30 + k) + 0.45 * rib ** 3)
        c = np.array(tone) * (1 + 0.20 * fbm(u, v, 5, 4, 40 + k) + 0.10 * net)[..., None]
        c = c * (1 - 0.7 * sick * blot[..., None]) + np.array((0.105, 0.062, 0.026)) * (0.7 * sick * blot)[..., None]
        c = c * (1 + 0.55 * lines[..., None]) + 0.012 * lines[..., None]
        holes = smooth(0.50, 0.53, perlin(u * 13 + k * 7, v * 13, 60 + k)) * (k in (1, 3)) * (rib < 0.8)
        spot = smooth(0.44, 0.50, perlin(u * 13 + k * 7, v * 13, 60 + k)) * (k in (1, 3))
        c = c * (1 - 0.6 * spot[..., None])
        img[:, k * n:(k + 1) * n, :3] = np.clip(c, 0, 1)
        img[:, k * n:(k + 1) * n, 3] = a * (1 - holes)
    for _ in range(12):                                  # let the colour run out past the edge, so mipmaps do not darken it
        solid = img[..., 3:4] > 0.5
        near = sum(np.roll(img[..., :3] * solid, r, (0, 1)) for r in ((0, 3), (0, -3), (3, 0), (-3, 0)))
        many = sum(np.roll(solid, r, (0, 1)).astype(float) for r in ((0, 3), (0, -3), (3, 0), (-3, 0)))
        img[..., :3] = np.where(solid, img[..., :3], np.where(many > 0, near / np.maximum(many, 1), img[..., :3]))
    srgb = np.where(img[..., :3] <= 0.0031308, img[..., :3] * 12.92, 1.055 * np.maximum(img[..., :3], 1e-6) ** (1 / 2.4) - 0.055)
    out = bpy.data.images.new("leaf", n * 4, n, alpha=True)
    out.colorspace_settings.name = "Non-Color"
    out.alpha_mode = "CHANNEL_PACKED"
    out.pixels.foreach_set(np.concatenate([srgb, img[..., 3:4]], 2)[::-1].astype(np.float32).ravel())
    out.filepath_raw = os.path.join(OUT, "leaf_birch.png")
    out.file_format = "PNG"
    out.save()


leaves_png()
wood = []
for name, runs in starts.items():
    first, v, t, uv, c = 0, [], [], [], []
    for i in runs:
        v.append(V[i])
        t.append(T[i] - T[i].min() + first)
        uv.append(UV[i].reshape(-1, 2))
        c.append(C[i])
        first += len(V[i])
    uv = np.vstack(uv)
    wood.append(write(name, np.vstack(v), np.vstack(t), uv, uv, np.vstack(c)))
uv = np.vstack([u.reshape(-1, 2) for u in LUV])
blades = write("leaves", np.vstack(LV), np.vstack(LT), uv, uv, np.vstack(LC))
kit.pick(wood + [blades])
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "birch.glb"), export_format='GLB', use_selection=True, export_materials='NONE', export_vertex_color='ACTIVE', export_yup=True, export_apply=True)
print("KIT birch", {o.name: len(o.data.polygons) for o in wood}, "wood", len(blades.data.polygons) // 4, "leaves", os.path.getsize(os.path.join(OUT, "birch.glb")) // 1024, "KB")
