"""The bedroom's furniture (assets/models/own/bedroom/furniture.glb, shape.jpg, veneer_*.jpg).

  blender -b --factory-startup -P tools/models/bed_furniture.py -- [--look DIR]

A walnut suite bought when they married: bed, wardrobe, dressing table, bedside table.
The child's bed is iron, painted white, older than all of it. Real joinery at true size.

Two UV sets: the first is metres along the grain of each board, for the tiling veneer
or scan; the second is each surface's own patch of shape.jpg: r open to the air (what
the sun and the torch cannot reach), g outer edges, b where dust can lie. The game puts
wear, grime and dust on from that (src/shaders/bed_wood.gdshader).

Standing pieces are modelled where they stand (game metres, floor at y 0). Doors and
drawers have their own origin: the hinge, or the middle of the front's foot.
"""
import argparse
import math
import os
import sys
import tempfile

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bed_kit import OUT, blur, mix, normal, save, srgb, step      # noqa: E402
from bed_forms import Shape, V, look, pick, reset      # noqa: E402

rng = np.random.default_rng(1948)
WORK = tempfile.gettempdir()          # halfway house for pieces that only ship joined
MATS = ["wood", "inside", "paint", "brass", "mirror", "cushion", "iron"]


# ---------------------------------------------------------------- veneer that repeats

def tiled(px_v, px_u, nv, nu, octaves, seed, rough=0.55, warp=None):
    v, u = np.meshgrid((np.arange(px_v) + 0.5) / px_v, (np.arange(px_u) + 0.5) / px_u, indexing="ij")
    if warp is not None:
        v = v + warp
    out, amp, total = np.zeros((px_v, px_u)), 1.0, 0.0
    for k in range(octaves):
        a, b = nv * 2 ** k, nu * 2 ** k
        g = np.random.default_rng(seed * 101 + k).random((a, b))
        y, x = v * a, u * b
        i, j = np.floor(y).astype(int), np.floor(x).astype(int)
        f, h = y - i, x - j
        f, h = f * f * (3 - 2 * f), h * h * (3 - 2 * h)
        q = (g[i % a, j % b] * (1 - f) + g[(i + 1) % a, j % b] * f) * (1 - h) + (g[i % a, (j + 1) % b] * (1 - f) + g[(i + 1) % a, (j + 1) % b] * f) * h
        out += q * amp
        total += amp
        amp *= rough
    return out / total


def veneer():
    """1.0 m along the grain, 0.5 m across."""
    h, w = 512, 1024
    warp = (tiled(h, w, 2, 2, 4, 3) - 0.5) * 0.16
    rings = tiled(h, w, 9, 1, 3, 4, 0.6, warp)
    rings = 0.5 + 0.5 * np.sin(rings * 34)
    fibre = tiled(h, w, 120, 6, 2, 5, 0.6, warp)
    pore = tiled(h, w, 180, 14, 2, 6, 0.6, warp)
    chatoy = tiled(h, w, 4, 9, 3, 7)
    k = step(rings * 0.36 + fibre * 0.42 + chatoy * 0.40, 0.20, 1.0)
    col = mix((0.056, 0.0245, 0.0115), (0.158, 0.074, 0.033), k)
    dark = step(pore, 0.36, 0.26)
    col = col * (1 - 0.55 * dark[..., None])
    height = fibre * 0.00005 - dark * 0.00012 + rings * 0.00002
    craze = np.abs(tiled(h, w, 22, 40, 3, 8, 0.6) - 0.5)
    height -= step(craze, 0.016, 0.004) * step(chatoy, 0.45, 0.6) * 0.00006
    save("veneer_diff.jpg", srgb(col))
    save("veneer_nor_gl.jpg", normal(height, 0.5 / h, 1.0 / w) * 0.5 + 0.5)


# ---------------------------------------------------------------- shapes that know their grain

class Piece(Shape):
    def __init__(self, name):
        super().__init__(name, MATS)
        self.lay = self.bm.faces.layers.int.new('grain')
        self.off = self.bm.faces.layers.float.new('off')
        self.g, self.part = 1, 0

    def along(self, axis):
        """The grain of what comes next, and a new board to cut it from."""
        self.g = "xyz".index(axis)
        self.part += 1
        return self

    def face(self, verts, mat):
        f = super().face(verts, mat)
        if f is not None:
            f[self.lay] = self.g
            f[self.off] = (self.part * 0.377) % 7.0
        return f

    def plate(self, outline, a, b, at, mat, soft=0.003, axis='x'):
        """A board sawn to an outline of (across, up), from depth `a` to `b` along `axis`."""
        area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(outline, outline[1:] + outline[:1]))
        pts = outline if area > 0 else outline[::-1]
        n = len(pts)

        def inset(by):
            out = []
            for i in range(n):
                p, q, r = np.array(pts[i - 1]), np.array(pts[i]), np.array(pts[(i + 1) % n])
                e, f = q - p, r - q
                e, f = e / max(np.linalg.norm(e), 1e-9), f / max(np.linalg.norm(f), 1e-9)
                m = np.array([-(e[1] + f[1]), e[0] + f[0]])
                m = m / max(np.linalg.norm(m), 1e-9)
                k = by / max(m @ np.array([-e[1], e[0]]), 0.35)
                out.append(q + m * k)
            return out

        def ring(points, d):
            if axis == 'x':
                return [V(d, at[1] + p[1], at[0] + p[0]) for p in points]
            return [V(at[0] + p[0], at[1] + p[1], d) for p in points]
        s = soft if b > a else -soft
        slim = inset(soft)
        return self.loft([ring(slim, a), ring(pts, a + s), ring(pts, b - s), ring(slim, b)], mat)

    def moulding(self, path, profile, mat, closed=False):
        """Run a profile of (out, up) along a level path of (x, z); out is to the left of travel."""
        n = len(path)
        rings = []
        for i in range(n):
            p = np.array(path[i], float)
            e = p - np.array(path[i - 1], float) if (i or closed) else np.array(path[1], float) - p
            f = np.array(path[(i + 1) % n], float) - p if (i < n - 1 or closed) else e
            e, f = e / np.linalg.norm(e), f / np.linalg.norm(f)
            m = np.array([e[1] + f[1], -(e[0] + f[0])])
            m = m / np.linalg.norm(m)
            k = 1.0 / max(m @ np.array([e[1], -e[0]]), 0.3)
            rings.append([V(p[0] + m[0] * o * k, y, p[1] + m[1] * o * k) for o, y in profile])
        if closed:
            rings.append(rings[0])
        return self.loft(rings, mat, not closed, not closed, False)


