"""Small mesh-building kit for props modelled in code. Runs inside Blender.

Everything is written in the game's own axes (x right, y up, z towards the
south wall) and in metres; `Part.object` turns it into Blender's axes and the
glTF exporter turns it back. Vertex colour carries what a texture cannot know:
  r = how open the spot is (ambient occlusion, ray traced here)
  g = how worn, rotten or mossy it is
  b = how far it swings in a draught
"""
import math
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


class Part:
    def __init__(self, name):
        self.name = name
        self.v, self.f, self.uv, self.mat, self.flat, self.g, self.b = [], [], [], [], [], [], []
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

    def object(self):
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
        for a, g, b in zip(ao, self.g, self.b):
            flatlist += [a, min(max(g, 0.0), 1.0), min(max(b, 0.0), 1.0), 1.0]
        col.data.foreach_set("color", flatlist)
        me.color_attributes.active_color = col
        me.update()
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        tris = sum(len(f) - 2 for f in self.f)
        size = np.ptp(np.array(self.v), axis=0).round(2)
        print(f"PART {self.name}: {tris} tris, {len(names)} materials, size {size}", flush=True)
        return ob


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
