"""The ward's window, boarded up from inside in a hurry with whatever was at hand, and the crates the thing
that lives there keeps what it has carried up in.

blender -b --factory-startup -P tools/models/ward_window.py -- assets/models/own/ward/window.glb [--look=a,b] [--out=folder]
  window   1.3 x 1.2 m, x out of the wall, z along it, origin in its middle on the wall
  hoard_a, hoard_b   two crates on their sides, one on the other; x out of the wall, origin on the floor
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Part, export, fbm, grid, lerp, preview, smooth, start, unit

ARGS = sys.argv[sys.argv.index("--") + 1:]
LOOK = next((a[7:].split(",") for a in ARGS if a.startswith("--look=")), [])
OUT = next((a[6:] for a in ARGS if a.startswith("--out=")), "")
start()
random.seed(907)
X, Y, Z = np.eye(3)
W, H = 1.3, 1.2


def turned(a):
    """Along and across, for something nailed up out of level."""
    return Z * math.cos(a) + Y * math.sin(a), Y * math.cos(a) - Z * math.sin(a)


def split_board(part, c, ln, wide, thick, roll, mat="wood", broken=(False, False), g=0.25, bow=0.0):
    """An old floorboard: worn edges, ends that split where the nails went in, or tore."""
    al, up = turned(roll)
    seed = random.random() * 40
    nu, nv = max(int(ln / 0.055), 6), 6
    part.tone = random.uniform(0.2, 0.75)

    def end(v, side):      # how far this end reaches at height v
        if not broken[side]:
            return 0.004 * fbm(v * 9, seed + side, 0, 1.5)
        return -0.10 * abs(fbm(v * 4.0, seed, side * 3.0, 2.0)) - 0.05 * abs(math.sin(v * 23.0 + seed)) * random.uniform(0.6, 1.0)
    ends = [[end(v / nv, s) for v in range(nv + 1)] for s in (0, 1)]

    def face(front):
        def fn(s, t):
            j = int(round(t * nv))
            a = lerp(-ln / 2 - ends[0][j], ln / 2 + ends[1][j], s)
            b = (t - 0.5) * wide * (1.0 + 0.015 * fbm(a * 5, seed, t, 1.0))
            cup = 0.004 * (2 * t - 1) ** 2 + bow * (a / ln * 2) ** 2 + 0.0022 * fbm(a * 3.0, b * 40.0, seed, 1.0)
            edge = smooth(0.012, 0.0, min(t, 1 - t) * wide)
            lost = smooth(0.09, 0.0, min(a + ln / 2, ln / 2 - a))
            out = (thick * 0.5 - 0.004 * edge) * (1 if front else -1)
            return c + al * a + up * b + X * (out + cup), (a + seed, b + seed), g + 0.35 * edge + 0.35 * lost + 0.3 * max(0, fbm(a * 2, b * 9, seed, 2.0)), 0.0
        return fn
    v0 = len(part.v)
    part.sheet(nu, nv, lambda s, t: face(True)(1 - s, t), mat)
    v1 = len(part.v)
    part.sheet(nu, nv, face(False), mat)
    for i in range(v0, len(part.v)):
        part.thin.discard(i)
    row, idx = nu + 1, lambda i, j, f: (v0 + j * (nu + 1) + (nu - i)) if f else (v1 + j * (nu + 1) + i)
    rim = [(i, 0) for i in range(nu + 1)] + [(nu, j) for j in range(1, nv + 1)] + [(i, nv) for i in range(nu - 1, -1, -1)] + [(0, j) for j in range(nv - 1, 0, -1)]
    pts, faces, uvs = [], [], []
    for k, (i, j) in enumerate(rim):
        pts += [part.v[idx(i, j, True)], part.v[idx(i, j, False)]]
    n = len(rim)
    for k in range(n):
        a, b = 2 * k, 2 * ((k + 1) % n)
        faces.append([a, a + 1, b + 1, b])
        uvs.append([(0.0, k * 0.05), (thick, k * 0.05), (thick, k * 0.05 + 0.05), (0.0, k * 0.05 + 0.05)])
    part.add(pts, faces, uvs, "heart" if any(broken) else mat, 0.4)
    for side in (0, 1):
        for q in (-0.27, 0.29):
            if broken[side] and random.random() < 0.7:
                continue
            p = c + al * (side * 2 - 1) * (ln / 2 - random.uniform(0.03, 0.05)) + up * wide * q
            tip = X * (thick * 0.5 + 0.004)
            part.lathe([(0.0, 0.0), (0.0042, 0.0), (0.0046, 0.0012), (0.003, 0.0026), (0.0, 0.003)], 7, "iron", p + tip * 0.75, 0.6, (Y, X, Z))
    part.tone = 0.5


if not LOOK or "window" in LOOK:
    w = Part("window")
    # The reveal's own trim: a moulded surround, most of its paint gone, and the sill that let the rain in.
    def moulding(a, b, inward, wide=0.085):
        """From a to b along the wall; `inward` points at the glass."""
        d = unit(b - a)
        ln = float(np.linalg.norm(b - a))
        prof = [(0.0, 0.0), (0.0, 0.016), (0.10, 0.026), (0.22, 0.026), (0.28, 0.019), (0.62, 0.019), (0.70, 0.030), (0.86, 0.034), (0.97, 0.026), (1.0, 0.0)]
        seed = random.random() * 30
        n = int(ln / 0.06)
        flip = np.dot(np.cross(d, X), inward) < 0
        def fn(s, t):
            q, h = prof[int(round((1 - t if flip else t) * (len(prof) - 1)))]
            e = s * ln
            gone = max(0.0, fbm(e * 3.0, q, seed, 2.0) - 0.25) * 0.02
            return a + d * e - inward * (wide * (1 - q)) + X * (max(h - gone, 0.0) + 0.0008 * fbm(e * 30, q * 9, seed, 1.0)), (e, q * wide + seed), 0.35 + 0.4 * abs(fbm(e * 2, q * 3, seed, 2.0)) + 0.3 * smooth(0.12, 0.0, min(e, ln - e)), 0.0
        w.tone = random.uniform(0.35, 0.65)
        w.sheet(n, len(prof) - 1, fn, "casing")
    hw, hh = W / 2, H / 2
    moulding(np.array((0, -hh, -hw)), np.array((0, hh + 0.085, -hw)), Z)
    moulding(np.array((0, hh + 0.085, hw)), np.array((0, -hh, hw)), -Z)
    moulding(np.array((0, hh, -hw - 0.085)), np.array((0, hh, hw + 0.085)), -Y)

    def sill(s, t):      # rounded nose; soft with rot at its southern end, where it has sagged and split
        z = lerp(-hw - 0.12, hw + 0.12, s)
        rot = smooth(0.15, 0.55, z) * smooth(0.85, 0.6, z)
        prof = [(0.0, 0.0), (0.05, 0.0), (0.098, -0.002), (0.112, -0.012), (0.110, -0.030), (0.092, -0.040), (0.03, -0.044), (0.022, -0.10), (0.0, -0.10)]
        x, y = prof[int(round(t * (len(prof) - 1)))]
        eaten = rot * max(0.0, fbm(z * 6, x * 20, 2.0, 1.6) + 0.35) * 0.055 * smooth(0.02, 0.1, x)
        return np.array((max(x - eaten, 0.0), -hh + y - rot * 0.016 * smooth(0.0, 0.1, x) + 0.002 * fbm(z * 20, x * 30, 0, 1.0), z)), (z, x - y), 0.45 + 0.5 * rot, 0.0
    w.tone = 0.45
    w.sheet(46, 8, lambda s, t: sill(1 - s, t), "casing")
    # Boards: floorboards, a door panel, the side of a cot. Two layers, because the first did not feel like enough.
    y, k = -hh - 0.01, 0
    for wide, ln, roll, broken in ((0.20, 1.52, 0.020, (False, False)), (0.17, 1.60, -0.030, (False, False)), (0.23, 1.50, 0.012, (True, False)), (0.15, 1.46, 0.045, (False, False)), (0.21, 1.58, -0.018, (False, True))):
        split_board(w, np.array((0.046 + 0.004 * (k % 2), y + wide / 2, random.uniform(-0.04, 0.04))), ln, wide, 0.021, roll, "wood", broken, 0.2 + 0.1 * (k % 3), 0.006 * (k % 2))
        y += wide + (0.040, 0.062, 0.048, 0.070, 0.0)[k]
        k += 1
    split_board(w, np.array((0.072, -0.16, -0.05)), 1.38, 0.115, 0.019, 0.42, "wood", (False, False), 0.35)
    split_board(w, np.array((0.080, 0.36, 0.30)), 0.86, 0.10, 0.018, -0.26, "wood", (True, False), 0.4)
    w.shade(0.16, 20, None)
    w.object()


def slat(part, size, frame, mat, g):
    """A sawn slat: three cuts along it, soft edges, the wear at the ends."""
    c, ax, ay, az = [np.array(q, float) for q in frame]
    seed, long = random.random() * 40, int(np.argmax(size))
    before = len(part.f)
    counts = [3 if k == long else 1 for k in range(3)]
    part.cushion(size, counts, min(0.0025, min(size) * 0.3), mat, lambda p, n: c + ax * p[0] + ay * p[1] + az * p[2] + 0.003 * fbm(p[long] * 7, seed, 0, 1.0) * (ay if size[1] < size[2] else az),
                 lambda p, n: g + 0.35 * smooth(0.06, 0.0, size[long] / 2 - abs(p[long])) + 0.25 * max(0, fbm(p[0] * 5, p[1] * 9, p[2] * 5 + seed, 1.0)))
    if long != 0:
        for i in range(before, len(part.f)):
            part.uv[i] = [(v + seed, u + seed) for u, v in part.uv[i]]


def crate(part, c, size, tilt):
    """Slats on corner posts, lying on its side with its mouth to the room; origin at the middle of its back's foot."""
    dx, dy, dz = size
    cs, sn = math.cos(tilt), math.sin(tilt)
    ax, az = X * cs + Z * sn, Z * cs - X * sn
    at = lambda x, y, z: c + ax * x + Y * y + az * z
    t = 0.011
    for wide, y, face in [(0.085, 0.05, 0), (0.075, 0.15, 0), (0.08, 0.25, 0)]:      # its bottom, now the back
        part.tone = random.uniform(0.3, 0.7)
        slat(part, (dz * 0.98, wide, t), (at(t, y, 0), az, Y, ax), "wood", 0.3)
    for y in (t / 2, dy - t / 2):                 # its long sides: floor and roof of the shelf
        for x in (0.055, 0.15, 0.25, 0.325):
            if y > 0.1 and x == 0.15 and random.random() < 0.3:
                continue
            part.tone = random.uniform(0.3, 0.7)
            slat(part, (dz * random.uniform(0.98, 1.01), t, 0.082), (at(x, y, random.uniform(-0.004, 0.004)), az, Y, ax), "wood", 0.3)
    for z in (-1, 1):                             # its ends, a hand hole in each
        for y, wide in ((0.055, 0.085), (0.17, 0.10), (0.285, 0.085)):
            part.tone = random.uniform(0.3, 0.7)
            slat(part, (dx * 0.97, wide, t * 1.2), (at(dx / 2, y, z * (dz / 2 - t * 1.6)), ax, Y, az), "wood", 0.35)
        for x in (0.03, dx - 0.03):
            part.tone = 0.4
            slat(part, (dy - 2.4 * t, 0.026, 0.026), (at(x, dy / 2, z * (dz / 2 - t * 3.4)), Y, ax, az), "wood", 0.3)
    part.tone = 0.5
    return at


