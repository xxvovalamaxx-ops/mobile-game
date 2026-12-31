#!/usr/bin/env python3
"""What has grown out of the hunter's head, put together: shelves of fungus either
side of a wet cleft (hunter_frills.py), the burst skull, mouth and torn cheeks
(hunter_face.py), a few dry hairs, slime.

    blender -b --factory-startup -P tools/models/hunter_head.py -- WORK_DIR look|bake|export

look    renders the dense sculpt in the light of the owner's picture
bake    paints the 2048 maps, writes WORK_DIR/growth.pkl, renders the phone mesh in them
export  writes hunter_head.glb: near, middle and far, on its own small skeleton

Needs WORK_DIR/body.pkl and level2.npz from build_hunter.py (stage shape). Its own
mesh and maps; the growth on the shoulders and arms wears them too (growth.pkl).
Dense and phone version of a piece are one function of (u, w) and share their flat
coordinates, so the dense one is baked straight into its own place on the sheet; no
rays are cast from one to the other and nothing can miss.

Same space as the body: he faces -Y, Z up, metres.
"""
import os
import pickle
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hunter_kit import *      # noqa: E402,F403
from hunter_kit import _node  # noqa: E402  (underscores do not come with *)
import hunter_face as face    # noqa: E402
import hunter_frills as frills  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:]
WORK = ARGS[0]
STAGE = ARGS[1] if len(ARGS) > 1 else "look"
BODY = pickle.load(open(os.path.join(WORK, "body.pkl"), "rb"))
JOINT, SRC = BODY["T"], BODY["S"]
SHELVES, SMALL = frills.SHELVES, frills.SMALL
jawed = face.jawed
BONES = 12
ASIDE = ["cord", "sinew", "lock"] + [s["name"] for s in SMALL]        # baked here, worn elsewhere
NEAR = dict(r1=53, r2=35, r3=57, r4=41, r5=35, r6=25, r7=35, r8=43, r9=13, l1=47, l2=65, l3=25, l4=51, l5=33, l6=35, s0=13, s1=13, s2=11)     # points along each rim
line = lambda n: np.linspace(0, 1, n)


# ------------------------------------------------------------------ pieces

def grid_low(P, u, w):
    """Triangles and flat coordinates (metres) for a plain grid of points."""
    nu, nv = P.shape[:2]
    du, dv = np.linalg.norm(np.diff(P, axis=0), axis=-1).mean(1), np.linalg.norm(np.diff(P, axis=1), axis=-1).mean(0)
    x, y = np.concatenate([[0], np.cumsum(du)]), np.concatenate([[0], np.cumsum(dv)])
    tris = [t for i in range(nu - 1) for j in range(nv - 1) for t in frills.halves(P, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)))]
    return P, tris, np.stack(np.meshgrid(x, y, indexing="ij"), -1), np.asarray(u, float), np.asarray(w, float)