def arch(w, h, rise, seg=14):
    """An outline standing on 0: straight sides, a shallow bow on top."""
    top = [(w / 2 * math.cos(math.pi * k / seg), h - rise + rise * math.sin(math.pi * k / seg)) for k in range(seg + 1)]
    return [(-w / 2, 0.0), (w / 2, 0.0)] + top


def panel(p, x, z0, z1, y0, y1, face, mat="wood", rail=0.075, thick=0.022, sunk=0.011):
    """A framed and panelled leaf standing in the plane x; `face` is -1 or +1: its good side."""
    a, b = x, x - thick * face
    lo, hi = min(a, b), max(a, b)
    p.along('y')
    p.box((lo, y0, z0), (hi, y1, z0 + rail), mat, 0.002)
    p.along('y')
    p.box((lo, y0, z1 - rail), (hi, y1, z1), mat, 0.002)
    for q0, q1 in ((y0, y0 + rail * 1.35), (y1 - rail, y1)):
        p.along('z')
        p.box((lo, q0, z0 + rail), (hi, q1, z1 - rail), mat, 0.002)
    p.along('y')
    front = a - sunk * face
    p.box((min(front, b + 0.003 * face), y0 + rail * 1.35, z0 + rail), (max(front, b + 0.003 * face), y1 - rail, z1 - rail), mat)
    # The bead that holds the panel in.
    r0, r1, q0, q1 = z0 + rail, z1 - rail, y0 + rail * 1.35, y1 - rail
    p.along('y')
    for (za, ya), (zb, yb) in (((r0, q0), (r0, q1)), ((r1, q0), (r1, q1)), ((r0, q0), (r1, q0)), ((r0, q1), (r1, q1))):
        p.tube([(front + 0.004 * face, ya, za), (front + 0.004 * face, yb, zb)], 0.007, mat, 6, caps=False)


# ---------------------------------------------------------------- the pieces

def big_bed():
    p = Piece("bed")
    z0, z1, x0, x1 = 1.55, 2.99, 10.125, 12.16
    mid = (z0 + z1) / 2
    for x, tall, rise in ((x0, 1.02, 0.13), (x1 - 0.05, 0.70, 0.06)):
        w = z1 - z0 - 0.10
        p.along('z')
        p.plate([(q[0], q[1] * (tall - 0.26) / tall + 0.0) for q in arch(w, tall, rise * 1.2, 18)], x + 0.012, x + 0.038, (mid, 0.26), "wood", 0.002)
        # A cap follows the bow; posts stand either side with a turned top.
        seg = 18
        line = [(x + 0.025, 0.26 + (tall - 0.26) * ((tall - rise * 1.2 + rise * 1.2 * math.sin(math.pi * k / seg)) / tall) + 0.008, mid + w / 2 * math.cos(math.pi * k / seg)) for k in range(seg + 1)]
        p.along('z')
        p.tube(line, 0.021, "wood", 10, 0.8, (1, 0, 0))
        for z in (z0 + 0.03, z1 - 0.03):
            post = tall - rise * 1.2 + 0.03
            p.along('y')
            p.box((x - 0.006, 0.0, z - 0.032), (x + 0.056, post, z + 0.032), "wood", 0.005)
            p.lathe([(0.026, 0.0), (0.036, 0.006), (0.036, 0.016), (0.022, 0.024), (0.018, 0.031), (0.030, 0.046), (0.034, 0.060), (0.027, 0.075), (0.010, 0.085), (0.0, 0.087)], "wood", 14, (x + 0.025, post, z))
        # A diamond of darker veneer let into the middle, the one ornament.
        p.along('y')
        face = x + 0.0385 if x < 11 else x + 0.0115
        out = 0.002 if x < 11 else -0.002
        c = 0.26 + (tall - 0.26) * 0.52
        p.plate([(-0.17, 0), (0, -0.085), (0.17, 0), (0, 0.085)], face - out, face + out, (mid, c), "wood", 0.0008)
    for z in (z0 + 0.012, z1 - 0.036):
        p.along('x')
        p.box((x0 + 0.05, 0.20, z), (x1 - 0.05, 0.385, z + 0.024), "wood", 0.003)
    # Boards under the mattress, for whoever looks.
    for k in range(9):
        p.along('z')
        x = x0 + 0.12 + k * 0.225
        p.box((x, 0.30, z0 + 0.04), (x + 0.09, 0.318, z1 - 0.04), "inside", 0.001)
    return p


