"""Shared bits for the exam room's furniture: a mesh you write in the game's own axes (x right,
y up, z towards you) and metres, with shade, wear and dust kept per point. The way the
storeroom's kit does it (store_kit.py), with rounded boxes, pads and torn sheets added.

Vertex colour is what the shaders read:  red    how open the spot is to the air (1 open, 0 shut in)
                                         green  how far gone it is
                                         blue   how much dust has settled
                                         alpha  what it is made of, where one mesh carries several skins
"""
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
import numpy as np

OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "models", "own", "exam"))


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


COARSE = 1.0          # above 1: the version for across the room, with fewer points everywhere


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

    def sheet(self, nu, nv, inside, place, thick, uv, paint=None, back=True, rim_wear=1.0, edge_kind=None, jitter=0.0, seed=0):
        """A sheet with a torn outline. `inside(u, v)` > 0 is where there is any; `place(u, v)` puts a point in the room;
        `uv(u, v)` and `paint(u, v)` -> (wear, dust, kind) colour it. The far side is `thick` behind along the surface."""
        r = random.Random(seed)
        gu = [[i / nu + (r.uniform(-jitter, jitter) / nu if 0 < i < nu else 0) for i in range(nu + 1)] for _ in range(nv + 1)]
        gv = [[j / nv + (r.uniform(-jitter, jitter) / nv if 0 < j < nv else 0) for i in range(nu + 1)] for j in range(nv + 1)]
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
                used[(a, b)] = used.get((a, b), 0) + 1
            if not only_rim:
                self.face(*[under[i] for i in reversed(f)])
        for a, b in used:
            if (b, a) not in used:
                q = []
                for i, src in ((b, b), (a, a), (a, under[a]), (b, under[b])):
                    k = self.c[i][2] if edge_kind is None else edge_kind
                    q.append(self.p(self.v[src], self.uv[i], rim_wear, 0.0, k))
                self.face(*q)
        return faces

    def rbox(self, lo, hi, r=0.006, seg=1, cut=0.2, wear=0.06, edge=0.55, dust=0.8, kind=0.0, dent=0.0, seed=0.0, skip=()):
        """A box with rounded edges, cut fine enough to be dented. `edge`: extra wear where it is rounded.
        `skip`: faces nobody sees, as "-y", "+z"..."""
        lo, hi = Vector(lo), Vector(hi)
        if COARSE > 1:
            seg, cut = 1, max(cut * COARSE, 0.25)
        r = min(r, 0.499 * min(hi[i] - lo[i] for i in range(3)))
        ang = [math.tan(math.radians(45.0 * (1 - k / seg))) for k in range(seg)]
        lines = []
        for i in range(3):
            a, b = lo[i] + r, hi[i] - r
            n = max(1, int(math.ceil((b - a) / cut)))
            lines.append([a - r * t for t in ang] + [lerp(a, b, k / n) for k in range(n + 1)] + [b + r * t for t in reversed(ang)])
        memo = {}
        for ax in range(3):
            u, v = (ax + 1) % 3, (ax + 2) % 3
            for side in (0, 1):
                if ("-+"[side] + "xyz"[ax]) in skip:
                    continue
                rows = []
                for cu in lines[u]:
                    row = []
                    for cv in lines[v]:
                        q = [0.0, 0.0, 0.0]
                        q[ax], q[u], q[v] = (lo, hi)[side][ax], cu, cv
                        core = Vector([min(max(q[i], lo[i] + r), hi[i] - r) for i in range(3)])
                        d = Vector(q) - core
                        out = d.normalized() if d.length > 1e-9 else Vector([(1 if side else -1) if i == ax else 0 for i in range(3)])
                        co = core + out * r
                        flat = max(abs(c) for c in out) > 0.985
                        if dent:
                            co -= out * dent * max(0.0, wobble(co, 4.0, seed + 3.1, 2) - 0.15)
                        w = wear * (1.0 + 0.9 * wobble(co, 5.0, seed)) + (0.0 if flat else edge * smooth(-0.35, 0.55, wobble(co, 3.1, seed + 1.7) + 0.35 * wobble(co, 13.0, seed + 2.9)))
                        uv = [(co.z, co.y), (co.x, co.z), (co.x, co.y)][ax]
                        row.append(self.p(co, (uv[0] + seed, uv[1] + seed * 0.7), max(w, 0.0), dust if out.y > 0.5 else 0.0, kind))
                    rows.append(row)
                self.strip(rows, flip=side == 1)
        return self

    def torn(self, outline, holes, place, thick, uv, grid, paint=None, tol=0.0015, step=0.003, bounds=None, rim=(0.9, 0.0, 0.0), back=False, seed=0, near=None):
        """A sheet cut out along its true torn edge. `outline(x, y)`, `holes(x, y)`: numpy fields in metres, > 0 inside the
        sheet, > 0 inside a hole. `place(x, y, d)` puts a point of the unrolled sheet in the room (d: distance to the
        nearest tear); `grid`: spacing of the points between; `near`: spacing close to a tear."""
        if COARSE > 1:
            grid, tol, near = grid * COARSE, tol * COARSE * 1.6, None
        x0, y0, x1, y1 = bounds
        nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1
        gx, gy = np.meshgrid(x0 + np.arange(nx) * step, y0 + np.arange(ny) * step)
        f = np.minimum(outline(gx, gy), -holes(gx, gy))
        f[0] = f[-1] = -1.0
        f[:, 0] = f[:, -1] = -1.0
        gap = distance(f <= 0, 0.08, step)
        tear = distance(holes(gx, gy) > 0, 0.08, step)

        def read(a, px, py):
            u = np.clip((px - x0) / step, 0, nx - 1.001)
            v = np.clip((py - y0) / step, 0, ny - 1.001)
            i, j = u.astype(int), v.astype(int)
            g, h = u - i, v - j
            return (a[j, i] * (1 - g) + a[j, i + 1] * g) * (1 - h) + (a[j + 1, i] * (1 - g) + a[j + 1, i + 1] * g) * h

        rng = np.random.default_rng(seed)
        pts, edges, n = [], [], 0
        for loop in contours(f):
            q = simplify(loop * step + np.array([x0, y0]), tol)
            if len(q) < 3 or abs(area(q)) < 6e-5:
                continue
            pts.append(q)
            edges += [(n + i, n + (i + 1) % len(q)) for i in range(len(q))]
            n += len(q)
        for gapw, lo, hi in ((grid, 0.45 * grid, 9.0),) + (((near, 0.5 * near, 3.5 * near),) if near else ()):
            ax, ay = np.meshgrid(np.arange(x0, x1, gapw), np.arange(y0, y1, gapw * 0.87))
            ax[1::2] += gapw * 0.5
            q = np.stack([ax.ravel(), ay.ravel()], 1) + rng.uniform(-0.2, 0.2, (ax.size, 2)) * gapw
            d = read(gap, q[:, 0], q[:, 1])
            t = read(tear, q[:, 0], q[:, 1])
            pts.append(q[(d > lo) & ((t < hi) if near and gapw == near else (d > lo))])
        v, _e, t, *_ = delaunay_2d_cdt([Vector(q) for q in np.concatenate(pts).tolist()], edges, [], 0, 1e-6, True)
        v = np.array([(q.x, q.y) for q in v])
        t = np.array(t)
        c = v[t].mean(1)
        t = t[read(f, c[:, 0], c[:, 1]) > 0]
        d = read(tear, v[:, 0], v[:, 1])
        ids = {}
        faces = []
        for tri in t.tolist():
            row = []
            for i in tri:
                if i not in ids:
                    x, y = v[i]
                    w = paint(x, y, d[i]) if paint else (0, 0, 0)
                    ids[i] = self.p(place(x, y, d[i]), uv(x, y), *w)
                row.append(ids[i])
            faces.append(row)
            self.face(*row)
        nrm = {}
        for a, b, c3 in faces:
            k = (self.v[b] - self.v[a]).cross(self.v[c3] - self.v[a])
            for i in (a, b, c3):
                nrm[i] = nrm.get(i, Vector()) + k
        under = {i: self.v[i] - nrm[i].normalized() * thick for i in nrm}
        used = set()
        for a, b, c3 in faces:
            used |= {(a, b), (b, c3), (c3, a)}
        for a, b in used:
            if (b, a) not in used:
                self.face(*[self.p(co, self.uv[i], *rim) for co, i in ((self.v[b], b), (self.v[a], a), (under[a], a), (under[b], b))])
        if back:
            low = {i: self.p(under[i], self.uv[i], *rim) for i in under}
            for a, b, c3 in faces:
                self.face(low[c3], low[b], low[a])
        return faces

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
            u, v = self.uv[loop.vertex_index]
            uvl.data[loop.index].uv = (u, 1.0 - v)          # the exporter turns v over: the game sees it as written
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


