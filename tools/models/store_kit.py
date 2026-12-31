"""Shared bits for the storeroom models: a mesh you write in the game's own axes
(x right, y up, z towards you), sheets with torn outlines and a real thickness,
punched steel, and shade baked into the vertex colours.

Vertex colour is what the shaders read:  red    how open the spot is to the air (1 open, 0 shut in)
                                         green  how far gone it is (steel: rusted, board and paper: dirty)
                                         blue   how much dust has settled
                                         alpha  what it is made of, where one mesh carries two skins
"""
import math
import os
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "models", "own", "store"))


def wobble(p, scale=1.0, seed=0.0, octaves=3):
    """Smooth noise about 0, roughly -1..1, at a point."""
    q = Vector(p) * scale + Vector((seed * 13.7, seed * 7.1, seed * 3.3))
    s, amp, total = 0.0, 1.0, 0.0
    for _ in range(octaves):
        s += noise.noise(q) * amp
        total += amp
        q = q * 2.03 + Vector((5.2, 1.3, 9.1))
        amp *= 0.5
    return s / total * 1.7


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


# The corridor's way of cutting a torn sheet (tools/models/corridor_walls.py): outlines of a field, thinned, then filled.

def contours(a, G):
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
        loops.append(np.stack([(i + np.where(vert, 0, t)) * G, (j + np.where(vert, t, 0)) * G], 1))
    return loops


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


class Field:
    """Numbers on a grid over a wall, `g` metres apart: a[j, i] is at (i * g, j * g)."""

    def __init__(self, a, g):
        self.a, self.g = a, g

    def __call__(self, s, y):
        h, w = self.a.shape
        u, v = min(max(s / self.g, 0.0), w - 1.001), min(max(y / self.g, 0.0), h - 1.001)
        i, j = int(u), int(v)
        f, k = u - i, v - j
        a = self.a
        return float((a[j, i] * (1 - f) + a[j, i + 1] * f) * (1 - k) + (a[j + 1, i] * (1 - f) + a[j + 1, i + 1] * f) * k)


