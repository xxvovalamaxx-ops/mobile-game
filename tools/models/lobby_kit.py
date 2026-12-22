"""The lobby's own objects: waiting chairs, the reception counter, its lamp,
telephone and ledger, the cupboard behind it, a radiator, the balcony railing.

    blender -b --factory-startup -P tools/models/lobby_kit.py [-- chair_a,phone]

Built from true sizes in the game's axes (x right, y up, z towards you). Every
piece carries what the shader (src/shaders/lobby_kit.gdshader) needs to age it:
  UV            metres along and across the grain
  colour red    how exposed an edge is (paint goes there first)
  colour green  how deep in a corner (dirt stays there)
  colour alpha  a tone for each piece, so no two boards match
  colour blue   what it is made of: its place in SLOTS, over 31
Everything is one material and so one draw; only pictures on paper are a second.
Writes assets/models/own/lobby/<name>.glb.
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "assets", "models", "own", "lobby")
FEWER = {"phone": 0.42, "ledger": 0.6, "files_b": 0.6, "files_a": 0.6, "lamp": 0.75}       # the share of triangles these need at arm's length
# The same order as in DressLobby.KIT_MATTER.
SLOTS = ["steel", "ply", "core", "varnish", "laminate", "bakelite", "brass", "rubber", "iron", "enamel", "cloth", "page", "glass", "dark", "card", "cork", "rail", "stone"]


def V(x, y, z):
    return Vector((x, -z, y))


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def curve(pts, step):
    """Catmull-Rom through points, a new one about every `step` metres."""
    P = [Vector(p) for p in pts]
    out = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        n = max(1, round((p2 - p1).length / step))
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    out.append(P[-1])
    return out


class Thing:
    def __init__(self, name, seed):
        self.name = name
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.tone = self.bm.verts.layers.float.new("tone")
        self.what = self.bm.verts.layers.int.new("what")
        self.slots = []
        self.r = random.Random(seed)

    def slot(self, mat):
        mat = "sheet" if mat.startswith("sheet") else "kit"
        if mat not in self.slots:
            self.slots.append(mat)
        return self.slots.index(mat)

    def verts(self, pts, tone):
        out = []
        for p in pts:
            v = self.bm.verts.new(V(*p))
            v[self.tone] = tone
            out.append(v)
        return out

    def face(self, vs, uvs, mat):
        if len(set(vs)) < 3:
            return None
        try:
            f = self.bm.faces.new(vs)
        except ValueError:
            return None
        f.material_index = self.slot(mat)
        for v in vs:
            v[self.what] = SLOTS.index(mat) if mat in SLOTS else SLOTS.index("page")
        for l, uv in zip(f.loops, uvs):
            l[self.uv].uv = uv
        return f

    # ---- shapes

    def loft(self, rings, mat, caps=(True, True), closed=True, mats=None, tone=None):
        """Skin rings of points. U runs along the loft, V round it, in metres."""
        tone = self.r.random() if tone is None else tone
        off = (self.r.uniform(0, 3), self.r.uniform(0, 3))
        rings = [[Vector(p) for p in ring] for ring in rings]
        vs = [self.verts(ring, tone) for ring in rings]
        n = len(rings[0])
        along = [0.0]
        for a, b in zip(rings[:-1], rings[1:]):
            along.append(along[-1] + sum((q - p).length for p, q in zip(a, b)) / n)
        made = []
        for i in range(len(rings) - 1):
            around = [0.0]
            for j in range(n):
                around.append(around[-1] + ((rings[i][(j + 1) % n] - rings[i][j]).length + (rings[i + 1][(j + 1) % n] - rings[i + 1][j]).length) * 0.5)
            for j in range(n if closed else n - 1):
                k = (j + 1) % n
                made.append(self.face([vs[i][j], vs[i][k], vs[i + 1][k], vs[i + 1][j]],
                    [(along[i] + off[0], around[j] + off[1]), (along[i] + off[0], around[j + 1] + off[1]),
                     (along[i + 1] + off[0], around[j + 1] + off[1]), (along[i + 1] + off[0], around[j] + off[1])], mats[i] if mats else mat))
        for end, use in ((0, caps[0]), (-1, caps[1])):
            if use:
                ring = rings[end]
                c = sum(ring, Vector()) / n
                d = (rings[1][0] - rings[0][0]).normalized() if end == 0 else (rings[-1][0] - rings[-2][0]).normalized()
                e1 = (ring[0] - c).normalized() if (ring[0] - c).length > 1e-6 else Vector((1, 0, 0))
                e2 = e1.cross(d)
                uv = [((p - c).dot(e1) + off[0], (p - c).dot(e2) + off[1]) for p in ring]
                order = list(range(n))
                if end == 0:
                    order.reverse()
                made.append(self.face([vs[end][k] for k in order], [uv[k] for k in order], (mats[end] if mats else mat)))
        return [f for f in made if f]

    def tube(self, path, radius, mat, n=10, caps=(True, True), flat=1.0, tone=None):
        path = [Vector(p) for p in path]
        if not isinstance(radius, (int, float)) and len(radius) != len(path):      # given at a few places: spread them
            k = (len(radius) - 1) / (len(path) - 1)
            radius = [lerp(radius[int(i * k)], radius[min(int(i * k) + 1, len(radius) - 1)], i * k % 1) for i in range(len(path))]
        rings = []
        side = None
        for i, p in enumerate(path):
            d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            if side is None:
                side = d.cross(Vector((0, 1, 0)) if abs(d.y) < 0.9 else Vector((0, 0, 1)))
            side = (side - d * side.dot(d)).normalized()
            up = side.cross(d)
            r = radius if isinstance(radius, (int, float)) else radius[i]
            rings.append([p + side * math.cos(a) * r + up * math.sin(a) * r * flat for a in (-math.tau * k / n for k in range(n))])
        return self.loft(rings, mat, caps, tone=tone)

    def lathe(self, profile, mat, n=24, at=(0, 0, 0), turn=None, mats=None, tone=None):
        """Turn (radius, height) pairs about the y axis; `turn` then tips it."""
        rings = []
        m = turn or Matrix.Identity(3)
        for r, h in profile:
            r = max(r, 1e-4)
            rings.append([Vector(at) + m @ Vector((math.cos(a) * r, h, math.sin(a) * r)) for a in (-math.tau * k / n for k in range(n))])
        return self.loft(rings, mat, (True, True), mats=mats, tone=tone)

    def box(self, lo, hi, mat, bevel=0.002, grain="x", at=None, seg=2, tone=None, jitter=0.0):
        """A box with rounded edges. `at`: (pivot, 3x3 matrix) to tip it."""
        tone = self.r.random() if tone is None else tone
        off = (self.r.uniform(0, 3), self.r.uniform(0, 3))
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        lo, hi = Vector(lo), Vector(hi)
        for v in tmp.verts:
            v.co = Vector([lerp(lo[i], hi[i], v.co[i] + 0.5) for i in range(3)])
            if jitter:
                v.co += Vector([self.r.uniform(-jitter, jitter) for _ in range(3)])
        if bevel > 0:
            bmesh.ops.bevel(tmp, geom=list(tmp.edges), offset=min(bevel, min(hi - lo) * 0.45), segments=seg, profile=0.5, affect="EDGES")
        tmp.normal_update()
        g = "xyz".index(grain)
        table = {}
        for v in tmp.verts:
            p = v.co if at is None else Vector(at[0]) + at[1] @ (v.co - Vector(at[0]))
            table[v] = self.verts([p], tone)[0]
        for f in tmp.faces:
            an = [abs(c) for c in f.normal]
            ax = an.index(max(an))
            rest = [i for i in range(3) if i != ax]
            u = g if g in rest else rest[0]
            w = rest[0] if rest[1] == u else rest[1]
            self.face([table[v] for v in f.verts], [(v.co[u] + off[0], v.co[w] + off[1]) for v in f.verts], mat)
        tmp.free()

    def plate(self, fn, nu, nv, thick, mat, size, edge=None, plies=1, tone=None, cell=None):
        """A curved board: fn(s, t) is its upper face. `plies` shows as bands on the edge."""
        tone = self.r.random() if tone is None else tone
        off = (self.r.uniform(0, 3), self.r.uniform(0, 3))

        def nrm(s, t):
            e = 0.01
            a = Vector(fn(min(s + e, 1), t)) - Vector(fn(max(s - e, 0), t))
            b = Vector(fn(s, min(t + e, 1))) - Vector(fn(s, max(t - e, 0)))
            return b.cross(a).normalized()
        S = [i / nu for i in range(nu + 1)]
        T = [i / nv for i in range(nv + 1)]
        top = [[Vector(fn(s, t)) for s in S] for t in T]
        nor = [[nrm(s, t) for s in S] for t in T]
        rim = [(0, i) for i in range(nu)] + [(j, nu) for j in range(nv)] + [(nv, nu - i) for i in range(nu)] + [(nv - j, 0) for j in range(nv)]
        for side in ((0,) if cell is not None else (0, 1)):
            pts = [[top[j][i] - nor[j][i] * (thick * side) for i in range(nu + 1)] for j in range(nv + 1)]
            vs = [self.verts(row, tone) for row in pts]
            for j in range(nv):
                for i in range(nu):
                    q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
                    if not side:          # s, t and the upper side make a left-handed set
                        q.reverse()
                    if cell is None:
                        uvs = [(S[b] * size[0] + off[0], T[a] * size[1] + off[1]) for a, b in q]
                    else:       # one picture of the 4 x 2 sheet of papers; glTF counts V from the top
                        uvs = [((cell % 4 + lerp(0.015, 0.985, S[b])) / 4, 1 - (cell // 4 + lerp(0.015, 0.985, T[a])) / 2) for a, b in q]
                    self.face([vs[a][b] for a, b in q], uvs, mat if cell is None else "sheet")
        for k in range(0 if cell is not None else plies):
            a, b = k / plies, (k + 1) / plies
            t2 = tone if plies == 1 else (0.15 if k % 2 else 0.85)
            up = self.verts([top[j][i] - nor[j][i] * thick * a for j, i in rim], t2)
            dn = self.verts([top[j][i] - nor[j][i] * thick * b for j, i in rim], t2)
            run = 0.0
            for m in range(len(rim)):
                q = (m + 1) % len(rim)
                l = (top[rim[q][0]][rim[q][1]] - top[rim[m][0]][rim[m][1]]).length
                self.face([up[m], up[q], dn[q], dn[m]], [(run, a * thick), (run + l, a * thick), (run + l, b * thick), (run, b * thick)], edge or mat)
                run += l

    def outline(self, pts, thick, mat, frame, edge=None, tone=None):
        """A flat piece of any outline. frame(u, v, h) -> point; h runs 0..thick."""
        tone = self.r.random() if tone is None else tone
        off = (self.r.uniform(0, 3), self.r.uniform(0, 3))
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
        if area < 0:
            pts = pts[::-1]
        front = self.verts([frame(u, v, thick) for u, v in pts], tone)
        back = self.verts([frame(u, v, 0) for u, v in pts], tone)
        made = [self.face(front, [(u + off[0], v + off[1]) for u, v in pts], mat), self.face(back[::-1], [(u + off[0], v + off[1]) for u, v in pts[::-1]], mat)]
        s1, s2 = self.verts([frame(u, v, thick) for u, v in pts], tone), self.verts([frame(u, v, 0) for u, v in pts], tone)
        run = 0.0
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            l = math.dist(pts[i], pts[j])
            made.append(self.face([s1[j], s1[i], s2[i], s2[j]], [(run + l, thick), (run, thick), (run, 0), (run + l, 0)], edge or mat))
            run += l
        return made

    def screw(self, at, normal, r=0.004, mat="steel"):
        """A slotted head, each turned its own way."""
        n = Vector(normal).normalized()
        q = Vector((0, 1, 0)).rotation_difference(n).to_matrix() @ Matrix.Rotation(self.r.uniform(0, math.pi), 3, "Y")
        self.lathe([(r, -0.001), (r, r * 0.18), (r * 0.72, r * 0.42), (0, r * 0.5)], mat, 10, at, q)
        a = Vector(at) + n * r * 0.42
        self.box((-r * 0.86, 0, -r * 0.13), (r * 0.86, r * 0.12, r * 0.13), "dark", 0, at=((0, 0, 0), Matrix.Identity(3)))
        for v in list(self.bm.verts)[-8:]:
            p = Vector((v.co.x, v.co.z, -v.co.y))
            v.co = V(*(a + q @ p))

    # ---- finish

    def save(self, reach=0.05, sharp=46):
        bm = self.bm
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bm.normal_update()
        me = bpy.data.meshes.new(self.name)
        tones = [(v[self.what] / 31.0, v[self.tone]) for v in bm.verts]
        bm.verts.ensure_lookup_table()
        tree = BVHTree.FromBMesh(bm)
        rnd = random.Random(1)
        dirs = []
        while len(dirs) < 20:
            d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1)))
            if d.length > 1e-3:
                dirs.append(d.normalized())
        cols = []
        for v, (what, tone) in zip(bm.verts, tones):
            n = v.normal
            conv, cnt = 0.0, 0
            for e in v.link_edges:
                d = v.co - e.other_vert(v).co
                if d.length > 1e-7:
                    conv += n.dot(d.normalized())
                    cnt += 1
            exposed = min(max((conv / max(cnt, 1) - 0.06) * 3.0, 0.0), 1.0)
            hit = 0.0
            for d in dirs:
                if d.dot(n) < 0:
                    d = -d
                got = tree.ray_cast(v.co + n * 0.0006, d, reach)
                if got[0] is not None:
                    hit += (1.0 - got[3] / reach) * d.dot(n) * 2.0
            cols.append((exposed, min(hit / len(dirs) * 1.3, 1.0), what, tone))
        bm.to_mesh(me)
        bm.free()
        for s in self.slots:
            me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
        attr = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        attr.data.foreach_set("color", [c for col in cols for c in col])
        me.color_attributes.active_color = attr
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(sharp))
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        if self.name in FEWER:
            ob.modifiers.new("d", "DECIMATE").ratio = FEWER[self.name]
        mod = ob.modifiers.new("w", "WEIGHTED_NORMAL")
        mod.keep_sharp = True
        for o in bpy.data.objects:
            o.select_set(o is ob)
        bpy.context.view_layer.objects.active = ob
        os.makedirs(OUT, exist_ok=True)
        path = os.path.join(OUT, self.name + ".glb")
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_animations=False,
                                  export_skins=False, export_morph=False, export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_materials="EXPORT", export_image_format="NONE")
        lo = [min(v.co[i] for v in me.vertices) for i in range(3)]
        hi = [max(v.co[i] for v in me.vertices) for i in range(3)]
        print("KIT %-12s %6d tris %5d KB  size %.3f %.3f %.3f  y0 %.3f  slots %s" % (self.name, sum(len(p.vertices) - 2 for p in me.polygons), os.path.getsize(path) // 1024,
              hi[0] - lo[0], hi[2] - lo[2], hi[1] - lo[1], lo[2], ",".join(self.slots)))


# ---------------------------------------------------------------- the waiting chair

def chair(name, seed, warp, peeled=False, bald=(), bent=0.0):
    """Stacking chair: 22 mm tube, moulded seven-ply seat and back. `bald`: feet without rubber."""
    c = Thing(name, seed)
    foot = 0
    for s in (-1, 1):
        b = bent if s > 0 else 0.0
        front = curve([(0.212 * s + b, 0.012, 0.232), (0.2 * s + b * 0.5, 0.2, 0.208), (0.187 * s, 0.392, 0.178), (0.183 * s, 0.424, 0.155), (0.182 * s, 0.43, 0.12), (0.182 * s, 0.428, -0.02), (0.182 * s, 0.424, -0.168)], 0.035)
        c.tube(front, 0.011, "steel", 12)
        back = curve([(0.212 * s, 0.012, -0.262), (0.198 * s, 0.22, -0.212), (0.184 * s, 0.42, -0.178), (0.181 * s, 0.6, -0.192), (0.18 * s, 0.822, -0.252)], 0.045)
        c.tube(back, 0.011, "steel", 12)
        # Where the seat rail meets the back leg: a bead of braze.
        c.lathe([(0.0128, -0.01), (0.0145, -0.004), (0.0145, 0.004), (0.0128, 0.01)], "steel", 12, (0.183 * s, 0.424, -0.176), Matrix.Rotation(math.pi / 2, 3, "X"))
        for z in (0.232, -0.262):
            if foot not in bald:
                x = 0.212 * s + (b if z > 0 else 0)
                c.lathe([(0.0135, 0.0), (0.0145, 0.003), (0.014, 0.022), (0.0128, 0.03), (0.0112, 0.031)], "rubber", 14, (x, 0, z))
            foot += 1
        c.lathe([(0.0112, 0.0), (0.0116, 0.003), (0.008, 0.007), (0.0, 0.008)], "rubber", 12, (0.18 * s, 0.822, -0.252), Matrix.Rotation(-0.26, 3, "X"))
    for y, z, x in ((0.205, 0.207, 0.198), (0.262, -0.204, 0.194), (0.424, 0.128, 0.182), (0.42, -0.12, 0.182)):
        c.tube(curve([(-x, y, z), (0, y - 0.0015, z), (x, y, z)], 0.06), 0.0075, "steel", 10, (False, False))

    def seat(s, t, lift=0.0):
        u, v = s * 2 - 1, t * 2 - 1
        k = 1 - 0.115 * abs(v) ** 7
        q = 1 - 0.1 * abs(u) ** 7
        y = 0.4545 - 0.014 * (1 - u * u) * smooth(1.0, 0.1, abs(v)) - 0.034 * max(v - 0.42, 0) ** 2 / 0.336 + 0.014 * max(-v - 0.3, 0)
        y += warp * (u * v * 0.006 + 0.004 * u * u * v)
        return (u * 0.206 * k, y + lift, v * 0.206 * q + 0.012)

    def veneer(s, t):
        # The top ply has let go at one front corner and curls up.
        far = max(s * 0.9 + t - 1.42, 0.0)
        x, y, z = seat(s, t, 0.0012)
        return (x - far * 0.03, y + 0.42 * far * far, z - far * 0.05)
    c.plate(seat, 18, 18, 0.0085, "ply", (0.41, 0.41), "core", 5)
    if peeled:
        c.plate(veneer, 18, 18, 0.0011, "ply", (0.41, 0.41), "core", 1)

    def rest(s, t):
        u, v = s * 2 - 1, t * 2 - 1
        k = 1 - 0.07 * abs(v) ** 7
        y = 0.742 - v * 0.096 * (1 - 0.13 * abs(u) ** 7) + warp * 0.004 * u * u * u
        z = -0.2 - (y - 0.64) * 0.28 - 0.03 * (1 - u * u) + 0.016
        return (u * 0.212 * k, y, z)
    c.plate(rest, 18, 9, 0.0085, "ply", (0.42, 0.19), "core", 5)
    for s in (-1, 1):
        for y in (0.69, 0.79):
            c.screw((0.178 * s, y, -0.2 - (y - 0.64) * 0.28 - 0.03 * 0.3 + 0.0163), (0, 0.27, 1), 0.0062)
        for z in (0.125, -0.115):
            c.screw((0.168 * s, 0.4505, z), (0, 1, 0), 0.0062)
    c.save()


# ---------------------------------------------------------------- on the counter

def lamp():
    """A cast foot, a gooseneck, a spun shade."""
    c = Thing("lamp", 31)
    c.lathe([(0.082, 0.0), (0.087, 0.002), (0.088, 0.007), (0.084, 0.013), (0.07, 0.02), (0.045, 0.028), (0.026, 0.036), (0.019, 0.045), (0.017, 0.058), (0.0135, 0.062), (0.0125, 0.075), (0.009, 0.078)], "enamel", 36)
    c.lathe([(0.0065, 0), (0.0085, 0.002), (0.0085, 0.008), (0.006, 0.012), (0, 0.0125)], "bakelite", 14, (0.0, 0.0235, 0.056), Matrix.Rotation(0.35, 3, "X"))
    neck = curve([(0, 0.075, 0), (0.004, 0.16, -0.004), (0.002, 0.27, -0.012), (-0.012, 0.36, -0.004), (-0.05, 0.425, 0.03), (-0.105, 0.44, 0.075), (-0.142, 0.418, 0.107)], 0.0026)
    c.tube(neck, [0.0062 + (0.0009 if i % 2 else 0.0) for i in range(len(neck))], "steel", 8)
    nod = Vector((-0.48, -0.78, 0.4)).normalized()
    q = Vector((0, 1, 0)).rotation_difference(nod).to_matrix()
    top = Vector(neck[-1]) - nod * 0.004
    c.lathe([(0.011, 0.0), (0.0165, 0.004), (0.0175, 0.012), (0.0165, 0.03), (0.021, 0.036), (0.0215, 0.04)], "bakelite", 20, top, q)
    # One skin outside and one inside, with the rim rolled over between them.
    c.lathe([(0.0205, 0.034), (0.026, 0.036), (0.034, 0.042), (0.045, 0.056), (0.057, 0.078), (0.068, 0.104), (0.077, 0.131), (0.0795, 0.137), (0.0812, 0.1385), (0.0815, 0.1405),
             (0.0803, 0.1418), (0.0785, 0.1405), (0.0755, 0.131), (0.0665, 0.104), (0.0555, 0.0785), (0.0435, 0.0572), (0.033, 0.0436), (0.02, 0.038)], "enamel", 40, top, q)
    c.lathe([(0.013, 0.038), (0.0135, 0.062), (0.0125, 0.064), (0.0118, 0.05), (0.0, 0.049)], "brass", 18, top, q)
    # The bulb broke in its socket.
    for k in range(5):
        a = k * 1.3
        m = q @ Matrix.Rotation(a, 3, "Y")
        c.outline([(-0.005, 0), (0.0055, 0), (0.004, 0.012 + 0.005 * c.r.random()), (-0.001, 0.021 * c.r.uniform(0.6, 1.0)), (-0.004, 0.012)], 0.0005, "glass",
                  lambda u, v, h, m=m: tuple(top + m @ Vector((u, 0.062 + v, 0.0112 + v * 0.12 + h))))
    c.save(0.03)


def phone():
    """A table telephone of the fifties, its receiver lying beside it."""
    c = Thing("phone", 47)

    def ring(y, w, zf, zb, r, n=9):
        out = []
        for cx, cz, a0 in ((w - r, zf - r, 0.5 * math.pi), (-w + r, zf - r, math.pi), (-w + r, zb + r, 1.5 * math.pi), (w - r, zb + r, 2 * math.pi)):
            for k in range(n):
                a = a0 + 0.5 * math.pi * k / (n - 1)
                out.append((cx + math.cos(a) * r, y, cz + math.sin(a) * r))
        return out
    body = [(0.004, 0.092, 0.108, -0.092, 0.03), (0.006, 0.097, 0.113, -0.097, 0.034), (0.013, 0.098, 0.114, -0.098, 0.034), (0.02, 0.096, 0.111, -0.096, 0.034), (0.034, 0.088, 0.096, -0.09, 0.034),
            (0.05, 0.079, 0.074, -0.083, 0.032), (0.066, 0.071, 0.05, -0.077, 0.03), (0.08, 0.066, 0.026, -0.073, 0.027), (0.09, 0.063, 0.008, -0.07, 0.024), (0.0965, 0.059, -0.004, -0.066, 0.02), (0.099, 0.052, -0.012, -0.059, 0.014), (0.0995, 0.04, -0.022, -0.05, 0.01)]
    c.loft([ring(*b)[::-1] for b in body], "bakelite", (True, True))
    for sx in (-1, 1):
        for sz in (0.085, -0.07):
            c.lathe([(0.009, 0), (0.01, 0.002), (0.009, 0.006)], "rubber", 12, (sx * 0.072, 0, sz))
    # Cradle: two horns each side, the plungers between them.
    for sx in (-1, 1):
        for sz in (0.012, -0.076):
            c.tube(curve([(sx * 0.05, 0.09, -0.033 + (sz + 0.033) * 0.5), (sx * 0.054, 0.108, -0.033 + (sz + 0.033) * 0.72), (sx * 0.055, 0.126, sz), (sx * 0.055, 0.132, sz * 1.04)], 0.006), [0.0095, 0.0085, 0.0075, 0.0068, 0.0052], "bakelite", 10)
        c.lathe([(0.0045, 0), (0.0045, 0.012), (0.003, 0.0135), (0, 0.014)], "brass", 12, (sx * 0.036, 0.098, -0.033))
    # The dial lies on the slope of the front.
    tilt = Vector((0, 0.79, 0.61)).normalized()
    q = Vector((0, 1, 0)).rotation_difference(tilt).to_matrix()
    mid = Vector((0, 0.0585, 0.0655))
    c.lathe([(0.041, -0.006), (0.0425, 0.0), (0.0425, 0.004), (0.041, 0.0055), (0.0385, 0.0055), (0.0375, 0.004), (0.0, 0.004)], "steel", 40, mid, q)
    c.lathe([(0.0355, 0.0055), (0.0362, 0.0065), (0.0362, 0.0085), (0.0352, 0.0095), (0.015, 0.0098), (0.0145, 0.011), (0.012, 0.0118), (0.0, 0.012)], "steel", 40, mid, q)
    for k in range(10):
        a = math.radians(62 + k * 29.5)
        at = mid + q @ Vector((math.cos(a) * 0.0263, 0.0091, -math.sin(a) * 0.0263))
        c.lathe([(0.0062, -0.0004), (0.0068, 0.0012), (0.0058, 0.0017), (0.0054, 0.0011), (0.0053, 0.0006), (0.0, 0.0006)], "steel", 16, at, q)
        c.lathe([(0.0053, 0.0), (0.0053, 0.0008), (0.0, 0.0009)], "dark", 14, at, q)
    stop = mid + q @ Vector((0.031, 0.011, 0.014))
    c.box((-0.009, 0, -0.0022), (0.009, 0.0022, 0.0022), "steel", 0.0008, at=((0, 0, 0), Matrix.Identity(3)))
    m = q @ Matrix.Rotation(0.5, 3, "Y")
    for v in list(c.bm.verts)[-24:]:
        p = Vector((v.co.x, v.co.z, -v.co.y))
        v.co = V(*(stop + m @ p))
    # The receiver, on its side on the counter.
    hold = Matrix.Rotation(0.75, 3, "Y") @ Matrix.Rotation(math.radians(82), 3, "X")
    base = Vector((-0.2, 0.0365, 0.075))
    grip = curve([(-0.088, 0.012, 0), (-0.07, 0.0255, 0), (-0.045, 0.034, 0), (0, 0.0375, 0), (0.045, 0.034, 0), (0.07, 0.0255, 0), (0.088, 0.012, 0)], 0.008)
    rad = [0.0125 + 0.006 * abs(p.x / 0.088) ** 3 for p in grip]
    c.tube([base + hold @ p for p in grip], rad, "bakelite", 16, flat=0.86)
    for s in (-1, 1):
        ear = Matrix.Rotation(s * 0.3, 3, "Z") @ Matrix.Rotation(math.pi, 3, "X")
        c.lathe([(0.012, -0.012), (0.023, -0.008), (0.0285, -0.001), (0.0295, 0.006), (0.0285, 0.0125), (0.0278, 0.013), (0.0285, 0.0137), (0.0282, 0.021), (0.026, 0.0245), (0.018, 0.0235), (0.0, 0.022)], "bakelite", 30, base + hold @ Vector((s * 0.092, 0.006, 0)), hold @ ear)
        for k in range(7):
            a = k * math.tau / 6
            r = 0 if k == 6 else 0.0085
            c.lathe([(0.0016, 0), (0.0016, 0.0004), (0, 0.0004)], "dark", 7, base + hold @ (Vector((s * 0.092, 0.006, 0)) + ear @ Vector((math.cos(a) * r, 0.0232, math.sin(a) * r))), hold @ ear)
    # Its cord: cloth over wire, still curled.
    end = base + hold @ Vector((-0.112, 0.0, 0.0))
    axis = curve([(-0.094, 0.012, -0.05), (-0.125, 0.0075, -0.062), (-0.19, 0.0075, -0.05), (-0.255, 0.0075, -0.012), (-0.285, 0.0075, 0.04), (end.x - 0.01, 0.0085, end.z - 0.012), (end.x, end.y - 0.006, end.z)], 0.00115)
    coil = []
    side = Vector((0, 1, 0))
    for i, p in enumerate(axis):
        d = (axis[min(i + 1, len(axis) - 1)] - axis[max(i - 1, 0)]).normalized()
        side = (side - d * side.dot(d)).normalized()
        k = min(i, len(axis) - 1 - i)
        r = 0.0052 * min(k / 14.0, 1.0)
        coil.append(p + (side * math.cos(i * 0.9) + d.cross(side) * math.sin(i * 0.9)) * r)
    c.tube(coil, 0.0016, "cloth", 5)
    c.save(0.03)


def ledger():
    """The book everyone signed, open where they stopped."""
    c = Thing("ledger", 53)
    for s in (-1, 1):
        def cover(u, t, s=s):
            x = (u if s > 0 else 1 - u)
            return (s * (0.006 + x * 0.226), 0.0066 + 0.0015 * x * (1 if s > 0 else 0.4) + 0.004 * smooth(0.86, 1.0, x) * smooth(0.7, 1.0, t if s > 0 else 1 - t), (t - 0.5) * 0.318)
        c.plate(cover, 14, 10, 0.0034, "cloth", (0.226, 0.318), None, 1, tone=0.3)
        for z in (-1, 1):       # leather corners
            c.outline([(0, 0), (0.042, 0), (0, 0.042)] if s * z > 0 else [(0, 0), (0, 0.042), (0.042, 0)], 0.0007, "ply",
                      lambda u, v, h, s=s, z=z: (s * (0.2335 - u), 0.0082 + h - 0.0002, z * (0.1605 - v)), tone=0.05)

        def page(u, t, lift=0.0, s=s):
            x = u if s > 0 else 1 - u
            hump = 0.026 * math.sin(min(x * 1.75 + 0.1, 1.0) * math.pi) * (1 - x * 0.42) + 0.011 * (1 - x) ** 2
            wave = 0.0022 * math.sin(t * 9 + x * 5 + s) * x + 0.0016 * math.sin(t * 23 + x * 11)
            return (s * (0.0015 + x * 0.21), 0.0092 + hump * (1.0 if s > 0 else 0.72) + wave + lift, (t - 0.5) * 0.297)
        c.plate(lambda u, t: page(u, t), 20, 12, 0.0055, "page", (0.21, 0.297), "core", 4, tone=0.5)
        # Three leaves that will not lie flat again.
        for k in range(3):
            lift = 0.0014 + 0.0016 * k
            turn = 0.02 * (k - 1)
            curl = c.r.uniform(0.3, 1.0)

            def loose(u, t, s=s, lift=lift, turn=turn, curl=curl):
                x = u if s > 0 else 1 - u
                p = page(u, t, lift)
                return (p[0] - s * 0.012 * x * x * curl, p[1] + 0.03 * curl * max(x - 0.55, 0) ** 2 * (1 + 1.5 * smooth(0.5, 1, t)), p[2] + turn * x * 0.12)
            c.plate(loose, 16, 10, 0.00025, "page", (0.21, 0.297), "page", 1, tone=0.5, cell=6)
    c.tube(curve([(0.0, 0.017, -0.15), (0.004, 0.026, -0.06), (0.012, 0.041, 0.05), (0.02, 0.034, 0.15), (0.03, 0.008, 0.172), (0.045, 0.002, 0.2)], 0.01), 0.0022, "cloth", 6, flat=0.25)
    c.save(0.03)


# ---------------------------------------------------------------- what is fixed

def radiator():
    """Cast iron, fourteen sections, on the pipes that fed it. Origin: floor, wall side, middle."""
    c = Thing("radiator", 61)
    n = 14
    for i in range(n):
        x = (i - (n - 1) / 2) * 0.062
        tone = c.r.random()
        for z in (0.048, 0.1, 0.152):
            path = curve([(x, 0.115, z), (x, 0.16, z), (x, 0.3, z), (x, 0.52, z), (x, 0.66, z), (x, 0.705, z)], 0.09)
            c.tube(path, [0.0225, 0.019, 0.019, 0.019, 0.019, 0.0225], "iron", 10, (False, False), flat=1.05, tone=tone)
        for y, r in ((0.108, 0.026), (0.712, 0.0285)):
            c.tube(curve([(x, y, 0.026), (x, y, 0.036), (x, y, 0.1), (x, y, 0.164), (x, y, 0.174)], 0.03), [0.012, r, r, r, r, 0.012], "iron", 12, tone=tone)
        if i < n - 1:
            for y in (0.108, 0.712):
                c.tube([(x + 0.02, y, 0.1), (x + 0.042, y, 0.1)], 0.021, "iron", 12, (False, False))
    for i in (0, n - 1):
        x = (i - (n - 1) / 2) * 0.062
        for z in (0.048, 0.152):
            c.tube(curve([(x, 0.0, z * 1.06 - 0.006), (x, 0.03, z), (x, 0.09, z)], 0.02), [0.024, 0.019, 0.0165, 0.017, 0.02], "iron", 10)
    e = (n - 1) / 2 * 0.062 + 0.02
    c.lathe([(0.017, 0), (0.017, 0.02), (0.012, 0.026), (0, 0.027)], "iron", 6, (e, 0.712, 0.1), Matrix.Rotation(-math.pi / 2, 3, "Z"))
    # The valve, its wheel, and the pipe down through the floor.
    c.tube(curve([(-e, 0.108, 0.1), (-e - 0.045, 0.108, 0.1), (-e - 0.07, 0.1, 0.1), (-e - 0.078, 0.075, 0.1), (-e - 0.078, 0.0, 0.1)], 0.016), 0.0125, "iron", 12)
    c.lathe([(0.018, 0), (0.021, 0.004), (0.021, 0.03), (0.018, 0.034)], "brass", 8, (-e - 0.02, 0.108, 0.1), Matrix.Rotation(math.pi / 2, 3, "Z"))
    c.lathe([(0.0105, 0.0), (0.0105, 0.03), (0.007, 0.034), (0.007, 0.05)], "brass", 12, (-e - 0.036, 0.118, 0.1))
    c.lathe([(0.012, 0.046), (0.026, 0.05), (0.03, 0.054), (0.03, 0.062), (0.026, 0.066), (0.0, 0.068)], "bakelite", 12, (-e - 0.036, 0.118, 0.1))
    c.lathe([(0.032, 0), (0.031, 0.003), (0.02, 0.007), (0.0135, 0.008)], "steel", 20, (-e - 0.078, 0, 0.1))
    c.save(0.06, 60)


def railing():
    """The balcony's: 8.8 m of tube and rod, welded by somebody in a hurry. Origin: left end, slab level."""
    c = Thing("railing", 71)
    L = 8.8
    c.tube(curve([(0, 1.02, 0), (1.5, 1.018, 0.001), (3.0, 1.021, 0), (4.2, 1.012, 0.004), (5.6, 1.019, -0.002), (7.2, 1.021, 0), (L, 1.02, 0)], 0.35), 0.0212, "rail", 14, (False, False))
    for y, r in ((0.875, 0.0095), (0.115, 0.0105)):
        c.tube(curve([(0, y, 0), (2.9, y - 0.002, 0.001), (4.2, y - 0.007, 0.003), (5.9, y, 0), (L, y, 0)], 0.5), r, "rail", 8, (False, False))
    posts = [0.07 + k * (L - 0.14) / 6 for k in range(7)]
    for x in posts:
        c.tube([(x, 0.0, 0), (x, 0.5, 0), (x, 1.004, 0)], 0.0168, "rail", 12, (False, False))
        c.lathe([(0.019, 1.0 - 0.012), (0.0235, 1.0 - 0.004), (0.0215, 1.0 + 0.004)], "rail", 12, (x, 0, 0))
        c.box((x - 0.045, 0, -0.045), (x + 0.045, 0.008, 0.045), "rail", 0.0015)
        c.lathe([(0.0195, 0.008), (0.021, 0.012), (0.0175, 0.018)], "rail", 12, (x, 0, 0))
        for sx in (-1, 1):
            for sz in (-1, 1):
                c.lathe([(0.0085, 0.008), (0.0085, 0.0145), (0.007, 0.016), (0.0045, 0.016), (0.0045, 0.022), (0, 0.0225)], "rail", 6, (x + sx * 0.031, 0, sz * 0.031))
    for a, b in zip(posts[:-1], posts[1:]):
        for k in range(1, 11):
            x = lerp(a, b, k / 11)
            hit = 2.6 < x < 3.0
            bow = c.r.uniform(-0.002, 0.002) + (0.05 if hit else 0.0)
            c.tube(curve([(x, 0.115, 0), (x + bow * 0.7, 0.35, bow), (x + bow, 0.52, bow * 1.1), (x + bow * 0.5, 0.72, bow * 0.5), (x, 0.875, 0)], 0.2 if not hit else 0.09), 0.0062, "rail", 6, (False, False))
            for y in (0.115, 0.875):
                c.lathe([(0.0072, -0.014 if y > 0.5 else 0.007), (0.0105, -0.009 if y > 0.5 else 0.011), (0.0066, -0.004 if y > 0.5 else 0.017)] if y < 0.5 else [(0.0066, -0.017), (0.0105, -0.011), (0.0072, -0.007)], "rail", 6, (x, y, 0))
    c.save(0.04, 55)


