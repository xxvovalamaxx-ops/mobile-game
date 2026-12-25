#!/usr/bin/env python3
"""The hunter's body: sculpt, rig, bake and export, all by numbers, in Blender.

    blender -b --factory-startup -P tools/models/build_hunter.py -- BASE.blend WORK_DIR shape|low|bake|look|export

BASE.blend is the CC0 "Human Base Meshes" bundle from blender.org (demo files);
only GEO-body_male_realistic is used. A grown man, starved to rope and 1.85 m
tall: the base body is thinned bone by bone, his jaw is opened and his nose and
eyes are gone; ribs, tendons, wounds and the cords that grow through him are
strokes on a dense mesh. The growth on his head is hunter_head.py.

shape  sculpts the dense mesh (kept in WORK_DIR) and shows it beside nothing but itself
low    cuts the phone mesh, sews the jeans, plants shelves and tendrils (needs growth.pkl)
dress  plants them again on the phone mesh of the last `low` (after a new hunter_head.py bake)
bake   paints the dense mesh and bakes the 2048 maps
look   renders the phone mesh in its maps, head and all
export writes the skinned near, middle and far versions

Blender space while building: he faces -Y, Z is up, his left is +X.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hunter_kit import *      # noqa: E402,F403
from hunter_kit import _node  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:]
BASE, WORK = ARGS[0], ARGS[1]
STAGE = ARGS[2] if len(ARGS) > 2 else "shape"
HIGH, MID = 3, 2
SCALE = 1.10                 # the base body is 1.68 m


# ------------------------------------------------------------------ skeleton

FINGERS = {"thumb": (80, 81, 82), "index": (76, 77, 78), "middle": (72, 73, 74), "ring": (68, 69, 70), "pinky": (64, 65, 66)}


def source_joints(net, polys, sets):
    """Joint centres of the base body (left side), read off the mesh itself."""
    P = net.P

    def slab(axis, at, box, half=0.012):
        m = np.abs(P[:, axis] - at) < half
        for k, lo, hi in box:
            m &= (P[:, k] > lo) & (P[:, k] < hi)
        q = P[m]
        return (q.min(0) + q.max(0)) * 0.5

    J = {
        "hips": v3(0, 0.012, 0.93), "spine1": v3(0, 0.015, 1.0), "spine2": v3(0, 0.012, 1.11), "chest": v3(0, 0.012, 1.21),
        "neck": v3(0, 0.03, 1.405), "head": v3(0, -0.012, 1.515), "head_end": v3(0, -0.035, 1.685),
        "jaw": v3(0, -0.045, 1.535), "jaw_end": v3(0, -0.14, 1.465),
        "clav": v3(0.02, -0.02, 1.375), "arm": v3(0.165, 0.012, 1.345),
        "leg": v3(0.088, 0.005, 0.87),
    }
    J["knee"] = slab(2, 0.47, [(0, 0.02, 0.3)])
    J["ankle"] = slab(2, 0.095, [(0, 0.02, 0.3)])
    J["ankle"][2] = 0.085
    J["fore"] = slab(2, 1.10, [(0, 0.2, 0.5)], 0.02)
    J["hand"] = slab(2, 0.895, [(0, 0.3, 0.5)], 0.01)
    J["toe"] = v3(0.218, -0.07, 0.016)
    J["toe_end"] = v3(0.236, -0.135, 0.01)

    def shared(a, b):
        va = set(v for i in np.where(sets == a)[0] for v in polys[i])
        vb = set(v for i in np.where(sets == b)[0] for v in polys[i]) if b is not None else set(
            v for i in np.where(~np.isin(sets, sum(FINGERS.values(), ())))[0] for v in polys[i])
        ix = list(va & vb)
        return P[ix].mean(0)

    for f, (a, b, c) in FINGERS.items():
        k0, k1, k2 = shared(a, None), shared(a, b), shared(b, c)
        tip_faces = [v for i in np.where(sets == c)[0] for v in polys[i]]
        q = P[tip_faces]
        end = q[np.argmax(((q - k2) * unit(k2 - k1)).sum(1))]
        back = 0.014 if f != "thumb" else 0.02
        J[f + "0"] = k0 + unit(k0 - k1) * back
        J[f + "1"], J[f + "2"], J[f + "3"] = k1, k2, end
    J["ear"] = v3(0.07, -0.032, 1.548)
    J["ear_end"] = v3(0.09, -0.02, 1.585)
    return J


def target_joints(S):
    """The same man at 1.85 m: arms a little too long, neck pushed forward."""
    T = {k: p * SCALE for k, p in S.items()}
    T["spine2"] = T["spine2"] + v3(0, 0.010, 0)
    T["chest"] = T["chest"] + v3(0, 0.018, 0)
    T["neck"] = T["neck"] + v3(0, 0.006, -0.004)
    for k in ("head", "head_end", "jaw", "jaw_end", "ear", "ear_end"):
        T[k] = T[k] + v3(0, -0.030, -0.006)
    T["clav"] = T["clav"] + v3(0, 0.010, 0)
    T["arm"] = T["arm"] + v3(-0.004, 0.012, 0)
    T["fore"] = T["arm"] + (S["fore"] - S["arm"]) * SCALE * 1.07
    T["hand"] = T["fore"] + (S["hand"] - S["fore"]) * SCALE * 1.07
    for f in FINGERS:
        for k in range(4):
            a, b = f + str(k), (f + str(k - 1) if k else "hand")
            T[a] = T[b] + (S[a] - S[b]) * SCALE * (1.04 if k == 0 else 1.12)
    return T


# name: (head joint, tail joint, parent). `.` bones exist on both sides.
BONES = [
    ("hips", "hips", "spine1", None), ("spine1", "spine1", "spine2", "hips"), ("spine2", "spine2", "chest", "spine1"),
    ("chest", "chest", "neck", "spine2"), ("neck", "neck", "head", "chest"), ("head", "head", "head_end", "neck"),
    ("jaw", "jaw", "jaw_end", "head"), ("ear.", "ear", "ear_end", "head"),
    ("clav.", "clav", "arm", "chest"), ("arm.", "arm", "fore", "clav."), ("fore.", "fore", "hand", "arm."),
    ("hand.", "hand", "middle0", "fore."),
    ("leg.", "leg", "knee", "hips"), ("shin.", "knee", "ankle", "leg."), ("foot.", "ankle", "toe", "shin."), ("toe.", "toe", "toe_end", "foot."),
]
for _f in FINGERS:
    BONES.append((_f + "0.", _f + "0", _f + "1", "hand."))
    BONES.append((_f + "1.", _f + "1", _f + "2", _f + "0."))
    BONES.append((_f + "2.", _f + "2", _f + "3", _f + "1."))


def both(name):
    return [name + "L", name + "R"] if name.endswith(".") else [name]


def bone_table(J):
    out = {}
    for name, h, t, par in BONES:
        for full in both(name):
            s = full[-1] if name.endswith(".") else ""
            p = None if par is None else (par + s if par.endswith(".") else par)
            out[full] = (flip(J[h], s), flip(J[t], s), p)
    return out


def heat_weights(cage, coords, table):
    """Blender's bone heat on the closed cage: (points, bones)."""
    me = cage.copy()
    me.vertices.foreach_set("co", np.asarray(coords, np.float32).ravel())
    ob = bpy.data.objects.new("heat", me)
    bpy.context.collection.objects.link(ob)
    skip = [b for b in table if b == "jaw" or b.startswith("ear")]
    rig = make_armature("heat_rig", {b: (v if v[2] not in skip else v) for b, v in table.items() if b not in skip})
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    names = list(table)
    W = np.zeros((len(me.vertices), len(names)))
    lookup = {g.index: names.index(g.name) for g in ob.vertex_groups if g.name in names}
    for v in me.vertices:
        for g in v.groups:
            if g.group in lookup:
                W[v.index, lookup[g.group]] = g.weight
    print("heat: unweighted points", int((W.sum(1) < 1e-4).sum()))
    bpy.data.objects.remove(ob)
    bpy.data.objects.remove(rig)
    return W, names


# ------------------------------------------------------------------ starving

def thin(joint_a, mid, joint_b):
    """Radial scale along a bone: knobbly at the ends, wasted between."""
    def f(t):
        t = np.clip(t, 0.0, 1.0)
        ends = joint_a + (joint_b - joint_a) * t
        return ends + (mid - ends) * np.sin(np.pi * t) ** 1.3
    return f


THIN = {
    "hips": (0.98, 0.95), "spine1": (0.96, 0.92), "spine2": (0.97, 0.95), "chest": (1.00, 0.99), "neck": (1.02, 1.0),
    "head": (0.98, 1.0), "jaw": (0.98, 1.0), "ear.": (0.98, 1.0), "clav.": 0.98, "arm.": thin(0.94, 0.88, 0.96), "fore.": thin(0.98, 0.96, 1.04),
    "hand.": 1.06, "leg.": thin(0.93, 0.85, 0.96), "shin.": thin(0.98, 0.94, 1.02), "foot.": 1.04, "toe.": 1.0,
}


def starve(P, W, names, S, T):
    out = np.zeros_like(P)
    for i, b in enumerate(names):
        w = W[:, i]
        m = w > 0
        if not m.any():
            continue
        h, t, _ = S[b]
        h2, t2, _ = T[b]
        axis, L, L2 = unit(t - h), np.linalg.norm(t - h), np.linalg.norm(t2 - h2)
        key = b if b in THIN else b[:-1]
        s = THIN.get(key, 1.02)
        q = P[m] - h
        if b in ("head", "jaw") or b.startswith("ear"):
            moved = q * v3(s[0], s[1], 1.0) * SCALE
        else:
            along = (q @ axis)[:, None]
            side = q - along * axis
            if callable(s):
                side = side * s(along / L)
            elif isinstance(s, tuple):
                side = side * v3(s[0], s[1], 1.0)
            else:
                side = side * s
            moved = (along * (L2 / L) * axis + side * SCALE) @ rot_between(t - h, t2 - h2).T
        out[m] += (moved + h2) * w[m, None]
    return out


# ------------------------------------------------------------------ strokes

class Clay:
    """Marks on the skin, placed once on the middle mesh and used on both."""

    def __init__(self, net, joints):
        self.J = joints
        self.tree = BVHTree.FromPolygons([Vector(p) for p in net.P], net.T.tolist())
        self.marks = []
        self.region = "limb"
        # landmarks below are written for a body with these joint heights
        self.known = [0.0, 0.085, 0.565, 1.055, 1.115, 1.185, 1.30, 1.405, 1.60, 1.712, 1.9]
        self.here = [0.0] + [joints[k][2] for k in ("ankle", "knee", "leg", "hips", "spine1", "spine2", "chest", "neck", "head", "head_end")]
        z = np.arange(0.92, 1.70, 0.01)
        self.axis_z, self.axis_y = z, []
        for h in z:
            q = net.P[(np.abs(net.P[:, 2] - h) < 0.01) & (np.abs(net.P[:, 0]) < 0.06)]
            self.axis_y.append((q[:, 1].min() + q[:, 1].max()) * 0.5 if len(q) else 0.0)

    def snap(self, p):
        hit = self.tree.find_nearest(Vector(p))
        return np.array(hit[0])

    def at(self, x, y, z):
        return v3(x * 1.12, y * 1.10, np.interp(z, self.known, self.here))

    def torso(self, z, deg, side=1.0):
        z = np.interp(z, self.known, self.here)
        a = math.radians(deg)
        o = v3(0, np.interp(z, self.axis_z, self.axis_y), z)
        d = v3(math.sin(a) * side, -math.cos(a), 0)
        hit = self.tree.ray_cast(Vector(o), Vector(d))
        return np.array(hit[0]) if hit[0] is not None else o + d * 0.1

    def limb(self, a, b, t, deg, side):
        A, B = flip(self.J[a], side), flip(self.J[b], side)
        ax = unit(B - A)
        front = unit(v3(0, -1, 0) - ax * (v3(0, -1, 0) @ ax))
        lat = np.cross(front, ax) if side == "L" else np.cross(ax, front)
        lat = lat if lat[0] * (1 if side == "L" else -1) > 0 else -lat
        r = math.radians(deg)
        o = A + (B - A) * t
        d = front * math.cos(r) + lat * math.sin(r)
        hit = self.tree.ray_cast(Vector(o), Vector(d))
        return np.array(hit[0]) if hit[0] is not None else o + d * 0.02

    def mark(self, pts, radius, height, kind="ridge", taper=(1.0, 1.0), color=None):
        self.marks.append((np.array(pts, float).reshape(-1, 3), radius * 1.1, height * 0.0011, kind, taper, self.region if color is None else color))


# ------------------------------------------------------------------ anatomy

