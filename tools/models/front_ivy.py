"""The ivy on the clinic's street side: the corridor's plant (corridor_ivy.py), grown out of doors.

    python tools/models/front_ivy.py

It rooted at the right-hand corner of the yard, went up the wall to the gutter, filled it, and has hung from
there ever since: one great curtain from the roof to the ground. What crept on under the eaves lets shoots
down; elsewhere there are a few climbers at the foot of the wall, and dead wood.
Writes assets/models/own/front/ivy.tres (leaves) and ivy.glb (stems); src/world/hero_front.gd draws them with
the corridor's leaf.

It is grown lying in the corridor script's own frame, a little smaller than life: the wall's outward side is
that frame's -x (where the corridor's camera looks from), and everything is turned and scaled back at the end.
"""
import base64
import math
import os

import numpy as np

import corridor_ivy as ivy
import front_kit as kit

K = 1.32                                     # leaves outside are larger
WALL = 1.4                                   # where the wall's face lies in the plant's frame
TURN = np.array([[0, 0, 1.0], [0, 1.0, 0], [-1.0, 0, 0]])      # plant's frame -> the yard
rng = ivy.rng = np.random.default_rng(4181)


def inward(p):
    """The yard -> the plant's frame."""
    p = np.asarray(p, float)
    return np.array([WALL - (p[2] - kit.FACE) / K, p[1] / K, p[0] / K])


def outward(p):
    p = np.asarray(p, float)
    return np.stack([p[..., 2] * K, p[..., 1] * K, kit.FACE + (WALL - p[..., 0]) * K], -1)


def box(lo, hi):
    a, b = inward(lo), inward(hi)
    return np.minimum(a, b), np.maximum(a, b)


SOLID = [box((-0.1, -1, 13.0), (16.1, 6.6, kit.FACE)), box((-4, -1, 13.0), (20, 0.0, 22.0)), box(*kit.EAVES), box(*kit.CANOPY), box((6.25, 2.8, 14.1), (8.85, 3.32, 14.25))]
SOLID += [box((c - 0.92, s - 0.1, 14.1), (c + 0.92, s, 14.26)) for c, s, _ in kit.HIGH + kit.LOW]
SOLID += [box(*c) for c in kit.CHEEKS] + [box((6.1, 0.1, 14.12), (6.21, 6.3, 14.24)), box((2.92, 3.2, 14.12), (3.03, 6.3, 14.24))]
ivy.LO, ivy.HI = np.array([s[0] for s in SOLID]), np.array([s[1] for s in SOLID])
ivy.LENGTH, ivy.TOP = (-1.0, 3.0), 6.62 / K
ivy.OPENINGS, ivy.HOLES = [], []
ivy.LIGHTS = [((-6.0, 9.0, 4.0), 30.0)]       # the open sky over the yard
ivy.in_doorway = lambda p: False
ivy.sky = lambda p: 0.0
ivy.CORNER = np.array([-0.4, -0.2, -0.8])
ivy.ROOM = (2.4, 5.8, 14.4)
ivy.crowd = np.zeros([int(v / ivy.GRID) for v in ivy.ROOM], np.float32)
ivy.BEDS = [((WALL, 3.0, 8.6), (0.3, 3.0, 1.0), 1.0, 0.0, (0, 0))]
ivy.BED_C, ivy.BED_R, ivy.BED_A = (np.array([b[k] for b in ivy.BEDS]) for k in range(3))
OUT = np.array([-1.0, 0, 0])


def drop(x, y, off, length, lush=1.0, clear=None, dead=False):
    """A shoot let down from a point on the wall `off` metres in front of it."""
    p = inward((x, y, kit.FACE + off))
    dist, n = ivy.surface(p)
    if dist < 0.012:
        p = p + n * (0.012 - dist)
    ivy.hang(p, OUT * 0.7 + rng.normal(0, 0.35, 3) * (0.4, 0.4, 1), n, length / K, rng.uniform(0.0016, 0.0026), rng.uniform(0, math.tau), lush, 1.0, (rng.uniform(0.012, 0.07) if clear is None else clear) / K, dead)


