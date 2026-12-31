"""Everything woven in the bedroom (assets/models/own/bedroom/folds.jpg, *_print.jpg; the cloth itself goes on to bed_still.py).

  blender -b --factory-startup -P tools/models/bed_cloth.py -- [--look DIR]

The big bed was got out of in a hurry and never made; the small one was made with care,
and nobody has slept in it since. The sheets, the quilt and what lies in front of the
wardrobe are real cloth that fell (Blender's cloth solver), so they lie the way it does.
UV is metres on the cloth, UV2 a patch of folds.jpg (r how open, g edges, b where dust lies).
Game axes, floor at y 0, everything where it is in the room.
"""
import argparse
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bed_furniture as F      # noqa: E402
from bed_kit import OUT, fbm, mix, normal, printed, save, srgb, step, wrap      # noqa: E402
from bed_forms import Shape, V, drape, look, reset, thicken, wob      # noqa: E402

rng = np.random.default_rng(1974)
BED = dict(x0=10.17, x1=12.10, z0=1.60, z1=2.94, top=0.545)
COT = dict(x0=10.17, x1=11.69, z0=-0.675, z1=-0.005, top=0.475)


def fell(name, mat, w, d, at, solids, **kw):
    """drape(), but the threads keep their place on the bolt: UV in metres."""
    faces = kw.pop("faces", 3000)
    ob = drape(name, mat, w, d, at, solids, faces=0, **kw)
    me = ob.data
    if "UVMap" not in me.uv_layers and len(me.uv_layers) == 0:
        me.uv_layers.new(name="UVMap")
    lay = me.uv_layers[0]
    lay.name = "metres"
    uv = np.zeros(len(lay.data) * 2, np.float32)
    lay.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2) * np.array([w, d])
    lay.data.foreach_set("uv", uv.astype(np.float32).ravel())
    bpy.context.view_layer.objects.active = ob
    if faces and len(me.polygons) > faces:
        m = ob.modifiers.new("d", 'DECIMATE')
        m.ratio = faces / len(me.polygons)
        bpy.ops.object.modifier_apply(modifier="d")
    return ob


