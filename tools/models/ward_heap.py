"""What fills the nest: everything soft in the building, carried here one piece at a time for fifty years
and laid round the bed; and what has grown through it from the thing that lies there.

blender -b --factory-startup -P tools/models/ward_heap.py -- assets/models/own/ward/heap.glb [--look=x] [--out=folder]
Same origin and bearings as ward_nest.py. Every cloth fell on the ones before it.
"""
import math
import os
import random
import sys
import time

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bedding import lay_down, pillow_at, slab
from meshkit import Part, curve, export, fbm, lerp, preview, smooth, start, unit
from nest_shape import AXIS, MOUTH, OPEN, UPW, abed, corner, cross, dome, lining, lip

ARGS = sys.argv[sys.argv.index("--") + 1:]
OUT = next((a[6:] for a in ARGS if a.startswith("--out=")), "")
start()
random.seed(511)
T0 = time.time()
heap = Part("nest_heap")
growth = Part("nest_growth")
YAW = math.atan2(-AXIS[2], AXIS[0])      # how far the bed is turned from x

# What is already there when the first piece lands: the trodden floor, the ring of sticks, the bed.
ground = Part("ground")
ground.sheet(48, 16, lining, "x")
ground.sheet(40, 10, lambda s, t: (cross(OPEN + (s - 0.5) * 3.7, t * math.pi, 1.1), (s, t), 0, 0), "x")
bed = Part("bed")
bed.cushion((1.30, 0.15, 0.60), (12, 1, 6), 0.05, "x", lambda q, _: abed(q[0], q[1] + 0.075, q[2]))
hood = Part("hood")
hood.sheet(30, 12, lambda s, t: (dome(s * math.pi, lerp(0.0, lip(s * math.pi) - 0.1, t), 0.86), (s, t), 0, 0), "x")
solids = [ground, bed]


def pack(part, v0, f0):
    """What was just added, as something for the next cloth to land on."""
    solids.append((part.v[v0:], [[i - v0 for i in f] for f in part.f[f0:]]))


def pillow(x, z, y, turn, plump, mat, lean=0.0, squash=1.0):
    v0, f0 = len(heap.v), len(heap.f)
    heap.tone = random.uniform(0.25, 0.7)
    at = abed(x, y, z)
    c, s = math.cos(lean), math.sin(lean)
    ax, az = math.cos(-YAW - turn), -math.sin(-YAW - turn)
    def sink(q, p):
        d = q - at
        along = d[0] * -az + d[2] * ax      # tipped about its long side
        h = d[1] * squash + 0.014 * fbm(q[0], q[1], q[2], 4.0)
        r = at + np.array((d[0] - along * -az * (1 - c), h * c + along * s, d[2] - along * ax * (1 - c)))
        r[1] = max(r[1], 0.012)
        return corner(r)
    pillow_at(heap, at, plump, YAW + turn, mat, sink, 13)
    pack(heap, v0, f0)


