"""Shared bits for what the family left behind (living_*.py): shape builders,
node maths, matter recipes, cloth that really falls, and baking a set of objects
onto one atlas. Grown from the kitchen team's kitchen_kit.py; everything here is
made from scratch, nothing is scanned.

Shapes are written in the game's axes (x right, y up, z towards the viewer) and
turned into Blender's by V(), so numbers can be copied to and from the GDScript.
"""
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Vector


ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


def V(x, y, z):
    return Vector((x, -z, y))


def reset(samples=24):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.world = bpy.data.worlds.new("w")
    sc.view_settings.view_transform = 'Standard'
    return sc


# ---------------------------------------------------------------- shapes

def turn_out(bm):
    """recalc_face_normals guesses, and guesses wrong for thin boxes: they came out inside out, with the
    dust on their undersides. The volume of a closed shell does not guess (found by the bedroom, bed_forms.py)."""
    seen = set()
    for first in bm.faces:
        if first in seen:
            continue
        seen.add(first)
        shell, todo, shut = [], [first], True
        while todo:
            f = todo.pop()
            shell.append(f)
            for e in f.edges:
                shut = shut and len(e.link_faces) == 2
                for q in e.link_faces:
                    if q not in seen:
                        seen.add(q)
                        todo.append(q)
        o = shell[0].verts[0].co.copy()
        vol = 0.0
        for f in shell:
            a = f.verts[0].co - o
            for k in range(1, len(f.verts) - 1):
                vol += a.dot((f.verts[k].co - o).cross(f.verts[k + 1].co - o))
        if shut and vol < 0:
            bmesh.ops.reverse_faces(bm, faces=shell)


