"""The joinery of the ground-floor corridor: casings and frames of its seven openings,
an old panelled door standing open into the exam room, one that has come off its top
hinge in the passage, and one that never opens (assets/models/own/corridor/doors.glb).

  blender -b --factory-startup -P tools/models/corridor_doors.py [-- --only exam]

Run corridor_doors_paint.py first: loose flakes are set where that map says the paint
ends. Everything is worked out in the game's own metres (Y up) and turned for Blender
on the way out, so numbers here are numbers in src/world/building.gd.

What each vertex tells the paint (src/shaders/hero_wood.gdshader):
  colour r  how much of the paint is gone (0 none, 0.36 as scanned, 1 all)
         g  dirt that nobody could reach     b  damp: green, rot
         a  rust that ran from a nail or a hinge
  uv        metres along the grain and across it, on the shared board (four planks, 128 mm each)
  uv2       x a tone for each board, y 0 = casing, 1 = door
and the iron (hero_iron.gdshader): colour r brass, g polish where hands went, b moss.
"""
import math
import os
import struct
import sys
import zlib

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ONLY = ARGS[ARGS.index("--only") + 1] if "--only" in ARGS else ""
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "models", "own", "corridor")
# The building (docs: swarm sheet of 22 December). Every opening is the same size.
NORTH, SOUTH = 4.7, 7.9           # the corridor's own faces of its long walls
WALL = 0.2                        # thickness of both
W, H = 1.10, 2.10                 # an opening
AT = {"exam": 3.5, "stairs": 6.6, "passage": 8.5, "store": 12.5, "lobby": 3.5, "blind": 6.6, "kitchen": 11.0}     # where each begins, x

RNG = np.random.default_rng(1974)
ROUND = False                    # eased corners get a middle facet too (close-ups)
PLANK = np.array([1.024, 0.512])
WOOD, IRON = 0, 1
LOOK = [0.0, 0.0, 0.35, 0.0]      # what the iron being made looks like: brass, polish, moss
UP = np.array([0.0, 1.0, 0.0])
X = np.array([1.0, 0.0, 0.0])
Z = np.array([0.0, 0.0, 1.0])


def step(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def wander(x, seed, size):
    """Smooth random line, -1..1, with bends about `size` metres apart."""
    x = np.asarray(x, float) / size + seed * 17.31
    i = np.floor(x)
    f = x - i
    f = f * f * (3 - 2 * f)

    def h(n):
        return np.modf(np.abs(np.sin(n * 127.1 + seed * 311.7) * 43758.5453))[0] * 2 - 1
    return h(i) * (1 - f) + h(i + 1) * f


def lost(raw):
    """How much paint has gone, from how hard a place has had it. Old oil paint does not thin out: it holds as
    one coat, or it lets go in flakes (0.36: just as in the scan), or, where water stood, it has gone for good."""
    return 0.015 + 0.345 * step(0.17, 0.29, raw) + 0.62 * step(0.5, 0.95, raw)


def hold_map():
    """The alpha of wood_albedo.png (written with the Up filter only)."""
    data = open(os.path.join(OUT, "wood_albedo.png"), "rb").read()
    at, idat = 8, b""
    while at < len(data):
        n, tag = struct.unpack(">I4s", data[at:at + 8])
        if tag == b"IHDR":
            w, h = struct.unpack(">II", data[at + 8:at + 16])
        if tag == b"IDAT":
            idat += data[at + 8:at + 8 + n]
        at += 12 + n
    raw = np.frombuffer(zlib.decompress(idat), np.uint8).reshape(h, 1 + w * 4)[:, 4::4]
    return np.cumsum(raw, axis=0, dtype=np.uint8).astype(np.float32) / 255


HOLD = hold_map()


def hold_at(uv):
    h, w = HOLD.shape
    return HOLD[(np.floor(uv[..., 1] * h).astype(int)) % h, (np.floor(uv[..., 0] * w).astype(int)) % w]


class Part:
    """One mesh in the making: grids and polygons with what the shader wants to know."""

    def __init__(self, name):
        self.name = name
        self.v, self.uv, self.uv2, self.col, self.lean = [], [], [], [], []
        self.f, self.mat = [], []
        self.n = 0

    def add(self, p, uv, col, uv2, faces, mat, xf=None, lean=None):
        """`lean`: what thin things (flakes) take half their light from: the board they hang on, which lights their backs."""
        p, uv, col = np.asarray(p, float).reshape(-1, 3), np.asarray(uv, float).reshape(-1, 2), np.asarray(col, float).reshape(-1, 4)
        used = np.unique(np.concatenate([np.asarray(f) for f in faces]))
        if len(used) < len(p):
            to = np.full(len(p), -1)
            to[used] = np.arange(len(used))
            p, uv, col = p[used], uv[used], col[used]
            faces = [to[np.asarray(f)].tolist() for f in faces]
        if xf is not None:
            p = p @ xf[0].T + xf[1]
        self.v.append(p)
        self.lean.append(np.broadcast_to(np.zeros(3) if lean is None else np.asarray(lean, float), (len(p), 3)))
        self.uv.append(np.asarray(uv, float).reshape(-1, 2))
        self.col.append(np.clip(np.asarray(col, float).reshape(-1, 4), 0, 1))
        self.uv2.append(np.broadcast_to(np.asarray(uv2, float), (len(p), 2)))
        for f in faces:
            self.f.append([i + self.n for i in f])
            self.mat.append(mat)
        self.n += len(p)

    def tally(self, what):
        """With --count: what the last thing added cost."""
        now = self.tris()
        if "--count" in ARGS:
            print("   %-10s %-14s %5d" % (self.name, what, now - getattr(self, "_was", 0)))
        self._was = now

    def tris(self):
        return sum(len(f) - 2 for f in self.f)

    def build(self):
        me = bpy.data.meshes.new(self.name)
        p = np.concatenate(self.v)
        q = np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1)            # the glTF exporter turns this back
        me.from_pydata(q.tolist(), [], self.f)
        me.polygons.foreach_set("material_index", self.mat)
        loops = np.empty(len(me.loops), np.int64)
        me.loops.foreach_get("vertex_index", loops)
        for name, src in (("UVMap", self.uv), ("Data", self.uv2)):
            a = np.concatenate(src)[loops].copy()
            a[:, 1] = 1 - a[:, 1]                                 # and this
            me.uv_layers.new(name=name).data.foreach_set("uv", a.ravel().astype(np.float32))
        layer = me.color_attributes.new("Wear", "FLOAT_COLOR", "CORNER")
        layer.data.foreach_set("color", np.concatenate(self.col)[loops].ravel().astype(np.float32))
        me.color_attributes.active_color = layer
        me.color_attributes.render_color_index = 0
        for m in MATS:
            me.materials.append(m)
        nor = self.normals(q, me, loops)
        lean = np.concatenate(self.lean)[loops]
        nor = nor * np.where(np.abs(lean).sum(1, keepdims=True) > 0, 0.45, 1.0) + 0.55 * np.stack([lean[:, 0], -lean[:, 2], lean[:, 1]], 1)
        me.normals_split_custom_set((nor / np.maximum(np.linalg.norm(nor, axis=1, keepdims=True), 1e-9)).tolist())
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

    def normals(self, q, me, loops):
        """Rounded where edges are eased, yet flat boards stay flat: big faces outvote small ones."""
        key = np.round(q * 20000).astype(np.int64)
        _, weld = np.unique(key, axis=0, return_inverse=True)
        weld = weld.ravel()[loops]
        nf = len(me.polygons)
        fn = np.empty(nf * 3, np.float32)
        me.polygons.foreach_get("normal", fn)
        fn = fn.reshape(-1, 3)
        area = np.empty(nf, np.float32)
        me.polygons.foreach_get("area", area)
        size = np.empty(nf, np.int64)
        me.polygons.foreach_get("loop_total", size)
        face = np.repeat(np.arange(nf), size)
        order = np.argsort(weld, kind="stable")
        starts = np.flatnonzero(np.r_[True, np.diff(weld[order]) > 0, True])
        out = np.empty((len(loops), 3), np.float32)
        for a, b in zip(starts[:-1], starts[1:]):
            li = order[a:b]
            fs = face[li]
            n = fn[fs]
            near = (n @ n.T) > 0.62
            got = (near * area[fs][None, :]) @ n + n * 1e-9
            void = np.linalg.norm(got, axis=1) < 1e-8
            if void.any():                                         # a sliver without a face of its own borrows
                all_ = (area[fs][:, None] * n).sum(0)
                got[void] = all_ if np.linalg.norm(all_) > 1e-12 else (0.0, 0.0, 1.0)
            out[li] = got
        return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-20)


def axes(along, across, out, origin=(0, 0, 0)):
    """Local (along, across, out) metres -> the building."""
    return np.stack([along, across, out], 1).astype(float), np.asarray(origin, float)


def rot(axis, angle):
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    k = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + math.sin(angle) * k + (1 - math.cos(angle)) * k @ k


# ---------------------------------------------------------------- a board

def ease(pts, r=0.002):
    """A section with its named corners rounded. pts: (across, out, exposed, dirt[, sharp])."""
    out = []
    n = len(pts)
    for i, p in enumerate(pts):
        if len(p) > 4 or r <= 0:
            out.append(p[:4])
            continue
        a, c = np.array(pts[i - 1][:2]), np.array(pts[(i + 1) % n][:2])
        b = np.array(p[:2])
        da, dc = a - b, c - b
        la, lc = np.linalg.norm(da), np.linalg.norm(dc)
        if la < 1e-6 or lc < 1e-6 or p[2] < 0.35 or abs(np.dot(da, dc)) > 0.62 * la * lc:
            out.append(p[:4])
            continue
        k = min(r, la * 0.4, lc * 0.4)
        for q in ((b + da / la * k, b + (da / la + dc / lc) * k * 0.3, b + dc / lc * k) if ROUND else (b + da / la * k * 0.8, b + dc / lc * k * 0.8)):
            out.append((q[0], q[1], p[2], p[3]))
    return out


def crack(a, out, wide=0.0006):
    """Three points of a section where the wood can split; `a` is where across the face."""
    return [(a - wide, out, 0.12, 0.0, "c-"), (a, out, 0.12, 0.0, "c0"), (a + wide, out, 0.12, 0.0, "c+")]


