"""The papered walls of the bedroom and the flat's hall (assets/models/own/bedroom/walls.glb).

  blender -b --factory-startup -P tools/models/bed_walls.py -- [--look DIR]

Three layers: plaster, a brown lining, the printed paper. Where rain came through the roof
the paste let go first at the seams under the ceiling, and the paper's own weight did the
rest; under the window sixty winters of condensation rotted it off the wall. Which bits are
gone is one small picture per room (mask_*.png: r torn, g damp, b mould); the shader
(src/shaders/home_wall.gdshader) gives the edges their detail. Every sheet that hangs is
a real one, and hangs from the edge of the place it came off.
"""
import argparse
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bed_kit import OUT, blur, fbm, mix, printed, save, srgb, step, wrap      # noqa: E402
from home_kit import V, look, reset      # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--look", default="")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
UP, TALL = 3.2, 3.0
ROLL = 0.53                      # a roll of paper is this wide
rng = np.random.default_rng(1961)

# name, start (x, z), end (x, z), out into the room, openings (from, to, foot, head along the wall)
BED = [("n", (10.1, -0.8), (15.9, -0.8), (0, 1), [(2.2, 3.6, 0.6, 2.3)]),
       ("s", (10.1, 4.5), (15.9, 4.5), (0, -1), [(1.4, 2.5, 0.0, 2.1)]),
       ("w", (10.1, -0.8), (10.1, 4.5), (1, 0), []),
       ("e", (15.9, -0.8), (15.9, 4.5), (-1, 0), [])]
HALL = [("n", (10.3, 4.7), (15.9, 4.7), (0, 1), [(1.2, 2.3, 0.0, 2.1)]),
        ("s", (10.3, 7.9), (15.9, 7.9), (0, -1), [(0.7, 1.8, 0.0, 2.3)]),
        ("w", (10.3, 4.7), (10.3, 7.9), (1, 0), [(1.5, 2.6, 0.0, 2.1)]),
        ("e", (15.9, 4.7), (15.9, 7.9), (-1, 0), [])]
# What came off: wall, kind, along, height it still holds at, width, how much of it hangs.
#   "top"   let go under the ceiling and folded over, so its brown back shows
#   "side"  let go along a seam and curls off sideways (+ width: held on its right)
TEARS = {
    "bed": [("n", "top", 0.42, 1.62, 0.44, 0.95), ("n", "top", 1.25, 2.38, 0.26, 0.6), ("n", "side", 4.24, 1.15, 0.24, 1.15), ("n", "top", 4.95, 2.12, 0.50, 0.8), ("n", "side", 1.86, 0.75, -0.17, 0.7),
            ("w", "top", 1.12, 1.92, 0.36, 1.0), ("w", "top", 2.75, 2.40, 0.24, 0.7), ("w", "side", 0.27, 1.25, -0.24, 1.4), ("w", "side", 4.77, 0.6, 0.16, 0.8),
            ("e", "top", 1.42, 2.44, 0.40, 0.7), ("e", "top", 3.95, 1.98, 0.42, 0.9), ("e", "side", 2.92, 1.85, -0.18, 0.75), ("e", "side", 0.27, 0.9, 0.22, 1.1),
            ("s", "top", 3.55, 2.28, 0.34, 0.75), ("s", "side", 4.77, 1.2, -0.20, 1.0), ("s", "top", 0.45, 2.05, 0.46, 0.8)],
    "hall": [("n", "top", 0.42, 2.2, 0.36, 0.8), ("n", "top", 3.45, 1.75, 0.46, 0.95), ("n", "side", 4.24, 1.0, 0.22, 1.1), ("s", "top", 2.65, 2.30, 0.30, 0.8), ("s", "top", 4.51, 1.5, 0.52, 0.8),
             ("s", "side", 3.71, 1.2, -0.18, 0.9), ("e", "top", 0.8, 1.55, 0.50, 0.85), ("e", "side", 2.12, 0.9, 0.24, 1.3), ("w", "top", 0.5, 2.3, 0.30, 0.7)],
}


def snap():
    """Paper lets go at a seam. Seams lie on whole rolls of the building's own metres."""
    for room, walls in (("bed", BED), ("hall", HALL)):
        start = {w[0]: (w[1][0] if w[1][0] != w[2][0] else w[1][1]) for w in walls}
        out = []
        for wall, kind, at, hold, wide, hang in TEARS[room]:
            edge = at - abs(wide) / 2 if kind == "top" else at
            seam = round((edge + start[wall]) / ROLL) * ROLL - start[wall]
            out.append((wall, kind, max(at + seam - edge, 0.02), hold, wide, hang))
        TEARS[room] = out


