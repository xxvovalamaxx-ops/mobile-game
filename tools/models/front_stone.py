"""Concrete, iron, zinc, glass and moss on the clinic's street side.

    python tools/models/front_stone.py

The canopy with its corner burst off its bars, two worn steps between low walls, cracked sills, the reveals of
the windows, the eaves, the downpipes with their collars, the glass that is left, and the moss on every ledge.
Writes assets/models/own/front/stone.glb; src/world/hero_front.gd gives the parts their materials.
Vertex colour: r green, g wet, b freshly broken, a sky it sees (front_kit.sky). UV2: lime wash left, a tone.
"""
import math
import os

import numpy as np

import front_kit as kit
from front_kit import BACK, CANOPY, FACE, HIGH, LOW, PORCH, WIN, YARD, fbm3, n3, smooth

rng = np.random.default_rng(77)
parts = {}


def shrink(b, by=0.05):
    return tuple(v + by for v in b[0]), tuple(v - by for v in b[1])


OVER = [((-0.1, -1.0, -1.0), (16.1, 6.6, FACE - 0.03)), shrink(CANOPY), shrink(kit.EAVES)] + [shrink(c, 0.06) for c in kit.CHEEKS]
OVER += [((c - 0.9, s - 0.08, FACE - 0.1), (c + 0.9, s - 0.03, FACE + 0.11)) for c, s, _ in HIGH + LOW] + [((3.2, -0.3, 14.1), (5.8, -0.03, 14.95)), ((-30, -1.5, 14.0), (46, YARD - 0.03, 40))]


def put(part, p, n, t, green, wet, raw, wash=0.0, tone=None, uv=None, boxes=OVER):
    p = np.asarray(p, np.float32)
    n = np.asarray(n, np.float32)
    lit = kit.sky(p, n, boxes, 0.02)
    c = np.stack([np.broadcast_to(np.clip(v, 0, 1), (len(p),)) for v in (green, wet, raw, lit)], 1)
    uv2 = np.stack([np.broadcast_to(wash, (len(p),)), np.full(len(p), rng.random() if tone is None else tone)], 1)
    parts.setdefault(part, kit.Mesh()).add(p, n, c, t, uv, uv2)


def patch(a, b, c, nu, nv, rough=0.004, seed=0):
    """A square of rough plaster: corner `a`, edges to `b` and to `c`; faces cross(b - a, c - a)."""
    a, b, c = (np.array(v, float) for v in (a, b, c))
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
    p = a + u.reshape(-1, 1) * (b - a) + v.reshape(-1, 1) * (c - a)
    n = np.cross(b - a, c - a)
    n /= np.linalg.norm(n)
    p = p + n * (rough * fbm3(*p.T, 0.16, 3, seed))[:, None]
    t = kit.grid_tris(nu, nv)
    if np.cross(p[t[0, 1]] - p[t[0, 0]], p[t[0, 2]] - p[t[0, 0]]) @ n < 0:
        t = t[:, ::-1]
    return p, kit.normals(p, t), t


def bar(part, path, r=0.006, seed=0, sides=7):
    """A ribbed bar gone to rust."""
    path = np.array(path, float)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    n = max(int(run[-1] / 0.019), 3)
    s = np.linspace(0, run[-1], n)
    q = np.stack([np.interp(s, run, path[:, k]) for k in range(3)], 1)
    radii = r * (1 + 0.16 * (np.arange(n) % 2) + 0.18 * n3(s, seed, 0, 0.05, seed))
    p, nn, t, uv = kit.tube(q, radii, sides)
    put(part, p, nn, t, 0, 0.35, 0.8, 0, uv=uv)


# ---------------------------------------------------------------- the canopy

(cx0, cy0, _), (cx1, cy1, cz1) = CANOPY
lo, hi = (cx0, cy0, FACE - 0.03), (cx1, cy1, cz1)
bites = [((6.22, 2.90, 15.60), 0.40, 0.17), ((5.55, 2.84, 15.63), 0.27, 0.085), ((4.95, 2.83, 15.62), 0.15, 0.04), ((3.42, 2.84, 15.62), 0.19, 0.05), ((2.72, 3.02, 15.05), 0.15, 0.05), ((2.74, 2.86, 15.58), 0.13, 0.045),
         ((5.62, 2.83, 15.05), 0.36, 0.030), ((3.5, 2.83, 14.75), 0.30, 0.018), ((4.35, 3.06, 15.62), 0.12, 0.03)]
