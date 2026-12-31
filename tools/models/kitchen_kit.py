"""Shared bits for the kitchen models: shape builders, node maths, and baking a
set of objects onto one texture atlas. Used by build_fridge.py and
build_kitchenware.py; everything here is made from scratch, nothing is scanned.

Shapes are written in the game's axes (x right, y up, z towards the viewer) and
turned into Blender's by V(), so numbers can be copied to and from the GDScript.
"""
import math
import os

import bmesh
import bpy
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

class Shape:
    """A mesh under construction. `mat` is an index into the names in `mats`."""

    def __init__(self, name, mats):
        self.name = name
        self.mats = mats
        self.bm = bmesh.new()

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
        for i in range(len(vs) - 1):
            mat = mats if isinstance(mats, str) else mats[i]
            for j in range(n if closed else n - 1):
                k = (j + 1) % n
                faces.append(self.face([vs[i][j], vs[i][k], vs[i + 1][k], vs[i + 1][j]], mat))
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
        bmesh.ops.triangulate(self.bm, faces=self.bm.faces)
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
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=0.0, scale_to_bounds=False)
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


def look(path, eye, at, lens=35, res=(900, 900), samples=24):
    """A torch-lit preview, so bad ideas die here and not in the game."""
    sc = bpy.context.scene
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = lens
    cam.location = V(*eye)
    cam.rotation_euler = (V(*at) - V(*eye)).to_track_quat('-Z', 'Y').to_euler()
    lamp = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", 'SPOT'))
    lamp.data.energy = 60 * (V(*at) - V(*eye)).length
    lamp.data.spot_size = 1.2
    lamp.data.spot_blend = 0.8
    lamp.location = V(eye[0] + 0.25, eye[1] - 0.2, eye[2])
    lamp.rotation_euler = (V(*at) - lamp.location).to_track_quat('-Z', 'Y').to_euler()
    for o in (cam, lamp):
        sc.collection.objects.link(o)
    sc.camera = cam
    sc.world.use_nodes = True
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.05, 0.055, 0.05, 1)
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.filepath = os.path.abspath(path)
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    bpy.data.objects.remove(lamp)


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
