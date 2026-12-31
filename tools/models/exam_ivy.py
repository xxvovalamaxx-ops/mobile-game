"""The exam room's ivy: the corridor's plant (corridor_ivy.py), grown in another room.

    python tools/models/exam_ivy.py

It came in where the bricks fell out of the wall, with the rain, and has never seen much light
since: thick round the hole, thin and long-stemmed a metre from it. It has let itself down on the
couch and the lamp, crept into the bare laths, and died back along the far end of the wall.
Writes assets/models/own/exam/ivy.tres (leaves) and ivy.glb (stems); src/world/dress_exam.gd draws
them with the corridor's leaf.
"""
import math
import os

import numpy as np

import corridor_ivy as ivy

OUT = os.path.join(ivy.ROOT, "assets", "models", "own", "exam")
WEST, EAST, NORTH, SOUTH, TOP = 0.112, 5.89, -0.79, 4.49, 2.985
rng = ivy.rng = np.random.default_rng(1966)


def box(x0, x1, y0, y1, z0, z1):
    return (x0, y0, z0), (x1, y1, z1)


solids = np.array([
    box(-0.3, 6.3, -0.4, 0.0, -1.2, 4.9), box(-0.3, 6.3, TOP, 3.4, -1.2, 4.9),
    box(-0.3, WEST, 0, 3, -1.2, 4.9), box(EAST, 6.3, 0, 3, -1.2, 4.9), box(-0.3, 6.3, 0, 3, -1.2, NORTH), box(-0.3, 6.3, 0, 3, SOUTH, 4.9),
    box(0.12, 0.98, 0.0, 0.075, -0.8, 0.0),                # the heap in the corner
    box(0.93, 1.56, 0.62, 0.90, 0.67, 1.29),               # the couch: its raised head, then the rest of it
    box(1.56, 2.83, 0.55, 0.665, 0.67, 1.29),
], float)
ivy.LO, ivy.HI = solids[:, 0], solids[:, 1]
ivy.LENGTH, ivy.NORTH, ivy.SOUTH, ivy.TOP = (WEST, EAST), -0.8, 4.5, TOP
ivy.OPENINGS, ivy.HOLES = [], []
HOLE = np.array([0.1, 2.42, -0.42])
ivy.LIGHTS = [((0.35, 2.42, -0.42), 2.2), ((4.0, 1.4, 4.4), 0.25)]
ivy.CORNER = np.array([-0.3, -0.1, -1.2])
ivy.ROOM = (6.8, 3.6, 6.4)
ivy.crowd = np.zeros([int(v / ivy.GRID) for v in ivy.ROOM], np.float32)
BEDS = [
    # round the hole, spilling in over its sill
    ((0.13, 2.40, -0.38), (0.06, 0.42, 0.40), 1.00, 0.40, (0.20, 0.95)),
    # up under the ceiling, both ways from the corner
    ((0.62, 2.86, -0.74), (0.55, 0.18, 0.10), 0.95, 0.42, (0.25, 1.25)),
    ((0.16, 2.88, 0.30), (0.10, 0.14, 0.50), 0.75, 0.34, (0.15, 0.80)),
    ((1.55, 2.90, -0.76), (0.55, 0.10, 0.08), 0.45, 0.22, (0.08, 0.45)),
    # in among the laths
    ((0.80, 2.97, -0.15), (0.40, 0.04, 0.35), 0.60, 0.50, (0.15, 0.70)),
    # what is left of it down the corner, and over the heap
    ((0.30, 1.40, -0.74), (0.22, 0.60, 0.08), 0.55, 0.20, (0.08, 0.30)),
    ((0.42, 0.10, -0.42), (0.42, 0.08, 0.32), 0.50, 0.00, (0.0, 0.0)),
    # over the head of the couch
    ((1.12, 0.92, 0.88), (0.18, 0.05, 0.20), 0.50, 0.35, (0.10, 0.45)),
]
ivy.BEDS = BEDS
ivy.BED_C, ivy.BED_R, ivy.BED_A = (np.array([b[k] for b in BEDS]) for k in range(3))
LAMP = np.array([1.62, 1.90, 0.71])


def drop(p, out, length, lush=1.0, clear=None, dead=False):
    """One shoot let down from `p`, leaving the wall in the direction `out`."""
    p = np.array(p, float)
    dist, n = ivy.surface(p)
    if dist < 0.012:
        p = p + n * (0.012 - dist)
    ivy.hang(p, np.array(out, float) + rng.normal(0, 0.25, 3) * (1, 0, 1), n, length, rng.uniform(0.0015, 0.0024), rng.uniform(0, math.tau), lush, 1.0, rng.uniform(0.012, 0.09) if clear is None else clear, dead)