def sheet_ob(name, mats, mat, fn, nu, nv, size, thick=0.0):
    """A param sheet with UV in metres."""
    s = Shape(name, [mat])
    s.sheet(fn, nu, nv, mat, thick)
    ob = s.finish(mats, 70, fix=False)
    me = ob.data
    uv = me.uv_layers.new(name="metres").data
    n = (nu + 1) * (nv + 1)
    for li, loop in enumerate(me.loops):
        k = loop.vertex_index % n
        uv[li].uv = (k // (nv + 1) / nu * size[0], k % (nv + 1) / nv * size[1])
    return ob


def pillow(name, mats, mat, at, w, d, h, turn, seed, dent=(0.0, 0.0, 0.0)):
    """Feathers gone flat, a hollow where a head was."""
    s = Shape(name, [mat])
    c, q = math.cos(turn), math.sin(turn)

    def top(k):
        def fn(u, v):
            x, z = u * 2 - 1, v * 2 - 1
            r = (1 - abs(x) ** 2.6) * (1 - abs(z) ** 2.6)
            y = h * max(r, 0.0) ** 0.42
            y -= dent[2] * math.exp(-(((x - dent[0]) * 1.5) ** 2 + ((z - dent[1]) * 1.3) ** 2) * 2.0) * (1 if k > 0 else 0)
            pull = 1.0 - 0.055 * (1 - abs(x) ** 3) * abs(z) ** 6 - 0.055 * (1 - abs(z) ** 3) * abs(x) ** 6
            crease = 0.007 * wob(x * 0.9, 0.0, z * 0.7, 5.0, seed) * (0.3 + 0.7 * max(abs(x), abs(z)) ** 2)
            px, pz = x * w / 2 * pull, z * d / 2 * pull
            y = y + crease if k > 0 else -h * 0.16 * max(r, 0) ** 0.5
            return (at[0] + px * c - pz * q, at[1] + h * 0.16 + y, at[2] + px * q + pz * c)
        return fn
    s.sheet(lambda u, v: top(1)(u, 1 - v), 26, 20, mat, 0)
    s.sheet(lambda u, v: top(-1)(u, v), 10, 8, mat, 0)
    ob = s.finish(mats, 80, fix=False)
    uv = ob.data.uv_layers.new(name="metres").data
    for li, loop in enumerate(ob.data.loops):
        co = ob.data.vertices[loop.vertex_index].co
        uv[li].uv = (co.x, -co.y)
    return ob


def garment(name, mats, mat, x, z, top, long, wide, deep, seed, sleeves=0.0, waist=0.0, flare=1.0, collar=True):
    """Something on a hanger: the shoulders are the hanger's, the folds are its own. Faces along the rail (z)."""
    s = Shape(name, [mat])
    n = 40
    rows = [0.0, 0.03, 0.08, 0.16, 0.28, 0.42, 0.56, 0.70, 0.84, 1.0]
    rings = []
    r = np.random.default_rng(seed)
    ph = r.uniform(0, 6, 4)
    for t in rows:
        y = top - 0.02 - t * long - (0.0 if t else -0.02)
        half = wide / 2 * (0.24 + 0.76 * min(1.0, (t * long / 0.085)) ** 0.6)
        body = 1.0 - waist * math.exp(-((t * long - 0.40) / 0.12) ** 2) + (flare - 1.0) * max(0.0, t - 0.35)
        d = deep * (0.25 + 0.75 * min(1.0, t * 5)) * (0.8 + 0.35 * t)
        amp = 0.004 + 0.030 * max(0.0, t - 0.10) ** 0.8
        ring = []
        for k in range(n):
            a = math.tau * k / n
            fold = amp * (math.sin(a * 5 + ph[0]) + 0.7 * math.sin(a * 8 + ph[1] + t * 1.5) + 0.4 * math.sin(a * 13 + ph[2]))
            hem = 0.012 * math.sin(a * 3 + ph[3]) * (t > 0.95)
            zz = z + math.cos(a) * d + fold * math.cos(a) * 0.8
            xx = x + math.sin(a) * half * body + fold * math.sin(a) * 0.5
            ring.append(V(xx, y + hem - 0.03 * (abs(math.sin(a)) ** 3) * (t < 0.06), zz))
        rings.append(ring)
    s.loft(rings, mat, False, False)
    if sleeves:
        for q in (-1, 1):
            x0 = x + q * wide / 2 * 0.93
            pts = [(x0 - q * 0.03, top - 0.055, z), (x0 + q * 0.016, top - 0.12, z + 0.005), (x0 + q * 0.018, top - 0.12 - sleeves * 0.5, z + 0.012), (x0 + q * 0.006, top - 0.12 - sleeves, z + 0.03)]
            s.tube(pts, [0.050, 0.052, 0.044, 0.040], mat, 12, 0.62, (1, 0, 0), caps=False)
    if collar:
        ring = [(x + math.sin(a) * wide * 0.13, top - 0.012 - 0.03 * max(0, math.cos(a)), z + math.cos(a) * 0.036) for a in np.linspace(0, math.tau, 15)]
        s.tube(ring, 0.011, mat, 6, caps=False)
    ob = s.finish(mats, 70, fix=False)
    uv = ob.data.uv_layers.new(name="metres").data
    for f in ob.data.polygons:
        for li in f.loop_indices:
            co = ob.data.vertices[ob.data.loops[li].vertex_index].co
            uv[li].uv = ((co.x if abs(f.normal.x) < 0.75 else -co.y) + seed * 0.31, co.z)
    return ob


def rug_print():
    """A machine-woven carpet: borders, a field of small medallions, worn to the warp where people walked."""
    h, w = 1024, 704
    v, u = np.meshgrid((np.arange(h) + 0.5) / h * 2.4, (np.arange(w) + 0.5) / w * 1.65, indexing="ij")
    e = np.minimum(np.minimum(u, 1.65 - u), np.minimum(v, 2.4 - v))
    wine, blue, sand, dark, green = (0.135, 0.030, 0.026), (0.040, 0.050, 0.075), (0.33, 0.26, 0.165), (0.030, 0.022, 0.020), (0.075, 0.080, 0.050)
    knot = lambda q: np.floor(q / 0.006) * 0.006
    ku, kv = knot(np.abs(u - 0.825)), knot(np.abs(v - 1.2))
    a, b = (ku % 0.22) - 0.11, (kv % 0.30) - 0.15
    dia = np.abs(a) / 0.11 + np.abs(b) / 0.15
    col = np.zeros((h, w, 3)) + np.array(wine)
    for lim, c in ((0.86, dark), (0.80, sand), (0.72, blue), (0.46, sand), (0.38, wine), (0.18, green)):
        star = dia + 0.06 * np.sign(np.sin(np.arctan2(b, a) * 8))
        col = np.where((star < lim)[..., None], np.array(c), col)
    bord = np.maximum(ku / 0.825, 0)
    ed = knot(e)
    run = np.where(np.minimum(u, 1.65 - u) < np.minimum(v, 2.4 - v), kv, ku)
    for lo, hi, c in ((0.0, 0.02, dark), (0.02, 0.05, sand), (0.05, 0.20, blue), (0.20, 0.222, sand), (0.222, 0.245, dark)):
        col = np.where(((ed >= lo) & (ed < hi))[..., None], np.array(c), col)
    q = (run % 0.14) - 0.07
    fl = np.hypot(q, ed - 0.125)
    band = (ed >= 0.05) & (ed < 0.20)
    col = np.where((band & (fl < 0.046) & (np.cos(np.arctan2(ed - 0.125, q) * 6) > -0.2))[..., None], np.array(wine) * 1.3, col)
    col = np.where((band & (fl < 0.014))[..., None], np.array(sand), col)
    rows = 0.86 + 0.14 * np.sin(v / 0.006 * math.pi * 2)
    fade = fbm(v, u, 0.6, 0.5, 5, 41)
    col = mix(col, col * 0.55 + 0.30 * np.array((0.20, 0.165, 0.12)), step(fade, 0.35, 0.7))
    walked = np.exp(-(((u - 0.62) / 0.34) ** 2)) * step(fbm(v, u, 0.12, 0.10, 5, 42), 0.35, 0.62)
    col = mix(col, (0.20, 0.165, 0.115), walked * 0.62)
    damp = step(fbm(v, u, 0.5, 0.45, 5, 43) + 0.45 * step(v, 0.5, 0.0), 0.62, 0.74)
    col = mix(col, col * np.array((0.45, 0.42, 0.34)), damp * 0.8)
    col = col * (rows * (0.8 + 0.4 * fbm(v, u, 0.006, 0.006, 2, 44)))[..., None]
    grey = (col @ np.array((0.3, 0.59, 0.11)))[..., None] * np.array((1.12, 1.0, 0.80))
    save("rug_print.jpg", srgb(col * 0.68 + grey * 0.32))


def quilt_print():
    """Big soft roses on a pale ground: the bedspread, the dress on the hanger, the curtain round the stool."""
    ROSE, WINE, LEAF = (0.36, 0.13, 0.11), (0.20, 0.045, 0.045), (0.13, 0.145, 0.085)
    TEA, RUST, OLIVE = (0.40, 0.26, 0.17), (0.25, 0.12, 0.07), (0.17, 0.165, 0.09)
    r = np.random.default_rng(8)
    spots = []
    for _ in range(600):
        p = r.random(2)
        if all(math.hypot(wrap(p[0] - o[0], 1.0), wrap(p[1] - o[1], 1.0)) > 0.17 for o in spots):
            spots.append((float(p[0]), float(p[1]), float(r.uniform(0.030, 0.050)), float(r.uniform(-3, 3))))
    kinds = [(ROSE, WINE, LEAF), (TEA, RUST, OLIVE)]
    save("quilt_print.jpg", srgb(printed(1024, 0.7, (0.42, 0.36, 0.265), [(*p, kinds[int(i % 3 == 1)]) for i, p in enumerate(spots)], 15)))


def weave():
    """Plain weave, seen close: normal only. 4 cm to the repeat."""
    n = 256
    v, u = np.meshgrid((np.arange(n) + 0.5) / n, (np.arange(n) + 0.5) / n, indexing="ij")
    k = 24
    over = np.sign(np.sin(u * math.pi * k) * np.sin(v * math.pi * k))
    warp, weft = np.abs(np.sin(u * math.pi * k)), np.abs(np.sin(v * math.pi * k))
    h = np.where(over > 0, warp * (0.7 + 0.3 * weft), weft * (0.7 + 0.3 * warp))
    slub = np.random.default_rng(3).random((n, 1)) * 0.25 + np.random.default_rng(4).random((1, n)) * 0.25
    save("weave_nor_gl.png", normal((h + slub) * 0.00022, 0.04 / n, 0.04 / n) * 0.5 + 0.5)


def main():
    F.reset()
    weave()
    rug_print()
    quilt_print()
    mats = {}
    for name, col in (("sheet", (0.40, 0.375, 0.31)), ("quilt", (0.38, 0.24, 0.19)), ("spread", (0.42, 0.36, 0.28)), ("net", (0.5, 0.48, 0.42)), ("dress", (0.36, 0.2, 0.17)), ("wool", (0.05, 0.055, 0.065)),
                      ("cream", (0.37, 0.33, 0.25)), ("shirt", (0.20, 0.23, 0.25)), ("rug", (0.12, 0.05, 0.04)), ("stripe", (0.36, 0.34, 0.28))):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*col, 1)
        b.inputs['Roughness'].default_value = 0.95
        mats[name] = m
    obs = []
    B, C = BED, COT
    floor = ((8.0, -0.2, -3.0), (18.0, 0.0, 7.0))
    # The big bed, made that morning: a sheet, and her mother's quilt over it, straight.
    mattress = ((B['x0'], 0.33, B['z0']), (B['x1'], B['top'], B['z1']))
    sheet = fell("sheet", mats["sheet"], 2.02, 1.86, (11.12, 0.62, 2.27), [mattress, floor], frames=45, res=60, faces=2200, squeeze=0.99, grow=0.01, stiff=0.10, seed=3)
    obs.append(sheet)
    over = ((B['x0'], 0.33, B['z0'] - 0.012), (B['x1'], B['top'] + 0.020, B['z1'] + 0.012))      # the sheet lies on the mattress already
    frame = [((10.10, 0.0, 1.55), (12.17, 0.33, 2.99)), ((12.11, 0.0, 1.55), (12.165, 0.70, 2.99)), floor]
    slept = lambda x, y: 0.030 * max(0.0, math.sin(x * 5.0 + 0.8 + y * 1.3)) + 0.022 * math.sin(y * 7 + x * 3)
    quilt = fell("quilt", mats["quilt"], 1.50, 2.16, (11.345, 0.66, 2.27), [over, *frame], frames=80, res=92, faces=6800, squeeze=0.965, turn=0.018, grow=0.012, stiff=0.55, start=slept, seed=5)
    thicken(quilt, 0.015)
    obs.append(quilt)
    # His trousers, over the side since the ironing.
    lies = ((B['x0'], 0.33, B['z0'] - 0.03), (B['x1'], B['top'] + 0.046, B['z1'] + 0.040))
    obs.append(fell("throw", mats["wool"], 0.40, 0.98, (11.66, 0.70, 2.80), [lies, *frame], frames=60, res=44, faces=1500, squeeze=0.97, turn=0.10, stiff=0.35, seed=8))
    obs.append(pillow("pillow_a", mats, "stripe", (10.385, B['top'] + 0.012, 1.95), 0.42, 0.64, 0.135, 0.015, 1.0, (0.0, 0.05, 0.030)))
    obs.append(pillow("pillow_b", mats, "stripe", (10.390, B['top'] + 0.012, 2.61), 0.42, 0.63, 0.130, -0.025, 2.0, (0.05, 0.0, 0.028)))
    # The small bed, made. Hospital corners, a fold turned down.
    small = ((C['x0'], 0.31, C['z0']), (C['x1'], C['top'], C['z1']))
    spread = fell("spread", mats["spread"], 1.36, 1.14, (11.03, 0.535, -0.33), [small, ((10.12, 0.0, C['z0'] - 0.0), (11.74, 0.31, C['z1']))], frames=45, res=60, faces=3000, squeeze=0.99, stiff=0.3, seed=7)
    obs.append(spread)
    fold = lambda u, v: (10.345 + 0.13 * u + 0.004 * math.sin(v * 9), C['top'] + 0.016 + 0.012 * math.sin(math.pi * min(1.0, u * 1.0)) ** 0.5 + 0.002 * wob(u, 0, v * 2, 3, 2), C['z1'] + 0.012 - (C['z1'] - C['z0'] + 0.024) * v)
    obs.append(sheet_ob("turndown", mats, "sheet", fold, 8, 18, (0.14, 0.72)))
    obs.append(pillow("pillow_c", mats, "sheet", (10.285, C['top'] + 0.006, -0.34), 0.27, 0.50, 0.085, 0.0, 3.0))
    # In the wardrobe (built where it used to stand; bed_still.py takes it to its wall).
    rail = 1.585
    for name, mat, z, long, wide, deep, seed, sl, waist, flare in (("coat", "wool", 0.415, 1.08, 0.47, 0.060, 11, 0.55, 0.05, 1.10), ("frock", "dress", 0.555, 1.02, 0.42, 0.045, 12, 0.14, 0.28, 1.55),
                                                            ("blouse", "cream", 0.665, 0.66, 0.41, 0.036, 13, 0.50, 0.06, 1.05)):
        obs.append(garment(name, mats, mat, 15.60, z, rail, long, wide, deep, seed, sl, waist, flare))
    # A tablecloth over the sewing cabinet, more to one side than she would have left it.
    (kx0, kx1), (kz0, kz1) = F.KX, F.KZ
    top = [((kx0 - 0.012, 0.0, kz0 - 0.010), (kx1 + 0.012, F.KH, kz1 + 0.012)), floor]
    obs.append(fell("cloth", mats["cream"], 0.74, 0.66, (15.43, F.KH + 0.06, -0.42), top, frames=60, res=52, faces=2000, squeeze=0.97, turn=0.12, stiff=0.10, seed=24))
    # The ironing, on the quilt; and what is in the open drawer. Each thing is folded in three.
    r = np.random.default_rng(77)
    FOLD = [(0.0, 0.012), (0.16, 0.002), (0.33, 0.008), (0.50, 0.001), (0.66, 0.008), (0.84, 0.002), (1.0, 0.014)]
    def one(s, x0, x1, z0, z1, y, h, mat, k):
        """A folded cloth: soft corners, three thicknesses to be seen at its edge, a top that is not flat."""
        cx, cz, hx, hz = (x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) / 2, (z1 - z0) / 2
        n, rings = 22, []
        slump = r.uniform(0.004, 0.010)
        def ring(at, inset, much=1.0, up=0.0):
            out = []
            for i in range(n):
                a = -math.tau * i / n
                c, d = math.cos(a), math.sin(a)
                ex, ez = math.copysign(abs(c) ** 0.24, c), math.copysign(abs(d) ** 0.24, d)
                x = cx + ex * (hx - inset + 0.007 * wob(c * 2, k * 3.1, d * 2, 1.4, 5)) * much
                z = cz + ez * (hz - inset + 0.007 * wob(c * 2, k * 1.7 + 9, d * 2, 1.4, 6)) * much
                corner = abs(ex * ez) ** 3 * much
                out.append(V(x, y + h * at - slump * corner * at + up * wob(x, k * 2.3, z, 11, 7), z))
            return out
        for at, inset in FOLD:
            rings.append(ring(at, inset))
        for much, dome in ((0.80, 0.07), (0.48, 0.12), (0.16, 0.10)):
            rings.append(ring(1.0 + dome, 0.014, much, 0.004))
        s.loft(rings, mat, False, True)
    def folded(name, stacks, kinds):
        s = Shape(name, sorted(set(kinds)))
        n = 0
        for x0, x1, z0, z1, y, many in stacks:
            for k in range(many):
                e = r.uniform(-0.016, 0.016, 4)
                h = r.uniform(0.030, 0.041)
                one(s, x0 + e[0], x1 + e[1], z0 + e[2], z1 + e[3], y, h, kinds[n % len(kinds)], n)
                n += 1
                y += h * 0.97
        ob = s.finish(mats, 50)
        uv = ob.data.uv_layers.new(name="metres").data
        for f in ob.data.polygons:
            for li in f.loop_indices:
                co = ob.data.vertices[ob.data.loops[li].vertex_index].co
                uv[li].uv = (co.x + co.z, -co.y + co.z * 0.3)
        return ob
    lay = B['top'] + 0.050
    obs.append(folded("laundry", [(11.50, 11.78, 2.20, 2.55, lay, 5)], ["shirt", "stripe", "sheet", "cream", "sheet"]))
    obs.append(folded("folded_in", [(0.055, 0.345, -39.60, -39.34, 0.022, 3), (-0.40, -0.09, -39.61, -39.33, 0.022, 4)], ["shirt", "cream", "wool", "stripe", "sheet", "dress"]))
    # Folded linen on the wardrobe's shelves.
    pile_ = Shape("linen", ["sheet", "cream", "stripe"])
    r = np.random.default_rng(31)
    for y, many in ((0.536, 5), (0.916, 3), (1.296, 2)):
        for k in range(many):
            dz, dx = r.uniform(-0.015, 0.015), r.uniform(-0.01, 0.02)
            # Each lies on the last with no air between, its fold to the front, not quite square.
            pile_.box((15.42 + dx * 1.6, y + 0.040 * k - 0.004, 1.29 + 1.8 * dz + 0.02 * (k % 2)), (15.78 + dx, y + 0.040 * k + 0.041, 1.75 + dz - 0.03 * (k % 3)), ["sheet", "stripe", "cream", "sheet"][k % 4], 0.0195)
    pile_.warp(lambda x, y, z: (x + 0.004 * wob(x, y, z, 9, 1), y + 0.011 * wob(x, 0, z, 6, 2) * min(1.0, max(0.0, (y - 0.0))), z + 0.004 * wob(x, y, z, 9, 3)))
    ob = pile_.finish(mats, 50)
    uv = ob.data.uv_layers.new(name="metres").data
    for f in ob.data.polygons:
        for li in f.loop_indices:
            co = ob.data.vertices[ob.data.loops[li].vertex_index].co
            uv[li].uv = (co.x + co.z, -co.y + co.z * 0.3)
    obs.append(ob)
    # The carpet, with the one ruck in it that always came back.
    def rug(u, v):
        x, z = 12.55 + 1.65 * u, 3.05 - 2.4 * v
        y = 0.007 + 0.010 * max(0.0, wob(u * 1.5, 0, v * 2, 2.0, 6)) + 0.016 * math.exp(-((v - 0.62 + 0.12 * u) / 0.022) ** 2) * (0.4 + 0.6 * math.sin(u * 2.6))
        k = 0.0
        if k > 0:
            a = min(k * 1.9, 2.7)
            y += 0.030 * (1 - math.cos(a))
            x -= 0.055 * k * k * 0.9
            z -= 0.050 * k * k * 0.9
        return (x + 0.012 * math.sin(v * 5), y, z + 0.012 * math.sin(u * 4))
    obs.append(sheet_ob("rug", mats, "rug", rug, 34, 48, (1.0, 1.0)))
    for o in obs:
        if o.data.uv_layers.active is None or "metres" not in o.data.uv_layers:
            print("no metres on", o.name)
    # Stand-ins for the furniture, so the folds know what they lie on.
    stands = [q.finish({m: bpy.data.materials.new(m) for m in F.MATS}, 35) for q in (F.big_bed(), F.small_bed(), F.wardrobe(), F.cabinet())]
    F.ground()
    F.atlas(obs, {"rug": 0.35, "sheet": 0.7, "laundry": 1.2, "folded_in": 1.1, "linen": 0.7, "coat": 0.8, "blouse": 0.8}, 0.002)
    bake_folds(obs, stands)
    F.export(obs, os.path.join(F.WORK, "bed_cloth.glb"))
    if A.look:
        for s in stands:
            s.data.materials.clear()
            m = bpy.data.materials.new("w")
            m.use_nodes = True
            m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.08, 0.04, 0.02, 1)
            s.data.materials.append(m)
        L = lambda f: os.path.join(A.look, f)
        look(L("cloth_a.jpg"), (13.2, 1.6, 3.2), (10.9, 0.5, 1.6), 26, (900, 640), 20)
        look(L("cloth_b.jpg"), (13.2, 1.5, 1.9), (15.5, 0.7, 0.95), 26, (640, 640), 20)
        look(L("cloth_c.jpg"), (13.0, 1.6, 2.2), (12.4, 1.2, -0.6), 24, (640, 640), 20)


def bake_folds(obs, stands):
    """Only the cloth is baked, but the furniture is there to throw its shade."""
    sc = bpy.context.scene
    img = bpy.data.images.new("folds.jpg", 1024, 1024)
    img.colorspace_settings.name = 'Non-Color'
    m = F.shape_material()
    m.node_tree.nodes["target"].image = img
    keep = {}
    for o in obs:
        keep[o.name] = [s.material for s in o.material_slots]
        for s in o.material_slots:
            s.material = m
    sc.cycles.samples = 20
    F.pick(obs)
    bpy.ops.object.bake(type='EMIT', margin=4, margin_type='EXTEND', use_clear=True)
    for o in obs:
        for s, was in zip(o.material_slots, keep[o.name]):
            s.material = was
    img.filepath_raw = os.path.join(OUT, "folds.jpg")
    img.file_format = 'JPEG'
    img.save(quality=90)
    print("baked folds.jpg")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--look", default="")
    A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    main()
