#!/usr/bin/env python3
"""Sculpt, rig, bake and export the hunter in Blender.

It was the small child of a family that fled this building. It was left behind
and grew up alone in the dark: 2.3 m of it, on a child's rib cage, with a child's
quiet lower face, no eyes, and what is left of its cardigan grown into its arms.

    blender -b --factory-startup -P tools/models/build_hunter.py -- BASE.blend WORK_DIR [sculpt|bake|export|all]

BASE.blend is the CC0 "Human Base Meshes" bundle from blender.org (demo files);
only GEO-body_male_realistic is used. Everything else is done here, by numbers:
the body is starved bone by bone, the eyes are grown over, bones, tendons and
veins are drawn on the dense mesh as strokes, then the whole sculpt is grown to
its final skeleton, ivy walks over it, and all of it is baked down to a skinned
mesh for a phone.

Blender space while building: it faces -Y, Z is up, its left is +X.
"""
import math
import os
import random
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ARGS = sys.argv[sys.argv.index("--") + 1:]
BASE, WORK = ARGS[0], ARGS[1]
STAGE = ARGS[2] if len(ARGS) > 2 else "all"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "models", "own", "hunter")
RNG = np.random.default_rng(1047)
random.seed(1047)
HIGH, MID = 3, 2
HEAD = 1.10          # the head is a little too large for it


def v3(*a):
    return np.array(a, float)


def unit(v):
    return v / max(np.linalg.norm(v), 1e-9)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# ------------------------------------------------------------------ meshes

class Net:
    """Points, quads and the sums over neighbours that sculpting needs."""

    def __init__(self, me):
        n = len(me.vertices)
        self.P = np.empty(n * 3)
        me.vertices.foreach_get("co", self.P)
        self.P = self.P.reshape(-1, 3)
        self.E = np.empty(len(me.edges) * 2, np.int64)
        me.edges.foreach_get("vertices", self.E)
        self.E = self.E.reshape(-1, 2)
        me.calc_loop_triangles()
        self.T = np.empty(len(me.loop_triangles) * 3, np.int64)
        me.loop_triangles.foreach_get("vertices", self.T)
        self.T = self.T.reshape(-1, 3)
        self.deg = np.bincount(self.E.ravel(), minlength=n).astype(float)
        # one fixed neighbour per point, so a frame can follow the surface
        self.mate = np.zeros(n, np.int64)
        self.mate[self.E[:, 1]] = self.E[:, 0]
        self.mate[self.E[:, 0]] = self.E[:, 1]
        self.normals()

    def normals(self):
        a, b, c = (self.P[self.T[:, i]] for i in range(3))
        f = np.cross(b - a, c - a)
        N = np.zeros_like(self.P)
        for i in range(3):
            for k in range(3):
                N[:, k] += np.bincount(self.T[:, i], f[:, k], len(N))
        self.N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
        return self.N

    def around(self, x):
        out = np.empty_like(x)
        cols = [x] if x.ndim == 1 else [x[:, k] for k in range(x.shape[1])]
        res = []
        for c in cols:
            s = np.bincount(self.E[:, 0], c[self.E[:, 1]], len(c)) + np.bincount(self.E[:, 1], c[self.E[:, 0]], len(c))
            res.append(s / np.maximum(self.deg, 1.0))
        if x.ndim == 1:
            return res[0]
        for k, r in enumerate(res):
            out[:, k] = r
        return out

    def relax(self, w, times):
        """Smooth where w is 1."""
        w = w[:, None] if np.ndim(w) == 1 else w
        for _ in range(times):
            self.P += (self.around(self.P) - self.P) * w

    def frames(self):
        t = self.P[self.mate] - self.P
        t -= self.N * (t * self.N).sum(1, keepdims=True)
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-12)
        return t, np.cross(self.N, t), self.N


def subdivided(cage, coords, level, attrs=None, kind="SUBSURF"):
    """The cage at the given coordinates, subdivided, as a new mesh."""
    me = cage.copy()
    me.vertices.foreach_set("co", np.asarray(coords, np.float32).ravel())
    for name, val in (attrs or {}).items():
        a = me.attributes.new(name, "FLOAT", "POINT")
        a.data.foreach_set("value", np.asarray(val, np.float32))
    ob = bpy.data.objects.new("tmp", me)
    bpy.context.collection.objects.link(ob)
    m = ob.modifiers.new("s", "SUBSURF")
    m.levels = m.render_levels = level
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    res = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    bpy.data.objects.remove(ob)
    return res


def attr(me, name):
    v = np.empty(len(me.vertices), np.float32)
    me.attributes[name].data.foreach_get("value", v)
    return v.astype(float)


# ------------------------------------------------------------------ the base body

def load_base():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    with bpy.data.libraries.load(BASE) as (src, dst):
        dst.objects = ["GEO-body_male_realistic"]
    ob = dst.objects[0]
    bpy.context.collection.objects.link(ob)
    ob.location = (0, 0, 0)
    return ob


def rings_from(net, start, times):
    """Graph distance from a set of points, up to `times`."""
    d = np.full(len(net.P), times + 1.0)
    d[start] = 0.0
    for k in range(times):
        a, b = net.E[:, 0], net.E[:, 1]
        near = d <= k
        hit = np.concatenate([b[near[a]], a[near[b]]])
        d[hit] = np.minimum(d[hit], k + 1)
    return d


def membrane(net, inside):
    """Stretch skin straight across a hole's worth of points."""
    ix = np.where(inside)[0]
    pos = {int(v): i for i, v in enumerate(ix)}
    A = np.zeros((len(ix), len(ix)))
    B = np.zeros((len(ix), 3))
    for a, b in net.E:
        for p, q in ((int(a), int(b)), (int(b), int(a))):
            if p in pos:
                A[pos[p], pos[p]] += 1.0
                if q in pos:
                    A[pos[p], pos[q]] -= 1.0
                else:
                    B[pos[p]] += net.P[q]
    net.P[ix] = np.linalg.solve(A, B)


def uv_islands(me):
    bm = bmesh.new()
    bm.from_mesh(me)
    lay = bm.loops.layers.uv[0]
    bm.faces.ensure_lookup_table()
    ids = np.full(len(bm.faces), -1)
    n = 0
    for f in bm.faces:
        if ids[f.index] >= 0:
            continue
        ids[f.index] = n
        stack = [f]
        while stack:
            for l in stack.pop().loops:
                for o in l.edge.link_loops:
                    if ids[o.face.index] >= 0:
                        continue
                    if (l[lay].uv - o.link_loop_next[lay].uv).length < 1e-4 and (l.link_loop_next[lay].uv - o[lay].uv).length < 1e-4:
                        ids[o.face.index] = n
                        stack.append(o.face)
        n += 1
    seams = []
    for e in bm.edges:
        if len(e.link_loops) != 2:
            continue
        l, o = e.link_loops
        if (l[lay].uv - o.link_loop_next[lay].uv).length > 1e-4 or (l.link_loop_next[lay].uv - o[lay].uv).length > 1e-4:
            seams.append(e.index)
    bm.free()
    return ids, seams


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
    """Where those joints end up: 1.93 m, legs and arms too long, a stoop."""
    T = {
        "leg": v3(0.080, 0.018, 1.055), "knee": v3(0.098, 0.002, 0.565), "ankle": v3(0.118, 0.055, 0.085),
        "hips": v3(0, 0.024, 1.115), "spine1": v3(0, 0.03, 1.185), "spine2": v3(0, 0.045, 1.30), "chest": v3(0, 0.052, 1.405),
        "neck": v3(0, 0.02, 1.60), "head": v3(0, -0.058, 1.712),
        "clav": v3(0.02, -0.018, 1.565), "arm": v3(0.163, 0.022, 1.545),
    }
    T["head_end"] = T["head"] + (S["head_end"] - S["head"]) * 1.02
    T["jaw"] = T["head"] + (S["jaw"] - S["head"]) * v3(1, 1.0, 1.02)
    T["jaw_end"] = T["head"] + (S["jaw_end"] - S["head"]) * v3(1, 1.0, 1.06)
    T["ear"] = T["head"] + (S["ear"] - S["head"]) * v3(0.95, 1, 1.02)
    T["ear_end"] = T["ear"] + v3(0.06, 0.03, 0.085)
    T["fore"] = T["arm"] + unit(S["fore"] - S["arm"]) * 0.36
    T["hand"] = T["fore"] + unit(S["hand"] - S["fore"]) * 0.35
    foot = lambda p: T["ankle"] + (p - S["ankle"]) * v3(1.0, 1.12, 1.0)
    T["toe"], T["toe_end"] = foot(S["toe"]), foot(S["toe_end"])
    T["ankle_src"] = S["ankle"]
    for f in FINGERS:
        T[f + "0"] = T["hand"] + (S[f + "0"] - S["hand"]) * 1.2
        grow = 1.58 if f != "thumb" else 1.3
        for k in (1, 2, 3):
            T[f + str(k)] = T[f + str(k - 1)] + (S[f + str(k)] - S[f + str(k - 1)]) * grow
    return T


def grown_joints(T):
    """The body it ended with: about 2.3 m if it ever stood straight."""
    G = {
        "leg": v3(0.074, 0.018, 1.288), "knee": v3(0.088, -0.008, 0.722), "ankle": v3(0.102, 0.056, 0.085),
        "hips": v3(0, 0.024, 1.345), "spine1": v3(0, 0.032, 1.410), "spine2": v3(0, 0.052, 1.520), "chest": v3(0, 0.064, 1.620),
        "neck": v3(0, 0.030, 1.808), "head": v3(0, -0.085, 1.995),
        "clav": v3(0.018, -0.008, 1.775), "arm": v3(0.130, 0.036, 1.748),
    }
    for k in ("head_end", "jaw", "jaw_end", "ear", "ear_end"):
        G[k] = G["head"] + (T[k] - T["head"]) * HEAD
    G["fore"] = G["arm"] + unit(T["fore"] - T["arm"]) * 0.44
    G["hand"] = G["fore"] + unit(T["hand"] - T["fore"]) * 0.50
    for k in ("toe", "toe_end"):
        G[k] = G["ankle"] + (T[k] - T["ankle"]) * v3(1.0, 1.12, 1.0)
    for f in FINGERS:
        G[f + "0"] = G["hand"] + (T[f + "0"] - T["hand"]) * 1.10
        for k in (1, 2, 3):
            G[f + str(k)] = G[f + str(k - 1)] + (T[f + str(k)] - T[f + str(k - 1)]) * (1.28 if f != "thumb" else 1.15)
    return G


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


def flip(p, side):
    return p * v3(-1, 1, 1) if side == "R" else p


def bone_table(J):
    out = {}
    for name, h, t, par in BONES:
        for full in both(name):
            s = full[-1] if name.endswith(".") else ""
            p = None if par is None else (par + s if par.endswith(".") else par)
            out[full] = (flip(J[h], s), flip(J[t], s), p)
    return out


def make_armature(name, table, roll_ref=None):
    arm = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new(name, arm)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    for b, (h, t, par) in table.items():
        e = arm.edit_bones.new(b)
        e.head, e.tail = Vector(h), Vector(t)
        if par:
            e.parent = arm.edit_bones[par]
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob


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


# ------------------------------------------------------------------ starving and stretching