def pieces():
    """name -> (phone version, dense version, bone, share of the sheet, which way it must face or None if closed)."""
    out = {}
    for s in SHELVES + SMALL:
        share = 0.34 if s in SMALL else 0.82 if s["name"] in ("r5", "r6", "r9", "l5", "l6") else 0.92
        out[s["name"]] = (lambda s=s: frills.low(s, NEAR[s["name"]]), lambda s=s: frills.skin(s, *frills.dense(s), True), "frill_%d" % s["bone"], share, "wound")
    def plain(name, fn, hi, lo, bone, share, towards=None):
        lu, lw = (line(x) if isinstance(x, int) else np.array(x, float) for x in lo)
        out[name] = (lambda: grid_low(fn(lu, lw, False), lu, lw), lambda: fn(line(hi[0]), line(hi[1]), True), bone, share, towards)
    plain("dome", face.dome, (460, 250), (21, 9), "head", 1.0, (0.1, -0.7, 0.7))
    plain("cleft", face.cleft, (380, 460), (13, [0, 0.16, 0.30, 0.38, 0.45, 0.5, 0.55, 0.62, 0.70, 0.84, 1.0]), "head", 0.75, (0, -1, 0.2))
    plain("mask", face.mask, (960, 460), (45, [x / face.REACH for x in (0, 0.11, 0.21, 0.28, 0.35, 0.43, 0.54, 0.66, 0.78, 0.89, 1.0, face.REACH)]), "mask", 1.25, (0, -1, 0))
    for lower in (False, True):
        plain("gum%d" % lower, lambda u, w, f, l=lower: face.gum(l, u, w, f), (240, 60), (15, 7), "jaw" if lower else "head", 0.9)
    plain("tongue", face.tongue, (170, 130), (9, 10), "jaw", 0.8)
    for i, t in enumerate(face.teeth()):
        plain("tooth%d" % i, lambda u, w, f, t=t: face.tooth(t, u, w, f), (56, 44), (7, [0, 0.62, 0.88, 1.0]), "jaw" if t[8] else "head", 1.35)
    plain("cord", face.cord, (420, 90), (13, 8), "head", 0.95)
    plain("sinew", lambda u, w, f: face.cord(u, w, f, True), (420, 90), (13, 8), "head", 1.25)
    plain("lock", face.lock, (90, 160), (2, 5), "head", 0.5, (0, -1, 0))
    return out


def tri_mesh(name, P, tris, towards):
    """A mesh from grid triangles, facing the right way. Corners remember their place in the grid."""
    nu, nv = P.shape[:2]
    used = sorted({c for t in tris for c in t})
    back = {c: i for i, c in enumerate(used)}
    co = np.array([P[c] for c in used])
    F = np.array([[back[c] for c in t] for t in tris])
    grid = np.array(tris).reshape(-1, 3, 2)
    n = np.cross(co[F[:, 1]] - co[F[:, 0]], co[F[:, 2]] - co[F[:, 0]])
    if towards is None:                                          # closed: outwards from its middle line
        mid = np.nanmean(P, axis=1)[grid[:, 0, 0]]
        turn = (n * (co[F].mean(1) - mid)).sum() < 0
    elif isinstance(towards, str):
        turn = False
    else:
        turn = n.sum(0) @ np.array(towards, float) < 0
    if turn:
        F, grid = F[:, ::-1], grid[:, ::-1]
    me = bpy.data.meshes.new(name)
    me.from_pydata(co.tolist(), [], F.tolist())
    ob = show(me, name)
    me.uv_layers.new(name="UVMap")
    return ob, grid.reshape(-1, 2), turn


def low_parts(only=None):
    """name -> dict(ob, grid of every corner, flat, u, w, high, bone)."""
    out = {}
    for name, (lo, hi, bone, share, towards) in pieces().items():
        if only and name not in only:
            continue
        P, tris, flat, u, w = lo()
        ob, corner, turn = tri_mesh(name, P, tris, towards)
        out[name] = dict(ob=ob, corner=corner, flat=flat * share, u=u, w=w, high=hi, bone=bone, towards=towards, turn=turn, P=P)
    return out


def write_uv(part, table):
    c = part["corner"]
    part["ob"].data.uv_layers[0].data.foreach_set("uv", table[c[:, 0], c[:, 1]].astype(np.float32).ravel())


def pack(parts):
    """Every piece on one sheet. Returns the place on the sheet of each grid point."""
    obs = [p["ob"] for p in parts.values()]
    for p in parts.values():
        write_uv(p, p["flat"])
    for o in bpy.data.objects:
        o.select_set(o in obs)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="ADD", margin=0.0028)
    bpy.ops.object.mode_set(mode="OBJECT")
    out = {}
    for name, p in parts.items():
        c, uv = p["corner"], np.empty(len(p["corner"]) * 2)
        p["ob"].data.uv_layers[0].data.foreach_get("uv", uv)
        # packing turned, scaled and moved each island whole: find that move and give it to every grid point
        a = np.concatenate([p["flat"][c[:, 0], c[:, 1]], np.ones((len(c), 1))], 1)
        m = np.linalg.lstsq(a, uv.reshape(-1, 2), rcond=None)[0]
        off = np.abs(a @ m - uv.reshape(-1, 2)).max()
        assert off < 2e-3, (name, off)
        out[name] = np.concatenate([p["flat"], np.ones(p["flat"].shape[:2] + (1,))], -1) @ m
    return out


