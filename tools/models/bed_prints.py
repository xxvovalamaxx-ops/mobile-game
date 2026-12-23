"""The bedroom's papers, oldest to newest (assets/models/own/bedroom/print_*.jpg).

  blender -b --factory-startup -P tools/models/bed_prints.py

Three patterns drawn here and block-printed by numbers (bed_kit.printed): a brown trellis from
before the war, a green stripe from when it was somebody else's, and the small roses they
chose when the cot was put in. The fourth, the lining, has no pattern: the shader gives it.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bed_kit import mix, printed, save, srgb, step, wrap      # noqa: E402
from bed_forms import reset      # noqa: E402

ROLL = 0.53
reset()
rng = np.random.default_rng(1961)
ROSE, WINE, SAGE = (0.285, 0.150, 0.118), (0.165, 0.066, 0.056), (0.155, 0.158, 0.098)
FADED, BUFF, DUSK = (0.32, 0.235, 0.170), (0.215, 0.138, 0.094), (0.195, 0.182, 0.118)
places = []
for q in range(500):      # as close as they will go without touching
    p = rng.random(2)
    if all(math.hypot(wrap(p[0] - o[0], 1.0), wrap(p[1] - o[1], 1.0)) > 0.135 for o in places):
        places.append((float(p[0]), float(p[1]), float(rng.uniform(0.0150, 0.0205)), float(rng.uniform(-1.1, 1.1))))
kinds = [(ROSE, WINE, SAGE), (FADED, BUFF, DUSK)]
save("print_new.jpg", srgb(printed(1024, ROLL, (0.435, 0.388, 0.292), [(*p, kinds[int(i % 5 in (1, 3))]) for i, p in enumerate(places)], 5)))
# Somebody else's: broad stripes, with a thread of leaves up each.
LEAF = ((0.165, 0.180, 0.125), (0.10, 0.115, 0.075), (0.125, 0.140, 0.085))
vine = [((i + 0.5) / 5, (j + 0.25 * (i % 2)) / 6, 0.011, 0.35 * (-1) ** j, LEAF) for i in range(5) for j in range(6)]
save("print_mid.jpg", srgb(printed(512, ROLL, (0.300, 0.300, 0.222), vine, 6, 0.9)))
# The oldest: a trellis in brown on tan.
n = 512
v, u = np.meshgrid((np.arange(n) + 0.5) / n, (np.arange(n) + 0.5) / n, indexing="ij")
a, b = np.abs(((u + v) * 4) % 1 - 0.5), np.abs(((u - v) * 4) % 1 - 0.5)
bar = np.maximum(step(a, 0.055, 0.035), step(b, 0.055, 0.035))
knot = step(np.hypot(((u + v) * 4 + 0.5) % 1 - 0.5, ((u - v) * 4 + 0.5) % 1 - 0.5), 0.16, 0.13)
r = np.random.default_rng(3).random((n, n))
r = (r + np.roll(r, 1, 0) + np.roll(r, 1, 1)) / 3
col = mix(np.zeros((n, n, 3)) + np.array((0.262, 0.198, 0.128)), (0.135, 0.082, 0.046), np.maximum(bar * 0.85, knot))
save("print_old.jpg", srgb(col * (0.86 + 0.28 * r[..., None])))