p, n, t, raw = kit.worn_block(lo, hi, 0.044, 0.024, 0.011, 5, bites, 0.0028, skip=[(2, -1), (1, 1)],
                              sag=lambda q: np.stack([0 * q[:, 0], -0.030 * smooth(q[:, 0], 4.2, 6.3) * smooth(q[:, 2], 14.2, 15.6) - 0.012 * smooth(q[:, 2], 14.3, 15.6), 0 * q[:, 0]], 1))
x, y, z = p.T
under = smooth(-n[:, 1], 0.4, 0.9)
front = smooth(np.maximum(n[:, 2], np.abs(n[:, 0])), 0.4, 0.9)
green = 0.95 * smooth(n[:, 1], 0.2, 0.8) + front * (0.40 + 0.35 * fbm3(x, y, z, 0.4, 3, 3)) + 0.55 * under * smooth(z, 15.25, 15.6) + 0.35 * under * smooth(np.abs(x - 4.5), 1.3, 1.75)
wet = 0.95 * front + under * (0.25 + 0.75 * smooth(z, 15.3, 15.58) + 0.6 * smooth(fbm3(x, 0, z, 0.55, 3, 8), 0.15, 0.7))
put("stone", p, n, t, green * (1 - 0.7 * raw), wet, raw, 0.62 * under)
# The mat of bars it was poured on, bared where the lip has burst.
for zz, x0, x1 in ((15.575, 4.72, 6.27), (15.46, 5.2, 6.26), (15.33, 5.6, 6.22)):
    w = np.linspace(x0, x1, 14)
    bar("iron", np.stack([w, 2.878 - 0.028 * smooth(w, 4.6, 6.2) - 0.02 * np.abs(n3(w, zz, 1, 0.4, 2)), zz + 0.012 * n3(w, zz, 2, 0.3, 4)], 1), 0.0062, int(zz * 100))
for xx, far, dip in ((5.32, 15.60, 0.004), (5.5, 15.64, 0.02), (5.68, 15.70, 0.05), (5.86, 15.73, 0.09), (6.03, 15.69, 0.03), (6.19, 15.66, 0.12)):
    bar("iron", [(xx, 2.875, 15.2), (xx + 0.004, 2.862, 15.45), (xx + 0.01, 2.858 - dip * 0.3, far - 0.05), (xx + rng.normal(0, 0.03), 2.858 - dip, far)], 0.0055, int(xx * 100))
# The lamp's old hook in the soffit, and its wire.
bar("iron", [(4.5, 2.84, 14.95), (4.5, 2.78, 14.95), (4.515, 2.765, 14.96), (4.52, 2.785, 14.965)], 0.004, 9)
w = np.linspace(0, 1, 9)
q, nn, tt, uu = kit.tube(np.stack([4.5 + 0.12 * w + 0.01 * np.sin(w * 9), 2.835 - 0.34 * w ** 0.8, 14.95 + 0.05 * np.sin(w * 4)], 1), 0.0028, 5)
put("iron", q, nn, tt, 0.2, 0.9, 0, uv=uu)

# Moss: a thick roll along the lip all round, let down over it in rags.
for k, (long, along, start, seed) in enumerate(((3.50, (1, 0, 0), (cx0 + 0.02, 3.045, 15.22), 61), (1.42, (0, 0, 1), (cx0 + 0.40, 3.045, 14.12), 62), (1.36, (0, 0, -1), (cx1 - 0.40, 3.03, 15.5), 63))):
    W, N, T, h = kit.moss_run([(0, 0), (0.34, 0.0), (0.398, -0.012), (0.412, -0.035), (0.414, -0.27)], long, 0.020, seed, 0.042, 0.55, 0.235, along, start)
    W[:, 1] -= 0.030 * smooth(W[:, 0], 4.2, 6.3) * smooth(W[:, 2], 14.2, 15.6)
    put("moss", W, N, T, h, 0, 0)

# ---------------------------------------------------------------- steps, and the low walls beside them

