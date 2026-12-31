"""The exam room's shell: four walls (and once the ceiling: see room_ceilings.py), as a plasterer and fifty wet years left them.

    blender -b --factory-startup -P tools/models/exam_shell.py [-- --only=n,e,s,w,lid,trim]

Grown out of corridor_walls.py, so the two rooms are visibly one building: the same sheets
(paint 2.5 mm, skim coat 4 mm, brown coat 13 mm, brick or concrete behind), the same masks,
the same shader inputs. What differs is the plan (no pillars), the ceiling (the same sheets on
laths, turned to face down) and the story: rain has come in at the north-west corner through a
hole where bricks fell out of the wall, and run down both walls and along the ceiling from there.

Writes assets/models/own/exam/shell.glb (Godot's metres, true position), shell_mask.png
(r edge of a sheet, g moss, b water, a shade in the hollows) and shell_relief.png.
Vertex colours: r = what it is made of (+ 16 if the face runs along z) in eighths of a byte,
g = broken edge, b = chance, a = how far the sheet has lifted (0..2 cm).
"""
import json
import math
import os
import struct
import sys
import time
import zlib

import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "models", "own", "exam")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ONLY = next((a[7:].split(",") for a in ARGS if a.startswith("--only=")), None)

G = 0.003            # metres per cell of the masks
H = 3.0
PPM = 170.0          # pixels per metre in the maps
ATLAS = 2048
PAINT_T, SKIM_T, BROWN_T = 0.0025, 0.004, 0.013

PAINT, SKIM, BROWN, CONCRETE, BRICK, RUST, WOOD, STONE, MOSS, BOARD = range(10)

NORTH, SOUTH, EAST, WEST = -0.8, 4.5, 5.9, 0.1       # the faces of the four walls
DOOR = (3.5, 4.6, 2.1)
CORNER = (WEST, NORTH)           # where the rain comes in
DRIP = (4.9, 3.0)                # and where it drips through the ceiling into the bucket
LATH_D = -SKIM_T - BROWN_T - 0.001      # the laths' faces, seen from the room


def smooth(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# ---------------------------------------------------------------- a wall, unrolled

class Strip:
    """One wall unrolled: s runs along it, round the pillars too, y up, d out into the room."""

    def __init__(self, name, pts, doors, cuts, seed, flat=(), high=H, share=(0.09, 0.25, 0.42)):
        self.name = name
        self.seed, self.high, self.share, self.lid = seed, high, share, name == "lid"
        self.P = np.array(pts, float)
        d = np.diff(self.P, axis=0)
        ln = np.hypot(d[:, 0], d[:, 1])
        self.dir = d / ln[:, None]
        self.nrm = np.stack([-self.dir[:, 1], self.dir[:, 0]], 1)
        self.S = np.concatenate([[0.0], np.cumsum(ln)])
        self.length = self.S[-1]
        self.along_x = abs(self.P[-1, 0] - self.P[0, 0]) > abs(self.P[-1, 1] - self.P[0, 1])
        self.doors = [tuple(sorted((self.at(a), self.at(b)))) + (h,) for a, b, h in doors]
        self.hero = [tuple(sorted((self.at(a), self.at(b)))) for a, b in HERO.get(name, [])]
        self.cuts = sorted([0.0, self.length] + [self.at(c) for c in cuts])
        self.flat = [(self.at(x), y, rs, ry) for x, y, rs, ry in flat]
        # The corners: which way they turn. Convex ones stick out into the room.
        self.corners = []
        for i in range(1, len(self.dir)):
            cross = self.dir[i - 1, 0] * self.dir[i, 1] - self.dir[i - 1, 1] * self.dir[i, 0]
            self.corners.append((i, cross < 0))

    def at(self, c):
        """Distance along the wall of a world coordinate (x, or z for the short walls)."""
        axis = 0 if self.along_x else 1
        for i in range(len(self.dir)):
            a, b = self.P[i, axis], self.P[i + 1, axis]
            if abs(b - a) > 1e-6 and min(a, b) - 1e-6 <= c <= max(a, b) + 1e-6:
                return self.S[i] + abs(c - a)
        raise ValueError(c)

    def place(self, s, d):
        """World x, z and the wall's own direction and normal there."""
        k = np.clip(np.searchsorted(self.S, s, side="right") - 1, 0, len(self.dir) - 1)
        base = self.P[k] + self.dir[k] * (s - self.S[k])[:, None]
        n = self.nrm[k].copy()
        near = []
        for i, convex in self.corners:
            r = 0.011 if convex else 0.007
            m = np.abs(s - self.S[i]) < r
            if m.any():
                u = ((s[m] - self.S[i]) / r + 1.0)[:, None] * 0.5
                a, b, c = self.P[i] - self.dir[i - 1] * r, self.P[i], self.P[i] + self.dir[i] * r
                base[m] = (1 - u) ** 2 * a + 2 * u * (1 - u) * b + u * u * c
                nn = (1 - u) * self.nrm[i - 1] + u * self.nrm[i]
                n[m] = nn / np.linalg.norm(nn, axis=1, keepdims=True)
            if convex:
                near.append(i)
        pos = base + n * d[:, None]
        for i in near:
            m = (np.abs(s - self.S[i]) < 0.14) & (d < -0.002)
            if m.any():
                rel = pos[m] - self.P[i]
                for nn in (self.nrm[i - 1], self.nrm[i]):
                    pos[m] += nn[None, :] * np.minimum(0.0, d[m] - rel @ nn)[:, None]
        t = np.stack([n[:, 1], -n[:, 0]], 1)
        return pos, t, n


# Where the eye goes first: outlines there are cut finer.
HERO = {"n": [(0.1, 3.2)], "w": [(-0.8, 0.9)]}

STRIPS = [
    # flat: behind the cabinet, the height chart, the tiles over the sink, the desk: (x, y, half width, half height)
    Strip("n", [(WEST - 0.03, NORTH), (EAST + 0.03, NORTH)], [], [1.4, 2.75, 4.2], 211, [(4.0, 0.95, 0.62, 0.95), (5.02, 1.3, 0.16, 0.85)], share=(0.2, 0.36, 0.52)),
    Strip("e", [(EAST, NORTH - 0.03), (EAST, SOUTH + 0.03)], [], [0.55, 1.85, 3.1], 283, [(3.45, 1.25, 0.62, 0.62)], share=(0.08, 0.24, 0.42)),
    Strip("s", [(EAST + 0.03, SOUTH), (WEST - 0.03, SOUTH)], [DOOR], [4.05, 2.6, 1.3], 247, share=(0.08, 0.24, 0.42)),
    Strip("w", [(WEST, SOUTH + 0.03), (WEST, NORTH - 0.03)], [], [3.1, 1.75, 0.45], 295, share=(0.17, 0.33, 0.5)),
    # The ceiling, unrolled like a wall: s runs along x, "up" runs along z from the north wall.
    Strip("lid", [(WEST - 0.03, 0.0), (EAST + 0.03, 0.0)], [], [2.05, 4.0], 331, high=SOUTH - NORTH + 0.06, share=(0.13, 0.27, 0.5)),
]


def lid_y(z):
    return z - NORTH + 0.03


# ---------------------------------------------------------------- fields on a grid

class Fields:
    def __init__(self, st, s0, s1):
        self.st = st
        self.i0 = int(math.floor(s0 / G))
        self.ns = int(math.ceil((s1 - s0) / G)) + 2
        self.ny = int(round(st.high / G)) + 1
        self.s = ((self.i0 + np.arange(self.ns)) * G).astype(np.float32)
        self.y = (np.arange(self.ny) * G).astype(np.float32)
        self.k = 0

    # Smooth noise with unit spread, wavelength given in metres. The lattice covers
    # the whole wall, so a piece of it comes out the same as in the full run.
    def noise(self, ls, ly=None, seed=0):
        ly = ly or ls
        rng = np.random.default_rng([self.st.seed, seed])
        ms, my = int(self.st.length / ls) + 9, int(self.st.high / ly) + 9
        r = rng.standard_normal((my, ms)).astype(np.float32)

        def basis(c, lam):
            u = c / lam + 2.0
            i = np.floor(u).astype(np.int64)
            f = (u - i).astype(np.float32)
            return i, [(1 - f) ** 3 / 6, (3 * f ** 3 - 6 * f * f + 4) / 6, (-3 * f ** 3 + 3 * f * f + 3 * f + 1) / 6, f ** 3 / 6]

        iy, wy = basis(self.y, ly)
        rows = sum(wy[k][:, None] * r[np.maximum(iy - 1 + k, 0)] for k in range(4))
        ix, wx = basis(self.s, ls)
        return sum(rows[:, np.maximum(ix - 1 + k, 0)] * wx[k][None, :] for k in range(4)) / 0.479

    def fbm(self, lam, octaves, seed, gain=0.5, stretch=1.0):
        out, amp, tot = 0.0, 1.0, 0.0
        for o in range(octaves):
            out = out + amp * self.noise(lam / 2 ** o, lam * stretch / 2 ** o, seed + 101 * o)
            tot += amp * amp
            amp *= gain
        return out / math.sqrt(tot)

    # Cracked cells: one random number per cell, and the distance to the nearest crack.
    def cells(self, size, ws, wy, seed, stretch=1.0):
        rng = np.random.default_rng([self.st.seed, seed])
        mx, my = int(self.st.length / size) + 9, int(self.st.high / (size * stretch)) + 9
        jx, jy, val = (rng.random(mx * my).astype(np.float32) for _ in range(3))
        x = np.clip((self.s[None, :] + ws) / size, -2.0, mx - 7.0)
        y = np.clip((self.y[:, None] + wy) / (size * stretch), -2.0, my - 7.0)
        ix, iy = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32)
        fx, fy = x - ix, y - iy
        d1 = np.full(x.shape, 9.0, np.float32)
        d2 = d1.copy()
        best = np.zeros(x.shape, np.int32)
        for oy in (-1, 0, 1):
            for ox in (-1, 0, 1):
                at = (iy + oy + 3) * mx + ix + ox + 3
                d = (ox + 0.12 + 0.76 * jx[at] - fx) ** 2 + (oy + 0.12 + 0.76 * jy[at] - fy) ** 2
                lt = d < d1
                d2 = np.where(lt, d1, np.minimum(d2, d))
                best = np.where(lt, at, best)
                d1 = np.where(lt, d, d1)
        return val[best], (np.sqrt(d2) - np.sqrt(d1)) * 0.5 * size

    def sample(self, a, s, y):
        u = np.clip(s / G - self.i0, 0, self.ns - 1.001)
        v = np.clip(y / G, 0, self.ny - 1.001)
        i, j = u.astype(np.int64), v.astype(np.int64)
        f, g = u - i, v - j
        return (a[j, i] * (1 - f) + a[j, i + 1] * f) * (1 - g) + (a[j + 1, i] * (1 - f) + a[j + 1, i + 1] * f) * g


