"""The empty towers round the clinic, as they are seen through the hole in the roof.

  blender -b --factory-startup -P tools/models/upper_towers.py -- [--size 1024] [--seconds 150] [--layer near,far] [--only-pack]

Builds them storey by storey (frame, floors, parapets, what fell, what grows on it), renders
each ring of them once from the middle of the hole with a lens that sees the whole sky, and
packs both into assets/models/own/upper/towers.png: near ring on the left, far ring on the
right, how much of the sky they hide in the alpha. upper_towers.gdshader pushes each ring out
to its own distance, so they part and lean as you walk about under them.

Lengths are metres; positions are Godot's x and z, height is up.
"""
import argparse
import math
import os
import sys

import bpy
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--size", type=int, default=1024)
ap.add_argument("--seconds", type=float, default=150)
ap.add_argument("--layer", default="near,far")
ap.add_argument("--work", default="")
ap.add_argument("--only-pack", action="store_true")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets", "models", "own", "upper")
WORK = A.work or bpy.app.tempdir
EYE = (7.9, 4.2, 6.3)
REACH = 78.0                    # degrees from straight up to the rim of the picture
HAZE = np.array((0.60, 0.625, 0.585))
STOREY = 3.0

# x, z, width, depth, storeys, turn, how ruined, how green, panels: 0 bare frame .. 1 most of its walls
NEAR = [(27.0, -3.5, 13, 16, 15, 0.20, 0.55, 1.0, 0.45), (25.0, 21.5, 12, 14, 13, -0.35, 0.75, 1.1, 0.25), (6.0, -20.0, 18, 12, 14, 0.08, 0.60, 0.9, 0.55),
        (-14.5, -5.0, 12, 15, 16, -0.15, 0.50, 1.0, 0.65), (-10.0, 25.0, 14, 12, 14, 0.40, 0.80, 1.2, 0.30), (9.5, 33.0, 15, 12, 12, -0.10, 0.65, 1.0, 0.5)]
FAR = [(58.0, 9.0, 17, 17, 34, 0.30, 0.20, 0.7, 0.95), (62.0, -30.0, 20, 16, 27, -0.2, 0.35, 0.8, 0.85), (30.0, -52.0, 18, 20, 33, 0.5, 0.25, 0.7, 0.9), (-20.0, -58.0, 22, 16, 30, 0.1, 0.4, 0.8, 0.8),
       (-52.0, -22.0, 18, 18, 36, 0.25, 0.25, 0.7, 0.95), (-55.0, 24.0, 20, 16, 28, -0.3, 0.4, 0.8, 0.85), (-22.0, 62.0, 18, 18, 33, 0.2, 0.3, 0.7, 0.9), (30.0, 60.0, 20, 18, 30, -0.4, 0.35, 0.8, 0.85), (50.0, 42.0, 16, 16, 24, 0.1, 0.5, 0.9, 0.7)]


class Boxes:
    def __init__(self):
        self.c, self.s, self.r, self.k = [], [], [], []

    def add(self, c, s, r=None, k=0.5):
        self.c.append(c)
        self.s.append(s)
        self.r.append(np.eye(3) if r is None else r)
        self.k.append(k)

    def mesh(self, name, mat):
        n = len(self.c)
        unit = np.array([(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)])
        v = np.einsum("nij,nkj->nki", np.array(self.r), unit[None] * np.array(self.s)[:, None]) + np.array(self.c)[:, None]
        q = np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        f = (q[None] + np.arange(n)[:, None, None] * 8).reshape(-1, 4)
        return quads(name, v.reshape(-1, 3), f, np.repeat(np.array(self.k), 24), mat)


