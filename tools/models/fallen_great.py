"""The great pieces among what fell (fallen.py): heaps up to the shin, whole plates of plaster leaning on the wall or
broken in half where they hit, a strip of ceiling still hanging by its battens, boards, a corner of door casing, a length
of lining paper, long glass and the frames it stood in. Few, placed by hand (GREAT), each under or beside the bare place
it came from. fallen.py lays the smaller ones over them afterwards.

`solid_*` are the shapes a body meets: a heap can be climbed, `solid_stop_*` is walked round.
"""
import math

import numpy as np

import fallen as f

UP = np.array((0.0, 1.0, 0.0))
WHITE, SAND = (0.225, 0.208, 0.168), (0.2, 0.177, 0.142)
RED = (0.115, 0.046, 0.028)
LATH = 0.038                     # from one lath to the next

# The walls a piece can lean on: the way out of the wall, and where its face stands.
WALLS = {"corridor": dict(n=(0, 1, 4.70), s=(0, -1, 7.90), e=(-1, 0, 15.9), w=(1, 0, 0.1)), "lobby": dict(n=(0, 1, 8.1), s=(0, -1, 13.9), e=(-1, 0, 8.9), w=(1, 0, 0.1)),
         "exam": dict(n=(0, 1, -0.8), s=(0, -1, 4.5), e=(-1, 0, 5.9), w=(1, 0, 0.1)), "kitchen": dict(n=(0, 1, 8.1), s=(0, -1, 13.9), e=(-1, 0, 13.35), w=(1, 0, 9.1))}

GREAT = {
    "corridor": [
        ("mound", 6.72, 7.9, 0.86, 0.66, 0.33), ("mound", 5.25, 7.9, 0.52, 0.44, 0.17), ("mound", 2.62, 7.9, 0.68, 0.5, 0.24), ("mound", 9.2, 7.9, 0.62, 0.46, 0.25), ("mound", 12.9, 7.9, 0.66, 0.56, 0.28),
        ("mound", 2.35, 4.7, 0.72, 0.52, 0.27), ("mound", 5.15, 4.7, 0.56, 0.7, 0.22), ("mound", 11.05, 4.7, 0.72, 0.56, 0.29), ("mound", 15.6, 5.15, 0.52, 0.6, 0.30),
        ("scar", 6.30, 6.97, 9.05, 7.46, 2.963), ("hang", (6.27, 2.955, 7.24), (7.55, 0.12, 7.30), 0.66, "ceiling"),
        ("halves", "s", 6.62, 0.84, 0.44, 0.50, "ceiling"), ("lean", "s", 7.92, 0.56, 0.62, 0.26, "sage", 0.10), ("halves", "n", 5.22, 0.74, 0.40, 0.46, "ceiling"), ("lean", "s", 5.30, 0.56, 0.70, 0.24, "sage", -0.08), ("lean", "s", 2.45, 0.66, 0.62, 0.30, "ceiling", 0.12),
        ("halves", "s", 9.02, 0.62, 0.36, 0.40, "ceiling"), ("back", "s", 12.75, 0.72, 0.62, 0.34, "ceiling", -0.1), ("lean", "s", 13.3, 0.42, 0.5, 0.18, "sage", 0.2),
        ("lean", "n", 2.2, 0.58, 0.68, 0.28, "sage", -0.1), ("lean", "n", 2.78, 0.44, 0.46, 0.2, "ceiling", 0.25), ("halves", "n", 11.1, 0.78, 0.40, 0.46, "sage"), ("lean", "n", 10.55, 0.46, 0.62, 0.2, "ceiling", 0.1),
        ("lean", "e", 5.35, 0.64, 0.7, 0.3, "sage", 0.08),
        ("flat", 6.28, 7.22, 0.66, "ceiling"), ("flat", 7.12, 7.26, 0.58, "sage"), ("iron", 6.72, 7.14, 0.56, 0.40, 0.5), ("flat", 6.95, 7.42, 0.5, "ceiling"), ("flat", 5.36, 7.42, 0.46, "sage"), ("flat", 2.15, 5.28, 0.52, "ceiling"), ("flat", 11.35, 5.3, 0.5, "ceiling"),
        ("flat", 12.72, 7.22, 0.56, "ceiling"), ("flat", 2.95, 7.4, 0.44, "ceiling"), ("flat", 15.1, 5.0, 0.5, "ceiling"), ("flat", 4.86, 5.62, 0.5, "ceiling"),
        ("board", 5.72, 7.78, 7.28, 7.02, 0.115, "wood"), ("board", 7.62, 7.72, 8.62, 6.98, 0.095, "wood"), ("board", 10.45, 5.62, 11.9, 5.0, 0.12, "wood"), ("board", 14.75, 4.98, 15.7, 5.85, 0.10, "wood"),
        ("casing", (4.95, 5.78), (6.02, 5.62), (5.88, 5.02)), ("casing", (13.55, 7.62), (12.55, 7.18), (12.7, 7.05)),
    ],
    "lobby": [
        ("mound", 8.9, 11.15, 0.62, 0.80, 0.33), ("mound", 8.9, 12.55, 0.5, 0.52, 0.24), ("mound", 0.1, 12.6, 0.55, 0.66, 0.26), ("mound", 2.35, 8.1, 0.62, 0.42, 0.20), ("mound", 6.05, 12.32, 0.56, 0.5, 0.26),
        ("lean", "e", 11.3, 0.78, 0.82, 0.36, "sage", 0.07), ("halves", "e", 12.45, 0.72, 0.42, 0.5, "sage"), ("lean", "e", 10.68, 0.5, 0.6, 0.24, "sage", -0.15), ("back", "w", 12.65, 0.7, 0.66, 0.32, "pale", 0.1), ("lean", "n", 2.15, 0.62, 0.7, 0.28, "sage", 0.1),
        ("flat", 6.95, 11.02, 0.82, "ceiling"), ("flat", 7.55, 11.45, 0.72, "ceiling"), ("flat", 6.45, 11.5, 0.62, "ceiling"), ("flat", 7.2, 10.75, 0.55, "ceiling"), ("flat", 6.55, 13.0, 0.62, "ceiling"), ("flat", 5.62, 12.05, 0.5, "ceiling"),
        ("flat", 4.35, 9.8, 0.6, "ceiling"), ("flat", 1.75, 10.95, 0.62, "ceiling"), ("flat", 2.75, 8.75, 0.46, "ceiling"), ("flat", 1.35, 12.25, 0.55, "pale"), ("flat", 3.35, 12.85, 0.42, "ceiling"),
        ("board", 5.75, 10.5, 7.35, 11.55, 0.13, "wood"), ("board", 4.45, 11.85, 5.95, 11.35, 0.11, "wood"), ("board", 6.1, 12.75, 7.75, 12.95, 0.12, "wood"), ("board", 4.95, 9.55, 5.35, 10.75, 0.10, "wood"),
        ("paper", (2.92, 2.42, 8.13), 0.46, "sage"), ("casing", (7.9, 13.35), (6.95, 13.45), (6.85, 13.15)),
        ("sash", "s", 5.78, 0.66, 1.12, 0.36), ("bars", (4.62, 10.15), (5.62, 9.72), 0.62),
        ("prop", "s", 6.36, 0.26, 0.74, 0.22, 0.16), ("prop", "s", 5.24, 0.17, 0.46, 0.14, -0.2), ("prop", "s", 3.62, 0.22, 0.58, 0.2, -0.12), ("dagger", 5.45, 13.28, 0.60, 0.9), ("dagger", 5.95, 13.42, 0.44, 2.2), ("dagger", 5.22, 13.52, 0.28, 0.2), ("dagger", 3.55, 13.42, 0.52, 2.6), ("dagger", 3.30, 13.18, 0.26, 1.1), ("dagger", 3.72, 13.66, 0.3, 0.4), ("dagger", 6.3, 13.55, 0.38, 1.5),
        ("dagger", 4.85, 10.42, 0.62, 0.5), ("dagger", 5.35, 10.3, 0.36, 1.9), ("dagger", 4.42, 9.95, 0.42, 2.8), ("dagger", 3.35, 11.45, 0.34, 1.2), ("dagger", 4.72, 11.7, 0.56, 0.1), ("dagger", 5.25, 11.75, 0.42, 1.4), ("dagger", 4.15, 11.55, 0.36, 2.9), ("dagger", 5.0, 9.6, 0.3, 2.3), ("dagger", 5.85, 11.15, 0.3, 0.8),
    ],
    "exam": [
        ("mound", 0.42, -0.8, 0.78, 0.62, 0.30), ("mound", 0.1, 0.35, 0.42, 0.5, 0.2), ("lean", "n", 0.72, 0.7, 0.74, 0.3, "ceiling", 0.08), ("halves", "w", 0.25, 0.62, 0.36, 0.42, "sage"), ("lean", "e", 1.25, 0.5, 0.58, 0.22, "sage", 0.12),
        ("flat", 0.95, -0.2, 0.62, "ceiling"), ("flat", 1.75, -0.25, 0.5, "ceiling"), ("flat", 0.6, 0.3, 0.46, "ceiling"), ("board", 0.35, 0.55, 1.75, -0.45, 0.10, "wood"),
    ],
    "kitchen": [
        ("mound", 11.2, 13.9, 0.84, 0.74, 0.32), ("mound", 9.1, 13.55, 0.42, 0.4, 0.18),
        ("halves", "s", 11.32, 0.86, 0.46, 0.52, "ceiling"), ("lean", "s", 10.62, 0.54, 0.66, 0.26, "sage", -0.12), ("back", "s", 11.98, 0.5, 0.56, 0.24, "ceiling", 0.15),
        ("flat", 11.55, 12.92, 0.66, "ceiling"), ("flat", 10.92, 13.12, 0.5, "ceiling"), ("flat", 12.15, 13.25, 0.52, "ceiling"), ("flat", 11.75, 12.55, 0.36, "ceiling"), ("flat", 12.62, 13.1, 0.34, "ceiling"),
        ("board", 10.45, 13.62, 12.05, 12.82, 0.11, "wood"), ("hang", (11.12, 2.965, 12.46), (11.06, 2.12, 12.80), 0.62, "ceiling"),
    ],
}


