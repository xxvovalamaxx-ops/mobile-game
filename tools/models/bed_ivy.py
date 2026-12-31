"""The bedroom's ivy: the corridor's plant (corridor_ivy.py), grown in the flat.

    python tools/models/bed_ivy.py

One way in: a corner of the window where the putty went. It went round the frame, and dried.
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
BEDS = [      # it came in where the putty went, went once round the glass, and died there one dry summer
    ((13.86, 1.35, -0.745), (0.10, 0.80, 0.05), 0.60, 0.16, (0.05, 0.22)),
    ((13.00, 2.44, -0.735), (0.85, 0.09, 0.06), 0.60, 0.18, (0.06, 0.30)),
    ((12.14, 1.65, -0.745), (0.10, 0.70, 0.05), 0.50, 0.14, (0.04, 0.20)),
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
    for x, count in [(13.86, 4), (12.14, 3)]:      # old wood, up both sides
        for _ in range(count):
            s = ivy.creep([x + rng.normal(0, 0.03), 0.60, -0.76], [0, 1, 0], rng.uniform(1.6, 2.6), rng.uniform(0.0022, 0.0044), 0, 0.40, 0.0, "climb")
            s.wood = 1.0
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
    for i in range(11):      # bare shoots over the glass
        x = 12.35 + 1.30 * (i + rng.random()) / 11
        drop((x, 2.36 + rng.uniform(-0.04, 0.05), NORTH + rng.uniform(0.03, 0.06)), (rng.normal(0, 0.3), 0.1, 0.5), 0.12 + 1.0 * rng.random() ** 1.7 * (0.35 + 0.65 * abs(x - 13.0) / 0.65), 0.55)
    for x, y, length in [(13.72, 2.2, 0.8), (12.28, 2.1, 0.7), (13.6, 1.9, 0.9), (12.5, 2.3, 0.5), (13.9, 1.2, 0.5)]:
        p = np.array([x, y, -0.72])
        dist, n = ivy.surface(p)
        ivy.hang(p + n * max(0.008 - dist, 0), [rng.normal(0, 0.5), -0.2, rng.normal(0, 0.3)], n, length, rng.uniform(0.0014, 0.0022), rng.uniform(0, math.tau), dead=True)


ivy.CHUNK = 4.0      # x 12 to 16: the whole plant is one clump, and one set of draws
grow()
ivy.put_leaves()
# Every leaf that is left is brown, curled, and smaller than it was; most have dropped.
ivy.leaves = [l for l in ivy.leaves if rng.random() < 0.85]
for l in ivy.leaves:
    l["kind"], l["young"] = 6 if rng.random() < 0.7 else 7, 0.0
    l["size"] *= rng.uniform(0.55, 0.85)
    l["tone"] = float(np.clip(l["tone"] * 0.75, 0.4, 1.0))
ivy.shade_leaves()
parts = {}
for s in ivy.strands:
    if len(s.pts) > 2:
        pts = ivy.weathered(np.array(s.pts), s)
        key = int(np.clip(pts[:, 0].mean() // ivy.CHUNK, 0, 7))
        fine = s.thick > 0.0036
        ivy.tube(parts, s, pts, not fine, "near_%d" % key)
        ivy.tube(parts, s, pts, True, "far_%d" % key)
ivy.write_glb(os.path.join(OUT, "ivy.glb"), parts)
print("leaves", len(ivy.leaves), "strands", len(ivy.strands), ivy.write_leaves(os.path.join(OUT, "ivy.tres")))
