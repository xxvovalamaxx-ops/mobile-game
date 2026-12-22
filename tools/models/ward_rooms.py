"""Furniture and wreckage for the exam room, the stairs, the upper hall and the ward.

blender -b --factory-startup -P tools/models/ward_rooms.py -- assets/models/own/ward_rooms.glb
Every object's origin is where it touches the floor (or the ceiling, or the wall).
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Part, export, fbm, lerp, smooth, start, unit

start()
random.seed(4711)
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
UP = 3.2


def bar(part, a, b, r, mat="enamel", sides=8, g=0.1):
    part.tube([a, b], r, sides, mat, g)


def bent(part, points, r, mat="enamel", sides=7, g=0.1, round_by=0.05):
    """A bar through `points` with its corners bent, not broken."""
    pts = [np.array(p, float) for p in points]
    path = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, c = pts[i - 1], pts[i], pts[i + 1]
        into, out = unit(b - a), unit(c - b)
        reach = min(round_by, np.linalg.norm(b - a) * 0.45, np.linalg.norm(c - b) * 0.45)
        for t in (0.0, 0.33, 0.67, 1.0):
            path.append((1 - t) ** 2 * (b - into * reach) + 2 * t * (1 - t) * b + t * t * (b + out * reach))
    path.append(pts[-1])
    part.tube(path, r, sides, mat, g)


# ================================================================ the ward

def mattress(name, sag, slide, torn):
    """Lies on the scanned bed frame: head towards -z, the springs' top at 0.49."""
    part = Part(name)
    top, thick = 0.492, 0.12

    def move(p, n):
        x, z = p[0], p[2]
        u, w = x / 0.41, z / 0.92
        lump = 0.022 * fbm(x, 0.0, z + slide * 9.0, 4.2) + 0.012 * fbm(x, 3.0, z, 9.0)
        flat = 1.0 - sag * math.exp(-(u * 1.1) ** 2 - ((w - 0.15) * 1.5) ** 2)
        y = (p[1] + thick * 0.5) * (flat if p[1] > 0 else 1.0) + (lump if p[1] > 0 else 0.0)
        # One long side has slid off and hangs.
        over = max(u * (1.0 if slide > 0 else -1.0) + 0.1, 0.0) * abs(slide) * smooth(-1.1, 0.5, w)
        x += math.copysign(over * 0.16, slide)
        y -= over * over * 0.38
        return x, max(top + y, 0.02), z + 0.015 * fbm(x, z, slide, 2.0)

    part.cushion((0.82, thick, 1.84), (9, 1, 18), 0.04, "ticking", move, lambda p, n: 0.35 + 0.65 * max(0.0, fbm(p[0], 8.0, p[2] + slide, 2.4)) if torn else 0.2)
    if torn:      # stuffing where the cover has split
        for i in range(9):
            z = random.uniform(-0.55, 0.65)
            x = random.uniform(-0.28, 0.28)
            q = move(np.array([x, thick * 0.5, z]), np.array([0, 1, 0]))
            part.chunk((q[0], q[1] - 0.008, q[2]), (random.uniform(0.08, 0.2), 0.05, random.uniform(0.08, 0.24)), "straw", 0.4, 12)
    return part


def pillow(part, centre, plump, mat="linen", yaw=0.0):
    def move(p, n):
        u, w = p[0] / 0.27, p[2] / 0.17
        fat = (1.0 - abs(u) ** 3.0) * (1.0 - abs(w) ** 3.0)
        y = p[1] * (0.25 + 1.0 * fat * plump) + 0.012 * fbm(p[0], centre[2], p[2], 6.0) * (2.0 - plump)
        x, z = p[0] * math.cos(yaw) + p[2] * math.sin(yaw), p[2] * math.cos(yaw) - p[0] * math.sin(yaw)
        return centre[0] + x, centre[1] + y + 0.05 * plump, centre[2] + z
    part.cushion((0.56, 0.1, 0.36), (8, 1, 6), 0.045, mat, move, lambda p, n: 0.25 + 0.3 * (1.0 - plump))


def cover(part, width, z0, z1, top, drop, mat, wild, phase, nu=30, nv=22, wear=0.2):
    """Bedclothes: flat on top, folded over the edge, hanging in soft pleats."""
    def fn(s, t):
        across = (s - 0.5) * 2.0 * (width * 0.5 + drop)
        z = lerp(z0, z1, t) + wild * 0.12 * fbm(across, phase, t, 2.0)
        over = max(abs(across) - width * 0.5, 0.0)
        ruck = wild * (abs(fbm(across * 1.4, phase, z, 3.0)) * 0.09)
        if over <= 0.0:
            x, y = across, top + ruck + 0.006 * fbm(across, z, phase, 5.0)
        else:
            hem = min(over, drop * (1.0 + wild * 0.45 * fbm(z, phase, 0.0, 2.5)))
            pleat = 0.012 + 0.03 * smooth(0.0, drop, over) * (0.5 + 0.5 * math.sin(z * 21.0 + 3.0 * fbm(z, phase, 0.0, 1.5)))
            bend = min(over / 0.03, 1.0)
            x = math.copysign(width * 0.5 + bend * 0.012 + pleat, across)
            y = top + ruck * (1.0 - bend) - hem
        return (x, max(y, 0.012), z), (across, z), wear + (0.75 * smooth(0.55, 1.0, over / drop) if over > 0 else 0.0) * min(wild + 0.35, 1.0), 0.0
    part.sheet(nu, nv, fn, mat)


a = mattress("bed_sunk", 0.72, 0.18, True)
pillow(a, (0.05, 0.55, -0.74), 0.15, "ticking", 0.3)
cover(a, 0.8, 0.1, 0.86, 0.57, 0.3, "linen", 1.0, 3.0, wear=0.3)
a.shade(0.3, 18).object()

a = mattress("bed_slid", 0.5, 1.0, True)
pillow(a, (0.66, 0.02, -0.5), 0.3, "linen", 1.1)
def spill(s, t):      # its sheet went over the side with it
    x = lerp(-0.1, 1.0, t) + 0.06 * fbm(s, t, 4.0, 2.0)
    z = (s - 0.5) * (0.9 + 0.35 * t) + 0.22
    u = max(x / 0.41 + 0.1, 0.0)
    y = 0.612 - u * u * 0.34 if x < 0.62 else 0.0
    y = max(y + 0.02, 0.012 + 0.07 * abs(fbm(x * 1.5, 2.0, z * 1.5, 3.2))) + 0.03 * abs(fbm(x, 5.0, z * 2.0, 3.0))
    return (x, y, z), (x, z), 0.2 + 0.8 * smooth(0.8, 1.0, max(t, abs(s - 0.5) * 2.0)), 0.0
a.sheet(22, 24, spill, "linen")
a.shade(0.3, 18).object()

a = Part("bed_made")      # the one it keeps
for i in range(9):
    z = -0.86 + i * 0.215
    a.box((0.84, 0.018, 0.09), ((0, 0.484, z), X, Y, Z), "wood")
a.cushion((0.8, 0.13, 1.84), (6, 1, 10), 0.045, "ticking", lambda p, n: (p[0], p[1] + 0.558 + 0.004 * fbm(p[0], 0, p[2], 3.0), p[2]))
cover(a, 0.815, -0.9, 0.9, 0.63, 0.13, "linen", 0.0, 1.0, 34, 14, 0.1)
cover(a, 0.835, -0.36, 0.93, 0.64, 0.33, "blanket", 0.1, 6.0, 40, 26, 0.1)
cover(a, 0.85, -0.5, -0.32, 0.652, 0.325, "linen", 0.08, 9.0, 40, 4, 0.1)
pillow(a, (0.0, 0.67, -0.7), 0.95)
# A gown, folded and folded again, and a name band laid on it.
for i in range(4):
    a.cushion((0.26 - i * 0.006, 0.014, 0.2 - i * 0.005), (3, 1, 3), 0.006, "gown", lambda p, n, i=i: (p[0] + 0.004 * i, p[1] + 0.662 + i * 0.0125 + 0.003 * fbm(p[0], i, p[2], 8.0), p[2] + 0.42))