lay = lambda q: np.stack([0 * q[:, 0], -0.016 * np.exp(-((q[:, 0] - 4.5) / 0.55) ** 2) * smooth(q[:, 2], 14.35, 15.0) + 0.006 * n3(q[:, 0], 0, q[:, 2], 0.7, 3), 0 * q[:, 0]], 1)
for lo, hi, seed, bites in (((3.12, -0.36, FACE - 0.10), (5.88, 0.004, 15.00), 21, [((3.55, 0.0, 15.0), 0.16, 0.05), ((5.3, 0.0, 15.02), 0.24, 0.06), ((4.2, 0.0, 15.0), 0.08, 0.025)]),
                            ((3.10, -0.40, 14.9), (5.90, -0.088, 15.37), 22, [((3.2, -0.09, 15.37), 0.22, 0.07), ((4.75, -0.09, 15.38), 0.14, 0.04), ((5.75, -0.1, 15.36), 0.2, 0.05)])):
    p, n, t, raw = kit.worn_block(lo, hi, 0.032, 0.02, 0.012, seed, bites, 0.0022, skip=[(1, -1), (2, -1)], sag=lay)
    x, y, z = p.T
    trod = np.exp(-((x - 4.5) / 0.6) ** 2)
    corner = smooth(np.abs(x - 4.5), 0.75, 1.3)
    riser = smooth(n[:, 2], 0.4, 0.9)
    back = np.exp(-(z - lo[2] - 0.12) / 0.09) if lo[2] > 14.5 else np.exp(-(z - 14.12) / 0.06)
    put("stone", p, n, t, np.clip(0.25 + 0.6 * corner + 0.35 * back + 0.45 * riser - 0.45 * trod + 0.3 * fbm3(x, y, z, 0.3, 3, 4), 0, 1) * (1 - 0.6 * raw), 0.55 + 0.45 * riser, raw)
for k, (lo, hi) in enumerate(kit.CHEEKS):
    s = -1 if k == 0 else 1
    p, n, t, raw = kit.worn_block(lo, hi, 0.036, 0.02, 0.012, 31 + k, [((lo[0] + 0.02, 0.1, 15.5), 0.18, 0.045), ((hi[0], 0.35, 14.7), 0.16, 0.02)], 0.003, skip=[(1, -1), (2, -1)])
    x, y, z = p.T
    low = smooth(0.32 - y + YARD, -0.1, 0.3)
    put("stone", p, n, t, np.clip(0.30 + 0.6 * low + 0.35 * fbm3(x, y, z, 0.35, 3, 6), 0, 1), 0.85, raw, 0.32)
    bites = [((hi[0] + 0.05, 0.64, 15.55), 0.17, 0.06)] if k == 0 else [((lo[0] - 0.04, 0.66, 15.0), 0.15, 0.05), ((hi[0], 0.60, 15.58), 0.12, 0.05)]
    p, n, t, raw = kit.worn_block((lo[0] - 0.045, 0.55, FACE - 0.02), (hi[0] + 0.045, 0.645, 15.565), 0.034, 0.018, 0.013, 41 + k, bites, 0.0025, skip=[(2, -1)],
                                  sag=lambda q: np.stack([0 * q[:, 0], 0.010 * s * (q[:, 0] - lo[0]) - 0.004 * (q[:, 2] - 14.1), 0 * q[:, 0]], 1))
    x, y, z = p.T
    put("stone", p, n, t, np.clip(0.85 * smooth(n[:, 1], 0.2, 0.8) + 0.35, 0, 1) * (1 - 0.7 * raw), 0.9, raw)
    W, N, T, h = kit.moss_run([(0, 0), (0.05, 0.006), (0.37, 0.006), (0.405, -0.01), (0.41, -0.18)], 1.46, 0.019, 50 + k, 0.028, 0.32, 0.16, (0, 0, -1) if k else (0, 0, 1), (lo[0] - 0.045, 0.64, 15.565) if k else (hi[0] + 0.045, 0.64, 14.1))
    put("moss", W, N, T, h, 0, 0)

# The bench's two feet, cast with a slot for the slats; one has sunk.
for k, (bx, sunk, tilt) in enumerate(((1.12, 0.0, 0.02), (2.36, -0.045, -0.05))):
    for lo, hi in (((bx - 0.055, YARD - 0.1, 15.10), (bx + 0.055, YARD + 0.40, 15.56)), ((bx - 0.045, YARD + 0.34, 15.05), (bx + 0.045, YARD + 0.86, 15.15))):
        p, n, t, raw = kit.worn_block(lo, hi, 0.036, 0.018, 0.012, 71 + k, [((bx, YARD + 0.4, 15.58), 0.11, 0.05)], 0.003, skip=[(1, -1)], sag=lambda q: np.stack([tilt * (q[:, 1] - YARD), 0 * q[:, 0] + sunk, 0 * q[:, 0] - 0.16 * np.maximum(q[:, 1] - YARD - 0.4, 0)], 1))
        put("stone", p, n, t, np.clip(0.45 + 0.4 * smooth(n[:, 1], 0.2, 0.8) + 0.3 * smooth(p[:, 1], YARD + 0.25, YARD), 0, 1), 0.7, raw)

