"""The bedroom's ivy: the corridor's plant (corridor_ivy.py), grown in the flat.

    python tools/models/bed_ivy.py

Two ways in: a corner of the window where the putty went, and the hole over the north-east
corner. It keeps to where there is water. None near the small bed, none near the door.
Grown as if the floor were at 0; DressFlatBed lifts it to the upper storey.
Writes assets/models/own/bedroom/ivy.tres (leaves) and ivy.glb (stems).
"""
import math
import os

import numpy as np

import corridor_ivy as ivy

OUT = os.path.join(ivy.ROOT, "assets", "models", "own", "bedroom")
WEST, EAST, NORTH, SOUTH, TOP = 10.118, 15.882, -0.782, 4.482, 2.978      # faces of the room, its plaster included
rng = ivy.rng = np.random.default_rng(1319)


def box(x0, x1, y0, y1, z0, z1):
    return (x0, y0, z0), (x1, y1, z1)


solids = np.array([
    box(9.7, 16.3, -0.4, 0.0, -1.2, 4.9), box(9.7, 16.3, TOP, 3.5, -1.2, 4.9),
    box(9.7, WEST, 0, 3, -1.2, 4.9), box(EAST, 16.3, 0, 3, -1.2, 4.9), box(9.7, 16.3, 0, 3, -1.2, NORTH), box(9.7, 16.3, 0, 3, SOUTH, 4.9),
    box(12.16, 13.84, 0.566, 0.592, -0.8, -0.60),        # the window board
    box(12.42, 13.58, 0.1, 0.56, -0.77, -0.64),          # the radiator under it
    box(15.24, 15.9, 0.0, 2.11, 0.26, 1.90),             # the wardrobe
], float)
ivy.LO, ivy.HI = solids[:, 0], solids[:, 1]
ivy.LENGTH, ivy.NORTH, ivy.SOUTH, ivy.TOP = (WEST, EAST), NORTH, SOUTH, TOP
ivy.OPENINGS, ivy.HOLES = [], []
ivy.LIGHTS = [((13.0, 1.5, -0.6), 1.5), ((15.4, 2.95, -0.3), 1.6)]
ivy.in_doorway = lambda p: p[2] > 2.2 or p[0] < 12.2
ivy.CORNER = np.array([9.6, -0.1, -1.3])
ivy.ROOM = (6.8, 3.6, 6.4)
ivy.crowd = np.zeros([int(v / ivy.GRID) for v in ivy.ROOM], np.float32)
BEDS = [
    # up the right side of the window and over its head
    ((13.80, 1.25, -0.74), (0.14, 0.75, 0.07), 0.95, 0.26, (0.10, 0.45)),
    ((13.45, 2.38, -0.73), (0.55, 0.13, 0.08), 0.95, 0.30, (0.12, 0.60)),
    # from the hole: along the top of the north wall, and down the corner
    ((14.85, 2.70, -0.72), (0.65, 0.22, 0.09), 1.00, 0.40, (0.20, 1.10)),
    ((15.70, 2.10, -0.66), (0.20, 0.75, 0.14), 1.00, 0.36, (0.15, 0.80)),
    ((15.55, 0.55, -0.70), (0.32, 0.50, 0.10), 0.55, 0.20, (0.05, 0.25)),
    # and out over the top of the wardrobe
    ((15.60, 2.16, 0.55), (0.25, 0.07, 0.30), 0.70, 0.20, (0.10, 0.50)),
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


def grow():
    for x, z, count in [(13.83, -0.76, 3), (15.80, -0.74, 5)]:      # old wood
        for _ in range(count):
            s = ivy.creep([x + rng.normal(0, 0.04), 0.60 if x < 14 else 0.0, z], [0, 1, 0], rng.uniform(1.4, 3.0), rng.uniform(0.0028, 0.0062), 0, 0.42, 0.0, "climb")
            s.wood = 1.0
    for x, z, count in [(13.8, -0.76, 5), (15.6, -0.76, 8)]:
        for _ in range(count):
            ivy.creep([x + rng.normal(0, 0.12), 0.61 if x < 14 else 0.02, z], [0, 1, 0], rng.uniform(0.6, 2.0), rng.uniform(0.0016, 0.0024), 0, 0.40, 0.0, "young")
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
    for i in range(15):      # over the window
        x = 12.95 + 0.95 * (i + rng.random()) / 15
        drop((x, 2.40 + rng.uniform(-0.04, 0.05), NORTH + rng.uniform(0.02, 0.06)), (0, 0.1, 0.6), 0.10 + 0.75 * rng.random() ** 1.8 * (0.35 + 0.65 * (x > 13.4)))
    for i in range(20):      # out of the hole, down the wet wall
        x = 14.35 + 1.45 * (i + rng.random()) / 20
        drop((x, TOP - rng.uniform(0.02, 0.2), NORTH + rng.uniform(0.01, 0.08)), (0, 0.1, 0.6), 0.18 + 1.25 * math.exp(-((x - 15.0) / 0.5) ** 2) * rng.uniform(0.3, 1.0))
    for i in range(12):      # and straight down from its edge
        x, z = 14.5 + 1.2 * rng.random(), -0.5 + 0.85 * rng.random()
        drop((x, TOP - 0.02, z), (rng.normal(0, 0.3), -0.4, rng.normal(0, 0.3)), 0.15 + 1.0 * rng.random() ** 2.0, 0.9, 0.0)
    for x, y, z, length in [(14.6, 2.95, 0.2, 0.7), (13.75, 2.3, -0.7, 0.5), (15.3, 2.2, 0.35, 0.4)]:
        p = np.array([x, y, z])
        dist, n = ivy.surface(p)
        ivy.hang(p + n * max(0.008 - dist, 0), [rng.normal(0, 0.4), -0.2, rng.normal(0, 0.4)], n, length, rng.uniform(0.0016, 0.0024), rng.uniform(0, math.tau), dead=True)


ivy.CHUNK = 4.0      # x 12 to 16: the whole plant is one clump, and one set of draws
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
