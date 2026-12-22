"""Paint the enamel sign over the clinic's door: DISTRICT CLINIC 4, two letters gone.

    blender -b --factory-startup -P tools/models/clinic_sign.py

White vitreous enamel on steel: it does not fade, it chips. It has let go round
the screws, along the edges and where two letters were, and the steel under it
rusted and ran. The lettering is set in Inter (OFL, ships with Blender); the
rust is the Poly Haven scan the game already uses. Writes sign_diff.jpg (albedo)
and sign_arm.jpg (occlusion, roughness, metal) to assets/textures/street.
"""
import math
import os

import bpy
import numpy as np
from mathutils import Matrix

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DIR = os.path.join(ROOT, "assets", "textures", "street")
W, H = 1024, 192
TEXT = "DISTRICT  CLINIC  4"
GONE = (3, 14)      # which letters the chips took
rng = np.random.default_rng(4)

for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
scene = bpy.context.scene
font = bpy.data.fonts.load(os.path.join(bpy.utils.system_resource("DATAFILES"), "fonts", "Inter.woff2"))


def white():
    m = bpy.data.materials.new("white")
    m.use_nodes = True
    m.node_tree.nodes.clear()
    em, out = m.node_tree.nodes.new("ShaderNodeEmission"), m.node_tree.nodes.new("ShaderNodeOutputMaterial")
    m.node_tree.links.new(em.outputs[0], out.inputs[0])
    return m


cu = bpy.data.curves.new("text", "FONT")
cu.body = TEXT
cu.font = font
cu.align_x, cu.align_y = "CENTER", "CENTER"
cu.offset = 0.018
cu.space_character = 1.06
cu.materials.append(white())
ob = bpy.data.objects.new("text", cu)
scene.collection.objects.link(ob)
bpy.context.view_layer.update()
fit = min(0.86 * W / H / ob.dimensions.x, 0.5 / ob.dimensions.y)
ob.scale = (fit, fit * 1.12, 1.0)
cam = bpy.data.cameras.new("cam")
cam.type = "ORTHO"
cam.ortho_scale = W / H
co = bpy.data.objects.new("cam", cam)
co.matrix_world = Matrix.Translation((0, 0, 5))
scene.collection.objects.link(co)
scene.camera = co
r = scene.render
r.engine, r.film_transparent = "CYCLES", True
scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = "CPU", 16, False
r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
scene.view_settings.view_transform = "Standard"
r.image_settings.color_mode = "RGBA"
r.filepath = os.path.join(bpy.app.tempdir, "sign_mask.png")
bpy.ops.render.render(write_still=True)


def pixels(path):
    img = bpy.data.images.load(path, check_existing=False)
    a = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(img.size[1], img.size[0], 4)[::-1]      # row 0 at the top


ink = pixels(r.filepath)[..., 3]
rust = pixels(os.path.join(ROOT, "assets", "textures", "rusty_metal_sheet", "rusty_metal_sheet_diff.jpg"))[300:300 + H, :W, :3]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)


def smooth(lo, hi, x):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def noise(cell, octaves=4):
    out, amp, total = np.zeros((H, W), np.float32), 1.0, 0.0
    for _ in range(octaves):
        g = rng.random((int(H / cell) + 3, int(W / cell) + 3)).astype(np.float32)
        fy, fx = yy / cell, xx / cell
        iy, ix = fy.astype(int), fx.astype(int)
        ty, tx = smooth(0, 1, fy - iy), smooth(0, 1, fx - ix)
        out += amp * ((g[iy, ix] * (1 - tx) + g[iy, ix + 1] * tx) * (1 - ty) + (g[iy + 1, ix] * (1 - tx) + g[iy + 1, ix + 1] * tx) * ty)
        total += amp
        amp *= 0.55
        cell = max(cell / 2.1, 1.0)
    return out / total


# Where each letter stands, from the gaps between them.
cols = np.where(ink.max(axis=0) > 0.3)[0]
runs = np.split(cols, np.where(np.diff(cols) > 1)[0] + 1)
print("letters", len(runs))
letters = [i for i, c in enumerate(TEXT) if c != " "]
edge = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy))
near = 1.05 * np.exp(-edge / 7.0)
for sx, sy in [(26, 26), (W - 26, 26), (26, H - 26), (W - 26, H - 26), (W // 2, 20), (W // 2, H - 20)]:
    near += 1.1 * np.exp(-np.hypot(xx - sx, yy - sy) / 11.0)
for g in GONE:
    run = runs[letters.index(g)] if len(runs) == len(letters) else runs[min(g, len(runs) - 1)]
    cx, half = (run[0] + run[-1]) / 2, max((run[-1] - run[0]) / 2, 14)
    d = np.sqrt(((xx - cx) / (half + 11)) ** 2 + ((yy - H * 0.5) / 60.0) ** 2) + (noise(34, 3) - 0.5) * 0.9
    near += 1.25 * (1.0 - smooth(0.62, 1.12, d))
    ink = np.where(np.abs(xx - cx) < half + 4, 0.0, ink)
for sx, sy, size in [(180, 150, 34), (640, 40, 22), (930, 120, 40), (420, 165, 26), (90, 60, 16), (760, 150, 18)]:
    near += 0.8 * np.exp(-np.hypot(xx - sx, (yy - sy) * 1.3) / size)
field = near + (noise(46) - 0.5) * 1.5 + (noise(9, 3) - 0.5) * 0.5
bare = smooth(0.66, 0.72, field)
primer = smooth(0.56, 0.62, field) * (1 - bare)      # the dark ground coat round each chip
# Rust runs down from every chip.
run_down, acc = np.zeros_like(bare), np.zeros(W, np.float32)
fibres = noise(3, 2)[H // 2] * 0.9 + 0.35
for y in range(H):
    acc = np.maximum(acc * 0.982, bare[y] * fibres)
    run_down[y] = acc
run_down = np.clip(run_down * (1 - bare), 0, 1) * (0.55 + 0.6 * noise(20, 3))
grime = noise(70, 5)
rule = smooth(11, 12, edge) * (1 - smooth(15, 16, edge))
paint = np.clip(np.maximum(ink, rule), 0, 1)[..., None]
green, cream = np.array([0.07, 0.17, 0.13]), np.array([0.74, 0.74, 0.66])
col = cream * (1 - paint) + green * paint
col = col * (0.72 + 0.5 * grime[..., None])
col = col * (1 - 0.85 * run_down[..., None]) + np.array([0.3, 0.15, 0.07]) * 0.85 * run_down[..., None]
col = col * (1 - primer[..., None] * 0.8) + np.array([0.05, 0.055, 0.06]) * primer[..., None] * 0.8
col = col * (1 - bare[..., None]) + rust * np.array([0.95, 0.68, 0.5]) * bare[..., None]
col *= (0.6 + 0.4 * smooth(0, 9, edge))[..., None]
rough = 0.2 + 0.25 * grime + 0.4 * run_down
rough = rough * (1 - bare) + 0.92 * bare
arm = np.stack([1.0 - 0.35 * primer, np.clip(rough, 0, 1), np.zeros_like(rough)], axis=-1)


def save(a, name):
    img = bpy.data.images.new(name, W, H)
    full = np.ones((H, W, 4), np.float32)
    full[..., :3] = np.clip(a, 0, 1)
    img.pixels.foreach_set(full[::-1].ravel())
    scene.render.image_settings.quality = 90
    img.filepath_raw = os.path.join(DIR, name)
    img.file_format = "JPEG"
    img.save()


os.makedirs(DIR, exist_ok=True)
save(col, "sign_diff.jpg")
save(arm, "sign_arm.jpg")