def bend(pts, r, seg=5):
    """A bent pipe's middle line: straight runs with a true radius at every corner."""
    ps = [Vector(p) for p in pts]
    out = [ps[0]]
    for a, b, c in zip(ps, ps[1:], ps[2:]):
        u, v = (a - b), (c - b)
        ang = u.angle(v)
        if ang > math.pi - 0.02:
            out.append(b)
            continue
        cut = min(r / math.tan(ang / 2), 0.49 * u.length, 0.49 * v.length)
        rad = cut * math.tan(ang / 2)
        u.normalize()
        v.normalize()
        mid = b + (u + v).normalized() * (rad / math.sin(ang / 2))
        p, q = b + u * cut - mid, b + v * cut - mid
        for k in range(seg + 1):
            out.append(mid + p.normalized().slerp(q.normalized(), k / seg) * rad)
    return out + [ps[-1]]


def turn(axis, angle, at=(0, 0, 0)):
    m = Matrix.Rotation(angle, 4, Vector(axis))
    return Matrix.Translation(at) @ m @ Matrix.Translation([-c for c in at])


def move(x, y, z, yaw=0.0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, 'Y')


# ------------------------------------------------ outlines (after corridor_walls.py)

def distance(mask, reach, step):
    """Metres to the nearest True cell, no further than `reach`."""
    r = int(math.ceil(reach / step))
    idx = np.arange(mask.shape[1], dtype=np.int64)[None, :]
    far = 10 ** 6
    left = np.maximum.accumulate(np.where(mask, idx, -far), axis=1)
    right = np.minimum.accumulate(np.where(mask, idx, far)[:, ::-1], axis=1)[:, ::-1]
    row = np.minimum(np.minimum(idx - left, right - idx), r + 1).astype(np.float64) ** 2
    out = row.copy()
    for k in range(1, min(r, mask.shape[0] - 1) + 1):
        np.minimum(out[k:], row[:-k] + k * k, out=out[k:])
        np.minimum(out[:-k], row[k:] + k * k, out=out[:-k])
    return np.minimum(np.sqrt(out) * step, reach)