def roll(x, z, y, turn, r, ln, mat):
    """A blanket somebody once rolled up and tied, gone soft."""
    v0, f0 = len(heap.v), len(heap.f)
    heap.tone = random.uniform(0.3, 0.65)
    d = AXIS * math.cos(turn) + MOUTH * math.sin(turn)
    side = np.cross(UPW, d)
    at, seed = abed(x, y, z), random.random() * 9
    ties = (0.24, 0.74)
    def spot(a, s, k=1.0):
        t = (s - 0.5) * ln
        rr = r * k * (1.0 + 0.10 * fbm(s * 3, math.cos(a), seed, 1.4) + 0.05 * fbm(s * 9, a, seed, 1.0) - 0.22 * sum(math.exp(-((s - q) / 0.03) ** 2) for q in ties))
        p = at + d * t + side * math.cos(a) * rr * 1.12 + UPW * (math.sin(a) * rr * 0.86 - 0.02 * (2 * s - 1) ** 2)
        p[1] = max(p[1], 0.01)
        return corner(p)
    def skin(s, t):
        a = t * math.tau
        lap = 0.035 * r / 0.09 * smooth(0.0, 0.05, t) if t < 0.5 else 0.035 * r / 0.09      # the loose edge lies over the rest
        return spot(a, s, 1.0 + lap), (s * ln, a * r), 0.16 + 0.25 * max(0, fbm(s * 3, a, seed, 1.5)), 0.0
    heap.sheet(14, 16, skin, mat)
    for e in (0.0, 1.0):      # its end: the turns one inside the other
        def end(s, t):
            a, q = s * math.tau, (1 - t) * 0.99
            turnq = (q * 4.5 + s) % 1.0
            p = spot(a, e, max(q, 0.02))
            return p + d * (1 if e else -1) * (0.016 * abs(math.sin(turnq * math.pi)) - 0.014 * (1 - q)), (a * r * q, q * r * 4), 0.2 + 0.3 * (turnq < 0.2), 0.0
        heap.sheet(18, 7, (lambda s, t: end(1 - s, t)) if e else end, mat)
    for q in ties:
        heap.tube([spot(k / 14 * math.tau, q, 1.03) for k in range(15)], 0.0045, 5, "gown", 0.4, caps=False)
    pack(heap, v0, f0)


def cloth(x, z, w, l, turn, mat, grow=0.16, n=34, frames=60, y=0.42, wild=0.9, bend=0.12, cut=None, wear=0.15, mass=0.25, hem=0.003, stripe=None):
    v0, f0 = len(heap.v), len(heap.f)
    heap.tone = random.uniform(0.3, 0.7)
    m = max(int(n * l / w), 8)
    lay_down(heap, n, m, w, l, abed(x, y, z), solids, mat, frames, (), bend, hem, wear, mass, YAW + turn, wild, True, stripe, grow=grow, cut=cut)
    for k in range(v0, len(heap.v)):
        heap.v[k] = corner(heap.v[k])
        heap.v[k][1] = max(heap.v[k][1], 0.006)
    pack(heap, v0, f0)
    print("cloth", mat, len(heap.f) - f0, "%.0fs" % (time.time() - T0), flush=True)


def dress(x, y):
    """For somebody of five: a bodice, puffed sleeves, a gathered skirt."""
    v = (y + 0.29) / 0.58
    if v < 0.36:
        return (abs(x) < 0.125 and not (v < 0.07 and abs(x) < 0.05)) or (0.03 < v < 0.24 and abs(x) < 0.2)
    return abs(x) < lerp(0.125, 0.27, smooth(0.36, 0.55, v))


def jumper(x, y):
    v = (y + 0.26) / 0.52
    return (abs(x) < 0.2 and not (v < 0.05 and abs(x) < 0.07)) or (0.04 + 0.35 * max(abs(x) - 0.2, 0) < v < 0.27 + 0.25 * max(abs(x) - 0.2, 0) and abs(x) < 0.42)


def trousers(x, y):
    v = (y + 0.36) / 0.72
    return abs(x) < 0.17 and (v < 0.32 or abs(x) > 0.02 + 0.05 * (v - 0.32))