a.shade(0.3, 18).object()


def curtain(name, width, drop, folds, gather, ragged):
    """Hangs from its hooks at y = 0, along x. b is the swing."""
    part = Part(name)

    def fn(s, t):
        ph = s * folds * math.tau + 3.2 * fbm(s, 0.1 * t, 0.0, 2.6) + 0.9 * fbm(s * 2.0, t * 1.4, folds, 1.2) * t
        open_out = (0.35 + 0.65 * t) * (0.65 + 0.8 * abs(fbm(s * 2.2, t * 0.5, 4.0, 1.5)))
        wave = math.sin(ph)
        x = s * width + 0.022 * math.sin(ph * 2.0) * open_out + (gather * (s - 0.5) * width + 0.05 * fbm(0.0, t * 1.5, folds, 1.0)) * t
        z = math.copysign(abs(wave) ** 0.7, wave) * 0.07 * open_out + 0.07 * fbm(s * 1.5, t * 1.2, folds, 1.2) * t
        dip = 0.035 * abs(math.sin(s * folds * math.pi)) * (1.0 - smooth(0.0, 0.12, t))
        y = -t * drop * (1.0 + 0.16 * fbm(s * 1.4, 3.0, 0.0, 2.6)) - dip
        eaten = ragged * (smooth(0.6, 1.0, t) + 0.8 * max(0.0, fbm(s * 1.5, t * 2.5, folds, 1.6)))
        return (x, y, z), (s * folds * 0.17, t * drop), 0.12 + eaten, t * t
    part.sheet(int(folds * 8), 18, fn, "curtain")
    return part


def rail(part, length, hang):
    bar(part, (0, 0.03, 0), (length, 0.03, 0), 0.0125, "iron")
    for x in (0.06, length * 0.5, length - 0.06):
        bar(part, (x, 0.03, 0), (x, hang, 0), 0.007, "iron", 6)
        part.lathe([(0.0, 0.0), (0.035, 0.0), (0.03, 0.012), (0.0, 0.014)], 8, "iron", (x, hang - 0.014, 0))


a = Part("curtain")      # origin where the rail meets the wall, 2.15 up; it runs to -x and gives way
bent(a, [(0, 0, 0), (-1.35, 0.015, 0), (-1.7, -0.05, -0.03), (-1.95, -0.22, -0.07), (-2.08, -0.46, -0.1)], 0.0135, "iron", 9, 0.4, 0.3)
a.lathe([(0.0, 0.0), (0.045, 0.0), (0.04, 0.012), (0.018, 0.03), (0.0, 0.03)], 10, "iron", (0, 0, 0), 0.3, ((0, 0, 1), (-1, 0, 0), (0, 1, 0)))
bar(a, (-1.0, 0.0, 0), (-1.0, 0.85, 0), 0.0075, "iron", 6)
bent(a, [(-1.8, 0.85, 0.02), (-1.81, 0.5, 0.03), (-1.75, 0.36, 0.1)], 0.0075, "iron", 6, 0.4)      # the hanger that let go
a.lathe([(0.0, 0.0), (0.035, 0.0), (0.03, 0.012), (0.0, 0.014)], 8, "iron", (-1.0, 0.836, 0))
for k in range(7):      # rings with nothing on them
    x = (-0.25, -0.31, -0.36, -0.95, -1.25, -1.33, -1.42)[k]
    a.tube([(x + 0.004 * math.cos(q), 0.021 * math.cos(q / 8 * math.tau) - 0.012, 0.021 * math.sin(q / 8 * math.tau)) for q in range(9)], 0.0018, 4, "steel", caps=False)
a.join(curtain("x", 0.42, 1.72, 6, 0.42, 0.85), lambda p: (p[0] - 0.98, p[1] - 0.03, p[2]))
a.shade(0.25, 16, None).object()

a = Part("locker")      # by the bed: 0.42 x 0.38 x 0.68, front +z
for x in (-0.2, 0.2):
    a.box((0.018, 0.6, 0.36), ((x, 0.36, 0), X, Y, Z), "paintwood", 0.4)
a.box((0.4, 0.6, 0.012), ((0, 0.36, -0.175), X, Y, Z), "paintwood", 0.4)
a.box((0.45, 0.022, 0.4), ((0, 0.67, 0.005), X, Y, Z), "paintwood", 0.3)
for y in (0.075, 0.42):
    a.box((0.39, 0.014, 0.35), ((0, y, 0), X, Y, Z), "paintwood", 0.4)
a.box((0.37, 0.15, 0.36), ((0.004, 0.54, 0.035), X, Y, Z), "paintwood", 0.2)      # its drawer, not quite shut
bar(a, (-0.04, 0.545, 0.232), (0.04, 0.545, 0.232), 0.005, "iron", 6)
q = 0.7      # and the door on one hinge
a.box((0.37, 0.32, 0.016), ((-0.19 + 0.185 * math.cos(q), 0.245, 0.185 + 0.185 * math.sin(q)), (math.cos(q), 0.03, math.sin(q)), Y, (-math.sin(q), 0, math.cos(q))), "paintwood", 0.4)
for x in (-0.18, 0.18):
    for z in (-0.15, 0.15):
        bar(a, (x, 0.0, z), (x, 0.07, z), 0.014, "iron", 7)
a.shade(0.25, 18).object()

a = Part("pendant")      # from the ceiling: flex and an enamel shade
a.lathe([(0.0, 0.0), (0.05, 0.0), (0.042, -0.022), (0.012, -0.034), (0.0, -0.034)], 12, "rubber")
a.tube([(0, -0.02, 0), (0.004, -0.3, 0.002), (0, -0.6, 0)], 0.004, 5, "cable")
a.lathe([(0.0, -0.58), (0.026, -0.585), (0.034, -0.66), (0.05, -0.68), (0.13, -0.715), (0.19, -0.765), (0.196, -0.775), (0.186, -0.768), (0.12, -0.725), (0.045, -0.692), (0.0, -0.69)][::-1], 24, "enamel", g=0.35)
a.lathe([(0.0, -0.8), (0.024, -0.79), (0.032, -0.76), (0.022, -0.72), (0.014, -0.69)], 11, "bulb", closed=False)
a.shade(0.2, 18, None).object()

a = Part("drip_stand")
for k in range(5):
    an = k / 5 * math.tau
    bent(a, [(0, 0.12, 0), (math.cos(an) * 0.08, 0.1, math.sin(an) * 0.08), (math.cos(an) * 0.27, 0.05, math.sin(an) * 0.27)], 0.011, "enamel", 6, 0.6)
    a.lathe([(0.0, 0.0), (0.02, 0.004), (0.024, 0.022), (0.02, 0.04), (0.0, 0.044)], 7, "rubber", (math.cos(an) * 0.27, 0.0, math.sin(an) * 0.27))
bar(a, (0, 0.08, 0), (0, 1.15, 0), 0.0125, "enamel", 8, 0.4)
bar(a, (0, 1.1, 0), (0.012, 1.86, 0.01), 0.0085, "iron", 7)
a.lathe([(0.0, 0.0), (0.02, 0.0), (0.022, 0.03), (0.0, 0.032)], 8, "iron", (0, 1.12, 0))
for s in (-1, 1):
    bent(a, [(0.012, 1.85, 0.01), (s * 0.1, 1.87, 0.01), (s * 0.12, 1.83, 0.01), (s * 0.095, 1.81, 0.01)], 0.0045, "iron", 6, round_by=0.02)
