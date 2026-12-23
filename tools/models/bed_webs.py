"""The bedroom's cobwebs (assets/models/own/bedroom/webs.glb, web.png).

  blender -b --factory-startup -P tools/models/bed_webs.py

Fifty years of spiders, and nobody to sweep: old webs hang in every corner a hand used to
pass, grey with dust, half of them torn. One picture with two kinds on it (a wheel in a corner,
and the loose sheet that is left when many have been spun over each other), and one mesh of
sagging cards, each hung between three places that are really there.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy                                    # noqa: E402
import numpy as np                            # noqa: E402
from bed_kit import OUT                       # noqa: E402

N = 640
rng = np.random.default_rng(50)


def thread(img, p, q, wide, dark):
    """A line from p to q in 0..1, soft-edged, onto the sheet `img`."""
    p, q = np.asarray(p, float) * N, np.asarray(q, float) * N
    x0, y0 = np.floor(np.minimum(p, q) - 3).astype(int).clip(0, N - 1)
    x1, y1 = np.ceil(np.maximum(p, q) + 3).astype(int).clip(1, N)
    if x1 <= x0 or y1 <= y0:
        return
    y, x = np.mgrid[y0:y1, x0:x1] + 0.5
    d = q - p
    t = np.clip(((x - p[0]) * d[0] + (y - p[1]) * d[1]) / max(float(d @ d), 1e-6), 0, 1)
    r = np.hypot(x - p[0] - d[0] * t, y - p[1] - d[1] * t)
    img[y0:y1, x0:x1] = np.maximum(img[y0:y1, x0:x1], np.clip(wide + 0.5 - r, 0, 1) * dark)


def line(img, pts, wide, dark):
    for p, q in zip(pts, pts[1:]):
        thread(img, p, q, wide * rng.uniform(0.8, 1.25), dark * rng.uniform(0.7, 1.0))


def wheel():
    """A quarter of a wheel round the corner 0,0."""
    img = np.zeros((N, N))
    turns = np.sort(np.concatenate([[0.012, math.pi / 2 - 0.012], np.linspace(0.12, 1.45, 10) + rng.normal(0, 0.035, 10)]))
    ends = [0.97 if k in (0, len(turns) - 1) else rng.uniform(0.70, 0.95) for k in range(len(turns))]
    for a, e in zip(turns, ends):
        line(img, [(math.cos(a) * e * t, math.sin(a) * e * t) for t in np.linspace(0.0, 1.0, 9)], 0.75, 0.80)
    r = 0.10
    while r < 0.93:
        for k in range(len(turns) - 1):
            if r > min(ends[k], ends[k + 1]) - 0.02 or rng.random() < 0.17 + 0.25 * (r > 0.6):
                continue
            a, b = turns[k], turns[k + 1]
            sag = 0.09 + 0.05 * rng.random()
            r0, r1 = r * rng.uniform(0.985, 1.015), r * rng.uniform(0.985, 1.015)
            pts = []
            for t in np.linspace(0, 1, 6):
                at = (r0 + (r1 - r0) * t) * (1 - sag * math.sin(math.pi * t))
                pts.append((math.cos(a + (b - a) * t) * at, math.sin(a + (b - a) * t) * at))
            line(img, pts, 0.45, 0.55)
        r += rng.uniform(0.022, 0.040)
    return img


def sheet():
    """What is left after a dozen spiders: threads across threads, felted where dust sits."""
    img = np.zeros((N, N))
    for _ in range(150):
        a, b = rng.uniform(0, 1, 2), rng.uniform(0, 1, 2)
        p = [(a[0], 0.0), (0.0, a[0]), (a[0], a[1] * 0.4)][rng.integers(0, 3)]
        q = [(0.0, b[0]), (b[0], b[1]), (b[0], 0.6 * b[1])][rng.integers(0, 3)]
        bow = rng.normal(0, 0.07, 2)
        pts = [tuple(p[i] * (1 - t) + q[i] * t + bow[i] * math.sin(math.pi * t) for i in (0, 1)) for t in np.linspace(0, 1, 9)]
        line(img, pts, rng.uniform(0.3, 0.8), rng.uniform(0.3, 0.75))
    return img


def cloudy(k, seed):
    r = np.random.default_rng(seed)
    out = np.zeros((N, N))
    for f, w in ((k, 0.5), (k * 2, 0.3), (k * 5, 0.2)):
        g = r.random((f + 2, f + 2))
        u = np.linspace(0, f, N, endpoint=False)
        i = u.astype(int)
        t = u - i
        t = t * t * (3 - 2 * t)
        rows = g[i] * (1 - t)[:, None] + g[i + 1] * t[:, None]
        out += w * (rows[:, i] * (1 - t) + rows[:, i + 1] * t)
    return out


def picture():
    both = []
    for img, felt, holes in ((wheel(), 0.16, 0.40), (sheet(), 0.40, 0.43)):
        c, h = cloudy(5, 3 + len(both)), cloudy(4, 13 + len(both))
        y, x = np.mgrid[0:N, 0:N] / N
        near = np.clip(1.15 - np.hypot(x, y), 0, 1)
        dust = np.clip((c - 0.42) * 4, 0, 1) * near ** 1.5
        a = np.clip(img * (0.45 + 0.75 * c), 0, 1)
        a = np.maximum(a, felt * dust * (0.45 + 0.55 * cloudy(60, 23)))
        a *= np.clip((h - holes + 0.10 + 0.25 * near) * 9, 0, 1)                    # torn away
        a *= np.clip((1.0 - np.hypot(x, y)) * 9, 0, 1)
        both.append(a)
    a = np.concatenate(both, 1)
    im = bpy.data.images.new("web", N * 2, N, alpha=False)
    im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(np.dstack([a, a, a, np.ones_like(a)]).astype(np.float32).ravel())
    im.filepath_raw = os.path.join(OUT, "web.png")
    im.file_format = 'PNG'
    im.save()


# Kind (0 wheel, 1 sheet), the corner it was begun in, and the two ends it is held by; how far it sags.
E, S, W, N_, T = 15.868, 4.468, 10.132, -0.768, 2.985
HUNG = [
    # the ceiling's corners
    (1, (W, T, N_), (W, T, 0.05), (10.95, T - 0.02, N_), 0.10), (0, (W, T, N_), (W, 2.30, N_), (W + 0.02, T, 0.0), 0.03),
    (1, (E, T, N_), (15.0, T, N_), (E, T, 0.10), 0.12), (0, (E, T, N_), (E, 2.20, N_), (15.15, T, N_), 0.04), (1, (W, T, S), (W, T, 3.8), (10.8, T, S), 0.10),
    # the window
    (0, (12.33, 2.27, -0.735), (12.96, 2.27, -0.735), (12.33, 1.80, -0.735), 0.01), (0, (13.67, 0.66, -0.725), (13.05, 0.63, -0.725), (13.67, 1.30, -0.725), 0.01),
    (1, (12.20, 0.60, -0.62), (12.62, 0.60, -0.62), (12.24, 1.10, -0.735), 0.05),
    # the cabinet in the corner, up to the wall
    (1, (E, 1.22, N_), (15.20, 0.65, -0.70), (E, 0.64, -0.20), 0.06), (0, (15.84, 0.62, -0.23), (15.84, 0.02, -0.10), (E, 0.70, 0.14), 0.04),
    # the dressing table: from the glass to its top, and under it
    (0, (15.80, 1.23, 1.065), (15.80, 0.76, 1.25), (E, 1.16, 1.36), 0.02), (1, (15.80, 0.76, 0.375), (15.55, 0.76, 0.17), (15.80, 1.18, 0.38), 0.03), (0, (15.47, 0.33, 0.50), (15.47, 0.02, 0.17), (15.47, 0.56, 0.90), 0.05),
    # the chest of drawers
    (1, (E, 0.93, 2.86), (15.44, 0.93, 2.875), (E, 1.62, 2.98), 0.05), (1, (15.40, 0.88, 2.88), (15.40, 0.10, 2.90), (E, 0.70, 3.35), 0.06),
    # the big bed: post to wall, post to the little table, and under the rail
    (0, (10.20, 1.00, 1.57), (W, 1.38, 1.60), (10.24, 0.64, 1.36), 0.04), (1, (10.17, 0.98, 1.60), (10.17, 0.60, 1.62), (10.62, 0.62, 1.75), 0.05), (1, (12.14, 0.36, 3.00), (12.16, 0.01, 3.24), (11.40, 0.34, 3.00), 0.05),
    (0, (12.13, 0.72, 2.96), (12.13, 0.72, 2.50), (12.15, 0.30, 3.01), 0.03), (0, (10.20, 1.00, 2.97), (W, 1.42, 3.10), (W, 0.70, 3.42), 0.05),
    # the little table, and the clock on it
    (1, (10.50, 0.60, 1.45), (10.50, 0.04, 1.52), (10.95, 0.40, 1.56), 0.05), (0, (10.27, 0.72, 1.20), (10.42, 0.625, 1.12), (10.22, 0.625, 1.36), 0.01),
    # the small bed's rails
    (0, (10.155, 0.98, -0.70), (10.155, 0.98, -0.35), (10.155, 0.62, -0.70), 0.01), (1, (11.73, 0.40, 0.02), (11.74, 0.02, 0.12), (11.10, 0.33, 0.03), 0.04),
    # over the door, and the wardrobe's top
    (0, (12.76, 2.26, S), (12.76, 2.74, S), (13.14, 2.22, S), 0.02), (1, (14.33, 2.10, S), (14.33, 2.12, 3.95), (13.75, 2.60, S), 0.07), (0, (E, 2.12, 3.95), (E, 2.80, 4.10), (15.0, 2.12, 3.95), 0.05),
]


def hang():
    vs, fs, uvs = [], [], []
    m = 7
    for kind, c, a, b, sag in HUNG:
        c, a, b = (np.array(p) for p in (c, a, b))
        k = len(vs)
        flip = rng.random() < 0.5
        for i in range(m + 1):
            for j in range(m + 1):
                r, t = i / m, j / m
                ang = t * math.pi / 2
                reach = r * (1.0 - 0.16 * math.sin(math.pi * t) * r)      # its free edge is drawn in
                p = c + (a - c) * reach * math.cos(ang) + (b - c) * reach * math.sin(ang)
                p[1] -= sag * math.sin(math.pi * r) * (0.4 + 0.6 * math.sin(math.pi * t)) + rng.uniform(0, 0.006) * (0 < i < m)
                vs.append((p[0], -p[2], p[1]))
                u, v = r * math.cos(ang) * 0.985 + 0.004, r * math.sin(ang) * 0.985 + 0.004
                if flip:
                    u, v = v, u
                uvs.append(((u + kind) * 0.5, v))
        for i in range(m):
            for j in range(m):
                q = [k + i * (m + 1) + j, k + (i + 1) * (m + 1) + j, k + (i + 1) * (m + 1) + j + 1, k + i * (m + 1) + j + 1]
                fs.append((q[0], q[1], q[2]))
                if i:
                    fs.append((q[0], q[2], q[3]))
    me = bpy.data.meshes.new("webs")
    me.from_pydata(vs, [], fs)
    uv = me.uv_layers.new(name="UVMap").data
    for li, loop in enumerate(me.loops):
        uv[li].uv = uvs[loop.vertex_index]
    for f in me.polygons:
        f.use_smooth = True
    ob = bpy.data.objects.new("webs", me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "webs.glb"), export_format='GLB', use_selection=True, export_materials='NONE', export_yup=True)
    print("webs total", len(fs), "tris")


bpy.ops.wm.read_factory_settings(use_empty=True)
picture()
hang()