# ---------------------------------------------------------------- sills and reveals

for i, (c, sill, head) in enumerate(HIGH + LOW):
    high = i < len(HIGH)
    seed = 100 + i * 7
    # Cracked through where the wall moved: two lengths that no longer line up.
    cut = c + rng.uniform(-0.45, 0.45)
    for k, (x0, x1) in enumerate(((c - 0.93, cut - 0.005), (cut + 0.005, c + 0.92))):
        tilt, sunk = rng.normal(0, 0.014), -rng.uniform(0.0, 0.016) * k
        bites = [((rng.uniform(x0, x1), sill - 0.02, FACE + 0.15), rng.uniform(0.07, 0.15), rng.uniform(0.02, 0.05)) for _ in range(2)]
        if rng.random() < 0.45:
            bites.append(((x0 if k == 0 else x1, sill - 0.04, FACE + 0.14), 0.17, 0.09))
        p, n, t, raw = kit.worn_block((x0, sill - 0.105, BACK), (x1, sill + 0.004, FACE + 0.145), 0.032 if c < 9 else 0.06, 0.016, 0.010, seed + k, bites, 0.002, skip=[(2, -1)],
                                      sag=lambda q: np.stack([0 * q[:, 0], sunk + tilt * (q[:, 0] - (x0 + x1) / 2) - 0.10 * (q[:, 2] - BACK), 0 * q[:, 0]], 1))
        x, y, z = p.T
        front = smooth(n[:, 2], 0.4, 0.9)
        put("stone", p, n, t, np.clip(0.75 * smooth(n[:, 1], 0.2, 0.8) + front * (0.35 + 0.4 * fbm3(x, y, z, 0.3, 3, seed)), 0, 1) * (1 - 0.7 * raw), 0.5 + 0.5 * front, raw, 0.35)
    if c < 12.5:
        W, N, T, h = kit.moss_run([(0, 0), (0.15, -0.012), (0.305, -0.028), (0.327, -0.045), (0.33, -0.17)], 1.82, 0.020 if c < 9 else 0.034, seed + 3, 0.021, 0.05 + 0.2 * rng.random(), 0.12, (1, 0, 0), (c - 0.92, sill, BACK))
        if len(T):
            put("moss", W, N, T, h, 0, 0)
    d = FACE - 0.002
    for a, b, e, nu in (((c - WIN, sill - 0.02, BACK), (c - WIN, head, BACK), (c - WIN, sill - 0.02, d), 16), ((c + WIN, sill - 0.02, d), (c + WIN, head, d), (c + WIN, sill - 0.02, BACK), 16), ((c - WIN, head, BACK), (c + WIN, head, BACK), (c - WIN, head, d), 16)):
        p, n, t = patch(a, b, e, nu, 4, 0.004, seed)
        if n[:, 0].mean() * (c - a[0]) < -0.1 or (abs(b[0] - a[0]) > 1 and n[:, 1].mean() > 0):
            t, n = t[:, ::-1], -n
        put("stone", p, n, t, 0.25 + 0.4 * smooth(p[:, 1], sill + 0.3, sill), 0.45, 0.12, 0.45)
# The sides and the head of the porch.
for a, b, e in (((PORCH[0], 0, BACK), (PORCH[0], PORCH[2], BACK), (PORCH[0], 0, FACE)), ((PORCH[1], 0, FACE), (PORCH[1], PORCH[2], FACE), (PORCH[1], 0, BACK)), ((PORCH[0], PORCH[2], BACK), (PORCH[1], PORCH[2], BACK), (PORCH[0], PORCH[2], FACE))):
    p, n, t = patch(a, b, e, 26, 5, 0.004, 9)
    if n[:, 0].mean() * (4.5 - a[0]) < -0.1 or (abs(b[0] - a[0]) > 1 and n[:, 1].mean() > 0):
        t, n = t[:, ::-1], -n
    put("stone", p, n, t, 0.2 + 0.5 * smooth(p[:, 1], 0.5, 0), 0.4, 0.1, 0.5)

