"""The ward's ivy: the corridor's plant (corridor_ivy.py), grown in a room upstairs.

    python tools/models/ward_ivy.py

It has two ways in: under the boards of the window, and by the crack in the roof, where it
follows the wet along the ceiling and down the north wall behind the first bed. Nowhere else.
Grown as if the floor were at 0; HeroWard lifts it to the upper storey.
Writes assets/models/own/ward/ivy.tres (leaves) and ivy.glb (stems).
"""
import math
import os

import numpy as np

import corridor_ivy as ivy

OUT = os.path.join(ivy.ROOT, "assets", "models", "own", "ward")
WEST, EAST, NORTH, SOUTH, TOP = 0.118, 5.882, -0.782, 4.482, 2.978      # faces of the room, its plaster included
rng = ivy.rng = np.random.default_rng(3307)


def box(x0, x1, y0, y1, z0, z1):
    return (x0, y0, z0), (x1, y1, z1)


solids = np.array([
    box(-0.3, 6.3, -0.4, 0.0, -1.2, 4.9), box(-0.3, 6.3, TOP, 3.5, -1.2, 4.9),
    box(-0.3, WEST, 0, 3, -1.2, 4.9), box(EAST, 6.3, 0, 3, -1.2, 4.9), box(-0.3, 6.3, 0, 3, -1.2, NORTH), box(-0.3, 6.3, 0, 3, SOUTH, 4.9),
    box(0.1, 0.165, 0.84, 2.16, 0.58, 2.02),             # boards over the window
    box(5.72, 5.86, 0.0, 1.2, -0.4, 0.5),                # the first bed's head
], float)
ivy.LO, ivy.HI = solids[:, 0], solids[:, 1]
ivy.LENGTH, ivy.NORTH, ivy.SOUTH, ivy.TOP = (WEST, EAST), NORTH, SOUTH, TOP
ivy.OPENINGS, ivy.HOLES = [], []
ivy.LIGHTS = [((0.4, 1.5, 1.3), 1.4), ((3.3, 2.9, 1.9), 1.8)]
ivy.in_doorway = lambda p: 2.3 < p[0] < 3.7 and p[2] > 3.6 and p[1] < 2.2
ivy.CORNER = np.array([-0.4, -0.1, -1.3])
ivy.ROOM = (6.8, 3.6, 6.4)
ivy.crowd = np.zeros([int(v / ivy.GRID) for v in ivy.ROOM], np.float32)
BEDS = [
    # over the window's head, and down its south side to the floor
    ((0.17, 2.28, 1.50), (0.10, 0.14, 0.70), 0.95, 0.34, (0.15, 0.80)),
    ((0.17, 1.55, 2.12), (0.10, 0.65, 0.16), 1.00, 0.24, (0.10, 0.45)),
    ((0.20, 0.45, 2.20), (0.10, 0.45, 0.20), 0.60, 0.18, (0.05, 0.20)),
    # round the crack, and along the wet to the wall
    ((3.05, 2.90, 1.55), (0.60, 0.08, 0.30), 0.55, 0.22, (0.15, 0.80)),
    ((4.05, 2.90, 0.70), (0.35, 0.08, 0.60), 0.70, 0.26, (0.15, 0.70)),
    # down the wall behind the first bed
    ((4.55, 2.75, -0.72), (0.55, 0.22, 0.10), 1.00, 0.40, (0.25, 1.20)),
    ((4.70, 1.70, -0.75), (0.42, 0.80, 0.06), 0.85, 0.20, (0.10, 0.45)),
    ((5.10, 0.60, -0.75), (0.45, 0.50, 0.06), 0.55, 0.16, (0.05, 0.25)),
]
ivy.BEDS = BEDS
ivy.BED_C, ivy.BED_R, ivy.BED_A = (np.array([b[k] for b in BEDS]) for k in range(3))


def drop(p, out, length, lush=1.0, clear=None):
    """One shoot let down from `p`, leaving the wall in the direction `out`."""
    p = np.array(p, float)
    dist, n = ivy.surface(p)
    if dist < 0.012:
        p = p + n * (0.012 - dist)
    ivy.hang(p, np.array(out, float) + rng.normal(0, 0.25, 3) * (1, 0, 1), n, length, rng.uniform(0.0015, 0.0024), rng.uniform(0, math.tau), lush, 1.0, rng.uniform(0.012, 0.11) if clear is None else clear)