def rot_between(a, b):
    a, b = unit(a), unit(b)
    v = np.cross(a, b)
    c = float(a @ b)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1.0 + c)


def thin(joint_a, mid, joint_b):
    """Radial scale along a bone: knobbly at the ends, wasted between."""
    def f(t):
        t = np.clip(t, 0.0, 1.0)
        ends = joint_a + (joint_b - joint_a) * t
        return ends + (mid - ends) * np.sin(np.pi * t) ** 1.3
    return f


THIN = {
    "hips": (0.88, 0.80), "spine1": (0.80, 0.74), "spine2": (0.80, 0.78), "chest": (0.84, 0.86), "neck": (0.72, 0.74),
    "head": (0.93, 0.98), "jaw": (0.93, 0.98), "clav.": 0.78, "arm.": thin(0.70, 0.52, 0.74), "fore.": thin(0.74, 0.56, 0.78),
    "hand.": 0.84, "leg.": thin(0.74, 0.55, 0.70), "shin.": thin(0.74, 0.55, 0.80), "foot.": 0.90, "toe.": 0.92, "ear.": 1.0,
}


# From the starved man to the overgrown child: narrow chest, limbs drawn out.
DRAWN = {
    "hips": (0.88, 0.95), "spine1": (0.82, 0.92), "spine2": (0.78, 0.92), "chest": (0.75, 0.90), "neck": (0.90, 0.90),
    "head": (HEAD, HEAD), "jaw": (HEAD, HEAD), "ear.": (HEAD, HEAD), "clav.": 0.90, "arm.": 0.92, "fore.": 0.92, "hand.": 0.95,
    "leg.": 0.92, "shin.": 0.92, "foot.": 1.0, "toe.": 1.0,
}


def starve(P, W, names, S, T, thinness=None, up=1.02):
    out = np.zeros_like(P)
    thinness = thinness or THIN
    for i, b in enumerate(names):
        w = W(b) if callable(W) else W[:, i]
        m = w > 0
        if not m.any():
            continue
        h, t, _ = S[b]
        h2, t2, _ = T[b]
        axis, L, L2 = unit(t - h), np.linalg.norm(t - h), np.linalg.norm(t2 - h2)
        key = b if b in thinness else b[:-1]
        s = thinness.get(key, (0.80 if thinness is THIN else 0.95) if key[-2:-1].isdigit() else 1.0)
        q = P[m] - h
        if b in ("head", "jaw") or (b.startswith("ear") and thinness is DRAWN):
            moved = q * v3(s[0], s[1], up)
        else:
            along = (q @ axis)[:, None]
            side = q - along * axis
            if callable(s):
                side = side * s(along / L)
            elif isinstance(s, tuple):
                side = side * v3(s[0], s[1], 1.0)
            else:
                side = side * s
            moved = (along * (L2 / L) * axis + side) @ rot_between(t - h, t2 - h2).T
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
        z = np.arange(1.0, 1.72, 0.01)
        self.axis_z, self.axis_y = z, []
        for h in z:
            q = net.P[(np.abs(net.P[:, 2] - h) < 0.01) & (np.abs(net.P[:, 0]) < 0.06)]
            self.axis_y.append((q[:, 1].min() + q[:, 1].max()) * 0.5 if len(q) else 0.0)

    def snap(self, p):
        hit = self.tree.find_nearest(Vector(p))
        return np.array(hit[0])

    def torso(self, z, deg, side=1.0):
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
        self.marks.append((np.array(pts, float).reshape(-1, 3), radius, height * 0.001, kind, taper, self.region if color is None else color))


def near_line(P, pts):
    """Distance to a polyline and how far along it the nearest point is."""
    best = np.full(len(P), 9.0)
    along = np.zeros(len(P))
    if len(pts) == 1:
        return np.linalg.norm(P - pts[0], axis=1), along
    n = len(pts) - 1
    for i in range(n):
        a, d = pts[i], pts[i + 1] - pts[i]
        t = np.clip(((P - a) @ d) / max(d @ d, 1e-12), 0, 1)
        q = np.linalg.norm(P - a - t[:, None] * d, axis=1)
        m = q < best
        best[m] = q[m]
        along[m] = (i + t[m]) / n
    return best, along


