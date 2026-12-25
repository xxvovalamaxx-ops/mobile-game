"""Small mesh-building kit for props modelled in code. Runs inside Blender.

Everything is written in the game's own axes (x right, y up, z towards the
south wall) and in metres; `Part.object` turns it into Blender's axes and the
glTF exporter turns it back. Vertex colour carries what a texture cannot know:
  r = how open the spot is (ambient occlusion, ray traced here)
  g = how worn, rotten or mossy it is
  b = how far it swings in a draught
  a = its own shade among its kind (0.5 is the texture as it is)
"""
import math
import os
import random

import bpy
import numpy as np
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree


def fbm(x, y=0.0, z=0.0, scale=1.0, octaves=3):
    """Smooth noise, about -1..1."""
    return noise.fractal(Vector((x * scale + 11.3, y * scale + 4.7, z * scale + 7.9)), 1.0, 2.0, octaves)


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


def unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


def curve(points, n):
    """A smooth line through a few points."""
    p = [np.array(q, float) for q in points]
    p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
    out = []
    for i in range(n + 1):
        t = i / n * (len(p) - 3)
        k = min(int(t), len(p) - 4)
        u = t - k
        a, b, c, d = p[k:k + 4]
        out.append(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return out


class Part:
    def __init__(self, name):
        self.name = name
        self.v, self.f, self.uv, self.mat, self.flat, self.g, self.b, self.a = [], [], [], [], [], [], [], []
        self.tone = 0.5        # given to whatever is added next
        self.thin = set()      # points of sheets, which are looked at from both sides

    def add(self, verts, faces, uvs, mat, g=0.0, b=0.0, flat=False, closed=False):
        """uvs: one list of (u, v) per face corner, in metres."""
        verts = [np.array(p, float) for p in verts]
        if closed:
            vol = 0.0
            for f in faces:
                for i in range(1, len(f) - 1):
                    vol += np.dot(verts[f[0]], np.cross(verts[f[i]], verts[f[i + 1]]))
            if vol < 0.0:
                faces = [f[::-1] for f in faces]
                uvs = [u[::-1] for u in uvs]
        base = len(self.v)
        self.v += verts
        self.g += list(g) if hasattr(g, "__len__") else [g] * len(verts)
        self.b += list(b) if hasattr(b, "__len__") else [b] * len(verts)
        self.a += [self.tone] * len(verts)
        for f, u in zip(faces, uvs):
            self.f.append([i + base for i in f])
            self.uv.append(u)
            self.mat.append(mat)
            self.flat.append(flat)

    # -- shapes ---------------------------------------------------------

    def tube(self, path, radii, sides, mat, g=0.0, b=0.0, caps=True, lengthwise="v"):
        """A round bar along `path`. `radii` is one number or one per point."""
        path = [np.array(p, float) for p in path]
        n = len(path)
        rad = radii if hasattr(radii, "__len__") else [radii] * n
        verts, along = [], 0.0
        side = None
        lengths = []
        for i, p in enumerate(path):
            t = unit(path[min(i + 1, n - 1)] - path[max(i - 1, 0)])
            if side is None:
                side = unit(np.cross(t, [0.0, 1.0, 0.0] if abs(t[1]) < 0.9 else [1.0, 0.0, 0.0]))
            side = unit(side - t * np.dot(side, t))
            up = np.cross(t, side)
            if i:
                along += float(np.linalg.norm(p - path[i - 1]))
            lengths.append(along)
            for k in range(sides):
                a = k / sides * math.tau
                verts.append(p + (side * math.cos(a) + up * math.sin(a)) * rad[i])
        faces, uvs = [], []
        shift = random.random() * 3.0
        for i in range(n - 1):
            girth = math.tau * max(rad[0], 0.004)
            for k in range(sides):
                a, bb = i * sides + k, i * sides + (k + 1) % sides
                faces.append([a, bb, bb + sides, a + sides])
                q = [(k / sides * girth + shift, lengths[i]), ((k + 1) / sides * girth + shift, lengths[i]),
                     ((k + 1) / sides * girth + shift, lengths[i + 1]), (k / sides * girth + shift, lengths[i + 1])]
                uvs.append(q if lengthwise == "v" else [(v, u) for u, v in q])
        if caps:
            for ring in (list(range(sides))[::-1], [(n - 1) * sides + k for k in range(sides)]):
                faces.append(ring)
                uvs.append([(verts[j][0], verts[j][1] + verts[j][2]) for j in ring])
        per = lambda w: [w[i] for i in range(n) for _ in range(sides)] if hasattr(w, "__len__") else w
        self.add(verts, faces, uvs, mat, per(g), per(b), closed=caps)

    def box(self, size, frame, mat, g=0.0, ragged=0.0, long_u=True):
        """A bar or board. `frame` = (centre, x axis, y axis, z axis). `ragged`
        splinters its two ends (along its longest side)."""
        c, ax, ay, az = [np.array(q, float) for q in frame]
        half = np.array(size, float) * 0.5
        longest = int(np.argmax(half))
        verts = []
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    s = np.array([sx, sy, sz], float)
                    p = s * half
                    p[longest] += random.uniform(-ragged, ragged)
                    verts.append(c + ax * p[0] + ay * p[1] + az * p[2])
        quads = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
        off = (random.random() * 2.0, random.random() * 2.0)
        uvs = []
        for q in quads:
            o = verts[q[0]]
            e1, e2 = verts[q[1]] - o, verts[q[3]] - o
            l1, l2 = np.linalg.norm(e1), np.linalg.norm(e2)
            turn = (l1 >= l2) != long_u
            r = [(0, 0), (l1, 0), (l1, l2), (0, l2)]
            uvs.append([((y if turn else x) + off[0], (x if turn else y) + off[1]) for x, y in r])
        self.add(verts, quads, uvs, mat, g, flat=True, closed=True)

    def beam(self, a, b, width, thick, mat, g=0.0, ragged=0.0, roll=0.0):
        """A board from a to b."""
        a, b = np.array(a, float), np.array(b, float)
        x = unit(b - a)
        y = unit(np.cross(np.cross(x, [0, 1, 0] if abs(x[1]) < 0.95 else [1, 0, 0]), x))
        z = np.cross(x, y)
        y, z = y * math.cos(roll) + z * math.sin(roll), z * math.cos(roll) - y * math.sin(roll)
        self.box((np.linalg.norm(b - a), thick, width), ((a + b) * 0.5, x, y, z), mat, g, ragged)

    def cushion(self, size, counts, r, mat, move=None, g=None, flat=False):
        """A box with soft edges. `move(p, n)` may push each point about."""
        half = np.array(size, float) * 0.5
        lines = []
        for h, n in zip(half, counts):
            rr = min(r, h * 0.98)
            lines.append([-h, -h + rr * 0.4] + list(np.linspace(-h + rr, h - rr, n)) + [h - rr * 0.4, h])
        index, verts, faces, uvs, wear = {}, [], [], [], []

        def point(p):
            key = tuple(np.round(p, 5))
            if key not in index:
                inner = np.clip(p, -(half - np.minimum(r, half * 0.98)), half - np.minimum(r, half * 0.98))
                d = p - inner
                n = unit(d)
                q = inner + n * np.minimum(r, half * 0.98)
                if move is not None:
                    q = np.array(move(q, n), float)
                index[key] = len(verts)
                verts.append(q)
                wear.append(g(p, n) if g is not None else 0.0)
            return index[key]

        for ax in range(3):
            u, v = (ax + 1) % 3, (ax + 2) % 3
            for sgn in (-1.0, 1.0):
                for i in range(len(lines[u]) - 1):
                    for j in range(len(lines[v]) - 1):
                        corner, uv = [], []
                        for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1)):
                            p = np.zeros(3)
                            p[ax], p[u], p[v] = sgn * half[ax], lines[u][i + di], lines[v][j + dj]
                            corner.append(point(p))
                            uv.append((p[u], p[v]) if ax != 1 else (p[v], p[u]))
                        if sgn < 0.0:
                            corner, uv = corner[::-1], uv[::-1]
                        faces.append(corner)
                        uvs.append(uv)
        self.add(verts, faces, uvs, mat, wear, flat=flat, closed=True)

    def sheet(self, nu, nv, fn, mat, keep=None):
        """A surface: fn(s, t) -> (point, uv, g, b) for s, t in 0..1."""
        verts, uv, gs, bs = [], [], [], []
        for j in range(nv + 1):
            for i in range(nu + 1):
                p, q, g, b = fn(i / nu, j / nv)
                verts.append(p)
                uv.append(q)
                gs.append(g)
                bs.append(b)
        faces, uvs = [], []
        for j in range(nv):
            for i in range(nu):
                if keep is not None and not keep((i + 0.5) / nu, (j + 0.5) / nv):
                    continue
                a = j * (nu + 1) + i
                f = [a, a + 1, a + nu + 2, a + nu + 1]
                faces.append(f)
                uvs.append([uv[k] for k in f])
        self.thin.update(range(len(self.v), len(self.v) + len(verts)))
        self.add(verts, faces, uvs, mat, gs, bs)

    def lathe(self, profile, sides, mat, centre=(0, 0, 0), g=0.0, axes=None, closed=True):
        """Turned on a wheel: profile = [(radius, height), ...] from the bottom."""
        c = np.array(centre, float)
        ax, ay, az = [np.array(q, float) for q in (axes or ((1, 0, 0), (0, 1, 0), (0, 0, 1)))]
        verts, faces, uvs = [], [], []
        run = [0.0]
        for i in range(1, len(profile)):
            run.append(run[-1] + math.dist(profile[i], profile[i - 1]))
        for r, h in profile:
            for k in range(sides):
                a = k / sides * math.tau
                verts.append(c + ax * math.cos(a) * r + az * math.sin(a) * r + ay * h)
        big = max(r for r, _ in profile)
        for i in range(len(profile) - 1):
            for k in range(sides):
                a, b = i * sides + k, i * sides + (k + 1) % sides
                faces.append([a, a + sides, b + sides, b])
                w = math.tau * big / sides
                uvs.append([(k * w, run[i]), (k * w, run[i + 1]), ((k + 1) * w, run[i + 1]), ((k + 1) * w, run[i])])
        self.add(verts, faces, uvs, mat, g, closed=closed)

    def chunk(self, centre, size, mat, g=0.0, points=11, turn=None):
        """A broken lump: the hull of a handful of random points."""
        import bmesh
        bm = bmesh.new()
        s = np.array(size, float) * 0.5
        yaw = random.random() * math.tau if turn is None else turn
        tip = (random.uniform(-0.35, 0.35), random.uniform(-0.35, 0.35))
        for _ in range(points):
            p = np.array([random.uniform(-1, 1) for _ in range(3)])
            p[random.randrange(3)] = random.choice((-1.0, 1.0))
            p = p * s
            y1 = p[1] * math.cos(tip[0]) - p[2] * math.sin(tip[0])
            z1 = p[1] * math.sin(tip[0]) + p[2] * math.cos(tip[0])
            x2 = p[0] * math.cos(tip[1]) - y1 * math.sin(tip[1])
            y2 = p[0] * math.sin(tip[1]) + y1 * math.cos(tip[1])
            bm.verts.new((centre[0] + x2 * math.cos(yaw) + z1 * math.sin(yaw), centre[1] + y2, centre[2] - x2 * math.sin(yaw) + z1 * math.cos(yaw)))
        res = bmesh.ops.convex_hull(bm, input=list(bm.verts))
        bmesh.ops.delete(bm, geom=[e for e in res["geom_interior"] if isinstance(e, bmesh.types.BMVert)], context="VERTS")
        bm.verts.index_update()
        verts = [tuple(v.co) for v in bm.verts]
        off = (random.random() * 2.0, random.random() * 2.0)
        faces, uvs = [], []
        for f in bm.faces:
            idx = [v.index for v in f.verts]
            ax = max(range(3), key=lambda k: abs(f.normal[k]))
            u, v = [k for k in range(3) if k != ax]
            faces.append(idx)
            uvs.append([(verts[i][u] + off[0], verts[i][v] + off[1]) for i in idx])
        bm.free()
        self.add(verts, faces, uvs, mat, g, flat=True, closed=True)

    def join(self, other, move):
        """Add another part's mesh, each point passed through `move`."""
        base = len(self.v)
        self.thin.update(i + base for i in other.thin)
        self.v += [np.array(move(p), float) for p in other.v]
        self.f += [[i + base for i in f] for f in other.f]
        self.uv += other.uv
        self.mat += other.mat
        self.flat += other.flat
        self.g += other.g
        self.b += other.b
        self.a += other.a

    def limb(self, path, r0, r1, sides, mat, g=0.0, ends=("snap", "taper"), heart="heart", rough=1.0, knots=0.5):
        """A branch or a root: ridged bark, knots where twigs were, and ends that
        snapped (splinters round pale heartwood) or thinned away to nothing."""
        path = [np.array(p, float) for p in path]
        n = len(path)
        seed = random.random() * 90.0
        along = np.cumsum([0.0] + [float(np.linalg.norm(path[i] - path[i - 1])) for i in range(1, n)])
        total = max(along[-1], 1e-6)
        bumps = [(random.uniform(0.08, 0.92) * total, random.random() * math.tau, random.uniform(0.25, 0.7)) for _ in range(int(total / 0.16 * knots + random.random()))]
        verts, wear, side, uvs, faces = [], [], None, [], []
        frames = []
        for i, p in enumerate(path):
            t = unit(path[min(i + 1, n - 1)] - path[max(i - 1, 0)])
            if side is None:
                side = unit(np.cross(t, [0.0, 1.0, 0.0] if abs(t[1]) < 0.9 else [1.0, 0.0, 0.0]))
            side = unit(side - t * np.dot(side, t))
            up = np.cross(t, side)
            frames.append((t, side, up))
            r = lerp(r0, r1, (along[i] / total) ** 0.8)
            if ends[1] == "taper" and i == n - 1:
                r *= 0.25
            for k in range(sides):
                a = k / sides * math.tau
                m = 1.0 + rough * (0.16 * fbm(math.cos(a) * 1.3 + seed, math.sin(a) * 1.3, along[i] / max(r0, 0.004) * 0.12, 1.0) + 0.09 * math.sin(a * 3.0 + seed + along[i] * 9.0))
                for at, ang, big in bumps:
                    d = ((along[i] - at) / (r * 1.6)) ** 2 + (2.0 * math.sin((a - ang) * 0.5)) ** 2 * 1.6
                    m += big * math.exp(-d * 1.4)
                shift = 0.0
                if (i == 0 and ends[0] == "snap") or (i == n - 1 and ends[1] == "snap"):
                    shift = random.uniform(-0.2, 1.5) * r * (-1.0 if i == 0 else 1.0)
                verts.append(p + (side * math.cos(a) + up * math.sin(a)) * r * m + t * shift)
                wear.append(g)
        girth = math.tau * max(r0, 0.004)
        for i in range(n - 1):
            for k in range(sides):
                a, b = i * sides + k, i * sides + (k + 1) % sides
                faces.append([a, b, b + sides, a + sides])
                uvs.append([(k / sides * girth + seed, along[i]), ((k + 1) / sides * girth + seed, along[i]), ((k + 1) / sides * girth + seed, along[i + 1]), (k / sides * girth + seed, along[i + 1])])
        self.add(verts, faces, uvs, mat, wear)
        base = len(self.v) - len(verts)
        for i, kind in ((0, ends[0]), (n - 1, ends[1])):
            ring = [np.array(self.v[base + i * sides + k]) for k in range(sides)]
            t = frames[i][0] * (-1.0 if i == 0 else 1.0)
            c = sum(ring) / sides
            r = sum(np.linalg.norm(q - c) for q in ring) / sides
            tip = c - t * r * 0.35 if kind == "snap" else c + t * r * 0.8
            fan = ring + [tip + np.array([random.uniform(-0.25, 0.25) for _ in range(3)]) * r]
            tri = [[k, (k + 1) % sides, sides] if i else [(k + 1) % sides, k, sides] for k in range(sides)]
            self.add(fan, tri, [[(fan[q][0] + fan[q][1], fan[q][2]) for q in f] for f in tri], heart if kind == "snap" else mat, g * 0.5, flat=kind == "snap")
            if kind == "snap" and r > 0.004:      # splinters
                for _ in range(random.randint(2, 4)):
                    q = ring[random.randrange(sides)] * 0.8 + c * 0.2
                    e = q + t * r * random.uniform(1.2, 3.6) + np.array([random.uniform(-1, 1) for _ in range(3)]) * r * 0.35
                    self.tube([q - t * r * 0.6, q + (e - q) * 0.4, e], [r * 0.24, r * 0.15, r * 0.02], 3, heart, g * 0.5, caps=False)
        return bumps

    def board(self, size, frame, mat, g=0.0, r=0.003, wear=0.6, long_u=True):
        """A sawn board or a pressed panel with soft edges. Its edges are where the paint goes first."""
        c, ax, ay, az = [np.array(q, float) for q in frame]
        half = np.array(size, float) * 0.5
        seed = random.random() * 50.0
        counts = [max(2, min(int(q / 0.05), 7)) if q > 0.06 else 1 for q in size]
        longest = int(np.argmax(half))

        def move(p, n):
            p = p + 0.0012 * np.array([fbm(p[0], p[1], p[2] + seed, 14.0) for _ in range(1)] * 3) * (np.arange(3) != longest)
            return c + ax * p[0] + ay * p[1] + az * p[2]

        def worn(p, n):
            near = sorted(half - np.abs(p))      # close to two faces at once: an edge
            edge = smooth(0.012, 0.0, near[1])
            return g + wear * edge * (0.55 + 0.7 * fbm(p[0], p[1], p[2] + seed, 11.0))
        before = len(self.f)
        self.cushion(size, counts, min(r, min(half) * 0.8), mat, move, worn)
        if longest != 0 and long_u or longest == 0 and not long_u:      # the grain runs along it
            for i in range(before, len(self.f)):
                self.uv[i] = [(v + seed, u) for u, v in self.uv[i]]

    def blend(self, blobs, voxel, mat, g=None, relax=2, keep=0.6):
        """Soft shapes run together as one skin, as a stuffed thing is. Each blob
        is (centre, x axis, y axis, z axis), the axes as long as its radii."""
        obs = []
        for c, ax, ay, az in blobs:
            me = bpy.data.meshes.new("blob")
            import bmesh
            bm = bmesh.new()
            bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=1.0)
            for v in bm.verts:
                q = np.array(c, float) + np.array(ax, float) * v.co.x + np.array(ay, float) * v.co.y + np.array(az, float) * v.co.z
                v.co = q
            if np.dot(np.cross(ax, ay), az) < 0.0:
                bmesh.ops.reverse_faces(bm, faces=bm.faces)
            bm.to_mesh(me)
            bm.free()
            obs.append(me)
        whole = bpy.data.meshes.new("whole")
        bm = bmesh.new()
        for me in obs:
            bm.from_mesh(me)
        bm.to_mesh(whole)
        bm.free()
        ob = bpy.data.objects.new("whole", whole)
        bpy.context.scene.collection.objects.link(ob)
        m = ob.modifiers.new("skin", "REMESH")
        m.mode, m.voxel_size = "VOXEL", voxel
        if relax:
            sm = ob.modifiers.new("relax", "SMOOTH")
            sm.factor, sm.iterations = 0.5, relax
        if keep < 1.0:
            de = ob.modifiers.new("fewer", "DECIMATE")
            de.ratio = keep
        got = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        verts = [np.array(v.co) for v in got.vertices]
        normals = [np.array(v.normal) for v in got.vertices]
        faces, uvs = [], []
        for f in got.polygons:
            idx = list(f.vertices)
            ax = max(range(3), key=lambda k: abs(f.normal[k]))
            u, v = [k for k in range(3) if k != ax]
            faces.append(idx)
            uvs.append([(verts[i][u], verts[i][v]) for i in idx])
        bpy.data.objects.remove(ob)
        self.add(verts, faces, uvs, mat, [g(p, n) for p, n in zip(verts, normals)] if g else 0.0)
        return verts, normals

    # -- out --------------------------------------------------------------

    def shade(self, reach=0.35, rays=20, floor=0.0, least=0.0, beside=None):
        """Ambient occlusion per point. `floor` is the ground's height (None: no ground);
        `beside` is another part that stands in the way."""
        verts = [Vector(p) for p in self.v]
        near = [] if beside is None else [Vector(p) for p in beside.v]
        tree = BVHTree.FromPolygons(verts + near, self.f + ([] if beside is None else [[i + len(verts) for i in f] for f in beside.f]))
        normals = [Vector((0, 0, 0)) for _ in verts]
        for f in self.f:
            a, b, c = verts[f[0]], verts[f[1]], verts[f[2]]
            n = (b - a).cross(c - a) if len(f) < 4 else (c - a).cross(verts[f[3]] - b)
            for i in f:
                normals[i] += n
        rng = random.Random(5)
        dirs = []
        for i in range(rays):
            z = math.sqrt((i + 0.5) / rays)
            a = i * 2.399963
            r = math.sqrt(1.0 - z * z)
            dirs.append((r * math.cos(a), r * math.sin(a), z))
        out = []

        def openness(p, n):
            t = n.cross(Vector((0, 1, 0)) if abs(n.y) < 0.9 else Vector((1, 0, 0))).normalized()
            s = n.cross(t)
            spin = rng.random() * math.tau
            cs, sn = math.cos(spin), math.sin(spin)
            shut = 0.0
            for dx, dy, dz in dirs:
                d = t * (dx * cs - dy * sn) + s * (dx * sn + dy * cs) + n * dz
                hit = tree.ray_cast(p + n * 0.003 + d * 0.002, d, reach)
                far = hit[3] if hit[0] is not None else reach
                if floor is not None and d.y < -1e-3:
                    far = min(far, max((floor - p.y) / d.y, 0.0))
                shut += (1.0 - far / reach) ** 0.7 if far < reach else 0.0
            return max(1.0 - shut / rays, least)

        for i, (p, n) in enumerate(zip(verts, normals)):
            if n.length < 1e-12:
                out.append(1.0)
                continue
            n = n.normalized()
            out.append(max(openness(p, n), openness(p, -n)) if i in self.thin else openness(p, n))
        self.ao = out
        return self

    def object(self, keep=1.0):
        """The finished mesh. `keep` is the share of its triangles worth having: the flat and the straight go first."""
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([(p[0], -p[2], p[1]) for p in self.v], [], self.f)
        names = sorted(set(self.mat))
        for m in names:
            me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        slot = {m: i for i, m in enumerate(names)}
        me.polygons.foreach_set("material_index", [slot[m] for m in self.mat])
        me.polygons.foreach_set("use_smooth", [not f for f in self.flat])
        layer = me.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", [c for face in self.uv for pair in face for c in pair])
        col = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        ao = getattr(self, "ao", [1.0] * len(self.v))
        flatlist = []
        for a, g, b, t in zip(ao, self.g, self.b, self.a):
            flatlist += [a, min(max(g, 0.0), 1.0), min(max(b, 0.0), 1.0), min(max(t, 0.0), 1.0)]
        col.data.foreach_set("color", flatlist)
        me.color_attributes.active_color = col
        me.update()
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        if keep < 1.0:
            m = ob.modifiers.new("fewer", "DECIMATE")
            m.ratio = keep
            with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
                bpy.ops.object.modifier_apply(modifier=m.name)
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        size = np.ptp(np.array(self.v), axis=0).round(2)
        print(f"PART {self.name}: {tris} tris, {len(names)} materials, size {size}", flush=True)
        return ob