def dense_object(name, part, table):
    """The dense version, laid on the same place of the sheet."""
    Q, col, rough, thin = part["high"]()
    nu, nv = Q.shape[:2]
    if name in NEAR:
        u, w = frills.dense(next(s for s in SHELVES + SMALL if s["name"] == name))
    else:
        u, w = line(nu), line(nv)
    def read(old, new):
        k = np.clip(np.searchsorted(old, new, side="right") - 1, 0, len(old) - 2)
        return k, np.clip((new - old[k]) / (old[k + 1] - old[k]), 0, 1)
    (i, f), (j, g) = read(part["u"], u), read(part["w"], w)
    f, g = f[:, None, None], g[None, :, None]
    at = lambda a, b: table[a][:, b]
    UV = at(i, j) * (1 - f) * (1 - g) + at(i + 1, j) * f * (1 - g) + at(i, j + 1) * (1 - f) * g + at(i + 1, j + 1) * f * g
    a = np.arange(nu * nv).reshape(nu, nv)
    F = np.stack([a[:-1, :-1], a[1:, :-1], a[1:, 1:], a[:-1, 1:]], -1).reshape(-1, 4)
    # wind it as the phone version is wound
    lo = part["ob"].data
    t = part["corner"][:3]
    d1, d2 = t[1] - t[0], t[2] - t[0]
    if d1[0] * d2[1] - d1[1] * d2[0] < 0:
        F = F[:, ::-1]
    me = bpy.data.meshes.new("high")
    me.vertices.add(len(a.ravel()))
    me.vertices.foreach_set("co", Q.astype(np.float32).ravel())
    me.loops.add(F.size)
    me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", UV.reshape(-1, 2)[F.ravel()].astype(np.float32).ravel())
    ob = show(me, "high")
    for n, v in (("c_r", col[:, 0]), ("c_g", col[:, 1]), ("c_b", col[:, 2]), ("c_rough", rough), ("c_thin", thin)):
        me.attributes.new(n, "FLOAT", "POINT").data.foreach_set("value", np.clip(v, 0.0, 1.0).astype(np.float32))
    return ob


# ------------------------------------------------------------------ maps

def paint_mat(what, im):
    """A material that shows one thing about the dense mesh and bakes into `im`."""
    mat = bpy.data.materials.new("b_" + what)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    A = lambda n: _node(nt, "ShaderNodeAttribute", {"attribute_name": n}).outputs["Fac"]
    if what == "normal":
        nt.links.new(nt.nodes.new("ShaderNodeBsdfDiffuse").outputs[0], out.inputs[0])
    else:
        e, c = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeCombineColor")
        if what == "color":
            for i, n in enumerate(("c_r", "c_g", "c_b")):
                nt.links.new(A(n), c.inputs[i])
        else:
            ao = _node(nt, "ShaderNodeAmbientOcclusion", {"samples": 16})
            ao.inputs["Distance"].default_value = 0.045
            nt.links.new(ao.outputs["AO"], c.inputs[0])
            nt.links.new(A("c_rough"), c.inputs[1])
            nt.links.new(A("c_thin"), c.inputs[2])
        nt.links.new(c.outputs[0], e.inputs[0])
        nt.links.new(e.outputs[0], out.inputs[0])
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = im
    nt.nodes.active = t
    return mat


