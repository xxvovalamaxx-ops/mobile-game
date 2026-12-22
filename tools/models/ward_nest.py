"""The nest in the ward: a child's bed remade by something that has forgotten what a bed is.
With it the shelf of things it keeps, and a pair of shoes.

blender -b --factory-startup -P tools/models/ward_nest.py -- assets/models/own/ward_nest.glb
`nest`: a woven shelter in the corner, open towards the room, origin on the floor
(DressWard.NEST says where). Bearings: 0 = east, 90 degrees = south.
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Part, export, fbm, lerp, smooth, start, unit

start()
random.seed(1047)
UPW = np.array([0.0, 1.0, 0.0])
OPEN = math.radians(50)                                          # which way its mouth faces
MOUTH = np.array([math.cos(OPEN), 0.0, math.sin(OPEN)])
AXIS = np.array([math.cos(OPEN - math.pi / 2), 0.0, math.sin(OPEN - math.pi / 2)])   # from foot to foot, right as you face it
WIDE, TALL, DEEP = 1.08, 1.13, 1.1

nest = Part("nest")
fine = Part("nest_fine")      # everything too thin to throw a shadow worth drawing


def dome(tau, f, k=1.0, foot=0.0):
    """On the hood: tau runs over the arch from the right foot (0) to the left (pi),
    f tilts the arch from the floor behind (0) up to the lip over the mouth."""
    c, s = math.cos(f), math.sin(f)
    out = 1.0 / math.sqrt((c / DEEP) ** 2 + (s / TALL) ** 2)
    ring = -MOUTH * c + UPW * s
    p = AXIS * (math.cos(tau) * WIDE * k) + ring * (max(math.sin(tau), 0.0) ** 0.85 * out * k)
    p = p + MOUTH * foot * (1.0 - math.sin(tau)) ** 2
    q = 0.045 * fbm(p[0], p[1], p[2], 1.6)
    p = p + unit(p + 1e-6) * q
    p[1] = max(p[1], 0.008)
    return p


def lip(tau):
    return math.radians(99 + 8.0 * fbm(math.cos(tau), math.sin(tau), 2.0, 1.8))


def shaky(path, amount, seed, low=0.007):
    out = []
    for i, p in enumerate(path):
        q = np.array([fbm(p[0], p[1], p[2] + seed * 3.0, 4.5), fbm(p[1], p[2], p[0] + seed * 5.0, 4.5), fbm(p[2], p[0], p[1] - seed, 4.5)])
        r = p + q * amount
        r[1] = max(r[1], low)
        out.append(r)
    return out


def stick(path, r0, r1, sides, mat, g=0.0, amount=0.05, seed=0.0, into=None):
    path = shaky(path, amount, seed, r0 * 0.7)
    n = len(path) - 1
    (into or (nest if r0 > 0.0095 else fine)).tube(path, [lerp(r0, r1, (i / n) ** 0.8) for i in range(n + 1)], sides if r0 > 0.0095 else 4, mat, g)


# The arches, foot to foot; they spring from a spread of ground, not from a point.
for i in range(74):
    f = math.radians(lerp(8, 101, random.random() ** 0.6))
    t0, t1 = random.uniform(-0.02, 0.5) * random.random(), math.pi - random.uniform(-0.02, 0.5) * random.random()
    if random.random() < 0.35:      # many only make it part of the way
        t1 = t0 + random.uniform(0.9, 2.2)
    if random.random() < 0.5:
        t0, t1 = math.pi - t0, math.pi - t1
    thick = random.uniform(0.007, 0.021) if i > 9 else random.uniform(0.02, 0.032)
    ph, foot, k = random.random() * 9.0, random.uniform(-0.32, 0.3), random.uniform(0.95, 1.06)
    n = max(int(abs(t1 - t0) * 7), 6)
    stick([dome(lerp(t0, t1, j / n), f + 0.08 * math.sin(j * 0.6 + ph), k + 0.035 * math.sin(lerp(t0, t1, j / n) * 9.0 + ph), foot) for j in range(n + 1)],
          thick, thick * 0.35, 6 if thick > 0.018 else 5, "bark", random.uniform(0.0, 0.5), 0.05, ph)
# The other way: up the back and out over the lip.
for i in range(86):
    tau = random.uniform(0.12, math.pi - 0.12)
    f1 = lip(tau) + math.radians(random.uniform(-14, 12))
    f0 = math.radians(random.uniform(0, 45) * random.random())
    ph, k, lean = random.random() * 9.0, random.uniform(0.96, 1.07), random.uniform(-0.35, 0.35)
    n = 9
    thick = random.uniform(0.006, 0.016)
    stick([dome(min(max(tau + lean * (j / n - 0.5), 0.02), 3.12), lerp(f0, f1, j / n), k + 0.035 * math.sin(j * 1.2 + ph)) for j in range(n + 1)],
          thick, thick * 0.35, 5, "bark", random.uniform(0.0, 0.5), 0.05, ph)
# Sticks stood against it outside, thick at both feet: they are what gives it its shaggy edge.
for i in range(74):
    right = i % 5 < 3
    tau = random.uniform(0.12, 0.85) if right else math.pi - random.uniform(0.12, 0.8)
    top = dome(tau + random.uniform(-0.1, 0.35) * (1 if right else -1), math.radians(random.uniform(50, 104)), 1.05)
    side = AXIS if right else -AXIS
    foot = side * random.uniform(1.12, 1.42) + MOUTH * random.uniform(-0.55, 0.3) + UPW * 0.008
    d = top - foot
    end = top + d * random.uniform(-0.1, 0.22)
    bow = unit(np.cross(d, UPW)) * random.uniform(-0.09, 0.09) + side * random.uniform(0.0, 0.08)
    r = random.uniform(0.004, 0.011)
    stick([foot + (end - foot) * (j / 6) + bow * math.sin(j / 6 * math.pi) for j in range(7)], r, r * 0.4, 4, "bark", random.uniform(0.0, 0.4), 0.04, i)
for i in range(250):      # twigs, wherever there was a gap
    tau, f = random.uniform(0.05, 3.09), math.radians(random.uniform(8, 104))
    p = dome(tau, f, random.uniform(0.96, 1.05))
    n = unit(p)
    t = unit(np.cross(n, [random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1)]))
    d = unit(t + n * random.uniform(-0.12, 0.45))
    ln = random.uniform(0.1, 0.36)
    bend = np.array([random.uniform(-1, 1) for _ in range(3)]) * ln * 0.12
    r = random.uniform(0.0028, 0.006)
    a = p - d * ln * 0.4
    fine.tube([np.maximum(q, [-9, 0.004, -9]) for q in (a, a + d * ln * 0.5 + bend, a + d * ln)], [r, r * 0.8, r * 0.3], 3, "bark", random.uniform(0.0, 0.4))


# The dark of it: a matted skin inside, so the wall never shows through.
def skin(s, t):
    tau = s * math.pi
    p = dome(tau, lerp(0.0, lip(tau) - 0.05, t), 0.9 + 0.05 * fbm(s * 7.0, t * 7.0, 1.0, 1.0))
    return p, (s * 3.0, t * 1.8), 0.3 + 0.6 * smooth(0.86, 1.0, t), 0.0


nest.sheet(34, 14, skin, "thatch")


for i in range(70):      # ends that stick through to the inside
    tau, f = random.uniform(0.25, 2.9), math.radians(random.uniform(12, 88))
    a, b = dome(tau, f, 0.89), dome(tau + random.uniform(-0.5, 0.5), f + random.uniform(-0.5, 0.5), random.uniform(0.76, 0.9))
    r = random.uniform(0.004, 0.012)
    fine.tube(shaky([a, (a + b) * 0.5, b], 0.06, i), [r, r * 0.8, r * 0.4], 4, "bark", 0.1)


def rim(a):
    """Half-ellipse in front of the mouth: radius and height at bearing a."""
    d = a - OPEN
    return 1.0 / math.sqrt((math.sin(d) / WIDE) ** 2 + (math.cos(d) / 0.98) ** 2), 0.12 + 0.17 * abs(math.sin(d)) ** 2.5


def cross(a, psi, k=1.0):
    r, h = rim(a)
    band = 0.15
    p = np.array([math.cos(a), 0.0, math.sin(a)]) * (r + band * k * math.cos(psi))
    p[1] = max(h * 0.5 + h * 0.52 * k * math.sin(psi), 0.006)
    return p


for i in range(46):
    a0 = OPEN + random.uniform(-1.75, 1.75)
    span = random.uniform(0.6, 1.9) * (1 if a0 < OPEN else -1)
    r0 = random.uniform(0.006, 0.019) if i > 5 else random.uniform(0.024, 0.036)
    psi, turns, k = random.uniform(-0.6, 3.6), random.uniform(0.6, 2.4) * random.choice((-1, 1)), random.uniform(0.75, 1.12)
    n = max(int(abs(span) * 11), 6)
    stick([cross(a0 + span * j / n, psi + turns * span * j / n, k) for j in range(n + 1)], r0, r0 * 0.4, 5, "bark", 0.2 + 0.5 * random.random(), 0.04, i)


def bowl(x, z):
    """The floor of it: leaves and moss trodden to the shape of something curled on its side."""
    a = math.atan2(z, x)
    d = (a - OPEN + math.pi) % math.tau - math.pi
    r = math.hypot(x, z)
    edge, h = rim(OPEN + min(max(d, -1.57), 1.57))
    u = r / edge
    top = h * 0.8 * smooth(0.6, 0.98, u) * (1.0 - smooth(1.0, 1.2, u)) if abs(d) < 1.75 else 0.22 * smooth(0.45, 0.95, u)
    along = x * AXIS[0] + z * AXIS[2]
    deep = x * MOUTH[0] + z * MOUTH[2] - 0.1
    worn = math.exp(-(along / 0.52) ** 2 - (deep / 0.3) ** 2)
    return max(0.05 * (1.0 - smooth(1.0, 1.2, u)) + top + 0.03 * fbm(x, 0.0, z, 4.5) - 0.045 * worn, 0.0)


def lining(s, t):
    a, r = s * math.tau, t * 1.26
    x, z = r * math.cos(a), r * math.sin(a)
    return (x, bowl(x, z) if t < 0.999 else -0.01, z), (x, z), 0.45 + 0.5 * fbm(x, 5.0, z, 2.2), 0.0


nest.sheet(44, 16, lining, "lining")


# In it, a child's bed, as near as it can remember one: a mattress, a pillow at one end, a cover tucked in.
def abed(x, y, z):
    return AXIS * x + MOUTH * (z + 0.02) + UPW * y


def tick(p, n):
    x, y, z = p
    lain = math.exp(-(x / 0.42) ** 2 - (z / 0.24) ** 2)
    return abed(x, y + 0.08 + (0.012 * fbm(x, 0.0, z, 4.0) - 0.035 * lain) * (y > 0), z + 0.012 * fbm(x, 3.0, 0.0, 2.0))


nest.cushion((1.32, 0.1, 0.62), (14, 1, 7), 0.035, "ticking", tick, lambda p, n: 0.25)
bed_top = lambda x, z: 0.13 - 0.035 * math.exp(-(x / 0.42) ** 2 - (z / 0.24) ** 2)


def head(p, n):
    x, y, z = p
    fat = (1.0 - abs(x / 0.13) ** 3.0) * (1.0 - abs(z / 0.21) ** 3.0)
    dent = math.exp(-((x + 0.02) / 0.07) ** 2 - ((z - 0.02) / 0.09) ** 2)
    return abed(x + 0.49, y * (0.3 + 0.95 * fat) + 0.175 - 0.035 * dent * (y > 0) + 0.008 * fbm(x, 1.0, z, 8.0), z)


nest.cushion((0.27, 0.095, 0.43), (6, 1, 8), 0.045, "linen", head, lambda p, n: 0.2)


def tucked(s, t):
    """The cover: gowns sewn to gowns. Turned down at the top, pushed under at the sides."""
    x = lerp(0.24, -0.7, t) + 0.02 * fbm(s * 3.0, 0.0, 1.0, 1.0)
    z = (s - 0.5) * 0.86
    over = max(abs(z) - 0.31, 0.0)
    ruck = abs(fbm(x * 1.2, 2.0, z * 2.0, 3.0)) * 0.035 + abs(fbm(x * 3.0, 6.0, z, 4.0)) * 0.014
    y = bed_top(x, z) + 0.008 + ruck
    if over > 0.0:
        y = lerp(y - over * 0.6, 0.04, smooth(0.0, 0.12, over))
        z = math.copysign(0.31 + 0.022 * math.sin(min(over / 0.12, 1.0) * math.pi), z)
    if t < 0.1:
        y += 0.012
    return abed(x, max(y, 0.035), z), (s * 0.86, x), 0.15 + 0.3 * smooth(0.94, 1.0, t), 0.0


nest.sheet(30, 24, tucked, "gown")


def ball(part, c, ax, ay, az, mat, g=0.0, sides=10, rings=6):
    """An egg shape on three half-axes."""
    prof = [(math.sin(k / rings * math.pi) + 1e-4, -math.cos(k / rings * math.pi)) for k in range(rings + 1)]
    part.lathe(prof, sides, mat, c, g, (ax, ay, az))


# And the toy. Its fur went a long time ago, from the middle outwards.
at = abed(0.07, 0.152, 0.03)
U = unit(AXIS * 0.93 + MOUTH * 0.3)
S = np.cross(U, UPW)
def toy(c, along, high, wide, mat="plush", tilt=0.0, g=0.0, sides=10):
    d = U * math.cos(tilt) + S * math.sin(tilt)
    e = np.cross(d, UPW)
    ball(nest, at + U * c[0] + UPW * c[1] + S * c[2], e * wide, d * along, UPW * high, mat, g, sides)
toy((0.0, 0.035, 0.0), 0.088, 0.052, 0.068)
toy((0.004, 0.045, 0.0), 0.062, 0.047, 0.05, "worn")
toy((0.122, 0.042, 0.004), 0.054, 0.05, 0.057)
toy((0.112, 0.082, 0.004), 0.02, 0.018, 0.024, "worn", sides=8)
for k in (-1, 1):
    toy((0.158, 0.046, 0.044 * k), 0.02, 0.012, 0.022, sides=8)
    toy((0.045, 0.026, 0.092 * k), 0.052, 0.022, 0.023, tilt=-0.75 * k if k > 0 else 0.35, sides=8)
    toy((-0.108, 0.026, 0.04 * k), 0.056, 0.026, 0.027, tilt=0.22 * k, sides=8)
toy((0.134, 0.087, 0.022), 0.007, 0.005, 0.007, "rubber", sides=7)      # one eye left
nest.tube([at + U * 0.133 + UPW * 0.09 - S * 0.019, at + U * 0.128 + UPW * 0.1 - S * 0.026, at + U * 0.12 + UPW * 0.092 - S * 0.034], 0.0012, 3, "cable")

# Slats out of the beds and bars from a bedhead, worked in on the slant.
for tau, f, tip in ((0.55, 62, 0.3), (0.8, 92, -0.2), (2.5, 80, 0.25), (2.75, 55, -0.3), (1.9, 96, 0.9), (1.2, 70, -0.8)):
    p = dome(tau, math.radians(f), 1.05)
    d = unit(dome(tau + 0.3 * tip, math.radians(f + 12), 1.05) - dome(tau - 0.3 * tip, math.radians(f - 14), 1.05))
    nest.beam(p - d * random.uniform(0.35, 0.5), p + d * random.uniform(0.3, 0.5), 0.068, 0.014, "wood", 0.2, 0.03, random.uniform(-0.4, 0.4))
for tau in (0.62, 1.05, 2.05, 2.55):
    pts = [dome(tau + 0.14 * math.sin(j), math.radians(18 + j * 10.5), 1.05) for j in range(9)]
    nest.tube(pts, 0.0085, 6, "iron", 0.3)
for tau, f in ((0.9, 97), (1.75, 98), (2.35, 90), (0.5, 75)):      # springs, for no reason we would know
    p = dome(tau, math.radians(f), 1.04)
    n = unit(p)
    side = unit(np.cross(n, UPW))
    up = np.cross(side, n)
    coil = []
    for k in range(37):
        w, t = k / 36 * 4.2 * math.tau, k / 36
        coil.append(p + n * (t * 0.1 - 0.02) + (side * math.cos(w) + up * math.sin(w)) * 0.028 * (0.75 + abs(t - 0.5)))
    fine.tube(coil, 0.0022, 3, "iron")
# Flex, wound along the lip: this is what holds it together.
for i in range(5):
    t0, span, ph = random.uniform(0.2, 1.4), random.uniform(1.0, 1.7), random.random() * 6.0
    pts = []
    for j in range(int(span * 44)):
        tau = t0 + j / 44
        c = dome(tau, lip(tau) - 0.03, 1.0)
        n, along = unit(c), unit(dome(tau + 0.05, lip(tau), 1.0) - c)
        w = ph + j * 0.62
        pts.append(c + (n * math.cos(w) + np.cross(n, along) * math.sin(w)) * (0.05 + 0.012 * math.sin(j * 0.3)))
    fine.tube(pts, random.uniform(0.0035, 0.0055), 4, "cable")
for tau, ln in ((0.35, 0.55), (2.7, 0.6)):
    p = dome(tau, lip(tau), 1.05)
    nest.tube(shaky([p + MOUTH * 0.12 * math.sin(j * 0.5) - UPW * j * ln / 12 for j in range(13)], 0.06, tau), 0.0045, 4, "cable")
for i in range(9):      # strips of cloth, knotted round and left to hang
    tau = random.uniform(0.35, 2.8)
    c = dome(tau, lip(tau) - random.uniform(0.0, 0.5), 1.05)
    w, ln, ph = random.uniform(0.03, 0.06), random.uniform(0.14, 0.42), random.random() * 9.0
    along = unit(dome(tau + 0.05, lip(tau), 1.0) - dome(tau - 0.05, lip(tau), 1.0))
    def tail(s, t):
        p = c + along * (s - 0.5) * w * (1.0 + 0.4 * math.sin(t * 7.0 + ph)) + MOUTH * (0.03 + 0.02 * math.sin(t * 9.0 + ph + s * 2.0)) - UPW * t * ln
        p[1] = max(p[1], 0.01)
        return p, (s * w, t * ln), 0.25 + 0.7 * smooth(0.7, 1.0, t), t * 0.3
    fine.sheet(2, 8, tail, "linen" if i % 2 else "gown")


def gown(s, t):
    """The gown over the lip: it lies on the hood, folds over the edge and hangs into the dark."""
    tau = 0.92 + 0.5 * s + 0.05 * math.sin(t * 5.0)
    hem = 0.5
    ph = s * 13.0 + 5.0 * fbm(s * 1.6, 0.0, 1.0, 1.0)
    if t < 0.36:
        p = dome(tau, lerp(math.radians(58), lip(tau), t / 0.36), 1.075 + 0.02 * abs(fbm(s * 5.0, t * 3.0, 4.0, 1.4)))
    else:
        u = (t - 0.36) / 0.64
        mid = 1.17
        q = lerp(tau, mid, 0.35 * smooth(0.0, 0.5, u))
        p = dome(q, lip(q), 1.075) - UPW * u * (0.5 + 0.3 * fbm(s * 2.2, 2.0, 0.0, 1.0) + 0.16 * s)
        p = p + MOUTH * (0.035 * smooth(0.0, 0.15, u) + (0.03 + 0.02 * fbm(s * 4.0, u * 2.0, 3.0, 1.0)) * math.sin(ph + 1.5 * fbm(s, u * 1.5, 7.0, 1.0)) * smooth(0.05, 0.4, u) + 0.03 * fbm(s * 2.0, u * 3.0, 1.0, 1.5) * u)
        p[1] = max(p[1], 0.05)
    return p, (s * 0.62, t * 1.15), 0.15 + 0.8 * smooth(0.7, 1.0, t) + 0.35 * smooth(0.8, 1.0, abs(s - 0.5) * 2.0), 0.25 * smooth(0.45, 1.0, t)


nest.sheet(34, 26, gown, "gown")
def sleeve(s, t):
    q = s * math.tau
    at = dome(0.86, lip(0.86), 1.09) - UPW * (0.04 + t * 0.34) + MOUTH * 0.05 - AXIS * 0.02 * math.sin(t * 4.0)
    return at + AXIS * math.cos(q) * (0.075 + 0.02 * t) + MOUTH * math.sin(q) * 0.022, (s * 0.36, t * 0.34), 0.15 + 0.7 * smooth(0.8, 1.0, t), 0.2 * t
nest.sheet(12, 7, sleeve, "gown")

# It fills its corner: nothing may poke through the two walls behind it.
for p in nest.v + fine.v:
    p[0], p[2] = max(p[0], -1.185 + 0.02 * p[1]), max(p[2], -1.285 + 0.02 * p[1])
nest.shade(0.55, 24, 0.0, beside=fine)
fine.shade(0.4, 14, 0.0, beside=nest)
nest.object()
fine.object()

# ---------------------------------------------------------------- the shoes

shoes = Part("shoes")


def shoe(length, width, collar, sole, mat, crush, left, worn):
    """Sections from heel to toe. Behind the tongue it is hollow."""
    part = Part("one")
    n, ring = 17, 14
    verts, wear = [], []
    side = -1.0 if left else 1.0
    for i in range(n):
        t = i / (n - 1)
        z = (t - 0.5) * length
        w = width * 0.5 * (0.7 + 0.32 * smooth(0.25, 0.72, t)) * math.sqrt(max(1.0 - (abs(t - 0.5) * 2.0) ** (5 if t < 0.5 else 3.4), 0.03))
        mid = side * width * 0.1 * math.sin(t * math.pi) * (0.4 if t < 0.6 else 1.0) - side * width * 0.06 * t
        vamp = lerp(0.075, 0.036, smooth(0.45, 0.85, t)) * length / 0.28 * (1.0 if t < 0.97 else 0.7)
        rim = collar * lerp(1.0, 0.72, smooth(0.0, 0.45, t)) * (1.0 - crush * (0.5 + 0.5 * math.sin(t * 9.0 + worn * 9.0)))
        opened = 1.0 - smooth(0.44, 0.52, t)
        top = lerp(vamp, rim, opened)
        base = sole * (1.0 + 0.7 * smooth(0.3, 0.05, t))
        pts = [(-1.0, 0.0), (-1.04, base), (-0.99, base + 0.35 * (top - base)), (-0.88, base + 0.78 * (top - base)), (-0.78, top)]
        inner = lerp(top + 0.012, base + 0.008, opened)
        pts += [(-0.62, lerp(top + 0.007, top - 0.006, opened)), (-0.5, inner), (0.5, inner), (0.62, lerp(top + 0.007, top - 0.006, opened))]
        pts += [(-x, y) for x, y in pts[4::-1]]
        for x, y in pts:
            sag = 1.0 + 0.06 * fbm(x, t * 3.0, worn * 10.0, 1.5)
            verts.append((mid + x * w * sag, max(y * (1.0 + 0.08 * fbm(t * 4.0, x, worn * 20.0, 1.0)), 0.0), -z))
            wear.append(0.25 + 0.5 * worn if y > base else 0.7)
    ring = len(verts) // n
    faces, uvs, mats = [], [], []
    for i in range(n - 1):
        for k in range(ring):
            a, b = i * ring + k, i * ring + (k + 1) % ring
            faces.append([a, b, b + ring, a + ring])
            uvs.append([(k * 0.02, i * 0.018), (k * 0.02 + 0.02, i * 0.018), (k * 0.02 + 0.02, i * 0.018 + 0.018), (k * 0.02, i * 0.018 + 0.018)])
            mats.append("rubber" if k in (0, ring - 1, ring - 2) else mat)
    faces += [list(range(ring))[::-1], [(n - 1) * ring + k for k in range(ring)]]
    uvs += [[(0.0, 0.0)] * ring] * 2
    part.add(verts, faces, uvs, mat, wear, closed=True)
    part.mat = mats + [mat, mat]
    if collar > 0.05:      # laces, what is left of them
        for k in range(3):
            y = lerp(0.082, 0.062, k / 2) * length / 0.28
            z = -(0.02 + k * 0.032) * length / 0.28
            part.tube([(-0.026, y, z), (0.0, y + 0.012, z - 0.004), (0.026, y, z + 0.003)], 0.0022, 4, "linen")
    return part


def stand(part, spec, x, z, turn):
    length, width, collar, sole, mat, crush = spec
    for left in (True, False):
        one = shoe(length, width, collar, sole, mat, crush, left, random.random())
        yaw = turn + random.uniform(-0.04, 0.04)
        off = (-1.0 if left else 1.0) * (width * 0.5 + 0.01)
        cs, sn = math.cos(yaw), math.sin(yaw)
        part.join(one, lambda p: (x + (p[0] + off) * cs + p[2] * sn, p[1], z - (p[0] + off) * sn + p[2] * cs))


# One pair, side by side. They would fit a child of four.
stand(shoes, (0.15, 0.064, 0.05, 0.011, "leather_red", 0.12), 0.0, 0.0, 0.0)
shoes.shade(0.1, 24, 0.0)
shoes.object()

# ---------------------------------------------------------------- the shelf

shelf = Part("shelf")      # against the west wall: x out of the wall, z along it
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
TOP = 0.5
shelf.box((0.32, 0.024, 0.62), ((0.165, TOP - 0.012, 0), X, Y, Z), "wood", 0.2, 0.004)
for z in (-0.27, 0.27):
    shelf.box((0.28, TOP - 0.024, 0.022), ((0.15, (TOP - 0.024) * 0.5, z), X, Y, Z), "wood", 0.4)
shelf.box((0.02, 0.1, 0.54), ((0.285, TOP - 0.075, 0), X, Y, Z), "wood", 0.2)
shelf.box((0.27, 0.018, 0.52), ((0.15, 0.2, 0), X, Y, Z), "wood", 0.3)


def jar(at, r, h, inside, full):
    shelf.lathe([(0.0, 0.002), (r * 0.9, 0.002), (r * 0.92, h * full), (0.0, h * full + 0.004)], 12, inside, at, 0.3)
    shelf.lathe([(0.0, 0.0), (r, 0.003), (r * 1.02, h * 0.74), (r * 0.72, h * 0.86), (r * 0.74, h)], 14, "pane", at, 0.2, closed=False)
    shelf.lathe([(0.0, h), (r * 0.8, h), (r * 0.8, h + 0.016), (0.0, h + 0.018)], 14, "steel", at, 0.6)


jar((0.1, TOP, -0.23), 0.048, 0.15, "straw", 0.55)
jar((0.11, TOP, -0.115), 0.055, 0.185, "brass", 0.3)
jar((0.21, TOP, -0.2), 0.042, 0.12, "leather_red", 0.45)
jar((0.09, 0.21, 0.12), 0.05, 0.16, "bark", 0.6)
jar((0.12, 0.21, -0.02), 0.045, 0.13, "straw", 0.7)
shelf.lathe([(0.0, 0.0), (0.03, 0.0), (0.052, 0.035), (0.055, 0.037), (0.028, 0.006), (0.0, 0.005)], 16, "enamel", (0.23, TOP, -0.08), 0.3)
for z, w, h, yaw in ((0.12, 0.17, 0.21, -0.12),):      # the photograph, stood up and dusted
    tilt = 0.2
    ax = np.array([math.sin(yaw), 0.0, math.cos(yaw)])
    out = np.array([math.cos(yaw), 0.0, -math.sin(yaw)])
    ay = unit(UPW - out * tilt)
    az = np.cross(ax, ay)
    c = np.array([0.18, TOP + h * 0.5, z])
    for u, v, sz in ((-w * 0.5, 0, (0.016, h + 0.016, 0.014)), (w * 0.5, 0, (0.016, h + 0.016, 0.014)), (0, h * 0.5, (w, 0.016, 0.014)), (0, -h * 0.5, (w, 0.016, 0.014))):
        shelf.box(sz, (c + ax * u + ay * v, ax, ay, az), "paintwood", 0.1)
    q = [c - ax * w * 0.5 - ay * h * 0.5, c + ax * w * 0.5 - ay * h * 0.5, c + ax * w * 0.5 + ay * h * 0.5, c - ax * w * 0.5 + ay * h * 0.5]
    faces = [[0, 1, 2, 3]] if np.dot(np.cross(q[1] - q[0], q[2] - q[1]), out) > 0 else [[3, 2, 1, 0]]
    uv = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    shelf.add(q, faces, [[uv[i] for i in faces[0]]], "photo")
    shelf.beam(c - out * 0.012, np.array([0.18, TOP, z]) - out * 0.075, 0.03, 0.004, "wood")
for i in range(4):      # four spoons, in a row: two large, two small
    z = -0.15 + i * 0.1
    ln = (0.2, 0.195, 0.165, 0.145)[i]
    top = np.array([0.302, TOP - 0.035, z])
    shelf.tube([top - np.array([0.012, 0.0, 0.0]), top], 0.0022, 4, "iron")
    sway = random.uniform(-0.05, 0.05)
    pts = [top + np.array([0.004, -ln * t, sway * ln * t]) for t in (0.0, 0.3, 0.72)]
    shelf.tube(pts, [0.0046, 0.0026, 0.003], 5, "steel", 0.2)
    c = top + np.array([0.004, -ln * 0.86, sway * ln])
    shelf.lathe([(0.0, -0.004), (0.55, -0.0036), (0.9, -0.0012), (1.0, 0.001), (0.88, 0.0), (0.5, -0.002), (0.0, -0.0026)], 12, "steel", c, 0.2,
                (np.array(Y) * 0.028, X, np.array(Z) * 0.018))
shelf.shade(0.25, 22, 0.0)
for f, m in zip(shelf.f, shelf.mat):      # its corners are inside the frame: that is not shade
    if m == "photo":
        for i in f:
            shelf.ao[i] = 0.9
shelf.object()
export(sys.argv[sys.argv.index("--") + 1])
