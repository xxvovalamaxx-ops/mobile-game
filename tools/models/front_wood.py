"""The joinery on the clinic's street side, cut from the same boards as the corridor's doors (corridor_doors.py).

    blender -b --factory-startup -P tools/models/front_wood.py

The glazed front with its panelled sides, the leaf that opens (about its own hinge), the window frames, and
the boards somebody nailed over the lower windows. Writes assets/models/own/front/wood.glb.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import front_kit as kit
from front_kit import FACE, HIGH, LOW, PORCH, WIN

sys.argv = [a for a in sys.argv if a not in ("--only", "--count")]
source = open(os.path.join(HERE, "corridor_doors.py"), encoding="utf8").read()
exec(compile(source[:source.index("\nLEAVES = {}")], os.path.join(HERE, "corridor_doors.py"), "exec"), globals())      # its tools, not its doors
LEAVES = {}
bpy.ops.wm.read_factory_settings(use_empty=True)
MATS = [bpy.data.materials.new(n) for n in ("wood", "iron")]
rng = np.random.default_rng(515)
seed = [9000]


def bar_(part, along, x0, x1, y0, y1, z0, z1, tone_seed=None, **kw):
    """A length of framing between two corners; `along` "x" or "y"; its good face looks at the street."""
    seed[0] += 17
    if along == "y":
        frame = axes(UP, -X, Z, (0, 0, 0))
        a0, a1, l0, l1 = -x1, -x0, y0, y1
    else:
        frame = axes(X, UP, Z, (0, 0, 0))
        a0, a1, l0, l1 = y0, y1, x0, x1
    cracks = kw.pop("cracks", 1)
    m = (a0 + a1) / 2
    sec = [(a0, z0, 0.7, 0.4), (a0, z1, 0.8, 0.05)] + (crack(m + 0.004, z1) if cracks else []) + [(a1, z1, 0.8, 0.05), (a1, z0, 0.7, 0.4)]
    kw.setdefault("base", 0.20)
    kw.setdefault("tol", 0.0016)
    kw.setdefault("gap", 0.12)
    kw.setdefault("chips", 4)
    kw.setdefault("coat", 1.0)
    return board(part, frame, sec, l0, l1, seed=seed[0], **kw)


# ---------------------------------------------------------------- the glazed front

def porch():
    p = Part("porch")
    z0, z1 = 13.962, 14.030
    base = 0.24
    x0, x1, top = PORCH
    # Posts to the ground: outer jambs, then the two the door hangs between, their feet rotted off.
    for a, b, wide in ((x0 + 0.005, x0 + 0.105, 0), (3.80, 3.945, 1), (5.055, 5.20, 1), (x1 - 0.105, x1 - 0.005, 0)):
        info = bar_(p, "y", a, b, 0.004, top - 0.01, z0, z1 + 0.006 * wide, base=base, chips=10, foot=0.004, rot_=0.035, tol=0.0010, gap=0.07, splits=[(0, 0.0, rng.uniform(0.3, 0.7), 0.003, 0.012)], damp=0.3)
        flakes(info, 9, seed[0] + 3)
    for y0_, y1_, out in ((2.105, 2.225, 0.012), (top - 0.10, top - 0.008, 0.004)):
        info = bar_(p, "x", x0 + 0.01, x1 - 0.01, y0_, y1_, z0, z1 + out, base=base, chips=9, tol=0.0010, gap=0.07, splits=[(0, 4.2, 5.1, 0.002, 0.008)])
        flakes(info, 10, seed[0] + 3)
    # The stops the leaf shuts against, outside: they hide the gap round it.
    for a, b in ((3.944, 3.972), (5.030, 5.057)):
        bar_(p, "y", a, b, 0.004, 2.10, 14.0265, 14.044, base=base, chips=8, cracks=0, foot=0.006, damp=0.3)
    bar_(p, "x", 3.95, 5.05, 2.052, 2.108, 14.0265, 14.044, base=base, chips=8, cracks=0)
    # The reveal one sees when it stands open.
    bar_(p, "y", 5.028, 5.054, 0.004, 2.10, 13.890, 13.970, base=base, chips=5, cracks=0, foot=0.006)
    bar_(p, "x", 3.95, 5.05, 2.079, 2.108, 13.890, 13.970, base=base, chips=5, cracks=0)
    # A drip mould along the transom.
    bar_(p, "x", x0 + 0.02, x1 - 0.02, 2.206, 2.232, z1, z1 + 0.044, base=base + 0.08, chips=9, cracks=0, bend=lambda l, a: (-0.012 * step(4.9, 5.7, l), 0 * l))
    for a in (3.93, 4.485, 5.04):
        bar_(p, "y", a - 0.018, a + 0.018, 2.22, top - 0.09, z0 + 0.01, z1 - 0.012, base=base, cracks=0)
    # Each side: a panel below, two lights above.
    up = axes(UP, -X, Z, (0, 0, z0 + 0.008))
    for a, b, tilt in ((x0 + 0.10, 3.805, 0.0), (5.195, x1 - 0.10, 0.0)):
        for (yy0, yy1) in ((0.015, 0.20), (0.86, 0.98)):
            info = bar_(p, "x", a, b, yy0, yy1, z0 + 0.004, z1 - 0.006, base=base + (0.14 if yy0 < 0.1 else 0), chips=5, tol=0.0011, gap=0.07)
            flakes(info, 4, seed[0] + 5)
        for c in (a + 0.03, b - 0.03):
            bar_(p, "y", c - 0.032, c + 0.032, 0.02, 2.11, z0 + 0.006, z1 - 0.004, base=base, chips=5, tol=0.0012, gap=0.08)
        panel(p, up, -(b - 0.06), -(a + 0.06), 0.20, 0.86, 0.046, seed[0] + 9, base + 0.02, 1.0, split=a > 4, backs=False)
        bar_(p, "x", a + 0.05, b - 0.05, 1.465, 1.497, z0 + 0.012, z1 - 0.014, base=base, cracks=0)
    # What was nailed over the frame's foot, and the marks of the bolt.
    face = axes(X, UP, Z, (0, 0, z1 + 0.006))
    nail_row(p, face, [(3.86, 0.35), (3.88, 1.2), (3.85, 1.9), (5.12, 0.4), (5.14, 1.3), (5.11, 1.95), (3.27, 0.5), (3.26, 1.4), (5.73, 0.7), (5.72, 1.7)], 0.0, sprung=(2, 7))
    return p


# ---------------------------------------------------------------- the leaf, about its hinge

def leaf_():
    p = Part("leaf")
    w, h, t = 1.094, 2.066, 0.046
    xf = (np.stack([UP, X, -Z], 1), np.array([0.003, 0.010, t / 2]))
    leaf(p, w, h, t, xf, 1700, base=0.20, fine=1.35, flake=7, broken=True, tol=0.0009)
    lock(p, xf, w, t, knobs=())
    for s in (1, -1):              # long plates behind the handles, one screw short
        f = (np.stack([UP, X * -s, Z * s], 1), np.array([0.0, 0.0, s * t / 2]))
        rusted_plate(p, f, (0.86, -s * 1.038 - 0.024, 0.0), (1.07, -s * 1.038 + 0.024, 0.0026), 31 + s, 0.012)
        for y in ((0.875, 1.055) if s > 0 else (0.875,)):
            disc(p, f, (y, -s * 1.038, 0.0026), 0.0046, 0.0012, 9, slot=True)
    # Butt hinges on the side it opens to, knuckles standing in the gap.
    for y in (0.24, 1.02, 1.82):
        f = (np.stack([UP, -X, -Z], 1), np.array([0.0, 0.0, -t / 2]))
        rusted_plate(p, f, (y - 0.055, -0.048, -0.0004), (y + 0.055, -0.006, 0.0024), int(y * 90), 0.014)
        for n, dy in enumerate((-0.038, 0.002, 0.040)):
            disc(p, f, (y + dy, -0.030 + 0.006 * (n % 2), 0.0024), 0.0052, 0.0012, 8, slot=True)
        knuckles(p, f, y, 0.11, 0.0, 0.003, 0.0078, int(y * 77), 9)
    # The letter flap: a rusted plate and its slot.
    f = (np.stack([X, UP, Z], 1), np.array([0.0, 0.0, t / 2]))
    rusted_plate(p, f, (0.42, 0.965, 0.0), (0.69, 1.035, 0.0024), 77, 0.014)
    LOOK[3] = 1.0
    plate(p, f, (0.455, 0.985, 0.0), (0.655, 1.012, 0.0030), 0.0002)
    LOOK[3] = 0.0
    return p


# ---------------------------------------------------------------- windows

def window(i, high):
    c, sill, head = (HIGH if high else LOW)[i]
    far = c > 9
    p = Part("%s_%d" % ("high" if high else "low", i))
    _, gone, xs, ys = kit.panes(i, high)
    kw = dict(tol=0.004 if far else 0.0020, gap=0.3 if far else 0.16, chips=1 if far else 3, base=0.52 if far else 0.30, dirt=0.35 if far else 0.1)
    a, b = c - WIN + 0.004, c + WIN - 0.004
    z0, z1 = 13.955, 14.012
    for x0, x1 in ((a, xs[0]), (xs[5], b)):
        bar_(p, "y", x0, x1, sill, head - 0.004, z0, z1, **kw)
    bar_(p, "x", a, b, sill, ys[0], z0, z1 + 0.006, **{**kw, "base": 0.42})
    bar_(p, "x", a, b, ys[-1], head - 0.004, z0, z1, **kw)
    for x0, x1 in ((xs[1], xs[2]), (xs[3], xs[4])):
        info = bar_(p, "y", x0, x1, ys[0], ys[-1], z0 + 0.004, z1 + 0.008, **kw)
        if not far:
            flakes(info, 3, seed[0])
    for col in range(3):
        for row in range(1, len(ys) - 1):
            x0, x1, y = xs[col * 2], xs[col * 2 + 1], ys[row]
            if (col, row) in gone:
                if rng.random() < 0.6:            # hanging by one end
                    s = rng.choice([-1, 1])
                    bar_(p, "x", x0 + 0.01, x1 - 0.02, y - 0.015, y + 0.015, z0 + 0.016, z1 - 0.012, cracks=0, bend=lambda l, q, s=s, m=(x0 if s > 0 else x1), k=rng.uniform(0.25, 0.6): (-np.abs(l - m) * k, 0.02 * np.abs(l - m)), **kw)
                continue
            bar_(p, "x", x0, x1, y - 0.016, y + 0.016, z0 + 0.014, z1 - 0.010, cracks=0, **kw)
    return p


def boards():
    p = Part("boards")
    # [window, height, how long, how wide, slope, shift, how far off the wall]: put up in a hurry, with what there was.
    plan = {0: [(1.10, 1.78, 0.17, 0.012, 0.0, 0), (1.31, 1.83, 0.19, -0.018, 0.03, 0), (1.54, 1.70, 0.15, 0.030, -0.05, 0), (1.93, 1.80, 0.20, -0.010, 0.02, 0), (2.20, 1.86, 0.17, -0.034, 0.0, 0), (1.74, 1.05, 0.14, 0.52, 0.42, 1)],
            1: [(1.08, 1.80, 0.18, -0.020, 0.02, 0), (1.29, 1.72, 0.16, 0.014, -0.03, 0), (1.52, 1.84, 0.20, 0.004, 0.03, 0), (1.76, 1.78, 0.16, -0.026, 0.0, 0), (2.17, 1.82, 0.19, 0.018, -0.02, 0), (2.37, 1.74, 0.15, -0.008, 0.04, 0), (1.97, 0.86, 0.15, -0.30, -0.48, 1)],
            2: [(1.15, 1.8, 0.18, 0.02, 0, 0), (1.45, 1.8, 0.18, -0.01, 0, 0), (1.75, 1.7, 0.16, 0.03, 0, 0), (2.1, 1.8, 0.2, 0, 0, 0)], 3: [(1.2, 1.8, 0.18, 0.02, 0, 0), (1.6, 1.8, 0.18, -0.01, 0, 0), (2.0, 1.7, 0.16, 0.03, 0, 0)]}
    for i, rows in plan.items():
        c = LOW[i][0]
        far = c > 9
        for y, long, wide, slope, shift, over in rows:
            seed[0] += 31
            z = FACE + 0.012 + 0.024 * over + rng.uniform(0, 0.006)
            R = rot(Z, slope) @ rot(UP, rng.normal(0, 0.006))
            frame = (R @ np.stack([X, UP, Z], 1), np.array([c + shift, y, z]))
            t = rng.uniform(0.020, 0.026)
            h = wide / 2
            sec = [(-h, 0, 0.6, 0.2), (-h, t, 0.7, 0.0)] + crack(-h * 0.35, t) + crack(h * 0.4, t) + [(h, t, 0.7, 0.0), (h, 0, 0.6, 0.2)]
            cup = rng.uniform(-0.05, 0.05)
            l0, l1 = -long / 2, long / 2
            splits = [(int(rng.integers(0, 2)), l0, l0 + rng.uniform(0.15, 0.6), 0.004, 0.02), (int(rng.integers(0, 2)), l1 - rng.uniform(0.1, 0.5), l1, 0.003, 0.02)]
            info = board(p, frame, sec, l0, l1, seed=seed[0], base=1.4, raw=True, chips=2 if far else 9, gap=0.3 if far else 0.09, tol=0.004 if far else 0.0012, foot=0.02, rot_=rng.uniform(0.0, 0.05), splits=[] if far else splits,
                         bend=lambda l, a, k=cup: (0.006 * np.sin(l * 2.2 + k * 90), k * (l / 0.9) ** 2 * 0.12))
            nails = [(l0 + 0.11, -h * 0.45), (l0 + 0.10, h * 0.5), (l1 - 0.12, -h * 0.5), (l1 - 0.11, h * 0.4)]
            nail_row(p, frame, nails, t, sprung=(int(rng.integers(0, 4)),))
    return p


def bench():
    p = Part("bench")
    YARD = kit.YARD
    # [across the seat z, height, slope along, from, to, tilt of its face]: seat, then the back.
    slats = [(15.20, 0.415, -0.036, 0.90, 2.60, 0.0), (15.31, 0.412, -0.030, 0.93, 2.58, 0.0), (15.42, 0.30, -0.24, 1.02, 1.86, 0.35), (15.52, 0.405, -0.040, 0.95, 2.57, 0.03),
             (15.165, 0.58, -0.028, 0.92, 2.60, 1.38), (15.145, 0.70, -0.040, 0.98, 2.36, 1.40), (15.115, 0.83, -0.020, 0.90, 2.61, 1.40)]
    for k, (z, y, slope, x0, x1, tilt) in enumerate(slats):
        seed[0] += 31
        R = rot(Z, slope) @ rot(X, tilt)
        frame = (R @ np.stack([X, -Z, UP], 1), np.array([(x0 + x1) / 2, YARD + y, z]))
        h, t = 0.044, 0.034
        sec = [(-h, 0, 0.6, 0.2), (-h, t, 0.7, 0.0)] + crack(-h * 0.3, t) + crack(h * 0.4, t) + [(h, t, 0.7, 0.0), (h, 0, 0.6, 0.2)]
        l1 = (x1 - x0) / 2
        board(p, frame, sec, -l1, l1, seed=seed[0], base=1.4, raw=True, chips=12, gap=0.08, tol=0.0012, foot=0.02, rot_=0.05, damp=0.6, splits=[(0, -l1, -l1 + 0.5, 0.004, 0.02), (1, l1 - 0.6, l1, 0.005, 0.02)],
              bend=lambda l, a, k=k: (0.004 * np.sin(l * 3 + k), -0.012 * (1 - (l / l1) ** 2)))
    return p


def shelter():
    """The roof over the ambulance bay: four posts, one kicked out; rafters; two courses of boards that have slid and rotted."""
    p = Part("shelter")
    YARD = kit.YARD

    def stick(a, b, wide, high, raw=True, **kw):
        a, b = np.array(a, float), np.array(b, float)
        seed[0] += 31
        along = b - a
        long = np.linalg.norm(along)
        along /= long
        side = np.cross(along, UP if abs(along[1]) < 0.9 else Z)
        side /= np.linalg.norm(side)
        frame = (np.stack([along, side, np.cross(along, side)], 1), (a + b) / 2)
        h, t = wide / 2, high / 2
        sec = [(-h, -t, 0.7, 0.2), (-h, t, 0.7, 0.0)] + crack(0.004, t) + [(h, t, 0.7, 0.0), (h, -t, 0.7, 0.2)]
        kw.setdefault("gap", 0.25)
        kw.setdefault("tol", 0.003)
        board(p, frame, sec, -long / 2, long / 2, seed=seed[0], base=1.4, raw=True, chips=kw.pop("chips", 4), **kw)
    at = lambda u, v, down=0.0: kit.roof(u, v)[0] - np.array([0, down, 0])
    for u, v, kick in ((0.03, 0.95, 0.10), (0.97, 0.94, 0.62), (0.03, 0.10, 0.0), (0.97, 0.12, 0.0), (0.03, 0.52, -0.05), (0.98, 0.50, 0.12)):
        top = at(u, v, 0.16)
        stick((top[0] + kick, YARD - 0.1, top[2] + 0.04), top, 0.115, 0.115, gap=0.12, tol=0.0018, chips=10, damp=0.7, foot=0.0, splits=[(0, -0.9, 0.6, 0.006, 0.03)])
    for v in (0.08, 0.52, 0.95):
        stick(at(-0.03, v, 0.10), at(1.03, v, 0.10), 0.07, 0.13)
    for u in np.linspace(0.03, 0.97, 6):
        stick(at(u, -0.01, 0.035), at(u, 1.01 - 0.05 * rng.random(), 0.035), 0.05, 0.07)
    r = np.random.default_rng(8)
    for course, (v0, v1) in enumerate(((0.44, 1.05), (-0.03, 0.56))):
        u = 0.0
        while u < 1.0:
            wide = r.uniform(0.14, 0.20)
            m = u + wide / 2 / 4.05
            u += wide / 4.05 + r.uniform(0.0, 0.004)
            if r.random() < 0.13:
                continue
            slip = r.uniform(0.0, 0.035) + (r.uniform(0.05, 0.16) if r.random() < 0.16 else 0)
            a, b = min(v0 + slip, 0.9), v1 + slip * 0.8 - (r.uniform(0.05, 0.25) if r.random() < 0.18 else 0)
            q0, n0 = kit.roof(m, a)
            q1, _ = kit.roof(m + r.normal(0, 0.006), b)
            mid, _ = kit.roof(m, (a + b) / 2)
            seed[0] += 31
            along = q1 - q0
            long = np.linalg.norm(along)
            along /= long
            out = n0 if n0[1] > 0 else -n0
            side = np.cross(out, along)
            side /= np.linalg.norm(side)
            out = np.cross(along, side)
            R = np.stack([along, side, out], 1) @ rot(X, r.normal(0, 0.05))
            dip = (mid - (q0 + q1) / 2) @ out
            lift = 0.012 + 0.022 * course + (r.uniform(0.0, 0.03) if r.random() < 0.3 else 0)
            h, t = wide / 2, 0.020
            sec = [(-h, 0, 0.6, 0.2), (-h, t, 0.7, 0.0)] + crack(r.uniform(-0.3, 0.3) * h, t) + [(h, t, 0.7, 0.0), (h, 0, 0.6, 0.2)]
            l1 = long / 2
            board(p, (R, (q0 + q1) / 2 + out * lift), sec, -l1, l1, seed=seed[0], base=1.4, raw=True, chips=4, gap=0.3, tol=0.003, damp=0.5, foot=0.03, rot_=0.10,
                  splits=[(0, l1 - r.uniform(0.2, 0.9), l1, 0.006, 0.03)], bend=lambda l, a, d=dip, l1=l1: (0 * l, d * (1 - (l / l1) ** 2)))
    return p


total = 0
todo = [porch(), leaf_(), boards(), bench(), shelter()] + [window(i, True) for i in range(5)] + [window(i, False) for i in range(4)]
for part in todo:
    part.build()
    total += part.tris()
    print("%-10s %6d triangles" % (part.name, part.tris()))
print("all", total)
bpy.ops.export_scene.gltf(filepath=os.path.join(kit.OUT, "wood.glb"), export_format="GLB", export_apply=False, export_yup=True, export_normals=True,
                          export_texcoords=True, export_tangents=False, export_materials="EXPORT", export_vertex_color="ACTIVE", export_all_vertex_colors=False,
                          export_active_vertex_color_when_no_material=True, export_animations=False, export_skins=False, export_morph=False)
print("written", os.path.getsize(os.path.join(kit.OUT, "wood.glb")))
