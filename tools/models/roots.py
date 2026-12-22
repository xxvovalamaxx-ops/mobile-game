"""The roots that came up at the feet of the corridor's pillars, grown over the floor that is really there.

    blender -b --factory-startup -P tools/models/roots.py -- [--floor DIR] [--only n6,s6]

Reads floor.glb and debris.glb (corridor_floor.py makes them; --floor says where, by default assets/models/own/corridor)
and writes assets/models/own/roots/roots.glb: for each cluster `<name>_near`, `<name>_far`, `<name>_hair` (threads, close by
only), `<name>_mud` (what has gathered round them), `<name>_stones` and `<name>_leaves` (points). Run it again whenever the floor has changed.

All numbers are metres in GODOT's axes. In the order it happens in the ground: a root pushes out of the crack at the
pillar's foot and feels its way: it kinks round what it meets, forks (the two halves together as thick as the one
before), slides into the joints between tiles and down towards water, and thins to threads. Then its weight is laid on
the ground: stiff wood bridges the dips, thin wood follows them. Skin is wrapped round last, and where one root leaves
another the two skins are pulled into one, as real wood is. Vertex colour: r = chance, g = moss, b = height above the
ground over 4 cm, a = how open to the air. UV in metres of bark (0.20 x 0.40 is one picture).
"""
import json
import math
import os
import struct
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "models", "own", "roots")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
FLOOR = ARGS[ARGS.index("--floor") + 1] if "--floor" in ARGS else os.path.join(ROOT, "assets", "models", "own", "corridor")
ONLY = ARGS[ARGS.index("--only") + 1].split(",") if "--only" in ARGS else None
os.makedirs(OUT, exist_ok=True)

NORTH, SOUTH = 4.7, 7.9
DOORS = {1: [(3.5, 4.6), (6.6, 7.7), (8.5, 9.6), (12.5, 13.6)], -1: [(3.5, 4.6), (11.0, 12.1)]}
PILLARS, HALF, PROUD = [1.6, 6.0, 10.0, 14.15], 0.16, 0.16
LOW, CLEAR = 0.0190, 0.45        # nothing higher than this further than that from a wall: people walk here
STEP = 0.007


# ---------------------------------------------------------------- numbers

def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


LATTICE = np.random.default_rng(3).uniform(-1, 1, (64, 64, 64))


def n3(x, y, z, seed=0):
    """Smooth noise in space, -1..1."""
    p = [np.asarray(v, float) + seed * k for v, k in ((x, 7.31), (y, 3.77), (z, 5.13))]
    i = [np.floor(v).astype(int) for v in p]
    f = [v - k for v, k in zip(p, i)]
    f = [v * v * (3 - 2 * v) for v in f]
    out = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (f[0] if a else 1 - f[0]) * (f[1] if b else 1 - f[1]) * (f[2] if c else 1 - f[2])
                out = out + w * LATTICE[(i[0] + a) % 64, (i[1] + b) % 64, (i[2] + c) % 64]
    return out


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)


# ---------------------------------------------------------------- the floor

def read_glb(path):
    """name -> (positions, triangles) of every triangle mesh in a file."""
    raw = open(path, "rb").read()
    size = struct.unpack("<I", raw[12:16])[0]
    doc, blob = json.loads(raw[20:20 + size]), raw[28 + size:]
    kinds = {5121: ("u1", 1), 5123: ("<u2", 2), 5125: ("<u4", 4), 5126: ("<f4", 4)}

    def get(i):
        a = doc["accessors"][i]
        v = doc["bufferViews"][a["bufferView"]]
        wide = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        at = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        out = np.frombuffer(blob, kinds[a["componentType"]][0], a["count"] * wide, at)
        return out.reshape(-1, wide) if wide > 1 else out

    found = {}
    for m in doc["meshes"]:
        for prim in m["primitives"]:
            if prim.get("mode", 4) == 4:
                found[m["name"]] = (get(prim["attributes"]["POSITION"]).astype(float), get(prim["indices"]).astype(int).reshape(-1, 3))
    return found


class Ground:
    """Heights of what is there already, every 4 mm: `top` with the stones on it, `soft` without."""
    CELL = 0.004

    def __init__(self, x0, x1, z0, z1):
        self.x0, self.z0 = x0, z0
        self.nx, self.nz = int((x1 - x0) / self.CELL) + 1, int((z1 - z0) / self.CELL) + 1
        keep = lambda p: (p[:, 0] > x0 - 0.5) & (p[:, 0] < x1 + 0.5) & (p[:, 2] > z0 - 0.5) & (p[:, 2] < z1 + 0.5)
        layers = {"soft": [], "stone": []}
        for f in ("floor.glb", "debris.glb"):
            for name, (p, t) in read_glb(os.path.join(FLOOR, f)).items():
                t = t[keep(p)[t].any(1)]
                if len(t):
                    layers["stone" if name.startswith("stones") else "soft"].append((p, t)) if not name.startswith("twigs") else None
        self.soft = self.fall(layers["soft"], np.full((self.nx, self.nz), -0.004))
        self.top = np.maximum(self.fall(layers["stone"], np.full((self.nx, self.nz), -1.0)), self.soft)
        self.stone = np.clip((self.top - self.soft) / 0.012, 0, 1)

    def fall(self, parts, a):
        if not parts:
            return a
        ps, ts, k = [], [], 0
        for p, t in parts:
            ps.append(p)
            ts.append(t + k)
            k += len(p)
        tree = BVHTree.FromPolygons(np.concatenate(ps).tolist(), np.concatenate(ts).tolist(), all_triangles=True)
        down = Vector((0, -1, 0))
        for i in range(self.nx):
            for j in range(self.nz):
                hit = tree.ray_cast(Vector((self.x0 + i * self.CELL, 1.0, self.z0 + j * self.CELL)), down)[0]
                if hit is not None:
                    a[i, j] = max(a[i, j], hit.y)
        return a

    def at(self, a, x, z):
        u = np.clip((np.asarray(x, float) - self.x0) / self.CELL, 0, self.nx - 1.001)
        v = np.clip((np.asarray(z, float) - self.z0) / self.CELL, 0, self.nz - 1.001)
        i, k = u.astype(int), v.astype(int)
        fu, fv = u - i, v - k
        return (a[i, k] * (1 - fu) + a[i + 1, k] * fu) * (1 - fv) + (a[i, k + 1] * (1 - fu) + a[i + 1, k + 1] * fu) * fv


