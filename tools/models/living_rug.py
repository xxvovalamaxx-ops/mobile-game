"""The living room's rug: a Persian pattern from a department store, two metres by three, trodden pale in
front of the sofa, eaten along one edge (owner_18_living_room_untouched.jpg).

  blender -b --factory-startup -P tools/models/living_rug.py

Writes assets/models/own/living/rug.glb and rug_diff_1k.jpg. Drawn here with numpy, stitch by stitch.
Origin: its middle, on the floor; the long side along z.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy                                                         # noqa: E402
import numpy as np                                                 # noqa: E402
import kitchen_kit as kit                                          # noqa: E402
from kitchen_form import fbm, perlin, smooth                       # noqa: E402

OUT = os.path.join(kit.ROOT, "assets", "models", "own", "living")
WX, WZ = 2.0, 2.9
NX, NZ = 1024, 1484
kit.reset()
RED, NAVY, CREAM, OCHRE, GREEN, PINK = (np.array(c) for c in ((0.112, 0.022, 0.019), (0.017, 0.021, 0.038), (0.255, 0.205, 0.130), (0.180, 0.098, 0.036), (0.044, 0.052, 0.032), (0.190, 0.080, 0.060)))


def rug():
    # Knots: 2.4 mm. Everything is asked at the middle of a knot, so edges step as they do in weaving.
    kn = 0.0024
    x = (np.floor(((np.arange(NX) + 0.5) / NX - 0.5) * WX / kn) + 0.5) * kn
    z = (np.floor(((np.arange(NZ) + 0.5) / NZ - 0.5) * WZ / kn) + 0.5) * kn
    X, Z = np.meshgrid(x, z)
    ax, az = np.abs(X), np.abs(Z)
    d = np.minimum(WX / 2 - ax, WZ / 2 - az)
    out = np.empty(X.shape + (3,))
    out[:] = RED

    def lay(where, colour):
        out[where] = colour

    def rose(cx, cz, r, petals, a, b, c):
        """A flower head: petals, a ring, a heart."""
        rr, t = np.hypot(X - cx, Z - cz), np.arctan2(Z - cz, X - cx)
        edge = r * (0.80 + 0.20 * np.cos(t * petals))
        lay(rr < edge, a)
        lay(rr < edge * 0.70, b)
        lay(rr < r * 0.30, c)

    def leaf(u, v, turn, ln, wd):
        c, s = math.cos(turn), math.sin(turn)
        p, q = u * c + v * s, -u * s + v * c
        return (np.abs(p) < ln) & (np.abs(q) < wd * (1 - (p / ln) ** 2))
    # The field: a lattice of stems with small flowers, and each second row turned the other way.
    cell = 0.150
    col, row = np.floor(X / cell + 0.5), np.floor(Z / cell + 0.5)
    u, v = X - col * cell, Z - row * cell
    odd = (col + row) % 2 == 0
    stem = np.abs(np.abs(u) - np.abs(v)) < 0.0030
    lay(stem, GREEN)
    for turn in (0.785, 2.356, 3.927, 5.498):
        lay(leaf(u - math.cos(turn) * 0.052, v - math.sin(turn) * 0.052, turn + 0.9, 0.019, 0.0065), OCHRE)
    r, t = np.hypot(u, v), np.arctan2(v, u)
    head = 0.030 * (0.78 + 0.22 * np.cos(t * 6))
    lay((r < head) & odd, CREAM)
    lay((r < head * 0.62) & odd, NAVY)
    lay((r < head) & ~odd, PINK)
    lay((r < head * 0.55) & ~odd, OCHRE)
    lay(r < 0.0062, RED)
    # The medallion, sixteen lobes, ring in ring, with a pendant at each end.
    t = np.arctan2(Z / 1.42, X)
    r = np.hypot(X, Z / 1.42)
    lobe = 1 + 0.055 * np.abs(np.cos(t * 8)) ** 0.6
    for size, colour in ((0.440, CREAM), (0.428, NAVY), (0.330, OCHRE), (0.320, RED), (0.205, CREAM), (0.196, GREEN), (0.110, CREAM), (0.102, NAVY)):
        lay(r < size * lobe, colour)
    for k in range(16):
        a = math.tau * k / 16
        rose(math.cos(a) * 0.378, math.sin(a) * 0.378 * 1.42, 0.034, 6, PINK if k % 2 else CREAM, RED, OCHRE)
        rose(math.cos(a + 0.196) * 0.262, math.sin(a + 0.196) * 0.262 * 1.42, 0.024, 5, OCHRE, NAVY, CREAM)
    for k in range(8):
        a = math.tau * k / 8
        lay(leaf(X - math.cos(a) * 0.152, Z - math.sin(a) * 0.152 * 1.42, math.atan2(math.sin(a) * 1.42, math.cos(a)), 0.036, 0.012), OCHRE)
    rose(0, 0, 0.062, 8, CREAM, RED, OCHRE)
    for s in (-1, 1):
        lay((np.abs(X) / 0.075 + np.abs(Z - s * 0.745) / 0.115) < 1, CREAM)
        lay((np.abs(X) / 0.065 + np.abs(Z - s * 0.745) / 0.102) < 1, NAVY)
        rose(0, s * 0.745, 0.030, 6, OCHRE, RED, CREAM)
    # Corner pieces: a quarter of the same medallion in each.
    qx, qz = WX / 2 - 0.285 - ax, WZ / 2 - 0.285 - az
    r, t = np.hypot(qx, qz / 1.2), np.arctan2(qz / 1.2, qx)
    for size, colour in ((0.350, CREAM), (0.340, NAVY), (0.235, OCHRE), (0.226, GREEN), (0.110, CREAM), (0.100, RED)):
        lay((r < size * (1 + 0.06 * np.abs(np.cos(t * 7)) ** 0.6)) & (qx > 0) & (qz > 0), colour)
    # Borders, from the field outwards.
    lay(d < 0.285, OCHRE)
    lay(d < 0.279, NAVY)
    along = np.where(WX / 2 - ax < WZ / 2 - az, Z, X)
    lay((d < 0.273) & (d > 0.247) & (np.abs((along / 0.026) % 1 - 0.5) + np.abs((d - 0.260) / 0.026) < 0.42), CREAM)
    lay(d < 0.244, CREAM)
    lay(d < 0.238, NAVY)
    f = along / 0.170
    n = np.floor(f + 0.5)
    w, h = along - n * 0.170, d - 0.155
    vine = np.abs(h - 0.040 * np.sin(along / 0.170 * math.tau / 2)) < 0.0032
    lay(vine & (d < 0.230) & (d > 0.080), OCHRE)
    side = np.where(n % 2 == 0, 1.0, -1.0)
    for a, b, colour in ((0.045, 0.030, GREEN), (-0.045, -0.030, GREEN), (0.040, -0.040, PINK), (-0.040, 0.040, PINK)):
        lay(leaf(w - a, h - b * side, 0.7, 0.020, 0.0085) & (d < 0.232) & (d > 0.078), colour)
    r, t = np.hypot(w, h), np.arctan2(h, w)
    big = 0.047 * (0.82 + 0.18 * np.cos(t * 8))
    lay(r < big, np.array((0.150, 0.030, 0.024)))
    lay(r < big * 0.74, CREAM)
    lay(r < big * 0.50, OCHRE)
    lay(r < 0.012, NAVY)
    lay(d < 0.072, CREAM)
    lay(d < 0.066, RED)
    lay((d < 0.062) & (d > 0.036) & (((along + d) / 0.034) % 1 < 0.42), OCHRE)
    lay(d < 0.032, CREAM)
    lay(d < 0.026, NAVY)
    lay(d < 0.010, np.array((0.055, 0.040, 0.030)))
    # What happened to it. The dyes went their own ways; abrash runs across; the pile is gone where they walked.
    XX, ZZ = X.astype(np.float32), Z.astype(np.float32)
    abrash = 0.88 + 0.22 * perlin(np.zeros_like(ZZ) + 0.5, ZZ * 5.0, 3) + 0.10 * fbm(XX, ZZ, 5, 4, 5)
    pile = 0.80 + 0.40 * np.random.default_rng(4).random(X.shape) * (0.6 + 0.4 * ((np.floor(Z / kn) % 2) == 0))
    worn = np.exp(-(((X - 0.55) / 0.42) ** 2 + ((Z + 0.15) / 0.95) ** 2)) * 0.85 + 0.35 * smooth(0.1, 0.6, fbm(XX, ZZ, 2.1, 5, 9))
    warp = np.array((0.205, 0.170, 0.118)) * (0.72 + 0.5 * ((np.floor(X / kn) % 2) == 0))[..., None]
    gone = smooth(0.45, 0.85, worn + 0.45 * fbm(XX, ZZ, 14, 4, 11))[..., None]
    out *= (abrash * pile)[..., None]
    out = out * (1 - 0.72 * gone) + warp * 0.72 * gone
    grey = out @ np.array((0.3, 0.59, 0.11))
    out = out * 0.74 + (grey[..., None] * np.array((1.12, 1.0, 0.84))) * 0.26
    stain = fbm(XX, ZZ, 1.3, 5, 21)
    wet = smooth(0.18, 0.30, stain)[..., None]
    rim = (smooth(0.14, 0.18, stain) * smooth(0.24, 0.19, stain))[..., None]
    out = out * (1 - 0.42 * wet) * (1 - 0.5 * rim)
    dust = (0.26 + 0.34 * smooth(-0.2, 0.5, fbm(XX, ZZ, 3.0, 4, 31)))[..., None]
    out = out * (1 - dust) + np.array((0.128, 0.116, 0.094)) * dust * (0.8 + 0.4 * np.random.default_rng(6).random(X.shape))[..., None]
    eat = smooth(0.42, 0.50, fbm(XX, ZZ, 7.0, 4, 41) + 0.42 * np.exp(-((WX / 2 - X) / 0.10)) + 0.30 * np.exp(-((WZ / 2 + Z) / 0.09)))[..., None]
    out = out * (1 - eat) + np.array((0.088, 0.070, 0.048)) * eat * (0.6 + 0.6 * ((np.floor(X / kn) + np.floor(Z / kn)) % 2))[..., None]
    return np.clip(out, 0, 1)


def save(a, name):
    h, w = a.shape[:2]
    rgb = np.where(a < 0.0031308, a * 12.92, 1.055 * np.clip(a, 1e-6, 1) ** (1 / 2.4) - 0.055)
    im = bpy.data.images.new(name, w, h, alpha=False)
    im.pixels.foreach_set(np.concatenate([rgb, np.ones((h, w, 1))], -1).astype(np.float32).ravel())
    im.filepath_raw = os.path.join(OUT, name)
    im.file_format = 'JPEG'
    im.save(quality=92)
    print("rug picture", w, h, "mean", a.mean((0, 1)).round(3))


def height(x, z):
    """Not quite flat: a ruck where the sofa pushed it, a corner that curled, the floor under it."""
    ruck = 0.016 * math.exp(-((x + 0.52 + 0.10 * math.sin(z * 2.2)) / 0.035) ** 2) * (0.5 + 0.5 * math.sin(z * 1.7 + 0.6)) ** 2
    curl = max((x - 0.80) / 0.20, 0) * max((z - 1.22) / 0.23, 0)
    return 0.0075 + ruck + 0.045 * curl ** 1.5 + 0.0018 * math.sin(x * 11 + z * 3) * math.sin(z * 7)


def mesh():
    nu, nv = 40, 46
    xs = [-WX / 2 + WX * i / nu for i in range(nu + 1)]
    zs = [-WZ / 2 + WZ * j / nv for j in range(nv + 1)]
    v, uv, t = [], [], []
    for x in xs:
        for z in zs:
            chew = 0.012 * float(perlin(np.array([z * 9.0]), np.array([0.3]), 5)[0]) * (abs(x) > WX / 2 - 0.01)
            v.append((x + chew, height(x, z), z))
            uv.append((x / WX + 0.5, z / WZ + 0.5))
    k = lambda i, j: i * (nv + 1) + j
    for i in range(nu):
        for j in range(nv):
            t += [(k(i, j), k(i, j + 1), k(i + 1, j + 1)), (k(i, j), k(i + 1, j + 1), k(i + 1, j))]
    # Its edge goes down to the floor.
    ring = [(i, 0) for i in range(nu)] + [(nu, j) for j in range(nv)] + [(i, nv) for i in range(nu, 0, -1)] + [(0, j) for j in range(nv, 0, -1)]
    base = len(v)
    for i, j in ring:
        x, y, z = v[k(i, j)]
        v.append((x, max(y - 0.0075, 0.0), z))
        uv.append(uv[k(i, j)])
    n = len(ring)
    for q in range(n):
        a, b_ = k(*ring[q]), k(*ring[(q + 1) % n])
        t += [(a, b_, base + (q + 1) % n), (a, base + (q + 1) % n, base + q)]
    # The fringe: warp ends in knots, matted together, some lost.
    rng = np.random.default_rng(8)
    for s in (-1, 1):
        for i in range(118):
            if rng.random() < 0.14:
                continue
            x, z = -WX / 2 + 0.01 + (WX - 0.02) * i / 117, s * WZ / 2
            ln, a = rng.uniform(0.035, 0.075), rng.normal(0, 0.30)
            y = height(x, z)
            p = len(v)
            for f, wd in ((0.0, 0.0042), (0.5, 0.0030), (1.0, 0.0011)):
                for side in (-1, 1):
                    v.append((x + math.sin(a) * ln * f + side * wd, max(y * (1 - f) + 0.0016, 0.0016), z + s * math.cos(a) * ln * f))
                    uv.append((0.5 + side * 0.004, 0.0085 + 0.002 * f))
            for q in (0, 2):
                t += [(p + q, p + q + 1, p + q + 3), (p + q, p + q + 3, p + q + 2)]
    me = bpy.data.meshes.new("rug")
    me.from_pydata([(x, -z, y) for x, y, z in v], [], t)
    layer = me.uv_layers.new(name="UVMap")
    for loop in me.loops:
        layer.data[loop.index].uv = uv[loop.vertex_index]
    me.shade_smooth()
    ob = bpy.data.objects.new("rug", me)
    bpy.context.scene.collection.objects.link(ob)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.normal_update()
    down = [f for f in bm.faces if f.normal.z < -0.2]
    bmesh.ops.reverse_faces(bm, faces=down)
    bm.to_mesh(me)
    bm.free()
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "rug.glb"), export_format='GLB', use_selection=True, export_materials='NONE', export_yup=True, export_apply=True)
    print("rug %d tris" % len(t))


save(rug(), "rug_diff_1k.jpg")
mesh()