def climb(x, y, length, up=0.4, thick=None, kind="young", lean=0.0):
    p = inward((x, max(y, 0.0) + 0.012, kit.FACE + 0.02))
    dist, n = ivy.surface(p)
    p = p + n * max(0.01 - dist, 0)
    return ivy.creep(p, [0, 1, lean], length / K, thick or rng.uniform(0.0018, 0.0032), 0, up, 0.0, kind)


def edge(y):
    """Where the curtain begins, as front_wall.py shades the wall for it."""
    return 9.05 + 0.28 * math.sin(y * 1.7 + 0.6) + 0.16 * math.sin(y * 4.1) - 0.35 * float(kit.smooth(y, 5.4, 6.4))


def swag(x, y):
    """How far the curtain stands off the wall: it hangs in bellies one over another, like wet cloth."""
    a = 0.5 + 0.5 * math.sin(x * 4.3 + 1.6 * math.sin(y * 0.9) + 0.5)
    b = (y * 0.62 + 0.25 * math.sin(x * 2.1)) % 1.0           # full at the foot of each tier, tucked in under the next
    return 0.03 + 0.34 * (0.35 + 0.65 * a) * (1 - b) ** 0.8


def grow():
    # Old wood, thick as a wrist at the ground, up to the gutter.
    for x, n in ((9.45, 5), (10.05, 6), (10.9, 5)):
        for _ in range(n):
            s = climb(x + rng.normal(0, 0.07), 0, rng.uniform(5.6, 7.6), 0.42, rng.uniform(0.006, 0.017), "climb", rng.normal(0, 0.25))
            s.wood = 1.0
    # Close to the wall: runners in every direction, thick over the whole patch.
    for i in range(230):
        y = rng.uniform(0, 6.3)
        x = rng.uniform(edge(y) - 0.05, 11.9)
        climb(x, y, rng.uniform(0.7, 2.2), rng.uniform(-0.15, 0.4), lean=rng.normal(0, 0.7))
    # Out of the gutter: long shoots, layer over layer, longest in the middle.
    for i in range(150):
        x = 8.45 + 3.6 * (i + rng.random()) / 150
        full = math.exp(-((x - 10.2) / 1.25) ** 2)
        drop(x, 6.5 - rng.uniform(0.0, 0.25), rng.uniform(0.36, 0.52), 0.35 + 3.9 * full * rng.uniform(0.2, 1.0) ** 1.2, 1.0, rng.uniform(0.02, 0.34) * (0.5 + full))
    # Where a runner grew too heavy it let go of the wall: tiers of shoots all the way down.
    for i in range(420):
        y = 0.7 + 5.5 * (i + rng.random()) / 420
        x = rng.uniform(edge(y) + 0.02, 11.7)
        drop(x, y, swag(x, y) * rng.uniform(0.5, 1.0), rng.uniform(0.35, 1.4), 1.0, swag(x, y - 0.4) * rng.uniform(0.6, 1.05))
    # The free side of the curtain: single threads out over the wall, the window's edge and the end of the sign.
    for i in range(26):
        y = rng.uniform(0.5, 6.2)
        climb(edge(y) + 0.1, y, rng.uniform(0.5, 1.5), rng.uniform(-0.1, 0.35), lean=-rng.uniform(0.6, 2.0))
    for x, y, long in ((8.78, 6.45, 1.9), (8.66, 6.45, 1.2), (8.9, 4.4, 1.5), (8.72, 3.9, 0.9), (8.62, 3.36, 0.55), (8.8, 3.36, 0.9), (8.45, 6.45, 0.7), (8.25, 6.45, 0.9)):
        drop(x, y, 0.16 if y < 6 else 0.44, long, 1.0, 0.03)
    # Under the eaves it has gone on to the left, starved, letting a shoot down now and then.
    x = 8.4
    while x > 0.2:
        if rng.random() < 0.72:
            drop(x, 6.42, 0.44, rng.uniform(0.12, 0.75) * (1.0 if x > 5 else 0.75), 0.9, 0.02)
        if rng.random() < 0.18:
            drop(x, 6.42, 0.44, rng.uniform(0.3, 0.9), 1, 0.02, True)
        x -= rng.uniform(0.06, 0.42)
    # Young climbers at the foot of the wall, here and there.
    for x, n, high in ((0.12, 9, 2.6), (0.45, 5, 1.4), (2.55, 5, 1.2), (6.45, 7, 1.3), (6.8, 5, 0.8), (8.65, 9, 1.8), (13.2, 6, 2.0), (15.8, 9, 3.4)):
        for _ in range(n):
            climb(x + rng.normal(0, 0.1), 0, high * rng.uniform(0.35, 1.0), 0.4, lean=rng.normal(0, 0.3))
    # One got as far as the canopy, and hangs over its corner.
    for x in (2.9, 3.0, 3.12, 6.05, 6.12):
        drop(x, 3.07, 1.5, rng.uniform(0.15, 0.6), 1.0, 0.015)
    # Over the carport's roof, from the curtain, and down off its front edge.
    for i in range(46):
        u = rng.uniform(0.0, 1.0) ** 0.8
        q, _ = kit.roof(u, 1.02)
        drop(q[0], q[1] + 0.03, q[2] - kit.FACE, rng.uniform(0.08, 0.6) * (1.0 if rng.random() < 0.8 else 1.7), 1.0, 0.0)
    for i in range(16):
        q, _ = kit.roof(-0.01, rng.uniform(0.1, 1.0))
        drop(q[0], q[1] + 0.03, q[2] - kit.FACE, rng.uniform(0.1, 0.55), 1.0, 0.0)
    # Dead wood that still holds: bare, grey, fanning out over the plaster.
    for x, y, long, lean in ((0.3, 0, 4.6, 0.12), (0.2, 0, 3.4, 0.3), (6.7, 0, 3.0, 0.1), (8.75, 0, 5.4, -0.1), (12.9, 0, 5.0, 0.0), (2.5, 0, 2.2, -0.2)):
        s = climb(x, y, long, 0.42, rng.uniform(0.0035, 0.007), "climb", lean)
        s.bare = 1.0
    for x, y, long in ((8.95, 5.0, 1.2), (9.4, 3.4, 1.1), (10.4, 2.2, 1.0), (9.1, 2.0, 0.9), (10.9, 4.1, 1.3)):
        drop(x, y, 0.3, long, 1.0, 0.25, True)