def tin(part, p, r, h, lid=True, dent=0.0):
    seed = random.random() * 20
    part.tone = random.uniform(0.25, 0.8)
    v0 = len(part.v)
    part.lathe([(0, 0), (r * 0.96, 0), (r, 0.002), (r, 0.004), (r * 0.965, 0.006), (r * 0.965, h * 0.3), (r * 0.98, h * 0.33), (r * 0.965, h * 0.36), (r * 0.965, h * 0.64), (r * 0.98, h * 0.67), (r * 0.965, h * 0.7), (r * 0.965, h - 0.006), (r, h - 0.004), (r, h - 0.001), (r * 0.95, h - 0.001), (r * 0.94, h - 0.004), (0, h - 0.004)], 11, "steel" if random.random() < 0.35 else "iron", p, 0.35)
    for i in range(v0, len(part.v)):
        q = part.v[i] - p
        part.v[i] = p + q * np.array((1 - dent * math.exp(-((q[1] - h * 0.5) / 0.02) ** 2), 1, 1)) * (1 + 0.012 * fbm(q[0] * 30, q[1] * 30, seed, 1.0))
    part.tone = 0.5


def folded(part, at, size, layers, mats, yaw):
    """Cloth folded by feel and squared up, over and over."""
    y = 0.0
    w, l = size
    cs, sn = math.cos(yaw), math.sin(yaw)
    for k in range(layers):
        h = random.uniform(0.010, 0.020)
        ww, ll, seed = w * random.uniform(0.86, 1.02), l * random.uniform(0.88, 1.02), random.random() * 30
        ox, oz = random.gauss(0, 0.006), random.gauss(0, 0.008)
        def move(p, n):
            sag = 0.006 * fbm(p[0] * 6, p[2] * 6, seed, 1.0)
            bulge = 0.007 * fbm(p[2] * 9, p[1] * 40, seed, 1.0)
            q = np.array((p[0] + ox + (bulge if abs(n[0]) > 0.5 else 0), p[1] + y + h / 2 + sag, p[2] + oz))
            return at + np.array((q[0] * cs + q[2] * sn, q[1], q[2] * cs - q[0] * sn))
        part.tone = random.uniform(0.3, 0.75)
        part.cushion((ww, h, ll), (3, 1, 4), h * 0.48, mats[k % len(mats)], move, lambda p, n: 0.2 + 0.4 * max(0, fbm(p[0] * 7, p[2] * 7, seed, 1.0)))
        y += h * 0.93
    part.tone = 0.5