snap()


# ---------------------------------------------------------------- what is gone

ROWS, COLS = 256, 1024


def mask(room, walls):
    """Four walls, one above the other, the first at the bottom; r torn, g damp, b mould."""
    out = np.zeros((ROWS * 4, COLS, 3))
    for i, (name, a, b, _, holes) in enumerate(walls):
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        start = a[0] if a[0] != b[0] else a[1]
        y, x = np.meshgrid((np.arange(ROWS) + 0.5) / ROWS * TALL, (np.arange(COLS) + 0.5) / COLS * length, indexing="ij")
        s = 100 * i + (0 if room == "bed" else 1000)
        broad = fbm(x, y, 0.9, 0.6, 5, s + 1)
        damp = np.zeros_like(x)
        torn = np.zeros_like(x) + 0.16 + (broad - 0.5) * 0.28
        # Rain through the roof: under the ceiling and in the corners, in tongues.
        tongues = fbm(x, y * 0.12, 0.30, 0.5, 4, s + 2)
        reach = 0.12 + 1.5 * step(tongues, 0.50, 0.78) + 0.7 * (step(x, 0.5, 0.0) + step(x, length - 0.5, length)) * fbm(x, y, 0.3, 0.3, 3, s + 3)
        damp = np.maximum(damp, step(TALL - y, reach, reach * 0.55))
        # Damp from the floor.
        rise = 0.10 + 0.32 * fbm(x, y, 0.5, 5.0, 4, s + 4) ** 2 * 2
        damp = np.maximum(damp, step(y, rise, rise * 0.4) * 0.8)
        torn += 0.13 * step(y, rise * 0.9, 0.02) + 0.05 * step(TALL - y, 0.18, 0.0)
        mould = np.zeros_like(x)
        for h0, h1, foot, head in holes:
            if foot > 0.1:       # a window: it wept all winter
                fan = 0.18 + 0.25 * fbm(y, y * 0, 0.2, 1, 3, s + 5)
                under = step(x, h0 - fan, h0 + 0.05) * step(x, h1 + fan, h1 - 0.05) * step(y, foot + 0.06, foot - 0.06)
                damp = np.maximum(damp, under)
                torn += under * (0.10 + 0.40 * step(fbm(x, y, 0.16, 0.22, 4, s + 6), 0.38, 0.62))
                mould = np.maximum(mould, under * (0.55 + 0.5 * step(y, 0.5, 0.1)))
                side = (step(np.abs(x - h0), 0.22, 0.02) + step(np.abs(x - h1), 0.22, 0.02)) * step(y, 0.4, 0.8) * step(y, head + 0.25, head - 0.2)
                damp, mould = np.maximum(damp, side * 0.6), np.maximum(mould, side * 0.5)
        mould = np.maximum(mould, step(y, 0.35, 0.05) * 0.42 * damp + step(TALL - y, 0.5, 0.0) * 0.4 * damp)
        for wall, kind, at, hold, wide, _ in TEARS[room]:
            if wall != name:
                continue
            wob = (fbm(y, x * 0, 0.13, 1, 5, s + 31 + int(at * 100)) - 0.5) * 0.16
            sill = (fbm(x, y * 0, 0.07, 1, 4, s + 33 + int(at * 100)) - 0.5) * 0.22       # no tear runs level
            if kind == "top":
                grow = 0.55 + 0.6 * step(y, hold - 0.05, TALL - 0.2)      # narrow where it stopped, wide where it began
                body = step(x, at - wide / 2 - 0.012, at - wide / 2 + 0.012) * step(x, at - wide / 2 + wide * grow + wob + 0.03, at - wide / 2 + wide * grow + wob - 0.03) * step(y, hold - 0.04 + sill * 0.4, hold + 0.04 + sill * 0.4)
            else:
                lo, hi = (at, at + wide) if wide > 0 else (at + wide, at)
                mid = hold + 0.0
                tall = [t for t in TEARS[room] if t[0] == name and t[2] == at][0][5]
                slack = 0.10 * (np.abs((y - mid) / tall * 2 - 1) ** 2) * np.sign(wide)       # it tapers away at both ends
                body = step(x, lo - 0.015 + (wob * 0.5 + slack if wide < 0 else 0), lo + 0.015 + (wob * 0.5 + slack if wide < 0 else 0)) * step(x, hi + 0.015 + (wob * 0.5 - slack if wide > 0 else 0), hi - 0.015 + (wob * 0.5 - slack if wide > 0 else 0)) * step(y, mid - 0.03 + sill * 0.3, mid + 0.06 + sill * 0.3) * step(y, mid + tall + 0.05, mid + tall - 0.12)
            torn = np.maximum(torn, body * 0.86)
            damp = np.maximum(damp, body * 0.55)
        # Seams: a hairline that has opened here and there.
        k = np.abs(((x + start) / ROLL) % 1 - 0.5) * ROLL
        seam = step(ROLL / 2 - k, 0.012, 0.0) * step(fbm(y, x, 0.25, 9.0, 3, s + 7), 0.45, 0.62)
        torn = np.maximum(torn, seam * 0.55)
        out[i * ROWS:(i + 1) * ROWS] = np.dstack([torn, blur(damp, 2), blur(np.clip(mould, 0, 1), 3)])
    save("mask_%s.png" % room, out)


