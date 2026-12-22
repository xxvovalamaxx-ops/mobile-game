"""Mattresses, stuffing, pillows and dropped cloth, for whatever in the ward is a bed or once was."""
import math
import random

import numpy as np

from meshkit import Part, drape, fbm, grid, lerp, smooth, unit

X, Y, Z = np.eye(3)
SPRINGS = 0.492      # where the scanned bed frame's springs are


def slab(size, centre, n=(10, 2, 20)):
    """A plain box for cloth to land on."""
    p = Part("slab")
    p.cushion(size, n, 0.03, "x", lambda q, _: q + np.array(centre))
    return p


def mattress(part, move, tear=None, size=(0.8, 0.13, 1.84)):
    """Ticking over horsehair: piped edges, tufts pulled down in two rows, a seam round the side."""
    w, h, l = size
    tufts = [(x, z) for x in (-0.2, 0.2) for z in np.linspace(-0.72, 0.72, 6)]

    def skin(p, n):
        x, y, z = p
        if n[1] > 0.5 or n[1] < -0.5:
            for tx, tz in tufts:
                d2 = (x - tx) ** 2 + (z - tz) ** 2
                y -= math.copysign(0.02 * math.exp(-d2 / 0.0016) + 0.012 * math.exp(-d2 / 0.012), y)
            y += math.copysign(0.004 * fbm(x, y, z, 7.0), y)
        else:
            q = 0.004 * math.sin((x + z) * 70.0)
            x, z = x + n[0] * q, z + n[2] * q
        return move(np.array((x, y, z)), n)
    # Where it has split the cover is worn to nothing (g = 1: the shader eats it away, thread by thread).
    part.cushion(size, (13, 2, max(int(l * 14), 12)), 0.028, "ticking", skin, lambda p, n: 0.14 + 0.22 * max(0.0, fbm(p[0], 8.0, p[2], 2.6))
                 + 0.16 * smooth(0.4, 0.0, abs(p[2] - 0.1)) * smooth(0.35, 0.0, abs(p[0])) + (1.1 * smooth(-0.05, 0.03, tear(p)) if tear is not None else 0.0))
    for y in (h * 0.5 - 0.004, -h * 0.5 + 0.004):      # the piping
        r = 0.03
        line = []
        for cx, cz, a0 in ((w / 2 - r, l / 2 - r, 0), (-w / 2 + r, l / 2 - r, 1), (-w / 2 + r, -l / 2 + r, 2), (w / 2 - r, -l / 2 + r, 3)):
            for k in range(4):
                q = (a0 + k / 3) * math.pi * 0.5
                line.append(np.array((cx + math.cos(q) * (r + 0.003), y, cz + math.sin(q) * (r + 0.003))))
        dense = []
        for i in range(len(line)):
            a, b = line[i], line[(i + 1) % len(line)]
            m = max(int(np.linalg.norm(b - a) / 0.12), 1)
            dense += [a + (b - a) * k / m for k in range(m)]
        dense.append(dense[0])
        path = [move(p, unit(np.array((p[0], 0, p[2])))) for p in dense]
        if tear is not None:      # not across the hole
            run = []
            for p, q in zip(dense, path):
                if tear(p) > 0.0 and y > 0:
                    if len(run) > 2:
                        part.tube(run, 0.0045, 5, "ticking", 0.3)
                    run = []
                else:
                    run.append(q)
            if len(run) > 2:
                part.tube(run, 0.0045, 5, "ticking", 0.3)
        else:
            part.tube(path, 0.0045, 5, "ticking", 0.25, caps=False)
    for tx, tz in tufts:
        p = move(np.array((tx, h * 0.5 - 0.031, tz)), Y)
        if tear is None or tear(np.array((tx, h * 0.5, tz))) <= 0.0:
            part.lathe([(0.0, 0.0), (0.009, 0.0), (0.0105, 0.002), (0.008, 0.0045), (0.0, 0.005)], 10, "leather", p, 0.4)


def stuffing(part, move, tear, count):
    """Horsehair, matted, with loose hanks pulled out of it."""
    rng = random
    made = 0
    pad = lambda p, n: move(np.array((p[0], p[1] + 0.012 * fbm(p[0], p[1], p[2], 13.0) + 0.008 * fbm(p[0], 4.0, p[2], 30.0), p[2])), n)
    part.cushion((0.7, 0.085, 1.5), (26, 1, 50), 0.02, "hair", pad, lambda p, n: 0.4)
    for _ in range(count * 12):
        x, z = rng.uniform(-0.4, 0.4), rng.uniform(-0.92, 0.92)
        depth = tear(np.array((x, 0.065, z)))
        if depth <= -0.03:
            continue
        p = move(np.array((x, 0.03 + 0.03 * rng.random() - 0.05 * min(max(depth, 0) * 6, 1), z)), Y)
        q, ln = rng.random() * math.tau, rng.uniform(0.05, 0.13)
        d = np.array((math.cos(q), rng.uniform(-0.1, 0.45), math.sin(q)))
        pts = [p]
        for k in range(3):
            d = unit(d + np.array((rng.gauss(0, 0.5), rng.gauss(-0.06, 0.35), rng.gauss(0, 0.5))))
            pts.append(pts[-1] + d * ln / 3)
        part.tone = rng.uniform(0.2, 0.8)
        part.tube(pts, [0.0016, 0.0024, 0.002, 0.0005], 3, "hair", 0.5, caps=False)
        made += 1
        if made > count:
            break
    part.tone = 0.5


