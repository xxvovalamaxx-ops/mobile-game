"""Everything in the bedroom that never moves, as three meshes, and the shade it throws (assets/models/own/bedroom/still.glb, shade.png).

  blender -b --factory-startup -P tools/models/bed_still.py      (after bed_furniture.py, bed_cloth.py and bed_keepsakes.py)

A surface for each material: a roomful of furniture in as many draws as it has matter.
The phone's renderer has no ambient occlusion, and without it furniture floats. This looks
at all of it and paints how little sky reaches
the boards, the west wall and the east wall round it: three sheets, one small picture, one draw.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bed_furniture as F      # noqa: E402
from bed_kit import OUT      # noqa: E402
from bed_forms import V, pick, reset      # noqa: E402

LIFTED = {"laundry", "folded_in"}      # a hand can take these: they stay pieces of their own
WARDROBE = {"wardrobe", "coat", "frock", "blouse", "linen", "hanger"}
FLAT = {"rug", "turndown"}          # too thin to throw any
# Where along the rail each hanger is, and how it was left turned: three still carry something.
RAIL = [(0.415, 0.0), (0.555, 0.0), (0.665, 0.0), (0.78, 0.5), (0.835, 0.18), (0.955, -0.42), (1.02, 0.75), (1.135, -0.2)]
reset()
sc = bpy.context.scene


def bring(path):
    before = set(sc.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in sc.objects if o not in before and o.type == 'MESH']


still = bring(os.path.join(F.WORK, "bed_standing.glb")) + bring(os.path.join(F.WORK, "bed_cloth.glb"))
for o in bring(os.path.join(OUT, "keepsakes.glb")):
    if o.name.split(".")[0] != "hanger":
        bpy.data.objects.remove(o)
        continue
    m = bpy.data.materials.new("keepsakes")
    o.data.materials.clear()
    o.data.materials.append(m)
    o.data.uv_layers[0].name = "UVMap"
    o.data.uv_layers.new(name="UVMap.001")
    for z, turn in RAIL:
        c = o.copy()
        c.data = o.data.copy()
        c.location = V(15.60, 1.577, z)
        c.rotation_euler = (0, 0, turn)
        c.name = "hanger"
        sc.collection.objects.link(c)
        still.append(c)
    bpy.data.objects.remove(o)
# The wardrobe was modelled against the east wall; it stands against the south one, in the corner.
to_south = Matrix.Translation((16.18, 11.4, 0.0)) @ Matrix.Rotation(-math.pi / 2, 4, 'Z')
bpy.context.view_layer.update()
for o in still:
    if o.name.split(".")[0] in WARDROBE:
        o.matrix_world = to_south @ o.matrix_world
hidden = [o for o in still if o.name.split(".")[0] in LIFTED | FLAT]
for o in hidden:
    o.hide_render = True
W, E, N, S = 10.1, 15.9, -0.8, 4.5
UP_TO = 2.4
# [corner, along u, along v, where it is on the sheet]; u x v looks into the room.
SHEETS = [((W, 0.006, S), (E - W, 0, 0), (0, 0, N - S), (0.0, 0.0, 1.0, 0.56)),
          ((W + 0.03, 0.0, S), (0, 0, N - S), (0, UP_TO, 0), (0.0, 0.57, 0.495, 1.0)),
          ((E - 0.03, 0.0, N), (0, 0, S - N), (0, UP_TO, 0), (0.505, 0.57, 1.0, 1.0))]
vs, fs, uvs = [], [], []
for c, a, b, r in SHEETS:
    k = len(vs)
    for i, j in ((0, 0), (1, 0), (1, 1), (0, 1)):
        vs.append(V(*(c[q] + a[q] * i + b[q] * j for q in range(3))))
        uvs.append((r[0] + (r[2] - r[0]) * i, r[1] + (r[3] - r[1]) * j))
    fs.append((k, k + 1, k + 2, k + 3))
me = bpy.data.meshes.new("shade")
me.from_pydata(vs, [], fs)
me.uv_layers.new(name="UVMap").data.foreach_set("uv", [q for u in uvs for q in u])
ob = bpy.data.objects.new("shade", me)
sc.collection.objects.link(ob)
m = bpy.data.materials.new("shade")
m.use_nodes = True
t = m.node_tree
t.nodes.clear()
ao = t.nodes.new('ShaderNodeAmbientOcclusion')
ao.samples, ao.inputs['Distance'].default_value = 32, 0.55
e = t.nodes.new('ShaderNodeEmission')
t.links.new(ao.outputs['AO'], e.inputs[0])
o = t.nodes.new('ShaderNodeOutputMaterial')
t.links.new(e.outputs[0], o.inputs[0])
img = bpy.data.images.new("shade", 512, 512)
img.colorspace_settings.name = 'Non-Color'
n = t.nodes.new('ShaderNodeTexImage')
n.image = img
t.nodes.active = n
me.materials.append(m)
sc.cycles.samples = 32
pick([ob])
bpy.ops.object.bake(type='EMIT', margin=3, margin_type='EXTEND', use_clear=True)
img.filepath_raw = os.path.join(OUT, "shade.png")
img.file_format = 'PNG'
img.save()
for o in hidden:
    o.hide_render = False
lifted = {o.name.split(".")[0]: [o] for o in still if o.name.split(".")[0] in LIFTED}
still = [o for o in still if o.name.split(".")[0] not in LIFTED]

def middle(o):
    c = [o.matrix_world @ Vector(q) for q in o.bound_box]
    return sum(q.x for q in c) / 8


# Three neighbourhoods, so what is behind you is not drawn: the beds, the window, the wardrobe side.
PARTS = {"still_beds": [o for o in still if middle(o) < 12.25], "still_window": [o for o in still if 12.25 <= middle(o) < 14.0], "still_east": [o for o in still if middle(o) >= 14.0]}
for name, group in [*PARTS.items(), *lifted.items()]:
    pick(group)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = o.data.name = name
    # Blender numbers materials it meets twice (wood.001): one of each will do.
    plain = {}
    for i, slot in enumerate(o.material_slots):
        plain.setdefault(slot.material.name.split(".")[0], i)
    to = {i: plain[slot.material.name.split(".")[0]] for i, slot in enumerate(o.material_slots)}
    for f in o.data.polygons:
        f.material_index = to[f.material_index]
    for key, i in plain.items():
        m = bpy.data.materials.get("m_" + key) or bpy.data.materials.new("m_" + key)
        o.material_slots[i].material = m
    for i in reversed(range(len(o.material_slots))):
        if i not in plain.values():
            o.active_material_index = i
            bpy.ops.object.material_slot_remove()
# The ironing's own middle, so that it can be picked up by it.
for v in sc.objects["laundry"].data.vertices:
    v.co -= Vector((11.64, -2.375, 0.0))
low = min(v.co.z for v in sc.objects["laundry"].data.vertices)
for v in sc.objects["laundry"].data.vertices:
    v.co.z -= low
for v in sc.objects["folded_in"].data.vertices:
    v.co.y -= 39.22      # a drawer's own frame: the middle of the foot of its front
pick([*(sc.objects[n] for n in (*PARTS, *lifted)), ob])
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "still.glb"), export_format='GLB', use_selection=True, export_materials='EXPORT', export_image_format='NONE', export_vertex_color='NONE', export_yup=True)
for n in (*PARTS, *lifted):
    print(n, "total", len(sc.objects[n].data.polygons), "tris", [q.material.name for q in sc.objects[n].material_slots])