def broken_top(r, w, y0, y1, teeth):
    """The end of a board that was kicked through: long splinters along the grain."""
    out = []
    for k in range(teeth * 2 + 1):
        u = w * k / (teeth * 2)
        out.append((u, y1 - (r.uniform(0.0, 0.03) if k % 2 else r.uniform(0.05, y0))))
    return out


def counter():
    """The reception desk: 3.1 m, one end on the wall. Origin: floor, left front corner; it runs to +x and back to -z."""
    c = Thing("counter", 83)
    L, D, TOP = 3.1, 0.72, 1.0
    # Boards: tongue and groove, each with its edges eased, none quite like the next.
    x, n = 0.0, 0
    while x < L - 0.01:
        w = min(0.0945, L - x)
        lean = c.r.uniform(-0.0014, 0.0014)
        out = c.r.uniform(-0.0012, 0.0016)
        tilt = Matrix.Rotation(lean * (1 if n % 2 else -1), 3, "Z")
        if n == 4:
            # Kicked in: only the head of it is left, torn along the grain.
            saw = broken_top(c.r, w - 0.002, 0.2, 0.0, 4)
            pts = [(u, 0.62 + v) for u, v in saw] + [(w - 0.002, 0.972), (0, 0.972)]
            c.outline(pts, 0.013, "varnish", lambda u, v, h, x=x: (x + 0.001 + u, v, 0.001 + h), "core")
            saw = broken_top(c.r, w - 0.002, 0.09, 0.0, 3)
            pts = [(0, 0.1), (w - 0.002, 0.1)] + [(u, 0.27 + v) for u, v in reversed(saw)]
            c.outline(pts, 0.013, "varnish", lambda u, v, h, x=x: (x + 0.001 + u, v, 0.001 + h - 0.02 * max(v - 0.1, 0)), "core")
        elif n == 5:
            m = Matrix.Rotation(0.055, 3, "Z") @ Matrix.Rotation(-0.05, 3, "X")
            c.box((x + 0.012, 0.106, 0.004), (x + w + 0.01, 0.952, 0.0175), "varnish", 0.0028, "y", ((x + w * 0.5, 0.95, 0.01), m))
        else:
            c.box((x + 0.0006, 0.1, out), (x + w, 0.972, 0.0135 + out), "varnish", 0.0032, "y", ((x + w / 2, 0.5, 0), tilt), 2)
            for y in (0.14, 0.93):
                c.lathe([(0.0016, 0.0), (0.0016, 0.0006), (0, 0.0007)], "steel", 7, (x + w / 2 + c.r.uniform(-0.006, 0.006), y + c.r.uniform(-0.004, 0.004), 0.0134 + out), Matrix.Rotation(math.pi / 2, 3, "X"))
        x += 0.0955
        n += 1
    for k in range(7):
        z = -0.004 - k * 0.0995
        out = c.r.uniform(-0.0012, 0.0016)
        c.box((-0.0135 - out, 0.1, z - 0.0985), (0.0 - out, 0.972, z), "varnish", 0.0032, "y")
    c.box((-0.017, 0.1, -0.006), (0.0035, 0.972, 0.0185), "varnish", 0.005, "y")
    # What it is nailed to, seen through the hole.
    for y in (0.105, 0.5, 0.93):
        c.box((0.0, y, -0.04), (L, y + 0.045, -0.0015), "core", 0.002)
    for x in (0.02, 0.33, 0.78, 1.24, 1.7, 2.16, 2.62, 3.05):
        c.box((x, 0.0, -0.09), (x + 0.045, 0.97, -0.041), "core", 0.002, "y")
    c.box((0.02, 0.0, -D + 0.03), (0.062, 0.97, -D + 0.075), "core", 0.002, "y")
    # Plinth, set back, scuffed by fifty years of shoes.
    c.box((0.02, 0.0, -0.045), (L, 0.1, -0.022), "dark", 0.002)
    c.box((0.02, 0.0, -D + 0.02), (0.043, 0.1, -0.045), "dark", 0.002, "z")
    # The top: two lengths of polished stone on a board, meeting over a post. The edge people leaned on is worn
    # round and bitten; the free corner has been knocked off.
    c.box((-0.03, TOP - 0.028, -D), (L, TOP - 0.0045, 0.03), "core", 0.0012)

    def bite(run, wear):
        n = noise.noise(Vector((run * 9.0, 2.7, wear))) * 0.7 + noise.noise(Vector((run * 31.0, 7.1, wear))) * 0.45
        return 0.0012 + 0.026 * max(n - 0.20, 0) ** 1.25 + 0.0014 * (noise.noise(Vector((run * 80, 1.3, wear))) + 0.5)

    def slab(x0, x1, tip, free):
        ns, nt = max(6, int((x1 - x0) / 0.028)), 26
        S, T = [lerp(x0, x1, i / ns) for i in range(ns + 1)], [lerp(0.057, -D - 0.021, j / nt) for j in range(nt + 1)]
        edge = [(x, T[0], 0, 1, x) for x in S[:-1]] + [(S[-1], z, 1, 0, 5.1 + z) for z in T[:-1]] + [(x, T[-1], 0, -1, 9 + x) for x in reversed(S[1:])] + [(S[0], z, -1, 0, 14 + z) for z in reversed(T[1:])]

        def lay(x, y, z):
            return Vector((x, y + tip * (x - x0) + 0.0007 * noise.noise(Vector((x * 2.2, z * 3.0, 0.3))), z))
        rings = []
        for drop, inset, deep in ((0.0, 0.0050, 1.0), (0.0016, 0.0018, 0.93), (0.0055, 0.0, 0.70), (0.0165, 0.0, 0.22), (0.0385, 0.0, 0.0)):
            ring = []
            for x, z, ox, oz, run in edge:
                worn = bite(run, x0) * (1.0 if oz > 0 or (ox < 0 and free) else 0.35)
                gone = max(0.085 - math.hypot((x - x0) * 0.9, (z - T[0]) * 1.1), 0) * (1.25 - 9.0 * drop) if free else 0.0
                # Corners go in on both axes, edges on their own.
                ix = (-1 if ox > 0 else 1 if ox < 0 else 0) * (inset + worn * deep) + gone * 0.7
                iz = (-1 if oz > 0 else 1 if oz < 0 else 0) * (inset + worn * deep) - gone * 0.6
                ring.append(lay(x + ix, TOP + 0.0345 - drop - (worn * 0.22 if drop == 0 else 0), z + iz))
            rings.append(ring)
        n = len(edge)
        tone = c.r.random()
        rows = [c.verts(r, tone) for r in rings]
        for a, b_ in zip(rows, rows[1:]):
            for i in range(n):
                k = (i + 1) % n
                pa, pb = rings[0][i], rings[0][k]
                w = (pa - pb).length
                c.face([a[i], b_[i], b_[k], a[k]], [(pa.x, pa.z), (pa.x, pa.z + 0.012), (pb.x, pb.z + 0.012), (pb.x, pb.z)], "stone")
        # The face of it: rows from the front edge to the back one, between the rim's own points.
        front = list(range(ns + 1))
        back = [ns + nt + (ns - i) for i in range(ns + 1)]
        left = [0] + [n - j for j in range(1, nt)] + [back[0]]
        right = [ns + j for j in range(nt + 1)]
        grid = []
        for j in range(nt + 1):
            row = []
            for i in range(ns + 1):
                if j == 0:
                    row.append(rows[0][front[i]])
                elif j == nt:
                    row.append(rows[0][back[i]])
                elif i == 0:
                    row.append(rows[0][left[j]])
                elif i == ns:
                    row.append(rows[0][right[j]])
                else:
                    row.append(None)
            grid.append(row)
        keep_i = [0] + list(range(4, ns - 3, 5)) + [ns]
        keep_j = [0] + list(range(4, nt - 3, 5)) + [nt]
        inner = {(j, i): c.verts([lay(S[i], TOP + 0.0345, T[j])], tone)[0] for j in keep_j[1:-1] for i in keep_i[1:-1]}

        def fan(outer, inside):
            """Fill between a fine row and a coarse one that run the same way."""
            a = b_ = 0
            while a < len(outer) - 1 or b_ < len(inside) - 1:
                go = b_ == len(inside) - 1 or (a < len(outer) - 1 and (outer[a + 1].co - inside[b_].co).length <= (inside[b_ + 1].co - outer[a].co).length)
                tri = [outer[a], outer[a + 1], inside[b_]] if go else [outer[a], inside[b_ + 1], inside[b_]]
                a, b_ = (a + 1, b_) if go else (a, b_ + 1)
                c.face(tri, [(v.co.x, -v.co.y) for v in tri], "stone")
        ji, ii = keep_j[1:-1], keep_i[1:-1]
        fan([grid[0][i] for i in range(ns + 1)], [inner[ji[0], i] for i in ii])
        fan([grid[j][ns] for j in range(nt + 1)], [inner[j, ii[-1]] for j in ji])
        fan([grid[nt][i] for i in reversed(range(ns + 1))], [inner[ji[-1], i] for i in reversed(ii)])
        fan([grid[j][0] for j in reversed(range(nt + 1))], [inner[j, ii[0]] for j in reversed(ji)])
        for j0, j1 in zip(ji, ji[1:]):
            for i0, i1 in zip(ii, ii[1:]):
                q = [inner[j0, i0], inner[j0, i1], inner[j1, i1], inner[j1, i0]]
                c.face(q, [(v.co.x, -v.co.y) for v in q], "stone")
    slab(-0.056, 1.519, 0.0, True)
    slab(1.523, L, -0.0016, False)
    # Staff side: the case the drawer runs in, cupboard doors under it, long shelves.
    for x in (0.28, 1.2):
        c.box((x, 0.0, -D + 0.03), (x + 0.018, 0.97, -0.05), "varnish", 0.0012, "y")
    c.box((0.298, 0.075, -D + 0.05), (1.2, 0.093, -0.05), "core", 0.001)
    c.box((0.298, 0.6, -D + 0.032), (1.2, 0.618, -0.05), "core", 0.001)
    for x, ajar in ((0.3015, 0.0), (0.7515, 0.42)):
        hinge = x if ajar == 0 else x + 0.445
        m = Matrix.Rotation(ajar, 3, "Y")
        c.box((x, 0.095, -D + 0.012), (x + 0.445, 0.596, -D + 0.03), "varnish", 0.002, "y", ((hinge, 0.3, -D + 0.03), m))
        kx = x + (0.41 if ajar == 0 else 0.035)
        at = Vector((hinge, 0.4, -D + 0.03)) + m @ (Vector((kx, 0.4, -D + 0.012)) - Vector((hinge, 0.4, -D + 0.03)))
        c.lathe([(0.006, 0), (0.0055, 0.01), (0.011, 0.016), (0.012, 0.022), (0.008, 0.027), (0, 0.028)], "brass", 16, at, m @ Matrix.Rotation(-math.pi / 2, 3, "X"))

    def sag(y0, drop):
        return lambda s, t: (lerp(1.22, L - 0.01, s), y0 - drop * math.sin(s * math.pi) * (0.7 + 0.3 * t), lerp(-D + 0.04, -0.05, t))
    c.plate(sag(0.52, 0.03), 16, 3, 0.019, "core", (1.86, 0.62), "core", 1)
    c.plate(sag(0.115, 0.004), 8, 2, 0.019, "core", (1.86, 0.62), "core", 1)
    for x in (1.225, 2.15, 3.07):
        c.box((x, 0.1, -D + 0.05), (x + 0.02, 0.5 if x != 2.15 else 0.484, -0.05), "core", 0.0015, "y")
    c.save(0.06)


