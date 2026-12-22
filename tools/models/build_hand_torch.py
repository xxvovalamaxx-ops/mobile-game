"""Build the torch, the bare hand that holds it, and the other hand (assets/models/own/hand_torch).

  blender -b --factory-startup -P tools/models/build_hand_torch.py -- --hbm .../human_base_meshes_bundle.blend [--base CACHE.npz]

The arms are cut from Blender's CC0 "Human Base Meshes" (GEO-body_male_realistic,
blender.org demo files), finest sculpt level. Everything else is made here:
  hand_form.py    skins that sculpt and closes the fingers round the barrel
  hand_skin.py    paints skin, folds, nails, scar, hair and dirt, texel by texel
  torch_metal.py  the torch's outline and its worn paint
This file thins the sculpt to a game mesh, turns the difference into a normal map,
works out how hand and torch shade each other, and writes the GLB.

Metres. The torch looks along +Y with the middle of its lens at the origin, which is -Z in Godot.
"""
import argparse
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hand_skin  # noqa: E402
import torch_metal as tm  # noqa: E402
from hand_form import BONES, FINGERS, WRIST, Hand, between, close_hand, finger, normals, rot, thumb, unit  # noqa: E402
from paint import F, bleed, png, raster, shrink, step, to_srgb  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--hbm", required=True)
ap.add_argument("--base", default="", help="keep the cut-out arm here, so that a second run need not open the big file")
ap.add_argument("--size", type=int, default=2048)
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), "assets", "models", "own", "hand_torch")
SC = bpy.context.scene
T0 = time.time()

GRIP = 0.0165                   # barrel radius under the fingers
BIG = 1.03                      # the base hand is a little small for a torch this size
THUMB_AT = 0.058                # how far behind the lens the tip of the thumb rests
SLANT = math.radians(37)        # how far the barrel runs from "across the palm" to "along the fingers"
ROLL = math.radians(50)         # 0: palm faces left, 90: palm faces up
OVER = (0.60, 0.80)             # which side of the barrel the thumb lies on
SEAT = 0.006                    # how far the palm gives
ELBOW = (0.66, -0.69, -0.22)    # where the forearm goes, seen by the player (right, ahead, up)
LENS = np.array([0.144, 0.365, -0.157])         # lens in front of the eye: right, ahead, up. Same numbers in player.gd
TILT = (math.radians(-2), math.radians(4))      # the model alone leans a little, so more of the hand shows
SWITCH_AT = (76.0, -52.0)       # the switch plate: mm behind the lens, degrees from the top towards the player
HAND_TRIS, LEFT_TRIS = 13000, 7000


def say(*a):
    print("%5.1f" % (time.time() - T0), *a, flush=True)


def link(ob):
    SC.collection.objects.link(ob)
    return ob