def shade():
    """How much of an overcast sky each leaf still sees through the others: walks outward and up from it."""
    g = 0.05
    dims = [int(v / g) for v in ivy.ROOM]
    area = np.zeros(dims, np.float32)
    mid = np.array([l["foot"] + l["r"][:, 1] * l["size"] * 0.4 for l in ivy.leaves])
    size = np.array([l["size"] for l in ivy.leaves])
    cell = lambda p: tuple(np.clip(((p - ivy.CORNER) / g).astype(int), 0, np.array(dims) - 1).T)
    np.add.at(area, cell(mid), size ** 2 * 0.62)
    seen, total = np.zeros(len(mid)), 0.0
    for d, w in (((-1, 0.15, 0), 0.7), ((-1, 1.0, 0), 1.0), ((-0.5, 1.4, 0), 1.0), ((-0.9, 0.7, 0.8), 0.8), ((-0.9, 0.7, -0.8), 0.8), ((-0.25, 1, 0.5), 0.5), ((-0.25, 1, -0.5), 0.5)):
        d = np.array(d, float) / np.linalg.norm(d)
        thick = np.zeros(len(mid))
        for k in range(1, 11):
            thick += area[cell(mid + d * (0.012 + g * k * 0.95))] / (g * g)
        seen += w * np.exp(-0.55 * thick)
        total += w
    seen = seen / total
    seen = seen / np.quantile(seen, 0.96)
    # Over a leaf on the outside there is only sky; under its neighbour it is black.
    for l, v in zip(ivy.leaves, seen):
        l["seen"] = float(np.clip(v, 0.03, 1.0))
    print("sky seen", np.round(np.quantile(seen, (0.1, 0.3, 0.5, 0.7, 0.9)), 2))