class Shape:
    """Points, faces, a UV and three paint amounts per point. Points are never shared across a hard edge or a UV seam;
    normals are worked out at the end from where points coincide."""

    def __init__(self, name):
        self.name = name
        self.v, self.uv, self.c, self.f, self.m = [], [], [], [], []
        self.mats = []
        self.mat = 0

    def use(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        self.mat = self.mats.index(mat)
        return self

    def p(self, co, uv=(0, 0), wear=0.0, dust=0.0, kind=0.0):
        self.v.append(Vector(co))
        self.uv.append(uv)
        self.c.append((wear, dust, kind))
        return len(self.v) - 1

    def face(self, *ids):
        if len(set(ids)) >= 3:
            self.f.append(ids)
            self.m.append(self.mat)

    def strip(self, rows, closed=False, flip=False):
        """Skin rows of point ids, each the same length."""
        for a, b in zip(rows, rows[1:]):
            n = len(a)
            for i in range(n if closed else n - 1):
                j = (i + 1) % n
                self.face(*((a[i], b[i], b[j], a[j]) if flip else (a[i], a[j], b[j], b[i])))

    def move(self, fn, since=0):
        for i in range(since, len(self.v)):
            self.v[i] = Vector(fn(self.v[i]))

    def add(self, other, xf=Matrix.Identity(4)):
        base = len(self.v)
        self.v += [xf @ v for v in other.v]
        self.uv += other.uv
        self.c += other.c
        for f, m in zip(other.f, other.m):
            self.use(other.mats[m])
            self.f.append(tuple(i + base for i in f))
            self.m.append(self.mat)
        return self

    # ------------------------------------------------ pieces

    def lathe(self, profile, n=32, wear=0.0, squash=None, uv_r=None, dust=0.0):
        """Turn (radius, height[, wear]) about y. `squash(p)` may push points about."""
        rows, run = [], 0.0
        for k, q in enumerate(profile):
            if k:
                run += math.hypot(q[0] - profile[k - 1][0], q[1] - profile[k - 1][1])
            row = []
            for i in range(n + 1):
                a = math.tau * i / n
                co = Vector((math.sin(a) * q[0], q[1], math.cos(a) * q[0]))
                if squash:
                    co = Vector(squash(co))
                row.append(self.p(co, (a * (uv_r or profile[0][0] or 0.04), run), q[2] if len(q) > 2 else wear, dust))
            rows.append(row)
        self.strip(rows)
        return rows

    def sheet(self, nu, nv, inside, place, thick, uv, paint=None, back=True, rim_wear=1.0, edge_kind=None, jitter=0.0, seed=0, rims=0.0, rim_uv=0.003):
        """A sheet with a torn outline. `inside(u, v)` > 0 is where there is any; `place(u, v)` puts a point in the room;
        `uv(u, v)` and `paint(u, v)` -> (wear, dust, kind) colour it. The far side is `thick` behind along the surface."""
        r = random.Random(seed)
        gu = [[i / nu + (r.uniform(-jitter, jitter) / nu if 0 < i < nu else 0) for i in range(nu + 1)] for _ in range(nv + 1)]
        gv = [[j / nv + (r.uniform(-jitter, jitter) / nv if 0 < j < nv else 0) for i in range(nu + 1)] for j in range(nv + 1)]
        if rims:                 # a line close to each edge, so shade there stays there
            def lines(n):
                return [0.0, rims] + [i / n for i in range(1, n)] + [1 - rims, 1.0]
            row, col = lines(nu), lines(nv)
            nu, nv = len(row) - 1, len(col) - 1
            gu, gv = [row] * (nv + 1), [[v] * (nu + 1) for v in col]
        val = [[inside(gu[j][i], gv[j][i]) for i in range(nu + 1)] for j in range(nv + 1)]
        at, ids = {}, {}

        def make(u, v):
            key = (round(u, 6), round(v, 6))
            if key not in ids:
                w = paint(u, v) if paint else (0, 0, 0)
                ids[key] = self.p(place(u, v), uv(u, v), *w)
                at[ids[key]] = (u, v)
            return ids[key]

        def cut(a, b):
            t = a[2] / (a[2] - b[2])
            t = min(max(t, 0.03), 0.97)
            return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), 0.0)

        first = len(self.f)
        for j in range(nv):
            for i in range(nu):
                c = [(gu[y][x], gv[y][x], val[y][x]) for y, x in ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))]
                for tri in ((c[0], c[1], c[2]), (c[0], c[2], c[3])) if (i + j) % 2 else ((c[0], c[1], c[3]), (c[1], c[2], c[3])):
                    poly = []
                    for a, b in zip(tri, tri[1:] + tri[:1]):
                        if a[2] > 0:
                            poly.append(a)
                        if (a[2] > 0) != (b[2] > 0):
                            poly.append(cut(a, b))
                    if len(poly) >= 3:
                        self.face(*[make(q[0], q[1]) for q in poly])
        faces = self.f[first:]
        if not back or not faces:
            return faces
        only_rim = back == "rim"
        # Its own thickness: a back, and a broken edge round everything.
        nrm = {}
        for f in faces:
            a, b, c = self.v[f[0]], self.v[f[1]], self.v[f[2]]
            n = (b - a).cross(c - a)
            for i in f:
                nrm[i] = nrm.get(i, Vector()) + n
        under = {i: self.p(self.v[i] - nrm[i].normalized() * (thick(*at[i]) if callable(thick) else thick), self.uv[i], self.c[i][0], 0.0, self.c[i][2]) for i in nrm}
        used = {}
        for f in faces:
            for a, b in zip(f, f[1:] + f[:1]):
                used[(a, b)] = f
            if not only_rim:
                self.face(*[under[i] for i in reversed(f)])
        for a, b in used:
            if (b, a) not in used:
                # The picture folds over the edge square to it and back over the sheet: no slant, and never off its page.
                f, ua, ub = used[(a, b)], self.uv[a], self.uv[b]
                px, py = ua[1] - ub[1], ub[0] - ua[0]
                ln = math.hypot(px, py) or 1.0
                mid = (sum(self.uv[i][0] for i in f) / len(f), sum(self.uv[i][1] for i in f) / len(f))
                sign = 1.0 if px * (mid[0] - ua[0]) + py * (mid[1] - ua[1]) >= 0 else -1.0
                fold = (px / ln * sign, py / ln * sign)
                q = []
                for i, src in ((b, b), (a, a), (a, under[a]), (b, under[b])):
                    k = self.c[i][2] if edge_kind is None else edge_kind
                    w = 0.0 if src == i else rim_uv
                    q.append(self.p(self.v[src], (self.uv[i][0] + w * fold[0], self.uv[i][1] + w * fold[1]), rim_wear, 0.0, k))
                self.face(*q)
        return faces

    def torn(self, field, tol, least, place, thick, uv, paint, net=0.3, rings=(), rim_wear=1.0, seed=0):
        """What is left of a sheet: cut along the outline of `field` > 0, dense at the tears and loose elsewhere,
        with a broken edge `thick` deep. `place(s, y)` is a point on it; `paint(s, y)` gives (wear, dust, kind)."""
        a = field.a.copy()
        a[[0, -1], :] = -np.abs(a[[0, -1], :]) - 0.01
        a[:, [0, -1]] = -np.abs(a[:, [0, -1]]) - 0.01
        r = random.Random(seed)
        pts, edges = [], []
        for loop in contours(a, field.g):
            x, y = loop[:, 0], loop[:, 1]
            if abs(0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))) < least:
                continue
            q = simplify(loop, np.full(len(loop), tol))
            if len(q) < 3:
                continue
            n, m = len(pts), len(q)
            pts += [tuple(k) for k in q.tolist()]
            edges += [(n + i, n + (i + 1) % m) for i in range(m)]
            t = np.roll(q, -1, 0) - np.roll(q, 1, 0)
            inn = np.stack([-t[:, 1], t[:, 0]], 1) / np.maximum(np.hypot(*t.T), 1e-9)[:, None]
            for d, every in rings:
                pts += [tuple(k) for k in (q[::every] + inn[::every] * d).tolist() if field(k[0], k[1]) > 0.0]
        rim = len(pts)
        w, h = (a.shape[1] - 1) * field.g, (a.shape[0] - 1) * field.g
        for j in range(int(h / net) + 1):
            for i in range(int(w / net) + 1):
                q = ((i + 0.5 * (j % 2) + r.uniform(-0.25, 0.25)) * net, (j + 0.5 + r.uniform(-0.25, 0.25)) * net)
                if field(*q) > 0.02:
                    pts.append(q)
        v, _e, f, _ov, _oe, _of = delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 0, 1e-6, True)
        ids, used = {}, {}

        def at(i):
            if i not in ids:
                ids[i] = self.p(place(v[i].x, v[i].y), uv(v[i].x, v[i].y), *paint(v[i].x, v[i].y))
            return ids[i]
        for tri in f:
            c = [v[i] for i in tri]
            mid = (sum(k.x for k in c) / 3, sum(k.y for k in c) / 3)
            some = [field(*mid)] + [field(c[k].x * 0.6 + mid[0] * 0.4, c[k].y * 0.6 + mid[1] * 0.4) for k in range(3)]
            if sum(max(-0.3, min(0.3, k)) for k in some) <= 0:
                continue
            if (c[1].x - c[0].x) * (c[2].y - c[0].y) - (c[1].y - c[0].y) * (c[2].x - c[0].x) < 0:
                tri = tri[::-1]
            self.face(*[at(i) for i in tri])
            for k in range(3):
                used[(tri[k], tri[(k + 1) % 3])] = 1
        normal = {}
        for a0, b0 in used:
            if (b0, a0) in used:
                continue
            for i in (a0, b0):
                if i not in normal:
                    e = 0.004
                    p0 = Vector(place(v[i].x, v[i].y))
                    normal[i] = (Vector(place(v[i].x + e, v[i].y)) - p0).cross(Vector(place(v[i].x, v[i].y + e)) - p0).normalized()
            quad = []
            for i, d in ((b0, 0.0), (a0, 0.0), (a0, thick), (b0, thick)):
                p0 = self.v[ids[i]] - normal[i] * d
                quad.append(self.p(p0, (self.uv[ids[i]][0], self.uv[ids[i]][1] + d), rim_wear, self.c[ids[i]][1], self.c[ids[i]][2]))
            self.face(*quad)

    def punched(self, us, vs, slots, place, thick, wear, uv=None, slot=(0.0045, 0.0085, 0.0045), dust=0.0, segs=2, ends=True, skin=False):
        """Steel strip on the grid `us` x `vs` (metres). `slots`: {(i, j)} cells with a slot through them, tall in v
        (`slot` = half width, half height, corner radius). `place(u, v, d)` puts a point `d` below the face.
        `skin`: the face alone, for looking at from across the room."""
        uv = uv or (lambda u, v: (u, v))
        memo = {}

        def pt(u, v, side, w, tag=0):
            key = (round(u, 6), round(v, 6), side, tag)
            if key not in memo:
                memo[key] = self.p(place(u, v, thick * side), uv(u, v), w, dust if side == 0 else 0.0)
            return memo[key]

        hw, hh, rad = slot
        ring = []
        for cx, cy, a0 in ((hw - rad, hh - rad, 0.0), (-hw + rad, hh - rad, 0.5), (-hw + rad, -hh + rad, 1.0), (hw - rad, -hh + rad, 1.5)):
            for k in range(segs + 1):
                a = (a0 + 0.5 * k / segs) * math.pi
                ring.append((cx + math.cos(a) * rad, cy + math.sin(a) * rad))
        clean = []
        for q in ring:
            if not clean or math.hypot(q[0] - clean[-1][0], q[1] - clean[-1][1]) > 1e-5:
                clean.append(q)
        if math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) < 1e-5:
            clean.pop()
        ring = clean
        per = len(ring) // 4
        for i in range(len(us) - 1):
            for j in range(len(vs) - 1):
                u0, u1, v0, v1 = us[i], us[i + 1], vs[j], vs[j + 1]
                for side in (0,) if skin else (0, 1):
                    q = [pt(u, v, side, wear(u, v)) for u, v in ((u1, v1), (u0, v1), (u0, v0), (u1, v0))]
                    if (i, j) not in slots:
                        self.face(*(q if side == 0 else reversed(q)))
                        continue
                    cu, cv = (u0 + u1) * 0.5, (v0 + v1) * 0.5
                    h = [pt(cu + a, cv + b, side, 1.0, (i, j)) for a, b in ring]
                    n = len(h)
                    for k in range(n):
                        near, nxt = (k * 4) // n, (((k + 1) % n) * 4) // n
                        tri = [(h[k], q[near], h[(k + 1) % n])]
                        if near != nxt:
                            tri.append((h[(k + 1) % n], q[near], q[nxt]))
                        for t in tri:
                            self.face(*(t if side == 0 else reversed(t)))
                if (i, j) in slots and not skin:
                    a = [self.p(place(cu + x, cv + y, 0), uv(cu + x, cv + y), 1.0) for x, y in ring]
                    b = [self.p(place(cu + x, cv + y, thick), uv(cu + x, cv + y + thick), 1.0) for x, y in ring]
                    for k in range(len(ring)):
                        n = (k + 1) % len(ring)
                        self.face(a[k], a[n], b[n], b[k])
        if ends and not skin:
            rim = [(u, vs[0]) for u in us] + [(us[-1], v) for v in vs[1:]] + [(u, vs[-1]) for u in reversed(us[:-1])] + [(us[0], v) for v in reversed(vs[1:-1])]
            a = [self.p(place(u, v, 0), uv(u, v), 1.0, dust) for u, v in rim]
            b = [self.p(place(u, v, thick), uv(u, v + thick), 1.0) for u, v in rim]
            for k in range(len(rim)):
                n = (k + 1) % len(rim)
                self.face(b[k], b[n], a[n], a[k])

    def box(self, lo, hi, wear=0.3, ch=0.0, dust=0.0, cut=0.0, kind=0.0):
        """A box with broken edges. `cut`: longest side of a face before it is divided."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector((lerp(lo[i], hi[i], v.co[i] + 0.5) for i in range(3)))
        if ch > 0:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=ch, segments=1, affect='EDGES')
        if cut > 0:
            for _ in range(8):
                long = [e for e in bm.edges if e.calc_length() > cut]
                if not long:
                    break
                bmesh.ops.subdivide_edges(bm, edges=long, cuts=1, use_grid_fill=True)
        bm.normal_update()
        for f in bm.faces:
            n = f.normal
            ax = max(range(3), key=lambda k: abs(n[k]))
            small = f.calc_area() < 4 * ch * max(hi[i] - lo[i] for i in range(3)) and max(abs(n[k]) for k in range(3)) < 0.95
            ids = []
            for v in f.verts:
                uv = [(v.co.z, v.co.y), (v.co.x, v.co.z), (v.co.x, v.co.y)][ax]
                ids.append(self.p(v.co, uv, 1.0 if small else wear, dust if n.y > 0.5 else 0.0, kind))
            self.face(*ids)
        bm.free()

    def tube(self, pts, radius, n=8, wear=0.5, caps=True, uv_scale=1.0):
        ps = [Vector(q) for q in pts]
        ref = Vector((0.13, 1.0, 0.07)).normalized()
        rows, run = [], 0.0
        for i, q in enumerate(ps):
            d = (ps[min(i + 1, len(ps) - 1)] - ps[max(i - 1, 0)]).normalized()
            if abs(d.dot(ref)) > 0.95:
                ref = Vector((1.0, 0.1, 0.05)).normalized()
            s = d.cross(ref).normalized()
            t = s.cross(d)
            rad = radius(i / (len(ps) - 1)) if callable(radius) else radius
            if i:
                run += (q - ps[i - 1]).length
            rows.append([self.p(q + s * math.cos(a) * rad + t * math.sin(a) * rad, (a * rad * uv_scale, run * uv_scale), wear) for a in (math.tau * k / n for k in range(n + 1))])
        self.strip(rows, flip=True)
        if caps:
            for row, turn in ((rows[0], False), (rows[-1], True)):
                ids = [self.p(self.v[k], self.uv[k], 1.0) for k in row[:-1]]
                self.face(*(reversed(ids) if turn else ids))

    # ------------------------------------------------ into Blender

    def finish(self, angle=48.0, shade=0.3, rays=40, ground=None, among=(), floor_dirt=0.0, soft=1.0):
        """Make the object: smooth normals where faces nearly agree, and shade in the vertex colours.
        `shade`: how far (m) something still darkens a point; `ground`: height of a floor under it; `among`: other shapes near by."""
        flat = []
        per_face, spots = [], {}
        for f in self.f:
            a = self.v[f[0]]
            n = Vector()
            for i in range(1, len(f) - 1):
                n += (self.v[f[i]] - a).cross(self.v[f[i + 1]] - a)
            per_face.append(n)
            unit = n.normalized() if n.length > 1e-14 else Vector((0, 1, 0))
            for i in f:
                spots.setdefault(tuple(round(k, 5) for k in self.v[i]), []).append((unit, n))
        own = [Vector() for _ in self.v]
        for f, n in zip(self.f, per_face):
            for i in f:
                own[i] += n
        lim = math.cos(math.radians(angle))
        normals = []
        for i, v in enumerate(self.v):
            o = own[i].normalized() if own[i].length > 1e-14 else Vector((0, 1, 0))
            s = Vector()
            for unit, n in spots.get(tuple(round(k, 5) for k in v), ()):
                if unit.dot(o) > lim:
                    s += n
            normals.append(s.normalized() if s.length > 1e-14 else o)
        # Shade: how much of the sky over each point is open.
        verts = list(self.v)
        polys = [list(f) for f in self.f]
        for o in among:
            base = len(verts)
            verts += o.v
            polys += [[i + base for i in f] for f in o.f]
        if ground is not None:
            base = len(verts)
            verts += [Vector((x, ground, z)) for x, z in ((-9, -9), (-9, 9), (9, 9), (9, -9))]
            polys.append([base, base + 1, base + 2, base + 3])
        tree = BVHTree.FromPolygons(verts, polys)
        dirs = []
        for k in range(rays):
            h = (k + 0.5) / rays
            a = k * 2.399963
            r = math.sqrt(h)
            dirs.append(Vector((r * math.cos(a), r * math.sin(a), math.sqrt(1 - h))))
        done, out = {}, []
        for i, v in enumerate(self.v):
            n = normals[i]
            key = tuple(round(k, 4) for k in v) + tuple(round(k, 1) for k in n)
            if key not in done:
                t = n.cross(Vector((0.31, 0.87, 0.38))).normalized()
                b = n.cross(t)
                start = v + n * 0.0012
                lit = 0.0
                for d in dirs:
                    hit = tree.ray_cast(start, t * d.x + b * d.y + n * d.z, shade)
                    lit += 1.0 if hit[0] is None else (hit[3] / shade) ** 0.7 * 0.8
                done[key] = (lit / rays) ** soft
            out.append(done[key])
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([(v.x, -v.z, v.y) for v in self.v], [], [tuple(f) for f in self.f])
        uvl = me.uv_layers.new(name="UVMap")
        for loop in me.loops:
            uvl.data[loop.index].uv = self.uv[loop.vertex_index]
        col = me.color_attributes.new(name="Color", type='FLOAT_COLOR', domain='POINT')
        for i, (w, d, k) in enumerate(self.c):
            col.data[i].color = (out[i], min(max(w, 0), 1), min(max(d, 0), 1), k)
        me.color_attributes.active_color = col
        for name in self.mats:
            me.materials.append(bpy.data.materials.get(name) or bpy.data.materials.new(name))
        me.polygons.foreach_set("material_index", self.m)
        me.shade_smooth()
        me.normals_split_custom_set_from_vertices([(n.x, -n.z, n.y) for n in normals])
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        print(self.name, "points", len(self.v), "triangles", sum(len(f) - 2 for f in self.f))
        return ob


def spot(name, xf):
    """An empty that says where a loose thing stands. `xf` in the game's axes."""
    ob = bpy.data.objects.new(name, None)
    c = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    ob.matrix_world = c @ xf @ c.inverted()
    bpy.context.scene.collection.objects.link(ob)
    return ob


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def export(name):
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.object.select_all(action='SELECT')
    path = os.path.join(OUT, name + ".glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=True, export_materials='EXPORT', export_image_format='NONE',
                              export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True, export_animations=False)
    print("exported", name, os.path.getsize(path) // 1024, "KB")