def cupboard():
    """Behind reception: open shelves to the ceiling of a tall man. Origin: floor, back, middle."""
    c = Thing("cupboard", 97)
    W, H, D = 0.9, 1.94, 0.33
    c.box((-W / 2 + 0.01, 0.02, 0.0), (W / 2 - 0.01, H - 0.01, 0.006), "core", 0.0005, "y")
    for x in (-W / 2, -0.009, W / 2 - 0.019):
        c.box((x, 0.0, 0.004), (x + 0.019, H, D), "varnish", 0.0018, "y")
    c.box((-W / 2 - 0.018, H, 0.0), (W / 2 + 0.018, H + 0.022, D + 0.022), "varnish", 0.005)
    c.box((-W / 2 - 0.008, H - 0.018, 0.0), (W / 2 + 0.008, H, D + 0.01), "varnish", 0.003)
    c.box((-W / 2 + 0.019, 0.0, D - 0.04), (W / 2 - 0.019, 0.078, D - 0.022), "varnish", 0.0015)
    for bay, x0, x1 in ((0, -W / 2 + 0.0195, -0.0095), (1, 0.0105, W / 2 - 0.0195)):
        for k in range(5):
            y = 0.09 + k * 0.37
            if bay == 1 and k == 3:
                # One end dropped off its pegs and everything slid.
                a = Matrix.Rotation(-0.36, 3, "Z")
                c.box((x0, y, 0.01), (x1 - 0.005, y + 0.018, D - 0.02), "core", 0.0015, at=((x0, y, 0.1), a))
                continue
            drop = c.r.uniform(0.002, 0.011)
            c.plate(lambda s, t, y=y, x0=x0, x1=x1, d=drop: (lerp(x0, x1, s), y + 0.018 - d * math.sin(s * math.pi), lerp(0.007, D - 0.015, t)), 10, 2, 0.018, "core", (0.43, 0.31), "varnish", 1)
    c.save(0.09)