def curve(pts, n=24):
    """Catmull-Rom through the points."""
    pts = np.array(pts, float)
    if len(pts) < 3:
        return np.linspace(pts[0], pts[-1], max(n // 4, 2))
    q = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
    out = []
    for u in np.linspace(0, len(pts) - 1 - 1e-6, n):
        i = int(u)
        t = u - i
        a, b, c, d = q[i:i + 4]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)


def carve(net, marks, cover=None, trunk=None):
    """Add every mark's height along the normals. Returns the height field."""
    H = np.zeros(len(net.P))
    order = np.argsort(net.P[:, 2])
    zs = net.P[order, 2]
    for pts, r, h, kind, taper, region in marks:
        lo, hi = pts.min(0) - r * 1.8, pts.max(0) + r * 1.8
        ix = order[np.searchsorted(zs, lo[2]):np.searchsorted(zs, hi[2])]
        q = net.P[ix]
        ix = ix[(q[:, 0] > lo[0]) & (q[:, 0] < hi[0]) & (q[:, 1] > lo[1]) & (q[:, 1] < hi[1])]
        if not len(ix):
            continue
        d, along = near_line(net.P[ix], pts)
        x = d / r
        if kind == "bone":       # a bone under skin: flat-topped, with a dip either side
            f = np.exp(-(x * 1.25) ** 4) - 0.38 * np.exp(-((x - 1.25) / 0.36) ** 2)
        elif kind == "cord":     # tendon or vein
            f = np.exp(-(x * 1.5) ** 2) - 0.22 * np.exp(-((x - 1.2) / 0.35) ** 2)
        else:                    # a plain soft bump or, negative, a hollow
            f = np.exp(-(x * 1.6) ** 2)
        f = f * (taper[0] + (taper[1] - taper[0]) * along)
        if len(pts) > 2:         # nothing under skin starts or stops dead
            f = f * smooth(-0.02, 0.16, along) * smooth(1.02, 0.84, along)
        if region == "trunk" and trunk is not None:
            f = f * trunk[ix]
        H[ix] += f * h
    if cover is not None:
        H *= cover
    net.P += net.N * H[:, None]
    net.normals()
    return H


# ------------------------------------------------------------------ anatomy

def push(net, c, r, vec, sides=True):
    for s in ((1, -1) if sides and abs(c[0]) > 1e-4 else (1,)):
        d = np.linalg.norm((net.P - np.array(c) * v3(s, 1, 1)) / np.array(r), axis=1)
        net.P += np.exp(-(d * 1.5) ** 2)[:, None] * np.array(vec) * v3(s, 1, 1)


def big_forms(net, head):
    """What hunger does to the large shapes, before any bone is drawn."""
    # belly sucked in under the ribs, flanks, buttocks, chest and shoulders wasted
    push(net, (0, -0.09, 1.20), (0.13, 0.12, 0.13), (0, 0.040, 0), False)
    push(net, (0.10, -0.03, 1.215), (0.07, 0.10, 0.07), (-0.022, 0.006, 0))
    push(net, (0.070, 0.12, 1.03), (0.09, 0.10, 0.11), (0, -0.045, 0.0))
    push(net, (0.075, -0.09, 1.47), (0.09, 0.08, 0.07), (0, 0.018, 0.0))
    push(net, (0.20, 0.02, 1.49), (0.07, 0.09, 0.08), (-0.017, 0.0, 0.0))
    push(net, (0.150, 0.07, 1.41), (0.07, 0.09, 0.10), (-0.018, -0.010, 0.0))
    push(net, (0.060, -0.10, 1.53), (0.08, 0.06, 0.05), (0, 0.010, 0.0))
    push(net, (0.045, -0.03, 0.95), (0.05, 0.09, 0.10), (0.012, 0, 0))
    # sexless, and hidden by the rags anyway
    d = np.linalg.norm((net.P - v3(0, -0.09, 1.01)) / v3(0.055, 0.07, 0.075), axis=1)
    push(net, (0, -0.115, 1.0), (0.05, 0.06, 0.055), (0, 0.040, 0.0), False)
    net.relax((d < 1.0) * 0.5, 160 if len(net.P) > 3e5 else 50)
    # smooth hollows where the eyes were
    h = head
    push(net, h(0.034, -0.126, 1.574), (0.027, 0.030, 0.0215), (-0.001, 0.0150, 0.0))
    push(net, h(0.068, -0.075, 1.605), (0.022, 0.035, 0.030), (-0.0035, 0.001, 0))
    net.normals()


def anatomy(c, head):
    J = c.J
    for side in "LR":
        s = 1.0 if side == "L" else -1.0
        m = lambda x, y, z: v3(x * s, y, z)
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
            foot = lambda x, y, z: flip(J["ankle"] + (v3(x, y, z) - J["ankle_src"]) * v3(0.95, 1.10, 1.0), side)
            top = foot(0.188 + 0.006 * k, 0.012 + 0.003 * k, 0.082)
            c.mark(curve([c.snap(top), c.snap((top + foot(*tip)) * 0.5 + v3(0, 0, 0.02)), c.snap(foot(*tip))], 14), 0.0050, 2.0 * j(0.2), "cord")
    # down the middle
    c.region = "trunk"
    c.mark(curve([c.torso(1.565, 0), c.torso(1.46, 0), c.torso(1.39, 0)], 14), 0.013, -3.0)
    c.mark([c.torso(1.572, 0)], 0.013, -7.0)
    c.mark([c.torso(1.372, 0)], 0.012, 3.5)
    c.mark(curve([c.torso(1.33, 0), c.torso(1.14, 0)], 10), 0.010, -2.0)
    c.mark([c.snap(v3(0, -0.085, 1.665))], 0.013, 6.0)
    c.mark(curve([c.snap(v3(0, -0.075, 1.652)), c.snap(v3(0, -0.065, 1.60))], 10), 0.011, 3.0, "cord")
    for i in range(15):
        z = 1.135 + i * 0.0335
        p = c.torso(z, 180) if z < 1.60 else c.snap(v3(0, 0.1, z))
        c.mark([p + v3(0, 0, -0.006), p + v3(0, 0, 0.006)], 0.0115, 7.0 if i < 13 else 10.0)
    for k in (-1, 1):
        c.mark(curve([c.torso(z, 180 + k * 13) for z in np.linspace(1.14, 1.56, 8)], 20), 0.014, -3.5)
    c.region = "limb"
    for z, w in ((1.625, 1.0), (1.650, 0.8), (1.678, 0.7)):
        c.mark(curve([c.snap(v3(x, -0.09, z + abs(x) * 0.35)) for x in np.linspace(-0.045, 0.045, 7)], 16), 0.0030, -1.3 * w)


def wander(c, start, direction, length, rough, step=0.012, pull=None):
    """A path that creeps over the skin."""
    p = c.snap(start)
    d = unit(np.array(direction, float))
    out = [p]
    for _ in range(int(length / step)):
        hit = c.tree.find_nearest(Vector(p))
        n = np.array(hit[1])
        d = d + RNG.normal(0, rough, 3) + (np.array(pull) * 0.15 if pull is not None else 0)
        d = unit(d - n * (d @ n))
        q = c.snap(p + d * step)
        if np.linalg.norm(q - p) < step * 0.3:
            break
        p = q
        out.append(p)
    return np.array(out)


def veins(c, head):
    """Raised veins; returned as well, so they can be coloured."""
    v = []
    def add(path, r, h):
        if len(path) > 2:
            c.mark(path, r, h, "cord", (1.0, 0.35), "vein")
            v.append((path, r))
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
            add(wander(c, head(0.074 * s, -0.055 - a * 0.008, 1.59 + a * 0.012), v3(0.0, -0.4 + a * 0.3, 1.0), 0.07, 0.35, 0.006), 0.0020, 1.0)
        add(wander(c, v3(0.045 * s, -0.05, 1.68), v3(0, 0, -1), 0.12, 0.2, 0.008), 0.0030, 1.5)
        for a in (25, 45):
            add(wander(c, c.torso(1.55, a, s), v3(0.2 * s, 0, -1), 0.2, 0.3), 0.0030, 0.9)
        add(wander(c, c.torso(1.10, 40, s), v3(-0.3 * s, 0, 1), 0.16, 0.3), 0.0030, 1.0)
    return v


# Vines: (start, direction, length, radius, how much hangs on it)
def vines(c, head):
    v = []
    def add(start, d, length, r, rough=0.22, pull=None):
        path = wander(c, start, d, length, rough, 0.014, pull)
        if len(path) > 4:
            v.append((path, r))
    # The left shoulder is the root of it: over the back, up the neck, down that arm.
    root = c.snap(v3(0.10, 0.09, 1.57))
    add(root, v3(-0.7, 0.3, -0.7), 0.52, 0.0085, 0.16)
    add(root, v3(0.1, 0.4, -1.0), 0.46, 0.0075, 0.18)
    add(root, v3(-1.0, 0.1, -0.05), 0.34, 0.0070, 0.16)
    add(root, v3(-0.5, 0.0, 1.0), 0.24, 0.0055, 0.2, v3(0, 0, 0.5))
    add(root, v3(0.4, -1.0, 0.1), 0.34, 0.0065, 0.22, v3(-0.1, 0, -0.4))
    A, F, H = c.J["arm"], c.J["fore"], c.J["hand"]
    for k, turn in ((0, 1.0), (1, -1.0)):          # two that spiral down the arm
        pts = []
        for t in np.linspace(0.02, 1.62 if k == 0 else 1.25, 34):
            ang = 150 * k + 40 + turn * 230 * t
            a, b, u = ("arm", "fore", t) if t < 1 else ("fore", "hand", t - 1)
            pts.append(c.limb(a, b, u, ang, "L"))
        pts = np.array(pts)
        for _ in range(3):
            pts[1:-1] = (pts[:-2] + 2 * pts[1:-1] + pts[2:]) / 4
        v.append((np.array([c.snap(p) for p in pts]), 0.0068 - k * 0.0014))
    add(c.torso(1.44, 170, -1), v3(-0.7, 0, 0.5), 0.30, 0.0055, 0.25)
    add(c.torso(1.30, 175, 1), v3(0.8, 0, -0.5), 0.34, 0.0060, 0.25)
    add(c.torso(1.22, 150, 1), v3(-0.6, 0.1, -0.8), 0.24, 0.0050, 0.25)
    return v


# ------------------------------------------------------------------ the face and the clothes

def child_face(P, masks, head, S):
    """A grown skull keeps a child's lower face: round forehead, small nose and
    chin, full cheeks. Works in the base head's own coordinates."""
    o = head(*S["head"])
    k = v3(0.93, 0.98, 1.02)
    q = (P - o) / k + S["head"]
    w = masks["m_head"]
    ear = masks["m_ear"]
    x, y, z = q[:, 0].copy(), q[:, 1].copy(), q[:, 2].copy()
    dome = smooth(1.545, 1.660, z) * (1 - ear)
    c = v3(0, -0.035, 1.590)
    q += (q - c) * (0.115 * dome * w)[:, None]
    q[:, 1] -= 0.010 * np.exp(-(((z - 1.625) / 0.032) ** 2 + (x / 0.05) ** 2)) * smooth(-0.04, -0.09, y)      # the round brow of a small child
    front = smooth(-0.015, -0.075, y) * (1 - ear)
    low = smooth(1.36, 1.455, z) * front
    t = np.maximum(1.590 - np.maximum(z, 1.455), 0)
    q[:, 2] += 0.23 * t * t / (t + 0.022) * low
    jaw = smooth(1.545, 1.475, z) * smooth(1.40, 1.45, z) * smooth(0.0, -0.05, y) * (1 - ear)
    q[:, 0] *= 1 - 0.17 * jaw
    q[:, 1] += 0.0085 * np.exp(-(((z - 1.463) / 0.020) ** 2 + (x / 0.030) ** 2)) * front                      # hardly any chin
    def spot(cx, cy, cz, r):
        return np.exp(-(((np.abs(x) - cx) / r[0]) ** 2 + ((y - cy) / r[1]) ** 2 + ((z - cz) / r[2]) ** 2))
    nose = np.exp(-((x / 0.019) ** 2 + ((y + 0.150) / 0.026) ** 2 + ((z - 1.543) / 0.022) ** 2) ** 2) * front
    q[:, 0] -= x * 0.20 * nose
    q[:, 1] -= (y + 0.130) * 0.42 * nose
    q[:, 2] += (0.004 - (z - 1.545) * 0.10) * nose
    mouth = np.exp(-((x / 0.036) ** 2 + ((z - 1.505) / 0.017) ** 2) ** 2) * front
    q[:, 0] *= 1 - 0.34 * mouth
    q[:, 2] += 0.0022 * mouth * smooth(0.010, 0.026, np.abs(x))                                             # corners at rest
    puff = spot(0.041, -0.108, 1.518, (0.026, 0.032, 0.026)) * front
    q[:, 0] += np.sign(x) * 0.0085 * puff
    q[:, 1] -= 0.0070 * puff
    return P + ((q - S["head"]) * k + o - P) * w[:, None]


def shut_mouth(net, masks, up, low):
    """Bring the lips together all along. The rim points are cage points, so
    they have the same numbers on every level."""
    P = net.P
    def line(ix):
        o = ix[np.argsort(P[ix, 0])]
        return P[o, 0], P[o, 1], P[o, 2]
    xu, yu, zu = line(up)
    xl, yl, zl = line(low)
    x = P[:, 0]
    a, b = np.interp(x, xu, zu), np.interp(x, xl, zl)
    y = 0.5 * (np.interp(x, xu, yu) + np.interp(x, xl, yl))
    gap = np.maximum(a - b, 0) + 0.0006
    lower = smooth(0.4, 0.6, masks["m_jaw"])
    near = np.exp(-((P[:, 2] - np.where(lower > 0.5, b, a)) / 0.010) ** 2) * np.exp(-((P[:, 1] - y) / 0.020) ** 2) * smooth(0.0, 0.5, masks["m_head"])
    near *= smooth(max(xu.max(), xl.max()) + 0.008, max(xu.max(), xl.max()) - 0.002, np.abs(x))
    P[:, 2] += near * gap * (lower - 0.5)
    print("mouth gap mm", round((np.interp(np.linspace(-0.015, 0.015, 9), xu, zu) - np.interp(np.linspace(-0.015, 0.015, 9), xl, zl)).max() * 1000, 2))


HEM_Z = 1.335        # where the cardigan stops, in the starved body's space


def cardigan(net, m_arm, m_head, J):
    """A small child's cardigan that was never taken off: stretched over the
    chest, burst at the front, sleeves that end above the elbow. Part of the
    skin mesh. Returns masks for wool and for the gown under it, the height to
    add, and stitch coordinates for the bake."""
    P = net.P
    n = len(P)
    ang = np.arctan2(P[:, 0], -(P[:, 1] - 0.02))
    x, z = np.abs(P[:, 0]), P[:, 2]
    trunk = 1 - smooth(0.35, 0.65, m_arm)
    ku, kv = ang / (2 * np.pi) * 74, z / 0.0068
    wobble = 0.006 * np.sin(ang * 9 + 1) + 0.004 * np.sin(ang * 23 + 2) + 0.010 * np.sin(ang * 2 + 0.7)
    front = P[:, 1] < 0.02
    # hem, neckline (a V in front) and the gap where the buttons have gone
    d_hem = z - (HEM_Z + wobble)
    d_neck = np.where(front, 1.478 + 1.55 * np.maximum(x - 0.006, 0), 1.600 + 0.02 * np.sin(ang * 5)) - z
    d_gap = np.where(front, x - np.maximum((1.392 - z) * 0.55, -0.02), 1.0)
    edge = np.minimum(np.minimum(d_hem, d_neck), d_gap)
    wool = smooth(-0.0010, 0.0012, edge) * trunk * (1 - smooth(0.05, 0.3, m_head))
    inner = np.where(trunk > 0.5, edge, 1.0)
    for s in "LR":
        a, b = flip(J["arm"], s), flip(J["fore"], s)
        ax = unit(b - a)
        L = np.linalg.norm(b - a)
        t = ((P - a) @ ax) / L
        side = unit(np.cross(ax, v3(0, 1, 0)))
        ph = np.arctan2((P - a) @ np.cross(ax, side), (P - a) @ side)
        near = (m_arm > 0.35) & ((P[:, 0] > 0) == (s == "L"))
        end = (0.80 if s == "L" else 0.68) + 0.035 * np.sin(ph * 3 + 1) + 0.02 * np.sin(ph * 8)
        d = (end - t) * L
        on = near * smooth(-0.0010, 0.0012, d)
        wool = np.where(near, on, wool)
        inner = np.where(near, d, inner)
        ku = np.where(near, ph / (2 * np.pi) * 30, ku)
        kv = np.where(near, t * L / 0.0068, kv)
    # moth holes and runs, most of them on the arms and flanks
    holes = nz(P, 0.034, 61, 2) + 0.28 * np.sin(ku * 0.42) * (nz(P * v3(1, 1, 0.25), 0.03, 62, 1))
    gone = smooth(0.40, 0.44, holes)
    rim = smooth(0.24, 0.40, holes) * (1 - gone)
    wool = wool * (1 - gone)
    welt = smooth(0.026, 0.020, inner) * smooth(-0.001, 0.003, inner)            # ribbed borders
    H = wool * (0.0026 + 0.0012 * welt + 0.0010 * rim + 0.0011 * low_noise(P, 0.05, 71, 2))
    H += wool * welt * 0.0009 * np.cos(ku * np.pi)
    # button band and the two buttons that held
    band = front * wool * (trunk > 0.5) * smooth(0.0125, 0.0110, x) * smooth(1.372, 1.380, z)
    H += band * 0.0016
    buttons = np.zeros(n)
    for bz in (1.462, 1.412):
        r = np.hypot(P[:, 0] + 0.0015, z - bz)
        disc = smooth(0.0088, 0.0080, r) * front
        H += disc * (0.0030 - 0.0014 * smooth(0.0062, 0.0050, r)) - 0.0018 * disc * (np.hypot(np.abs(P[:, 0] + 0.0015) - 0.0021, z - bz) < 0.0012)
        buttons = np.maximum(buttons, disc)
    # strain lines run from the buttons, where it is pulled hardest
    pull = np.exp(-((z - 1.437) / 0.05) ** 2) * np.exp(-(x / 0.10) ** 2) * front
    H += wool * pull * 0.0016 * np.sin(np.arctan2(z - 1.437, x + 0.01) * 14)
    # everything of the trunk that wool does not cover has the gown on it
    under = trunk * smooth(0.905, 0.915, z) * (z < 1.50) * (1 - wool) * (1 - smooth(0.0, 0.1, m_head))
    under = np.maximum(under, smooth(0.90, 0.91, z) * (x < 0.16) * (z < 1.2) * (1 - m_arm))
    creases = 0.0014 * np.sin(ang * 21 + 3 * np.sin(z * 30)) + 0.0010 * np.sin(z * 190 + 4 * np.sin(ang * 3))
    H += under * (0.0014 + creases)
    return wool, under, H, ku, kv, buttons, np.maximum(rim, smooth(0.010, 0.0, np.abs(inner))) * (wool > 0.02)


def low_noise(P, scale, seed, octaves=1):
    """Cheap smooth noise: a few sines in random directions."""
    r = np.random.default_rng(seed)
    out = np.zeros(len(P))
    for o in range(octaves):
        for _ in range(6):
            d = unit(r.normal(size=3)) * r.uniform(0.7, 1.4) / scale * (2 ** o) * 6.28
            out += np.sin(P @ d + r.uniform(0, 6.28)) / 6 / (1.6 ** o)
    return out


# ------------------------------------------------------------------ the sculpt

def sculpt():
    ob = load_base()
    cage = ob.data.copy()
    raw = Net(cage)
    polys = [tuple(p.vertices) for p in cage.polygons]
    sets = np.empty(len(polys), np.int32)
    cage.attributes[".sculpt_face_set"].data.foreach_get("value", sets)
    S = source_joints(raw, polys, sets)
    T = target_joints(S)

    # what the original sculpt adds over a plain subdivision (nails, lips, muscle)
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
        print("detail", level, len(d), "largest mm", round(np.abs(d).max() * 1000, 2))

    # skin over the eyes: the pocket and the lids become one flat membrane
    ids, seams = uv_islands(cage)
    eyes = np.zeros(len(raw.P), bool)
    ears = np.zeros(len(raw.P), bool)
    bags = {"up": set(), "low": set()}
    eye_ids = []
    for k in range(ids.max() + 1):
        faces = np.where(ids == k)[0]
        vs = np.array(sorted({v for f in faces for v in polys[f]}))
        lo, hi = raw.P[vs].min(0), raw.P[vs].max(0)
        if lo[2] > 1.55 and hi[2] < 1.60 and hi[1] < -0.10:
            eyes[vs] = True
            eye_ids.append(k)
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
    lip_edge = rings_from(raw, np.where(~bag)[0], 2) == 1
    rim_up = np.array([v for v in bags["up"] - bags["low"] if lip_edge[v]])
    rim_low = np.array([v for v in bags["low"] - bags["up"] if lip_edge[v]])
    print("eyes", eyes.sum(), "ears", ears.sum(), "mouth", len(bags["up"]), len(bags["low"]))
    er = rings_from(raw, np.where(eyes)[0], 10)
    membrane(raw, er <= 6)
    raw.relax((er <= 9) * 0.5, 25)
    # a child's face has no planes: ease the brow, cheeks and jaw, not nose, lips or ears
    soft = smooth(-0.02, -0.06, raw.P[:, 1]) * smooth(1.43, 1.46, raw.P[:, 2])
    for c, rad in ((v3(0, -0.15, 1.542), 0.030), (v3(0, -0.145, 1.505), 0.036), (v3(0, -0.10, 1.505), 0.045)):
        soft *= smooth(rad * 0.75, rad * 1.25, np.linalg.norm(raw.P - c, axis=1))
    raw.relax(soft * 0.5 * (~ears), 22)

    G = grown_joints(T)
    table_s, table_t, table_g = bone_table(S), bone_table(T), bone_table(G)
    W, names = heat_weights(cage, raw.P, table_s)
    ix = {n: i for i, n in enumerate(names)}

    # jaw: below the lips, measured along the skin from each lip
    up, low = np.array(sorted(bags["up"] - bags["low"])), np.array(sorted(bags["low"] - bags["up"]))
    dU, dL = rings_from(raw, up, 26), rings_from(raw, low, 26)
    t = (dU - dL) / (dU + dL + 1e-6)
    jaw = smooth(-0.30, 0.30, t)
    corner = np.array(sorted(bags["up"] & bags["low"]))
    jaw[corner] = 0.5
    reach = smooth(-0.035, -0.075, raw.P[:, 1]) * smooth(1.425, 1.455, raw.P[:, 2] - (raw.P[:, 1] + 0.1) * 0.35)
    reach[low] = np.maximum(reach[low], smooth(-0.05, -0.08, raw.P[low, 1]))
    jaw *= reach * smooth(24, 14, np.minimum(dU, dL))
    for _ in range(3):
        keep = jaw.copy()
        jaw = 0.5 * jaw + 0.5 * raw.around(jaw)
        jaw[up], jaw[low] = keep[up], keep[low]
    W[:, ix["jaw"]] = jaw
    W *= np.where(np.arange(len(names)) == ix["jaw"], 1.0, (1.0 - jaw)[:, None])

    # ears: the whole flap follows, fading out where it is rooted
    er2 = rings_from(raw, np.where(~ears)[0], 6)
    flap = smooth(0.0, 3.0, er2)
    halo = rings_from(raw, np.where(ears)[0], 4)
    flap = np.maximum(flap, 0.35 * smooth(3.0, 0.0, halo) * (halo > 0))
    for s in "LR":
        m = flap * ((raw.P[:, 0] > 0) == (s == "L"))
        W *= (1.0 - m)[:, None]
        W[:, ix["ear." + s]] = m
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)

    P = starve(raw.P, W, names, table_s, table_t)
    # the ears, grown: taller, thinner, turned out from the skull
    for s in "LR":
        sg = 1.0 if s == "L" else -1.0
        root = flip(T["ear"], s)
        q = (P - root) * v3(sg, 1, 1)
        grown = q * v3(1.25, 1.95, 1.62)
        a = math.radians(38)                      # swing the back edge outwards
        grown = np.stack([grown[:, 0] * math.cos(a) + grown[:, 1] * math.sin(a), -grown[:, 0] * math.sin(a) + grown[:, 1] * math.cos(a), grown[:, 2]], 1)
        grown[:, 1] *= 1 + 0.30 * smooth(0.0, 0.045, grown[:, 2])
        grown[:, 2] = np.where(grown[:, 2] < 0, grown[:, 2] * 0.80, grown[:, 2] * 0.94) + 0.004
        grown[:, 1] += np.maximum(grown[:, 2], 0) * 0.15
        grown[:, 0] -= np.maximum(grown[:, 2] - 0.03, 0) * 0.22      # the top flops in, too thin to stand
        grown[:, 0] += np.maximum(-grown[:, 2] - 0.01, 0) * 0.10
        m = (W[:, ix["ear." + s]])[:, None]
        P = P * (1 - m) + (root + grown * v3(sg, 1, 1)) * m

    head = lambda x, y, z: T["head"] + (v3(x, y, z) - S["head"]) * v3(0.93, 0.98, 1.02)
    bones = {b: i for b, i in ix.items()}
    group = lambda *keys: sum(W[:, bones[b]] for b in names if any(b.startswith(k) for k in keys))
    carry = {"m_eye": smooth(10, 7, er), "m_ear": flap, "m_arm": group("arm.", "fore.", "hand.", *[f for f in FINGERS]),
             "m_hand": group("hand.", *[f for f in FINGERS]), "m_foot": group("foot.", "toe."), "m_head": group("head", "jaw", "ear."),
             "m_lip": smooth(9, 5, np.minimum(dU, dL)), "m_nail": nails, "m_jaw": jaw, "m_rim": np.minimum(rings_from(raw, np.where(bag & (deep < 0.01))[0], 6), 6), "m_mouth": deep}

    bpy.data.objects.remove(ob)
    clay = None
    res = {}
    for level in (MID, HIGH):
        me = subdivided(cage, P, level, {**carry, **{"w_" + b: W[:, i] for b, i in ix.items()}})
        net = Net(me)
        masks = {k: attr(me, k) for k in carry}
        t, b, n = net.frames()
        keep = (1 - masks["m_eye"]) * 0.8 * (1 - 0.8 * masks["m_head"] * (1 - masks["m_ear"]) * (1 - masks["m_lip"]))
        d = detail[level] * keep[:, None]
        net.P += t * d[:, :1] + b * d[:, 1:2] + n * d[:, 2:3]
        net.normals()
        big_forms(net, head)
        if clay is None:
            # nothing in the mouth or the ears may catch a stroke meant for the skin
            clay = Clay(net, T)
            anatomy(clay, head)
            vein_paths = veins(clay, head)
            vine_paths = vines(clay, head)
            for path, r in vine_paths:            # where it has grown in, the skin has closed round it
                clay.mark(path, r * 2.6, 3.4, "ridge", (1.0, 0.4), "vine")
        wool, under, cloth_h, ku, kv, buttons, fray = cardigan(net, masks["m_arm"], masks["m_head"], T)
        cover = (1 - 0.45 * wool) * (1 - 0.5 * under) * (1 - masks["m_mouth"]) * (1 - 0.8 * masks["m_ear"])
        carve(net, clay.marks, cover, 1 - smooth(0.15, 0.6, masks["m_arm"]))
        # nothing living is symmetrical
        net.P += np.stack([low_noise(net.P, 0.30, 5 + k) for k in range(3)], 1) * 0.0035
        net.P += net.N * (low_noise(net.P, 0.030, 21, 2) * 0.0007 * (1 - masks["m_head"] * 0.5))[:, None]
        net.normals()
        net.P += net.N * cloth_h[:, None]
        net.normals()
        masks.update(m_wool=wool, m_under=under, m_ku=ku, m_kv=kv, m_button=buttons, m_fray=fray)
        old = (net.P.copy(), net.N.copy())
        net.P = child_face(net.P, masks, head, S)
        shut_mouth(net, masks, rim_up, rim_low)
        hollow = np.zeros(len(net.P))
        for x in (-0.034, 0.034):
            c = head(x, -0.118, 1.576)
            hollow = np.maximum(hollow, 1 - smooth(0.6, 1.25, np.linalg.norm((net.P - c) / v3(0.026, 0.040, 0.023), axis=1)))
        net.relax(hollow * 0.6, 60 if level == MID else 240)
        final = starve(net.P, lambda b: attr(me, "w_" + b), names, table_t, table_g, DRAWN, HEAD)
        for b in names:
            me.attributes.remove(me.attributes["w_" + b])
        if level == MID:                          # carry the vines along
            from mathutils.kdtree import KDTree
            kd = KDTree(len(final))
            for i, p in enumerate(old[0]):
                kd.insert(Vector(p), i)
            kd.balance()
            def carried(path):
                ix2 = [kd.find(Vector(p))[1] for p in path]
                q = final[ix2] + (path - old[0][ix2])
                return q
            grown_vines = [(carried(path), r) for path, r in vine_paths]
        net.P = final
        net.normals()
        me.vertices.foreach_set("co", net.P.astype(np.float32).ravel())
        me.update()
        res[level] = (me, net, masks, old)
        print("sculpted", level, len(net.P), "height", round(net.P[:, 2].max(), 3), "width", np.ptp(net.P, 0).round(3))
    gap = np.linalg.norm(res[MID][3][0][:len(P)] - P, axis=1)
    print("cage points lead the subdivided list: mean gap mm", round(gap.mean() * 1000, 1), "max", round(gap.max() * 1000, 1))
    return dict(cage=cage, polys=polys, seams=seams, W=W, names=names, T=T, G=G, res=res, clay=clay,
                veins=vein_paths, vines=vine_paths, grown=grown_vines, head=head, carry=carry, ids=ids, src=raw.P.copy(), eye_ids=eye_ids)