def small_bed():
    """Iron, white, the kind hospitals sold off. A knob is missing."""
    p = Piece("cot")
    z0, z1, x0, x1 = -0.70, 0.02, 10.145, 11.72
    mid, half = (z0 + z1) / 2, (z1 - z0) / 2 - 0.016
    for x, tall in ((x0, 1.02), (x1, 0.74)):
        r = 0.16
        pts = [(x, 0.0, mid - half), (x, tall - r, mid - half)]
        pts += [(x, tall - r + r * math.sin(a), mid - half + r - r * math.cos(a)) for a in np.linspace(0.2, math.pi / 2, 7)]
        pts += [(x, tall - r + r * math.cos(a), mid + half - r + r * math.sin(a)) for a in np.linspace(0, math.pi / 2 - 0.2, 7)]
        pts += [(x, tall - r, mid + half), (x, 0.0, mid + half)]
        p.along('y')
        p.tube(pts, 0.0145, "paint", 12, 1.0, (1, 0, 0))
        low = 0.36
        p.tube([(x, low, mid - half), (x, low, mid + half)], 0.010, "paint", 8)
        n = 5
        for k in range(n):
            z = mid + (k - (n - 1) / 2) * (2 * half / (n + 0.6))
            d = abs(z - mid)
            top = tall if d < half - r else tall - r + math.sqrt(max(r * r - (d - half + r) ** 2, 0))
            bow = 0.0 if not (x == x1 and k == 3) else 0.022       # one was kicked
            p.tube([(x, low, z), (x + bow, (low + top) / 2, z + bow * 0.4), (x, top, z)], 0.0058, "paint", 8, caps=False)
            p.lathe([(0.006, -0.012), (0.012, -0.006), (0.0135, 0.0), (0.012, 0.006), (0.006, 0.012)], "paint", 10, (x, low + (top - low) * 0.52, z))
        for z in (mid - half, mid + half):
            p.lathe([(0.0145, 0.0), (0.021, 0.003), (0.021, 0.016), (0.0145, 0.020)], "paint", 12, (x, 0.0, z))
    for z in (mid - half, mid + half):
        p.along('x')
        p.box((x0, 0.285, z - 0.004), (x1, 0.325, z + 0.004), "paint", 0.001)
        p.box((x0, 0.285, z - 0.018), (x1, 0.290, z + 0.018), "paint", 0.001)
    for k in range(7):
        x = x0 + 0.14 + k * 0.215
        p.box((x, 0.292, mid - half), (x + 0.03, 0.296, mid + half), "iron", 0.0)
    return p


def bedside():
    p = Piece("bedside")
    x0, x1, z0, z1 = 10.125, 10.505, 1.03, 1.45
    for x in (x0, x1 - 0.034):
        for z in (z0, z1 - 0.034):
            p.along('y')
            p.box((x, 0.0, z), (x + 0.034, 0.60, z + 0.034), "wood", 0.004)
    for z in (z0 + 0.006, z1 - 0.024):
        p.along('y')
        p.box((x0 + 0.03, 0.20, z), (x1 - 0.03, 0.60, z + 0.018), "wood", 0.001)
    p.along('y').box((x0 + 0.004, 0.20, z0 + 0.03), (x0 + 0.014, 0.60, z1 - 0.03), "inside")
    p.along('z').box((x0 + 0.01, 0.20, z0 + 0.02), (x1 - 0.008, 0.216, z1 - 0.02), "wood", 0.002)
    p.along('z').box((x0 + 0.01, 0.430, z0 + 0.03), (x1 - 0.008, 0.444, z1 - 0.03), "wood", 0.001)
    p.along('z')
    top = [(x0 - 0.0, z0 - 0.02), (x1 + 0.02, z0 - 0.02), (x1 + 0.02, z1 + 0.02), (x0 - 0.0, z1 + 0.02)]
    p.box((x0, 0.60, z0 - 0.018), (x1 + 0.018, 0.622, z1 + 0.018), "wood", 0.005)
    p.moulding([(x0, z1 + 0.004), (x1 + 0.004, z1 + 0.004), (x1 + 0.004, z0 - 0.004), (x0, z0 - 0.004)], [(0.0, 0.578), (0.004, 0.582), (0.006, 0.590), (0.012, 0.596), (0.013, 0.600)], "wood")
    return p


WZ0, WZ1, WX, WH = 0.30, 1.86, 15.30, 2.02         # the wardrobe


