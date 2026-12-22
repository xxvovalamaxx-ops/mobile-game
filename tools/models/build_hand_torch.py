"""Build the torch and the bare hand that holds it (assets/models/own/hand_torch).

  blender -b --factory-startup -P tools/models/build_hand_torch.py -- \
      --hbm .../human_base_meshes_bundle.blend [--stage pose|full] [--look DIR]

The arm is cut from Blender's CC0 "Human Base Meshes" (GEO-body_male_realistic,
blender.org demo files). Everything else is made here: the torch is a lathe
profile, the fingers are closed round it by a small solver, and the skin and
metal are procedural nodes baked down to 1k maps.

Lengths are metres. While posing we work in the body's own space; at the end
everything is turned so that the torch looks along +Y with the middle of its
lens at the origin, which is -Z in Godot.
"""
import argparse
import heapq
import math
import os
import sys
import tempfile

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

ap = argparse.ArgumentParser()
ap.add_argument("--hbm", required=True)
ap.add_argument("--stage", default="full")
ap.add_argument("--look", default="", help="folder for test renders")
ap.add_argument("--samples", type=int, default=32)
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "models", "own", "hand_torch")
SC = bpy.context.scene
RNG = np.random.default_rng(7)

GRIP = 0.0165           # barrel radius under the fingers
THUMB_AT = 0.060        # how far behind the lens the tip of the thumb rests
SLANT = math.radians(48)        # how far the barrel runs from "across the palm" to "along the fingers"
ROLL = math.radians(38)         # 0: palm faces left, 90: palm faces up
ELBOW = Vector((0.52, -0.69, -0.51))    # where the forearm goes, seen by the player (right, ahead, up)
LENS = Vector((0.166, 0.365, -0.166))   # lens in front of the eye: right, ahead, up. Same numbers in player.gd
TILT = (math.radians(-3.5), math.radians(3))      # the model alone leans a little, so more of the hand shows
HAND_TRIS = 5800


def unit(v):
    return v / np.linalg.norm(v)


def link(ob):
    SC.collection.objects.link(ob)
    return ob


def select(*obs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[-1]


# ---------------------------------------------------------------- the arm

def load_arm():
    with bpy.data.libraries.load(A.hbm) as (_src, dst):
        dst.objects = ["GEO-body_male_realistic"]
    body = link(dst.objects[0])
    body.location = (0, 0, 0)
    out = []
    for level in (1, 3):
        body.modifiers[0].levels = level
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(body.evaluated_get(dg))
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x > -0.22 or v.co.z > 1.01], context="VERTS")
        tip = min(bm.verts, key=lambda v: v.co.x)
        keep, todo = {tip}, [tip]
        while todo:
            v = todo.pop()
            for e in v.link_edges:
                w = e.other_vert(v)
                if w not in keep:
                    keep.add(w)
                    todo.append(w)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v not in keep], context="VERTS")
        bm.to_mesh(me)
        bm.free()
        me.materials.clear()
        for p in me.polygons:
            p.use_smooth = True
        out.append(link(bpy.data.objects.new("arm%d" % level, me)))
    bpy.data.objects.remove(body)
    return out


def pack_uv(me):
    """The body's own unwrap is good; give the hand most of the page."""
    uv = me.uv_layers[0]
    uv.name = "UVMap"
    n = len(uv.data)
    xy = np.empty(n * 2, np.float32)
    uv.data.foreach_get("uv", xy)
    xy = xy.reshape(-1, 2)
    corner_vert = np.empty(n, np.int32)
    me.loops.foreach_get("vertex_index", corner_vert)
    # islands: faces joined through a shared (vertex, uv) corner
    root = list(range(len(me.polygons)))

    def find(i):
        while root[i] != i:
            root[i] = root[root[i]]
            i = root[i]
        return i
    seen = {}
    for p in me.polygons:
        for li in p.loop_indices:
            k = (int(corner_vert[li]), round(float(xy[li, 0]), 4), round(float(xy[li, 1]), 4))
            if k in seen:
                root[find(p.index)] = find(seen[k])
            else:
                seen[k] = p.index
    isles = {}
    for p in me.polygons:
        isles.setdefault(find(p.index), []).extend(p.loop_indices)
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    rows = []
    for loops in isles.values():
        loops = np.array(loops)
        rows.append((float(co[corner_vert[loops]][:, 2].mean()), loops))
    rows.sort(key=lambda r: r[0])
    assert len(rows) == 4, "expected back, palm, wrist and forearm, got %d" % len(rows)
    # the two hands first (lowest in the A pose), the back of the hand is the one facing out (-x)
    hands = sorted(rows[:2], key=lambda r: co[corner_vert[r[1]]][:, 0].mean())
    boxes = [(hands[0][1], 0.01, 0.40, 0.52, 0.59), (hands[1][1], 0.54, 0.45, 0.45, 0.54),
             (rows[2][1], 0.01, 0.02, 0.50, 0.36), (rows[3][1], 0.53, 0.02, 0.45, 0.41)]
    for loops, x, y, w, h in boxes:
        p = xy[loops]
        lo, size = p.min(0), np.ptp(p, 0)
        s = min(w / size[0], h / size[1])
        xy[loops] = (p - lo) * s + np.array([x, y])
    uv.data.foreach_set("uv", xy.ravel())


def geodesic(bm, src):
    d = np.full(len(bm.verts), 1e9)
    d[src] = 0
    heap = [(0.0, src)]
    while heap:
        x, i = heapq.heappop(heap)
        if x > d[i]:
            continue
        v = bm.verts[i]
        for e in v.link_edges:
            j = e.other_vert(v).index
            y = x + e.calc_length()
            if y < d[j] - 1e-9:
                d[j] = y
                heapq.heappush(heap, (y, j))
    return d


# tip (roughly), then how far back along the skin the joints lie, then the length of the first bone
FINGERS = {
    "index": ((-0.4147, -0.1703, 0.7443), 0.027, 0.054, 0.040),
    "middle": ((-0.4300, -0.1446, 0.7208), 0.029, 0.058, 0.044),
    "ring": ((-0.4247, -0.1057, 0.7140), 0.028, 0.057, 0.041),
    "pinky": ((-0.4150, -0.0636, 0.7242), 0.024, 0.045, 0.033),
    "thumb": ((-0.3659, -0.1744, 0.8032), 0.034, 0.062, 0.0),
}
WRIST = np.array([-0.378, -0.070, 0.872])
THUMB_ROOT = np.array([-0.381, -0.103, 0.862])