def thin(P, extra, tol):
    """Which stations each column of a sweep needs, so that a straight line between them is never out by
    more than `tol` metres, nor the paint by more than the eye would see."""
    sig = np.concatenate([P[..., 1:] / tol, extra / (np.array([0.085, 0.3, 0.2, 0.15]) * (0.5 + 0.5 * tol / 0.0006))], -1)
    out = []
    for j in range(P.shape[1]):
        l, y = P[:, j, 0], sig[:, j]
        keep, todo = {0, len(l) - 1}, [(0, len(l) - 1)]
        while todo:
            i0, i1 = todo.pop()
            if i1 - i0 < 2:
                continue
            f = ((l[i0 + 1:i1] - l[i0]) / max(l[i1] - l[i0], 1e-9))[:, None]
            gap = np.abs(y[i0] * (1 - f) + y[i1] * f - y[i0 + 1:i1]).max(1)
            k = int(gap.argmax())
            if gap[k] > 1:
                k += i0 + 1
                keep.add(k)
                todo += [(i0, k), (k, i1)]
        out.append(sorted(keep))
    return out


def lace(left, right, l_left, l_right, c0, c1, w):
    """Triangles between two neighbouring columns that kept different stations."""
    i = j = 0
    out = []
    while i < len(left) - 1 or j < len(right) - 1:
        if j == len(right) - 1 or (i < len(left) - 1 and l_left[left[i + 1]] <= l_right[right[j + 1]]):
            out.append([left[i] * w + c0, right[j] * w + c1, left[i + 1] * w + c0])
            i += 1
        else:
            out.append([left[i] * w + c0, right[j] * w + c1, right[j + 1] * w + c1])
            j += 1
    return out


def board(part, xf, sec, l0, l1, *, gap=0.055, seed=0, base=0.11, patch=0.08, foot=0.0, coat=0.0, r=0.002,
          bend=None, splits=(), chips=0, raw=False, caps=(True, True), exposure=0.25, dirt=0.0, nails=(),
          damp=0.0, tol=0.0006, hidden=-0.004, sores=(), rot_=0.0):
    """Sweep a section along the grain. `l0`, `l1`: where it starts and ends, numbers or functions of
    `across` (a mitre). `splits`: (index of crack, from, to, width, depth). `bend(l, a)` -> (across, out) shift.
    Returns what is needed to set nails and flakes on it."""
    rng = np.random.default_rng(seed + 1000)
    tags = []
    pts = []
    # Cracks that never open need no points.
    used, n, slim = {q[0] for q in splits}, -1, []
    for q in sec:
        if len(q) > 4 and q[4][0] == "c":
            n += q[4] == "c-"
            if n not in used:
                continue
        slim.append(q)
    sec = slim
    splits = [(sorted(used).index(q[0]),) + tuple(q[1:]) for q in splits]
    src = ease(sec, r) if not any(len(p) > 4 for p in sec) else None
    if src is None:
        # Round the plain corners, keep the crack points as they are.
        src = []
        n = len(sec)
        for i, p in enumerate(sec):
            if len(p) > 4:
                src.append(p)
            else:
                prv, nxt = sec[i - 1], sec[(i + 1) % n]
                src += [q for q in ease([prv[:4] + ("k",), p, nxt[:4] + ("k",)], r)[1:-1]]
    for p in src:
        pts.append(p[:4])
        tags.append(p[4] if len(p) > 4 else "")
    pts = np.array([[float(c) for c in p] for p in pts])
    a, b, e, d = pts.T
    m = len(a)
    f0 = l0 if callable(l0) else (lambda q, v=l0: np.full_like(q, v))
    f1 = l1 if callable(l1) else (lambda q, v=l1: np.full_like(q, v))
    lo, hi = float(np.min(f0(a))), float(np.max(f1(a)))
    length = hi - lo

    # Stations: closer together where something happened to the wood.
    at = list(np.linspace(0, 1, max(2, int(round(length / gap)) + 1)))
    bites = []
    for _ in range(chips):
        c = rng.uniform(0.02, 0.98)
        w = rng.uniform(0.006, 0.035) / length
        bites.append((c, w, rng.uniform(0.0015, 0.0055), rng.integers(0, 2)))
        at += [c - w, c - w * 0.45, c + w * 0.3, c + w]
    for s in splits:
        for q in (s[1], s[2]):
            at += [(q - lo) / length]
    for q in sores:
        at += [(q[0] - lo) / length + o * q[2] / length for o in (-4.5, -2.8, -2.1, -1.7, -1.4, -1.2, -1.0, -0.85, -0.7, 0.0, 0.7, 0.85, 1.0, 1.15, 1.35, 1.6)]
        if tol < 0.00115:
            at += list((q[0] - lo + q[2] * rng.uniform(-1.5, 1.4, 26)) / length)
    for q in nails:
        at += [(q - lo) / length + o / length for o in (0.004, -0.006, -0.05, -0.12)]
    at = np.unique(np.round(np.clip(at, 0, 1), 5))
    keep = [0]
    for i in range(1, len(at)):
        if at[i] - at[keep[-1]] > 0.0035 / length:
            keep.append(i)
    if keep[-1] != len(at) - 1:
        keep[-1] = len(at) - 1
    at = at[keep]
    ns = len(at)

    A = np.broadcast_to(a, (ns, m)).copy()
    B = np.broadcast_to(b, (ns, m)).copy()
    L = f0(a)[None, :] + at[:, None] * (f1(a) - f0(a))[None, :]
    E = np.broadcast_to(e, (ns, m)).copy()
    D = np.broadcast_to(d, (ns, m)) + dirt
    if rot_:
        gone = rot_ * np.clip(0.25 + 0.7 * wander(a, seed + 31, 0.034) + 0.16 * wander(a, seed + 32, 0.008), 0, 1.3)
        L = L + gone[None, :] * (1 - step(0.0, 0.16, L - lo))
        D = D + 0.8 * (1 - step(0.0, 0.05 + rot_, L - lo + 0.02 * wander(a, seed + 33, 0.02)[None, :]))
        E = E + 1.1 * (1 - step(0.0, 0.17, L - lo + 0.04 * wander(a, seed + 34, 0.012)[None, :]))
    mid = (a.min() + a.max()) / 2
    girth = np.concatenate([[0], np.cumsum(np.hypot(np.diff(a), np.diff(b)))])
    top = b > (b.max() - 0.004)

    # Splits: the fibres part, the lips move aside and curl up a little.
    cracks = [i for i, t in enumerate(tags) if t == "c0"]
    opened = np.zeros((ns, m))
    for which, s0, s1, w, deep in splits:
        if which >= len(cracks):
            continue
        c = cracks[which]
        lc = L[:, c]
        inside = step(s0, s0 + (s1 - s0) * 0.12 + 1e-5, lc) * (1 - step(s0 + (s1 - s0) * 0.55, s1, lc)) if s0 > lo + 0.01 else (1 - step(s0 + (s1 - s0) * 0.35, s1, lc))
        inside = inside * (0.8 + 0.3 * wander(lc, seed + which, 0.03))
        A[:, :c] -= (inside * w * 0.5)[:, None] * (a[:c] > a[c] - 0.05)[None, :]
        A[:, c + 1:] += (inside * w * 0.5)[:, None] * (a[c + 1:] < a[c] + 0.05)[None, :]
        B[:, c] -= inside * deep
        B[:, c - 1] += inside * w * 0.35
        B[:, c + 1] += inside * w * 0.2
        opened[:, c] = np.maximum(opened[:, c], inside)
        E[:, c - 1:c + 2] += 0.4 * inside[:, None]
    D[opened > 0.05] = 1.0

    # Chips knocked out of the two front corners.
    for c, w, deep, side in bites:
        k = np.exp(-((at - c) / (w * 0.55)) ** 2) * (np.abs(at - c) < w * 1.05)
        corner = np.abs(a - (a[top].min() if side else a[top].max()))
        c2 = np.exp(-(corner / 0.006) ** 2) * (b > b.max() - 0.014)
        push = k[:, None] * c2[None, :] * deep
        A += push * (1 if side else -1)
        B -= push * 0.8
        E += (k[:, None] * np.exp(-(corner / 0.016) ** 2)[None, :] * top[None, :]) * 0.9

    # Under old iron it has rotted into splinters.
    for sl, sa, rl, ra, k in sores:
        eat = k * np.exp(-((L - sl) / (rl * 1.1)) ** 2 - ((A - sa) / (ra * 1.2)) ** 2) * top
        comb = 0.5 + 0.5 * wander(A, seed + 22, 0.0042) + 0.55 * wander(L + 0.7 * wander(A, seed + 24, 0.004) * 0.05, seed + 23, 0.026)
        comb = np.clip(np.round(np.clip(comb, 0, 1.2) * 3) / 3, 0, 1)
        B -= eat * comb * 0.0125
        D = np.maximum(D, eat * comb * 0.6 * (k > 0.4))

    # No board is straight after fifty years.
    B = B + 0.0012 * wander(L, seed + 3, 0.7) * (b > 0.002) + 0.0009 * ((A - mid) / max(np.ptp(a) / 2, 1e-3)) ** 2 * top
    A = A + 0.0011 * wander(L, seed + 4, 0.6)
    if foot:
        swell = foot * (1 - step(0.0, 0.22, L)) * (1 + 0.4 * wander(L, seed + 9, 0.05))
        B = B + swell * top
        A = A + swell * 0.7 * (A - mid) / max(np.ptp(a) / 2, 1e-3)
    if rot_:
        # Soft wood goes in cubes and strings: the foot is eaten back from its face as well.
        chew = np.clip(0.35 + 0.7 * wander(A + 0.3 * wander(L, seed + 36, 0.03) * 0.01, seed + 35, 0.013) + 0.6 * wander(L, seed + 37, 0.019), 0, 1.2)
        B = B - top * chew * rot_ * 0.16 * (1 - step(0.02, 2.4 * rot_ + 0.01, L - lo))
    if bend is not None:
        da, db = bend(L, A)
        A, B = A + da, B + db

    P = np.stack([L, A, B], -1)
    world = P.reshape(-1, 3) @ xf[0].T + xf[1]
    high = world[:, 1].reshape(ns, m)
    offset = rng.uniform(0, 1, 2)
    if np.ptp(a[top]) < 0.13:                                     # its face is one plank of the scan, not the joint of two
        offset[1] = rng.integers(0, 4) / 4 + ((0.128 - np.ptp(a[top])) * rng.random() - girth[np.flatnonzero(top)[0]]) / PLANK[1]
    uv = np.stack([L / PLANK[0] + offset[0], np.broadcast_to(girth / PLANK[1], (ns, m)) + offset[1]], -1)
    low = 1 - step(0.02, 0.75, high + 0.16 * wander(L, seed + 5, 0.2) + 0.1 * wander(A, seed + 6, 0.03))
    wear = base + exposure * E + patch * wander(L, seed + 7, 0.45) + 0.5 * patch * wander(L + A * 3, seed + 8, 0.12) + 0.3 * low - 0.1 * D
    for sl, sa, rl, ra, k in sores:
        wear += k * np.exp(-((L - sl) / rl) ** 2 - ((A - sa) / ra) ** 2) * (0.85 + 0.3 * wander(L, seed + 13, 0.03))
    wear = lost(wear + rng.normal(0, 0.03))
    if raw:
        wear[:] = 1.0
    wear = np.where(opened > 0.05, 1.0, wear)
    wet = np.clip(low * (0.75 + 0.35 * wander(L, seed + 11, 0.09)) + damp * (0.6 + 0.4 * wander(L, seed + 12, 0.3)), 0, 1)
    rust = np.zeros((ns, m))
    for q in nails:
        for col in nails[q] if isinstance(nails, dict) else ():
            drop = q - L
            rust += 0.8 * np.exp(-((A - col) / 0.007) ** 2) * step(-0.006, 0.0, drop) * np.exp(-np.maximum(drop, 0) / 0.055)
    for sl, sa, rl, ra, k in sores:
        wet = np.clip(wet + 0.75 * k * np.exp(-((L - sl) / (rl * 0.9)) ** 2 - ((A - sa) / (ra * 0.5)) ** 2), 0, 1)
        drop = sl - L
        rust += 1.5 * k * np.exp(-((A - sa) / (ra * 0.75)) ** 2) * step(-rl * 1.1, -rl * 0.2, drop) * np.exp(-np.maximum(drop - rl * 0.4, 0) / (rl * 1.9))
    col = np.stack([wear, np.clip(D, 0, 1), wet, np.clip(rust, 0, 1)], -1)
    tone = (rng.random(), coat)

    turn = np.linalg.det(xf[0]) * (1 if np.sum(a * np.roll(b, -1) - np.roll(a, -1) * b) > 0 else -1)
    # The last strip would run its texture all the way back: give it points of its own.
    w = m + 1
    P2 = np.concatenate([P, P[:, :1]], 1)
    uv2 = np.concatenate([uv, uv[:, -1:] + np.array([0, np.hypot(a[0] - a[-1], b[0] - b[-1]) / PLANK[1]])], 1)
    col2 = np.concatenate([col, col[:, :1]], 1)
    kept = thin(P2, col2, tol)
    flat3 = P2.reshape(-1, 3)
    faces = []
    for j in range(m):
        if b[j] < hidden and b[(j + 1) % m] < hidden:
            continue                                                  # against the wall, or out of sight
        faces += lace(kept[j], kept[j + 1], P2[:, j, 0], P2[:, j + 1, 0], j, j + 1, w)
    fa = np.array(faces)
    size = np.linalg.norm(np.cross(flat3[fa[:, 1]] - flat3[fa[:, 0]], flat3[fa[:, 2]] - flat3[fa[:, 0]]), axis=1)
    faces = fa[size > 2e-9].tolist()                              # pinched to nothing by a chip or a split
    if turn < 0:
        faces = [f[::-1] for f in faces]
    part.add(P2, uv2, col2, tone, faces, WOOD, xf)
    for side, on in zip((0, -1), caps):
        if not on:
            continue
        ring = P[side]
        if np.ptp(ring[:, 1]) < 1e-5 or np.ptp(ring[:, 2]) < 1e-5:
            continue
        tri = tessellate_polygon([[Vector((q[1], q[2], 0)) for q in ring]])
        cu = np.stack([ring[:, 2] / PLANK[0] * 0.2 + offset[0], ring[:, 1] / PLANK[1] + offset[1]], -1)
        cc = np.tile(np.array([0.9, 0.35, 0.0, 0.0]), (m, 1))
        cc[:, 2] = wet[side]
        want = -1 if side == 0 else 1
        fs = []
        for t in tri:
            u, v = ring[t[1]] - ring[t[0]], ring[t[2]] - ring[t[0]]
            g = (u[1] * v[2] - u[2] * v[1]) * np.linalg.det(xf[0])
            fs.append(list(t) if g * want > 0 else list(t)[::-1])
        part.add(ring, cu, cc, tone, fs, WOOD, xf)
    return {"part": part, "xf": xf, "a": a, "P": P, "uv": uv, "wear": wear, "tone": tone, "top": top, "at": at, "tags": tags}