def wardrobe():
    p = Piece("wardrobe")
    xb = 15.885
    p.along('y').box((WX, 0.10, WZ0), (xb, WH, WZ0 + 0.022), "wood", 0.002)
    p.along('y').box((WX, 0.10, WZ1 - 0.022), (xb, WH, WZ1), "wood", 0.002)
    # Its back stands clear of the wall: four papers and a bulge in the plaster come 4 cm into the room.
    p.along('y').box((xb - 0.052, 0.10, WZ0 + 0.02), (xb - 0.042, WH, WZ1 - 0.02), "inside")
    p.along('z').box((WX + 0.012, 0.10, WZ0 + 0.02), (xb, 0.122, WZ1 - 0.02), "inside", 0.001)
    p.along('z').box((WX, WH - 0.022, WZ0 + 0.02), (xb, WH, WZ1 - 0.02), "inside", 0.001)
    div = WZ0 + 0.92
    p.along('y').box((WX + 0.022, 0.122, div), (xb - 0.01, WH - 0.022, div + 0.018), "inside", 0.001)
    p.along('z').box((WX + 0.05, 1.70, WZ0 + 0.022), (xb - 0.01, 1.716, div), "inside", 0.002)
    for k, y in enumerate((0.52, 0.90, 1.28, 1.66)):
        p.along('z').box((WX + 0.05, y, div + 0.018), (xb - 0.01, y + 0.016, WZ1 - 0.022), "inside", 0.002)
    # Plinth, and a cornice that made it look dear.
    p.along('z').box((WX + 0.018, 0.0, WZ0 + 0.012), (WX + 0.040, 0.10, WZ1 - 0.012), "wood", 0.002)
    for z in (WZ0 + 0.012, WZ1 - 0.034):
        p.along('x').box((WX + 0.03, 0.0, z), (xb, 0.10, z + 0.022), "wood", 0.002)
    prof = [(0.0, WH - 0.004), (0.006, WH + 0.006), (0.010, WH + 0.020), (0.020, WH + 0.030), (0.036, WH + 0.036), (0.048, WH + 0.052), (0.052, WH + 0.066), (0.056, WH + 0.070), (0.056, WH + 0.086), (0.0, WH + 0.088)]
    p.along('z').moulding([(xb, WZ1), (WX, WZ1), (WX, WZ0), (xb, WZ0)], [(o, y) for o, y in prof], "wood")
    p.along('z').box((WX - 0.0, WH + 0.060, WZ0), (xb, WH + 0.080, WZ1), "wood", 0.001)
    p.along('z').tube([(15.60, 1.62, WZ0 + 0.022), (15.60, 1.616, WZ0 + 0.45), (15.60, 1.62, div)], 0.011, "brass", 10, caps=False)
    for z in (WZ0 + 0.024, div - 0.002):
        p.lathe([(0.0, 0.0), (0.022, 0.0), (0.022, 0.004), (0.013, 0.006), (0.013, 0.016)], "brass", 12, (0, 0, 0))
        p.turned((0, 0, 0), (1, 0, 0), math.pi / 2, len(p.bm.verts) - 5 * 12)
        for v in list(p.bm.verts)[-5 * 12:]:
            v.co += V(15.60, 1.62, z - (0.0 if z < 1 else 0.0))
    return p


def wardrobe_door(name, wide, side):
    """Hinged at its own origin; `side` +1 runs to +z when shut, -1 to -z. Faces -x."""
    p = Piece(name)
    a, b = (0.002, wide) if side > 0 else (-wide, -0.002)
    panel(p, -0.022, a, b, 0.0, WH - 0.105, -1)
    # The handle: a drop pull on a plate, and an escutcheon with no key in it.
    z = b - 0.036 if side > 0 else a + 0.036
    p.along('y')
    p.plate([(-0.014, -0.045), (0.014, -0.045), (0.017, 0.0), (0.014, 0.045), (0.0, 0.058), (-0.014, 0.045), (-0.017, 0.0)], -0.0225, -0.0250, (z, 0.95), "brass", 0.0006)
    p.tube([(-0.026, 0.975, z), (-0.040, 0.972, z)], 0.004, "brass", 8)
    p.tube([(-0.037, 0.974, z), (-0.040, 0.955, z), (-0.038, 0.930, z), (-0.037, 0.915, z)], [0.0035, 0.0045, 0.0065, 0.0045], "brass", 8)
    return p


DZ0, DZ1, DX, DH = 0.15, 1.29, 15.43, 0.755        # the dressing table
CZ0, CZ1, CX, CH = 1.80, 2.86, 15.40, 0.920        # the chest of drawers
CROWS = [0.092 + 0.2010 * k for k in range(4)]      # the foot of each drawer
KX, KZ, KH = (15.16, 15.84), (-0.70, -0.24), 0.640  # the sewing cabinet in the corner


def chest():
    """Four wide drawers, a heavy top. What was hers for thirty years lies on it."""
    p = Piece("chest")
    xb = 15.885
    for z in (CZ0, CZ1 - 0.022):
        p.along('y').box((CX, 0.06, z), (xb, CH - 0.022, z + 0.022), "wood", 0.002)
        for x in (CX, xb - 0.05):      # bracket feet
            p.along('y').box((x + 0.004, 0.0, z - 0.002), (x + 0.050, 0.066, z + 0.024), "wood", 0.004)
    for y in [0.072] + [q + 0.1845 for q in CROWS]:
        p.along('z').box((CX + 0.004, y, CZ0 + 0.02), (CX + 0.060, y + 0.016, CZ1 - 0.02), "wood", 0.001)
        for z in (CZ0 + 0.022, CZ1 - 0.040):      # what the drawers run on
            p.along('x').box((CX + 0.05, y, z), (xb - 0.02, y + 0.015, z + 0.018), "inside")
    p.along('z').box((xb - 0.052, 0.06, CZ0 + 0.02), (xb - 0.044, CH - 0.02, CZ1 - 0.02), "inside")
    p.along('z').box((CX - 0.022, CH - 0.024, CZ0 - 0.020), (xb, CH, CZ1 + 0.020), "wood", 0.007)
    p.along('z').box((CX - 0.008, 0.052, CZ0 - 0.006), (CX + 0.012, 0.074, CZ1 + 0.006), "wood", 0.003)
    return p