def find_joints(low):
    bm = bmesh.new()
    bm.from_mesh(low.data)
    bm.verts.ensure_lookup_table()
    co = np.array([v.co for v in bm.verts])
    chains = {}
    for name, (tip, dip, pip, first) in FINGERS.items():
        near = np.argsort(np.linalg.norm(co - np.array(tip), axis=1))[:40]
        inward = WRIST - np.array(tip)
        t = near[np.argmin((co[near] @ unit(inward)))]
        d = geodesic(bm, int(t))

        def ring(s):
            m = np.abs(d - s) < 0.0045
            return co[m].mean(0)
        a, b = ring(dip), ring(pip)
        root = THUMB_ROOT if name == "thumb" else b + unit(ring(pip + 0.017) - b) * first
        chains[name] = [root, b, a, co[t] + unit(a - co[t]) * 0.003]
    bm.free()
    return chains


# ---------------------------------------------------------------- closing the hand

def rot(axis, angle, at):
    m = np.array(Matrix.Rotation(angle, 4, Vector(axis)))
    t = np.eye(4)
    t[:3, 3] = at
    b = np.eye(4)
    b[:3, 3] = -np.asarray(at)
    return t @ m @ b


def put(m, p):
    return m[:3, :3] @ p + m[:3, 3]


def search(cost, start, spread, lo, hi, rounds=3500):
    best = np.clip(np.array(start, float), lo, hi)
    low = cost(best)
    for i in range(rounds):
        k = (1.0 - i / rounds) ** 1.5 + 0.01
        x = np.clip(best + RNG.normal(size=best.size) * spread * k, lo, hi)
        c = cost(x)
        if c < low:
            best, low = x, c
    return best, low


def close_hand(chains, palm):
    """Returns the 4x4 that moves each bone, and the barrel's axis and a point on it."""
    knuckles = [chains[n][0] for n in ("index", "middle", "ring", "pinky")]
    ahead = unit(np.mean(knuckles, axis=0) - WRIST)
    radial = knuckles[0] - knuckles[3]
    radial = unit(radial - ahead * (radial @ ahead))
    facing = np.cross(ahead, radial)
    if facing[0] < 0:           # the palm of a hanging arm faces the body
        facing = -facing
    axis = unit(radial * math.cos(SLANT) + ahead * math.sin(SLANT))
    across = unit(radial * math.sin(SLANT) - ahead * math.cos(SLANT))
    # Seat the barrel in the palm: as deep as the flesh gives.
    through = knuckles[0] + ahead * 0.012
    h = 0.0
    for h in np.arange(0.05, 0.01, -0.0005):
        q = palm - (through + facing * h)
        q = q - np.outer(q @ axis, axis)
        if (GRIP - np.linalg.norm(q, axis=1)).max() > 0.0045:
            break
    through = through + facing * h
    print("barrel sits %.1f mm off the knuckles" % (h * 1000))

    def off(p):
        q = p - through
        return np.linalg.norm(q - axis * (q @ axis))

    moves = {}
    done = []
    fat = {"index": 1.0, "middle": 1.03, "ring": 0.98, "pinky": 0.86}
    for name in ("index", "middle", "ring", "pinky"):
        c = chains[name]
        d = unit(c[3] - c[0])
        bend = unit(np.cross(d, facing))
        size = np.array([0.0120, 0.0108, 0.0100, 0.0094, 0.0090, 0.0083, 0.0075]) * fat[name]

        def pose(x):
            m1 = rot(facing, x[0], c[0]) @ rot(bend, x[1], c[0])
            m2 = m1 @ rot(bend, x[2], c[1])
            m3 = m2 @ rot(bend, x[3], c[2])
            return m1, m2, m3

        def trail(x):
            m1, m2, m3 = pose(x)
            return [put(m1, c[0] * 0.55 + c[1] * 0.45), put(m1, c[0] * 0.2 + c[1] * 0.8), put(m1, c[1]),
                    put(m2, (c[1] + c[2]) / 2), put(m2, c[2]), put(m3, (c[2] + c[3]) / 2), put(m3, c[3])]

        def cost(x):
            pts = trail(x)
            total = 0.0
            for i, p in enumerate(pts):
                gap = (off(p) - GRIP - size[i]) * 1000
                total += (gap * gap * 14 if gap < 0 else gap * gap) * (0.5 if i < 2 else 1.0)
            for other, thick in done:
                for i, p in enumerate(pts):
                    for j, q in enumerate(other):
                        over = (size[i] + thick[j]) * 0.90 - np.linalg.norm(p - q)
                        if over > 0:
                            total += (over * 1000) ** 2 * 3
            total += (x[0] * 6) ** 2 + ((x[3] - x[2] * 0.6) * 6) ** 2 + (min(x[1] - 0.25, 0) * 12) ** 2
            return total
        x, c_ = search(cost, [0, 0.7, 0.9, 0.5], np.array([0.12, 0.4, 0.4, 0.3]),
                       np.array([-0.35, 0.0, 0.62 if name == "index" else 0.05, 0.12]), np.array([0.35, 1.6, 1.85, 1.2]))
        print("%-7s spread %4.0f  bends %4.0f %4.0f %4.0f  cost %.1f  gaps(mm) %s" % (
            (name,) + tuple(np.degrees(x)) + (c_, [round((off(p) - GRIP - s) * 1000, 1) for p, s in zip(trail(x), size)])))
        moves[name] = pose(x)
        done.append((trail(x), size))

    # The thumb lies along the barrel, on the side away from the fingers, pad down.
    c = chains["thumb"]
    d = unit(c[3] - c[1])
    side = unit(np.cross(d, unit(facing * 0.45 + ahead * 0.35 - radial * 0.8)))
    pad = unit(np.cross(side, d))
    size = np.array([0.0115, 0.0108, 0.0105, 0.0100, 0.0082])
    where = unit(across * 0.84 + facing * 0.52)

    def tpose(x):
        m0 = rot((1, 0, 0), x[0], c[0]) @ rot((0, 1, 0), x[1], c[0]) @ rot((0, 0, 1), x[2], c[0])
        m1 = m0 @ rot(side, x[3], c[1])
        return m0, m1, m1 @ rot(side, x[4], c[2])

    def ttrail(x):
        m0, m1, m2 = tpose(x)
        return [put(m0, c[1]), put(m1, (c[1] + c[2]) / 2), put(m1, c[2]), put(m2, (c[2] + c[3]) / 2), put(m2, c[3])]

    def tcost(x):
        pts = ttrail(x)
        total = 0.0
        for i, p in enumerate(pts):
            gap = (off(p) - GRIP - size[i] - (0.004 if i == 0 else 0.0)) * 1000
            total += (gap * gap * 14 if gap < 0 else gap * gap) * (0.3, 1.0, 1.0, 2.0, 5.0)[i]
            for other, thick in done:
                for j, q in enumerate(other):
                    over = (size[i] + thick[j]) * 0.92 - np.linalg.norm(p - q)
                    if over > 0:
                        total += (over * 1000) ** 2 * 3
        tip = tpose(x)[2]
        total += (1 - unit(pts[4] - pts[2]) @ axis) * 900 + (1 - unit(pts[2] - pts[0]) @ axis) * 300
        q = pts[3] - through
        out = unit(q - axis * (q @ axis))
        total += (1 - out @ where) * 900 + (1 + (tip[:3, :3] @ pad) @ out) * 160
        total += (x[:3] @ x[:3]) * 25 + (x[3] ** 2 + x[4] ** 2) * 12
        return total
    x, c_ = search(tcost, [0, 0, 0, 0.2, 0.1], np.array([0.4, 0.4, 0.4, 0.3, 0.3]),
                   np.array([-1.1, -1.1, -1.1, -0.3, -0.25]), np.array([1.1, 1.1, 1.1, 0.9, 0.9]), 9000)
    print("thumb   %s cost %.1f gaps %s along %.2f" % (np.degrees(x).round(), c_,
          [round((off(p) - GRIP - s) * 1000, 1) for p, s in zip(ttrail(x), size)], unit(ttrail(x)[4] - ttrail(x)[2]) @ axis))
    moves["thumb"] = tpose(x)
    q = ttrail(x)[3] - through
    out = unit(q - axis * (q @ axis))
    print("thumb is %.0f degrees from where it should lie, pad faces the barrel %.2f" % (
        math.degrees(math.acos(min(out @ where, 1))), -(tpose(x)[2][:3, :3] @ pad) @ out))
    tip = ttrail(x)[4]
    lens = through + axis * ((tip - through) @ axis + THUMB_AT + 0.004)
    return moves, axis, across, facing, lens