def blur(a, sigma):
    """Gaussian blur, sigma in cells."""
    if sigma < 0.3:
        return a
    if sigma < 3.0:
        r = int(math.ceil(sigma * 3))
        k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2).astype(np.float32)
        k /= k.sum()
        for ax in (0, 1):
            pad = [(r, r) if i == ax else (0, 0) for i in (0, 1)]
            p = np.pad(a, pad, mode="edge")
            n = a.shape[ax]
            a = sum(k[i] * (p[i:i + n] if ax == 0 else p[:, i:i + n]) for i in range(2 * r + 1))
        return a
    r = max(1, int(round(math.sqrt(4.0 * sigma * sigma + 1.0) - 1) // 2))
    for _ in range(3):
        for ax in (0, 1):
            pad = [(r + 1, r) if i == ax else (0, 0) for i in (0, 1)]
            c = np.cumsum(np.pad(a, pad, mode="edge").astype(np.float64), axis=ax)
            n = a.shape[ax]
            a = ((c[2 * r + 1:2 * r + 1 + n] - c[:n]) if ax == 0 else (c[:, 2 * r + 1:2 * r + 1 + n] - c[:, :n]))
            a = (a / (2 * r + 1)).astype(np.float32)
    return a


def distance(mask, reach):
    """Metres to the nearest True cell, no further than `reach`."""
    r = int(math.ceil(reach / G))
    n = mask.shape[1]
    idx = np.arange(n, dtype=np.int32)[None, :]
    far = 10 ** 6
    left = np.maximum.accumulate(np.where(mask, idx, -far), axis=1)
    right = np.minimum.accumulate(np.where(mask, idx, far)[:, ::-1], axis=1)[:, ::-1]
    row = np.minimum(np.minimum(idx - left, right - idx), r + 1).astype(np.float32) ** 2
    out = row.copy()
    for k in range(1, r + 1):
        np.minimum(out[k:], row[:-k] + k * k, out=out[k:])
        np.minimum(out[:-k], row[k:] + k * k, out=out[:-k])
    return np.minimum(np.sqrt(out) * G, reach)


# ---------------------------------------------------------------- what the years did

# Places picked by eye: (wall, x or z, y, half width, half height, paint, skim, brown). Positive tears it off.
ART = [
    # The wet corner: from the hole down, everything has gone to the brick.
    ("n", 0.45, 2.5, 0.55, 0.75, 1.6, 1.8, 2.0), ("n", 0.3, 1.3, 0.25, 0.9, 1.2, 1.2, 1.0), ("w", -0.35, 2.4, 0.5, 0.8, 1.6, 1.8, 2.2), ("w", -0.6, 1.1, 0.2, 0.8, 1.2, 1.2, 1.0),
    # Between couch and cabinet: a tongue of bare brick with paint still standing on both sides of it.
    ("n", 2.55, 1.95, 0.26, 0.55, 1.4, 1.5, 1.6), ("n", 1.85, 1.75, 0.3, 0.45, -1.3, -1.0, -0.6), ("n", 3.15, 2.45, 0.2, 0.35, -1.2, -0.8, -0.4), ("n", 2.95, 1.0, 0.25, 0.4, 0.9, 0.5, 0.1),
    ("n", 1.35, 0.9, 0.35, 0.3, -0.9, -0.6, -0.3), ("n", 5.6, 2.3, 0.3, 0.5, 0.9, 0.7, 0.2),
    ("e", 1.15, 1.6, 0.35, 0.6, 1.4, 1.2, 1.3), ("e", 0.2, 1.7, 0.35, 0.6, -1.0, -0.7, 0.0), ("e", 2.3, 1.7, 0.3, 0.6, 0.8, 0.4, 0.0),
    ("s", 2.7, 1.6, 0.3, 0.6, 1.2, 0.8, 0.6), ("s", 1.2, 1.7, 0.5, 0.6, 0.9, 0.7, 0.5), ("s", 5.2, 1.7, 0.4, 0.5, 0.7, 0.4, 0.0),
    ("w", 1.5, 1.75, 0.3, 0.5, 1.0, 0.8, 0.5), ("w", 0.85, 1.5, 0.25, 0.5, -1.2, -0.9, -0.5), ("w", 3.2, 1.9, 0.6, 0.5, 0.5, 0.3, 0.0),
    # On the ceiling: down to the laths in the corner; round the drip only the paint has gone.
    ("lid", 0.6, lid_y(-0.35), 0.75, 0.6, 1.8, 2.1, 2.6), ("lid", 1.5, lid_y(0.25), 0.45, 0.35, 1.2, 1.3, 1.2), ("lid", 4.9, lid_y(3.0), 0.32, 0.28, 1.5, 1.2, 0.9), ("lid", 3.6, lid_y(0.8), 0.7, 0.5, -0.7, -0.8, -0.8),
    ("lid", 3.0, lid_y(3.2), 0.5, 0.5, -0.4, -0.7, -0.9), ("lid", 5.4, lid_y(0.4), 0.4, 0.6, 0.8, 0.5, 0.1),
]
# Water running down: (wall, x or z, half width, how far down it reaches, strength).
RUNS = [
    ("n", 0.2, 0.2, 0.0, 1.2), ("n", 0.62, 0.12, 0.0, 1.0), ("n", 1.02, 0.08, 0.5, 0.8), ("n", 1.55, 0.06, 1.2, 0.6), ("n", 2.35, 0.08, 0.0, 0.7), ("n", 3.28, 0.06, 0.3, 0.6), ("n", 5.45, 0.09, 0.0, 0.7),
    ("e", -0.35, 0.09, 0.0, 0.7), ("e", 1.35, 0.1, 0.0, 0.8), ("e", 2.55, 0.07, 0.6, 0.6), ("e", 3.45, 0.12, 0.0, 0.55),
    ("s", 0.7, 0.1, 0.0, 0.7), ("s", 2.4, 0.08, 0.0, 0.8), ("s", 5.35, 0.1, 0.0, 0.8),
    ("w", -0.62, 0.2, 0.0, 1.2), ("w", -0.2, 0.12, 0.0, 1.1), ("w", 0.35, 0.08, 0.4, 0.8), ("w", 1.25, 0.07, 0.0, 0.7), ("w", 2.9, 0.09, 0.8, 0.6),
]
# Broken open: (wall, x or z, further along, y, half width, half height, depth).
HOLE = ("w", -0.42, 2.42, 0.2, 0.17)        # bricks gone right through the outer wall: z, y, half width, half height
GOUGES = [("e", 1.15, 0.0, 1.62, 0.12, 0.36, 0.07)]
# Cracks: (wall, x or z, y, heading in degrees, length).
CRACKS = [("s", 3.38, 2.24, 62, 0.8), ("s", 4.72, 2.24, 118, 0.7), ("n", 1.25, 2.95, 285, 1.1), ("n", 3.3, 2.95, 262, 0.8), ("n", 5.4, 0.4, 82, 1.2), ("e", 2.0, 2.95, 275, 1.3), ("e", 4.2, 0.5, 97, 1.2),
          ("w", 2.2, 2.95, 262, 1.2), ("w", 3.7, 0.4, 88, 1.3), ("s", 1.9, 2.95, 275, 1.1),
          ("lid", 1.9, lid_y(0.55), 38, 1.8), ("lid", 4.65, lid_y(2.75), 215, 1.6), ("lid", 5.1, lid_y(3.2), 40, 1.1), ("lid", 3.4, lid_y(1.9), 95, 1.4)]


class Wall:
    """All masks and heights of one strip (or a piece of it)."""

    def __init__(self, st, s0, s1):
        self.st = st
        self.f = f = Fields(st, s0, s1)
        s, y = f.s[None, :], f.y[:, None]
        t0 = time.time()

        # Inside the wall (positive) or in a doorway or past the edge (negative), in metres.
        dom = np.minimum(np.minimum(y - 0.0005, st.high - 0.0005 - y), np.minimum(s - 0.0005, st.length - 0.0005 - s))
        self.door = np.full(dom.shape, 9.0, np.float32)      # distance to the nearest doorway
        for a, b, h in st.doors:
            dx, dy = np.maximum(np.maximum(a - s, s - b), 0), np.maximum(y - h, 0)
            out = np.maximum(np.maximum(a - s, s - b), y - h)
            dom = np.minimum(dom, out)
            self.door = np.minimum(self.door, np.where(out > 0, np.hypot(dx, dy), 0.0))
        self.dom = dom.astype(np.float32)
        cased = 1.0 - smooth(self.door, 0.13, 0.17)       # under the door casings nothing may stick out
        calm = cased.copy()
        for fs, fy, rs, ry in st.flat:
            calm = np.maximum(calm, 1.0 - smooth(np.maximum(np.abs(s - fs) - rs, np.abs(y - fy) - ry), 0.0, 0.05))

        # Where water went.
        runs = np.zeros(dom.shape, np.float32)
        wander = f.noise(0.9, 0.5, 700) * 0.035 + f.noise(0.2, 0.16, 701) * 0.012
        for i, (w, x, half, low, power) in enumerate(RUNS):
            if w == st.name:
                c = np.abs(s + wander - st.at(x)) / (half * (1.0 + 0.35 * (H - y) * 0.5))
                runs = np.maximum(runs, power * np.exp(-c * c) * smooth(y, low - 0.05, low + 0.5))
        fine = f.noise(0.02, 0.35, 702)                  # thin trickles inside the run
        runs = np.clip(runs * (0.8 + 0.25 * fine + 0.2 * f.noise(0.06, 0.6, 703)), 0, 1)
        low = 1.0 - smooth(y + 0.13 * f.noise(0.35, 0.3, 704), 0.05, 0.85)
        high = smooth(y + 0.08 * f.noise(0.4, 0.4, 705), 2.45, 3.0)
        inner = np.zeros(dom.shape, np.float32)
        convex = np.full(dom.shape, 9.0, np.float32)
        for i, out in st.corners:
            d = np.abs(s - st.S[i])
            if out:
                convex = np.minimum(convex, d)
            else:
                inner = np.maximum(inner, np.exp(-(d / 0.09) ** 2) * np.ones_like(dom))
        if st.lid:
            # Water spreads along the laths from the corner, and stands where it drips.
            low = 0.0 * dom + np.exp(-((s - st.at(CORNER[0])) / 1.5) ** 2 - ((y - lid_y(CORNER[1])) / 1.15) ** 2) * (1 + 0.35 * f.noise(0.4, None, 706))
            ring = np.hypot(s - st.at(DRIP[0]), y - lid_y(DRIP[1])) + 0.09 * f.noise(0.3, None, 707) + 0.03 * f.noise(0.1, None, 708)
            runs = np.maximum(np.clip(1.15 - ring / 0.5, 0, 1), 0.9 * np.clip(low * 1.4 - 0.25 + 0.12 * f.noise(0.13, None, 709), 0, 1)).astype(np.float32)
            high = 0.0 * dom
        damp = np.clip(0.6 * low + 0.3 * high + 0.75 * runs + 0.3 * inner, 0, 1.3)

        def art(col):
            out = np.zeros(dom.shape, np.float32)
            for a in ART:
                if a[0] == st.name:
                    c = ((s - st.at(a[1])) / a[3]) ** 2 + ((y - a[2]) / a[4]) ** 2
                    out += a[col] * np.exp(-c * 0.9)
            return out

        def cut(level, share):
            """The threshold that takes `share` of the wall."""
            return float(np.quantile(level[::7, ::7][self.dom[::7, ::7] > 0], 1.0 - share))

        # Warps shared by all sheets, so their tears follow each other.
        wx = 0.075 * f.noise(0.34, None, 1) + 0.026 * f.noise(0.11, None, 2) + 0.008 * f.noise(0.034, None, 3)
        wy = 0.075 * f.noise(0.34, None, 4) + 0.026 * f.noise(0.11, None, 5) + 0.008 * f.noise(0.034, None, 6)
        big = 0.95 * f.noise(0.75, 1.0, 10) + 0.5 * f.noise(0.32, 0.42, 11)
        va, ea = f.cells(0.42, wx, wy, 20, 1.7)          # taller than wide: paint tears downwards
        vb, eb = f.cells(0.15, wx, wy, 21, 1.6)
        vc, ec = f.cells(0.05, wx * 0.7, wy * 0.7, 22, 1.4)
        vd, _ = f.cells(0.019, wx * 0.5, wy * 0.5, 23, 1.3)
        grain = f.noise(0.009, None, 30)
        chip = f.noise(0.024, None, 31)

        def sturdy(m, r):
            """Without the parts too thin to have stayed up."""
            return distance(distance(~m, r + G) >= r, r + G) <= r

        def ragged(m, a1, a2):
            """A clean outline from a mask, then its teeth: a1 metres at 1 cm, a2 at 2.4 cm."""
            return (blur(distance(~m, 0.03) - distance(m, 0.03), 1.0) + a1 * grain + a2 * chip) / G * 0.4

        # Deep holes to the steel.
        self.gouge = np.zeros(dom.shape, np.float32)
        for w, x, on, gy, hw, hh, deep in GOUGES:
            if w == st.name:
                i, c = int((st.at(x) + on - f.s[0]) / G), slice(None)
                i0, i1 = max(i - 170, 0), min(i + 170, f.ns)
                if i1 <= i0:
                    continue
                c = slice(i0, i1)
                ds = np.abs(s[:, c] - st.at(x) - on + 0.022 * f.noise(0.15, None, 40)[:, c]) + 0.012 * f.noise(0.045, None, 41)[:, c]
                dy = y - gy + 0.02 * f.noise(0.13, None, 42)[:, c] + 0.01 * f.noise(0.04, None, 43)[:, c]
                bow = hh * np.sqrt(np.clip(1.15 - (ds / hw) ** 2, 0.0, 1.0))
                inn = np.minimum(np.minimum(smooth(hw - ds, 0, 0.035), smooth(bow - dy, 0, 0.022)), smooth(bow + dy, 0, min(0.1, hh * 0.7)))
                self.gouge[:, c] = np.maximum(self.gouge[:, c], inn * deep)
        self.through = np.full(dom.shape, -1.0, np.float32)
        if st.name == HOLE[0]:
            # Whole bricks went, so its outline runs in steps; the wall is broken back all round it.
            _, _, bu, bv, br = self.brick_at(np.broadcast_to(s, dom.shape), np.broadcast_to(y, dom.shape))
            step_s = np.broadcast_to(s, dom.shape) - bu + 0.12
            step_y = np.broadcast_to(y, dom.shape) - bv + 0.0325
            e = 1.0 - np.hypot((step_s - st.at(HOLE[1])) / (HOLE[3] + 0.05), (step_y - HOLE[2]) / (HOLE[4] + 0.05)) + 0.3 * (br - 0.5)
            soft = np.minimum(HOLE[3] - np.abs(s - st.at(HOLE[1])), HOLE[4] - np.abs(y - HOLE[2])) + 0.02 * f.noise(0.05, None, 46) + 0.008 * f.noise(0.018, None, 47)
            self.through = np.minimum(blur(e.astype(np.float32), 1.2) * 0.12, soft + 0.05).astype(np.float32)
            self.gouge = np.maximum(self.gouge, 0.072 * smooth(self.through, -0.035, 0.004))
        hole = np.maximum(distance(self.gouge > 0.006, 0.12), 0.0)

        # --- brown coat: lost where it was hit, at the pillars' corners, and where it stayed wet
        lb = big * 0.45 + 0.7 * f.noise(0.42, 0.6, 12) + 0.35 * f.noise(0.16, None, 13) + 0.6 * damp + art(7)
        lb += 1.5 * (va - 0.5) * 0.6 + 1.1 * (vb - 0.5) + 0.6 * (vc - 0.5) + 0.35 * (vd - 0.5)
        lb += np.exp(-(convex / 0.05) ** 2) * (0.9 + 1.1 * f.noise(0.3, 0.22, 14))
        lb -= 3.0 * calm
        brown = (lb < cut(lb, st.share[0])) & (hole > 0.022 + 0.02 * np.clip(f.noise(0.09, None, 34), -1, 2))
        brown = sturdy(sturdy(brown, 0.009), 0.009)
        fb = ragged(brown, 0.0018, 0.0022)
        self.B = without_islands(self.close(fb), 6e-3, f.i0)
        self.dB = distance(self.B <= 0, 0.16)            # depth inside the brown coat
        self.oB = distance(self.B > 0, 0.16)             # distance outside it

        # --- skim coat
        lk = big * 0.8 + 0.5 * f.noise(0.3, 0.4, 15) + 0.5 * damp + art(6) + 1.1 * (va - 0.5) + 1.3 * (vb - 0.5) + 0.65 * (vc - 0.5) + 0.4 * (vd - 0.5) + 0.25 * lb - 3.0 * calm
        skim = (lk < cut(lk, st.share[1])) & (self.dB > 0.003 + 0.03 * np.clip(f.noise(0.13, None, 35) - 0.2, 0, 1.2))
        # --- paint
        lp = big * 1.0 + 0.35 * f.noise(0.24, 0.3, 16) + 0.6 * damp + art(5) + 0.9 * (va - 0.5) + 1.1 * (vb - 0.5) + 0.7 * (vc - 0.5) + 0.45 * (vd - 0.5) - 4.0 * calm
        top = cut(lp, st.share[2])
        paint = lp < top
        weak = smooth(lp, top - 1.5, top - 0.1)          # still up, but only just
        keep = distance(paint, 0.05)
        skim |= (keep < 0.0032) & (self.dB > 0.003)
        skim = sturdy(skim, 0.006)
        fk = ragged(skim, 0.0012, 0.0024)
        self.K = np.minimum(self.close(fk), (self.dB - 0.0025) / G * 0.4)
        self.dK = distance(self.K <= 0, 0.12)
        self.oK = distance(self.K > 0, 0.12)
        paint &= self.dK > 0.003
        paint = sturdy(paint, 0.003)
        fp = ragged(paint, 0.0014, 0.0008)
        whole = fp.copy()
        # Cracks through the paint between plates that have not come off yet.
        gap = np.maximum(0.0036 * smooth(weak, 0.2, 1.0) - 0.0008 + 0.0008 * f.noise(0.05, None, 32), -0.001) * (1 - calm)
        hero = np.zeros(f.ns, np.float32)
        for h0, h1 in st.hero:
            hero = np.maximum(hero, smooth(np.minimum(f.s - h0, h1 - f.s), -0.05, 0.05))
        gap2 = -0.001 + hero[None, :] * np.maximum(0.004 * smooth(weak, 0.6, 1.0) - 0.0012 + 0.0008 * f.noise(0.05, None, 33) + 0.001, 0.0) * (1 - calm)
        fp = np.minimum(fp, (ea - gap) / G * 0.4)
        fp = np.minimum(fp, (eb - gap2) / G * 0.4)
        self.crack = np.full(dom.shape, 0.08, np.float32)
        for i, (w, x, cy, head, length) in enumerate(CRACKS):
            if w == st.name:
                self.draw_crack(st.at(x), cy, head, length, i, st)
        fp = np.minimum(fp, (self.crack - 0.0026) / G * 0.4)
        self.P = self.close(fp)
        self.P = np.minimum(self.P, (self.door - 0.135) / G * 0.4)       # bare under the casings
        self.dP = distance(self.P <= 0, 0.12)
        self.oP = distance(self.P > 0, 0.12)

        # --- heights, out from the flat face
        calmer = 1.0 - calm
        self.U = (0.0026 * f.noise(0.8, 0.9, 50) + 0.0016 * f.noise(0.3, None, 51) + 0.0008 * f.noise(0.12, None, 52)) * (0.25 + 0.75 * calmer) - 0.0045 * cased
        # Plaster that has let go of the wall behind it bulges before it falls.
        if st.lid:
            # It hangs: a belly by the corner, a smaller one where the drip has soaked it.
            self.U = self.U + 0.02 * np.exp(-((s - st.at(1.7)) / 0.6) ** 2 - ((y - lid_y(0.5)) / 0.55) ** 2) + 0.016 * np.exp(-((s - st.at(DRIP[0])) ** 2 + (y - lid_y(DRIP[1])) ** 2) / 0.35 ** 2)
        self.U = self.U + 0.009 * np.clip(f.noise(0.45, 0.6, 53) - 0.5, 0, 1.4) * smooth(self.dB, 0.0, 0.1) * calmer
        lift = np.clip(0.5 + 0.8 * f.noise(0.14, None, 54), 0, 2)
        self.lB = 0.0035 * lift * (1 - self.dB / 0.16) ** 2 * calmer
        ck = np.clip(0.4 + 0.8 * f.noise(0.07, None, 55), 0, 2.2)
        self.lK = 0.0016 * ck * np.clip(1 - self.dK / 0.03, 0, 1) ** 2 * calmer
        # Paint curls most along the big tears, a little along the cracks.
        tear = 1.0 - smooth(distance(whole <= 0, 0.06), 0.004, 0.035)
        hangs = smooth(distance(np.roll(whole, 7, axis=0) <= 0, 0.03) * -1, -0.02, -0.002)       # paint with a tear right below it
        self.curl = (0.0006 + 0.0004 * ck + tear * (0.0022 + 0.017 * np.clip(0.6 * f.noise(0.085, None, 56) + 0.5 * f.noise(0.3, None, 57) + 0.1 + 0.55 * hangs, 0, 1.2) ** 1.4)) * calmer
        self.curl = np.minimum(self.curl, 0.021)
        reach = 0.012 + 2.9 * self.curl
        self.lP = self.curl * np.clip(1 - self.dP / reach, 0, 1) ** 2

        self.concrete = np.maximum(1 - smooth(self.door, 0.32, 0.4), (convex < 0.21).astype(np.float32))
        self.concrete = np.maximum(self.concrete, smooth(f.fbm(0.8, 2, 58), 0.25, 0.4))
        # The outer walls are brick to the core; the hole for the bars is in the inner one, by the old doorway.
        self.concrete *= 0.0 if st.name in ("n", "w", "lid") else 1.0
        if st.name not in ("w", "lid"):
            self.concrete = np.maximum(self.concrete, (hole < 0.115).astype(np.float32))      # steel means concrete
        self.rock = 0.55 * f.noise(0.07, None, 60) + 0.45 * f.noise(0.03, None, 61) + 0.25 * f.noise(0.014, None, 62)
        v1, e1 = f.cells(0.06, wx * 0.4, wy * 0.4, 44)
        v2, e2 = f.cells(0.024, wx * 0.3, wy * 0.3, 45)
        self.chunk = (0.02 * (v1 - 0.5) - 0.007 * np.exp(-e1 / 0.004) + 0.009 * (v2 - 0.5) - 0.003 * np.exp(-e2 / 0.002)).astype(np.float32)
        self.calm, self.cased, self.damp, self.runs, self.low, self.inner, self.convex = calm, cased, damp, runs, low, inner, convex
        self.moss_and_maps()
        print("%s fields %.0f s  paint %.0f%% skim %.0f%% brown %.0f%%" % (st.name, time.time() - t0, *[100 * (a[self.dom > 0] > 0).mean() for a in (self.P, self.K, self.B)]), flush=True)

    def close(self, f):
        """Every sheet ends at the edge of the wall and at the doorways."""
        s = self.f.s[None, :]
        rim = np.minimum(s - s[0, 0], s[0, -1] - s) - 0.5 * G
        return np.minimum(f, np.minimum(self.dom, rim) / G * 0.4).astype(np.float32)

    def draw_crack(self, s, y, head, length, i, st):
        f = self.f
        rng = np.random.default_rng([st.seed, 900 + i])
        pts, a = [(s, y)], math.radians(head if st.name != "s" else 180 - head)
        for _ in range(int(length / 0.045)):
            a += rng.normal(0, 0.33) - 0.18 * (a - math.radians(head if st.name != "s" else 180 - head))
            pts.append((pts[-1][0] + 0.045 * math.cos(a), pts[-1][1] + 0.045 * math.sin(a)))
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            i0, i1 = int((min(ax, bx) - 0.08) / G) - f.i0, int((max(ax, bx) + 0.08) / G) - f.i0
            j0, j1 = int((min(ay, by) - 0.08) / G), int((max(ay, by) + 0.08) / G)
            i0, j0 = max(i0, 0), max(j0, 0)
            if i1 <= i0 or j1 <= j0 or i0 >= f.ns or j0 >= f.ny:
                continue
            sx, sy = f.s[None, i0:i1] - ax, f.y[j0:j1, None] - ay
            t = np.clip((sx * (bx - ax) + sy * (by - ay)) / 0.045 ** 2, 0, 1)
            d = np.hypot(sx - t * (bx - ax), sy - t * (by - ay))
            self.crack[j0:j1, i0:i1] = np.minimum(self.crack[j0:j1, i0:i1], d)

    # The concrete and brick at the back, for any set of points.
    def back(self, s, y):
        f = self.f
        rock = f.sample(self.rock, s, y)
        if self.st.lid:                  # over the laths there is only the dark
            return np.full(len(s), LATH_D - 0.055) + 0.004 * rock, np.full(len(s), WOOD), np.zeros(len(s))
        base = f.sample(self.U, s, y) * 0.5 - SKIM_T - BROWN_T
        stone = f.sample(self.concrete, s, y) > 0.5
        row, col, u, v, r = self.brick_at(s, y)
        inset = np.minimum(np.minimum(u, 0.24 - u), np.minimum(v, 0.065 - v))
        brick = -0.002 + 0.005 * (r - 0.6) + 0.0012 * rock - 0.012 * (1 - smooth(inset, -0.001, 0.005))
        h = np.where(stone, 0.0035 * rock - 0.001, brick)
        deep = f.sample(self.gouge, s, y)
        torn = smooth(deep, 0.0, 0.02)
        h = h - deep + torn * 0.004 * np.clip(rock, -1.5, 1.5) + f.sample(self.chunk, s, y) * np.where(stone, 0.35 + 0.75 * torn, torn)
        kind = np.where(stone | (deep > 0.004), CONCRETE, np.where(inset > 0.0015, BRICK, CONCRETE))
        return base + h, kind, r

    def brick_at(self, s, y):
        row = np.floor(y / 0.075).astype(np.int64)
        shifted = s + np.where(row % 2 == 0, 0.0, 0.125) + 0.25
        col = np.floor(shifted / 0.25).astype(np.int64)
        r = np.modf(np.abs(np.sin(row * 12.9898 + col * 78.233) * 43758.5453))[0]
        return row, col, shifted - col * 0.25, y - row * 0.075, r

    def moss_and_maps(self):
        f = self.f
        y = f.y[:, None]
        # Moss: soft cushions where it stays damp and there is something to hold on to.
        rough = smooth(self.oP, 0.0, 0.01)
        soft = 0.5 * f.noise(0.16, None, 80) + 0.4 * f.noise(0.055, None, 81) + 0.3 * f.noise(0.02, None, 82)
        # It loves the sills of the broken places, where rain and dust collect.
        sill = smooth(self.gouge, 0.004, 0.03) * smooth(np.gradient(self.gouge, G, axis=0), 0.25, 0.9)
        level = 1.5 * self.low + 1.25 * self.runs + 0.6 * self.inner + 0.9 * self.inner * self.low + 0.35 * rough + 1.7 * sill + 0.55 * f.noise(0.6, 0.8, 83) + 0.55 * soft - (1.65 if not self.st.lid else 2.6) - 0.35 * smooth(y, 1.0, 2.6)
        self.moss = np.clip(level * 1.1, 0, 1) * (1 - self.cased)
        lumps = np.sqrt(np.clip(self.moss, 0, 1)) * (0.62 + 0.3 * f.noise(0.022, None, 84) + 0.22 * f.noise(0.011, None, 85))
        # What is seen of the wall, all sheets together, for shade in the hollows.
        hb = self.U + self.lB - SKIM_T
        hk = self.U + self.lB + self.lK
        hp = hk + PAINT_T + self.lP
        yy, ss = np.broadcast_arrays(y, f.s[None, :])
        back = np.zeros_like(hb)
        step = 200
        for j in range(0, f.ny, step):
            back[j:j + step] = self.back(ss[j:j + step].ravel(), yy[j:j + step].ravel())[0].reshape(-1, f.ns)
        seen = np.where(self.P > 0, hp, np.where(self.K > 0, hk, np.where(self.B > 0, hb, back))).astype(np.float32)
        self.seen = seen
        shade = 1.0 - 0.62 * np.clip((blur(seen, 3.2) - seen) / 0.007, 0, 1) - 0.38 * np.clip((blur(seen, 11.0) - seen) / 0.02, 0, 1)
        s0, s1 = np.maximum(f.s[None, :] - 0.03, 0.0), np.maximum(self.st.length - 0.03 - f.s[None, :], 0.0)      # the room's corners
        shade *= 1.0 - 0.3 * np.exp(-y / 0.05) - 0.3 * np.exp(-(self.st.high - y) / 0.09) - 0.25 * self.inner - 0.3 * np.exp(-s0 / 0.08) - 0.3 * np.exp(-s1 / 0.08)
        self.shade = np.clip(shade, 0.12, 1.0)
        # Edge of whatever sheet is on top here: 1 at the tear, 0 from 2 cm in.
        d = np.where(self.P > 0, self.dP, np.where(self.K > 0, np.minimum(self.dK, self.oP), np.where(self.B > 0, np.minimum(self.dB, self.oK), self.oB)))
        self.edge = np.clip(1.0 - d / 0.02, 0, 1)
        # Everything finer than the mesh, as heights in metres.
        n2, n3, n4 = f.noise(0.03, None, 90), f.noise(0.015, None, 91), f.noise(0.008, None, 92)
        blist, _ = f.cells(0.035, 0, 0, 93)
        _, bd = f.cells(0.035, 0.004 * n2, 0.004 * n3, 93)
        dome = np.where(blist > 0.86, smooth(bd, 0.0, 0.012), 0.0) * smooth(f.noise(0.35, None, 94), 0.2, 1.0)
        dp = 0.00045 * n2 + 0.00022 * n3 + 0.0014 * dome + 0.0004 * f.noise(0.05, 0.3, 95)
        dk = 0.0006 * n2 + 0.0005 * n3 - 0.0014 * smooth(n3 + 0.5 * n4, 1.3, 2.0)
        db = 0.0011 * n2 + 0.0011 * n3 + 0.0006 * n4
        dc = 0.0015 * n2 + 0.0013 * n3 + 0.0006 * n4
        fine = np.where(self.P > 0, dp, np.where(self.K > 0, dk, np.where(self.B > 0, db, dc)))
        self.fine = (fine * (1 - 0.7 * smooth(self.moss, 0.1, 0.5)) + 0.009 * lumps * smooth(self.moss, 0.02, 0.3)).astype(np.float32)
        self.wet = np.clip(self.runs + 0.75 * self.low * (0.7 + 0.3 * f.noise(0.2, None, 96)) + 0.3 * self.inner, 0, 1)

    # Heights of each sheet at any points.
    def height(self, sheet, s, y):
        f = self.f
        if sheet >= CONCRETE:
            return self.back(s, y)[0]
        u = f.sample(self.U, s, y) + f.sample(self.lB, s, y)
        if sheet == BROWN:
            return u - SKIM_T - 0.004 * smooth(f.sample(self.dK, s, y), 0.012, 0.03)
        u = u + f.sample(self.lK, s, y)
        if sheet == SKIM:
            return u - 0.0035 * smooth(f.sample(self.dP, s, y), 0.012, 0.03)
        return u + PAINT_T + f.sample(self.lP, s, y)

    def normal(self, sheet, s, y, e):
        """Slope of a sheet at points, measured over 2e, kept to its own side of a tear."""
        hs = (self.height(sheet, s + e, y) - self.height(sheet, s - e, y)) / (2 * e)
        hy = (self.height(sheet, s, y + e) - self.height(sheet, s, y - e)) / (2 * e)
        return np.clip(hs, -1.5, 1.5), np.clip(hy, -1.5, 1.5)


# ---------------------------------------------------------------- outlines

def contours(a, i0):
    """Closed outlines of a > 0, positive on the left. Points in metres (s, y)."""
    ny, ns = a.shape
    pos = a > 0
    code = (pos[:-1, :-1] * 1 + pos[:-1, 1:] * 2 + pos[1:, 1:] * 4 + pos[1:, :-1] * 8).astype(np.int8)
    jj, ii = np.nonzero((code > 0) & (code < 15))
    c = code[jj, ii]
    # Edges of a cell: 0 bottom, 1 right, 2 top, 3 left; each has one id in the grid.
    ids = np.stack([jj * ns + ii, ny * ns + jj * ns + ii + 1, (jj + 1) * ns + ii, ny * ns + jj * ns + ii], 1)
    table = {1: [(0, 3)], 2: [(1, 0)], 3: [(1, 3)], 4: [(2, 1)], 5: [(0, 1), (2, 3)], 6: [(2, 0)], 7: [(2, 3)], 8: [(3, 2)], 9: [(0, 2)], 10: [(1, 2), (3, 0)], 11: [(1, 2)], 12: [(3, 1)], 13: [(0, 1)], 14: [(3, 0)]}
    fr, to = [], []
    for k, segs in table.items():
        m = c == k
        for p, q in segs:
            fr.append(ids[m, p])
            to.append(ids[m, q])
    fr, to = np.concatenate(fr), np.concatenate(to)
    nxt = dict(zip(fr.tolist(), to.tolist()))
    loops = []
    while nxt:
        start, cur = nxt.popitem()
        loop = [start]
        while cur != start:
            loop.append(cur)
            cur = nxt.pop(cur, start)
        e = np.array(loop)
        vert = e >= ny * ns
        e = np.where(vert, e - ny * ns, e)
        j, i = e // ns, e % ns
        v0 = a[j, i]
        v1 = np.where(vert, a[np.minimum(j + 1, ny - 1), i], a[j, np.minimum(i + 1, ns - 1)])
        t = v0 / (v0 - v1)
        loops.append(np.stack([(i0 + i + np.where(vert, 0, t)) * G, (j + np.where(vert, t, 0)) * G], 1))
    return loops


def area(p):
    x, y = p[:, 0], p[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def simplify(p, tol):
    """Douglas-Peucker on a closed outline, with a tolerance for every point."""
    n = len(p)
    if n < 8:
        return p
    b = int(np.argmax(np.hypot(*(p - p[0]).T)))
    keep = np.zeros(n + 1, bool)
    keep[[0, b, n]] = True
    q = np.concatenate([p, p[:1]])
    todo = [(0, b), (b, n)]
    while todo:
        i, j = todo.pop()
        if j - i < 2:
            continue
        d = q[j] - q[i]
        ln = math.hypot(*d) or 1e-9
        m = q[i + 1:j] - q[i]
        off = np.abs(m[:, 0] * d[1] - m[:, 1] * d[0]) / ln
        off = off / tol[i + 1:j]
        k = int(np.argmax(off))
        if off[k] > 1.0:
            keep[i + 1 + k] = True
            todo += [(i, i + 1 + k), (i + 1 + k, j)]
    return q[:-1][keep[:-1]]


def without_islands(a, least, i0):
    """Drop scraps too small to have held on, so that every mesh made from the mask agrees."""
    ny, ns = a.shape
    for p in contours(a, i0):
        if 0 < area(p) < least:
            c0, c1 = int(p[:, 0].min() / G) - i0 - 1, int(p[:, 0].max() / G) - i0 + 2
            r0, r1 = int(p[:, 1].min() / G) - 1, int(p[:, 1].max() / G) + 2
            c0, r0, c1, r1 = max(c0, 0), max(r0, 0), min(c1, ns), min(r1, ny)
            x, y = np.meshgrid((np.arange(c0, c1) + i0) * G, np.arange(r0, r1) * G)
            q = np.roll(p, -1, 0)
            inside = np.zeros(x.shape, bool)
            for (ax, ay), (bx, by) in zip(p, q):
                if ay != by:
                    inside ^= ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
            part = a[r0:r1, c0:c1]
            part[inside] = np.minimum(part[inside], -0.2)
    return a


# ---------------------------------------------------------------- meshes

class Mesh:
    def __init__(self):
        self.parts = []       # on the unrolled wall: s, y, d, normal, kind, edge, chance, lift, tris
        self.world = []       # already in the room: s of its anchor, points, normals, u, v, kind, edge, chance, lift, tris
        self.count = 0

    def put(self, s, P, N, uv, kind, edge, chance, lift, tris):
        self.world.append((s, P, N, np.broadcast_to(np.asarray(uv, float), (len(P), 2)), kind, edge, chance, lift, np.asarray(tris, np.int64)))
        self.count += len(tris)

    def add(self, s, y, d, ns, ny, nn, kind, edge, chance, lift, tris):
        """Normal given in the wall's own frame: ns along, ny up, nn out."""
        n = len(s)
        one = np.ones(n)
        self.parts.append([np.asarray(v, float) * one for v in (s, y, d, ns, ny, nn, kind, edge, chance, lift)] + [np.asarray(tris, np.int64)])
        self.count += len(tris)


def triangulate(points, edges):
    v, _e, f, ov, _oe, _of = delaunay_2d_cdt([Vector(p) for p in points.tolist()], edges, [], 0, 1e-6, True)
    return np.array([(p.x, p.y) for p in v]), np.array(f, np.int64).reshape(-1, 3)


def sheet_mesh(w, sheet, mesh, lod, seams):
    """One sheet of a wall: cut out along its outline, dense at the tears, with broken edges."""
    f, st = w.f, w.st
    a = {PAINT: w.P, SKIM: w.K, BROWN: w.B}[sheet]
    inside = {PAINT: w.dP, SKIM: w.dK, BROWN: w.dB}[sheet]
    under = {PAINT: None, SKIM: w.dP, BROWN: w.dK}[sheet]      # how deep it lies under the sheet above
    margin = ({PAINT: 0, SKIM: 0.055, BROWN: 0.035} if lod == 0 else {PAINT: 0, SKIM: 0.08, BROWN: 0.08})[sheet]
    thick = {PAINT: PAINT_T, SKIM: SKIM_T, BROWN: BROWN_T}[sheet]
    tol = ({PAINT: 0.0015, SKIM: 0.0019, BROWN: 0.0023} if lod == 0 else {PAINT: 0.0065, SKIM: 0.011, BROWN: 0.009})[sheet]
    least = {PAINT: 6e-4, SKIM: 9e-4, BROWN: 9e-4}[sheet] if lod == 0 else 5e-3
    if st.lid:                     # nobody's face comes nearer to it than an arm's length
        tol, least = tol * (2.0 if lod == 0 else 2.6), least * (2.0 if lod == 0 else 4.0)
    if lod == 1:
        a = w.close(blur(a, 2.0) + 0.08)        # far off the thin cracks close

    pts, edges, n = [], [], 0
    rings = {PAINT: [(0.009, 3), (0.028, 6)], SKIM: [(0.02, 9)], BROWN: [(0.04, 9)]}[sheet] if lod == 0 else []
    for loop in contours(a, f.i0):
        if abs(area(loop)) < least:
            continue
        fine = np.zeros(len(loop), bool)
        for h0, h1 in st.hero:
            fine |= (loop[:, 0] > h0) & (loop[:, 0] < h1)
        p = simplify(loop, tol * np.where(fine | (lod > 0), 1.0, 2.6 if sheet == PAINT else 1.9))
        if len(p) < 3 or (abs(area(loop)) < 3.5 * least and lod == 0 and not fine.any()):
            continue
        # Stretches that lie buried under the sheet above need no detail.
        m = len(p)
        pts.append(p)
        edges += [(n + i, n + (i + 1) % m) for i in range(m)]
        n += m
        tan = np.roll(p, -1, 0) - np.roll(p, 1, 0)
        inn = np.stack([-tan[:, 1], tan[:, 0]], 1) / np.maximum(np.hypot(*tan.T), 1e-9)[:, None]
        for d, every in rings:
            q = p[::every] + inn[::every] * d
            got = f.sample(inside, q[:, 0], q[:, 1])
            q = q[(got > d * 0.72) & (got < d * 1.4)]
            pts.append(q)
            n += len(q)

    def usable(q, clear):
        ok = f.sample(inside, q[:, 0], q[:, 1]) > clear
        if under is not None:
            ok &= f.sample(under, q[:, 0], q[:, 1]) < margin + 0.02
        return ok

    # Lines every mesh must follow: where pieces join, and round the pillars' corners.
    lines = [(c, 0.06) for c in seams]
    for i, convex in st.corners:
        r = 0.011 if convex else 0.007
        lines += [(st.S[i] + o * r, 0.07 if lod == 0 else 0.3) for o in ((-1, 0, 1) if lod == 0 else (0,))]
    for c, gap in lines:
        if not f.s[0] <= c <= f.s[-1]:
            continue
        yy = np.arange(0.004, st.high, gap)
        q = np.stack([np.full(len(yy), c), yy], 1)
        ok = usable(q, 0.0015)
        at = np.cumsum(ok) - 1 + n
        q = q[ok]
        pts.append(q)
        edges += [(int(at[i]), int(at[i + 1])) for i in range(len(yy) - 1) if ok[i] and ok[i + 1]]
        n += len(q)
    # A loose net over the rest, closer where the sheet can be seen to roll.
    gap = {PAINT: 0.1, SKIM: 0.085, BROWN: 0.06}[sheet] * (1 if lod == 0 else 2.4)
    rng = np.random.default_rng([st.seed, sheet, lod])
    gs, gy = np.meshgrid(np.arange(f.s[0], f.s[-1], gap), np.arange(gap * 0.5, st.high, gap * 0.87))
    gs[1::2] += gap * 0.5
    q = np.stack([gs.ravel(), gy.ravel()], 1) + rng.uniform(-0.22, 0.22, (gs.size, 2)) * gap
    pts.append(q[usable(q, gap * 0.45)])

    v, tri = triangulate(np.concatenate(pts), edges)
    # Keep what lies inside the outline and is not deep under the sheet above.
    c = v[tri]
    vote = 0.0
    for bary in ((1 / 3, 1 / 3, 1 / 3), (0.6, 0.2, 0.2), (0.2, 0.6, 0.2), (0.2, 0.2, 0.6)):
        q = c[:, 0] * bary[0] + c[:, 1] * bary[1] + c[:, 2] * bary[2]
        vote = vote + np.clip(f.sample(a, q[:, 0], q[:, 1]), -0.4, 0.4)
    mid = c.mean(1)
    ok = vote > 0
    e1, e2 = c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]
    size = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0])
    ok &= size > 1e-9
    if under is not None:         # by its shallowest corner, or big triangles would leave gaps
        ok &= np.minimum(f.sample(under, v[:, 0], v[:, 1])[tri].min(1), f.sample(under, mid[:, 0], mid[:, 1])) < margin
    tri = tri[ok]
    used, inv = np.unique(tri, return_inverse=True)
    v, tri = v[used], inv.reshape(-1, 3)

    s, y = v[:, 0], v[:, 1]
    d = w.height(sheet, s, y)
    hs, hy = w.normal(sheet, s, y, 0.004 if lod == 0 else 0.012)
    ln = np.sqrt(1 + hs * hs + hy * hy)
    lift = f.sample(w.lP, s, y) / 0.02 if sheet == PAINT else f.sample(w.lK, s, y) / 0.02
    va = np.modf(np.abs(np.sin(np.floor(s * 2.1) * 12.9 + np.floor(y * 1.7) * 78.2) * 43758.5))[0]
    mesh.add(s, y, d, -hs / ln, -hy / ln, 1 / ln, sheet, 0.0, va, np.clip(lift, 0, 1), tri)

    # The broken edge itself, a steep little wall down to the sheet below.
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    key = np.minimum(e[:, 0], e[:, 1]) * len(v) + np.maximum(e[:, 0], e[:, 1])
    _, first, times = np.unique(key, return_index=True, return_counts=True)
    b = e[first[times == 1]]
    m = v[b].mean(1)
    ok = f.sample(w.dom, m[:, 0], m[:, 1]) > 0.004
    if under is not None:
        ok &= f.sample(under, m[:, 0], m[:, 1]) < margin * 0.55
    b = b[ok]
    run = v[b[:, 1]] - v[b[:, 0]]
    out = np.stack([run[:, 1], -run[:, 0]], 1)
    acc = np.zeros((len(v), 2))
    np.add.at(acc, b[:, 0], out)
    np.add.at(acc, b[:, 1], out)
    ids, at = np.unique(b, return_inverse=True)
    at = at.reshape(-1, 2)
    o = acc[ids] / np.maximum(np.hypot(*acc[ids].T), 1e-9)[:, None]
    q, qd = v[ids], d[ids]
    r1, r2 = rng.random(len(ids)), rng.random(len(ids))
    if sheet == PAINT or lod == 1:
        rows = [(np.zeros(len(ids)), 0.0), (0.0004 + 0.0009 * r1, thick + (0.0 if sheet == PAINT else 0.002))]
    elif sheet == SKIM:
        rows = [(np.zeros(len(ids)), 0.0), (0.0004 + 0.0055 * r2 * r1, thick + 0.002)]
    else:
        rows = [(np.zeros(len(ids)), 0.0), (0.0015 + 0.005 * r1, 0.005 + 0.003 * r2), (0.006 + 0.009 * r1 * r2, thick + 0.004)]
    k = len(ids)
    S, Y, D, NS, NY, NN = [], [], [], [], [], []
    for i, (push, drop) in enumerate(rows):
        j0, j1 = max(i - 1, 0), min(i + 1, len(rows) - 1)
        dx, dz = rows[j1][0] - rows[j0][0], np.asarray(rows[j1][1]) - np.asarray(rows[j0][1])
        l = np.sqrt(dx * dx + dz * dz)
        S.append(q[:, 0] + o[:, 0] * push)
        Y.append(q[:, 1] + o[:, 1] * push)
        D.append(qd - drop)
        NS.append(o[:, 0] * dz / l)
        NY.append(o[:, 1] * dz / l)
        NN.append(dx / l)
    tris = []
    for i in range(len(rows) - 1):
        p0, p1, q0, q1 = at[:, 0] + i * k, at[:, 1] + i * k, at[:, 0] + (i + 1) * k, at[:, 1] + (i + 1) * k
        tris += [np.stack([p0, q0, q1], 1), np.stack([p0, q1, p1], 1)]
    if k:
        mesh.add(np.concatenate(S), np.concatenate(Y), np.concatenate(D), np.concatenate(NS), np.concatenate(NY), np.concatenate(NN),
                 sheet, 1.0, np.tile(va[ids], len(rows)), np.tile(np.clip(lift[ids], 0, 1), len(rows)), np.concatenate(tris))
    return v, d, b, o, ids