def write_leaves(path):
    """As corridor_ivy.write_leaves, but in pieces 2 m wide and half the wall high, turned into the yard."""
    chunks = {}
    for l in ivy.leaves:
        mid = outward(l["foot"] + l["r"][:, 1] * l["size"] * 0.4)
        chunks.setdefault((int(np.clip(mid[0] // 2, 0, 7)), 2 if mid[2] > 15.7 else int(mid[1] > 3.2)), []).append(l)
    rows, starts, middles, per = [], [], [], {}
    for key in range(8):
        for level in (0, 1, 2):
            middle = np.array([(key + 0.5) * 2, 1.6 + 3.2 * (level == 1), 14.35 if level < 2 else 17.6])
            middles += [float(v) for v in middle]
            group = sorted(chunks.get((key, level), []), key=lambda l: -l["seen"] * l["size"] * l["size"])
            starts += [len(rows), len(group), 0, 0]
            per[(key, level)] = len(group)
            for l in group:
                r = TURN @ l["r"]
                b = r * l["size"] * K
                o = outward(l["foot"]) - middle
                stalk = l["r"].T @ (l["node"] - l["foot"]) / l["size"]
                rows.append([b[0, 0], b[0, 1], b[0, 2], o[0], b[1, 0], b[1, 1], b[1, 2], o[1], b[2, 0], b[2, 1], b[2, 2], o[2],
                             *stalk, l["seen"], l["kind"] + min(l["young"], 0.98), l["sway"] * K, l["phase"] % math.tau, l["tone"]])
    data = np.array(rows, np.float16)
    with open(path, "w", newline="\n") as f:
        f.write('[gd_resource type="Resource" script_class="HeroIvy" format=4]\n\n[ext_resource type="Script" path="res://src/world/hero_ivy.gd" id="1"]\n\n[resource]\nscript = ExtResource("1")\n')
        f.write('leaves = PackedByteArray("%s")\n' % base64.b64encode(data.tobytes()).decode())
        f.write('shapes = PackedByteArray("%s")\n' % base64.b64encode(ivy.leaf_table().tobytes()).decode())
        f.write("chunks = PackedInt32Array(%s)\n" % ", ".join(map(str, starts)))
        f.write("middles = PackedFloat32Array(%s)\n" % ", ".join("%g" % v for v in middles))
    return per


grow()
print("strands", len(ivy.strands), flush=True)
ivy.put_leaves()
shade()
parts = {}
for s in ivy.strands:
    if len(s.pts) > 2 and (s.kind in ("climb", "dead", "loop") or s.thick > 0.0021):
        pts = ivy.weathered(np.array(s.pts), s)
        key = int(np.clip(outward(pts.mean(0))[0] // 4, 0, 3))
        ivy.tube(parts, s, pts, True, "far_%d" % key)
        if s.thick > 0.0034 and outward(pts.min(0))[1] < 2.6:
            ivy.tube(parts, s, pts, False, "near_%d" % key)
for part in parts.values():
    part[0] = outward(np.array(part[0]))
    part[1] = np.array(part[1]) @ TURN.T
ivy.write_glb(os.path.join(kit.OUT, "ivy.glb"), parts)
print("leaves", len(ivy.leaves), write_leaves(os.path.join(kit.OUT, "ivy.tres")))