def flakes(info, count, seed, lift=(0.003, 0.012), size=(0.026, 0.115), grid=(5, 3), thick=0.0011, near=None):
    """Paint that has let go along one side and curled off the board, at the edge of what is left."""
    rng = np.random.default_rng(seed)
    part, xf, P, uv, wear = info["part"], info["xf"], info["P"], info["uv"], info["wear"]
    done = 0
    cols = [j for j in range(len(info["a"]) - 1) if info["top"][j] and info["top"][j + 1] and abs(info["a"][j + 1] - info["a"][j]) > 0.008]
    if not cols:
        return
    for _ in range(count * 60):
        if done >= count:
            break
        i, j = rng.integers(0, len(P) - 1), cols[rng.integers(0, len(cols))]
        if near is not None and min(abs(P[i, j, 0] - y) for y in near) > 0.24:
            continue
        s, t = rng.random(2)

        def at(si, tj, grid):
            return (grid[i, j] * (1 - si) + grid[i + 1, j] * si) * (1 - tj) + (grid[i, j + 1] * (1 - si) + grid[i + 1, j + 1] * si) * tj
        span_l = abs(P[i + 1, j, 0] - P[i, j, 0])
        span_a = abs(P[i, j + 1, 1] - P[i, j, 1])
        w0 = at(s, t, wear)
        c = at(s, t, uv)
        side = 1 if rng.random() < 0.5 else -1
        here = hold_at(c)
        beyond = hold_at(c + np.array([0, side * 0.0022 / PLANK[1]]))
        if not (here > w0 and beyond < w0):
            continue
        hang = rng.random() < 0.5 and abs(xf[0][1, 0]) > 0.7       # a tongue: holds at its upper end, curls at the lower
        long_ = rng.uniform(*size)
        wide = min(rng.uniform(0.10, 0.22) * long_, 0.017)
        up = rng.uniform(*lift)
        p0 = at(s, t, P)
        grow = np.sign(info["a"][j + 1] - info["a"][j])
        if p0[0] - long_ < P[..., 0].min() + 0.004 or p0[0] + long_ / 2 > P[..., 0].max() - 0.004:
            continue
        n1, n2 = grid
        g1 = np.linspace(-0.5, 0.5, n1)
        g2 = np.linspace(0, 1, n2)
        taper = (1 - (0.1 if hang else 0.5) * np.abs(g1 * 2) ** 4) * rng.uniform(0.72, 1.18, n1)
        tilt = rng.uniform(-0.5, 0.5)
        q = np.zeros((n1, n2, 3))
        for x1 in range(n1):
            for x2 in range(n2):
                if hang:
                    down = 0.5 - g1[x1]                             # 0 where it holds, 1 at the tip
                    bow = 0.95 * down ** 1.6                         # it rolls outwards as it goes
                    q[x1, x2] = [p0[0] - long_ * (down * (1 - 0.16 * bow) + 0.02), p0[1] + side * grow * ((g2[x2] - 0.3) * wide * taper[x1]),
                                 p0[2] + 0.0006 + up * 2.2 * (1 - math.cos(bow)) + 0.0012 * down * abs(g2[x2] - 0.5) * 2]
                    continue
                reach = g2[x2] * wide * taper[x1]
                rise = up * (g2[x2] ** 1.7) * (1 + tilt * g1[x1] * 2)
                q[x1, x2] = [p0[0] + g1[x1] * long_, p0[1] + side * grow * (reach * (1 - 0.35 * g2[x2]) - 0.003), p0[2] + 0.0006 + rise]
        # Torn, not cut: the outline wanders, the ends run askew.
        q[0, :, 0] += (g2 - 0.5) * rng.uniform(-0.2, 0.2) * long_
        q[-1, :, 0] += (g2 - 0.5) * rng.uniform(-0.25, 0.25) * long_
        rag = 0.17 * wide
        for x1 in range(n1):
            q[x1, -1, 1] += rng.uniform(-rag, rag)
            if hang:
                q[x1, 0, 1] += rng.uniform(-rag, rag)
        q[0, :, 0] += rng.uniform(-0.1, 0.16, n2) * long_
        q[-1, :, 0] += rng.uniform(-0.05, 0.05, n2) * long_
        fuv = c + np.stack([(q[..., 0] - p0[0]) / PLANK[0], side * np.broadcast_to(g2 * wide, (n1, n2)) / PLANK[1]], -1)
        cc = np.zeros((n1, n2, 4))
        cc[..., 1] = 0.2 + 0.2 * (1 - g2)
        faces = []
        front = side * grow * np.linalg.det(xf[0])
        for x1 in range(n1 - 1):
            for x2 in range(n2 - 1):
                k = [x1 * n2 + x2, x1 * n2 + x2 + 1, (x1 + 1) * n2 + x2 + 1, (x1 + 1) * n2 + x2]
                faces.append(k if front < 0 else k[::-1])
        part.add(q, fuv, cc, info["tone"], faces, WOOD, xf, xf[0][:, 2])
        # Its back, a millimetre behind, and the broken edge between: old coats, seen end on.
        du = np.gradient(q, axis=0)
        dv = np.gradient(q, axis=1)
        nn = np.cross(du, dv)
        nn /= np.maximum(np.linalg.norm(nn, axis=-1, keepdims=True), 1e-9)
        nn *= np.where(nn[..., 2:] < 0, -1, 1) if not hang else np.sign(np.sum(nn[-1, :, 2]) or 1)
        under = q - nn * thick
        cc2 = cc.copy()
        cc2[..., 1] = 0.4
        part.add(under, fuv, cc2, info["tone"], [f[::-1] for f in faces], WOOD, xf, xf[0][:, 2])
        loop = [(0, x2) for x2 in range(n2)] + [(x1, n2 - 1) for x1 in range(1, n1)] + [(n1 - 1, x2) for x2 in range(n2 - 2, -1, -1)] + [(x1, 0) for x1 in range(n1 - 2, 0, -1)]
        rim = np.array([q[a_] for a_ in loop] + [under[a_] for a_ in loop])
        m = len(loop)
        edge = [[u, (u + 1) % m, m + (u + 1) % m, m + u] for u in range(m)]
        mid_ = rim.mean(0)
        e0 = edge[0]
        outward = np.cross(rim[e0[1]] - rim[e0[0]], rim[e0[2]] - rim[e0[0]]) @ (rim[e0[0]] - mid_) * np.linalg.det(xf[0])
        cc3 = np.zeros((2 * m, 4))
        cc3[:, 1] = 0.12
        part.add(rim, np.tile(np.array([fuv[a_] for a_ in loop]), (2, 1)), cc3, info["tone"], edge if outward > 0 else [f[::-1] for f in edge], WOOD, xf, xf[0][:, 2])
        done += 1