def off_wall(x, z):
    """How far from the nearest standing wall or pillar."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    best = np.full(np.broadcast(x, z).shape, 9.0)
    for side, face in ((1, NORTH), (-1, SOUTH)):
        out = np.maximum((z - face) * side, 0)
        edge = 0.0
        for a, b in DOORS[side] + [(16.0, 16.0)]:
            best = np.minimum(best, np.hypot(out, np.maximum(np.maximum(edge - x, x - a), 0)))
            edge = b
        for p in PILLARS:
            best = np.minimum(best, np.hypot(np.maximum(out - PROUD, 0), np.maximum(np.abs(x - p) - HALF, 0)))
    return best


def ceiling(x, z):
    """How high a root may stand here."""
    d = off_wall(x, z)
    return LOW + np.maximum(CLEAR - 0.008 - d, 0) * 1.15


# ---------------------------------------------------------------- growing

class Root:
    def __init__(self, xz, r, seed, parent=None, at=0.0, birth=None, age=0):
        self.xz, self.r, self.seed, self.parent, self.at, self.birth, self.age = np.array(xz), np.array(r), seed, parent, at, birth, age
        self.s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(self.xz, axis=0), axis=1))])
        self.kids = []
        self.path = None


class Cluster:
    def __init__(self, name, side, window, seed):
        self.name, self.side, self.rnd = name, side, np.random.default_rng(seed)
        self.g = Ground(*window)
        self.window = window
        self.roots = []
        self.taken = np.zeros((0, 4))        # x, z, r, whose

    def grow(self, x, z, heading, r0, length, forks=2, parent=None, at=0.0, birth=None, goal=None, age=0, end=0.0011, kink=1.0, split=1.0, lift=None):
        """`heading` is measured from +x towards the middle of the corridor. Returns the root; its children are grown too."""
        rnd, side = self.rnd, self.side
        h = heading
        goal = heading if goal is None else goal
        n = max(int(length / STEP), 6)
        xs, zs, rs = [x], [z], []
        curve = 0.0
        bend, left = 0.0, 0
        thick = r0
        young = []
        since = 0.0
        me = len(self.roots)
        first = 0.05 + r0 * 1.5
        others = self.taken[self.taken[:, 3] != (parent.index if parent else -9)] if len(self.taken) else self.taken
        crossing = rnd.random() < 0.3
        palm = (int(n * rnd.uniform(0.70, 0.76)), int(n * rnd.uniform(0.78, 0.84)))
        for i in range(n):
            u = i / n
            # It keeps its girth for most of the way, and lets go at the end.
            r = end + (thick - end) * (1 - u ** 2.6) * (1 - 0.30 * u)
            rs.append(r)
            thin = float(1 - smooth(0.004, 0.016, r))
            curve = curve * 0.86 + rnd.normal(0, 0.030 + 0.060 * thin)
            if left > 0:
                left -= 1
            else:
                bend = 0.0
                if rnd.random() < STEP / (0.085 + 0.05 * (1 - thin)) * kink:
                    # Something was in the way when it was young.
                    left = int(rnd.integers(3, 7) + r / STEP * 1.6)
                    bend = rnd.choice([-1, 1]) * rnd.uniform(0.35, 0.95) / left
                    if (h + bend * left - goal) * bend > 0.9 * abs(bend):
                        bend = -bend
            h += curve * 0.55 + bend + (goal - h) * 0.028
            # What it feels ahead: the lower side, stones, other roots, the wall.
            dx, dz = math.cos(h), math.sin(h) * side
            feel = 0.012 + r * 1.5
            lx, lz = -math.sin(h), math.cos(h) * side
            ax, az = xs[-1] + dx * feel, zs[-1] + dz * feel
            probe = lambda k: (ax + lx * feel * k, az + lz * feel * k)
            a, b = probe(1), probe(-1)
            hl, hr = (float(self.g.at(self.g.soft, *q)) + 0.05 * float(self.g.at(self.g.stone, *q)) for q in (a, b))
            h += float(np.clip((hr - hl) * (4 + 26 * thin), -0.16, 0.16))
            if len(others) and not crossing:
                d = np.hypot(others[:, 0] - ax, others[:, 1] - az)
                k = int(np.argmin(d))
                room = r + others[k, 2] + 0.022
                if d[k] < room:
                    s = (others[k, 0] - xs[-1]) * lx + (others[k, 1] - zs[-1]) * lz
                    h -= math.copysign(0.16 * (1 - d[k] / room) + 0.03, s)
            wall = (az - (NORTH if side > 0 else SOUTH)) * side
            if wall < r + 0.03:
                h += 0.12 * (1 if math.cos(h) > 0 else -1)
            nx, nz = xs[-1] + math.cos(h) * STEP, zs[-1] + math.sin(h) * side * STEP
            for p in PILLARS:
                if abs(nx - p) < HALF + r * 0.7 and (nz - (NORTH if side > 0 else SOUTH)) * side < PROUD + r * 0.7 and parent is not None:
                    nz = (NORTH if side > 0 else SOUTH) + side * (PROUD + r * 0.7) if (zs[-1] - (NORTH if side > 0 else SOUTH)) * side > PROUD else nz
            nz = min(max(nz, NORTH + r * 0.6), SOUTH - r * 0.6)
            xs.append(nx)
            zs.append(nz)
            since += STEP
            hand = forks > 0 and r0 > 0.012 and i in palm
            if hand or (forks > 0 and 0.06 < u < 0.70 and i * STEP > first and r > 0.0028 and rnd.random() < STEP / (0.075 + r * 2.6) * smooth(0.03, 0.14, since) * split):
                # A fork: what goes into the branch is lost to the root. Near the end it opens like a hand.
                f = rnd.uniform(0.55, 0.8) if hand else (rnd.uniform(0.42, 0.72) if rnd.random() < 0.45 else rnd.uniform(0.16, 0.36))
                way = rnd.choice([-1, 1]) if not young else (-young[-1][3] if hand or rnd.random() < 0.75 else young[-1][3])
                kid = r * f
                wide = rnd.uniform(0.45, 1.05) * (1.15 - 0.5 * f)
                young.append((i, kid, h + way * wide, way, (length * (1 - u)) * rnd.uniform(0.45, 0.95) * (0.55 + 0.6 * f) + 0.05))
                thick = (thick - end) * max(1 - 0.75 * f ** 2.5, 0.05) ** (1 / 2.5) + end
                h -= way * wide * f * 0.55
                since = 0.0
        rs.append(end)
        xs, zs, rs = (np.array(v) for v in (xs, zs, rs))
        for _ in range(4):
            rs[1:-1] = rs[1:-1] * 0.5 + (rs[:-2] + rs[2:]) * 0.25
        root = Root(np.column_stack([xs, zs]), rs, int(rnd.integers(1 << 20)), parent, at, birth, age)
        root.index, root.lift = me, lift
        self.roots.append(root)
        if parent is not None:
            parent.kids.append(root)
        self.taken = np.concatenate([self.taken, np.column_stack([xs, zs, rs, np.full(len(xs), me)])])
        for i, kid, way, _, far in young:
            self.grow(xs[i], zs[i], way, kid, max(far, kid * 9 + 0.10 * smooth(0.004, 0.010, kid)), forks - 1, root, root.s[i], i, way * 0.55 + goal * 0.45, age + 1, min(end, kid * 0.5), kink, split)
        return root

    # ------------------------------------------------------------ its weight

    def lay(self):
        """Give every root its height: resting, bridging, half sunk, under the height people may walk on."""
        g = self.g
        piled = g.top.copy()
        gx = g.x0 + np.arange(g.nx) * g.CELL
        gz = g.z0 + np.arange(g.nz) * g.CELL
        for root in sorted(self.roots, key=lambda q: q.index):
            x, z = root.xz.T
            r = root.r
            flat = 0.90 - 0.22 * smooth(0.0, 0.5, root.s) * smooth(0.004, 0.012, r)       # it spreads where it lies
            root.flat = flat
            tall = r * flat
            under = np.max([g.at(piled, x + a * r * 0.6, z + b * r * 0.6) for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))], 0) if r[0] < 0.02 else g.at(piled, x, z)
            sunk = 0.14 + 0.22 * n3(root.s * 7, 0.3, 0.7, root.seed % 97) + (0.10 + 0.45 * np.maximum(0, n3(root.s * 4, 5.3, 0.7, root.seed % 97))) * smooth(0.018, 0.007, r)
            y = under + tall * (1 - 2 * np.clip(sunk, 0.02, 0.95))
            high = float(np.max(r))
            # Stiff wood does not follow the dips.
            for _ in range(int(4 + (high / 0.004) ** 1.6)):
                y[1:-1] = np.maximum(y[1:-1] - 0.00012, (y[:-2] + y[2:]) * 0.5)
            # It arches clear of the ground here and there, near the wall.
            near = smooth(0.42, 0.12, off_wall(x, z))
            y += near * np.maximum(0, n3(root.s * 5.0, 9.1, 0.2, root.seed % 89)) * (0.012 + 1.3 * r) * smooth(0, 0.08, root.s)
            if root.lift is not None:
                far = root.s / max(root.lift[1], 1e-3)
                y = y + (root.lift[0] - y[0]) * np.clip(1 - far, 0, 1) ** 1.6
            if root.parent is not None:
                p = root.parent
                y0 = np.interp(root.at, p.s, p.path[:, 1])
                y = y + (y0 - y[0]) * np.exp(-root.s / (0.025 + 1.6 * r[0]))
            top = ceiling(x, z)
            for _ in range(3):
                y = np.minimum(y, top - tall * 1.06)
                y[1:-1] = y[1:-1] * 0.5 + (y[:-2] + y[2:]) * 0.25
            y = np.minimum(y, top - tall * 1.06)
            y = np.maximum(y, np.minimum(g.at(g.soft, x, z) - tall * (0.25 + 0.5 * smooth(0.012, 0.005, r)), top - tall * 1.06))
            root.path = np.column_stack([x, y, z])
            # Whatever comes later has to climb over this one, if there is room.
            for k in range(0, len(x), 2):
                w = r[k]
                i0, i1 = np.searchsorted(gx, (x[k] - w, x[k] + w))
                k0, k1 = np.searchsorted(gz, (z[k] - w, z[k] + w))
                piled[i0:i1, k0:k1] = np.maximum(piled[i0:i1, k0:k1], y[k] + tall[k] * 0.5)
            self.frame(root)
        self.piled = piled

    def frame(self, root):
        p = root.path
        t = np.gradient(p, axis=0)
        for _ in range(3):
            t[1:-1] = t[1:-1] * 0.5 + (t[:-2] + t[2:]) * 0.25
        t = unit(t)
        # Up is up; where it climbs a wall, up is away from the wall.
        steep = smooth(0.55, 0.9, np.abs(t[:, 1]))[:, None]
        ref = np.array([0.0, 1.0, 0.0]) * (1 - steep) + np.array([0.0, 0.0, float(self.side)]) * steep
        right = unit(np.cross(t, ref))
        for _ in range(6):
            right[1:-1] = right[1:-1] * 0.5 + (right[:-2] + right[2:]) * 0.25
        right = unit(right - t * (right * t).sum(1, keepdims=True))
        root.t, root.right, root.up = t, right, np.cross(right, t)
        root.s3 = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        # On the outside of a bend the wood has thickened.
        c = np.gradient(t, axis=0) / np.maximum(np.gradient(root.s3), 1e-6)[:, None]
        for _ in range(4):
            c[1:-1] = c[1:-1] * 0.5 + (c[:-2] + c[2:]) * 0.25
        root.bend = np.column_stack([(c * right).sum(1), (c * root.up).sum(1)])

    # ------------------------------------------------------------ its skin

    def girth(self, root, s, a):
        """Distance from the heart of the root to its skin at `s` along, `a` round (0 = top)."""
        r = np.interp(s, root.s3, root.r)
        flat = np.interp(s, root.s3, root.flat)
        k = root.seed % 113
        round_ = 1.0 / np.sqrt((np.sin(a) * 0.90) ** 2 + (np.cos(a) / flat) ** 2)
        big = smooth(0.003, 0.018, r)
        wind = a + s * (2.2 * math.sin(k)) + 0.7 * n3(s / 0.11, 0.1, 0.9, k)
        cx, cz = np.cos(wind), np.sin(wind)
        lump = n3(cx * 0.9, cz * 0.9, s / np.maximum(4.2 * r, 0.012), k + 1)
        flute = 1 - 2 * np.abs(n3(cx * 1.9, cz * 1.9, s / np.maximum(9 * r, 0.03), k + 2)) ** 0.8
        strand = 1 - 2 * np.abs(n3(cx * 4.2, cz * 4.2, s / np.maximum(12 * r, 0.05), k + 3)) ** 0.8
        bx, by = np.interp(s, root.s3, root.bend[:, 0]), np.interp(s, root.s3, root.bend[:, 1])
        outer = np.clip(-(bx * np.sin(a) + by * np.cos(a)) * r, -0.5, 0.6)
        # Now and then a swelling: a branch that came off long ago.
        burl = np.maximum(0, n3(cx * 0.8 + s / 0.10, cz * 0.8, s / 0.13, k + 5) - 0.42) * 1.0
        return r * round_ * (1 + big * (0.17 * lump + 0.150 * flute + 0.055 * strand + 0.30 * outer + burl) + (1 - big) * 0.13 * lump)

    def point(self, root, s, a, reach=None):
        c = np.column_stack([np.interp(s, root.s3, root.path[:, i]) for i in range(3)])
        right = unit(np.column_stack([np.interp(s, root.s3, root.right[:, i]) for i in range(3)]))
        up = unit(np.column_stack([np.interp(s, root.s3, root.up[:, i]) for i in range(3)]))
        d = right * np.sin(a)[:, None] + up * np.cos(a)[:, None]
        return c, d, self.girth(root, s, a) if reach is None else reach

    def gap(self, root, p, lo=None, hi=None):
        """How far points lie outside a root's skin."""
        c0, c1 = root.path[:-1], root.path[1:]
        first = 0
        if lo is not None:
            i0, i1 = max(int(np.searchsorted(root.s3, lo)) - 1, 0), min(int(np.searchsorted(root.s3, hi)) + 1, len(c0))
            c0, c1, first = c0[i0:i1], c1[i0:i1], i0
        out = np.empty(len(p))
        for k in range(0, len(p), 4000):
            q = p[k:k + 4000]
            e = c1 - c0
            w = q[:, None] - c0[None]
            t = np.clip((w * e[None]).sum(2) / np.maximum((e * e).sum(1), 1e-12)[None], 0, 1)
            near = w - e[None] * t[..., None]
            d = (near * near).sum(2)
            j = np.argmin(d, 1)
            row = np.arange(len(q))
            v = near[row, j]
            tj = t[row, j]
            s = root.s3[first + j] * (1 - tj) + root.s3[first + j + 1] * tj
            right, up = root.right[first + j], root.up[first + j]
            a = np.arctan2((v * right).sum(1), (v * up).sum(1))
            out[k:k + 4000] = np.sqrt(d[row, j]) - self.girth(root, s, a)
        return out

    def skin(self, root, density=1.0, fine=2):
        """Rings round the root, grown together with the root it came from and the ones that leave it."""
        length = root.s3[-1]
        r_at = lambda s: float(np.interp(s, root.s3, root.r))
        start = 0.0
        if root.parent is not None:
            # The part that is inside the parent is nobody's business.
            inner = self.gap(root.parent, root.path[:min(len(root.path), 60)])
            out = np.nonzero(inner > -0.55 * root.r[:len(inner)])[0]
            start = root.s3[out[0]] if len(out) else 0.0
        s = [start]
        while s[-1] < length:
            r = r_at(s[-1])
            s.append(s[-1] + float(np.clip(0.60 * r + 0.0028, 0.0055, 0.024)) / density * (1.0 if r > 0.004 else 1.5))
        s[-1] = length
        if len(s) > 2 and s[-1] - s[-2] < 0.4 * (s[-2] - s[-3]):
            del s[-2]
        s = np.array(s)
        r0 = float(np.quantile(root.r, 0.85))
        sides = int(np.interp(r0 * density ** 0.8, [0.0015, 0.003, 0.006, 0.012, 0.022, 0.04], [3, 4, 6, 8, 12, 16]))
        fine_s = np.interp(np.arange((len(s) - 1) * fine + 1) / fine, np.arange(len(s)), s)
        # More corners on top, where they are seen; the seam of the bark is underneath.
        k = np.arange(sides * fine + 1) / (sides * fine) * 2 - 1
        a = (k * 0.82 + 0.18 * k ** 3) * math.pi
        S, A = np.meshgrid(fine_s, a, indexing="ij")
        sh = S.shape
        S, A = S.ravel(), A.ravel()
        c, d, R = self.point(root, S, A)
        kin = ([root.parent] if root.parent is not None else []) + root.kids
        mine = np.interp(S, root.s3, root.r)
        alive = np.ones(len(S), bool)
        other, crease = np.full(len(S), 9.0), np.zeros(len(S))
        p = c + d * R[:, None]
        for turn in range(5):
            total, lead = np.zeros(len(S)), np.ones(len(S))
            for o in kin:
                if o is root.parent:
                    lo, hi = root.at - 0.25, root.at + 0.25
                    zone = S < root.r[0] * 6 + 0.02
                    ro = float(np.interp(root.at, o.s, o.r))
                else:
                    lo, hi = 0.0, o.r[0] * 8 + 0.05
                    base = float(np.interp(o.at, root.s, root.s3))
                    zone = np.abs(S - base) < o.r[0] * 6 + mine * 2 + 0.01
                    ro = o.r[0]
                if not zone.any():
                    continue
                g = self.gap(o, p[zone], lo, hi)
                k_ = 1.25 * np.minimum(mine[zone], ro) + 0.0005
                own = np.linalg.norm(p[zone] - c[zone], axis=1) - R[zone]
                m = np.maximum(k_ - np.abs(own - g), 0) / k_
                total[zone] = np.maximum(total[zone], np.minimum(own, g) * -1 + m * m * k_ * 0.25 + own)
                lead[zone] = np.minimum(lead[zone], (g - own) / 0.003)
                if turn == 4:
                    crease[zone] = np.maximum(crease[zone], np.exp(-((g - own) / (0.0035 + 0.10 * np.minimum(mine[zone], ro))) ** 2))
                if turn == 4 and o is root.parent:
                    other[zone] = np.minimum(other[zone], g - own)
            # Where the other one is the nearer, dive under its skin, so that one closed line parts the two barks.
            want = R + np.clip(total, 0, 1.6 * mine) - np.clip(-lead, 0, 1) * np.minimum(0.0045, 0.35 * mine)
            now = np.linalg.norm(p - c, axis=1)
            p = c + d * (now + (want - now) * 0.7)[:, None]
        grid = p.reshape(*sh, 3)
        du, dv = np.gradient(grid, axis=1), np.gradient(grid, axis=0)
        du[:, 0] = du[:, -1] = (grid[:, 1] - grid[:, -2]) * 0.5
        n = unit(np.cross(dv, du))
        flip = (n.reshape(-1, 3) * d).sum(1).reshape(sh) < 0
        n[flip] *= -1
        # The bark keeps its size as the root thins, so its strands run out underneath; young wood has finer bark.
        rr = np.interp(S, root.s3, root.r)
        scale = np.clip((0.020 / np.maximum(rr, 1e-4)) ** 0.62, 0.72, 4.0)
        along = np.concatenate([[0], np.cumsum(np.diff(fine_s) * scale.reshape(sh)[1:, 0])])
        k = root.seed
        twist = 2.2 * math.sin(root.seed % 113)
        u = (A + twist * S * 0.6) * rr * scale + (k % 1000) / 1000 * 0.2
        v = np.repeat(along, sh[1]) + (k % 777) / 777 * 0.4
        pick = np.s_[::fine, ::fine]
        g = lambda q: q.reshape(*sh, *q.shape[1:])[pick]
        P, N, D = g(p), n[pick], g(d)
        UV = np.stack([g(u), g(v)], -1)
        rows, cols = P.shape[:2]
        idx = np.arange(rows * cols).reshape(rows, cols)
        q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
        tri = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
        P, N, UV, D, O = P.reshape(-1, 3), N.reshape(-1, 3), UV.reshape(-1, 2), D.reshape(-1, 3), g(other).reshape(-1)
        # Leave out what is inside another root, and what lies in the ground.
        tri = tri[(O[tri] > -0.0060).any(1)]
        deep = P[:, 1] - self.g.at(self.g.soft, P[:, 0], P[:, 2])
        tri = tri[(deep[tri] > -0.0030).any(1)]
        # Nor what looks down at the ground from a finger's breadth above it.
        face = unit(np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]]))
        face *= np.sign((face * D[tri].sum(1)).sum(1))[:, None]
        tri = tri[(face[:, 1] > -0.55) | (deep[tri].max(1) > 0.016)]
        # Worn flat where feet have gone over it for as long as anyone still came.
        limit = ceiling(P[:, 0], P[:, 2]) - 0.004
        over = P[:, 1] - limit
        P[:, 1] = np.where(over > 0, limit + 0.0045 * np.tanh(over / 0.0045), P[:, 1])
        wall = (P[:, 2] - NORTH) if self.side > 0 else (SOUTH - P[:, 2])
        tri = tri[(wall[tri] > -0.002).any(1)]
        return P, N, UV, tri, g(crease).reshape(-1)

    def hairs(self, count, tips=True):
        """Threads: they leave the roots low down and from the tips, and lie about like wet string. Three corners, no underside."""
        rnd, out = self.rnd, Mesh()
        laid = [q for q in self.roots if q.path is not None]
        weight = np.array([q.s3[-1] * (0.4 + 40 * min(q.r[0], 0.02)) for q in laid])
        jobs = []
        for q in laid:
            if tips and q.r[-1] < 0.004:
                d = q.t[-3]
                for _ in range(int(rnd.integers(0, 3))):
                    jobs.append((q.path[-2] + rnd.normal(0, 0.0006, 3), math.atan2(d[2], d[0]) + rnd.normal(0, 0.5), rnd.uniform(0.0006, 0.0011), rnd.uniform(0.05, 0.17), 1))
        count += len(jobs)
        while len(jobs) < count:
            q = laid[int(rnd.choice(len(laid), p=weight / weight.sum()))]
            s, way = rnd.uniform(0.06, 0.97) * q.s3[-1], rnd.choice([-1, 1])
            bunch = int(rnd.integers(4, 10))                          # they come in bunches
            if off_wall(*q.path[int(np.searchsorted(q.s3, s)), [0, 2]]) > 0.25 and bunch > 7:
                print(self.name, "a bunch of threads at", np.round([np.interp(s, q.s3, q.path[:, i]) for i in range(3)], 2))
            for k in range(bunch):
                a = way * rnd.uniform(1.2, 2.3)
                c, d, r = self.point(q, np.array([s + rnd.normal(0, 0.013)]), np.array([a]))
                t = np.array([np.interp(s, q.s3, q.t[:, i]) for i in range(3)])
                go = d[0] + t * rnd.uniform(0.0, 1.3)
                jobs.append((c[0] + d[0] * r[0] * 0.9, math.atan2(go[2], go[0]) + rnd.normal(0, 0.35), rnd.uniform(0.0005, 0.0013), rnd.uniform(0.04, 0.20), 1))
        while jobs:
            (x, y0, z), h, r0, length, again = jobs.pop()
            n = max(int(length / 0.024), 4)
            step, turn, pts = length / n, 0.0, [(x, z)]
            goal = h
            for i in range(n):
                turn = turn * 0.6 + rnd.normal(0, 0.26)
                h += turn + (goal - h) * 0.10
                x, z = x + math.cos(h) * step, z + math.sin(h) * step
                pts.append((x, min(max(z, NORTH + 0.002), SOUTH - 0.002)))
                if again and rnd.random() < 0.10:
                    jobs.append(((x, None, z), h + rnd.choice([-1, 1]) * rnd.uniform(0.4, 1.1), r0 * 0.7, length * (1 - i / n) * 0.7 + 0.015, 0))
            pts = np.array(pts)
            if not self.window[0] + 0.05 < pts[:, 0].min() < pts[:, 0].max() < self.window[1] - 0.05:
                continue
            r = r0 * (1 - 0.75 * np.linspace(0, 1, n + 1) ** 1.5)
            y = self.g.at(self.g.top, *pts.T) + r * 0.5
            y[1:-1] = np.maximum(y[1:-1], (y[:-2] + y[2:]) * 0.5)
            if y0 is not None:                                        # it falls from where it left the root, with a little spring in it
                y = np.maximum(y, y0 - np.linspace(0, 1, n + 1) * length * rnd.uniform(0.6, 1.6) + 0)
                y[0] = y0
                y += np.sin(np.linspace(0, math.pi, n + 1)) * rnd.uniform(0, 0.10) * length * (off_wall(*pts.mean(0)) < 0.4)
            y = np.minimum(y, ceiling(*pts.T) - r)
            c = np.column_stack([pts[:, 0], y, pts[:, 1]])
            t = unit(np.gradient(c, axis=0))
            right = unit(np.cross(t, [0, 1, 0]))
            up = np.cross(right, t)
            p = np.stack([c - right * r[:, None] - up * r[:, None] * 0.5, c + up * r[:, None] * 0.9, c + right * r[:, None] - up * r[:, None] * 0.5], 1)
            nor = np.stack([-right * 0.9 + up * 0.3, up, right * 0.9 + up * 0.3], 1)
            dist = np.linspace(0, length, n + 1)
            uv = np.stack([np.stack([k * 0.006 + r0 * 97 + 0 * dist, dist * 2.5 + r0 * 311], -1) for k in range(3)], 1)
            idx = np.arange(3 * (n + 1)).reshape(n + 1, 3)
            q = np.concatenate([np.stack([idx[:-1, k], idx[1:, k], idx[1:, k + 1], idx[:-1, k + 1]], -1) for k in (0, 1)])
            col = np.zeros((3 * (n + 1), 4))
            col[:, 0] = rnd.uniform(0, 1)
            col[:, 2] = np.clip((p[..., 1].ravel() - self.g.at(self.g.soft, p[..., 0].ravel(), p[..., 2].ravel())) / 0.04, 0, 1)
            out.add(p.reshape(-1, 3), nor.reshape(-1, 3), uv.reshape(-1, 2), col, np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]))
        return out

    # ------------------------------------------------------------ what gathers round it

    def beside(self, x, z):
        """Distance to the edge of the nearest root and of the next one that is not its kin, and the size of the nearest."""
        best, second, size = (np.full(len(x), v) for v in (9.0, 9.0, 0.0))
        for q in self.roots:
            if q.r[0] < 0.005 or q.path is None:
                continue
            c, w = q.path[::2], q.r[::2]
            keep = w > 0.0035
            d = np.hypot(x[:, None] - c[None, keep, 0], z[:, None] - c[None, keep, 2]) - w[None, keep]
            k = np.argmin(d, 1)
            d, w = d[np.arange(len(x)), k], w[keep][k]
            nearer = d < best
            second = np.where(nearer, best, np.minimum(second, d))
            size = np.where(nearer, w, size)
            best = np.minimum(best, d)
        return best, second, size

    def mud(self, cell=0.029):
        """Soil and rot washed against the roots and caught in their forks. b = how much of it there is."""
        g = self.g
        xs, zs = np.arange(g.x0 + 0.1, g.x0 + g.nx * g.CELL - 0.1, cell), np.arange(max(g.z0, NORTH + 0.004), min(g.z0 + g.nz * g.CELL, SOUTH - 0.004), cell)
        gx, gz = np.meshgrid(xs, zs, indexing="ij")
        x, z = gx.ravel() + self.rnd.uniform(-0.3, 0.3, gx.size) * cell, gz.ravel() + self.rnd.uniform(-0.3, 0.3, gx.size) * cell
        d, e, size = self.beside(x, z)
        rough = n3(x / 0.05, 0.5, z / 0.05, 60) + 0.6 * n3(x / 0.019, 0.5, z / 0.019, 61)
        near = smooth(0.75, 0.15, off_wall(x, z))
        far = 0.010 + 0.75 * size + 0.016 * near + 0.010 * rough
        k = np.clip(1 - np.maximum(d, 0) / np.maximum(far, 0.006), 0, 1)
        fork = np.clip(1 - np.maximum(d, 0) / 0.05, 0, 1) * np.clip(1 - np.maximum(e, 0) / 0.05, 0, 1)
        tall = size * 0.48 * k ** 2 * (0.75 + 0.45 * rough) + 0.012 * fork * near + 0.0012
        tall *= 1 - 0.95 * smooth(0.0, 0.45, -d / np.maximum(size, 0.004))         # none on its back
        base = np.max([g.at(g.soft, x + a * cell * 0.5, z + b * cell * 0.5) for a in (-1, 0, 1) for b in (-1, 0, 1)], 0)
        y = np.minimum(base + tall, ceiling(x, z) - 0.002)
        p = np.column_stack([x, y, z])
        grid = p.reshape(*gx.shape, 3)
        n = unit(np.cross(np.gradient(grid, axis=1), np.gradient(grid, axis=0))).reshape(-1, 3)
        n *= np.sign(n[:, 1:2])
        c = np.column_stack([np.clip(0.5 + 0.5 * rough, 0, 1), np.clip(near * 0.8 + 0.4 * rough - 0.3, 0, 1), np.clip(k * 1.7 - 0.08 + 0.3 * rough * (k > 0), 0, 1), np.ones(len(x))])
        idx = np.arange(gx.size).reshape(gx.shape)
        q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
        # None where nothing would show of it, and none under the middle of a root.
        q = q[(c[q, 2] > 0.04).any(1) & (d[q] > -0.55 * size[q]).any(1)]
        out = Mesh()
        out.add(p, n, p[:, [0, 2]] / 0.4, c, np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]))
        return out

    def leaves(self, count):
        """Where dead leaves have caught: in the lee of a root, in a fork, now and then over its back. The same rows as
        leaves() in corridor_floor.py writes: the floor's code draws them."""
        rnd, g, rows = self.rnd, self.g, []
        laid = [q for q in self.roots if q.path is not None and q.r[0] > 0.006]
        weight = np.array([q.s3[-1] for q in laid])
        while len(rows) < count:
            q = laid[int(rnd.choice(len(laid), p=weight / weight.sum()))]
            i = int(rnd.integers(2, len(q.path) - 1))
            if rnd.random() > 0.25 + 0.75 * smooth(0.95, 0.25, off_wall(*q.path[i, [0, 2]])):
                continue
            side = rnd.choice([-1, 1]) * (q.r[i] + abs(rnd.normal(0, 0.028))) * (0.2 if rnd.random() < 0.13 else 1)
            x, z = q.path[i, [0, 2]] + q.right[i, [0, 2]] * side
            kind = int(rnd.choice(8, p=[0.27, 0.20, 0.13, 0.08, 0.09, 0.14, 0.04, 0.05]))
            size = [0.090, 0.086, 0.066, 0.092, 0.106, 0.088, 0.086, 0.114][kind] * rnd.uniform(0.62, 1.05)
            if not (NORTH + 0.03 < z < SOUTH - 0.03 and self.window[0] + 0.1 < x < self.window[1] - 0.1):
                continue
            yaw = rnd.uniform(0, 6.283)
            a, b = np.meshgrid(np.linspace(-0.26, 0.26, 7) * size, np.linspace(-0.40, 0.40, 9) * size)
            a, b = a.ravel(), b.ravel()
            px, pz = a * math.cos(yaw) + b * math.sin(yaw), -a * math.sin(yaw) + b * math.cos(yaw)
            t = g.at(self.piled, x + px, z + pz)
            m = np.column_stack([px, pz, np.ones(len(px))])
            fit = np.linalg.lstsq(m, t, rcond=None)[0]
            y = fit[2] + np.quantile(t - m @ fit, 0.80) + 0.001
            if y + size * 0.1 > ceiling(x, z) + 0.012 or (t - m @ fit).max() + fit[2] - y > 0.003:      # a root would come through it
                continue
            slope = np.clip(fit[:2], -0.9, 0.9) + rnd.normal(0, 0.12, 2)
            nor = unit(np.array([-slope[0], 1.0, -slope[1]]))
            curl, fold = float(np.clip(rnd.normal(0.3, 0.8), -1.0, 1.9)), min(abs(float(rnd.normal(0.30, 0.25))), 1.2)
            down = np.hypot(px, pz) < size * 0.3
            i0, k0 = ((x + px[down] - g.x0) / g.CELL).astype(int), ((z + pz[down] - g.z0) / g.CELL).astype(int)
            self.piled[i0, k0] = np.maximum(self.piled[i0, k0], np.minimum(y + 0.002, self.piled[i0, k0] + 0.008))
            wet = 0.35 + 0.4 * rnd.random()
            rows.append([x, y, z, *nor, round(wet * 7) + 8 * (rnd.random() < 0.38) + yaw / 6.2832, size, kind / 8 + 1 / 16, (curl + 1.5) / 4, fold / 1.2, rnd.uniform(0.45, 1.0)])
        r = np.array(rows)
        return r[:, :3], r[:, 3:6], r[:, 6:8], r[:, 8:12], None

    def stones(self, count):
        """Stones the roots closed round: broken faces, worn corners, half in the soil, in the crook of a fork."""
        rnd, out = self.rnd, Mesh()
        places = [(q, q.kids[i]) for q in self.roots for i in range(len(q.kids)) if q.kids[i].r[0] > 0.007 and off_wall(*q.kids[i].xz[0]) < 0.5]
        rnd.shuffle(places)
        used = []
        for q, kid in places * 3:
            if len(used) >= count:
                break
            size = rnd.uniform(0.016, 0.036)
            j = min(int((size * 2.2 + kid.r[0]) / STEP) + int(rnd.integers(0, 4)), len(kid.path) - 1)
            i = min(int(np.searchsorted(q.s, kid.at)) + j, len(q.path) - 1)
            x, z = (kid.path[j, [0, 2]] + q.path[i, [0, 2]]) / 2
            if any(math.hypot(x - u, z - v) < 0.07 for u, v in used) or float(self.g.at(self.g.stone, x, z)) > 0.3:
                continue
            used.append((x, z))
            p, t = ball()
            p = p * (1 + 0.22 * n3(*(p.T * 1.3), len(used) + int(rnd.integers(90))))[:, None]
            for _ in range(9):                                        # broken, not rolled
                a = unit(rnd.normal(0, 1, 3))
                over = p @ a - rnd.uniform(0.52, 0.86)
                p = p - np.maximum(over, 0)[:, None] * a * 0.94
            p = p * size * rnd.uniform([0.9, 0.55, 0.8], [1.35, 0.8, 1.1])
            yaw = rnd.uniform(0, 6.28)
            p = p @ np.array([[math.cos(yaw), 0, -math.sin(yaw)], [0, 1, 0], [math.sin(yaw), 0, math.cos(yaw)]]) @ tilt(rnd.normal(0, 0.35), rnd.normal(0, 0.35))
            y = float(self.g.at(self.g.soft, x, z)) - p[:, 1].min() * rnd.uniform(0.35, 0.75)
            y = min(y, float(ceiling(x, z)) - p[:, 1].max())
            corner = p[t].reshape(-1, 3)
            flat = np.repeat(unit(np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])), 3, 0)
            flat *= np.sign((flat * corner).sum(1))[:, None]
            col = np.zeros((len(corner), 4))
            col[:, 0] = rnd.uniform(0, 1)
            col[:, 2] = np.clip((corner[:, 1] + y - float(self.g.at(self.g.soft, x, z))) / 0.04, 0, 1)
            ax = np.argmax(np.abs(flat), 1)
            uv = np.where((ax == 0)[:, None], corner[:, [2, 1]], np.where((ax == 1)[:, None], corner[:, [0, 2]], corner[:, [0, 1]])) / 0.4 + rnd.uniform(0, 1, 2)
            out.add(corner + [x, y, z], unit(flat * 0.72 + unit(corner) * 0.45), uv, col, np.arange(len(corner)).reshape(-1, 3))
        return out

    def wood(self, density, least=0.0):
        out = Mesh()
        for root in self.roots:
            if root.r[0] < least or root.path is None:
                continue
            p, n, uv, t, crease = self.skin(root, density)
            if len(t) == 0:
                continue
            c = np.zeros((len(p), 4))
            c[:, 0] = (root.seed % 251) / 251
            # Soil has lodged in the crook where one root leaves another.
            c[:, 2] = np.clip((p[:, 1] - self.g.at(self.g.soft, p[:, 0], p[:, 2])) / 0.04, 0, 1) * (1 - 0.92 * crease)
            out.add(p, n, uv, c, t)
        return out