bar(a, (0.1, 1.82, 0.01), (0.1, 1.79, 0.01), 0.002, "iron", 4)
a.lathe([(0.0, 0.0), (0.012, 0.0), (0.014, 0.03), (0.04, 0.055), (0.042, 0.2), (0.03, 0.215), (0.0, 0.217)], 12, "bottle", (0.1, 1.575, 0.01))
path = [np.array([0.1, 1.575, 0.01])]
for k in range(26):      # the line runs down and away over the floor
    t = k / 25
    path.append(np.array([0.1 + 0.07 * math.sin(t * 5.0) + 0.5 * smooth(0.72, 1.0, t), max(1.5 * (1.0 - t / 0.72), 0.005) if t < 0.72 else 0.005, 0.03 + 0.1 * t + 0.16 * math.sin(max(t - 0.7, 0.0) * 14.0)]))
a.tube(path, 0.0032, 5, "tubing")
a.shade(0.25, 16).object()

a = Part("mug")
a.lathe([(0.0, 0.0), (0.034, 0.0), (0.037, 0.006), (0.04, 0.078), (0.043, 0.082), (0.0385, 0.08), (0.035, 0.01), (0.0, 0.008)], 14, "enamel", g=0.35)
a.tube([(0.038, 0.066, 0), (0.062, 0.062, 0), (0.066, 0.04, 0), (0.055, 0.022, 0), (0.037, 0.018, 0)], 0.0042, 5, "enamel")
a.shade(0.08, 18).object()

# ================================================================ the exam room

a = Part("couch")      # 1.96 x 0.66, head towards -x
for x in (-0.86, 0.86):
    bent(a, [(x, 0.0, -0.29), (x, 0.5, -0.29), (x, 0.5, 0.29), (x, 0.0, 0.29)], 0.017, "enamel", 8, 0.35, 0.08)
    bar(a, (x, 0.16, -0.29), (x, 0.16, 0.29), 0.011, "enamel", 7, 0.5)
for z in (-0.29, 0.29):
    bar(a, (-0.94, 0.5, z), (0.94, 0.5, z), 0.017, "enamel", 8, 0.2)
    bar(a, (-0.86, 0.16, z), (0.86, 0.16, z), 0.011, "enamel", 7, 0.5)
a.box((1.7, 0.012, 0.56), ((0, 0.172, 0), X, Y, Z), "enamel", 0.55)


def split(p, n):
    return 0.15 + 0.85 * max(0.0, 1.0 - abs(p[2] - 0.05 * math.sin(p[0] * 9.0)) / 0.05) * smooth(-0.25, 0.0, p[0]) * smooth(0.55, 0.3, p[0])


def seat(p, n):
    x, y, z = p
    wear = math.exp(-((x - 0.02) / 0.35) ** 2 - (z / 0.26) ** 2) * 0.028 if y > 0 else 0.0
    return x + 0.29, y + 0.565 - wear + 0.005 * fbm(x, y, z, 5.0) * (y > 0), z


def back(p, n):      # the head end, still cranked up
    x, y, z = p
    lift = math.radians(27)
    x -= 0.3
    y += 0.05 - 0.018 * math.exp(-((x + 0.33) / 0.16) ** 2 - (z / 0.15) ** 2) * (y > 0) + 0.004 * fbm(x, y, z, 6.0)
    return -0.38 + x * math.cos(lift) + y * math.sin(lift) * 0.5, 0.515 - x * math.sin(lift) + y * math.cos(lift), z


a.cushion((1.32, 0.09, 0.64), (16, 1, 8), 0.03, "vinyl", seat, split)
a.cushion((0.6, 0.09, 0.64), (8, 1, 8), 0.03, "vinyl", back, lambda p, n: 0.2)
for s in (-1, 1):
    bar(a, (-0.72, 0.5, s * 0.22), (-0.8, 0.7, s * 0.22), 0.009, "iron", 6)
for i in range(6):      # foam in the split
    x = 0.32 + i * 0.075
    a.chunk((x, 0.578, 0.05 * math.sin((x - 0.29) * 9.0)), (0.1, 0.035, 0.045), "straw", 0.3, 12, 0.0)
bar(a, (-0.95, 0.83, -0.3), (-0.95, 0.83, 0.3), 0.008, "iron", 6)      # the paper roll
a.lathe([(0.012, 0.0), (0.045, 0.0), (0.047, 0.25), (0.045, 0.5), (0.012, 0.5)], 14, "paper", (-0.95, 0.83, -0.25), 0.3, ((1, 0, 0), (0, 0, 1), (0, 1, 0)))
def strip(s, t):
    x = lerp(-0.93, 0.18, t)
    y = 0.878 - 0.02 * t if t < 0.05 else (0.632 + 0.012 if x > -0.38 else 0.634 + (-0.38 - x) * 0.51) + 0.012 + 0.02 * abs(fbm(x * 2.0, 3.0, s, 2.6)) * smooth(0.4, 1.0, t)
    return (x, y, (s - 0.5) * 0.44 + 0.05 * smooth(0.5, 1.0, t) * fbm(x, 0, 0, 2.0)), (s * 0.44, t), 0.1 + 0.9 * smooth(0.7, 1.0, t) + 0.3 * abs(s - 0.5), 0.0
a.sheet(8, 24, strip, "paper")
a.shade(0.35, 18).object()

a = Part("trolley")      # 0.62 x 0.42 x 0.88
for x in (-0.27, 0.27):
    for z in (-0.17, 0.17):
        bar(a, (x, 0.07, z), (x, 0.84, z), 0.0105, "enamel", 7, 0.35)
        a.lathe([(0.0, 0.0), (0.028, 0.003), (0.032, 0.012), (0.028, 0.021), (0.0, 0.024)], 9, "rubber", (x + 0.012, 0.033, z), 0.0, ((1, 0, 0), (0, 0, 1), (0, 1, 0)))
        bar(a, (x, 0.03, z), (x, 0.09, z), 0.007, "iron", 5)
    bent(a, [(x, 0.8, -0.17), (x + math.copysign(0.05, x), 0.88, -0.17), (x + math.copysign(0.05, x), 0.88, 0.17), (x, 0.8, 0.17)], 0.0085, "enamel", 7, 0.3)
for y, dip in ((0.8, 0.0), (0.3, 0.02)):
    a.box((0.56, 0.008, 0.37), ((0, y, 0), X, Y, Z), "enamel", 0.5 + dip * 10)
    for z in (-0.185, 0.185):
        a.box((0.56, 0.035, 0.006), ((0, y + 0.014, z), X, Y, Z), "enamel", 0.4)
    for x in (-0.28, 0.28):
        a.box((0.006, 0.035, 0.37), ((x, y + 0.014, 0), X, Y, Z), "enamel", 0.4)


def dish(part, at, w, d, h, yaw):      # a kidney dish
    n = 18
    verts, faces, uvs = [], [], []
    rings = [(0.86, 0.0), (1.0, h), (1.05, h + 0.002), (0.96, h - 0.002), (0.82, 0.004)]
    for k, y in rings:
        for i in range(n):
            t = i / n * math.tau
            x, z = math.cos(t) * w * k, math.sin(t) * d * k + 0.42 * d * math.cos(t) ** 2
            verts.append((at[0] + x * math.cos(yaw) + z * math.sin(yaw), at[1] + y, at[2] - x * math.sin(yaw) + z * math.cos(yaw)))
    for r in range(len(rings) - 1):
        for i in range(n):
            q = [r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i]
            faces.append(q)
            uvs.append([(verts[j][0], verts[j][2] + verts[j][1]) for j in q])
    for q in (list(range(n)), [4 * n + i for i in range(n)][::-1]):
        faces.append(q)
        uvs.append([(verts[j][0], verts[j][2]) for j in q])
    part.add(verts, faces, uvs, "steel", 0.4, closed=True)


