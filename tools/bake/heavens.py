#!/usr/bin/env python3
"""The light of a real sky, traced once for every part of it (extra "heavens"; docs/swarm/HEAVENS.md).

    blender -b --factory-startup -P heavens.py -- SCENE_DIR [--samples 256] [--seconds 45] [--list]

SCENE_DIR is what export_scene.gd wrote. Light adds up, so the game can mix these at any hour:
  side0..4   the sky brighter towards +x -x +y +z -z: brightness max(0, d.side)^2 above the horizon. All five at once are an even white sky.
  ground     everything below the horizon at brightness 1
  sun00..    a sun that gives a white card 1, in one of DIRECTIONS; only what it gives after its first bounce. Where it falls straight
             is left to the game's own lamp and its shadow map.
Leaves h_shell_<layer>.npy (sky and ground only) and h_air_<layer>.npy. Skips what is there and stops after --seconds, so call it until it prints ALL DONE.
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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bake  # noqa: E402

from heavens_dirs import SIDES, directions, layers  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scene")
    ap.add_argument("--samples", type=int, default=256)
    ap.add_argument("--seconds", type=float, default=45.0)
    ap.add_argument("--only")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    start = time.time()
    at = lambda name: os.path.join(args.scene, name)
    todo = [(kind, layer) for layer in layers() for kind in ("air", "shell")
            if not (kind == "shell" and layer.startswith("sun")) and not os.path.exists(at(f"h_{kind}_{layer}.npy"))]
    if args.only:
        todo = [t for t in todo if t[1] in args.only.split(",")]
    if not todo:
        print("ALL DONE")
        return
    info = json.load(open(at("scene.json")))
    sc = setup(args.samples)
    openings = info["openings"]      # Building.sky_holes()
    shell_img, air_img = bake.image("shell", info["atlas"], info["atlas"]), bake.image("air", bake.AIR_W, bake.AIR_H)
    shell = bake.build_shell(args.scene, openings, shell_img, set(info.get("hero", [])))
    hero = sculpted(args.scene, shell_img)
    bake.build_solids(args.scene, True)
    bake.build_door(args.scene, info["door"], 0.0)
    air = bake.build_air(args.scene, info["grid"], air_img)
    for w in openings:
        n, right, up = bake.window_axes(w)
        portal(np.array(w["center"]) - n * 0.1, n, w["size"])
    portal((4.5, 6.62, 11.25), (0, -1, 0), (3.0, 2.5))      # the skylight
    portal((7.9, 6.62, 6.3), (0, -1, 0), (2.0, 2.0))        # the hole in the roof
    sun = lamp(info)
    print(f"scene ready after {time.time() - start:.0f} s, {len(todo)} to trace", flush=True)
    for kind, layer in todo:
        if time.time() - start > args.seconds:
            print("MORE TO DO", flush=True)
            return
        t = time.time()
        light(sc, sun, layer)
        img = shell_img if kind == "shell" else air_img
        sc.cycles.samples = args.samples if kind == "air" else max(args.samples // 4, 16)       # the walls are averaged four to one afterwards
        for ob in ((shell, hero) if kind == "shell" else (air,)):
            if ob is None:
                continue
            bpy.ops.object.select_all(action="DESELECT")
            ob.select_set(True)
            bpy.context.view_layer.objects.active = ob
            bpy.ops.object.bake(type="DIFFUSE", pass_filter={"INDIRECT"} if layer.startswith("sun") else {"DIRECT", "INDIRECT"}, margin=0, use_clear=ob is not hero)
        px = np.empty(img.size[0] * img.size[1] * 4, np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape(img.size[1], img.size[0], 4)[:, :, :3]
        np.save(at(f"h_{kind}_{layer}.tmp.npy"), px.astype(np.float32))
        os.replace(at(f"h_{kind}_{layer}.tmp.npy"), at(f"h_{kind}_{layer}.npy"))
        print(f"{kind} {layer}: {time.time() - t:.0f} s, mean {px.mean():.5f}, max {px.max():.2f}", flush=True)
    print("ALL DONE" if not args.only else "MORE TO DO")


def sculpted(folder, img):
    """The sculpted walls. A corner that two walls share knows only one of the two patches: such a triangle reaches across the whole
    picture and would write its light over other rooms. It still stands in the light's way, but is not written."""
    t = np.fromfile(os.path.join(folder, "hero.f32"), np.float32).reshape(-1, 18)
    if len(t) == 0:
        return None
    size = img.size[0]
    faces = np.fromfile(os.path.join(folder, "shell.f32"), np.float32).reshape(-1, 19)
    owner = np.full((size, size), -1)
    for i, (x, y, w, h) in enumerate(faces[:, 12:16].astype(int)):
        if w > 0:
            owner[max(y - 2, 0):y + h + 2, max(x - 2, 0):x + w + 2] = i
    at = np.clip((t[:, 9:15].reshape(-1, 3, 2) * size).astype(int), 0, size - 1)
    of = owner[at[..., 1], at[..., 0]]
    whole = (of[:, 0] == of[:, 1]) & (of[:, 1] == of[:, 2]) & (of[:, 0] >= 0)
    print(f"sculpted: {len(t)} triangles, {int((~whole).sum())} lie between two patches", flush=True)
    t = t[:, [0, 1, 2, 6, 7, 8, 3, 4, 5, 9, 10, 13, 14, 11, 12, 15, 16, 17]]      # Godot winds the other way round
    rest = t[~whole]
    if len(rest):
        bake.mesh_object("between", rest[:, :9].reshape(-1, 3), 3, rest[:, 15:18], mat=bake.surface("between"))
    t, of = t[whole], of[whole][:, 0]
    # Plaster over laths, tiles over a bed of mortar: where several lie over one spot of the picture the last one written stays, so
    # the one that is seen comes last. What looks away from the room comes first of all.
    p = t[:, :9].reshape(-1, 3, 3).astype(np.float64)
    n = faces[of][:, 9:12]
    high = ((p.mean(axis=1) - faces[of][:, 0:3]) * n).sum(axis=1)
    towards = (np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]) * n).sum(axis=1) > 0.0
    print(f"          {100 * towards.mean():.0f}% of them look into the room", flush=True)
    t = t[np.lexsort((high, towards))]
    return bake.mesh_object("hero", t[:, :9].reshape(-1, 3), 3, t[:, 15:18], t[:, 9:15].reshape(-1, 2), bake.surface("hero", img))