# ------------------------------------------------------------------ looking at it

def camera(target, yaw, pitch, scale, dist=6.0):
    sc = bpy.context.scene
    cam = bpy.data.objects.get("eye")
    if cam is None:
        cam = bpy.data.objects.new("eye", bpy.data.cameras.new("eye"))
        sc.collection.objects.link(cam)
        sc.camera = cam
        cam.data.type = "ORTHO"
    cam.data.ortho_scale = scale
    a, p = math.radians(yaw), math.radians(pitch)
    d = Vector((math.sin(a) * math.cos(p), -math.cos(a) * math.cos(p), math.sin(p)))
    cam.location = Vector(target) + d * dist
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()


VIEWS = [("front", (0, 0, 1.12), 0, 0, 2.42), ("three", (0, 0, 1.12), 38, 4, 2.42), ("side", (0, 0, 1.12), 90, 0, 2.42), ("back", (0, 0, 1.12), 180, 0, 2.42),
         ("face", (0, -0.08, 2.08), 0, 0, 0.44), ("face3", (0, -0.08, 2.08), 42, 5, 0.44), ("chest", (0, 0, 1.62), 25, 0, 0.66), ("backc", (0, 0, 1.62), 205, 8, 0.66),
         ("hand", (0.55, -0.14, 0.78), 70, 15, 0.50), ("foot", (0.12, -0.02, 0.12), 25, 30, 0.42)]