# ---------------------------------------------------------------- walls and what hangs off them

class Mesh:
    def __init__(self):
        self.v, self.f, self.uv, self.col = [], [], [], []

    def grid(self, pts, uvs, facing):
        """pts[i][j] in game axes; faces turned to look along `facing` (a function or a vector)."""
        k = len(self.v)
        nu, nv = len(pts), len(pts[0])
        self.v += [V(*p) for row in pts for p in row]
        flat = [q for row in uvs for q in row]
        a, b, c = V(*pts[0][0]), V(*pts[1][0]), V(*pts[0][1])
        turn = (b - a).cross(c - a).dot(V(*facing)) < 0
        for i in range(nu - 1):
            for j in range(nv - 1):
                q = [i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1]
                if turn:
                    q.reverse()
                self.f.append(tuple(k + w for w in q))
                self.uv += [flat[w] for w in q]

    def make(self, name, angle=60):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(self.uv, np.float32).ravel())
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        me.shade_smooth()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        print("%-12s %6d tris" % (name, len(me.polygons)))
        return ob


def wall_mesh(room, walls):
    m = Mesh()
    for i, (name, a, b, out, holes) in enumerate(walls):
        a, b, o = np.array(a, float), np.array(b, float), np.array(out, float)
        length = np.linalg.norm(b - a)
        d = (b - a) / length
        xs = sorted(set([0.0, length] + [h for hole in holes for h in hole[:2]] + [q for q in np.arange(0.48, length - 0.2, 0.48)]))
        ys = sorted(set([0.0, TALL] + [h for hole in holes for h in hole[2:]] + [0.45, 0.95, 1.45, 1.9, 2.45]))
        for x0, x1 in zip(xs, xs[1:]):
            for y0, y1 in zip(ys, ys[1:]):
                cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
                if any(h[0] < cx < h[1] and h[2] < cy < h[3] for h in holes):
                    continue
                pts, uvs = [], []
                for x in (x0, x1):
                    row, ur = [], []
                    for y in (y0, y1):
                        p = a + d * x + o * 0.001
                        row.append((p[0], UP + y, p[1]))
                        ur.append((x / length, (i + np.clip(y / TALL, 0.003, 0.997)) / 4))
                    pts.append(row)
                    uvs.append(ur)
                m.grid(pts, uvs, (o[0], 0, o[1]))
    return m.make("walls_" + room)


