"""The lobby's ivy: the corridor's plant (corridor_ivy.py), come in by the broken skylight.

    python tools/models/lobby_ivy.py

One plant. It crossed the lip of the hole on the north side, felt its way over two metres of
ceiling, and let itself down in front of the balcony in one curtain that reaches the floor; from
there it has started up the wall again. Round the rest of the rim only a few shoots hang in the
light. Writes assets/models/own/lobby/ivy.tres (leaves) and ivy.glb (stems).
"""
import math
import os

import numpy as np

import corridor_ivy as ivy

OUT = os.path.join(ivy.ROOT, "assets", "models", "own", "lobby")
WEST, EAST, NORTH, SOUTH, TOP = 0.118, 8.882, 8.118, 13.882, 6.18
UPPER = 3.2
rng = ivy.rng = np.random.default_rng(1964)
MID, WIDE = 5.55, 0.62                       # the curtain: its middle, and how far it reaches to either side


def box(x0, x1, y0, y1, z0, z1):
    return (x0, y0, z0), (x1, y1, z1)


solids = np.array([
    box(-0.2, 9.2, -0.4, 0.014, 4.0, 14.2),
    # the ceiling, round the hole
    box(-0.2, 9.2, TOP, 6.7, 4.0, 10.0), box(-0.2, 9.2, TOP, 6.7, 12.5, 14.2), box(-0.2, 3.0, TOP, 6.7, 9.9, 12.6), box(6.0, 9.2, TOP, 6.7, 9.9, 12.6),
    box(-0.2, WEST, 0, 6.7, 7.8, 14.2), box(EAST, 9.2, 0, 6.7, 7.8, 14.2), box(-0.2, 9.2, 0, 6.7, SOUTH, 14.2),
    # the wall under the balcony, the slab's edge, the rail
    box(-0.2, 3.36, 0, 3.0, 7.9, NORTH), box(4.74, 6.44, 0, 3.0, 7.9, NORTH), box(6.44, 7.86, 0, 3.0, 7.9, 8.16), box(7.86, 9.2, 0, 3.0, 7.9, NORTH), box(3.3, 4.8, 2.1, 3.0, 7.9, NORTH),
    box(-0.2, 9.2, 2.98, 3.23, 4.0, 8.195), box(0.1, 8.9, 3.3, 4.24, 7.985, 8.015),
    # counter, cupboard
    box(5.72, 8.9, 0, 1.04, 9.34, 10.18), box(7.94, 8.84, 0, 1.96, 8.1, 8.43),
], float)
ivy.LO, ivy.HI = solids[:, 0], solids[:, 1]
ivy.LENGTH, ivy.NORTH, ivy.SOUTH, ivy.TOP = (WEST, EAST), 8.1, 13.9, TOP
ivy.OPENINGS, ivy.HOLES = [], [(3.0, 6.0, 10.0, 12.5)]
ivy.LIGHTS = [((4.5, 7.2, 11.25), 3.0), ((4.5, 1.5, 11.0), 0.6)]
ivy.in_doorway = lambda p: 3.4 < p[0] < 4.7 and p[2] < 8.6 and p[1] < 1.95
ivy.CORNER = np.array([-0.3, -0.1, 7.7])
ivy.ROOM = (9.6, 7.0, 6.6)
ivy.crowd = np.zeros([int(v / ivy.GRID) for v in ivy.ROOM], np.float32)
BEDS = [
    # over the lip and across the ceiling
    ((5.10, 6.22, 10.02), (0.75, 0.22, 0.16), 1.00, 0.30, (0.10, 0.70)),
    ((5.35, 6.14, 9.30), (0.62, 0.12, 0.70), 1.00, 0.36, (0.10, 0.60)),
    ((MID, 6.10, 8.55), (0.60, 0.14, 0.45), 1.00, 0.50, (0.30, 1.80)),
    # caught on the slab's edge and the rail
    ((MID, 4.22, 8.02), (0.55, 0.08, 0.08), 0.95, 0.40, (0.20, 1.10)),
    ((MID - 0.05, 3.20, 8.20), (0.55, 0.12, 0.08), 1.00, 0.46, (0.30, 1.90)),
    # and the wall it has begun to climb
    ((5.45, 1.70, 8.13), (0.42, 1.10, 0.06), 0.80, 0.16, (0.08, 0.50)),
    ((5.40, 0.10, 8.20), (0.50, 0.12, 0.16), 0.75, 0.00, (0.00, 0.00)),
    # the rest of the rim
    ((3.02, 6.18, 10.45), (0.12, 0.14, 0.50), 0.85, 0.34, (0.20, 1.60)),
    ((3.45, 6.18, 10.02), (0.40, 0.14, 0.12), 0.70, 0.28, (0.15, 1.10)),
    ((6.00, 6.18, 10.70), (0.12, 0.14, 0.60), 0.75, 0.26, (0.12, 0.90)),
    ((5.70, 6.18, 12.48), (0.40, 0.12, 0.12), 0.45, 0.20, (0.10, 0.60)),
]
ivy.BEDS = BEDS
ivy.BED_C, ivy.BED_R, ivy.BED_A = (np.array([b[k] for b in BEDS]) for k in range(3))


def drop(p, out, length, lush=1.0, clear=None, thick=None):
    p = np.array(p, float)
    dist, n = ivy.surface(p)
    if dist < 0.012:
        p = p + n * (0.012 - dist)
    ivy.hang(p, np.array(out, float) + rng.normal(0, 0.25, 3) * (1, 0, 1), n, length, rng.uniform(0.0016, 0.0028) if thick is None else thick, rng.uniform(0, math.tau), lush, 1.0, rng.uniform(0.012, 0.11) if clear is None else clear)