def files(name, seed, count, lean):
    """A run of box files and folders. Origin: shelf level, left end, front of the spines at +z."""
    c = Thing(name, seed)
    x = 0.0
    for i in range(count):
        kind = c.r.random()
        w = c.r.uniform(0.052, 0.074) if kind < 0.5 else c.r.uniform(0.014, 0.034)
        h = c.r.uniform(0.29, 0.318) if kind < 0.5 else c.r.uniform(0.235, 0.3)
        d = c.r.uniform(0.215, 0.245)
        a = lean * (i / max(count - 1, 1)) * c.r.uniform(0.75, 1.1)
        turn = Matrix.Rotation(-a, 3, "Z") @ Matrix.Rotation(c.r.uniform(-0.05, 0.05), 3, "Y")
        at = ((x, 0, 0), turn)
        z = c.r.uniform(-0.018, 0.0)
        tone = c.r.random()
        mat = "cloth" if kind < 0.7 else "card"
        if kind < 0.5:
            t = 0.0032
            c.box((x, 0, z - d), (x + w, h, z), mat, 0.0022, "y", at, tone=tone)
            c.box((x + w * 0.16, h * 0.56, z - 0.0002), (x + w * 0.84, h * 0.82, z + 0.0006), "page", 0.0002, "y", at, 1, tone=0.4)
            c.lathe([(0.0098, 0), (0.0112, 0.0012), (0.0102, 0.0022), (0.0088, 0.0016), (0.0086, 0.0004), (0, 0.0003)], "steel", 16, Vector((x, 0, 0)) + turn @ Vector((w * 0.5, h * 0.2, z)), turn @ Matrix.Rotation(math.pi / 2, 3, "X"))
        else:
            c.box((x, 0, z - d), (x + 0.0016, h, z), mat, 0.0005, "y", at, 1, tone=tone)
            c.box((x + w - 0.0016, 0, z - d), (x + w, h - 0.006, z), mat, 0.0005, "y", at, 1, tone=tone)
            for k in range(max(2, int(w / 0.004))):
                px = x + 0.002 + k * 0.004
                if px < x + w - 0.004:
                    s = c.r.uniform(0.002, 0.014)
                    c.box((px, 0.002, z - d + 0.004), (px + 0.0028, h - 0.004 - s, z - s * 0.6), "page", 0.0004, "y", at, 1, tone=c.r.random())
        x += w / max(math.cos(a), 0.5) + 0.003 + h * 0.0 * a
    c.save(0.03)


