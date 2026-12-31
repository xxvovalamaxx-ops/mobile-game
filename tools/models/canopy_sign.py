"""The clinic's name on the edge of its canopy (assets/models/own/sign), hung by src/world/canopy_sign.gd.

  blender -b --factory-startup -P tools/models/canopy_sign.py

Letters pressed out of sheet iron and enamelled white, 33 cm high, bolted to two flat bars that stand on the
canopy's lip. The last T of DISTRICT has gone and left its shadow on the bars: clean paint and two holes. The 4
has lost two of its three bolts and hangs head down from the third.

Shapes are distances (how far inside the metal a point is), so one description gives the outline, the wear along
the edges and the folded side. Relief, rust and enamel are worked out as for the door iron (iron_maps.py), at a
sixth of the scale: nobody gets nearer to these than a metre and a half.
Lengths are millimetres until the mesh is built; x right, y up, z towards the street, as in the game.
"""
import math
import os
import sys

import bpy
import numpy as np
import OpenImageIO as oiio
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import iron_maps as m      # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), "assets", "models", "own", "sign")
SIZE = 1024
Q = 6.0                     # one unit of a chart is this many millimetres
DENSITY = 0.80              # texels to the millimetre
SKIRT = 12.0
H, S = 330.0, 56.0          # height of a letter, width of its stroke
DEEP = 27.0                 # the folded edge
LOW, HIGH = 88.0, 290.0     # the middle of the two bars, above the letters' feet
BAR = 54.0
# In the world, metres: the feet of the letters, and the front of the bars. The canopy's lip is at y 3.05, z 15.62.
FOOT, FRONT, MIDDLE = 3.135, 15.672, 4.5
ENAMEL = np.array([0.370, 0.350, 0.268])
NAME = "DISTRICT CLINIC 4"
GONE, HANGS = 7, 16         # which of them


# ---------------------------------------------------------------- shapes

def slab(x, y, x0, y0, x1, y1):
    return np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y))


def round_slab(x, y, x0, y0, x1, y1, r):
    a = np.abs(x - (x0 + x1) / 2) - (x1 - x0) / 2 + r
    b = np.abs(y - (y0 + y1) / 2) - (y1 - y0) / 2 + r
    return r - np.hypot(np.maximum(a, 0), np.maximum(b, 0)) - np.minimum(np.maximum(a, b), 0)


def band(d):
    return np.minimum(d, S - d)


def slope(x, y, top, foot, half, y0, y1):
    """A leaning stroke: its middle runs from `foot` at y0 to `top` at y1."""
    at = foot + (top - foot) * (y - y0) / (y1 - y0)
    k = 1 / math.hypot(1, (top - foot) / (y1 - y0))
    return np.minimum((half - np.abs(x - at)) * k, np.minimum(y - y0, y1 - y))


def many(*d):
    return np.maximum.reduce(d)


WIDE = {"D": 182, "I": 58, "S": 172, "T": 176, "R": 184, "C": 176, "L": 150, "N": 190, "4": 190}
BOLTS = {"D": [(28, LOW), (28, HIGH)], "I": [(29, LOW), (29, HIGH)], "S": [(143, LOW), (40, HIGH)], "T": [(88, LOW), (88, HIGH)], "R": [(28, LOW), (28, HIGH)],
         "C": [(29, LOW), (41, HIGH)], "L": [(28, LOW), (28, HIGH)], "N": [(28, LOW), (162, HIGH)], "4": [(24, LOW), (142, LOW), (142, HIGH)]}