def on_rim(q, grow=0.0):
    """A point on the crack's edge (ward_roof.py): an ellipse turned by 0.25."""
    u, v, a = math.cos(q) * (0.86 + grow), math.sin(q) * (0.44 + grow), 0.25
    return 3.3 + u * math.cos(a) + v * math.sin(a), 1.9 - u * math.sin(a) + v * math.cos(a)


def grow():
    for x, z, count in [(0.13, 2.14, 4), (4.55, -0.77, 4), (4.9, -0.77, 3)]:      # old wood
        for _ in range(count):
            s = ivy.creep([x + rng.normal(0, 0.05) * (z < 0), 0.0, z + rng.normal(0, 0.04) * (z > 0)], [0, 1, 0], rng.uniform(2.4, 3.4), rng.uniform(0.0028, 0.0060), 0, 0.42, 0.0, "climb")
            s.wood = 1.0
    for x, z, count in [(0.13, 2.2, 6), (4.6, -0.77, 8), (5.2, -0.77, 5)]:
        for _ in range(count):
            ivy.creep([x + rng.normal(0, 0.12) * (z < 0), 0.02, z + rng.normal(0, 0.08) * (z > 0)], [0, 1, 0], rng.uniform(0.6, 2.2), rng.uniform(0.0016, 0.0024), 0, 0.40, 0.0, "young")
    for c, r, strength, _, _ in BEDS:
        room = (r[0] * r[2] + r[0] * r[1] + r[1] * r[2]) * 9.0
        for _ in range(int(2 + room * strength * 3.2)):
            p = np.clip(np.array(c) + rng.normal(0, 0.55, 3) * r, (WEST + 0.01, 0.01, NORTH + 0.01), (EAST - 0.01, TOP - 0.01, SOUTH - 0.01))
            dist, n = ivy.surface(p)
            if dist <= 0.35:
                p = p + n * (0.012 - dist)
            if ivy.surface(p)[0] < 0.002:
                continue
            a = rng.uniform(0, math.tau)
            ivy.creep(p, [math.cos(a), 0.2, math.sin(a)], rng.uniform(0.35, 0.95) * (0.5 + 0.5 * strength), rng.uniform(0.0018, 0.0032), 0, 0.0)
    for i in range(20):      # over the window, longest where the boards let it in
        z = 0.62 + 1.55 * (i + rng.random()) / 20
        drop((0.19 + rng.uniform(0, 0.05), 2.26 + rng.uniform(-0.04, 0.06), z), (0.6, 0.1, 0), 0.14 + 0.95 * rng.random() ** 1.8 * (0.45 + 0.55 * (z > 1.5)))
    for i in range(24):      # down the wet wall
        x = 3.95 + 1.35 * (i + rng.random()) / 24
        full = math.exp(-((x - 4.6) / 0.4) ** 2)
        drop((x, TOP - rng.uniform(0.02, 0.2), NORTH + rng.uniform(0.01, 0.06)), (0, 0.1, 0.6), 0.18 + 1.5 * full * rng.uniform(0.3, 1.0))
    for i in range(17):      # through the crack: a few long, most only looking in
        x, z = on_rim(rng.uniform(0, math.tau), 0.03)
        p = np.array([x, TOP - 0.02, z])
        drop(p, (3.3 - x, -0.4, 1.9 - z), 0.15 + 1.25 * rng.random() ** 2.0, 0.9, 0.0)
    for x, z, length in [(3.9, 1.4, 0.8), (2.7, 2.2, 0.55), (0.24, 1.0, 0.5)]:
        p = np.array([x, 2.95 if x > 1 else 2.2, z])
        dist, n = ivy.surface(p)
        ivy.hang(p + n * max(0.008 - dist, 0), [rng.normal(0, 0.4), -0.2, rng.normal(0, 0.4)], n, length, rng.uniform(0.0016, 0.0024), rng.uniform(0, math.tau), dead=True)


grow()
ivy.put_leaves()
ivy.shade_leaves()
parts = {}
for s in ivy.strands:
    if len(s.pts) > 2:
        pts = ivy.weathered(np.array(s.pts), s)
        key = int(np.clip(pts[:, 0].mean() // ivy.CHUNK, 0, 7))
        fine = s.thick > 0.0024 or s.kind == "dead" or pts[:, 1].min() < 1.4
        ivy.tube(parts, s, pts, not fine, "near_%d" % key)
        ivy.tube(parts, s, pts, True, "far_%d" % key)
ivy.write_glb(os.path.join(OUT, "ivy.glb"), parts)
print("leaves", len(ivy.leaves), "strands", len(ivy.strands), ivy.write_leaves(os.path.join(OUT, "ivy.tres")))