def anatomy(c, head):
    J = c.J
    for side in "LR":
        s = 1.0 if side == "L" else -1.0
        m = lambda x, y, z: c.at(x * s, y, z)
        j = lambda k: RNG.uniform(1 - k, 1 + k)
        c.region = "trunk"
        # ribs: high at the spine, low at the front, turning up to the breastbone
        for i in range(10):
            zb = 1.575 - i * 0.031 + RNG.uniform(-0.002, 0.002)
            drop = 0.074 + i * 0.0035
            pts = []
            for a in np.linspace(163, 16, 15):
                k = (163 - a) / 147.0
                z = zb - drop * math.sin(min(k * 1.35, 1.0) * math.pi * 0.5) + max(k - 0.72, 0) * (0.03 + i * 0.012)
                if z < 1.372 - max(a - 12, 0) * 0.0021:        # below the arch: no rib there
                    break
                pts.append(c.torso(z, a, s))
            if len(pts) > 3:
                c.mark(curve(pts, 30), 0.0150, (4.6 if i > 2 else 3.2) * j(0.12), "bone", (0.35, 1.0))
        arch = [c.torso(z, a, s) for a, z in ((6, 1.375), (18, 1.345), (32, 1.305), (48, 1.268), (66, 1.24), (84, 1.222))]
        c.mark(curve(arch, 24), 0.017, 7.5, "bone", (0.9, 0.5))
        for i in range(7):
            c.mark([c.torso(1.545 - i * 0.026, 13, s)], 0.011, 2.4)
        # collarbone, and the pit above and below it
        clav = [m(0.016, -0.075, 1.560), m(0.055, -0.080, 1.572), m(0.105, -0.050, 1.578), m(0.150, -0.005, 1.580)]
        c.mark(curve([c.snap(p) for p in clav], 20), 0.0125, 9.0, "bone")
        c.mark([c.snap(m(0.070, -0.030, 1.605))], 0.034, -15.0)
        c.mark([c.snap(m(0.100, -0.075, 1.545))], 0.034, -7.0)
        c.mark([c.snap(m(0.166, 0.010, 1.585))], 0.020, 6.0)
        # shoulder blade
        blade = [c.torso(1.545, 150, s), c.torso(1.48, 153, s), c.torso(1.415, 143, s)]
        c.mark(curve(blade, 16), 0.023, 11.0, "ridge", (0.7, 1.2))
        c.mark(curve([c.torso(1.528, 150, s), c.snap(m(0.115, 0.12, 1.56)), c.snap(m(0.155, 0.06, 1.583))], 16), 0.017, 6.5, "ridge")
        c.mark([c.torso(1.475, 135, s)], 0.036, -6.0)
        c.mark(curve([c.torso(1.415, 143, s), c.torso(1.47, 118, s), c.torso(1.52, 105, s)], 14), 0.018, 4.0, "ridge", (1.0, 0.2))
        # hip bone
        crest = [c.torso(1.120, 38, s), c.torso(1.150, 58, s), c.torso(1.166, 88, s), c.torso(1.155, 122, s), c.torso(1.125, 150, s)]
        c.mark(curve(crest, 22), 0.027, 9.0, "ridge", (1.1, 0.6))
        c.mark([c.torso(1.118, 38, s)], 0.026, 6.0)
        c.mark(curve([c.torso(1.10, 36, s), c.torso(1.05, 18, s)], 8), 0.012, -4.0)
        c.region = "limb"
        # neck cords, windpipe, nape
        c.mark(curve([c.snap(head(0.056 * s, 0.002, 1.515)), c.snap(m(0.042, -0.035, 1.66)), c.snap(m(0.014, -0.062, 1.578))], 18), 0.0120, 6.0, "ridge")
        c.mark(curve([c.snap(m(0.030, -0.050, 1.665)), c.snap(m(0.026, -0.045, 1.60))], 10), 0.012, -4.0)
        c.mark(curve([c.snap(head(0.018 * s, 0.05, 1.50)), c.snap(m(0.020, 0.075, 1.62))], 10), 0.013, 2.6, "ridge")
        # arm
        L = lambda a, b, pts: [c.limb(a, b, t, d, side) for t, d in pts]
        c.mark(L("arm", "fore", [(1.0, 180)]), 0.022, 8.5)
        c.mark(L("arm", "fore", [(0.97, 85)]), 0.018, 5.0)
        c.mark(L("arm", "fore", [(0.97, -85)]), 0.018, 5.0)
        c.mark(L("arm", "fore", [(0.98, 0)]), 0.018, -4.0)
        c.mark(curve(L("arm", "fore", [(0.25, 20), (0.55, 5), (0.92, -5)]), 14), 0.010, 3.5, "cord")
        c.mark(curve(L("arm", "fore", [(0.2, 70), (0.42, 62)]), 10), 0.016, -4.0)
        c.mark(curve(L("fore", "hand", [(0.04, 170), (0.35, 160), (0.7, 150), (0.95, 140)]), 18), 0.0075, 3.2, "bone")
        c.mark(L("fore", "hand", [(0.96, 135)]), 0.014, 4.6)
        c.mark(L("fore", "hand", [(0.97, 0)]), 0.0095, 3.5)
        for d in (-62, -82, -105):
            c.mark(curve(L("fore", "hand", [(0.5, d - 12), (0.75, d - 4), (0.99, d)]), 14), 0.0050, 1.7, "cord", (0.3, 1.0))
        for d in (70, 95):
            c.mark(curve(L("fore", "hand", [(0.35, d + 14), (0.7, d + 5), (0.98, d)]), 14), 0.0062, 1.4, "cord", (0.4, 1.0))
        # hand: cords to every knuckle, pits between them, swollen joints
        H = flip(J["hand"], side)
        mid = flip(J["middle0"], side)
        across = flip(J["index0"] - J["pinky0"], side)
        dorsal = unit(np.cross(unit(mid - H), unit(across)))
        dorsal = dorsal if dorsal[0] * s > 0 else -dorsal
        knuck = []
        for f in ("index", "middle", "ring", "pinky"):
            k = flip(J[f + "0"], side)
            knuck.append(c.snap(k + dorsal * 0.03))
            start = c.snap(H + (k - mid) * 0.35 + dorsal * 0.04)
            c.mark(curve([start, c.snap((start + knuck[-1]) * 0.5 + dorsal * 0.02), knuck[-1]], 14), 0.0048, 1.9 * j(0.25), "cord", (0.5, 1.0))
            c.mark([knuck[-1]], 0.0088, 3.6)
            for n, r in ((1, 0.0085), (2, 0.0075)):
                q = flip(J[f + str(n)], side)
                c.mark([q], r * 1.35, 1.7)
        for a, b in zip(knuck, knuck[1:]):
            e = (a + b) * 0.5
            c.mark(curve([c.snap(e + (H - e) * 0.65), c.snap(e + (H - e) * 0.12)], 8), 0.0062, -2.4)
        c.mark([flip(J["thumb1"], side)], 0.015, 2.0)
        # leg
        c.mark([c.torso(1.05, 97, s)], 0.030, 9.0)
        c.mark(curve(L("leg", "knee", [(0.15, -62), (0.45, -72), (0.75, -78)]), 14), 0.036, -10.0)
        c.mark(curve(L("leg", "knee", [(0.15, 100), (0.55, 95), (0.9, 100)]), 14), 0.011, 3.5, "cord")
        c.mark(L("leg", "knee", [(0.995, 2)]), 0.026, 9.0)
        c.mark(L("leg", "knee", [(0.97, 48)]), 0.018, -5.5)
        c.mark(L("leg", "knee", [(0.97, -48)]), 0.018, -5.5)
        c.mark(L("leg", "knee", [(0.99, 88)]), 0.022, 5.0)
        c.mark(L("leg", "knee", [(0.99, -88)]), 0.022, 5.0)
        c.mark(curve(L("leg", "knee", [(0.70, 6), (0.93, 3)]), 10), 0.013, 4.0, "cord")
        c.mark(L("shin", "ankle", [(0.09, 3)]) if "shin" in J else L("knee", "ankle", [(0.09, 3)]), 0.014, 4.5)
        for d in (145, -145):
            c.mark(curve(L("leg", "knee", [(0.72, d + (8 if d > 0 else -8)), (1.0, d)]), 10), 0.014, 5.0, "ridge")
        c.mark(curve(L("knee", "ankle", [(0.12, -6), (0.5, -10), (0.9, -8)]), 16), 0.0110, 3.4, "bone")
        c.mark(L("knee", "ankle", [(0.975, 82)]), 0.020, 6.5)
        c.mark(L("knee", "ankle", [(0.955, -82)]), 0.020, 6.5)
        c.mark(curve(L("knee", "ankle", [(0.66, 180), (0.95, 180)]), 10), 0.0095, 4.5, "cord")
        for k, tip in enumerate(((0.218, -0.075, 0.035), (0.234, -0.070, 0.033), (0.243, -0.060, 0.030), (0.250, -0.048, 0.026), (0.255, -0.035, 0.022))):
            foot = lambda x, y, z: flip(v3(x, y, z) * SCALE, side)
            top = foot(0.188 + 0.006 * k, 0.012 + 0.003 * k, 0.082)
            c.mark(curve([c.snap(top), c.snap((top + foot(*tip)) * 0.5 + v3(0, 0, 0.02)), c.snap(foot(*tip))], 14), 0.0050, 2.0 * j(0.2), "cord")
    # the belly hangs in folds over the belt
    for z, a, h in ((1.175, 40, 3.5), (1.155, 55, 5.0), (1.135, 34, 3.0), (1.215, 30, 2.4)):
        c.mark(curve([c.torso(z + 0.006 * math.sin(k * 0.05 + z * 90), k) for k in range(-a, a + 1, 8)], 24), 0.011, h, "bone")
    # down the middle
    c.region = "trunk"
    c.mark(curve([c.torso(1.565, 0), c.torso(1.46, 0), c.torso(1.39, 0)], 14), 0.013, -3.0)
    c.mark([c.torso(1.572, 0)], 0.013, -7.0)
    c.mark([c.torso(1.372, 0)], 0.012, 3.5)
    c.mark(curve([c.torso(1.33, 0), c.torso(1.14, 0)], 10), 0.010, -2.0)
    c.mark([c.snap(c.at(0, -0.085, 1.665))], 0.013, 6.0)
    c.mark(curve([c.snap(c.at(0, -0.075, 1.652)), c.snap(c.at(0, -0.065, 1.60))], 10), 0.011, 3.0, "cord")
    for i in range(15):
        z = 1.135 + i * 0.0335
        p = c.torso(z, 180) if z < 1.60 else c.snap(c.at(0, 0.1, z))
        c.mark([p + v3(0, 0, -0.006), p + v3(0, 0, 0.006)], 0.0125, 11.0 if i < 13 else 13.0)
    for k in (-1, 1):
        c.mark(curve([c.torso(z, 180 + k * 13) for z in np.linspace(1.14, 1.56, 8)], 20), 0.014, -3.5)
    c.region = "limb"
    for z, w in ((1.625, 1.0), (1.650, 0.8), (1.678, 0.7)):
        c.mark(curve([c.snap(c.at(x, -0.09, z + abs(x) * 0.35)) for x in np.linspace(-0.045, 0.045, 7)], 16), 0.0030, -1.3 * w)


def veins(c, head):
    """Raised veins."""
    def add(path, r, h):
        if len(path) > 2:
            c.mark(path, r, h, "cord", (1.0, 0.35), "vein")
    for side in "LR":
        s = 1.0 if side == "L" else -1.0
        J = {k: flip(p, side) for k, p in c.J.items()}
        down = unit(J["hand"] - J["fore"])
        for d in (-40, 20, 75, 120):
            add(wander(c, c.limb("fore", "hand", RNG.uniform(0.05, 0.3), d, side), down, 0.26, 0.28), 0.0030, 1.5)
        for d in (-30, 10):
            add(wander(c, c.limb("arm", "fore", 0.35, d, side), unit(J["fore"] - J["arm"]), 0.2, 0.22), 0.0032, 1.4)
        for f in ("index", "ring", "pinky"):
            add(wander(c, J[f + "0"] + v3(0.02 * s, 0, 0.01), -down, 0.10, 0.45, 0.007), 0.0022, 1.3)
        for d in (-20, 60, 150):
            add(wander(c, c.limb("knee", "ankle", 0.35, d, side), v3(0, 0, -1), 0.26, 0.3), 0.0032, 1.5)
        for d in (-20, 30):
            add(wander(c, c.limb("leg", "knee", 0.4, d, side), v3(0, 0, -1), 0.24, 0.25), 0.0036, 1.2)
        for a in range(4):
            add(wander(c, head(0.074 * s, -0.045 + a * 0.012, 1.60 + a * 0.012), v3(0.0, -0.4 + a * 0.3, 1.0), 0.07, 0.35, 0.006), 0.0020, 1.0)
        add(wander(c, c.at(0.045 * s, -0.05, 1.68), v3(0, 0, -1), 0.12, 0.2, 0.008), 0.0030, 1.5)
        for a in (25, 45):
            add(wander(c, c.torso(1.55, a, s), v3(0.2 * s, 0, -1), 0.2, 0.3), 0.0030, 0.9)
        add(wander(c, c.torso(1.10, 40, s), v3(-0.3 * s, 0, 1), 0.16, 0.3), 0.0030, 1.0)


def big_forms(net, at, head):
    """What hunger does to the large shapes, before any bone is drawn."""
    def dent(c, r, v, sides=True):
        push(net, at(*c), np.array(r) * SCALE, np.array(v) * SCALE, sides)
    dent((0, -0.09, 1.20), (0.13, 0.12, 0.12), (0, 0.026, 0), False)
    dent((0.10, -0.03, 1.215), (0.07, 0.10, 0.07), (-0.014, 0.004, 0))
    dent((0.070, 0.12, 1.03), (0.09, 0.10, 0.11), (0, -0.030, 0.0))
    dent((0.075, -0.09, 1.47), (0.09, 0.08, 0.07), (0, 0.016, 0.0))
    dent((0.20, 0.02, 1.49), (0.07, 0.09, 0.08), (-0.008, 0.0, 0.0))
    dent((0.150, 0.07, 1.41), (0.07, 0.09, 0.10), (-0.012, -0.007, 0.0))
    d = np.linalg.norm((net.P - at(0, -0.09, 1.01)) / v3(0.06, 0.08, 0.08), axis=1)
    dent((0, -0.115, 1.0), (0.05, 0.06, 0.055), (0, 0.040, 0.0), False)
    net.relax((d < 1.0) * 0.5, 160 if len(net.P) > 3e5 else 50)
    # cheeks and temples fallen in; the brow is lost under the growth
    push(net, head(0.050, -0.100, 1.525), (0.024, 0.045, 0.028), (-0.0055, 0.003, 0))
    push(net, head(0.070, -0.070, 1.605), (0.022, 0.035, 0.030), (-0.0060, 0.002, 0))
    push(net, head(0.034, -0.126, 1.574), (0.027, 0.030, 0.022), (-0.001, 0.0150, 0.0))
    net.normals()