def rig(low, chains):
    arm = bpy.data.armatures.new("rig")
    ob = link(bpy.data.objects.new("rig", arm))
    select(ob)
    bpy.ops.object.mode_set(mode="EDIT")

    def bone(name, a, b, parent=None):
        e = arm.edit_bones.new(name)
        e.head, e.tail = Vector(a), Vector(b)
        if parent:
            e.parent = arm.edit_bones[parent]
    top = np.array([v.co for v in low.data.vertices if v.co.z > 0.99]).mean(0)
    bone("fore", top, WRIST)
    bone("hand", WRIST, WRIST + (chains["middle"][0] - WRIST) * 0.4, "fore")
    for name, c in chains.items():
        root = "hand"
        if name != "thumb":
            root = name + "_0"
            bone(root, WRIST * 0.75 + c[0] * 0.25, c[0], "hand")
        for i in range(3):
            bone("%s_%d" % (name, i + 1), c[i], c[i + 1], root)
            root = "%s_%d" % (name, i + 1)
    bpy.ops.object.mode_set(mode="OBJECT")
    select(low, ob)
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    bare = sum(1 for v in low.data.vertices if not v.groups)
    print("bones", len(arm.bones), "vertices without a bone", bare)
    return ob, top


def pose_rig(ob, moves, wrist_turn):
    for b in ob.pose.bones:
        name, _, i = b.name.partition("_")
        m = np.eye(4)
        if b.name == "fore":
            m = wrist_turn
        elif name in moves and i != "0":
            m = moves[name][int(i) - 1]
        b.matrix = Matrix(m) @ b.bone.matrix_local
        bpy.context.view_layer.update()


# ---------------------------------------------------------------- the torch

# (distance behind the front rim, radius) in mm. Bezel, cooling rings, neck, grip, tail cap.
PROFILE = [(2.4, 23.0), (0.4, 23.6), (0.0, 24.4), (0.0, 26.8), (0.9, 27.8), (6.6, 27.8), (7.3, 26.6), (9.3, 26.6), (10.0, 27.8),
           (13.4, 27.8), (14.1, 26.6), (16.1, 26.6), (16.8, 27.8), (20.2, 27.8), (20.9, 26.6), (22.9, 26.6), (23.6, 27.8), (33.0, 27.5),
           (38.0, 25.8), (45.0, 21.2), (50.0, 18.9), (54.0, 18.2), (54.7, 17.3), (57.0, 17.3), (57.7, 16.9), (62.0, 16.5),
           (158.0, 16.5), (158.6, 15.6), (160.8, 15.6), (161.4, 17.0), (182.0, 17.0), (184.5, 15.6), (185.0, 13.0), (185.0, 0.0)]
SIDES = 36


def lathe(name, profile, sides, uv_rect, turns=1):
    """Spin a profile round +Y (front at y = 0). uv: v along the profile, u round it."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    run = [0.0]
    for a, b in zip(profile, profile[1:]):
        run.append(run[-1] + math.hypot(a[0] - b[0], a[1] - b[1]))
    rings = []
    for s, r in profile:
        if r < 1e-6:
            rings.append([bm.verts.new((0, -s / 1000, 0))])
        else:
            rings.append([bm.verts.new((r / 1000 * math.cos(TAU * i / sides), -s / 1000, r / 1000 * math.sin(TAU * i / sides)))
                          for i in range(sides)])
    x, y, w, h = uv_rect

    def at(k, i):
        u = i / sides * turns
        return (x + w * u, y + h * run[k] / run[-1])
    for k in range(len(rings) - 1):
        a, b = rings[k], rings[k + 1]
        for i in range(sides):
            j = (i + 1) % sides
            if len(b) == 1:
                f, uvs = bm.faces.new((a[i], a[j], b[0])), (at(k, i), at(k, i + 1), at(k + 1, i + 0.5))
            else:
                f, uvs = bm.faces.new((a[i], a[j], b[j], b[i])), (at(k, i), at(k, i + 1), at(k + 1, i + 1), at(k + 1, i))
            f.smooth = True
            for lp, p in zip(f.loops, uvs):
                lp[uvl].uv = p
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    return link(bpy.data.objects.new(name, me))


TAU = math.tau


def build_torch():
    # UV page: grip over the bottom half, head and tail above it, small parts in the strip on top.
    head = [p for p in PROFILE if p[0] <= 62.0]
    grip = [(62.0, 16.5), (105.0, 16.5), (158.0, 16.5)]
    tail = PROFILE[PROFILE.index((158.0, 16.5)):]
    parts = [lathe("head", head, SIDES, (0.005, 0.50, 0.99, 0.30)), lathe("grip", grip, SIDES, (0.005, 0.005, 0.99, 0.485)),
             lathe("tail", tail, SIDES, (0.005, 0.81, 0.99, 0.09))]
    # rubber switch, on the barrel ahead of the thumb
    button = lathe("button", [(0.0, 6.6), (2.2, 6.6), (2.8, 6.0), (2.8, 5.0), (3.6, 4.4), (4.2, 2.4), (4.3, 0.0)], 16,
                   (0.005, 0.91, 0.24, 0.085))
    reflector = lathe("reflector", [(2.4, 23.0), (6.0, 21.5), (12.0, 16.5), (17.0, 9.0), (18.5, 4.5), (16.0, 3.4), (15.0, 0.0)], 18,
                      (0.255, 0.91, 0.24, 0.085))
    lens = lathe("lens", [(1.5, 23.3), (1.0, 14.0), (0.8, 0.0)], 24, (0.0, 0.0, 1.0, 1.0))
    return parts, button, reflector, lens


def join(name, obs):
    select(*obs)
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = name
    return ob


def sharp(ob, deg=32):
    """Split the shading at hard edges so the rings stay crisp."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for e in bm.edges:
        e.smooth = len(e.link_faces) != 2 or e.calc_face_angle(0) < math.radians(deg)
    bm.to_mesh(ob.data)
    bm.free()