def flaps(room, walls):
    """The paper that let go. UV is where on the wall it used to be, in metres (as planar_frame has it)."""
    m = Mesh()
    r = np.random.default_rng(77 if room == "bed" else 78)
    for name, a, b, out, _ in walls:
        a, b, o = np.array(a, float), np.array(b, float), np.array(out, float)
        length = np.linalg.norm(b - a)
        d = (b - a) / length

        def world(x, y, off):
            p = a + d * x + o * (off + 0.0015)
            return (p[0], UP + y, p[1])

        def was(x, y):
            p = a + d * x
            return (p[1] if abs(o[0]) > 0.5 else p[0], -(UP + y))
        for wall, kind, at, hold, wide, hang in TEARS[room]:
            if wall != name:
                continue
            seed = int(at * 97 + hold * 31)
            across, along = 9, 22
            pts, uvs = [], []
            if kind == "top":
                whole = (TALL - hold) * hang
                for i in range(across + 1):
                    t = i / across
                    x = at + (t - 0.5) * wide
                    # Its free edge is torn, longest in the middle or to one side.
                    much = whole * (0.72 + 0.45 * float(fbm(np.array([t]), np.array([0.0]), 0.23, 1.0, 3, seed)[0]) - 0.35 * abs(t - 0.4) ** 1.5)
                    row, ur = [], []
                    ang, px, py = math.pi / 2, 0.0, hold - 0.015
                    big = 0.022 + 0.016 * math.sin(t * 3 + seed)
                    for j in range(along + 1):
                        s = j / along
                        row.append(world(x + 0.03 * wide * math.sin(s * 5 + seed) + (t - 0.5) * wide * -0.10 * s, py, max(px, 0.0)))
                        ur.append(was(x, hold - 0.015 + s * much))
                        ds = much / along
                        # Up off the wall, over in a tight bend, then it simply hangs, and its end curls back.
                        want = math.pi / 2 - math.pi * 1.02 * float(step(np.array(s * much), 0.004, 0.004 + math.pi * big)) - 0.5 * float(step(np.array(s), 0.72, 1.0)) * (1 + math.sin(seed + t * 4))
                        ang = want
                        px += math.cos(ang) * ds + (0.012 * ds / 0.05 if s < 0.2 else 0.0)
                        py += math.sin(ang) * ds
                    pts.append(row)
                    uvs.append(ur)
                # Seen from the room it is the back that shows; the shader works that out from FRONT_FACING.
                m.grid(pts, uvs, (o[0], 0, o[1]))
            else:
                tall = hang
                w, sign = abs(wide), (1 if wide > 0 else -1)
                hinge = at + wide      # held on this side
                for i in range(along + 1):
                    t = i / along
                    y = hold + t * tall
                    much = w * (0.35 + 0.75 * math.sin(math.pi * min(1.0, 0.12 + t * 0.95)) ** 0.7) * (0.8 + 0.4 * float(fbm(np.array([t]), np.array([0.0]), 0.15, 1.0, 3, seed)[0]))
                    row, ur = [], []
                    px, off = 0.0, 0.0
                    curl = (1.5 + 2.2 * t) * (0.8 + 0.4 * math.sin(seed))
                    for j in range(across + 1):
                        s = j / across
                        row.append(world(hinge - sign * px, y - 0.02 * s * s, off))
                        ur.append(was(hinge - sign * s * much, y))
                        ang = curl * s ** 1.3
                        px += math.cos(ang) * much / across
                        off += math.sin(ang) * much / across
                    pts.append(row)
                    uvs.append(ur)
                m.grid(pts, uvs, (o[0], 0, o[1]))
    return m.make("paper_" + room)


sc = reset()
ROSE, WINE, SAGE = (0.30, 0.150, 0.115), (0.17, 0.060, 0.052), (0.165, 0.165, 0.095)
FADED, BUFF, DUSK = (0.33, 0.235, 0.165), (0.22, 0.135, 0.09), (0.20, 0.185, 0.115)
places = []
for q in range(400):      # as close as they will go without touching
    p = rng.random(2)
    if all(math.hypot(wrap(p[0] - o[0], 1.0), wrap(p[1] - o[1], 1.0)) > 0.155 for o in places):
        places.append((float(p[0]), float(p[1]), float(rng.uniform(0.0165, 0.0235)), float(rng.uniform(-1.1, 1.1))))
kinds = [(ROSE, WINE, SAGE), (FADED, BUFF, DUSK)]
save("print_bed.jpg", srgb(printed(1024, ROLL, (0.455, 0.400, 0.290), [(*p, kinds[int(i % 5 in (1, 3))]) for i, p in enumerate(places)], 5)))
OCHRE, UMBER, REED = (0.33, 0.215, 0.105), (0.205, 0.115, 0.05), (0.20, 0.19, 0.10)
save("print_hall.jpg", srgb(printed(512, ROLL, (0.42, 0.385, 0.285), [((i * 0.2 + 0.1) % 1, (j * 0.25 + 0.125 * (i % 2)) % 1, 0.018, 0.0, (OCHRE, UMBER, REED)) for i in range(5) for j in range(4)], 6, 0.8)))
mask("bed", BED)
mask("hall", HALL)
obs = [wall_mesh("bed", BED), wall_mesh("hall", HALL), flaps("bed", BED), flaps("hall", HALL)]
bpy.ops.object.select_all(action='DESELECT')
for o in obs:
    o.select_set(True)
bpy.context.view_layer.objects.active = obs[0]
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "walls.glb"), export_format='GLB', use_selection=True, export_materials='NONE', export_yup=True, export_apply=True)
if A.look:
    look(os.path.join(A.look, "walls_n.jpg"), (12.2, UP + 1.6, 3.2), (12.2, UP + 1.6, -0.8), 20, (900, 640), 16)
    look(os.path.join(A.look, "walls_nw.jpg"), (11.6, UP + 1.9, 1.2), (10.6, UP + 2.2, -0.8), 28, (640, 640), 16)