def preview(tag, only=None, size=(520, 900)):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light = "STUDIO"
    sh.studio_light = "paint.sl" if False else sh.studio_light
    sh.show_cavity = True
    sh.cavity_type = "BOTH"
    sh.color_type = "SINGLE"
    sh.single_color = (0.62, 0.56, 0.50)
    for name, target, yaw, pitch, scale in VIEWS:
        if only and name not in only:
            continue
        whole = scale > 1.5
        sc.render.resolution_x, sc.render.resolution_y = (size[0], size[1]) if whole else (700, 700)
        camera(target, yaw, pitch, scale)
        sc.render.filepath = os.path.join(WORK, "%s_%s.png" % (tag, name))
        bpy.ops.render.render(write_still=True)


def show(me, name):
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    for p in ("use_smooth",):
        me.polygons.foreach_set(p, [True] * len(me.polygons))
    return ob


# ------------------------------------------------------------------ the game skeleton

# Fingers lose their last joint and the little finger shares with the ring
# finger; the forearm gains a twist bone, so a turned hand does not wring it.
def game_bones(names, W, T, P):
    W = {b: W[:, i].copy() for i, b in enumerate(names)}
    for s in "LR":
        for f in FINGERS:
            W[f + "1." + s] = W[f + "1." + s] + W.pop(f + "2." + s)
        W["ring0." + s] = W["ring0." + s] + W.pop("pinky0." + s)
        W["ring1." + s] = W["ring1." + s] + W.pop("pinky1." + s)
        a, b = flip(T["fore"], s), flip(T["hand"], s)
        t = ((P - a) @ unit(b - a)) / np.linalg.norm(b - a)
        k = smooth(0.25, 0.92, t)
        W["twist." + s] = W["fore." + s] * k
        W["fore." + s] = W["fore." + s] * (1 - k)
    G = dict(T)
    for k in "012":
        G["ring" + k] = (T["ring" + k] * 0.62 + T["pinky" + k] * 0.38)
    G["ring3"] = T["ring3"]
    table = {}
    for name, h, t, par in BONES:
        if name.startswith("pinky") or name.endswith("2."):
            continue
        tail = {"1.": name[:-2] + "3"}.get(name[-2:], t)
        for full in both(name):
            s = full[-1] if name.endswith(".") else ""
            p = None if par is None else (par + s if par.endswith(".") else par)
            if p and p.startswith("fore") and name == "hand.":
                p = "fore." + s
            table[full] = (flip(G[h], s), flip(G[tail], s), p)
            if name == "fore.":
                a, b = table[full][:2]
                table["twist." + s] = (a + (b - a) * 0.5, b, full)
    order = list(table)
    M = np.stack([W[b] for b in order], 1)
    # four bones a point is all a phone skins
    drop = np.sort(M, axis=1)[:, -4][:, None]
    M = np.where(M >= drop, M, 0)
    return order, table, M / M.sum(1, keepdims=True)


# ------------------------------------------------------------------ rags

WAIST, HEM = 1.565, 0.56


def rag_columns(n):
    """How far down each column of the cloth still hangs, 0..1."""
    r = np.random.default_rng(5)
    x = np.linspace(0, 1, n, endpoint=False)
    base = 0.56 + 0.11 * np.sin(x * 6.28 + 0.8) + 0.06 * np.sin(x * 18.8 + 2)
    knots = r.uniform(-0.13, 0.11, 52)
    for k, d in ((5, 0.40), (6, 0.34), (21, 0.30), (37, 0.44), (38, 0.36), (46, 0.22), (13, -0.27), (14, -0.22), (30, -0.24), (43, -0.2)):
        knots[k] = d                                  # long strips, and places where it has rotted through
    return np.clip(base + np.interp(x * 52, np.arange(53), np.append(knots, knots[0])), 0.10, 1.0)


def rag_surface(tree, nu, nv, fine):
    """The remains of a gown, tied at the hips. Same shape at any density."""
    U, V = np.meshgrid(np.arange(nu) / nu, np.linspace(0, 1, nv), indexing="ij")
    longest = np.interp(U[:, 0], np.arange(208) / 208, rag_columns(208), period=1.0)
    ang = U * 2 * np.pi
    z = WAIST - 0.004 * (1 + np.sin(ang + 0.6)) - V * longest[:, None] * (WAIST - HEM)
    R = np.zeros_like(U)
    for i in range(nu):
        d = Vector((math.sin(ang[i, 0]), -math.cos(ang[i, 0]) * 0.85, 0)).normalized()
        widest = 0.0
        for j in range(nv):
            o = Vector((0, 0.03, z[i, j]))
            far = 0.155 + 0.075 * float(smooth(1.48, 1.28, z[i, j]))          # inside the arms
            hit = tree.ray_cast(o + d * far, -d, far)
            near = (hit[0] - o).length if hit[0] is not None else 0.0
            widest = max(widest * (0.93 ** ((WAIST - HEM) * longest[i] / (nv - 1) / 0.1) if near < widest else 1.0), near)
            R[i, j] = widest
    for _ in range(3):
        R = (np.roll(R, 1, 0) + 2 * R + np.roll(R, -1, 0)) / 4
    folds = 0.55 * np.sin(ang * 9 + 1.0 + 0.8 * np.sin(ang * 2)) + 0.35 * np.sin(ang * 16 + 2 + V * 1.5) + 0.2 * np.sin(ang * 27 + V * 3)
    down = V * longest[:, None] * (WAIST - HEM)
    fall = smooth(0.10, 0.75, down)
    tuck = smooth(0.0, 0.035, down)                       # it comes out from under the wool
    R += -0.004 + 0.011 * tuck + 0.020 * fall * (1 + folds) + 0.0024 * folds * tuck
    if fine:
        R += 0.0010 * np.sin(ang * 60 + 5 * np.sin(V * 9)) * (0.4 + 0.6 * np.sin(V * 13 + ang * 5) ** 2)
        R += 0.0008 * np.sin(V * 70 + 4 * np.sin(ang * 7)) * np.exp(-((V - 0.25) / 0.2) ** 2)
    x, y = np.sin(ang), -np.cos(ang) * 0.85
    n = np.sqrt(x * x + y * y)
    return np.stack([x / n * R, y / n * R + 0.03, z], -1), U, V


def grid_mesh(name, co, U, V):
    nu, nv = U.shape
    me = bpy.data.meshes.new(name)
    idx = np.arange(nu * nv).reshape(nu, nv)
    faces, uvs = [], []
    for i in range(nu):
        k = (i + 1) % nu
        for j in range(nv - 1):
            faces.append((idx[i, j + 1], idx[k, j + 1], idx[k, j], idx[i, j]))
            u0, u1 = i / nu, (i + 1) / nu
            uvs += [(u0, 1 - V[i, j + 1]), (u1, 1 - V[i, j + 1]), (u1, 1 - V[i, j]), (u0, 1 - V[i, j])]
    me.from_pydata(co.reshape(-1, 3).tolist(), [], [tuple(int(a) for a in f) for f in faces])
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(uvs, np.float32).ravel())
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return me


# ------------------------------------------------------------------ colour

def nz(P, scale, seed, octaves=3):
    from mathutils import noise
    off = Vector((seed * 7.1, seed * 3.3, seed * 5.7))
    k = 1.0 / scale
    return np.array([noise.fractal(Vector(p) * k + off, 1.0, 2.0, octaves) for p in P.tolist()])


def lace(P, scale, seed):
    """Distance to the nearest wall of a cell pattern: blood pooled under thin skin."""
    from mathutils import noise
    off = Vector((seed * 7.1, seed * 3.3, seed * 5.7))
    k = 1.0 / scale
    out = np.empty(len(P))
    for i, p in enumerate(P.tolist()):
        d = noise.voronoi(Vector(p) * k + off)[0]
        out[i] = d[1] - d[0]
    return out


def mix(a, b, t):
    return a + (np.array(b) - a) * np.clip(t, 0, 1)[:, None]


def path_field(P, paths, reach, scale):
    out = np.zeros(len(P))
    order = np.argsort(P[:, 2])
    zs = P[order, 2]
    for pts, r in paths:
        lo, hi = pts.min(0) - reach, pts.max(0) + reach
        ix = order[np.searchsorted(zs, lo[2]):np.searchsorted(zs, hi[2])]
        q = P[ix]
        ix = ix[(q[:, 0] > lo[0]) & (q[:, 0] < hi[0]) & (q[:, 1] > lo[1]) & (q[:, 1] < hi[1])]
        if len(ix):
            d, _ = near_line(P[ix], pts)
            out[ix] = np.maximum(out[ix], np.exp(-(d / (r * scale)) ** 2))
    return out