# ---------------------------------------------------------------- the eaves

x = -0.4
k = 0
while x < 16.3:
    to = min(x + rng.uniform(0.9, 2.1), 16.4)
    drop = 0.0 if rng.random() < 0.8 else -rng.uniform(0.01, 0.03)
    bites = [((rng.uniform(x, to), 6.32, 14.56), rng.uniform(0.12, 0.3), rng.uniform(0.03, 0.1)) for _ in range(3)]
    p, n, t, raw = kit.worn_block((x, 6.32 + drop, FACE - 0.05), (to - 0.008, 6.5 + drop, 14.56), 0.075, 0.02, 0.014, 200 + k, bites, 0.003, skip=[(2, -1), (1, 1)])
    put("stone", p, n, t, np.clip(0.9 * smooth(n[:, 1], 0.2, 0.8) + 0.4 * smooth(n[:, 2], 0.3, 0.9) + 0.25, 0, 1), 0.9, raw, 0.2)
    x, k = to, k + 1
W, N, T, h = kit.moss_run([(0, 0), (0.12, 0), (0.17, -0.012), (0.175, -0.30)], 16.6, 0.050, 230, 0.045, 0.35, 0.30, (1, 0, 0), (-0.35, 6.5, 14.39))
put("moss", W, N, T, h, 0, 0)

# ---------------------------------------------------------------- downpipes

def pipe(path, r=0.05, seed=0, dents=2):
    path = np.array(path, float)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    s = np.arange(0, run[-1] + 0.03, 0.06)
    q = np.stack([np.interp(s, run, path[:, k]) for k in range(3)], 1)
    q[:, 0] += 0.004 * n3(s, seed, 0, 0.6, seed)
    q = np.stack([kit.blur1(q[:, k], 1) for k in range(3)], 1)
    where = [(rng.uniform(0, run[-1]), rng.uniform(0, math.tau), rng.uniform(0.05, 0.13)) for _ in range(dents)]

    def squash(a, at):
        out = np.ones_like(a)
        for w, side, big in where:
            out -= 0.55 * np.exp(-((at - w) / big) ** 2) * np.clip(np.cos(a - side), 0, 1) ** 2
        return out
    p, n, t, uv = kit.tube(q, r, 13, squash)
    seam = smooth(fbm3(*p.T, 0.35, 3, seed), 0.1, 0.8)
    put("zinc", p, n, t, 0.35 * smooth(p[:, 1], 1.2, 0.0) + 0.15, 0.5, seam, 0.0, uv=uv)


def collar(x, y, z, off=0.0, seed=0, torn=False):
    """The band that held it: a ring, its bolt lugs, and the spike into the wall."""
    a = np.linspace(-math.pi * (0.55 if torn else 0.98), math.pi * 0.98, 15)
    ring = np.stack([x + 0.056 * np.sin(a) + (0.03 * smooth(-a, 0.6, 1.8) if torn else 0), y + off * np.cos(a), z + 0.056 * np.cos(a) + (0.05 * smooth(-a, 0.5, 1.8) if torn else 0)], 1)
    for dy in (0.0,):
        P = np.concatenate([ring + (0, 0.016, 0), ring - (0, 0.016, 0)])
        N = np.concatenate([ring - (x, y, z)] * 2)
        N /= np.linalg.norm(N, axis=1, keepdims=True)
        put("iron", P, N, kit.grid_tris(2, 15), 0, 0.6, 0.6)
    bar("iron", [(x + 0.055, y, z - 0.01), (x + 0.06, y - 0.004, FACE + 0.03), (x + 0.05, y, FACE - 0.03)], 0.007, seed)


pipe([(6.155, 6.34, 14.40), (6.155, 6.24, 14.30), (6.155, 6.10, 14.20), (6.155, 4.6, 14.19), (6.165, 3.34, 14.19)], 0.05, 1)
pipe([(6.225, 3.33, 14.27), (6.19, 2.0, 14.215), (6.150, 0.36, 14.19), (6.150, 0.22, 14.20), (6.150, 0.09, 14.27), (6.150, 0.05, 14.36)], 0.0485, 2, 3)
for y, torn in ((5.92, False), (4.47, False), (3.42, True), (2.35, True), (0.95, False)):
    collar(6.155 if y > 3 else 6.19, y, 14.19 if y > 3 else 14.21, 0.0, int(y * 10), torn)