def tool(part, at, ln, yaw, kind):
    c, s = math.cos(yaw), math.sin(yaw)
    put = lambda x, y, z: (at[0] + x * c + z * s, at[1] + y, at[2] - x * s + z * c)
    if kind == "scalpel":
        part.tube([put(0, 0.004, 0), put(ln * 0.7, 0.004, 0), put(ln * 0.78, 0.003, 0), put(ln, 0.002, 0.004)], [0.0035, 0.0042, 0.003, 0.0008], 5, "steel", 0.4)
        return
    spread = 0.013 if kind == "forceps" else 0.03
    for k in (-1, 1):
        part.tube([put(0.02, 0.005, k * spread), put(ln * 0.55, 0.006, 0), put(ln, 0.003, -k * 0.002 if kind == "forceps" else -k * 0.018)], [0.0026, 0.0034, 0.0012], 5, "steel", 0.4)
        ring = [put(0.0 + 0.014 * math.cos(q / 8 * math.tau), 0.004, k * spread + 0.011 * math.sin(q / 8 * math.tau)) for q in range(9)]
        part.tube(ring, 0.0022, 4, "steel", 0.4, caps=False)


dish(a, (-0.13, 0.805, 0.05), 0.1, 0.05, 0.034, 0.3)
for i, (kind, ln) in enumerate((("forceps", 0.15), ("scissors", 0.16), ("scalpel", 0.13), ("forceps", 0.13), ("scalpel", 0.13))):      # laid out in order, still
    tool(a, (0.0 + i * 0.047, 0.806, 0.12), ln, math.pi * 0.5 + random.uniform(-0.05, 0.05), kind)
a.lathe([(0.0, 0.0), (0.035, 0.0), (0.037, 0.01), (0.037, 0.085), (0.026, 0.095), (0.029, 0.112), (0.0, 0.114)], 12, "bottle", (-0.2, 0.806, -0.11))
a.lathe([(0.0, 0.0), (0.028, 0.0), (0.028, 0.07), (0.012, 0.09), (0.012, 0.12), (0.0, 0.122)], 11, "bottle", (-0.11, 0.806, -0.13))
a.cushion((0.17, 0.028, 0.12), (4, 1, 3), 0.012, "linen", lambda p, n: (p[0] + 0.1, p[1] + 0.82 + 0.006 * fbm(p[0], 0, p[2], 9.0), p[2] - 0.1), lambda p, n: 0.4)
dish(a, (0.1, 0.305, 0.02), 0.13, 0.065, 0.045, -0.4)
a.cushion((0.24, 0.06, 0.2), (4, 1, 4), 0.02, "linen", lambda p, n: (p[0] - 0.14, p[1] + 0.338 + 0.01 * fbm(p[0], 2, p[2], 7.0), p[2] - 0.03), lambda p, n: 0.5)
a.shade(0.22, 18).object()

a = Part("lamp")      # from the ceiling: down, along, and a tired drop to the dish
a.lathe([(0.0, 0.0), (0.075, 0.0), (0.07, -0.02), (0.03, -0.045), (0.0, -0.047)], 14, "enamel", g=0.3)
elbow, wrist = (0.0, -0.62, 0.0), (0.62, -0.86, 0.08)
bar(a, (0, -0.03, 0), elbow, 0.016, "enamel", 8, 0.3)
bar(a, elbow, wrist, 0.013, "enamel", 8, 0.3)
bar(a, (0.12, -0.6, 0.012), (0.5, -0.75, 0.064), 0.006, "iron", 6)
bar(a, wrist, (0.7, -1.2, 0.1), 0.011, "enamel", 8, 0.3)
for p in (elbow, wrist, (0.7, -1.2, 0.1)):
    a.lathe([(0.0, -0.032), (0.024, -0.03), (0.027, 0.0), (0.024, 0.03), (0.0, 0.032)], 10, "iron", p, 0.2, ((1, 0, 0), (0, 0, 1), (0, 1, 0)))
tilt = 0.75
dax, day = (math.cos(tilt), math.sin(tilt), 0.0), (-math.sin(tilt), math.cos(tilt), 0.0)
top = np.array((0.7, -1.2, 0.1)) - np.array(day) * 0.03
a.lathe([(0.0, 0.0), (0.05, -0.004), (0.062, -0.05), (0.13, -0.09), (0.2, -0.155), (0.208, -0.172), (0.2, -0.168), (0.12, -0.105), (0.05, -0.07), (0.0, -0.066)][::-1], 24, "enamel", top, 0.25, (dax, day, Z))
a.lathe([(0.0, -0.17), (0.03, -0.16), (0.04, -0.13), (0.03, -0.1), (0.018, -0.07)], 12, "bulb", top, 0.0, (dax, day, Z), closed=False)
path = [np.array([0.03, -0.02, 0.02]), np.array([0.035, -0.4, 0.02]), np.array([0.09, -0.75, 0.05]), np.array([0.3, -0.88, 0.07]), np.array([0.55, -0.9, 0.09]), np.array([0.66, -1.05, 0.11]), np.array([0.69, -1.17, 0.1])]
a.tube(path, 0.0045, 5, "cable")
a.shade(0.25, 18, None).object()

a = Part("cabinet")      # 0.86 x 0.4 x 1.72, back to -z
W, D, HT = 0.86, 0.4, 1.72
sheet = 0.014
for x in (-1, 1):
    a.box((sheet, HT - 0.1, D), ((x * (W - sheet) * 0.5, 0.1 + (HT - 0.1) * 0.5, 0), X, Y, Z), "enamel", 0.35)
    for z in (-0.17, 0.17):
        a.box((0.03, 0.1, 0.03), ((x * 0.4, 0.05, z), X, Y, Z), "enamel", 0.8)
a.box((W, HT - 0.1, sheet), ((0, 0.1 + (HT - 0.1) * 0.5, -D * 0.5 + sheet * 0.5), X, Y, Z), "enamel", 0.45)
a.box((W + 0.03, 0.022, D + 0.03), ((0, HT, 0.005), X, Y, Z), "enamel", 0.4)
a.box((W, sheet, D), ((0, 0.108, 0), X, Y, Z), "enamel", 0.7)
for y in (0.5, 0.84, 1.18, 1.48):
    a.box((W - 0.03, 0.012, D - 0.05), ((0, y, -0.015), X, Y, Z), "enamel", 0.4)


def door(hinge, swing, whole):
    s = -1 if hinge < 0 else 1
    w, h = W * 0.5 - 0.004, HT - 0.58
    ca, sa = math.cos(swing), math.sin(swing)
    ax = (-s * ca, 0.0, sa)
    az = (s * sa, 0.0, ca) if s < 0 else (sa, 0.0, ca)
    o = np.array([hinge, 0.54 + h * 0.5, D * 0.5 + 0.006])
    at = lambda u, v: o + np.array(ax) * u + np.array(Y) * v
    for u in (0.016, w - 0.016):
        a.box((0.032, h, 0.016), (at(u, 0), ax, Y, az), "enamel", 0.35)
    for v in (-h * 0.5 + 0.016, h * 0.5 - 0.016, 0.0):
        a.box((w, 0.032 if v else 0.018, 0.016), (at(w * 0.5, v), ax, Y, az), "enamel", 0.35)
    bar(a, at(w - 0.016, -0.05) + np.array(az) * 0.02, at(w - 0.016, 0.05) + np.array(az) * 0.02, 0.005, "iron", 6)
    for lo, hi, ok in ((-h * 0.5 + 0.03, -0.008, whole), (0.008, h * 0.5 - 0.03, True)):
        if ok:
            q = [at(0.032, lo), at(w - 0.032, lo), at(w - 0.032, hi), at(0.032, hi)]
            a.add(q, [[0, 1, 2, 3]], [[(0, 0), (w, 0), (w, h), (0, h)]], "pane")
        else:      # only the teeth of it
            for u, v, du, dv in ((0.032, lo, 0.13, 0.16), (w - 0.032, lo, -0.1, 0.24), (0.032, hi, 0.06, -0.14), (w * 0.55, lo, 0.1, 0.07), (w - 0.032, hi, -0.16, -0.07)):
                q = [at(u, v), at(min(max(u + du, 0.032), w - 0.032), v), at(u, v + dv)]
                a.add(q, [[0, 1, 2]], [[(0, 0), (1, 0), (0, 1)]], "pane")