def drape(verts, faces, solids, pins=(), frames=50, mass=0.25, stiff=12.0, bend=0.4, gap=0.005, itself=False, push=None, grow=0.0):
    """Let a cloth fall on solid things and return where its points come to rest.
    `solids` are Parts (or (verts, faces)); `pins` are the points that are held."""
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, frames
    made = []

    def put(name, vs, fs):
        me = bpy.data.meshes.new(name)
        me.from_pydata([(p[0], -p[2], p[1]) for p in vs], [], fs)
        ob = bpy.data.objects.new(name, me)
        scene.collection.objects.link(ob)
        made.append(ob)
        return ob

    for k, solid in enumerate(solids):
        vs, fs = (solid.v, solid.f) if isinstance(solid, Part) else solid
        ob = put("solid%d" % k, vs, fs)
        ob.modifiers.new("hit", "COLLISION")
        ob.collision.thickness_outer = gap
        ob.collision.thickness_inner = 0.02
        ob.collision.cloth_friction = 12.0
    cloth = put("cloth", verts, faces)
    if len(pins):
        group = cloth.vertex_groups.new(name="held")
        group.add([int(i) for i in pins], 1.0, "REPLACE")
    m = cloth.modifiers.new("fall", "CLOTH")
    c = m.settings
    c.quality, c.mass, c.air_damping = 7, mass, 2.0
    c.tension_stiffness = c.compression_stiffness = stiff
    c.shear_stiffness, c.bending_stiffness = stiff * 0.4, bend
    c.tension_damping = c.compression_damping = 8.0
    if len(pins):
        c.vertex_group_mass = "held"
    if grow:      # more cloth than there is room for: it has to crumple, not squash
        c.shrink_min = -grow
        c.tension_stiffness = c.compression_stiffness = stiff * 5.0
        c.shear_stiffness = stiff * 2.0
    if push is not None:
        c.use_pressure, c.uniform_pressure_force = True, push
    m.collision_settings.distance_min = gap
    m.collision_settings.collision_quality = 3
    m.collision_settings.use_self_collision = itself
    m.collision_settings.self_distance_min = gap
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    for f in range(1, frames + 1):
        scene.frame_set(f)
    got = cloth.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    out = [np.array((v.co.x, v.co.z, -v.co.y)) for v in got.vertices]
    for ob in made:
        bpy.data.objects.remove(ob)
    scene.frame_set(1)
    return out