def contours(a):
    """Closed outlines of a > 0 with the inside on the left, in cells (x, y)."""
    ny, ns = a.shape
    pos = a > 0
    code = pos[:-1, :-1] * 1 + pos[:-1, 1:] * 2 + pos[1:, 1:] * 4 + pos[1:, :-1] * 8
    table = {1: [(0, 3)], 2: [(1, 0)], 3: [(1, 3)], 4: [(2, 1)], 5: [(0, 1), (2, 3)], 6: [(2, 0)], 7: [(2, 3)], 8: [(3, 2)], 9: [(0, 2)], 10: [(1, 2), (3, 0)], 11: [(1, 2)], 12: [(3, 1)], 13: [(0, 1)], 14: [(3, 0)]}

    def cross(j, i, e):
        if e in (0, 2):
            j += e == 2
            return (0, j, i), (i + a[j, i] / (a[j, i] - a[j, i + 1]), j)
        i += e == 1
        return (1, j, i), (i, j + a[j, i] / (a[j, i] - a[j + 1, i]))

    nxt, at = {}, {}
    for j, i in zip(*np.nonzero((code > 0) & (code < 15))):
        for e0, e1 in table[int(code[j, i])]:
            (k0, p0), (k1, p1) = cross(j, i, e0), cross(j, i, e1)
            nxt[k0] = k1
            at[k0], at[k1] = p0, p1
    loops = []
    while nxt:
        start, cur = nxt.popitem()
        loop = [start]
        while cur != start and cur in nxt:
            loop.append(cur)
            cur = nxt.pop(cur)
        loops.append(np.array([at[k] for k in loop], float))
    return loops


def area(p):
    return 0.5 * float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]))


def simplify(p, tol):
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
        m = q[i + 1:j] - q[i]
        off = np.abs(m[:, 0] * d[1] - m[:, 1] * d[0]) / (math.hypot(*d) or 1e-9)
        k = int(np.argmax(off))
        if off[k] > tol:
            keep[i + 1 + k] = True
            todo += [(i, i + 1 + k), (i + 1 + k, j)]
    return q[:-1][keep[:-1]]


_R = np.random.default_rng(909).random((256, 256))


def field(x, y, scale, seed=0, octaves=4, gain=0.5):
    """Smooth noise about 0 (roughly -1..1) over arrays, `scale` blotches to the metre."""
    out, amp, total = 0.0, 1.0, 0.0
    for o in range(octaves):
        u, v = np.asarray(x) * scale + seed * 17.3 + o * 5.1 + 64, np.asarray(y) * scale + seed * 9.7 - o * 3.3 + 64
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        f, g = u - i, v - j
        f, g = f * f * f * (f * (f * 6 - 15) + 10), g * g * g * (g * (g * 6 - 15) + 10)
        a = lambda di, dj: _R[(j + dj) & 255, (i + di) & 255]
        out = out + amp * ((a(0, 0) * (1 - f) + a(1, 0) * f) * (1 - g) + (a(0, 1) * (1 - f) + a(1, 1) * f) * g - 0.5)
        total += amp
        amp *= gain
        scale *= 2.07
    return out / total * 3.2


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