door(-W * 0.5 + 0.004, 0.0, True)
door(W * 0.5 - 0.004, 0.95, False)
for s in (-1, 1):      # the drawers under them
    a.box((W * 0.5 - 0.02, 0.36, 0.016), ((s * W * 0.25, 0.32, D * 0.5 + 0.004), X, Y, Z), "enamel", 0.6)
    bar(a, (s * 0.06, 0.3, D * 0.5 + 0.03), (s * 0.06, 0.4, D * 0.5 + 0.03), 0.005, "iron", 6)
for y, count in ((0.5, 5), (0.84, 6), (1.18, 4), (1.48, 5)):
    for i in range(count):
        x = -0.34 + i * 0.68 / max(count - 1, 1) + random.uniform(-0.04, 0.04)
        z = random.uniform(-0.1, 0.08)
        r, h = random.uniform(0.024, 0.045), random.uniform(0.07, 0.2)
        kind = random.choice(("bottle", "bottle", "jar", "enamel"))
        if random.random() < 0.18:
            a.lathe([(0.0, 0.0), (r, 0.0), (r, h), (r * 0.5, h + 0.02), (0.0, h + 0.02)], 10, kind, (x, y + 0.006 + r, z), 0.3, ((0, 0, 1), (1, 0, 0), (0, 1, 0)))
        else:
            a.lathe([(0.0, 0.0), (r, 0.0), (r, h * 0.72), (r * 0.45, h * 0.86), (r * 0.5, h), (0.0, h)], 10, kind, (x, y + 0.006, z), 0.3)
a.shade(0.3, 18).object()

a = Part("sink")      # hung on a wall behind it (-z), rim at 0.82
def bowl(p, n):
    x, y, z = p
    if y > 0:
        u, w = x / 0.2, (z - 0.02) / 0.13
        d = max(abs(u), abs(w)) ** 4 + (u * u + w * w) * 0.3
        y -= 0.13 * (1.0 - smooth(0.55, 1.05, d))
    else:
        x *= 0.72
        z = z * 0.72 - 0.05
    return x, y + 0.75, z + 0.2
a.cushion((0.52, 0.15, 0.4), (15, 2, 13), 0.03, "enamel", bowl, lambda p, n: 0.2 + 0.7 * math.exp(-(p[0] / 0.05) ** 2) * smooth(0.1, -0.1, p[2]) * (p[1] > 0) + 0.3 * math.exp(-(p[0] ** 2 + p[2] ** 2) / 0.003))
a.box((0.52, 0.18, 0.02), ((0, 0.9, 0.012), X, Y, Z), "enamel", 0.45)
for s in (-1, 1):
    a.lathe([(0.0, 0.0), (0.018, 0.0), (0.012, 0.03), (0.012, 0.055), (0.0, 0.058)], 9, "steel", (s * 0.12, 0.82, 0.06), 0.4)
    for k in range(2):
        q = k * math.pi * 0.5 + 0.4 * s
        bar(a, (s * 0.12 - 0.03 * math.cos(q), 0.88, 0.06 - 0.03 * math.sin(q)), (s * 0.12 + 0.03 * math.cos(q), 0.88, 0.06 + 0.03 * math.sin(q)), 0.005, "steel", 6, 0.4)
bent(a, [(0, 0.82, 0.05), (0, 0.98, 0.05), (0, 0.99, 0.17), (0, 0.95, 0.18)], 0.0095, "steel", 8, 0.4, 0.05)
bent(a, [(0, 0.67, 0.19), (0, 0.5, 0.19), (0.0, 0.46, 0.13), (0.0, 0.54, 0.1), (0.0, 0.56, 0.0)], 0.017, "iron", 8, 0.4, 0.04)
for s in (-1, 1):
    bent(a, [(s * 0.12, 0.72, 0.06), (s * 0.12, 0.4, 0.05), (s * 0.14, 0.0, 0.035)], 0.008, "iron", 6, 0.4)
    a.box((0.02, 0.16, 0.26), ((s * 0.19, 0.62, 0.13), X, Y, Z), "iron", 0.5)
a.shade(0.3, 20, None).object()

a = Part("chart")      # the eye chart: on one nail, curling. Its top left corner is the origin.
def curl(s, t):
    x, y = s * 0.42, -t * 0.63
    lift = 0.012 + 0.11 * (smooth(0.55, 1.0, t) * smooth(0.3, 1.0, s)) ** 1.6 + 0.02 * smooth(0.7, 1.0, s) * (1.0 - t)
    return (x - 0.25 * lift * s, y + 0.35 * lift * t, lift), (s, 1.0 - t), 0.0, 0.0
a.sheet(12, 16, curl, "chart")
a.lathe([(0.0, 0.0), (0.006, 0.0), (0.006, 0.004), (0.0, 0.006)], 7, "iron", (0.02, -0.02, 0.013), 0.0, ((1, 0, 0), (0, 0, 1), (0, 1, 0)))
a.shade(0.2, 14, None).object()

# ================================================================ the stairs

a = Part("flight")      # origin at the foot, between the walls; climbs towards -z
STEPS, RUN = 16, 4.25
GO, RISE = RUN / STEPS, UP / STEPS
for i in range(STEPS):
    z0, y1 = -GO * i, RISE * (i + 1) - 0.04
    seed = i * 3.7
    n = 26
    prof = [(0.0, -RISE), (0.0, -0.045), (0.026, -0.038), (0.03, -0.014), (0.018, 0.0), (-0.035, 0.0), (-0.12, 0.0), (-GO, 0.0)]
    verts, wear = [], []
    for j in range(n + 1):
        x = -0.9 + 1.8 * j / n
        foot = math.exp(-((x + 0.27) / 0.24) ** 2) + math.exp(-((x - 0.27) / 0.24) ** 2)
        bite = max(0.0, fbm(x, seed, 0.0, 3.2) - 0.32) * 0.17
        for k, (dz, dy) in enumerate(prof):
            front = smooth(-0.13, 0.02, dz) if k > 1 else 0.0
            y = y1 + dy - 0.017 * foot * front * (k > 3) - bite * 0.45 * (k in (3, 4)) - 0.004 * abs(fbm(x, dz, seed, 6.0)) * (k > 3)
            verts.append((x, y, z0 + dz - bite * (k in (2, 3, 4)) + 0.004 * fbm(x, seed, k, 5.0) * (k > 0)))
            wear.append(0.2 + 0.6 * smooth(0.75, 0.9, abs(x)) + (0.4 if k > 5 else 0.0))
    m = len(prof)
    faces, uvs = [], []
    run = np.cumsum([0.0] + [math.dist(prof[k], prof[k - 1]) for k in range(1, m)])
    for j in range(n):
        for k in range(m - 1):
            f = [j * m + k, (j + 1) * m + k, (j + 1) * m + k + 1, j * m + k + 1]
            faces.append(f)
            uvs.append([(verts[q][0] + seed, run[q % m] + seed) for q in f])
    a.add(verts, faces, uvs, "stone", wear)
    if i not in (2, 7, 8, 13):      # brass-coloured once: the strip each foot came down on
        x0, x1 = (-0.86, 0.86) if i % 5 != 1 else ((-0.86, 0.1) if i % 2 else (-0.2, 0.86))
        def strip(s, t, x0=x0, x1=x1, y1=y1, z0=z0, loose=(i % 5 == 4)):
            x = lerp(x0, x1, s)
            foot = math.exp(-((x + 0.27) / 0.24) ** 2) + math.exp(-((x - 0.27) / 0.24) ** 2)
            up = 0.07 * smooth(0.72, 1.0, s) ** 2 if loose else 0.0
            z, y = ((0.034, -0.03), (0.034, 0.004), (-0.022, 0.004))[int(round(t * 2))]
            return (x, y1 + y - 0.015 * foot * (t > 0.1) + up, z0 + z), (x, t * 0.09), 0.3, 0.0
        a.sheet(16, 2, strip, "brass")