def grow():
    # Old wood: over the lip, along the ceiling, down; bare where it is thickest.
    for i in range(9):
        x = rng.normal(5.2, 0.42)
        s = ivy.creep([x, TOP - 0.01, 9.98], [rng.normal(0.15, 0.3), 0, -1], rng.uniform(1.6, 2.3), rng.uniform(0.0045, 0.0085), 0, 0.0, 0.5, "climb")
        s.wood = 1.0
        end = np.array(s.pts[-1])
        drop((np.clip(end[0], MID - WIDE, MID + WIDE), TOP - 0.02, max(end[2], 8.24)), (0, -0.2, 0.2), rng.uniform(3.2, 6.0), 0.8, rng.uniform(0.02, 0.10), rng.uniform(0.0040, 0.0070))
    for c, r, strength, _, _ in BEDS:
        room = (r[0] * r[2] + r[0] * r[1] + r[1] * r[2]) * 9.0
        for _ in range(int(2 + room * strength * 3.4)):
            p = np.clip(np.array(c) + rng.normal(0, 0.55, 3) * r, (WEST + 0.02, 0.03, 7.9), (EAST - 0.02, TOP + 0.3, SOUTH - 0.02))
            dist, n = ivy.surface(p)
            if dist <= 0.35:
                p = p + n * (0.012 - dist)
            if ivy.surface(p)[0] < 0.002:
                continue
            a = rng.uniform(0, math.tau)
            ivy.creep(p, [math.cos(a), 0.2, math.sin(a)], rng.uniform(0.35, 0.95) * (0.5 + 0.5 * strength), rng.uniform(0.0018, 0.0032), 0, 0.0)
    # The curtain, three deep: longest and thickest in the middle, in tresses with gaps between them.
    tress = rng.normal(MID, WIDE * 0.55, 13)
    for i in range(84):
        x = float(np.clip(rng.choice(tress) + rng.normal(0, 0.055), MID - WIDE * 1.5, MID + WIDE * 1.5))
        full = math.exp(-((x - MID) / WIDE) ** 2)
        drop((x, TOP - rng.uniform(0.02, 0.14), 8.23 + 0.40 * rng.random() ** 1.6), (0, -0.3, rng.normal(0, 0.3)), 0.5 + 5.6 * full * rng.uniform(0.22, 1.0) ** 0.8, 1.0, rng.uniform(0.015, 0.16))
    # What slid down to the slab and the rail and went on from there.
    for i in range(24):
        x = float(rng.normal(MID, WIDE * 0.7))
        drop((x, 3.24, 8.20), (0, 0.1, 0.5), 0.4 + 2.5 * math.exp(-((x - MID) / WIDE) ** 2) * rng.random(), 1.0, rng.uniform(0.012, 0.05))
    # From the foot, up again.
    for i in range(9):
        s = ivy.creep([rng.normal(5.4, 0.3), 0.03, NORTH + 0.012], [rng.normal(0, 0.3), 1, 0], rng.uniform(0.8, 2.6), rng.uniform(0.0020, 0.0042), 0, 0.42, 0.0, "climb")
    # New shoots in the light, round the rim.
    for x, z, longest, count in [(3.04, 10.12, 2.5, 9), (3.04, 10.60, 1.4, 6), (3.36, 10.04, 1.9, 7), (5.96, 10.30, 1.5, 7), (5.96, 11.05, 0.9, 5), (5.70, 12.46, 0.7, 4), (3.05, 11.70, 0.6, 3)]:
        for i in range(count):
            drop((x + rng.normal(0, 0.07), TOP + 0.02, z + rng.normal(0, 0.07)), (rng.normal(0, 0.3), 0, rng.normal(0, 0.3)), longest * rng.uniform(0.2, 1.0), 1.0, 0.03)
    for x, y, z, length in [(5.0, TOP - 0.02, 9.6, 0.9), (6.1, TOP - 0.02, 8.7, 1.2), (3.1, TOP, 10.3, 1.1), (5.9, TOP, 10.9, 0.8), (4.9, 3.24, 8.21, 0.8), (6.2, 3.24, 8.21, 0.9)]:
        p = np.array([x, y, z])
        dist, n = ivy.surface(p)
        ivy.hang(p + n * max(0.008 - dist, 0), [rng.normal(0, 0.4), -0.2, rng.normal(0, 0.4)], n, length, rng.uniform(0.0018, 0.0028), rng.uniform(0, math.tau), dead=True)


grow()
ivy.put_leaves()
ivy.shade_leaves()
for l in ivy.leaves:                          # six metres of stem do not swing six times as far
    l["sway"] = min(l["sway"], 1.1)
    l["tone"] *= 0.60                          # under open sky the corridor's leaves would shine like a hedge
    l["young"] *= 0.45
parts = {}
for s in ivy.strands:
    if len(s.pts) > 2:
        pts = ivy.weathered(np.array(s.pts), s)
        key = int(np.clip(pts[:, 0].mean() // ivy.CHUNK, 0, 7)) + (10 if pts[:, 2].mean() > 9.3 else 0)      # tens: by the rim of the skylight
        fine = pts[:, 1].min() < 2.2 and (s.thick > 0.0030 or s.kind == "dead")
        ivy.tube(parts, s, pts, not fine, "near_%d" % key)
        if s.thick > 0.0024 or s.kind == "dead":      # the finest are lost behind their own leaves
            ivy.tube(parts, s, pts, True, "far_%d" % key)
ivy.write_glb(os.path.join(OUT, "ivy.glb"), parts)
print("KIT leaves", len(ivy.leaves), "strands", len(ivy.strands), ivy.write_leaves(os.path.join(OUT, "ivy.tres")))
