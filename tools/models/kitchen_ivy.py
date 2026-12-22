"""The kitchen's ivy: the corridor's plant (corridor_ivy.py), grown in another room.

    python tools/models/kitchen_ivy.py

It came in by the window, filled the corner over the pipe where the ceiling sweats, and
hangs from there down the partition, over the far wall and across the end of the worktop.
Writes assets/models/own/kitchen/ivy.tres (leaves) and ivy.glb (stems); src/world/kitchen_ivy.gd
draws them with the corridor's leaf.
"""
import math
import os

import numpy as np

import corridor_ivy as ivy

OUT = os.path.join(ivy.ROOT, "assets", "models", "own", "kitchen")
WEST, EAST, DOOR, FAR, TOP = 9.1, 13.337, 8.115, 13.885, 2.985   # faces of the room, its plaster included
rng = ivy.rng = np.random.default_rng(2207)


def box(x0, x1, y0, y1, z0, z1):
    return (x0, y0, z0), (x1, y1, z1)


solids = np.array([
    box(8.8, 16.0, -0.4, 0.0, 7.8, 14.2), box(8.8, 16.0, TOP, 3.4, 7.8, 14.2),
    box(8.8, WEST, 0, 3, 7.8, 14.2), box(8.8, 16.0, 0, 3, 7.8, DOOR), box(8.8, 16.0, 0, 3, FAR, 14.2),
    box(EAST, 13.46, 0, 3, 8.0, 12.3), box(EAST, 13.46, 2.1, 3, 12.2, 13.5), box(EAST, 13.46, 0, 3, 13.4, 14.0),
    box(13.045, 13.35, 1.49, 2.21, 8.2, 10.31),          # wall cupboards
    box(12.735, 13.35, 0.0, 0.925, 8.2, 11.19),          # units, worktop
    box(13.31, 13.35, 0.92, 1.05, 8.2, 11.19),           # kerb
    box(12.72, 13.35, 0.0, 0.905, 11.27, 11.87),         # cooker
    box(13.2, 13.28, 2.68, 2.76, 8.1, 13.9),             # pipe
    box(10.42, 12.28, 1.13, 2.45, 13.80, 13.9),          # boards over the window
], float)
ivy.LO, ivy.HI = solids[:, 0], solids[:, 1]
ivy.LENGTH, ivy.NORTH, ivy.SOUTH, ivy.TOP = (WEST, 15.9), 8.1, 13.9, TOP
ivy.OPENINGS, ivy.HOLES = [], []
ivy.LIGHTS = [((11.35, 1.8, 13.7), 1.6), ((14.35, 1.8, 13.6), 0.5), ((11.5, 1.4, 8.2), 0.5)]
ivy.in_doorway = lambda p: abs(p[0] - 13.4) < 0.3 and 12.34 < p[2] < 13.36 and p[1] < 1.75
ivy.CORNER = np.array([8.7, -0.1, 7.7])
ivy.ROOM = (7.4, 3.6, 6.6)
ivy.crowd = np.zeros([int(v / ivy.GRID) for v in ivy.ROOM], np.float32)
BEDS = [
    # over the pipe, thickest in the far corner
    ((13.24, 2.84, 13.10), (0.14, 0.18, 0.75), 1.00, 0.44, (0.30, 1.35)),
    ((13.24, 2.84, 11.60), (0.14, 0.16, 0.75), 0.90, 0.38, (0.25, 1.20)),
    ((13.24, 2.86, 10.20), (0.14, 0.12, 0.60), 0.50, 0.22, (0.10, 0.45)),
    # along the head of the far wall, and round the window
    ((12.75, 2.86, 13.82), (0.55, 0.16, 0.12), 1.00, 0.42, (0.30, 1.40)),
    ((11.50, 2.78, 13.82), (0.80, 0.20, 0.12), 0.75, 0.32, (0.15, 0.80)),
    ((12.36, 1.95, 13.84), (0.12, 0.60, 0.08), 0.85, 0.22, (0.10, 0.50)),
    ((10.36, 1.75, 13.84), (0.12, 0.65, 0.08), 0.60, 0.15, (0.08, 0.35)),
    # beside the wall cupboards, and over the end of the worktop
    ((13.32, 1.75, 10.55), (0.06, 0.45, 0.22), 0.80, 0.30, (0.12, 0.50)),
    ((13.28, 1.08, 10.85), (0.08, 0.08, 0.26), 0.70, 0.20, (0.10, 0.25)),
    ((12.80, 0.95, 10.95), (0.14, 0.05, 0.16), 0.60, 0.40, (0.15, 0.62)),
    # a little over the door
    ((11.40, 2.88, 8.16), (0.70, 0.10, 0.10), 0.35, 0.18, (0.06, 0.30)),
]
ivy.BEDS = BEDS
ivy.BED_C, ivy.BED_R, ivy.BED_A = (np.array([b[k] for b in BEDS]) for k in range(3))
UP = ivy.UP


