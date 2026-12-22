"""Render the street's foliage atlas: boughs, ivy, undergrowth and a far crown,
each a bundle of real scanned leaves and plants (Poly Haven, CC0) flattened to a card.

    blender -b --factory-startup -P tools/models/foliage_cards.py -- [samples]

Writes assets/textures/street/foliage.png, 4 x 2 cells (row by row, from the top):
  0-1 broad-leaved boughs, stalk at the bottom   2 birch   3 shrubs and nettles
  4 a mat of ivy   5 ivy hanging, thin at the bottom   6 ferns   7 part of a far crown
Colour is albedo with the shade the leaves throw on each other; no sunlight in it.
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "textures", "street", "foliage.png")
MODELS = os.path.join(ROOT, "assets", "models")
SAMPLES = int(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv and len(sys.argv) > sys.argv.index("--") + 1 else 48
CELL = 512
rnd = random.Random(1047)
TAU = math.tau

for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
scene = bpy.context.scene


def material(name, diff, alpha=None, gain=1.0, shade_distance=0.12, depth=1.5):
    """Texture x self-shadow x a soft light from above, as plain emission."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    n, link = nt.nodes.new, nt.links.new
    tex = n("ShaderNodeTexImage")
    tex.image = diff
    if alpha is None:
        a_out = tex.outputs["Alpha"]
    else:
        at = n("ShaderNodeTexImage")
        at.image = alpha
        at.image.colorspace_settings.name = "Non-Color"
        a_out = at.outputs["Color"]
    cut = n("ShaderNodeMath")
    cut.operation = "GREATER_THAN"
    cut.inputs[1].default_value = 0.5
    link(a_out, cut.inputs[0])
    ao = n("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = shade_distance
    geo = n("ShaderNodeNewGeometry")
    dot = n("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = Vector((-0.25, -0.55, 0.8)).normalized()
    link(geo.outputs["Normal"], dot.inputs[0])
    light = n("ShaderNodeMapRange")
    light.inputs["From Min"].default_value = -0.4
    light.inputs["From Max"].default_value = 1.0
    light.inputs["To Min"].default_value = 0.42
    light.inputs["To Max"].default_value = 1.15
    link(dot.outputs["Value"], light.inputs["Value"])
    info = n("ShaderNodeObjectInfo")
    vary = n("ShaderNodeMapRange")
    vary.inputs["To Min"].default_value = 0.72 * gain
    vary.inputs["To Max"].default_value = 1.2 * gain
    link(info.outputs["Random"], vary.inputs["Value"])
    mul1 = n("ShaderNodeMath"); mul1.operation = "MULTIPLY"
    link(light.outputs["Result"], mul1.inputs[0]); link(vary.outputs["Result"], mul1.inputs[1])
    deep = n("ShaderNodeMath"); deep.operation = "POWER"; deep.inputs[1].default_value = depth
    link(ao.outputs["AO"], deep.inputs[0])
    mul2 = n("ShaderNodeMath"); mul2.operation = "MULTIPLY"
    link(mul1.outputs[0], mul2.inputs[0]); link(deep.outputs[0], mul2.inputs[1])
    scale = n("ShaderNodeVectorMath"); scale.operation = "SCALE"
    link(tex.outputs["Color"], scale.inputs[0]); link(mul2.outputs[0], scale.inputs["Scale"])
    em = n("ShaderNodeEmission")
    link(scale.outputs[0], em.inputs["Color"])
    clear = n("ShaderNodeBsdfTransparent")
    mix = n("ShaderNodeMixShader")
    link(cut.outputs[0], mix.inputs[0]); link(clear.outputs[0], mix.inputs[1]); link(em.outputs[0], mix.inputs[2])
    out = n("ShaderNodeOutputMaterial")
    link(mix.outputs[0], out.inputs["Surface"])
    return m


atlas = bpy.data.images.load(os.path.join(ROOT, "assets", "textures", "leaf_atlas", "leaf_atlas.png"))
leaf_mat = material("leaf", atlas)
ivy_mat = material("ivy", atlas, shade_distance=0.045, depth=0.9)
bark_mat = material("twig", bpy.data.images.load(os.path.join(ROOT, "assets", "textures", "bark_brown_02", "bark_brown_02_diff.jpg")), gain=0.8)


def leaf_mesh(cell, mat, fold, curl):
    """One scanned leaf, stalk at the origin, 1 long, folded a little at the rib and curling."""
    u0, v0 = (cell % 4) * 0.25, 1.0 - (cell // 4) * 0.5 - 0.5
    verts, uvs, faces = [], [], []
    for r in range(4):
        for c in range(3):
            x, z = c / 2.0 - 0.5, r / 3.0
            verts.append((x, -fold * abs(x) * 2.0 + curl * z * z, z * (1.0 - 0.06 * z)))
            uvs.append((u0 + 0.004 + (x + 0.5) * 0.242, v0 + 0.006 + z * 0.488))
    for r in range(3):
        for c in range(2):
            a = r * 3 + c
            faces.append((a, a + 1, a + 4, a + 3))
    me = bpy.data.meshes.new("leaf%d" % cell)
    me.from_pydata(verts, [], faces)
    layer = me.uv_layers.new()
    for loop in me.loops:
        layer.data[loop.index].uv = uvs[loop.vertex_index]
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    return me


LEAVES = {c: leaf_mesh(c, leaf_mat, 0.16, 0.2) for c in (0, 1, 2, 3, 5, 6, 7)}
# Ivy lies flat to its wall, and its leaves shade each other only at the edges.
FLAT = {c: leaf_mesh(c, ivy_mat, 0.05, 0.06) for c in (2, 3, 5, 6)}


def add(me, mat, into):
    ob = bpy.data.objects.new(me.name, me)
    ob.matrix_world = mat
    into.objects.link(ob)
    return ob


def leaf(into, pos, angle, tilt, roll, size, cells, kind=LEAVES):
    """`angle` turns the leaf in the plane of the card (0 = tip up), `tilt` leans it at the viewer."""
    rot = Euler((0.0, angle, 0.0)).to_matrix().to_4x4() @ Euler((tilt, 0.0, 0.0)).to_matrix().to_4x4() @ Euler((0.0, 0.0, roll)).to_matrix().to_4x4()
    add(kind[rnd.choice(cells)], Matrix.Translation(pos) @ rot @ Matrix.Scale(size, 4), into)


def twig(into, points, r0, r1):
    cu = bpy.data.curves.new("twig", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 1.0
    cu.bevel_resolution = 1
    sp = cu.splines.new("POLY")
    sp.points.add(len(points) - 1)
    for i, p in enumerate(points):
        sp.points[i].co = (*p, 1.0)
        sp.points[i].radius = r0 + (r1 - r0) * i / max(len(points) - 1, 1)
    cu.materials.append(bark_mat)
    into.objects.link(bpy.data.objects.new("twig", cu))


def group(name):
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col


def walk(start, angle, length, steps, wander, droop=0.0, depth=0.0):
    pts, p, a = [Vector(start)], Vector(start), angle
    for i in range(steps):
        a += rnd.uniform(-wander, wander) + droop * (1 if a > 0 else -1)
        p = p + Vector((math.sin(a), depth * rnd.uniform(-1, 1), math.cos(a))) * (length / steps)
        pts.append(p.copy())
    return pts


def bough(cx, cz, spread, droop, leaf_size, cells, col, thick):
    """A bough in a 1 x 1 cell: it enters at the bottom edge and forks twice.
    Nothing is paired or evenly spaced, or a crown of these looks like fern."""
    def grow(start, angle, length, level):
        steps = (9, 7, 4)[level]
        line = walk(start, angle, length, steps, (0.12, 0.2, 0.28)[level], droop * (0.0, 0.8, 1.2)[level], 0.3 * level)
        twig(col, line, (0.008, 0.0036, 0.002)[level], (0.002, 0.0012, 0.001)[level])
        side = rnd.choice((-1, 1))
        for _ in range((8, 3, 0)[level]):
            f = rnd.uniform(0.16, 0.97) if level == 0 else rnd.uniform(0.25, 0.9)
            side = -side if rnd.random() < 0.8 else side
            p = line[int(f * steps)]
            reach = spread * rnd.uniform(0.55, 1.1) * (1.0 - 0.45 * f) if level == 0 else length * rnd.uniform(0.3, 0.6)
            grow(p + Vector((0, rnd.uniform(-0.04, 0.04), 0)), angle + side * rnd.uniform(0.45, 1.25) * (1.0 - 0.35 * f), reach, level + 1)
        for j in range(1 if level else 5, len(line)):
            for _ in range(thick):
                p = line[j - 1].lerp(line[j], rnd.random())
                ang = angle + rnd.choice((-1, 1)) * rnd.uniform(0.3, 1.7)
                size = leaf_size * rnd.uniform(0.55, 1.2)
                tip = Vector((p.x + math.sin(ang) * size, 0, p.z + math.cos(ang) * size))
                if cx + 0.02 < min(tip.x, p.x) and max(tip.x, p.x) < cx + 0.98 and cz + 0.02 < min(tip.z, p.z) and max(tip.z, p.z) < cz + 0.98:
                    leaf(col, Vector((p.x, p.y + rnd.uniform(-0.06, 0.06), p.z)), ang, rnd.uniform(-0.9, 0.7), rnd.uniform(-0.9, 0.9), size, cells)

    grow(Vector((cx + 0.5, 0.0, cz + 0.015)), rnd.uniform(-0.12, 0.12), 0.74, 0)


TREE = [2, 3, 6, 2, 3, 6, 0, 7]
BIRCH = [2, 3, 5, 6]
IVY = [2, 3, 6, 2, 3, 6, 2, 3, 6, 5]
boughs = []
for i, (spread, droop, size) in enumerate(((0.44, 0.03, 0.08), (0.46, 0.08, 0.074), (0.42, 0.12, 0.066))):
    col = group("bough%d" % i)
    bough(i, 1.0, spread, droop, size, BIRCH if i == 2 else TREE, col, 2)
    boughs.append(col)


def ivy(cx, cz, count, shape, col):
    placed = 0
    while placed < count:
        x, z = rnd.random(), rnd.random()
        if shape(x, z) < rnd.random():
            continue
        placed += 1
        size = rnd.uniform(0.07, 0.15)
        # like shingles: tip down, lifted off the wall, the newest on top
        leaf(col, Vector((cx + 0.04 + 0.92 * x, -0.1 * rnd.random(), cz + 0.12 + 0.84 * z)), math.pi + rnd.uniform(-0.85, 0.85),
             rnd.uniform(-0.6, -0.05), rnd.uniform(-0.4, 0.4), size, IVY, FLAT)


def blob(x, z):
    a = math.atan2(z - 0.5, x - 0.5)
    edge = 0.41 + 0.05 * math.sin(a * 3 + 1.0) + 0.045 * math.sin(a * 5 + 2.2) + 0.03 * math.sin(a * 9)
    r = math.hypot(x - 0.5, z - 0.5)
    return 1.0 if r < edge * 0.8 else max(0.0, 1.0 - (r - edge * 0.8) / (edge * 0.3))


def hanging(x, z):
    fall = 0.55 + 0.45 * math.sin(x * 9.0 + 0.6) * math.sin(x * 23.0 + 2.0)     # how far down each strand gets
    side = min(1.0, min(x, 1.0 - x) * 7.0)
    return (1.0 if z > 1.0 - fall * 0.95 else 0.02) * (0.35 + 0.65 * z) * side


mat_a = group("ivy_a")
ivy(0.0, 0.0, 330, blob, mat_a)
mat_b = group("ivy_b")
ivy(1.0, 0.0, 260, hanging, mat_b)
for k in range(9):
    x = 1.0 + rnd.uniform(0.12, 0.88)
    twig(mat_b, walk(Vector((x, 0.01, 0.98)), math.pi, rnd.uniform(0.4, 0.85), 8, 0.12), 0.003, 0.0015)


def scan(model):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, model, model + "_1k.gltf"))
    tex = os.path.join(MODELS, model, "textures", model)
    m = material(model, bpy.data.images.load(tex + "_diff_1k.jpg"), bpy.data.images.load(tex + "_alpha_1k.jpg"), 1.0, 0.1)
    out = []
    for ob in set(bpy.data.objects) - before:
        if ob.type == "MESH":
            ob.data.materials.clear()
            ob.data.materials.append(m)
            box = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
            lo = Vector([min(b[i] for b in box) for i in range(3)])
            hi = Vector([max(b[i] for b in box) for i in range(3)])
            out.append((ob.name, ob.data, ob.matrix_world.copy(), lo, hi))
        bpy.data.objects.remove(ob)
    return sorted(out, key=lambda e: e[0])


def stand(into, piece, x, y, z, height, width_cap=0.7):
    _name, me, xf, lo, hi = piece
    s = min(height / max(hi.z - lo.z, 1e-4), width_cap / max(hi.x - lo.x, hi.y - lo.y, 1e-4))
    mid = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    add(me, Matrix.Translation((x, y, z)) @ Matrix.Rotation(rnd.random() * TAU, 4, "Z") @ Matrix.Scale(s, 4) @ Matrix.Translation(-mid) @ xf, into)


shrubs, nettles, ferns, weeds = scan("shrub_03"), scan("nettle_plant"), scan("fern_02"), scan("weed_plant_02")
print("pieces", [e[0] for e in shrubs + nettles + ferns + weeds])
tall = [e for e in nettles if "tall" in e[0]] or nettles
col = group("shrubs")
for k in range(15):
    f = (k + 0.5) / 15
    stand(col, rnd.choice(shrubs), 3.17 + 0.66 * f, rnd.uniform(-0.12, 0.2), 1.0, (0.45 + 0.4 * math.sin(math.pi * f)) * rnd.uniform(0.75, 1.0), 0.42)
for k in range(9):
    f = (k + 0.5) / 9
    stand(col, rnd.choice(tall), 3.15 + 0.7 * f, rnd.uniform(-0.1, 0.2), 1.0, (0.6 + 0.33 * math.sin(math.pi * f)) * rnd.uniform(0.8, 1.0), 0.3)
for k in range(10):
    stand(col, rnd.choice(weeds + shrubs), 3.14 + 0.072 * k, -0.25, 1.0, rnd.uniform(0.22, 0.4), 0.3)
col = group("ferns")
for k in range(26):
    f = rnd.random()
    back = rnd.random()     # the further back, the higher it stands: a bank, not a row
    x = 2.5 + (f - 0.5) * (0.62 - 0.3 * back)
    stand(col, rnd.choice(ferns), x, 0.35 * back - 0.1, 0.3 * back * back, 0.6, 0.34 + 0.12 * rnd.random())

# Part of a far crown: the boughs again, many times over.
for k in range(46):
    a, r = rnd.random() * TAU, math.sqrt(rnd.random()) * 0.33
    s = rnd.uniform(0.2, 0.32)
    src = rnd.randrange(3)
    e = bpy.data.objects.new("far", None)
    e.instance_type = "COLLECTION"
    e.instance_collection = boughs[src]
    at = Vector((3.5 + math.cos(a) * r * 1.05, rnd.uniform(-0.2, 0.2), 0.48 + math.sin(a) * r * 0.95))
    lean = math.atan2(math.cos(a) * r, math.sin(a) * r + 0.12) + rnd.uniform(-0.6, 0.6)
    e.matrix_world = Matrix.Translation(at) @ Euler((rnd.uniform(-0.6, 0.6), lean, 0)).to_matrix().to_4x4() @ Matrix.Scale(s, 4) @ Matrix.Translation((-src - 0.5, 0, -1.4))
    scene.collection.objects.link(e)

cam = bpy.data.cameras.new("cam")
cam.type = "ORTHO"
cam.ortho_scale = 4.0
co = bpy.data.objects.new("cam", cam)
co.matrix_world = Matrix.Translation((2.0, -5.0, 1.0)) @ Matrix.Rotation(math.pi / 2, 4, "X")
scene.collection.objects.link(co)
scene.camera = co
r = scene.render
r.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = False
scene.cycles.transparent_max_bounces = 48
scene.cycles.max_bounces = 0
r.film_transparent = True
r.resolution_x, r.resolution_y, r.resolution_percentage = CELL * 4, CELL * 2, 100
scene.view_settings.view_transform = "Standard"
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = "RGBA"
os.makedirs(os.path.dirname(OUT), exist_ok=True)
r.filepath = OUT
r.use_file_extension = False
bpy.ops.render.render(write_still=True)

# Bleed the leaves' colour into the empty parts, so the smaller mip levels do
# not pull a dark rim in from outside the outline.
img = bpy.data.images.load(OUT, check_existing=False)
w, h = img.size
px = np.empty(w * h * 4, dtype=np.float32)
img.pixels.foreach_get(px)
px = px.reshape(h, w, 4)
rgb, a = px[..., :3], px[..., 3:4]
solid = (a > 0.5).astype(np.float32)
fill, weight = rgb * solid, solid.copy()
levels = [(fill, weight)]
while levels[-1][0].shape[0] > 4:
    f, g = levels[-1]
    f = f[0::2, 0::2] + f[1::2, 0::2] + f[0::2, 1::2] + f[1::2, 1::2]
    g = g[0::2, 0::2] + g[1::2, 0::2] + g[0::2, 1::2] + g[1::2, 1::2]
    levels.append((f * 0.25, g * 0.25))
low = levels[-1][0] / np.maximum(levels[-1][1], 1e-4)
for f, g in reversed(levels[:-1]):
    up = np.repeat(np.repeat(low, 2, 0), 2, 1)
    low = np.where(g > 1e-3, f / np.maximum(g, 1e-4), up)
px[..., :3] = np.where(a > 0.5, rgb, low)
img.pixels.foreach_set(px.ravel())
img.filepath_raw = OUT
img.file_format = "PNG"
img.save()
print("coverage", [round(float(a[(1 - i // 4) * CELL:(2 - i // 4) * CELL, (i % 4) * CELL:(i % 4 + 1) * CELL].mean()), 2) for i in range(8)])