# ---------------------------------------------------------------- lines and faces

def ragged(rng, a, b, fine, rough):
    """From a to b as a break runs: crooked in the large and again in the small. Without b."""
    line = [np.asarray(a, float), np.asarray(b, float)]
    while np.linalg.norm(line[1] - line[0]) > fine:
        out = []
        for p, q in zip(line, line[1:]):
            d = q - p
            out += [p, p + d * rng.uniform(0.35, 0.65) + np.array((d[1], -d[0])) * rng.normal(0, rough)]
        line = out + [line[-1]]
        rough *= 0.62
    return line[:-1]


def broken(rng, w, h, fine=0.05, rough=0.11, snapped=None, whole=()):
    """A piece w wide and h high, (0, 0) the middle of its foot: corners gone, edges crooked. snapped: its lower (-1) or upper (1)
    half ends in that line, a list of points from left to right."""
    l, r = -w / 2, w / 2
    corner = lambda: rng.choice((0.06, 0.2, 0.42)) * rng.uniform(0.7, 1.2) * min(w, h)
    p = []
    if snapped and snapped[0] > 0:
        p += [q for q in snapped[1]]
    else:
        c, d = corner(), corner()
        p += ragged(rng, (l, c), (l + d * 0.8, 0), fine, rough) + ragged(rng, (l + d * 0.8, 0), (r - c * 0.7, 0), fine, rough) + ragged(rng, (r - c * 0.7, 0), (r, d), fine, rough)
    if snapped and snapped[0] < 0:
        end = snapped[1]
        p += ragged(rng, p.pop(), end[-1], fine, rough) + [q for q in end[::-1]]
    else:
        c, d = corner(), corner()
        p += ragged(rng, p.pop(), (r, h - c), fine, rough) + ragged(rng, (r, h - c), (r - d, h), fine, rough) + ragged(rng, (r - d, h), (l + c, h), fine, rough) + ragged(rng, (l + c, h), (l, h - d), fine, rough)
    return np.array(p)


def smooth(rng, n, size, power=1.0):
    """A closed line of n values between 0 and 1 that wanders."""
    k = np.arange(n) * 2 * np.pi / n
    v = sum(np.sin(k * j + rng.uniform(0, 6.3)) / j ** 0.7 for j in range(2, 9))
    return np.clip((v - v.min()) / max(np.ptp(v), 1e-6), 0, 1) ** power * size


def wrap(n):
    ring = np.arange(n)
    turn = np.roll(ring, -1)
    return ring, turn, np.concatenate([np.stack([ring, turn, turn + n], 1), np.stack([ring, turn + n, ring + n], 1)])


def slab(big, shade, rng, o, e1, e2, pts, thick, paint, wet, up=True, laths=0.0, sag=0.0, dark=1.0):
    """A whole plate standing or lying in the plane (e1, e2) with its back at `o`, painted on the side e1 x e2 (or that side is its
    bare back, with the ridges and the laths, if not `up`). Paint chipped back from the edge, the white coat proud of the sand."""
    o, e1, e2 = np.asarray(o, float), np.asarray(e1, float), np.asarray(e2, float)
    N = np.cross(e1, e2)
    n = len(pts)
    mid = pts.mean(0)
    out = pts - mid
    far = np.abs(pts - mid).max()
    out /= np.maximum(np.linalg.norm(out, axis=1), 1e-6)[:, None]
    off = rng.uniform(0, 7, 2)
    low = pts[:, 1].min()

    def put(q, high):
        bend = sag * (1 - ((q - mid) ** 2).sum(1) / far ** 2)
        return o + q[:, :1] * e1 + q[:, 1:] * e2 + (np.asarray(high) + bend)[:, None] * N

    def lit(q):         # little light where it meets the floor
        return np.clip(0.42 + (q[:, 1] - low) / 0.16, 0.42, 1.0) * dark if N[1] < 0.85 else np.full(len(q), dark)
    ring, turn, sides = wrap(n)
    tone = np.array(paint) * rng.uniform(0.8, 1.1)
    chip = 0.0008 + smooth(rng, n, 0.045, 4.0) + rng.uniform(0, 0.0012, n) if up else np.full(n, 0.001)
    top, half = pts - out * chip[:, None], mid + (pts - mid) * 0.55
    face = np.concatenate([top, half, [mid]])
    P = put(face, np.full(len(face), thick))
    T = np.concatenate([sides, np.stack([ring + n, turn + n, np.full(n, 2 * n)], 1)])
    # It has not dried flat: the light finds a slow swell in it.
    swell = np.concatenate([out * 0.05, rng.normal(0, 0.045, (n, 2)), [[0, 0]]])
    big.add(P, N + swell[:, :1] * e1 + swell[:, 1:] * e2, face + off, f.PAINT if up else f.COAT, wet, tone if up else np.array(SAND) * 0.95, lit(face), T)
    if shade is not None:
        shade.add(P[:n] - N * thick * 0.65, N, pts, f.CHALK, 0, (0, 0, 0), 1.0, [(0, i, i + 1) for i in range(1, n - 1)])
    if up:
        big.add(np.concatenate([put(top, np.full(n, thick)), put(pts, np.full(n, thick - 0.0014))]), N, np.concatenate([top, pts]) + off, f.CHALK, wet, WHITE, np.tile(lit(pts), 2), sides)
    edge = out[:, :1] * e1 + out[:, 1:] * e2
    around = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(pts, -1, 0) - pts, axis=1))])[:-1]
    skin = thick - 0.0014
    under = pts + out * (rng.normal(-0.003, 0.004, n) + smooth(rng, n, 0.016) - 0.008)[:, None]
    foot = under - out * (0.004 + 0.007 * rng.random(n))[:, None]
    for (a, ha), (b, hb), kind, col, s in (((pts, skin), (pts, skin - 0.0035), f.CHALK, WHITE, (1.0, 0.95)), ((pts, skin - 0.0035), (under, skin - 0.0055), f.COAT, SAND, (0.6, 0.8)), ((under, skin - 0.0055), (foot, 0.0), f.COAT, SAND, (0.85, 0.45))):
        k = kind if up else f.COAT
        big.add(np.concatenate([put(a, np.full(n, ha)), put(b, np.full(n, hb))]), np.tile(edge + 0.12 * N, (2, 1)) + rng.normal(0, 0.16, (2 * n, 3)), np.concatenate([np.stack([around, np.full(n, ha)], 1), np.stack([around, np.full(n, hb)], 1)]) + off, k, wet, col if up else SAND,
                np.concatenate([lit(a) * s[0], lit(b) * s[1]]), sides)
    big.add(put(np.concatenate([foot, [mid]]), np.zeros(n + 1)), -N, np.concatenate([foot, [mid]]) + off, f.COAT, wet, np.array(SAND) * 0.8, 0.45, np.stack([ring, turn, np.full(n, n)], 1))
    if laths > 0:           # the laths it was keyed to came down with it; they reach past the break
        base = thick + 0.0005 if not up else -0.0065
        t = low + rng.uniform(0.01, 0.03)
        while t < pts[:, 1].max() - 0.02:
            a, b = pts, np.roll(pts, -1, 0)
            cut = (a[:, 1] > t) != (b[:, 1] > t)
            s = a[cut, 0] + (t - a[cut, 1]) / (b[cut, 1] - a[cut, 1]) * (b[cut, 0] - a[cut, 0])
            if len(s) >= 2 and rng.random() < laths:
                s0, s1 = s.min() + rng.uniform(-0.12, 0.05), s.max() + rng.uniform(-0.05, 0.14)
                if not up and rng.random() < 0.4:
                    s0, s1 = (s0, rng.uniform(s0 + 0.1, s1)) if rng.random() < 0.5 else (rng.uniform(s0, s1 - 0.1), s1)
                strip(big, rng, o + s0 * e1 + t * e2 + base * N, o + s1 * e1 + (t + rng.normal(0, 0.006)) * e2 + base * N, e2, N, 0.026, 0.0062, wet, 1.0)
            t += LATH