# ---------------------------------------------------------------- the first layer: what holds its shape
roll(-0.10, -0.62, 0.17, 0.10, 0.105, 1.05, "blanket")
roll(-0.86, 0.02, 0.13, 1.42, 0.095, 0.72, "wool")
roll(0.42, 0.64, 0.10, -0.42, 0.080, 0.66, "wool")
pillow(0.86, -0.12, 0.11, 1.35, 0.95, "ticking", 0.25)
pillow(0.55, -0.55, 0.16, 0.5, 0.9, "linen", 0.5)
pillow(-0.55, 0.55, 0.09, -0.35, 0.8, "ticking", -0.12)
pillow(-0.62, -0.42, 0.15, 0.95, 0.9, "print", 0.45)
pillow(0.10, 0.60, 0.07, 0.12, 0.7, "linen", -0.18, 0.8)
print("stuffed %.0fs" % (time.time() - T0), flush=True)
# ---------------------------------------------------------------- then sheets, coats, curtains, whatever came to hand
cloth(-0.2, -0.60, 0.95, 0.60, 0.15, "linen", 0.34, 36)
cloth(0.72, -0.35, 0.68, 0.66, 0.9, "flannel", 0.32, 30)
cloth(-0.80, 0.22, 0.86, 0.76, -0.5, "blanket", 0.22, 30, bend=0.6, hem=0.0045)
cloth(0.05, 0.72, 0.88, 0.54, 0.08, "print", 0.36, 40)
cloth(0.80, 0.34, 0.76, 0.62, 0.55, "wool", 0.24, 28, bend=0.6, hem=0.0045)
cloth(-0.45, -0.55, 0.84, 0.52, 0.5, "knit", 0.16, 34, cut=jumper, bend=0.4, hem=0.006)
cloth(-0.42, 0.80, 0.34, 0.72, 0.9, "denim", 0.16, 18, cut=trousers, bend=0.3)
cloth(0.40, 0.72, 0.56, 0.58, -0.25, "check", 0.16, 32, cut=dress, hem=0.0025)
cloth(0.45, -0.62, 0.40, 0.66, 1.2, "gown", 0.36, 22)
cloth(-0.88, 0.42, 0.36, 0.36, 0.2, "check", 0.34, 18)
cloth(0.98, -0.02, 0.50, 0.40, 0.3, "linen", 0.36, 24)

# ---------------------------------------------------------------- what grows through it
tree = BVHTree.FromPolygons([Vector(p) for p in heap.v] + [Vector(p) for p in bed.v] + [Vector(p) for p in ground.v],
                            heap.f + [[i + len(heap.v) for i in f] for f in bed.f] + [[i + len(heap.v) + len(bed.v) for i in f] for f in ground.f])


def on_top(x, z, high=0.75):
    hit = tree.ray_cast(Vector((x, high, z)), Vector((0, -1, 0)), 2.0)
    if hit[0] is None:
        return np.array((x, 0.004, z)), UPW
    n = np.array(hit[1])
    return np.array(hit[0]), n if n[1] > 0 else -n


def creep(p, a, ln, r, depth=0, mat="tendril"):
    """A thread over the cloth: it dips under a fold here and there, forks, and thins to nothing."""
    n = max(int(ln / 0.042), 4)
    path, x, z = [], p[0], p[2]
    wander = random.uniform(-0.25, 0.25)
    for k in range(n + 1):
        q, up = on_top(x, z)
        q = q + up * (r * (1.0 - k / n) * 0.6 + 0.0025 - (0.014 if random.random() < 0.06 else 0.0))
        q[1] = max(q[1], 0.004)
        path.append(corner(q))
        a += wander * 0.45 + random.gauss(0, 0.17)
        x, z = x + math.cos(a) * ln / n, z + math.sin(a) * ln / n
        if depth < 2 and k > 1 and random.random() < 0.18:
            creep(q, a + random.choice((-1, 1)) * random.uniform(0.45, 0.95), ln * random.uniform(0.35, 0.7), max(r * (1 - k / n) * 0.8, 0.0009), depth + 1, "tendril")
    growth.tone = random.uniform(0.4, 0.75)
    growth.tube(path, [max(r * (1.0 - 0.85 * k / n) * (1.0 + 0.14 * math.sin(k * 1.7 + a)), 0.0005) for k in range(n + 1)], 4 if r > 0.004 else 3, mat, 0.2, caps=False)