def glyph(k, x, y):
    w = WIDE[k]
    mid = H / 2
    if k == "D":
        return band(np.minimum(round_slab(x, y, -150, 0, w, H, 84), x))
    if k == "I":
        return slab(x, y, 0, 0, w, H)
    if k == "T":
        return many(slab(x, y, 0, H - S, w, H), slab(x, y, w / 2 - S / 2, 0, w / 2 + S / 2, H))
    if k == "L":
        return many(slab(x, y, 0, 0, S, H), slab(x, y, 0, 0, w, S))
    if k == "C":
        return np.minimum(band(round_slab(x, y, 0, 0, w, H, 80)), -slab(x, y, w * 0.5, H * 0.345, w + 60, H * 0.655))
    if k == "S":
        up = np.minimum(band(round_slab(x, y, 0, mid - S / 2, w, H, 64)), -slab(x, y, w * 0.5, mid + S / 2, w + 60, H * 0.715))
        down = np.minimum(band(round_slab(x, y, 0, 0, w, mid + S / 2, 64)), -slab(x, y, -60, H * 0.285, w * 0.5, mid - S / 2))
        return many(up, down)
    if k == "R":
        bowl = band(np.minimum(round_slab(x, y, -150, H * 0.40, w - 4, H, 72), x))
        return many(slab(x, y, 0, 0, S, H), bowl, slope(x, y, w * 0.50, w - S * 0.55, S * 0.56, 0, H * 0.45))
    if k == "N":
        return many(slab(x, y, 0, 0, S, H), slab(x, y, w - S, 0, w, H), slope(x, y, S * 0.55, w - S * 0.55, S * 0.62, 0, H))
    if k == "4":
        x0 = w - 20 - S
        return many(slab(x, y, x0, 0, x0 + S, H), slab(x, y, 0, H * 0.185, w, H * 0.185 + S * 0.96), slope(x, y, x0 + S * 0.42, S * 0.52, S * 0.56, H * 0.24, H))
    raise KeyError(k)


def metal(k, seed, x, y):
    """The same with what fifty years have eaten off its edges, most of it at the foot, where the wet stood."""
    x, y = np.asarray(x, np.float32), np.asarray(y, np.float32)
    ate = np.clip(0.8 + 2.2 * m.fbm(x / Q, y / Q, 13.0, seed, 4, 0.6), 0, 4) + 7.0 * m.step(0.45, 0.85, m.noise(x / Q, y / Q, 17.0, seed + 3)) * m.step(150, 20, y)
    return glyph(k, x, y) - ate


# ---------------------------------------------------------------- charts

def streaks(c, source, reach, seed, much=1.0):
    """Rust that ran from `source`, over whatever is there now."""
    run = m.run_down(c, source.astype(np.float32), reach / Q, seed) * (0.55 + 0.65 * m.noise(c.x, c.y * 0.10, 1.9, seed + 2))
    run = np.clip(run * 1.6 * much, 0, 1) * (1 - np.clip(source, 0, 1) * 0.5)
    c.col[:] = m.mix(c.col, m.mix(m.OCHRE * 0.80, m.FRESH * 0.80, m.step(-0.4, 0.5, m.noise(c.x, c.y, 6.0, seed + 4))), run * 0.80)
    c.rough[:] = m.mix(c.rough, 0.8, run * 0.6)


def enamel(c, keep, seed):
    """Glass melted on to iron: smooth, thick, shiny. Where the metal under it was knocked, bent or drilled it flew off
    in scallops; from there the rust creeps under its edge and stains it. It never wears thin and it has no grain."""
    x, y = c.x, c.y
    e = keep + 0.20 * m.fbm(x, y, 6.5, seed, 3) + 0.05 * m.noise(x, y, 1.7, seed + 1)
    on = m.step(0.485, 0.515, e)
    glass = ENAMEL * (0.93 + 0.07 * m.fbm(x, y, 14.0, seed + 2, 2))[..., None]
    veil = m.step(-0.35, 0.75, m.fbm(x, y * 0.22, 9.0, seed + 3, 3))                 # soot, let down by the rain
    glass = m.mix(glass, glass * np.array([0.60, 0.58, 0.50]), veil * 0.85)
    glass = m.mix(glass, m.OCHRE * 0.95, m.step(0.76, 0.52, e) * 0.75)                # the stain round a chip
    crack = m.step(0.030, 0.008, np.abs(m.noise(x, y, 8.0, seed + 4))) * m.step(0.62, 0.52, e)
    c.H[:] = m.mix(c.H * 0.7, 0.34 - 0.10 * m.step(0.56, 0.50, e), on)
    c.col[:] = m.mix(c.col, m.mix(glass, m.BLACKIRON, crack * 0.7), on)
    c.rough[:] = m.mix(np.maximum(c.rough, 0.7), 0.20 + 0.25 * veil, on)
    c.on = on