# ---------------------------------------------------------------- meshes

class Mesh:
    def __init__(self):
        self.p, self.n, self.uv, self.c, self.t, self.count = [], [], [], [], [], 0

    def add(self, p, n, uv, c, t):
        for a, b in ((self.p, p), (self.n, n), (self.uv, uv), (self.c, c), (self.t, np.asarray(t, int).reshape(-1, 3) + self.count)):
            a.append(np.asarray(b))
        self.count += len(p)

    def arrays(self):
        p, n, uv, c, t = (np.concatenate(a) for a in (self.p, self.n, self.uv, self.c, self.t))
        n = unit(n)
        face = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
        keep = np.linalg.norm(face, axis=1) > 1e-10
        t, face = t[keep], face[keep]
        back = (face * n[t].sum(1)).sum(1) < 0
        t[back] = t[back][:, [0, 2, 1]]
        used, inv = np.unique(t, return_inverse=True)
        return p[used], n[used], uv[used], c[used], inv.reshape(-1, 3)


def tilt(a, b):
    ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
    return np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]]) @ np.array([[cb, -sb, 0], [sb, cb, 0], [0, 0, 1]])


def ball():
    """A ball of 80 faces."""
    g = (1 + 5 ** 0.5) / 2
    p = [(-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1)]
    t = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    p, mid, out = [np.array(q, float) for q in p], {}, []

    def half(a, b):
        k = (min(a, b), max(a, b))
        if k not in mid:
            p.append((p[a] + p[b]) / 2)
            mid[k] = len(p) - 1
        return mid[k]
    for a, b, c in t:
        d, e, f = half(a, b), half(b, c), half(c, a)
        out += [(a, d, f), (d, b, e), (f, e, c), (d, e, f)]
    return unit(np.array(p)), np.array(out)