# ---------------------------------------------------------------- iron

def disc(part, xf, at, r, high, sides=8, dome=0.6, slot=False):
    """A nail or screw head: `at` = (along, across, out) of the face it sits on."""
    ang = np.linspace(0, 2 * np.pi, sides, endpoint=False) + RNG.uniform(0, 1)
    ring = np.stack([np.cos(ang), np.sin(ang)], 1)
    if sides < 7:
        p = np.r_[np.c_[ring * r, np.full(sides, -0.0004)], [[0, 0, high]]] + np.array(at)
        faces = [[i, (i + 1) % sides, sides] for i in range(sides)]
        part.add(p, np.zeros((len(p), 2)), np.tile(LOOK, (len(p), 1)), (0, 0), faces if np.linalg.det(xf[0]) > 0 else [f[::-1] for f in faces], IRON, xf)
        return
    if slot:
        # Two halves with the driver's slot between them.
        t = RNG.uniform(0, math.pi)
        turn = np.linalg.det(xf[0]) > 0
        c, d = np.array([math.cos(t), math.sin(t), 0]), np.array([-math.sin(t), math.cos(t), 0])
        dark = [LOOK[0], 0.0, 0.0, 1.0]
        q = np.array([-c - d * 0.24, c - d * 0.24, c + d * 0.24, -c + d * 0.24]) * r * 0.96 + np.array(at) + np.array([0, 0, high * 0.35])
        part.add(q, np.zeros((4, 2)), np.tile(dark, (4, 1)), (0, 0), [[0, 1, 2, 3] if turn else [3, 2, 1, 0]], IRON, xf)
        q = np.c_[ring * r * 1.17, np.full(sides, high * 0.12)] + np.array(at)
        part.add(q, np.zeros((sides, 2)), np.tile(dark, (sides, 1)), (0, 0), [list(range(sides)) if turn else list(range(sides))[::-1]], IRON, xf)
        for k in (0, math.pi):
            arc = np.linspace(0.21, math.pi - 0.21, 5) + t + k
            top = np.c_[np.cos(arc) * r * 0.93, np.sin(arc) * r * 0.93, np.full(5, high)]
            low = np.c_[np.cos(arc) * r, np.sin(arc) * r, np.zeros(5)]
            lip = np.c_[top[[0, -1], :2], np.zeros(2)]
            q = np.concatenate([top, low, lip]) + np.array(at)
            faces = [[0, 1, 2, 3, 4], [0, 4, 11, 10]] + [[i + 5, i + 6, i + 1, i] for i in range(4)]
            part.add(q, np.zeros((12, 2)), np.tile(LOOK, (12, 1)), (0, 0), faces if turn else [f[::-1] for f in faces], IRON, xf)
        return
    p = [np.c_[ring * r, np.zeros(sides)], np.c_[ring * r * 0.92, np.full(sides, high * dome)], [[0, 0, high]]]
    p = np.concatenate(p) + np.array(at)
    turn = np.linalg.det(xf[0]) > 0
    faces = []
    for i in range(sides):
        k = (i + 1) % sides
        faces += [[i, k, sides + k, sides + i], [sides + i, sides + k, 2 * sides]]
    faces = [f if turn else f[::-1] for f in faces]
    part.add(p, np.zeros((len(p), 2)), np.tile(LOOK, (len(p), 1)), (0, 0), faces, IRON, xf)


def rod(part, xf, p0, p1, r, sides=7, r1=None, caps=True):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    ax = (p1 - p0) / np.linalg.norm(p1 - p0)
    u = np.cross(ax, [0.31, 0.77, 0.55])
    u /= np.linalg.norm(u)
    v = np.cross(ax, u)
    ang = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    ring = np.cos(ang)[:, None] * u + np.sin(ang)[:, None] * v
    p = np.concatenate([p0 + ring * r, p1 + ring * (r if r1 is None else r1)])
    faces = [[i, (i + 1) % sides, sides + (i + 1) % sides, sides + i] for i in range(sides)]
    if caps:
        faces += [list(range(sides))[::-1], list(range(sides, 2 * sides))]
    if np.linalg.det(xf[0]) < 0:
        faces = [f[::-1] for f in faces]
    part.add(p, np.zeros((len(p), 2)), np.tile(LOOK, (len(p), 1)), (0, 0), faces, IRON, xf)


def plate(part, xf, lo, hi, bevel=0.0012, rotate=None):
    """A flat piece of iron with its upper edge filed off. Thin along `out`."""
    lo, hi = np.array(lo, float), np.array(hi, float)
    b = bevel
    base = [[lo[0], lo[1]], [hi[0], lo[1]], [hi[0], hi[1]], [lo[0], hi[1]]]
    inn = [[lo[0] + b, lo[1] + b], [hi[0] - b, lo[1] + b], [hi[0] - b, hi[1] - b], [lo[0] + b, hi[1] - b]]
    p = np.array([q + [lo[2]] for q in base] + [q + [hi[2] - b] for q in base] + [q + [hi[2]] for q in inn])
    if rotate is not None:
        c = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]])
        p = (p - c) @ rotate.T + c
    faces = [[3, 2, 1, 0]]
    for k in (0, 4):
        faces += [[k + i, k + (i + 1) % 4, k + 4 + (i + 1) % 4, k + 4 + i] for i in range(4)]
    faces.append([8, 9, 10, 11])
    if np.linalg.det(xf[0]) < 0:
        faces = [f[::-1] for f in faces]
    part.add(p, np.zeros((len(p), 2)), np.tile(LOOK, (len(p), 1)), (0, 0), faces, IRON, xf)


def rusted_plate(part, xf, lo, hi, seed, step_=0.009):
    """A plate that has lived: its outline eaten, its face blistered, thick with scale at the edges."""
    rng = np.random.default_rng(seed)
    lo, hi = np.array(lo, float), np.array(hi, float)
    size = hi - lo
    nx, ny = max(3, int(size[0] / step_)), max(3, int(size[1] / step_))
    x, y = np.linspace(0, 1, nx + 1), np.linspace(0, 1, ny + 1)
    X_, Y_ = np.meshgrid(x, y, indexing="ij")
    px, py = lo[0] + X_ * size[0], lo[1] + Y_ * size[1]
    rim = np.minimum.reduce([X_ * size[0], (1 - X_) * size[0], Y_ * size[1], (1 - Y_) * size[1]])
    on = rim < 1e-6
    bite = np.abs(rng.normal(0, 0.0006, X_.shape)) + 0.0012 * (rng.random(X_.shape) > 0.9)
    px += on * bite * np.where(X_ < 0.02, 1, np.where(X_ > 0.98, -1, 0)) + (~on) * rng.uniform(-0.001, 0.001, X_.shape)
    py += on * bite * np.where(Y_ < 0.02, 1, np.where(Y_ > 0.98, -1, 0)) + (~on) * rng.uniform(-0.001, 0.001, X_.shape)
    z = hi[2] + rng.uniform(-0.0003, 0.0003, X_.shape) + 0.0006 * (rng.random(X_.shape) > 0.86) * (~on) - 0.0005 * on
    top = np.stack([px, py, z], -1).reshape(-1, 3)
    w = ny + 1
    faces = [[i * w + j, (i + 1) * w + j, (i + 1) * w + j + 1, i * w + j + 1] for i in range(nx) for j in range(ny)]
    turn = np.linalg.det(xf[0]) > 0
    col = np.tile(LOOK, (len(top), 1))
    part.add(top, np.zeros((len(top), 2)), col, (0, 0), faces if turn else [f[::-1] for f in faces], IRON, xf)
    loop = [i * w for i in range(nx + 1)] + [nx * w + j for j in range(1, ny + 1)] + [i * w + ny for i in range(nx - 1, -1, -1)] + [j for j in range(ny - 1, 0, -1)]
    m = len(loop)
    ring = np.concatenate([top[loop], np.c_[top[loop][:, :2], np.full(m, lo[2])]])
    side = [[k, m + k, m + (k + 1) % m, (k + 1) % m] for k in range(m)]
    part.add(ring, np.zeros((2 * m, 2)), np.tile(LOOK, (2 * m, 1)), (0, 0), side if turn else [f[::-1] for f in side], IRON, xf)


def knuckles(part, xf, y, tall, a, out, r, seed, sides=10):
    """The barrel: five rings of different wear on one pin, a cap at each end."""
    rng = np.random.default_rng(seed)
    ang = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    turn = np.linalg.det(xf[0]) > 0
    for n in range(5):
        l0, l1 = y - tall / 2 + n * tall / 5 + 0.0005, y - tall / 2 + (n + 1) * tall / 5 - 0.0005
        rr = r * (1.0 + (0.05 if n % 2 else -0.02) + rng.uniform(-0.03, 0.03))
        prof = [(l0, 0.8), (l0 + 0.0012, 0.98), ((l0 + l1) / 2, 1.0), (l1 - 0.0012, 0.97), (l1, 0.8)]
        p = np.concatenate([np.c_[np.full(sides, l), a + np.cos(ang) * rr * k * (1 + rng.uniform(-0.05, 0.05, sides)), out + np.sin(ang) * rr * k * (1 + rng.uniform(-0.05, 0.05, sides))] for l, k in prof])
        faces = [[k * sides + i, k * sides + (i + 1) % sides, (k + 1) * sides + (i + 1) % sides, (k + 1) * sides + i] for k in range(4) for i in range(sides)]
        part.add(p, np.zeros((len(p), 2)), np.tile(LOOK, (len(p), 1)), (0, 0), faces if turn else [f[::-1] for f in faces], IRON, xf)
    for e in (-1, 1):
        lathe(part, (xf[0] @ np.array([[0, 0, e], [1, 0, 0], [0, e, 0]], float), xf[1] + xf[0] @ np.array([y + e * tall / 2, a, out])), (0, 0, 0),
              [(r * 0.75, -0.001), (r * 0.98, 0.0008), (r * 0.98, 0.0032), (r * 0.7, 0.0056), (r * 0.25, 0.0066)], sides)