def grid(nu, nv):
    """Faces of a sheet of (nu + 1) x (nv + 1) points, row by row."""
    return [[j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i] for j in range(nv) for i in range(nu)]


# What each material looks like, near enough, for judging a shape before the game sees it:
# texture, tint, metres per repeat, roughness, metallic.
LOOKS = {
    "bark": ("bark_brown_02", (0.8, 0.72, 0.6), 0.45, 0.95, 0), "heart": ("weathered_brown_planks", (1.5, 1.25, 0.9), 0.3, 0.9, 0), "wood": ("weathered_brown_planks", (0.75, 0.66, 0.55), 0.9, 0.9, 0),
    "lath": ("weathered_brown_planks", (1.1, 0.95, 0.75), 0.7, 0.9, 0), "paintwood": ("wood_peeling_paint_weathered", (0.95, 0.92, 0.82), 0.8, 0.8, 0), "iron": ("rusty_metal_sheet", (0.5, 0.4, 0.33), 0.5, 0.75, 0.3),
    "steel": ("rusty_metal_sheet", (1.1, 1.05, 1.0), 0.4, 0.4, 0.6), "enamel": (None, (0.52, 0.51, 0.44), 1, 0.4, 0), "lining": ("leaves_forest_ground", (0.6, 0.5, 0.38), 0.9, 0.95, 0),
    "linen": (None, (0.36, 0.31, 0.23), 1, 1, 0), "gown": (None, (0.24, 0.27, 0.22), 1, 1, 0), "blanket": (None, (0.1, 0.1, 0.105), 1, 1, 0), "ticking": (None, (0.42, 0.37, 0.28), 1, 1, 0), "curtain": (None, (0.42, 0.37, 0.26), 1, 1, 0),
    "plush": (None, (0.2, 0.13, 0.07), 1, 1, 0), "worn": (None, (0.4, 0.31, 0.2), 1, 0.8, 0), "leather": (None, (0.09, 0.045, 0.03), 1, 0.55, 0), "rubber": (None, (0.03, 0.028, 0.026), 1, 0.7, 0), "cable": (None, (0.03, 0.03, 0.03), 1, 0.6, 0),
    "print": (None, (0.42, 0.33, 0.27), 1, 1, 0), "check": (None, (0.3, 0.33, 0.36), 1, 1, 0), "knit": (None, (0.27, 0.18, 0.09), 1, 1, 0), "flannel": (None, (0.27, 0.29, 0.31), 1, 1, 0), "wool": (None, (0.17, 0.11, 0.07), 1, 1, 0),
    "petal": (None, (0.62, 0.3, 0.12), 1, 0.3, 0), "tendril": (None, (0.55, 0.42, 0.3), 1, 0.4, 0), "vein": (None, (0.17, 0.02, 0.02), 1, 0.35, 0), "silk": (None, (0.6, 0.55, 0.45), 1, 0.5, 0),
    "thread": (None, (0.3, 0.26, 0.19), 1, 1, 0), "dark": (None, (0.02, 0.016, 0.013), 1, 0.8, 0), "straw": ("leaves_forest_ground", (0.9, 0.72, 0.45), 0.3, 1, 0), "thatch": (None, (0.02, 0.016, 0.012), 1, 1, 0),
    "frill": (None, (0.55, 0.3, 0.14), 1, 0.35, 0), "bone": (None, (0.6, 0.55, 0.42), 1, 0.6, 0), "plaster": ("worn_plaster_wall", (0.75, 0.74, 0.68), 0.9, 0.95, 0), "pane": (None, (0.6, 0.66, 0.62), 1, 0.08, 0), "photo": (None, (0.4, 0.34, 0.24), 1, 0.5, 0),
}