def petal(at, out, up, size, seed, droop):
    """One lobe: fat, folded, its rim rolled and scalloped. The picture's upper half is its face, the lower half its gills."""
    side = unit(np.cross(up, out))
    up = np.cross(out, side)
    nu, nt = 10, 4
    lobes, reach = random.choice((2, 3, 3, 4)), random.uniform(0.75, 1.05)
    fold = random.uniform(0.15, 0.45)
    def pt(s, t, under):
        a = (s - 0.5) * 2.0 * reach
        scallop = 1.0 - 0.13 * abs(math.sin((s * lobes) * math.pi)) ** 0.5 * -1.0 - 0.13 + 0.06 * fbm(a * 2, seed, 0, 1.3)
        r = size * (0.10 + 0.90 * t) * scallop
        roll_ = smooth(0.62, 1.0, t)
        lift = size * (0.34 * t ** 1.5 - 0.30 * droop * t ** 3 + fold * (abs(s - 0.5) * 2) ** 2 * t + 0.09 * t * math.sin(s * lobes * math.tau + seed))
        thick = size * (0.10 + 0.12 * math.sin(min(t * 1.15, 1.0) * math.pi) + 0.07 * roll_) * math.sqrt(max(1.0 - t ** 6, 0.0))
        return at + (out * math.cos(a) + side * math.sin(a)) * r + up * (lift + (-0.6 if under else 0.4) * thick)
    for under in (False, True):
        growth.sheet(nu, nt, lambda s, t: (pt(1.0 - s if under else s, t, under), (0.04 + 0.92 * s, (0.48 * t + 0.01) if under else (0.51 + 0.48 * t)), 0.1, 0.0), "petal")