class Shape:
    """A mesh under construction. `mat` is an index into the names in `mats`."""

    def __init__(self, name, mats):
        self.name = name
        self.mats = mats
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.own = self.bm.faces.layers.int.new("own")      # 1: laid out as it was made, leave its UVs alone
        self.at = 0.0

    def lay(self, f, uvs):
        """Give a face its place on the unrolled sheet, in metres."""
        if f is not None:
            f[self.own] = 1
            for loop, (a, b) in zip(f.loops, uvs):
                loop[self.uv].uv = (a + self.at, b)

    def m(self, mat):
        return self.mats.index(mat)

    def face(self, verts, mat):
        try:
            f = self.bm.faces.new(verts)
        except ValueError:
            return None
        f.material_index = self.m(mat)
        return f

    def loft(self, rings, mats, cap0=True, cap1=True, closed=True):
        """Skin a list of point rings. `mats`: one name, or one per gap."""
        vs = [[self.bm.verts.new(p) for p in ring] for ring in rings]
        n = len(rings[0])
        faces = []
        wide = max(rings, key=lambda r: sum((r[j] - r[j - 1]).length for j in range(n)))
        us = [0.0]
        for j in range(n):
            us.append(us[-1] + (wide[(j + 1) % n] - wide[j]).length)
        v0 = 0.0
        for i in range(len(vs) - 1):
            mat = mats if isinstance(mats, str) else mats[i]
            step = max(sum((rings[i + 1][j] - rings[i][j]).length for j in range(n)) / n, 1e-4)
            for j in range(n if closed else n - 1):
                k = (j + 1) % n
                f = self.face([vs[i][j], vs[i][k], vs[i + 1][k], vs[i + 1][j]], mat)
                self.lay(f, [(us[j], v0), (us[j + 1], v0), (us[j + 1], v0 + step), (us[j], v0 + step)])
                faces.append(f)
            v0 += step
        self.at += us[-1] + 0.05
        if cap0:
            faces.append(self.face(list(reversed(vs[0])), mats if isinstance(mats, str) else mats[0]))
        if cap1:
            faces.append(self.face(vs[-1], mats if isinstance(mats, str) else mats[-1]))
        return [f for f in faces if f is not None]

    def tube(self, pts, radii, mat, n=8, flat=1.0, up=(0, 1, 0), caps=True):
        """Sweep a circle (or an oval, `flat` < 1) along points given in game axes."""
        ps = [V(*p) for p in pts]
        ref = V(*up)
        rings = []
        for i, p in enumerate(ps):
            d = (ps[min(i + 1, len(ps) - 1)] - ps[max(i - 1, 0)]).normalized()
            side = d.cross(ref)
            if side.length < 0.05:
                side = d.cross(V(0.3, 0.1, 1))
            side.normalize()
            top = side.cross(d).normalized()
            r = radii if isinstance(radii, (int, float)) else radii[i]
            rings.append([p + side * math.cos(a) * r + top * math.sin(a) * r * flat
                          for a in (math.tau * k / n for k in range(n))])
        return self.loft(rings, mat, caps, caps)

    def lathe(self, profile, mat, n=16, at=(0, 0, 0), sweep=math.tau, mats=None):
        """Turn a profile of (radius, height) about the y axis at `at`."""
        full = abs(sweep - math.tau) < 1e-4
        count = n if full else n + 1
        rings = []
        for r, y in profile:
            r = max(r, 0.0004)
            rings.append([V(at[0] + math.cos(sweep * k / n) * r, at[1] + y, at[2] + math.sin(sweep * k / n) * r) for k in range(count)])
        return self.loft(rings, mats or mat, True, True, full)

    def box(self, lo, hi, mat, ch=0.0, spin=None):
        """A box with its edges broken by `ch`. `spin`: (axis point, axis, angle)."""
        from mathutils import Matrix
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        a, b = V(*lo), V(*hi)
        for v in tmp.verts:
            v.co = Vector((a[i] + (b[i] - a[i]) * (v.co[i] + 0.5) for i in range(3)))
        if ch > 0:
            bmesh.ops.bevel(tmp, geom=list(tmp.edges), offset=ch, segments=1, affect='EDGES')
        if spin:
            pivot = V(*spin[0])
            rot = Matrix.Rotation(spin[2], 4, V(*spin[1]))
            for v in tmp.verts:
                v.co = pivot + rot @ (v.co - pivot)
        tmp.normal_update()      # recalc trusts the stored normals, and moving corners leaves them stale
        bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
        table = {v: self.bm.verts.new(v.co) for v in tmp.verts}
        out = [self.face([table[v] for v in f.verts], mat) for f in tmp.faces]
        tmp.free()
        return out

    def sheet(self, fn, nu, nv, mat, thick=0.003, rim=None, back=None):
        """Card, cloth or paper: fn(u, v) gives points in game axes, the front on
        the side of (d/du x d/dv). The rim is a real edge you can see."""
        p = [[V(*fn(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
        n = [[None] * (nv + 1) for _ in range(nu + 1)]
        for i in range(nu + 1):
            for j in range(nv + 1):
                du = p[min(i + 1, nu)][j] - p[max(i - 1, 0)][j]
                dv = p[i][min(j + 1, nv)] - p[i][max(j - 1, 0)]
                n[i][j] = du.cross(dv).normalized()
        front = [[self.bm.verts.new(p[i][j]) for j in range(nv + 1)] for i in range(nu + 1)]
        lu = sum((p[i + 1][nv // 2] - p[i][nv // 2]).length for i in range(nu)) / nu
        lv = sum((p[nu // 2][j + 1] - p[nu // 2][j]).length for j in range(nv)) / nv
        q = lambda i, j: (i * lu, j * lv)
        for i in range(nu):
            for j in range(nv):
                self.lay(self.face([front[i][j], front[i + 1][j], front[i + 1][j + 1], front[i][j + 1]], mat), [q(i, j), q(i + 1, j), q(i + 1, j + 1), q(i, j + 1)])
        self.at += nu * lu + 0.05
        if thick <= 0:
            return
        behind = [[self.bm.verts.new(p[i][j] - n[i][j] * thick) for j in range(nv + 1)] for i in range(nu + 1)]
        for i in range(nu):
            for j in range(nv):
                self.lay(self.face([behind[i][j], behind[i][j + 1], behind[i + 1][j + 1], behind[i + 1][j]], back or mat), [q(i, j), q(i, j + 1), q(i + 1, j + 1), q(i + 1, j)])
        self.at += nu * lu + 0.05
        ring = [(i, 0) for i in range(nu + 1)] + [(nu, j) for j in range(1, nv + 1)] + [(i, nv) for i in range(nu - 1, -1, -1)] + [(0, j) for j in range(nv - 1, 0, -1)]
        run = 0.0
        for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1]):
            w = max((p[c][d] - p[a][b]).length, 1e-5)
            self.lay(self.face([front[a][b], behind[a][b], behind[c][d], front[c][d]], rim or mat), [(run, 0), (run, thick), (run + w, thick), (run + w, 0)])
            run += w
        self.at += run + 0.05

    def warp(self, fn):
        """Pull everything made so far about: fn(x, y, z) in game axes gives the new place."""
        for v in self.bm.verts:
            v.co = V(*fn(v.co.x, v.co.z, -v.co.y))

    def turned(self, pivot, axis, angle, since=0):
        """Turn what was added after the first `since` vertices."""
        from mathutils import Matrix
        self.bm.verts.ensure_lookup_table()
        rot, at = Matrix.Rotation(angle, 4, V(*axis)), V(*pivot)
        for v in list(self.bm.verts)[since:]:
            v.co = at + rot @ (v.co - at)

    def text(self, body, size, at, mat, depth=0.002, font_shear=0.25, width=0.0):
        """Raised lettering facing +z, its left foot at `at`."""
        cu = bpy.data.curves.new("t", 'FONT')
        cu.body = body
        cu.size = size
        cu.shear = font_shear
        cu.resolution_u = 1
        cu.extrude = depth
        cu.offset = width
        ob = bpy.data.objects.new("t", cu)
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.update()
        me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        table = [self.bm.verts.new(V(at[0] + v.co.x, at[1] + v.co.y, at[2] + v.co.z)) for v in me.vertices]
        for p in me.polygons:
            if p.normal.z > -0.9:      # nobody sees the back of a letter
                self.face([table[i] for i in p.vertices], mat)
        bpy.data.objects.remove(ob)

    def finish(self, materials, smooth_angle=40, fix=True, weld=False):
        bmesh.ops.delete(self.bm, geom=[v for v in self.bm.verts if not v.link_faces], context='VERTS')
        if weld:
            bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-5)
        self.bm.normal_update()
        if fix:
            bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
            turn_out(self.bm)
        bmesh.ops.triangulate(self.bm, faces=self.bm.faces)
        assert all(math.isfinite(c) for v in self.bm.verts for c in v.co), self.name + " has a point nowhere"
        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me)
        self.bm.free()
        for name in self.mats:
            me.materials.append(materials[name])
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(smooth_angle))
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def eased(pts, radii, n=4):
    """The same path with `n` steps for every one, bent like a handle and not like a paper clip."""
    P, r = np.array(pts, float), np.array(radii, float)
    E = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out, rr = [], []
    for i in range(len(P) - 1):
        a, b, c, d = E[i:i + 4]
        for k in range(n):
            t = k / n
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
            rr.append(r[i] + (r[i + 1] - r[i]) * t)
    return [tuple(q) for q in out] + [tuple(P[-1])], rr + [r[-1]]


def rounded(x0, y0, x1, y1, radii, z, seg=6):
    """A ring round a rectangle with its own radius at each corner
    (bottom left, bottom right, top right, top left)."""
    if isinstance(radii, (int, float)):
        radii = [radii] * 4
    out = []
    for (cx, cy, a0), r in zip([(x0, y0, math.pi), (x1, y0, 1.5 * math.pi), (x1, y1, 0), (x0, y1, 0.5 * math.pi)], radii):
        ox = cx + (r if cx == x0 else -r)
        oy = cy + (r if cy == y0 else -r)
        for k in range(seg + 1):
            a = a0 + 0.5 * math.pi * k / seg
            out.append(V(ox + math.cos(a) * r, oy + math.sin(a) * r, z))
    return out


# ---------------------------------------------------------------- node maths

class Val:
    """A node socket you can do arithmetic with."""

    def __init__(self, g, sock):
        self.g, self.sock = g, sock

    def __add__(self, o): return self.g.math('ADD', self, o)
    def __radd__(self, o): return self.g.math('ADD', o, self)
    def __sub__(self, o): return self.g.math('SUBTRACT', self, o)
    def __rsub__(self, o): return self.g.math('SUBTRACT', o, self)
    def __mul__(self, o): return self.g.math('MULTIPLY', self, o)
    def __rmul__(self, o): return self.g.math('MULTIPLY', o, self)
    def __truediv__(self, o): return self.g.math('DIVIDE', self, o)


class Graph:
    def __init__(self, mat):
        self.mat = mat
        self.t = mat.node_tree
        self.t.nodes.clear()
        self.coord = self.node('ShaderNodeTexCoord').outputs['Object']
        sep = self.node('ShaderNodeSeparateXYZ')
        self.t.links.new(self.coord, sep.inputs[0])
        self.x = Val(self, sep.outputs[0])
        self.y = Val(self, sep.outputs[2])
        self.z = Val(self, sep.outputs[1]) * -1.0
        sepn = self.node('ShaderNodeSeparateXYZ')
        self.t.links.new(self.node('ShaderNodeTexCoord').outputs['Normal'], sepn.inputs[0])
        self.up = Val(self, sepn.outputs[2])      # 1 on whatever faces the sky

    def flow(self):
        """Metres along (u) and down (v) the surface, from kitchen_form.Body."""
        if not hasattr(self, "u"):
            n = self.node('ShaderNodeUVMap', uv_map="flow")
            s = self.node('ShaderNodeSeparateXYZ')
            self.t.links.new(n.outputs[0], s.inputs[0])
            self._flow = n.outputs[0]
            self.u, self.v = Val(self, s.outputs[0]), Val(self, s.outputs[1])
        return self.u, self.v

    def mask(self):
        """What the shape knows: near a torn edge, how far lifted, a number of its own, on the broken side."""
        if not hasattr(self, "_mask"):
            n = self.node('ShaderNodeAttribute', attribute_name="mask")
            s = self.node('ShaderNodeSeparateColor')
            self.t.links.new(n.outputs['Color'], s.inputs[0])
            self._mask = [Val(self, s.outputs[i]) for i in range(3)] + [Val(self, n.outputs['Alpha'])]
        return self._mask

    def fnoise(self, su, sv, detail=5, rough=0.55, offset=0.0, distort=0.0):
        """Noise in the flow's own metres: `su`, `sv` blotches to the metre along and down."""
        self.flow()
        n = self.node('ShaderNodeVectorMath', operation='MULTIPLY_ADD')
        self.t.links.new(self._flow, n.inputs[0])
        n.inputs[1].default_value = (su, sv, 0)
        n.inputs[2].default_value = (offset, offset * 1.7, offset * 0.6)
        t = self.node('ShaderNodeTexNoise')
        self.t.links.new(n.outputs[0], t.inputs['Vector'])
        t.inputs['Scale'].default_value = 1.0
        t.inputs['Detail'].default_value = detail
        t.inputs['Roughness'].default_value = rough
        t.inputs['Distortion'].default_value = distort
        return Val(self, t.outputs[0])

    def scan(self, name, kind, size, offset=0.0, turn=False, path=None):
        """One of the Poly Haven scans already in the game, `size` metres to the repeat."""
        self.flow()
        img = bpy.data.images.load(path or os.path.join(ROOT, "assets", "textures", name, "%s_%s.jpg" % (name, kind)), check_existing=True)
        if kind != "diff":
            img.colorspace_settings.name = 'Non-Color'
        n = self.node('ShaderNodeMapping')
        self.t.links.new(self._flow, n.inputs[0])
        n.inputs['Scale'].default_value = (1.0 / size, 1.0 / size, 1.0)
        n.inputs['Location'].default_value = (offset, offset * 1.37, 0.0)
        n.inputs['Rotation'].default_value = (0, 0, math.pi / 2 if turn else 0.0)
        t = self.node('ShaderNodeTexImage', image=img, extension='REPEAT', interpolation='Cubic')
        self.t.links.new(n.outputs[0], t.inputs[0])
        return Val(self, t.outputs[0])

    def grey(self, color):
        n = self.node('ShaderNodeRGBToBW')
        self.t.links.new(color.sock, n.inputs[0])
        return Val(self, n.outputs[0])

    def times(self, a, b):
        n = self.node('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY', clamp_result=False)
        n.inputs[0].default_value = 1.0
        self.put(n.inputs[6], a)
        self.put(n.inputs[7], b)
        return Val(self, n.outputs[2])

    def sat(self, v):
        n = self.node('ShaderNodeClamp')
        self.put(n.inputs[0], v)
        return Val(self, n.outputs[0])

    def node(self, kind, **props):
        n = self.t.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def put(self, sock, v):
        if isinstance(v, Val):
            self.t.links.new(v.sock, sock)
        elif isinstance(v, (tuple, list)):
            sock.default_value = tuple(v) + ((1.0,) if len(v) == 3 and len(sock.default_value) == 4 else ())
        else:
            sock.default_value = v

    def math(self, op, *args):
        n = self.node('ShaderNodeMath', operation=op)
        for i, a in enumerate(args):
            self.put(n.inputs[i], a)
        return Val(self, n.outputs[0])

    def min(self, a, *rest):
        for b in rest:
            a = self.math('MINIMUM', a, b)
        return a

    def max(self, a, *rest):
        for b in rest:
            a = self.math('MAXIMUM', a, b)
        return a

    def abs(self, a): return self.math('ABSOLUTE', a)
    def sin(self, a): return self.math('SINE', a)

    def step(self, v, lo, hi):
        n = self.node('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP')
        for i, a in enumerate([v, lo, hi, 0.0, 1.0]):
            self.put(n.inputs[i], a)
        return Val(self, n.outputs[0])

    def vec(self, stretch=(1, 1, 1), offset=0.0):
        """Object coordinates, `stretch`ed in game axes."""
        n = self.node('ShaderNodeVectorMath', operation='MULTIPLY_ADD')
        self.t.links.new(self.coord, n.inputs[0])
        n.inputs[1].default_value = (stretch[0], stretch[2], stretch[1])
        n.inputs[2].default_value = (offset, offset * 1.7, offset * 0.6)
        return n.outputs[0]

    def noise(self, scale, detail=5, rough=0.55, stretch=(1, 1, 1), offset=0.0, distort=0.0):
        n = self.node('ShaderNodeTexNoise')
        self.t.links.new(self.vec(stretch, offset), n.inputs['Vector'])
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = rough
        n.inputs['Distortion'].default_value = distort
        return Val(self, n.outputs[0])

    def cells(self, scale, feature='F1', offset=0.0, warp=0.0):
        """`warp`: metres the pattern is pulled about, so that cracks wander as cracks do."""
        n = self.node('ShaderNodeTexVoronoi', feature=feature)
        at = self.vec((1, 1, 1), offset)
        if warp:
            for k, share in ((0.55, 1.0), (2.6, 0.32)):
                w = self.node('ShaderNodeTexNoise')
                self.t.links.new(self.vec((1, 1, 1), offset + 7), w.inputs['Vector'])
                w.inputs['Scale'].default_value = scale * k
                w.inputs['Detail'].default_value = 4
                m = self.node('ShaderNodeVectorMath', operation='MULTIPLY_ADD')
                self.t.links.new(w.outputs[1], m.inputs[0])
                m.inputs[1].default_value = (warp * 2 * share,) * 3
                self.t.links.new(at, m.inputs[2])
                at = m.outputs[0]
        self.t.links.new(at, n.inputs['Vector'])
        n.inputs['Scale'].default_value = scale
        return Val(self, n.outputs[0])

    def wide(self, v):
        """Noise huddles round a half; spread it over the whole 0..1."""
        return self.step(v, 0.27, 0.73)

    def crease(self, distance):
        """1 in corners and under edges."""
        n = self.node('ShaderNodeAmbientOcclusion', only_local=True, samples=8)
        n.inputs['Distance'].default_value = distance
        return 1.0 - Val(self, n.outputs['AO'])

    def edge(self, distance):
        """1 along edges that stick out: where paint goes first."""
        n = self.node('ShaderNodeAmbientOcclusion', only_local=True, inside=True, samples=8)
        n.inputs['Distance'].default_value = distance
        return 1.0 - Val(self, n.outputs['AO'])

    def mix(self, f, a, b):
        n = self.node('ShaderNodeMix', data_type='RGBA')
        self.put(n.inputs[0], f)
        self.put(n.inputs[6], a)
        self.put(n.inputs[7], b)
        return Val(self, n.outputs[2])

    def lerp(self, f, a, b):
        return self.math('ADD', self.math('MULTIPLY', a, 1.0 - f), self.math('MULTIPLY', b, f))

    def shade(self, color, k):
        """Colour times a number."""
        n = self.node('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY')
        n.inputs[0].default_value = 1.0
        self.put(n.inputs[6], color)
        c = self.node('ShaderNodeCombineColor')
        for i in range(3):
            self.put(c.inputs[i], k)
        self.t.links.new(c.outputs[0], n.inputs[7])
        return Val(self, n.outputs[2])

    def image(self, img, u, v):
        n = self.node('ShaderNodeTexImage', image=img, extension='CLIP')
        c = self.node('ShaderNodeCombineXYZ')
        self.put(c.inputs[0], u)
        self.put(c.inputs[1], v)
        self.t.links.new(c.outputs[0], n.inputs[0])
        v = Val(self, n.outputs[0])
        v.alpha = Val(self, n.outputs[1])      # 0 off the edge of the picture
        return v


def material(name, recipe, ao=0.18):
    """`recipe(g)` returns dict(color, rough, metal, height in metres)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    g = Graph(mat)
    r = recipe(g)
    out = g.node('ShaderNodeOutputMaterial')
    diff = g.node('ShaderNodeEmission')
    g.put(diff.inputs[0], r['color'])
    arm = g.node('ShaderNodeEmission')
    pack = g.node('ShaderNodeCombineColor')
    g.put(pack.inputs[0], 1.0 - g.crease(ao))
    g.put(pack.inputs[1], r.get('rough', 0.8))
    g.put(pack.inputs[2], r.get('metal', 0.0))
    g.t.links.new(pack.outputs[0], arm.inputs[0])
    nor = g.node('ShaderNodeBsdfDiffuse')
    bump = g.node('ShaderNodeBump')
    bump.inputs['Distance'].default_value = 1.0
    g.put(bump.inputs['Height'], r.get('height', 0.0))
    g.t.links.new(bump.outputs[0], nor.inputs['Normal'])
    target = g.node('ShaderNodeTexImage')
    mat['passes'] = [n.name for n in (diff, arm, nor, target, out)]
    return mat


# ---------------------------------------------------------------- atlas

def pick(obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]


def unwrap(obs, weight=None, margin=0.004, angle=55):
    """One atlas for all of them. `weight` {object name: density} favours what
    is looked at closely."""
    pick(obs)
    for o in obs:
        own = o.data.attributes.get("own")
        flags = [d.value for d in own.data] if own else [0] * len(o.data.polygons)
        for p, k in zip(o.data.polygons, flags):
            p.select = k == 0
        if own:
            o.data.attributes.remove(own)
    bpy.context.tool_settings.mesh_select_mode = (False, False, True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=0.0, scale_to_bounds=False)
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in obs:
        k = (weight or {}).get(o.name, 1.0)
        for d in o.data.uv_layers.active.data:
            d.uv = d.uv * k
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=margin, shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')


def bake(obs, prefix, size=1024, samples=24, arm=None, tag="_1k"):
    """Bakes colour, normal and AO/roughness/metal maps, jpgs named like the scans.
    `arm`: a smaller size for the last one, which nobody looks at."""
    sc = bpy.context.scene
    mats = {m for o in obs for m in o.data.materials}
    hidden = [o for o in sc.objects if o.type == 'MESH' and o not in obs]
    for o in hidden:
        o.hide_render = True
    for index, (kind, space, spp) in enumerate([('diff', 'sRGB', samples), ('arm', 'Non-Color', samples * 2), ('nor_gl', 'Non-Color', 8)]):
        side = arm if arm and kind == 'arm' else size
        img = bpy.data.images.new(os.path.basename(prefix) + kind, side, side, float_buffer=False)
        img.colorspace_settings.name = space
        for m in mats:
            t = m.node_tree
            names = list(m['passes'])
            t.links.new(t.nodes[names[index]].outputs[0], t.nodes[names[4]].inputs[0])
            t.nodes[names[3]].image = img
            t.nodes.active = t.nodes[names[3]]
        sc.cycles.samples = spp
        pick(obs)
        bpy.ops.object.bake(type='NORMAL' if kind == 'nor_gl' else 'EMIT', margin=max(4, side // 170), margin_type='EXTEND', use_clear=True)
        img.filepath_raw = os.path.abspath("%s_%s%s.jpg" % (prefix, kind, tag))
        img.file_format = 'JPEG'
        img.save(quality=92)
        print("baked", img.filepath_raw)
    for o in hidden:
        o.hide_render = False


def export(obs, path):
    pick(obs)
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(path), export_format='GLB', use_selection=True,
                              export_materials='NONE', export_vertex_color='NONE', export_yup=True, export_apply=True)
    for o in obs:
        print("%-16s %5d tris" % (o.name, len(o.data.polygons)))
    print("total", sum(len(o.data.polygons) for o in obs), "tris ->", path)


def baked_look(obs, prefix, tag="_1k"):
    """Swap the recipes for the baked maps, to see what the game will see."""
    m = bpy.data.materials.new("baked")
    m.use_nodes = True
    t = m.node_tree
    b = t.nodes['Principled BSDF']

    def tex(kind, space):
        n = t.nodes.new('ShaderNodeTexImage')
        n.image = bpy.data.images.load(os.path.abspath("%s_%s%s.jpg" % (prefix, kind, tag)))
        n.image.colorspace_settings.name = space
        return n
    t.links.new(tex('diff', 'sRGB').outputs[0], b.inputs['Base Color'])
    s = t.nodes.new('ShaderNodeSeparateColor')
    t.links.new(tex('arm', 'Non-Color').outputs[0], s.inputs[0])
    t.links.new(s.outputs[1], b.inputs['Roughness'])
    t.links.new(s.outputs[2], b.inputs['Metallic'])
    n = t.nodes.new('ShaderNodeNormalMap')
    t.links.new(tex('nor_gl', 'Non-Color').outputs[0], n.inputs['Color'])
    t.links.new(n.outputs[0], b.inputs['Normal'])
    for o in obs:
        for i in range(len(o.data.materials)):
            o.data.materials[i] = m


def floor(y=0.0):
    """Something to stand on in a preview."""
    m = bpy.data.materials.new("floor")
    m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.11, 0.09, 0.07, 1)
    m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.8
    s = Shape("floor", ['f'])
    s.box((-3, y - 0.02, -3), (4, y, 3), 'f')
    return s.finish({'f': m})


def look(path, eye, at, lens=35, res=(800, 600), samples=24, torch=1.0, day=1.0):
    """What the game will be like: a torch from the side and grey light from a window."""
    sc = bpy.context.scene
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens, cam.data.clip_start = lens, 0.02
    cam.location = V(*eye)
    cam.rotation_euler = (V(*at) - V(*eye)).to_track_quat('-Z', 'Y').to_euler()
    far = (V(*at) - V(*eye)).length
    lamp = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", 'SPOT'))
    lamp.data.energy = 55 * far * far * torch
    lamp.data.spot_size, lamp.data.spot_blend, lamp.data.shadow_soft_size = 1.1, 0.9, 0.015
    side = (V(*at) - V(*eye)).cross(Vector((0, 0, 1))).normalized()
    lamp.location = cam.location + side * far * 0.55 + Vector((0, 0, far * 0.12))
    lamp.rotation_euler = (V(*at) - lamp.location).to_track_quat('-Z', 'Y').to_euler()
    win = bpy.data.objects.new("win", bpy.data.lights.new("win", 'AREA'))
    win.data.energy, win.data.size, win.data.color = 45 * day, 1.4, (0.85, 0.95, 1.0)
    win.location = V(at[0] - 1.4, at[1] + 1.7, at[2] - 1.0)
    win.rotation_euler = (V(*at) - win.location).to_track_quat('-Z', 'Y').to_euler()
    for o in (cam, lamp, win):
        sc.collection.objects.link(o)
    sc.camera = cam
    sc.world.use_nodes = True
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.022, 0.024, 0.023, 1)
    sc.view_settings.view_transform = 'AgX'
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.filepath = os.path.abspath(path)
    bpy.ops.render.render(write_still=True)
    for o in (cam, lamp, win):
        bpy.data.objects.remove(o)


def picture(strokes, paper, path, size=(384, 512)):
    """Draw on paper: strokes are (points in 0..1, width, colour) or (text, x, y, size, colour)."""
    main = bpy.context.window.scene if bpy.context.window else bpy.context.scene
    sc = bpy.data.scenes.new("draw")
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 8
    sc.cycles.device = 'CPU'
    sc.view_settings.view_transform = 'Standard'
    aspect = size[1] / size[0]

    def ink(c):
        m = bpy.data.materials.new("ink")
        m.use_nodes = True
        m.node_tree.nodes.clear()
        e = m.node_tree.nodes.new('ShaderNodeEmission')
        o = m.node_tree.nodes.new('ShaderNodeOutputMaterial')
        e.inputs[0].default_value = (*c, 1)
        m.node_tree.links.new(e.outputs[0], o.inputs[0])
        return m
    made = []
    for i, s in enumerate([([(-1, 0.5), (2, 0.5)], 6.0, paper)] + strokes):
        if isinstance(s[0], str):
            cu = bpy.data.curves.new("s", 'FONT')
            cu.body, cu.size, cu.align_x = s[0], s[3], 'CENTER'
            ob = bpy.data.objects.new("s", cu)
            ob.location = (s[1], s[2] * aspect, 0.01 * i)
            colour = s[4]
        else:
            cu = bpy.data.curves.new("s", 'CURVE')
            cu.dimensions = '2D'
            cu.fill_mode = 'NONE'
            me = bpy.data.meshes.new("s")
            vs, fs = [], []
            for a, b in zip(s[0], s[0][1:]):
                p, q = Vector((a[0], a[1] * aspect)), Vector((b[0], b[1] * aspect))
                d = (q - p).normalized() * s[1] * 0.5
                n = Vector((-d.y, d.x))
                k = len(vs)
                vs += [(*(p - d * 0.6 + n), 0), (*(p - d * 0.6 - n), 0), (*(q + d * 0.6 - n), 0), (*(q + d * 0.6 + n), 0)]
                fs.append((k, k + 1, k + 2, k + 3))
            me.from_pydata(vs, [], fs)
            ob = bpy.data.objects.new("s", me)
            ob.location.z = 0.01 * i
            colour = s[2]
        ob.data.materials.append(ink(colour))
        sc.collection.objects.link(ob)
        made.append(ob)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = max(1.0, aspect)
    cam.location = (0.5, 0.5 * aspect, 5)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = os.path.abspath(path)
    bpy.ops.render.render(write_still=True, scene=sc.name)
    for o in made + [cam]:
        bpy.data.objects.remove(o)
    bpy.data.scenes.remove(sc)
    return bpy.data.images.load(os.path.abspath(path))


# ---------------------------------------------------------------- a wobble for hand-made things

_G = np.random.default_rng(5).random((64, 64, 64)).astype(np.float32)


def wob(x, y, z, scale=6.0, seed=0.0):
    """Smooth noise in -1..1 at a point, for shapes (the nodes have their own)."""
    out, amp = 0.0, 1.0
    for _ in range(3):
        p = np.array([x, y, z], np.float64) * scale + seed * 7.31 + 11.0
        i = np.floor(p).astype(int)
        f = p - i
        f = f * f * (3 - 2 * f)
        c = _G[np.ix_([i[0] % 64, (i[0] + 1) % 64], [i[1] % 64, (i[1] + 1) % 64], [i[2] % 64, (i[2] + 1) % 64])]
        c = c[0] * (1 - f[0]) + c[1] * f[0]
        c = c[0] * (1 - f[1]) + c[1] * f[1]
        out += (c[0] * (1 - f[2]) + c[1] * f[2] - 0.5) * 2 * amp
        amp *= 0.5
        scale *= 2.03
    return out / 1.3


# ---------------------------------------------------------------- matter

DUST = (0.215, 0.188, 0.148)


def settle(g, color, rough, amount=0.75, height=0.0, seed=0.0):
    """Fifty years of dust on whatever faces up, thicker in the folds, rubbed thin by nothing."""
    n = g.wide(g.noise(9, 5, 0.6, offset=seed + 3))
    lie = g.step(g.up, 0.25, 0.95) * (0.42 + n * 0.75) + g.crease(0.02) * 0.4
    k = g.math('MINIMUM', lie * amount, 0.93)
    fluff = g.noise(420, 3, 0.7, offset=seed)
    return {'color': g.mix(k, color, g.shade(DUST, 0.8 + fluff * 0.4)), 'rough': g.lerp(k, rough, 0.97), 'height': height * (1.0 - k * 0.5) + k * fluff * 0.0005}


def stained(g, color, amount=0.6, scale=5.0, seed=0.0, tint=(0.24, 0.155, 0.09)):
    """Where water stood and dried: a darker field with a brown tide line round it."""
    for k, (sc, at) in enumerate(((scale, 0.55), (scale * 2.3, 0.60))):
        n = g.noise(sc, 6, 0.55, offset=seed + 21 + k * 9, distort=0.7)
        wet = g.step(n, at, at + 0.05)
        line = g.step(n, at - 0.014, at + 0.004) * g.step(n, at + 0.045, at + 0.012)
        color = g.mix(wet * amount * (0.75 - k * 0.2), color, g.times(color, (0.55, 0.45, 0.35)))
        color = g.mix(line * amount * 0.85, color, g.times(color, tint))
    return color


def varnished(tone=(0.115, 0.052, 0.022), along='x', seed=0.0, dust=0.75, worn=1.0, tide=None):
    """Old furniture: figured veneer, dark varnish gone cloudy and crazed, worn to
    bare wood on its edges, lifting where the damp got at it (below `tide` metres)."""
    def recipe(g):
        long_ = {'x': (0.045, 1, 1), 'y': (1, 0.045, 1), 'z': (1, 1, 0.045)}[along]
        fig = g.noise(26, 6, 0.6, long_, seed, 0.6)
        pore = g.noise(230, 3, 0.6, tuple(q if q == 1 else 0.03 for q in long_), seed + 5)
        ring = g.math('PINGPONG', g.noise(7, 2, 0.4, long_, seed + 9, 0.3) * 13.0, 1.0)
        veneer = g.shade(g.mix(g.wide(fig) * 0.75 + ring * 0.25, tone, tuple(t * 2.6 for t in tone)), 0.62 + g.step(pore, 0.34, 0.5) * 0.5)
        craze = g.step(g.cells(75, 'DISTANCE_TO_EDGE', seed, 0.006), 0.05, 0.0) * g.step(g.noise(5, 4, offset=seed + 2), 0.42, 0.62)
        cloud = g.step(g.noise(4.5, 6, 0.62, offset=seed + 4, distort=0.8), 0.53, 0.68)
        col = g.mix(cloud * 0.6, veneer, g.mix(0.5, veneer, (0.23, 0.2, 0.16)))
        scratch = g.step(g.noise(34, 4, 0.6, tuple(q if q == 1 else 0.02 for q in long_), seed + 40, 0.25), 0.69, 0.71)
        ring_ = g.noise(5.5, 2, 0.4, offset=seed + 33)
        col = g.shade(stained(g, col, 0.55, 3.5, seed), 1.0 - g.step(ring_, 0.62, 0.7) * 0.25)
        col = g.shade(col, 1.0 - craze * 0.55)
        raw = g.shade(g.mix(g.wide(fig), (0.17, 0.115, 0.068), (0.3, 0.22, 0.14)), 0.7 + g.step(pore, 0.3, 0.5) * 0.4)
        rub = g.edge(0.0055) * 1.5 + g.wide(g.noise(30, 5, 0.65, offset=seed + 6)) * 0.75 - 0.6
        bare = g.max(g.step(rub, 0.40, 0.54), scratch * 0.7) * worn
        if tide:
            n = g.noise(14, 5, 0.6, (1, 0.35, 1), seed + 12)
            bare = g.max(bare, g.step(g.y * -1.0 + tide * (0.35 + n * 1.3), 0.0, 0.006))
        col = g.mix(bare, col, raw)
        lip = g.step(bare, 0.05, 0.5) * g.step(bare, 0.95, 0.5)
        col = g.shade(col, 1.0 - lip * 0.5)
        r = settle(g, col, g.lerp(bare, 0.42 + cloud * 0.35 + craze * 0.2, 0.9), dust, 0.0, seed)
        r['height'] = r['height'] + (1.0 - bare) * 0.0007 - craze * 0.0003 + g.step(pore, 0.3, 0.55) * 0.00025
        return r
    return recipe


def tin(base=(0.33, 0.27, 0.14), eaten=0.5, dust=0.6, seed=0.0, shine=0.42):
    """Brass or nickel gone brown, bright where thumbs went, rust or verdigris eating in."""
    def recipe(g):
        n = g.wide(g.noise(24, 6, 0.65, offset=seed))
        fine = g.noise(300, 4, 0.7, offset=seed + 3)
        dull = g.mix(n, tuple(b * 0.42 for b in base), tuple(b * 0.8 for b in base))
        col = g.mix(g.step(g.edge(0.004), 0.35, 0.7) * 0.8, dull, base)
        gone = g.step(g.noise(46, 6, 0.7, offset=seed + 8) + g.crease(0.006) * 0.25, 0.72 - eaten * 0.3, 0.8 - eaten * 0.3)
        scab = g.mix(fine, (0.05, 0.022, 0.011), (0.15, 0.062, 0.025))
        r = settle(g, g.mix(gone, col, scab), g.lerp(gone, shine + n * 0.2, 0.95), dust, gone * fine * 0.0008, seed)
        r['metal'] = (1.0 - gone) * 0.85 * (1.0 - g.step(g.up, 0.3, 0.9) * dust * 0.8)
        return r
    return recipe


def cloth(color, second=None, seed=0.0, dust=0.55, fade=0.35, thread=900.0, check=0.0):
    """Woven stuff: faded on what faces the light, darker in the folds, moth and damp."""
    def recipe(g):
        n = g.wide(g.noise(7, 5, 0.6, offset=seed))
        body = g.mix(n * 0.5, color, tuple(c * 0.62 for c in color))
        if second:
            if check:
                a = g.step(g.abs(g.math('SINE', g.x * check)), 0.72, 0.8)
                b = g.step(g.abs(g.math('SINE', (g.z + g.y * 0.3) * check)), 0.72, 0.8)
                body = g.mix((a + b) * 0.45, body, second)
            else:
                body = g.mix(g.step(g.noise(60, 4, offset=seed + 4), 0.46, 0.6) * 0.6, body, second)
        grey = tuple(0.5 * c + 0.5 * (0.3 * color[0] + 0.59 * color[1] + 0.11 * color[2]) * 1.4 for c in color)
        body = g.mix(g.step(g.up, -0.2, 0.9) * fade, body, grey)
        body = g.shade(body, 1.0 - g.crease(0.035) * 0.55)
        weave = g.noise(thread, 2, 0.5, offset=seed + 1)
        body = stained(g, g.shade(body, 0.82 + weave * 0.36), 0.5, 6.0, seed)
        r = settle(g, body, 0.96, dust, weave * 0.0004, seed)
        return r
    return recipe


# ---------------------------------------------------------------- cloth that falls

def drape(name, mat, w, d, at, solids, frames=60, faces=3000, turn=0.0, res=46, grow=0.0, start=None, stiff=0.12, pin=None, squeeze=1.0, seed=1, soft=2):
    """Let a real sheet fall over some boxes and keep where it comes to rest.
    `grow`: it starts gathered and wants to be that much bigger, so it lands in folds."""
    rng = np.random.default_rng(seed)
    sc = bpy.context.scene
    made = []
    for lo, hi in solids:
        bpy.ops.mesh.primitive_cube_add(size=1)
        c = bpy.context.object
        a, b = V(*lo), V(*hi)
        c.location = (a + b) * 0.5
        c.scale = [max(abs(b[i] - a[i]), 0.001) for i in range(3)]
        bpy.ops.object.transform_apply(location=True, scale=True)
        bpy.ops.object.modifier_add(type='COLLISION')
        c.collision.thickness_outer = 0.006
        c.collision.cloth_friction = 60
        made.append(c)
    nx, ny = res, max(8, int(res * d / w))
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=nx, y_subdivisions=ny, size=1)
    ob = bpy.context.object
    for v in ob.data.vertices:
        x, y = v.co.x * w * squeeze, v.co.y * d * squeeze
        lift = start(v.co.x, v.co.y) if start else 0.0
        c, s = math.cos(turn), math.sin(turn)
        v.co = V(at[0] + x * c - y * s, at[1] + lift + rng.uniform(0, 0.012), at[2] - (x * s + y * c))
    mod = ob.modifiers.new("cloth", 'CLOTH')
    st = mod.settings
    st.quality, st.mass, st.air_damping = 7, 0.25, 2.0
    st.tension_stiffness = st.compression_stiffness = 12
    st.shear_stiffness, st.bending_stiffness = 6, stiff
    st.shrink_min = -grow
    mod.collision_settings.distance_min = 0.005
    mod.collision_settings.collision_quality = 4
    mod.collision_settings.use_self_collision = True
    mod.collision_settings.self_distance_min = 0.005
    if pin:
        group = ob.vertex_groups.new(name="pin")
        group.add([v.index for v in ob.data.vertices if pin(v.co.x, v.co.z, -v.co.y)], 1.0, 'REPLACE')
        st.vertex_group_mass = "pin"
    sc.frame_start, sc.frame_end = 1, frames
    mod.point_cache.frame_end = frames
    for f in range(1, frames + 1):
        sc.frame_set(f)
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    for c in made:
        bpy.data.objects.remove(c)
    sc.frame_set(1)
    out = bpy.data.objects.new(name, me)
    sc.collection.objects.link(out)
    pick([out])
    sm = out.modifiers.new("s", 'SMOOTH')        # a hanky's creases, not foil's
    sm.factor, sm.iterations = 0.5, soft
    bpy.ops.object.modifier_apply(modifier="s")
    if faces:
        dec = out.modifiers.new("d", 'DECIMATE')
        dec.ratio = min(1.0, faces / (len(me.polygons) * 2))
        bpy.ops.object.modifier_apply(modifier="d")
    tri = out.modifiers.new("t", 'TRIANGULATE')
    bpy.ops.object.modifier_apply(modifier=tri.name)
    me = out.data
    me.attributes.new("own", 'INT', 'FACE').data.foreach_set("value", [1] * len(me.polygons))
    me.materials.clear()
    me.materials.append(mat)
    me.shade_smooth()
    if sum(p.normal.z * p.area for p in me.polygons) < 0:
        me.flip_normals()
    return out


def thicken(ob, by):
    pick([ob])
    n = len(ob.data.polygons)
    m = ob.modifiers.new("s", 'SOLIDIFY')
    m.thickness, m.offset = by, -1
    bpy.ops.object.modifier_apply(modifier="s")
    # The other side is a copy with the same UVs: its own place on the sheet, please.
    uv = ob.data.uv_layers.active.data
    for p in list(ob.data.polygons)[n:]:
        for li in p.loop_indices:
            uv[li].uv.x += 1.2
    t = ob.modifiers.new("t", 'TRIANGULATE')
    bpy.ops.object.modifier_apply(modifier=t.name)


def merge(name, obs):
    pick(obs)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = name
    return ob