def cabinet():
    """A sewing cabinet in the corner by the window, a cloth over it."""
    p = Piece("cabinet")
    (x0, x1), (z0, z1) = KX, KZ
    for x in (x0 + 0.004, x1 - 0.040):
        for z in (z0 + 0.004, z1 - 0.040):
            p.along('y').box((x, 0.0, z), (x + 0.036, KH - 0.02, z + 0.036), "wood", 0.003)
    p.along('x').box((x0 + 0.03, 0.10, z1 - 0.026), (x1 - 0.03, KH - 0.02, z1 - 0.014), "wood", 0.001)
    p.along('x').box((x0 + 0.09, 0.16, z1 - 0.016), (x1 - 0.09, KH - 0.09, z1 - 0.008), "wood", 0.004)
    for x in (x0 + 0.012, x1 - 0.024):
        p.along('z').box((x, 0.10, z0 + 0.03), (x + 0.012, KH - 0.02, z1 - 0.03), "wood", 0.001)
    p.along('x').box((x0 + 0.03, 0.10, z0 + 0.012), (x1 - 0.03, KH - 0.02, z0 + 0.020), "inside")
    p.along('x').box((x0 - 0.012, KH - 0.020, z0 - 0.010), (x1 + 0.012, KH, z1 + 0.012), "wood", 0.006)
    return p