def rope_paths(c, head, jawed):
    """The cords that run under and over his skin, as thick as fingers: from the
    neck over the shoulders, out from the breastbone, down the arms and shins."""
    r = np.random.default_rng(31)
    out = []
    def via(pts, rad, wild=0.0042):
        p = curve([c.snap(q) for q in pts], 14 * (len(pts) - 1))
        n = len(p)
        sway = np.stack([np.convolve(r.normal(0, 1, n + 16), np.hanning(17) / 2.6, "valid") for _ in range(3)], 1)
        sway[[0, -1]] = 0
        p = np.array([c.snap(q) for q in p + sway * wild])
        out.append((p, rad))
        for _ in range(2):                           # it forks
            k = int(r.uniform(0.25, 0.85) * (n - 2))
            d = unit(p[min(k + 2, n - 1)] - p[k]) + r.normal(0, 0.7, 3)
            twig = wander(c, p[k], d, r.uniform(0.05, 0.11), 0.25, 0.011, None, r)
            if len(twig) > 3:
                out.append((twig, rad * 0.52))
    for side in "LR":
        s = 1.0 if side == "L" else -1.0
        q = lambda x, y, z: c.at((x + r.normal(0, 0.006)) * s, y, z + r.normal(0, 0.007))
        lim = lambda a, b, pts: [c.limb(a, b, t, d + r.normal(0, 8), side) for t, d in pts]
        via([q(0.046, -0.030, 1.665), q(0.052, -0.055, 1.61), q(0.090, -0.060, 1.588), q(0.135, -0.03, 1.59), q(0.175, 0.0, 1.57), q(0.205, 0.0, 1.50)]
            + lim("arm", "fore", [(0.42, 80), (0.75, 55)]), 0.0098)
        via([q(0.030, -0.055, 1.650), q(0.030, -0.07, 1.585), q(0.060, -0.10, 1.535), q(0.105, -0.10, 1.505), q(0.150, -0.08, 1.50), q(0.185, -0.05, 1.48)], 0.0085)
        via([q(0.050, 0.030, 1.66), q(0.070, 0.06, 1.60), q(0.12, 0.08, 1.57), q(0.165, 0.07, 1.54), q(0.195, 0.05, 1.47)], 0.0085)
        via([q(0.016, -0.10, 1.495), q(0.050, -0.11, 1.465), q(0.100, -0.10, 1.455), q(0.145, -0.06, 1.47)], 0.0062)
        via([q(0.016, -0.10, 1.430), q(0.060, -0.10, 1.395), q(0.110, -0.08, 1.375), q(0.140, -0.02, 1.38)], 0.0056)
        via([q(0.016, -0.10, 1.370), q(0.050, -0.10, 1.320), q(0.095, -0.07, 1.275), q(0.125, 0.0, 1.25)], 0.0052)
        # finer ones fan out from the wound over the ribs, like roots from a crack
        for z, a, dz in ((1.555, 34, 0.030), (1.535, 52, 0.022), (1.515, 40, 0.006), (1.475, 62, 0.004), (1.450, 48, -0.012), (1.410, 66, -0.030), (1.385, 54, -0.050), (1.350, 60, -0.075)):
            via([c.torso(z, 5, s), c.torso(z + dz * 0.4, 5 + a * 0.45, s), c.torso(z + dz, 5 + a * r.uniform(0.85, 1.15), s)], r.uniform(0.0032, 0.0050), 0.003)
        via(lim("arm", "fore", [(0.15, 40), (0.5, 100), (0.85, 120)]) + lim("fore", "hand", [(0.15, 110), (0.5, 80)]), 0.0070)
        via(lim("fore", "hand", [(0.05, 60), (0.35, 95), (0.65, 70), (0.93, 95)]), 0.0074)
        via(lim("fore", "hand", [(0.12, 150), (0.45, 130), (0.85, 60)]), 0.0056)
        for k in range(6):
            z = 1.555 - k * 0.048
            via([c.torso(z, 172, s), c.torso(z + 0.012 - k * 0.004, 152, s), c.torso(z + 0.035 - k * 0.010, 128, s)], 0.0048, 0.005)
        via(lim("knee", "ankle", [(0.05, 60), (0.35, 95), (0.65, 80), (0.92, 60)]), 0.0070)
        via(lim("knee", "ankle", [(0.15, -40), (0.5, 0), (0.85, 30)]), 0.0050)
    return out


def tear_paths(c, head, jawed):
    """Where he has come open: (path, half width, depth)."""
    r = np.random.default_rng(8)
    def line(pts, wild=0.004):
        p = curve([c.snap(q) for q in pts], 12 * (len(pts) - 1))
        p[1:-1] += r.normal(0, wild, (len(p) - 2, 3))
        return np.array([c.snap(q) for q in p])
    out = [(line([c.at(0.002, -0.09, 1.600), c.at(-0.003, -0.1, 1.54), c.at(0.004, -0.1, 1.48), c.at(-0.002, -0.1, 1.42), c.at(0.003, -0.1, 1.345)]), 0.0185, 0.0180)]
    for s in (1, -1):
        for z, l, w in ((1.545, 22, 0.008), (1.515, 32, 0.0105), (1.480, 38, 0.0115), (1.440, 34, 0.0105), (1.398, 42, 0.0105), (1.365, 28, 0.008)):
            k = r.uniform(0.7, 1.2)
            out.append((line([c.torso(z, 3, s), c.torso(z - 0.008, 3 + l * 0.5 * k, s), c.torso(z - 0.022 + 0.01 * k, 3 + l * k, s)], 0.003), w * k, 0.0085))
        out.append((line([c.torso(1.295, 58 + 8 * s, s), c.torso(1.275, 72, s), c.torso(1.268, 86, s)]), 0.0060, 0.007))
        side = "L" if s > 0 else "R"
        for a, b, t, d, w in (("fore", "hand", 0.80, 20, 0.010), ("fore", "hand", 0.52, -20, 0.007), ("arm", "fore", 0.60, 120, 0.008), ("leg", "knee", 0.86, 20, 0.012), ("knee", "ankle", 0.10, 25, 0.010),
                ("knee", "ankle", 0.45, 50, 0.008)):
            p = c.limb(a, b, t, d, side)
            q = c.limb(a, b, t + r.uniform(0.05, 0.10), d + r.uniform(-15, 35), side)
            out.append((line([p, (p + q) / 2 + r.normal(0, 0.004, 3), q]), w, 0.006))
    for s in (1, -1):                              # the cheeks have split over the open jaw
        a, b = head(0.047 * s, -0.116, 1.536), jawed(head(0.048 * s, -0.112, 1.486))
        out.append((line([a, (a + b) / 2, b], 0.002), 0.0090, 0.0060))
    out.append((line([c.at(-0.028, -0.1, 1.262), c.at(-0.024, -0.1, 1.235), c.at(-0.030, -0.1, 1.212)]), 0.0065, 0.010))
    out.append((line([c.at(0.050, -0.1, 1.185), c.at(0.066, -0.1, 1.172)]), 0.0060, 0.008))
    return out


def ropes(net, paths, lumps, cover):
    """Half-buried cords. Where two cross they join instead of piling up."""
    H = np.zeros(len(net.P))
    order = np.argsort(net.P[:, 2])
    zs = net.P[order, 2]
    for pts, r in paths:
        lo, hi = pts.min(0) - r * 2.4, pts.max(0) + r * 2.4
        ix = order[np.searchsorted(zs, lo[2]):np.searchsorted(zs, hi[2])]
        q = net.P[ix]
        ix = ix[(q[:, 0] > lo[0]) & (q[:, 0] < hi[0]) & (q[:, 1] > lo[1]) & (q[:, 1] < hi[1])]
        if not len(ix):
            continue
        d, t = near_line(net.P[ix], pts)
        rad = r * (0.55 + 0.45 * smooth(0.0, 0.12, t)) * (1.0 - 0.55 * smooth(0.45, 1.0, t)) * (1 + 0.13 * lumps[ix])
        x = d / rad
        body = np.sqrt(np.maximum(1 - x * x, 0)) * rad * 1.25 * smooth(1.0, 0.90, t)
        dip = -0.22 * rad * np.exp(-((x - 1.35) / 0.35) ** 2) * (x > 1)
        H[ix] = np.where(body > 0, np.maximum(H[ix], body), np.where(H[ix] > 0, H[ix], np.minimum(H[ix], dip)))
    H *= cover
    net.P += net.N * H[:, None]
    return np.clip(H / 0.006, 0, 1)


def tears(net, paths, rag, fibre, cover):
    """Open wounds: a ragged lip that stands up, wet strands inside."""
    H = np.zeros(len(net.P))
    M = np.zeros(len(net.P))
    order = np.argsort(net.P[:, 2])
    zs = net.P[order, 2]
    for pts, w, depth in paths:
        reach = w * 2.6
        lo, hi = pts.min(0) - reach, pts.max(0) + reach
        ix = order[np.searchsorted(zs, lo[2]):np.searchsorted(zs, hi[2])]
        q = net.P[ix]
        ix = ix[(q[:, 0] > lo[0]) & (q[:, 0] < hi[0]) & (q[:, 1] > lo[1]) & (q[:, 1] < hi[1])]
        if not len(ix):
            continue
        d, t = near_line(net.P[ix], pts)
        half = w * (1 + 0.62 * rag[ix]) * (0.35 + 0.65 * np.sin(np.pi * np.clip(t * 0.94 + 0.03, 0, 1)) ** 0.6)
        x = d / np.maximum(half, 1e-4)
        inside = smooth(1.06, 0.86, x)
        lip = np.exp(-((x - 1.28) / 0.26) ** 2) * (0.7 + 0.8 * rag[ix])
        H[ix] = np.where(inside > 0.02, np.minimum(H[ix], -depth * inside * (0.55 + 0.45 * np.sqrt(np.maximum(1 - x * x, 0))) + inside * fibre[ix] * depth * 0.38), H[ix] + lip * depth * 0.30 * (M[ix] < 0.02))
        M[ix] = np.maximum(M[ix], inside)
    net.P += net.N * (H * cover)[:, None]
    return M * cover


# ------------------------------------------------------------------ the sculpt

JAW_OPEN = 0.60


