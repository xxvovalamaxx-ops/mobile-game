"""The apartment's ivy: the corridor's plant (corridor_ivy.py), twice over.

    python tools/models/living_ivy.py

One came in through the broken panes of the south-east window, took the wet corner and the bare
laths over it, and hangs back down across the window. The other found the gap beside the balcony's
window, went up its frame to the curtain rail, and half of it has died since.
Grown as if this floor were at 0. Writes assets/models/own/living/ivy.tres (leaves) and ivy.glb
(stems); src/world/hero_living.gd draws them with the corridor's leaf.
"""
import math
import os

import numpy as np

import corridor_ivy as ivy

OUT = os.path.join(ivy.ROOT, "assets", "models", "own", "living")
WEST, EAST, NORTH, SOUTH, TOP = 9.114, 15.886, 8.114, 13.872, 2.98
rng = ivy.rng = np.random.default_rng(1974)


def box(x0, x1, y0, y1, z0, z1):
    return (x0, y0, z0), (x1, y1, z1)


solids = np.array([
    box(8.8, 16.2, -0.4, 0.0, 7.8, 14.2), box(8.8, 16.2, TOP, 3.4, 7.8, 14.2),
    box(8.8, WEST, 0, 3, 7.8, 14.2), box(EAST, 16.2, 0, 3, 7.8, 14.2), box(8.8, 16.2, 0, 3, 7.8, NORTH), box(8.8, 16.2, 0, 3, SOUTH, 14.2),
    box(15.13, 15.9, 0.0, 1.80, 12.90, 13.70),             # the fridge
    box(13.49, 15.21, 0.57, 0.605, 13.66, 13.9),           # the sill
    box(10.52, 11.38, 0.715, 0.755, 13.66, 13.9),          # and the balcony window's
], float)
ivy.LO, ivy.HI = solids[:, 0], solids[:, 1]
ivy.LENGTH, ivy.NORTH, ivy.SOUTH, ivy.TOP = (WEST, EAST), 8.1, 13.9, TOP
ivy.OPENINGS, ivy.HOLES = [], []
ivy.LIGHTS = [((14.35, 1.6, 13.6), 2.2), ((11.35, 1.6, 13.6), 1.2), ((15.6, 1.6, 10.9), 0.9)]
ivy.CORNER = np.array([8.8, -0.1, 7.8])
ivy.ROOM = (7.4, 3.6, 6.6)
ivy.crowd = np.zeros([int(v / ivy.GRID) for v in ivy.ROOM], np.float32)
BEDS = [
    # over the head of the window and into the corner
    ((14.75, 2.52, 13.83), (0.70, 0.16, 0.06), 0.95, 0.40, (0.20, 0.85)),
    ((15.62, 2.55, 13.80), (0.24, 0.38, 0.10), 0.85, 0.36, (0.20, 0.80)),
    ((15.84, 2.62, 13.05), (0.08, 0.26, 0.60), 0.60, 0.30, (0.15, 0.70)),
    # down the right jamb, where the panes are gone
    ((15.18, 1.55, 13.84), (0.12, 0.75, 0.06), 0.60, 0.22, (0.06, 0.30)),
    ((13.52, 1.95, 13.85), (0.10, 0.45, 0.05), 0.35, 0.20, (0.06, 0.25)),
    # in among the laths
    ((15.10, 2.965, 13.25), (0.55, 0.03, 0.45), 0.45, 0.50, (0.12, 0.60)),
    # over the sill
    ((14.45, 0.64, 13.76), (0.55, 0.05, 0.10), 0.50, 0.30, (0.10, 0.45)),
    # beside the balcony's window, and over it
    ((10.50, 1.75, 13.84), (0.07, 0.75, 0.05), 0.55, 0.26, (0.10, 0.45)),
    ((10.85, 2.50, 13.83), (0.45, 0.10, 0.06), 0.55, 0.30, (0.12, 0.55)),
    ((10.95, 0.79, 13.77), (0.30, 0.04, 0.09), 0.40, 0.25, (0.08, 0.35)),
]
ivy.BEDS = BEDS
ivy.BED_C, ivy.BED_R, ivy.BED_A = (np.array([b[k] for b in BEDS]) for k in range(3))
PANES = [(14.10, 1.10), (14.55, 1.75), (13.86, 1.52), (14.52, 2.05)]


def drop(p, out, length, lush=1.0, clear=None, dead=False):
    p = np.array(p, float)
    dist, n = ivy.surface(p)
    if dist < 0.012:
        p = p + n * (0.012 - dist)
    ivy.hang(p, np.array(out, float) + rng.normal(0, 0.25, 3) * (1, 0, 1), n, length, rng.uniform(0.0015, 0.0024), rng.uniform(0, math.tau), lush, 1.0, rng.uniform(0.012, 0.08) if clear is None else clear, dead)