def paint(data):
    """Colour, roughness and thinness for every point of the dense mesh."""
    me, final, m, (P, N) = data["res"][HIGH]
    net, T = Net(me), data["T"]
    net.P, net.N = P, N                      # every landmark below is in the starved body's space
    clay = data["clay"]
    n1, n2, n3 = nz(P, 0.16, 1), nz(P, 0.045, 2), nz(P, 0.012, 3, 2)
    # creases and ridges, fine and broad
    edge = np.sqrt((np.linalg.norm(P[net.mate] - P, axis=1) ** 2)) + 1e-6
    fine = ((net.around(P) - P) * N).sum(1) / edge
    for _ in range(3):
        fine = net.around(fine)
    broad = P.copy()
    for _ in range(30):
        broad += (net.around(broad) - broad) * 0.7
    broad = ((broad - P) * N).sum(1)
    crease = np.clip(fine * 9, 0, 1) * 0.6 + np.clip(broad / 0.0022, 0, 1) * 0.7
    ridge = np.clip(-broad / 0.0022, 0, 1)

    wax = mix(np.tile(v3(0.43, 0.345, 0.255), (len(P), 1)), (0.315, 0.250, 0.200), smooth(-0.3, 0.5, n1))
    col = mix(wax, (0.52, 0.43, 0.33), ridge * 0.5)
    # blood that has sunk to the hands, feet and ears
    limb = np.maximum(m["m_foot"], np.maximum(smooth(0.60, 0.05, P[:, 2]) * 0.75, smooth(0.45, 1.0, m["m_hand"])))
    limb = np.clip(limb + n1 * 0.35, 0, 1) * (limb > 0.01)
    col = mix(col, (0.155, 0.088, 0.092), limb * 0.68)
    pool = smooth(0.30, 0.02, lace(P + np.stack([n2, n3, n1], 1) * 0.006, 0.030, 4)) * smooth(-0.25, 0.35, n1 + 0.25 * n2)
    col = mix(col, (0.19, 0.085, 0.095), pool * 0.42 * (1 - m["m_eye"] * 0.6))
    bruise = smooth(0.18, 0.55, nz(P, 0.11, 9, 2))
    col = mix(col, (0.125, 0.075, 0.105), bruise * 0.62)
    col = mix(col, (0.27, 0.215, 0.10), smooth(0.02, 0.18, nz(P, 0.11, 9, 2)) * (1 - bruise) * 0.22)
    # raw where bone presses: knuckles, knees, elbows, nose, brow
    col = mix(col, (0.33, 0.135, 0.095), ridge * smooth(-0.1, 0.4, n2) * 0.40)
    sockets = np.zeros(len(P))
    for x in (-0.034, 0.034):
        c = data["head"](x, -0.122, 1.573)
        sockets = np.maximum(sockets, np.exp(-(np.linalg.norm((P - c) / v3(0.024, 0.04, 0.017), axis=1)) ** 2))
    col = mix(col, (0.135, 0.070, 0.085), sockets * 0.72)
    ear = m["m_ear"]
    col = mix(col, (0.30, 0.155, 0.115), ear * 0.38)
    # veins: the raised ones, and finer ones only seen
    faint = []
    for s in (1, -1):
        root = flip(T["ear"], "L" if s > 0 else "R")
        for k in range(16):
            a = RNG.uniform(-1.2, 2.2)
            faint.append((wander(clay, root + v3(0.012 * s, 0.01, 0.0), v3(0.25 * s, math.cos(a) + 0.4, math.sin(a)), RNG.uniform(0.06, 0.12), 0.30, 0.005), 0.0011))
        for k in range(12):
            faint.append((wander(clay, data["head"](RNG.uniform(0.02, 0.07) * s, RNG.uniform(-0.12, 0.0), RNG.uniform(1.55, 1.67)), RNG.normal(size=3), 0.09, 0.35, 0.006), 0.0012))
        for k in range(16):
            faint.append((wander(clay, clay.torso(RNG.uniform(1.15, 1.6), RNG.uniform(5, 170), s), RNG.normal(size=3), 0.18, 0.3, 0.010), 0.0018))
        for k in range(14):
            a, b = [("arm", "fore"), ("fore", "hand"), ("leg", "knee"), ("knee", "ankle")][k % 4]
            faint.append((wander(clay, clay.limb(a, b, RNG.uniform(0.1, 0.8), RNG.uniform(0, 360), "L" if s > 0 else "R"), unit(clay.J[b] - clay.J[a]) * v3(s, 1, 1), 0.22, 0.32, 0.010), 0.0018))
    faint = [(p, r) for p, r in faint if len(p) > 3]
    seen = path_field(P, faint, 0.008, 1.2)
    raised = path_field(P, data["veins"], 0.012, 1.0)
    col = mix(col, (0.10, 0.125, 0.125), np.maximum(raised * 0.62, seen * (0.48 + 0.3 * ear)))
    lips = m["m_lip"] * (1 - smooth(0.2, 0.7, m["m_mouth"]))
    col = mix(col, (0.24, 0.125, 0.115), lips * 0.45)
    # fifty years without washing
    dirt = np.clip(crease * (0.65 + 0.5 * n2) + smooth(0.15, 0.7, n2 + n1 * 0.6) * 0.38 + smooth(0.40, 0.0, P[:, 2]) * (0.40 + 0.5 * n2) + smooth(0.6, 1.0, m["m_hand"]) * (0.30 + 0.4 * n2), 0, 1)
    col = mix(col, (0.040, 0.030, 0.020), dirt * 0.72)
    col = mix(col, (0.050, 0.035, 0.022), smooth(0.4, 0.9, m["m_nail"]) * 0.85)
    vines_near = path_field(P, data["vines"], 0.12, 7.0)
    moss = smooth(0.55, 1.05, vines_near * 0.75 + np.clip(N[:, 2], 0, 1) * 0.45 * smooth(1.35, 1.55, P[:, 2]) + n2 * 0.55 + crease * 0.25 - m["m_head"] * 0.18 - 0.05)
    green = mix(np.tile(v3(0.050, 0.068, 0.018), (len(P), 1)), (0.095, 0.105, 0.030), smooth(-0.3, 0.4, n3))
    col = col + (green - col) * (moss * 0.88)[:, None]
    root = path_field(P, data["vines"], 0.03, 1.9)
    col = mix(col, (0.028, 0.020, 0.013), root * 0.8)
    # the gown, once pale green, and the wool, once red
    gown = mix(np.tile(v3(0.235, 0.265, 0.235), (len(P), 1)), (0.115, 0.092, 0.060), smooth(-0.2, 0.55, n1 * 0.7 + n2 * 0.6) * 0.85)
    gown = mix(gown, (0.030, 0.022, 0.014), np.clip(crease, 0, 1) * 0.7)
    un = m["m_under"]
    col = col + (gown - col) * un[:, None]
    red = mix(np.tile(v3(0.180, 0.040, 0.032), (len(P), 1)), (0.112, 0.046, 0.034), smooth(-0.3, 0.4, n1))
    red = mix(red, (0.225, 0.088, 0.066), smooth(0.1, 0.6, n2) * 0.5)                       # sun-bleached
    red = mix(red, (0.045, 0.028, 0.019), np.clip(smooth(0.0, 0.6, n1 * 0.6 + nz(P, 0.06, 81) * 0.9) * 0.75 + crease * 0.6 + m["m_fray"] * 0.55, 0, 0.92))
    red = red + (green - red) * (np.clip(moss * 1.15, 0, 1) * 0.85)[:, None]
    red = mix(red, (0.30, 0.27, 0.20), smooth(0.3, 0.8, m["m_button"]) * 0.9)
    wool = m["m_wool"]
    col = col + (red - col) * wool[:, None]
    cl = np.maximum(un, wool)
    col = mix(col, (0.012, 0.006, 0.006), smooth(0.3, 0.8, m["m_mouth"]))
    rough = 0.40 + 0.16 * n2 + 0.10 * n3 + dirt * 0.32 - ridge * 0.05 - lips * 0.08 - sockets * 0.06
    rough = rough + (0.95 - rough) * np.maximum(moss * 0.9, np.maximum(cl, root * 0.7))
    thin = np.clip(ear * (1.0 - 0.55 * np.maximum(raised, seen)) + 0.10 * smooth(0.6, 1.0, m["m_hand"]), 0, 1) * (1 - moss) * (1 - dirt * 0.4)
    store(me, np.clip(col, 0.004, 1), np.clip(rough, 0.2, 1), thin, cl)
    for name, val in (("c_wool", wool * (1 - smooth(0.2, 0.6, m["m_button"]))), ("c_ku", m["m_ku"]), ("c_kv", m["m_kv"])):
        me.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", np.asarray(val, np.float32))


def store(me, col, rough, thin, cloth):
    for name, val in (("c_r", col[:, 0]), ("c_g", col[:, 1]), ("c_b", col[:, 2]), ("c_rough", rough), ("c_thin", thin), ("c_cloth", cloth)):
        a = me.attributes.get(name) or me.attributes.new(name, "FLOAT", "POINT")
        a.data.foreach_set("value", np.asarray(val, np.float32))


def paint_rag(me, V):
    P = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", P)
    P = P.reshape(-1, 3)
    v = V.ravel()
    n1, n2, n3 = nz(P, 0.13, 40), nz(P, 0.035, 41), nz(P, 0.010, 42, 2)
    col = mix(np.tile(v3(0.235, 0.265, 0.235), (len(P), 1)), (0.115, 0.092, 0.060), smooth(-0.2, 0.55, n1 * 0.7 + n2 * 0.5))
    col = mix(col, (0.045, 0.033, 0.020), smooth(0.45, 1.0, v + n2 * 0.35) * 0.85)
    col = mix(col, (0.060, 0.080, 0.024), smooth(0.25, 0.6, nz(P, 0.08, 43)) * 0.75)
    col = mix(col, (0.085, 0.030, 0.020), smooth(0.45, 0.7, nz(P, 0.10, 44, 2)) * 0.6)
    col = col * (1 + 0.25 * n3)[:, None]
    store(me, np.clip(col, 0.004, 1), np.full(len(P), 0.93), np.zeros(len(P)), np.ones(len(P)))


# ------------------------------------------------------------------ baking