def select(*obs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[-1]


# ---------------------------------------------------------------- the arm out of the bundle

def cut_arm():
    with bpy.data.libraries.load(A.hbm) as (_src, dst):
        dst.objects = ["GEO-body_male_realistic"]
    body = link(dst.objects[0])
    body.location = (0, 0, 0)
    out = {}
    for level in (1, 3):
        body.modifiers[0].levels = level
        me = bpy.data.meshes.new_from_object(body.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        co, corner, uv = np.empty(len(me.vertices) * 3, F), np.empty(len(me.loops), np.int32), np.empty(len(me.loops) * 2, F)
        me.vertices.foreach_get("co", co)
        me.loops.foreach_get("vertex_index", corner)
        me.uv_layers[0].data.foreach_get("uv", uv)
        bpy.data.meshes.remove(me)
        co, quads, uv = co.reshape(-1, 3), corner.reshape(-1, 4), uv.reshape(-1, 4, 2)
        keep = ((co[:, 0] < -0.22) & (co[:, 2] < 1.01))[quads].all(1)
        quads, uv = quads[keep], uv[keep]
        lab = np.arange(len(co))
        while True:                         # the piece that holds the fingertips
            new = lab.copy()
            np.minimum.at(new, quads.ravel(), np.repeat(lab[quads].min(1), 4))
            new = new[new]
            if (new == lab).all():
                break
            lab = new
        used = np.unique(quads)
        mine = (lab[quads] == lab[used[np.argmin(co[used, 0])]]).all(1)
        ids, flat = np.unique(quads[mine], return_inverse=True)
        out["co%d" % level], out["q%d" % level], out["uv%d" % level] = co[ids], flat.reshape(-1, 4), uv[mine]
    bpy.data.objects.remove(body)
    return out


# ---------------------------------------------------------------- poses

def hold(hand):
    """The grip, and small changes of it. Returns the poser and the moves of each pose."""
    k = BIG
    moves, at = close_hand(hand, GRIP / k, SLANT, THUMB_AT / k, SEAT, OVER, say=say)
    right, ahead, up = -hand.facing, at["axis"], np.cross(-hand.facing, at["axis"])
    up = up if up @ at["across"] > 0 else -up
    lean = rot((0, 0, 1), TILT[1])[:3, :3] @ rot((1, 0, 0), TILT[0])[:3, :3]
    turn = lean @ rot((0, 1, 0), ROLL)[:3, :3] @ np.array([right, ahead, up])
    fore = between(hand.elbow - WRIST, turn.T @ unit(np.array(ELBOW)), WRIST)
    say("wrist bends", round(math.degrees(math.acos((np.trace(fore[:3, :3]) - 1) / 2))))
    x = at["bends"]

    def pose(more, thumbs=(0, 0, 0, 0, 0)):
        m = {n: finger(hand, n, x[n] + np.radians(more.get(n, (0, 0, 0, 0)))) for n in FINGERS if n != "thumb"}
        m["thumb"] = thumb(hand, x["thumb"] + np.radians(thumbs))
        p = hand.bend(hand.matrices(m, fore))
        return push(hand, (p - at["lens"]) @ turn.T * k, lean)
    same = {n: (0, 3, 4, 4) for n in ("index", "middle", "ring", "pinky")}
    open_ = {"index": (0, -10, -14, -9), "middle": (0, -5, -9, -7), "ring": (0, -3, -6, -5), "pinky": (0, -2, -7, -8)}
    poses = {"Basis": pose({}), "press": pose({}, (0, 0, 0, 4, 13)), "squeeze": pose(same, (0, 0, 0, 2, 5)), "loose": pose(open_, (0, -1, -1, 0, -4))}
    bends = {n: tuple(np.degrees(x[n])[1:]) for n in FINGERS if n != "thumb"}
    bends["thumb"] = (0, *np.degrees(x["thumb"])[3:])
    return poses, bends, lean, turn


def push(hand, p, lean, rounds=14):
    """Flesh gives, metal does not: skin that ended up in the barrel moves out to its surface and takes its neighbours along."""
    prof = np.array([q for q in tm.PROFILE if q[1] > 8])
    q = p @ lean                # into the barrel's own frame
    for turn in range(3):
        r = np.linalg.norm(q[:, [0, 2]], axis=1)
        wall = np.interp(-q[:, 1] * 1000, prof[:, 0], prof[:, 1], left=0, right=0) / 1000 + 0.0001
        d = np.zeros_like(q)
        d[:, [0, 2]] = np.where(wall > r, wall / np.maximum(r, 1e-5) - 1, 0)[:, None] * q[:, [0, 2]]
        q = q + (hand.net.smooth(d, rounds) if turn < 2 else d)
    return q @ lean.T


def free_hand(hand):
    """The other hand, empty: mirrored, palm ahead and down, wrist at the origin. Reaching, closed on something, flat on a door, thrown open."""
    def pose(spread, bends, thumbs, wrist=0.0):
        m = {}
        for i, n in enumerate(("index", "middle", "ring", "pinky")):
            k = 1 + 0.10 * i
            m[n] = finger(hand, n, np.radians([spread * (1.5 - i), *(b * k for b in bends)]))
        m["thumb"] = thumb(hand, np.radians(thumbs))
        side = np.cross(hand.ahead, hand.facing)
        fore = rot(side, math.radians(wrist), WRIST)
        p = hand.bend(hand.matrices(m, fore)) - WRIST
        # mirrored: x towards the thumb is the player's right, fingers ahead, palm down
        return np.stack([p @ hand.radial, p @ hand.ahead, -(p @ hand.facing)], 1) * BIG
    out = {"Basis": pose(2, (14, 20, 12), (0, 8, 8, -4, 8), 0), "grab": pose(0, (42, 52, 30), (0, 26, 30, 4, 22), 0),
           "push": pose(5, (-12, 6, 3), (0, -6, -8, -8, -4), 0), "fling": pose(6, (4, 10, 6), (0, -2, -4, -6, 2), 0)}
    if np.linalg.det(np.stack([hand.radial, hand.ahead, -hand.facing])) < 0:
        return out, True
    return out, False


# ---------------------------------------------------------------- game meshes

def thin(hand, high, uv, want, near, name):
    """Collapse the sculpt to `want` triangles, keeping most where `near` is high. Works flat-handed, so no finger welds to its neighbour."""
    me = bpy.data.meshes.new(name)
    me.from_pydata(hand.co + hand.no * high[:, None], [], hand.q.tolist())
    layer = me.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", uv.astype(F).ravel())
    ob = link(bpy.data.objects.new(name, me))
    g = ob.vertex_groups.new(name="spare")
    spare = np.clip(1 - near, 0.02, 1)
    for level in np.unique((spare * 20).astype(int)):
        g.add(np.nonzero((spare * 20).astype(int) == level)[0].tolist(), max(level / 20, 0.02), "REPLACE")
    d = ob.modifiers.new("thin", "DECIMATE")
    d.ratio, d.vertex_group, d.vertex_group_factor, d.use_collapse_triangulate = want / (2 * len(hand.q)), "spare", 1.0, True
    select(ob)
    bpy.ops.object.modifier_apply(modifier="thin")
    ob.vertex_groups.clear()
    n = len(ob.data.vertices)
    co = np.empty(n * 3)
    ob.data.vertices.foreach_get("co", co)
    # where each kept point lies on the sculpt
    tree = BVHTree.FromPolygons((hand.co + hand.no * high[:, None]).tolist(), hand.tri.tolist())
    tri, w = np.zeros((n, 3), int), np.zeros((n, 3))
    for i, c in enumerate(co.reshape(-1, 3)):
        at, _n, face, _d = tree.find_nearest(Vector(c))
        t = hand.tri[face]
        a, b, c_ = (hand.co[j] + hand.no[j] * high[j] for j in t)
        e1, e2, q = b - a, c_ - a, np.array(at) - a
        g_ = np.array([[e1 @ e1, e1 @ e2], [e1 @ e2, e2 @ e2]])
        s = np.linalg.solve(g_ + np.eye(2) * 1e-14, [e1 @ q, e2 @ q])
        tri[i], w[i] = t, (1 - s.sum(), *s)
    say(name, len(ob.data.polygons), "triangles", n, "points")
    return ob, lambda v: (v[tri] * w[:, :, None]).sum(1)


def shape(ob, hand, take, poses, high, flip=False):
    """Give the thinned mesh its pose, its other poses as blend shapes, and the sculpt's own shading."""
    co = {}
    for k, p in poses.items():
        n = normals(p, hand.tri)
        co[k] = take(p + n * high[:, None])
        if k == "Basis":
            no = unit(take(n))
    me = ob.data
    me.vertices.foreach_set("co", co["Basis"].astype(F).ravel())
    if flip:
        me.flip_normals()
        no = -no
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.update()
    me.normals_split_custom_set_from_vertices(no.astype(F).tolist())
    if len(co) > 1:
        ob.shape_key_add(name="Basis")
        for k, c in co.items():
            if k != "Basis":
                ob.shape_key_add(name=k).data.foreach_set("co", c.astype(F).ravel())
    return ob


def longer(ob, more):
    """Draw the cut end of the forearm further back, so that a reaching hand never shows where it stops."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    rim = [e for e in bm.edges if e.is_boundary]
    at = sum((v.co for e in rim for v in e.verts), Vector()) / (2 * len(rim))
    way = at.normalized() * more            # the wrist is the origin
    new = [g for g in bmesh.ops.extrude_edge_only(bm, edges=rim)["geom"] if isinstance(g, bmesh.types.BMVert)]
    for v in new:
        v.co += way
        for key in bm.verts.layers.shape.values():
            v[key] += way
    bm.to_mesh(ob.data)
    bm.free()


def tangent_page(me, size):
    """What frame the game will shade each texel in."""
    me.calc_tangents(uvmap="UVMap")
    n = len(me.loops)
    get = lambda key, k: (lambda a: (me.loops.foreach_get(key, a), a.reshape(n, k))[1])(np.empty(n * k, F))
    uv = np.empty(n * 2, F)
    me.uv_layers["UVMap"].data.foreach_get("uv", uv)
    v = np.concatenate([get("normal", 3), get("tangent", 3), get("bitangent_sign", 1)], 1)
    me.calc_loop_triangles()
    t = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("loops", t)
    img, seen = raster(uv.reshape(-1, 2)[t.reshape(-1, 3)], v[t.reshape(-1, 3)], size)
    me.free_tangents()
    n_ = unit(img[..., :3])
    t_ = unit(img[..., 3:6] - n_ * (img[..., 3:6] * n_).sum(-1, keepdims=True))
    return n_, t_, np.cross(n_, t_) * np.sign(img[..., 6:7]), seen


# ---------------------------------------------------------------- the torch

def lathe(name, profile, sides, rect, turns=1, smooth=34):
    """Spin a profile (mm) round +Y, front at y = 0. rect: where it lies on the page."""
    prof = np.array(profile, float)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(prof, axis=0).T))])
    x, y, w, h = rect
    co, faces, uv = [], [], []
    for s, r in prof:
        co += [(r * math.cos(a) / 1000, -s / 1000, r * math.sin(a) / 1000) for a in np.arange(sides) * math.tau / sides]
    for k in range(len(prof) - 1):
        for i in range(sides):
            j = (i + 1) % sides
            lap = i * turns // sides            # the page starts again for every lap
            u0, u1 = i / sides * turns - lap, (i + 1) / sides * turns - lap
            v0, v1 = run[k] / run[-1], run[k + 1] / run[-1]
            faces.append((k * sides + i, k * sides + j, (k + 1) * sides + j, (k + 1) * sides + i))
            uv += [(x + w * u0, y + h * v0), (x + w * u1, y + h * v0), (x + w * u1, y + h * v1), (x + w * u0, y + h * v1)]
    return part(name, co, faces, uv, smooth)


def part(name, co, faces, uv, smooth):
    import bmesh
    me = bpy.data.meshes.new(name)
    me.from_pydata(co, [], faces)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(uv, F).ravel())
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-7)
    bm.normal_update()
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        e.smooth = len(e.link_faces) != 2 or e.calc_face_angle(0) < math.radians(smooth)
    bm.to_mesh(me)
    bm.free()
    return link(bpy.data.objects.new(name, me))


def switch():
    """A plate let onto the barrel, with a rubber button in it. Rings of a rounded outline, from the middle out."""
    w, h = tm.PLATE
    rings = [(0.05, 0.05, 0.02, 19.0), (w - 7.4, h - 11.4, 2.2, 18.9), (w - 6.0, h - 10.0, 2.8, 18.45), (w - 5.5, h - 9.5, 3.0, 17.2), (w - 4.7, h - 8.7, 3.2, 17.2),
             (w - 4.3, h - 8.3, 3.3, 17.75), (w - 1.3, h - 1.3, 2.7, 17.75), (w - 0.4, h - 0.4, 3.0, 17.35), (w, h, 3.1, 16.6), (w, h, 3.1, 14.2)]
    n = 28
    co, faces, uv, flat = [], [], [], []
    for a, b, corner, top in rings:
        for i in range(n):
            t = (i + 0.5) / n * math.tau
            cx, cy = a / 2 - corner, b / 2 - corner
            x = math.copysign(max(cx, 0), math.cos(t)) + corner * math.cos(t)
            y = math.copysign(max(cy, 0), math.sin(t)) + corner * math.sin(t)
            flat.append((x, y))
            co.append((x / 1000, -(y + SWITCH_AT[0]) / 1000, (top - 0.4 * x * x / (2 * 16.5)) / 1000))
    ux, uy, uw, uh = tm.SWITCH
    page = lambda p: (ux + uw * (p[0] / (w + 4) + 0.5), uy + uh * (p[1] / (h + 4) + 0.5))
    for k in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            f = (k * n + i, (k + 1) * n + i, (k + 1) * n + j, k * n + j)
            faces.append(f)
            uv += [page(flat[c]) for c in f]
    ob = part("switch", co, faces, uv, 40)
    a = math.radians(SWITCH_AT[1])
    ob.data.transform(__import__("mathutils").Matrix.Rotation(a, 4, "Y"))
    return ob


def face_out(ob, middle=None):
    """All faces away from the barrel's axis (or, for the bowl, towards it)."""
    me = ob.data
    good = 0.0
    for p in me.polygons:
        c = p.center
        out = Vector((c.x, 0, c.z)) if middle is None else Vector(middle) - c
        good += p.normal.dot(out) * p.area
    if good < 0:
        me.flip_normals()
    return ob


def build_torch(lean):
    body = face_out(lathe("body", tm.PROFILE, tm.SIDES, (0, 0, 1, tm.STRIP), tm.TURNS))
    plate = face_out(switch(), None)
    select(plate, body)
    bpy.ops.object.join()
    body = bpy.context.view_layer.objects.active
    bowl = lathe("Lens", [(3.4, 22.3), (6.5, 21.2), (11.0, 18.6), (16.0, 14.4), (20.0, 9.6), (22.5, 5.2), (22.8, 3.6), (19.5, 3.4), (18.8, 2.9), (17.2, 2.7), (15.4, 1.9), (14.8, 0.0)], 28, (tm.BOWL[0] + 0.01, tm.BOWL[1] + 0.004, tm.BOWL[2] - 0.02, tm.BOWL[3] - 0.008), 1, 30)
    bowl.data.name = "Lens"
    face_out(bowl, (0, 0.02, 0))
    glass = lathe("Glass", [(2.9, 22.5), (2.3, 15.0), (2.0, 7.0), (1.9, 0.0)], 28, (0, 0, 1, 1), 1, 60)
    face_out(glass, (0, 1, 0))
    for v in glass.data.vertices:           # a flat page, so that dirt can lie thick at the rim
        pass
    uv = glass.data.uv_layers["UVMap"].data
    for lp in glass.data.loops:
        c = glass.data.vertices[lp.vertex_index].co
        uv[lp.index].uv = (0.5 + c.x / 0.0455, 0.5 + c.z / 0.0455)
    body.name = body.data.name = "Torch"
    from mathutils import Matrix
    m = Matrix(lean.tolist()).to_4x4()
    for o in (body, bowl, glass):
        o.data.transform(m)
        o.data.update()
        say(o.name, sum(len(p.vertices) - 2 for p in o.data.polygons), "triangles")
    return body, bowl, glass


# ---------------------------------------------------------------- shade

def occlusion(hand_ob, torch_ob, size):
    """How each hides the light from the other: on the skin's page, and per corner on the torch (its page is used twice)."""
    SC.render.engine = "CYCLES"
    SC.cycles.device = "CPU"
    SC.render.threads_mode, SC.render.threads = "FIXED", 8
    SC.cycles.samples = 64
    SC.world = bpy.data.worlds.new("w")
    SC.world.light_settings.distance = 0.05
    SC.render.bake.margin = 0
    im = bpy.data.images.new("shade", size, size, float_buffer=True)
    im.colorspace_settings.name = "Non-Color"
    m = bpy.data.materials.new("shade")
    m.use_nodes = True
    n = m.node_tree.nodes.new("ShaderNodeTexImage")
    n.image = im
    m.node_tree.nodes.active = n
    for o in (hand_ob, torch_ob):
        o.data.materials.clear()
        o.data.materials.append(m)
    select(hand_ob)
    bpy.ops.object.bake(type="AO")
    a = np.empty(size * size * 4, F)
    im.pixels.foreach_get(a)
    col = torch_ob.data.color_attributes.new("shade", "BYTE_COLOR", "CORNER")
    torch_ob.data.color_attributes.active_color = col
    select(torch_ob)
    SC.render.bake.target = "VERTEX_COLORS"
    bpy.ops.object.bake(type="AO")
    SC.render.bake.target = "IMAGE_TEXTURES"
    return a.reshape(size, size, 4)[..., 0]


# ---------------------------------------------------------------- all of it

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
if A.base and os.path.exists(A.base):
    base = dict(np.load(A.base))
else:
    base = cut_arm()
    if A.base:
        np.savez(A.base, **base)
hand = Hand(base)
say("arm", len(hand.co), "points")
poses, bends, lean, turn = hold(hand)
posed = poses["Basis"]
pn = normals(posed, hand.tri)
pg = hand_skin.page(hand, posed, pn, A.size)
hand_skin.paint(hand, pg, bends, say)

# The broad part of what was painted (folds, veins) goes into the mesh as well, so outlines have it.
corner = pg["uv"].reshape(-1, 2) * A.size - 0.5
ix, iy = np.clip(np.round(corner).astype(int), 0, A.size - 1).T
on = pg["seen"][iy, ix]
total = np.bincount(hand.q.ravel(), np.where(on, pg["high"][iy, ix], 0), len(hand.co))
high = total / np.maximum(np.bincount(hand.q.ravel(), on, len(hand.co)), 1)
high = np.clip(hand.net.smooth(high, 1), -0.35, 1.0) / 1000

# Spend triangles where the player looks: what faces the eye, the fingers and nails first, the forearm least.
eye = unit(-LENS - posed)
facing = np.clip((pn * eye).sum(1) + 0.35, 0, 1)
arm = (hand.co - WRIST) @ unit(hand.elbow - WRIST)
pl = hand_skin.place(hand, hand.co)
tips = step(pl["s"], 40, 12) * (pl["gap"] < 16)
near = (0.25 + 0.75 * step(facing, 0.0, 0.6)) * (0.45 + 0.55 * tips) * step(arm, 0.10, 0.015) + 0.02
# The page's seams must keep their shape, or the paint does not meet across them.
where = np.round(pg["uv"].reshape(-1, 2) * 1e5).astype(np.int64)
lo, hi = np.full((len(hand.co), 2), 1 << 40), np.full((len(hand.co), 2), -1)
np.minimum.at(lo, hand.q.ravel(), where)
np.maximum.at(hi, hand.q.ravel(), where)
seam = np.where((hi - lo).max(1) > 20, 1.0, 0.0)
near = np.maximum(near, seam * np.where(arm < 0.05, 1.0, 0.55))
ob, take = thin(hand, high, pg["uv"], HAND_TRIS, near, "Hand")
shape(ob, hand, take, poses, high)
left_poses, mirrored = free_hand(hand)
left, take_left = thin(hand, high, pg["uv"], LEFT_TRIS, np.maximum(0.3 + 0.7 * tips, seam * 0.8), "Left")
shape(left, hand, take_left, left_poses, high, mirrored)
longer(left, 0.13)

torch, bowl, glass = build_torch(lean)

# Normal map: the painted sculpt, seen from the thin mesh.
fine = hand_skin.bump(pg)
n_, t_, b_, got = tangent_page(ob.data, A.size)
nor = np.stack([(fine * t_).sum(-1), (fine * b_).sum(-1), (fine * n_).sum(-1)], -1)
ok = pg["seen"] & got & (nor[..., 2] > 0.05)
nor = bleed(np.where(ok[..., None], nor, 0).astype(F), ok, 26)
nor = nor / np.maximum(np.linalg.norm(nor, axis=-1, keepdims=True), 1e-6)
say("normal map")

left.hide_render = glass.hide_render = True          # they are not there when the torch is held
shade = occlusion(ob, torch, A.size // 2)
shade = np.repeat(np.repeat(shade, 2, 0), 2, 1)
for ax in (0, 1):
    shade = (np.roll(shade, 1, ax) + shade * 2 + np.roll(shade, -1, ax)) / 4
hollow = pg["img"][..., 13]
ao = np.clip(shade * (1 - 0.5 * step(hollow, 0.03, 0.22)), 0, 1)
ao = np.where(pg["seen"], ao, 1)
say("shade")
# A little of the shade goes into the colour too, so the grip reads as contact under any light. Skin stays warm in the dark.
skin = bleed(pg["colour"] * (np.array([0.80, 0.72, 0.70], F) + np.array([0.20, 0.28, 0.30], F) * ao[..., None]), pg["seen"], 26)
orm = bleed(np.stack([ao, pg["rough"], pg["thin"]], -1).astype(F), pg["seen"])

os.makedirs(OUT, exist_ok=True)
png(os.path.join(OUT, "skin_albedo.png"), to_srgb(skin))
png(os.path.join(OUT, "skin_normal.png"), nor * 0.5 + 0.5)
png(os.path.join(OUT, "skin_orm.png"), shrink(orm))
alb, tn, to = tm.paint()
png(os.path.join(OUT, "torch_albedo.png"), to_srgb(alb))
png(os.path.join(OUT, "torch_normal.png"), tn * 0.5 + 0.5)
png(os.path.join(OUT, "torch_orm.png"), shrink(to))
say("maps", [(f, os.path.getsize(os.path.join(OUT, f)) // 1024) for f in sorted(os.listdir(OUT)) if f.endswith(".png")])

for o in (ob, left, torch, bowl, glass):
    o.data.materials.clear()
    m = bpy.data.materials.new(o.name.lower())
    o.data.materials.append(m)
select(ob, left, torch, bowl, glass)
glb = os.path.join(OUT, "hand_torch.glb")
bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_apply=False, export_animations=False, export_skins=False,
                          export_morph=True, export_morph_normal=True, export_tangents=True, export_vertex_color="ACTIVE", export_all_vertex_colors=False,
                          export_active_vertex_color_when_no_material=True, export_attributes=False)
say("glb", os.path.getsize(glb) // 1024, "KB")

# The rig lags behind the eye when the player turns. The cut end of the forearm must stay out of sight.
q0 = poses["Basis"]
ends = np.nonzero(hand.co[:, 2] > hand.co[:, 2].max() - 0.004)[0]
worst = 0
for yaw in range(-28, 29, 7):
    for pitch in range(-16, 17, 8):
        q = q0 @ (rot((0, 0, 1), math.radians(yaw)) @ rot((1, 0, 0), math.radians(pitch)))[:3, :3].T + LENS
        tall = math.tan(math.radians(31))
        seen = (q[:, 1] > 0.05) & (np.abs(q[:, 2]) < q[:, 1] * tall) & (np.abs(q[:, 0]) < q[:, 1] * tall * 2.3)
        worst += bool(seen[ends].any())
say("forearm end visible in %d of 45 turns; nearest skin %.3f m ahead" % (worst, (q0 + LENS)[:, 1].min()))
