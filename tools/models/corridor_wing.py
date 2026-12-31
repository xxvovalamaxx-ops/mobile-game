"""What is left of the east wing, seen through the torn doorway at the far end of the corridor.

  blender -b --factory-startup -P tools/models/corridor_wing.py

The corridor went on here once. The floor upstairs came down on it: one slab lies across from the
stump of a partition on the left to the rubble on the right, with its bars bent towards you; what
fell with it makes a slope that has buried the floor, and earth and roots push in from above. About
three metres of it are open. Nobody gets in: it is only ever looked at, by the light of a torch.

One file, assets/models/own/corridor/wing.glb, of the same thing made three times: wing_near, wing_far,
and wing_shade, the bare bulk of it, which is never seen and throws the shadows for both.
True positions in the game's metres. Materials and colours are the corridor ceiling's.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh                                                       # noqa: E402
import bpy                                                         # noqa: E402
import numpy as np                                                 # noqa: E402
import corridor_ceiling as cc                                      # noqa: E402

G = cc.G
X0, X1 = 15.98, 19.15            # just behind the doorway's wall, and as far as anything is
NORTH, SOUTH = 4.7, 7.9
EARTH = (0.050, 0.039, 0.027, 0.0)
WET = (0.55, 0.0)                # the first UV of whatever is earth: how rough it is

# The fallen slab: its middle, the way it lies (down to the right), and across that (away from you).
SLAB_C = np.array((17.78, 1.52, 6.18))
SLAB_D = cc.unit((0.05, -0.62, 0.78))
SLAB_W = cc.unit(np.array((1.0, -0.05, 0.0)) - np.dot((1.0, -0.05, 0.0), SLAB_D) * SLAB_D)
SLAB_N = np.cross(SLAB_W, SLAB_D)
SLAB_N = SLAB_N * (1 if SLAB_N[1] > 0 else -1)
SLAB_SIZE = (2.95, 1.70, 0.165)


def under_slab(x, z):
    """Height of the slab's underside over this spot."""
    return SLAB_C[1] - ((x - SLAB_C[0]) * SLAB_N[0] + (z - SLAB_C[2]) * SLAB_N[2]) / SLAB_N[1] - SLAB_SIZE[2] * 0.5 / SLAB_N[1]