def thin_out(arrays, want):
    """Fewer triangles, taken from where they do least; the shading of the full skin is laid back on afterwards."""
    p, n, uv, c, t = arrays
    if len(t) <= want:
        return arrays
    me = bpy.data.meshes.new("wood")
    me.from_pydata(p.tolist(), [], t.tolist())
    layer = me.uv_layers.new(name="uv")
    corner = np.empty(len(me.loops), int)
    me.loops.foreach_get("vertex_index", corner)
    layer.data.foreach_set("uv", uv[corner].astype(np.float32).ravel())
    ob = bpy.data.objects.new("wood", me)
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new("less", "DECIMATE")
    mod.ratio = want / len(t)
    mod.use_collapse_triangulate = True
    done = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    done.calc_loop_triangles()
    q = np.empty(len(done.vertices) * 3)
    done.vertices.foreach_get("co", q)
    tri = np.empty(len(done.loop_triangles) * 3, int)
    done.loop_triangles.foreach_get("loops", tri)
    vert = np.empty(len(done.loops), int)
    done.loops.foreach_get("vertex_index", vert)
    w = np.empty(len(done.loops) * 2)
    done.uv_layers[0].data.foreach_get("uv", w)
    q, w, tri = q.reshape(-1, 3), w.reshape(-1, 2), tri.reshape(-1, 3)
    uv2 = np.zeros((len(q), 2))
    uv2[vert] = w                          # every seam was already two rows of corners
    tree = BVHTree.FromPolygons(p.tolist(), t.tolist(), all_triangles=True)
    n2, c2 = np.zeros((len(q), 3)), np.zeros((len(q), 4))
    for i, at in enumerate(q):
        hit, _, face, _ = tree.find_nearest(Vector(at))
        a, b, d = p[t[face]]
        h = np.array(hit)
        whole = np.linalg.norm(np.cross(b - a, d - a)) + 1e-15
        k = np.array([np.linalg.norm(np.cross(b - h, d - h)), np.linalg.norm(np.cross(d - h, a - h)), np.linalg.norm(np.cross(a - h, b - h))]) / whole
        k /= k.sum()
        n2[i], c2[i] = k @ n[t[face]], k @ c[t[face]]
    bpy.data.objects.remove(ob)
    return q, unit(n2), uv2, c2, vert[tri]


