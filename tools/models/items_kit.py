"""What tools/models/items.py is written with: surfaces you can both skin with triangles and paint,
noise that lives in the object's own space, layers of matter with thickness, and one page of
texture shared by everything in a set.

Everything is in metres and in the game's own axes: x right, y up, z towards you.

A Chart is a patch of surface: `pos(u, v)` says where each point of it is, `wm` x `hm` how big it is
when laid flat. The same function places the triangles and tells the paint where it is, so dust
settles on what faces up and rust starts at the edge that is really there.
"""
import math
import os
import random

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

F = np.float32
TAU = math.tau
PAD = 4


def smooth(a, b, x):
    t = np.clip((np.asarray(x, F) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def rgb(r, g, b):
    return np.array([r, g, b], F)


# ---------------------------------------------------------------- noise

_rng = np.random.default_rng(1047)
_PERM = np.tile(_rng.permutation(256), 2).astype(np.int32)
_GRAD = _rng.normal(size=(256, 3)).astype(F)
_GRAD /= np.linalg.norm(_GRAD, axis=1, keepdims=True)
_JIT = _rng.random((256, 3)).astype(F)


def _hash(x, y, z):
    return _PERM[(_PERM[(_PERM[x & 255] + y) & 255] + z) & 255]


def noise(p, freq, seed=0):
    """Smooth noise, about -1..1. `freq` in features per metre (a number, or one per axis)."""
    q = np.asarray(p, F) * np.asarray(freq, F) + np.array([seed * 7.31 + 0.5, seed * 3.17 + 0.25, seed * 5.71 + 0.75], F)
    i = np.floor(q).astype(np.int32)
    f = q - i
    w = f * f * f * (f * (f * 6 - 15) + 10)
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                g = _GRAD[_hash(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz)]
                d = g[..., 0] * (f[..., 0] - dx) + g[..., 1] * (f[..., 1] - dy) + g[..., 2] * (f[..., 2] - dz)
                out = out + d * (w[..., 0] if dx else 1 - w[..., 0]) * (w[..., 1] if dy else 1 - w[..., 1]) * (w[..., 2] if dz else 1 - w[..., 2])
    return out * 1.6


def fbm(p, freq, octaves=4, seed=0, gain=0.5):
    out, amp, total = 0.0, 1.0, 0.0
    fr = np.asarray(freq, F)
    for o in range(octaves):
        out = out + noise(p, fr, seed + o * 3) * amp
        total += amp
        amp *= gain
        fr = fr * 2.07
    return out / total * 1.35


def ridged(p, freq, octaves=3, seed=0):
    out, amp, total = 0.0, 1.0, 0.0
    fr = np.asarray(freq, F)
    for o in range(octaves):
        out = out + (1 - np.abs(noise(p, fr, seed + o * 3))) ** 3 * amp
        total += amp
        amp *= 0.55
        fr = fr * 2.1
    return out / total


def cells(p, freq, seed=0):
    """Distance to the nearest and second nearest scattered point (in cells), and a random number per cell."""
    q = np.asarray(p, F) * np.asarray(freq, F) + seed * 3.77
    i = np.floor(q).astype(np.int32)
    f = q - i
    d1 = np.full(q.shape[:-1], 9.0, F)
    d2 = d1.copy()
    who = np.zeros(q.shape[:-1], F)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                h = _hash(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz)
                j = _JIT[h]
                d = np.sqrt((j[..., 0] + dx - f[..., 0]) ** 2 + (j[..., 1] + dy - f[..., 1]) ** 2 + (j[..., 2] + dz - f[..., 2]) ** 2)
                near = d < d1
                d2 = np.where(near, d1, np.minimum(d2, d))
                who = np.where(near, _JIT[(h + 91) & 255, 0], who)
                d1 = np.where(near, d, d1)
    return d1, d2, who


def blur(a, px):
    """Box blur, twice: near enough to a soft one."""
    px = max(int(px), 1)
    for _ in range(2):
        for ax in (0, 1):
            k = 2 * px + 1
            pad = [(0, 0)] * a.ndim
            pad[ax] = (px + 1, px)
            c = np.cumsum(np.pad(a, pad, mode="edge").astype(np.float64), axis=ax)
            hi = np.take(c, range(k, c.shape[ax]), axis=ax)
            lo = np.take(c, range(0, c.shape[ax] - k), axis=ax)
            a = ((hi - lo) / k).astype(F)
    return a


# ---------------------------------------------------------------- charts

class Chart:
    def __init__(self, name, wm, hm, pos, dens=1.0, loop=False):
        self.name, self.wm, self.hm, self.pos, self.dens = name, wm, hm, pos, dens
        self.loop = loop            # u goes round: its two ends are the same line
        self.paint = None
        self.seed = sum(map(ord, name)) % 97
        self.occlude = True
        self.pits = 1600.0          # how dark a hollow gets, per metre of depth: less where folds are deep

    def begin(self, px_m):
        """Lay the patch out in texels and work out where each of them is."""
        w, h = self.size
        u = (np.arange(-PAD, w + PAD, dtype=F) + 0.5) / w
        v = (np.arange(-PAD, h + PAD, dtype=F) + 0.5) / h
        self.u, self.v = np.meshgrid(u, v)
        self.P = np.asarray(self.pos(self.u, self.v), F)
        du = np.gradient(self.P, axis=1)
        dv = np.gradient(self.P, axis=0)
        n = np.cross(du, dv)
        size = np.linalg.norm(n, axis=-1, keepdims=True)
        self.N = np.where(size > 1e-14, n / np.maximum(size, 1e-14), np.array([0, 1, 0], F))
        self.mu = np.maximum(np.linalg.norm(du, axis=-1), 0.25 * self.wm / w)
        self.mv = np.maximum(np.linalg.norm(dv, axis=-1), 0.25 * self.hm / h)
        self.x, self.y = self.u * self.wm, self.v * self.hm
        shape = self.u.shape
        self.col = np.zeros(shape + (3,), F) + 0.3
        self.rough = np.full(shape, 0.7, F)
        self.metal = np.zeros(shape, F)
        self.h = np.zeros(shape, F)
        self.ao = np.ones(shape, F)
        self.up = self.N[..., 1]

    # -------------------------------------------- matter, one layer over another

    def base(self, col, rough=0.7, metal=0.0):
        self.col[:] = col
        self.rough[:] = rough
        self.metal[:] = metal

    def layer(self, mask, col, rough=None, metal=None, thick=0.0):
        """Lay something over what is there. `thick` in metres raises it."""
        m = np.clip(mask, 0, 1).astype(F)
        self.col = self.col * (1 - m[..., None]) + np.asarray(col, F) * m[..., None]
        if rough is not None:
            self.rough = lerp(self.rough, rough, m)
        if metal is not None:
            self.metal = lerp(self.metal, metal, m)
        self.h = self.h + m * thick

    def stain(self, mask, tint):
        """Something thin soaked in: darkens and colours what is there."""
        m = np.clip(mask, 0, 1)[..., None]
        self.col = self.col * (1 - m + m * np.asarray(tint, F))

    def dx(self, x):
        """Distance along u from `x` metres, the short way round if it goes round."""
        d = self.x - x
        return (d + self.wm * 1.5) % self.wm - self.wm * 0.5 if self.loop else d

    def drip(self, x, top, length, width, seed=0):
        """A run that started at `top` and went down: full at the start, thin at the end."""
        wob = noise(np.stack([self.y * 0 + seed, self.y, self.y * 0], -1), 90, seed) * width * 0.7
        t = (top - self.y) / length
        w = width * (0.55 + 0.45 * np.clip(1 - t, 0, 1))
        body = np.exp(-(((self.dx(x) + wob) / w) ** 2))
        return body * smooth(-0.02, 0.03, t) * (1 - smooth(0.35, 1.0, t))

    def lines(self, segs, width):
        """How much of each texel a set of drawn lines covers. `segs`: (x0, y0, x1, y1[, w]) in metres."""
        out = np.zeros(self.u.shape, F)
        sx, sy = self.wm / self.size[0], self.hm / self.size[1]
        for s in segs:
            w = s[4] if len(s) > 4 else width
            reach = w + 1.5 * sx
            i0 = int(np.clip((min(s[0], s[2]) - reach) / sx + PAD, 0, out.shape[1]))
            i1 = int(np.clip((max(s[0], s[2]) + reach) / sx + PAD + 1, 0, out.shape[1]))
            j0 = int(np.clip((min(s[1], s[3]) - reach) / sy + PAD, 0, out.shape[0]))
            j1 = int(np.clip((max(s[1], s[3]) + reach) / sy + PAD + 1, 0, out.shape[0]))
            if i1 <= i0 or j1 <= j0:
                continue
            x, y = self.x[j0:j1, i0:i1] - s[0], self.y[j0:j1, i0:i1] - s[1]
            dx, dy = s[2] - s[0], s[3] - s[1]
            t = np.clip((x * dx + y * dy) / max(dx * dx + dy * dy, 1e-12), 0, 1)
            d = np.hypot(x - dx * t, y - dy * t)
            out[j0:j1, i0:i1] = np.maximum(out[j0:j1, i0:i1], np.clip((w * 0.5 - d) / sx + 0.5, 0, 1))
        return out

    def scratches(self, n, length, width, seed=0, slant=None):
        r = random.Random(seed)
        segs = []
        for _ in range(n):
            a = r.uniform(0, TAU) if slant is None else r.gauss(slant, 0.25)
            ln = length * r.uniform(0.2, 1.0) ** 1.5
            x, y = r.uniform(0, self.wm), r.uniform(0, self.hm)
            bend = r.uniform(-0.25, 0.25)
            for k in range(3):
                nx, ny = x + math.cos(a) * ln / 3, y + math.sin(a) * ln / 3
                segs.append((x, y, nx, ny, width * r.uniform(0.5, 1.3)))
                x, y, a = nx, ny, a + bend
        return self.lines(segs, width)

    # -------------------------------------------- fifty years, as things you can call

    def fields(self):
        """Noise at three sizes: the hand, the finger, the fingertip."""
        s = self.seed
        self.n1 = fbm(self.P, 28, 4, s)
        self.n2 = fbm(self.P, 110, 4, s + 11)
        self.n3 = fbm(self.P, 520, 3, s + 23)

    def rust(self, amount, seed=0, scale=1.0, flakes=0.00022):
        """`amount` about 0 sound, 0.5 half gone, 1 all of it. Returns where it is."""
        a = amount + self.n2 * 0.42 + self.n3 * 0.22 + self.n1 * 0.15
        m = smooth(0.42, 0.56, a)
        # The stain reaches further than the rust does.
        self.stain(smooth(0.16, 0.5, a) * (1 - m) * 0.75, (0.62, 0.36, 0.2))
        tone = fbm(self.P, 75 * scale, 4, seed + 31)
        fine = fbm(self.P, 700 * scale, 2, seed + 41)
        col = lerp(rgb(0.024, 0.0115, 0.0080), rgb(0.105, 0.037, 0.0145), smooth(-0.45, 0.4, tone + fine * 0.6)[..., None])
        col = lerp(col, rgb(0.235, 0.090, 0.026), (smooth(0.04, 0.50, fbm(self.P, 160 * scale, 3, seed + 53) + fine * 0.45) * 0.85)[..., None])
        # It lifts in scales, and where a scale has dropped off the pit under it is nearly black.
        d1, d2, who = cells(self.P + 0.0012 * np.stack([self.n2, self.n3, self.n1], -1), 170 * scale, seed)
        crust = np.clip(d2 - d1, 0, 0.30) / 0.30
        pit = (who > 0.72) * smooth(0.2, 0.7, crust)
        col = col * (1 - 0.62 * pit - 0.35 * (1 - crust))[..., None]
        self.layer(m, col, 0.93, 0.0)
        self.h += m * (crust * flakes * (0.35 + who) * 1.5 + fine * flakes * 1.1 - pit * flakes * 1.6) - m * flakes * 0.4
        return m

    def dust(self, amount=1.0, col=(0.172, 0.152, 0.120), seed=0):
        """What settled: thick on what faces up, a film on the rest."""
        k = np.clip(smooth(0.15, 0.95, self.up) * 0.85 + 0.1 + self.n2 * 0.16 + self.n3 * 0.14, 0, 1) * amount
        self.layer(k, np.asarray(col, F) * (1 + self.n3[..., None] * 0.18), 0.98, 0.0, 0.00006)
        return k

    def finish(self):
        """Colour, tangent-space normal and occlusion-roughness-metal, as three images."""
        hollow = blur(self.h, 3) - self.h
        ao = self.ao * np.clip(1 - hollow * self.pits, 0.45, 1.0)
        gx = np.gradient(self.h, axis=1) / self.mu
        gy = np.gradient(self.h, axis=0) / self.mv
        n = np.stack([-gx, -gy, np.ones_like(gx)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        return np.clip(self.col, 0.004, 0.9), n * 0.5 + 0.5, np.stack([ao, np.clip(self.rough, 0.04, 1), np.clip(self.metal, 0, 1)], -1)


# ---------------------------------------------------------------- surfaces

def fillet(points, segs=3):
    """An outline with rounded corners. `points`: (x, y[, radius])."""
    out = []
    for i, p in enumerate(points):
        r = p[2] if len(p) > 2 else 0.0
        if r <= 0 or i in (0, len(points) - 1):
            out.append((p[0], p[1]))
            continue
        a, b, c = np.array(points[i - 1][:2], float), np.array(p[:2], float), np.array(points[i + 1][:2], float)
        u, w = a - b, c - b
        lu, lw = np.linalg.norm(u), np.linalg.norm(w)
        r = min(r, lu * 0.49, lw * 0.49)
        p0, p2 = b + u / lu * r, b + w / lw * r
        for k in range(segs + 1):
            t = k / segs
            out.append(tuple((1 - t) ** 2 * p0 + 2 * t * (1 - t) * b + t * t * p2))
    return out


class Turned:
    """An outline (radius, height) turned about y. `round_` may replace the circle: angle share -> (x, z, nx, nz),
    and then the outline's first number is how far out from that line it lies."""

    def __init__(self, name, outline, dens=1.0, around=None, length=None):
        self.o = np.array(outline, F)
        step = np.hypot(*(np.diff(self.o, axis=0).T))
        self.t = np.concatenate([[0], np.cumsum(step)]) / step.sum()
        self.around = around
        wide = length if length else TAU * float(self.o[:, 0].max())
        self.chart = Chart(name, wide, float(step.sum()), self.pos, dens, True)

    def pos(self, u, v):
        r = np.interp(v, self.t, self.o[:, 0])
        y = np.interp(v, self.t, self.o[:, 1])
        if self.around:
            x, z, nx, nz = self.around(u)
            return np.stack([x + nx * r, y, z + nz * r], -1)
        a = np.asarray(u) * TAU
        return np.stack([np.sin(a) * r, y, np.cos(a) * r], -1)

    def v_at(self, y, after=0.0):
        """Where along the outline the height `y` is first reached."""
        vs = np.linspace(after, 1, 2000)
        ys = np.interp(vs, self.t, self.o[:, 1])
        return float(vs[np.argmin(np.abs(ys - y))])


def rounded_rect(w, d, r, segs=4, cuts=3):
    """The line round a box with rounded corners: a function of 0..1, its length, and where to put the vertices."""
    hw, hd = w / 2 - r, d / 2 - r
    legs = [2 * hd, r * math.pi / 2, 2 * hw, r * math.pi / 2, 2 * hd, r * math.pi / 2, 2 * hw, r * math.pi / 2]
    # from the front right corner, up the right side, round the back
    start = [(w / 2, hd), None, (hw, -d / 2), None, (-w / 2, -hd), None, (-hw, d / 2), None]
    way = [(0, -1), None, (-1, 0), None, (0, 1), None, (1, 0), None]
    face = [(1, 0), None, (0, -1), None, (-1, 0), None, (0, 1), None]
    mids = [None, (hw, -hd, 0.0), None, (-hw, -hd, 0.5), None, (-hw, hd, 1.0), None, (hw, hd, 1.5)]
    total = sum(legs)
    ends = np.cumsum([0] + legs) / total

    def f(u):
        u = np.asarray(u, F) % 1.0
        x, z, nx, nz = (np.zeros(u.shape, F) for _ in range(4))
        for i in range(8):
            m = (u >= ends[i]) & (u <= ends[i + 1])
            t = (u - ends[i]) / max(ends[i + 1] - ends[i], 1e-9)
            if i % 2 == 0:
                x = np.where(m, start[i][0] + way[i][0] * t * legs[i], x)
                z = np.where(m, start[i][1] + way[i][1] * t * legs[i], z)
                nx, nz = np.where(m, face[i][0], nx), np.where(m, face[i][1], nz)
            else:
                a = mids[i][2] * math.pi + t * math.pi / 2
                ca, sa = np.cos(a), -np.sin(a)
                x, z = np.where(m, mids[i][0] + ca * r, x), np.where(m, mids[i][1] + sa * r, z)
                nx, nz = np.where(m, ca, nx), np.where(m, sa, nz)
        return x, z, nx, nz

    us = []
    for i in range(8):
        n = cuts if i % 2 == 0 else segs
        us += [lerp(ends[i], ends[i + 1], k / n) for k in range(n)]
    return f, total, us + [1.0]


def flat(name, w, d, dens=1.0, y=0.0):
    """A patch lying flat, seen from above: u to the right, v away from you."""
    return Chart(name, w, d, lambda u, v: np.stack([(u - 0.5) * w, np.zeros_like(u) + y, (0.5 - v) * d], -1), dens)


# ---------------------------------------------------------------- triangles

class Mesh:
    def __init__(self, name, crease=38):
        self.name, self.crease = name, math.cos(math.radians(crease))
        self.v, self.uv, self.c, self.f = [], [], [], []

    def p(self, co, chart, u, v, col=(1, 1, 1, 1)):
        self.v.append(np.array(co, float))
        self.uv.append((chart, float(u), float(v)))
        self.c.append(tuple(col) + (1.0,) * (4 - len(col)))
        return len(self.v) - 1

    def face(self, *ids):
        ids = [k for i, k in enumerate(ids) if k != ids[i - 1]]
        if len(ids) >= 3:
            self.f.append(tuple(ids))

    def rows(self, rows, flip=False):
        for a, b in zip(rows, rows[1:]):
            for i in range(len(a) - 1):
                q = (a[i], a[i + 1], b[i + 1], b[i])
                self.face(*(reversed(q) if flip else q))

    def skin(self, chart, us, vs, warp=None, col=None, flip=False, pos=None):
        """Triangles over a chart, at these stops along and up it."""
        rows = []
        for v in vs:
            at = np.asarray((pos or chart.pos)(np.array(us, F), np.full(len(us), v, F)))
            row = []
            for u, q in zip(us, at):
                q = np.array(q, float)
                c = col(u, v, q) if col else (1, 1, 1, 1)
                row.append(self.p(warp(q) if warp else q, chart, u, v, c))
            rows.append(row)
        self.rows(rows, flip)
        return rows

    def turned(self, t, n=28, warp=None, col=None, keep=None, lo=0.0, hi=1.0, us=None):
        """A Turned surface, one ring per corner of its outline."""
        vs = [lo] + [float(v) for v in t.t if lo + 1e-4 < v < hi - 1e-4] + [hi]
        if keep:
            vs = [v for i, v in enumerate(vs) if i in (0, len(vs) - 1) or keep(v)]
        return self.skin(t.chart, us or [i / n for i in range(n + 1)], vs, warp, col)

    def sheet(self, chart, nu, nv, inside, place, thick, col=None, seed=0, jitter=0.25, back=None):
        """A sheet with a torn outline and two sides. `inside(u, v)` > 0 is where there is any of it;
        `place(u, v)` puts it in the room; the far side lies `thick` below. `back`: a chart for that side."""
        r = random.Random(seed)
        g = {}
        for j in range(nv + 1):
            for i in range(nu + 1):
                u = i / nu + (r.uniform(-jitter, jitter) / nu if 0 < i < nu else 0)
                v = j / nv + (r.uniform(-jitter, jitter) / nv if 0 < j < nv else 0)
                g[i, j] = (u, v, float(inside(u, v)))
        ids, at, tris = {}, {}, []

        def make(u, v):
            k = (round(u, 5), round(v, 5))
            if k not in ids:
                ids[k] = self.p(place(u, v), chart, u, v, col(u, v) if col else (1, 1, 1, 1))
                at[ids[k]] = (u, v)
            return ids[k]

        def cut(a, b):
            t = min(max(a[2] / (a[2] - b[2]), 0.04), 0.96)
            return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), 0.0)

        for j in range(nv):
            for i in range(nu):
                a, b, c, d = g[i, j], g[i + 1, j], g[i + 1, j + 1], g[i, j + 1]
                for tri in ((a, b, c), (a, c, d)) if (i + j) % 2 else ((a, b, d), (b, c, d)):
                    poly = []
                    for p, q in zip(tri, tri[1:] + tri[:1]):
                        if p[2] > 0:
                            poly.append(p)
                        if (p[2] > 0) != (q[2] > 0):
                            poly.append(cut(p, q))
                    if len(poly) >= 3:
                        f = [make(q[0], q[1]) for q in poly]
                        tris.append(f)
                        self.face(*f)
        nrm = {}
        for f in tris:
            a, b, c = self.v[f[0]], self.v[f[1]], self.v[f[2]]
            n = np.cross(b - a, c - a)
            for i in f:
                nrm[i] = nrm.get(i, np.zeros(3)) + n
        under = {}
        for i, n in nrm.items():
            down = n / max(np.linalg.norm(n), 1e-12) * thick
            under[i] = self.p(self.v[i] - down, back or chart, at[i][0], at[i][1], self.c[i])
        edges = {}
        for f in tris:
            self.face(*[under[i] for i in reversed(f)])
            for a, b in zip(f, f[1:] + f[:1]):
                edges[a, b] = 1
        for a, b in edges:
            if (b, a) not in edges:
                q = [self.p(self.v[i], chart, *at[i if i in at else None], self.c[i]) for i in (b, a)]
                q += [self.p(self.v[under[i]], chart, *at[i], self.c[i]) for i in (a, b)]
                self.face(*q)

    def slab(self, chart, outline, holes, y0, y1, bevel, xf, uv):
        """A plate cut to an outline (points in x, z, counter-clockwise from above), with holes and broken edges.
        `xf(p)` puts it in place, `uv(x, z)` finds it on the chart."""
        import bmesh
        loops = [np.array(outline, float)] + [np.array(h, float)[::-1] for h in holes]

        def inset(pts, by):
            a, b = np.roll(pts, 1, 0), np.roll(pts, -1, 0)
            d0, d1 = pts - a, b - pts
            d0 /= np.linalg.norm(d0, axis=1, keepdims=True) + 1e-12
            d1 /= np.linalg.norm(d1, axis=1, keepdims=True) + 1e-12
            n = np.stack([d0[:, 1] + d1[:, 1], -(d0[:, 0] + d1[:, 0])], 1)
            n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
            return pts - n * by

        ins = [inset(p, bevel) for p in loops]
        for side in (1, -1):
            bm = bmesh.new()
            edges = []
            for p in ins:
                vs = [bm.verts.new((q[0], q[1], 0)) for q in p]
                edges += [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
            bmesh.ops.triangle_fill(bm, edges=edges, use_beauty=True, use_dissolve=False)
            bm.verts.index_update()
            y = y1 if side > 0 else y0
            ids = [self.p(xf(np.array([v.co.x, y, v.co.y])), chart, *uv(v.co.x, v.co.y)) for v in bm.verts]
            for f in bm.faces:
                q = [ids[v.index] for v in f.verts]
                a, b, c = (f.verts[k].co for k in range(3))
                ccw = (b - a).cross(c - a).z > 0        # in x, z: counter-clockwise there is clockwise from above
                self.face(*(q if ccw != (side > 0) else reversed(q)))
            bm.free()
        for p, q in zip(loops, ins):
            n = len(p)
            rings = []
            for pts, y in ((q, y1), (p, y1 - bevel), (p, y0 + bevel), (q, y0)):
                rings.append([self.p(xf(np.array([pts[i % n][0], y, pts[i % n][1]])), chart, *uv(pts[i % n][0], pts[i % n][1])) for i in range(n + 1)])
            self.rows(rings, flip=False)

    def tube(self, chart, points, radius, sides=8, every=0, twist=0.0, caps=True, col=None):
        """A tube along points. `radius` a number or one per point. `every`: how many steps one chart covers
        before it starts again (0: the whole length)."""
        pts = np.array(points, float)
        n = len(pts)
        rad = np.full(n, radius, float) if np.isscalar(radius) else np.array(radius, float)
        tan = np.gradient(pts, axis=0)
        tan /= np.linalg.norm(tan, axis=1, keepdims=True) + 1e-12
        ref = np.array([0.13, 1.0, 0.07]) if abs(tan[0][1]) < 0.9 else np.array([1.0, 0.1, 0.05])
        side = np.cross(ref, tan[0])
        side /= np.linalg.norm(side)
        every = every or n - 1
        gone, ring = 0.0, None
        for i in range(n):
            side = side - tan[i] * side.dot(tan[i])
            side /= np.linalg.norm(side) + 1e-12
            up = np.cross(tan[i], side)
            if i:
                gone += np.linalg.norm(pts[i] - pts[i - 1])
            around = []
            for k in range(sides + 1):
                a = TAU * k / sides + twist * gone
                around.append(pts[i] + (side * math.cos(a) + up * math.sin(a)) * rad[i])
            c = col(i / (n - 1)) if col else (1, 1, 1, 1)
            if ring is not None:
                self.rows([ring, [self.p(q, chart, k / sides, ((i - 1) % every + 1) / every, c) for k, q in enumerate(around)]])
            ring = [self.p(q, chart, k / sides, (i % every) / every, c) for k, q in enumerate(around)]
        if caps:
            for i, back in ((0, True), (n - 1, False)):
                t = tan[i] * (-1 if back else 1)
                s = np.cross(ref, t)
                s /= np.linalg.norm(s) + 1e-12
                u2 = np.cross(t, s)
                mid = self.p(pts[i] + t * rad[i] * 0.25, chart, 0.5, 0.5)
                ids = [self.p(pts[i] + (s * math.cos(TAU * k / sides) + u2 * math.sin(TAU * k / sides)) * rad[i], chart, 0.5 + 0.3 * math.cos(TAU * k / sides), 0.5 + 0.1 * math.sin(TAU * k / sides)) for k in range(sides)]
                for k in range(sides):
                    self.face(mid, ids[k], ids[(k + 1) % sides])

    def tris(self):
        return sum(len(f) - 2 for f in self.f)

    def bake_normals(self):
        """One normal per corner: smooth across seams where the surface is, sharp where it folds."""
        fn = []
        for f in self.f:
            a = self.v[f[0]]
            n = sum((np.cross(self.v[f[i]] - a, self.v[f[i + 1]] - a) for i in range(1, len(f) - 1)), np.zeros(3))
            fn.append(n)
        at = {}
        for i, f in enumerate(self.f):
            for k in f:
                at.setdefault(tuple(np.round(self.v[k], 5)), []).append(i)
        out = []
        unit = [n / max(np.linalg.norm(n), 1e-14) for n in fn]
        for i, f in enumerate(self.f):
            for k in f:
                n = sum((fn[j] for j in at[tuple(np.round(self.v[k], 5))] if unit[j].dot(unit[i]) > self.crease), np.zeros(3))
                size = np.linalg.norm(n)
                out.append(n / size if size > 1e-14 else unit[i])
        return out

    def to_blender(self, mat, uv_of):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([(v[0], -v[2], v[1]) for v in self.v], [], self.f)
        me.materials.append(mat)
        layer = me.uv_layers.new(name="UVMap")
        cols = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        for i, c in enumerate(self.c):
            cols.data[i].color = c
        li = 0
        for f in self.f:
            for k in f:
                layer.data[li].uv = uv_of(self.uv[k])
                li += 1
        me.validate(clean_customdata=False)
        me.normals_split_custom_set([(n[0], -n[2], n[1]) for n in self.bake_normals()])
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


# ---------------------------------------------------------------- one page for many things

class Page:
    """Charts packed on one square of texture."""

    def __init__(self, name, size=1024):
        self.name, self.size, self.charts = name, size, []

    def add(self, chart, paint=None):
        chart.paint = paint or chart.paint
        chart.page = self
        self.charts.append(chart)
        return chart

    def pack(self):
        s = 4000.0       # texels per metre
        while s > 100 and not self._try(s):
            s *= 0.985
        self.px_m = s
        print("page %s: %.1f texels to the centimetre, %d charts" % (self.name, s / 100, len(self.charts)))

    def _try(self, s):
        todo = []
        for c in self.charts:
            c.size = (max(int(round(c.wm * s * c.dens)), 8), max(int(round(c.hm * s * c.dens)), 8))
            todo.append(c)
        todo.sort(key=lambda c: (-c.size[1], -c.size[0]))
        # Skyline: put each where it lies lowest.
        sky = [0] * self.size
        for c in todo:
            w, h = c.size[0] + 2 * PAD, c.size[1] + 2 * PAD
            if w > self.size:
                return False
            best = None
            x = 0
            while x + w <= self.size:
                y = max(sky[x:x + w])
                if best is None or y < best[0]:
                    best = (y, x)
                x += 4
            if best[0] + h > self.size:
                return False
            c.at = (best[1] + PAD, best[0] + PAD)
            for i in range(best[1], best[1] + w):
                sky[i] = best[0] + h
        return True

    def uv(self, c, u, v):
        return ((c.at[0] + u * c.size[0]) / self.size, (c.at[1] + v * c.size[1]) / self.size)

    def render(self, only=None, trees=None, cache=None):
        n = self.size
        maps = [np.zeros((n, n, 3), F) + 0.2, np.zeros((n, n, 3), F) + np.array([0.5, 0.5, 1], F), np.zeros((n, n, 3), F) + np.array([1, 0.8, 0], F)]
        if cache and os.path.exists(cache):
            old = np.load(cache)
            if old["key"] == self.key():
                maps = [old["a"], old["b"], old["c"]]
            else:
                only = None
        for c in self.charts:
            if only and not any(c.name.startswith(o) for o in only):
                continue
            c.begin(self.px_m)
            if trees and c.occlude and trees.get(c.name):
                c.ao = occlusion(c, trees[c.name])
            c.fields()
            c.paint(c)
            x, y = c.at[0] - PAD, c.at[1] - PAD
            for m, got in zip(maps, c.finish()):
                m[y:y + got.shape[0], x:x + got.shape[1]] = got
            for k in ("P", "N", "col", "rough", "metal", "h", "ao", "u", "v", "x", "y", "mu", "mv", "n1", "n2", "n3", "up"):
                setattr(c, k, None)
        if cache:
            np.savez(cache, key=self.key(), a=maps[0], b=maps[1], c=maps[2])
        return maps

    def key(self):
        return "%s %.2f %s" % (self.name, self.px_m, [(c.name, c.at, c.size) for c in self.charts])


def occlusion(c, tree, rays=40, step=7, reach=0.05):
    """How much of the air each spot sees, traced coarsely and spread out again."""
    h, w = c.u.shape
    js, is_ = np.arange(step // 2, h, step), np.arange(step // 2, w, step)
    got = np.ones((len(js), len(is_)), F)
    rng = np.random.default_rng(5)
    d = rng.normal(size=(rays, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    for a, j in enumerate(js):
        for b, i in enumerate(is_):
            n = c.N[j, i]
            q = d + n * 1.02
            q /= np.linalg.norm(q, axis=1, keepdims=True)
            at = Vector((c.P[j, i] + n * 0.0011).tolist())
            shut = 0.0
            for r in q:
                hit = tree.ray_cast(at, Vector(r.tolist()), reach)
                if hit[0] is not None:
                    shut += 1 - (hit[3] / reach) * 0.7
            got[a, b] = 1 - shut / rays
    fj, fi = np.interp(np.arange(h), js, np.arange(len(js))), np.interp(np.arange(w), is_, np.arange(len(is_)))
    j0, i0 = np.minimum(fj.astype(int), len(js) - 2 if len(js) > 1 else 0), np.minimum(fi.astype(int), len(is_) - 2 if len(is_) > 1 else 0)
    j1, i1 = np.minimum(j0 + 1, len(js) - 1), np.minimum(i0 + 1, len(is_) - 1)
    tj, ti = np.clip(fj - j0, 0, 1)[:, None], np.clip(fi - i0, 0, 1)[None, :]
    out = lerp(lerp(got[np.ix_(j0, i0)], got[np.ix_(j0, i1)], ti), lerp(got[np.ix_(j1, i0)], got[np.ix_(j1, i1)], ti), tj)
    return blur(out.astype(F), 2)


def tree_of(meshes):
    vs, fs = [], []
    for m in meshes:
        base = len(vs)
        vs += [Vector(v.tolist()) for v in m.v]
        fs += [tuple(i + base for i in f) for f in m.f]
    return BVHTree.FromPolygons(vs, fs) if fs else None


def to_srgb(a):
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * np.power(np.maximum(a, 1e-6), 1 / 2.4) - 0.055)


def save(a, path, quality=93):
    h, w = a.shape[:2]
    img = bpy.data.images.new("out", w, h, alpha=False, float_buffer=False)
    img.colorspace_settings.name = "Non-Color"
    px = np.ones((h, w, 4), F)
    px[..., :3] = np.clip(a, 0, 1)
    img.pixels.foreach_set(px.ravel())
    img.file_format = "JPEG" if path.endswith("jpg") else "PNG"
    img.save(filepath=path, quality=quality)
    bpy.data.images.remove(img)


# ---------------------------------------------------------------- a hand to write with

# Letters as strokes on a line: x to the right, 0 the line, 1 the height of a small letter, 1.9 of a tall one.
HAND = {
    "a": ("0.75,0.85 0.4,1.0 0.08,0.55 0.3,0.02 0.72,0.45", "0.78,0.95 0.74,0.3 0.95,0.02"),
    "b": ("0.12,1.9 0.1,0.05", "0.1,0.6 0.45,1.0 0.75,0.55 0.45,0.0 0.1,0.12"), "c": ("0.7,0.85 0.4,1.0 0.08,0.5 0.35,0.0 0.72,0.15",),
    "d": ("0.72,0.8 0.35,0.98 0.08,0.45 0.35,0.0 0.72,0.4", "0.78,1.9 0.74,0.3 0.92,0.02"), "e": ("0.1,0.52 0.68,0.62 0.42,1.0 0.08,0.5 0.35,0.0 0.74,0.18",),
    "f": ("0.7,1.75 0.42,1.85 0.3,1.3 0.28,0.0", "0.05,1.0 0.6,1.04"), "g": ("0.72,0.85 0.38,1.0 0.08,0.55 0.35,0.08 0.72,0.5", "0.76,0.95 0.72,-0.5 0.35,-0.8 0.05,-0.55"),
    "h": ("0.12,1.9 0.1,0.0", "0.1,0.55 0.45,1.0 0.7,0.7 0.7,0.0"), "i": ("0.12,0.98 0.1,0.2 0.25,0.0", "0.14,1.42 0.16,1.46"),
    "j": ("0.3,0.98 0.28,-0.5 0.0,-0.75", "0.32,1.42 0.34,1.46"), "k": ("0.12,1.9 0.1,0.0", "0.65,1.0 0.14,0.45 0.7,0.0"), "l": ("0.14,1.9 0.1,0.25 0.28,0.0",),
    "m": ("0.08,0.98 0.08,0.0", "0.08,0.6 0.35,1.0 0.5,0.7 0.5,0.0", "0.5,0.6 0.8,1.0 0.95,0.7 0.95,0.0"), "n": ("0.08,0.98 0.08,0.0", "0.08,0.55 0.42,1.0 0.68,0.7 0.68,0.0"),
    "o": ("0.42,1.0 0.08,0.55 0.38,0.0 0.75,0.45 0.42,1.0 0.3,0.98",), "p": ("0.1,0.98 0.08,-0.8", "0.1,0.6 0.45,1.0 0.75,0.55 0.42,0.02 0.1,0.15"),
    "q": ("0.72,0.85 0.38,1.0 0.08,0.5 0.35,0.03 0.72,0.45", "0.76,0.98 0.72,-0.8 0.95,-0.6"), "r": ("0.1,0.98 0.1,0.0", "0.1,0.5 0.35,0.95 0.6,0.9"),
    "s": ("0.62,0.85 0.35,1.0 0.14,0.75 0.55,0.35 0.4,0.0 0.05,0.12",), "t": ("0.3,1.55 0.26,0.25 0.5,0.0 0.65,0.1", "0.02,1.02 0.6,1.06"),
    "u": ("0.08,0.98 0.1,0.2 0.38,0.0 0.68,0.4", "0.72,0.98 0.7,0.2 0.88,0.0"), "v": ("0.05,0.98 0.35,0.0 0.68,1.0",), "w": ("0.04,0.98 0.25,0.0 0.48,0.75 0.7,0.0 0.95,1.0",),
    "x": ("0.08,0.98 0.68,0.0", "0.68,0.98 0.05,0.0"), "y": ("0.08,0.98 0.38,0.15", "0.72,0.98 0.4,0.1 0.1,-0.8"), "z": ("0.08,0.95 0.68,0.95 0.08,0.0 0.72,0.03",),
    "A": ("0.02,0.0 0.45,1.85 0.88,0.0", "0.18,0.65 0.72,0.68"), "B": ("0.1,1.8 0.1,0.0", "0.1,1.8 0.7,1.5 0.12,0.98 0.8,0.55 0.1,0.0"), "C": ("0.85,1.55 0.45,1.85 0.06,0.9 0.45,0.0 0.88,0.3",),
    "D": ("0.1,1.8 0.1,0.0", "0.08,1.8 0.85,1.4 0.85,0.45 0.08,0.0"), "E": ("0.75,1.8 0.1,1.78 0.1,0.02 0.78,0.02", "0.1,0.95 0.62,0.98"),
    "F": ("0.75,1.8 0.1,1.78 0.1,0.0", "0.1,0.95 0.62,0.98"), "G": ("0.85,1.55 0.45,1.85 0.06,0.9 0.45,0.0 0.86,0.35 0.86,0.85 0.5,0.83",), "H": ("0.1,1.82 0.1,0.0", "0.82,1.82 0.82,0.0", "0.1,0.95 0.82,0.98"),
    "I": ("0.15,1.82 0.13,0.0",), "L": ("0.1,1.82 0.1,0.03 0.75,0.03",), "M": ("0.08,0.0 0.12,1.8", "0.12,1.8 0.5,0.7", "0.5,0.7 0.9,1.82", "0.9,1.82 0.95,0.0"), "N": ("0.1,0.0 0.1,1.8", "0.1,1.8 0.8,0.05", "0.8,0.05 0.82,1.85"),
    "O": ("0.5,1.85 0.06,1.0 0.45,0.0 0.95,0.8 0.5,1.85 0.35,1.8",), "P": ("0.1,1.8 0.1,0.0", "0.1,1.8 0.8,1.5 0.7,0.95 0.1,0.85"), "Q": ("0.5,1.85 0.06,1.0 0.45,0.0 0.95,0.8 0.5,1.85", "0.55,0.4 1.0,-0.15"),
    "R": ("0.1,1.8 0.1,0.0", "0.1,1.8 0.78,1.5 0.65,1.0 0.1,0.9", "0.35,0.9 0.85,0.0"), "S": ("0.78,1.55 0.42,1.85 0.12,1.4 0.75,0.6 0.4,0.0 0.05,0.3",), "T": ("0.02,1.8 0.88,1.82", "0.45,1.8 0.43,0.0"),
    "U": ("0.08,1.82 0.12,0.4 0.45,0.0 0.82,0.4 0.84,1.82",), "W": ("0.04,1.82 0.3,0.0 0.55,1.2 0.8,0.0 1.08,1.85",), "Y": ("0.05,1.82 0.45,0.9", "0.88,1.82 0.42,0.8 0.38,0.0"),
    "0": ("0.4,1.8 0.08,0.9 0.4,0.0 0.72,0.9 0.4,1.8",), "1": ("0.1,1.4 0.35,1.8 0.33,0.0",), "2": ("0.08,1.45 0.4,1.85 0.68,1.4 0.08,0.04 0.8,0.05",), "3": ("0.1,1.7 0.6,1.6 0.3,1.0 0.7,0.5 0.1,0.05",),
    "4": ("0.55,1.8 0.05,0.6 0.8,0.62", "0.6,1.2 0.58,0.0"), "5": ("0.7,1.8 0.15,1.8 0.12,1.05 0.65,0.9 0.6,0.15 0.05,0.05",), "6": ("0.6,1.8 0.1,0.8 0.35,0.0 0.65,0.5 0.12,0.6",), "7": ("0.05,1.8 0.7,1.8 0.25,0.0",),
    "8": ("0.4,1.0 0.1,1.45 0.4,1.85 0.68,1.45 0.1,0.45 0.4,0.0 0.72,0.45 0.4,1.0",), "9": ("0.65,1.3 0.35,1.8 0.1,1.3 0.6,1.15 0.55,0.0",),
    ".": ("0.1,0.02 0.13,0.05",), ",": ("0.14,0.08 0.06,-0.25",), "-": ("0.05,0.6 0.6,0.64",), "'": ("0.1,1.85 0.06,1.5",), "!": ("0.1,1.8 0.1,0.55", "0.1,0.03 0.12,0.06"),
}


def write(text, x, y, size, seed=0, slant=0.12, width=0.00045, loose=1.0, gap=0.36):
    """Handwriting as line segments. `size`: metres from the line to the top of a small letter."""
    r = random.Random(seed)
    segs = []
    lean = 0.0
    for ch in text:
        if ch == " ":
            x += size * r.uniform(0.62, 0.85)
            continue
        strokes = HAND.get(ch, HAND["-"])
        wide = 0.0
        k = size * (1 + r.uniform(-0.09, 0.09) * loose)
        lean = lean * 0.7 + r.uniform(-0.08, 0.08) * loose
        drop = r.uniform(-0.09, 0.09) * size * loose
        for s in strokes:
            pts = [tuple(map(float, q.split(","))) for q in s.split()]
            wide = max(wide, max(p[0] for p in pts))
            pts = [(p[0] + r.uniform(-0.035, 0.035) * loose, p[1] + r.uniform(-0.035, 0.035) * loose) for p in pts]
            fine = []
            for i in range(len(pts) - 1):
                p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
                for q in range(5):
                    t = q / 5
                    fine.append(tuple(0.5 * (2 * p1[a] + (p2[a] - p0[a]) * t + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * t * t
                                             + (3 * p1[a] - p0[a] - 3 * p2[a] + p3[a]) * t ** 3) for a in (0, 1)))
            fine.append(pts[-1])
            press = r.uniform(0.85, 1.15)
            for i, (a, b) in enumerate(zip(fine, fine[1:])):
                t = i / max(len(fine) - 1, 1)
                segs.append((x + (a[0] + a[1] * (slant + lean)) * k, y + drop + a[1] * k, x + (b[0] + b[1] * (slant + lean)) * k, y + drop + b[1] * k,
                             width * press * (1.12 - 0.4 * t)))
        x += (wide + gap) * k * r.uniform(0.92, 1.06)
    return segs, x


def greek(c, x0, x1, top, rows, pitch, size, seed=0, ragged=0.2):
    """Print too far gone to read: words as rows of little uprights, as (x0, y0, x1, y1, w)."""
    r = random.Random(seed)
    segs = []
    for k in range(rows):
        y = top - k * pitch
        x = x0
        end = x1 - r.uniform(0, ragged) * (x1 - x0)
        while x < end:
            for _ in range(r.randint(2, 8)):
                if x > end:
                    break
                tall = size * r.choice([0.65, 0.65, 0.65, 1.0])
                kind = r.random()
                w = size * 0.17
                segs.append((x, y, x, y + tall, w))
                if kind < 0.6:
                    segs.append((x, y + tall * r.choice([0, 0.5, 1]), x + size * 0.38, y + tall * r.choice([0, 0.5, 1]), w * 0.8))
                if kind < 0.35:
                    segs.append((x + size * 0.38, y, x + size * 0.38, y + tall * 0.9, w))
                x += size * r.uniform(0.55, 0.75)
            x += size * 0.5
    return segs