def strip(pile, rng, a, b, side, high, wide, thick, wet, light):
    """One lath from a to b: grey, its ends snapped to splinters."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    long = np.linalg.norm(b - a)
    if long < 0.03:
        return
    way = (b - a) / long
    P, uv = [], []
    ends = [rng.uniform(-0.018, 0.01, 3), rng.uniform(-0.01, 0.018, 3)]
    for end, p in enumerate((a, b)):
        for h in (1.0, 0.0):
            for i, s in enumerate((-0.5, 0.0, 0.5)):
                P.append(p + way * ends[end][i] + side * wide * s + high * thick * h)
                uv.append((0 if end == 0 else long, s * wide + h * 0.01))
    P, uv = np.array(P), np.array(uv) + rng.uniform(0, 9)
    tone = np.array((0.092, 0.077, 0.058)) * rng.uniform(0.6, 1.3)
    for quad, n in (((0, 1, 7, 6), high), ((1, 2, 8, 7), high), ((3, 4, 10, 9), -high), ((4, 5, 11, 10), -high), ((0, 3, 9, 6), -side), ((2, 5, 11, 8), side), ((0, 1, 4, 3), -way), ((1, 2, 5, 4), -way), ((6, 7, 10, 9), way), ((7, 8, 11, 10), way)):
        q = list(quad)
        pile.add(P[q], n, uv[q], f.WOOD, wet, tone if abs(np.dot(n, way)) < 0.5 else (0.2, 0.158, 0.108), light, [(0, 1, 2), (0, 2, 3)])


# ---------------------------------------------------------------- one of each

def mound(ctx, x, z, rx, rz, high):
    """Rubble with a height: sand, lime and broken brick, steep against the wall and run out on the floor."""
    rng, land, big, shade, room = ctx["rng"], ctx["land"], ctx["big"], ctx["shade"], ctx["room"]
    x0, z0, x1, z1, _ = room["floor"]
    turn = rng.uniform(0, 6.3, 6)

    def height(px, pz):
        u, v = (px - x) / rx, (pz - z) / rz
        a = np.arctan2(v, u)
        r = np.hypot(u, v) * (1 + 0.10 * np.sin(2 * a + turn[0]) + 0.09 * np.sin(5 * a + turn[1]))
        h = high * np.clip(1 - r, 0, 1) ** 0.82 * (1 + 0.16 * np.sin(px * 13 + turn[2]) * np.sin(pz * 15 + turn[3]) + 0.10 * np.sin(px * 31 + turn[4]) * np.sin(pz * 27 + turn[5]))
        return h
    i, j = np.meshgrid(np.arange(land.n), np.arange(land.m), indexing="ij")
    top = height(land.x0 + (i + 0.5) * f.CELL, land.z0 + (j + 0.5) * f.CELL)
    land.h = np.where(top > 0.008, np.maximum(land.h, land.floor + top), land.h)
    for step, pile in ((0.04, big), (0.13, shade)):
        nx, nz = int(2 * rx / step) + 1, int(2 * rz / step) + 1
        gx, gz = np.meshgrid(np.linspace(x - rx, x + rx, nx), np.linspace(z - rz, z + rz, nz), indexing="ij")
        if pile is big:
            gx, gz = gx + rng.uniform(-0.33, 0.33, gx.shape) * step, gz + rng.uniform(-0.33, 0.33, gz.shape) * step
        cx, cz = np.clip(gx, x0 + 0.002, x1 - 0.002), np.clip(gz, z0 + 0.002, z1 - 0.002)
        h = height(cx, cz)
        rough = (rng.random(h.shape) - 0.4) * 0.026 * np.clip(h / 0.08, 0, 1) if pile is big else 0
        P = np.stack([cx, land.at(cx, cz, True) + h + rough - 0.012, cz], 2).reshape(-1, 3)
        idx = np.arange(nx * nz).reshape(nx, nz)
        T = np.concatenate([np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:]], -1).reshape(-1, 3), np.stack([idx[:-1, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 3)])
        T = T[(h.ravel()[T].max(1) > 0.012) & (np.ptp(P[T][:, :, 0], 1) + np.ptp(P[T][:, :, 2], 1) > 0.01)]
        area = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])[:, [0, 1, 2]], axis=1)
        T = T[area > 1e-6]
        if pile is shade:
            pile.add(P - (0, 0.05, 0), UP, P[:, [0, 2]], f.CHALK, 0, (0, 0, 0), 1.0, T)
            continue
        Q = P[T].reshape(-1, 3)
        n = np.cross(Q[1::3] - Q[0::3], Q[2::3] - Q[0::3])
        n[n[:, 1] < 0] *= -1
        n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
        m = Q.reshape(-1, 3, 3).mean(1)
        luck = rng.random(len(T))
        kind = np.where(luck < 0.55, f.COAT, np.where(luck < 0.93, f.CHALK, f.BRICK))
        col = np.where((luck < 0.55)[:, None], SAND, np.where((luck < 0.93)[:, None], (0.25, 0.235, 0.195), (0.15, 0.072, 0.048))) * rng.uniform(0.55, 1.0, len(T))[:, None]
        deep = np.clip(0.75 + (rough.ravel()[T].reshape(-1)) * 22, 0.4, 1.0)
        big.add(Q, np.repeat(n, 3, 0), Q[:, [0, 2]] + Q[:, 1:2], np.repeat(kind, 3), np.repeat([ctx["wet"](a, b) for a, _, b in m], 3), np.repeat(col, 3, 0), deep, np.arange(len(Q)))
    # What a foot meets: a low hill of eighteen points.
    a = np.arange(10) * 2 * np.pi / 10
    hull = [(np.clip(x + rx * r * math.cos(t), x0, x1), y, np.clip(z + rz * r * math.sin(t), z0, z1)) for r, y in ((0.86, 0.0), (0.42, high * 0.52)) for t in a]
    ctx["solid"].append(("hill", np.array(hull)))
    # Loose stuff on its skirts, by the handful: that is what a heap looks like.
    ctx["causes"].append((x + (0.12 if x <= x0 else -0.12 if x >= x1 else 0), z + (0.12 if z <= z0 else -0.12 if z >= z1 else 0), 9.0 * high * math.sqrt(rx * rz), 0.42 * math.sqrt(rx * rz), "ceiling", 1))


def against(ctx, wall, s, d, turn=0.0):
    """Where a piece stands that leans on `wall` at s along it, its foot d out: foot, the way along the wall, the way back to the wall."""
    ox, oz, at = WALLS[ctx["name"]][wall]
    out = np.array((ox, 0.0, oz), float)
    c, k = math.cos(turn), math.sin(turn)
    out = np.array((out[0] * c - out[2] * k, 0, out[0] * k + out[2] * c))
    foot = np.array((at + ox * d, 0.0, s) if ox else (s, 0.0, at + oz * d), float)
    back = -out
    along = np.cross(back, UP)       # along x e2 looks up and out of the wall
    return foot, along, back


def stand(ctx, foot, along, back, w, h, d):
    """The slope of it: its top on the wall, its foot on whatever lies there already."""
    y = float(np.median(ctx["land"].at(foot[0] + along[0] * np.linspace(-0.4, 0.4, 5) * w, foot[2] + along[2] * np.linspace(-0.4, 0.4, 5) * w))) - 0.012
    d = min(d - 0.035, h * 0.92)
    e2 = back * (d / h) + UP * math.sqrt(1 - (d / h) ** 2)
    return foot + UP * y, e2


def roll(e1, e2, by):
    c, s = math.cos(by), math.sin(by)
    return e1 * c + e2 * s, e2 * c - e1 * s


def lean(ctx, wall, s, w, h, d, paint, by, back=False):
    rng = ctx["rng"]
    foot, along, inward = against(ctx, wall, s, d, rng.normal(0, 0.06))
    o, e2 = stand(ctx, foot, along, inward, w, h, d)
    e1, e2 = roll(along, e2, by)
    pts = broken(rng, w, h)
    wet = ctx["wet"](foot[0], foot[2])
    slab(ctx["big"], ctx["shade"], rng, o, e1, e2, pts, rng.uniform(0.022, 0.03), f.LEAD[paint], wet, not back, 0.85 if back else (0.5 if paint == "ceiling" else 0.0), rng.uniform(-0.008, 0.008))
    ctx["busy"].append((*(foot + inward * d * 0.5)[[0, 2]], max(w * 0.42, d * 0.5)))


def halves(ctx, wall, s, w, h1, h2, paint):
    """It came down on its edge, snapped across, and the upper half fell back on the wall."""
    rng, land = ctx["rng"], ctx["land"]
    d2 = h2 * 0.62
    foot, along, back = against(ctx, wall, s, d2, rng.normal(0, 0.08))
    snap = ragged(rng, (-w * 0.5, 0), (w * 0.47, 0), 0.03, 0.16) + [np.array((w * 0.47, rng.normal(0, 0.02)))]
    snap = [np.array((q[0], q[1])) for q in snap]
    thick, wet = rng.uniform(0.026, 0.032), ctx["wet"](foot[0], foot[2])
    o, e2 = stand(ctx, foot, along, back, w, h2, d2)
    e1, e2 = roll(along, e2, rng.normal(0, 0.05))
    laths = 0.55 if paint == "ceiling" else 0.0
    slab(ctx["big"], ctx["shade"], rng, o + UP * 0.015, e1, e2, broken(rng, w, h2, snapped=(1, snap)), thick, f.LEAD[paint], wet, True, laths, rng.uniform(0, 0.006))
    # The lower half, on the slope of the heap, a hand's breadth away from its other half.
    out = -back
    mid = foot + out * (h1 * 0.5 + 0.045)
    q = np.array([(along * a * w * 0.4 + out * b * h1 * 0.45)[[0, 2]] for a in (-1, 0, 1) for b in (-1, 0, 1)])
    a, b, y = land.rest(mid[0], mid[2], q, 0.7)
    slope = lambda v: (v + UP * (a * v[0] + b * v[2])) / math.sqrt(1 + (a * v[0] + b * v[2]) ** 2)
    e1, e2 = slope(along), slope(back)
    e2 = e2 - e1 * np.dot(e1, e2)
    e2 /= np.linalg.norm(e2)
    e1, e2 = roll(e1, e2, rng.normal(0, 0.05))
    pts = broken(rng, w, h1, snapped=(-1, [p + (0, h1) for p in snap]))
    c = np.array((mid[0], y + 0.002, mid[2]))
    slab(ctx["big"], ctx["shade"], rng, c - e2 * h1 * 0.5, e1, e2, pts, thick, f.LEAD[paint], wet, True, laths)
    flat = np.array([(e1 * p[0] + e2 * (p[1] - h1 * 0.5))[[0, 2]] for p in pts])
    land.cover(mid[0], mid[2], flat, a, b, y, thick + 0.002)
    ctx["busy"].append((*(foot + back * d2 * 0.5)[[0, 2]], max(w * 0.4, d2 * 0.5)))


def flat(ctx, x, z, size, paint):
    """Lies where it slid to, on the heap or on the tiles."""
    rng, land = ctx["rng"], ctx["land"]
    w, h = size, size * rng.uniform(0.62, 0.9)
    pts = broken(rng, w, h) - (0, h / 2)
    t = rng.uniform(0, 6.3)
    pts = pts @ np.array([(math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t))])
    a, b, y = land.rest(x, z, pts, 0.62)
    thick = rng.uniform(0.022, 0.03)
    e1 = np.array((1.0, a, 0.0)) / math.hypot(1, a)
    e2 = np.array((0.0, -b, -1.0))
    e2 = e2 - e1 * np.dot(e1, e2)
    e2 /= np.linalg.norm(e2)
    q = pts * (1, -1)
    up = rng.random() < 0.8
    slab(ctx["big"], ctx["shade"], rng, (x, y + 0.001, z), e1, e2, q, thick, f.LEAD[paint], ctx["wet"](x, z), up, 0.35 if not up else 0.0, rng.uniform(0, 0.006))
    land.cover(x, z, pts, a, b, y, thick)
    skirt(ctx, x, z, pts, thick)


def skirt(ctx, x, z, pts, thick):
    """Dirt washed up against it, and no light under its edge."""
    n, land, rng = len(pts), ctx["land"], ctx["rng"]
    out = pts / np.maximum(np.linalg.norm(pts, axis=1), 1e-6)[:, None]
    q = np.concatenate([pts * 0.94, pts + out * (0.035 + 0.02 * rng.random())])
    py = land.at(q[:, 0] + x, q[:, 1] + z, True)
    if np.median(land.at(q[n:, 0] + x, q[n:, 1] + z) - py[n:]) > 0.04:      # high on a heap there is nothing to wash
        return
    ctx["film"].add(np.stack([q[:, 0] + x, py + np.repeat([0.004, 0.0016], n), q[:, 1] + z], 1), UP, q, f.GRIME, np.repeat([0.0, 1.0], n), (0.016, 0.0135, 0.0105), 1.0, wrap(n)[2])


def board(ctx, xa, za, xb, zb, wide, kind):
    """A plank from the floor above, one end up on the heap."""
    rng, land, big = ctx["rng"], ctx["land"], ctx["big"]
    a, b = np.array((xa, 0.0, za)), np.array((xb, 0.0, zb))
    t = np.linspace(0, 1, 15)
    line = a + (b - a) * t[:, None]
    h = land.at(line[:, 0], line[:, 2])
    # The lowest straight line that nothing sticks through: over two of the points it rests on.
    best = None
    for i in range(15):
        for j in range(i + 3, 15):
            m = (h[j] - h[i]) / (t[j] - t[i])
            y = h[i] + m * (t - t[i])
            if (y >= h - 0.012).all() and (best is None or y.mean() < best[0]):
                best = (y.mean(), y[0], y[-1])
    ya, yb = best[1:] if best else (h.max(), h.max())
    a[1], b[1] = ya + 0.001, yb + 0.001
    timber(ctx, a, b, wide, 0.021, ctx["wet"](*(a + b)[[0, 2]] / 2))
    land.cover(*((a + b) / 2)[[0, 2]], np.array([p[[0, 2]] - ((a + b) / 2)[[0, 2]] for p in corners(a, b, wide)]), *grade(a, b), (ya + yb) / 2, 0.021)


def grade(a, b):
    d = b - a
    l2 = d[0] ** 2 + d[2] ** 2
    return d[1] * d[0] / l2, d[1] * d[2] / l2


def corners(a, b, wide):
    d = (b - a) * (1, 0, 1)
    s = np.cross(UP, d / np.linalg.norm(d)) * wide * 0.5
    return a + s, b + s, b - s, a - s


def timber(ctx, a, b, wide, thick, wet, kind=None, tone=(1.0, 0.95, 0.86), roll_by=0.0):
    """Sawn wood between two points of its underside; ends broken along the grain."""
    rng, big, shade = ctx["rng"], ctx["big"], ctx["shade"]
    kind = f.BOARD if kind is None else kind
    way = b - a
    long = np.linalg.norm(way)
    way = way / long
    side = np.cross(UP, way)
    side /= np.linalg.norm(side)
    high = np.cross(way, side)
    c, s = math.cos(roll_by), math.sin(roll_by)
    side, high = side * c + high * s, high * c - side * s
    cols = 7
    across = np.linspace(-0.5, 0.5, cols) * wide
    tear = lambda: np.cumsum(rng.normal(0, 0.024, cols)) + rng.normal(0, 0.012, cols)
    ends = [np.clip(tear(), -0.02, 0.10), long - np.clip(tear(), -0.02, 0.10)]
    st = np.linspace(0, 1, 6)
    bow = np.sin(st * np.pi) * rng.normal(0, 0.004)
    along = ends[0] + (ends[1] - ends[0]) * st[:, None]
    cup = 0.0025 * (1 - (across / (wide / 2)) ** 2)
    off = rng.uniform(0, 5, 2)
    for h, n in ((thick, high), (0.0, -high)):
        P = a + along[..., None] * way + across[None, :, None] * side + (h + cup * (h > 0) + bow[:, None])[..., None] * high
        uv = np.stack([along / 1.024, np.broadcast_to(across / 0.512, along.shape)], 2) + off
        idx = np.arange(6 * cols).reshape(6, cols)
        T = np.concatenate([np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:]], -1).reshape(-1, 3), np.stack([idx[:-1, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 3)])
        nn = np.broadcast_to(n + (np.linspace(-0.12, 0.12, cols)[:, None] * side if h > 0 else 0), (6, cols, 3)).reshape(-1, 3)
        big.add(P.reshape(-1, 3), nn, uv.reshape(-1, 2), kind, wet, tone, 1.0 if h > 0 else 0.4, T)
        if h > 0:
            shade.add(P[[0, 0, -1, -1], [0, -1, -1, 0]] - high * thick * 0.6, n, np.zeros((4, 2)), f.CHALK, 0, (0, 0, 0), 1.0, [(0, 1, 2), (0, 2, 3)])
    for col, n in ((0, -side), (cols - 1, side)):
        P = np.concatenate([a + along[:, col, None] * way + across[col] * side + (h + bow)[:, None] * high for h in (thick, 0.0)])
        uv = np.stack([np.tile(along[:, col], 2) / 1.024, np.repeat([0.0, thick / 0.512], 6)], 1) + off + 0.31
        k = np.arange(5)
        big.add(P, n, uv, kind, wet, np.array(tone) * 0.8, np.repeat([0.9, 0.5], 6), np.concatenate([np.stack([k, k + 1, k + 7], 1), np.stack([k, k + 7, k + 6], 1)]))
    for e, n in ((0, -way), (5, way)):
        P = np.concatenate([a + along[e][:, None] * way + across[:, None] * side + np.reshape(h, (-1, 1)) * high for h in (thick + cup, np.zeros(cols))])
        k = np.arange(cols - 1)
        big.add(P, n, np.stack([np.repeat([0.0, thick], cols), np.tile(across, 2)], 1) + off, f.WOOD, wet, (0.2, 0.158, 0.108), 0.8, np.concatenate([np.stack([k, k + 1, k + cols + 1], 1), np.stack([k, k + cols + 1, k + cols], 1)]))


SECTION = np.array([(0.0, 0.0), (0.0, 0.011), (0.010, 0.014), (0.018, 0.009), (0.026, 0.017), (0.074, 0.021), (0.084, 0.024), (0.095, 0.024), (0.095, 0.0)])    # across the moulding, and out from its back


def casing(ctx, p, q, r):
    """Two sides of a door's moulding still nailed to each other at the corner."""
    rng, land, big = ctx["rng"], ctx["land"], ctx["big"]
    p, q, r = (np.array(v, float) for v in (p, q, r))
    line = np.array([p, q, r])
    mid = line.mean(0)
    u, v = (p - q) / np.linalg.norm(p - q), (r - q) / np.linalg.norm(r - q)
    v = v - u * np.dot(u, v)
    v /= np.linalg.norm(v)                         # a corner that was cut true
    r = q + v * np.linalg.norm(r - q)
    pts = np.array([q + u * t for t in np.linspace(0, np.linalg.norm(p - q), 8)] + [q + v * t for t in np.linspace(0.05, np.linalg.norm(r - q), 5)]) - mid
    a, b, y = land.rest(mid[0], mid[1], pts, 0.35)
    wet = ctx["wet"](*mid)
    n = np.array((-a, 1.0, -b)) / math.sqrt(1 + a * a + b * b)
    lift = lambda w: np.array((mid[0] + w[0], y + 0.002 + a * w[0] + b * w[1], mid[1] + w[1]))
    for one, other, end, k in ((u, v, p, 0), (v, u, r, 1)):
        long = np.linalg.norm(end - q)
        P, N, uv, off = [], [], [], rng.uniform(0, 5, 2)
        tear = np.clip(np.cumsum(rng.normal(0, 0.02, len(SECTION))), -0.03, 0.06)
        st = np.linspace(0, 1, 6)
        inner = np.array([(SECTION[(i + 1) % 9] - SECTION[i - 1]) for i in range(9)])
        for j, (c, h) in enumerate(SECTION):       # each line of the moulding ends on the mitre
            for t in st:
                s = c + (long - c + tear[j]) * t
                w = q + one * s + other * c - mid
                P.append(lift(w) + n * h)
                d = inner[j]
                N.append(n * max(d[0], 0.05) - np.array((other[0], a * other[0] + b * other[1], other[1])) * d[1])
                uv.append((s / 1.024, (c + h) / 0.512))
        P, N, uv = np.array(P), np.array(N), np.array(uv) + off
        idx = np.arange(54).reshape(9, 6)
        idx = np.concatenate([idx, idx[:1]])
        T = np.concatenate([np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:]], -1).reshape(-1, 3), np.stack([idx[:-1, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 3)])
        big.add(P, N, uv, f.CASING, wet, (0.31, 0.30, 0.25), np.repeat(np.clip(0.45 + SECTION[:, 1] / 0.02, 0, 1), 6), T)
        tip = idx[:9, 5]
        big.add(P[tip], np.array((one[0], 0, one[1])), uv[tip], f.WOOD, wet, (0.2, 0.158, 0.108), 0.8, [(0, i, i + 1) for i in range(1, 8)])
        big.add(P[idx[:9, 0]], -np.array((one[0], 0, one[1])), uv[idx[:9, 0]], f.WOOD, wet, (0.17, 0.135, 0.095), 0.7, [(0, i, i + 1) for i in range(1, 8)])
        ctx["shade"].add(P[[idx[1, 0], idx[1, 5], idx[7, 5], idx[7, 0]]] - n * 0.010, n, np.zeros((4, 2)), f.CHALK, 0, (0, 0, 0), 1.0, [(0, 1, 2), (0, 2, 3)])
        w = (q + end) / 2 + other * 0.047
        way = one * long * 0.5
        land.cover(w[0], w[1], np.array([way + other * 0.047, -way + other * 0.047, -way - other * 0.047, way - other * 0.047]), a, b, y + a * (w - mid)[0] + b * (w - mid)[1], 0.022)