pipe([(2.97, 6.34, 14.40), (2.97, 6.24, 14.30), (2.97, 6.1, 14.20), (2.97, 4.9, 14.19), (2.985, 3.62, 14.20)], 0.05, 3)
for y, torn in ((5.7, False), (4.3, False), (3.2, True), (1.4, True)):
    collar(2.97, y, 14.19, 0.012, int(y * 11), torn)
pipe([(0.35, YARD + 0.052, 16.30), (1.3, YARD + 0.062, 16.12), (2.45, YARD + 0.052, 15.98)], 0.047, 4, 5)       # the length that came off, where it fell

# ---------------------------------------------------------------- the sign: enamel on sheet iron, hanging by one end

ang = -0.024
nu, nv = 41, 9
u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
px, py = (u - 0.5) * 2.56, (v - 0.5) * 0.48
bend = 0.045 * smooth(u, 0.86, 1.0) * smooth(v, 0.55, 0.0) + 0.012 * np.sin(u * 7 + 1) * (v - 0.4) + 0.02 * smooth(0.1 - u, 0.0, 0.1) * v
co, si = math.cos(ang), math.sin(ang)
W = np.stack([7.56 + px * co - py * si, 3.07 + px * si + py * co, FACE + 0.075 + 0.04 * (0.5 - v) + bend], -1).reshape(-1, 3)
t = kit.grid_tris(nu, nv)
n = kit.normals(W, t)
if n[:, 2].mean() < 0:
    t, n = t[:, ::-1], -n
put("sign", W, n, t, 0, 0, 0, uv=np.stack([u, 1 - v], -1).reshape(-1, 2))
put("iron", W - n * 0.004, -n, t[:, ::-1], 0, 0.5, 1.0)
W3 = W.reshape(nu, nv, 3)
for edge in (W3[:, 0], W3[:, -1], W3[0], W3[-1]):                       # its folded rim
    q, nn, tt, uu = kit.tube(edge + (0, 0, 0.002), 0.0085, 5)
    put("iron", q, nn, tt, 0, 0.4, 0.75)
for xx in (6.56, 8.55):
    bar("iron", [(xx, 3.34, FACE - 0.02), (xx, 3.335, FACE + 0.06), (xx, 3.30, FACE + 0.075)], 0.008, int(xx * 10))

# ---------------------------------------------------------------- glass