def dressing_table():
    p = Piece("table")
    xb = 15.885
    ped = 0.33
    for z in (DZ0, DZ1 - 0.036):
        for x in (DX, xb - 0.036):
            p.along('y')
            r0 = [V(x + 0.018 + dx * 0.012, 0.0, z + 0.018 + dz * 0.012) for dx, dz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            r1 = [V(x + 0.018 + dx * 0.018, 0.33, z + 0.018 + dz * 0.018) for dx, dz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            r2 = [V(x + 0.018 + dx * 0.018, DH - 0.02, z + 0.018 + dz * 0.018) for dx, dz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            p.loft([r0, r1, r2], "wood")
    for z in (DZ0 + ped, DZ1 - ped - 0.036):
        for x in (DX + 0.0,):
            p.along('y').box((x + 0.004, 0.31, z), (x + 0.040, DH - 0.02, z + 0.036), "wood", 0.003)
    for z in (DZ0 + 0.004, DZ0 + ped + 0.010, DZ1 - ped - 0.028, DZ1 - 0.022):
        p.along('x').box((DX + 0.02, 0.33, z), (xb - 0.01, DH - 0.02, z + 0.018), "wood", 0.001)
    for z0, z1 in ((DZ0 + 0.02, DZ0 + ped + 0.02), (DZ1 - ped - 0.02, DZ1 - 0.02)):
        p.along('z').box((DX + 0.010, 0.33, z0), (xb - 0.01, 0.346, z1), "wood", 0.002)
        p.along('z').box((DX + 0.010, 0.532, z0), (xb - 0.02, 0.546, z1), "wood", 0.001)
    p.along('z').box((DX + 0.012, 0.590, DZ0 + ped + 0.02), (xb - 0.02, 0.604, DZ1 - ped - 0.02), "wood", 0.001)
    p.along('z').box((xb - 0.012, 0.33, DZ0 + 0.02), (xb - 0.004, DH - 0.02, DZ1 - 0.02), "inside")
    p.along('z').box((DX - 0.018, DH - 0.022, DZ0 - 0.018), (xb, DH, DZ1 + 0.018), "wood", 0.006)
    # Uprights for the mirror, and the mirror itself, tipped back a little.
    mid = (DZ0 + DZ1) / 2
    for z in (mid - 0.345, mid + 0.345):
        p.along('y')
        p.lathe([(0.024, 0.0), (0.026, 0.008), (0.016, 0.016), (0.013, 0.04), (0.018, 0.06), (0.013, 0.08), (0.011, 0.20), (0.013, 0.365), (0.019, 0.390), (0.013, 0.415), (0.012, 0.455), (0.018, 0.470), (0.014, 0.490), (0.0, 0.497)], "wood", 12, (xb - 0.085, DH, z))
        p.tube([(xb - 0.085, DH + 0.395, z), (xb - 0.085, DH + 0.395, z - 0.062 * (1 if z > mid else -1))], 0.007, "brass", 8)
    start = len(p.bm.verts)
    w, h, seg = 0.58, 0.72, 40      # an oval, hung at its waist
    out = [(w / 2 * math.cos(math.tau * k / seg), h / 2 + h / 2 * math.sin(math.tau * k / seg)) for k in range(seg)]
    y0, x = DH + 0.035, xb - 0.085
    inner = [(q[0] * (1 - 0.062 / (w / 2)), 0.031 + q[1] * (1 - 0.062 / h)) for q in out]
    p.along('y')
    ring = lambda pts, d: [V(d, y0 + q[1], mid + q[0]) for q in pts]
    grow = [(q[0] * 1.0, q[1]) for q in out]
    mid_line = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(out, inner)]
    p.loft([ring(grow, x + 0.010), ring(grow, x - 0.006), ring(mid_line, x - 0.017), ring(inner, x - 0.009), ring(inner, x - 0.002)], "wood", True, False)
    p.face([v for v in (p.bm.verts.new(c) for c in ring(inner, x - 0.0035))], "mirror")
    p.turned((x, DH + 0.395, mid), (0, 0, 1), -0.10, start)
    return p


def drawer(name, wide, high, deep, knobs):
    """Origin: the middle of the foot of its front, which looks along +z (Building._drawer's frame)."""
    p = Piece(name)
    p.along('x').box((-wide / 2, 0.0, 0.0), (wide / 2, high, 0.0163), "wood", 0.0025)
    p.along('x').box((-wide / 2 + 0.012, 0.012, 0.002), (wide / 2 - 0.012, high - 0.012, 0.0215), "wood", 0.002)      # a raised field, not a slip of veneer: thin things are taken for worn ones
    iw = wide / 2 - 0.006
    for x in (-iw, iw - 0.010):
        p.along('z').box((x, 0.004, -deep), (x + 0.010, high * 0.80, 0.0), "inside", 0.001)
    p.along('x').box((-iw, 0.004, -deep), (iw, high * 0.72, -deep + 0.009), "inside", 0.001)
    p.along('x').box((-iw + 0.008, 0.010, -deep + 0.006), (iw - 0.008, 0.015, 0.0), "inside")
    for x in knobs:
        p.along('y')
        n = len(p.bm.verts)
        p.lathe([(0.0125, 0.0), (0.0125, 0.0025), (0.0055, 0.005), (0.005, 0.012), (0.011, 0.018), (0.0135, 0.024), (0.0115, 0.029), (0.005, 0.0315), (0.0, 0.032)], "brass", 14, (0, 0, 0))
        p.turned((0, 0, 0), (1, 0, 0), math.pi / 2, n)
        p.bm.verts.ensure_lookup_table()
        for v in list(p.bm.verts)[n:]:
            v.co += V(x, high * 0.5, 0.021)
    return p


def stool():
    p = Piece("stool")
    w, d, h = 0.22, 0.17, 0.41
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.along('y')
            rings = []
            for y, r, out in ((0.0, 0.011, 0.012), (0.10, 0.013, 0.004), (0.30, 0.017, 0.0), (h - 0.012, 0.018, 0.0)):
                cx, cz = sx * (w - 0.018 + out), sz * (d - 0.018 + out)
                rings.append([V(cx + ax * r, y, cz + az * r) for ax, az in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            p.loft(rings, "wood")
    for sz in (-1, 1):
        p.along('x').box((-w + 0.02, h - 0.075, sz * (d - 0.019) - 0.009), (w - 0.02, h - 0.012, sz * (d - 0.019) + 0.009), "wood", 0.002)
    for sx in (-1, 1):
        p.along('z').box((sx * (w - 0.019) - 0.009, h - 0.075, -d + 0.02), (sx * (w - 0.019) + 0.009, h - 0.012, d - 0.02), "wood", 0.002)
    # A sprung seat, sat hollow, its cord come away at one corner.
    nu, nv = 18, 14
    def seat(u, v):
        x, z = (u * 2 - 1), (v * 2 - 1)
        dome = (1 - abs(x) ** 3.2) ** 0.5 * (1 - abs(z) ** 3.2) ** 0.5
        hollow = 0.022 * math.exp(-((x + 0.1) ** 2 + z ** 2) * 2.2)
        return (x * (w + 0.004), h - 0.014 + 0.062 * dome - hollow, -z * (d + 0.004))
    p.along('x').sheet(seat, nu, nv, "cushion", 0.0)
    ring = [(sx * (w + 0.003), h - 0.012, sz * (d + 0.003)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]
    p.tube(ring, 0.005, "cushion", 6, caps=False)
    return p


def radiator():
    p = Piece("radiator")
    n, x0, z0, z1 = 15, 12.43, -0.768, -0.640
    for i in range(n):
        x = x0 + 0.04 + i * 0.0775
        for z in (z0 + 0.026, z1 - 0.026):
            pts = [(x, 0.13, z), (x, 0.17, z), (x, 0.42, z), (x, 0.52, z), (x, 0.555, z)]
            p.along('y').tube(pts, [0.021, 0.024, 0.020, 0.024, 0.021], "paint", 10, 1.0, (0, 0, 1))
        for y in (0.145, 0.545):
            p.tube([(x, y, z0 + 0.012), (x, y + (0.012 if y > 0.3 else -0.012), (z0 + z1) / 2), (x, y, z1 - 0.012)], [0.020, 0.027, 0.020], "paint", 10)
            p.tube([(x - 0.041, y, (z0 + z1) / 2), (x + 0.041, y, (z0 + z1) / 2)], 0.017, "paint", 10, caps=i in (0, n - 1))
        if i in (1, n - 2):
            p.along('y').box((x - 0.014, 0.0, (z0 + z1) / 2 - 0.03), (x + 0.014, 0.13, (z0 + z1) / 2 + 0.03), "paint", 0.004)
    xr = x0 + 0.04 + (n - 1) * 0.0775
    zc = (z0 + z1) / 2
    p.tube([(xr + 0.03, 0.145, zc), (xr + 0.085, 0.145, zc), (xr + 0.105, 0.128, zc), (xr + 0.107, 0.0, zc)], 0.0125, "paint", 10)
    p.lathe([(0.016, 0.0), (0.021, 0.004), (0.021, 0.02), (0.012, 0.026), (0.010, 0.040), (0.026, 0.044), (0.028, 0.052), (0.026, 0.060), (0.008, 0.064), (0.0, 0.065)], "brass", 14, (xr + 0.085, 0.150, zc))
    # The window board over it: swollen, its front lip split.
    p.along('x').box((12.16, 0.566, -0.80), (13.84, 0.592, -0.60), "paint", 0.004)
    # The window's own joinery: casing, two sashes, their bars, and putty gone hard.
    for lo, hi in (((12.20, 0.592, -0.80), (12.305, 2.40, -0.738)), ((13.695, 0.592, -0.80), (13.80, 2.40, -0.738)), ((12.20, 2.295, -0.80), (13.80, 2.405, -0.736)), ((12.17, 2.405, -0.80), (13.83, 2.430, -0.722))):
        p.along('y' if hi[1] - lo[1] > 0.5 else 'x').box(lo, hi, "paint", 0.004)
    # A sash window: four panes above, one below, the lower sash a finger nearer the room.
    for x0, x1, y0, y1, z in ((12.305, 12.352, 1.43, 2.295, -0.762), (13.648, 13.695, 1.43, 2.295, -0.762), (12.986, 13.014, 1.47, 2.26, -0.766),
                              (12.305, 12.356, 0.592, 1.47, -0.742), (13.644, 13.695, 0.592, 1.47, -0.742)):
        p.along('y').box((x0, y0, -0.80), (x1, y1, z), "paint", 0.004)
    for y0, y1, z in ((2.255, 2.295, -0.762), (1.848, 1.876, -0.766), (1.430, 1.468, -0.762), (0.592, 0.650, -0.742), (1.432, 1.474, -0.742)):
        p.along('x').box((12.345, y0, -0.80), (13.655, y1, z), "paint", 0.004)
    p.along('x').box((12.962, 1.472, -0.772), (13.038, 1.482, -0.738), "brass", 0.002)      # the catch, shut
    p.tube([(12.978, 1.486, -0.752), (13.000, 1.492, -0.744), (13.034, 1.488, -0.740)], [0.007, 0.005, 0.006], "brass", 8)
    for x in (12.66, 13.34):      # and two hooks to lift it by
        p.along('x').box((x - 0.022, 0.612, -0.744), (x + 0.022, 0.632, -0.722), "brass", 0.004)
    return p


def metres(ob):
    """First UV set: along the grain and across it, in metres."""
    me = ob.data
    grain = np.array([a.value for a in me.attributes['grain'].data])
    off = np.array([a.value for a in me.attributes['off'].data])
    uv = me.uv_layers.new(name="metres").data
    for f in me.polygons:
        n = (abs(f.normal.x), abs(f.normal.z), abs(f.normal.y))       # game axes
        away = int(np.argmax(n))
        g = grain[f.index]
        rest = [a for a in range(3) if a != away]
        u = g if g in rest else rest[0]
        v = [a for a in rest if a != u][0]
        for li in f.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co
            q = (c.x, c.z, -c.y)
            uv[li].uv = (q[u] + off[f.index], q[v] + off[f.index] * 1.7)


def atlas(obs, weight, margin=0.003):
    pick(obs)
    for o in obs:
        lay = o.data.uv_layers.new(name="shape")
        o.data.uv_layers.active = lay
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(50), island_margin=0.0, scale_to_bounds=False)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in obs:
        k = weight.get(o.name, 1.0)
        for d in o.data.uv_layers["shape"].data:
            d.uv = d.uv * k
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=margin, shape_method='AABB')
    bpy.ops.object.mode_set(mode='OBJECT')


def shape_material():
    m = bpy.data.materials.new("shape")
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    ao = t.nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples, ao.inputs['Distance'].default_value = 16, 0.32
    rim = t.nodes.new('ShaderNodeAmbientOcclusion')
    rim.samples, rim.inside, rim.only_local, rim.inputs['Distance'].default_value = 16, True, True, 0.0042
    inv = t.nodes.new('ShaderNodeMath')
    inv.operation, inv.inputs[0].default_value = 'SUBTRACT', 1.0
    t.links.new(rim.outputs['AO'], inv.inputs[1])
    lie = t.nodes.new('ShaderNodeAmbientOcclusion')
    lie.samples, lie.inputs['Distance'].default_value = 16, 0.10
    c = t.nodes.new('ShaderNodeCombineColor')
    t.links.new(ao.outputs['AO'], c.inputs[0])
    t.links.new(inv.outputs[0], c.inputs[1])
    t.links.new(lie.outputs['AO'], c.inputs[2])
    e = t.nodes.new('ShaderNodeEmission')
    t.links.new(c.outputs[0], e.inputs[0])
    o = t.nodes.new('ShaderNodeOutputMaterial')
    t.links.new(e.outputs[0], o.inputs[0])
    img = t.nodes.new('ShaderNodeTexImage')
    img.name = "target"
    t.nodes.active = img
    return m


def bake_shape(groups, name, side=1024, samples=24):
    """`groups`: lists of objects that see each other. Everything else is out of the room meanwhile."""
    sc = bpy.context.scene
    img = bpy.data.images.new(name, side, side)
    img.colorspace_settings.name = 'Non-Color'
    m = shape_material()
    m.node_tree.nodes["target"].image = img
    keep = {}
    every = [o for o in sc.objects if o.type == 'MESH']
    for g in groups:
        for o in g:
            keep[o.name] = [s.material for s in o.material_slots]
            for s in o.material_slots:
                s.material = m
    sc.cycles.samples = samples
    sc.render.bake.use_clear = False
    for g in groups:
        for o in every:
            o.hide_render = o not in g and not o.name.startswith("ground")
        if len(g) == 1 and not g[0].get("stands"):
            for o in every:
                if o.name.startswith("ground"):
                    o.hide_render = True
        pick(g)
        bpy.ops.object.bake(type='EMIT', margin=5, margin_type='EXTEND', use_clear=False)
    for o in every:
        o.hide_render = False
        if o.name in keep:
            for s, was in zip(o.material_slots, keep[o.name]):
                s.material = was
    img.filepath_raw = os.path.join(OUT, name)
    img.file_format = 'JPEG'
    img.save(quality=90)
    print("baked", name)


def ground():
    """Floor and walls, so that corners know they are corners."""
    for i, (a, b) in enumerate([((9, -0.05, -2), (17, 0, 6)), ((9.9, 0, -1), (10.1, 3, 5)), ((15.9, 0, -1), (16.1, 3, 5)), ((9, 0, -1), (17, 3, -0.8))]):
        s = Shape("ground%d" % i, ["g"])
        s.box(a, b, "g")
        s.finish({"g": bpy.data.materials.new("g")})


def preview_materials():
    out = {}
    for name, col, r, met in (("wood", None, 0.42, 0), ("inside", (0.21, 0.15, 0.09), 0.9, 0), ("paint", (0.44, 0.42, 0.35), 0.5, 0), ("brass", (0.30, 0.20, 0.08), 0.45, 0.9), ("mirror", (0.35, 0.36, 0.34), 0.12, 1.0),
                              ("cushion", (0.22, 0.13, 0.10), 0.95, 0), ("iron", (0.09, 0.05, 0.03), 0.9, 0.2)):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Roughness'].default_value, b.inputs['Metallic'].default_value = r, met
        if col:
            b.inputs['Base Color'].default_value = (*col, 1)
        else:
            t = m.node_tree.nodes.new('ShaderNodeTexImage')
            t.image = bpy.data.images.load(os.path.join(OUT, "veneer_diff.jpg"))
            u = m.node_tree.nodes.new('ShaderNodeUVMap')
            u.uv_map = "metres"
            s = m.node_tree.nodes.new('ShaderNodeVectorMath')
            s.operation = 'MULTIPLY'
            s.inputs[1].default_value = (1.0, 2.0, 1.0)
            m.node_tree.links.new(u.outputs[0], s.inputs[0])
            m.node_tree.links.new(s.outputs[0], t.inputs[0])
            m.node_tree.links.new(t.outputs[0], b.inputs['Base Color'])
        out[name] = m
    return out


def export(obs, path):
    pick(obs)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, path), export_format='GLB', use_selection=True, export_materials='EXPORT', export_image_format='NONE',
                              export_vertex_color='NONE', export_attributes=False, export_yup=True, export_apply=True)
    for o in obs:
        print("%-14s %6d tris" % (o.name, len(o.data.polygons)))
    print("total", sum(len(o.data.polygons) for o in obs))


def main():
    reset()
    veneer()
    mats = preview_materials()
    standing = [big_bed(), small_bed(), bedside(), wardrobe(), dressing_table(), radiator(), chest(), cabinet()]
    moving = [wardrobe_door("door_a", (WZ1 - WZ0) / 2 - 0.004, 1), wardrobe_door("door_b", (WZ1 - WZ0) / 2 - 0.004, -1),
              drawer("drawer_night", 0.342, 0.140, 0.30, [0.0]), drawer("drawer_side", 0.268, 0.176, 0.38, [0.0]), drawer("drawer_wide", 0.400, 0.124, 0.38, [-0.11, 0.11]), drawer("drawer_chest", 1.010, 0.180, 0.42, [-0.30, 0.30]), stool()]
    standing = [p.finish(mats, 35) for p in standing]
    moving = [p.finish(mats, 35) for p in moving]
    ground()
    everything = standing + moving
    for o in everything:
        used = {f.material_index for f in o.data.polygons}
        for i in reversed(range(len(o.data.materials))):
            if i not in used:
                o.active_material_index = i
                bpy.context.view_layer.objects.active = o
                bpy.ops.object.material_slot_remove()
        metres(o)
    atlas(everything, {"wardrobe": 0.8, "radiator": 0.7, "drawer_side": 0.8, "drawer_wide": 0.8, "drawer_night": 0.8, "stool": 1.1})
    for o in moving:
        o.location = (0, 0, 40)
    bpy.context.view_layer.update()
    bake_shape([standing] + [[o] for o in moving], "shape.jpg")
    for o in moving:
        o.location = (0, 0, 0)
    # What stands still goes on to bed_still.py, which joins it with the cloth.
    export(standing, os.path.join(WORK, "bed_standing.glb"))
    export(moving, "furniture.glb")
    if A.look:
        L = lambda f: os.path.join(A.look, f)
        for o, at, turn in ((moving[0], (WX, 0.103, WZ0), 1.75), (moving[1], (WX, 0.103, WZ1), -1.35)):
            o.location = V(*at)
            o.rotation_euler = (0, 0, turn)
        look(L("furn_a.jpg"), (12.6, 1.5, 2.6), (15.6, 0.95, 1.6), 24, (900, 640), 24)
        look(L("furn_b.jpg"), (13.1, 1.6, 2.9), (10.6, 0.5, 0.6), 24, (900, 640), 24)
        look(L("furn_c.jpg"), (14.6, 1.35, 3.6), (15.7, 0.8, 3.1), 30, (640, 640), 24)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--look", default="")
    A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    main()
