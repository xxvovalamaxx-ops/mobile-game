"""Bedding for the ward's three beds and the one curtain still up. The cloth is dropped, not drawn: Blender's own simulation lets it fall.

blender -b --factory-startup -P tools/models/ward_beds.py -- assets/models/own/ward/beds.glb [--look=bed_made] [--out=folder]
Beds: origin at the middle of the bed on the floor, head towards -z; they lie on the scanned frame, whose springs are at 0.49.
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bedding import lay_down, mattress, pillow_at, slab, stuffing
from meshkit import Part, curve, drape, export, fbm, grid, lerp, preview, smooth, start, unit

ARGS = sys.argv[sys.argv.index("--") + 1:]
LOOK = next((a[7:].split(",") for a in ARGS if a.startswith("--look=")), [])
OUT = next((a[6:] for a in ARGS if a.startswith("--out=")), "")
start()
X, Y, Z = np.eye(3)
SPRINGS = 0.492


def wanted(name):
    random.seed(sum(ord(c) * 31 ** i for i, c in enumerate(name)) % 99991)
    return not LOOK or name in LOOK


# ================================================================ the first bed: rain came through the roof onto it for fifty years
if wanted("bed_sunk"):
    a = Part("bed_sunk")
    def sunk(p, n):
        x, y, z = p
        dip = math.exp(-(x / 0.34) ** 2 - ((z - 0.12) / 0.5) ** 2)
        t = (y + 0.065) / 0.13
        h = t * 0.13 * (1.0 - 0.62 * dip) * (1.0 - 0.18 * fbm(x, 1.0, z, 2.0)) - 0.05 * dip * (1 - t)
        side = smooth(0.3, 0.42, abs(x))
        return np.array((x * (1.0 + 0.05 * dip * t), SPRINGS + max(h, 0.004 * t) - side * 0.035 * dip, z + 0.012 * fbm(x, 0, z, 2.0)))
    def split(p):      # a long tear down the middle of the hollow
        return 0.085 + 0.05 * fbm(p[0], 0.0, p[2], 4.0) - abs(p[0] - 0.05 * math.sin(p[2] * 5.0)) - max(abs(p[2] - 0.12) - 0.4, 0.0) if p[1] > 0 else -1.0
    mattress(a, sunk, split)
    stuffing(a, sunk, split, 210)
    for x, z in ((-0.03, -0.12), (0.04, 0.07), (-0.02, 0.27), (0.05, 0.42)):      # the springs have come up through it
        c = sunk(np.array((x, -0.03, z)), Y)
        lean = np.array((random.uniform(-0.3, 0.3), 1.0, random.uniform(-0.3, 0.3)))
        u = unit(np.cross(lean, X))
        v = unit(np.cross(lean, u))
        a.tube([c + lean * 0.085 * t + (u * math.cos(t * 4.5 * math.tau) + v * math.sin(t * 4.5 * math.tau)) * (0.032 - 0.013 * math.sin(t * math.pi)) for t in [k / 58 for k in range(59)]], 0.0021, 5, "iron", 0.7)
    bed = Part("solid")
    bed.cushion((0.8, 0.13, 1.84), (12, 1, 26), 0.03, "x", sunk)
    rail = slab((0.9, 0.03, 0.04), (0, 0.8, 1.0), (4, 1, 1))
    lay_down(a, 28, 22, 1.02, 0.78, (0.12, 0.74, 0.56), [bed, slab((3.0, 0.1, 3.0), (0, -0.05, 0), (4, 1, 4))], "linen", 60, bend=0.25, wear=0.32, turn=0.35, wild=0.5)
    pillow_at(a, (0.08, SPRINGS + 0.09, -0.72), 0.9, 0.35, "ticking")
    a.shade(0.22, 22).object(0.6)

# ================================================================ the second: pulled off in a hurry, and left
if wanted("bed_slid"):
    a = Part("bed_slid")
    def slid(p, n):
        x, y, z = p
        x = x + 0.3 + 0.05 * z
        over = max(x - 0.4, 0.0)      # past the rail it bends and hangs
        bend = min(over / 0.16, 1.0)
        ang = bend * 1.12
        h = y + 0.065
        if over <= 0.0:
            q = np.array((x, SPRINGS + h, z))
        else:
            run = min(over, 0.16)
            arc = 0.16 / 1.12
            q = np.array((0.4 + arc * math.sin(run / arc), SPRINGS - arc * (1 - math.cos(run / arc)), z))
            q = q + np.array((math.sin(ang), math.cos(ang), 0)) * h
            q = q + np.array((math.cos(ang), -math.sin(ang), 0)) * max(over - 0.16, 0.0)
        q[1] += 0.012 * fbm(x, 2.0, z, 2.4)
        return q
    mattress(a, slid)
    solid = Part("solid")
    solid.cushion((0.8, 0.13, 1.84), (16, 1, 20), 0.03, "x", slid)
    ground = slab((3.4, 0.1, 3.2), (0.6, -0.05, 0), (4, 1, 4))
    lay_down(a, 34, 34, 1.25, 1.3, (0.34, 0.86, 0.2), [solid, ground], "linen", 75, bend=0.2, wear=0.28, turn=-0.4, wild=0.3, itself=True)
    pillow_at(a, (0.86, 0.0, -0.62), 1.2, 1.0)
    a.shade(0.25, 22).object(0.7)

# ================================================================ the third: made. It has been made every day.
if wanted("bed_made"):
    a = Part("bed_made")
    flat = lambda p, n: np.array((p[0], SPRINGS + (p[1] + 0.065) * (1.0 - 0.06 * math.exp(-(p[0] / 0.25) ** 2)), p[2]))
    mattress(a, flat)
    solid = Part("solid")
    solid.cushion((0.81, 0.135, 1.85), (14, 1, 26), 0.03, "x", flat)
    top = SPRINGS + 0.13
    lay_down(a, 20, 14, 1.02, 0.62, (0, top + 0.02, -0.6), [solid], "linen", 40, bend=0.6, wear=0.08)
    over = Part("over")
    over.cushion((0.83, 0.142, 1.87), (14, 1, 26), 0.03, "x", flat)
    b = lay_down(a, 36, 34, 1.5, 1.42, (0, top + 0.045, 0.26), [over], "blanket", 65, bend=1.6, hem=0.0045, wear=0.1, mass=0.45, stripe="blanket")
    # The sheet turned down over it: a hand's breadth, the same each side.
    third = Part("third")
    third.cushion((0.845, 0.156, 1.87), (14, 1, 26), 0.03, "x", flat)
    lay_down(a, 32, 6, 1.34, 0.24, (0, top + 0.06, -0.42), [third], "linen", 45, bend=0.5, wear=0.08)
    pillow_at(a, (0.0, top + 0.012, -0.7), 2.2, 0.0)
    # A gown, folded in four, and a name band laid square on it.
    for i in range(5):
        a.cushion((0.27 - i * 0.004, 0.011, 0.2 - i * 0.003), (8, 1, 6), 0.0055, "gown", lambda p, n, i=i: np.array((p[0] * (1 + 0.01 * i) + 0.003 * math.sin(i * 2.0), p[1] * (1 - 0.3 * smooth(0.06, 0.13, abs(p[0]))) + top + 0.018 + i * 0.0098 + 0.003 * fbm(p[0], i, p[2], 7.0), p[2] + 0.42)), lambda p, n: 0.15)
    for k in range(2):
        a.tube(curve([(-0.03 + k * 0.05, top + 0.074, 0.37), (0.0 + k * 0.05, top + 0.0735, 0.4), (-0.012 + k * 0.06, top + 0.0735, 0.45), (0.02 + k * 0.05, top + 0.074, 0.5), (0.03 + k * 0.05, top + 0.05, 0.545)], 14), 0.0022, 4, "gown", 0.3)
    c = np.array((0.02, top + 0.0755, 0.425))      # paper, on a loop of thread
    a.box((0.055, 0.0009, 0.018), (c, unit(np.array((1, 0, 0.12))), Y, unit(np.array((-0.12, 0, 1)))), "paper", 0.2)
    a.tube(curve([c + X * 0.028, c + X * 0.05 + Z * 0.018, c + X * 0.03 + Z * 0.036, c - X * 0.02 + Z * 0.034, c - X * 0.046 + Z * 0.012, c - X * 0.028], 18), 0.0008, 4, "thread", 0.2)
    a.shade(0.22, 22).object(0.6)

if wanted("pillow_small"):      # the one in the nest: taken off a cot
    a = Part("pillow_small")
    def half(q, p):
        dent = math.exp(-((p[0] + 0.02) / 0.09) ** 2 - ((p[2] - 0.02) / 0.07) ** 2)
        return np.array((q[0] * 0.76, max(q[1] * 0.85 - 0.03 * dent * (q[1] > 0.03), 0.0), q[2] * 0.76))
    pillow_at(a, (0, 0, 0), 1.5, 0.0, "linen", half)
    low = min(p[1] for p in a.v)
    for p in a.v:
        p[1] -= low
    a.shade(0.12, 20, 0.0).object()

# ================================================================ the curtain, on what is left of its rail
def rust_bar(part, pts, r, n=26, g=0.55):
    path = curve(pts, n)
    part.limb(path, r, r, 12, "iron", g, ("flat", "flat"), "iron", 0.22, 0.0)


if wanted("curtain"):      # origin where the rail meets the east wall, 2.15 up; it runs to -x and gives way
    a = Part("curtain")
    rail = [(0, 0, 0), (-0.5, 0.004, 0), (-1.0, 0.006, 0), (-1.35, -0.004, -0.004), (-1.50, -0.05, -0.018), (-1.61, -0.19, -0.04), (-1.665, -0.42, -0.06), (-1.68, -0.70, -0.065)]      # the broken end hangs, clear of a head in the aisle
    rust_bar(a, rail, 0.0125, 30)
    a.lathe([(0.0, 0.0), (0.043, 0.0), (0.045, 0.003), (0.042, 0.009), (0.02, 0.014), (0.0175, 0.034), (0.0, 0.034)], 18, "iron", (0, 0, 0), 0.6, (Z, -X, Y))
    for q in (0.6, 2.7, 4.8):      # three screws
        a.lathe([(0.0, 0.0), (0.005, 0.0), (0.0042, 0.0025), (0.0, 0.003)], 8, "steel", (-0.0075, math.sin(q) * 0.032, math.cos(q) * 0.032), 0.7, (Z, -X, Y))
    for x, whole in ((-1.0, True), (-1.72, False)):      # hangers from the ceiling; the second has let go of the rail
        if whole:
            rust_bar(a, [(x, 0.012, 0), (x, 0.4, 0), (x, 0.85, 0)], 0.0062, 8)
            a.lathe([(0.0, -0.018), (0.0165, -0.018), (0.0185, -0.01), (0.0185, 0.01), (0.0165, 0.018), (0.0, 0.018)], 14, "iron", (x, 0.004, 0), 0.6, (Z, X, Y))
        else:
            rust_bar(a, [(x, 0.85, 0.02), (x - 0.01, 0.6, 0.02), (x - 0.03, 0.42, 0.05), (x + 0.02, 0.3, 0.12)], 0.0062, 14)
        a.lathe([(0.0, 0.85), (0.034, 0.85), (0.034, 0.846), (0.028, 0.838), (0.011, 0.832), (0.0, 0.832)][::-1], 14, "iron", (x, 0, 0 if whole else 0.02), 0.6)
    ring_at = lambda x: np.array((x, 0.006, 0.0))
    def hook(x, tilt=0.0, load=False):
        c = ring_at(x) - Y * 0.006
        a.tube([c + np.array((math.sin(q / 14 * math.tau) * 0.002 + tilt * math.cos(q / 14 * math.tau) * 0.012, math.cos(q / 14 * math.tau) * 0.0205 - 0.0005, math.sin(q / 14 * math.tau) * 0.0205)) for q in range(15)], 0.0016, 5, "steel", 0.6, caps=False)
    for x in (-0.22, -0.27, -0.3, -0.36, -1.22, -1.27):
        hook(x, random.uniform(-0.5, 0.5))
    # The cloth: gathered on eight hooks and let hang. Eight more hooks have nothing on them.
    nu, nv, wide, drop = 50, 30, 1.35, 1.7
    held_x = [-0.94 + k * 0.066 for k in range(9)]
    pins, pts = [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            s = i / nu * 8.0
            k = min(int(s), 7)
            u = s - k
            x = lerp(held_x[k], held_x[k + 1], u)
            z = 0.062 * math.sin(u * math.pi) * (1 if k % 2 else -1)
            y = -0.03 - 0.03 * math.sin(u * math.pi) - j / nv * drop
            pts.append(np.array((x, y, z * (1.0 if j else 0.8))))
            if j == 0 and i % 7 == 1 or j == 0 and (i == 0 or i == nu):
                pins.append(len(pts) - 1)
    pins = [i for i in range(nu + 1) if abs((i / nu * 8.0) - round(i / nu * 8.0)) < 0.07]
    faces = grid(nu, nv)
    rest = drape(pts, faces, [], pins, 48, 0.3, 14.0, 0.2, 0.004, True)
    for i in pins:
        hook(rest[i][0], random.uniform(-0.2, 0.2))
        a.tube([ring_at(rest[i][0]) - Y * 0.0265, rest[i] + Y * 0.004, rest[i] - Y * 0.012], 0.0011, 4, "steel", 0.6)
    g, b = [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            t = j / nv
            rot = 0.1 + 0.78 * smooth(0.55, 1.02, t + 0.24 * fbm(i / nu * 4.0, 1.0, 0.0, 1.3)) + 0.55 * max(0.0, fbm(i / nu * 1.9, t * 2.6, 5.0, 1.9) - 0.12)
            g.append(rot)
            b.append(t * t)
    a.thin.update(range(len(a.v), len(a.v) + len(rest)))
    a.add(rest, faces, [[((k % (nu + 1)) / nu * wide, (k // (nu + 1)) / nv * drop) for k in f] for f in faces], "curtain", g, b)
    a.tube([rest[i] for i in range(nu + 1)], 0.0045, 5, "curtain", 0.15, caps=False)      # its heading tape
    a.shade(0.16, 20, None).object()

if not LOOK and not OUT:      # what throws the shadow of the two that still have the shape of a bed
    for name in ("bed_sunk_shadow", "bed_made_shadow"):
        a = Part(name)
        a.cushion((0.84, 0.15, 1.82), (2, 1, 3), 0.02, "ticking", lambda p, n: p + np.array((0, SPRINGS + 0.07 - 0.10 * math.exp(-(p[2] / 0.5) ** 2) * (name == "bed_sunk_shadow"), 0)))
        a.object()

if OUT:
    preview(OUT, LOOK, None, ((-0.9, 0.5), (0.8, 0.45)))
else:
    export(ARGS[0])