def quads(name, v, f, k, mat):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", np.asarray(v, np.float32).ravel())
    me.loops.add(len(f) * 4)
    me.loops.foreach_set("vertex_index", np.asarray(f, np.int32).ravel())
    me.polygons.add(len(f))
    me.polygons.foreach_set("loop_start", np.arange(len(f), dtype=np.int32) * 4)
    me.polygons.foreach_set("loop_total", np.full(len(f), 4, np.int32))
    at = me.attributes.new("k", "FLOAT", "CORNER")
    at.data.foreach_set("value", np.asarray(k, np.float32))
    me.materials.append(mat)
    me.update(calc_edges=True)
    me.validate()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def turn(yaw, tip=(0.0, 0.0)):
    c, s = math.cos(yaw), math.sin(yaw)
    R = np.array(((c, -s, 0), (s, c, 0), (0, 0, 1)))
    a, b = tip
    X = np.array(((1, 0, 0), (0, math.cos(a), -math.sin(a)), (0, math.sin(a), math.cos(a))))
    Y = np.array(((math.cos(b), 0, math.sin(b)), (0, 1, 0), (-math.sin(b), 0, math.cos(b))))
    return R @ X @ Y


def tower(boxes, leaves, spec, rng):
    x, z, w, d, n, yaw, ruin, green, walls = spec
    base = np.array((x, -z, 0.0))
    R = turn(yaw)
    nx, ny = max(2, round(w / 3.8)), max(2, round(d / 3.8))
    bx, by = w / nx, d / ny
    place = lambda p: base + R @ np.array(p)
    # What is left standing: a corner or a side has gone down to some floor, and bites are out of the rest.
    there = np.ones((n, nx, ny), bool)
    a = rng.uniform(0, 2 * math.pi)
    for i in range(nx):
        for j in range(ny):
            u, v = (i + 0.5) / nx * 2 - 1, (j + 0.5) / ny * 2 - 1
            side = max(0.0, u * math.cos(a) + v * math.sin(a) - 0.15)
            top = n * (1 - ruin * 0.75 * side * rng.uniform(0.6, 1.25)) - rng.uniform(0, 2.5 * ruin)
            there[int(max(3, top)):, i, j] = False
    for _ in range(int(6 * ruin * n / 14)):
        k, i, j = rng.integers(3, n), rng.choice([0, nx - 1]), rng.integers(0, ny)
        if rng.random() < 0.5:
            i, j = rng.integers(0, nx), rng.choice([0, ny - 1])
        there[k:k + rng.integers(1, 3), i, j] = False
    tone = rng.uniform(0.40, 0.62)
    edge = []
    for k in range(n):
        y = k * STOREY
        for i in range(nx):
            for j in range(ny):
                if not there[k, i, j]:
                    # The slab over it gave way too, and hangs by its bars.
                    if k and there[k - 1, i, j] and rng.random() < 0.55 * ruin:
                        c = ((i + 0.5) * bx - w / 2, (j + 0.5) * by - d / 2, y + rng.uniform(-1.4, 0.4))
                        boxes.add(place(c), (bx * rng.uniform(.5, .95), by * rng.uniform(.5, .95), 0.2), R @ turn(0, (rng.normal(0, .5), rng.normal(0, .5))), tone * 0.9)
                    continue
                c = np.array(((i + 0.5) * bx - w / 2, (j + 0.5) * by - d / 2, y))
                boxes.add(place(c), (bx + 0.25, by + 0.25, 0.30), R @ turn(0, (rng.normal(0, 0.006), rng.normal(0, 0.006))), tone * rng.uniform(0.85, 1.15))
                for ex in (0, 1):
                    for ey in (0, 1):
                        if (i + ex in (0, nx)) or (j + ey in (0, ny)) or rng.random() < 0.3:
                            boxes.add(place((c[0] + (ex - .5) * bx, c[1] + (ey - .5) * by, y + STOREY / 2)), (0.42, 0.42, STOREY), R, tone * rng.uniform(0.8, 1.1))
                # Partitions inside: they keep the light out.
                if rng.random() < 0.75:
                    boxes.add(place(c + (0, 0, STOREY / 2)), (bx, 0.15, STOREY) if rng.random() < .5 else (0.15, by, STOREY), R, 0.32)
                for face, (ox, oy, long, out) in enumerate(((-1, 0, by, i == 0 or not there[k, i - 1, j]), (1, 0, by, i == nx - 1 or not there[k, min(i + 1, nx - 1), j]), (0, -1, bx, j == 0 or not there[k, i, j - 1]), (0, 1, bx, j == ny - 1 or not there[k, i, min(j + 1, ny - 1)]))):
                    if not out:
                        continue
                    f = c + (ox * bx / 2, oy * by / 2, 0)
                    size = lambda s, h, t=0.18: (t, s, h) if ox else (s, t, h)
                    slide = np.array((0, 1, 0)) if ox else np.array((1, 0, 0))
                    outer = (i in (0, nx - 1) and ox) or (j in (0, ny - 1) and oy)
                    edge.append((f, slide * long, np.array((ox, oy, 0)), k))
                    if not outer or rng.random() > 0.35 + 0.65 * walls:
                        continue
                    boxes.add(place(f + (ox * .1, oy * .1, 0.62)), size(long * 0.98, 0.95), R @ turn(0, (rng.normal(0, .01), rng.normal(0, .01))), tone * rng.uniform(0.95, 1.30))
                    if rng.random() < walls:
                        boxes.add(place(f + (ox * .08, oy * .08, STOREY - 0.32)), size(long * 0.98, 0.35), R, tone * rng.uniform(0.9, 1.15))
                        for p in ((-.36, .24), (.0, .30), (.36, .24)):
                            if rng.random() < 0.55 + 0.4 * walls:
                                boxes.add(place(f + (ox * .08, oy * .08, STOREY * 0.55) + slide * long * p[0]), size(long * p[1] * 0.55, STOREY), R, tone * rng.uniform(0.9, 1.2))
                        if rng.random() < 0.4:      # a frame that kept its glass, or the board somebody nailed over it
                            boxes.add(place(f + (0, 0, STOREY * 0.6) + slide * long * rng.choice([-.18, .18])), size(long * 0.3, STOREY * 0.55, 0.05), R, rng.choice([0.12, 0.2, 0.7]))
    # Bars out of every broken edge.
    for f, s, o, k in edge:
        if rng.random() < 0.30 * ruin:
            for _ in range(rng.integers(2, 6)):
                p = f + s * rng.uniform(-.5, .5)
                q = R @ (o + rng.normal(0, 0.5, 3))
                q /= np.linalg.norm(q)
                e1 = np.cross(q, (0, 0, 1.0))
                e1 /= max(np.linalg.norm(e1), 1e-6)
                n_ = rng.uniform(0.6, 2.2)
                boxes.add(place(p) + q * n_ / 2, (n_, 0.05, 0.05), np.stack([q, e1, np.cross(q, e1)], 1), 0.13)
    # Green on the ledges, and what hangs from it.
    for f, s, o, k in edge:
        if rng.random() > 0.50 * green * (0.55 + 0.9 * (k / n) ** 2):
            continue
        for _ in range(rng.integers(1, 4)):
            p = f + s * rng.uniform(-.5, .5) + (0, 0, 0.2)
            m, r = int(rng.uniform(30, 110)), rng.uniform(0.25, 0.85)
            pts = p + rng.normal(0, 1, (m, 3)) * (r, r, r * 0.55) + o * r * 0.4
            leaves.append((place_all(base, R, pts), rng.uniform(0.12, 0.30, m), rng.uniform(0.3, 1.0, m)))
            if rng.random() < 0.65:
                long = rng.uniform(1.5, 9.0)
                m = int(long * rng.uniform(16, 40))
                t = rng.random(m) ** 1.3
                sway = np.sin(t * 5 + rng.uniform(0, 6))[:, None] * s / np.linalg.norm(s) * 0.35
                pts = p + o * 0.28 + np.stack([0 * t, 0 * t, -t * long], 1) + sway + rng.normal(0, 1, (m, 3)) * (1.05 - t)[:, None] * 0.30
                leaves.append((place_all(base, R, pts), rng.uniform(0.10, 0.26, m), rng.uniform(0.2, 0.9, m)))