def back_mesh(w, mesh, lod, seams):
    """Concrete and brick, only where the plaster is off (and a little way under its edge)."""
    f, st = w.f, w.st
    margin = 0.02 if lod == 0 else 0.07
    rng = np.random.default_rng([st.seed, 77, lod])

    def near(q, m=margin):
        return (f.sample(w.dB, q[:, 0], q[:, 1]) < m) & (f.sample(w.dom, q[:, 0], q[:, 1]) > -0.004)

    pts, edges, n = [], [], 0
    for gap, deep in (((0.2, False),) if st.lid else ((0.03, False), (0.0115, True)) if lod == 0 else ((0.09, False), (0.05, True))):
        gs, gy = np.meshgrid(np.arange(f.s[0], f.s[-1], gap), np.arange(0.004, st.high, gap * 0.87))
        gs[1::2] += gap * 0.5
        q = np.stack([gs.ravel(), gy.ravel()], 1) + rng.uniform(-0.25, 0.25, (gs.size, 2)) * gap
        q[:, 1] = np.clip(q[:, 1], 0.002, st.high - 0.002)
        q = q[near(q)]
        hole = f.sample(w.gouge, q[:, 0], q[:, 1]) > 0.002
        stone = f.sample(w.concrete, q[:, 0], q[:, 1]) > 0.5
        q = q if st.lid else q[hole] if deep else q[(stone | (lod == 1)) & ~hole]
        pts.append(q)
        n += len(q)
    # Out to the very edge of the wall.
    e, step = 0.0012, 0.045 if lod == 0 else 0.1
    rim = [(x, y) for x in np.arange(max(f.s[0], e), f.s[-1], step) for y in (e, st.high - e)]
    rim += [(x, y) for y in np.arange(e, st.high, step) for x in (e, st.length - e)]
    for a, b, h in st.doors:
        rim += [(x, y) for y in np.arange(e, h, step) for x in (a - e, b + e)] + [(x, h + e) for x in np.arange(a - e, b + e, step)]
    rim = np.array([q for q in rim if f.s[0] <= q[0] <= f.s[-1]])
    rim = rim[near(rim, margin + 0.02)]
    pts.append(rim)
    n += len(rim)
    # Bricks: a worn face and the joint round it.
    if lod == 0 and not st.lid:
        rows = np.arange(int(st.high / 0.075))
        cols = np.arange(int(f.s[0] / 0.25) - 1, int(f.s[-1] / 0.25) + 2)
        cc, rr = np.meshgrid(cols, rows)
        x0 = (cc * 0.25 - 0.25 - np.where(rr % 2 == 0, 0.0, 0.125)).ravel()
        y0 = (rr * 0.075).ravel()
        c = np.stack([x0 + 0.12, y0 + 0.0325], 1)
        ok = (f.sample(w.dB, c[:, 0], c[:, 1]) < 0.05) & (f.sample(w.concrete, c[:, 0], c[:, 1]) < 0.5) & (f.sample(w.gouge, c[:, 0], c[:, 1]) < 0.002)
        for bx, by in np.stack([x0, y0], 1)[ok]:
            for inset, div in ((0.0055, 4), (-0.0005, 3)):
                a0, a1, b0, b1 = bx + inset, bx + 0.24 - inset, by + inset, by + 0.065 - inset
                xs = np.linspace(a0, a1, div + 1)
                ring = [(x, b0) for x in xs[:-1]] + [(a1, b0), (a1, b1)][:1] + [(x, b1) for x in xs[::-1]][:-1] + [(a0, b1)]
                q = np.array(ring)
                if inset > 0:
                    q += rng.uniform(-0.0012, 0.0012, q.shape)
                    q = np.concatenate([q, np.stack([np.linspace(a0, a1, 5)[1:-1], np.full(3, by + 0.0325)], 1)])
                ok2 = near(q, 0.05)
                if ok2.all() and inset > 0:
                    m = len(ring)
                    edges += [(n + i, n + (i + 1) % m) for i in range(m)]
                q = q[ok2]
                pts.append(q)
                n += len(q)
    for c in seams:
        if f.s[0] <= c <= f.s[-1]:
            yy = np.arange(0.004, st.high, 0.03)
            q = np.stack([np.full(len(yy), c), yy], 1)
            ok = near(q, margin + 0.02)
            at = np.cumsum(ok) - 1 + n
            pts.append(q[ok])
            edges += [(int(at[i]), int(at[i + 1])) for i in range(len(yy) - 1) if ok[i] and ok[i + 1]]
            n += int(ok.sum())
    if st.lid:                     # the dark above the laths, whole
        gs, gy = np.meshgrid(np.linspace(0.001, st.length - 0.001, 9), np.linspace(0.001, st.high - 0.001, 8))
        pts, edges = [np.stack([gs.ravel(), gy.ravel()], 1)] + [np.stack([np.full(30, c), np.linspace(0.001, st.high - 0.001, 30)], 1) for c in seams], []
    v, tri = triangulate(np.concatenate(pts), edges)
    c = v[tri]
    mid = c.mean(1)
    longest = np.max([np.hypot(*(c[:, i] - c[:, (i + 1) % 3]).T) for i in range(3)], 0)
    ok = (np.minimum(f.sample(w.dB, v[:, 0], v[:, 1])[tri].min(1), f.sample(w.dB, mid[:, 0], mid[:, 1])) < margin) & (f.sample(w.dom, mid[:, 0], mid[:, 1]) > 0) & (longest < (0.7 if st.lid else 0.16 if lod == 0 else 0.4))
    if st.lid:
        ok = np.ones(len(tri), bool)
    tri = tri[ok]
    used, inv = np.unique(tri, return_inverse=True)
    v, tri = v[used], inv.reshape(-1, 3)
    s, y = v[:, 0], v[:, 1]
    d, kind, r = w.back(s, y)
    if st.name == HOLE[0]:               # and nothing at all where you see out
        gone = f.sample(w.through, v[:, 0], v[:, 1])[tri].min(1) > 0.0
        used, inv = np.unique(tri[~gone], return_inverse=True)
        v, tri, s, y, d, kind, r = v[used], inv.reshape(-1, 3), s[used], y[used], d[used], kind[used], r[used]
    e = 0.006
    hs = np.clip((w.back(s + e, y)[0] - w.back(s - e, y)[0]) / (2 * e), -1.8, 1.8)
    hy = np.clip((w.back(s, y + e)[0] - w.back(s, y - e)[0]) / (2 * e), -1.8, 1.8)
    ln = np.sqrt(1 + hs * hs + hy * hy)
    # One material per triangle, or brick would bleed into the joints.
    vote = np.sort(kind[tri], axis=1)[:, 1]
    for k in (CONCRETE, BRICK, WOOD):
        t = tri[vote == k]
        if len(t):
            u, i = np.unique(t, return_inverse=True)
            mesh.add(s[u], y[u], d[u], -hs[u] / ln[u], -hy[u] / ln[u], 1 / ln[u], k, 0.0, r[u], 0.0, i.reshape(-1, 3))