def letter_chart(name, k, seed, loose=False):
    w = WIDE[k]
    c = m.Chart(name, (w + 2 * SKIRT) / Q, (H + 2 * SKIRT) / Q, DENSITY * Q, -SKIRT / Q, -SKIRT / Q)
    x, y = c.x * Q, c.y * Q
    d = metal(k, seed, x, y)
    c.shape = (k, seed)
    holes = np.min([np.hypot(x - a, y - b) for a, b in BOLTS[k]], 0)
    m.rust(c, 0.80 + 0 * x, seed, scale=0.45, blisters=2)
    c.col[:] = m.mix(c.col, m.BLACKIRON * 1.3, m.step(-0.1, 0.5, m.fbm(c.x, c.y, 5.0, seed + 31, 2)) * 0.6)
    knock = m.step(0.38, 0.70, m.noise(c.x, c.y, 11.0, seed + 30))
    wet = m.step(85, 0, y) * (0.55 + 0.75 * m.noise(c.x, c.y, 7.0, seed + 33))        # it went first at the foot, where the drops hang
    enamel(c, 0.86 - 0.40 * m.step(9.0, 0.0, d) - 0.62 * m.step(30.0, 12.0, holes) - 0.52 * knock - 0.40 * np.clip(wet, 0, 1), seed + 40)
    c.col[:] = m.mix(c.col, c.col * np.array([0.60, 0.70, 0.40]), m.step(110, 0, y) * m.step(-0.2, 0.6, m.noise(c.x, c.y, 6.0, seed + 61)) * 0.6)
    chips = np.clip((1 - c.on) * m.step(0.0, 4.0, d), 0, 1)
    streaks(c, np.maximum(m.step(19, 10, holes), chips * 0.70), 190.0, seed + 70, 1.9)
    if loose:                   # two holes, and the ring the washers kept clean
        for a, b in BOLTS[k][1:]:
            q = np.hypot(x - a, y - b)
            c.col[:] = m.mix(c.col, ENAMEL * 0.8, m.step(15, 13.5, q) * m.step(9, 10.5, q) * 0.7)
            c.col[:] = m.mix(c.col, np.array([0.003, 0.003, 0.003]), m.step(7.5, 6.0, q))
            c.H -= 0.7 * m.step(8, 6, q)
    c.H -= 0.8 * m.step(5.0, 0.0, d) ** 1.6
    off = m.step(0.0, -1.0, d)
    c.H = np.where(d < 0, -0.8, c.H)
    # The folded side: no detail that stretching could turn into grain.
    side = m.mix(m.DARK * 1.1, ENAMEL * np.array([0.36, 0.34, 0.29]), m.step(-0.15, 0.30, m.fbm(c.x, c.y, 11.0, seed + 80, 2)))
    c.col[:] = m.mix(c.col, side, off)
    c.rough[:] = m.mix(c.rough, 0.6, off)
    return c.finish()