def iron(ctx, x, z, w, h, yaw):
    """A sheet of the old duct: rusted through, one corner bent up."""
    rng, land, big = ctx["rng"], ctx["land"], ctx["big"]
    nu, nv = 9, 7
    u, v = np.meshgrid(np.linspace(-0.5, 0.5, nu), np.linspace(-0.5, 0.5, nv), indexing="ij")
    c, s = math.cos(yaw), math.sin(yaw)
    U, V = u * w * (1 + 0.05 * np.sin(v * 7 + 1)), v * h * (1 + 0.06 * np.sin(u * 8))
    px, pz = U * c - V * s, U * s + V * c
    ring = np.array([(px[i, j], pz[i, j]) for i, j in ((0, 0), (-1, 0), (-1, -1), (0, -1))])
    a, b, y = land.rest(x, z, ring, 0.6)
    bend = 0.13 * np.clip(u + v - 0.35, 0, 1) ** 1.4 * 2 + 0.010 * np.sin(u * 9 + 1) * np.sin(v * 7) + 0.008
    P = np.stack([x + px, y + a * px + b * pz + bend, z + pz], 2)
    N = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))
    N[N[..., 1] < 0] *= -1
    idx = np.arange(nu * nv).reshape(nu, nv)
    T = np.concatenate([np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:]], -1).reshape(-1, 3), np.stack([idx[:-1, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 3)])
    big.add(P.reshape(-1, 3), N.reshape(-1, 3), np.stack([U, V], 2).reshape(-1, 2), f.RUST, ctx["wet"](x, z), RED, 1.0, T)
    ctx["shade"].add(P[[0, -1, -1, 0], [0, 0, -1, -1]] - (0, 0.012, 0), UP, np.zeros((4, 2)), f.CHALK, 0, (0, 0, 0), 1.0, [(0, 1, 2), (0, 2, 3)])
    land.cover(x, z, ring, a, b, y, 0.012)
    skirt(ctx, x, z, ring, 0.01)