def drop(p, out, length, lush=1.0, clear=None):
    """One shoot let down from `p`, leaving the wall in the direction `out`."""
    p = np.array(p, float)
    dist, n = ivy.surface(p)
    if dist < 0.012:
        p = p + n * (0.012 - dist)
    ivy.hang(p, np.array(out, float) + rng.normal(0, 0.25, 3) * (1, 0, 1), n, length, rng.uniform(0.0015, 0.0024), rng.uniform(0, math.tau), lush, 1.0, rng.uniform(0.012, 0.11) if clear is None else clear)


def grow():
    # Old wood: up the corner behind the cooker, and up beside the window from the floor.
    for x, z, count in [(13.30, 12.05, 3), (13.28, 13.82, 3), (12.40, 13.86, 3), (10.32, 13.86, 2)]:
        for _ in range(count):
            s = ivy.creep([x + rng.normal(0, 0.02), 0.0, z + rng.normal(0, 0.03)], [0, 1, 0], rng.uniform(2.7, 3.6), rng.uniform(0.0028, 0.0060), 0, 0.42, 0.0, "climb")
            s.wood = 1.0
    for x, z, count in [(13.31, 12.10, 4), (12.44, 13.86, 6), (10.30, 13.86, 4), (13.31, 13.70, 4)]:
        for _ in range(count):
            ivy.creep([x + rng.normal(0, 0.05) * (z > 13), 0.02, z + rng.normal(0, 0.05) * (x > 13)], [0, 1, 0], rng.uniform(0.6, 2.4), rng.uniform(0.0016, 0.0024), 0, 0.40, 0.0, "young")
    for c, r, strength, _, _ in BEDS:
        room = (r[0] * r[2] + r[0] * r[1] + r[1] * r[2]) * 9.0
        for _ in range(int(2 + room * strength * 3.4)):
            p = np.clip(np.array(c) + rng.normal(0, 0.55, 3) * r, (WEST + 0.02, 0.01, DOOR + 0.01), (EAST - 0.01, TOP - 0.01, FAR - 0.01))
            dist, n = ivy.surface(p)
            if dist <= 0.35:
                p = p + n * (0.012 - dist)
            if ivy.surface(p)[0] < 0.002:
                continue
            a = rng.uniform(0, math.tau)
            ivy.creep(p, [math.cos(a), 0.2, math.sin(a)], rng.uniform(0.35, 0.95) * (0.5 + 0.5 * strength), rng.uniform(0.0018, 0.0032), 0, 0.0)
    # The curtains: down the partition past the cupboards, thickest over the opening's shoulder ...
    for i in range(36):
        z = 10.45 + 3.35 * (i + rng.random()) / 36
        full = math.exp(-((z - 12.2) / 0.9) ** 2)
        drop((rng.uniform(13.16, 13.33), TOP - rng.uniform(0.02, 0.22), z), (-0.6, 0.1, 0), 0.22 + (1.45 - 0.22) * full * rng.uniform(0.3, 1.0))
    # ... and over the far wall, one layer on another, longest by the corner.
    for i in range(34):
        x = 10.6 + 2.7 * (i + rng.random()) / 34
        full = math.exp(-((x - 12.85) / 0.85) ** 2)
        drop((x, TOP - rng.uniform(0.02, 0.2), FAR - rng.uniform(0.01, 0.06)), (0, 0.1, -0.6), 0.18 + 1.45 * full * rng.uniform(0.3, 1.0))
    # From under the cupboards and off the edge of the worktop.
    for z in (10.36, 10.42, 10.5, 10.62):
        drop((13.325, rng.uniform(1.9, 2.3), z), (-0.3, 0, 0), rng.uniform(0.5, 1.0), 1.0, 0.02)
    for z in (10.82, 10.9, 10.97, 11.06):
        drop((12.725, 0.93, z), (-0.6, 0.2, 0), rng.uniform(0.25, 0.66), 1.0, 0.03)
    # The thread that crosses the tiles beside the tap, as somebody once photographed it.
    for a, b, slack in [((13.325, 1.47, 9.72), (13.27, 1.06, 10.42), 1.22), ((13.325, 1.30, 10.52), (13.27, 1.05, 10.02), 1.18), ((13.26, 1.06, 10.42), (12.98, 0.945, 10.86), 1.10)]:
        ivy.catenary(a, b, slack, 0.0019).kind = "young"
    for a, b, slack, thick in [((13.24, 2.70, 11.3), (13.32, 2.25, 10.4), 1.35, 0.0032), ((13.2, 2.9, 12.6), (12.5, 2.88, 13.84), 1.25, 0.0036), ((12.2, 2.9, 13.82), (10.9, 2.72, 13.84), 1.12, 0.0030)]:
        ivy.catenary(a, b, slack, thick)
    for x, y, z, length in [(13.2, 2.9, 11.9, 0.7), (12.6, 2.92, 13.8, 0.8), (13.2, 2.9, 10.6, 0.5)]:
        p = np.array([x, y, z])
        dist, n = ivy.surface(p)
        ivy.hang(p + n * max(0.008 - dist, 0), [rng.normal(0, 0.4), -0.2, rng.normal(0, 0.4)], n, length, rng.uniform(0.0016, 0.0024), rng.uniform(0, math.tau), dead=True)


grow()
ivy.put_leaves()
ivy.shade_leaves()
# Stems: knots and hair roots only on the ones thick enough or low enough to look at.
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