def bar_chart(name, long_, seed, shadow=None):
    """A flat bar, painted once with the letters and dark with fifty years of rain since. `shadow`: what kept a
    piece of it clean, as a shape in this bar's own millimetres, and the hole its bolt went through."""
    c = m.Chart(name, long_ / Q, (BAR + 16) / Q, DENSITY * Q, 0.0, (-BAR / 2 - 8) / Q)
    x, y = c.x * Q, c.y * Q
    edge = BAR / 2 - np.abs(y)
    m.rust(c, 0.52 + 0.30 * m.step(10, 0, edge), seed, scale=0.7, blisters=6)
    m.painted(c, 0.42 - 0.30 * m.step(9, 0, edge), seed + 9, paint=m.PRIMER * 1.5, gloss=0.7, thick=0.2)
    c.col[:] *= (0.55 + 0.35 * m.step(-0.5, 0.5, m.fbm(c.x, c.y * 0.2, 7.0, seed + 11, 4)))[..., None]
    if shadow:
        shape, hole = shadow
        d = shape(x, y)
        clean = m.step(-1.2, 1.2, d + 1.0 * m.noise(c.x, c.y, 2.0, seed + 12))
        q = np.hypot(x - hole[0], y - hole[1])
        fresh = ENAMEL * (0.66 + 0.10 * m.fbm(c.x, c.y, 9.0, seed + 13, 2))[..., None]
        rusty = m.step(0.50, 0.62, 0.24 + 0.5 * m.step(30, 9, q) + 0.28 * m.fbm(c.x, c.y, 6.0, seed + 14, 3))
        c.col[:] = m.mix(c.col, m.mix(fresh, c.col * 1.3, rusty), clean)
        c.rough[:] = m.mix(c.rough, 0.6, clean)
        c.H = m.mix(c.H, 0.25 * c.H + 0.12, clean)
        c.col[:] = m.mix(c.col, m.BLACKIRON, 0.7 * m.step(3.2, 0.6, np.abs(d + 1.5)))         # the line of dirt that stood along its edge
        streaks(c, m.step(12, 7, q), 60.0, seed + 15, 1.2)
        c.col[:] = m.mix(c.col, np.array([0.002, 0.002, 0.002]), m.step(7.5, 6.0, q))
        c.H -= 1.0 * m.step(8, 6, q)
    else:
        at = np.min([np.hypot(x - a, y) for a in np.arange(60, long_, 170)], 0)
        streaks(c, m.step(14, 8, at), 40.0, seed + 15)
    c.H -= 0.7 * m.step(4, 0, edge)
    return c.finish()


# ---------------------------------------------------------------- meshes

class Piece:
    def __init__(s, name):
        s.name, s.p, s.n, s.t, s.f, s.k = name, [], [], [], [], 0

    def add(s, p, n, t, faces):
        """Millimetres; faces seen from the front run anticlockwise."""
        p = np.asarray(p, float).reshape(-1, 3)
        s.p.append(p)
        s.n.append(np.broadcast_to(np.asarray(n, float), p.shape))
        s.t.append(np.asarray(t, float).reshape(-1, 2))
        s.f += [tuple(int(i) + s.k for i in f) for f in faces]
        s.k += len(p)

    def build(s):
        p = np.concatenate(s.p) * 0.001
        n = np.concatenate(s.n)
        n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        t = np.concatenate(s.t)
        turn = lambda q: np.stack([q[:, 0], -q[:, 2], q[:, 1]], 1)       # the game's directions to Blender's
        me = bpy.data.meshes.new(s.name)
        tris = [(f[0], f[i], f[i + 1]) for f in s.f for i in range(1, len(f) - 1)]
        me.from_pydata(turn(p).tolist(), [], tris)
        ids = np.array([l.vertex_index for l in me.loops])
        me.uv_layers.new(name="UV").data.foreach_set("uv", t[ids].ravel())
        me.normals_split_custom_set(turn(n)[ids].tolist())
        ob = bpy.data.objects.new(s.name, me)
        bpy.context.scene.collection.objects.link(ob)
        print("  %-10s %5d tris" % (s.name, len(tris)))


def outline(f, w, h, cell=5.0, tol=0.7):
    """Closed loops round everything where f > 0: marching squares, then only the corners that matter. Metal on the left."""
    xs, ys = np.arange(-15, w + 16, cell), np.arange(-15, h + 16, cell)
    g = f(*np.meshgrid(xs, ys))
    nxt = {}

    def cut(p, q):
        a, b = g[p], g[q]
        k = a / (a - b)
        return xs[p[1]] + (xs[q[1]] - xs[p[1]]) * k, ys[p[0]] + (ys[q[0]] - ys[p[0]]) * k
    for i in range(len(ys) - 1):
        for j in range(len(xs) - 1):
            c = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            on = [g[q] > 0 for q in c]
            side = lambda k: tuple(sorted((c[k], c[(k + 1) % 4])))
            # Going round the cell, the outline comes in where metal begins and leaves where it ends.
            for k in range(4):
                if not on[k] and on[(k + 1) % 4]:
                    e = next(q % 4 for q in range(k + 1, k + 5) if on[q % 4] and not on[(q + 1) % 4])
                    nxt[side(e)] = side(k)
    loops = []
    while nxt:
        first = k = next(iter(nxt))
        loop = []
        while k in nxt:
            loop.append(cut(*k))
            k = nxt.pop(k)
        assert k == first, "an open outline"
        loops.append(np.array(loop, float))

    def thin(p):
        if len(p) < 3:
            return [p[0]]
        t = p[-1] - p[0]
        far = np.abs((p[:, 0] - p[0, 0]) * t[1] - (p[:, 1] - p[0, 1]) * t[0]) / np.hypot(*t)
        k = int(far.argmax())
        return [p[0]] if far[k] < tol else thin(p[:k + 1]) + thin(p[k:])
    out = []
    for p in loops:
        k = int(np.hypot(*(p - p[0]).T).argmax())
        q = np.array(thin(p[:k + 1]) + thin(np.concatenate([p[k:], p[:1]])))
        if len(q) < 3:
            continue
        t = q[1] - q[0]
        left = (q[0] + q[1]) / 2 + np.array([-t[1], t[0]]) / np.hypot(*t) * 3.0
        out.append(q if f(left[0], left[1]) > 0 else q[::-1])
    return out