def place_all(base, R, pts):
    return base + pts @ R.T


def leaf_mesh(leaves, mat, rng):
    p, s, k = (np.concatenate([q[i] for q in leaves]) for i in range(3))
    n = len(p)
    a, b = rng.normal(0, 1, (n, 3)), rng.normal(0, 1, (n, 3))
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    b -= a * np.sum(a * b, 1, keepdims=True)
    b /= np.linalg.norm(b, axis=1, keepdims=True)
    v = np.stack([p - a * s[:, None], p + b * s[:, None] * 0.6, p + a * s[:, None], p - b * s[:, None] * 0.6], 1).reshape(-1, 3)
    print("leaves", n)
    return quads("leaves", v, np.arange(n * 4).reshape(n, 4), np.repeat(k, 4), mat)


def concrete():
    m = bpy.data.materials.new("concrete")
    m.use_nodes = True
    t = m.node_tree
    nodes, link = t.nodes, t.links.new
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.95
    geo = nodes.new("ShaderNodeNewGeometry")
    k = nodes.new("ShaderNodeAttribute")
    k.attribute_name = "k"
    stretch = nodes.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (0.9, 0.9, 0.16)       # rain draws everything downwards
    link(geo.outputs["Position"], stretch.inputs[0])
    streak, blot = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeTexNoise")
    streak.inputs["Scale"].default_value, streak.inputs["Detail"].default_value = 1.6, 8
    blot.inputs["Scale"].default_value, blot.inputs["Detail"].default_value = 0.35, 10
    link(stretch.outputs[0], streak.inputs["Vector"])
    link(geo.outputs["Position"], blot.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.34, (0.10, 0.102, 0.092, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.62, (0.62, 0.615, 0.57, 1)
    link(streak.outputs["Fac"], ramp.inputs[0])
    green = nodes.new("ShaderNodeValToRGB")
    green.color_ramp.elements[0].position, green.color_ramp.elements[1].position = 0.52, 0.70
    link(blot.outputs["Fac"], green.inputs[0])
    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    link(green.outputs[0], mix.inputs[0])
    link(ramp.outputs[0], mix.inputs[6])
    mix.inputs[7].default_value = (0.085, 0.095, 0.050, 1)
    tone = nodes.new("ShaderNodeMix")
    tone.data_type, tone.blend_type = "RGBA", "MULTIPLY"
    tone.inputs[0].default_value = 1
    link(mix.outputs[2], tone.inputs[6])
    twice = nodes.new("ShaderNodeMath")
    twice.operation = "MULTIPLY"
    twice.inputs[1].default_value = 1.7
    link(k.outputs["Fac"], twice.inputs[0])
    link(twice.outputs[0], tone.inputs[7])
    link(tone.outputs[2], bsdf.inputs["Base Color"])
    return m


def foliage():
    m = bpy.data.materials.new("foliage")
    m.use_nodes = True
    t = m.node_tree
    bsdf = t.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.8
    k = t.nodes.new("ShaderNodeAttribute")
    k.attribute_name = "k"
    ramp = t.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (0.022, 0.034, 0.012, 1), (0.105, 0.135, 0.045, 1)
    t.links.new(k.outputs["Fac"], ramp.inputs[0])
    t.links.new(ramp.outputs[0], bsdf.inputs["Base Color"])
    return m


def render(name, specs, seed):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rng = np.random.default_rng(seed)
    boxes, leaves = Boxes(), []
    for s in specs:
        tower(boxes, leaves, s, rng)
    print(name, "boxes", len(boxes.c))
    boxes.mesh("frame", concrete())
    leaf_mesh(leaves, foliage(), rng)
    sc = bpy.context.scene
    ground = bpy.data.meshes.new("ground")
    ground.from_pydata([(-300, -300, 0), (300, -300, 0), (300, 300, 0), (-300, 300, 0)], [], [(0, 1, 2, 3)])
    sc.collection.objects.link(bpy.data.objects.new("ground", ground))
    world = bpy.data.worlds.new("sky")
    sc.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.86, 0.95, 1.0, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 1.7
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy, sun.angle, sun.color = 1.8, 0.7, (1.0, 0.95, 0.86)
    ob = bpy.data.objects.new("sun", sun)
    ob.rotation_euler = (0.55, 0.45, 0)
    sc.collection.objects.link(ob)
    cam = bpy.data.cameras.new("eye")
    cam.type = "PANO"
    cam.panorama_type = "FISHEYE_EQUIDISTANT"
    cam.fisheye_fov = math.radians(REACH * 2)
    cam.clip_end = 1000
    eye = bpy.data.objects.new("eye", cam)
    eye.location = (EYE[0], -EYE[2], EYE[1])
    eye.rotation_euler = (math.pi, 0, 0)       # straight up; the top of the picture is Godot's +z
    sc.collection.objects.link(eye)
    sc.camera = eye
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 160
    sc.cycles.time_limit = A.seconds
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = A.size
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "Raw"
    vl = sc.view_layers[0]
    vl.use_pass_z = True
    sc.render.image_settings.file_format = "OPEN_EXR"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.image_settings.color_depth = "16"
    sc.render.filepath = os.path.join(WORK, "towers_%s.exr" % name)
    bpy.ops.render.render(write_still=True)
    # The mist between is worked out from where things stand: again with a flat white-to-black ramp by distance.
    far = bpy.data.materials.new("far")
    far.use_nodes = True
    t = far.node_tree
    t.nodes.clear()
    cd = t.nodes.new("ShaderNodeCameraData")
    div = t.nodes.new("ShaderNodeMath")
    div.operation = "DIVIDE"
    div.inputs[1].default_value = 200.0
    em, out = t.nodes.new("ShaderNodeEmission"), t.nodes.new("ShaderNodeOutputMaterial")
    t.links.new(cd.outputs["View Distance"], div.inputs[0])
    t.links.new(div.outputs[0], em.inputs[0])
    t.links.new(em.outputs[0], out.inputs[0])
    vl.material_override = far
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.time_limit = 8, False, 40
    sc.render.filepath = os.path.join(WORK, "towers_%s_far.exr" % name)
    bpy.ops.render.render(write_still=True)


def read(path):
    img = bpy.data.images.load(path)
    img.colorspace_settings.name = "Non-Color"
    w, h = img.size
    a = np.zeros(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(h, w, 4)


def pack():
    sides = []
    for name, thick, lit in (("near", 0.0030, 0.62), ("far", 0.0100, 0.80)):
        c = read(os.path.join(WORK, "towers_%s.exr" % name))
        d = read(os.path.join(WORK, "towers_%s_far.exr" % name))
        a = np.clip(c[..., 3:], 0, 1)
        rgb = c[..., :3] / np.maximum(a, 1e-3)
        dist = d[..., :1] / np.maximum(d[..., 3:], 1e-3) * 200
        mist = 1 - np.exp(-dist * thick)
        grey = rgb.mean(2, keepdims=True)
        rgb = (rgb * 0.75 + grey * 0.25) * lit          # an overcast day has little colour in it
        rgb = rgb * (1 - mist) + HAZE * mist
        rgb = np.where(a > 0.004, rgb, HAZE)
        sides.append(np.concatenate([rgb, a], 2))
    img = np.concatenate(sides, 1)
    img[..., :3] = np.where(img[..., :3] <= 0.0031308, img[..., :3] * 12.92, 1.055 * np.maximum(img[..., :3], 1e-6) ** (1 / 2.4) - 0.055)
    h, w = img.shape[:2]
    out = bpy.data.images.new("towers", w, h, alpha=True, is_data=True)
    out.alpha_mode = "CHANNEL_PACKED"
    out.pixels.foreach_set(np.clip(img, 0, 1).astype(np.float32).ravel())
    out.filepath_raw = os.path.join(OUT, "towers.png")
    out.file_format = "PNG"
    out.save()
    print("wrote", out.filepath_raw, w, h)


if not A.only_pack:
    for name in A.layer.split(","):
        render(name, NEAR if name == "near" else FAR, 71 if name == "near" else 72)
if A.only_pack or A.layer == "near,far":
    pack()