def sheet(ctx, spine, width, paint, wet):
    """Lath and plaster that still holds together, along a line of points: cells the size of one lath, some of the plaster gone
    between them. Its old underside, the paint, looks back to where it still hangs."""
    rng, big, shade = ctx["rng"], ctx["big"], ctx["shade"]
    seg = np.linalg.norm(np.diff(spine, axis=0), axis=1)
    run = np.concatenate([[0], np.cumsum(seg)])
    rows = int(run[-1] / LATH)
    cols = max(6, int(width / 0.048))
    s = np.linspace(0, run[-1], rows + 1)
    C = np.stack([np.interp(s, run, spine[:, k]) for k in range(3)], 1)
    D = np.gradient(C, axis=0)
    D /= np.linalg.norm(D, axis=1)[:, None]
    ahead = (spine[-1] - spine[0]) * (1, 0, 1)
    ahead /= np.linalg.norm(ahead)
    W = np.cross(ahead, UP)
    twist = np.interp(s / run[-1], (0, 0.35, 0.7, 1), (0, 0.20, -0.16, -0.05))
    side = W * np.cos(twist)[:, None] + ahead * np.sin(twist)[:, None]
    side -= D * np.einsum("ij,ij->i", side, D)[:, None]
    side /= np.linalg.norm(side, axis=1)[:, None]
    N = np.cross(D, side)
    # Its two torn edges, and the holes in it.
    torn = lambda: np.interp(s, s[::9], rng.uniform(-0.03, 0.24, len(s[::9])) * width) + np.interp(s, s[::2], rng.uniform(-0.02, 0.03, len(s[::2])))
    left, right = -0.5 * width + torn(), 0.5 * width - torn()
    g = np.linspace(0, 1, cols + 1)
    at = left[:, None] + (right - left)[:, None] * g + rng.normal(0, 0.006, (rows + 1, cols + 1))
    alongs = rng.normal(0, 0.008, (rows + 1, cols + 1))
    noise = rng.normal(0, 1, (rows, cols))
    for _ in range(3):
        q = np.pad(noise, 1, mode="edge")
        noise = (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:] + q[1:-1, 1:-1]) / 5
    noise /= noise.std()
    rim = np.minimum(np.arange(cols), np.arange(cols)[::-1])
    here = noise > np.where(rim == 0, -0.35, np.where(rim == 1, -0.95, -1.25))
    here[-3:] &= rng.random((3, cols)) < 0.8
    for k in np.linspace(0, rows, 4)[1:-1].astype(int) if rows > 30 else ():      # it broke where it bends: there only the laths and the battens hold
        here[k] &= rng.random(cols) < 0.25
    base = C[:, None] + at[..., None] * side[:, None] + alongs[..., None] * D[:, None]
    front, back = base + N[:, None] * 0.012, base - N[:, None] * 0.007
    uv = np.stack([at + 3.1, np.broadcast_to(s[:, None], at.shape)], 2)
    idx = np.arange((rows + 1) * (cols + 1)).reshape(rows + 1, cols + 1)
    q00, q10, q01, q11 = idx[:-1, :-1][here], idx[1:, :-1][here], idx[:-1, 1:][here], idx[1:, 1:][here]
    T = np.concatenate([np.stack([q00, q10, q11], 1), np.stack([q00, q11, q01], 1)])
    nn = np.repeat(N[:, None], cols + 1, 1).reshape(-1, 3)
    n1 = nn + rng.normal(0, 0.05, nn.shape)
    deep = np.clip(0.55 + C[:, 1] / 0.5, 0, 1)
    light = np.repeat(deep[:, None], cols + 1, 1).ravel()
    big.add(front.reshape(-1, 3), n1, uv.reshape(-1, 2), f.PAINT, wet, np.array(f.LEAD[paint]) * 0.66, light, T)
    big.add(back.reshape(-1, 3), -nn + rng.normal(0, 0.3, nn.shape), uv.reshape(-1, 2), f.COAT, wet, np.array(SAND) * 0.8, light * 0.7, T)
    full = np.pad(here, 1)
    for di, dj, e in ((0, -1, ((0, 0), (1, 0))), (0, 1, ((0, 1), (1, 1))), (-1, 0, ((0, 0), (0, 1))), (1, 0, ((1, 0), (1, 1)))):
        r, c = np.nonzero(here & ~full[1 + di:1 + di + rows, 1 + dj:1 + dj + cols])
        for i, j in zip(r, c):
            a, b = (i + e[0][0], j + e[0][1]), (i + e[1][0], j + e[1][1])
            n = side[i] * dj + D[i] * di
            big.add([front[a], front[b], back[b], back[a]], n, [(0, 0), (0.05, 0), (0.05, 0.02), (0, 0.02)] + rng.uniform(0, 5, 2), f.CHALK, wet, np.array(WHITE) * 0.85, 0.85 * deep[i], [(0, 1, 2), (0, 2, 3)])
    # Behind the plaster the laths, nailed across two battens that are the only thing that holds it all.
    for i in range(rows):
        if rng.random() < 0.82:
            p = (C[i] + C[i + 1]) / 2 - N[i] * 0.0135
            a, b = left[i] - rng.uniform(-0.05, 0.03), right[i] + rng.uniform(-0.05, 0.03)
            if rng.random() < 0.3:
                a, b = a - rng.uniform(0, 0.14) * (rng.random() < 0.5), b + rng.uniform(0, 0.14) * (rng.random() < 0.5)
            if rng.random() < 0.25:
                a, b = (a, rng.uniform(0, b)) if rng.random() < 0.5 else (rng.uniform(a, 0), b)
            strip(big, rng, p + side[i] * a, p + side[i] * b + D[i] * rng.normal(0, 0.007), D[i], -N[i], 0.026, 0.0062, wet, deep[i])
    for t in (-0.27, 0.24):
        knots = np.linspace(0, rows, 9 if rows > 30 else 5).astype(int)      # nailed to the laths, they bend with it
        for i, j in zip(knots, knots[1:]):
            a, b = (C[k] - N[k] * 0.034 + side[k] * width * t for k in (i, j))
            timber(ctx, a, b, 0.036, 0.018, wet, f.WOOD, (0.12, 0.10, 0.076), 0.0)
    a, b = base[::4, 0], base[::4, -1]
    m = len(a)
    k = np.arange(m - 1)
    shade.add(np.concatenate([a, b]), -ahead, np.zeros((2 * m, 2)), f.CHALK, 0, (0, 0, 0), 1.0, np.concatenate([np.stack([k, k + 1, k + m + 1], 1), np.stack([k, k + m + 1, k + m], 1)]))