def sculpt():
    ob = load_base(BASE)
    cage = ob.data.copy()
    raw = Net(cage)
    polys = [tuple(p.vertices) for p in cage.polygons]
    sets = np.empty(len(polys), np.int32)
    cage.attributes[".sculpt_face_set"].data.foreach_get("value", sets)
    S = source_joints(raw, polys, sets)
    T = target_joints(S)
    # what the original sculpt adds over a plain subdivision (nails, muscle)
    detail = {}
    for level in (MID, HIGH):
        for m in ob.modifiers:
            if m.type == "MULTIRES":
                m.levels = m.render_levels = level
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
        full = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", full)
        bpy.data.meshes.remove(me)
        plain = Net(subdivided(cage, raw.P, level))
        d = full.reshape(-1, 3) - plain.P
        t, b, n = plain.frames()
        detail[level] = np.stack([(d * t).sum(1), (d * b).sum(1), (d * n).sum(1)], 1)
    bpy.data.objects.remove(ob)

    ids, _ = uv_islands(cage)
    eyes, ears = np.zeros(len(raw.P), bool), np.zeros(len(raw.P), bool)
    bags = {"up": set(), "low": set()}
    for k in range(ids.max() + 1):
        faces = np.where(ids == k)[0]
        vs = np.array(sorted({v for f in faces for v in polys[f]}))
        lo, hi = raw.P[vs].min(0), raw.P[vs].max(0)
        if lo[2] > 1.55 and hi[2] < 1.60 and hi[1] < -0.10:
            eyes[vs] = True
        elif lo[2] > 1.52 and hi[2] < 1.59 and np.abs(raw.P[vs, 0]).min() > 0.06:
            ears[vs] = True
        elif lo[2] > 1.47 and hi[2] < 1.55 and np.abs(raw.P[vs, 0]).max() < 0.05 and hi[1] > -0.08:
            bags["up" if hi[2] > 1.525 else "low"].update(vs.tolist())
    nails = np.zeros(len(raw.P))
    for k in np.unique(sets):
        if (sets == k).sum() <= 6:
            nails[[v for i in np.where(sets == k)[0] for v in polys[i]]] = 1.0
    bag = np.isin(np.arange(len(raw.P)), list(bags["up"] | bags["low"]))
    deep = smooth(1.0, 3.0, rings_from(raw, np.where(~bag)[0], 4))

    table_s, table_t = bone_table(S), bone_table(T)
    # weights first: the heat needs the untouched face
    W, names = heat_weights(cage, raw.P, table_s)
    ix = {n: i for i, n in enumerate(names)}
    up, low = np.array(sorted(bags["up"] - bags["low"])), np.array(sorted(bags["low"] - bags["up"]))
    dU, dL = rings_from(raw, up, 26), rings_from(raw, low, 26)
    t = (dU - dL) / (dU + dL + 1e-6)
    jaw = smooth(-0.30, 0.30, t)
    jaw[np.array(sorted(bags["up"] & bags["low"]))] = 0.5
    reach = smooth(-0.030, -0.070, raw.P[:, 1]) * smooth(1.425, 1.455, raw.P[:, 2] - (raw.P[:, 1] + 0.1) * 0.35)
    reach[low] = np.maximum(reach[low], smooth(-0.05, -0.08, raw.P[low, 1]))
    xc = np.abs(raw.P[np.concatenate([up, low]), 0]).max() * 0.97
    oval = np.clip(1 - (np.abs(raw.P[:, 0]) / xc) ** 2.0, 0, 1) ** 0.55
    oval = oval + (1 - oval) * smooth(3, 13, np.minimum(dU, dL))
    jaw = 0.5 + (jaw - 0.5) * oval
    for _ in range(3):
        keep = jaw.copy()
        jaw = 0.5 * jaw + 0.5 * raw.around(jaw)
        jaw[up], jaw[low] = keep[up], keep[low]
    jaw *= reach * smooth(24, 14, np.minimum(dU, dL))
    W[:, ix["jaw"]] = jaw
    W *= np.where(np.arange(len(names)) == ix["jaw"], 1.0, (1.0 - jaw)[:, None])
    flap = smooth(0.0, 3.0, rings_from(raw, np.where(~ears)[0], 6))
    for s in "LR":
        m = flap * ((raw.P[:, 0] > 0) == (s == "L"))
        W *= (1.0 - m)[:, None]
        W[:, ix["ear." + s]] = m
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)

    # no eyes and no nose: skin drawn straight across, the growth sits there
    er = rings_from(raw, np.where(eyes)[0], 10)
    membrane(raw, er <= 6)
    nose = np.linalg.norm((raw.P - v3(0, -0.148, 1.552)) / v3(0.024, 0.036, 0.034), axis=1) < 1.0
    membrane(raw, nose & ~bag)
    raw.relax(np.maximum((er <= 9) * 0.5, smooth(1.5, 1.0, np.linalg.norm((raw.P - v3(0, -0.14, 1.552)) / v3(0.024, 0.036, 0.034), axis=1)) * 0.5 * (raw.P[:, 2] > 1.522)), 20)

    P = starve(raw.P, W, names, table_s, table_t)
    pivot = T["jaw"]
    def jawed(p, w=1.0, a=JAW_OPEN):
        q = np.asarray(p) - pivot
        a = a * np.asarray(w)
        y, z = q[..., 1] * np.cos(a) - q[..., 2] * np.sin(a), q[..., 1] * np.sin(a) + q[..., 2] * np.cos(a)
        return np.stack([q[..., 0], y, z], -1) + pivot
    lipness = smooth(12, 4, np.minimum(dU, dL)) * (1 - deep * 0.5)
    P[:, 0] *= 1 + 0.45 * lipness                       # too wide
    P = jawed(P, W[:, ix["jaw"]])
    lipz = np.exp(-(((P - (T["head"] + (v3(0, -0.146, 1.508) - S["head"]) * SCALE)) / v3(0.036, 0.028, 0.021)) ** 2).sum(1))
    P[:, 2] += 0.024 * lipz * (1 - jaw)                 # the lip is drawn up into the cleft
    # a man's own jaw and neck under the growth, not a doll's
    face = sum(W[:, i] for b, i in ix.items() if b in ("head", "jaw", "neck") or b.startswith("ear."))
    ahead = 0.25 + 0.75 * smooth(0.035, -0.030, P[:, 1])          # the nape stays thin
    P[:, 0] *= 1 + face * smooth(1.500, 1.570, P[:, 2]) * (0.17 * smooth(1.745, 1.670, P[:, 2]) * ahead + 0.04)
    for s in "LR":                                                # ears a little too large for him now
        m, at_ear = W[:, ix["ear." + s]], flip(T["ear"], s) * v3(1.10, 1, 1)
        P += (P - at_ear) * (0.22 * m)[:, None] + v3(0.004 if s == "L" else -0.004, 0, 0) * m[:, None]
    chin = np.exp(-(((P - (T["jaw"] + v3(0, -0.050, -0.130))) / v3(0.050, 0.055, 0.045)) ** 2).sum(1)) * face
    P += chin[:, None] * v3(0, -0.006, -0.010)
    head = lambda x, y, z: T["head"] + (v3(x, y, z) - S["head"]) * v3(0.98, 1.0, 1.0) * SCALE
    group = lambda *keys: sum(W[:, i] for b, i in ix.items() if any(b.startswith(k) for k in keys))
    carry = {"m_eye": np.maximum(smooth(10, 7, er), nose), "m_ear": flap, "m_arm": group("arm.", "fore.", "hand.", *FINGERS), "m_hand": group("hand.", *FINGERS),
             "m_foot": group("foot.", "toe."), "m_head": group("head", "jaw", "ear."), "m_lip": smooth(6, 2, np.minimum(dU, dL)), "m_nail": nails, "m_jaw": jaw, "m_mouth": deep}
    clay = None
    for level in (MID, HIGH):
        me = subdivided(cage, P, level, carry)
        net = Net(me)
        m = {k: attr(me, k) for k in carry}
        t, b, n = net.frames()
        d = detail[level] * ((1 - m["m_eye"]) * 0.85)[:, None]
        net.P += t * d[:, :1] + b * d[:, 1:2] + n * d[:, 2:3]
        net.normals()
        known = [0.0, 0.085, 0.565, 1.055, 1.115, 1.185, 1.30, 1.405, 1.60, 1.712, 1.9]
        here = [0.0] + [T[k][2] for k in ("ankle", "knee", "leg", "hips", "spine1", "spine2", "chest", "neck", "head", "head_end")]
        big_forms(net, lambda x, y, z: v3(x * 1.12, y * 1.10, np.interp(z, known, here)), head)
        if clay is None:
            clay = Clay(net, T)
            anatomy(clay, head)
            veins(clay, head)
            rope = rope_paths(clay, head, jawed)
            tear = tear_paths(clay, head, jawed)
            strands = [(np.array([clay.snap(a + (b - a) * t + v3(0.003 * math.sin(t * 5 + k), 0, 0)) for t in np.linspace(0, 1, 10)]), 0.0030 + 0.0010 * (k % 3))
                       for s in (1, -1) for k, (x, y) in enumerate(((0.036, -0.124), (0.040, -0.119), (0.044, -0.113), (0.049, -0.106)))
                       for a, b in ((head(x * 1.15 * s, y, 1.549 - 0.002 * k), jawed(head((x + 0.004 * (k % 2)) * 1.15 * s, y + 0.004, 1.474 + 0.003 * k))),)]
        rag, fibre, lumps = nz(net.P, 0.016, 91, 3), nz(net.P * v3(1, 1, 0.35), 0.0045, 92, 2), nz(net.P, 0.045, 93, 2)
        cover = (1 - m["m_mouth"]) * (1 - 0.8 * m["m_ear"])
        carve(net, clay.marks, cover, 1 - smooth(0.15, 0.6, m["m_arm"]))
        net.P += np.stack([low_noise(net.P, 0.30, 5 + k) for k in range(3)], 1) * 0.0035
        wound = tears(net, tear, rag, fibre, cover)
        net.normals()
        cord = ropes(net, rope, lumps, cover * (1 - 0.75 * wound))
        net.normals()
        cord = np.maximum(cord, ropes(net, strands, lumps * 0, 1 - m["m_mouth"]))
        net.normals()
        # skin that has dried, swollen and split: folds, crust, pits
        crust = smooth(0.12, 0.45, nz(net.P, 0.030, 95, 3)) * (1 - m["m_mouth"]) * (1 - wound)
        skin = 0.0010 * nz(net.P, 0.020, 96, 3) + 0.0006 * nz(net.P * v3(1, 1, 2.2), 0.007, 97, 2) + crust * 0.0009 * (0.6 + nz(net.P, 0.006, 98, 2))
        lips = m["m_lip"] * (1 - m["m_mouth"])
        skin -= lips * 0.0009 * smooth(0.35, 0.8, np.abs(np.sin(net.P[:, 0] * 520 + 3 * rag)))
        net.P += net.N * (skin * (1 - m["m_mouth"]) * (1 - 0.55 * m["m_hand"]))[:, None]
        net.normals()
        m.update(m_wound=wound, m_cord=cord, m_crust=crust)
        np.savez(os.path.join(WORK, "level%d.npz" % level), P=net.P.astype(np.float32), T=net.T.astype(np.int32), **{k: v.astype(np.float32) for k, v in m.items()})
        me.vertices.foreach_set("co", net.P.astype(np.float32).ravel())
        me.update()
        print("sculpted", level, len(net.P), "height", round(net.P[:, 2].max(), 3), "width", np.ptp(net.P, 0).round(3))
    import pickle
    with open(os.path.join(WORK, "body.pkl"), "wb") as f:
        pickle.dump(dict(W=W, names=names, T=T, S=S, polys=polys, ids=ids, cage=P, rope=rope, tear=tear), f)
    return me


VIEWS = [("front", (0, 0, 0.943), 0, 0, 2.031), ("side", (0, 0, 0.943), -90, 0, 2.031), ("back", (0, 0, 0.943), 180, 0, 2.031),
         ("face", (0, -0.12, 1.70), 0, 0, 0.46), ("chest", (0, 0, 1.36), 12, 0, 0.56), ("hand", (0.45, -0.10, 0.88), 60, 10, 0.36)]


def look(tag, only=None, clay=True):
    sc = bpy.context.scene
    if clay:
        sc.render.engine = "BLENDER_WORKBENCH"
        sh = sc.display.shading
        sh.light, sh.show_cavity, sh.cavity_type, sh.color_type, sh.single_color = "STUDIO", True, "BOTH", "SINGLE", (0.62, 0.52, 0.44)
    for name, target, yaw, pitch, scale in VIEWS:
        if only and name not in only:
            continue
        sc.render.resolution_x, sc.render.resolution_y = (600 if name != "side" else 340, 1400) if scale > 1.5 else (700, 700)
        camera(target, yaw, pitch, scale)
        sc.render.filepath = os.path.join(WORK, "%s_%s.png" % (tag, name))
        bpy.ops.render.render(write_still=True)


# ------------------------------------------------------------------ the phone mesh

def load_level(level):
    d = np.load(os.path.join(WORK, "level%d.npz" % level))
    return {k: (d[k].astype(np.int64) if k == "T" else d[k].astype(float)) for k in d.files}


def body_weights(data, level=MID):
    """The game's bones on the middle mesh: fingers without their last joint, the
    little finger with the ring finger, a twist bone in each forearm."""
    ob = load_base(BASE)
    cage = ob.data.copy()
    bpy.data.objects.remove(ob)
    names, T = data["names"], data["T"]
    me = subdivided(cage, data["cage"], level, {"w_" + b: data["W"][:, i] for i, b in enumerate(names)})
    P = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", P)
    P = P.reshape(-1, 3)
    W = {b: attr(me, "w_" + b) for b in names}
    for s in "LR":
        for f in FINGERS:
            W[f + "1." + s] = W[f + "1." + s] + W.pop(f + "2." + s)
        for k in "01":
            W["ring%s.%s" % (k, s)] = W["ring%s.%s" % (k, s)] + W.pop("pinky%s.%s" % (k, s))
        a, b = flip(T["fore"], s), flip(T["hand"], s)
        k = smooth(0.25, 0.92, ((P - a) @ unit(b - a)) / np.linalg.norm(b - a))
        W["twist." + s] = W["fore." + s] * k
        W["fore." + s] = W["fore." + s] * (1 - k)
        W["head"] = W["head"] + W.pop("ear." + s)
    G = dict(T)
    for k in "012":
        G["ring" + k] = T["ring" + k] * 0.62 + T["pinky" + k] * 0.38
    table = {}
    for name, h, t, par in BONES:
        if name.startswith(("pinky", "ear")) or name.endswith("2."):
            continue
        tail = name[:-2] + "3" if name.endswith("1.") else t
        for full in both(name):
            s = full[-1] if name.endswith(".") else ""
            table[full] = (flip(G[h], s), flip(G[tail], s), None if par is None else (par + s if par.endswith(".") else par))
            if name == "fore.":
                a, b = table[full][:2]
                table["twist." + s] = (a + (b - a) * 0.5, b, full)
    order = list(table)
    M = np.stack([W[b] for b in order], 1)
    return order, table, M / np.maximum(M.sum(1, keepdims=True), 1e-9)


def four(M):
    """Four bones a point is all a phone skins."""
    M = np.where(M >= np.sort(M, axis=1)[:, -4][:, None], M, 0)
    return M / np.maximum(M.sum(1, keepdims=True), 1e-9)


def fast_mesh(name, P, T):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(P))
    me.vertices.foreach_set("co", np.asarray(P, np.float32).ravel())
    me.loops.add(len(T) * 3)
    me.loops.foreach_set("vertex_index", np.asarray(T, np.int32).ravel())
    me.polygons.add(len(T))
    me.polygons.foreach_set("loop_start", np.arange(0, len(T) * 3, 3, dtype=np.int32))
    me.update(calc_edges=True)
    return show(me, name)


def keep_faces(P, T, keep):
    T = T[keep]
    used = np.unique(T)
    back = np.full(len(P), -1)
    back[used] = np.arange(len(used))
    return used, back[T]


def decimate(ob, target, spare=None, factor=0.6):
    n = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if spare is not None:
        g = ob.vertex_groups.new(name="spare")
        for i, x in enumerate(spare):
            g.add([i], float(x), "REPLACE")
    d = ob.modifiers.new("d", "DECIMATE")
    d.ratio = min(1.0, target / n)
    d.use_collapse_triangulate = True
    if spare is not None:
        d.vertex_group, d.vertex_group_factor = "spare", factor
    for o in bpy.data.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier="d")
    if spare is not None:
        ob.vertex_groups.remove(ob.vertex_groups["spare"])


def cut_and_unwrap(ob, label, weight):
    """Seams where the labels change, after the ragged borders are smoothed."""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    lab = np.array(label)
    near = [[o.index for e in f.edges for o in e.link_faces if o is not f] for f in bm.faces]
    for _ in range(6):
        new = lab.copy()
        for i, ns in enumerate(near):
            other = [lab[j] for j in ns]
            for x in set(other):
                if x != lab[i] and other.count(x) * 2 > len(ns):
                    new[i] = x
        lab = new
    seen = np.zeros(len(lab), bool)              # crumbs join their neighbours
    for i in range(len(lab)):
        if seen[i]:
            continue
        stack, comp = [i], [i]
        seen[i] = True
        while stack:
            for j in near[stack.pop()]:
                if not seen[j] and lab[j] == lab[i]:
                    seen[j] = True
                    stack.append(j)
                    comp.append(j)
        if len(comp) < 14:
            around = [lab[j] for c in comp for j in near[c] if lab[j] != lab[i]]
            if around:
                lab[comp] = max(set(around), key=around.count)
    for e in bm.edges:
        e.seam = bool(len(e.link_faces) == 2 and lab[e.link_faces[0].index] != lab[e.link_faces[1].index])
    bm.to_mesh(me)
    bm.free()
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    edit(ob, lambda: (bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0.0), bpy.ops.uv.average_islands_scale()))
    uv = np.empty(len(me.loops) * 2)
    me.uv_layers[0].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    for x in np.unique(lab):
        ls = [l for i in np.where(lab == x)[0] for l in me.polygons[int(i)].loop_indices]
        uv[ls] *= weight(x)
    me.uv_layers[0].data.foreach_set("uv", uv.astype(np.float32).ravel())
    print(ob.name, "islands", len(np.unique(lab)), "triangles", len(me.polygons))