def holes(w, mesh):
    """Square centimetres of wall that no sheet covers. Should be none."""
    f = w.f
    grid = np.zeros((int(w.st.high / 0.01), int((f.s[-1] - f.s[0]) / 0.01) + 1), bool)
    rng = np.random.default_rng(1)
    for s, y, _d, _a, _b, nn, _k, _e, _c, _l, tri in mesh.parts:
        t = tri[nn[tri].max(1) > 0.05]
        p = np.stack([s, y], 1)[t]
        e1, e2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]
        n = np.ceil(np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) * 0.5 / 1.2e-5).astype(int) + 1
        i = np.repeat(np.arange(len(t)), n)
        u, v = rng.random(len(i)), rng.random(len(i))
        flip = u + v > 1
        u, v = np.where(flip, 1 - u, u), np.where(flip, 1 - v, v)
        q = p[i, 0] + u[:, None] * e1[i] + v[:, None] * e2[i]
        grid[np.clip((q[:, 1] / 0.01).astype(int), 0, grid.shape[0] - 1), np.clip(((q[:, 0] - f.s[0]) / 0.01).astype(int), 0, grid.shape[1] - 1)] = True
    yy, ss = np.nonzero(~grid)
    sm, ym = f.s[0] + (ss + 0.5) * 0.01, (yy + 0.5) * 0.01
    open_ = f.sample(w.dom, sm, ym) > 0.012
    return int(open_.sum()), ["%.2f %.2f" % (sm[i], ym[i]) for i in np.nonzero(open_)[0][::max(1, int(open_.sum()) // 5)][:5]]


def tongues(w, mesh, v, d, b, count, big):
    """Paint that hangs by one edge and has rolled away from the wall: long tongues, and small flakes."""
    f, st = w.f, w.st
    rng = np.random.default_rng([st.seed, 555 + big])
    m = v[b].mean(1)
    run = v[b[:, 1]] - v[b[:, 0]]
    ln = np.hypot(*run.T)
    out = np.stack([run[:, 1], -run[:, 0]], 1) / ln[:, None]
    ahead = 0.05 if big else 0.025
    room = f.sample(w.oP, m[:, 0] + out[:, 0] * ahead, m[:, 1] + out[:, 1] * ahead - 0.3 * ahead)
    good = (room > ahead * 0.55) & (f.sample(w.calm, m[:, 0], m[:, 1]) < 0.05) & (m[:, 1] < st.high - 0.08) & (m[:, 1] > ((0.3 if big else 0.16) if not st.lid else 0.05))
    good &= np.min([np.abs(m[:, 0] - st.S[i]) for i, _c in st.corners] + [np.full(len(m), 9.0)], axis=0) > (0.05 if big else 0.02)
    hero = np.zeros(len(m))
    for a, c in st.hero:
        hero = np.maximum(hero, (m[:, 0] > a) & (m[:, 0] < c))
    # They hang on where the edge has already lifted, mostly by their upper side.
    odds = good * ln * (0.3 + 40 * f.sample(w.curl, m[:, 0], m[:, 1])) * np.clip(0.35 - out[:, 1], 0.05, 1.3) * (1 + 1.5 * hero)
    count = min(count, int((odds > 0).sum()))
    if count == 0:
        return
    taken = []
    for i in rng.choice(len(b), min(count * 3, int((odds > 0).sum())), replace=False, p=odds / odds.sum()):
        if len(taken) >= count:
            break
        if any(np.hypot(*(m[i] - q)) < (0.09 if big else 0.03) for q in taken):
            continue
        taken.append(m[i])
        o = out[i] + np.array([0.0, 0.0 if st.lid else -0.7 if big else -0.35])       # it hangs more down than sideways
        o /= np.hypot(*o)
        t = np.array([-o[1], o[0]])
        if big:
            wide, long_, nu, nv = rng.uniform(0.03, 0.085), rng.uniform(0.07, 0.2), 4, 9
        else:
            size = 0.016 * math.exp(rng.normal(0.3, 0.4))
            wide, long_, nu, nv = size * rng.uniform(0.7, 1.6), min(size * rng.uniform(0.9, 2.2), 0.07), 3, 4
        vv = np.linspace(0, 1, nv + 1)
        # A torn outline: both sides wander, the tip runs to a slanted, ragged point.
        tip = rng.uniform(0.12, 0.6)
        waist = np.interp(vv, [0, rng.uniform(0.3, 0.6), 1], [0.5, 0.5 * rng.uniform(0.85, 1.2), 0.5 * tip])
        lft, rgt = waist * rng.uniform(0.66, 1.2, nv + 1), waist * rng.uniform(0.66, 1.2, nv + 1)
        lean = np.cumsum(rng.normal(0, 0.05, nv + 1)) + rng.uniform(-0.25, 0.25) * vv
        uu = np.linspace(0, 1, nu + 1)
        U = -lft[:, None] * (1 - uu) + rgt[:, None] * uu + lean[:, None]
        V = np.repeat(vv[:, None], nu + 1, 1)
        V[-1] -= 0.2 * rng.random(nu + 1)
        V[1:-1] += rng.uniform(-0.25, 0.25, (nv - 1, nu + 1)) / nv
        # It leaves the wall gently and rolls up more and more towards the tip.
        bend = (rng.uniform(0.7, 2.2) if big else rng.uniform(0.5, 2.0)) * (1.0 if not st.lid else 0.8)
        L = long_ + 0.012
        ang = 0.12 + bend * V ** 1.7
        dv = np.diff(V, axis=0, prepend=0)
        fwd = np.cumsum(np.cos(ang) * dv, 0) * L
        rise = np.cumsum(np.sin(ang) * dv, 0) * L
        across = U * wide
        cup = rng.uniform(-0.35, 0.9)
        rise = rise + cup * across ** 2 / wide * np.minimum(V * 2, 1)
        root = m[i] - o * 0.01
        ps = root[0] + t[0] * across + o[0] * fwd
        py = root[1] + t[1] * across + o[1] * fwd
        base = f.sample(d_field(w), ps.ravel(), py.ravel()).reshape(ps.shape)
        edge0 = d[b[i]].mean()
        # Never through what lies behind it, never more than 3 cm into the room.
        level = edge0 + 0.0008 + rise
        level = np.maximum(level, base + 0.0015 * np.minimum(V * 6, 1))
        most = 0.055 if st.lid else 0.03
        pd = most - 0.004 * np.log1p(np.exp((most - level) / 0.004)) if big else np.minimum(level, most - 0.001)
        nr, nc = pd.shape
        idx = np.arange(nr * nc).reshape(nr, nc)
        tri = np.concatenate([np.stack([idx[:-1, :-1], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 3), np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:]], -1).reshape(-1, 3)])
        P = np.stack([ps.ravel(), py.ravel(), pd.ravel()], 1)
        fn = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]])
        if fn[:, 2].sum() < 0:
            tri = tri[:, ::-1]
            fn = -fn
        vn = np.zeros_like(P)
        for c in range(3):
            np.add.at(vn, tri[:, c], fn)
        vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]
        rim = np.zeros((nr, nc))
        rim[-1] = rim[1:, 0] = rim[1:, -1] = 0.7
        mesh.add(P[:, 0], P[:, 1], P[:, 2], vn[:, 0], vn[:, 1], vn[:, 2], PAINT, rim.ravel(), rng.random(), np.minimum(V * 3, 1).ravel(), tri)