def hang(ctx, top, end, width, paint):
    """A strip of the ceiling let go at one end and swung down. top: where it still holds; end: where its other end is."""
    top, end = np.array(top, float), np.array(end, float)
    d = (end - top) * (1, 0, 1)
    far = np.linalg.norm(d)
    ahead = d / far
    if end[1] < 1.0:        # it broke twice on the way down, and its last piece lies on the heap
        path = np.array([(-0.10, top[1] + 0.004), (0, top[1]), (0.17 * far, 2.08), (0.25 * far, 1.28), (0.48 * far, 0.56), (0.62 * far, 0.30), (far, end[1])])
    else:
        path = np.array([(-0.10, top[1] + 0.004), (0, top[1]), (0.45 * far, top[1] - 0.35 * (top[1] - end[1])), (far, end[1])])
    t = np.linspace(0, 1, 40)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    line = top * (1, 0, 1) + np.interp(t * run[-1], run, path[:, 0])[:, None] * ahead + np.interp(t * run[-1], run, path[:, 1])[:, None] * UP
    line[:, 1] = np.maximum(line[:, 1], ctx["land"].at(line[:, 0], line[:, 2]) + 0.05)
    sheet(ctx, line, width, paint, ctx["wet"](end[0], end[2]))
    if end[1] < 1.0:
        low = line[(line[:, 1] < 1.9) & (line[:, 1] > 0.35)]
        w = width * 0.5
        ctx["solid"].append(("stop", np.array([(x, y, z) for x in (low[:, 0].min() - 0.03, low[:, 0].max() + 0.03) for y in (0.0, 1.9) for z in (end[2] - w, end[2] + w)])))
        ctx["busy"].append((*(top + ahead * 0.6 * far)[[0, 2]], 0.25))


