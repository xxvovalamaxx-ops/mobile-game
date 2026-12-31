#!/usr/bin/env python3
"""Step 2 of the light bake: path-trace the daylight with Blender's Cycles.

    blender -b --factory-startup -P bake.py -- SCENE_DIR --layer day  --samples 1024
    blender -b --factory-startup -P bake.py -- SCENE_DIR --layer door --samples 1024

(or `python bake.py SCENE_DIR ...` with the `bpy` package from PyPI). Uses the
graphics card when Cycles can. SCENE_DIR is what export_scene.gd wrote.
Each run bakes the walls (the lightmap) and the air (the light grid) for one
layer and leaves shell_<layer>.npy and air_<layer>.npy beside the scene.

day:  the skylight, the boarded windows, the holes in the roof. Doors shut.
door: only what the street sends in through a wide-open front door.
"""
import argparse
import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

SKY = (0.72, 0.86, 0.88)
AIR_W, AIR_H = 1024, 640


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scene")
    ap.add_argument("--layer", choices=["day", "door"], default="day")
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--threads", type=int, default=0)
    ap.add_argument("--only", choices=["shell", "air"])
    ap.add_argument("--cpu", action="store_true")
    # Inside Blender our own arguments come after a lone "--".
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    info = json.load(open(os.path.join(args.scene, "scene.json")))
    day = args.layer == "day"

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU" if args.cpu or not use_gpu() else "GPU"
    print("tracing on", sc.cycles.device, flush=True)
    if args.threads:
        sc.render.threads_mode = "FIXED"
        sc.render.threads = args.threads
    sc.cycles.samples = args.samples
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 7
    sc.cycles.diffuse_bounces = 7
    sc.cycles.sample_clamp_indirect = 6.0
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.use_light_tree = True
    world = bpy.data.worlds.new("w")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.95, 1.0, 0.97, 1.0)
    bg.inputs[1].default_value = 0.0 if day else 1.0

    shell_img = image("shell", info["atlas"], info["atlas"])
    air_img = image("air", AIR_W, AIR_H)
    windows = info["windows"]
    shell = build_shell(args.scene, windows, shell_img, set(info.get("hero", [])))
    hero = build_hero(args.scene, shell_img)
    build_solids(args.scene, day)
    build_door(args.scene, info["door"], 0.0 if day else info["door"]["open"] * 0.92)
    if day:
        light_day(windows)
        for hole in info.get("lights", []):
            sky_hole(hole)
    else:
        plug(windows)
    air = build_air(args.scene, info["grid"], air_img)

    for name, ob, img, margin in (("shell", shell, shell_img, 0), ("hero", hero, shell_img, 0), ("air", air, air_img, 0)):
        if ob is None:
            continue
        if args.only and args.only != ("shell" if name == "hero" else name):
            continue
        t = time.time()
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=margin, use_clear=name != "hero")
        px = np.empty(img.size[0] * img.size[1] * 4, np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape(img.size[1], img.size[0], 4)[:, :, :3]
        # The sculpted parts share the walls' picture: saving again adds them to it.
        np.save(os.path.join(args.scene, f"{'shell' if name == 'hero' else name}_{args.layer}.npy"), px)
        print(f"{name} {args.layer}: {time.time() - t:.0f} s, mean {px.mean():.4f}, max {px.max():.2f}", flush=True)


def use_gpu():
    """Turn on the fastest graphics device Cycles knows about."""
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        found = [d for d in prefs.devices if d.type == kind]
        if found:
            for d in prefs.devices:
                d.use = d.type == kind
            return True
    return False


def image(name, w, h):
    img = bpy.data.images.new(name, w, h, alpha=False, float_buffer=True, is_data=True)
    return img


def surface(name, img=None):
    """Matt, coloured per face; with an image to bake into if asked."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfDiffuse")
    col = nt.nodes.new("ShaderNodeAttribute")
    col.attribute_name = "Col"
    nt.links.new(col.outputs["Color"], bsdf.inputs["Color"])
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    if img is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        nt.nodes.active = tex
    return m


def glow(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = (*color, 1.0)
    em.inputs[1].default_value = strength
    nt.links.new(em.outputs[0], out.inputs[0])
    return m


def mesh_object(name, verts, sides, colors=None, uvs=None, mat=None):
    """verts: (n * sides, 3), one polygon per `sides` vertices."""
    n = len(verts) // sides
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(verts))
    me.vertices.foreach_set("co", np.asarray(verts, np.float32).ravel())
    me.loops.add(len(verts))
    me.loops.foreach_set("vertex_index", np.arange(len(verts), dtype=np.int32))
    me.polygons.add(n)
    me.polygons.foreach_set("loop_start", np.arange(0, len(verts), sides, dtype=np.int32))
    if uvs is not None:
        layer = me.uv_layers.new(name="bake")
        layer.data.foreach_set("uv", np.asarray(uvs, np.float32).ravel())
    if colors is not None:
        attr = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        rgba = np.ones((len(verts), 4), np.float32)
        rgba[:, :3] = np.repeat(np.clip(colors, 0.01, 0.85), sides, axis=0)
        attr.data.foreach_set("color", rgba.ravel())
    me.update(calc_edges=True)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if mat is not None:
        me.materials.append(mat)
    return ob


def quad(center, right, up, w, h):
    c, r, u = np.array(center), np.array(right) * w * 0.5, np.array(up) * h * 0.5
    return [c - r - u, c + r - u, c + r + u, c - r + u]


def window_axes(w):
    n = np.array(w["normal"])
    up = np.array([0.0, 1.0, 0.0])
    return n, np.cross(up, n), up


# ------------------------------------------------------------------- geometry

def build_hero(folder, img):
    """Sculpted walls and floors, already carrying their place in the lightmap."""
    path = os.path.join(folder, "hero.f32")
    t = np.fromfile(path, np.float32).reshape(-1, 18) if os.path.exists(path) else np.empty((0, 18), np.float32)
    if len(t) == 0:
        return None
    # Godot winds the other way round.
    t = t[:, [0, 1, 2, 6, 7, 8, 3, 4, 5, 9, 10, 13, 14, 11, 12, 15, 16, 17]]
    return mesh_object("hero", t[:, :9].reshape(-1, 3), 3, t[:, 15:18], t[:, 9:15].reshape(-1, 2), surface("hero", img))


def build_shell(folder, windows, img, covered=frozenset()):
    """Every face of the shell, with real holes cut where the windows are."""
    f = np.fromfile(os.path.join(folder, "shell.f32"), np.float32).reshape(-1, 19).astype(np.float64)
    size = img.size[0]
    seen = ([], [], [])
    buried = ([], [])
    for number, row in enumerate(f):
        if number in covered:
            continue
        corner, u, v, n = row[0:3], row[3:6], row[6:9], row[9:12]
        x, y, w, h = row[12:16]
        col = row[16:19]
        for (a0, b0, a1, b1) in cut(corner, u, v, n, windows):
            quad_v, quad_t = [], []
            for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1)):
                quad_v.append(corner + u * a + v * b)
                quad_t.append(((x + 0.5 + a * (w - 1)) / size, (y + 0.5 + b * (h - 1)) / size))
            # Texels are baked if their centre is covered, so reach half a
            # texel past each outer edge of the patch, keeping the mapping.
            if np.dot(np.cross(u, v), n) < 0:
                quad_v.reverse()
                quad_t.reverse()
            if w > 0:
                seen[0].extend(quad_v)
                seen[1].append(col)
                seen[2].extend(quad_t)
            else:
                buried[0].extend(quad_v)
                buried[1].append(col)
    mesh_object("buried", buried[0], 4, np.array(buried[1]), mat=surface("buried"))
    return mesh_object("shell", seen[0], 4, np.array(seen[1]), seen[2], surface("shell", img))


def cut(corner, u, v, n, windows):
    """The parts of a face (in 0..1 of u and v) left once windows are cut out."""
    parts = [(0.0, 0.0, 1.0, 1.0)]
    lu, lv = np.linalg.norm(u), np.linalg.norm(v)
    for w in windows:
        wn, right, up = window_axes(w)
        c = np.array(w["center"])
        if abs(np.dot(wn, n)) < 0.99:
            continue
        behind = np.dot(c - corner, wn)       # how far the face lies behind the glass
        if behind < -0.02 or behind > 0.25:
            continue
        cu = np.dot(c - corner, u / lu) / lu
        cv = np.dot(c - corner, v / lv) / lv
        hu = abs(np.dot(right, u / lu)) * w["size"][0] * 0.5 + abs(np.dot(up, u / lu)) * w["size"][1] * 0.5
        hv = abs(np.dot(right, v / lv)) * w["size"][0] * 0.5 + abs(np.dot(up, v / lv)) * w["size"][1] * 0.5
        a0, a1, b0, b1 = cu - hu / lu, cu + hu / lu, cv - hv / lv, cv + hv / lv
        left = []
        for (p0, q0, p1, q1) in parts:
            if a1 <= p0 or a0 >= p1 or b1 <= q0 or b0 >= q1:
                left.append((p0, q0, p1, q1))
                continue
            x0, x1, y0, y1 = max(a0, p0), min(a1, p1), max(b0, q0), min(b1, q1)
            for part in ((p0, q0, x0, q1), (x1, q0, p1, q1), (x0, q0, x1, y0), (x0, y1, x1, q1)):
                if part[2] - part[0] > 1e-6 and part[3] - part[1] > 1e-6:
                    left.append(part)
        parts = left
    return parts


def build_solids(folder, day):
    t = np.fromfile(os.path.join(folder, "solid.f32"), np.float32).reshape(-1, 12)
    mid = t[:, :9].reshape(-1, 3, 3).mean(axis=1)
    inside = (mid[:, 0] > -0.02) & (mid[:, 0] < 16.02) & (mid[:, 2] < 14.02) & (mid[:, 1] < 6.35)
    keep = t[inside] if day else t
    mesh_object("still", keep[:, :9].reshape(-1, 3), 3, keep[:, 9:12], mat=surface("still"))


def build_door(folder, door, angle):
    t = np.fromfile(os.path.join(folder, "door.f32"), np.float32).reshape(-1, 12)
    ob = mesh_object("door", t[:, :9].reshape(-1, 3), 3, t[:, 9:12], mat=surface("door"))
    ob.matrix_world = Matrix.Translation(door["hinge"]) @ Matrix.Rotation(door["yaw"] + angle, 4, "Y")


def build_air(folder, grid, img):
    """A speck facing six ways at every open point of the grid, seen by no ray."""
    nx, ny, nz = grid["cells"]
    open_air = np.fromfile(os.path.join(folder, "open.u8"), np.uint8).reshape(nz, ny, nx)
    z, y, x = np.nonzero(open_air)
    at = (np.stack([x, y, z], 1) + 0.5) * grid["cell"] + np.array(grid["origin"])
    count = len(at)
    assert count * 6 <= AIR_W * AIR_H, "light grid does not fit its bake image"
    r = 0.004
    axes = [((1, 0, 0), (0, 1, 0), (0, 0, 1)), ((-1, 0, 0), (0, 0, 1), (0, 1, 0)), ((0, 1, 0), (0, 0, 1), (1, 0, 0)),
            ((0, -1, 0), (1, 0, 0), (0, 0, 1)), ((0, 0, 1), (1, 0, 0), (0, 1, 0)), ((0, 0, -1), (0, 1, 0), (1, 0, 0))]
    verts = np.empty((count, 6, 4, 3), np.float32)
    for k, (n, u, v) in enumerate(axes):
        n, u, v = (np.array(q, float) for q in (n, u, v))
        for c, (a, b) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
            verts[:, k, c] = at + (n + u * a + v * b) * r
    slot = np.arange(count * 6)
    px, py = (slot % AIR_W).astype(float), (slot // AIR_W).astype(float)
    uv = np.empty((count * 6, 4, 2), np.float32)
    for c, (a, b) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv[:, c, 0] = (px + a) / AIR_W
        uv[:, c, 1] = (py + b) / AIR_H
    ob = mesh_object("air", verts.reshape(-1, 3), 4, np.full((count * 6, 3), 0.5), uv.reshape(-1, 2), surface("air", img))
    # Left visible to volume rays only (there are none): Cycles 5.1 skips an
    # object nothing can see, and its bake comes out black.
    for flag in ("visible_camera", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_shadow"):
        setattr(ob, flag, False)
    return ob


# --------------------------------------------------------------------- light

def irradiance_to_watts(level, distance):
    """Lamp power that lights a facing surface as if by an even sky of `level`."""
    return level * math.pi * 4.0 * math.pi * distance * distance


def spot(at, towards, level, distance, half_angle, radius, color, blend=0.25):
    lamp = bpy.data.lights.new("spot", "SPOT")
    lamp.energy = irradiance_to_watts(level, distance)
    lamp.color = color
    lamp.spot_size = half_angle * 2.0
    lamp.spot_blend = blend
    lamp.shadow_soft_size = radius
    ob = bpy.data.objects.new("spot", lamp)
    d = Vector(towards).normalized()
    ob.matrix_world = Matrix.Translation(Vector(at)) @ d.to_track_quat("-Z", "Y").to_matrix().to_4x4()
    bpy.context.scene.collection.objects.link(ob)


def sky_hole(hole):
    """A patch of open sky seen through a hole: `level` is its brightness."""
    lamp = bpy.data.lights.new("hole", "AREA")
    lamp.shape = "RECTANGLE"
    lamp.size, lamp.size_y = hole["size"]
    lamp.energy = hole["level"] * math.pi * hole["size"][0] * hole["size"][1]
    lamp.color = hole["color"]
    ob = bpy.data.objects.new("hole", lamp)
    d = Vector(hole["facing"]).normalized()
    ob.matrix_world = Matrix.Translation(Vector(hole["at"])) @ d.to_track_quat("-Z", "Y").to_matrix().to_4x4()
    bpy.context.scene.collection.objects.link(ob)


def light_day(windows):
    boarded, bare = glow("pane", (0.8, 0.93, 0.86), 1.25), glow("bare", (0.9, 0.96, 0.92), 9.0)
    for w in windows:
        n, right, up = window_axes(w)
        c = np.array(w["center"])
        ob = mesh_object("pane", quad(c - n * 0.004, right, up, *w["size"]), 4, mat=boarded if w.get("boards", True) else bare)
        ob.visible_shadow = False       # the low light from behind passes through
        if w["power"] > 0.0:
            d = np.array(w["dir"])
            reach = 6.0
            spread = math.atan(0.5 * math.hypot(*w["size"]) / reach) * 1.05
            spot(c - d * reach, d, w["power"] * 0.75, reach, spread, 0.07, w["color"], 0.1)
    # The skylight: open sky over broken glazing, and a brighter patch of cloud
    # straight above that makes the pool of light on the lobby floor.
    sky = mesh_object("sky", [(3.0, 6.6, 10.0), (6.0, 6.6, 10.0), (6.0, 6.6, 12.5), (3.0, 6.6, 12.5)], 4, mat=glow("sky", SKY, 2.2))
    sky.visible_shadow = False
    spot((4.1, 16.0, 11.6), (0.045, -1.0, -0.04), 3.2, 16.0, math.atan(2.1 / 9.6), 0.45, SKY, 0.2)
    # A crack in the ward roof and the hole at the end of the upper hall.
    for at, level in (((3.4, 5.95, 2.5), 0.3), ((14.4, 5.95, 6.8), 0.55)):
        spot(at, (0.0, -1.0, 0.0), level, 1.5, math.radians(75), 0.12, (0.72, 0.86, 0.9), 0.6)


def plug(windows):
    """Shut everything but the front door, so only the street gets in."""
    black = bpy.data.materials.new("plug")
    black.use_nodes = True
    for w in windows:
        n, right, up = window_axes(w)
        mesh_object("plug", quad(np.array(w["center"]) - n * 0.1, right, up, w["size"][0] + 0.1, w["size"][1] + 0.1), 4, mat=black)
    for x0, z0, x1, z1 in ((2.9, 9.9, 6.1, 12.6), (6.8, 5.2, 9.0, 7.4)):      # the skylight, the hole in the roof
        mesh_object("plug", [(x0, 6.41, z0), (x1, 6.41, z0), (x1, 6.41, z1), (x0, 6.41, z1)], 4, mat=black)


if __name__ == "__main__":
    main()