def setup(samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "GPU" if bake.use_gpu() else "CPU"
    print("tracing on", sc.cycles.device, flush=True)
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = sc.cycles.diffuse_bounces = 9
    sc.cycles.sample_clamp_indirect = 8.0
    sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
    world = bpy.data.worlds.new("w")
    sc.world = world
    world.use_nodes = True
    world.cycles.sampling_method = "MANUAL"
    world.cycles.sample_map_resolution = 512
    nt = world.node_tree
    # Brightness by direction: max(0, d.side)^2 above the horizon, or 1 below it.
    way = nt.nodes.new("ShaderNodeTexCoord")
    parts = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(way.outputs["Generated"], parts.inputs[0])

    def calc(op, a, b):
        m = nt.nodes.new("ShaderNodeMath")
        m.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                m.inputs[i].default_value = v
            else:
                nt.links.new(v, m.inputs[i])
        return m

    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.name = "side"
    nt.links.new(way.outputs["Generated"], dot.inputs[0])
    lobe = calc("MULTIPLY", calc("MAXIMUM", dot.outputs["Value"], 0.0).outputs[0], calc("MAXIMUM", dot.outputs["Value"], 0.0).outputs[0])
    above = calc("GREATER_THAN", parts.outputs["Y"], 0.0)
    sky = calc("MULTIPLY", lobe.outputs[0], above.outputs[0])
    sky_part = calc("MULTIPLY", sky.outputs[0], 0.0)
    sky_part.name = "sky"
    low = calc("SUBTRACT", 1.0, above.outputs[0])
    low_part = calc("MULTIPLY", low.outputs[0], 0.0)
    low_part.name = "ground"
    both = calc("ADD", sky_part.outputs[0], low_part.outputs[0])
    nt.links.new(both.outputs[0], nt.nodes["Background"].inputs[1])
    nt.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    return sc


def lamp(info):
    data = bpy.data.lights.new("sun", "SUN")
    data.angle = math.radians(0.53)
    ob = bpy.data.objects.new("sun", data)
    bpy.context.scene.collection.objects.link(ob)
    # The storeroom's ceiling is through to a narrow broken shaft: it sees a quarter of the sky straight above.
    area = bpy.data.lights.new("shaft", "AREA")
    hole = [h for h in info["lights"] if h["at"][1] < 3.2 and h["facing"][1] < -0.9][0]
    area.shape = "RECTANGLE"
    area.size, area.size_y = hole["size"]
    shaft = bpy.data.objects.new("shaft", area)
    shaft.matrix_world = Matrix.Translation(Vector(hole["at"])) @ Vector((0, -1, 0)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    bpy.context.scene.collection.objects.link(shaft)
    return ob, shaft


def portal(at, facing, size):
    data = bpy.data.lights.new("portal", "AREA")
    data.shape = "RECTANGLE"
    data.size, data.size_y = size
    data.cycles.is_portal = True
    ob = bpy.data.objects.new("portal", data)
    ob.matrix_world = Matrix.Translation(Vector(at)) @ Vector(facing).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    bpy.context.scene.collection.objects.link(ob)


def light(sc, lamps, layer):
    sun, shaft = lamps
    nodes = sc.world.node_tree.nodes
    kind = layer[:3]
    nodes["sky"].inputs[1].default_value = 1.0 if kind == "sid" else 0.0
    nodes["ground"].inputs[1].default_value = 1.0 if kind == "gro" else 0.0
    if kind == "sid":
        nodes["side"].inputs[1].default_value = SIDES[int(layer[4:])]
    # Blender counts a sun in watts on a square metre: pi of them make a white card as bright as 1.
    sun.data.energy = math.pi if kind == "sun" else 0.0
    if kind == "sun":
        sun.matrix_world = (-Vector(directions()[int(layer[3:])])).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    shaft.data.energy = 0.25 * math.pi * shaft.data.size * shaft.data.size_y if layer == "side2" else 0.0


if __name__ == "__main__":
    main()