# ---------------------------------------------------------------- looking at it

def plain(name, color, rough, metal=0.0, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (1, 0.94, 0.82, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def look(tag, views):
    if not A.look:
        return
    SC.render.engine = "CYCLES"
    SC.cycles.samples = A.samples
    SC.cycles.use_denoising = True
    use_gpu()
    SC.view_settings.view_transform = "AgX"
    w = bpy.data.worlds.new("w") if SC.world is None else SC.world
    SC.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.62, 0.58, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.25
    lamps = []
    for at, power, size in (((-0.6, 1.6, 0.9), 14, 0.8), ((0.9, -0.2, 0.7), 3.5, 0.5)):
        l = bpy.data.lights.new("l", "AREA")
        l.energy, l.size = power, size
        o = link(bpy.data.objects.new("l", l))
        o.location = at
        o.rotation_euler = (Vector((0.15, 0.25, -0.2)) - o.location).to_track_quat("-Z", "Y").to_euler()
        lamps.append(o)
    cam = bpy.data.cameras.new("eye")
    eye = link(bpy.data.objects.new("eye", cam))
    cam.clip_start = 0.05
    SC.camera = eye
    aim = LENS + Vector((0.01, -0.10, -0.01))
    for v in views:
        if v == "game":             # Godot: 72 degrees tall, 16:9, eye at the origin
            SC.render.resolution_x, SC.render.resolution_y = 1280, 720
            cam.sensor_fit, cam.angle = "VERTICAL", math.radians(72)
            eye.matrix_world = Matrix.Rotation(math.pi / 2, 4, "X")
        else:
            SC.render.resolution_x, SC.render.resolution_y = 640, 640
            cam.sensor_fit, cam.angle = "AUTO", math.radians(26)
            d = Vector({"left": (-1, -0.1, 0.15), "top": (0.05, -0.25, 1), "right": (1, 0.1, 0.35), "under": (-0.35, 0.1, -1), "front": (-0.5, 1, 0.2),
                        "thumb": (0.1, -1, 0.75)}[v]).normalized()
            eye.location = aim + d * (0.62 if v != "thumb" else 0.40)
            eye.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        SC.render.filepath = os.path.abspath(os.path.join(A.look, "%s_%s.png" % (tag, v)))
        bpy.ops.render.render(write_still=True)
    for o in lamps + [eye]:
        bpy.data.objects.remove(o)


def use_gpu():
    p = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            p.compute_device_type = kind
            p.get_devices()
            if any(d.type == kind for d in p.devices):
                for d in p.devices:
                    d.use = d.type == kind
                SC.cycles.device = "GPU"
                return
        except TypeError:
            pass


# ---------------------------------------------------------------- putting it together

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
low, high = load_arm()
for o in (low, high):
    pack_uv(o.data)
chains = find_joints(low)
for n, c in chains.items():
    print("%-7s bones mm %s" % (n, [round(float(np.linalg.norm(b - a)) * 1000) for a, b in zip(c, c[1:])]))
bones, elbow = rig(low, chains)
names = [g.name for g in low.vertex_groups]
fixed = np.array([sum(g.weight for g in v.groups if names[g.group] == "hand" or names[g.group].endswith("_0")) > 0.75
                  for v in low.data.vertices])
rest = np.array([v.co for v in low.data.vertices])
moves, axis, across, facing, lens = close_hand(chains, rest[fixed])

# From the body's space to the player's: the barrel ahead, the palm rolled to face left and up.
right_, ahead_, up_ = -facing, axis, np.cross(-facing, axis)
if up_ @ across < 0:
    up_ = -up_
world = np.eye(4)
world[:3, :3] = np.array([right_, ahead_, up_])
print("handedness", round(float(np.linalg.det(world[:3, :3])), 3))
world = np.array(Matrix.Rotation(TILT[1], 4, "Z") @ Matrix.Rotation(TILT[0], 4, "X") @ Matrix.Rotation(ROLL, 4, "Y")) @ world
world[:3, 3] = -(world[:3, :3] @ lens)

# Turn the forearm about the wrist to where the player's elbow is.
want = world[:3, :3].T @ unit(np.array(ELBOW))
have = unit(elbow - WRIST)
q = Vector(have).rotation_difference(Vector(want))
print("wrist bends %.0f degrees" % math.degrees(q.angle))
pose_rig(bones, moves, rot(q.axis, q.angle, WRIST))

mod = low.modifiers[0]
mod.use_deform_preserve_volume = True
cs = low.modifiers.new("smooth", "CORRECTIVE_SMOOTH")
cs.factor, cs.iterations, cs.smooth_type = 0.5, 6, "LENGTH_WEIGHTED"


LEAN = Matrix.Rotation(TILT[1], 4, "Z") @ Matrix.Rotation(TILT[0], 4, "X")


def posed_mesh():
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(low.evaluated_get(dg))
    co = np.array([v.co for v in me.vertices]) @ world[:3, :3].T + world[:3, 3]
    lean = np.array(LEAN)[:3, :3]
    co = co @ lean              # into the barrel's own frame
    # Flesh gives, metal does not: move any skin that ended up in the barrel out to its surface.
    along = -co[:, 1] * 1000
    r = np.linalg.norm(co[:, [0, 2]], axis=1)
    prof = np.array([p for p in PROFILE if p[1] > 0])[3:]
    wall = np.interp(along, prof[:, 0], prof[:, 1], left=0, right=0) / 1000 + 0.0002
    deep = wall - r
    inside = deep > 0
    print("skin inside the metal: %d of %d, deepest %.1f mm" % (inside.sum(), len(co), max(deep.max() * 1000, 0)))
    s = np.where(inside, wall / np.maximum(r, 1e-5), 1.0)
    co[:, 0] *= s
    co[:, 2] *= s
    co = co @ lean.T
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    me.update()
    return me


parts, button, reflector, glass = build_torch()
button.matrix_world = Matrix.Rotation(math.radians(-50), 4, "Y") @ Matrix.Translation((0, -0.072, 0.0147)) @ Matrix.Rotation(-math.pi / 2, 4, "X")
button.data.transform(button.matrix_world)
button.matrix_world = Matrix.Identity(4)
for o in parts + [button, reflector]:
    sharp(o)
if A.stage == "pose":
    hand = link(bpy.data.objects.new("hand", posed_mesh()))
    low.hide_render = high.hide_render = True
    hand.data.materials.append(plain("skin", (0.36, 0.2, 0.14), 0.55))
    dark = plain("metal", (0.03, 0.03, 0.03), 0.4)
    for o in parts + [button, reflector]:
        o.data.materials.append(dark)
    glass.data.materials.append(plain("lens", (1, 1, 1), 0.2, 0, 3))
    for o in [*parts, button, reflector, glass]:
        o.matrix_world = LEAN @ o.matrix_world
    for o in [hand, *parts, button, reflector, glass]:
        o.matrix_world = Matrix.Translation(LENS) @ o.matrix_world
    look("pose", ["game", "left", "top", "right", "under", "thumb"])
    sys.exit(0)


# ---------------------------------------------------------------- surfaces

class Nodes:
    """Small helper so a procedural material reads like arithmetic."""

    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.t = self.mat.node_tree
        self.t.nodes.clear()
        self.out = self.t.nodes.new("ShaderNodeOutputMaterial")

    def new(self, kind, out=0, **inputs):
        n = self.t.nodes.new(kind)
        for k, v in inputs.items():
            if hasattr(n, k) and k not in n.inputs:
                setattr(n, k, v)
            else:
                self.feed(n.inputs[k], v)
        return n.outputs[out]

    def feed(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        else:
            sock.default_value = v

    def m(self, op, a, b=0.0, c=0.0, clamp=False):
        n = self.t.nodes.new("ShaderNodeMath")
        n.operation, n.use_clamp = op, clamp
        for s_, v in zip(n.inputs, (a, b, c)):
            self.feed(s_, v)
        return n.outputs[0]

    def mul(self, a, b):
        return self.m("MULTIPLY", a, b)

    def add(self, a, b):
        return self.m("ADD", a, b)

    def step(self, v, lo, hi):          # smoothstep, also downwards
        n = self.t.nodes.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        for k, x in zip(("Value", "From Min", "From Max", "To Min", "To Max"), (v, min(lo, hi), max(lo, hi), 0.0 if lo < hi else 1.0, 1.0 if lo < hi else 0.0)):
            self.feed(n.inputs[k], x)
        return n.outputs[0]

    def mix(self, f, a, b):
        n = self.t.nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        self.feed(n.inputs[0], f)
        self.feed(n.inputs[6], (*a, 1) if isinstance(a, tuple) else a)
        self.feed(n.inputs[7], (*b, 1) if isinstance(b, tuple) else b)
        return n.outputs[2]

    def noise(self, at, scale, detail=4.0, rough=0.55, warp=0.0):
        n = self.t.nodes.new("ShaderNodeTexNoise")
        for k, v in (("Vector", at), ("Scale", scale), ("Detail", detail), ("Roughness", rough), ("Distortion", warp)):
            self.feed(n.inputs[k], v)
        return n.outputs[0]

    def cells(self, at, scale, feature="F1"):
        n = self.t.nodes.new("ShaderNodeTexVoronoi")
        n.feature = feature
        self.feed(n.inputs["Vector"], at)
        self.feed(n.inputs["Scale"], scale)
        return n.outputs[0]

    def attr(self, name):
        n = self.t.nodes.new("ShaderNodeAttribute")
        n.attribute_name = name
        return n.outputs["Fac"]

    def finish(self, color, rough, metal, height, depth):
        bump = self.t.nodes.new("ShaderNodeBump")
        self.feed(bump.inputs["Height"], height)
        self.feed(bump.inputs["Strength"], 1.0)
        self.feed(bump.inputs["Distance"], depth)
        bs = self.t.nodes.new("ShaderNodeBsdfPrincipled")
        self.feed(bs.inputs["Normal"], bump.outputs[0])
        orm = self.t.nodes.new("ShaderNodeCombineColor")
        for s_, v in zip(orm.inputs, (1.0, rough, metal)):
            self.feed(s_, v)
        self.ways = {}
        for k, src in (("albedo", color), ("orm", orm.outputs[0])):
            e = self.t.nodes.new("ShaderNodeEmission")
            self.feed(e.inputs[0], src)
            self.ways[k] = e.outputs[0]
        self.ways["normal"] = bs.outputs[0]
        self.show("normal")
        return self

    def show(self, what):
        self.t.links.new(self.ways[what], self.out.inputs[0])


def mark_skin(me):
    """Per-vertex marks on the dense arm that the skin material reads."""
    co = np.array([v.co for v in me.vertices])
    nm = np.array([v.normal for v in me.vertices])
    n = len(co)
    nail, tipside, knuckle, along = np.zeros(n), np.full(n, 99.0), np.zeros(n), np.zeros(n)
    soft = lambda v, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
    for name, c in chains.items():
        d = unit(c[3] - c[2])
        if name == "thumb":
            side = unit(np.cross(unit(c[3] - c[1]), unit(facing * 0.45 + ahead_rest * 0.35 - radial_rest * 0.8)))
            back = -unit(np.cross(side, d))
        else:
            back = -unit(facing - d * (facing @ d))
        lat = np.cross(d, back)
        q = co - c[3]
        a = -(q @ d) * 1000                 # mm back from the middle of the fingertip
        w = q @ lat * 1000
        near = (np.linalg.norm(q, axis=1) < 0.03) & (nm @ back > 0.1)
        half, long_ = (6.6, 13.0) if name == "thumb" else (5.2 * (0.86 if name == "pinky" else 1.0), 10.5)
        e = np.sqrt(np.clip(np.abs(w) / half, 0, 9) ** 4 + np.clip(np.abs(a - long_ * 0.42) / (long_ * 0.5), 0, 9) ** 4)
        v = soft(e, 1.08, 0.92) * soft(nm @ back, 0.15, 0.5)
        nail = np.where(near, np.maximum(nail, v), nail)
        tipside = np.where(near, np.minimum(tipside, a), tipside)
        for j, spread in ((0, 9.0), (1, 6.0), (2, 4.5)):
            if name == "thumb" and j == 0:
                continue
            ax = unit(c[j + 1] - c[max(j - 1, 0)]) if j else unit(c[1] - c[0])
            bk = -unit(facing - ax * (facing @ ax)) if name != "thumb" else back
            q = co - c[j]
            t = q @ ax * 1000
            r = np.linalg.norm(q - np.outer(q @ ax, ax), axis=1) * 1000
            v = np.exp(-(t / spread) ** 2) * soft(nm @ bk, 0.0, 0.65) * soft(r, 19, 13)
            along = np.where(v > knuckle, t, along)
            knuckle = np.maximum(knuckle, v)
    back = soft(-(nm @ facing), -0.1, 0.6)
    for k, v in (("nail", nail), ("tipside", tipside), ("knuckle", knuckle), ("along", along), ("back", back)):
        at = me.attributes.new(k, "FLOAT", "POINT")
        at.data.foreach_set("value", v.astype(np.float32))


def skin():
    k = Nodes("skin")
    geo = k.t.nodes.new("ShaderNodeNewGeometry")
    pos, ridge = geo.outputs["Position"], geo.outputs["Pointiness"]
    nail, tipside, knuckle, along, back = (k.attr(n) for n in ("nail", "tipside", "knuckle", "along", "back"))
    blotch = k.noise(pos, 55, 5)
    fine = k.noise(pos, 420, 4, 0.6)
    pores = k.cells(pos, 950)
    lines = k.cells(pos, 620, "DISTANCE_TO_EDGE")
    crease = k.step(ridge, 0.495, 0.455)
    # veins: thin bright paths of a warped noise, only on the back of the hand
    vein = k.m("ABSOLUTE", k.m("SUBTRACT", k.noise(pos, 26, 1.0, 0.4, 0.9), 0.5))
    vein = k.mul(k.mul(k.step(vein, 0.045, 0.0), back), k.m("SUBTRACT", 1.0, k.m("MINIMUM", k.mul(knuckle, 2.0), 1.0)))
    col = k.mix(back, (0.330, 0.140, 0.085), (0.275, 0.124, 0.071))
    col = k.mix(k.step(blotch, 0.35, 0.7), col, (0.205, 0.074, 0.043))
    col = k.mix(k.mul(k.step(fine, 0.5, 0.75), 0.35), col, (0.140, 0.050, 0.028))
    col = k.mix(k.mul(knuckle, 0.6), col, (0.190, 0.054, 0.033))
    col = k.mix(k.mul(vein, 0.22), col, (0.120, 0.080, 0.064))
    # nails: paler, dirt under the free edge and round the cuticle
    ncol = k.mix(k.step(fine, 0.3, 0.8), (0.245, 0.118, 0.072), (0.180, 0.078, 0.046))
    ncol = k.mix(k.mul(k.step(tipside, 1.4, 0.0), 0.5), ncol, (0.05, 0.036, 0.025))
    col = k.mix(nail, col, ncol)
    rim = k.mul(k.mul(nail, k.m("SUBTRACT", 1.0, nail)), 4.0)
    # grime: patches rubbed in, thickest in creases and round the nails
    dirt = k.step(k.add(k.noise(pos, 34, 7, 0.68, 0.6), k.mul(k.noise(pos, 260, 3), 0.25)), 0.56, 0.80)
    dirt = k.m("MAXIMUM", k.mul(dirt, 0.62), k.m("MAXIMUM", k.mul(crease, 0.75), k.mul(rim, 0.8)))
    furrow = k.mul(k.m("SINE", k.add(k.mul(along, 2.6), k.mul(k.noise(pos, 300, 2), 5.0))), knuckle)
    dirt = k.m("MAXIMUM", dirt, k.mul(k.step(furrow, -0.15, -0.8), 0.55))
    col = k.mix(dirt, col, (0.040, 0.026, 0.016))
    rough = k.add(k.add(0.46, k.mul(fine, 0.16)), k.mul(dirt, 0.30))
    rough = k.m("SUBTRACT", rough, k.mul(nail, 0.14))
    skinny = k.m("SUBTRACT", 1.0, nail)
    h = k.add(k.mul(k.mul(k.step(lines, 0.0, 0.25), 0.26), skinny), k.mul(k.mul(pores, 0.25), skinny))
    h = k.add(h, k.mul(furrow, 0.75))
    h = k.add(h, k.add(k.mul(vein, 0.7), k.mul(fine, 0.35)))
    return k.finish(col, rough, 0.0, h, 0.00030)


def metal():
    k = Nodes("metal")
    geo = k.t.nodes.new("ShaderNodeNewGeometry")
    pos = geo.outputs["Position"]
    sep = k.t.nodes.new("ShaderNodeSeparateXYZ")
    k.t.links.new(pos, sep.inputs[0])
    s = k.mul(sep.outputs[1], -1000.0)
    turn = k.m("DIVIDE", k.m("ARCTAN2", sep.outputs[2], sep.outputs[0]), TAU)
    radius = k.mul(k.m("SQRT", k.add(k.mul(sep.outputs[0], sep.outputs[0]), k.mul(sep.outputs[2], sep.outputs[2]))), 1000.0)
    # diamond knurl: two crossing helices, 40 diamonds round
    pitch = GRIP * 1000 * TAU / 40
    along = k.m("DIVIDE", s, pitch)
    a = k.m("PINGPONG", k.add(k.mul(turn, 40.0), along), 0.5)
    b = k.m("PINGPONG", k.m("SUBTRACT", k.mul(turn, 40.0), along), 0.5)
    dia = k.mul(k.m("MINIMUM", a, b), 2.0)
    zone = k.mul(k.mul(k.step(s, 63.0, 63.8), k.step(s, 157.2, 156.4)), k.step(radius, 17.4, 16.8))
    dia = k.step(dia, 0.0, 0.8)
    smooth_ = k.m("SUBTRACT", 1.0, zone)
    patch = k.noise(pos, 48, 6, 0.65, 0.4)
    grain = k.noise(pos, 900, 3)
    # bare edges where rings and rims get knocked
    edge = 0.0
    for e, was, now, nxt in zip(PROFILE[1:-1], PROFILE, PROFILE[1:], PROFILE[2:]):
        convex = (now[0] - was[0]) * (nxt[1] - now[1]) - (now[1] - was[1]) * (nxt[0] - now[0]) < -1e-6
        if convex and e[1] > 13:
            near = k.m("SUBTRACT", 1.0, k.m("DIVIDE", k.m("ABSOLUTE", k.m("SUBTRACT", s, e[0])), 0.55), clamp=True)
            edge = k.m("MAXIMUM", edge, near)
    edge = k.mul(k.mul(edge, k.step(radius, 14.0, 15.0)), k.step(k.add(patch, k.mul(k.m("SUBTRACT", grain, 0.5), 0.9)), 0.44, 0.74))
    tops = k.mul(k.mul(zone, k.step(dia, 0.72, 0.98)), k.step(k.add(patch, k.mul(k.m("SUBTRACT", grain, 0.5), 0.35)), 0.48, 0.72))
    # scratches: two stretched noises, only their thin crests
    scratch = 0.0
    for spin, size in ((0.5, 95.0), (-0.9, 130.0), (1.35, 110.0)):
        mp = k.t.nodes.new("ShaderNodeMapping")
        k.t.links.new(pos, mp.inputs[0])
        mp.inputs["Rotation"].default_value = (spin, spin * 0.7, spin * 1.7)
        mp.inputs["Scale"].default_value = (1.0, 0.06, 1.0)
        n = k.noise(mp.outputs[0], size * 6, 1.0, 0.3)
        scratch = k.m("MAXIMUM", scratch, k.step(n, 0.755, 0.79))
    scratch = k.mul(k.mul(scratch, smooth_), k.step(patch, 0.38, 0.6))
    bare = k.m("MINIMUM", k.add(k.add(k.mul(edge, 0.75), k.mul(tops, 0.6)), k.mul(scratch, 0.4)), 1.0)
    groove = 0.0
    for g in (8.3, 15.1, 21.9, 55.9, 159.7):
        groove = k.m("MAXIMUM", groove, k.step(k.m("ABSOLUTE", k.m("SUBTRACT", s, g)), 1.3, 0.7))
    dust = k.m("MAXIMUM", k.mul(groove, k.step(patch, 0.3, 0.6)), k.mul(k.mul(zone, k.step(dia, 0.35, 0.05)), k.step(patch, 0.35, 0.65)))
    dust = k.m("MAXIMUM", k.mul(dust, 0.8), k.mul(k.step(k.noise(pos, 70, 6, 0.7), 0.55, 0.8), 0.30))
    dust = k.mul(dust, k.m("SUBTRACT", 1.0, bare))
    col = k.mix(k.step(patch, 0.3, 0.7), (0.0125, 0.0125, 0.0135), (0.021, 0.020, 0.020))
    col = k.mix(bare, col, (0.30, 0.29, 0.27))
    col = k.mix(k.mul(dust, 0.7), col, (0.085, 0.068, 0.047))
    inside = k.mul(k.step(s, 1.4, 1.8), k.mul(k.step(radius, 23.4, 22.9), k.step(s, 19.0, 18.0)))
    col = k.mix(inside, col, (0.75, 0.75, 0.72))
    rough = k.add(k.add(0.34, k.mul(patch, 0.14)), k.mul(dust, 0.42))
    rough = k.m("SUBTRACT", rough, k.mul(inside, 0.2))
    metalness = k.m("MAXIMUM", k.mul(bare, 0.9), inside)
    h = k.add(k.mul(k.mul(dia, zone), 1.0), k.add(k.mul(grain, 0.03), k.mul(scratch, -0.12)))
    return k.finish(col, rough, metalness, h, 0.00042)


def rubber():
    k = Nodes("rubber")
    geo = k.t.nodes.new("ShaderNodeNewGeometry")
    n = k.noise(geo.outputs["Position"], 500, 4)
    return k.finish(k.mix(n, (0.018, 0.017, 0.016), (0.045, 0.040, 0.033)), k.add(0.62, k.mul(n, 0.25)), 0.0, n, 0.0001)


# ---------------------------------------------------------------- baking

def image(name, color, size=1024):
    im = bpy.data.images.new(name, size, size, alpha=False, float_buffer=False)
    im.colorspace_settings.name = "sRGB" if color else "Non-Color"
    return im


def target(ob, im):
    """The baker writes to the active image node of every material on the object."""
    for m in ob.data.materials:
        n = m.node_tree.nodes.get("target") or m.node_tree.nodes.new("ShaderNodeTexImage")
        n.name = "target"
        n.image = im
        m.node_tree.nodes.active = n


def bake(kind, samples, **kw):
    SC.render.engine = "CYCLES"
    SC.cycles.samples = samples
    SC.cycles.use_denoising = False
    use_gpu()
    SC.render.bake.margin = 12
    bpy.ops.object.bake(type=kind, **kw)


def pixels(im):
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(-1, 4)


def save(im, kind):
    im.file_format = kind
    im.filepath_raw = os.path.join(TMP, im.name + (".jpg" if kind == "JPEG" else ".png"))
    im.save(quality=94) if kind == "JPEG" else im.save()
    print("map", im.name, im.size[0], os.path.getsize(im.filepath_raw) // 1024, "KB")


def baked_material(name, albedo, normal, orm):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    b = t.nodes["Principled BSDF"]
    for im, how in ((albedo, "a"), (normal, "n"), (orm, "o")):
        n = t.nodes.new("ShaderNodeTexImage")
        n.image = im
        if how == "a":
            t.links.new(n.outputs[0], b.inputs["Base Color"])
        elif how == "n":
            nm = t.nodes.new("ShaderNodeNormalMap")
            t.links.new(n.outputs[0], nm.inputs["Color"])
            t.links.new(nm.outputs[0], b.inputs["Normal"])
        else:                       # red carries the shade; the game's own shader reads it
            sp = t.nodes.new("ShaderNodeSeparateColor")
            t.links.new(n.outputs[0], sp.inputs[0])
            t.links.new(sp.outputs[1], b.inputs["Roughness"])
            t.links.new(sp.outputs[2], b.inputs["Metallic"])
    return m


TMP = A.look or tempfile.mkdtemp()
ahead_rest = unit(np.mean([chains[n][0] for n in ("index", "middle", "ring", "pinky")], axis=0) - WRIST)
radial_rest = chains["index"][0] - chains["pinky"][0]
radial_rest = unit(radial_rest - ahead_rest * (radial_rest @ ahead_rest))
mark_skin(high.data)

# Thin the arm where nobody looks: the forearm and the part of the palm the barrel covers.
low.vertex_groups.new(name="spare")
for v in low.data.vertices:
    p = np.array(v.co)
    d = p - WRIST
    far = float(np.clip((d @ unit(elbow - WRIST) - 0.03) / 0.06, 0, 1))
    palm = 0.6 if fixed[v.index] and np.array(v.normal) @ facing > 0.4 else 0.0
    low.vertex_groups["spare"].add([v.index], max(far * 0.8, palm, 0.15), "REPLACE")
dec = low.modifiers.new("thin", "DECIMATE")
low.data.calc_loop_triangles()
dec.ratio = HAND_TRIS / len(low.data.loop_triangles)
dec.vertex_group, dec.vertex_group_factor = "spare", 1.0
while low.modifiers[0].name != "thin":
    low.modifiers.move(low.modifiers.find("thin"), 0)
select(low)
bpy.ops.object.modifier_apply(modifier="thin")
low.data.calc_loop_triangles()
print("hand triangles", len(low.data.loop_triangles))

# 1. Skin, dense arm onto thin arm, both still flat-handed so no finger sees its neighbour.
sk = skin()
high.data.materials.append(sk.mat)
low.data.materials.append(bpy.data.materials.new("low"))
low.data.materials[0].use_nodes = True
rigmod = [m for m in low.modifiers]
for m in rigmod:
    m.show_render = m.show_viewport = False
for o in SC.objects:
    o.hide_render = o not in (low, high)
maps = {}
for kind, what, how, spp in (("albedo", True, "EMIT", 8), ("orm", False, "EMIT", 8), ("normal", False, "NORMAL", 16)):
    im = maps["hand_" + kind] = image("hand_" + kind, what)
    sk.show(kind)
    target(low, im)
    select(high, low)
    bake(how, spp, use_selected_to_active=True, cage_extrusion=0.003, max_ray_distance=0.008)

# 2. The torch onto itself.
mt, rb = metal(), rubber()
for o in parts + [reflector]:
    o.data.materials.append(mt.mat)
button.data.materials.append(rb.mat)
torch = join("Torch", parts + [button, reflector])
torch.data.calc_loop_triangles()
print("torch triangles", len(torch.data.loop_triangles))
low.hide_render = high.hide_render = True
torch.hide_render = False
for kind, what, how, spp in (("albedo", True, "EMIT", 8), ("orm", False, "EMIT", 8), ("normal", False, "NORMAL", 16)):
    im = maps["torch_" + kind] = image("torch_" + kind, what)
    mt.show(kind)
    rb.show(kind)
    target(torch, im)
    select(torch)
    bake(how, spp)

# 3. Close the hand, then bake how each shades the other.
for m in rigmod:
    m.show_render = m.show_viewport = True
hand = link(bpy.data.objects.new("Hand", posed_mesh()))
hand.data.name = "Hand"
torch.data.transform(LEAN)
glass.data.transform(LEAN)
glass.name = glass.data.name = "Lens"
glass.hide_render = hand.hide_render = False
if SC.world is None:
    SC.world = bpy.data.worlds.new("w")
SC.world.light_settings.distance = 0.045
for ob, key in ((hand, "hand"), (torch, "torch")):
    shade = image(key + "_ao", False)
    target(ob, shade)
    select(ob)
    bake("AO", 96)
    ao = pixels(shade)[:, 0]
    a = pixels(maps[key + "_orm"])
    a[:, 0] = ao * (0.8 if key == "hand" else 0.55)     # held in the dark, so the bright room captures mirror less
    maps[key + "_orm"].pixels.foreach_set(a.ravel())
    # A little of the shade goes into the colour too, so the grip reads as contact under any light.
    c = pixels(maps[key + "_albedo"])
    c[:, :3] *= (0.55 + 0.45 * ao)[:, None]
    maps[key + "_albedo"].pixels.foreach_set(c.ravel())
for n, im in maps.items():
    im.update()
    save(im, "PNG" if n.endswith("normal") else "JPEG")

for ob, key in ((hand, "hand"), (torch, "torch")):
    ob.data.materials.clear()
    ob.data.materials.append(baked_material(key, *(maps[key + "_" + k] for k in ("albedo", "normal", "orm"))))
    for p in ob.data.polygons:
        p.material_index = 0
glass.data.materials.clear()
glass.data.materials.append(plain("lens", (1, 1, 1), 0.2, 0, 3))
for o in (low, high, bones):
    o.hide_render = True
os.makedirs(OUT, exist_ok=True)
select(hand, torch, glass)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "hand_torch.glb"), export_format="GLB", use_selection=True,
                          export_apply=True, export_animations=False, export_skins=False, export_morph=False,
                          export_vertex_color="NONE", export_attributes=False)
print("glb", os.path.getsize(os.path.join(OUT, "hand_torch.glb")) // 1024, "KB")
# The rig lags behind the eye when the player turns. The cut end of the forearm must stay out of sight.
co = np.array([v.co for v in hand.data.vertices])
count = {}
for p in hand.data.polygons:
    for e in p.edge_keys:
        count[e] = count.get(e, 0) + 1
ends = sorted({v for e, c_ in count.items() if c_ == 1 for v in e})
worst, near_ = 0, 9.0
for yaw in range(-28, 29, 7):
    for pitch in range(-16, 17, 8):
        turn = np.array(Matrix.Rotation(math.radians(yaw), 3, "Z") @ Matrix.Rotation(math.radians(pitch), 3, "X"))
        q = co @ turn.T + np.array(LENS)
        tall = math.tan(math.radians(36))
        seen = (q[:, 1] > 0.05) & (np.abs(q[:, 2]) < q[:, 1] * tall) & (np.abs(q[:, 0]) < q[:, 1] * tall * 2.3)
        if seen[ends].any():
            print("  forearm end shows at yaw %d pitch %d" % (yaw, pitch))
            worst += 1
        close = (np.abs(q[:, 2]) < q[:, 1] * tall) & (np.abs(q[:, 0]) < q[:, 1] * tall * 2.3)
        near_ = min(near_, q[close, 1].min())
print("forearm end: %d verts, visible in %d of 45 turns; nearest skin on screen %.3f m" % (len(ends), worst, near_))
for o in (hand, torch, glass):
    o.matrix_world = Matrix.Translation(LENS)
look("full", ["game", "left", "top", "right", "under", "thumb"])