def moss(part, xf, at, r, seed, tall=0.5):
    """One small cushion: a low lumpy dome. They only read as moss in crowds."""
    rng = np.random.default_rng(seed)
    n = 7
    ang = np.linspace(0, 2 * np.pi, n, endpoint=False) + rng.uniform(0, 1)
    p = []
    for k, z in ((1.0, 0.0), (0.68, 0.72)):
        w = 1 + rng.uniform(-0.3, 0.3, n)
        p.append(np.c_[np.cos(ang) * r * 1.25 * k * w, np.sin(ang) * r * k * w, z * r * tall * (1 + rng.uniform(-0.3, 0.3, n)) - (0.001 if z == 0 else 0)])
    p = np.concatenate(p + [np.array([[0, 0, r * tall]])]) + np.array(at)
    faces = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [[n + i, n + (i + 1) % n, 2 * n] for i in range(n)]
    if np.linalg.det(xf[0]) < 0:
        faces = [f[::-1] for f in faces]
    part.add(p, np.zeros((len(p), 2)), np.tile([0.0, 0.0, 1.0, 0.0], (len(p), 1)), (0, 0), faces, IRON, xf)


def moss_line(part, xf, l0, l1, a, out, r, count, seed, spread=0.004):
    """Crowds of it along a joint, thickest in two or three places."""
    rng = np.random.default_rng(seed)
    homes = rng.uniform(l0, l1, 3)
    for n in range(count):
        l = np.clip(homes[rng.integers(0, 3)] + rng.normal(0, (l1 - l0) * 0.11), l0, l1)
        away = rng.normal(0, spread)
        moss(part, xf, (l, a + away, out), r * rng.uniform(0.5, 1.2) / (1 + abs(away) / spread * 0.4), seed + n * 3)


def fallen(part, at, count, seed):
    """Flakes of the same paint on the floor under it, some on their backs."""
    rng = np.random.default_rng(seed)
    for _ in range(count):
        n = rng.integers(5, 8)
        long_, wide = rng.uniform(0.008, 0.026), rng.uniform(0.004, 0.011)
        ang = np.sort(rng.uniform(0, 2 * np.pi, n))
        w = rng.uniform(0.7, 1.15, n)
        q = np.c_[np.cos(ang) * long_ * w, np.sin(ang) * wide * w, 0.0015 + (np.sin(ang) * w) ** 2 * wide * 0.35]
        a = rng.uniform(0, np.pi)
        turn = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        q = q @ turn.T + np.array([rng.normal(0, 0.085), rng.normal(0, 0.05), 0.0])
        uv = q[:, :2] / PLANK + rng.random(2)
        cc = np.tile([0.0, rng.uniform(0.25, 0.6), 0.1, 0.0], (n, 1))
        frame = (np.stack([X, Z, UP], 1), np.array([at[0], 0.0, at[1]]))
        face = list(range(n))
        part.add(q, uv, cc, (rng.random(), 0.0), [face[::-1], ], WOOD, frame)


def nail_row(part, info_xf, spots, face, sprung=()):
    """Nail heads set a little under or over the face; `sprung` ones have drawn out on their shanks."""
    for i, (l, a) in enumerate(spots):
        out = RNG.uniform(-0.0002, 0.0007)
        if i in sprung:
            out = RNG.uniform(0.006, 0.013)
            rod(part, info_xf, (l, a, face - 0.004), (l + RNG.uniform(-0.002, 0.002), a, face + out), 0.0014, 5)
        disc(part, info_xf, (l, a, face + out), RNG.uniform(0.0032, 0.0041), 0.0011, 8 if i in sprung else 6)


# ---------------------------------------------------------------- casings

FLAT = 0.024                     # face of the casing, in front of the flat wall
BAND = 0.0305                    # and of the narrow bead round its outer edge
WIDE = 0.1425


def casing_section(cracks=True):
    s = [(0.008, -0.012, 0.0, 0.7), (0.008, FLAT, 0.8, 0.05), (0.021, FLAT, 0.12, 0.0)]
    for a in (0.041, 0.069, 0.098) if cracks else (0.069,):
        s += crack(a, FLAT)
    return s + [(0.121, FLAT, 0.1, 0.2), (0.1285, FLAT - 0.0004, 0.0, 0.9), (0.1285, -0.012, 0.0, 1.0)]


def band_section():
    return [(0.1290, -0.012, 0.0, 1.0), (0.1290, FLAT + 0.0015, 0.2, 0.7), (0.1320, BAND - 0.0008, 0.55, 0.1), (0.1365, BAND, 0.6, 0.0), (0.1410, BAND - 0.0022, 0.7, 0.0), (WIDE, FLAT - 0.002, 0.4, 0.0), (WIDE, -0.012, 0.1, 0.9)]