def heap(x, z):
    """The slope of what came down: nothing at the doorway, head high at the back, and a hollow left
    under the slab that goes further in than any light."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    up = cc.smooth(16.25, 18.9, x)
    h = 2.30 * up ** 1.2 * (0.50 + 0.50 * cc.smooth(5.0, 7.1, z))
    h = h + (0.05 + 0.24 * up) * cc.fbm(x, z, 1.5, 3, 911) + 0.07 * cc.smooth(16.1, 16.7, x) * cc.fbm(x, z, 5.0, 3, 912)
    h = h - 1.25 * np.exp(-(((x - 18.25) / 0.75) ** 2 + ((z - 5.95) / 0.42) ** 2))
    return np.maximum(h, -0.01 + 0.012 * cc.fbm(x, z, 7.0, 2, 913))


def ground(stone, near):
    s = 0.093 if near else 0.23
    x, z = np.arange(X0 + 0.02, X1 + s, s), np.arange(NORTH - 0.12, SOUTH + 0.12 + s, s)
    X, Z = np.meshgrid(x, z, indexing="ij")
    rng = np.random.default_rng(920)
    X = X + rng.uniform(-0.3, 0.3, X.shape) * s * (X > X0 + 0.1)
    Z = Z + rng.uniform(-0.3, 0.3, Z.shape) * s
    # Not a hill: blocks that lie at all angles, with steps between them.
    cx, cz = cc.cells(X + 0.05 * cc.perlin(X * 6, Z * 6, 916), Z + 0.05 * cc.perlin(X * 6, Z * 6, 917), 0.27, 918)
    far_in = cc.smooth(16.15, 16.7, X)
    lie = 0.30 * heap(X, Z) + 0.70 * heap(cx, cz) + 0.45 * cc.perlin(cx * 41, cz * 41, 919) * (X - cx) + 0.45 * cc.perlin(cx * 37, cz * 43, 920) * (Z - cz) + 0.09 * cc.perlin(cx * 29, cz * 31, 921)
    Y = heap(X, Z) * (1 - far_in) + lie * far_in + 0.022 * far_in * cc.perlin(X * 13, Z * 13, 914)
    n, m = X.shape
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij")
    a, b, c, d = i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1
    a, b, c, d = (q.ravel() for q in (a, b, c, d))
    T = np.vstack([np.stack([a, d, b], 1), np.stack([b, d, c], 1)])
    V = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    hollow = np.clip(0.72 + 2.2 * (Y - (np.roll(Y, 1, 0) + np.roll(Y, -1, 0) + np.roll(Y, 1, 1) + np.roll(Y, -1, 1)) / 4) / s, 0.30, 1.0)
    col = np.tile(np.array((0.42, 1.0, 1.0, cc.CONCRETE)), (len(V), 1))
    col[:, 0] = np.clip(0.42 + 0.35 * cc.fbm(X, Z, 1.1, 2, 915), 0, 1).ravel()
    col[:, 2] = hollow.ravel()
    cc.split(stone, V, T, col, 28)


def broken_plate(pile, at, turn, size, own, rng, n, rough=0.05, bare=0.0):
    """A piece of floor slab, broken out all round: flat above and below, stones and paste at the edge.
    Its own axes are the columns of `turn`: along, through, across."""
    a = np.arange(n) * 2 * math.pi / n
    hx, hz, t = size[0] / 2, size[1] / 2, size[2]
    r = ((np.abs(np.cos(a)) / hx) ** 6 + (np.abs(np.sin(a)) / hz) ** 6) ** (-1 / 6)
    k = rng.uniform(0, 50)
    noise = lambda f, y: np.array([float(cc.perlin(math.cos(q) * f + k, math.sin(q) * f + y + k, 31)) for q in a])
    r = r * (1 + 0.10 * noise(1.7, 0.0)) + 0.09 * noise(4.5, 3.0) + 0.5 * rough * noise(11.0, 5.0)
    rows, raw, open_ = [], [], []
    # From the middle of the underside, over the broken edge, to the middle of the top. It breaks further back above.
    for f, y, torn, shift in ((0.0, -0.5, 0, 0), (0.55, -0.5, 0, 0), (0.93, -0.5, 0, 0), (1.0, -0.47, 0.6, 0.3), (1.0, -0.20, 1, 1), (0.985, 0.08, 1, 1), (0.955, 0.34, 1, 1), (0.93, 0.5, 0.7, 0.3), (0.85, 0.5, 0, 0), (0.5, 0.5, 0, 0), (0.0, 0.5, 0, 0)):
        push = shift * rough * (noise(9.0, 7.0 + y * 4.0) + 0.8 * noise(21.0, 9.0 + y * 9.0)) if shift else 0.0
        q = r * f + push
        wave = 0.006 * noise(3.0, 20 + f * 3) * (f > 0)
        rows.append(np.stack([np.cos(a) * q, np.full(n, y * t) + wave, np.sin(a) * q], 1))
        raw.append(np.full(n, max(float(torn), bare)))
        open_.append(np.clip(0.95 - (0.28 + 0.5 * np.abs(noise(16.0, y * 7.0))) * (torn > 0.5), 0.3, 1))
    v = np.vstack(rows)
    i, j = np.arange(n), (np.arange(n) + 1) % n
    T = np.vstack([np.vstack([np.stack([m * n + i, m * n + n + i, m * n + j], 1), np.stack([m * n + j, m * n + n + i, m * n + n + j], 1)]) for m in range(len(rows) - 1)])
    fn = np.cross(v[T[:, 1]] - v[T[:, 0]], v[T[:, 2]] - v[T[:, 0]])
    T = T[np.linalg.norm(fn, axis=1) > 1e-9]
    if np.sum(np.cross(v[T[:, 1]] - v[T[:, 0]], v[T[:, 2]] - v[T[:, 0]]) * v[T].mean(1)) < 0:
        T = T[:, [0, 2, 1]]
    if np.linalg.det(turn) < 0:
        T = T[:, [0, 2, 1]]
    col = np.stack([np.full(len(v), own), np.concatenate(raw), np.concatenate(open_), np.full(len(v), cc.CONCRETE)], 1)
    cc.split(pile, v @ np.asarray(turn).T + np.asarray(at), T, col, 40)
    return r


def bar(metal, path, r, near):
    cc.rebar(metal, path, r, 6 if near else 3, False)
    for i in (-1, -2):                 # its cut ends are as brown as the rest of it
        metal.c[i] = np.tile((0.018, 0.011, 0.007, 0.0), (len(metal.v[i]), 1))


def slabs(stone, metal, near):
    rng = np.random.default_rng(930)
    turn = np.stack([SLAB_D, SLAB_N, SLAB_W], 1)
    r = broken_plate(stone, SLAB_C, turn, SLAB_SIZE, 0.40, rng, 88 if near else 26, 0.05 if near else 0.03)
    # The bars it was cast on stick out of the break towards you and have bent under their own weight.
    n = len(r)
    for k, s in enumerate(np.linspace(-1.22, 1.04, 11)):
        s += rng.normal(0, 0.05)
        i = int(np.argmin(np.abs(np.cos(np.arange(n) * 2 * math.pi / n) * r - s) + 9 * (np.sin(np.arange(n) * 2 * math.pi / n) > 0)))
        edge = -math.sin(i * 2 * math.pi / n) * r[i]
        long, bend, side = rng.uniform(0.14, 0.50) if k % 3 else rng.uniform(0.50, 0.74), rng.uniform(0.15, 1.5), rng.normal(0, 0.35)
        t = np.linspace(0, 1, 7 if near else 4)
        p = [SLAB_C + SLAB_D * s - SLAB_W * (edge - 0.10) - SLAB_N * 0.035]
        for q in t[1:]:
            d = cc.unit(-SLAB_W + SLAB_D * side * q - np.array((0, 1.0, 0)) * bend * q * q + rng.normal(0, 0.06, 3))
            p.append(p[-1] + d * (long + 0.10) / (len(t) - 1))
        bar(metal, p, rng.uniform(0.0074, 0.0098), near)
    for s, w in ((1.40, -0.35), (1.36, 0.10), (-1.36, -0.5)):            # and out of its two ends
        way = math.copysign(1, s)
        p = [SLAB_C + SLAB_D * (s - 0.15 * way) + SLAB_W * w, SLAB_C + SLAB_D * (s + 0.10 * way) + SLAB_W * w, SLAB_C + SLAB_D * (s + 0.24 * way) + SLAB_W * (w - 0.10) + (0, 0.10, 0), SLAB_C + SLAB_D * (s + 0.30 * way) + SLAB_W * (w - 0.24) + (0, 0.24, 0)]
        bar(metal, p, 0.0080, near)
    # Smaller pieces of the same floor, further in and in front of it.
    for at, axes, size, m in (((18.42, 1.02, 5.42), (0.5, 0.9, 0.25), (1.05, 0.80, 0.16), 26), ((18.35, 2.12, 6.95), (-0.2, 0.5, 0.85), (0.95, 0.80, 0.16), 24), ((16.72, 0.27, 6.98), (0.35, 0.42, 0.7), (0.62, 0.46, 0.15), 22),
                              ((16.95, 0.17, 5.92), (0.9, 0.12, -0.5), (0.46, 0.34, 0.13), 18)):
        d = cc.unit(axes)
        broken_plate(stone, at, cc.basis(d, (0.25, 1, 0.1)) @ cc.rot(0, rng.normal(0, 0.3)), size, float(rng.random()), rng, m if near else 9, 0.035, 0.45)


def wall(face, u1, v1, whole, bare, seed, count, stone, wood, near, tol=0.015):
    """Plaster on laths, in plates, with paint clinging to it. `whole(u, v)` is above 0 where the wall still
    stands; `bare` are the patches where the plaster is off it."""
    o = (0.0, 0.0)
    g = G if near else G * 2
    u, v = np.arange(0, u1 + g, g, dtype=np.float32), np.arange(0, v1 + g, g, dtype=np.float32)
    U, V = np.meshgrid(u, v, indexing="ij")
    wu, wv = cc.jag(U, V, seed, 0.9)
    rng = np.random.default_rng(seed)
    left = whole(wu, wv).astype(np.float32)
    off = np.full(U.shape, -9.0, np.float32)
    for e in bare:
        off = np.maximum(off, cc.ellipse(wu, wv, e) + 0.05 * cc.fbm(U, V, 3.0, 3, seed + 1))
    # It has let go along the break as well, a hand's breadth or three.
    F0 = np.minimum(left - 0.05 - 0.16 * cc.smooth(-0.1, 0.6, cc.fbm(U, V, 1.7, 3, seed + 2)), -off)
    L = dict(cc.NEAR, tol=tol, ring=0.0, grid=0.30, small=0.006, rows=1) if near else dict(cc.FAR, tol=0.040, small=0.03, grid=0.9)
    best, label = np.full(U.shape, np.inf, np.float32), np.zeros(U.shape, np.int32)
    for i in range(count):
        d = np.hypot(wu - rng.uniform(0, u1), (wv - rng.uniform(0, v1)) * 0.8)
        m = d < best
        best, label = np.where(m, d, best), np.where(m, i, label)
    for i in range(count):
        mine = (label == i) & (F0 > 0)
        if mine.sum() * g * g < 0.012:
            continue
        F = np.where(mine, cc.edt(np.pad(mine, 1, constant_values=False), g)[1:-1, 1:-1] - 0.002 - 0.004 * rng.random(), -0.004)
        lift, pid = rng.uniform(0.0, 0.012), float(rng.random())
        out = lambda p, lift=lift: 0.018 + lift + 0.004 * cc.fbm(p[:, 0], p[:, 1], 3, 2, seed + 3)
        sheet(stone, face, F, o, out, L, 0.019, (pid, 0, 1, cc.PLASTER), g)
        S = np.minimum(F - 0.004, 0.11 * (0.02 + cc.fbm(U, V, 2.3, 3, seed + 4)))
        sheet(stone, face, S, o, lambda p, out=out: out(p) + 0.0035, L if tol < 0.01 or not near else dict(L, rows=0), 0.0035, (pid, 0, 1, cc.SKIN), g)
    # The laths it was thrown on, a finger apart, nailed by eye; some have snapped, some have gone.
    y = 0.02
    line = np.arange(0, u1, 0.01)
    while y < v1:
        wide, r = rng.uniform(0.024, 0.034), rng.random(4)
        at = y
        y += (wide + rng.uniform(0.005, 0.018)) * (1 if near else 3.0)
        if r[0] < 0.10:
            continue
        q = np.stack([line, np.full(len(line), at)], 1)
        show = (cc.samp(left, o, q, g) > -0.04 + 0.05 * r[1]) & ((cc.samp(F0, o, q, g) < 0.045) if near else (cc.samp(F0, o, q, g) < 0.02))
        cut = np.flatnonzero(np.diff(np.concatenate([[0], show.astype(int), [0]])))
        for a, c in zip(cut[::2], cut[1::2]):
            if (c - a) * 0.01 < 0.07:
                continue
            u0, u2 = line[a], line[c - 1] + (rng.uniform(0.0, 0.16) if r[2] < 0.5 else 0.0)
            if near and u2 - u0 > 0.4 and rng.random() < 0.35:
                m = rng.uniform(u0 + 0.12, u2 - 0.12)
                spans = [(u0, m, rng.normal(0, 0.10)), (m + rng.uniform(0.0, 0.12), u2, 0.0)]
            else:
                spans = [(u0, u2, rng.normal(0, 0.006))]
            for k, (p0, p1, tip) in enumerate(spans):
                A = face.at(np.array([[p0, at]]), np.array([-0.002]))[0]
                d = cc.unit(face.e1 + face.e2 * tip)
                box = dict(turn=np.stack([d, face.n, np.cross(d, face.n)], 1), taper=(0.6, rng.uniform(-0.3, 0.3), rng.uniform(-0.4, 0.4), rng.uniform(-0.02, 0.02)), skip=((1, -1), (0, -1)) if near and k < len(spans) - 1 else ((1, -1), (0, -1), (0, 1)))
                cc.box(wood, A + d * (p1 - p0) / 2, (p1 - p0, 0.0065, wide * (1 if near else 2.3)), (float(r[3]), 0.0, 0.75, 0), uv=(r[1] * 5, at * 3, 0), **box)


def sheet(pile, face, F, o, depth, L, thick, colour, g):
    """cc.sheet on a grid of any fineness."""
    if g == cc.G:
        cc.sheet(pile, face, F, o, depth, L, thick=thick, colour=colour)
        return
    was = cc.G
    cc.G = g
    cc.contours.__defaults__, keep = (g,) + cc.contours.__defaults__[1:], cc.contours.__defaults__
    cc.samp.__defaults__, kept = (g,), cc.samp.__defaults__
    try:
        cc.sheet(pile, face, F, o, depth, L, thick=thick, colour=colour)
    finally:
        cc.G, cc.contours.__defaults__, cc.samp.__defaults__ = was, keep, kept


def brick(pile, at, turn, rng, whole=0.0, chips=2):
    h = np.array((0.1075, 0.0325, 0.051))
    h[0] *= rng.uniform(max(0.35, whole), 1.0)
    pts = np.array([(sx * h[0] * rng.uniform(0.86, 1), sy * h[1] * rng.uniform(0.88, 1), sz * h[2] * rng.uniform(0.88, 1)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1) for _ in range(chips)])
    if chips == 1:                     # sound but for a corner or two
        pts = np.vstack([pts * rng.uniform(0.80, 1.0, (8, 1)) ** 0.5, pts[rng.integers(0, 8, 3)] * rng.uniform(0.78, 1.06, (3, 3))])
    cc.hull(pile, pts, (float(rng.random()), 0.12, 0.9, cc.BRICK), (0, 0), turn=turn, centre=at)


def opening(stone, wood, near):
    """The thickness of the wall you look through: brick, broken off course by course, no two alike."""
    rng = np.random.default_rng(935)
    dark = (0.35, 0.8, 0.42, cc.CONCRETE)
    for z0, z1 in ((5.22, 5.612), (6.988, 7.42)):
        cc.box(stone, (15.985, 1.24, (z0 + z1) / 2), (0.23, 2.48, z1 - z0), dark, skip=((0, -1),))
    cc.box(wood, (15.985, 2.205, 6.20), (1.62, 0.115, 0.22), (0.35, 0, 0.6, 0), uv=(0.3, 0.6, 0), turn=cc.basis((0, -0.012, 1)), taper=(0.8, 0.2, 0.1, 0.12))
    cc.box(stone, (16.06, 2.42, 6.3), (0.08, 0.34, 1.7), dark)
    # Over the torn corner the masonry has gone two bricks deep.
    F = np.fromfunction(lambda i, j: cc.ellipse(6.55 + i * 0.01, 1.92 + j * 0.01, (6.95, 2.21, 0.33, 0.25)), (76, 56))
    sheet(stone, cc.Face((15.876, 0, 0), (0, 0, 1), (0, 1, 0)), F, (6.55, 1.92), lambda p: 0.006 * cc.fbm(p[:, 0], p[:, 1], 9, 2, 936), dict(cc.FAR, rows=0, tol=0.02, small=0.001), 0.01, (0.4, 1.0, 0.42, cc.CONCRETE), 0.01)
    along = np.array([(1, 0, 0), (0, 1, 0), (0, 0, 1)], float)
    for row in range(4 if near else 30, 30):
        y = row * 0.075 + 0.033
        for side, z in ((1, 5.612), (-1, 6.988)):
            if rng.random() < 0.20:
                continue
            out = rng.uniform(-0.035, 0.055) if row % 2 else rng.uniform(-0.045, 0.015)
            turn = along @ cc.rot(1, rng.normal(0, 0.10)) @ cc.rot(2, rng.normal(0, 0.03))
            brick(stone, (rng.uniform(15.955, 15.99), y, z + side * out), turn, rng, 0.8, 1)
    for y, z in ((2.10, 7.14), (2.18, 7.02), (2.26, 7.12), (2.33, 6.90), (2.33, 7.06), (2.25, 6.80), (2.40, 6.96)) if near else ():
        brick(stone, (15.893, y, z), np.array([(0, 0, 1), (0, 1, 0), (-1, 0, 0)], float) @ cc.rot(1, rng.normal(0, 0.12)) @ cc.rot(2, rng.normal(0, 0.05)), rng, 0.4, 1)


def walls(stone, wood, metal, near):
    # What stands of the partition that the slab came down on: it faces you, plaster off its laths.
    stump = cc.Face((17.20, 0.0, NORTH - 0.05), (0, 0, 1), (0, 1, 0))
    top = lambda u, v: under_slab(17.2, NORTH - 0.05 + u) - 0.05 - v
    whole = lambda u, v: np.minimum(top(u, v), 1.10 + 0.15 * np.sin(v * 3.1 + 0.5) - 0.06 * v - u)
    wall(stump, 1.40, 2.45, whole, [(0.90, 1.32, 0.15, 0.30), (0.86, 0.42, 0.26, 0.14)], 940, 9, stone, wood, near, 0.0085)
    cc.box(wood, (17.262, 0.95, NORTH + 0.80), (1.95, 0.095, 0.045), (0.3, 0, 0.7, 0), uv=(0.2, 0.4, 0), turn=cc.basis((0.01, 1, 0.02), (1, 0, 0)), taper=(0.5, 0.3, -0.4, 0.10))
    cc.box(wood, (17.262, 1.10, NORTH + 0.36), (2.2, 0.095, 0.045), (0.7, 0, 0.6, 0), uv=(1.6, 0.9, 0), turn=cc.basis((0.0, 1, -0.01), (1, 0, 0)))
    opening(stone, wood, near)
    if not near:                        # from six metres off nothing of the rest shows through the doorway
        return
    # The corridor's own two walls, as far as they stand.
    north = cc.Face((X0, 0.0, NORTH), (1, 0, 0), (0, 1, 0))
    wall(north, 1.35, 3.0, lambda u, v: 1.30 - u, [(0.72, 1.55, 0.34, 0.50)], 950, 7, stone, wood, near)
    south = cc.Face((X0 + 2.4, 0.0, SOUTH), (-1, 0, 0), (0, 1, 0))
    wall(south, 2.40, 3.0, lambda u, v: u - 0.55 - 0.35 * np.sin(v * 2.1 + 0.4) - 0.25 * (v - 1.2), [(1.55, 1.62, 0.36, 0.44), (1.10, 2.35, 0.30, 0.24)], 960, 8, stone, wood, near)
    # Brick where the south wall broke off, course by course.
    rng = np.random.default_rng(965)
    for row in range(6, 36):
        y = row * 0.075 + 0.033
        end = X0 + 2.4 - (0.55 + 0.35 * math.sin(y * 2.1 + 0.4) + 0.25 * (y - 1.2))
        for k in range(1 + row % 2):
            x = end + 0.02 + (k + (row % 2) * 0.5) * 0.225 - 0.2
            if y > heap(x, SOUTH - 0.05) - 0.05 and rng.random() < 0.85 - 0.4 * k:
                brick(stone, (x, y, SOUTH + 0.045), np.eye(3), rng, 0.7)
    # The ceiling: a yard of it, then nothing.
    ceil = cc.Face((X0, 3.0, NORTH - 0.02), (1, 0, 0), (0, 0, 1))
    wall(ceil, 1.35, 3.24, lambda u, v: 0.85 + 0.30 * np.sin(v * 2.3 + 1.0) - u, [(0.45, 1.9, 0.25, 0.4)], 970, 5, stone, wood, near)


def timbers(wood, near):
    rng = np.random.default_rng(980)
    # One pokes out of the hollow, one leans from the torn ceiling onto the slab, one has only half let go.
    for a, b, size, tp in (((16.42, 0.16, 5.80), (18.15, 1.02, 6.02), (0.145, 0.052), (0.96, 0, 0, 0)), ((17.12, 1.42, 6.62), (17.92, 3.12, 7.42), (0.150, 0.050), (0.98, 0, 0, 0)),
                           ((18.15, 3.05, 5.05), (17.95, 2.02, 6.62), (0.145, 0.055), (0.45, 0.3, -0.4, 0.12)), ((16.62, 3.05, 4.9), (16.70, 2.93, 7.8), (0.140, 0.05), (0.9, 0, 0, 0))):
        a, b = np.array(a), np.array(b)
        d = cc.unit(b - a)
        cc.box(wood, (a + b) / 2, (float(np.linalg.norm(b - a)), size[0], size[1]), (float(rng.random()), 0.0, 0.9, 0), uv=(rng.uniform(0, 4), rng.uniform(0, 1), 0), turn=cc.basis(d) @ cc.rot(0, rng.normal(0, 0.12)), taper=tp)
    # Boards still nailed to them.
    for at, d, n in (((17.55, 2.30, 6.72), (0.25, 0.35, -0.9), 0.95), ((17.30, 1.92, 7.05), (0.1, -0.30, 0.95), 0.70), ((16.62, 0.42, 6.35), (0.35, 0.30, 0.88), 0.85), ((16.35, 0.14, 7.30), (0.8, 0.12, -0.5), 0.75)):
        cc.box(wood, at, (n, 0.021, 0.125), (float(rng.random()), 0, 0.95, 0), uv=(rng.uniform(0, 4), rng.uniform(0, 1), 0), turn=cc.basis(cc.unit(d)) @ cc.rot(0, rng.normal(0, 0.3)), taper=(0.7, 0.2, rng.uniform(-0.4, 0.4), 0.05))
    # Laths that hang from the edge of the ceiling.
    for k in range(14 if near else 5):
        z = rng.uniform(5.2, 7.6)
        at = np.array((X0 + 0.80 + 0.30 * math.sin((z - NORTH) * 2.3 + 1.0), 3.0, z))
        d = cc.unit((rng.uniform(0.1, 0.8), -rng.uniform(0.3, 1.2), rng.normal(0, 0.4)))
        n = rng.uniform(0.25, 0.75)
        cc.box(wood, at + d * n / 2, (n, 0.0065, 0.030), (float(rng.random()), 0, 0.9, 0), uv=(rng.uniform(0, 5), 0.3, 0), turn=cc.basis(d), taper=(0.4, 0.2, rng.uniform(-0.4, 0.4), 0.02))


def litter(stone, wood, near):
    """What lies on the slope and on the slab, biggest first."""
    rng = np.random.default_rng(990)
    count = 158 if near else 40
    for i in range(count):
        big = i < count * 0.10
        for _ in range(20):
            x, z = X0 + 0.12 + 2.75 * rng.random() ** 0.8, rng.uniform(NORTH + 0.1, SOUTH - 0.1)
            on = rng.random() < 0.20
            if on:
                a, w = rng.uniform(-0.75, 1.0), rng.uniform(-0.72, 0.2)
                p = SLAB_C + SLAB_D * a + SLAB_W * w + SLAB_N * SLAB_SIZE[2] * 0.5
                y = p[1]
                x, z = p[0], p[2]
                break
            y = float(heap(np.array([x]), np.array([z]))[0])
            if not (y > float(under_slab(x, z)) - 0.05 and 16.9 < x < 18.6):      # not inside the slab
                break
        f = rng.random()
        turn = cc.rot(1, rng.uniform(0, 6.3)) @ cc.rot(0, rng.normal(0, 0.45)) @ cc.rot(2, rng.normal(0, 0.45))
        own = float(rng.random())
        if big:
            s = rng.uniform(0.13, 0.24)
            pts = cc.unit(rng.normal(0, 1, (22 if near else 9, 3))) * (s, s * 0.7, s * 0.85) * rng.uniform(0.82, 1.0, (22 if near else 9, 1))
            cc.hull(stone, pts, (own, 0.9, 0.9, cc.CONCRETE), (0, 0), turn=turn, centre=(x, y + s * 0.25, z))
        elif f < 0.46:
            brick(stone, (x, y + 0.03, z), turn, rng) if near else cc.hull(stone, np.array([(sx * 0.10, sy * 0.032, sz * 0.05) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]), (own, 0.12, 0.9, cc.BRICK), (0, 0), turn=turn, centre=(x, y + 0.03, z))
        elif f < 0.70:
            s = rng.uniform(0.035, 0.11)
            cc.hull(stone, cc.unit(rng.normal(0, 1, (11 if near else 7, 3))) * (s, s * 0.62, s * 0.85), (own, 0.9, 0.95, cc.CONCRETE), (0, 0), turn=turn, centre=(x, y + s * 0.3, z))
        elif f < 0.90 and near:
            cc.slab_piece(stone, (x, y + 0.03, z), turn, (rng.uniform(0.12, 0.34), rng.uniform(0.10, 0.24)), own, rng, cc.SKIN if rng.random() < 0.6 else cc.PLASTER)
        else:
            d = cc.unit((rng.normal(0, 1), rng.uniform(-0.1, 0.5), rng.normal(0, 1)))
            cc.box(wood, (x, y + 0.07, z), (rng.uniform(0.25, 0.8), 0.0065, 0.032), (own, 0, 0.95, 0), uv=(rng.uniform(0, 5), rng.uniform(0, 2), 0), turn=cc.basis(d) @ cc.rot(0, rng.normal(0, 0.5)), taper=(0.5, 0, rng.uniform(-0.4, 0.4), 0.02))
    # The floor's own tiles, where they are not buried yet.
    for i, x in enumerate((16.28, 16.80)):
        for k in range(6):
            z = NORTH + 0.28 + k * 0.52
            if heap(x, z) > 0.13 or rng.random() < 0.15:
                continue
            cc.box(stone, (x + rng.normal(0, 0.01), 0.018 + 0.012 * rng.random(), z), (0.50, 0.022, 0.50), (float(rng.random()), 0.0, 0.95, cc.PLASTER), turn=cc.rot(1, rng.normal(0, 0.03)) @ cc.rot(0, rng.normal(0, 0.03)) @ cc.rot(2, rng.normal(0, 0.03)), skip=((1, -1),))


def clod(pile, at, size, own, near):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2 if near else 1, radius=1.0)
    v = np.array([q.co for q in bm.verts])
    t = np.array([[q.index for q in f.verts] for f in bm.faces])
    bm.free()
    n = lambda f, s: cc.perlin(v[:, 0] * f + own * 31, v[:, 1] * f + v[:, 2] * f * 0.8 + own * 17, s)
    v = v * (1 + 0.45 * n(1.6, 41) + 0.34 * n(4.0, 42) + (0.10 * n(9.0, 43) if near else 0))[:, None] * np.asarray(size)
    shade = np.clip(1.5 + 1.1 * n(3.0, 44), 0.7, 2.8)[:, None]
    cc.split(pile, v + np.asarray(at), t, np.hstack([np.array(EARTH[:3]) * shade, np.zeros((len(v), 1))]), 70, WET)


def roots(pile, at, n, long, rng, near):
    """They came down with the earth and went on growing: a few as thick as a finger, the rest threads."""
    for i in range(n if near else (n + 1) // 2):
        big = i < 2
        length = long * (rng.uniform(0.75, 1.1) if big else rng.uniform(0.3, 0.95))
        k = max(5, int(length / 0.075)) if near else 4
        p, d, turn = [np.array(at) + rng.normal(0, 0.12, 3) * (1, 0.3, 1)], np.array((rng.normal(0, 0.35), -0.8, rng.normal(0, 0.35))), np.zeros(3)
        for _ in range(k):
            turn = turn * 0.6 + rng.normal(0, 0.32, 3) * (1, 0.4, 1)
            d = cc.unit(d * 0.7 + turn * 0.6 + np.array((0, -0.40, 0)))
            p.append(p[-1] + d * length / k)
        shade = rng.uniform(0.6, 1.5)
        thick = rng.uniform(0.0055, 0.0105) if big else rng.uniform(0.0012, 0.0036)
        cc.tube(pile, p, thick * np.linspace(1, 0.25, k + 1) * (1 if near else 1.5), 5 if big and near else 3, (*(np.array(cc.ROOT[:3]) * shade), 0), (0.7, 0), wob=0.25)
        for q in p[1:-1] if big and near else []:
            if rng.random() < 0.5:
                e = cc.unit(rng.normal(0, 1, 3) - (0, 0.6, 0)) * rng.uniform(0.05, 0.16)
                cc.tube(pile, [q, q + e * 0.6, q + e - (0, 0.03, 0)], thick * np.array([0.4, 0.25, 0.1]), 3, (*(np.array(cc.ROOT[:3]) * shade), 0), (0.7, 0))


def earth(metal, near):
    """The garden came in from above: clods, and roots a yard long that went on growing."""
    for k, (at, size) in enumerate((((18.35, 2.86, 6.75), (0.75, 0.42, 0.62)), ((17.85, 2.98, 7.45), (0.55, 0.34, 0.45)), ((18.75, 2.62, 5.70), (0.45, 0.50, 0.55)), ((18.55, 1.95, 7.35), (0.55, 0.50, 0.50)))):
        clod(metal, at, size, k * 0.23 + 0.1, near and k < 3)
    rng = np.random.default_rng(1000)
    for at, n, long in (((17.72, 2.74, 6.52), 15, 1.15), ((18.02, 2.62, 5.98), 10, 0.90), ((17.50, 2.86, 7.20), 11, 1.00), ((16.82, 2.98, 5.55), 8, 0.75)):
        roots(metal, at, n, long, rng, near)
    # Behind it all, nothing: no line of sight gets out between the pieces.
    y0, y1, z0, z1 = -0.06, 3.32, NORTH - 0.16, SOUTH + 0.16
    for q in (((X1, y0, z0), (X1, y0, z1), (X1, y1, z1), (X1, y1, z0)), ((X0, y0, z0), (X1, y0, z0), (X1, y1, z0), (X0, y1, z0)), ((X0, y0, z1), (X0, y1, z1), (X1, y1, z1), (X1, y0, z1)), ((X0, y1, z0), (X1, y1, z0), (X1, y1, z1), (X0, y1, z1))):
        q = np.array(q)
        n = np.cross(q[1] - q[0], q[2] - q[0])
        t = [(0, 1, 2), (0, 2, 3)]
        if n @ (np.array((17.5, 1.6, 6.3)) - q[0]) < 0:
            t, n = [(0, 2, 1), (0, 3, 2)], -n
        metal.add(q, cc.unit(n), t, (0.0015, 0.0014, 0.0012, 0.0), (0.98, 0.0))


def dim(pile):
    """Where little light finds its way: under the slab, and towards the back."""
    for i, v in enumerate(pile.v):
        c = np.array(pile.c[i])
        below = cc.smooth(-0.02, 0.35, under_slab(v[:, 0], v[:, 2]) - v[:, 1]) * cc.smooth(16.9, 17.5, v[:, 0]) * cc.smooth(7.1, 6.5, v[:, 2])
        c[:, 2] = c[:, 2] * (1 - 0.55 * below) * (1 - 0.35 * cc.smooth(17.2, 19.0, v[:, 0]))
        pile.c[i] = c


def main():
    obs = []
    cc.OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets", "models", "own", "corridor")
    for word, near in (("near", True), ("far", False)):
        metal, stone, wood = cc.Pile(), cc.Pile(), cc.Pile()
        steps = (("ground", lambda: ground(stone, near)), ("slabs", lambda: slabs(stone, metal, near)), ("walls", lambda: walls(stone, wood, metal, near)),
                 ("timbers", lambda: timbers(wood, near)), ("litter", lambda: litter(stone, wood, near)), ("earth", lambda: earth(metal, near)))
        before = 0
        for name, step in steps:
            step()
            now = sum(p.tris() for p in (metal, stone, wood))
            print("   %-8s %6d" % (name, now - before))
            before = now
        dim(stone)
        dim(wood)
        obs.append(cc.make("wing_" + word, [("metal", metal), ("plaster", stone), ("timber", wood)]))
    # The bulk: a finger's breadth inside what is seen, or it would shade that.
    bulk, wood = cc.Pile(), cc.Pile()
    ground(bulk, False)
    bulk.v[0] = bulk.v[0] - (0, 0.05, 0)
    broken_plate(bulk, SLAB_C, np.stack([SLAB_D, SLAB_N, SLAB_W], 1), (SLAB_SIZE[0] - 0.06, SLAB_SIZE[1] - 0.06, SLAB_SIZE[2] - 0.03), 0.4, np.random.default_rng(930), 20, 0.0)
    cc.box(bulk, (17.235, 0.85, 5.18), (0.02, 1.7, 0.95), (0, 0, 1, 0))
    opening(bulk, bulk, False)
    timbers(bulk, False)
    obs.append(cc.make("wing_shade", [("plaster", bulk)]))
    cc.export(os.path.join(cc.OUT, "wing.glb"), obs)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    main()