def low_body(data, order, table, W):
    d = load_level(MID)
    P, T, G = d["P"], d["T"], data["T"]
    c = P[T].mean(1)
    H = G["head"]
    gone = gone_face(c, d["m_head"][T].mean(1), H, data["S"]["head"])
    under_jeans = (d["m_arm"][T].mean(1) < 0.3) & (c[:, 2] > 0.80) & (c[:, 2] < 0.985)
    used, T2 = keep_faces(P, T, ~(gone | under_jeans))
    ob = fast_mesh("body", P[used], T2)
    m = {k: v[used] for k, v in d.items() if k.startswith("m_")}
    q = P[used]
    spare = np.full(len(used), 0.45)
    spare = np.maximum(spare, m["m_head"] * smooth(H[1] - 0.05, H[1] + 0.02, q[:, 1]) * 0.9)
    spare = np.maximum(spare, m["m_mouth"])
    spare = np.where((q[:, 2] < 1.00) & (q[:, 2] > 0.60) & (m["m_arm"] < 0.3), 0.95, spare)          # thighs, seen only through holes
    spare *= 1 - 0.62 * np.clip(m["m_hand"] + m["m_lip"], 0, 1)
    spare *= 1 - 0.35 * np.clip(m["m_cord"] + m["m_wound"], 0, 1)
    spare = np.where(m["m_ear"] > 0.3, 0.05, spare)
    decimate(ob, 10800, spare, 0.8)
    me = ob.data
    kd = KDTree(len(P))
    for i, p in enumerate(P.tolist()):
        kd.insert(p, i)
    kd.balance()
    ix = np.array([kd.find(v.co)[1] for v in me.vertices])
    co = P[ix]
    w = W[ix]
    give_weights(ob, order, four(w))
    F = np.array([p.vertices for p in me.polygons])
    fc, fn = np.array([p.center for p in me.polygons]), np.array([p.normal for p in me.polygons])
    fw = w[F].mean(1)
    group = lambda *k: sum(fw[:, i] for i, b in enumerate(order) if b.startswith(k))
    big = np.stack([group("head", "jaw"), group("neck"), group("hips", "spine", "chest", "clav"), group("arm", "fore", "twist"),
                    group("hand", *FINGERS), group("leg"), group("shin"), group("foot", "toe")], 1).argmax(1)
    ear = d["m_ear"][ix][F].mean(1) > 0.35
    bag = d["m_mouth"][ix][F].mean(1) > 0.5
    left = fc[:, 0] > 0
    lab = np.zeros(len(F), int)
    def across(a, b, ref):
        a2, b2 = np.where(left[:, None], G[a], flip(G[a], "R")), np.where(left[:, None], G[b], flip(G[b], "R"))
        ax = (b2 - a2) / np.linalg.norm(b2 - a2, axis=1, keepdims=True)
        rel = fc - a2
        rel = rel - ax * (rel * ax).sum(1, keepdims=True)
        return (rel * ref).sum(1) > 0
    front = v3(0, -1, 0)
    H1 = {0: np.where(ear, 40, np.where(bag, 42, np.where(fc[:, 1] < H[1] - 0.012, 0, 1))), 1: np.where(fc[:, 1] < G["neck"][1] - 0.045, 2, 3), 2: np.where(fc[:, 1] < np.interp(fc[:, 2], [0.95, 1.2, 1.45], [0.0, 0.005, 0.02]), 4, 5),
          3: 6 + across("arm", "hand", front), 5: 10 + across("leg", "knee", front), 6: 12 + across("knee", "ankle", front), 7: 14 + (fn[:, 2] > -0.35)}
    k0, k1, kp = G["hand"], G["middle1"], G["index0"] - G["pinky0"]
    dorsal = unit(np.cross(unit(k1 - k0), unit(kp)))
    dorsal = dorsal if dorsal[0] > 0 else -dorsal
    H1[4] = 8 + ((fn * np.where(left[:, None], dorsal, dorsal * v3(-1, 1, 1))).sum(1) > 0.0)
    for b, v in H1.items():
        lab = np.where(big == b, v, lab)
    lab = np.where((lab >= 6) & left, lab + 20, lab)
    scale = {0: 1.55, 1: 1.05, 2: 1.15, 42: 0.35, 62: 0.35, 10: 0.7, 11: 0.8, 30: 0.7, 31: 0.8, 14: 0.75, 34: 0.75, 8: 1.15, 9: 1.35, 28: 1.15, 29: 1.35}
    cut_and_unwrap(ob, lab, lambda x: scale.get(int(x), 1.0))
    return ob


# ------------------------------------------------------------------ jeans

WAIST = 1.040
HOLES = [  # side, degrees from the front (outwards +), height, half width, half height
    ("R", 42, 0.752, 0.026, 0.052), ("R", 8, 0.668, 0.045, 0.026), ("R", 66, 0.655, 0.022, 0.030), ("L", 38, 0.760, 0.030, 0.040), ("L", 18, 0.692, 0.036, 0.050),
    ("L", 60, 0.668, 0.024, 0.055), ("L", -30, 0.640, 0.020, 0.016), ("R", 150, 0.690, 0.022, 0.012), ("L", 128, 0.720, 0.016, 0.020)]


class Jeans:
    """A pair of old jeans over the pelvis and thighs, as functions of place, so
    the dense and the phone version agree."""

    def __init__(self, data, tree):
        self.G = data["T"]
        self.tree = tree

    def coords(self, P):
        """Angle round the hips; angle round the nearer leg; inside of which leg."""
        G = self.G
        side = np.where(P[:, 0] >= 0, 1.0, -1.0)
        hip = np.degrees(np.arctan2(P[:, 0], -(P[:, 1] - 0.012)))
        a, b = G["leg"], G["knee"]
        t = np.clip((a[2] - P[:, 2]) / (a[2] - b[2]), 0, 1.2)
        cx, cy = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        leg = np.degrees(np.arctan2(np.abs(P[:, 0]) - cx, -(P[:, 1] - cy)))
        # one angle: round the hips above the crotch, round the leg below it
        k = smooth(0.87, 0.78, P[:, 2])
        ang = np.abs(hip) * (1 - k) + np.where(leg < -120, leg + 360, leg) * k
        return side, ang, k

    def arc(self, P):
        """Metres along the cloth from the front middle line."""
        return np.hypot(P[:, 0], (P[:, 1] - 0.012))

    def hem(self, P, side, ang):
        a = np.radians(ang)
        z = 0.606 + 0.016 * np.sin(a * 2 + side) + 0.010 * np.sin(a * 5 + 2 * side) + 0.008 * np.sin(a * 11 + side)
        n = nz(np.stack([a * 1.6, side * 3.0, np.zeros(len(a))], 1), 0.30, 71, 3)
        return z + 0.040 * n + 0.026 * np.maximum(np.abs(n * 2.3) - 0.35, 0)

    def solid(self, P):
        """How far a point is inside the cloth, metres; below 0 there is none."""
        side, ang, _ = self.coords(P)
        jag = nz(P, 0.014, 72, 3) * 0.010 + nz(P, 0.045, 73, 2) * 0.010
        d = P[:, 2] - self.hem(P, side, ang) + jag * 0.8
        top = WAIST + 0.012 * np.cos(np.radians(ang)) * -1.0
        d = np.minimum(d, top - P[:, 2])
        for s, a, z, w, h in HOLES:
            on = side == (1.0 if s == "L" else -1.0)
            across = np.radians((ang - a + 180) % 360 - 180) * 0.088
            e = (np.sqrt((across / w) ** 2 + ((P[:, 2] - z) / h) ** 2) - 1) * min(w, h) + jag
            d = np.where(on, np.minimum(d, e), d)
        return d

    def drape(self, net):
        """From skin to stiff, dirty cloth: looser downwards, folded, sagging."""
        P = net.P
        net.relax(np.full(len(P), 0.6), 60 if len(P) < 40000 else 190)
        net.normals()
        side, ang, k = self.coords(net.P)
        z = net.P[:, 2]
        loose = 0.006 + 0.005 * smooth(1.0, 0.9, z) + 0.017 * smooth(0.90, 0.64, z) + 0.006 * np.cos(np.radians(ang - 95)) * k
        # folds: rays from the crotch, sags at the seat, rings above the hem
        ray = np.arctan2(z - 0.800, np.abs(net.P[:, 0]) + 0.02)
        rad = np.hypot(z - 0.800, net.P[:, 0])
        folds = 0.0052 * np.sin(ray * 9 + 1.5 * side) * np.exp(-((rad - 0.09) / 0.07) ** 2)
        wide = np.stack([net.P[:, 0] + z * 0.55 * side, net.P[:, 1], z * 0.85], 1)      # folds run slantwise, not in rings
        r1, r2 = np.abs(nz(wide, 0.10, 74, 2)), np.abs(nz(wide * v3(1, 1, 1.3), 0.050, 75, 2))
        folds += (0.0068 * (smooth(0.30, 0.0, r1) - 0.35) + 0.0026 * (smooth(0.28, 0.0, r2) - 0.3)) * smooth(1.02, 0.93, z)
        net.P = net.P + net.N * (loose + folds)[:, None]
        net.P[:, 2] -= 0.006 * smooth(0.95, 0.80, z)
        net.normals()

    def details(self, P):
        """Height, stitch mask and which piece of cloth, for the dense one."""
        side, ang, k = self.coords(P)
        z = P[:, 2]
        top = WAIST - 0.012 * np.cos(np.radians(ang))
        down = top - z
        R = 0.150
        x = np.radians(ang) * R                                    # metres round from the front
        h, st, lift = np.zeros(len(P)), np.zeros(len(P)), np.zeros(len(P))
        dash = lambda along: smooth(-0.2, 0.3, np.sin(along * 2 * np.pi / 0.0050))
        line = lambda d, w=0.0011: np.exp(-(d / w) ** 2)
        band = smooth(0.0405, 0.0390, down)
        h += band * 0.0030
        st = np.maximum(st, (line(down - 0.0045) + line(down - 0.0355)) * dash(x))
        for a in (30, 97, 180):
            w = np.abs(np.radians(ang - a) * R) if a < 180 else np.abs(np.radians(180 - ang) * R)
            on = smooth(0.0065, 0.0056, w) * smooth(-0.004, -0.002, down) * smooth(0.0500, 0.0485, down)
            h = np.where(on > 0.02, np.maximum(h, on * 0.0072), h)
            st = np.maximum(st, line(w - 0.0042, 0.0008) * dash(z) * on)
        upper = 1 - k
        front, back = smooth(95, 88, ang), smooth(85, 92, ang)
        # front pockets
        px, pz = (x - 0.075) / 0.085, (down - 0.040) / 0.075
        p = np.where((px > 0) & (pz > 0), np.hypot(1 - np.clip(px, 0, 1), pz) - 1.0, 9.0) * 0.08
        h -= upper * front * 0.0030 * np.exp(-(p / 0.0022) ** 2)
        lift += upper * front * smooth(0.0, -0.004, p) * 0.0016
        st = np.maximum(st, upper * front * (line(p - 0.004) + line(p - 0.010)) * dash(x + z))
        # fly
        fly = np.where(down < 0.115, np.abs(np.radians(ang) * R * side - 0.032), np.abs(np.hypot(np.radians(ang) * R * side - 0.002, down - 0.115) - 0.030)) + (side < 0) * 9 + (down > 0.147) * 9
        st = np.maximum(st, upper * front * (down > 0.04) * line(fly) * dash(z + x))
        h -= upper * front * (down > 0.04) * (down < 0.16) * 0.0030 * line(np.radians(ang) * R, 0.0018)
        # seams: outside of the leg, inside of the leg, yoke, seat
        out_seam = np.radians(ang - 92) * np.where(z > 0.83, R, 0.095)
        h += 0.0022 * line(out_seam, 0.0045) - 0.0016 * line(out_seam - 0.006, 0.0014)
        st = np.maximum(st, line(out_seam + 0.0045) * dash(z) * (down > 0.04))
        yoke = down - 0.078 + (180 - ang) * 0.00042
        h += upper * back * (0.0018 * line(yoke, 0.0040))
        st = np.maximum(st, upper * back * (line(yoke - 0.003) + line(yoke - 0.009)) * dash(x))
        seat = np.radians(180 - ang) * R
        h += upper * back * (down > 0.04) * 0.0020 * line(seat, 0.0040)
        # back pockets
        bx, bz = np.radians(180 - ang) * R - 0.083, down - 0.180
        edge = np.maximum(np.maximum(np.abs(bx) - 0.064 + bz * 0.05, -bz - 0.070), bz + np.abs(bx) * 0.26 - 0.076)
        on = upper * back
        h += on * (smooth(0.0012, -0.0012, edge) * 0.0032 + 0.0012 * line(edge + 0.004, 0.003))
        st = np.maximum(st, on * (line(edge + 0.0035) + line(edge + 0.0095)) * dash(bx + bz))
        st = np.maximum(st, on * line(bz + 0.020 + 0.018 * np.cos(bx * 60)) * (np.abs(bx) < 0.055) * dash(bx))
        patch = back * upper * (side < 0) * smooth(0.037, 0.036, np.abs(np.radians(ang - 146) * R)) * smooth(0.003, 0.005, down) * smooth(0.037, 0.035, down)
        h += patch * 0.0018
        button = smooth(0.0090, 0.0082, np.hypot(np.radians(ang) * R, down - 0.020))
        h += button * 0.0035
        return h + lift, np.clip(st, 0, 1), patch, button


def jeans_net(data, level, tree):
    d = load_level(level)
    P, T = d["P"], d["T"]
    c = P[T].mean(1)
    ok = (d["m_arm"][T].max(1) < 0.25) & (c[:, 2] > 0.555) & (c[:, 2] < WAIST + 0.03)
    used, T2 = keep_faces(P, T, ok)
    ob = fast_mesh("jeans", P[used], T2)
    return ob, Net(ob.data), Jeans(data, tree)


def put(ob, P):
    ob.data.vertices.foreach_set("co", np.asarray(P, np.float32).ravel())
    ob.data.update()


def drop_faces(ob, bad):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[int(i)] for i in np.where(bad)[0]], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()


def clean_edge(ob, J, times=2):
    """Slide the points of a cut onto the cut, so it is ragged but not stepped."""
    net = Net(ob.data)
    counts = np.zeros(len(ob.data.edges), int)
    keys = {tuple(sorted(e.vertices)): e.index for e in ob.data.edges}
    for p in ob.data.polygons:
        for k in p.edge_keys:
            counts[keys[tuple(sorted(k))]] += 1
    rim = np.unique(net.E[counts == 1])
    for _ in range(times):
        q = net.P[rim]
        e = 0.002
        f = J.solid(q)
        g = np.stack([(J.solid(q + v3(*(e * np.eye(3)[k]))) - f) / e for k in range(3)], 1)
        g -= net.N[rim] * (g * net.N[rim]).sum(1, keepdims=True)
        step = -f[:, None] * g / np.maximum((g * g).sum(1, keepdims=True), 0.2)
        n = np.linalg.norm(step, axis=1, keepdims=True)
        net.P[rim] += step * np.minimum(1, 0.007 / np.maximum(n, 1e-9))
    put(ob, net.P)
    return rim