def write_glb(path, meshes):
    blob, views, acc, out, nodes, mats = b"", [], [], [], [], []

    def put(a, kind, comp, target, bounds=False, norm=False):
        nonlocal blob
        raw = a.tobytes()
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(raw), "target": target})
        blob += raw + b"\0" * (-len(raw) % 4)
        e = {"bufferView": len(views) - 1, "componentType": comp, "count": len(a) if kind != "SCALAR" else a.size, "type": kind}
        if bounds:
            e["min"], e["max"] = a.min(0).tolist(), a.max(0).tolist()
        if norm:
            e["normalized"] = True
        acc.append(e)
        return len(acc) - 1

    for name, mat, (p, n, uv, c, t) in meshes:
        if mat not in mats:
            mats.append(mat)
        prim = {"attributes": {"POSITION": put(p.astype("<f4"), "VEC3", 5126, 34962, True), "NORMAL": put(n.astype("<f4"), "VEC3", 5126, 34962),
            "TEXCOORD_0": put(uv.astype("<f4"), "VEC2", 5126, 34962), "COLOR_0": put((np.clip(c, 0, 1) * 255 + 0.5).astype(np.uint8), "VEC4", 5121, 34962, False, True)},
            "material": mats.index(mat), "mode": 0 if t is None else 4}
        if t is not None:
            prim["indices"] = put(t.astype("<u4").reshape(-1), "SCALAR", 5125, 34963)
        out.append({"name": name, "primitives": [prim]})
        nodes.append({"name": name, "mesh": len(out) - 1})
    doc = json.dumps({"asset": {"version": "2.0", "generator": "roots.py"}, "scene": 0, "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes,
        "meshes": out, "materials": [{"name": m} for m in mats], "accessors": acc, "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}).encode()
    doc += b" " * (-len(doc) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(doc) + len(blob)) + struct.pack("<II", len(doc), 0x4E4F534A) + doc + struct.pack("<II", len(blob), 0x004E4942) + blob)
    print("wrote", os.path.basename(path), len(blob) // 1024, "KB")


# ---------------------------------------------------------------- air and moss

def weather(cluster, meshes, puffy):
    """How open each spot is to the air, and from that where moss sits: on top, in the lee, near the wall."""
    ps, ts, k = [], [], 0
    base = meshes[0].arrays()
    ps.append(base[0])
    ts.append(base[4])
    k = len(base[0])
    g = cluster.g
    xs, zs = np.arange(g.x0, g.x0 + g.nx * g.CELL, 0.012), np.arange(g.z0, g.z0 + g.nz * g.CELL, 0.012)
    gx, gz = np.meshgrid(xs, zs, indexing="ij")
    idx = np.arange(gx.size).reshape(gx.shape) + k
    ps.append(np.column_stack([gx.ravel(), g.at(g.top, gx.ravel(), gz.ravel()), gz.ravel()]))
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    ts += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
    tree = BVHTree.FromPolygons(np.concatenate(ps).tolist(), np.concatenate(ts).tolist(), all_triangles=True)
    rays = []
    for i in range(20):
        z = 1 - (i + 0.5) / 20
        a = i * 2.39996
        rays.append((math.sqrt(1 - z * z) * math.cos(a), z, math.sqrt(1 - z * z) * math.sin(a)))
    rays = np.array(rays)
    for m in meshes:
        for p, n, c in zip(m.p, m.n, m.c):
            up = unit(n * 0.8 + [0, 0.35, 0])
            side = unit(np.cross(up, [0.31, 0.2, 0.93]))
            third = np.cross(up, side)
            o = p + n * 0.0015
            openness = np.empty(len(p))
            for i in range(len(p)):
                way = side[i] * rays[:, :1] + third[i] * rays[:, 2:] + up[i] * rays[:, 1:2]
                v = Vector(o[i])
                shut = 0.0
                for d in way:
                    hit = tree.ray_cast(v, Vector(d), 0.14)
                    if hit[0] is not None:
                        shut += 1 - hit[3] / 0.14 * 0.7
                openness[i] = 1 - shut / len(way)
            c[:, 3] = openness
            near = smooth(0.62, 0.10, off_wall(p[:, 0], p[:, 2]))
            patch = 0.5 + 0.5 * n3(p[:, 0] / 0.09, p[:, 1] / 0.09, p[:, 2] / 0.09, 40) + 0.35 * n3(p[:, 0] / 0.03, p[:, 1] / 0.03, p[:, 2] / 0.03, 41)
            c[:, 1] = np.clip(near * 0.75 + 0.30 * patch + 0.22 * n[:, 1] - 0.35 * smooth(0.75, 1.0, openness) * (1 - near) - 0.42, 0, 1)
            if m in puffy:                                           # moss has a thickness
                p += n * (0.0032 * smooth(0.42, 0.75, c[:, 1]) * (0.8 + 0.6 * n3(p[:, 0] / 0.012, p[:, 1] / 0.012, p[:, 2] / 0.012, 42)))[:, None]


# ---------------------------------------------------------------- where they stand

def off(c, q, u, heading, r, length, goal=None, forks=3, **more):
    """A root that leaves `q` at `u` of the way along it."""
    i = int(u * (len(q.xz) - 1))
    return c.grow(q.xz[i][0], q.xz[i][1], heading, r, length, forks, q, q.s[i], None, goal, **more)


def n6(c):
    crown = c.grow(5.775, 4.715, 1.15, 0.056, 0.30, 0, lift=(0.052, 0.20), end=0.042, kink=0.2)
    off(c, crown, 0.97, 0.90, 0.044, 1.55, 0.80, end=0.0016)                 # the long one, out over the tiles
    off(c, crown, 0.93, 2.05, 0.034, 1.05, 1.95, end=0.0014)                 # down into the wet hollow
    off(c, crown, 0.55, 2.75, 0.031, 1.00, 2.80, end=0.0014)                 # along the wall
    east = c.grow(6.205, 4.715, 1.35, 0.040, 0.22, 0, lift=(0.050, 0.18), end=0.030, kink=0.2)
    off(c, east, 0.95, 0.55, 0.030, 0.85, 0.75, end=0.0012)
    off(c, east, 0.90, 1.75, 0.026, 1.05, 1.45, end=0.0012)
    c.grow(5.50, 4.735, 1.50, 0.015, 0.75, 2, goal=1.75, lift=(0.004, 0.10))    # lesser ones, straight out of the soil
    c.grow(6.02, 4.880, 1.70, 0.017, 0.80, 2, goal=1.55, lift=(0.010, 0.10))
    c.grow(5.18, 4.730, 0.90, 0.011, 0.55, 2, goal=1.30, lift=(0.002, 0.10))


def s6(c):
    west = c.grow(5.770, 7.885, 1.25, 0.050, 0.26, 0, lift=(0.062, 0.20), end=0.040, kink=0.2)
    off(c, west, 0.96, 1.85, 0.041, 1.45, 1.95, end=0.0015)                  # out to the middle, bending back on itself
    off(c, west, 0.60, 2.70, 0.030, 1.10, 2.55, end=0.0013)
    east = c.grow(6.235, 7.885, 1.60, 0.052, 0.28, 0, lift=(0.066, 0.20), end=0.040, kink=0.2)
    off(c, east, 0.97, 1.10, 0.038, 1.10, 1.25, end=0.0014)                  # into the hollow on this side
    off(c, east, 0.93, 2.10, 0.027, 1.15, 1.60, end=0.0012)                  # across in front of the pillar
    off(c, east, 0.60, 0.45, 0.026, 0.75, 0.55, end=0.0012)
    c.grow(5.45, 7.865, 1.40, 0.016, 0.80, 2, goal=1.55, lift=(0.004, 0.10))
    c.grow(5.98, 7.720, 1.45, 0.014, 0.70, 2, goal=1.35, lift=(0.008, 0.10))
    c.grow(5.15, 7.870, 1.70, 0.010, 0.50, 2, goal=1.40, lift=(0.002, 0.10))


def n1(c):
    foot = c.grow(1.795, 4.715, 1.20, 0.030, 0.16, 0, lift=(0.026, 0.14), end=0.024, kink=0.2)
    off(c, foot, 0.95, 0.70, 0.024, 0.95, 0.85, forks=2, end=0.0012)
    off(c, foot, 0.80, 1.90, 0.016, 0.70, 1.70, forks=2, end=0.0010)
    c.grow(1.40, 4.735, 1.80, 0.010, 0.50, 1, goal=1.55, lift=(0.002, 0.10))


def s1(c):
    c.grow(1.810, 7.880, 1.00, 0.021, 0.90, 2, goal=0.75, lift=(0.018, 0.12))
    c.grow(1.62, 7.725, 1.90, 0.012, 0.60, 2, goal=1.60, lift=(0.004, 0.10))


def n10(c):
    foot = c.grow(9.800, 4.715, 1.60, 0.036, 0.18, 0, lift=(0.034, 0.15), end=0.029, kink=0.2)
    off(c, foot, 0.95, 1.25, 0.028, 1.10, 1.10, forks=3, end=0.0012)
    off(c, foot, 0.75, 2.15, 0.017, 0.60, 1.90, forks=2, end=0.0010)
    c.grow(10.20, 4.725, 0.90, 0.015, 0.65, 2, goal=0.80, lift=(0.008, 0.10))


def s10(c):
    foot = c.grow(10.200, 7.885, 1.50, 0.034, 0.18, 0, lift=(0.032, 0.15), end=0.027, kink=0.2)
    off(c, foot, 0.95, 1.90, 0.026, 1.00, 1.95, forks=3, end=0.0012)
    off(c, foot, 0.75, 0.60, 0.018, 0.55, 0.85, forks=2, end=0.0010)
    c.grow(9.79, 7.875, 1.60, 0.012, 0.55, 2, goal=1.75, lift=(0.004, 0.10))


# what grows, which wall it comes from, the ground it may cover, its chance, triangles for the wood, threads, stones
PLACES = {"n6": (n6, 1, (4.5, 7.4, 4.62, 6.5), 11, 8300, 34, 6, 70), "s6": (s6, -1, (4.5, 7.4, 6.1, 7.98), 23, 8300, 34, 6, 70),
    "n1": (n1, 1, (1.0, 2.9, 4.62, 5.9), 31, 1700, 8, 2, 22), "s1": (s1, -1, (1.0, 2.9, 6.8, 7.98), 41, 1300, 7, 1, 18),
    "n10": (n10, 1, (9.2, 11.3, 4.62, 6.1), 53, 2000, 8, 3, 26), "s10": (s10, -1, (9.0, 11.1, 6.6, 7.98), 61, 1800, 8, 2, 24)}


def main():
    out = []
    for name, (plant, side, window, seed, budget, many, rocks, litter) in PLACES.items():
        if ONLY and name not in ONLY:
            continue
        c = Cluster(name, side, window, seed)
        plant(c)
        c.lay()
        near, far = c.wood(1.0), c.wood(0.5, 0.0045)
        hair, mud, stones = c.hairs(many), c.mud(), c.stones(rocks)
        keep = mud.c[0].copy()
        weather(c, [near, far, hair, mud, stones], [near, far])
        mud.c[0][:, :3] = keep[:, :3]
        a = near.arrays()
        full = len(a[4])
        a = thin_out(a, budget)
        out += [(name + "_near", "bark", a), (name + "_far", "bark", thin_out(far.arrays(), budget // 5)), (name + "_hair", "bark", hair.arrays()), (name + "_mud", "mud", mud.arrays())]
        out.append((name + "_leaves", "points", c.leaves(litter)))
        if stones.count:
            out.append((name + "_stones", "stones", stones.arrays()))
        for o in out:                                                # whatever it is, it stays under the height people may walk on
            if o[2][4] is not None:
                p = o[2][0]
                p[:, 1] = np.where(off_wall(p[:, 0], p[:, 2]) > CLEAR - 0.006, np.minimum(p[:, 1], LOW + 0.0004), p[:, 1])
        peak = max(q[:, 1][off_wall(q[:, 0], q[:, 2]) > CLEAR].max(initial=0) for q in (o[2][0] for o in out if o[0].startswith(name + "_") and o[2][4] is not None))
        print(name, "roots", len(c.roots), "skin", full, {o[0].split("_")[1]: len(o[2][4]) for o in out if o[0].startswith(name + "_") and o[2][4] is not None}, "highest %.3f" % a[0][:, 1].max(), "highest where people walk %.4f" % peak,
            "reach %.2f" % (np.abs(a[0][:, 2] - (NORTH if side > 0 else SOUTH)).max()))
    print("triangles", {k: sum(len(o[2][4]) for o in out if o[0].endswith(k)) for k in ("near", "far", "hair", "mud", "stones")})
    write_glb(os.path.join(OUT, "roots.glb"), out)


main()