def d_field(w):
    return w.seen


# ---------------------------------------------------------------- things set into the wall, in the room's own space

def anchor(w, s, y, d):
    """World points for places on the wall, with the wall's direction and normal there."""
    s, y, d = (np.atleast_1d(np.asarray(v, float)) for v in (s, y, d))
    xz, t, n = w.st.place(s, d)
    return np.stack([xz[:, 0], y, xz[:, 1]], 1), np.stack([t[:, 0], 0 * y, t[:, 1]], 1), np.stack([n[:, 0], 0 * y, n[:, 1]], 1)


def uv_of(w, s, y):
    for a, b, px, py in w.places:
        if a <= s <= b:
            return ((s - a + 0.04) * PPM + px) / ATLAS, ((w.st.high - y) * PPM + py) / ATLAS
    return 0.0, 0.0


def bar(w, mesh, points, radius, sides, kind=RUST, step=0.03, seed=0):
    """A round bar through places (s, y, d). Its texture runs along it: u in metres, v round it."""
    c0 = np.array(points, float)
    P0, _, _ = anchor(w, c0[:, 0], c0[:, 1], c0[:, 2])
    seg = np.linalg.norm(np.diff(P0, axis=0), axis=1)
    c = np.concatenate([[0], np.cumsum(seg)])
    u = np.linspace(0, c[-1], max(3, int(c[-1] / step) + 1))
    q = np.stack([np.interp(u, c, P0[:, i]) for i in range(3)], 1)
    for _ in range(2):
        q[1:-1] = 0.25 * q[:-2] + 0.5 * q[1:-1] + 0.25 * q[2:]
    t = np.gradient(q, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    side = np.cross(t, [0.31, 0.21, 0.92])
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    up = np.cross(t, side)
    rng = np.random.default_rng(seed)
    r = radius * (1 + 0.09 * np.interp(u, np.linspace(0, c[-1], 12), rng.standard_normal(12)))      # scale has swollen it
    ang = np.arange(sides + 1) / sides * 2 * math.pi
    nrm = side[:, None] * np.cos(ang)[None, :, None] + up[:, None] * np.sin(ang)[None, :, None]
    pos = q[:, None] + nrm * r[:, None, None]
    uv = np.stack(np.broadcast_arrays(u[:, None], ang[None, :] / (2 * math.pi)), -1)
    idx = np.arange(len(u) * (sides + 1)).reshape(len(u), sides + 1)
    tri = np.concatenate([np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:]], -1).reshape(-1, 3), np.stack([idx[:-1, :-1], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 3)])
    P, N, UV = pos.reshape(-1, 3), nrm.reshape(-1, 3), uv.reshape(-1, 2)
    # Close the ends.
    n = len(P)
    P = np.concatenate([P, q[[0, -1]]])
    N = np.concatenate([N, [-t[0], t[-1]]])
    UV = np.concatenate([UV, [[u[0], 0], [u[-1], 0]]])
    caps = [(n, idx[0, j + 1], idx[0, j]) for j in range(sides)] + [(n + 1, idx[-1, j], idx[-1, j + 1]) for j in range(sides)]
    tri = np.concatenate([tri, np.array(caps)])
    fn = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]])
    bad = (fn * N[tri].sum(1)).sum(1) < 0
    tri[bad] = tri[bad][:, ::-1]
    mesh.put(float(np.median(c0[:, 0])), P, N, UV, kind, 0.0, rng.random(), 0.0, tri)