def high_jeans(data, tree):
    ob, net, J = jeans_net(data, HIGH, tree)
    J.drape(net)
    put(ob, net.P)
    m = ob.modifiers.new("s", "SUBSURF")
    m.subdivision_type, m.levels, m.render_levels = "SIMPLE", 1, 1
    for o in bpy.data.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier="s")
    net = Net(ob.data)
    net.relax(np.full(len(net.P), 0.5), 2)
    net.normals()
    P = net.P.copy()
    d = J.solid(P)
    h, st, patch, button = J.details(P)
    n1, n2, n3 = nz(P, 0.11, 81), nz(P, 0.028, 82, 3), nz(P, 0.0060, 83, 2)
    fray = smooth(0.0065, 0.0005, d + 0.003 * n3)
    broad = P.copy()
    t = Net(ob.data)
    for _ in range(26):
        broad += (t.around(broad) - broad) * 0.7
    bump = ((P - broad) * net.N).sum(1) / 0.0022
    net.P = P + net.N * (h + 0.0009 * st + 0.0006 * n2 + 0.0005 * n3 + fray * 0.0022 * n3)[:, None]
    put(ob, net.P)
    denim = mix(np.tile(v3(0.042, 0.046, 0.047), (len(P), 1)), (0.022, 0.024, 0.025), smooth(-0.3, 0.4, n1))
    denim = mix(denim, (0.120, 0.115, 0.086), np.clip(smooth(0.1, 1.0, bump) * 0.60 + smooth(0.15, 0.6, n2) * 0.20 + smooth(0.0010, 0.0030, h) * 0.22, 0, 0.85))
    denim = mix(denim, (0.080, 0.055, 0.028), np.clip(smooth(-0.35, 0.65, n1 * 0.7 + n2 * 0.6) * 0.62, 0, 1))
    denim = mix(denim, (0.052, 0.054, 0.030), smooth(0.25, 0.6, nz(P, 0.08, 84, 2)) * 0.25)
    denim = mix(denim, (0.018, 0.015, 0.012), np.clip(smooth(0.0, -1.0, bump) * 0.8 + smooth(-0.0005, -0.0025, h) * 0.8, 0, 0.9))
    denim = mix(denim, (0.070, 0.016, 0.010), smooth(0.050, 0.008, d + 0.02 * n2) * smooth(1.0, 0.9, P[:, 2]) * 0.55)
    denim = mix(denim, (0.260, 0.150, 0.062), st * 0.85)
    denim = mix(denim, (0.095, 0.050, 0.026), patch * 0.9)
    denim = mix(denim, (0.180, 0.110, 0.060), button * 0.9)
    denim = mix(denim, (0.185, 0.165, 0.125), fray * smooth(-0.3, 0.3, n3 + 0.3) * 0.75)
    store(ob.data, np.clip(denim, 0.004, 1), np.clip(0.88 + 0.08 * n2 - button * 0.45, 0.2, 1), np.zeros(len(P)))
    bad = np.zeros(len(ob.data.polygons), bool)
    F = np.array([p.vertices[:] for p in ob.data.polygons])
    bad = d[F].mean(1) < -0.0005
    drop_faces(ob, bad)
    return ob


def low_jeans(data, tree, target=3500):
    ob, net, J = jeans_net(data, HIGH, tree)
    J.drape(net)
    h, *_ = J.details(net.P)
    net.normals()
    put(ob, net.P + net.N * (np.clip(h, 0, 0.004) * 0.8)[:, None])
    F = np.array([p.vertices[:] for p in ob.data.polygons])
    drop_faces(ob, J.solid(net.P)[F].mean(1) < 0.0)
    clean_edge(ob, J)
    decimate(ob, target)
    me = ob.data
    fc = np.array([p.center for p in me.polygons])
    side, ang, _ = J.coords(fc)
    cut_and_unwrap(ob, (side > 0) * 1 + (np.abs(ang) > 92) * 2, lambda x: 0.92)
    # the cloth has an edge you can see, and threads hang from it
    bm = bmesh.new()
    bm.from_mesh(me)
    lay = bm.loops.layers.uv[0]
    r = np.random.default_rng(4)
    rim = [e for e in bm.edges if len(e.link_faces) == 1]
    inner = {}
    bm.normal_update()
    for e in rim:
        for v in e.verts:
            if v not in inner:
                inner[v] = bm.verts.new(v.co - v.normal * 0.0036)
    for e in rim:
        l = e.link_loops[0]
        a, b = l.vert, l.link_loop_next.vert
        ua, ub = l[lay].uv.copy(), l.link_loop_next[lay].uv.copy()
        f = bm.faces.new((b, a, inner[a], inner[b]))
        f.smooth = True
        for lp, u in zip(f.loops, (ub, ua, ua, ub)):
            lp[lay].uv = u
        mid = (a.co + b.co) * 0.5
        if mid.z < WAIST - 0.05:
            for _ in range(int(r.integers(0, 2))):
                p = a.co.lerp(b.co, r.random())
                w = (b.co - a.co).normalized() * 0.0009
                tip = p + Vector((r.normal(0, 0.004), r.normal(0, 0.004), -r.uniform(0.006, 0.030)))
                f = bm.faces.new([bm.verts.new(x) for x in (p - w, p + w, tip)])
                f.smooth = True
                for lp in f.loops:
                    lp[lay].uv = ua.lerp(ub, 0.5)
    bm.to_mesh(me)
    bm.free()
    print("jeans triangles", sum(len(p.vertices) - 2 for p in me.polygons))
    return ob


# ------------------------------------------------------------------ colour

def paint_body(d, data):
    P, m = d["P"], d
    net_T = d["T"]
    a, b, c = (P[net_T[:, i]] for i in range(3))
    f = np.cross(b - a, c - a)
    N = np.stack([sum(np.bincount(net_T[:, i], f[:, k], len(P)) for i in range(3)) for k in range(3)], 1)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    n1, n2, n3, n4 = nz(P, 0.15, 1), nz(P, 0.042, 2), nz(P, 0.011, 3, 3), nz(P, 0.0036, 4, 2)
    # what is high and what is low, from the shape itself
    E = np.unique(np.sort(np.concatenate([net_T[:, [0, 1]], net_T[:, [1, 2]], net_T[:, [2, 0]]]), axis=1), axis=0)
    deg = np.maximum(np.bincount(E.ravel(), minlength=len(P)), 1)
    def around(x):
        return np.stack([(np.bincount(E[:, 0], x[E[:, 1], k], len(P)) + np.bincount(E[:, 1], x[E[:, 0], k], len(P))) / deg for k in range(3)], 1)
    s = P.copy()
    for i in range(24):
        s += (around(s) - s) * 0.75
        if i == 3:
            tight = ((s - P) * N).sum(1) / 0.0006
    broad = ((s - P) * N).sum(1) / 0.0028
    for i in range(70):
        s += (around(s) - s) * 0.75
    valley = np.clip(((s - P) * N).sum(1) / 0.0052, -1, 1)              # between the ribs, beside the tendons
    low, high = np.clip(broad * 0.7 + tight * 0.35, 0, 1), np.clip(-broad, 0, 1)
    wound, cord, crust = m["m_wound"], m["m_cord"], m["m_crust"]
    col = mix(np.tile(v3(0.430, 0.335, 0.240), (len(P), 1)), (0.335, 0.225, 0.172), smooth(-0.35, 0.45, n1))
    col = mix(col, (0.520, 0.435, 0.320), smooth(0.05, 0.5, n2) * 0.60)
    col = mix(col, (0.235, 0.195, 0.095), smooth(0.2, 0.6, nz(P, 0.09, 5, 2)) * 0.45)
    # blood under the skin: hands, shins, knees, neck, round every wound
    far = np.clip(m["m_hand"] * 0.95 + smooth(1.00, 0.88, P[:, 2]) * (m["m_arm"] < 0.4) * (0.80 - 0.18 * smooth(0.34, 0.10, P[:, 2])) + smooth(1.52, 1.62, P[:, 2]) * (np.abs(P[:, 0]) < 0.09) * 0.22 * (1 - 0.7 * m["m_head"]), 0, 1)
    ring = wound.copy()
    for _ in range(40):
        ring = (np.bincount(E[:, 0], ring[E[:, 1]], len(P)) + np.bincount(E[:, 1], ring[E[:, 0]], len(P))) / deg * 0.5 + ring * 0.5
    ring = np.clip(ring * 2.6, 0, 1)
    halo = np.clip(cord, 0, 1)
    for _ in range(14):
        halo = (np.bincount(E[:, 0], halo[E[:, 1]], len(P)) + np.bincount(E[:, 1], halo[E[:, 0]], len(P))) / deg * 0.5 + halo * 0.5
    halo = np.clip(halo * 2.4, 0, 1) * (1 - smooth(0.1, 0.5, cord))
    blots = smooth(0.02, 0.42, nz(P, 0.070, 6, 4) + 0.35 * n3)
    calm = 1 - 0.80 * m["m_head"]                               # the face is skin like the neck's, not one wound
    raw = np.clip(calm * far * (0.72 + 0.60 * n2 + 0.3 * n1) + ring * 0.95 * calm + blots * 0.46 + halo * 0.45 + smooth(0.3, 1.0, m["m_arm"]) * 0.10, 0, 1)
    col = mix(col, (0.205, 0.036, 0.024), raw * 0.90)
    col = mix(col, (0.120, 0.082, 0.098), smooth(0.05, 0.42, nz(P, 0.085, 7, 3)) * 0.66)
    col = mix(col, (0.270, 0.250, 0.110), smooth(0.10, 0.45, nz(P, 0.065, 17, 3)) * 0.45)          # old bruises, gone yellow
    mott = smooth(0.26, 0.02, lace(P + np.stack([n2, n3, n1], 1) * 0.005, 0.021, 8))
    col = mix(col, (0.190, 0.050, 0.045), mott * smooth(-0.3, 0.3, n1 + n2) * 0.42)
    col = mix(col, (0.560, 0.440, 0.310), np.maximum(high * 0.5, smooth(0.10, 0.75, -valley) * 0.55) * (1 - raw * 0.5))
    skin_only = (1 - 0.8 * m["m_head"])
    col = mix(col, (0.235, 0.050, 0.068), smooth(0.02, 0.55, valley + 0.18 * n3) * 0.86 * skin_only)
    twig = np.stack([n3, n4, n2], 1) * 0.004
    vein = np.maximum(smooth(0.050, 0.0, np.abs(nz(P * v3(1, 1, 0.55) + twig, 0.050, 51, 2))), 0.7 * smooth(0.045, 0.0, np.abs(nz(P + twig, 0.026, 52, 2)))) * smooth(-0.25, 0.20, nz(P, 0.11, 53, 2)) * skin_only * (1 - wound)
    col = mix(col, (0.150, 0.048, 0.085), vein * 0.62)
    # crusts, dark at the edge, yellow where they flake
    col = mix(col, (0.110, 0.038, 0.022), crust * smooth(-0.35, 0.25, n3) * 0.70)
    col = mix(col, (0.420, 0.300, 0.150), crust * smooth(0.22, 0.5, n3) * 0.6)
    col = mix(col, (0.090, 0.012, 0.020), np.clip(low * 1.25, 0, 1) * 0.80)
    # the cords
    rope = mix(np.tile(v3(0.500, 0.350, 0.235), (len(P), 1)), (0.330, 0.140, 0.100), smooth(-0.05, 0.55, n2 + 0.4 * n3))
    col = col + (rope - col) * (smooth(0.25, 0.9, cord) * 0.86)[:, None]
    # open flesh
    meat = mix(np.tile(v3(0.205, 0.017, 0.015), (len(P), 1)), (0.380, 0.062, 0.046), smooth(0.0, 0.5, nz(P * v3(1, 1, 0.35), 0.0045, 92, 2)))
    meat = mix(meat, (0.028, 0.002, 0.003), np.clip(broad * 0.55 - 0.15, 0, 1))
    meat = mix(meat, (0.460, 0.300, 0.170), smooth(0.42, 0.62, nz(P * v3(1, 1, 0.3), 0.0040, 93, 2)) * 0.45)
    col = col + (meat - col) * np.clip(wound * 1.15, 0, 1)[:, None]
    # raw all round the mouth and up into the cleft
    split = np.exp(-(((P - (data["T"]["head"] + (v3(0, -0.150, 1.528) - data["S"]["head"]) * SCALE)) / v3(0.021, 0.040, 0.012)) ** 2).sum(1))
    col = col + (meat * 0.8 - col) * np.clip(split * 1.25, 0, 1)[:, None]
    lips = np.maximum(smooth(0.72, 1.0, m["m_lip"] + 0.30 * n3) * (1 - m["m_mouth"]), split * 0.6)
    col = mix(col, (0.235, 0.062, 0.052), lips * 0.80)
    chap = smooth(0.22, 0.02, np.abs(nz(P * v3(1, 0.5, 0.16), 0.0034, 47, 2)))
    col = mix(col, (0.085, 0.012, 0.012), lips * chap * 0.75)
    col = mix(col, (0.420, 0.260, 0.190), lips * smooth(0.15, 0.5, nz(P, 0.0050, 48, 2)) * 0.45)
    col = mix(col, (0.200, 0.030, 0.030), smooth(0.02, 0.25, m["m_mouth"]))
    col = mix(col, (0.045, 0.006, 0.008), smooth(0.30, 0.9, m["m_mouth"]))
    col = mix(col, (0.110, 0.055, 0.022), smooth(0.4, 0.9, m["m_nail"]) * 0.85)
    # the bare scalp: grey, thin, veins showing
    scalp = m["m_head"] * np.maximum(smooth(1.72, 1.76, P[:, 2]), smooth(1.665, 1.715, P[:, 2]) * smooth(-0.050, 0.0, P[:, 1])) * (1 - m["m_ear"])
    skull = mix(np.tile(v3(0.490, 0.455, 0.375), (len(P), 1)), (0.370, 0.330, 0.255), smooth(-0.2, 0.4, n2 + 0.4 * n3))
    skull = mix(skull, (0.230, 0.110, 0.085), smooth(0.12, 0.45, nz(P, 0.036, 43, 3)) * 0.70)
    peel = lace(P + np.stack([n2, n3, n1], 1) * 0.006, 0.040, 44)
    skull = mix(skull, (0.580, 0.550, 0.460), smooth(0.16, 0.07, peel) * 0.55)
    skull = mix(skull, (0.120, 0.050, 0.040), smooth(0.050, 0.005, peel) * 0.70)
    skull = mix(skull, (0.150, 0.110, 0.115), smooth(0.050, 0.0, np.abs(nz(P, 0.048, 41, 3))) * 0.55)
    stubble = smooth(0.10, 0.45, nz(P * v3(1, 1, 0.16), 0.0017, 45, 2)) * smooth(-0.2, 0.25, nz(P, 0.045, 46, 2))
    skull = mix(skull, (0.190, 0.165, 0.135), stubble * 0.32)
    col = col + (skull - col) * (scalp * 0.95 * (1 - np.clip(ring, 0, 1)))[:, None]
    # between the cords of the neck the skin has gone: dark and wet from the jaw to the collarbones
    neck = smooth(1.480, 1.520, P[:, 2]) * smooth(1.690, 1.640, P[:, 2]) * smooth(0.115, 0.085, np.abs(P[:, 0])) * smooth(0.005, -0.035, P[:, 1]) * smooth(-0.55, -0.05, n2 + 0.4 * n3 - 0.5 * np.abs(P[:, 0]) / 0.1 + 0.2)
    flesh = mix(np.tile(v3(0.200, 0.050, 0.048), (len(P), 1)), (0.330, 0.170, 0.125), smooth(0.0, 0.5, nz(P * v3(1, 1, 0.22), 0.0060, 94, 3)))
    flesh = mix(flesh, (0.055, 0.007, 0.012), np.clip(low * 1.1 + 0.25 * smooth(0.0, 0.5, n3), 0, 1))
    neck = neck * (1 - 0.75 * smooth(0.3, 0.9, cord))
    col = col + (flesh - col) * (0.92 * neck)[:, None]
    mud = np.clip(smooth(0.30, 0.0, P[:, 2]) * (0.45 + 0.6 * n2) + smooth(0.05, 0.6, n1 * 0.6 + n2 * 0.5) * 0.42, 0, 1)
    col = mix(col, (0.050, 0.034, 0.020), mud * 0.62)
    col = np.clip(col * (1 + 0.20 * n4 + 0.10 * n3)[:, None], 0.004, 1)
    # the child's watch: a strip of old plastic the flesh has closed over
    G = data["T"]
    A, B = G["fore"], G["hand"]
    t = ((P - A) @ unit(B - A)) / np.linalg.norm(B - A)
    axis = unit(B - A)
    rel = P - A - ((P - A) @ axis)[:, None] * axis
    strap = (np.abs(t - 0.925 - 0.010 * np.sin(np.arctan2(rel[:, 2], rel[:, 1]) + 1)) < 0.024) & (m["m_arm"] > 0.5) & (P[:, 0] > 0) & (n2 + 0.5 * n3 < 0.34)
    col = np.where(strap[:, None], mix(np.tile(v3(0.030, 0.105, 0.150), (len(P), 1)), (0.040, 0.030, 0.024), smooth(-0.1, 0.5, n3 + n2)), col)
    runs = smooth(0.16, 0.42, nz(P * v3(1, 1, 0.20), 0.026, 12, 3))              # wet has run down him here and there; the rest is dry
    # a wet film that has broken up: beads and patches at a finger's width, wettest in the hollows and where it has run
    film = smooth(0.02, 0.26, nz(P * v3(1, 1, 0.6), 0.013, 54, 3) + 0.30 * n2 + 0.22 * np.clip(valley, 0, 1) + 0.30 * runs) * (1 - 0.6 * m["m_head"]) * (1 - crust * 0.7)
    rough = 0.66 + 0.08 * n2 + 0.08 * n3 + 0.10 * n4 - 0.40 * film - 0.10 * runs - wound * 0.42 - cord * 0.12 + crust * 0.18 + mud * 0.24 - lips * 0.18 - smooth(0.1, 0.6, m["m_mouth"]) * 0.2 - neck * smooth(-0.1, 0.35, n3) * 0.42
    thin = np.clip(m["m_ear"] * 0.8 + 0.30 * smooth(0.6, 1.0, m["m_hand"]) + 0.12, 0, 1) * (1 - mud) * (1 - crust * 0.5)
    return P + N * (strap * 0.0016 + vein * 0.0009 * (1 - strap))[:, None], net_T, col, np.clip(np.where(strap, 0.55, rough), 0.10, 1), thin