def letter(pc, c, move):
    """A tray: its face, dented, and its folded edge. `move` takes letter millimetres to where it stands."""
    k, seed = c.shape
    f = lambda x, y: metal(k, seed, x, y)
    loops = outline(f, WIDE[k], H)
    uv = lambda q: np.stack(c.uv(q[:, 0] / Q, q[:, 1] / Q, SIZE), 1)
    pts, edges = [], []
    for loop in loops:
        a = len(pts)
        pts += [tuple(q) for q in loop]
        edges += [(a + i, a + (i + 1) % len(loop)) for i in range(len(loop))]
    rim = len(pts)
    rng = np.random.default_rng(seed)
    for _ in range(900):
        q = (rng.uniform(0, WIDE[k]), rng.uniform(0, H))
        if f(*q) > 13 and all(math.hypot(q[0] - p[0], q[1] - p[1]) > 24 for p in pts):
            pts.append(q)
    v, _e, tri, _o, _oe, _of = delaunay_2d_cdt([Vector(q) for q in pts], edges, [], 0, 1e-4)
    assert len(v) == len(pts)
    v = np.array([tuple(q) for q in v])
    face = []
    for a, b, d in tri:
        mid = (v[a] + v[b] + v[d]) / 3
        if f(*mid) > 0:
            p, q = v[b] - v[a], v[d] - v[a]
            face.append((a, b, d) if p[0] * q[1] - p[1] * q[0] > 0 else (a, d, b))
    dent = 5.0 * m.fbm(v[:, 0].astype(np.float32) / Q, v[:, 1].astype(np.float32) / Q, 26.0, seed + 7, 2) - 1.0
    z = DEEP + np.where(np.arange(len(v)) < rim, 0.35, 1.0) * dent
    pc.add(move(np.c_[v, z]), move(np.array([[0, 0, 1.0]]), True), uv(v), face)
    a = 0
    for loop in loops:
        n = len(loop)
        for i in range(n):
            j = (i + 1) % n
            p, q = loop[i], loop[j]
            t = (q - p) / np.hypot(*(q - p))
            out = np.array([t[1], -t[0]])
            P = np.array([[*p, 0], [*q, 0], [*q, z[a + j]], [*p, z[a + i]]])
            pc.add(move(P), move(np.array([[out[0], out[1], 0.15]]), True), uv(np.array([p + out * 9, q + out * 9, q + out * 1.5, p + out * 1.5])), [(0, 1, 2, 3)])
        a += n


def bolt(pc, c, at, move, r=11.0, high=8.0):
    """A coach bolt: washer and dome, coloured from a rusty stretch of a bar."""
    a = np.arange(8) * np.pi / 4
    ring = lambda q, z: np.stack([at[0] + np.cos(a) * q, at[1] + np.sin(a) * q, np.full(8, at[2] + z)], 1)
    p = np.concatenate([ring(r * 1.45, 0.0), ring(r * 1.4, 2.0), ring(r, 2.2), ring(r * 0.72, high * 0.8), [[at[0], at[1], at[2] + high]]])
    flat = np.stack([np.cos(a), np.sin(a), np.zeros(8)], 1)
    n = np.concatenate([flat, flat * 0.4 + (0, 0, 1), flat + (0, 0, 0.3), flat * 0.5 + (0, 0, 1), [[0, 0, 1.0]]])
    f = [(k * 8 + i, k * 8 + (i + 1) % 8, k * 8 + 8 + (i + 1) % 8, k * 8 + 8 + i) for k in range(3) for i in range(8)] + [(24 + i, 24 + (i + 1) % 8, 32) for i in range(8)]
    t = np.stack(c.uv((40 + p[:, 0] - at[0]) / Q, (p[:, 1] - at[1]) / Q, SIZE), 1)
    pc.add(move(p), move(n, True), t, f)


