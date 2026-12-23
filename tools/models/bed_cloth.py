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
    # The big bed: a sheet pulled half off its mattress.
    mattress = ((B['x0'], 0.33, B['z0']), (B['x1'], B['top'], B['z1']))
    sheet = fell("sheet", mats["sheet"], 2.35, 1.95, (11.10, 0.64, 2.33), [mattress, floor], frames=70, res=74, faces=5200, squeeze=0.93, grow=0.05, stiff=0.06, seed=3)
    obs.append(sheet)
    # The quilt, thrown back over the foot and off the side they got out of.
    pile = lambda x, y: 0.12 + 0.30 * max(0.0, math.sin(x * 8.0 + 1.2 + y * 2.0)) + 0.10 * math.sin(y * 11 + x * 4)
    over = ((B['x0'], 0.33, B['z0'] - 0.02), (B['x1'], B['top'] + 0.034, B['z1'] + 0.024))      # the sheet lies on the mattress already
    quilt = fell("quilt", mats["quilt"], 2.10, 1.85, (11.58, 0.76, 2.50), [over, ((10.10, 0.0, 1.55), (12.17, 0.33, 2.99)), ((12.11, 0.0, 1.55), (12.165, 0.70, 2.99)), floor], frames=95, res=78, faces=6400, squeeze=0.58, turn=0.30, grow=0.03, stiff=0.7, start=pile, seed=5)
    thicken(quilt, 0.013)
    obs.append(quilt)
    obs.append(pillow("pillow_a", mats, "stripe", (10.40, B['top'] + 0.012, 1.96), 0.42, 0.64, 0.115, 0.06, 1.0, (0.1, 0.1, 0.055)))
    obs.append(pillow("pillow_b", mats, "stripe", (10.45, B['top'] + 0.012, 2.62), 0.42, 0.62, 0.10, -0.20, 2.0, (-0.1, -0.2, 0.04)))
    # The small bed, made. Hospital corners, a fold turned down.
    small = ((C['x0'], 0.31, C['z0']), (C['x1'], C['top'], C['z1']))
    spread = fell("spread", mats["spread"], 1.36, 1.14, (11.03, 0.535, -0.33), [small, ((10.12, 0.0, C['z0'] - 0.0), (11.74, 0.31, C['z1']))], frames=45, res=60, faces=3000, squeeze=0.99, stiff=0.3, seed=7)
    obs.append(spread)
    fold = lambda u, v: (10.345 + 0.13 * u + 0.004 * math.sin(v * 9), C['top'] + 0.016 + 0.012 * math.sin(math.pi * min(1.0, u * 1.0)) ** 0.5 + 0.002 * wob(u, 0, v * 2, 3, 2), C['z1'] + 0.012 - (C['z1'] - C['z0'] + 0.024) * v)
    obs.append(sheet_ob("turndown", mats, "sheet", fold, 8, 18, (0.14, 0.72)))
    obs.append(pillow("pillow_c", mats, "sheet", (10.285, C['top'] + 0.006, -0.34), 0.27, 0.50, 0.085, 0.0, 3.0))
    # Net at the window: one side still hangs, the other has come off its rings.
    def net(u, v):
        fall = 1 - v
        x = 11.99 + 0.80 * u * (1.0 - 0.12 * math.sin(fall * 2.6))
        z = -0.700 + 0.034 * math.sin(u * 38 + 0.6 * math.sin(fall * 5)) * (0.55 + 0.6 * fall) + 0.02 * fall + 0.012 * wob(u * 3, fall, 0, 2, 1)
        return (x, 2.478 - 0.006 * abs(math.sin(u * 19)) - fall * 1.62, z)
    obs.append(sheet_ob("net_a", mats, "net", net, 84, 16, (1.9, 1.62)))
    def torn(u, v):
        hang = [2.476, 2.476, 2.30, 2.05, 1.98, 2.20, 2.474][int(min(u, 0.999) * 6)] * (1 - (u * 6) % 1) + [2.476, 2.30, 2.05, 1.98, 2.20, 2.474, 2.474][int(min(u, 0.999) * 6)] * ((u * 6) % 1)
        fall = 1 - v
        x = 12.84 + 1.12 * u - 0.10 * fall * math.sin(u * 3)
        z = -0.690 + 0.030 * math.sin(u * 44) * (0.4 + 0.8 * fall) + 0.03 * fall + 0.05 * math.exp(-((u - 0.6) / 0.2) ** 2) * (1 - fall)
        return (x, hang - fall * (1.05 + 0.35 * math.sin(u * 7 + 1)), z)
    obs.append(sheet_ob("net_b", mats, "net", torn, 84, 14, (1.9, 1.3)))
    # In the wardrobe: what was not worth the room in a suitcase.
    rail = 1.585
    for name, mat, z, long, wide, deep, seed, sl, waist, flare in (("coat", "wool", 0.415, 1.08, 0.47, 0.060, 11, 0.55, 0.05, 1.10), ("frock", "dress", 0.555, 1.02, 0.42, 0.045, 12, 0.14, 0.28, 1.55),
                                                            ("blouse", "cream", 0.665, 0.66, 0.41, 0.036, 13, 0.50, 0.06, 1.05)):
        obs.append(garment(name, mats, mat, 15.60, z, rail, long, wide, deep, seed, sl, waist, flare))
    # And what was pulled out of it and dropped.
    plinth = [((15.30, 0.0, 0.30), (15.90, 0.125, 1.86)), floor]
    for name, mat, w, d, at, turn, sq, seed in (("heap_a", "dress", 1.25, 0.92, (14.92, 0.34, 0.70), 0.5, 0.50, 21), ("heap_b", "wool", 1.20, 0.86, (15.02, 0.36, 1.36), -0.7, 0.49, 22), ("heap_c", "shirt", 1.05, 0.80, (15.46, 0.44, 0.98), 0.35, 0.50, 23),
                                                ("heap_d", "cream", 0.95, 0.70, (14.34, 0.26, 1.02), 1.2, 0.51, 24)):
        obs.append(fell(name, mats[mat], w, d, at, plinth, frames=80, res=50, faces=1900, squeeze=sq, turn=turn, stiff=0.40, seed=seed,
                        start=lambda x, y: 0.16 * abs(math.sin(x * 6 + y * 2.5)) + 0.05 * math.sin(y * 9) + 0.08))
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
    # The carpet: one corner kicked over and never put straight.
    def rug(u, v):
        x, z = 12.55 + 1.65 * u, 3.05 - 2.4 * v
        y = 0.007 + 0.010 * max(0.0, wob(u * 1.5, 0, v * 2, 2.0, 6)) + 0.016 * math.exp(-((v - 0.62 + 0.12 * u) / 0.022) ** 2) * (0.4 + 0.6 * math.sin(u * 2.6))
        k = max(0.0, (u - 0.86) / 0.14 + (0.12 - v) / 0.12 - 0.7)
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
    stands = [q.finish({m: bpy.data.materials.new(m) for m in F.MATS}, 35) for q in (F.big_bed(), F.small_bed(), F.wardrobe())]
    F.ground()
    F.atlas(obs, {"rug": 0.35, "net_a": 0.25, "net_b": 0.25, "sheet": 0.9, "linen": 0.7, "coat": 0.8, "blouse": 0.8}, 0.002)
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