def rosette(at, out, count, big):
    """They come up through the cloth together and lean away from each other."""
    out = unit(out)
    side = unit(np.cross(out, UPW if abs(out[1]) < 0.9 else AXIS))
    up = np.cross(side, out)
    seed = random.random() * 9
    for k in range(count):
        a = k * 2.399 + seed
        q = math.sqrt((k + 0.4) / count)
        d = side * math.cos(a) + up * math.sin(a)
        growth.tone = random.uniform(0.4, 0.65)
        petal(at + d * big * 0.32 * q - out * big * 0.12 * q, unit(d * (0.35 + q) + out * (1.05 - 0.75 * q)), unit(out - d * 0.3), big * random.uniform(0.62, 1.1) * (0.7 + 0.3 * q), random.random() * 9, random.uniform(0.0, 0.9))
    for _ in range(max(count // 2, 2)):
        curl(at, unit(out + side * random.uniform(-0.9, 0.9) + up * random.uniform(-0.9, 0.9)), big * random.uniform(1.0, 2.4), big * random.uniform(0.045, 0.08))


def curl(p, d, ln, r):
    """A tendril: fat at the root, blunt at the tip, always feeling for something."""
    path, n = [np.array(p, float)], 9
    turn = unit(np.cross(d, [random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1)]))
    bend = random.uniform(0.5, 1.7) * random.choice((-1, 1))
    for k in range(n):
        d = unit(d + np.cross(turn, d) * bend * (k / n) ** 1.4 * 0.42 + np.array([random.gauss(0, 0.05) for _ in range(3)]))
        path.append(corner(np.maximum(path[-1] + d * ln / n, [-9, 0.004, -9])))
    growth.tone = random.uniform(0.45, 0.75)
    growth.tube(path, [r * (1.0 - 0.62 * (k / n) ** 1.2) * (1.0 + 0.10 * math.sin(k * 1.9)) for k in range(n + 1)], 5, "tendril", 0.15)


# Rooted where its head goes, and at the feet of the hood; from there dark veins, and from those the pale threads.
seats = [(0.80, -0.30, 8, 0.088), (0.95, 0.12, 5, 0.062), (0.34, -0.44, 6, 0.070), (-0.92, -0.22, 6, 0.074), (-0.36, 0.94, 4, 0.050), (0.74, 0.68, 6, 0.064), (-0.70, 0.50, 3, 0.040)]
for x, z, count, big in seats:
    q = abed(x, 0, z)
    p, n = on_top(q[0], q[2])
    rosette(p + n * big * 0.1, unit(n + MOUTH * 0.5 + UPW * 0.3), count, big)
    for _ in range(5):
        a = random.random() * math.tau
        creep(p, a, random.uniform(0.35, 0.8), random.uniform(0.0045, 0.0075), 0, "vein")
    for _ in range(7):
        creep(p, random.random() * math.tau, random.uniform(0.25, 0.7), random.uniform(0.0018, 0.0034), 1)
for tau, f, count, big in ((0.40, 88, 7, 0.080), (0.66, 74, 4, 0.052), (0.26, 58, 5, 0.066), (2.64, 90, 6, 0.072), (2.84, 66, 4, 0.054), (1.74, 100, 4, 0.046)):      # and on the wood
    p = dome(tau, math.radians(f), 1.05)
    rosette(p, unit(MOUTH * 0.8 + unit(p) * 0.6), count, big)
    for k in range(4):      # veins along the arch, binding it
        t0, f0, dt, df = tau, math.radians(f), random.choice((-1, 1)) * random.uniform(0.2, 0.6), random.uniform(-0.8, 0.15)
        path = [dome(min(max(t0 + dt * j / 12 + 0.03 * math.sin(j * 1.1 + k), 0.03), 3.1), max(f0 + df * j / 12, 0.05), 1.045) for j in range(13)]
        r = random.uniform(0.0025, 0.0055)
        growth.tone = random.uniform(0.4, 0.7)
        growth.tube(path, [r * (1 - 0.8 * j / 12) for j in range(13)], 5, "vein" if k < 2 else "tendril", 0.2, caps=False)
for _ in range(34):      # strung from the wood down to the cloth, as it lay there and got up again
    tau = random.uniform(0.2, 2.95)
    a = corner(dome(tau, lip(tau) - random.uniform(0.0, 0.9), 0.93))
    b, _n = on_top(a[0] * random.uniform(0.45, 0.95) + random.gauss(0, 0.06), a[2] * random.uniform(0.45, 0.95) + random.gauss(0, 0.06), max(a[1] - 0.03, 0.1))
    sag = np.linalg.norm(b - a) * random.uniform(0.04, 0.3)
    thick = random.random() < 0.22
    growth.tube([a + (b - a) * t + MOUTH * sag * 0.3 * 4 * t * (1 - t) - UPW * sag * 4 * t * (1 - t) for t in (0, 0.12, 0.3, 0.5, 0.7, 0.88, 1)], [0.0035, 0.0018, 0.0011, 0.0009, 0.0011, 0.0018, 0.003] if thick else 0.0006, 4 if thick else 3, "tendril" if thick else "silk", caps=False)
for _ in range(44):      # and spun across the mouth, fine as spit
    tau = random.uniform(0.15, 0.85) if random.random() < 0.55 else random.uniform(2.35, 3.0)
    a = dome(tau, lip(tau) - random.uniform(0.0, 0.5), 0.98)
    b = dome(tau + random.uniform(-0.22, 0.22), lip(tau) - random.uniform(0.0, 0.7), random.uniform(0.86, 1.0))
    sag = np.linalg.norm(b - a) * random.uniform(0.05, 0.3)
    growth.tube([a + (b - a) * t - UPW * sag * 4 * t * (1 - t) for t in (0, 0.25, 0.5, 0.75, 1)], 0.00055, 3, "silk", 0.0, caps=False)
print("grown %.0fs" % (time.time() - T0), flush=True)

heap.shade(0.4, 22, 0.0, beside=hood)
growth.shade(0.12, 14, None, beside=heap)
for part, keep in ((heap, 0.6), (growth, 0.7)):
    part.object(keep)
if OUT:
    import bpy
    whole = [bpy.data.objects[n] for n in ("nest_heap", "nest_growth")]
    bpy.ops.object.select_all(action="DESELECT")
    for ob in whole:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = whole[0]
    bpy.ops.object.join()
    m = MOUTH
    y0 = math.atan2(m[0], m[2])
    preview(OUT, ["nest_heap"], 1.7, ((y0, 0.6), (y0 + 0.3, 0.55), (y0 - 0.5, 0.8)), (960, 720), 24, near=(0.15, -0.3, 0.12))
else:
    export(ARGS[0])
print("done %.0fs" % (time.time() - T0), flush=True)
