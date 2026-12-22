"""The crack in the ward's roof and what it has let fall; the bare path across the boards.

blender -b --factory-startup -P tools/models/ward_roof.py -- assets/models/own/ward/roof.glb [--look=crack] [--out=folder]
`crack` hangs from the ceiling (y = 0). `crumbs` lie on the floor. `trail` and `moss` are in the ward's own coordinates (its corner is 0, 0).
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Part, curve, export, fbm, lerp, preview, smooth, start, unit

ARGS = sys.argv[sys.argv.index("--") + 1:]
LOOK = next((a[7:].split(",") for a in ARGS if a.startswith("--look=")), [])
OUT = next((a[6:] for a in ARGS if a.startswith("--out=")), "")
start()
X, Y, Z = np.eye(3)


def wanted(name):
    random.seed(sum(ord(c) * 31 ** i for i, c in enumerate(name)) % 99991)
    return not LOOK or name in LOOK


if wanted("crack"):      # 1.9 x 1.0 m, long side along x. Boards and felt went first, then the joist, then the laths let go.
    a = Part("crack")
    RX, RZ, N = 0.86, 0.44, 88
    def edge(i):
        q = (i % N) / N * math.tau
        return 1.0 + 0.24 * fbm(math.cos(q) * 1.3, math.sin(q) * 1.3, 2.0, 1.6) + 0.1 * fbm(math.cos(q) * 4.0, math.sin(q) * 4.0, 5.0, 1.6) + 0.035 * fbm(i * 1.7, 9.0, 0.0, 1.0)
    out = lambda i, k: (math.cos(i / N * math.tau) * (RX * edge(i) + k), math.sin(i / N * math.tau) * (RZ * edge(i) + k))
    sky = [(0.0, -0.004, 0.0)] + [(out(i, 0.0)[0], -0.004, out(i, 0.0)[1]) for i in range(N)]
    a.add(sky, [[0, i + 1, (i + 1) % N + 1] for i in range(N)], [[(0.5 + sky[k][0] * 0.55, 0.5 + sky[k][2] * 0.55) for k in (0, i + 1, (i + 1) % N + 1)] for i in range(N)], "sky")
    # Plaster, 2 cm of it in two coats: the finishing coat has broken further back than the rough one.
    coats = ((0.0, -0.006, 0), (0.012, -0.021, 0), (0.05, -0.024, 1), (0.056, -0.034, 1), (0.13, -0.031, 2), (0.24, -0.003, 3))
    def lip(s, t):
        i, c = int(round(s * N)), coats[int(round(t * 5))]
        k = c[0] + (0.035 * fbm(i * 0.31, c[2] * 7.0, 0.0, 1.0) if c[2] in (1, 2) else 0.0) + (0.08 * fbm(i * 0.17, 3.0, 0.0, 1.0) if c[2] == 3 else 0.0)
        x, z = out(i, max(k, 0.004 * c[2]))
        return (x, c[1] + 0.003 * fbm(i * 0.4, c[0] * 30, 0.0, 1.0), z), (x, z + c[1]), 0.35 + 0.2 * (c[2] < 2), 0.0
    a.sheet(N, 5, lip, "plaster")
    a.thin.clear()
    # Laths, 4 cm apart, nailed across the joists. Whole over the plaster, snapped over the hole.
    for i in range(int(RX * 2.0 / 0.043)):
        x = -RX + (i + 0.5) * 0.043
        reach = RZ * math.sqrt(max(1.0 - (x / RX) ** 2, 0.0)) * (1.05 + 0.1 * fbm(x, 0.0, 0.0, 2.0))
        for sg in (-1, 1):
            u = random.random()
            into = reach * (random.uniform(0.04, 0.22) if u < 0.55 else random.uniform(0.2, 0.75))
            fall = 0.0 if u < 0.62 else random.random() ** 1.6 * 0.62
            a.tone = random.uniform(0.3, 0.75)
            p0, p1 = np.array((x, -0.012, sg * (reach + 0.07))), np.array((x + random.uniform(-0.01, 0.01), -0.014, sg * (reach - into * 0.35)))
            p2 = np.array((x + random.uniform(-0.05, 0.05), -0.018 - fall, sg * (reach - into * (1.0 if fall < 0.2 else 0.55))))
            a.beam(p0, p1, 0.029, 0.0065, "lath", 0.3, 0.0)
            a.beam(p1, p2, 0.029, 0.0065, "lath", 0.3, 0.014, random.uniform(-0.3, 0.3))
            d = unit(p2 - p1)
            for _ in range(2):      # torn, not cut
                q = p2 + np.array((random.uniform(-0.011, 0.011), 0, 0))
                a.tube([q - d * 0.01, q + d * random.uniform(0.008, 0.04)], [0.0032, 0.0005], 3, "heart", 0.2, caps=False)
            if fall > 0.12 and random.random() < 0.55:      # with a biscuit of plaster still keyed to it
                c = p1 + (p2 - p1) * random.uniform(0.5, 0.85) - Y * 0.012
                a.chunk(c, (random.uniform(0.05, 0.11), 0.024, random.uniform(0.05, 0.12)), "plaster", 0.3, 12)
    a.tone = 0.5
    for x, z0, z1, y1 in ((-0.44, -0.62, 0.62, 0.0), (0.3, -0.62, -0.08, -0.1)):      # joists; the second rotted through where it was wettest
        n = 9
        for part, (w, h) in (("wood", (0.055, 0.12)),):
            pts = [np.array((x + 0.012 * math.sin(k), 0.05 + y1 * (k / n) ** 2, lerp(z0, z1, k / n))) for k in range(n + 1)]
            verts, faces, uvs = [], [], []
            for k, p in enumerate(pts):
                eat = 0.0 if z1 > 0 else smooth(0.55, 1.0, k / n)
                for sx, sy in ((-1, -1), (-1, 1), (1, 1), (1, -1)):
                    bite = 1.0 - eat * random.uniform(0.15, 0.85) - 0.06 * random.random()
                    verts.append(p + np.array((sx * w * 0.5 * bite, sy * h * 0.5 * bite - 0.04, random.uniform(-0.05, 0.05) * eat)))
            for k in range(n):
                for j in range(4):
                    f = [k * 4 + j, k * 4 + (j + 1) % 4, k * 4 + 4 + (j + 1) % 4, k * 4 + 4 + j]
                    faces.append(f)
                    uvs.append([(verts[q][2] + x, verts[q][0] + verts[q][1]) for q in f])
            faces += [[3, 2, 1, 0], [n * 4 + j for j in range(4)]]
            uvs += [[(verts[q][0], verts[q][1]) for q in f] for f in faces[-2:]]
            a.add(verts, faces, uvs, part, 0.75, flat=True, closed=True)
    for x, w, ln, z in ((0.62, 0.17, 0.5, -0.3), (-0.12, 0.13, 0.36, 0.36), (0.05, 0.08, 0.62, -0.35)):      # roofing felt, in rags
        def rag(s, t, x=x, w=w, ln=ln, z=z):
            tw = 0.9 * t * math.sin(x * 9.0)
            c = np.array((x + 0.05 * math.sin(t * 4.0 + x), 0.01 - t * ln, z + 0.05 * math.sin(t * 3.0)))
            return c + np.array((math.cos(tw), 0, math.sin(tw))) * (s - 0.5) * w * (1.0 - 0.45 * t + 0.15 * fbm(s, t * 4, x, 1.5)), (s * w, t * ln), 0.2 + 0.7 * smooth(0.6, 1.0, t) + 0.3 * abs(s - 0.5), 0.35 * t
        a.sheet(5, 12, rag, "felt")
    for i in range(16):      # roots from whatever seeded itself up there
        q = random.random() * math.tau
        p = np.array((math.cos(q) * RX * 0.93, -0.01, math.sin(q) * RZ * 0.93))
        ln, r = random.uniform(0.3, 1.25), random.uniform(0.004, 0.011)
        path, lean = [p], np.array((-math.cos(q), 0, -math.sin(q))) * 0.3
        for _ in range(14):
            lean = lean * 0.78 + np.array((random.uniform(-0.4, 0.4), 0, random.uniform(-0.4, 0.4)))
            path.append(path[-1] + unit(lean * 0.6 - Y) * ln / 14)
        a.tone = random.uniform(0.35, 0.85)
        a.tube(path, [lerp(r, 0.001, (k / 14) ** 0.7) for k in range(15)], 5, "bark", 0.2)
        for k in range(3, 14, 2):      # hair, in tufts
            for _ in range(2):
                e = path[k] + np.array((random.gauss(0, 0.05), -random.uniform(0.06, 0.24), random.gauss(0, 0.05)))
                a.tube([path[k], (path[k] + e) * 0.5 + np.array((random.gauss(0, 0.015), 0, random.gauss(0, 0.015))), e], [0.0012, 0.0009, 0.0004], 3, "bark", 0.1, caps=False)
    a.tone = 0.5
    a.shade(0.22, 18, None).object()

if wanted("crumbs"):      # under it
    a = Part("crumbs")
    for i in range(70):
        q, r = random.random() * math.tau, 0.6 * abs(random.gauss(0.0, 0.62))
        s = lerp(0.012, 0.16, random.random() ** 3.0)
        a.tone = random.uniform(0.35, 0.7)
        a.chunk((math.cos(q) * r, s * 0.13, math.sin(q) * r), (s * 1.3, s * 0.3, s), "plaster", 0.3, 12)
    for i in range(9):
        q, r, w = random.random() * math.tau, random.uniform(0.0, 0.45), random.random() * math.tau
        ln = random.uniform(0.12, 0.5)
        c = np.array((math.cos(q) * r, 0.012 + 0.008 * i, math.sin(q) * r))
        d = np.array((math.cos(w), random.uniform(-0.02, 0.05), math.sin(w))) * ln * 0.5
        a.tone = random.uniform(0.3, 0.7)
        a.beam(c - d, c + d, 0.029, 0.0065, "lath", 0.3, 0.02)
    a.shade(0.12, 16, 0.0).object()

if wanted("roots"):      # down a wall (z = 0, the wall behind): about 1.5 wide, from y = 0 to -2.6
    a = Part("roots")
    def creep(x, y, ln, r, q, depth):
        path, n = [], max(int(ln / 0.1), 4)
        for k in range(n + 1):
            path.append(np.array((x, y, r * 0.55 + 0.004 + 0.016 * max(fbm(x, y, 3.0, 4.0), 0.0))))
            if depth and k > 1 and random.random() < 0.22:
                creep(x, y, ln * random.uniform(0.2, 0.5) * (1 - k / n + 0.2), r * (1 - 0.6 * k / n) * 0.6, q + random.choice((-1, 1)) * random.uniform(0.5, 1.0), depth - 1)
            q = q * 0.9 + random.uniform(-0.38, 0.38)
            x, y = x + math.sin(q) * ln / n, y - math.cos(q) * ln / n
        a.tone = random.uniform(0.3, 0.75)
        if r > 0.006:
            a.limb(path, r, r * 0.3, 6, "bark", 0.4, ("taper", "taper"), "heart", 0.8, 0.4)
        else:
            a.tube(path, [lerp(r, 0.001, (k / n) ** 1.2) for k in range(n + 1)], 3, "bark", 0.3)
    for i in range(6):
        creep(random.uniform(-0.45, 0.45), 0.0, random.uniform(1.2, 2.6), random.uniform(0.008, 0.02), random.uniform(-0.4, 0.4), 2)
    for p in a.v:
        p[2] = max(p[2], 0.001)
    a.shade(0.1, 14, None).object()

if wanted("trail"):      # bare boards: the way in from the door, walked every night. g fades it out at the edges
    a = Part("trail")
    way = curve([(3.0, 0, 5.45), (2.92, 0, 4.7), (2.62, 0, 3.8), (2.25, 0, 3.0), (1.9, 0, 2.4), (1.5, 0, 1.9)], 40)
    def tread(s, t):
        k = int(round(t * 40))
        d = unit(way[min(k + 1, 40)] - way[max(k - 1, 0)])
        w = 0.46 + 0.12 * fbm(t * 6.0, 0.0, 0.0, 1.0)
        p = way[k] + np.array((-d[2], 0, d[0])) * (s - 0.5) * 2.0 * w
        return (p[0], 0.0045, p[2]), (p[0], p[2]), (1.0 - abs(s - 0.5) * 2.0) * smooth(1.0, 0.86, t) * smooth(-0.04, 0.05, t), 0.0
    a.sheet(10, 40, tread, "trail")
    a.object()

if wanted("moss"):      # where the rain lands. TODO: lay the GREEN specialist's cushions here when they arrive
    a = Part("moss")
    def cushion(s, t):
        x, z = (s - 0.5) * 2.3, (t - 0.5) * 1.9
        r = math.hypot(x / 1.05, z / 0.85) * (1.0 + 0.3 * fbm(x, 1.0, z, 1.6))
        clump = max(0.0, fbm(x, 3.0, z, 3.4)) * 0.06 + max(0.0, fbm(x, 7.0, z, 9.0)) * 0.024 + max(0.0, fbm(x, 9.0, z, 26.0)) * 0.006
        return (3.3 + x, 0.004 + clump * smooth(1.05, 0.5, r), 2.75 + z), (x, z), smooth(0.3, 1.0, r) * 0.95 + 0.35 * max(0.0, -fbm(x, 3.0, z, 3.4)), 0.0
    a.sheet(64, 52, cushion, "moss")
    a.shade(0.06, 14, 0.0).object()

if OUT:
    preview(OUT, LOOK, None, ((0.5, -0.6), (0.2, -0.9)) if "crack" in LOOK else ((0.6, 0.6),), (960, 720))
else:
    export(ARGS[0])