for s in (-1, 1):      # the strings: sloped boards against both walls
    tilt = math.atan2(UP, RUN)
    ln = math.hypot(RUN, UP) + 0.05
    a.box((0.022, 0.27, ln), ((s * 0.889, UP * 0.5 + 0.07, -RUN * 0.5), X, (0, math.cos(tilt), math.sin(tilt)), (0, -math.sin(tilt), math.cos(tilt))), "paintwood", 0.4)
    a.box((0.034, 0.03, ln), ((s * 0.884, UP * 0.5 + 0.07 + 0.145 * math.cos(tilt), -RUN * 0.5 + 0.145 * math.sin(tilt)), X, (0, math.cos(tilt), math.sin(tilt)), (0, -math.sin(tilt), math.cos(tilt))), "paintwood", 0.3)
for i in range(46):      # plaster and grit that came down and stayed
    st = int(random.triangular(0, STEPS - 1, 3))
    side = random.choice((-1, 1))
    x = side * (0.86 - abs(random.gauss(0.0, 0.16)))
    s = random.uniform(0.02, 0.09) * (1.6 if random.random() < 0.12 else 1.0)
    a.chunk((x, RISE * (st + 1) - 0.04 + s * 0.2, -GO * (st + random.uniform(0.3, 0.9))), (s * 1.4, s * 0.7, s), "plaster", 0.3, 9)

# The balustrade.
BX = 0.8
slope = lambda z: -z / RUN * UP
def newel(z, y, h):
    a.box((0.1, h, 0.1), ((BX, y + h * 0.5, z), X, Y, Z), "paintwood", 0.3, long_u=True)
    a.box((0.13, 0.16, 0.13), ((BX, y + 0.08, z), X, Y, Z), "paintwood", 0.7)
    for yy, w in ((h - 0.16, 0.116), (h - 0.01, 0.124), (h + 0.01, 0.105)):
        a.box((w, 0.022, w), ((BX, y + yy, z), X, Y, Z), "paintwood", 0.2)
    a.lathe([(0.0, 0.0), (0.03, 0.0), (0.026, 0.018), (0.047, 0.045), (0.054, 0.075), (0.045, 0.105), (0.02, 0.124), (0.0, 0.127)], 14, "paintwood", (BX, y + h + 0.02, z), 0.2)
newel(-0.075, 0.0, 1.16)
newel(-RUN - 0.06, UP, 1.08)
rail_at = lambda z: slope(z) + 0.98
def handrail(z0, z1, dy0, dy1, dx1=0.0):
    p = [np.array([BX, rail_at(z0) + dy0, z0]), np.array([BX + dx1, rail_at(z1) + dy1, z1])]
    d = unit(p[1] - p[0])
    up = unit(np.cross(np.cross(d, Y), d))
    out = np.cross(d, up)
    for size, lift in (((0.042, 0.03), -0.022), ((0.062, 0.026), 0.004), ((0.05, 0.016), 0.024)):
        a.box((np.linalg.norm(p[1] - p[0]), size[1], size[0]), ((p[0] + p[1]) * 0.5 + up * lift, d, up, out), "paintwood", 0.25)
handrail(-0.1, -2.36, 0.0, 0.0)
handrail(-2.4, -RUN - 0.03, 0.0, 0.0)
for i in range(STEPS * 2):      # two to a tread; some gone, some kicked out
    z = -GO * (i * 0.5 + 0.35)
    if i in (0, 9, 10, 17, 23, 24, 25):
        continue
    y0, y1 = RISE * (int(i / 2) + 1) - 0.045, rail_at(z) - 0.03
    kick = 0.11 if i in (8, 11, 22) else 0.0
    mid = (y0 + y1) * 0.5
    bar(a, (BX - kick, y0 + kick * 0.2, z + kick * 0.4), (BX, y1, z), 0.0085, "iron", 6, 0.3)
    if i % 2:
        a.lathe([(0.0085, -0.05), (0.02, -0.02), (0.024, 0.0), (0.02, 0.02), (0.0085, 0.05)], 8, "iron", (BX - kick * 0.5, mid, z + kick * 0.2), 0.3, closed=False)
# A plain rail on the other wall. Its lower half has come off and hangs by one bracket.
def wallrail(p0, p1):
    a.tube([p0, p1], 0.022, 9, "paintwood", 0.3, lengthwise="u")
wallrail((-0.82, rail_at(-RUN), -RUN), (-0.82, rail_at(-2.0), -2.0))
wallrail((-0.82, rail_at(-1.95) - 0.02, -1.95), (-0.72, 0.24, -0.12))
for z in (-RUN + 0.3, -2.9, -2.1):
    bent(a, [(-0.9, rail_at(z) - 0.09, z), (-0.83, rail_at(z) - 0.09, z), (-0.82, rail_at(z) - 0.01, z)], 0.007, "iron", 6, 0.4, 0.03)
a.shade(0.3, 20, None).object()

# ================================================================ the roof coming in