def store(me, col, rough, thin):
    for name, val in (("c_r", col[:, 0]), ("c_g", col[:, 1]), ("c_b", col[:, 2]), ("c_rough", rough), ("c_thin", thin)):
        (me.attributes.get(name) or me.attributes.new(name, "FLOAT", "POINT")).data.foreach_set("value", np.clip(val, 0, 1).astype(np.float32))


# ------------------------------------------------------------------ growth on the body

def surface(tree, p):
    h = tree.find_nearest(Vector(p))
    return np.array(h[0]), np.array(h[1])


def curl(p, d, up, length, turns, n, r):
    """A tendril: leaves the skin along d, winds one way, then the other."""
    out = [np.array(p)]
    d = unit(d)
    axis = unit(np.cross(d, up) + r.normal(0, 0.35, 3))
    step = length / (n - 1)
    swap = r.uniform(0.35, 0.60)
    for i in range(1, n):
        t = i / (n - 1)
        a = turns * 2 * math.pi / (n - 1) * (0.9 if t < swap else -(1.0 + 2.2 * (t - swap)))      # tightest at the tip
        c, s = math.cos(a), math.sin(a)
        d = unit(d * c + np.cross(axis, d) * s + axis * (axis @ d) * (1 - c) + r.normal(0, 0.05, 3))
        axis = unit(axis + r.normal(0, 0.30, 3))
        out.append(out[-1] + d * step)
    return np.array(out)


def head_script():
    """hunter_head.py as a library: its shelves and materials."""
    sys.argv = ["", "--", WORK, "none"]
    import hunter_head
    return hunter_head


def body_growth(data, order, W, tree, P):
    """Shelves on the shoulders, stubs on the arms and shins, tendrils in the air."""
    import pickle
    hh = head_script()
    book = pickle.load(open(os.path.join(WORK, "growth.pkl"), "rb"))
    small, wear = list(book["small"].values()), book["table"]["cord"]
    r = np.random.default_rng(23)
    G = data["T"]
    kd = KDTree(len(P))
    for i, p in enumerate(P.tolist()):
        kd.insert(p, i)
    kd.balance()
    co, faces, uvs, wts, chains = [], [], [], [], {}
    extra = 24
    def add(c, f, u, w):
        n = len(co)
        co.extend(np.asarray(c).tolist())
        faces.extend([tuple(int(x) + n for x in q) for q in f])
        uvs.extend(u)
        wts.extend(w)
    def rooted(p, n):
        w = np.zeros(len(order) + extra)
        w[:len(order)] = four(W[kd.find(Vector(p))[1]][None])[0]
        return [w] * n
    def bracket(p, out, length, which, lift=0.35):
        """A small shelf that lies along the skin like a scale, its rim just clear of it."""
        q, nrm = surface(tree, p)
        t = unit(np.array(out, float) - nrm * (np.array(out, float) @ nrm))
        m = small[which % len(small)]
        A, N = unit(t * math.cos(lift) + nrm * math.sin(lift)), unit(nrm * math.cos(lift) - t * math.sin(lift))
        k = length * v3(1, r.uniform(0.85, 1.25), r.uniform(0.8, 1.4))
        c = (q - nrm * 0.0035 - t * 0.10 * length) + (m["co"] * k) @ np.stack([A, np.cross(N, A), N])
        add(c, m["faces"], m["uv"].tolist(), rooted(q, len(c)))
    def tendril(p, d, length, rad, turns, chain=None, n=11, ns=6):
        q, nrm = surface(tree, p)
        path = curl(q - nrm * 0.005, nrm * 0.8 + np.array(d), v3(0, 0, 1), length, turns, n, r)
        rr = [rad * (1.0 - 0.55 * i / (n - 1)) * (1.30 if i == 0 else 0.42 if i == n - 1 else r.uniform(0.88, 1.10)) for i in range(n)]
        c, f, u, _ = hh.tube(path, rr, ns, wear)
        w = rooted(q, len(c))
        if chain is not None:
            w = []
            for i in range(n):
                x = i / (n - 1) * 3
                v = np.zeros(len(order) + extra)
                k = min(int(x), 2)
                fr = x - k
                if i == 0:
                    v = rooted(q, 1)[0]
                else:
                    lo, hi = (k, min(k + 1, 2)) if fr > 0.5 else (max(k - 1, 0), k)
                    t = fr - 0.5 if fr > 0.5 else fr + 0.5
                    v[len(order) + chain * 3 + lo] += 1 - t
                    v[len(order) + chain * 3 + hi] += t
                w += [v] * ns
            joints = [path[int(round((n - 1) * k / 3))] for k in range(4)]
            chains[chain] = (joints, order[int(np.argmax(rooted(q, 1)[0][:len(order)]))])
        add(c, f, u, w)
    known = [0.0, 0.085, 0.565, 1.055, 1.115, 1.185, 1.30, 1.405, 1.60, 1.712, 1.9]
    here = [0.0] + [G[k][2] for k in ("ankle", "knee", "leg", "hips", "spine1", "spine2", "chest", "neck", "head", "head_end")]
    at = lambda x, y, z: v3(x * 1.12, y * 1.10, np.interp(z, known, here))
    for side, s in (("L", 1.0), ("R", -1.0)):
        i = 0 if s > 0 else 50
        for x, y, z, ln, ox, oy in ((0.150, -0.020, 1.605, 0.046, 0.6, -0.1), (0.186, -0.010, 1.596, 0.056, 1.0, 0.05), (0.205, 0.030, 1.575, 0.054, 1.0, 0.3), (0.208, -0.040, 1.565, 0.052, 0.9, -0.4),
                (0.165, 0.050, 1.592, 0.046, 0.7, 0.6), (0.220, 0.005, 1.545, 0.058, 1.0, 0.0), (0.216, -0.030, 1.515, 0.046, 1.0, -0.3), (0.220, 0.035, 1.505, 0.048, 1.0, 0.3), (0.222, 0.000, 1.480, 0.042, 1.0, 0.0),
                (0.120, 0.080, 1.560, 0.040, 0.3, 1.0), (0.085, 0.095, 1.440, 0.036, 0.3, 1.0)):
            i += 1
            bracket(at((x + r.normal(0, 0.006)) * s, y, z + r.normal(0, 0.008)), v3(0.40 * s, 0.10 * oy, -1.0), ln * r.uniform(0.66, 0.90), i, r.uniform(0.34, 0.62))
        A, F, H = flip(G["arm"], side), flip(G["fore"], side), flip(G["hand"], side)
        K, An = flip(G["knee"], side), flip(G["ankle"], side)
        out = v3(s, 0, 0)
        for k in range(6 if s > 0 else 4):                # down the outside of the forearm, each over the next
            t = 0.16 + 0.105 * k + r.normal(0, 0.015)
            bracket(F + (H - F) * t + out * 0.05 + v3(0, r.normal(0.0, 0.020), 0), unit(H - F) + v3(0, r.normal(0, 0.18), 0), r.uniform(0.025, 0.038) * (1 - 0.35 * t), k + (0 if s > 0 else 1), r.uniform(0.22, 0.42))
        for k in range(4 if s > 0 else 2):
            bracket(K + (An - K) * (0.16 + 0.12 * k) + out * 0.06 + v3(0, r.normal(0, 0.018), 0), v3(0.2 * s, r.normal(0, 0.2), -1.0), r.uniform(0.022, 0.032), k + 2, r.uniform(0.22, 0.40))
        for k in range(4):                                # and thin ones that curl
            tendril(F + (H - F) * r.uniform(0.15, 0.75) + out * 0.05 + v3(0, r.normal(0.0, 0.025), 0), v3(0.8 * s, r.normal(0, 0.5), 0.6), r.uniform(0.045, 0.080), 0.0030, r.choice([-1, 1]) * r.uniform(0.7, 1.0), None, 11, 4)
        c0 = 0 if s > 0 else 4
        tendril(at(0.125 * s, -0.02, 1.62), v3(0.5 * s, -0.1, 1.2), 0.250, 0.0078, 0.80 * s, c0, 18)
        tendril(at(0.185 * s, 0.03, 1.60), v3(1.0 * s, 0.1, 0.8), 0.220, 0.0068, -0.85 * s, c0 + 1, 18)
        tendril(at(0.215 * s, 0.02, 1.53), v3(1.1 * s, 0.3, -0.1), 0.200, 0.0050, 0.90 * s, c0 + 2, 14, 5)
        tendril(A + (F - A) * 0.62 + out * 0.05, v3(1.0 * s, 0.1, 0.1), 0.150, 0.0042, -0.80 * s, c0 + 3, 12, 5)
        for x, y, z, dx, dy, dz, ln in ((0.085, 0.05, 1.61, 0.2, 0.6, 0.9, 0.09), (0.150, -0.03, 1.60, 0.6, -0.5, 0.7, 0.08), (0.075, 0.09, 1.50, 0.5, 0.9, 0.0, 0.07), (0.110, 0.09, 1.45, 0.8, 0.7, -0.3, 0.06), (0.06, 0.09, 1.37, 0.6, 0.9, -0.2, 0.05)):
            tendril(at(x * s, y, z), v3(dx * s, dy, dz), ln * r.uniform(1.0, 1.5), 0.0042, r.choice([-1, 1]) * r.uniform(0.6, 1.0), None, 9, 5)
    def root(pts, rad, held, ns=7, n=13, lift=0.55, taper=0.75):
        """A cord like a root, half sunk in the neck, from the jaw to the collarbones. Each
        ring goes with the skin it lies on; the first ones with the bone it hangs from."""
        path = curve([v3(*p) for p in pts], n)
        t = np.linspace(0, 1, n)
        w = np.empty((n, len(order) + extra))
        for i in range(n):
            q, nrm = surface(tree, path[i])
            if lift is not None and (i > 0 or held == "chest"):
                path[i] = q + nrm * rad * lift * (0.35 + 0.65 * math.sin(math.pi * min(t[i] * 1.15, 1.0))) + (path[i] - q) * 0.20
            if i >= n - 2:                                      # its end goes under the skin
                path[i] = q - nrm * rad * (1.3 if i == n - 1 else 0.35)
            w[i] = rooted(q, 1)[0]
        first = np.zeros(len(order) + extra)
        first[order.index(held)] = 1
        k = smooth(0.42, 0.05, t)[:, None]
        w = w * (1 - k) + first * k
        for _ in range(3):
            w[1:-1] = 0.25 * w[:-2] + 0.5 * w[1:-1] + 0.25 * w[2:]
        path[1:-1] = path[1:-1] + r.normal(0, rad * 0.16, (n - 2, 3))
        rr = rad * (1.25 - taper * t) * np.array([r.uniform(0.86, 1.16) for _ in t])
        if lift is not None:                                     # broad where it rises out of the flesh and where it goes back
            rr = rr * (1 + 1.1 * np.abs(2 * t - 1) ** 4)
        rr[0], rr[-1] = rad * (0.30 if held == "chest" else 2.2 if lift is not None else 1.45), rad * (0.9 if lift is not None else 0.35)                  # it spreads where it leaves the jaw, and sinks in at the end
        c, f, u, ring = hh.tube(path, rr, ns, book["table"]["sinew"])
        w = np.stack([np.concatenate([four(x[None, :len(order)])[0], np.zeros(extra)]) for x in w])
        add(c, f, u, [w[i] for i in ring])
    for s in (1.0, -1.0):
        o = lambda *p: [((x + r.normal(0, 0.003)) * s, y, z + r.normal(0, 0.003)) for x, y, z in p]
        # the great one: off the shoulder, across the collarbone, into the breast; from it one up to the jaw
        root(o((0.150, -0.006, 1.572), (0.118, -0.046, 1.560), (0.092, -0.078, 1.532), (0.060, -0.098, 1.500), (0.036, -0.108, 1.462), (0.026, -0.108, 1.428)), 0.0145 if s > 0 else 0.0130, "chest", 8, 14, 0.30)
        root(o((0.082, -0.052, 1.632), (0.086, -0.058, 1.590), (0.094, -0.066, 1.555), (0.090, -0.080, 1.528)), 0.0092, "head", 7, 10, 0.22, 0.35)
        root(o((0.112, -0.052, 1.556), (0.146, -0.052, 1.532), (0.176, -0.040, 1.520)), 0.0072, "chest", 6, 8, 0.25)
        # sinews from the jaw down the throat
        root(o((0.062, -0.100, 1.560), (0.060, -0.088, 1.536), (0.052, -0.090, 1.512), (0.044, -0.100, 1.482)), 0.0105, "jaw", 6, 10, 0.20)
        root(o((0.036, -0.126, 1.532), (0.034, -0.104, 1.518), (0.026, -0.100, 1.496), (0.018, -0.106, 1.462)), 0.0082 if s > 0 else 0.0096, "jaw", 6, 10, 0.20)
        # thin ones that have come away and hang in a loop
        root(o((0.074, -0.090, 1.580), (0.092, -0.110, 1.548), (0.084, -0.116, 1.512), (0.058, -0.104, 1.490)), 0.0026, "jaw", 4, 10, None, 0.3)
        if s > 0:
            root(o((0.086, -0.060, 1.640), (0.106, -0.078, 1.590), (0.096, -0.092, 1.540), (0.104, -0.080, 1.505)), 0.0036, "head", 5, 11, None, 0.4)
    me = bpy.data.meshes.new("growth")
    me.from_pydata(co, [], faces)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array([x for f in uvs for x in f], np.float32).ravel())
    ob = show(me, "growth")
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    names = order + ["tendril%d_%d" % (c, k) for c in range(8) for k in range(3)]
    give_weights(ob, names, np.array(wts))
    print("body growth triangles", sum(len(f) - 2 for f in faces))
    return ob, chains