def bake_growth(parts, table, size=2048):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.use_denoising = False
    ims = {"color": image("g_color", size, fill=(0.20, 0.10, 0.06, 1)), "surface": image("g_surface", size, fill=(1, 0.4, 0.3, 1)), "normal": image("g_object", size)}
    mats = {w: paint_mat(w, im) for w, im in ims.items()}
    lows = [p["ob"] for p in parts.values()]
    def only(ob, shown):
        for o in bpy.data.objects:
            o.hide_render = not (o is ob or o in shown)
            o.select_set(o is ob)
        bpy.context.view_layer.objects.active = ob
    for name, p in parts.items():
        h = dense_object(name, p, table[name])
        for w in ims:
            only(h, [o for o in lows if o is not p["ob"] and o.name not in ASIDE] if w == "surface" else [])
            h.data.materials.clear()
            h.data.materials.append(mats[w])
            sc.cycles.samples = {"color": 4, "normal": 4, "surface": 10}[w]
            bpy.ops.object.bake(type="NORMAL" if w == "normal" else "EMIT", use_selected_to_active=False, margin=7, use_clear=False, normal_space="OBJECT")
        me = h.data
        bpy.data.objects.remove(h)
        bpy.data.meshes.remove(me)
    # the normals once more, now as the phone mesh sees them
    tangent = image("g_normal", size)
    mat = bpy.data.materials.new("turn")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    src = _node(nt, "ShaderNodeTexImage", {"image": ims["normal"], "interpolation": "Closest"})
    nm = _node(nt, "ShaderNodeNormalMap", {"space": "OBJECT"})
    d, out = nt.nodes.new("ShaderNodeBsdfDiffuse"), nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(src.outputs[0], nm.inputs["Color"])
    nt.links.new(nm.outputs[0], d.inputs["Normal"])
    nt.links.new(d.outputs[0], out.inputs[0])
    to = _node(nt, "ShaderNodeTexImage", {"image": tangent})
    nt.nodes.active = to
    sc.cycles.samples = 1
    for ob in lows:
        only(ob, [])
        ob.data.materials.clear()
        ob.data.materials.append(mat)
        bpy.ops.object.bake(type="NORMAL", use_selected_to_active=False, margin=7, use_clear=False, normal_space="TANGENT")
    def rows(im):
        px = np.empty(size * size * 4, np.float32)
        im.pixels.foreach_get(px)
        return px.reshape(size, size, 4)[..., :3]
    color, surface, normal = rows(ims["color"]), rows(ims["surface"]), rows(tangent)
    # no slope steeper than the phone's mesh can carry without going black
    n = normal * 2 - 1
    flat = np.linalg.norm(n[..., :2], axis=-1, keepdims=True)
    n[..., :2] *= np.minimum(1, 0.90 / np.maximum(flat, 1e-6))
    n[..., 2:] = np.sqrt(1 - (n[..., :2] ** 2).sum(-1, keepdims=True))
    normal = n * 0.5 + 0.5
    ao = surface[..., 0]
    for axis in (0, 1, 0, 1):                           # a few rays a point leave hard edges where shelves cross
        ao = sum(np.roll(ao, k, axis) for k in range(-3, 4)) / 7
    surface[..., 0] = ao
    color = color * (v3(0.36, 0.22, 0.20) + v3(0.64, 0.78, 0.80) * smooth(0.0, 0.72, ao)[..., None])
    os.makedirs(OUT, exist_ok=True)
    save_png(os.path.join(OUT, "growth_color.png"), color, True)
    save_png(os.path.join(OUT, "growth_normal.png"), normal, False)
    save_png(os.path.join(OUT, "growth_surface.png"), surface.reshape(size // 2, 2, size // 2, 2, 3).mean((1, 3)), False)           # half size is plenty for this one


def dressed(name, prefix):
    """The baked maps on a plain material, for looking at in Blender."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    b = nt.nodes["Principled BSDF"]
    def tex(part, space):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(OUT, prefix + "_" + part + ".png"), check_existing=True)
        t.image.colorspace_settings.name = space
        return t.outputs[0]
    nt.links.new(tex("color", "sRGB"), b.inputs["Base Color"])
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(tex("surface", "Non-Color"), sep.inputs[0])
    nt.links.new(sep.outputs[1], b.inputs["Roughness"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tex("normal", "Non-Color"), nm.inputs["Color"])
    nt.links.new(nm.outputs[0], b.inputs["Normal"])
    return mat


# ------------------------------------------------------------------ tubes, hair, slime

def tube(path, radii, ns, table, broad=1.0):
    """A cord along a path in the cord's map (`broad` times as wide as thick): points,
    faces, flat coordinates, ring of each point."""
    n = len(path)
    co, faces, uvs, ring = [], [], [], []
    up = unit(np.cross(path[1] - path[0], v3(0.3, 0.2, 1))) if broad == 1 else unit(path[len(path) // 2] - v3(0, -0.02, path[len(path) // 2][2]))
    for i, p in enumerate(path):
        d = unit(path[min(i + 1, n - 1)] - path[max(i - 1, 0)])
        up = unit(up - d * (up @ d))
        side = np.cross(d, up)
        for j in range(ns):
            a = 2 * math.pi * j / ns
            co.append(p + (up * math.cos(a) / broad ** 0.5 + side * math.sin(a) * broad ** 0.5) * radii[i])
            ring.append(i)
    nu, nv = table.shape[:2]
    def at(t, k):
        x, y = t * (nu - 1), k * (nv - 1)
        i, j = min(int(x), nu - 2), min(int(y), nv - 2)
        f, g = x - i, y - j
        return tuple(table[i, j] * (1 - f) * (1 - g) + table[i + 1, j] * f * (1 - g) + table[i, j + 1] * (1 - f) * g + table[i + 1, j + 1] * f * g)
    for i in range(n - 1):
        for j in range(ns):
            k = (j + 1) % ns
            faces.append((i * ns + j, i * ns + k, (i + 1) * ns + k, (i + 1) * ns + j))
            uvs.append([at(i / (n - 1), j / ns), at(i / (n - 1), (j + 1) / ns), at((i + 1) / (n - 1), (j + 1) / ns), at((i + 1) / (n - 1), j / ns)])
    return co, faces, uvs, ring


def object_from(name, co, faces, uvs):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(co, float).reshape(-1, 3).tolist(), [], faces)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array([x for f in uvs for x in f], np.float32).ravel())
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    return show(me, name)


def cords(name, rows, ns, table, broad=1.0):
    """Many tubes as one object that follows the head and the jaw. rows: (path, radii, jaw's share)."""
    co, faces, uvs, w = [], [], [], []
    for path, radii, jaw in rows:
        c, f, u, ring = tube(np.asarray(path), radii, ns, table, broad)
        faces += [tuple(x + len(co) for x in q) for q in f]
        co += c
        uvs += u
        w += [jaw[i] for i in ring]
    ob = object_from(name, co, faces, uvs)
    give_weights(ob, ["head", "jaw"], np.stack([1 - np.array(w), np.array(w)], 1))
    return ob


def strands(table):
    return cords("strands", face.strands(), 6, table["sinew"], 1.5)


def slime(table):
    """Threads from tooth to tooth and off the lowest points of the shelves."""
    rims = []
    for n, at, long, rad in (("r1", 0.22, 0.052, 0.0008), ("r1", 0.40, 0.024, 0.0006), ("r2", 0.30, 0.030, 0.0007), ("r5", 0.30, 0.034, 0.0007), ("l1", 0.40, 0.018, 0.0006), ("l2", 0.28, 0.034, 0.0008), ("l6", 0.34, 0.058, 0.0009), ("l3", 0.30, 0.022, 0.0006)):
        s = next(x for x in SHELVES if x["name"] == n)
        P = frills.skin(s, np.linspace(-1 + 2 * at - 0.12, -1 + 2 * at + 0.12, 9), np.array([1.6]), False)[:, 0]
        rims.append((P[P[:, 2].argmin()], long, rad))
    def on(n, at, w=1.6):
        return frills.skin(next(x for x in SHELVES if x["name"] == n), np.linspace(-1.1 + 2 * at, -0.9 + 2 * at, 9).clip(-1, 1), np.array([w]), False)[4, 0]
    webs = [(on("r3", 0.24), on("r1", 0.42, 0.86), 0.010, 0.0006), (on("l2", 0.20), on("l1", 0.55, 0.80), 0.012, 0.0007), (on("l4", 0.22), on("l2", 0.66, 0.88), 0.014, 0.0005), (on("r4", 0.30), on("r3", 0.70, 0.86), 0.010, 0.0005)]
    return cords("spit", face.threads(rims, webs), 3, table["cord"])


def scalp_hair(uv, body):
    """Thin wisps, most of them at the back and over the ears."""
    tree = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
    r = np.random.default_rng(77)
    co, faces, uvs = [], [], []
    heart = v3(0, 0.010, 1.750)
    for _ in range(34):
        az, el = r.normal(0, 0.95), r.uniform(-0.05, 1.15)                  # 0 = straight back
        d = v3(math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))
        for _ in range(2):
            hit = tree.ray_cast(Vector(heart + unit(d + r.normal(0, 0.05, 3)) * 0.4), Vector(-d))
            if hit[0] is None or hit[0][1] < -0.055:
                continue
            p, n = np.array(hit[0]), np.array(hit[1])
            step, wide, stray = r.uniform(0.008, 0.021), r.uniform(0.0007, 0.0015), r.uniform(0.0015, 0.0170) ** 1.0
            go = unit(v3(r.normal(0, 0.35), 0.25, -1.0))
            base, slot = len(co), r.uniform(0.25, 0.75)
            for k in range(5):
                go = unit(go + r.normal(0, 0.16, 3) + v3(0, 0, -0.25))
                along = unit(go - n * (go @ n))
                side = np.cross(along, n)
                w = wide * (1 - 0.8 * (k / 4) ** 1.5)
                lift = p + n * (0.0004 + stray * (k / 4) ** 1.3)
                co += [lift - side * w, lift + side * w]
                q = tree.find_nearest(Vector(p + along * step))
                p, n = np.array(q[0]), np.array(q[1])
            at = lambda k, x: tuple(uv[0, k] + (uv[1, k] - uv[0, k]) * x)
            for k in range(4):
                faces.append((base + 2 * k, base + 2 * k + 1, base + 2 * k + 3, base + 2 * k + 2))
                uvs.append([at(k, slot - 0.03), at(k, slot + 0.03), at(k + 1, slot + 0.03), at(k + 1, slot - 0.03)])
    print("hair triangles", len(faces) * 2)
    ob = object_from("hair", co, faces, uvs)
    give_weights(ob, ["head", "jaw"], np.tile([1.0, 0.0], (len(co), 1)))
    return ob


# ------------------------------------------------------------------ looking at it

def context_body():
    """His own head and shoulders, without what the growth has replaced."""
    d = np.load(os.path.join(WORK, "level2.npz"))
    me = bpy.data.meshes.new("ctx")
    T = d["T"]
    T = T[~gone_face(d["P"][T].mean(1), d["m_head"][T].mean(1), JOINT["head"], SRC["head"])]
    me.from_pydata(d["P"].tolist(), [], T.tolist())
    ob = show(me, "ctx")
    m = bpy.data.materials.new("ctx")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.20, 0.11, 0.075, 1)
    b.inputs["Roughness"].default_value = 0.45
    me.materials.append(m)
    return ob


def studio(energy=1.0):
    """The light of the owner's picture: a hole in the ceiling, a weak front."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 32
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform, sc.view_settings.look = "AgX", "AgX - Medium High Contrast"
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.022, 0.030, 0.028, 1)
    sc.world = w
    for name, loc, size, power in (("top", (0.15, -0.25, 3.0), 0.45, 46), ("front", (-0.7, -2.0, 2.1), 0.6, 15), ("rim", (0.5, 1.2, 2.6), 0.6, 16)):
        l = bpy.data.lights.new(name, "AREA")
        l.energy, l.size = power * energy, size
        o = bpy.data.objects.new(name, l)
        sc.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (Vector((0, -0.15, 1.75)) - o.location).to_track_quat("-Z", "Y").to_euler()


def shot(name, at, yaw, pitch, wide, w, h, dist=1.4):
    """A picture with some perspective, `wide` metres across where it looks."""
    sc = bpy.context.scene
    cam = bpy.data.objects.get("lens")
    if cam is None:
        cam = bpy.data.objects.new("lens", bpy.data.cameras.new("lens"))
        sc.collection.objects.link(cam)
    sc.camera = cam
    a, p = math.radians(yaw), math.radians(pitch)
    d = Vector((math.sin(a) * math.cos(p), -math.cos(a) * math.cos(p), math.sin(p)))
    cam.location, cam.rotation_euler = Vector(at) + d * dist, (-d).to_track_quat("-Z", "Y").to_euler()
    cam.data.angle, cam.data.clip_start = 2 * math.atan(wide / 2 / dist), 0.01
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = os.path.join(WORK, name + ".png")
    bpy.ops.render.render(write_still=True)


def looks(tag):
    """The owner's close-up at 1.5 times its size (0.48 mm a pixel), his right side, and from his left."""
    shot(tag + "_front", (0.006, -0.2, 1.736), 0, -3, 0.4896, 1020, 930)
    shot(tag + "_side", (0, -0.12, 1.74), -80, 3, 0.46, 700, 700)
    shot(tag + "_three", (0, -0.15, 1.74), 40, 10, 0.46, 700, 700)


def sculpt_mat():
    m = bpy.data.materials.new("sculpt")
    m.use_nodes = True
    nt = m.node_tree
    b, c = nt.nodes["Principled BSDF"], nt.nodes.new("ShaderNodeCombineColor")
    A = lambda n: _node(nt, "ShaderNodeAttribute", {"attribute_name": n}).outputs["Fac"]
    for i, n in enumerate(("c_r", "c_g", "c_b")):
        nt.links.new(A(n), c.inputs[i])
    nt.links.new(c.outputs[0], b.inputs["Base Color"])
    nt.links.new(A("c_rough"), b.inputs["Roughness"])
    b.inputs["Subsurface Weight"].default_value, b.inputs["Subsurface Scale"].default_value = 0.2, 0.005
    return m


def triangles(obs):
    return sum(len(p.vertices) - 2 for o in obs for p in o.data.polygons)


def dress_up(parts, table, mat):
    """The whole phone version in its maps: for looking and for export."""
    for n in list(parts):
        if n in ASIDE:
            bpy.data.objects.remove(parts.pop(n)["ob"])
            continue
        write_uv(parts[n], table[n])
    more = [strands(table), slime(table)]
    ctx = context_body()
    more.append(scalp_hair(table["lock"], ctx))
    for ob in [p["ob"] for p in parts.values()] + more:
        ob.data.materials.clear()
        ob.data.materials.append(mat)
        ob.hide_render = False
    ctx.hide_render = False
    return more, ctx


if __name__ == "__main__":
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    if STAGE == "look":
        parts = low_parts()
        table = {n: p["flat"] for n, p in parts.items()}
        mat = sculpt_mat()
        for n in parts:
            if n not in ASIDE:
                h = dense_object(n, parts[n], table[n])
                h.data.materials.append(mat)
        for p in parts.values():
            bpy.data.objects.remove(p["ob"])
        context_body()
        studio()
        looks("hs")
    if STAGE == "bake":
        parts = low_parts()
        table = pack(parts)
        bake_growth(parts, table)
        small = {}
        for s in SMALL:
            p = parts[s["name"]]
            write_uv(p, table[s["name"]])
            root, A, B, N = s["frame"]
            q = (np.array([v.co for v in p["ob"].data.vertices]) - root) / s["long"]
            uv = np.empty(len(p["corner"]) * 2)
            p["ob"].data.uv_layers[0].data.foreach_get("uv", uv)
            small[s["name"]] = dict(co=np.stack([q @ A, q @ B, q @ N], 1), faces=[tuple(f.vertices) for f in p["ob"].data.polygons], uv=uv.reshape(-1, 3, 2))
        # last, so that a bake that dies leaves the old maps with their old coordinates
        pickle.dump(dict(table=table, small=small), open(os.path.join(WORK, "growth.pkl"), "wb"))
        dress_up(parts, table, dressed("growth", "growth"))
        studio()
        looks("hb")
    if STAGE == "export":
        table = pickle.load(open(os.path.join(WORK, "growth.pkl"), "rb"))["table"]
        turn = Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Translation(-Vector(JOINT["head"]))      # its origin is the head joint
        tm = lambda p: np.array(turn @ Vector(p))
        bones = {"head": (tm(JOINT["head"]), tm(JOINT["head_end"]), None), "jaw": (tm(JOINT["jaw"]), tm(jawed(JOINT["jaw_end"])), "head")}
        for b in range(BONES):
            s = next(x for x in SHELVES if x["bone"] == b)
            root, A, _, _ = frills.frame_of(s)
            bones["frill_%d" % b] = (tm(root - A * 0.012), tm(root + A * s["long"] * 0.8), "head")
        rig = make_armature("Head", bones)
        parts = low_parts()
        growth = bpy.data.materials.new("growth")
        more, ctx = dress_up(parts, table, growth)
        bpy.data.objects.remove(ctx)
        for n, p in parts.items():
            o, bone = p["ob"], p["bone"]
            P = np.array([v.co for v in o.data.vertices])
            if bone.startswith("frill"):             # soft where it leaves the flesh
                s = next(x for x in SHELVES if x["name"] == n)
                k = smooth(0.012, 0.055, np.linalg.norm(P - frills.frame_of(s)[0], axis=1))
            elif bone == "mask":
                bone, k = "jaw", smooth(1.668, 1.600, P[:, 2]) * smooth(-0.045, -0.085, P[:, 1]) * smooth(1.466, 1.520, P[:, 2])           # the throat stays with the neck
            else:
                k = np.full(len(P), float(bone == "jaw"))
                bone = "jaw"
            give_weights(o, ["head", bone], np.stack([1 - k, k], 1))
        obs = [p["ob"] for p in parts.values()] + more
        print("shelves", triangles([parts[s["name"]]["ob"] for s in SHELVES]), "face", triangles([p["ob"] for n, p in parts.items() if n not in NEAR]), "strands, slime, hair", [triangles([o]) for o in more])
        for o in obs:
            o.data.transform(turn)
            if o.name == "spit":
                o.data.materials.clear()
                o.data.materials.append(bpy.data.materials.new("spit"))
        for o in bpy.data.objects:
            o.select_set(o in obs)
        bpy.context.view_layer.objects.active = obs[0]
        bpy.ops.object.join()
        near = obs[0]
        sizes = [near]
        for name, n in (("mid", 2700), ("far", 750)):
            c = near.copy()
            c.data = near.data.copy()
            c.name = c.data.name = "head_" + name
            bpy.context.collection.objects.link(c)
            m = c.modifiers.new("d", "DECIMATE")
            m.ratio = n / triangles([c])
            m.use_collapse_triangulate = True
            for o in bpy.data.objects:
                o.select_set(o is c)
            bpy.context.view_layer.objects.active = c
            bpy.ops.object.modifier_apply(modifier="d")
            sizes.append(c)
        near.name = near.data.name = "head_near"
        for o in sizes:
            o.parent = rig
            o.modifiers.new("rig", "ARMATURE").object = rig
            o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
            print(o.name, "triangles", triangles([o]))
        for o in bpy.data.objects:
            o.select_set(o in sizes or o is rig)
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "hunter_head.glb"), export_format="GLB", use_selection=True, export_yup=True, export_animations=False,
                                  export_skins=True, export_materials="EXPORT", export_vertex_color="NONE", export_tangents=False, export_apply=False)