def book(part, at, size, yaw, mat, lean=0.0):
    """Swollen with damp: the boards gape."""
    h, t, w = size      # height up, thickness along z, width out
    ax, az = X * math.cos(yaw) + Z * math.sin(yaw), Z * math.cos(yaw) - X * math.sin(yaw)
    up = Y * math.cos(lean) + az * math.sin(lean)
    side = az * math.cos(lean) - Y * math.sin(lean)
    part.tone = random.uniform(0.2, 0.8)
    for s in (-1, 1):
        part.box((h, 0.003, w), (at + up * h / 2 + side * s * t / 2, up, side, unit(ax + side * s * 0.05)), mat, 0.4)
    part.cushion((h * 0.99, t * 1.04, 0.012), (2, 1, 1), 0.005, mat, lambda p, n: at + up * (h / 2 + p[0]) + side * p[1] + ax * (w * 0.5 - 0.004 + p[2]), lambda p, n: 0.35 + 0.4 * (abs(p[0]) > h * 0.4))
    part.box((h * 0.95, t * 0.86, w * 0.95), (at + up * h / 2 - ax * 0.004, up, side, ax), "paper", 0.4)
    part.tone = 0.5


SIZE = (0.36, 0.35, 0.56)
for name, tilts, seed in (("hoard_a", (0.05, -0.07), 3), ("hoard_b", (-0.04, 0.09), 8)):
    if LOOK and name not in LOOK:
        continue
    random.seed(seed)
    h = Part(name)
    low = crate(h, np.array((0.015, 0.0, 0.0)), SIZE, tilts[0])
    top = crate(h, np.array((0.01, 0.352, 0.012)), SIZE, tilts[1])
    if name == "hoard_a":
        folded(h, low(0.19, 0.013, -0.13), (0.25, 0.22), 9, ("linen", "gown", "check", "linen", "wool"), 0.08)
        for i, (x, z, r, hh_) in enumerate(((0.25, 0.05, 0.037, 0.105), (0.27, 0.135, 0.042, 0.115), (0.17, 0.09, 0.037, 0.105), (0.24, 0.22, 0.033, 0.07), (0.15, 0.20, 0.042, 0.115))):
            tin(h, low(x, 0.013, z), r, hh_, True, 0.12 * (i == 1))
        tin(h, low(0.25, 0.121, 0.055), 0.037, 0.105)
        z = -0.235
        for i in range(8):
            t = random.uniform(0.014, 0.038)
            z += t / 2 + 0.002
            book(h, top(0.20, 0.013, z), (random.uniform(0.17, 0.235), t, random.uniform(0.12, 0.165)), tilts[1] + random.uniform(-0.05, 0.05), random.choice(("leather", "wool", "denim", "felt")), 0.0 if i < 6 else 0.16)
            z += t / 2 + (0.012 if i >= 5 else 0)
        folded(h, top(0.19, 0.013, 0.17), (0.24, 0.17), 5, ("flannel", "print", "linen"), -0.1)
    else:
        # A child's things, kept together: blocks, a cup, a rolled blanket, one more pair of socks than it needs.
        for i, (x, y, z, a) in enumerate(((0.26, 0.0, -0.19, 0.2), (0.27, 0.0, -0.13, -0.3), (0.25, 0.0, -0.06, 0.6), (0.262, 0.046, -0.165, 0.9), (0.19, 0.0, -0.15, 0.1), (0.29, 0.0, 0.015, 1.1))):
            h.tone = random.uniform(0.2, 0.9)
            ax, az = X * math.cos(a) + Z * math.sin(a), Z * math.cos(a) - X * math.sin(a)
            slat(h, (0.044, 0.044, 0.044), (low(x, 0.036 + y, z), ax, Y, az), random.choice(("wood", "enamel", "casing")), 0.5)
        folded(h, low(0.18, 0.013, 0.15), (0.25, 0.20), 11, ("wool", "knit", "blanket"), -0.06)
        folded(h, top(0.19, 0.013, -0.14), (0.25, 0.21), 7, ("print", "linen", "flannel", "gown"), 0.1)
        for x, z, r, hh_ in ((0.24, 0.03, 0.04, 0.12), (0.26, 0.12, 0.034, 0.075), (0.17, 0.10, 0.04, 0.12), (0.25, 0.205, 0.04, 0.12)):
            tin(h, top(x, 0.013, z), r, hh_)
        tin(h, top(0.258, 0.089, 0.122), 0.034, 0.075)
    h.shade(0.22, 22, 0.0)
    h.object(0.6)

if OUT:
    preview(OUT, LOOK, None, ((2.0, 0.25), (1.2, 0.35)), (900, 680), 24)
else:
    export(ARGS[0])