def bake_material(name, what):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    N = lambda t, **k: _node(nt, t, k)
    out = N("ShaderNodeOutputMaterial")
    A = lambda n: N("ShaderNodeAttribute", attribute_name=n).outputs["Fac"]
    def calc(op, a, b=0.0):
        n = N("ShaderNodeMath", operation=op)
        for i, x in enumerate((a, b)):
            if hasattr(x, "is_linked"):
                nt.links.new(x, n.inputs[i])
            else:
                n.inputs[i].default_value = x
        return n.outputs[0]
    def stitches():
        """Plain knit: columns of small Vs."""
        t = calc("ABSOLUTE", calc("SUBTRACT", calc("MULTIPLY", calc("FRACT", A("c_ku")), 2.0), 1.0))
        row = calc("COSINE", calc("MULTIPLY", calc("SUBTRACT", A("c_kv"), calc("MULTIPLY", t, 0.55)), 6.2832))
        lump = calc("SUBTRACT", 1.0, calc("POWER", t, 3.0))
        return calc("MULTIPLY", lump, calc("ADD", 0.58, calc("MULTIPLY", row, 0.42)))
    if what == "normal":
        geo = N("ShaderNodeNewGeometry").outputs["Position"]
        cloth = A("c_cloth")
        def height(scale, kind="ShaderNodeTexNoise", detail=3.0):
            n = N(kind)
            n.inputs["Scale"].default_value = scale
            if "Detail" in n.inputs:
                n.inputs["Detail"].default_value = detail
            nt.links.new(geo, n.inputs["Vector"])
            return n.outputs["Fac"] if "Fac" in n.outputs else n.outputs["Distance"]
        pores = calc("ADD", calc("MULTIPLY", height(420.0, detail=2.0), 0.35), calc("ADD", calc("MULTIPLY", height(140.0, "ShaderNodeTexVoronoi"), 0.35), calc("MULTIPLY", height(60.0), 0.7)))
        h = calc("ADD", calc("MULTIPLY", pores, calc("SUBTRACT", 1.0, cloth)), calc("MULTIPLY", calc("ADD", height(330.0), calc("MULTIPLY", height(90.0), 0.6)), cloth))
        h = calc("ADD", calc("MULTIPLY", h, calc("SUBTRACT", 1.0, calc("MULTIPLY", A("c_wool"), 0.7))), calc("MULTIPLY", calc("MULTIPLY", stitches(), 2.6), A("c_wool")))
        bump = N("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 1.0
        bump.inputs["Distance"].default_value = 0.0011
        nt.links.new(h, bump.inputs["Height"])
        d = N("ShaderNodeBsdfDiffuse")
        nt.links.new(bump.outputs[0], d.inputs["Normal"])
        nt.links.new(d.outputs[0], out.inputs[0])
        return mat
    e = N("ShaderNodeEmission")
    c = N("ShaderNodeCombineColor")
    if what == "color":
        dark = calc("SUBTRACT", 1.0, calc("MULTIPLY", A("c_wool"), calc("SUBTRACT", 0.72, calc("MULTIPLY", stitches(), 0.85))))
        for i, n in enumerate(("c_r", "c_g", "c_b")):
            nt.links.new(calc("MULTIPLY", A(n), dark), c.inputs[i])
    else:                                    # AO, roughness, thinness
        ao = N("ShaderNodeAmbientOcclusion", samples=16)
        ao.inputs["Distance"].default_value = 0.10
        nt.links.new(ao.outputs["AO"], c.inputs[0])
        nt.links.new(A("c_rough"), c.inputs[1])
        nt.links.new(A("c_thin"), c.inputs[2])
    nt.links.new(c.outputs[0], e.inputs[0])
    nt.links.new(e.outputs[0], out.inputs[0])
    return mat


def _node(nt, kind, props):
    n = nt.nodes.new(kind)
    for k, v in props.items():
        setattr(n, k, v)
    return n


def image(name, size, data=True, fill=(0.5, 0.5, 1.0, 1.0)):
    im = bpy.data.images.new(name, size, size, alpha=False, float_buffer=True)
    im.colorspace_settings.name = "Non-Color"
    im.generated_color = fill
    return im


def nearest_colour(high, low):
    if low.attributes.get("c_r"):
        return
    from mathutils.kdtree import KDTree
    co = np.empty(len(high.vertices) * 3)
    high.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)[::3]
    kd = KDTree(len(co))
    for i, p in enumerate(co.tolist()):
        kd.insert(p, i)
    kd.balance()
    ix = np.array([kd.find(v.co)[1] for v in low.vertices]) * 3
    for name in ("c_r", "c_g", "c_b", "c_rough", "c_thin", "c_cloth"):
        low.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", attr(high, name)[ix].astype(np.float32))


def bake(pairs, size, what, margin=10):
    """Bake every (high, low) pair into one image."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = {"color": 4, "normal": 4, "surface": 12}[what]
    sc.cycles.use_denoising = False
    im = image("bake_" + what, size, fill=(0.5, 0.5, 1, 1) if what == "normal" else (0.1, 0.1, 0.1, 1))
    mat = bake_material("m_" + what, what)
    target = bpy.data.materials.new("t_" + what)
    target.use_nodes = True
    tn = target.node_tree.nodes.new("ShaderNodeTexImage")
    tn.image = im
    target.node_tree.nodes.active = tn
    for high, low in pairs if what != "normal" else []:
        for o in bpy.data.objects:
            o.hide_render = o is not low
            o.select_set(o is low)
        nearest_colour(high.data, low.data)
        low.data.materials.clear()
        low.data.materials.append(mat)
        t = mat.node_tree.nodes.get("sheet") or mat.node_tree.nodes.new("ShaderNodeTexImage")
        t.name, t.image = "sheet", im
        mat.node_tree.nodes.active = t
        bpy.context.view_layer.objects.active = low
        bpy.ops.object.bake(type="EMIT", use_selected_to_active=False, margin=margin, use_clear=False)
    for high, low in pairs:
        for o in bpy.data.objects:
            o.hide_render = o not in (high, low)
            o.select_set(o in (high, low))
        for ob, mt in ((high, mat), (low, target)):
            ob.data.materials.clear()
            ob.data.materials.append(mt)
        bpy.context.view_layer.objects.active = low
        bpy.ops.object.bake(type="NORMAL" if what == "normal" else "EMIT", use_selected_to_active=True, cage_extrusion=0.010,
                            max_ray_distance=0.028, margin=margin, use_clear=False, normal_space="TANGENT")
    px = np.empty(size * size * 4, np.float32)
    im.pixels.foreach_get(px)
    return px.reshape(size, size, 4)[..., :3]


def save_png(path, rgb, srgb):
    """rgb rows run bottom to top, as Blender keeps them."""
    x = np.clip(rgb, 0, 1)
    if srgb:
        x = np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(np.maximum(x, 1e-6), 1 / 2.4) - 0.055)
    h, w = x.shape[:2]
    im = bpy.data.images.new("out", w, h, alpha=False)
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(np.concatenate([x, np.ones((h, w, 1))], -1).astype(np.float32).ravel())
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)


# ------------------------------------------------------------------ the phone mesh

def edit(ob, fn):
    for o in bpy.data.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    fn()
    bpy.ops.object.mode_set(mode="OBJECT")


def low_body(data, order, W):
    cage, ids, src = data["cage"], data["ids"], data["src"]
    P = data["res"][MID][1].P[:len(src)]
    me = cage.copy()
    me.vertices.foreach_set("co", P.astype(np.float32).ravel())
    me.materials.clear()
    ob = show(me, "body")
    # the base's own seams, minus those down the face, chest and back and round the old eyes
    seams = np.zeros(len(me.edges), bool)
    seams[data["seams"]] = True
    fof = {}
    for p in me.polygons:
        for k in p.edge_keys:
            fof.setdefault(k, []).append(p.index)
    eye_ids = set(data["eye_ids"])
    for e in me.edges:
        if not seams[e.index]:
            continue
        a, b = (src[v] for v in e.vertices)
        k = fof[tuple(sorted(e.vertices))]
        mid = max(abs(a[0]), abs(b[0])) < 1.5e-3
        face = mid and min(a[2], b[2]) > 1.36 and max(a[1], b[1]) < -0.015
        trunk = mid and 0.93 < min(a[2], b[2]) and max(a[2], b[2]) < 1.42
        if {int(ids[f]) for f in k} & eye_ids or face or trunk:
            seams[e.index] = False
    me.edges.foreach_set("use_seam", seams)
    edit(ob, lambda: (bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0.0), bpy.ops.uv.average_islands_scale()))
    # give the head and hands more of the map than their size asks for
    ids2, _ = uv_islands(me)
    uv = np.empty(len(me.loops) * 2)
    me.uv_layers[0].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    loops = {}
    for p in me.polygons:
        loops.setdefault(int(ids2[p.index]), []).extend(p.loop_indices)
    lv = np.empty(len(me.loops), np.int64)
    me.loops.foreach_get("vertex_index", lv)
    m = data["carry"]
    for k, ls in loops.items():
        vs = lv[ls]
        f = 1.0 + 0.75 * m["m_head"][vs].mean() + 0.30 * m["m_hand"][vs].mean() + 0.15 * m["m_ear"][vs].mean() - 0.10 * m["m_foot"][vs].mean()
        if m["m_mouth"][vs].mean() > 0.9:
            f = 0.35
        c = uv[ls].mean(0)
        uv[ls] = c + (uv[ls] - c) * f
    me.uv_layers[0].data.foreach_set("uv", uv.ravel())
    print("uv islands", len(loops))
    for i, b in enumerate(order):
        g = ob.vertex_groups.new(name=b)
        for v in np.where(W[:, i] > 1e-4)[0]:
            g.add([int(v)], float(W[v, i]), "REPLACE")
    # where points can go: the back of the skull, feet, the healed eyes, inside the mouth
    spare = np.full(len(src), 0.16)
    spare = np.maximum(spare, m["m_head"] * smooth(-0.09, -0.02, src[:, 1]) * 0.5 * (1 - m["m_ear"]))
    spare = np.maximum(spare, m["m_head"] * smooth(1.60, 1.64, src[:, 2]) * 0.45)
    spare = np.maximum(spare, np.maximum(m["m_foot"] * 0.5, np.maximum(m["m_mouth"], m["m_eye"] * 0.8)))
    spare = np.maximum(spare, m["m_hand"] * 0.20)
    spare *= (1 - 0.85 * m["m_ear"]) * (1 - 0.9 * np.clip(m["m_lip"], 0, 1) * (1 - m["m_mouth"]))
    spare *= smooth(1.0, 5.0, m["m_rim"]) * 0.95 + 0.05
    spare[[v for e in me.edges if seams[e.index] for v in e.vertices]] *= 0.25
    g = ob.vertex_groups.new(name="spare")
    for i, x in enumerate(spare):
        g.add([i], float(x), "REPLACE")
    d = ob.modifiers.new("d", "DECIMATE")
    d.ratio = 0.68
    d.vertex_group = "spare"
    d.vertex_group_factor = 0.6
    d.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier="d")
    ob.vertex_groups.remove(ob.vertex_groups["spare"])
    co = np.array([v.co for v in me.vertices])
    print("body triangles", len(me.polygons), " head", int(sum(1 for p in me.polygons if p.center.z > 1.70)), " feet", int(sum(1 for p in me.polygons if p.center.z < 0.1)))
    return ob


def give_weights(ob, order, W):
    for i, b in enumerate(order):
        ix = np.where(W[:, i] > 1e-4)[0]
        if len(ix):
            g = ob.vertex_groups.get(b) or ob.vertex_groups.new(name=b)
            for v in ix:
                g.add([int(v)], float(W[v, i]), "REPLACE")


# ------------------------------------------------------------------ ivy

def ivy(data, order, W, tree):
    """Vines that creep over it and the leaves they carry, in one mesh.

    UV as in the game's leaf shader: the 4 x 2 leaf atlas, or x < 0 for a bare stem.
    Vertex colour is the tint; alpha is how much that point stirs.
    """
    r = np.random.default_rng(12)
    from mathutils.kdtree import KDTree
    src = data["res"][MID][1].P[:len(data["src"])]
    kd = KDTree(len(src))
    for i, p in enumerate(src):
        kd.insert(Vector(p), i)
    kd.balance()
    def weight_at(p):
        w = np.zeros(len(order))
        for _, i, d in kd.find_n(Vector(p), 4):
            w += W[i] / (d + 0.004)
        w[w < np.sort(w)[-4]] = 0
        return w / w.sum()
    co, faces, uvs, cols, wts = [], [], [], [], []
    leaves = 0
    for path, rad in data["grown"]:
        n = len(path)
        step = max(1, int(0.030 / max(np.linalg.norm(path[1] - path[0]), 1e-3)))
        ks = list(range(0, n, step))
        ring = []
        for q, k in enumerate(ks):
            p = path[k]
            hit = tree.find_nearest(Vector(p))
            nrm = np.array(hit[1])
            fw = unit(path[min(k + 1, n - 1)] - path[max(k - 1, 0)])
            side = unit(np.cross(nrm, fw))
            rr = rad * (1.0 - 0.72 * k / n) * r.uniform(0.85, 1.2)
            lift = p + nrm * rr * (0.55 + 0.5 * math.sin(k * 0.9 + rad * 900))
            w = weight_at(p)
            base = len(co)
            for a in range(5):
                t = 2 * math.pi * a / 5
                co.append(lift + (side * math.cos(t) + nrm * math.sin(t)) * rr)
                g = r.uniform(0.8, 1.2)
                cols.append((0.050 * g, 0.036 * g, 0.022 * g, 0.0))
                wts.append(w)
            ring.append(base)
        for a, b in zip(ring, ring[1:]):
            for i in range(5):
                j = (i + 1) % 5
                faces.append((a + i, a + j, b + j, b + i))
                uvs.append([(-1, 0)] * 4)
        # leaves, thicker near the root of the vine and never like a hedge
        k = 1.0
        while k < n - 1:
            k += r.uniform(1.2, 3.4)
            i = min(int(k), n - 1)
            p = path[i]
            if p[2] > 2.02 or r.random() < 0.12:
                continue
            nrm = np.array(tree.find_nearest(Vector(p))[1])
            fw = unit(path[min(i + 1, n - 1)] - path[max(i - 1, 0)])
            side = np.cross(nrm, fw) * (1 if r.random() < 0.5 else -1)
            tip = unit(side * 0.9 + fw * r.uniform(-0.2, 0.8) + nrm * r.uniform(0.15, 0.7) + v3(0, 0, -0.75))
            out = unit(nrm - tip * (nrm @ tip) + r.normal(0, 0.25, 3))
            out = unit(out - tip * (out @ tip))
            across = np.cross(tip, out)
            s = r.uniform(0.034, 0.064) * (1.05 - 0.4 * i / n)
            cell = int([2, 3, 6, 2, 5, 3][r.integers(6)])
            u0, v0 = (cell % 4) * 0.25, 1 - (cell // 4) * 0.5
            g = r.uniform(0.030, 0.085)
            tint = (g * 1.6, g, g * 0.45) if r.random() < 0.22 else (g * r.uniform(0.5, 0.75), g, g * r.uniform(0.22, 0.42))
            w = weight_at(p)
            base = len(co)
            root = p + nrm * 0.004
            for v, bend in ((0.0, 0.0), (0.55, 0.10), (1.0, -0.10)):
                for h in (-0.5, 0.5):
                    co.append(root + tip * s * v + across * h * s * 0.95 + out * s * (bend + 0.0))
                    cols.append(tuple(tint) + (v,))
                    wts.append(w)
            for q in range(2):
                a = base + q * 2
                faces.append((a, a + 1, a + 3, a + 2))
                vv = [0.0, 0.55, 1.0]
                uvs.append([(u0, v0 - 0.5 + 0.5 * vv[q]), (u0 + 0.25, v0 - 0.5 + 0.5 * vv[q]), (u0 + 0.25, v0 - 0.5 + 0.5 * vv[q + 1]), (u0, v0 - 0.5 + 0.5 * vv[q + 1])])
            leaves += 1
    me = bpy.data.meshes.new("ivy")
    me.from_pydata([tuple(p) for p in co], [], faces)
    lay = me.uv_layers.new(name="UVMap")
    lay.data.foreach_set("uv", np.array(uvs, np.float32).ravel())
    ob = show(me, "ivy")
    c = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    c.data.foreach_set("color", np.array(cols, np.float32).ravel())
    give_weights(ob, order, np.array(wts))
    print("ivy: leaves", leaves, "triangles", sum(len(f) - 2 for f in faces))
    return ob


# ------------------------------------------------------------------ all of it

def lit_preview(objs, tag, only=None):
    """The game mesh with its own maps, by torchlight."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 40
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "AgX"
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.016, 0.022, 0.019, 1)
    sc.world = w
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.hide_render = o not in objs
    lamp = bpy.data.lights.new("torch", "SPOT")
    lamp.energy = 95
    lamp.shadow_soft_size = 0.03
    lamp.spot_size = 1.2
    lo = bpy.data.objects.new("torch", lamp)
    sc.collection.objects.link(lo)
    for name, target, yaw, pitch, scale in VIEWS:
        if only and name not in only:
            continue
        whole = scale > 1.5
        sc.render.resolution_x, sc.render.resolution_y = (520, 900) if whole else (700, 700)
        camera(target, yaw, pitch, scale)
        a = math.radians(yaw + 14)
        lo.location = Vector((math.sin(a) * 2.6, -math.cos(a) * 2.6, 1.45))
        lo.rotation_euler = (Vector(target) - lo.location).to_track_quat("-Z", "Y").to_euler()
        lamp.energy = 330 if whole else 200
        sc.render.filepath = os.path.join(WORK, "%s_%s.png" % (tag, name))
        bpy.ops.render.render(write_still=True)


