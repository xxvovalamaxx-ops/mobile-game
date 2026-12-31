"""Shared tools for sculpting the hunter by script (see build_hunter.py and
hunter_head.py): dense meshes as numpy arrays, clay strokes, noise, baking."""
import math
import os
import random

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "models", "own", "hunter")
RNG = np.random.default_rng(1047)
random.seed(1047)



def v3(*a):
    return np.array(a, float)


def unit(v):
    return v / max(np.linalg.norm(v), 1e-9)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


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


def load_base(path):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    with bpy.data.libraries.load(path) as (src, dst):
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


def flip(p, side):
    return p * v3(-1, 1, 1) if side == "R" else p


def rot_between(a, b):
    a, b = unit(a), unit(b)
    v = np.cross(a, b)
    c = float(a @ b)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1.0 + c)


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


def push(net, c, r, vec, sides=True):
    for s in ((1, -1) if sides and abs(c[0]) > 1e-4 else (1,)):
        d = np.linalg.norm((net.P - np.array(c) * v3(s, 1, 1)) / np.array(r), axis=1)
        net.P += np.exp(-(d * 1.5) ** 2)[:, None] * np.array(vec) * v3(s, 1, 1)


def wander(c, start, direction, length, rough, step=0.012, pull=None, rng=None):
    rng = rng or RNG
    """A path that creeps over the skin."""
    p = c.snap(start)
    d = unit(np.array(direction, float))
    out = [p]
    for _ in range(int(length / step)):
        hit = c.tree.find_nearest(Vector(p))
        n = np.array(hit[1])
        d = d + rng.normal(0, rough, 3) + (np.array(pull) * 0.15 if pull is not None else 0)
        d = unit(d - n * (d @ n))
        q = c.snap(p + d * step)
        if np.linalg.norm(q - p) < step * 0.3:
            break
        p = q
        out.append(p)
    return np.array(out)


def low_noise(P, scale, seed, octaves=1):
    """Cheap smooth noise: a few sines in random directions."""
    r = np.random.default_rng(seed)
    out = np.zeros(len(P))
    for o in range(octaves):
        for _ in range(6):
            d = unit(r.normal(size=3)) * r.uniform(0.7, 1.4) / scale * (2 ** o) * 6.28
            out += np.sin(P @ d + r.uniform(0, 6.28)) / 6 / (1.6 ** o)
    return out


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


def show(me, name):
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    for p in ("use_smooth",):
        me.polygons.foreach_set(p, [True] * len(me.polygons))
    return ob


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


def edit(ob, fn):
    for o in bpy.data.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    fn()
    bpy.ops.object.mode_set(mode="OBJECT")


def give_weights(ob, order, W):
    for i, b in enumerate(order):
        ix = np.where(W[:, i] > 1e-4)[0]
        if len(ix):
            g = ob.vertex_groups.get(b) or ob.vertex_groups.new(name=b)
            for v in ix:
                g.add([int(v)], float(W[v, i]), "REPLACE")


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


def under_growth(c, onhead, joint, src, scale=1.10):
    """Faces of the old face that the growth has replaced."""
    q = (c - joint) / scale + src                   # in the base body's own numbers
    return (onhead > 0.6) & (q[:, 1] < -0.095) & (q[:, 2] > 1.532) & (np.abs(q[:, 0]) < 0.050 + 0.10 * np.maximum(q[:, 2] - 1.56, 0))


def gone_face(c, onhead, joint, src):
    """Faces of the old face, and of the bag behind its mouth, that the growth and the new mouth have replaced."""
    bag = (c[:, 0] / 0.060) ** 2 + ((c[:, 2] - 1.625) / 0.070) ** 2 < 1
    return under_growth(c, onhead, joint, src) | ((onhead > 0.5) & (((c[:, 1] < -0.092) & (c[:, 2] < 1.72)) | (bag & (c[:, 1] < -0.015))))