def scar(ctx, x0, z0, x1, z1, y):
    """What the strip left behind on the ceiling: bare laths, the dark between them, a white broken rim."""
    rng, big = ctx["rng"], ctx["big"]
    pts = np.array(ragged(rng, (x0, z0), (x1, z0), 0.06, 0.05) + ragged(rng, (x1, z0), (x1, z1), 0.05, 0.10) + ragged(rng, (x1, z1), (x0, z1), 0.06, 0.05) + ragged(rng, (x0, z1), (x0, z0), 0.05, 0.10))
    n = len(pts)
    mid = pts.mean(0)
    ring, turn, sides = wrap(n)
    P = np.stack([pts[:, 0], np.full(n, y), pts[:, 1]], 1)
    spine = np.stack([np.clip(pts[:, 0], x0 + 0.15, x1 - 0.15), np.full(n, y), np.full(n, mid[1])], 1)
    big.add(np.concatenate([P, spine]), -UP, np.concatenate([pts, pts]), f.WOOD, 0.3, (0.012, 0.010, 0.008), 0.6, sides)
    x = x0 + 0.02
    while x < x1:
        a, b = pts, np.roll(pts, -1, 0)
        cut = (a[:, 0] > x) != (b[:, 0] > x)
        s = a[cut, 1] + (x - a[cut, 0]) / (b[cut, 0] - a[cut, 0]) * (b[cut, 1] - a[cut, 1])
        if len(s) >= 2 and rng.random() < 0.93:
            strip(big, rng, (x, y - 0.002, s.min() + 0.006), (x + rng.normal(0, 0.004), y - 0.002 - (0.05 if rng.random() < 0.06 else 0), s.max() - 0.006), np.array((1.0, 0, 0)), -UP, 0.026, 0.004, 0.25, 0.75)
        x += LATH
    wide = (0.010 + smooth(rng, n, 0.02))[:, None]
    out = pts - spine[:, [0, 2]]
    out /= np.maximum(np.linalg.norm(out, axis=1), 1e-6)[:, None]
    q = pts + out * wide
    lip = np.concatenate([np.stack([pts[:, 0], np.full(n, y - 0.007), pts[:, 1]], 1), np.stack([q[:, 0], np.full(n, y - 0.001), q[:, 1]], 1)])
    big.add(lip, -UP + 0.3 * np.tile(np.stack([out[:, 0], 0 * out[:, 0], out[:, 1]], 1), (2, 1)), np.concatenate([pts, q]), f.CHALK, 0.2, np.array(WHITE) * 0.8, 0.9, sides)
    big.add(np.concatenate([lip[:n], P]), np.tile(-np.stack([out[:, 0], 0 * out[:, 0], out[:, 1]], 1), (2, 1)), np.concatenate([pts, pts + 0.01]), f.COAT, 0.2, SAND, 0.5, sides)


def paper(ctx, top, width, paint):
    """Lining paper with its old paint on, let go from the wall at the top and slid down it into a roll on the floor."""
    rng, big = ctx["rng"], ctx["big"]
    x, y, z = top
    prof = [(0.000, y), (0.012, y - 0.10), (0.05, y - 0.32), (0.10, y - 0.65), (0.10, y - 1.05), (0.06, y - 1.45), (0.06, y - 1.80), (0.12, 0.36), (0.20, 0.13), (0.32, 0.035), (0.47, 0.025), (0.57, 0.06), (0.60, 0.13), (0.54, 0.175), (0.47, 0.14), (0.47, 0.08), (0.52, 0.055)]
    prof = np.array(prof)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])
    s = np.linspace(0, run[-1], 52)
    line = np.stack([np.interp(s, run, prof[:, k]) for k in (0, 1)], 1)
    for _ in range(3):
        line[1:-1] = (line[:-2] + 2 * line[1:-1] + line[2:]) / 4
    cols = 9
    g = np.linspace(-0.5, 0.5, cols)
    torn = np.stack([-0.5 * width + np.interp(s, s[::4], rng.uniform(0, 0.09, 13)), 0.5 * width - np.interp(s, s[::4], rng.uniform(0, 0.09, 13))], 1)
    X = torn[:, :1] + (torn[:, 1:] - torn[:, :1]) * (g + 0.5)
    curl = 0.05 * np.abs(g) ** 2 * 4 * np.clip(s / 0.3, 0, 1)[:, None] * np.clip(line[:, 1:] / 0.4, 0, 1)
    P = np.stack([x + X + 0.05 * np.sin(s * 1.7)[:, None], np.broadcast_to(line[:, 1:], X.shape) - 0.12 * np.abs(g) * (s < 0.12)[:, None], z + line[:, :1] + curl + 0.006 * np.sin(s * 11 + 1)[:, None] * np.sin(g * 5)], 2)
    N = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))
    idx = np.arange(52 * cols).reshape(52, cols)
    T = np.concatenate([np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:]], -1).reshape(-1, 3), np.stack([idx[:-1, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 3)])
    if N[20].sum(0)[2] < 0:
        N = -N
    # Hanging free it shows its back: what was the painted side looks to the wall only where it still sticks.
    big.add(P.reshape(-1, 3), N.reshape(-1, 3), np.stack([X, np.broadcast_to(s[:, None], X.shape)], 2).reshape(-1, 2), f.LINING, ctx["wet"](x, z + 0.3), np.array(f.LEAD[paint]) * 1.1, 1.0, T)
    a, b = P[::5, 0], P[::5, -1]
    m = len(a)
    k = np.arange(m - 1)
    ctx["shade"].add(np.concatenate([a, b]), (0, 0, 1), np.zeros((2 * m, 2)), f.CHALK, 0, (0, 0, 0), 1.0, np.concatenate([np.stack([k, k + 1, k + m + 1], 1), np.stack([k, k + m + 1, k + m], 1)]))


# ---------------------------------------------------------------- glass

def pane(ctx, o, e1, e2, pts, wet=0.0, thick=0.0042):
    """A piece of window glass with its thickness: colour red says how much of it is broken edge (shard.gdshader)."""
    o, e1, e2 = (np.asarray(v, float) for v in (o, e1, e2))
    N = np.cross(e1, e2)
    n = len(pts)
    glass = ctx["glass"]
    A = o + pts[:, :1] * e1 + pts[:, 1:] * e2 + N * thick * 0.5
    B = A - N * thick
    fan = [(0, i, i + 1) for i in range(1, n - 1)]
    glass.add(A, N, pts, 0, 0, (0, 0, 0), 1.0, fan)
    glass.add(B, -N, pts, 0, 0, (0, 0, 0), 1.0, fan)
    ring, turn, sides = wrap(n)
    out = pts - pts.mean(0)
    out /= np.maximum(np.linalg.norm(out, axis=1), 1e-6)[:, None]
    glass.add(np.concatenate([A, B]), np.tile(out[:, :1] * e1 + out[:, 1:] * e2, (2, 1)), np.concatenate([pts, pts]), 0, 0, (2, 2, 2), 1.0, sides)
    # The bevel a break leaves: a thin bright line on the face as well.
    inner = pts - out * 0.0035
    C = o + inner[:, :1] * e1 + inner[:, 1:] * e2 + N * (thick * 0.5 + 0.0003)
    glass.add(np.concatenate([A + N * 0.0003, C]), N, np.concatenate([pts, inner]), 0, 0, np.concatenate([np.full((n, 3), 1.4), np.full((n, 3), 0.2)]), 1.0, sides)


def splinter(rng, long, wide):
    """The way window glass breaks: long, straight-sided, one end a point. Foot at (0, 0)."""
    tip = rng.uniform(-0.5, 0.5) * wide
    p = [(-wide * 0.5, 0.0), (wide * 0.5, rng.uniform(-0.1, 0.1) * wide), (wide * rng.uniform(0.3, 0.55), long * rng.uniform(0.3, 0.6)), (tip + 0.006, long), (tip - 0.004, long * 0.985), (-wide * rng.uniform(0.25, 0.5), long * rng.uniform(0.25, 0.6))]
    return np.array(p)