def game_material(name, color, normal, surface):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    b = nt.nodes["Principled BSDF"]
    def tex(path, space):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(path, check_existing=True)
        t.image.colorspace_settings.name = space
        return t.outputs[0]
    nt.links.new(tex(color, "sRGB"), b.inputs["Base Color"])
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(tex(surface, "Non-Color"), sep.inputs[0])
    nt.links.new(sep.outputs[1], b.inputs["Roughness"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tex(normal, "Non-Color"), nm.inputs["Color"])
    nt.links.new(nm.outputs[0], b.inputs["Normal"])
    return mat


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    data = sculpt()
    if STAGE == "sculpt":
        show(data["res"][HIGH][0], "high")
        preview("s")
        return
    os.makedirs(OUT, exist_ok=True)
    order, table, W = game_bones(data["names"], data["W"], data["G"], data["res"][MID][1].P[:len(data["src"])])
    print("bones", len(order))
    mid = data["res"][MID][1]
    tree = BVHTree.FromPolygons([Vector(p) for p in mid.P], mid.T.tolist())
    body = low_body(data, order, W)

    co, U, V = rag_surface(tree, 72, 11, False)
    rag = show(grid_mesh("rag", co, U, V), "rag")
    side = smooth(-0.07, 0.07, co[..., 0]).ravel()
    zz = co[..., 2].ravel()
    k = smooth(1.30, 1.02, zz) * 0.9
    w = np.zeros((len(k), len(order)))
    w[:, order.index("hips")] = 1 - k
    w[:, order.index("leg.L")] = k * side
    w[:, order.index("leg.R")] = k * (1 - side)
    # above the hips it moves with the back
    joints = [("hips", 1.345), ("spine1", 1.41), ("spine2", 1.52), ("chest", 1.62)]
    for i in np.where(zz > 1.345)[0]:
        w[i] = 0
        for (a, za), (b, zb) in zip(joints, joints[1:]):
            if za <= zz[i] <= zb:
                f = (zz[i] - za) / (zb - za)
                w[i, order.index(a)], w[i, order.index(b)] = 1 - f, f
    give_weights(rag, order, w)
    # one sheet for both: the cloth takes the top strip
    for ob, (x, y, sx, sy) in ((body, (0, 0, 1, 0.84)), (rag, (0.004, 0.850, 0.992, 0.146))):
        if ob is body:
            edit(ob, lambda: bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="ADD", margin=0.0022))
        lay = ob.data.uv_layers[0]
        uv = np.empty(len(ob.data.loops) * 2)
        lay.data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 2)
        if ob is body:
            print("packed", uv.min(0).round(3), uv.max(0).round(3))
            sx = sy = 0.84 / max(uv[:, 1].max(), 1e-6)
            sx = min(sx * uv[:, 0].max(), 1.0) / uv[:, 0].max()
        uv = uv * (sx, sy) + (x, y)
        lay.data.foreach_set("uv", uv.ravel())

    paths = [os.path.join(OUT, n) for n in ("hunter_color.png", "hunter_normal.png", "hunter_surface.png")]
    if STAGE in ("bake", "all"):
        paint(data)
        high = show(data["res"][HIGH][0], "high")
        hco, hU, hV = rag_surface(tree, 600, 130, True)
        rag_high = show(grid_mesh("rag_high", hco, hU, hV), "rag_high")
        paint_rag(rag_high.data, hV)
        pairs = [(high, body), (rag_high, rag)]
        surface = bake(pairs, 1024, "surface", 6)
        color = bake(pairs, 2048, "color")
        normal = bake(pairs, 2048, "normal")
        ao = np.repeat(np.repeat(surface[..., 0], 2, 0), 2, 1)[..., None]
        color = color * (0.45 + 0.55 * ao) * np.where(ao < 0.6, v3(1.0, 0.93, 0.92), 1.0)
        save_png(paths[0], color, True)
        save_png(paths[1], normal, False)
        save_png(paths[2], surface, False)
        for o in (high, rag_high):
            bpy.data.objects.remove(o)

    leaves = ivy(data, order, W, tree)
    skin = game_material("hunter_skin", *paths)
    cloth = game_material("hunter_cloth", *paths)
    leaf = bpy.data.materials.new("hunter_ivy")
    leaf.use_nodes = True
    nt = leaf.node_tree
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Color"
    nt.links.new(vc.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    for ob, mt in ((body, skin), (rag, cloth), (leaves, leaf)):
        ob.data.materials.clear()
        ob.data.materials.append(mt)
        ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))
    lit_preview((body, rag, leaves), "g")
    print("triangles in all", sum(len(p.vertices) - 2 for o in (body, rag, leaves) for p in o.data.polygons))
    export(body, rag, leaves, table)


def export(body, rag, leaves, table):
    """One skinned mesh, three surfaces, turned to face the way Godot faces."""
    turn = Matrix.Rotation(math.pi, 4, "Z")
    tm = np.array(turn.to_3x3())
    rig = make_armature("Hunter", {b: (tm @ h, tm @ t, p) for b, (h, t, p) in table.items()})
    for ob in (body, rag, leaves):
        ob.data.transform(turn)
        for name in [a.name for a in ob.data.attributes if a.name.startswith((".sculpt", "c_", "m_"))]:
            ob.data.attributes.remove(ob.data.attributes[name])
        if not ob.data.color_attributes:
            c = ob.data.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
            a = np.ones((len(ob.data.vertices), 4), np.float32)
            z = np.array([v.co.z for v in ob.data.vertices])
            a[:, 3] = smooth(1.25, 0.65, z) if ob is rag else 0.0
            c.data.foreach_set("color", a.ravel())
    # the game brings its own shaders: only the names of the three surfaces travel
    for ob, name in ((body, "skin"), (rag, "cloth"), (leaves, "ivy")):
        ob.data.materials.clear()
        ob.data.materials.append(bpy.data.materials.new(name))
    for o in bpy.data.objects:
        o.select_set(o in (body, rag, leaves))
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()
    body.data.color_attributes.active_color_index = body.data.color_attributes.render_color_index = 0
    body.name = body.data.name = "HunterMesh"
    body.parent = rig
    body.modifiers.new("rig", "ARMATURE").object = rig
    for o in bpy.data.objects:
        o.select_set(o in (body, rig))
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "hunter.glb"), export_format="GLB", use_selection=True, export_yup=True,
                              export_animations=False, export_skins=True, export_materials="EXPORT", export_vertex_color="ACTIVE",
                              export_all_vertex_colors=False, export_tangents=False, export_apply=False)


main()
