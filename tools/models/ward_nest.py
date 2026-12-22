"""The nest in the ward: a child's bed remade by something that has forgotten what a bed is.

blender -b --factory-startup -P tools/models/ward_nest.py -- assets/models/own/ward/nest.glb [--look=nest] [--out=folder]
A woven shelter in the corner, open towards the room, origin on the floor (DressWard.NEST says where). Under it, laid out
the way a bed is laid out: a mattress, a pillow end, a cover pushed under at the sides. What lives here sheds: the frills
and threads that grow on it have rooted in the branches it leans on. Bearings: 0 = east, 90 degrees = south.
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bedding import mattress, slab
from meshkit import Part, curve, drape, export, fbm, grid, lerp, preview, smooth, start, unit

ARGS = sys.argv[sys.argv.index("--") + 1:]
LOOK = next((a[7:].split(",") for a in ARGS if a.startswith("--look=")), [])
OUT = next((a[6:] for a in ARGS if a.startswith("--out=")), "")
start()
random.seed(1047)
X, UPW, Z = np.eye(3)
OPEN = math.radians(50)                                          # which way its mouth faces
MOUTH = np.array([math.cos(OPEN), 0.0, math.sin(OPEN)])
AXIS = np.array([math.cos(OPEN - math.pi / 2), 0.0, math.sin(OPEN - math.pi / 2)])   # from foot to foot, right as you face it
WIDE, TALL, DEEP = 1.08, 1.13, 1.1

nest = Part("nest")            # boughs, cloth, what throws a shadow
fine = Part("nest_fine")       # twigs, threads, flex
growth = Part("nest_growth")   # what has come off it and taken root


def dome(tau, f, k=1.0, foot=0.0):
    """On the hood: tau runs over the arch from the right foot (0) to the left (pi),
    f tilts the arch from the floor behind (0) up to the lip over the mouth."""
    c, s = math.cos(f), math.sin(f)
    out = 1.0 / math.sqrt((c / DEEP) ** 2 + (s / TALL) ** 2)
    ring = -MOUTH * c + UPW * s
    p = AXIS * (math.cos(tau) * WIDE * k) + ring * (max(math.sin(tau), 0.0) ** 0.85 * out * k)
    p = p + MOUTH * foot * (1.0 - math.sin(tau)) ** 2
    p = p + unit(p + 1e-6) * 0.045 * fbm(p[0], p[1], p[2], 1.6)
    p[1] = max(p[1], 0.008)
    return p


def lip(tau):
    return math.radians(99 + 8.0 * fbm(math.cos(tau), math.sin(tau), 2.0, 1.8))


def shaky(path, amount, seed, low=0.007):
    out = []
    for p in path:
        q = np.array([fbm(p[0], p[1], p[2] + seed * 3.0, 4.5), fbm(p[1], p[2], p[0] + seed * 5.0, 4.5), fbm(p[2], p[0], p[1] - seed, 4.5)])
        r = p + q * amount
        r[1] = max(r[1], low)
        out.append(r)
    return out


def corner(p):      # it fills its corner: nothing may poke through the two walls behind it
    p[0], p[2] = max(p[0], -1.185 + 0.02 * p[1]), max(p[2], -1.285 + 0.02 * p[1])
    return p


def stick(path, r0, r1, mat="bark", g=0.0, amount=0.05, seed=0.0, ends=("snap", "taper")):
    path = [corner(p) for p in shaky(path, amount, seed, r0 * 0.7)]
    big = r0 > 0.0095
    part = nest if big else fine
    part.tone = min(max(random.gauss(0.5, 0.2), 0.05), 0.95)      # they came from different trees, in different years
    if r0 > 0.0055:
        part.limb(path, r0, r1, 9 if r0 > 0.02 else (6 if big else 4), mat, g, ends, "heart", 1.0, 0.7)
    else:
        n = len(path) - 1
        part.tube(path, [lerp(r0, r1, (i / n) ** 0.8) for i in range(n + 1)], 4, mat, g)
    part.tone = 0.5


# The arches, foot to foot; they spring from a spread of ground, not from a point.
for i in range(58):
    f = math.radians(lerp(8, 101, random.random() ** 0.6))
    t0, t1 = random.uniform(-0.02, 0.5) * random.random(), math.pi - random.uniform(-0.02, 0.5) * random.random()
    if random.random() < 0.35:      # many only make it part of the way
        t1 = t0 + random.uniform(0.9, 2.2)
    if random.random() < 0.5:
        t0, t1 = math.pi - t0, math.pi - t1
    thick = random.uniform(0.008, 0.021) if i > 8 else random.uniform(0.024, 0.037)
    if i <= 8:
        f = math.radians((101, 96, 84, 66, 48, 100, 30, 75, 92)[i])
    ph, foot, k = random.random() * 9.0, random.uniform(-0.32, 0.3), random.uniform(0.95, 1.06)
    n = max(int(abs(t1 - t0) * 8), 6)
    stick([dome(lerp(t0, t1, j / n), f + 0.08 * math.sin(j * 0.55 + ph), k + 0.035 * math.sin(lerp(t0, t1, j / n) * 9.0 + ph), foot) for j in range(n + 1)],
          thick, thick * 0.4, "bark", random.uniform(0.0, 0.5), 0.05, ph)
# The other way: up the back and out over the lip.
for i in range(74):
    tau = random.uniform(0.12, math.pi - 0.12)
    f1 = lip(tau) + math.radians(random.uniform(-14, 12))
    f0 = math.radians(random.uniform(0, 45) * random.random())
    ph, k, lean = random.random() * 9.0, random.uniform(0.96, 1.07), random.uniform(-0.35, 0.35)
    thick = random.uniform(0.006, 0.0165)
    stick([dome(min(max(tau + lean * (j / 9 - 0.5), 0.02), 3.12), lerp(f0, f1, j / 9), k + 0.035 * math.sin(j * 1.2 + ph)) for j in range(10)],
          thick, thick * 0.4, "bark", random.uniform(0.0, 0.5), 0.05, ph, ("snap", random.choice(("snap", "taper"))))
# Sticks stood against it outside, thick at both feet: they give it its shaggy edge.
for i in range(66):
    right = i % 5 < 3
    tau = random.uniform(0.12, 0.85) if right else math.pi - random.uniform(0.12, 0.8)
    top = dome(tau + random.uniform(-0.1, 0.35) * (1 if right else -1), math.radians(random.uniform(50, 104)), 1.05)
    side = AXIS if right else -AXIS
    foot = side * random.uniform(1.12, 1.42) + MOUTH * random.uniform(-0.55, 0.3) + UPW * 0.008
    d = top - foot
    end = top + d * random.uniform(-0.1, 0.22)
    bow = unit(np.cross(d, UPW)) * random.uniform(-0.09, 0.09) + side * random.uniform(0.0, 0.08)
    r = random.uniform(0.0045, 0.0125)
    stick([foot + (end - foot) * (j / 7) + bow * math.sin(j / 7 * math.pi) for j in range(8)], r, r * 0.45, "bark", random.uniform(0.0, 0.4), 0.05, i, ("snap", random.choice(("snap", "taper", "taper"))))
for i in range(230):      # twigs, wherever there was a gap
    tau, f = random.uniform(0.05, 3.09), math.radians(random.uniform(8, 104))
    p = dome(tau, f, random.uniform(0.94, 1.05))
    n = unit(p)
    t = unit(np.cross(n, [random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1)]))
    d = unit(t + n * random.uniform(-0.12, 0.45))
    ln = random.uniform(0.1, 0.36)
    bend = np.array([random.uniform(-1, 1) for _ in range(3)]) * ln * 0.13
    r = random.uniform(0.0022, 0.0055)
    a = p - d * ln * 0.4
    fine.tone = random.uniform(0.15, 0.85)
    path = [corner(np.maximum(q, [-9, 0.004, -9])) for q in curve([a, a + d * ln * 0.35 + bend, a + d * ln * 0.7 + bend * 0.4, a + d * ln], 5)]
    fine.tube(path[::2] + path[-1:], [r, r * 0.9, r * 0.5, r * 0.25], 3, "bark", random.uniform(0.0, 0.4))
    if random.random() < 0.4:      # with a side shoot
        q = path[3]
        e = q + unit(d + n * 0.8 + bend * 5.0) * ln * 0.32
        fine.tube([q, (q + e) * 0.5 + bend * 0.1, e], [r * 0.6, r * 0.45, r * 0.15], 3, "bark", 0.2)
fine.tone = 0.5


def skin(s, t, k=0.9):
    """A matted dark inside, so the wall never shows through."""
    tau = s * math.pi
    p = dome(tau, lerp(0.0, lip(tau) - 0.05, t), k + 0.05 * fbm(s * 7.0, t * 7.0, 1.0, 1.0))
    return corner(p), (s * 3.0, t * 1.8), 0.3 + 0.6 * smooth(0.86, 1.0, t), 0.0


nest.sheet(30, 12, skin, "thatch")
for i in range(60):      # ends that stick through to the inside
    tau, f = random.uniform(0.25, 2.9), math.radians(random.uniform(12, 88))
    a, b = dome(tau, f, 0.89), dome(tau + random.uniform(-0.5, 0.5), f + random.uniform(-0.5, 0.5), random.uniform(0.74, 0.9))
    r = random.uniform(0.003, 0.009)
    fine.tone = random.uniform(0.1, 0.7)
    fine.tube(shaky([a, (a + b) * 0.5, b], 0.06, i), [r, r * 0.8, r * 0.4], 4, "bark", 0.1)
fine.tone = 0.5


def rim(a):
    """Half-ellipse in front of the mouth: radius and height at bearing a."""
    d = a - OPEN
    return 1.0 / math.sqrt((math.sin(d) / WIDE) ** 2 + (math.cos(d) / 0.98) ** 2), 0.1 + 0.19 * abs(math.sin(d)) ** 2.5


def cross(a, psi, k=1.0):
    r, h = rim(a)
    p = np.array([math.cos(a), 0.0, math.sin(a)]) * (r + 0.15 * k * math.cos(psi))
    p[1] = max(h * 0.5 + h * 0.52 * k * math.sin(psi), 0.006)
    return p


for i in range(40):
    a0 = OPEN + random.uniform(-1.75, 1.75)
    span = random.uniform(0.6, 1.9) * (1 if a0 < OPEN else -1)
    r0 = random.uniform(0.006, 0.019) if i > 5 else random.uniform(0.026, 0.04)
    psi, turns, k = random.uniform(-0.6, 3.6), random.uniform(0.6, 2.4) * random.choice((-1, 1)), random.uniform(0.75, 1.12)
    n = max(int(abs(span) * 10), 6)
    stick([cross(a0 + span * j / n, psi + turns * span * j / n, k) for j in range(n + 1)], r0, r0 * 0.4, "bark", 0.2 + 0.5 * random.random(), 0.04, i, ("snap", random.choice(("snap", "taper"))))


def bowl(x, z):
    """The floor of it: leaves trodden flat where the bed stands, banked up behind."""
    a = math.atan2(z, x)
    d = (a - OPEN + math.pi) % math.tau - math.pi
    r = math.hypot(x, z)
    edge, h = rim(OPEN + min(max(d, -1.57), 1.57))
    u = r / edge
    top = h * 0.8 * smooth(0.6, 0.98, u) * (1.0 - smooth(1.0, 1.2, u)) if abs(d) < 1.75 else 0.24 * smooth(0.5, 0.95, u)
    along, deep = x * AXIS[0] + z * AXIS[2], x * MOUTH[0] + z * MOUTH[2] - 0.02
    bed = smooth(0.8, 0.64, abs(along)) * smooth(0.46, 0.3, abs(deep))
    return max((0.05 * (1.0 - smooth(1.0, 1.2, u)) + top + 0.045 * fbm(x, 0.0, z, 4.5) + 0.02 * fbm(x, 4.0, z, 12.0)) * (1.0 - bed) + 0.03 * bed, 0.0)


def lining(s, t):
    a, r = s * math.tau, t * 1.26
    x, z = r * math.cos(a), r * math.sin(a)
    return corner(np.array((x, bowl(x, z) if t < 0.999 else -0.01, z))), (x, z), 0.45 + 0.5 * fbm(x, 5.0, z, 2.2), 0.0


nest.sheet(60, 22, lining, "lining")


# ---------------------------------------------------------------- the bed in it
def abed(x, y, z):
    return AXIS * x + MOUTH * (z + 0.02) + UPW * y


def cot(p, n):
    """Taken from a cot, and slept on by something four times too big for one."""
    z, y, x = p[0], p[1], p[2]
    lain = math.exp(-(x / 0.42) ** 2 - (z / 0.24) ** 2)
    end = smooth(0.42, 0.62, abs(x))
    return abed(x * 1.02, 0.074 + y * (1.0 - 0.5 * lain * (y > 0)) * (1.0 - 0.25 * end) + 0.03 * fbm(x, 0.0, z, 2.6) - 0.018 * lain - 0.02 * end * (y > 0), z * (1.0 + 0.05 * fbm(x, 6.0, 0.0, 2.5)) + 0.03 * fbm(x, 3.0, 0.0, 2.0))


nest.tone = 0.42
mattress(nest, cot, None, (0.6, 0.09, 1.28))
nest.tone = 0.5
floor = Part("floor")
floor.sheet(36, 14, lining, "x")
bed = Part("bed")
bed.cushion((0.61, 0.095, 1.29), (8, 1, 14), 0.03, "x", cot)
# The cover: two gowns sewn together. Turned down where the pillow is, pushed under at the sides.
nu, nv = 40, 38
pts, pins = [], []
for j in range(nv + 1):
    for i in range(nu + 1):
        x, z = lerp(0.3, -0.69, j / nv), (i / nu - 0.5) * 0.92
        pts.append(abed(x + 0.03 * fbm(z * 3.0, 0.0, 1.0, 1.0), 0.19 + 0.05 * abs(fbm(x * 2.2, 2.0, z * 2.2, 1.7)), z))
faces = grid(nu, nv)
rest = drape(pts, faces, [floor, bed], (), 46, 0.3, 10.0, 0.18, 0.005, False)
for k, p in enumerate(rest):      # the sides go under the mattress
    z = np.dot(p, MOUTH) - 0.02
    if abs(z) > 0.315 and p[1] < 0.1:
        rest[k] = p + MOUTH * (math.copysign(0.312, z) - z) * smooth(0.315, 0.34, abs(z)) * 0.9
uv = [(i / nu * 0.92, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
lain = [math.exp(-((j / nv - 0.35) / 0.3) ** 2 - ((i / nu - 0.5) / 0.26) ** 2) for j in range(nv + 1) for i in range(nu + 1)]
nest.thin.update(range(len(nest.v), len(nest.v) + len(rest)))
nest.add(rest, faces, [[uv[k] for k in f] for f in faces], "gown", [0.14 + 0.62 * w * (0.7 + 0.6 * fbm(q[0], 3.0, q[1], 5.0)) + 0.3 * smooth(0.95, 1.0, q[1]) for w, q in zip(lain, uv)])
nest.tube([rest[i] + UPW * 0.002 for i in range(nu + 1)], 0.0042, 5, "gown", 0.3, caps=False)
nest.tube([rest[nv * (nu + 1) + i] for i in range(nu + 1)], 0.003, 5, "gown", 0.6, caps=False)
for j in range(4, nv - 2, 1):      # the seam between them: long stitches, in flex, by something with no needle
    k = j * (nu + 1) + 19
    a, b = rest[k] + UPW * 0.003, rest[k + 2 + (nu + 1)] + UPW * 0.003
    if j % 2 == 0:
        nest.tube([a - UPW * 0.004, a + UPW * 0.0015, b + UPW * 0.0015, b - UPW * 0.004], 0.0014, 4, "cable", caps=False)


# ---------------------------------------------------------------- the gown hung over the mouth, like the hood of a cradle
def gown_mask(u, v):
    """The cut of it: a body, two short sleeves at the top, open all the way down the back."""
    x = (u - 0.5) * 1.04
    if v < 0.03 and abs(x) < 0.09:
        return False                        # the neck
    if abs(x) <= 0.29 + 0.03 * v:
        return True
    return 0.02 + (abs(x) - 0.29) * 0.2 < v < 0.24 + (abs(x) - 0.29) * 0.12


gu, gv = 46, 50
centre = dome(1.2, lip(1.2), 1.1)
along = unit(dome(1.32, lip(1.32)) - dome(1.08, lip(1.08)))
back = unit(-MOUTH * 0.9 + UPW * 0.1)
verts, index, uvs = [], {}, []
for j in range(gv + 1):
    for i in range(gu + 1):
        u, v = i / gu, j / gv
        if any(gown_mask(min(max(u + du / gu, 0), 1), min(max(v + dv / gv, 0), 1)) for du in (-0.5, 0.5) for dv in (-0.5, 0.5)):
            index[(i, j)] = len(verts)
            # Shoulders behind, hem in front; it falls from a hand's height above the lip.
            w = (0.4 - v) * 1.02
            lift = 0.1 + 0.035 * fbm(u * 3.0, v * 3.0, 2.0, 1.3) - 0.35 * max(w, 0.0) ** 1.3
            verts.append(centre + along * (u - 0.5) * 1.0 + back * w + UPW * lift)
            uvs.append((u * 1.04, v * 1.02))
gf = [[index[(i, j)], index[(i + 1, j)], index[(i + 1, j + 1)], index[(i, j + 1)]] for j in range(gv) for i in range(gu)
      if gown_mask((i + 0.5) / gu, (j + 0.5) / gv) and all(q in index for q in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)))]
shell = Part("shell")
shell.sheet(36, 16, lambda s, t: skin(s, t, 1.05), "x")
shell.tube([dome(0.1 + j / 30 * 2.94, lip(0.1 + j / 30 * 2.94) - 0.02, 1.02) for j in range(31)], 0.05, 8, "x")
grip = [index[q] for q in ((18, 6), (28, 6), (9, 8), (37, 8), (23, 4)) if q in index]
fall = drape(verts, gf, [shell, floor, bed], grip, 80, 0.28, 12.0, 0.16, 0.006, True)
torn = lambda q: 0.12 + 0.75 * smooth(0.84, 1.02, q[1] / 1.02 + 0.1 * fbm(q[0] * 5.0, 1.0, 0.0, 1.3)) + 0.45 * max(0.0, fbm(q[0] * 3.0, q[1] * 3.0, 4.0, 1.6) - 0.1)
base = len(nest.v)
nest.thin.update(range(base, base + len(fall)))
nest.add([corner(p) for p in fall], gf, [[uvs[k] for k in f] for f in gf], "gown", [torn(q) for q in uvs], [0.35 * smooth(0.6, 1.0, q[1] / 1.02) for q in uvs])
used = {}
for f in gf:
    for a, b in zip(f, f[1:] + f[:1]):
        used[(min(a, b), max(a, b))] = used.get((min(a, b), max(a, b)), 0) + 1
links = {}
for (a, b), c in used.items():
    if c == 1 and uvs[a][1] < 0.8 and uvs[b][1] < 0.8:      # bound edges; the hem below has gone
        links.setdefault(a, []).append(b)
        links.setdefault(b, []).append(a)
seen = set()
for first in [k for k, v in links.items() if len(v) == 1] + list(links):
    if first in seen:
        continue
    run, k = [first], first
    seen.add(first)
    while True:
        nxt = [q for q in links[k] if q not in seen]
        if not nxt:
            break
        k = nxt[0]
        seen.add(k)
        run.append(k)
    if len(run) > 3:
        nest.tube([nest.v[base + q] for q in run], 0.0026, 5, "gown", 0.25, caps=False)
for (i, j), ln in (((16, 1), 0.24), ((30, 1), 0.17), ((14, 14), 0.2)):      # its tapes
    if (i, j) in index:
        p = nest.v[base + index[(i, j)]].copy() + UPW * 0.004
        path = [p]
        for k in range(9):
            q = path[-1] + (MOUTH * 0.35 + along * random.uniform(-0.9, 0.9) - UPW * 0.75) * ln / 9
            path.append(q)
        nest.sheet(1, 9, lambda s, t: (path[int(round(t * 9))] + along * (s - 0.5) * 0.011, (s * 0.011, t * ln), 0.3, 0.1), "gown")

# ---------------------------------------------------------------- what else went into the weave
for tau, f, tip in ((0.55, 62, 0.3), (0.8, 92, -0.2), (2.5, 80, 0.25), (2.75, 55, -0.3), (1.95, 96, 0.9)):      # slats, bars from a bedhead
    p = dome(tau, math.radians(f), 1.05)
    d = unit(dome(tau + 0.3 * tip, math.radians(f + 12), 1.05) - dome(tau - 0.3 * tip, math.radians(f - 14), 1.05))
    z = unit(np.cross(d, unit(p)))
    ln = random.uniform(0.7, 0.95)
    nest.tone = random.uniform(0.35, 0.7)
    nest.board((ln, 0.013, 0.062), (p, d, np.cross(z, d), z), "wood", 0.2, 0.002, 0.5)
    for e in (-1, 1):      # split at the ends, where they were wrenched off
        for _ in range(5):
            q = p + d * e * ln * 0.49 + z * random.uniform(-0.028, 0.028)
            nest.tube([q - d * e * 0.02, q + d * e * random.uniform(0.01, 0.06) + z * random.uniform(-0.005, 0.005)], [0.005, 0.0008], 4, "heart", 0.2, caps=False)
nest.tone = 0.5
for tau in (0.62, 1.0, 2.05, 2.6):
    nest.tube(curve([dome(tau + 0.14 * math.sin(j * 1.8), math.radians(18 + j * 22), 1.05) for j in range(5)], 14), 0.0085, 8, "iron", [0.3 + 0.5 * random.random() for _ in range(15)])
for tau, f in ((0.9, 97), (1.75, 98), (2.35, 90), (0.5, 75)):      # springs
    p = dome(tau, math.radians(f), 1.04)
    n = unit(p)
    side = unit(np.cross(n, UPW))
    up = np.cross(side, n)
    fine.tube([p + n * (k / 40 * 0.1 - 0.02) + (side * math.cos(k / 40 * 4.2 * math.tau) + up * math.sin(k / 40 * 4.2 * math.tau)) * 0.028 * (0.75 + abs(k / 40 - 0.5)) for k in range(41)], 0.0022, 4, "iron", 0.6)
for i in range(5):      # flex, wound along the lip: this is what holds it together
    t0, span, ph = random.uniform(0.2, 1.4), random.uniform(1.0, 1.7), random.random() * 6.0
    pts = []
    for j in range(int(span * 44)):
        tau = t0 + j / 44
        c = dome(tau, lip(tau) - 0.03, 1.0)
        n, al = unit(c), unit(dome(tau + 0.05, lip(tau), 1.0) - c)
        w = ph + j * 0.62
        pts.append(c + (n * math.cos(w) + np.cross(n, al) * math.sin(w)) * (0.05 + 0.012 * math.sin(j * 0.3)))
    fine.tube(pts, random.uniform(0.0035, 0.0055), 5, "cable")
for tau, ln in ((0.35, 0.55), (2.7, 0.6)):      # and its ends, stripped to the copper
    p = dome(tau, lip(tau), 1.05)
    path = shaky([p + MOUTH * 0.12 * math.sin(j * 0.5) - UPW * j * ln / 12 for j in range(13)], 0.06, tau)
    fine.tube(path, 0.0045, 6, "cable")
    for k in range(4):
        fine.tube([path[-1], path[-1] + np.array((random.uniform(-0.01, 0.01), -0.02, random.uniform(-0.01, 0.01)))], [0.0009, 0.0006], 3, "brass")
for i in range(8):      # strips of cloth, knotted round and left to hang; one of them denim
    tau = random.uniform(0.35, 2.8)
    if 0.75 < tau < 1.7:
        tau += 1.0
    c = dome(tau, lip(tau) - random.uniform(0.0, 0.5), 1.05)
    w, ln, ph = random.uniform(0.025, 0.05), random.uniform(0.14, 0.42), random.random() * 9.0
    al = unit(dome(tau + 0.05, lip(tau), 1.0) - dome(tau - 0.05, lip(tau), 1.0))
    mat = ("linen", "gown", "denim")[i % 3]
    fine.tube([c + (unit(c) * math.cos(q * 0.7) + np.cross(unit(c), al) * math.sin(q * 0.7)) * 0.028 + al * 0.004 * q for q in range(11)], 0.008, 6, mat, 0.3)
    def tail(s, t):
        tw = 0.8 * math.sin(t * 5.0 + ph)
        p = c + (al * math.cos(tw) + MOUTH * math.sin(tw)) * (s - 0.5) * w * (1.0 - 0.3 * t) + MOUTH * (0.035 + 0.012 * math.sin(t * 9.0 + ph)) - UPW * t * ln
        p[1] = max(p[1], 0.01)
        return p, (s * w, t * ln), 0.3 + 0.6 * smooth(0.6, 1.0, t) + 0.3 * abs(s - 0.5), t * 0.4
    fine.sheet(3, 12, tail, mat)


# ---------------------------------------------------------------- what grows on it has taken root here
def frill(at, out, up, size, seed, dry):
    """One bracket: a wavy fan with thickness, folds that deepen to the rim. uv = (round it, out along it)."""
    side = unit(np.cross(up, out))
    up = np.cross(out, side)
    nu, nt, reach = 15, 4, random.uniform(1.15, 1.5)
    lobes = random.randint(3, 5)
    def pt(s, t, under):
        a = (s - 0.5) * 2.0 * reach
        wave = math.sin(a * lobes + seed)
        r = size * (0.86 + 0.13 * wave * t + 0.12 * fbm(a * 1.2, seed, 0.0, 1.0)) * (0.14 + 0.86 * t)
        lift = size * (0.3 * t ** 1.6 + 0.17 * t * t * math.sin(a * lobes * 2.0 + seed * 1.7) + 0.08 * t * fbm(a * 3.0, t, seed, 1.0) - 0.22 * dry * t ** 3)
        thick = size * lerp(0.17, 0.035, t ** 0.7) + 0.0012
        gill = 0.0014 * abs(math.sin(a * 26.0)) * smooth(0.05, 0.3, t) if under else 0.0
        rim = 0.45 if t > 0.99 else 1.0
        return at + (out * math.cos(a) + side * math.sin(a)) * r + up * (lift - (thick * rim + gill if under else thick * (1 - rim)))
    for under in (False, True):
        growth.sheet(nu, nt, lambda s, t: (pt(1.0 - s if under else s, t, under), (s * reach * 0.6 + seed, 0.02 + 0.96 * t), 0.3 * dry, 0.0), "frill")
    growth.thin.clear()
    for k in range(nu):      # close the rim
        a, b, c, d = pt(k / nu, 1.0, False), pt((k + 1) / nu, 1.0, False), pt((k + 1) / nu, 1.0, True), pt(k / nu, 1.0, True)
        growth.add([a, d, c, b], [[0, 1, 2, 3]], [[(seed, 0.98), (seed, 0.99), (seed + 0.03, 0.99), (seed + 0.03, 0.98)]], "frill")


def cluster(at, out, up, count, big, spread=0.03):
    """Stacked like roof tiles, biggest in the middle."""
    side = unit(np.cross(up, out))
    for k in range(count):
        u = k / max(count - 1, 1)
        growth.tone = random.uniform(0.35, 0.65)
        o = unit(out + side * random.uniform(-0.55, 0.55) + up * random.uniform(-0.1, 0.25))
        frill(at + up * (u - 0.5) * count * spread * 0.8 + side * random.uniform(-1.0, 1.0) * spread, o, unit(up + out * random.uniform(-0.3, 0.1)),
              big * (0.45 + 0.65 * math.sin(math.pi * (0.15 + 0.7 * u))) * random.uniform(0.8, 1.15), random.random() * 9.0, random.uniform(0.2, 1.0))
    growth.tone = 0.5


def tendril(p, d, ln, r, curl):
    path, n = [np.array(p, float)], 14
    d = unit(np.array(d, float))
    turn = unit(np.cross(d, [random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1)]))
    for k in range(n):
        w = curl * (k / n) ** 1.6
        d = unit(d + np.cross(turn, d) * w * 0.28 + np.array([random.gauss(0, 0.05) for _ in range(3)]))
        path.append(corner(np.maximum(path[-1] + d * ln / n, [-9, 0.004, -9])))
    growth.tone = random.uniform(0.35, 0.7)
    growth.tube(path, [r * (1.0 - 0.8 * (k / n) ** 1.3) * (1.0 + 0.12 * math.sin(k * 1.9)) for k in range(n + 1)], 5, "tendril", 0.2)
    growth.tone = 0.5


for tau, f, count, big in ((0.42, 88, 6, 0.075), (0.62, 74, 4, 0.05), (0.3, 60, 5, 0.06), (2.62, 90, 5, 0.06), (2.8, 70, 3, 0.045), (1.72, 99, 3, 0.04), (2.05, 97, 2, 0.032)):
    p = dome(tau, math.radians(f), 1.03)
    out = unit(MOUTH * 0.8 + unit(p) * 0.6 + AXIS * random.uniform(-0.3, 0.3))
    cluster(p, unit(out - UPW * out[1] * 0.7), UPW, count, big)
    for _ in range(2):
        tendril(p + out * 0.02, out + UPW * random.uniform(-0.6, 0.5) + AXIS * random.uniform(-0.6, 0.6), random.uniform(0.09, 0.24), random.uniform(0.003, 0.0062), random.uniform(0.6, 1.6) * random.choice((-1, 1)))
cluster(abed(0.7, 0.07, -0.18), unit(AXIS + MOUTH * 0.3), UPW, 4, 0.05, 0.02)      # by the pillow, where its head goes
cluster(abed(0.5, 0.06, 0.345), MOUTH, UPW, 3, 0.036, 0.016)
for _ in range(12):      # threads of it between the sticks and out over the leaves
    a = OPEN + random.uniform(-1.6, 1.6)
    p = cross(a, random.uniform(0.6, 1.6), 1.05)
    tendril(p, np.array((math.cos(a + 2.0), 0.0, math.sin(a + 2.0))) + UPW * 0.05, random.uniform(0.2, 0.5), random.uniform(0.0016, 0.0032), random.uniform(-0.5, 0.5))
for _ in range(46):      # and spun across the mouth, fine as spit
    tau = random.uniform(0.15, 0.85) if random.random() < 0.55 else random.uniform(2.35, 3.0)
    a = dome(tau, lip(tau) - random.uniform(0.0, 0.5), 0.98)
    b = dome(tau + random.uniform(-0.22, 0.22), lip(tau) - random.uniform(0.0, 0.7), random.uniform(0.86, 1.0))
    sag = np.linalg.norm(b - a) * random.uniform(0.05, 0.3)
    growth.tube([a + (b - a) * t - UPW * sag * 4 * t * (1 - t) for t in (0, 0.25, 0.5, 0.75, 1)], 0.00055, 3, "silk", 0.0, caps=False)

nest.shade(0.55, 22, 0.0, beside=fine)
fine.shade(0.4, 12, 0.0, beside=nest)
growth.shade(0.12, 18, None, beside=nest)
for part in (nest, fine, growth):
    part.object()
if OUT:
    import bpy
    whole = [bpy.data.objects[n] for n in ("nest", "nest_fine", "nest_growth")]
    bpy.ops.object.select_all(action="DESELECT")
    for ob in whole:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = whole[0]
    bpy.ops.object.join()
    m = MOUTH
    preview(OUT, ["nest"], 0.95, ((math.atan2(m[0], m[2]) * 1.0, 0.32), (math.atan2(m[0], m[2]) + 0.35, 0.3), (math.atan2(m[0], m[2]) - 0.2, 0.75)), (960, 720), 28, near=(0.45, -0.25, 0.55))
else:
    export(ARGS[0])