def board():
    """The notice board's frame and cork. Origin: middle, on the wall, facing +z."""
    c = Thing("board", 101)
    W, H = 1.2, 0.86
    c.plate(lambda s, t: ((s - 0.5) * W, (0.5 - t) * H, 0.0125 + 0.0012 * noise.noise(Vector((s * 5, t * 4, 1))) + 0.005 * smooth(0.75, 1, s) * smooth(0.6, 1, t)), 20, 14, 0.008, "cork", (W, H), "cork", 1)
    prof = [(0.0, 0.0), (0.0, 0.021), (0.004, 0.026), (0.012, 0.0285), (0.026, 0.0285), (0.031, 0.024), (0.034, 0.0165), (0.04, 0.0155), (0.042, 0.0135), (0.042, 0.0)]
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for k in range(4):
        a, b = corners[k], corners[(k + 1) % 4]
        gap = c.r.uniform(0.0003, 0.0016) if k != 2 else 0.004        # one mitre has opened
        rings = []
        for (sx, sy), e in ((a, 1), (b, -1)):
            dx, dy = (b[0] - a[0]) / 2, (b[1] - a[1]) / 2
            rings.append([(sx * (W / 2 + 0.022 - p) + dx * gap * e, sy * (H / 2 + 0.022 - p) + dy * gap * e, h) for p, h in prof])
        c.loft(rings, "varnish")
    c.save(0.04)


ALL = {
    "chair_a": lambda: chair("chair_a", 11, 0.6),
    "chair_b": lambda: chair("chair_b", 12, -1.0, True, (2,)),
    "chair_c": lambda: chair("chair_c", 13, 1.6, False, (0, 3), 0.03),
    "lamp": lamp, "phone": phone, "ledger": ledger, "radiator": radiator, "railing": railing, "counter": counter, "cupboard": cupboard,
    "files_a": lambda: files("files_a", 21, 6, 0.16), "files_b": lambda: files("files_b", 25, 9, 0.05), "files_c": lambda: files("files_c", 29, 4, 0.34),
    "board": board,
}

if __name__ == "__main__":
    want = sys.argv[sys.argv.index("--") + 1].split(",") if "--" in sys.argv else list(ALL)
    for key in want:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        ALL[key]()