def preview(folder, parts, distance=None, views=((0.7, 0.35),), size=(640, 480), samples=20, near=None):
    """A look at each part on its own, on the processor: raking light, dark room."""
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "textures")
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = "CPU", samples, True
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.view_settings.view_transform = "AgX"
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.6, 0.62, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.09
    scene.world = world
    for m in bpy.data.materials:
        tex, tint, metres, rough, metal = LOOKS.get(m.name, (None, (0.4, 0.4, 0.4), 1, 0.8, 0))
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = rough, metal
        if m.name == "pane":
            bsdf.inputs["Alpha"].default_value = 0.22
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
        mul.inputs[0].default_value = 1.0
        mul.inputs[7].default_value = (*tint, 1)
        mul.inputs[6].default_value = (1, 1, 1, 1)
        if tex:
            img = nt.nodes.new("ShaderNodeTexImage")
            img.image = bpy.data.images.load(os.path.abspath(os.path.join(root, tex, tex + "_diff.jpg")), check_existing=True)
            uv, sc = nt.nodes.new("ShaderNodeUVMap"), nt.nodes.new("ShaderNodeMapping")
            sc.inputs["Scale"].default_value = (1 / metres,) * 3
            nt.links.new(uv.outputs[0], sc.inputs[0])
            nt.links.new(sc.outputs[0], img.inputs[0])
            nt.links.new(img.outputs[0], mul.inputs[6])
        ton, sep, lit = nt.nodes.new("ShaderNodeVertexColor"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMix")
        ton.layer_name = "Col"
        sep.operation, sep.inputs[1].default_value = "MULTIPLY_ADD", 1.1
        sep.inputs[2].default_value = 0.45
        lit.data_type, lit.blend_type = "RGBA", "MULTIPLY"
        lit.inputs[0].default_value = 1.0
        nt.links.new(ton.outputs[1], sep.inputs[0])
        nt.links.new(mul.outputs[2], lit.inputs[6])
        nt.links.new(sep.outputs[0], lit.inputs[7])
        nt.links.new(lit.outputs[2], bsdf.inputs["Base Color"])
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens, cam.data.clip_start = 30, 0.01
    lamp = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "AREA"))
    ground = bpy.data.meshes.new("ground")
    ground.from_pydata([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [], [[0, 1, 2, 3]])
    floor = bpy.data.objects.new("ground", ground)
    for ob in (cam, lamp, floor):
        scene.collection.objects.link(ob)
    gm = bpy.data.materials.new("groundmat")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.1, 0.085, 0.07, 1)
    ground.materials.append(gm)
    scene.camera = cam
    shown = [ob for ob in scene.objects if ob.type == "MESH" and ob is not floor]
    for ob in shown:
        if parts and ob.name not in parts:
            ob.hide_render = True
    for ob in shown:
        if parts and ob.name not in parts:
            continue
        for other in shown:
            other.hide_render = other is not ob
        box = np.array([ob.matrix_world @ Vector(c) for c in ob.bound_box])
        mid, reach = (box.min(0) + box.max(0)) * 0.5, float(np.linalg.norm(box.max(0) - box.min(0)))
        floor.hide_render = bool(box.min(0)[2] < -0.02)
        for k, (yaw, pitch) in enumerate(views):
            at = Vector(near if near is not None and k else mid)
            far = distance if distance and k else reach * 1.05
            d = Vector((math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
            cam.location = at + d * far
            cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            side = Vector((math.cos(yaw), math.sin(yaw), 0))
            lamp.location = at + d * far * 0.55 - side * far * 0.9 + Vector((0, 0, far * 0.5))
            lamp.rotation_euler = (at - lamp.location).to_track_quat("-Z", "Y").to_euler()
            lamp.data.size, lamp.data.energy = far * 0.12, 26.0 * far * far
            scene.render.filepath = os.path.join(folder, "pv_%s_%d.png" % (ob.name, k))
            bpy.ops.render.render(write_still=True)


def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def export(path):
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True, export_materials="EXPORT", export_image_format="NONE",
                              export_vertex_color="ACTIVE", export_animations=False, export_tangents=False)
    print("WROTE", path, flush=True)


def save_png(path, rgba):
    h, w = rgba.shape[:2]
    img = bpy.data.images.new("out", w, h, alpha=True)
    img.pixels.foreach_set(np.flipud(rgba).astype(np.float32).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    print("WROTE", path, flush=True)