def edges(faces):
    """The open edges of a sheet, as runs of points."""
    used = {}
    for f in faces:
        for a, z in zip(f, f[1:] + f[:1]):
            used[(min(a, z), max(a, z))] = used.get((min(a, z), max(a, z)), 0) + 1
    links = {}
    for (a, z), c in used.items():
        if c == 1:
            links.setdefault(a, []).append(z)
            links.setdefault(z, []).append(a)
    seen, runs = set(), []
    for first in links:
        if first in seen:
            continue
        run, k = [first], first
        seen.add(first)
        while True:
            onward = [q for q in links[k] if q not in seen]
            if not onward:
                break
            k = onward[0]
            seen.add(k)
            run.append(k)
        if len(run) > 3:
            runs.append(run + ([first] if first in links[k] else []))
    return runs


def lay_down(part, nu, nv, w, l, at, solids, mat, frames=55, pins=(), bend=0.4, hem=0.0035, wear=0.15, mass=0.25, turn=0.0, wild=0.0, itself=False, stripe=None, held=None, swing=0.0, grow=0.0, cut=None):
    """A cloth w by l let go above `solids`, then hemmed and worn."""
    pts = []
    cs, sn = math.cos(turn), math.sin(turn)
    for j in range(nv + 1):
        for i in range(nu + 1):
            x, z = (i / nu - 0.5) * w, (j / nv - 0.5) * l
            y = wild * 0.12 * fbm(x * 2.0, at[1], z * 2.0, 1.6)
            p = np.array((at[0] + x * cs + z * sn, at[1] + y, at[2] - x * sn + z * cs))
            pts.append(held(i / nu, j / nv, p) if held else p)
    faces = grid(nu, nv)
    uv = [((i / nu) * w, (j / nv) * l) for j in range(nv + 1) for i in range(nu + 1)]
    if cut:      # a garment: only the quads inside its outline (metres from the middle)
        faces = [f for f in faces if cut(sum(uv[k][0] for k in f) / 4 - w / 2, sum(uv[k][1] for k in f) / 4 - l / 2)]
        used = sorted({k for f in faces for k in f})
        new = {k: n for n, k in enumerate(used)}
        faces, pts, uv = [[new[k] for k in f] for f in faces], [pts[k] for k in used], [uv[k] for k in used]
    rest = drape(pts, faces, solids, pins, frames, mass, 14.0, bend, 0.004, itself, None, grow)
    g = []
    for u, v in uv:
        e = min(u, w - u, v, l - v) if not cut else 1.0
        g.append(wear + 0.45 * smooth(0.05, 0.0, e) + 0.35 * max(0.0, fbm(u, v, wear * 9.0, 3.0)))
    first = len(part.v)
    part.thin.update(range(first, first + len(rest)))
    part.add(rest, faces, [[uv[k] for k in f] for f in faces], mat, g, 0.0)
    if cut and hem:
        for run in edges(faces):
            part.tube([rest[k] for k in run], hem, 3, stripe or mat, 0.4, caps=False)
    elif hem:      # an edge turned over twice has a body of its own
        row = [j * 0 + i for i in range(nu + 1)] + [j * (nu + 1) + nu for j in range(1, nv + 1)] + [nv * (nu + 1) + i for i in range(nu - 1, -1, -1)] + [j * (nu + 1) for j in range(nv - 1, -1, -1)]
        part.tube([rest[k] for k in row], hem, 5 if itself is False else 3, stripe or mat, 0.5, caps=False)
    return rest


def pillow_at(part, centre, plump, yaw, mat="linen", sink=None, n=18):
    """Two squares sewn at the edge and filled; the corners pucker by themselves."""
    w, l = 0.56, 0.36
    top = [(i / n - 0.5, j / n - 0.5) for j in range(n + 1) for i in range(n + 1)]
    rim = lambda i, j: i in (0, n) or j in (0, n)
    verts, index = [], {}
    for side in (1, -1):
        for j in range(n + 1):
            for i in range(n + 1):
                if side < 0 and rim(i, j):
                    index[(side, i, j)] = index[(1, i, j)]
                    continue
                index[(side, i, j)] = len(verts)
                verts.append(np.array(((i / n - 0.5) * w, side * (0.008 + 0.045 * math.sin(i / n * math.pi) * math.sin(j / n * math.pi)) if not rim(i, j) else 0.0, (j / n - 0.5) * l)))
    faces = [[index[(1, i, j + 1)], index[(1, i + 1, j + 1)], index[(1, i + 1, j)], index[(1, i, j)]] for j in range(n) for i in range(n)]
    faces += [[index[(-1, i, j)], index[(-1, i + 1, j)], index[(-1, i + 1, j + 1)], index[(-1, i, j + 1)]] for j in range(n) for i in range(n)]
    floor = slab((1.6, 0.1, 1.6), (0, -0.09, 0), (3, 1, 3))
    rest = drape(verts, faces, [floor], (), 34, 0.18, 12.0, 0.25, 0.004, False, plump * 7.0)
    cs, sn = math.cos(yaw), math.sin(yaw)
    out = []
    for p in rest:
        q = np.array((centre[0] + p[0] * cs + p[2] * sn, centre[1] + p[1] + 0.036, centre[2] - p[0] * sn + p[2] * cs))
        if sink:
            q = sink(q, p)
        out.append(q)
    first = len(part.v)
    part.add(out, faces, [[(verts[k][0] + (0.8 if fi >= n * n else 0.0), verts[k][2]) for k in f] for fi, f in enumerate(faces)], mat, [0.15 + 0.5 * max(0.0, fbm(p[0], p[1], p[2], 5.0)) for p in rest], closed=True)
    edge = [index[(1, i, 0)] for i in range(n + 1)] + [index[(1, n, j)] for j in range(1, n + 1)] + [index[(1, i, n)] for i in range(n - 1, -1, -1)] + [index[(1, 0, j)] for j in range(n - 1, -1, -1)]
    part.tube([out[k] for k in edge], 0.0028, 5, mat, 0.45, caps=False)