def casing(part, x0, x1, h, face, s, seed, fine=1.0, set_l=0.0, set_r=0.0, flake=(0, 0, 0), loose=None, hung=False, base=0.11, chips=8, wet=(0.0, 0.0, 0.0), tol=0.0006, moss_=0):
    """The boards round one face of an opening. s: +1 looks towards +Z. `set_*`: further back on that side.
    loose: which jamb ("l"/"r") has its outer strip sprung. hung: the head has let go at one end."""
    out = np.array([0, 0, float(s)])
    side = {"l": axes(UP, -X, out, (x0 - set_l, 0, face)), "r": axes(UP, X, out, (x1 + set_r, 0, face))}
    head = axes(X, UP, out, (0, h, face))
    x0, x1 = x0 - set_l, x1 + set_r
    infos = {}
    for n, key in enumerate("lr"):
        sd = seed + n * 40
        rows = [0.06 + RNG.uniform(0, 0.03), 0.34, 0.78, 1.21, 1.62, h - 0.09]
        spots = {l + RNG.uniform(-0.03, 0.03): (0.030, 0.106) for l in rows}
        lean = 0.004 * (1 if key == "l" else -1)
        g0, g1 = RNG.uniform(0.0004, 0.0012), RNG.uniform(0.006, 0.026)       # the mitre has opened, wider outside or in
        cut = (lambda a, g0=g0, g1=g1: h + a - g0 - g1 * np.maximum(a - 0.008, 0)) if n == 0 else (lambda a, g0=g0, g1=g1: h + a - g0 - g1 * np.maximum(WIDE - a, 0))
        foot = RNG.uniform(0.002, 0.004) if s > 0 or fine > 0.6 else 0.002
        splits = [(0, -1, RNG.uniform(0.16, 0.3), 0.0042, 0.012), (1, -1, RNG.uniform(0.09, 0.2), 0.0024, 0.009), (2, -1, RNG.uniform(0.2, 0.42), 0.0034, 0.012),
                  (1, h * 0.55, h * 0.55 + RNG.uniform(0.25, 0.5), 0.0014, 0.006), (0, h - 0.3, h - 0.02, 0.0016, 0.006)]
        info = board(part, side[key], casing_section(), -0.006, cut, gap=0.055 / fine, seed=sd, base=base, foot=foot, chips=int(chips * 1.2), tol=tol, caps=(False, True), rot_=RNG.uniform(0.06, 0.11) if fine > 0.7 else 0.02,
                     splits=splits, nails=spots, damp=wet[n], bend=lambda l, a, k=lean, q=sd: (k * step(0.5, 0.0, l) * 0.6, 0.0022 * (1 - step(0.0, 0.35, l)) + 0.0012 * wander(l, q + 2, 0.5)))
        heads = [(l, a) for l in spots for a in spots[l]]
        nail_row(part, side[key], heads, FLAT + 0.0008, sprung=(1, 6) if fine > 1 else (3,))
        part.tally("jamb board")
        flakes(info, flake[0], sd + 5, grid=(5, 3) if fine > 0.9 else (4, 3))
        part.tally("flakes")

        # The strip round the outside. Where its nails rusted through it has sprung off the wall.
        def spring(l, a, on=(loose == key)):
            k = (1 - step(0.02, 1.12, l)) if on else 0.0 * l
            return 0.012 * k, 0.026 * k ** 1.3 + 0.0012 * wander(l, 5, 0.4)
        info = board(part, side[key], band_section(), -0.004 if loose != key else 0.012, lambda a, c=cut: c(a) - 0.0004, gap=0.07 / fine, seed=sd + 11, base=base + 0.02, tol=tol, caps=(loose == key, True), rot_=RNG.uniform(0.04, 0.09) if fine > 0.7 else 0.02,
                     chips=chips, bend=spring, damp=wet[n], foot=0.002)
        pins = [(l + RNG.uniform(-0.04, 0.04), 0.1360) for l in (0.12, 0.55, 1.0, 1.45, h - 0.08)]
        for i, (l, a) in enumerate(pins):
            da, db = spring(np.array(l), a)
            disc(part, side[key], (l, a + float(da), BAND + float(db) - 0.0004), 0.0026, 0.0009, 6)
            if loose == key and i < 2:
                rod(part, side[key], (l, 0.1345, -0.004), (l + 0.004, 0.1360 + float(da), 0.01 + float(db)), 0.0014, 5)     # what is left of its nail
        part.tally("jamb strip")
        flakes(info, flake[1], sd + 15)
        part.tally("flakes")
        if moss_ and s * fine > 0.7:
            moss_line(part, axes(X * (1 if key == "r" else -1), out, UP, (x1 if key == "r" else x0, 0.0, face)), 0.0, WIDE + 0.02, 0.031, 0.0, 0.0085, moss_, sd + 90, 0.009)
            fallen(part, (x1 + 0.1 if key == "r" else x0 - 0.1, face + s * 0.12), moss_ // 2, sd + 95)
    for a0, a1 in ((None, None),):
        sd = seed + 80
        droop = hung
        xf = head
        if droop:
            # It hangs from the nails at its far end: down, and turned away from the wall.
            pivot = np.array([x1 + 0.02, h + 0.09, face])
            turn = rot(UP, s * 0.05) @ rot(Z, 0.105) @ rot(X, s * 0.10)
            R = turn @ head[0]
            xf = (R, turn @ (head[1] - pivot) + pivot + out * 0.006)
        g = RNG.uniform(0.0005, 0.002)
        start = (lambda a, q=g: x0 - a + q) if a0 is None else a0 + 0.002
        stop = (lambda a, q=g: x1 + a - q) if a1 is None else a1 - 0.0015
        lo, hi = (x0 if a0 is None else a0), (x1 if a1 is None else a1)
        spots = {l: (0.030, 0.105) for l in np.linspace(lo + 0.08, hi - 0.08, max(2, int((hi - lo) / 0.42) + 1))}
        info = board(part, xf, casing_section(fine > 1.2), start, stop, gap=0.055 / fine, seed=sd, base=base - 0.02, chips=chips, damp=wet[2], tol=tol,
                     splits=[(0, lo + (hi - lo) * 0.3, lo + (hi - lo) * 0.62, 0.0018, 0.007)], bend=lambda l, a, q=sd: (-0.004 * np.sin(np.clip((l - lo) / (hi - lo), 0, 1) * np.pi), 0.0014 * wander(l, q, 0.6)))
        nail_row(part, xf, [(l, a) for l in spots for a in spots[l]], FLAT + 0.0006, sprung=(2,))
        flakes(info, flake[2], sd + 5)
        info = board(part, xf, band_section(), start, stop, gap=0.08 / fine, seed=sd + 12, base=base + 0.02, chips=chips, damp=wet[2], tol=tol,
                     bend=lambda l, a, q=sd: (-0.004 * np.sin(np.clip((l - lo) / (hi - lo), 0, 1) * np.pi), 0.0014 * wander(l, q, 0.6)))
        for l in spots:
            disc(part, xf, (l + 0.05, 0.1360, BAND - 0.0004), 0.0026, 0.0009, 6)
            if droop:
                rod(part, xf, (l, 0.12, -0.03 if l > lo + 0.5 else -0.02), (l, 0.12, 0.0), 0.0015, 5, 0.0015)
        flakes(info, flake[1], sd + 16)
        part.tally("head")


# ---------------------------------------------------------------- the frame in the opening

def lining_section(kind, deep=0.2):
    """Across the wall's thickness from the face named first; second number is how far it stands into the opening."""
    back = -0.03
    edge = [(-0.010, back, 0, 1.0), (-0.010, SET, 0.7, 0.05)]       # it stands a centimetre proud of the wall, square
    far = [(deep + 0.010, SET, 0.7, 0.05), (deep + 0.010, back, 0, 1.0)]
    if kind == "rebate":        # a stop near the first face, room for a leaf at the second
        return edge + [(0.050, SET, 0.05, 0.0), (0.0985, SET, 0.0, 0.9), (0.0990, 0.0390, 0.7, 0.1), (0.1475, 0.0390, 0.8, 0.0), (0.1480, SET, 0.0, 1.0), (0.185, SET, 0.05, 0.2)] + far
    if kind == "shut":          # shallow: a leaf flush with the wall, and a stop behind it
        return [(-0.0195, back, 0, 1.0), (-0.0195, 0.0245, 0.6, 0.1), (-0.0170, SET, 0.5, 0.1), (0.028, SET, 0.0, 1.0), (0.029, 0.040, 0.3, 0.8), (0.080, 0.040, 0.0, 1.0), (0.080, back, 0, 1.0)]
    if kind == "stop":          # a leaf hangs in the middle of the wall and fills the opening to its edge
        return [(-0.010, back, 0, 1.0), (-0.010, 0.0242, 0.7, 0.05), (0.030, 0.0242, 0.05, 0.0), (0.0700, 0.0242, 0.8, 0.0), (0.0712, 0.0035, 0.0, 1.0), (0.150, 0.0035, 0.05, 0.3), (deep + 0.010, 0.0035, 0.6, 0.1), (deep + 0.010, back, 0, 1.0)]
    return edge + [(0.050, SET, 0.05, 0.0), (0.150, SET, 0.05, 0.0)] + far


def lining(part, x0, x1, h, first, s, kinds, seed, fine=1.0, base=0.11, flake=(0, 0, 0), sores=None, tol=0.0008):
    """Three boards lining the opening. `first`: z of the corridor face; s: which way that face looks.
    kinds: (left jamb, right jamb, head)."""
    inward = np.array([0, 0, -float(s)])
    out = {}
    for n, (key, org, up, b) in enumerate((("l", (x0, 0, first), UP, X), ("r", (x1, 0, first), UP, -X), ("h", (0, h, first), X, -UP))):
        sec = lining_section(kinds[n])
        run = (-0.005, h + 0.02) if key != "h" else (x0 + 0.002, x1 - 0.002)
        info = board(part, axes(up, inward, b, org), sec, run[0], run[1], gap=0.085 / fine, seed=seed + n * 7, base=base, chips=5 if fine > 0.9 else 2, dirt=0.06, foot=0.002 if key != "h" else 0.0,
                     tol=tol, sores=(sores or {}).get(key, ()), caps=(False, False), hidden=-0.02)
        out[key] = info["xf"]
        flakes(info, flake[n], seed + n * 7 + 3, lift=(0.0015, 0.006))
        part.tally("lining " + key)
    return out


# ---------------------------------------------------------------- a panelled leaf

STILE, MUNTIN, TOP, LOCK, BOTTOM = 0.118, 0.092, 0.118, (0.79, 0.95), 0.225
HINGES = (0.30, 1.78)
KNOB = 1.0


def leaf(part, w, h, t, xf, seed, base=0.11, fine=1.0, flake=0, broken=False, tol=0.0008, comb=0, backs=True):
    """Local: along = up, across = from the hinge edge to the free edge, out = towards the corridor when shut.
    The leaf's back face is at out 0 and its front at t."""
    half = t / 2

    def mv(o=(0, 0, 0)):
        return xf[0], xf[1] + xf[0] @ np.array(o, float)
    up = mv()
    # Rails run across: along = across the door.
    side = (np.stack([xf[0][:, 1], xf[0][:, 0], xf[0][:, 2]], 1), xf[1])

    def plank(a0, a1, l0, l1, frame, sd, thin=0.0, **kw):
        lo, hi = thin, t - thin
        m = (a0 + a1) / 2
        comb = kw.pop("comb", 0)
        sec = [(a0, lo, 0.75, 0.1), (a0, hi, 0.75, 0.05)] + [(a0 + 0.004 + 0.0045 * q, hi, 0.4 - 0.05 * q, 0.0, "f") for q in range(comb)] + ([(a0 + 0.017, hi, 0.1, 0.0)] if not comb else [])
        sec += crack(m + kw.pop("off", 0.011), hi)
        sec += [(a1 - 0.017, hi, 0.1, 0.0), (a1, hi, 0.75, 0.05), (a1, lo, 0.75, 0.1), (a1 - 0.017, lo, 0.1, 0.0), (a0 + 0.017, lo, 0.1, 0.0)]
        near = kw.pop("near", None)
        info = board(part, frame, sec, l0, l1, seed=sd, base=base, coat=1.0, gap=kw.pop("gap", 0.075) / fine, tol=tol, hidden=-0.004 if backs else 0.005, **kw)
        flakes(info, flake, sd + 3)
        if comb:
            flakes(info, comb, sd + 4, grid=(5, 3), near=HINGES[1:], size=(0.02, 0.055))
        return info
    j = 0.0005
    plank(0, STILE - j, 0.0, h, up, seed, chips=9, foot=0.0015, comb=comb, sores=[(y, 0.012, 0.10, 0.036, 0.62) for y in HINGES], splits=[(0, -1, 0.34, 0.003, 0.01)])
    plank(w - STILE + j, w, 0.0, h, up, seed + 1, chips=12, foot=0.003, sores=[(KNOB, w - 0.06, 0.09, 0.03, 0.3)], splits=[(0, -1, 0.46, 0.0035, 0.012), (0, 1.2, 1.6, 0.0012, 0.006)])
    rails = [(h - TOP, h), LOCK, (0.0, BOTTOM)]
    for n, (y0, y1) in enumerate(rails):
        plank(y0, y1, STILE + j, w - STILE - j, side, seed + 2 + n, thin=0.0007, chips=5 if n else 2, off=0.03, splits=[(0, 0.3, w * 0.75, 0.0014, 0.005)] if n else [])
    c = w / 2
    for n, (y0, y1) in enumerate(((BOTTOM, LOCK[0]), (LOCK[1], h - TOP))):
        plank(c - MUNTIN / 2, c + MUNTIN / 2, y0 + j, y1 - j, up, seed + 6 + n, thin=0.0009, chips=4)
        for k, (a0, a1) in enumerate(((STILE, c - MUNTIN / 2), (c + MUNTIN / 2, w - STILE))):
            part.tally("frame of leaf")
            panel(part, up, a0, a1, y0, y1, t, seed + 10 + n * 4 + k * 2, base, fine, split=(n == 1 and k == 0) or (n == 0 and k == 1 and broken), backs=backs)


FIELD = 0.066


def panel(part, xf, a0, a1, y0, y1, t, seed, base, fine, split=False, backs=True):
    """A flat panel in its groove, a planted moulding round it on both faces."""
    rng = np.random.default_rng(seed)
    offset = rng.uniform(0, 1, 2)
    tone = (rng.random(), 1.0)
    # From the edge inwards: distance, depth under the face, exposed, dirt.
    mould = [(-0.001, 0.0012, 0.5, 0.5), (0.0035, -0.0012, 0.85, 0.0), (0.0110, 0.0025, 0.45, 0.1), (0.0185, 0.0068, 0.5, 0.15), (0.0228, 0.0165, 0.1, 1.0),
             (0.0330, 0.0165, 0.05, 0.6), (0.0605, 0.0086, 0.45, 0.05), (0.0620, 0.0066, 0.85, 0.0), (FIELD, 0.0064, 0.3, 0.0)]
    for s in ((1, -1) if backs else (1,)):
        zf = t if s > 0 else 0.0
        for e in range(4):
            horizontal = e % 2 == 0
            run0, run1 = (a0, a1) if horizontal else (y0, y1)
            n = max(2, int((run1 - run0) / 0.17 * fine) + 1)
            f = np.linspace(0, 1, n)
            p = np.zeros((n, len(mould), 3))
            uv = np.zeros((n, len(mould), 2))
            cc = np.zeros((n, len(mould), 4))
            g = 0.0
            for m, (i, d, ex, dt) in enumerate(mould):
                if m:
                    g += math.hypot(i - mould[m - 1][0], d - mould[m - 1][1])
                l = run0 + i + f * (run1 - run0 - 2 * i)
                edge = {0: y0 + i, 1: a1 - i, 2: y1 - i, 3: a0 + i}[e]
                p[:, m] = np.stack([np.full(n, edge) if horizontal else l, l if horizontal else np.full(n, edge), np.full(n, zf - s * d)], 1)
                uv[:, m] = np.stack([l / PLANK[0] + offset[0] + e * 0.13, np.full(n, g / PLANK[1] + offset[1] + e * 0.21 + (0.5 if s < 0 else 0))], 1)
                high = (xf[0] @ p[:, m].T).T[:, 1] + xf[1][1]
                low = 1 - step(0.02, 0.6, high)
                cc[:, m] = np.stack([lost(base + 0.24 * ex + 0.07 * wander(l, seed + e, 0.3) + 0.2 * low), np.full(n, dt), low * 0.8, 0 * l], 1)
            faces = []
            q0, q1, q2 = p[0, 0], p[1, 0], p[0, 4]                 # which way round is outwards
            flip = -np.cross(q1 - q0, q2 - q0)[2] * s * np.linalg.det(xf[0])
            for u in range(n - 1):
                for m in range(len(mould) - 1):
                    k = [u * len(mould) + m, (u + 1) * len(mould) + m, (u + 1) * len(mould) + m + 1, u * len(mould) + m + 1]
                    faces.append(k if flip < 0 else k[::-1])
            part.add(p, uv, cc, tone, faces, WOOD, xf)
    # The raised field in the middle, sometimes split from top to bottom.
    i = FIELD - 0.0004
    cut = a0 + (a1 - a0) * 0.58
    spans = [(a0 + i, a1 - i)] if not split else [(a0 + i, cut - 0.0016), (cut + 0.0016, a1 - i)]
    lo, hi = 0.0064, t - 0.0064
    for n, (p0, p1) in enumerate(spans):
        tilt = 0.0 if not split else (0.0022 if n else -0.0008)
        m = (p0 + p1) / 2 + 0.012
        e = 0.75 if split else 0.1
        sec = [(p0, lo, e if n else 0.1, 0.0), (p0, hi, e if n else 0.1, 0.0)] + crack(m, hi) + [(p1, hi, 0.1 if n else e, 0.0), (p1, lo, 0.1 if n else e, 0.0), (m, lo, 0.0, 0.0)]
        info = board(part, xf, sec, y0 + i, y1 - i, seed=seed + 1 + n, base=base - 0.03, coat=1.0, gap=0.1 / fine, r=0.0, caps=(False, False), tol=0.0012 if fine > 1 else 0.002, hidden=-0.004 if backs else 0.01,
                     splits=[(0, y0 + (y1 - y0) * 0.35, y0 + (y1 - y0) * 0.8, 0.0012, 0.004)] if not split else [], bend=lambda l, a, q=tilt: (0.0 * l, q * np.ones_like(l)))
        flakes(info, 4 if fine > 1 else 1, seed + 21)
    part.tally("panel")


def hinge(part, frame_xf, leaf_xf, y, t, bent=False, on_frame=True, on_leaf=True, tall=0.118, leg=0.041, near=False):
    """A butt hinge: one leaf let into the frame's rebate, one into the door's edge, five knuckles between.
    Both frames: along = up. frame_xf: across = into the wall's depth, out = out of the jamb;
    leaf_xf: across = through the door's thickness from its back, out = away from its hinge edge."""
    for xf, on in ((frame_xf, on_frame), (leaf_xf, on_leaf)):
        if not on:
            continue
        turn = rot([0, 1, 0], 0.35) if bent and xf is leaf_xf else None
        if near:
            rusted_plate(part, xf, (y - tall / 2, 0.003, 0.0), (y + tall / 2, 0.003 + leg, 0.0022), int(y * 100) + (xf is leaf_xf), 0.015)
        else:
            plate(part, xf, (y - tall / 2, 0.003, 0.0), (y + tall / 2, 0.003 + leg, 0.0022), 0.0007, turn)
        for n, dy in enumerate((-0.041, 0.002, 0.041)):
            if bent and n == 0:
                continue
            disc(part, xf, (y + dy, 0.019 + 0.010 * (n % 2), 0.0021), 0.0052, 0.0010, 8, slot=True)
    if near:
        knuckles(part, frame_xf, y, tall, -0.004, 0.0015, 0.0068, int(y * 100))
        moss_line(part, frame_xf, y - tall * 0.5, y + tall * 0.45, 0.006, 0.002, 0.0034, 9, int(y * 70), 0.003)
    elif on_frame:
        for n in range(5):
            l0 = y - tall / 2 + n * tall / 5
            rod(part, frame_xf, (l0 + 0.0004, -0.004, 0.0015), (l0 + tall / 5 - 0.0004, -0.004, 0.0015), 0.0064 if n % 2 else 0.0067, 10)
        for e in (-1, 1):
            rod(part, frame_xf, (y + e * tall / 2, -0.004, 0.0015), (y + e * (tall / 2 + 0.007), -0.004, 0.0015), 0.0058, 8, 0.0028)


def face_hinge(part, xf, y, gap, seed, tall=0.124, leg=0.043, near=True):
    """Laid flat on door and frame, both halves showing, the barrel standing in the gap. xf: origin in the middle
    of the gap, level with both faces; across = towards the frame."""
    for s in (1, -1):
        f = (xf[0] @ np.diag([1, s, 1]), xf[1])
        rusted_plate(part, f, (y - tall / 2, 0.0055, -0.0005), (y + tall / 2, 0.0055 + leg, 0.0024), seed + s, 0.009 if near else 0.03)
        for n, dy in enumerate((-0.044, 0.001, 0.045)):
            disc(part, f, (y + dy, 0.0055 + leg * (0.60 if n != 1 else 0.68), 0.0024), 0.0060, 0.0017, 9, slot=True)
        moss_line(part, f, y - tall * 0.5, y + tall * 0.5, 0.0095, 0.0022, 0.0036, 9 if near else 0, seed + 40 + s, 0.0035)
        moss_line(part, f, y - tall * 0.95, y - tall * 0.5, 0.0115, -0.001, 0.0036, 5 if near else 0, seed + 60 + s, 0.003)
        moss_line(part, f, y + tall * 0.5, y + tall * 0.8, 0.0115, -0.001, 0.0036, 5 if near else 0, seed + 80 + s, 0.003)
    knuckles(part, xf, y, tall * 1.02, 0.0, 0.0015, 0.0078, seed, 12 if near else 7)


def lathe(part, xf, at, prof, sides):
    """A turned thing standing on a face: prof = (radius, height) from the foot up."""
    ang = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    p = np.concatenate([np.c_[np.cos(ang) * q, np.sin(ang) * q, np.full(sides, z)] for q, z in prof] + [np.array([[0, 0, prof[-1][1]]])]) + np.array(at)
    n = len(prof)
    faces = [[k * sides + i, k * sides + (i + 1) % sides, (k + 1) * sides + (i + 1) % sides, (k + 1) * sides + i] for k in range(n - 1) for i in range(sides)]
    faces += [[(n - 1) * sides + i, (n - 1) * sides + (i + 1) % sides, n * sides] for i in range(sides)]
    if np.linalg.det(xf[0]) < 0:
        faces = [f[::-1] for f in faces]
    part.add(p, np.zeros((len(p), 2)), np.tile(LOOK, (len(p), 1)), (0, 0), faces, IRON, xf)


def lock(part, xf, w, t, knobs=(1, -1), sides=14):
    """Mortice lock in the free edge; on each face a brass knob on its rose, and a keyhole. xf as for leaf()."""
    a, y = w - 0.060, KNOB
    edge = (np.stack([xf[0][:, 0], xf[0][:, 2], xf[0][:, 1]], 1), xf[1] + xf[0][:, 1] * w)
    plate(part, edge, (y - 0.095, t / 2 - 0.011, -0.001), (y + 0.055, t / 2 + 0.011, 0.0016), 0.0005)
    plate(part, edge, (y - 0.006, t / 2 - 0.006, 0.0), (y + 0.012, t / 2 + 0.006, 0.009), 0.002)
    for dy in (-0.085, 0.046):
        disc(part, edge, (y + dy, t / 2, 0.0016), 0.0038, 0.0008, 8, slot=True)
    for s in (1, -1):
        f = (xf[0] @ np.diag([1, 1, s]), xf[1] + xf[0][:, 2] * (t if s > 0 else 0.0))
        LOOK[:3] = [0.85, 0.25, 0.1]
        lathe(part, f, (y, a, 0.0), [(0.0265, -0.001), (0.0262, 0.0022), (0.0225, 0.0046), (0.0125, 0.0060), (0.0108, 0.0100)], sides)
        if s in knobs:
            LOOK[1] = 0.8
            lathe(part, f, (y, a, 0.0), [(0.0095, 0.008), (0.0088, 0.026), (0.0125, 0.031), (0.0225, 0.0365), (0.0278, 0.0450), (0.0282, 0.0520), (0.0245, 0.0600), (0.0150, 0.0652), (0.0045, 0.0668)], sides + 2)
        else:
            rod(part, f, (y, a, 0.004), (y, a, 0.030), 0.0052, 4)        # the bare spindle; somebody took the knob
        LOOK[:3] = [0.7, 0.1, 0.1]
        rod(part, f, (y - 0.075, a, -0.001), (y - 0.075, a, 0.0026), 0.0125, 12, 0.0112)
        LOOK[:3] = [0.0, 0.0, 0.35]
        rod(part, f, (y - 0.073, a, 0.002), (y - 0.073, a, 0.0030), 0.0032, 6)


# ---------------------------------------------------------------- the seven openings

def frame_side(x, s, into, back):
    """Axes on a jamb for iron: along up, across = from `back` towards the corridor, out = into the opening."""
    return axes(UP, np.array([0, 0, float(s)]), X * into, (x, 0, back))


def strike(part, x, s, into, back):
    """The plate the bolt went into, on the jamb where a door used to shut: a hole with a lip."""
    f = frame_side(x, s, into, back)
    y = KNOB - 0.02
    plate(part, f, (y - 0.075, 0.008, 0.0), (y - 0.016, 0.036, 0.0018), 0.0006)
    plate(part, f, (y + 0.026, 0.008, 0.0), (y + 0.070, 0.036, 0.0018), 0.0006)
    plate(part, f, (y - 0.016, 0.029, 0.0), (y + 0.026, 0.040, 0.0018), 0.0006)
    plate(part, f, (y - 0.016, 0.008, 0.0), (y + 0.026, 0.013, 0.0018), 0.0006)
    LOOK[3] = 1.0
    plate(part, f, (y - 0.020, 0.010, -0.001), (y + 0.030, 0.034, 0.0006), 0.0001)     # the dark inside
    LOOK[3] = 0.0
    for dy in (-0.062, 0.057):
        disc(part, f, (y + dy, 0.022, 0.0018), 0.0040, 0.0008, 8, slot=True)


def lone_hinges(part, x, s, into, back, ys=HINGES):
    """The halves that stayed on the frame when a door was carried off."""
    f = frame_side(x, s, into, back)
    for y in ys:
        hinge(part, f, f, y, 0.045, on_leaf=False)


def hang(name, x_hinge, s, back, w, tall, turn, sag, lean=0.0, drop=(0.0, 0.0)):
    """Where a leaf stands. Shut, it runs from the hinge (its far jamb) towards -X with its front to the corridor."""
    t = 0.045
    pivot = np.array([x_hinge, 0.0, back - s * 0.004])
    base = np.stack([UP, -X, Z * s], 1)
    R = rot(UP, -s * math.radians(turn)) @ rot(Z, sag)
    if lean:
        R = rot(R @ X, lean) @ R
    xf = (R @ base, pivot + np.array([drop[0], 0.02 + drop[1], 0.0]) + R @ np.array([0, 0, s * 0.004]))
    LEAVES[name] = (xf, w, tall, t)
    return xf, (np.stack([xf[0][:, 0], xf[0][:, 2], -xf[0][:, 1]], 1), xf[1])


SET = 0.0262                      # how far a frame stands into its opening
LEAF_W, LEAF_H = W - 2 * SET - 0.006, H - SET - 0.029
STRIKE_SORES = [(KNOB - 0.05, 0.178, 0.07, 0.022, 0.42)]
IRON_SORES = [(y, 0.185, 0.09, 0.034, 0.6) for y in HINGES]


def exam():
    p = Part("exam")
    x0, x1 = AT["exam"], AT["exam"] + W
    casing(p, x0, x1, H, NORTH, 1, 100, fine=1.6, flake=(25, 3, 12), loose="l", moss_=18, base=0.11, chips=14, wet=(0.12, 0.3, 0.1), tol=0.0012)
    casing(p, x0, x1, H, NORTH - WALL, -1, 300, fine=0.5, flake=(2, 0, 2), chips=3, tol=0.0030)
    lining(p, x0, x1, H, NORTH, 1, ("rebate",) * 3, 500, fine=1.2, base=0.11, flake=(3, 7, 2), sores={"r": IRON_SORES, "l": STRIKE_SORES}, tol=0.0008)
    strike(p, x0 + SET, 1, 1, NORTH - WALL)
    q = Part("exam_leaf")
    xf, edge = hang("exam_leaf", x1 - SET - 0.003, 1, NORTH - WALL, LEAF_W, LEAF_H, 75, 0.0075)
    leaf(q, LEAF_W, LEAF_H, 0.045, xf, 700, base=0.05, fine=1.0, flake=4, tol=0.0010)
    lock(q, xf, LEAF_W, 0.045)
    jamb = frame_side(x1 - SET, 1, -1, NORTH - WALL)
    for y in HINGES:
        hinge(q, jamb, edge, y, 0.045, near=True)
    return [p, q]


def lobby():
    p = Part("lobby")
    x0, x1 = AT["lobby"], AT["lobby"] + W
    casing(p, x0, x1, H, SOUTH, -1, 3100, fine=1.3, flake=(22, 2, 11), moss_=10, base=0.11, chips=10, wet=(0.1, 0.2, 0.15), tol=0.0007)
    casing(p, x0, x1, H, SOUTH + WALL, 1, 3300, fine=0.5, flake=(3, 0, 2), chips=3, tol=0.0024)
    lining(p, x0, x1, H, SOUTH, -1, ("rebate",) * 3, 3500, fine=1.0, base=0.11, flake=(3, 5, 2), sores={"l": IRON_SORES, "r": STRIKE_SORES}, tol=0.0009)
    strike(p, x1 - SET, -1, -1, SOUTH + WALL)
    lone_hinges(p, x0 + SET, -1, 1, SOUTH + WALL)
    return [p]


def stairs():
    p = Part("stairs")
    x0, x1 = AT["stairs"], AT["stairs"] + W
    casing(p, x0, x1, H, NORTH, 1, 1100, fine=1.0, flake=(14, 2, 8), base=0.12, chips=6, wet=(0.35, 0.25, 0.3), tol=0.0014)
    casing(p, x0, x1, H, NORTH - WALL, -1, 1300, fine=0.4, chips=1, tol=0.0034)
    lining(p, x0, x1, H, NORTH, 1, ("plain",) * 3, 1500, fine=0.7, base=0.11, flake=(2, 3, 0), sores={"r": IRON_SORES}, tol=0.0012)
    lone_hinges(p, x1 - SET, 1, -1, NORTH - WALL)
    return [p]


def passage():
    p = Part("passage")
    x0, x1 = AT["passage"], AT["passage"] + W
    casing(p, x0, x1, H, NORTH, 1, 1600, fine=0.9, flake=(9, 1, 6), base=0.12, chips=6, wet=(0.3, 0.2, 0.3), tol=0.0020, hung=True)
    casing(p, x0, x1, H, NORTH - WALL, -1, 1650, fine=0.4, chips=1, tol=0.0034)
    lining(p, x0, x1, H, NORTH, 1, ("rebate",) * 3, 1700, fine=0.7, base=0.11, flake=(0, 3, 0), sores={"r": IRON_SORES}, tol=0.0012)
    # Top hinge torn out: it leans on the wall of the passage, its free corner on the floor.
    q = Part("passage_leaf")
    xf, edge = hang("passage_leaf", x1 - SET - 0.003, 1, NORTH - WALL, LEAF_W, LEAF_H, 83, 0.017, lean=-0.128, drop=(-0.02, 0.004))
    leaf(q, LEAF_W, LEAF_H, 0.045, xf, 1800, base=0.1, fine=0.7, flake=1, broken=True, tol=0.0024)
    lock(q, xf, LEAF_W, 0.045, knobs=(-1,), sides=10)
    jamb = frame_side(x1 - SET, 1, -1, NORTH - WALL)
    hinge(q, jamb, edge, HINGES[0], 0.045)
    hinge(q, jamb, edge, HINGES[1], 0.045, bent=True)
    return [p, q]


def blind():
    """A door that was shut for good long before anybody left. It opened towards you: hinges on this side."""
    p = Part("blind")
    x0, x1 = AT["blind"], AT["blind"] + W
    casing(p, x0, x1, H, SOUTH, -1, 5100, fine=1.0, flake=(14, 3, 6), base=0.11, chips=7, wet=(0.35, 0.2, 0.25), tol=0.0013, set_l=0.012)
    lining(p, x0, x1, H, SOUTH, -1, ("shut",) * 3, 5300, fine=0.8, base=0.11, flake=(0, 0, 0), tol=0.0010, sores={"l": [(y, -0.018, 0.1, 0.05, 0.55) for y in HINGES]})
    t, back, gap = 0.045, SOUTH + 0.0255, 0.0155
    base = np.stack([UP, X, -Z], 1)
    xf = (rot(Z, -0.004) @ base, np.array([x0 + SET + gap, 0.018, back]))
    w = W - 2 * SET - gap - 0.004
    leaf(p, w, LEAF_H, t, xf, 5400, base=0.08, fine=0.8, flake=2, broken=True, tol=0.0015, comb=5, backs=False)
    lock(p, xf, w, t, knobs=(), sides=10)
    p.tally("lock")
    for n, y in enumerate(HINGES):
        face_hinge(p, (np.stack([UP, -X, -Z], 1), np.array([x0 + SET + gap / 2, 0.0, SOUTH - 0.0194])), y, gap, 900 + n * 100, near=n == 1)
    return [p]


def store():
    p = Part("store")
    x0, x1 = AT["store"], AT["store"] + W
    casing(p, x0, x1, H, NORTH, 1, 2100, fine=0.6, flake=(3, 1, 3), base=0.11, chips=3, tol=0.0024)
    casing(p, x0, x1, H, NORTH - WALL, -1, 2300, fine=0.4, chips=1, set_l=0.028, tol=0.0034)
    lining(p, x0, x1, H, NORTH, 1, ("stop",) * 3, 2500, fine=0.6, tol=0.0030)
    return [p]


def kitchen():
    p = Part("kitchen")
    x0, x1 = AT["kitchen"], AT["kitchen"] + W
    casing(p, x0, x1, H, SOUTH, -1, 4100, fine=1.25, flake=(17, 2, 9), moss_=8, base=0.12, chips=9, wet=(0.2, 0.15, 0.2), tol=0.0010)
    casing(p, x0, x1, H, SOUTH + WALL, 1, 4300, fine=0.4, chips=1, set_r=0.028, tol=0.0034)
    lining(p, x0, x1, H, SOUTH, -1, ("stop",) * 3, 4500, fine=0.6, tol=0.0030)
    return [p]


LEAVES = {}
bpy.ops.wm.read_factory_settings(use_empty=True)
MATS = [bpy.data.materials.new(n) for n in ("wood", "iron")]
total = 0
for make in (exam, lobby, stairs, passage, blind, store, kitchen):
    if ONLY and make.__name__ != ONLY:
        continue
    for part in make():
        part.tally("iron, last")
        ob = part.build()
        total += part.tris()
        print("%-12s %6d triangles %6d corners" % (part.name, part.tris(), part.n))
print("all          %6d triangles" % total)
for name, (xf, w, tall, t) in LEAVES.items():
    mid = xf[1] + xf[0] @ np.array([tall / 2, w / 2, t / 2])
    e = np.stack([-xf[0][:, 1], xf[0][:, 0], xf[0][:, 2]], 1)       # the collider's x, y, z
    print("%s collider: size (%.3f, %.3f, %.3f) at %s\n   basis x %s y %s z %s" % (name, w, tall, t, np.round(mid, 4), *(np.round(e[:, i], 5) for i in range(3))))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "doors.glb"), export_format="GLB", export_apply=False, export_yup=True, export_normals=True,
                          export_texcoords=True, export_tangents=False, export_materials="EXPORT", export_vertex_color="ACTIVE", export_all_vertex_colors=False,
                          export_active_vertex_color_when_no_material=True, export_animations=False, export_skins=False, export_morph=False)
print("written", os.path.getsize(os.path.join(OUT, "doors.glb")))
