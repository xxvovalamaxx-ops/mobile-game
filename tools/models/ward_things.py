"""The small things in the ward, each its own object, each something a hand could pick up.

blender -b --factory-startup -P tools/models/ward_things.py -- assets/models/own/ward/things.glb [--look=toy,shoe_l] [--out=folder]
Origins are the middle of the base, as Loose wants them.
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Part, curve, export, fbm, lerp, preview, smooth, start, unit

ARGS = sys.argv[sys.argv.index("--") + 1:]
LOOK = next((a[7:].split(",") for a in ARGS if a.startswith("--look=")), [])
OUT = next((a[6:] for a in ARGS if a.startswith("--out=")), "")
start()
X, Y, Z = np.eye(3)
NEAR = {}


def wanted(name):
    random.seed(sum(ord(c) * 31 ** i for i, c in enumerate(name)) % 99991)
    return not LOOK or name in LOOK


def done(part, reach=0.12, rays=24, floor=0.0):
    part.shade(reach, rays, floor)
    part.object()


def ring(part, c, ax, ay, r, thick, mat, n=16, sides=5, g=0.0, a0=0.0, a1=math.tau):
    pts = [np.array(c) + np.array(ax) * math.cos(lerp(a0, a1, k / n)) * r + np.array(ay) * math.sin(lerp(a0, a1, k / n)) * r for k in range(n + 1)]
    part.tube(pts, thick, sides, mat, g, caps=a1 - a0 < math.tau - 0.01)


# ---------------------------------------------------------------- the toy: loved until its middle went smooth
if wanted("toy"):
    t = Part("toy")
    def egg(c, along, wide, high, turn=0.0, lift=0.0):
        d = np.array([math.sin(turn) * math.cos(lift), math.sin(lift), -math.cos(turn) * math.cos(lift)])
        e = unit(np.cross(d, Y))
        return (c, e * wide, np.cross(e, d) * high, d * along)
    # It lies on its back, head towards -z. One arm was sewn on again, lower than it was.
    blobs = [egg((0, 0.045, 0.0), 0.078, 0.058, 0.043), egg((0.002, 0.05, 0.035), 0.05, 0.05, 0.043), egg((0.003, 0.051, -0.107), 0.05, 0.053, 0.046, 0.12),
             egg((0.004, 0.083, -0.1), 0.021, 0.024, 0.017), egg((-0.047, 0.056, -0.143), 0.017, 0.021, 0.009, -0.5), egg((0.052, 0.05, -0.139), 0.019, 0.02, 0.008, 0.6),
             egg((-0.073, 0.034, -0.035), 0.048, 0.021, 0.02, -2.0, 0.0), egg((0.076, 0.028, 0.0), 0.05, 0.02, 0.019, 2.35, -0.1),
             egg((-0.033, 0.03, 0.105), 0.052, 0.024, 0.024, 0.25), egg((0.036, 0.029, 0.104), 0.053, 0.025, 0.023, -0.3),
             egg((-0.044, 0.041, 0.15), 0.017, 0.021, 0.027, 0.2, 0.5), egg((0.05, 0.039, 0.149), 0.017, 0.021, 0.026, -0.2, 0.5)]
    fur = lambda p, n: smooth(0.03, 0.095, math.hypot(p[0], p[2] - 0.01)) * (0.5 + 0.5 * smooth(0.6, -0.2, n[1])) * (0.7 + 0.5 * fbm(p[0], p[1], p[2], 22.0))
    verts, normals = t.blend(blobs, 0.0056, "plush", lambda p, n: fur(p, n), 2, 0.5)
    # Slumped: the stuffing has gone from the middle to the ends.
    skin = []
    for i, (p, n) in enumerate(zip(verts, normals)):
        hollow = math.exp(-(p[0] / 0.04) ** 2 - ((p[2] - 0.0) / 0.042) ** 2) * 0.013 * (p[1] > 0.04)
        q = p + np.array(n) * 0.0022 * fbm(p[0], p[1], p[2], 30.0) - Y * hollow
        q[1] = max(q[1], 0.0)
        skin.append(q)
        t.v[i] = q
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons([Vector(p) for p in skin], [f for f in t.f])
    def on(x, z, up=0.0005, from_below=False):
        hit = tree.ray_cast(Vector((x, 0.3, z)), Vector((0, -1, 0)))
        return None if hit[0] is None else np.array(hit[0]) + np.array(hit[1]) * up
    def seam(points, r=0.0009, mat="dark", dip=-0.0002):
        pts = [q for q in (on(x, z, dip) for x, z in points) if q is not None]
        if len(pts) > 2:
            t.tube(pts, r, 4, mat)
    seam([(0.002 + 0.003 * math.sin(k * 0.5), lerp(-0.066, 0.085, k / 26)) for k in range(27)])
    seam([(0.004, lerp(-0.155, -0.118, k / 9)) for k in range(10)])
    for s in (-1, 1):
        seam([(s * lerp(0.006, 0.05, k / 10), 0.064 + 0.02 * (k / 10) ** 2) for k in range(11)])
        seam([(s * (0.052 + 0.002 * math.sin(k)), lerp(-0.055, -0.005, k / 8)) for k in range(9)], 0.0008)
    # Mended once, by somebody who could sew, in a thread that did not match.
    for k in range(8):
        z = lerp(-0.045, 0.012, k / 7)
        seam([(lerp(0.049, 0.062, j / 3), z + 0.002 * j) for j in range(4)], 0.0008, "thread", 0.0006)
    for k in range(5):      # and across the belly, where it split again
        z = 0.018 + k * 0.0068
        seam([(lerp(-0.007, 0.009, j / 3), z - 0.0012 * j) for j in range(4)], 0.0007, "thread", 0.0006)
    # Nose and mouth in black wool; one button; of the other eye, the thread.
    for k in range(6):
        seam([(lerp(-0.0065, 0.0075, j / 4), -0.1105 + k * 0.0018) for j in range(5)], 0.001, "dark", 0.0008)
    seam([(0.0035, lerp(-0.1, -0.089, j / 4)) for j in range(5)], 0.0007, "dark", 0.0006)
    seam([(lerp(-0.013, 0.004, j / 6), -0.089 + 0.004 * math.sin(j / 6 * 3.1)) for j in range(7)], 0.0007, "dark", 0.0006)
    eye = on(0.0215, -0.127, 0.0012)
    t.lathe([(0.0, -0.001), (0.0056, -0.001), (0.0062, 0.0004), (0.0056, 0.0016), (0.0042, 0.0011), (0.0, 0.0012)], 14, "rubber", eye, 0.0, (X, unit(np.array([0.25, 0.9, -0.25])), unit(np.cross(X, [0.25, 0.9, -0.25]))))
    e2 = on(-0.018, -0.126, 0.0004)
    for dx, dz, ln in ((0.0, 0.0, 0.009), (0.0012, 0.0008, 0.0055)):
        t.tube([e2 + X * dx, e2 + X * (dx - 0.002) + Y * ln * 0.6, e2 + X * (dx - 0.005) + Y * ln * 0.7 + Z * ln * 0.5], [0.0006, 0.0005, 0.0003], 3, "dark")
    # What is left of the fur, in the creases and behind the ears.
    count = 0
    for _ in range(16000):
        f = t.f[random.randrange(len(skin) * 2 if len(t.f) > len(skin) * 2 else len(t.f))]
        if any(i >= len(skin) for i in f):
            continue
        c = sum(skin[i] for i in f) / len(f)
        n = unit(np.cross(skin[f[1]] - skin[f[0]], skin[f[2]] - skin[f[0]]))
        if random.random() > max(fur(c, n), 0.0) ** 2.2 * 1.2 or c[1] < 0.004:
            continue
        lay = unit(np.array([c[0] * 6.0 + random.gauss(0, 0.4), -0.5, 0.6 + random.gauss(0, 0.4)]))
        d = unit(n * 0.5 + lay)
        ln, w = random.uniform(0.0022, 0.0048), 0.0005
        s = unit(np.cross(d, n + 0.01)) * w
        t.tone = random.uniform(0.3, 0.75)
        t.add([c - s, c + s, c + d * ln], [[0, 1, 2]], [[(0, 0), (0.002, 0), (0.001, 0.006)]], "tuft", 0.8)
        count += 1
        if count > 2600:
            break
    t.tone = 0.5
    done(t, 0.06)

# ---------------------------------------------------------------- the shoes: a child of four. Outgrown forty-odd years ago.
def shoe(left):
    s = Part("shoe_l" if left else "shoe_r")
    n, m, side = 30, 26, -1.0 if left else 1.0
    length, wide = 0.152, 0.062
    collar = 0.05
    verts, wear = [], []
    for i in range(n):
        t = lerp(i / (n - 1), 0.5 - 0.5 * math.cos(i / (n - 1) * math.pi), 0.8)      # closer together at the heel and the toe
        z = (t - 0.5) * length
        w = wide * 0.5 * (0.74 + 0.3 * smooth(0.25, 0.7, t)) * max(1.0 - (abs(t - 0.5) * 2.0) ** (4.6 if t < 0.5 else 3.0), 0.0) ** 0.5
        w = max(w, 0.0015)
        mid = side * (0.008 * math.sin(t * math.pi) * (0.3 if t < 0.6 else 1.0) - 0.005 * t)
        vamp = lerp(0.045, 0.025, smooth(0.42, 0.9, t)) * (1.0 - 0.45 * smooth(0.93, 1.0, t))
        crease = 0.0022 * (math.sin((t - 0.6) * 95.0) * math.exp(-((t - 0.64) / 0.07) ** 2)) if t > 0.5 else 0.0
        opened = (1.0 - smooth(0.4, 0.47, t)) * smooth(0.0, 0.035, t)
        rim = lerp(collar, 0.045, smooth(0.0, 0.4, t)) * (1.0 - 0.16 * math.exp(-((t - (0.16 if left else 0.05)) / 0.12) ** 2))      # trodden down at the heel
        top = lerp(vamp, rim, opened)
        for k in range(m):
            a = k / m * math.tau
            # Round from the middle of the sole, up one side, over (or down inside), and back.
            u = k / m
            if u < 0.125 or u >= 0.875:
                x, y = (u if u < 0.5 else u - 1.0) / 0.125, 0.0
            else:
                v = (u - 0.125) / 0.75
                sgn = 1.0 if v < 0.5 else -1.0
                q = v * 2.0 if v < 0.5 else (1.0 - v) * 2.0      # 0 at the welt, 1 on the centre line
                if q < 0.55:
                    r = q / 0.55
                    x, y = sgn * (1.0 + 0.05 * math.sin(r * math.pi) - 0.14 * r * r), top * (0.1 + 0.9 * r ** 0.92)
                else:
                    r = (q - 0.55) / 0.45
                    x = sgn * 0.86 * (1.0 - r) ** (0.8 if opened > 0.5 else 0.62)
                    y = lerp(top + 0.0085 * math.sin(min(r * 1.6, 1.0) * math.pi * 0.5) * smooth(0.99, 0.9, t) + crease, lerp(top - 0.004, 0.0075, smooth(0.0, 0.22, r)), opened)
                    if opened > 0.5 and r < 0.12:
                        y = top + 0.0008
            slump = 1.0 + 0.05 * fbm(x * 1.5 + side, t * 4.0, y * 20.0, 1.5)
            verts.append(np.array((mid + x * w * slump, 0.008 + y, -z)))
            scuff = smooth(0.86, 1.0, t) * smooth(0.0, 0.02, y) + 0.5 * smooth(0.1, 0.0, t)
            wear.append(0.15 + 0.7 * scuff + 0.25 * max(0.0, fbm(x, t * 5.0, y * 30.0 + side, 2.0)))
    faces, uvs, mats = [], [], []
    for i in range(n - 1):
        for k in range(m):
            a, b = i * m + k, i * m + (k + 1) % m
            faces.append([a, b, b + m, a + m])
            uvs.append([(k * 0.006, i * 0.0053), (k * 0.006 + 0.006, i * 0.0053), (k * 0.006 + 0.006, i * 0.0053 + 0.0053), (k * 0.006, i * 0.0053 + 0.0053)])
    faces += [list(range(m))[::-1], [(n - 1) * m + k for k in range(m)]]
    uvs += [[(0, 0)] * m] * 2
    s.add(verts, faces, uvs, "leather", wear, closed=True)
    # Welt, sole and heel: rubber, worn away on the outside of the heel.
    def outline(grow, y):
        out = []
        for i in list(range(n)) + list(range(n - 1, -1, -1)):
            pass
        for sgn, order in ((1.0, range(n)), (-1.0, range(n - 1, -1, -1))):
            for i in order:
                t = lerp(i / (n - 1), 0.5 - 0.5 * math.cos(i / (n - 1) * math.pi), 0.8)
                w = wide * 0.5 * (0.74 + 0.3 * smooth(0.25, 0.7, t)) * max(1.0 - (abs(t - 0.5) * 2.0) ** (4.6 if t < 0.5 else 3.0), 0.0) ** 0.5 + grow
                mid = side * (0.008 * math.sin(t * math.pi) * (0.3 if t < 0.6 else 1.0) - 0.005 * t)
                z = (t - 0.5) * (length + grow * 2.0)
                lift = (0.0035 * smooth(0.75, 1.0, t) if y < 0.004 else 0.0) + (0.002 * smooth(0.2, 0.0, t) * (0.5 + 0.5 * sgn * side) if y < 0.004 else 0.0)
                out.append(np.array((mid + sgn * w, y + lift, -z)))
        return out
    layers = [outline(0.0005, 0.0), outline(0.0028, 0.0012), outline(0.0028, 0.007), outline(0.0012, 0.0086)]
    c = len(layers[0])
    vs = [p for L in layers for p in L]
    fs = [[r * c + k, r * c + (k + 1) % c, (r + 1) * c + (k + 1) % c, (r + 1) * c + k] for r in range(3) for k in range(c)] + [list(range(c))[::-1], [3 * c + k for k in range(c)]]
    s.add(vs, fs, [[(vs[i][0] + vs[i][1], vs[i][2]) for i in f] for f in fs], "rubber", [0.3 + 0.5 * max(0.0, fbm(p[0], p[1], p[2], 30.0)) for p in vs], closed=True)
    stitch = outline(0.0018, 0.0092)
    for k in range(0, c, 1):
        a, b = stitch[k], stitch[(k + 1) % c]
        if np.linalg.norm(b - a) > 0.003:
            s.tube([a + (b - a) * 0.2, a + (b - a) * 0.8], 0.00042, 3, "thread", caps=False)
    # Eyelets, the tongue and the lace: tied in a bow by an adult, on the left. The right one came undone.
    tree_top = lambda t: 0.008 + lerp(0.045, 0.036, smooth(0.42, 0.62, t))
    holes = []
    for j in range(4):
        t = 0.45 + j * 0.055
        z = -(t - 0.5) * length
        for sgn in (-1.0, 1.0):
            p = np.array((side * 0.006 + sgn * (0.0118 - 0.0006 * j), tree_top(t) + 0.0058 - 0.0004 * j, z))
            holes.append((p, sgn))
            ring(s, p, unit(np.array([1.0, -0.35 * sgn, 0.0])), Z, 0.0019, 0.0006, "steel", 9, 4, 0.5)
    for j in range(4):
        a, b = holes[j * 2][0], holes[j * 2 + 1][0]
        lift = Y * 0.0026
        s.tube([a, a * 0.7 + b * 0.3 + lift, a * 0.3 + b * 0.7 + lift, b], 0.00125, 5, "thread", 0.4)
        if j < 3:
            c2 = holes[j * 2 + 3][0]
            s.tube([a, (a + c2) * 0.5 + lift * 1.7, c2], 0.0012, 5, "thread", 0.4)
    knot = (holes[0][0] + holes[1][0]) * 0.5 + Y * 0.005 - Z * -0.002
    if left:
        for sgn in (-1.0, 1.0):
            loop = [knot + np.array((sgn * 0.02 * math.sin(q * math.pi) * (1.0 + 0.3 * math.cos(q * 5)), 0.0035 * math.sin(q * math.pi * 2.0) - 0.006 * math.sin(q * math.pi), 0.011 * math.sin(q * math.tau) * sgn + 0.004 * q)) for q in [i / 12 for i in range(13)]]
            s.tube(loop, 0.0012, 5, "thread", 0.4)
        s.lathe([(0.0, -0.0025), (0.0024, -0.0012), (0.0026, 0.001), (0.0, 0.0026)], 7, "thread", knot, 0.4)
    for sgn, ln in ((-1.0, 0.03 if left else 0.075), (1.0, 0.026 if left else 0.06)):
        p, tail = knot.copy(), [knot]
        d = np.array((sgn * 0.8, 0.1, 0.25))
        for q in range(9):
            d = unit(d + np.array((random.uniform(-0.3, 0.3), -0.32, random.uniform(-0.3, 0.3))))
            p = p + d * ln / 9
            reach = abs(p[0] - side * 0.004)
            p[1] = max(p[1], 0.0012 if reach > 0.034 else 0.05 * math.sqrt(max(1.0 - (reach / 0.035) ** 2, 0.02)))
            tail.append(p.copy())
        s.tube(tail, [0.0012] * 8 + [0.0011, 0.0004], 5, "thread", 0.4)
    done(s, 0.05)


for left in (True, False):
    if wanted("shoe_l" if left else "shoe_r"):
        shoe(left)

# ---------------------------------------------------------------- four spoons: two grown, two small
for i, ln in enumerate((0.198, 0.194, 0.158, 0.136)):
    if not wanted("spoon_%d" % i):
        continue
    s = Part("spoon_%d" % i)
    bow, turned = random.uniform(-0.4, 0.6), random.uniform(-0.02, 0.02)
    def face(under):
        def at(u, t):
            t = t / 0.5 * 0.68 if t < 0.5 else 0.68 + 0.32 * (0.5 - 0.5 * math.cos((t - 0.5) * 2.0 * math.pi))      # rows crowd at both ends of the bowl
            z = (t - 0.5) * ln
            bowl = smooth(0.66, 0.72, t)
            q = (t - 0.68) / 0.32
            w = lerp(lerp(0.0062, 0.0031, smooth(0.0, 0.42, t)) * (1.0 - 0.75 * smooth(0.05, 0.0, t)), 0.02 * ln / 0.2 * math.sqrt(max(1.0 - (q * 2.0 - 0.98) ** 2, 0.0)) * (1.0 + 0.16 * (0.5 - q)), bowl)
            x = (u - 0.5) * 2.0 * max(w, 0.0006)
            dish = bowl * 0.0082 * (1.0 - (2.0 * u - 1.0) ** 2) * math.sin(min(max(q, 0.0), 1.0) * math.pi) ** 0.7
            y = 0.0085 + 0.011 * math.sin(t * math.pi * 1.25 - 0.5) * (1 - bowl * 0.6) + 0.0012 * bow * math.sin(t * 7.0) - dish - (0.0015 if under else 0.0) + 0.0008 * (1 - abs(2 * u - 1)) * (1 - bowl) * (0 if under else 1)
            return np.array((x + turned * math.sin(t * 3.0) * 0.05, max(y, 0.0002), z)), (x, z), 0.35 + 0.6 * max(0.0, fbm(x * 3.0, i, z, 24.0)) + 0.3 * bowl * (1.0 - abs(2 * u - 1)), 0.0
        return at
    s.sheet(8, 34, face(False), "steel")
    s.sheet(8, 34, lambda u, t: face(True)(1.0 - u, t), "steel")
    for e in (0, 8):
        rim = [face(False)(e / 8, t / 34)[0] - Y * 0.0007 for t in range(35)]
        s.tube(rim, 0.0009, 4, "steel", 0.4)
    done(s, 0.03)

# ---------------------------------------------------------------- the family, behind glass
if wanted("frame"):
    s = Part("frame")
    w, h, lean = 0.176, 0.226, 0.2
    ay, az = unit(np.array([0.0, math.cos(lean), -math.sin(lean)])), unit(np.array([0.0, math.sin(lean), math.cos(lean)]))
    c = np.array([0.0, 0.0, 0.0]) + ay * h * 0.5 + az * 0.012
    prof = [(0.0, -0.007), (0.0, 0.006), (0.004, 0.0095), (0.0095, 0.008), (0.012, 0.0045), (0.0165, 0.004), (0.0165, -0.001), (0.0165, -0.007)]
    for k in range(4):      # four mitred lengths of the same moulding, one corner opened
        ang = k * math.pi * 0.5
        d, inn = X * math.cos(ang) + ay * math.sin(ang), -X * math.sin(ang) + ay * math.cos(ang)
        L, D = (w, h) if k % 2 == 0 else (h, w)
        loose = 0.0022 if k == 1 else 0.0
        verts, wear, seed = [], [], k * 7.0
        cuts = 9
        for i in range(cuts + 1):
            for a, b in prof:
                x = lerp(-L * 0.5 + a, L * 0.5 - a, i / cuts)
                chip = max(0.0, fbm(x, seed, a * 9.0, 9.0) - 0.42) * 0.003 * (b > 0.0)
                verts.append(c + d * x + inn * (-D * 0.5 + a + chip) + az * (b - chip * 0.7 + loose * i / cuts))
                wear.append(0.3 + 0.35 * (b > 0.0075) + chip * 160.0)
        m = len(prof)
        faces = [[i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m] for i in range(cuts) for j in range(m)] + [list(range(m)), [cuts * m + j for j in range(m)][::-1]]
        s.add(verts, faces, [[(np.dot(verts[q] - c, inn), np.dot(verts[q] - c, d)) for q in f] for f in faces], "framewood", wear, closed=True)
    pic = lambda u, v, up: c + X * (u - 0.5) * (w - 0.026) + ay * (v - 0.5) * (h - 0.026) + az * up
    def paper(u, t):      # it has cockled in the damp
        return pic(u, 1.0 - t, 0.0004 + 0.0016 * abs(fbm(u * 2.0, t * 2.0, 1.0, 1.4)) * smooth(0.0, 0.2, min(u, 1 - u, t, 1 - t) * 2)), (u, 1.0 - t), 0.0, 0.0
    s.sheet(10, 12, paper, "photo")
    # The glass, cracked from one corner; the piece at the bottom went long ago.
    crack = [(0.0, 0.34), (0.22, 0.42), (0.41, 0.39), (0.66, 0.55), (1.0, 0.62)]
    above = [pic(u, v, 0.0046) for u, v in crack] + [pic(1.0, 1.0, 0.0046), pic(0.0, 1.0, 0.0046)]
    s.add(above, [list(range(7))], [[(p[0], p[1]) for p in above]], "pane")
    below = [pic(u, v, 0.0046) for u, v in crack[2:]] + [pic(1.0, 0.0, 0.0046), pic(0.52, 0.0, 0.0046)]
    s.add(below, [list(range(5))[::-1]], [[(p[0], p[1]) for p in below]][::-1], "pane")
    s.tube([pic(u, v, 0.0048) for u, v in crack], 0.0005, 3, "thread")
    s.box((w - 0.02, 0.003, h - 0.02), (c - az * 0.0068, X, az, ay), "straw", 0.5)
    foot = np.array([0.012, 0.0, -0.092])      # the strut
    s.beam(c + ay * h * 0.2 - az * 0.009, foot, 0.042, 0.0035, "straw", 0.5, 0.0)
    for f, m2 in zip(s.f, s.mat):
        pass
    s.shade(0.08, 24, 0.0)
    for f, m2 in zip(s.f, s.mat):
        if m2 == "photo":
            for i in f:
                s.ao[i] = max(s.ao[i], 0.75)
    s.object()

# ---------------------------------------------------------------- what it collects: jars
def jar(name, r, h, lid):
    s = Part(name)
    outside = [(0.0, 0.0015), (r * 0.7, 0.0), (r * 0.94, 0.002), (r, 0.009), (r * 1.005, h * 0.4), (r, h * 0.72), (r * 0.94, h * 0.8), (r * 0.76, h * 0.865), (r * 0.73, h * 0.885), (r * 0.77, h * 0.9), (r * 0.74, h * 0.925), (r * 0.77, h * 0.95), (r * 0.745, h * 0.985), (r * 0.7, h)]
    inside = [(r * 0.655, h * 0.985), (r * 0.65, h * 0.9), (r * 0.7, h * 0.85), (r * 0.9, h * 0.77), (r * 0.945, h * 0.7), (r * 0.945, 0.014), (r * 0.8, 0.008), (0.0, 0.0075)]
    s.lathe(outside, 28, "pane", g=[0.2] * 0 or 0.3)
    s.lathe(inside, 28, "pane", g=0.3, closed=False)
    if lid:      # a tin lid, rusted through at one side
        k = r * 0.82
        verts, faces, wear = [], [], []
        rows = [(k * 0.96, h * 0.885), (k, h * 0.89), (k * 1.01, h * 0.93), (k, h * 0.985), (k * 0.96, h * 1.012), (k * 0.86, h * 1.015), (k * 0.82, h * 1.004), (k * 0.3, h * 1.007), (0.0005, h * 1.007)]
        for ri, (rr, y) in enumerate(rows):
            for j in range(40):
                q = j / 40 * math.tau
                knurl = 0.0009 * (j % 2) * (1 <= ri <= 3)
                dent = 0.004 * math.exp(-((q - 2.0) / 0.35) ** 2) * (ri < 5)
                verts.append(np.array((math.cos(q) * (rr + knurl - dent), y + 0.0008 * fbm(math.cos(q), math.sin(q), ri, 2.0) * (rr > k * 0.5), math.sin(q) * (rr + knurl - dent))))
                wear.append(0.45 + 0.6 * max(0.0, fbm(math.cos(q) * 2, y * 20, math.sin(q) * 2, 1.5)))
        for ri in range(len(rows) - 1):
            for j in range(40):
                faces.append([ri * 40 + j, (ri + 1) * 40 + j, (ri + 1) * 40 + (j + 1) % 40, ri * 40 + (j + 1) % 40])
        s.add(verts, faces, [[(math.atan2(verts[q][2], verts[q][0]) * k, verts[q][1] + math.hypot(verts[q][0], verts[q][2])) for q in f] for f in faces], "tinlid", wear)
    return s


def pile(s, r, top, count, one):
    """Things dropped in a jar one at a time."""
    placed = []
    for _ in range(count):
        for _try in range(14):
            q, d = random.random() * math.tau, r * math.sqrt(random.random())
            x, z = math.cos(q) * d, math.sin(q) * d
            y = 0.009
            for px, py, pz, pr in placed:
                near = math.hypot(px - x, pz - z)
                if near < pr * 1.5:
                    y = max(y, py + pr * 0.55)
            if y < top:
                break
        else:
            continue
        placed.append((x, y, z, one(x, y, z)))


if wanted("jar_buttons"):
    s = jar("jar_buttons", 0.04, 0.135, True)
    def button(x, y, z):
        r = random.uniform(0.0055, 0.0105)
        up = unit(np.array((random.uniform(-0.7, 0.7), 1.0, random.uniform(-0.7, 0.7))))
        a = unit(np.cross(up, X + 0.1))
        s.tone = random.random()
        s.lathe([(0.0, 0.0), (r * 0.9, 0.0), (r, 0.0009), (r * 0.8, 0.002), (0.0, 0.0014)], 9, random.choice(("bone", "bone", "rubber", "leather", "steel")), (x, y + 0.001, z), 0.2, (a, up, np.cross(a, up)))
        s.tone = 0.5
        return r
    pile(s, 0.028, 0.055, 70, button)
    done(s, 0.05)
if wanted("jar_shells"):
    s = jar("jar_shells", 0.046, 0.155, False)
    def shell(x, y, z):      # a snail's
        r = random.uniform(0.007, 0.0125)
        s.tone = random.uniform(0.25, 0.9)
        q0, up = random.random() * math.tau, unit(np.array((random.uniform(-1, 1), random.uniform(0.2, 1), random.uniform(-1, 1))))
        a = unit(np.cross(up, X + 0.2))
        b = np.cross(up, a)
        pts, rad = [], []
        for k in range(17):
            t = k / 16
            q = q0 + t * 2.2 * math.tau
            grow = math.exp(1.9 * (t - 1.0))
            pts.append(np.array((x, y + r * 0.7, z)) + (a * math.cos(q) + b * math.sin(q)) * r * 0.62 * grow + up * r * 0.75 * (1.0 - grow))
            rad.append(r * 0.43 * grow)
        s.tube(pts, rad, 6, "bone", 0.3)
        s.tone = 0.5
        return r
    pile(s, 0.031, 0.07, 26, shell)
    done(s, 0.05)
if wanted("jar_flowers"):
    s = jar("jar_flowers", 0.034, 0.105, False)
    for i in range(7):      # picked once, and never thrown out
        q, tilt = random.random() * math.tau, random.uniform(0.1, 0.42)
        foot = np.array((-math.cos(q) * 0.018, 0.01, -math.sin(q) * 0.018))
        d = np.array((math.cos(q) * math.sin(tilt), math.cos(tilt), math.sin(q) * math.sin(tilt)))
        ln = random.uniform(0.15, 0.215)
        droop = np.array((math.cos(q), -1.6, math.sin(q))) * 0.028
        pts = [foot + d * ln * t + droop * max(t - 0.55, 0.0) ** 1.6 * 2.6 for t in [k / 9 for k in range(10)]]
        s.tone = random.uniform(0.2, 0.6)
        s.tube(pts, [lerp(0.0014, 0.0008, k / 9) for k in range(10)], 5, "straw", 0.2)
        end, dd = pts[-1], unit(pts[-1] - pts[-2])
        a = unit(np.cross(dd, X + 0.1))
        bb = np.cross(dd, a)
        s.lathe([(0.0, -0.001), (0.004, 0.0), (0.0046, 0.003), (0.002, 0.0055), (0.0, 0.006)], 9, "leather", end, 0.3, (a, dd, bb))
        for k in range(random.randint(5, 11)):      # petals, most of them gone
            w = k / 11 * math.tau + random.uniform(-0.15, 0.15)
            o = a * math.cos(w) + bb * math.sin(w)
            side2 = np.cross(dd, o) * 0.0028
            curl = random.uniform(0.2, 1.2)
            p1, p2 = end + o * 0.008 - dd * 0.002 * curl, end + o * 0.014 - dd * 0.009 * curl
            s.thin.update(range(len(s.v), len(s.v) + 6))
            s.add([end + o * 0.003 - side2 * 0.5, end + o * 0.003 + side2 * 0.5, p1 - side2, p1 + side2, p2 - side2 * 0.4, p2 + side2 * 0.4], [[0, 1, 3, 2], [2, 3, 5, 4]],
                  [[(0, 0), (0.004, 0), (0.004, 0.006), (0, 0.006)], [(0, 0.006), (0.004, 0.006), (0.004, 0.012), (0, 0.012)]], "dried", 0.4)
        s.tone = 0.5
    done(s, 0.05)

# ---------------------------------------------------------------- enamel mugs, a kidney dish
for i in range(2):
    if wanted("mug_%d" % i):
        s = Part("mug_%d" % i)
        prof = [(0.0, 0.002), (0.03, 0.002), (0.0335, 0.0), (0.0365, 0.002), (0.0385, 0.009), (0.0395, 0.04), (0.041, 0.077), (0.0438, 0.0805), (0.0432, 0.083), (0.0405, 0.0815), (0.0385, 0.077), (0.0372, 0.04), (0.0362, 0.01), (0.033, 0.0055), (0.0, 0.005)]
        verts, wear, faces, uvs = [], [], [], []
        m = 32
        for ri, (rr, y) in enumerate(prof):
            for j in range(m):
                q = j / m * math.tau
                dent = 0.0045 * math.exp(-((math.sin((q - 1.1 - i * 2.0) * 0.5)) / 0.16) ** 2 - ((y - 0.022) / 0.016) ** 2) * (rr > 0.01)
                verts.append(np.array((math.cos(q) * (rr - dent), y, math.sin(q) * (rr - dent))))
                rimmed = 0.62 * smooth(0.074, 0.081, y) + 0.5 * smooth(0.006, 0.0, y)
                chip = math.exp(-((math.sin((q - 1.1 - i * 2.0) * 0.5)) / 0.12) ** 2 - ((y - 0.024) / 0.012) ** 2)
                wear.append(0.08 + rimmed * (0.6 + fbm(math.cos(q) * 1.5, i, math.sin(q) * 1.5, 1.8)) + chip * 1.2 + (0.35 if ri > 11 else 0.0))
        for ri in range(len(prof) - 1):
            for j in range(m):
                faces.append([ri * m + j, (ri + 1) * m + j, (ri + 1) * m + (j + 1) % m, ri * m + (j + 1) % m])
                uvs.append([(j * 0.0078, ri * 0.012), (j * 0.0078, ri * 0.012 + 0.012), (j * 0.0078 + 0.0078, ri * 0.012 + 0.012), (j * 0.0078 + 0.0078, ri * 0.012)])
        s.add(verts, faces, uvs, "enamel", wear)
        hand = [(0.0395, 0.068), (0.05, 0.0705), (0.0605, 0.066), (0.064, 0.052), (0.0605, 0.036), (0.051, 0.0235), (0.0392, 0.02)]
        pts = curve([(a, b, 0.0) for a, b in hand], 16)
        for side in (-0.0026, 0.0026):
            s.tube([p + Z * side for p in pts], 0.003, 7, "enamel", [0.25 + 0.6 * max(0.0, fbm(p[1] * 40, i, side * 300, 1.0)) for p in pts])
        done(s, 0.06)

# ---------------------------------------------------------------- the shelf they stand on: a bed board on two crate ends
if wanted("shelf"):      # x out of the wall, z along it; the wall is at x = 0
    s = Part("shelf")
    top = 0.5
    for x, w in ((0.075, 0.142), (0.232, 0.15)):
        s.board((w, 0.022, 0.66 - x * 0.12), ((x, top - 0.011, 0.01 * (x > 0.1)), X, Y, Z), "wood", 0.25, 0.004, 0.5)
    for z in (-0.27, 0.27):
        for x, w in ((0.06, 0.09), (0.16, 0.095), (0.262, 0.088)):
            s.tone = random.uniform(0.35, 0.65)
            s.board((w, top - 0.024 - random.uniform(0, 0.006), 0.016), ((x, (top - 0.026) * 0.5, z), X, Y, Z), "wood", 0.35, 0.003, 0.5, False)
        for y in (0.07, 0.4):
            s.board((0.27, 0.05, 0.014), ((0.155, y, z - math.copysign(0.016, z)), X, Y, Z), "wood", 0.3, 0.003, 0.5)
    s.tone = 0.5
    s.board((0.02, 0.085, 0.56), ((0.298, top - 0.066, 0), X, Y, Z), "wood", 0.2, 0.003, 0.6)
    s.board((0.25, 0.016, 0.52), ((0.15, 0.185, 0.0), X, Y, Z), "wood", 0.35, 0.003, 0.4)
    for z in (-0.25, -0.02, 0.24):
        for x in (0.05, 0.22):
            s.lathe([(0.0, 0.0), (0.0036, 0.0), (0.003, 0.0016), (0.0, 0.002)], 7, "iron", (x, top, z + random.uniform(-0.01, 0.01)), 0.5)
    for i in range(4):      # a nail for each spoon
        z = -0.17 + i * 0.1
        s.tube([(0.3, top - 0.045, z), (0.317, top - 0.043, z), (0.322, top - 0.036, z)], [0.0016, 0.0015, 0.0013], 5, "iron", 0.6)
    s.shade(0.25, 24, 0.0)
    s.object()

# ---------------------------------------------------------------- the bedside locker: sheet steel, painted twice
if wanted("locker"):      # 0.42 x 0.38 x 0.7, front +z
    s = Part("locker")
    W, D, H = 0.42, 0.37, 0.7
    for sx in (-1, 1):
        s.board((0.012, H - 0.09, D), ((sx * (W * 0.5 - 0.006), 0.07 + (H - 0.09) * 0.5, 0), X, Y, Z), "enamel", 0.32, 0.004, 1.0)
    s.board((W - 0.012, H - 0.09, 0.01), ((0, 0.07 + (H - 0.09) * 0.5, -D * 0.5 + 0.006), X, Y, Z), "enamel", 0.4, 0.003, 0.8)
    s.board((W + 0.024, 0.022, D + 0.02), ((0, H - 0.011, 0.004), X, Y, Z), "enamel", 0.3, 0.008, 1.0)
    for y in (0.08, 0.44):
        s.board((W - 0.026, 0.01, D - 0.02), ((0, y, 0), X, Y, Z), "enamel", 0.55, 0.003, 0.7)
    # The drawer, pulled a hand's width out and left.
    out = 0.06
    s.board((W - 0.034, 0.155, 0.016), ((0.002, 0.572, D * 0.5 - 0.004 + out), X, Y, Z), "enamel", 0.25, 0.005, 1.1)
    for sx in (-1, 1):
        s.board((0.008, 0.115, D - 0.05), ((sx * (W * 0.5 - 0.03), 0.56, out - 0.02), X, Y, Z), "enamel", 0.6, 0.002, 0.6)
    s.board((W - 0.06, 0.006, D - 0.05), ((0, 0.506, out - 0.02), X, Y, Z), "enamel", 0.7, 0.002, 0.5)
    for y, z in ((0.575, D * 0.5 + 0.006 + out),):
        s.tube(curve([(-0.045, y, z), (-0.043, y - 0.004, z + 0.02), (0.0, y - 0.008, z + 0.026), (0.043, y - 0.004, z + 0.02), (0.045, y, z)], 14), 0.0036, 7, "steel", 0.5)
    # And the door on its one good hinge.
    q = 0.62
    dx, dz = np.array((math.cos(q), 0.045, math.sin(q))), np.array((-math.sin(q), 0.0, math.cos(q)))
    hinge = np.array((-W * 0.5 + 0.014, 0.255, D * 0.5 + 0.002))
    ln = W - 0.03
    s.board((ln, 0.33, 0.015), (hinge + dx * ln * 0.5, unit(dx), Y, dz), "enamel", 0.3, 0.005, 1.1)
    s.board((ln - 0.07, 0.25, 0.004), (hinge + dx * ln * 0.5 + dz * 0.0085, unit(dx), Y, dz), "enamel", 0.35, 0.002, 0.9)
    s.lathe([(0.0, 0.0), (0.006, 0.0), (0.005, 0.01), (0.011, 0.018), (0.01, 0.026), (0.0, 0.029)], 12, "steel", hinge + dx * (ln - 0.035) + dz * 0.008, 0.6, (unit(dx), dz, Y))
    for y in (0.13, 0.38):
        s.lathe([(0.0, 0.0), (0.0042, 0.0), (0.0042, 0.045), (0.0, 0.045)], 8, "iron", hinge + Y * (y - 0.255 - 0.022), 0.5)
    for sx in (-1, 1):
        for sz in (-1, 1):
            s.tube([(sx * 0.185, 0.0, sz * 0.155), (sx * 0.182, 0.08, sz * 0.15)], [0.011, 0.013], 9, "iron", 0.6)
            s.lathe([(0.0, 0.0), (0.014, 0.0), (0.015, 0.012), (0.0, 0.016)], 10, "rubber", (sx * 0.185, 0.0, sz * 0.155), 0.4)
    s.shade(0.25, 26, 0.0)
    s.object()

# ---------------------------------------------------------------- the drip stand
if wanted("drip"):
    s = Part("drip")
    for k in range(5):
        an = k / 5 * math.tau + 0.2
        d, side = np.array((math.cos(an), 0.0, math.sin(an))), np.array((-math.sin(an), 0.0, math.cos(an)))
        s.tube(curve([d * 0.0 + Y * 0.135, d * 0.05 + Y * 0.125, d * 0.16 + Y * 0.082, d * 0.27 + Y * 0.058], 9), [0.0125] * 6 + [0.0115, 0.011, 0.0105, 0.0095], 8, "enamel", 0.45)
        c = d * 0.268 + Y * 0.022 + side * 0.006
        s.tube([d * 0.268 + Y * 0.06, d * 0.27 + Y * 0.045], 0.0065, 7, "iron", 0.6)
        for off in (-0.009, 0.009):
            s.lathe([(0.0, -0.0035), (0.018, -0.0035), (0.0215, -0.002), (0.0215, 0.002), (0.018, 0.0035), (0.0, 0.0035)], 14, "rubber", c + side * off, 0.3, (d, side, Y))
        s.tube([c - side * 0.013, c + side * 0.013], 0.0028, 5, "iron", 0.7)
    s.lathe([(0.0, 0.1), (0.024, 0.1), (0.027, 0.112), (0.027, 0.15), (0.018, 0.168), (0.0, 0.17)], 14, "iron", (0, 0, 0), 0.5)
    s.tube([(0, 0.1, 0), (0, 1.12, 0)], 0.0125, 12, "enamel", [0.7, 0.35])
    s.lathe([(0.0, 0.0), (0.0135, 0.0), (0.019, 0.004), (0.02, 0.03), (0.015, 0.036), (0.0, 0.037)], 12, "steel", (0, 1.1, 0), 0.6)
    s.tube([(0.018, 1.118, 0), (0.044, 1.118, 0.004)], 0.0032, 6, "steel", 0.5)      # the wing screw, never quite tight
    s.lathe([(0.0, -0.013), (0.003, -0.012), (0.0036, 0.0), (0.003, 0.012), (0.0, 0.013)], 8, "steel", (0.046, 1.118, 0.004), 0.5)
    s.tube([(0, 1.1, 0), (0.005, 1.5, 0.004), (0.014, 1.86, 0.01)], 0.0078, 10, "steel", 0.55)
    for sg in (-1, 1):
        s.tube(curve([(0.013, 1.845, 0.01), (0.013 + sg * 0.05, 1.872, 0.01), (0.013 + sg * 0.1, 1.862, 0.01), (0.013 + sg * 0.118, 1.838, 0.01), (0.013 + sg * 0.105, 1.818, 0.01), (0.013 + sg * 0.09, 1.828, 0.01)], 18), 0.0038, 7, "steel", 0.5)
    hook = np.array((0.013 + 0.103, 1.818, 0.01))
    b0 = hook - Y * 0.245
    for sg in (-1, 1):
        s.tube(curve([hook + X * sg * 0.002, hook + np.array((sg * 0.02, -0.022, 0)), hook + np.array((sg * 0.032, -0.05, 0)), b0 + np.array((sg * 0.042, 0.165, 0))], 10), 0.0011, 4, "steel", 0.6)
    s.lathe([(0.0, 0.0), (0.0125, 0.0), (0.0135, 0.018), (0.0165, 0.026), (0.037, 0.05), (0.0415, 0.068), (0.042, 0.17), (0.0385, 0.183), (0.03, 0.187), (0.0, 0.183)], 26, "pane", b0, 0.4)
    s.lathe([(0.0, 0.02), (0.0145, 0.026), (0.035, 0.05), (0.0385, 0.068), (0.0388, 0.083), (0.0, 0.084)], 20, "silt", b0, 0.4)
    s.lathe([(0.0, -0.012), (0.0095, -0.012), (0.0105, -0.002), (0.0135, 0.0), (0.0135, 0.006), (0.0, 0.007)], 12, "rubber", b0, 0.3)
    s.box((0.052, 0.045, 0.0008), (b0 + np.array((0, 0.12, 0.0424)), X, Y, Z), "paper", 0.7)
    path = [b0 - Y * 0.012]
    for k in range(1, 40):      # its line runs down, over the floor, and stops at nothing
        t = k / 39
        down = min(t / 0.62, 1.0)
        y = lerp(b0[1] - 0.012, 0.0035, down ** 0.92)
        far = max(t - 0.56, 0.0)
        path.append(np.array((b0[0] + 0.05 * math.sin(t * 6.0) + far * 1.5, max(y, 0.0035), 0.01 + 0.06 * t + 0.13 * math.sin(far * 13.0))))
    s.tube(path, 0.0026, 6, "tubing", 0.4)
    s.lathe([(0.0, 0.0), (0.0065, 0.002), (0.0075, 0.04), (0.005, 0.046), (0.0, 0.047)], 10, "pane", b0 - Y * 0.075, 0.4)
    s.lathe([(0.0, 0.0), (0.0026, 0.0), (0.0026, 0.014), (0.0008, 0.016), (0.0006, 0.045), (0.0, 0.045)], 7, "steel", path[-1] + Y * 0.0008, 0.4, (Y, X, Z))
    s.shade(0.12, 20, 0.0)
    s.object()

# ---------------------------------------------------------------- the lamp over the beds. Origin on the ceiling.
if wanted("pendant"):
    s = Part("pendant")
    s.lathe([(0.0, 0.002), (0.052, 0.002), (0.053, -0.006), (0.04, -0.016), (0.022, -0.03), (0.01, -0.034), (0.0, -0.034)][::-1], 20, "rubber", g=0.4)
    s.tube(curve([(0, -0.02, 0), (0.006, -0.2, 0.004), (-0.004, -0.42, 0.0), (0, -0.57, 0)], 14), 0.0036, 6, "cable", 0.2)
    tip = 0.09      # it hangs crooked
    ax, ay = np.array((math.cos(tip), math.sin(tip), 0)), np.array((-math.sin(tip), math.cos(tip), 0))
    c = np.array((0, -0.57, 0))
    s.lathe([(0.0, 0.012), (0.009, 0.012), (0.014, 0.0), (0.027, -0.012), (0.03, -0.06), (0.036, -0.072), (0.036, -0.08), (0.0, -0.08)][::-1], 18, "steel", c, 0.6, (ax, ay, Z))
    prof = [(0.034, -0.07), (0.052, -0.076), (0.075, -0.092), (0.12, -0.118), (0.165, -0.15), (0.186, -0.172), (0.19, -0.178), (0.1885, -0.183), (0.184, -0.1805), (0.18, -0.1745), (0.16, -0.1535), (0.116, -0.121), (0.072, -0.0955), (0.05, -0.0795), (0.032, -0.074)]
    m = 44
    verts, wear, faces, uvs = [], [], [], []
    for ri, (rr, y) in enumerate(prof):
        for j in range(m):
            q = j / m * math.tau
            dent = 0.02 * math.exp(-((math.sin((q - 0.7) * 0.5)) / 0.1) ** 2) * smooth(0.1, 0.19, rr)
            r2 = rr - dent
            verts.append(c + ax * math.cos(q) * r2 + Z * math.sin(q) * r2 + ay * (y + dent * 0.35))
            chips = max(0.0, fbm(math.cos(q) * rr * 9, ri * 0.05, math.sin(q) * rr * 9, 1.6))
            wear.append(0.12 + 0.85 * smooth(0.165, 0.19, rr) * (0.5 + fbm(math.cos(q) * 2, 0, math.sin(q) * 2, 1.5)) + 0.5 * chips + 0.6 * smooth(0.05, 0.034, rr) + 40.0 * dent * 0.6)
    for ri in range(len(prof) - 1):
        for j in range(m):
            f = [ri * m + j, (ri + 1) * m + j, (ri + 1) * m + (j + 1) % m, ri * m + (j + 1) % m][::-1]
            faces.append(f)
            uvs.append([(math.atan2(verts[i][2], verts[i][0]) * 0.15, prof[i // m][0] + (0.3 if i // m > 7 else 0)) for i in f])
    s.add(verts, faces, uvs, "enamel", wear)
    s.lathe([(0.0, -0.205), (0.010, -0.2035), (0.019, -0.198), (0.026, -0.188), (0.0302, -0.174), (0.0312, -0.160), (0.0285, -0.143), (0.022, -0.126), (0.0165, -0.112), (0.0142, -0.098), (0.0135, -0.08)], 24, "bulb", c, 0.3, (ax, ay, Z), closed=False)
    s.shade(0.14, 22, None)
    s.object()

if OUT:
    preview(OUT, LOOK, 0.3, ((0.6, 0.55), (-0.5, 0.75)))
else:
    export(ARGS[0])