def rod(pc, c, a, b, wide, thick, seed=0):
    """A straight flat iron from a to b, `wide` across."""
    a, b = np.array(a, float), np.array(b, float)
    along = (b - a) / np.linalg.norm(b - a)
    side = np.array([1.0, 0, 0]) - along * along[0]
    side /= np.linalg.norm(side)
    out = np.cross(side, along)
    for n, u, half_u, half_n in ((out, side, wide / 2, thick / 2), (-out, side, wide / 2, thick / 2), (side, out, thick / 2, wide / 2), (-side, out, thick / 2, wide / 2)):
        P = np.array([a - u * half_u, a + u * half_u, b + u * half_u, b - u * half_u]) + n * half_n
        if np.dot(np.cross(P[1] - P[0], P[2] - P[0]), n) < 0:
            P = P[::-1]
        t = np.stack(c.uv((30 + seed * 37 % 300 + (P - a) @ along) / Q, (P - a) @ u / Q * 0.9, SIZE), 1)
        pc.add(P, n, t, [(0, 1, 2, 3)])


def sag(x):
    """The lip has gone down on the right, and the bars with it (front_stone.py). x in world millimetres."""
    return float(-30.0 * m.step(4200, 6300, float(x)) - 12.0)


# ---------------------------------------------------------------- put together

bpy.ops.wm.read_factory_settings(use_empty=True)
os.makedirs(OUT, exist_ok=True)
starts, x = [], 0.0
for ch in NAME:
    starts.append(x)
    x += 102.0 if ch == " " else WIDE[ch] + 48.0
x -= 48.0
LEFT = MIDDLE * 1000 - x / 2
by = {i: letter_chart("letter_%d" % i, ch, 2100 + 41 * i, i == HANGS) for i, ch in enumerate(NAME) if ch != " " and i != GONE}
LONG = 1000.0
plain, other = bar_chart("bar", LONG, 3001), bar_chart("bar_2", LONG, 3101)
SHOWN = 380.0                                        # the stretch of each bar that carries the shadow of the T
t0 = (SHOWN - WIDE["T"]) / 2
ghost_up = bar_chart("ghost_up", SHOWN, 3201, (lambda x, y: glyph("T", x - t0, y + HIGH), (t0 + 88, 0.0)))
ghost_low = bar_chart("ghost_low", SHOWN, 3301, (lambda x, y: glyph("T", x - t0, y + LOW), (t0 + 88, 0.0)))
charts = list(by.values()) + [plain, other, ghost_up, ghost_low]
print("sheet: %d of %d rows" % (m.pack(charts, SIZE), SIZE))
alb, nrm, orm = m.paint_sheet(charts, SIZE)
for name, a in (("albedo", m.srgb(alb[..., :3])), ("normal", nrm * 0.5 + 0.5), ("orm", orm)):
    a = np.ascontiguousarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    img = oiio.ImageOutput.create("x.png")
    img.open(os.path.join(OUT, "sign_%s.png" % name), oiio.ImageSpec(SIZE, SIZE, 3, "uint8"))
    img.write_image(a)
    img.close()

fixed = Piece("letters")
foot, front = FOOT * 1000, FRONT * 1000
rng = np.random.default_rng(12)
for i, c in by.items():
    if i == HANGS:
        continue
    ch, x0 = NAME[i], LEFT + starts[i]
    lean = rng.normal(0, 0.010) + {2: 0.028, 12: -0.022}.get(i, 0.0)             # none of them quite straight any more
    dy = sag(x0) + rng.normal(0, 2.0)
    mid = np.array([WIDE[ch] / 2, H / 2, 0])
    R = np.array([[math.cos(lean), -math.sin(lean), 0], [math.sin(lean), math.cos(lean), 0], [0, 0, 1]])

    def move(p, normal=False, R=R, to=mid + (x0, foot + dy, front), mid=mid):
        return p @ R.T if normal else (p - mid) @ R.T + to
    letter(fixed, c, move)
    for a, b in BOLTS[ch]:
        bolt(fixed, plain, (a, b, DEEP), move)