# ------------------------------------------------------------------ maps

def bake_mat(what):
    mat = bpy.data.materials.new("b_" + what)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    A = lambda n: _node(nt, "ShaderNodeAttribute", {"attribute_name": n}).outputs["Fac"]
    geo = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    def noise(scale, detail):
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
        nt.links.new(geo, n.inputs["Vector"])
        return n.outputs["Fac"] if "Fac" in n.outputs else n.outputs[0]
    if what == "normal":
        add = nt.nodes.new("ShaderNodeMath")
        nt.links.new(noise(170.0, 3.0), add.inputs[0])
        nt.links.new(noise(480.0, 1.0), add.inputs[1])
        b = nt.nodes.new("ShaderNodeBump")
        b.inputs["Distance"].default_value = 0.00075
        nt.links.new(add.outputs[0], b.inputs["Height"])
        d = nt.nodes.new("ShaderNodeBsdfDiffuse")
        nt.links.new(b.outputs[0], d.inputs["Normal"])
        nt.links.new(d.outputs[0], out.inputs[0])
        return mat
    e, c = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeCombineColor")
    if what == "color":
        for i, n in enumerate(("c_r", "c_g", "c_b")):
            nt.links.new(A(n), c.inputs[i])
    else:
        ao = _node(nt, "ShaderNodeAmbientOcclusion", {"samples": 12})
        ao.inputs["Distance"].default_value = 0.09
        nt.links.new(ao.outputs["AO"], c.inputs[0])
        nt.links.new(A("c_rough"), c.inputs[1])
        nt.links.new(A("c_thin"), c.inputs[2])
    nt.links.new(c.outputs[0], e.inputs[0])
    nt.links.new(e.outputs[0], out.inputs[0])
    return mat


def bake_one(high, low, maps, extrude, reach, fill=True):
    """Bake one pair into the sheets; first the low mesh's own nearest colours, so
    a ray that misses leaves skin behind and not a hole."""
    sc = bpy.context.scene
    if fill:
        n = len(high.data.vertices)
        co = np.empty(n * 3)
        high.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)[::4]
        kd = KDTree(len(co))
        for i, p in enumerate(co.tolist()):
            kd.insert(p, i)
        kd.balance()
        ix = np.array([kd.find(v.co)[1] for v in low.data.vertices]) * 4
        for name in ("c_r", "c_g", "c_b", "c_rough", "c_thin"):
            low.data.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", attr(high.data, name)[ix].astype(np.float32))
    for w, (im, src, dst) in maps.items():
        sc.cycles.samples = {"color": 3, "normal": 3, "surface": 8}[w]
        if fill and w != "normal":
            for o in bpy.data.objects:
                o.hide_render = o is not low
                o.select_set(o is low)
            own = src.copy()
            t = own.node_tree.nodes.new("ShaderNodeTexImage")
            t.image = im
            own.node_tree.nodes.active = t
            low.data.materials.clear()
            low.data.materials.append(own)
            bpy.context.view_layer.objects.active = low
            bpy.ops.object.bake(type="EMIT", use_selected_to_active=False, margin=8, use_clear=False)
        for o in bpy.data.objects:
            o.hide_render = o not in (high, low)
            o.select_set(o in (high, low))
        for o, m in ((high, src), (low, dst)):
            o.data.materials.clear()
            o.data.materials.append(m)
        bpy.context.view_layer.objects.active = low
        bpy.ops.object.bake(type="NORMAL" if w == "normal" else "EMIT", use_selected_to_active=True, cage_extrusion=extrude, max_ray_distance=reach, margin=8,
                            use_clear=False, normal_space="TANGENT")


def sheets(size):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.use_denoising = False
    maps = {}
    for w in ("color", "normal", "surface"):
        im = image("s_" + w, size, fill=(0.5, 0.5, 1, 1) if w == "normal" else (0.2, 0.12, 0.08, 1) if w == "color" else (1, 0.5, 0.1, 1))
        t = bpy.data.materials.new("t_" + w)
        t.use_nodes = True
        n = t.node_tree.nodes.new("ShaderNodeTexImage")
        n.image = im
        t.node_tree.nodes.active = n
        maps[w] = (im, bake_mat(w), t)
    return maps


def read(im):
    n = im.size[0]
    px = np.empty(n * n * 4, np.float32)
    im.pixels.foreach_get(px)
    return px.reshape(n, n, 4)[..., :3]


def save_low(obs, order, table, chains):
    """Keep the phone meshes between stages."""
    import pickle
    out = {}
    for ob in obs:
        me = ob.data
        uv = np.empty(len(me.loops) * 2)
        me.uv_layers[0].data.foreach_get("uv", uv)
        out[ob.name] = dict(co=[tuple(v.co) for v in me.vertices], faces=[tuple(p.vertices) for p in me.polygons], uv=uv,
                            groups=[g.name for g in ob.vertex_groups], w=[[(g.group, g.weight) for g in v.groups] for v in me.vertices])
    pickle.dump(dict(meshes=out, order=order, table=table, chains=chains), open(os.path.join(WORK, "low.pkl"), "wb"))


def load_low():
    import pickle
    d = pickle.load(open(os.path.join(WORK, "low.pkl"), "rb"))
    obs = {}
    for name, m in d["meshes"].items():
        me = bpy.data.meshes.new(name)
        me.from_pydata(m["co"], [], m["faces"])
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(m["uv"], np.float32))
        ob = show(me, name)
        for g in m["groups"]:
            ob.vertex_groups.new(name=g)
        for i, ws in enumerate(m["w"]):
            for g, w in ws:
                ob.vertex_groups[g].add([i], w, "REPLACE")
        obs[name] = ob
    return obs, d


def dress(data):
    """New growth on the phone mesh there already is: the body, its maps and its flat
    coordinates stay; only what the head has replaced is cut away."""
    order, table, W = body_weights(data)                         # first: it opens another file
    obs, d = load_low()
    m = load_level(MID)
    tree = BVHTree.FromPolygons([Vector(p) for p in m["P"]], m["T"].tolist())
    body = obs["body"]
    heads = {g.index for g in body.vertex_groups if g.name in ("head", "jaw")}
    on = np.array([sum(g.weight for g in v.groups if g.group in heads) for v in body.data.vertices])
    bad = gone_face(np.array([p.center for p in body.data.polygons]), np.array([on[list(p.vertices)].mean() for p in body.data.polygons]), data["T"]["head"], data["S"]["head"])
    drop_faces(body, bad)
    bpy.data.objects.remove(obs["growth"])
    growth, chains = body_growth(data, order, W, tree, m["P"])
    print("body triangles", len(body.data.polygons), "cut", int(bad.sum()))
    save_low((body, obs["jeans"], growth), d["order"], d["table"], chains)


def make_low(data):
    order, table, W = body_weights(data)
    d = load_level(MID)
    tree = BVHTree.FromPolygons([Vector(p) for p in d["P"]], d["T"].tolist())
    body = low_body(data, order, table, W)
    jeans = low_jeans(data, tree)
    kd = KDTree(len(d["P"]))
    for i, p in enumerate(d["P"].tolist()):
        kd.insert(p, i)
    kd.balance()
    jw = np.array([W[[i for _, i, _ in kd.find_n(v.co, 6)]].mean(0) for v in jeans.data.vertices])
    give_weights(jeans, order, four(jw))
    for o in bpy.data.objects:
        o.select_set(o in (body, jeans))
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="ADD", margin=0.002)
    bpy.ops.object.mode_set(mode="OBJECT")
    growth, chains = body_growth(data, order, W, tree, d["P"])
    save_low((body, jeans, growth), order, table, chains)
    return tree


# ------------------------------------------------------------------ out to the game

def rig_table(d):
    table = dict(d["table"])
    for c in sorted(d["chains"]):
        joints, parent = d["chains"][c]
        for k in range(3):
            table["tendril%d_%d" % (c, k)] = (np.array(joints[k]), np.array(joints[k + 1]), parent if k == 0 else "tendril%d_%d" % (c, k - 1))
    return table


def three_sizes(ob, middle, far):
    """Copies with fewer triangles for eight metres and for twenty."""
    out = [ob]
    for name, n in (("mid", middle), ("far", far)):
        c = ob.copy()
        c.data = ob.data.copy()
        c.name = c.data.name = ob.name + "_" + name
        bpy.context.collection.objects.link(c)
        decimate(c, n)
        out.append(c)
    ob.name = ob.data.name = ob.name + "_near"
    return out


def write_glb(path, obs, rig):
    for o in bpy.data.objects:
        o.select_set(o in obs or o is rig)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_animations=False, export_skins=True,
                              export_materials="EXPORT", export_vertex_color="NONE", export_tangents=False, export_apply=False)


def export(obs, d):
    turn = Matrix.Rotation(math.pi, 4, "Z")              # Godot faces the other way
    tm = np.array(turn.to_3x3())
    rig = make_armature("Hunter", {b: (tm @ h, tm @ t, p) for b, (h, t, p) in rig_table(d).items()})
    for name, ob in obs.items():
        ob.data.transform(turn)
        ob.data.materials.clear()
        ob.data.materials.append(bpy.data.materials.new(name))
        ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    for o in bpy.data.objects:
        o.select_set(o in obs.values())
    body = obs["body"]
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()
    all_sizes = three_sizes(body, 5600, 1700)
    for o in all_sizes:
        o.parent = rig
        o.modifiers.new("rig", "ARMATURE").object = rig
        print(o.name, "triangles", sum(len(p.vertices) - 2 for p in o.data.polygons))
    write_glb(os.path.join(OUT, "hunter.glb"), all_sizes, rig)
    print("bones", len(rig.data.bones))


def dressed_look(tag, obs):
    """The phone mesh in its own maps with the head on, in the picture's light."""
    hh = head_script()
    skin, growth = hh.dressed("skin", "hunter"), hh.dressed("growth", "growth")
    for name, ob in obs.items():
        ob.data.materials.clear()
        ob.data.materials.append(growth if name == "growth" else skin)
        ob.hide_render = False
    table = __import__("pickle").load(open(os.path.join(WORK, "growth.pkl"), "rb"))["table"]
    _, ctx = hh.dress_up(hh.low_parts(), table, growth)
    bpy.data.objects.remove(ctx)
    hh.studio(2.6)
    look(tag, None, False)


if __name__ == "__main__":
    import pickle
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    if STAGE == "shape":
        show(sculpt(), "high")
        look("b")
    elif STAGE != "none":
        data = pickle.load(open(os.path.join(WORK, "body.pkl"), "rb"))
    if STAGE == "low":
        make_low(data)
        look("l")
    if STAGE == "dress":
        dress(data)
    if STAGE == "bake":
        obs, d = load_low()
        maps = sheets(2048)
        m = load_level(MID)
        tree = BVHTree.FromPolygons([Vector(p) for p in m["P"]], m["T"].tolist())
        del m
        P, T, col, rough, thin = paint_body(load_level(HIGH), data)
        high = fast_mesh("high", P, T)
        store(high.data, col, rough, thin)
        del P, T, col
        bake_one(high, obs["body"], maps, 0.009, 0.024)
        me = high.data
        bpy.data.objects.remove(high)
        bpy.data.meshes.remove(me)
        high = high_jeans(data, tree)
        bake_one(high, obs["jeans"], maps, 0.008, 0.020)
        bpy.data.objects.remove(high)
        color, normal, surface = (read(maps[w][0]) for w in ("color", "normal", "surface"))
        color = color * (v3(0.50, 0.31, 0.35) + v3(0.50, 0.69, 0.65) * surface[..., :1])
        os.makedirs(OUT, exist_ok=True)
        save_png(os.path.join(OUT, "hunter_color.png"), color, True)
        save_png(os.path.join(OUT, "hunter_normal.png"), normal, False)
        save_png(os.path.join(OUT, "hunter_surface.png"), surface.reshape(1024, 2, 1024, 2, 3).mean((1, 3)), False)
    if STAGE == "look":
        obs, d = load_low()
        dressed_look("d", obs)
    if STAGE == "export":
        obs, d = load_low()
        export(obs, d)