def grow():
    # Old wood: in through the hole, then up, along under the ceiling, and down the corner to the floor.
    for turn, length in (((0.0, 1.0, 0.3), 1.4), ((0.0, 1.0, -0.5), 1.8), ((0.0, 0.4, 1.0), 1.6), ((0.0, -1.0, -0.6), 2.4), ((0.0, -1.0, -0.2), 2.2)):
        s = ivy.creep(HOLE + (0.02, rng.normal(0, 0.08), rng.normal(0, 0.08)), turn, length, rng.uniform(0.0034, 0.0062), 0, 0.12 if turn[1] >= 0 else -0.35, 0.25, "climb")
        s.wood = 1.0
    for x, z, count in ((0.16, -0.70, 3), (0.85, -0.77, 3), (0.13, 0.35, 2), (2.05, -0.775, 1)):
        for _ in range(count):
            s = ivy.creep([x + rng.normal(0, 0.04), 0.03, z + rng.normal(0, 0.03)], [0, 1, 0], rng.uniform(1.6, 3.3), rng.uniform(0.0022, 0.0050), 0, 0.42, 0.0, "climb")
            s.wood = 1.0
    for x, z, count in ((0.30, -0.77, 4), (0.125, 0.0, 3), (1.25, -0.775, 3)):
        for _ in range(count):
            ivy.creep([x + rng.normal(0, 0.06) * (z < -0.5), 0.03, z + rng.normal(0, 0.06) * (x < 0.2)], [0, 1, 0], rng.uniform(0.4, 1.5), rng.uniform(0.0015, 0.0022), 0, 0.40, 0.0, "young")
    for c, r, strength, _, _ in BEDS:
        room = (r[0] * r[2] + r[0] * r[1] + r[1] * r[2]) * 9.0
        for _ in range(int(2 + room * strength * 3.6)):
            p = np.clip(np.array(c) + rng.normal(0, 0.55, 3) * r, (WEST + 0.01, 0.01, NORTH + 0.01), (EAST - 0.01, TOP - 0.01, SOUTH - 0.01))
            dist, n = ivy.surface(p)
            if dist <= 0.35:
                p = p + n * (0.012 - dist)
            if ivy.surface(p)[0] < 0.002:
                continue
            a = rng.uniform(0, math.tau)
            ivy.creep(p, [math.cos(a), 0.2, math.sin(a)], rng.uniform(0.30, 0.85) * (0.5 + 0.5 * strength), rng.uniform(0.0017, 0.0030), 0, 0.0)
    # The curtain from the corner, longest where the water runs.
    for i in range(26):
        x = 0.16 + 1.5 * ((i + rng.random()) / 26) ** 1.4
        drop((x, TOP - rng.uniform(0.02, 0.2), NORTH + rng.uniform(0.01, 0.07)), (0, 0.1, 0.6), 0.16 + 1.35 * math.exp(-((x - 0.45) / 0.45) ** 2) * rng.uniform(0.25, 1.0))
    for i in range(16):
        z = -0.7 + 1.2 * ((i + rng.random()) / 16) ** 1.3
        drop((WEST + rng.uniform(0.01, 0.06), TOP - rng.uniform(0.02, 0.2), z), (0.6, 0.1, 0), 0.15 + 0.85 * math.exp(-((z + 0.2) / 0.4) ** 2) * rng.uniform(0.25, 1.0))
    # Out of the bare laths, over the couch.
    for _ in range(15):
        drop((rng.uniform(0.35, 1.45), TOP - 0.004, rng.uniform(-0.55, 0.45)), (rng.normal(0, 0.4), -0.3, rng.normal(0, 0.4)), rng.uniform(0.2, 1.15), 0.9, 0.02)
    # Long bare runners slung to the lamp's arm, and on to the couch.
    for a, b, slack, thick in (((0.55, 2.96, 0.05), LAMP + (-0.10, 0.02, -0.12), 1.10, 0.0030), ((0.95, 2.97, 0.30), LAMP + (0.0, 0.03, 0.0), 1.16, 0.0024), (LAMP + (-0.32, 0.0, -0.25), (1.05, 0.93, 0.85), 1.08, 0.0022), ((0.20, 2.75, 0.55), (0.98, 0.93, 1.05), 1.12, 0.0026)):
        ivy.catenary(np.array(a), np.array(b), slack, thick)
    for p, length in ((LAMP + (0.02, 0.0, 0.01), 0.42), (LAMP + (-0.12, 0.0, -0.1), 0.30), (LAMP + (-0.2, -0.02, -0.14), 0.22)):
        ivy.hang(np.array(p), [rng.normal(0, 0.4), -0.2, rng.normal(0, 0.4)], np.array([0.0, -1.0, 0.0]), length, 0.0018, rng.uniform(0, math.tau), 1.0, 1.0, 0.02)
    # Last years' shoots, dead, still hanging.
    for x, z, length in ((1.1, -0.72, 0.9), (1.9, -0.75, 0.6), (0.16, 0.8, 0.7), (1.3, 0.2, 0.8), (2.3, -0.74, 0.4)):
        drop((x, TOP - 0.05, z), (0.1, -0.2, 0.2), length, 1.0, 0.02, True)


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