def dagger(ctx, x, z, long, yaw):
    rng, land = ctx["rng"], ctx["land"]
    pts = splinter(rng, long, long * rng.uniform(0.28, 0.5)) - (0, long * 0.45)
    c, s = math.cos(yaw), math.sin(yaw)
    flat = pts @ np.array([(c, s), (-s, c)])
    a, b, y = land.rest(x, z, flat, 0.5)
    a, b = a + rng.normal(0, 0.05), b + rng.normal(0, 0.05)
    y = max(y, float((land.at(x + flat[:, 0], z + flat[:, 1]) - flat @ (a, b)).max())) + 0.003
    n = np.array((-a, 1.0, -b)) / math.sqrt(1 + a * a + b * b)
    e1 = np.array((c, a * c + b * s, s))
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(n, e1)
    pane(ctx, (x, y, z), e1, e2, pts if np.dot(e2, (-s, 0, c)) > 0 else pts * (1, -1))


def prop(ctx, wall, s, wide, long, d, by):
    """A long one that somebody stood against the wall, or that fell so."""
    foot, along, back = against(ctx, wall, s, d, ctx["rng"].normal(0, 0.1))
    o, e2 = stand(ctx, foot, along, back, wide, long, d)
    e1, e2 = roll(along, e2, by)
    pane(ctx, o + UP * 0.012, e1, e2, splinter(ctx["rng"], long, wide))


def standing(ctx, rng, o, e1, e2, w, h, share=0.8, deep=0.30):
    """What the putty still holds: splinters all round the inside of a frame w by h, their points towards the middle."""
    sides = [((0, 0), (1, 0), (0, 1), w), ((w, 0), (0, 1), (-1, 0), h), ((w, h), (-1, 0), (0, -1), w), ((0, h), (0, -1), (1, 0), h)]
    for start, way, inward, long in sides:
        start, way, inward = (np.array(v, float) for v in (start, way, inward))
        t = 0.0
        while t < long - 0.03:
            wide = min(rng.uniform(0.06, 0.20), long - t)
            if rng.random() < share:
                tall = rng.uniform(0.35, 1.0) * deep * min(1.0, wide / 0.09)
                k = rng.uniform(0.1, 0.9)
                q = [start + way * t, start + way * (t + wide), start + way * (t + wide * min(1, k + 0.22)) + inward * tall * rng.uniform(0.35, 0.6), start + way * (t + wide * k) + inward * tall, start + way * (t + wide * max(0, k - 0.25)) + inward * tall * rng.uniform(0.3, 0.6)]
                pane(ctx, o, e1, e2, np.array(q))
            t += wide


def bar(ctx, a, b, high, wide, thick, kind, tone, wet=0.3):
    """A straight member of a frame from a to b, square to `high`, with whole ends."""
    a, b, high = (np.asarray(v, float) for v in (a, b, high))
    way = (b - a) / np.linalg.norm(b - a)
    side = np.cross(high, way)
    long = np.linalg.norm(b - a)
    off = ctx["rng"].uniform(0, 5, 2)
    for n, u, half, reach in ((high, side, wide, thick), (-high, side, wide, thick), (side, high, thick, wide), (-side, high, thick, wide)):
        P = [p + n * reach / 2 + u * half / 2 * s for p, s in ((a, -1), (a, 1), (b, 1), (b, -1))]
        ctx["big"].add(P, n, np.array([(0, 0), (0, half / 0.512), (long / 1.024, half / 0.512), (long / 1.024, 0)]) + off, kind, wet, tone, 1.0, [(0, 1, 2), (0, 2, 3)])
    for p, n in ((a, -way), (b, way)):
        P = [p + side * wide / 2 * i + high * thick / 2 * j for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        ctx["big"].add(P, n, np.array([(0, 0), (0.05, 0), (0.05, 0.05), (0, 0.05)]) + off, kind, wet, tone, 0.8, [(0, 1, 2), (0, 2, 3)])
    ctx["shade"].add([p + side * wide / 2 * s + high * 0.002 for p, s in ((a, -1), (a, 1), (b, 1), (b, -1))], high, np.zeros((4, 2)), f.CHALK, 0, (0, 0, 0), 1.0, [(0, 1, 2), (0, 2, 3)])


def sash(ctx, wall, s, w, h, d):
    """The inner casement of the window beside the front door, set down against the wall. Some of its glass still stands."""
    rng = ctx["rng"]
    foot, along, back = against(ctx, wall, s, d, 0.05)
    o, e2 = stand(ctx, foot, along, back, w, h, d)
    e1, e2 = roll(along, e2, 0.035)
    N = np.cross(e1, e2)
    o = o + UP * 0.03 + N * 0.02
    t, col = 0.058, (0.20, 0.235, 0.165)
    l, r = -w / 2 + t / 2, w / 2 - t / 2
    at = lambda u, v: o + e1 * u + e2 * v
    for a, b, wide in (((l, 0), (l, h), t), ((r, 0), (r, h), t), ((l + t / 2, t / 2), (r - t / 2, t / 2), t * 1.25), ((l + t / 2, h - t / 2), (r - t / 2, h - t / 2), t), ((l + t / 2, h * 0.62), (r - t / 2, h * 0.62), 0.028)):
        bar(ctx, at(*a), at(*b), N, wide, 0.038, f.CASING, col, 0.35)
    standing(ctx, rng, at(l + t / 2, t * 1.12), e1, e2, w - 2 * t, h * 0.62 - t * 1.12 - 0.014, 0.95, 0.34)
    standing(ctx, rng, at(l + t / 2, h * 0.62 + 0.014), e1, e2, w - 2 * t, h * 0.38 - t - 0.014, 0.8, 0.2)
    ctx["busy"].append((*foot[[0, 2]], w * 0.4))
    p = [o + e1 * u + e2 * v for u in (-w / 2, w / 2) for v in (0, h)]
    lo, hi = np.min(p, 0), np.max(p, 0)
    ctx["solid"].append(("stop", np.array([(x, y, z) for x in (lo[0], hi[0]) for y in (0.0, hi[1]) for z in (lo[2], hi[2])])))


def bars(ctx, a, b, wide):
    """A length of the skylight: three glazing bars and what is left of two panes, flat on what it fell on."""
    rng, land = ctx["rng"], ctx["land"]
    a, b = np.array((a[0], 0, a[1]), float), np.array((b[0], 0, b[1]), float)
    way = (b - a) / np.linalg.norm(b - a)
    side = np.cross(UP, way)
    mid = (a + b) / 2
    long = np.linalg.norm(b - a)
    q = np.array([(way * long * i + side * wide * j)[[0, 2]] for i in (-0.5, 0, 0.5) for j in (-0.5, 0, 0.5)])
    p, k, y = land.rest(mid[0], mid[2], q, 0.4)
    p, k = p + 0.05, k + 0.09                    # one corner caught on the roots
    y = float((land.at(mid[0] + q[:, 0], mid[2] + q[:, 1]) - q @ (p, k)).max())
    e1 = way + UP * (p * way[0] + k * way[2])
    e1 /= np.linalg.norm(e1)
    e2 = side + UP * (p * side[0] + k * side[2])
    e2 -= e1 * np.dot(e1, e2)
    e2 /= np.linalg.norm(e2)
    N = np.cross(e1, e2)
    if N[1] < 0:
        e2, N = -e2, -N
    o = np.array((mid[0], y + 0.022, mid[2]))
    for j in (-0.5, 0.0, 0.5):
        reach = long * (0.5 + 0.10 * rng.random())
        bar(ctx, o - e1 * reach + e2 * wide * j, o + e1 * long * (0.5 + 0.12 * rng.random()) + e2 * wide * j, N, 0.034, 0.034, f.RUST, np.array(RED) * 0.8, 0.5)
    bar(ctx, o - e1 * long * 0.36 - e2 * wide * 0.5, o - e1 * long * 0.36 + e2 * wide * 0.5, N, 0.03, 0.024, f.RUST, np.array(RED) * 0.8, 0.5)
    for j in (-0.5, 0.0):
        standing(ctx, rng, o - e1 * long * 0.34 + e2 * (wide * j + 0.017) + N * 0.012, e1, e2, long * 0.84, wide * 0.5 - 0.034, 0.7, 0.2)


MAKE = dict(mound=mound, lean=lean, halves=halves, flat=flat, board=board, casing=casing, iron=iron, hang=hang, scar=scar, paper=paper, dagger=dagger, prop=prop, sash=sash, bars=bars, back=lambda ctx, *a: lean(ctx, *a, back=True))


def place(ctx):
    """Heaps first, then what lies on them."""
    todo = GREAT.get(ctx["name"], [])
    for first in (True, False):
        for kind, *a in todo:
            if (kind == "mound") == first:
                MAKE[kind](ctx, *a)