def hole(name, rx, rz, beams, roots, drop):
    """A gap in a ceiling at y = 0, seen from below: the sky, then everything that is left of the roof."""
    part = Part(name)
    n = 40
    edge = [1.0 + 0.2 * fbm(math.cos(i / n * math.tau) * 1.3, math.sin(i / n * math.tau) * 1.3, rx, 1.6) + 0.07 * fbm(i * 0.9, rx, 0.0, 1.0) for i in range(n)]
    out = lambda i, k: (math.cos(i / n * math.tau) * rx * (edge[i % n] + k), math.sin(i / n * math.tau) * rz * (edge[i % n] + k))
    sky = [(0.0, -0.012, 0.0)] + [(out(i, 0.04)[0], -0.012, out(i, 0.04)[1]) for i in range(n)]
    part.add(sky, [[0, i + 1, (i + 1) % n + 1] for i in range(n)], [[(0.5, 0.5)] + [(0.5 + sky[k][0] * 0.6, 0.5 + sky[k][2] * 0.6) for k in (i + 1, (i + 1) % n + 1)] for i in range(n)], "sky")
    # The broken lip: old plaster, thick enough to cast a line.
    def lip(s, t):
        i = int(round(s * n))
        k, y = ((0.05, -0.013), (0.0, -0.05), (0.09 + 0.04 * fbm(i * 0.7, rz, 0.0, 1.0), -0.036), (0.2 + 0.1 * fbm(i * 0.5, 3.0, rx, 1.0), -0.004))[int(round(t * 3))]
        x, z = out(i, k)
        return (x, y, z), (x, z + y), 0.5, 0.0
    part.sheet(n, 3, lip, "plaster")
    count = int(rx * 2.0 / 0.085)      # laths: sound at the edge, broken in the middle
    for i in range(count):
        x = -rx + (i + 0.5) * 0.085
        reach = rz * math.sqrt(max(1.0 - (x / rx) ** 2, 0.0)) * 1.12
        for s in (-1, 1):
            if random.random() < 0.12:
                continue
            into = reach * random.uniform(0.12, 0.62)
            fall = random.random() ** 3 * drop
            p0 = np.array([x, -0.022, s * (reach + 0.05)])
            p1 = np.array([x + random.uniform(-0.03, 0.03), -0.026, s * (reach - into * 0.3)])
            p2 = np.array([x + random.uniform(-0.08, 0.08), -0.03 - fall, s * (reach - into * (1.0 if fall < 0.25 else 0.5))])
            part.beam(p0, p1, 0.032, 0.007, "lath", 0.3, 0.004)
            part.beam(p1, p2, 0.032, 0.007, "lath", 0.3, 0.02)
    for x, z0, z1, y0, y1 in beams:      # joists
        part.beam((x, y0, z0), (x + 0.05, y1, z1), 0.07, 0.13, "wood", 0.7, 0.05)
    for i in range(roots):
        q = random.random() * math.tau
        p = np.array([math.cos(q) * rx * 0.88, -0.02, math.sin(q) * rz * 0.88])
        ln = random.uniform(0.35, 1.0) * drop * 2.0
        path, k = [p], 12
        lean = np.array([-math.cos(q), 0.0, -math.sin(q)]) * 0.35
        for j in range(k):
            lean = lean * 0.75 + np.array([random.uniform(-0.35, 0.35), 0.0, random.uniform(-0.35, 0.35)])
            path.append(path[-1] + (unit(np.array([0.0, -1.0, 0.0]) + lean * 0.7)) * ln / k)
        r = random.uniform(0.006, 0.016)
        part.tube(path, [lerp(r, 0.002, (j / k) ** 0.8) for j in range(k + 1)], 5, "bark", 0.3)
        for j in (4, 7, 9):      # hair roots
            e = path[j] + np.array([random.uniform(-0.12, 0.12), -random.uniform(0.12, 0.3), random.uniform(-0.12, 0.12)])
            part.tube([path[j], (path[j] + e) * 0.5 + np.array([0.02, 0.02, 0.0]), e], [r * 0.4, r * 0.3, 0.001], 4, "bark", 0.3)
    return part


a = hole("roof_hall", 1.0, 0.72, [(-0.62, -0.95, 0.95, -0.1, -0.1), (0.05, -0.95, 0.25, -0.1, -0.2), (0.62, -0.95, 0.95, -0.1, -0.1)], 11, 0.7)
for i in range(5):      # rebar the slab left behind
    q = random.uniform(0.3, 2.8) + i
    p = np.array([math.cos(q) * 0.95, -0.03, math.sin(q) * 0.68])
    d = -unit(p * np.array([1, 0, 1]))
    a.tube([p, p + d * 0.2 + np.array([0, -0.03, 0]), p + d * 0.34 + np.array([0.02, -0.22, 0]), p + d * 0.36 + np.array([0.05, -0.22 - random.uniform(0.1, 0.4), 0.03])], 0.0065, 6, "iron", 0.4)
a.shade(0.3, 16, None).object()
hole("roof_ward", 0.82, 0.42, [(-0.38, -0.6, 0.6, -0.1, -0.1), (0.3, -0.6, 0.1, -0.1, -0.16)], 13, 0.62).shade(0.3, 16, None).object()

a = Part("laths")      # where the ceiling's skin fell off: 1.3 x 0.9, bare laths and the dark behind them
def patch(s, t):
    q = s * math.tau
    k = t * (1.0 + 0.22 * fbm(math.cos(q) * 1.4, math.sin(q) * 1.4, 2.0, 1.7))
    return (math.cos(q) * 0.65 * k, -0.004, math.sin(q) * 0.45 * k), (math.cos(q) * k, math.sin(q) * k), 1.0, 0.0
a.sheet(30, 1, patch, "black")
def edge(s, t):
    q = s * math.tau
    k = (1.0 + 0.22 * fbm(math.cos(q) * 1.4, math.sin(q) * 1.4, 2.0, 1.7)) * (0.95 + 0.2 * t)
    return (math.cos(q) * 0.65 * k, (-0.006, -0.024, -0.003)[int(round(t * 2))], math.sin(q) * 0.45 * k), (math.cos(q) * k * 0.65, math.sin(q) * k * 0.45), 0.4, 0.0
a.sheet(30, 2, edge, "plaster")
for i in range(15):
    x = -0.6 + i * 0.086
    reach = 0.47 * math.sqrt(max(1.0 - (x / 0.68) ** 2, 0.0))
    if i in (5, 6, 11):
        s = 1 if i != 6 else -1
        a.beam((x, -0.012, s * reach), (x, -0.013, s * reach * 0.3), 0.032, 0.007, "lath", 0.3, 0.01)
        a.beam((x, -0.013, s * reach * 0.3), (x + 0.05, -0.2 - 0.1 * (i % 3), -s * reach * 0.05), 0.032, 0.007, "lath", 0.3, 0.02)
    else:
        a.beam((x, -0.012, -reach), (x + random.uniform(-0.01, 0.01), -0.014, reach), 0.032, 0.007, "lath", 0.3)
a.shade(0.15, 14, None).object()

a = Part("crumbs")      # what falls when a ceiling lets go of its plaster
for i in range(64):
    q, r = random.random() * math.tau, 0.62 * abs(random.gauss(0.0, 0.62))
    s = lerp(0.015, 0.17, random.random() ** 3.0)
    a.chunk((math.cos(q) * r, s * 0.12, math.sin(q) * r), (s * 1.3, s * 0.34, s), "plaster", 0.3, 9)
for i in range(7):
    q, r, w = random.random() * math.tau, random.uniform(0.0, 0.4), random.random() * math.tau
    ln = random.uniform(0.15, 0.5)
    c = np.array([math.cos(q) * r, 0.02 + 0.01 * i, math.sin(q) * r])
    d = np.array([math.cos(w), random.uniform(-0.03, 0.08), math.sin(w)]) * ln * 0.5
    a.beam(c - d, c + d, 0.032, 0.007, "lath", 0.3, 0.02)
a.shade(0.15, 14, 0.0).object()

a = Part("roots")      # down a wall (z = 0, the wall behind): 1.5 wide, from y = 0 to -2.9
def creep(x, y, ln, r, q, depth):
    path, rad = [], []
    n = max(int(ln / 0.09), 4)
    for k in range(n + 1):
        path.append(np.array([x, y, r * 0.6 + 0.012 + 0.012 * fbm(x, y, 3.0, 4.0)]))
        rad.append(lerp(r, 0.0015, (k / n) ** 1.3))
        if depth and k > 2 and random.random() < 0.2:
            creep(x, y, ln * random.uniform(0.2, 0.5) * (1 - k / n + 0.2), rad[-1] * 0.6, q + random.choice((-1, 1)) * random.uniform(0.5, 1.0), depth - 1)
        q = q * 0.9 + random.uniform(-0.38, 0.38)
        x, y = x + math.sin(q) * ln / n, y - math.cos(q) * ln / n
    a.tube(path, rad, 5, "bark", 0.4)
for i in range(6):
    creep(random.uniform(-0.45, 0.45), 0.0, random.uniform(1.4, 2.9), random.uniform(0.009, 0.022), random.uniform(-0.4, 0.4), 2)
for p in a.v:
    p[2] = max(p[2], 0.001)
a.shade(0.12, 14, None).object()