def grow():
    # In by the panes, as thick as a pencil by now; up the frame, along the ceiling, down to the boards.
    for (x, y), turn, length in ((PANES[0], (-0.3, 1.0, 0), 1.9), (PANES[0], (0.6, 0.8, 0), 2.6), (PANES[1], (0.7, 1.0, 0), 2.2), (PANES[1], (1.0, 0.1, 0), 1.7), (PANES[2], (-0.4, 1.0, 0), 1.3), (PANES[3], (0.3, 1.0, 0), 1.8), (PANES[3], (1.0, 0.6, 0), 2.2), (PANES[0], (0.2, -1.0, 0), 1.2)):
        s = ivy.creep(np.array([x, y, SOUTH - 0.012]) + (rng.normal(0, 0.05), rng.normal(0, 0.05), 0), turn, length, rng.uniform(0.0030, 0.0056), 0, 0.12 if turn[1] > 0 else -0.35, 0.25, "climb")
        s.wood = 1.0
    for x, count in ((15.32, 3), (15.70, 2), (13.46, 1)):
        for _ in range(count):
            s = ivy.creep([x + rng.normal(0, 0.05), 0.65 if x > 15.2 else 0.05, SOUTH - 0.012], [0, 1, 0], rng.uniform(1.5, 2.7), rng.uniform(0.0022, 0.0044), 0, 0.42, 0.0, "climb")
            s.wood = 1.0
    for c, r, strength, _, _ in BEDS:
        room = (r[0] * r[2] + r[0] * r[1] + r[1] * r[2]) * 9.0
        for _ in range(int(2 + room * strength * 4.4)):
            p = np.clip(np.array(c) + rng.normal(0, 0.55, 3) * r, (WEST + 0.01, 0.01, NORTH + 0.01), (EAST - 0.01, TOP - 0.01, SOUTH - 0.01))
            dist, n = ivy.surface(p)
            if dist <= 0.35:
                p = p + n * (0.012 - dist)
            if ivy.surface(p)[0] < 0.002:
                continue
            a = rng.uniform(0, math.tau)
            d = [math.cos(a), 0.2, 0.0] if c[2] > 13.7 else [0.0, 0.0 if c[0] < 10 else 0.3, math.sin(a) or 1.0]
            ivy.creep(p, d, rng.uniform(0.30, 0.85) * (0.5 + 0.5 * strength), rng.uniform(0.0017, 0.0030), 0, 0.0)
    # Hanging back across the panes, longest at the corner.
    for i in range(22):
        x = 13.75 + 2.05 * ((i + rng.random()) / 22)
        drop((x, 2.50 + rng.uniform(-0.06, 0.16), SOUTH - rng.uniform(0.01, 0.05)), (0, 0.1, -0.5), 0.14 + (0.25 + 0.95 * max(0.0, (x - 14.2) / 1.6) ** 1.5) * rng.uniform(0.25, 1.0))
    for i in range(9):
        z = 12.75 + 1.0 * ((i + rng.random()) / 9)
        drop((EAST - rng.uniform(0.01, 0.05), 2.72 + rng.uniform(-0.1, 0.15), z), (-0.6, 0.1, 0), 0.18 + 0.7 * rng.uniform(0.1, 1.0))
    for _ in range(11):
        drop((rng.uniform(14.55, 15.6), TOP - 0.006, rng.uniform(12.85, 13.7)), (rng.normal(0, 0.4), -0.3, rng.normal(0, 0.4)), rng.uniform(0.15, 0.85), 0.9, 0.02)
    ivy.catenary(np.array([14.70, 2.52, 13.80]), np.array([14.50, 2.46, 11.68]), 2.30, 0.0024)          # slung to the lamp's chain
    # The sill, and down from it.
    for i in range(9):
        drop((13.65 + 1.4 * (i + rng.random()) / 9, 0.60, 13.655), (0, 0.0, -1), rng.uniform(0.08, 0.5), 0.9)
    # The balcony's: up the jamb from the sill, along the head, and back down over the panes.
    for x0, turn, length in ((10.53, (0.05, 1.0, 0), 1.9), (10.50, (-0.1, 1.0, 0), 2.1), (10.55, (0.1, 1.0, 0), 1.4)):
        s = ivy.creep(np.array([x0, 0.80, SOUTH - 0.012]), turn, length, rng.uniform(0.0026, 0.0044), 0, 0.20, 0.0, "climb")
        s.wood = 1.0
    for i in range(12):
        x = 10.50 + 0.80 * ((i + rng.random()) / 12) ** 1.3
        drop((x, 2.44 + rng.uniform(-0.05, 0.12), SOUTH - rng.uniform(0.015, 0.05)), (0, 0.1, -0.5), rng.uniform(0.15, 0.95) * (1.15 - 0.7 * (x - 10.5)), 0.8, None, i % 2 == 0)
    for i in range(5):
        drop((10.62 + 0.65 * (i + rng.random()) / 5, 0.75, 13.655), (0, 0.0, -1), rng.uniform(0.10, 0.45), 0.8, None, i % 2 == 1)
    for x, length in ((14.1, 0.6), (15.2, 1.0), (15.6, 0.8)):
        drop((x, 2.6, SOUTH - 0.04), (0.1, -0.2, -0.3), length, 1.0, 0.02, True)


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