def ball(sub):
    g = (1 + 5 ** 0.5) / 2
    v = [(-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1)]
    t = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    v = [np.array(p) / math.hypot(*p) for p in v]
    for _ in range(sub):
        mids, nt = {}, []
        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in mids:
                p = v[a] + v[b]
                v.append(p / np.linalg.norm(p))
                mids[k] = len(v) - 1
            return mids[k]
        for a, b, c in t:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            nt += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        t = nt
    return np.array(v), np.array(t)


BALLS = [ball(0), ball(1)]


def stone(w, mesh, s, y, d, size, rng, kind=STONE):
    """A crushed stone: a ball with flats broken off it."""
    v, t = BALLS[1 if size > 0.016 else 0]
    p = v * (1 + 0.1 * rng.standard_normal((len(v), 1)))
    for _ in range(7 if size > 0.013 else 4):
        n = rng.standard_normal(3)
        n /= np.linalg.norm(n)
        p = p - n * np.maximum(0, p @ n - rng.uniform(0.5, 0.8))[:, None]
    q, _ = np.linalg.qr(rng.standard_normal((3, 3)))
    if np.linalg.det(q) < 0:
        q[:, 0] = -q[:, 0]
    p = (p * np.array([1.0, rng.uniform(0.65, 1), rng.uniform(0.5, 0.9)])) @ q * size
    P0, _, _ = anchor(w, s, y, d)
    P = (P0 + p)[t].reshape(-1, 3)
    fn = np.cross(P[1::3] - P[0::3], P[2::3] - P[0::3])
    fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]
    N = 0.75 * np.repeat(fn, 3, 0) + 0.25 * (P - P0) / size
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    mesh.put(float(s), P, N, uv_of(w, s, y), kind, 0.0, rng.random(), 0.0, np.arange(len(P)).reshape(-1, 3))


def rubble(w, mesh, lod):
    """Stones in the broken concrete, the biggest ones and the loose ones on the sill."""
    f, st = w.f, w.st
    for k, (name, x, on, gy, hw, hh, deep) in enumerate(GOUGES):
        if name != st.name or not f.s[0] < st.at(x) + on < f.s[-1]:
            continue
        rng = np.random.default_rng([st.seed, 300 + k])
        c = st.at(x) + on
        fine = any(a < c < b for a, b in st.hero)
        k2, tries = 0, 0
        while lod == 0 and k2 < (46 if fine else 22) and tries < 2500:      # the steep sides are broken too
            tries += 1
            s, y = c + rng.uniform(-1.1, 1.1) * hw, gy + rng.uniform(-1.1, 1.1) * hh
            g = f.sample(w.gouge, np.array([s]), np.array([y]))[0]
            if 0.12 * deep < g < 0.88 * deep and f.sample(w.dom, np.array([s]), np.array([y]))[0] > 0.02:
                size = rng.uniform(0.009, 0.024)
                stone(w, mesh, s, y, w.back(np.array([s]), np.array([y]))[0][0] + size * rng.uniform(-0.25, 0.3), size, rng, CONCRETE)
                k2 += 1
        for i in range(int(4 * hw * hh / 0.0042) if lod == 0 else 5):      # lumps that broke with their own faces
            s, y = c + rng.uniform(-1, 1) * hw, gy + rng.uniform(-1, 1) * hh
            g = f.sample(w.gouge, np.array([s]), np.array([y]))[0]
            if g < 0.02:
                continue
            size = rng.uniform(0.016, 0.036)
            stone(w, mesh, s, y, w.back(np.array([s]), np.array([y]))[0][0] + size * rng.uniform(-0.45, 0.1), size, rng, CONCRETE)
        n = min(int(4 * hw * hh / 0.0008), 190 if fine else 60) if lod == 0 else 25
        for i in range(n):
            s, y = c + rng.uniform(-1, 1) * hw, gy + rng.uniform(-1, 1) * hh
            loose = i % 5 == 0
            if loose:
                y = gy - hh + rng.uniform(0.0, 0.55) * min(0.13, hh)
            g = f.sample(w.gouge, np.array([s]), np.array([y]))[0]
            if g < 0.012 or f.sample(w.dom, np.array([s]), np.array([y]))[0] < 0.01:
                continue
            size = float(np.clip(0.0105 * math.exp(rng.normal(0, 0.55)), 0.005, 0.034)) * (1.0 if lod == 0 else 1.8)
            d = w.back(np.array([s]), np.array([y]))[0][0] + size * (0.55 if loose else rng.uniform(-0.15, 0.45))
            stone(w, mesh, s, y, d, size, rng)


def cushions(w, mesh):
    """Moss that has grown into cushions: little domes that lean on each other."""
    f, st = w.f, w.st
    near = np.zeros(f.ns, np.float32)
    for a, b in st.hero:
        near = np.maximum(near, (f.s > a) & (f.s < b))
    spots = np.zeros(w.moss.shape, np.float32) + near[None, :] * smooth(0.8 - f.y[:, None], 0.0, 0.2)
    for name, x, on, gy, hw, hh, _d in GOUGES:
        if name == st.name:
            spots = np.maximum(spots, smooth(hw + 0.12 - np.abs(f.s - st.at(x) - on), 0, 0.05)[None, :] * smooth(0.12 - np.abs(f.y - gy + hh - 0.02), 0, 0.05)[:, None])
    thick = w.moss * 1.25 + 0.2 * f.noise(0.11, None, 86) + 0.04 * f.noise(0.03, None, 87) - 0.76 + 0.35 * smooth(w.gouge, 0.0, 0.02)
    m = np.minimum(thick * 0.8, spots - 0.4)
    m = np.minimum(m, w.dom / 0.02)
    m = np.minimum(m, np.maximum((w.convex - 0.13) * 8.0, (0.012 - w.gouge) * 8.0) + 0.02 * (w.gouge < 0.03))
    grown = distance(m <= 0, 0.03)
    warp = 0.004 * f.noise(0.03, None, 88)
    v1, e1 = f.cells(0.038, warp, -warp, 89)
    v2, e2 = f.cells(0.014, warp, warp, 90)
    dome = (0.55 + 0.45 * v1) * np.sqrt(np.clip(e1 / 0.012, 0, 1)) * 0.013 + 0.002 * (v2 - 0.3) * np.sqrt(np.clip(e2 / 0.006, 0, 1))
    top = np.minimum(w.seen + dome * smooth(grown, 0.0, 0.012) - 0.002, 0.027).astype(np.float32)
    lit = np.clip(0.1 + 0.75 * dome / 0.013 + 0.12 * f.noise(0.008, None, 91), 0, 1).astype(np.float32)
    rng = np.random.default_rng([st.seed, 641])
    pts, edges, n = [], [], 0
    for loop in contours(blur(m.astype(np.float32), 1.0), f.i0):
        if area(loop) < 4e-4 and area(loop) > -4e-4:
            continue
        p = simplify(loop, np.full(len(loop), 0.002))
        k = len(p)
        if k > 2:
            pts.append(p)
            edges += [(n + i, n + (i + 1) % k) for i in range(k)]
            n += k
    if not pts:
        return
    gs, gy = np.meshgrid(np.arange(f.s[0], f.s[-1], 0.0078), np.arange(0.004, 2.95, 0.0068))
    gs[1::2] += 0.004
    q = np.stack([gs.ravel(), gy.ravel()], 1) + rng.uniform(-0.0018, 0.0018, (gs.size, 2))
    pts.append(q[f.sample(grown, q[:, 0], q[:, 1]) > 0.005])
    v, tri = triangulate(np.concatenate(pts), edges)
    c = v[tri].mean(1)
    tri = tri[f.sample(m, c[:, 0], c[:, 1]) > 0]
    used, inv = np.unique(tri, return_inverse=True)
    v, tri = v[used], inv.reshape(-1, 3)
    P0 = st.place(v[:, 0], 0 * v[:, 0])[0]
    print("  moss %d triangles; most at %s" % (len(tri), ["%.2f %.2f %.2f" % (P0[i, 0], v[i, 1], P0[i, 1]) for i in rng.integers(0, len(v), 5)]))
    s, y, e = v[:, 0], v[:, 1], 0.003
    hs = np.clip((f.sample(top, s + e, y) - f.sample(top, s - e, y)) / (2 * e), -2, 2)
    hy = np.clip((f.sample(top, s, y + e) - f.sample(top, s, y - e)) / (2 * e), -2, 2)
    ln = np.sqrt(1 + hs * hs + hy * hy)
    mesh.add(s, y, f.sample(top, s, y), -hs / ln, -hy / ln, 1 / ln, MOSS, f.sample(lit, s, y), 0.5, 0.0, tri)
    w.cushion, w.cushion_top = m, top