# ================================================================ the ward's floor. Both in the ward's own corner coordinates.

a = Part("trail")      # bare boards: the way in from the door, walked every night. g fades it out at the edges
way = [np.array(q) for q in ((3.0, 5.45), (2.92, 4.7), (2.62, 3.8), (2.25, 3.0), (1.9, 2.4), (1.55, 1.95))]
def along(t):
    k = min(int(t * (len(way) - 1)), len(way) - 2)
    u = t * (len(way) - 1) - k
    p = [way[max(k - 1, 0)], way[k], way[k + 1], way[min(k + 2, len(way) - 1)]]
    return 0.5 * (2 * p[1] + (p[2] - p[0]) * u + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * u * u + (3 * p[1] - p[0] - 3 * p[2] + p[3]) * u ** 3)
def tread(s, t):
    c = along(t)
    d = along(min(t + 0.02, 1.0)) - along(max(t - 0.02, 0.0))
    d = d / np.linalg.norm(d)
    w = 0.5 + 0.1 * fbm(t * 6.0, 0.0, 0.0, 1.0)
    p = c + np.array([-d[1], d[0]]) * (s - 0.5) * 2.0 * w
    return (p[0], 0.0045, p[1]), (p[0], p[1]), (1.0 - abs(s - 0.5) * 2.0) * smooth(1.0, 0.86, t) * smooth(-0.04, 0.05, t), 0.0
a.sheet(10, 40, tread, "trail")
a.object()

a = Part("moss")      # under the crack in the roof, where the rain comes in
def cushion_moss(s, t):
    x, z = (s - 0.5) * 2.3, (t - 0.5) * 1.9
    r = math.hypot(x / 1.05, z / 0.85) * (1.0 + 0.3 * fbm(x, 1.0, z, 1.6))
    clump = max(0.0, fbm(x, 3.0, z, 3.4)) * 0.07 + max(0.0, fbm(x, 7.0, z, 9.0)) * 0.022
    return (3.3 + x, 0.004 + clump * smooth(1.05, 0.5, r), 2.75 + z), (x, z), smooth(0.35, 1.05, r) * 0.95 + 0.25 * max(0.0, -fbm(x, 3.0, z, 3.4)), 0.0
a.sheet(48, 40, cushion_moss, "moss")
a.shade(0.1, 12, 0.0).object()

a = Part("heap")      # what the roof came down as. World x 13.3..15.9, z 5.65..7.85; origin (14.6, floor, 6.75)
def lie(x, z):
    big = smooth(-1.12, -0.35, x + 0.2 * fbm(z, 1.0, 0.0, 1.5)) * (0.72 + 0.26 * fbm(x, 2.0, z, 1.1)) * (0.75 + 0.25 * smooth(-0.6, 1.2, x))
    small = 0.32 * math.exp(-((x + 1.0) / 0.3) ** 2 - ((z - 0.42) / 0.48) ** 2) + 0.22 * math.exp(-((x + 1.1) / 0.26) ** 2 - ((z + 0.75) / 0.3) ** 2)
    return max(big, small)
def ground(s, t):
    x, z = lerp(-1.62, 1.28, s), lerp(-1.1, 1.1, t)
    h = lie(x, z)
    return (x, h * 0.92 - 0.02 + 0.03 * fbm(x, 0.0, z, 6.0) * smooth(0.02, 0.2, h), z), (x, z), 0.4, 0.0
a.sheet(40, 26, ground, "dirt")
def strewn(count, lo, hi, mat, squash, sink):
    for _ in range(count):
        x, z = random.uniform(-1.55, 1.2), random.uniform(-1.02, 1.02)
        h = lie(x, z)
        if h < 0.05 and random.random() < 0.72:
            continue
        s = lerp(lo, hi, random.random() ** 2.2)
        a.chunk((x, h * 0.92 + s * sink, min(max(z, -1.08 + s * 0.6), 1.08 - s * 0.6)), (s * random.uniform(0.9, 1.7), s * squash, s), mat, random.uniform(0.0, 0.5), 10)
strewn(26, 0.24, 0.62, "stone", 0.55, 0.06)
strewn(110, 0.05, 0.2, "stone", 0.7, 0.12)
strewn(70, 0.05, 0.26, "plaster", 0.22, 0.05)
for _ in range(34):      # brick
    x, z = random.uniform(-1.8, 1.15), random.uniform(-0.95, 0.95)
    if lie(x, z) < 0.05:
        continue
    q, w = random.random() * math.tau, random.uniform(-0.5, 0.5)
    ax = np.array([math.cos(q) * math.cos(w), math.sin(w), math.sin(q) * math.cos(w)])
    az = unit(np.cross(ax, [0.1, 1, 0.2]))
    a.box((random.choice((0.23, 0.23, 0.13)), 0.068, 0.11), ((x, lie(x, z) * 0.92 + 0.04, z), ax, np.cross(az, ax), az), "brick", 0.3, 0.012)
for p0, p1 in (((-1.0, 0.16, -0.75), (0.75, 1.55, 0.2)), ((-0.75, 0.2, 0.85), (0.95, 1.12, -0.6)), ((0.35, 0.6, 0.9), (0.95, 1.95, 0.55)), ((-1.5, 0.07, 0.1), (-0.2, 0.72, 0.62))):
    a.beam(p0, p1, 0.075, 0.13, "wood", 0.6, 0.06, random.uniform(-0.4, 0.4))
for _ in range(26):      # laths
    x, z = random.uniform(-1.6, 1.0), random.uniform(-0.9, 0.9)
    q, ln = random.random() * math.tau, random.uniform(0.3, 0.95)
    h = lie(x, z) * 0.92 + 0.07
    d = np.array([math.cos(q), random.uniform(-0.1, 0.55), math.sin(q)]) * ln
    a.beam((x, h, z), (min(max(x + d[0], -1.5), 1.25), max(h + d[1], 0.03), min(max(z + d[2], -1.05), 1.05)), 0.034, 0.008, "lath", 0.2, 0.02)
for _ in range(9):      # rebar, bent where it gave
    x, z = random.uniform(-0.7, 0.9), random.uniform(-0.85, 0.85)
    p = np.array([x, lie(x, z) * 0.85, z])
    d = unit(np.array([random.uniform(-1, 0.4), random.uniform(0.5, 1.3), random.uniform(-0.7, 0.7)]))
    path = [p]
    for k in range(7):
        d = unit(d + np.array([random.uniform(-0.3, 0.3), random.uniform(-0.36, 0.1), random.uniform(-0.3, 0.3)]))
        path.append(path[-1] + d * 0.105)
    for q in path:
        q[2] = min(max(q[2], -1.08), 1.08)
    a.tube(path, 0.007, 6, "iron", 0.4)
for i in range(9):      # and the roots that found it
    z = random.uniform(-0.9, 0.9)
    x, q = random.uniform(0.7, 1.2), math.pi + random.uniform(-0.6, 0.6)
    path, rad = [], []
    r = random.uniform(0.018, 0.036)
    for k in range(26):
        path.append(np.array([x, lie(x, z) * 0.92 + 0.045 + 0.03 * fbm(x, z, i, 3.0), min(max(z, -1.05), 1.05)]))
        rad.append(lerp(r, 0.004, k / 25))
        q += random.uniform(-0.42, 0.42)
        q = min(max(q, math.pi - 1.0), math.pi + 1.0) if x > -1.45 else random.choice((0.5, 5.8)) * math.pi
        x, z = x + math.cos(q) * 0.115, z + math.sin(q) * 0.115
    a.tube(path, rad, 6, "bark", 0.6)
a.shade(0.35, 18, 0.0).object()
export(sys.argv[sys.argv.index("--") + 1])