def pane(x0, y0, x1, y1, z, luck, r):
    """One light: whole, cracked, or teeth round a hole; the putty never let go of the edge."""
    dirt = 0.25 + 0.75 * r.random()
    lean = r.normal(0, 0.006, 2)
    depth = lambda q: z + (q[:, 0] - x0) * lean[0] + (q[:, 1] - y0) * lean[1]

    def face(ring, edge=0.0):
        ring = np.array(ring, float)
        p = np.stack([ring[:, 0], ring[:, 1], depth(ring)], 1)
        t = [(0, k, k + 1) for k in range(1, len(ring) - 1)]
        put("glass", p, np.broadcast_to([0, 0, 1.0], p.shape), t, dirt, edge, 0, boxes=GLASS_OVER)
    if luck > 0.90:
        face([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
        return
    if luck < 0.26:
        return
    mid = np.array([x0 + (x1 - x0) * r.uniform(0.25, 0.75), y0 + (y1 - y0) * r.uniform(0.3, 0.8)])
    corners = [math.atan2(b - mid[1], a - mid[0]) % math.tau for a, b in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    angs = list(corners)
    a = r.random() * 0.5
    while a < math.tau:
        angs.append(a % math.tau)
        a += r.uniform(0.18, 0.75)
    angs = sorted(set(round(v, 3) for v in angs))
    deep, hole, rim = r.uniform(0.3, 0.9), [], []
    for a in angs:
        d = np.array([math.cos(a), math.sin(a)])
        s = min(((x1 if d[0] > 0 else x0) - mid[0]) / d[0] if abs(d[0]) > 1e-3 else 9, ((y1 if d[1] > 0 else y0) - mid[1]) / d[1] if abs(d[1]) > 1e-3 else 9)
        if r.random() < 0.5:
            deep = r.uniform(0.45, 1.0) if luck < 0.74 else r.uniform(0.05, 0.4)
        rim.append(mid + d * s)
        hole.append(mid + d * s * float(np.clip(deep + r.uniform(-0.12, 0.12), 0.04, 1.0)))
    for k in range(len(angs)):
        j = (k + 1) % len(angs)
        if r.random() < 0.20:
            continue                       # this tooth has dropped out
        g = 0.0011
        side = np.array([-(rim[k] - hole[k])[1], (rim[k] - hole[k])[0]])
        side = side / max(np.linalg.norm(side), 1e-6) * g
        face([rim[k] + side, rim[j], hole[j], hole[k] + side])
        # The broken edge catches the light.
        e = hole[j] - hole[k]
        if np.linalg.norm(e) > 0.006:
            m = np.array([-e[1], e[0]]) / np.linalg.norm(e) * 0.0028
            m = m if m @ (rim[k] - hole[k]) > 0 else -m
            q = np.array([hole[k], hole[j], hole[j] + m, hole[k] + m])
            p = np.stack([q[:, 0], q[:, 1], depth(q) + 0.0006], 1)
            put("glass", p, np.broadcast_to([0, 0, 1.0], p.shape), [(0, 1, 2), (0, 2, 3)], dirt, 0.9, 0, boxes=GLASS_OVER)


GLASS_OVER = [b for b in OVER[1:]]
for high, windows in ((True, HIGH), (False, LOW)):
    for i, (c, sill, head) in enumerate(windows):
        r = np.random.default_rng(300 + i + 50 * high)
        for q in kit.panes(i, high)[0]:
            pane(q[0] - 0.006, q[1] - 0.006, q[2] + 0.006, q[3] + 0.006, 13.984, r.random(), r)
        b = [(c - WIN - 0.02, sill - 0.03, 13.932), (c + WIN + 0.02, sill - 0.03, 13.932), (c + WIN + 0.02, head + 0.02, 13.932), (c - WIN - 0.02, head + 0.02, 13.932)]
        put("void", b, np.broadcast_to([0, 0, 1.0], (4, 3)), [(0, 1, 2), (0, 2, 3)], [1.0, 1.0, 1.0, 0.7, 0.25, 0, 0, 0, 0][i + 5 * (not high)], 0, 0)
# The lights beside and over the door (front_wood.py makes their bars).
r = np.random.default_rng(371)
for q, luck in (((3.40, 0.98, 3.79, 1.46), 0.5), ((3.40, 1.50, 3.79, 2.03), 0.35), ((5.21, 0.98, 5.60, 1.46), 0.1), ((5.21, 1.50, 5.60, 2.03), 0.7), ((3.40, 2.25, 3.92, 2.56), 0.75), ((3.97, 2.25, 4.48, 2.56), 0.3), ((4.52, 2.25, 5.03, 2.56), 0.9), ((5.08, 2.25, 5.60, 2.56), 0.45)):
    pane(*q, 13.99, luck, r)
for x0, y0, x1, y1 in ((3.23, 0.02, 3.90, 2.67), (5.10, 0.02, 5.77, 2.67), (3.90, 2.105, 5.10, 2.67)):
    put("void", [(x0, y0, 13.934), (x1, y0, 13.934), (x1, y1, 13.934), (x0, y1, 13.934)], np.broadcast_to([0, 0, 1.0], (4, 3)), [(0, 1, 2), (0, 2, 3)], 0.6, 0, 0)

# ---------------------------------------------------------------- moss on the carport's roof (front_wood.py builds it)

def roofed(W, n, t, h):
    p, q = kit.roof(W[:, 0] / 4.0, W[:, 2] / 4.1)
    p = p + q * (W[:, 1:2] + 0.045)
    n = kit.normals(p, t)
    put("moss", p, n if n[:, 1].mean() > 0 else -n, t if n[:, 1].mean() > 0 else t[:, ::-1], h, 0, 0, boxes=OVER[:1])


roofed(*kit.moss_run([(0, 0), (4.05, 0), (4.10, -0.02), (4.105, -0.20)], 4.0, 0.062, 90, 0.050, 0.10, 0.17))

names = {"stone": "stone", "iron": "iron", "zinc": "zinc", "moss": "moss", "sign": "sign", "glass": "glass", "void": "void"}
for k, m in parts.items():
    print("%-7s %6d" % (k, m.tris()))
kit.write_glb(os.path.join(kit.OUT, "stone.glb"), [(k, names[k], m) for k, m in parts.items()])