def moss_tufts(w, mesh, count):
    """Little shoots where the moss is thickest, so its outline is soft and not a painted stain."""
    f, st = w.f, w.st
    rng = np.random.default_rng([st.seed, 640])
    hero = np.zeros(f.ns, bool)
    for a, b in st.hero:
        hero |= (f.s > a) & (f.s < b)
    for name, x, on, _y, hw, _h, _d in GOUGES:
        if name == st.name:
            hero |= np.abs(f.s - st.at(x) - on) < hw + 0.1
    if hasattr(w, "cushion"):
        hero |= True
    grown = smooth(w.cushion, 0.0, 0.05) if hasattr(w, "cushion") else smooth(w.moss, 0.6, 0.95)
    odds = grown * hero[None, :] * (w.dom > 0.01) * (0.05 + smooth(w.gouge, 0.0, 0.01) + smooth(0.4 - f.y[:, None], 0, 0.3))
    flat = np.cumsum(odds.ravel())
    if flat[-1] <= 0:
        return
    at = np.searchsorted(flat, rng.random(count) * flat[-1])
    y, s = f.y[at // f.ns] + rng.uniform(-0.5, 0.5, count) * G, f.s[at % f.ns] + rng.uniform(-0.5, 0.5, count) * G
    base = f.sample(w.cushion_top if hasattr(w, "cushion") else w.seen, s, y)
    P0, T, N = anchor(w, s, y, base)
    P, NN, UV, tri = [], [], [], []
    for i in range(count):
        size = rng.uniform(0.005, 0.0105)
        uv = uv_of(w, s[i], y[i])
        for _ in range(9):
            a, tilt = rng.uniform(0, 2 * math.pi), rng.uniform(0.1, 1.1)
            axis = N[i] * math.cos(tilt) + math.sin(tilt) * (T[i] * math.cos(a) + np.array([0, 1, 0]) * math.sin(a)) + np.array([0, 0.35, 0])
            axis /= np.linalg.norm(axis)
            side = np.cross(axis, rng.standard_normal(3))
            side /= np.linalg.norm(side)
            root = P0[i] + (T[i] * math.cos(a) + np.array([0, 1, 0]) * math.sin(a)) * size * 0.35 - N[i] * 0.001
            n = len(P)
            P += [root - side * 0.0016, root + side * 0.0016, root + axis * size]
            nn = 0.6 * axis + 0.4 * N[i]
            NN += [nn / np.linalg.norm(nn)] * 3
            UV += [uv] * 3
            tri.append((n, n + 1, n + 2))
    P, NN, UV, tri = np.array(P), np.array(NN), np.array(UV), np.array(tri)
    root = np.repeat(s, 27)
    for a, b, _x, _y in w.places:
        m = (root >= a) & (root < b)
        if m.any():
            k = int(m.sum())
            edge = np.tile([0.25, 0.25, 1.0], k // 3)       # the tips catch the light
            mesh.put(0.5 * (a + b), P[m], NN[m], UV[m], MOSS, edge, 0.5, 0.0, np.arange(k).reshape(-1, 3))


def steel(w, mesh, lod):
    """Bars in the one broken pier, and the laths over the room."""
    st, sides = w.st, 9 if lod == 0 else 5
    step = 0.03 if lod == 0 else 0.12
    if st.name == "e":
        c = st.at(GOUGES[0][1])
        for pts, r, seed in (([(0.01, 1.2, -0.075), (0, 1.35, -0.045), (-0.006, 1.62, -0.03), (0.004, 1.9, -0.045), (0.0, 2.03, -0.075)], 0.008, 1),
                             ([(0.1, 1.76, -0.05), (0.0, 1.758, -0.022), (-0.09, 1.76, -0.03), (-0.14, 1.765, -0.06)], 0.0055, 2),
                             ([(0.12, 1.47, -0.05), (0.0, 1.466, -0.016), (-0.1, 1.455, 0.006), (-0.17, 1.436, 0.024)], 0.0055, 3)):
            bar(w, mesh, [(c + a, y, d) for a, y, d in pts], r, sides, RUST, step, seed)
    if st.lid:
        laths(w, mesh, lod)


def slat(mesh, s, a, b, tilt, kind, chance):
    """A sawn stick between two places on the unrolled ceiling: a, b = (s, y, d) of its middle, s = (half width, half depth)."""
    a, b = np.array(a, float), np.array(b, float)
    along = (b - a) / np.linalg.norm(b - a)
    side = np.cross([0.0, 0.0, 1.0], along)
    side /= np.linalg.norm(side)
    up = np.cross(along, side)
    side, up = side * math.cos(tilt) + up * math.sin(tilt), up * math.cos(tilt) - side * math.sin(tilt)
    c = [p + side * i * s[0] + up * j * s[1] for p in (a, b) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    mid = 0.5 * (a + b)
    ends = ((0, 1, 2, 3), (4, 5, 6, 7)) if s[0] < 0.02 and abs(b[2] - a[2]) > 0.02 else ()      # its broken end, if it hangs
    for q in ends + ((1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):      # nobody sees its back
        p = np.array([c[k] for k in q])
        n = np.cross(p[1] - p[0], p[2] - p[0])
        n /= np.linalg.norm(n)
        if n @ (p.mean(0) - mid) < 0:
            p, n = p[::-1], -n
        one = np.ones(4)
        mesh.add(p[:, 0], p[:, 1], p[:, 2], n[0] * one, n[1] * one, n[2] * one, kind, 0.0, chance, 0.0, [(0, 1, 2), (0, 2, 3)])


def laths(w, mesh, lod):
    """Laths nailed along the room under joists that run across it; some have rotted through and hang."""
    f, st = w.f, w.st
    rng = np.random.default_rng([st.seed, 71])
    bare = lambda s, y: f.sample(w.dB, np.array([s]), np.array([y]))[0] < 0.035
    joists = [st.at(x) for x in np.arange(0.35, 5.9, 0.42)]
    for x in joists:                 # the joists themselves, dark over the gaps
        for y0 in np.arange(0.0, st.high - 0.05, 0.42):
            if any(bare(x + o, y0 + 0.21 + q) for o in (-0.1, 0.1) for q in (-0.2, -0.1, 0.0, 0.1, 0.2)):
                slat(mesh, (0.024, 0.026), (x, y0, LATH_D - 0.034), (x, y0 + 0.42, LATH_D - 0.034), 0.0, WOOD, rng.random())
    corner = np.array([st.at(0.55), lid_y(-0.45)])
    for y in np.arange(0.02, st.high, 0.0385):
        for x0, x1 in zip([joists[0] - 0.42] + joists, joists + [joists[-1] + 0.42]):
            x0, x1 = max(x0, 0.03), min(x1, st.length - 0.03)
            if not any(bare(x, y) for x in np.linspace(x0, x1, 7)):
                continue
            wide, r = rng.uniform(0.0125, 0.0155), rng.random()
            far = np.hypot(*(np.array([(x0 + x1) / 2, y]) - corner))
            d0, d1 = LATH_D - 0.004 + rng.normal(0, 0.001), LATH_D - 0.004 + rng.normal(0, 0.001)
            a, b = (x0 + 0.002, y + rng.normal(0, 0.002), d0), (x1 - 0.002, y + rng.normal(0, 0.002), d1)
            if rng.random() < 0.75 * math.exp(-(far / 0.42) ** 2):
                continue                                  # gone
            if rng.random() < 0.55 * math.exp(-(far / 0.8) ** 2):
                # Snapped: one stump level, or hanging by its nail.
                t = rng.uniform(0.3, 0.8)
                m = (x0 + (x1 - x0) * t, y + rng.normal(0, 0.006), d0 + (rng.uniform(0.0, 0.02) if rng.random() < 0.6 else rng.uniform(0.03, 0.06)))
                slat(mesh, (wide, 0.0033), a, m, rng.normal(0, 0.12), WOOD, r)
                continue
            if lod == 0:
                m = tuple(0.5 * (np.array(a) + np.array(b)) + np.array([0, 0, abs(rng.normal(0, 0.0025))]))
                slat(mesh, (wide, 0.0033), a, m, rng.normal(0, 0.04), WOOD, r)
                slat(mesh, (wide, 0.0033), m, b, rng.normal(0, 0.04), WOOD, r)
            else:
                slat(mesh, (wide, 0.0033), a, b, 0.0, WOOD, r)


# ---------------------------------------------------------------- skirting boards and what closes the shell

def skirting(out):
    """Painted boards along the foot of the walls. Damp has pulled some of them away."""
    rng = np.random.default_rng(5)
    prof = [(0.0, 0.004), (0.0, 0.022), (0.11, 0.022), (0.118, 0.019), (0.126, 0.019), (0.138, 0.012), (0.145, 0.008), (0.146, 0.004)]     # (y, out)
    runs = [("n", 0.55, 1.9, 0.055), ("n", 1.96, 3.36, 0.0), ("n", 4.64, 5.88, 0.02), ("e", -0.78, 1.7, 0.0), ("e", 1.74, 4.48, 0.035), ("s", 0.12, 1.6, 0.03), ("s", 1.63, 3.34, 0.0), ("s", 4.76, 5.88, 0.0),
            ("w", 0.1, 1.9, 0.045), ("w", 1.94, 4.48, 0.0)]
    pos, nrm = [], []
    for wall, a, b, off in runs:
        k = max(4, int((b - a) / 0.055))
        u = np.linspace(a, b, k + 1)
        t = (u - a) / (b - a)
        # Lifted from one end like a drawn bow; the rest only wavers a little.
        away = off * t ** 2.2 + 0.004 * np.interp(t, np.linspace(0, 1, 7), rng.random(7))
        drop = -0.014 * t ** 2 * (off > 0.04)
        ring = np.zeros((k + 1, len(prof), 3))
        chip = np.clip(rng.normal(-0.5, 0.75, k + 1), 0, 1.4) * 0.011            # knocks along the top edge
        low = np.clip(rng.normal(-0.7, 0.7, k + 1), 0, 1.2) * 0.008
        snap = rng.uniform(-0.05, 0.0, len(prof)) if off > 0 else np.zeros(len(prof))
        for j, (py, po) in enumerate(prof):
            along = u.copy()
            along[-1] += snap[j]
            o = away + po - (chip * 0.6 if 2 <= j <= 6 else low * 0.5 if j == 1 else 0) + rng.normal(0, 0.0004, k + 1)
            y = np.maximum(py + drop - (chip if j >= 4 else 0), 0.0)
            z = {"n": (along, NORTH + o), "s": (along, SOUTH - o), "e": (EAST - o, along), "w": (WEST + o, along)}[wall]
            ring[:, j] = np.stack([z[0], y, z[1]], 1)
        m = len(prof)
        axis = ring.mean(1)
        for j in range(m):
            j2 = (j + 1) % m
            for i in range(k):
                q = np.array((ring[i, j], ring[i + 1, j], ring[i + 1, j2], ring[i, j2]))
                away_from = q.mean(0) - 0.5 * (axis[i] + axis[i + 1])
                fn = np.cross(q[2] - q[0], q[3] - q[1])
                if fn @ away_from < 0:
                    q, fn = q[::-1], -fn
                pos.append(q)
                nrm.append(np.tile(fn / max(np.linalg.norm(fn), 1e-12), (4, 1)))
        for i, sign in ((0, -1), (k, 1)):
            face = (axis[k] - axis[0]) * sign
            for j in range(m):
                q = np.array((axis[i], ring[i, j], ring[i, (j + 1) % m], axis[i]))
                fn = np.cross(q[1] - q[0], q[2] - q[0])
                if fn @ face < 0:
                    q = q[::-1]
                pos.append(q)
                nrm.append(np.tile(face / np.linalg.norm(face), (4, 1)))
    P, N = np.concatenate(pos), np.concatenate(nrm)
    n = np.arange(0, len(P), 4)[:, None]
    T = np.concatenate([n + [0, 1, 2], n + [0, 2, 3]])
    good = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1) > 1e-9
    col = np.zeros((len(P), 4))
    col[:, 0] = (BOARD + 16 * (np.repeat(np.abs(N[::4, 0]) > 0.8, 4))) * 8
    col[:, 2] = np.repeat(rng.random(len(P) // 4 // 40 + 1), 160)[:len(P)] * 255
    out.append(("skirting", "walls", P, N, np.zeros((len(P), 2)), col, T[good]))


def fillers(out):
    """Plain faces behind the door's lining."""
    pos, nrm, tri = [], [], []

    def quad(p, q, r, s, n):
        k = len(pos) * 4
        P = np.array([p, q, r, s], float)
        if np.dot(np.cross(P[1] - P[0], P[2] - P[0]), n) < 0:
            P = P[::-1]
        pos.append(P)
        nrm.append(np.tile(np.array(n, float), (4, 1)))
        tri.extend([(k, k + 1, k + 2), (k, k + 2, k + 3)])

    e = 0.003
    a, b, h = DOOR
    z0, z1 = SOUTH, SOUTH + 0.1
    quad((a - e, 0, z0), (a - e, 0, z1), (a - e, h, z1), (a - e, h, z0), (1, 0, 0))
    quad((b + e, 0, z0), (b + e, 0, z1), (b + e, h, z1), (b + e, h, z0), (-1, 0, 0))
    quad((a, h + e, z0), (b, h + e, z0), (b, h + e, z1), (a, h + e, z1), (0, -1, 0))
    door_quads = len(pos)
    # Over the walls' heads, up to the dark above the laths: or the sky would show through the join.
    lo, hi = 2.982, H - LATH_D + 0.062
    a0, a1, z0, z1 = WEST - 0.03, EAST + 0.03, NORTH - 0.03, SOUTH + 0.03
    for p, q, n in (((a0, z0), (a1, z0), (0, 0, 1)), ((a0, z1), (a1, z1), (0, 0, -1)), ((a0, z0), (a0, z1), (1, 0, 0)), ((a1, z0), (a1, z1), (-1, 0, 0))):
        quad((p[0], lo, p[1]), (q[0], lo, q[1]), (q[0], hi, q[1]), (p[0], hi, p[1]), n)
    P, N, T = np.concatenate(pos[door_quads:]), np.concatenate(nrm[door_quads:]), np.array(tri[2 * door_quads:]) - 4 * door_quads
    out.append(("fillers_lid", "lid", P, N, np.zeros((len(P), 2)), np.tile(np.array([[WOOD * 8, 0, 0, 0]]), (len(P), 1)), T))
    pos, nrm, tri = pos[:door_quads], nrm[:door_quads], tri[:2 * door_quads]
    P, N = np.concatenate(pos), np.concatenate(nrm)
    col = np.tile(np.array([[BROWN, 0, 128, 0]]), (len(P), 1))
    col[:, 0] = (BROWN + 16 * (np.abs(N[:, 0]) > 0.5)) * 8
    out.append(("fillers", "walls", P, N, np.zeros((len(P), 2)), col, np.array(tri)))


# ---------------------------------------------------------------- files

def write_png(path, img):
    h, wd, c = img.shape
    raw = b"".join(b"\0" + img[i].tobytes() for i in range(h))
    chunk = lambda tag, data: struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", wd, h, 8, {3: 2, 4: 6}[c], 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 7)) + chunk(b"IEND", b""))


def write_glb(path, parts):
    """parts: (name, material, positions, normals, uvs, colours, triangles)."""
    mats = sorted({p[1] for p in parts})
    js = {"asset": {"version": "2.0", "generator": "exam_shell.py"}, "scene": 0, "scenes": [{"nodes": list(range(len(parts)))}], "nodes": [], "meshes": [],
          "materials": [{"name": m, "doubleSided": True} for m in mats], "accessors": [], "bufferViews": [], "buffers": []}
    blob = bytearray()

    def put(a, ctype, kind, target, norm=False):
        while len(blob) % 4:
            blob.append(0)
        js["bufferViews"].append({"buffer": 0, "byteOffset": len(blob), "byteLength": a.nbytes, "target": target})
        acc = {"bufferView": len(js["bufferViews"]) - 1, "componentType": ctype, "count": len(a), "type": kind}
        if norm:
            acc["normalized"] = True
        if kind == "VEC3" and not norm:
            acc["min"], acc["max"] = [float(x) for x in a.min(0)], [float(x) for x in a.max(0)]
        js["accessors"].append(acc)
        blob.extend(a.tobytes())
        return len(js["accessors"]) - 1

    for i, (name, mat, P, N, uv, col, T) in enumerate(parts):
        at = {"POSITION": put(P.astype(np.float32), 5126, "VEC3", 34962), "NORMAL": put(N.astype(np.float32), 5126, "VEC3", 34962)}
        if uv is not None:
            at["TEXCOORD_0"] = put(uv.astype(np.float32), 5126, "VEC2", 34962)
        if col is not None:
            at["COLOR_0"] = put(np.clip(col, 0, 255).astype(np.uint8), 5121, "VEC4", 34962, True)
        idx = put(T.astype(np.uint32).ravel(), 5125, "SCALAR", 34963)
        js["meshes"].append({"name": name, "primitives": [{"attributes": at, "indices": idx, "material": mats.index(mat)}]})
        js["nodes"].append({"name": name, "mesh": i})
    js["buffers"] = [{"byteLength": len(blob)}]
    head = json.dumps(js, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    blob += b"\0" * (-len(blob) % 4)
    with open(path, "wb") as fh:
        fh.write(struct.pack("<III", 0x46546C67, 2, 28 + len(head) + len(blob)) + struct.pack("<II", len(head), 0x4E4F534A) + head + struct.pack("<II", len(blob), 0x004E4942) + bytes(blob))


# ---------------------------------------------------------------- the whole job

def tiles():
    """Where each piece sits in the maps: name -> (strip, s0, s1, pixel x, pixel y)."""
    out, x, y = {}, 2, 1
    for st in STRIPS:
        tall = int(math.ceil(st.high * PPM)) + 2
        for i in range(len(st.cuts) - 1):
            wide = int(math.ceil((st.cuts[i + 1] - st.cuts[i] + 0.08) * PPM)) + 2
            if x + wide > ATLAS or (st.lid and i == 0):
                x, y = 2, y + 512
            out["%s%d" % (st.name, i)] = (st, st.cuts[i], st.cuts[i + 1], x, y)
            x += wide
        assert y + tall <= ATLAS, (st.name, y, tall)
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    where = tiles()
    names = [n for n in where if ONLY is None or where[n][0].name in ONLY]
    mask = np.zeros((ATLAS, ATLAS, 4), np.uint8)
    mask[..., 3] = 255
    relief = np.full((ATLAS, ATLAS, 3), 128, np.uint8)
    relief[..., 2] = 255
    parts = []
    for st in STRIPS:
        mine = [n for n in names if where[n][0] is st]
        if st.lid and ONLY is None:      # the ceiling is room_ceilings.py's now; its place in the maps stays free
            continue
        if not mine:
            continue
        s0, s1 = min(where[n][1] for n in mine), max(where[n][2] for n in mine)
        w = Wall(st, max(s0 - 0.15, 0.0), min(s1 + 0.15, st.length))
        seams = [c for c in st.cuts[1:-1] if s0 - 0.01 <= c <= s1 + 0.01]
        w.places = [where[n][1:] for n in mine]
        for n in mine:
            _, a, b, px, py = where[n]
            cols, rows = int(math.ceil((b - a + 0.08) * PPM)), int(st.high * PPM)
            ss = a - 0.04 + (np.arange(cols) + 0.5) / PPM
            yy = st.high - (np.arange(rows) + 0.5) / PPM
            gs, gy = np.meshgrid(ss, yy)
            get = lambda arr, sigma: w.f.sample(blur(arr, sigma), gs.ravel(), gy.ravel()).reshape(rows, cols)
            for c, arr in enumerate((w.edge, w.moss, w.wet, w.shade)):
                mask[py:py + rows, px:px + cols, c] = np.clip(get(arr, 0.8) * 255 + 0.5, 0, 255)
            e = 0.5 / PPM
            soft = blur(w.fine, 0.6)
            hs = (w.f.sample(soft, gs.ravel() + e, gy.ravel()) - w.f.sample(soft, gs.ravel() - e, gy.ravel())).reshape(rows, cols) * PPM
            hy = (w.f.sample(soft, gs.ravel(), gy.ravel() + e) - w.f.sample(soft, gs.ravel(), gy.ravel() - e)).reshape(rows, cols) * PPM
            ln = np.sqrt(1 + hs * hs + hy * hy)
            relief[py:py + rows, px:px + cols, 0] = np.clip(-hs / ln * 127.5 + 128, 0, 255)
            relief[py:py + rows, px:px + cols, 1] = np.clip(-hy / ln * 127.5 + 128, 0, 255)
            relief[py:py + rows, px:px + cols, 2] = np.clip(1 / ln * 127.5 + 128, 0, 255)
        for lod in (0, 1):
            mesh = Mesh()
            t0 = time.time()
            v, d, b, _o, _ids = sheet_mesh(w, PAINT, mesh, lod, seams)
            c1 = mesh.count
            sheet_mesh(w, SKIM, mesh, lod, seams)
            c2 = mesh.count
            sheet_mesh(w, BROWN, mesh, lod, seams)
            c3 = mesh.count
            back_mesh(w, mesh, lod, seams)
            c4 = mesh.count
            print("  open: %d cm2 %s" % holes(w, mesh))
            rubble(w, mesh, lod)
            c5 = mesh.count
            if lod == 0:
                tongues(w, mesh, v, d, b, int(3.0 * (s1 - s0)), True)
                tongues(w, mesh, v, d, b, int(3 * (s1 - s0)), False)
            c6 = mesh.count
            steel(w, mesh, lod)
            if lod == 0 and not st.lid:
                cushions(w, mesh)
                moss_tufts(w, mesh, int(1100 * min(1.0, (s1 - s0) / 8.0)))
            print("%s lod %d: paint %d skim %d brown %d back %d stones %d tongues %d steel and moss %d  %.0f s" % (st.name, lod, c1, c2 - c1, c3 - c2, c4 - c3, c5 - c4, c6 - c5, mesh.count - c6, time.time() - t0), flush=True)
            # Shared out among the pieces by where each triangle lies.
            for n in mine:
                _, a, bb, px, py = where[n]
                P, N, UV, C, T, k = [], [], [], [], [], 0
                for s, y, d3, ns, ny, nn, kind, edge, chance, lift, tri in mesh.parts:
                    mid = s[tri].mean(1)
                    t = tri[(mid >= a) & (mid < bb)]
                    if not len(t):
                        continue
                    u, i = np.unique(t, return_inverse=True)
                    s, y, d3, ns, ny, nn = s[u], y[u], d3[u], ns[u], ny[u], nn[u]
                    xz, tan, nor = st.place(s, d3)
                    P.append(np.stack([xz[:, 0], y, xz[:, 1]], 1))
                    # t x up = n, so what turns one way on the plan turns the same way in the room.
                    nw = np.stack([tan[:, 0] * ns + nor[:, 0] * nn, ny, tan[:, 1] * ns + nor[:, 1] * nn], 1)
                    N.append(nw / np.linalg.norm(nw, axis=1, keepdims=True))
                    UV.append(np.stack([((s - a + 0.04) * PPM + px) / ATLAS, ((st.high - y) * PPM + py) / ATLAS], 1))
                    side = np.abs(nor[:, 0]) > 0.7
                    # Whole triangles take one side, or the scans would smear round the corners.
                    C.append(np.stack([(kind[u] + 16 * side) * 8, edge[u] * 255, chance[u] * 255, lift[u] * 255], 1))
                    T.append(i.reshape(-1, 3) + k)
                    k += len(u)
                last = n == mine[-1]
                for at, wp, wn, uv, kind, edge, chance, lift, tri in mesh.world:
                    if not (a <= at < bb or (last and at >= bb) or (n == mine[0] and at < a)):
                        continue
                    m = len(wp)
                    P.append(wp)
                    N.append(wn)
                    UV.append(uv)
                    side = 1.0 if abs(st.nrm[np.clip(np.searchsorted(st.S, at) - 1, 0, len(st.nrm) - 1), 0]) > 0.7 else 0.0
                    C.append(np.stack([np.full(m, (kind + 16 * side) * 8), np.broadcast_to(np.asarray(edge, float) * 255, (m,)), np.full(m, chance * 255), np.full(m, lift * 255)], 1))
                    T.append(tri + k)
                    k += m
                if P:
                    P, N = np.concatenate(P), np.concatenate(N)
                    if st.lid:           # tip it over: up the wall becomes south, out of the wall becomes down
                        P = np.stack([P[:, 0], H - P[:, 2], NORTH - 0.03 + P[:, 1]], 1)
                        N = np.stack([N[:, 0], -N[:, 2], N[:, 1]], 1)
                    parts.append((n + ("" if lod == 0 else "_far"), "lid" if st.lid else "walls", P, N, np.concatenate(UV), np.concatenate(C), np.concatenate(T)))
        del w
    if ONLY is None or "trim" in ONLY:
        skirting(parts)
        fillers(parts)
    write_png(os.path.join(OUT, "shell_mask.png"), mask)
    write_png(os.path.join(OUT, "shell_relief.png"), relief)
    write_glb(os.path.join(OUT, "shell.glb"), parts)
    for p in parts:
        print("%-10s %6d" % (p[0], len(p[6])))
    near = sum(len(p[6]) for p in parts if not p[0].endswith("_far"))
    print("near %d triangles, far %d, %.1f MB" % (near, sum(len(p[6]) for p in parts if p[0].endswith("_far")), os.path.getsize(os.path.join(OUT, "shell.glb")) / 1e6))


main()