# The 4, about the one bolt that holds it: modelled upright, hung by the game.
hang = Piece("hanging")
pivot = np.array([*BOLTS["4"][0], 0.0])
letter(hang, by[HANGS], lambda p, normal=False: p if normal else p - pivot)
bolt(hang, plain, (0.0, 0.0, DEEP), lambda p, normal=False: p)
hx = LEFT + starts[HANGS] + pivot[0]
print("the bolt it hangs from: Vector3(%.4f, %.4f, %.4f)" % (hx / 1000, (foot + sag(hx) + pivot[1]) / 1000, (front + 3.0) / 1000))
gx, gy = np.meshgrid(np.arange(0, WIDE["4"], 2.0), np.arange(0, H, 2.0))
on = glyph("4", gx, gy) > 0
com = np.array([gx[on].mean(), gy[on].mean()]) - pivot[:2]
print("its weight lies at (%.1f, %.1f) from there: at rest it is turned by %.4f" % (*com, -math.pi / 2 - math.atan2(com[1], com[0])))
# The bars, a little crooked, in the lengths they came in.
end0, end1 = LEFT - 70.0, LEFT + x + 70.0
gone0 = LEFT + starts[GONE] - t0
for level, ghost, kind in ((HIGH, ghost_up, plain), (LOW, ghost_low, other)):
    knots = list(np.linspace(end0, gone0, 5)) + list(np.linspace(gone0 + SHOWN, end1, 6))
    line = lambda q: np.array([q, foot + level + sag(q) + 3.0 * math.sin(q * 0.0031 + level), front + 3.5 * math.sin(q * 0.0023 + level * 0.1)])
    half = BAR / 2
    for k, (a, b) in enumerate(zip(knots, knots[1:])):
        c = ghost if k == 4 else kind
        u0 = 0.0 if k == 4 else (k * 311.0) % (LONG - (b - a) - 1.0)
        A, B = line(a), line(b)
        U = np.array([u0, u0 + b - a, u0 + b - a, u0]) / Q
        put = lambda P, n, v: fixed.add(P, n, np.stack(c.uv(U, np.asarray(v, float) / Q, SIZE), 1), [(0, 1, 2, 3)])
        put([A + (0, -half, 0), B + (0, -half, 0), B + (0, half, 0), A + (0, half, 0)], (0, 0, 1), [-half, -half, half, half])
        put([A + (0, half, 0), B + (0, half, 0), B + (0, half, -6), A + (0, half, -6)], (0, 1, 0), [half + 2] * 2 + [half + 6] * 2)
        put([A + (0, -half, -6), B + (0, -half, -6), B + (0, -half, 0), A + (0, -half, 0)], (0, -1, 0), [-half - 6] * 2 + [-half - 2] * 2)
# Five uprights behind them, each on a foot bolted to the slab and stayed back to it; the last stay has let go.
for k, px in enumerate((end0 + 60, 3740.0, gone0 + 30, 5290.0, end1 - 60)):
    top, low = foot + HIGH + 40 + sag(px), 3040.0 + sag(px)
    rod(fixed, other, (px, low, front - 10), (px + 4 * (k - 2), top, front - 10), 38, 7, k)
    rod(fixed, other, (px, low + 3, front - 10), (px, low + 6, front - 150), 38, 7, k + 5)
    if k < 4:
        rod(fixed, plain, (px + 6, top - 60, front - 16), (px + 6, low + 12, front - 330), 26, 5, k + 9)
    else:
        rod(fixed, plain, (px + 6, top - 60, front - 16), (px + 60, low + 105, front - 255), 26, 5, k + 9)
fixed.build()
hang.build()
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "sign.glb"), export_format="GLB", export_materials="NONE", export_yup=True, export_apply=False)
print("sign done")
