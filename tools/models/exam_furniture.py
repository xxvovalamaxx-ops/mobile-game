"""The exam room's furniture: a doctor's room left in the middle of a day.

    blender -b --factory-startup -P tools/models/exam_furniture.py [-- --only=couch,cabinet,...]

Every object is built at true size in its own space (y up, z towards whoever stands in front of
it) and written to assets/models/own/exam/<object>.glb; src/world/dress_exam.gd places them.
Three skins: "solid" (enamel, plating, iron, rubber, china, dark glass: exam_solid.gdshader reads
which from the point's alpha), "soft" (leather, stuffing, canvas, board) and "wood"; besides
those "paper" (an atlas, exam_paper.py) and "glass". UV is in metres except on paper.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np                                                                             # noqa: E402
from mathutils import Matrix, Vector                                                           # noqa: E402
import exam_kit as kit                                                                         # noqa: E402
from exam_kit import Shape, bend, field, lerp, move, smooth, turn, wobble                      # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ONLY = next((a[7:].split(",") for a in ARGS if a.startswith("--only=")), None)
ENAMEL, CHROME, IRON, RUBBER, CHINA, AMBER, CARD, CLOTH, BRASS = [i / 8 for i in range(9)]
LEATHER, STUFFING, CANVAS, BOARD = 0.0, 0.25, 0.5, 0.75
TAU = math.tau


# ---------------------------------------------------------------- pieces

def part(s, make, kind=0.0, xf=None, wear=None, dust=0.8):
    """Run `make()`, then say what the points it added are made of and where they go. `wear(p, w)` ages them."""
    since = len(s.v)
    make()
    for i in range(since, len(s.v)):
        w = s.c[i][0]
        s.c[i] = (wear(s.v[i], w) if wear else w, dust, kind)
        if xf is not None:
            s.v[i] = xf @ s.v[i]
    return since


def pipe(s, pts, r, kind=ENAMEL, n=10, wear=0.12, foot=0.0, xf=None, caps=True):
    """A tube; `foot`: how high rust has climbed it from the floor."""
    def age(p, w):
        up = smooth(foot, 0.0, p.y + 0.05 * wobble(p, 14.0, 3.0)) if foot else 0.0
        return max(w if caps else 0.0, 0.0) * 0.0 + wear * (1.0 + wobble(p, 11.0, 5.0)) + 0.85 * up
    if kit.COARSE > 1:
        pts, n = (pts if len(pts) < 8 else list(pts)[::2] + [pts[-1]]), max(4, n // 2)
    return part(s, lambda: s.tube(pts, r, n=n, wear=wear, caps=caps), kind, xf, age)


def lathe(s, prof, at=(0, 0, 0), kind=CHROME, n=16, wear=0.15, xf=None, tilt=None):
    m = Matrix.Translation(at) @ (tilt or Matrix.Identity(4))
    n = max(5, n // 2) if kit.COARSE > 1 else n
    return part(s, lambda: s.lathe(prof, n=n, wear=wear), kind, (xf @ m) if xf else m, lambda p, w: w * (1.0 + 0.8 * wobble(p, 20.0, 2.0)))


def rust_down(base, spread=0.35):
    """More rust the nearer the floor: feet stand in the wet."""
    return lambda p, w: w + base * smooth(spread, 0.0, p.y + 0.06 * wobble(p, 7.0, 9.0))


def box(s, lo, hi, r=0.006, kind=ENAMEL, seg=1, cut=0.2, wear=0.06, edge=0.5, xf=None, dent=0.0, seed=0.0, skip=(), age=None):
    return part(s, lambda: s.rbox(lo, hi, r, seg, cut, wear, edge, 0.8, kind, dent, seed, skip), kind, xf, age)


def screw(s, at, out, r=0.004, kind=IRON, xf=None, seed=0):
    """A round-headed slotted screw, its slot turned anyhow."""
    if kit.COARSE > 1:
        return
    z = Vector(out).normalized()
    m = Matrix.Translation(at) @ Vector((0, 1, 0)).rotation_difference(z).to_matrix().to_4x4() @ Matrix.Rotation(seed * 2.4, 4, 'Y')
    lathe(s, [(r, 0.0), (r * 0.93, r * 0.35), (r * 0.6, r * 0.62), (0.0, r * 0.7)], kind=kind, n=8, wear=0.6, xf=(xf @ m) if xf else m)
    box(s, (-r * 0.8, r * 0.55, -r * 0.12), (r * 0.8, r * 0.74, r * 0.12), 0.0002, RUBBER, xf=(xf @ m) if xf else m, skip=("-y",))


def hull(s, pts, kind, wear=0.6, dust=0.8, uv=None, seed=0):
    """A broken lump: the hull of some points, every face its own."""
    import bmesh
    bm = bmesh.new()
    for p in pts:
        bm.verts.new(p)
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bm.normal_update()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        s.face(*[s.p(v.co, uv or [(v.co.z + seed, v.co.y), (v.co.x + seed, v.co.z), (v.co.x + seed, v.co.y)][ax], wear, dust, kind) for v in f.verts])
    bm.free()


def plate(s, at, size, thick, kinds, seed, tilt=0.05, sides=(5, 9), uv0=(0, 0)):
    """A flat broken piece lying about: front skin of one kind, body of another, a ragged outline."""
    r = random.Random(seed)
    n = r.randint(*sides)
    ang = sorted(r.uniform(0, TAU) for _ in range(n))
    ring = []
    for i, a in enumerate(ang):
        rad = size * r.uniform(0.6, 1.0)
        ring.append((math.cos(a) * rad, math.sin(a) * rad * 0.8))
    # Break the long straight sides.
    fine = []
    if kit.COARSE > 1 and size < 0.022:
        return
    for a, b in zip(ring, ring[1:] + ring[:1]):
        if size < 0.03 or kit.COARSE > 1:
            fine.append(a)
            continue
        fine += [a, (lerp(a[0], b[0], 0.35) + r.gauss(0, size * 0.05), lerp(a[1], b[1], 0.35) + r.gauss(0, size * 0.05)),
                 (lerp(a[0], b[0], 0.7) + r.gauss(0, size * 0.05), lerp(a[1], b[1], 0.7) + r.gauss(0, size * 0.05))]
    m = Matrix.Translation(at) @ Matrix.Rotation(r.uniform(0, TAU), 4, 'Y') @ Matrix.Rotation(r.gauss(0, tilt), 4, 'X') @ Matrix.Rotation(r.gauss(0, tilt), 4, 'Z')
    u, v = r.uniform(0, 3), r.uniform(0, 3)
    top = [s.p(m @ Vector((x, thick, -y)), (u + x, v + y), 0.2, 0.8, kinds[0]) for x, y in fine]
    mid = s.p(m @ Vector((0, thick, 0)), (u, v), 0.1, 0.8, kinds[0])
    for i in range(len(fine)):
        s.face(mid, top[i], top[(i + 1) % len(fine)])
    a = [s.p(m @ Vector((x, thick, -y)), (u + x, v + y), 1.0, 0.3, kinds[1]) for x, y in fine]
    b = [s.p(m @ Vector((x * 1.02 + r.gauss(0, thick * 0.3), 0.0, -y * 1.02)), (u + x, v + y + thick), 1.0, 0.3, kinds[1]) for x, y in fine]
    for i in range(len(fine)):
        j = (i + 1) % len(fine)
        s.face(a[j], a[i], b[i], b[j])


def done(s, among=(), shade=0.3, ground=0.0, angle=48.0, rays=40):
    s.finish(angle=angle, shade=shade, rays=rays, ground=ground, among=among)


def split(poly, r):
    """Two halves of a convex piece, along a crack that wanders."""
    p = np.array(poly, float)
    mid, a = p.mean(0) + np.array([r.gauss(0, 0.014), r.gauss(0, 0.014)]), r.uniform(0, math.pi)
    d = np.array([math.cos(a), math.sin(a)])
    n = np.array([-d[1], d[0]])
    side = (p - mid) @ n
    halves, cuts = ([], []), []
    for i in range(len(p)):
        j = (i + 1) % len(p)
        halves[int(side[i] > 0)].append(p[i])
        if side[i] * side[j] < 0:
            c = p[i] + (p[j] - p[i]) * side[i] / (side[i] - side[j])
            halves[0].append(c)
            halves[1].append(c)
            cuts.append(c)
    if len(cuts) != 2:
        return [poly]
    out = []
    u = cuts[1] - cuts[0]
    wob = [(t, r.gauss(0, 0.0035)) for t in (0.2, 0.38, 0.6, 0.81)]
    for h, sg in zip(halves, (-1, 1)):
        ring = []
        for i in range(len(h)):
            q, nx = h[i], h[(i + 1) % len(h)]
            ring.append(q)
            ends = [k for k in (0, 1) if np.allclose(q, cuts[k])]
            if ends and any(np.allclose(nx, c) for c in cuts):
                for t, w in (wob if ends[0] == 0 else wob[::-1]):
                    ring.append(cuts[0] + u * t + n * (w + sg * 0.00045))
        out.append([tuple(q) for q in ring])
    return out


def chip(s, poly, z1, deep, bevel, xf, uv0, wear):
    """A piece of glazed tile: a worn rim, a biscuit side."""
    c = np.mean(np.array(poly), 0)
    inn = [(lerp(x, c[0], bevel / max(math.hypot(x - c[0], y - c[1]), 0.004)), lerp(y, c[1], bevel / max(math.hypot(x - c[0], y - c[1]), 0.004))) for x, y in poly]
    at = lambda p, z: xf @ Vector((p[0], p[1], z))
    uv = lambda p: (p[0] + uv0[0], p[1] + uv0[1])
    top = [s.p(at(p, z1), uv(p), wear, 0.8, CHINA) for p in inn]
    hub = s.p(at(c, z1), uv(c), wear, 0.8, CHINA)
    for i in range(len(poly)):
        s.face(hub, top[i], top[(i + 1) % len(poly)])
    rim = [s.p(at(p, z1 - bevel), uv(p), min(1.0, wear + 0.45), 0.4, CHINA) for p in poly]
    s.strip([rim + rim[:1], top + top[:1]])
    a = [s.p(at(p, z1 - bevel), uv(p), 0.9, 0.2, CARD) for p in poly]
    b = [s.p(at(p, z1 - deep), uv(p), 0.9, 0.2, CARD) for p in poly]
    s.strip([b + b[:1], a + a[:1]])


# ---------------------------------------------------------------- the couch

class Pad:
    """An upholstered pad on a board: u along it, v across, wrapped over its edges and nailed underneath."""

    R = 0.026

    def __init__(self, length, width, thick, xf, seed, rips, slits=(), hollow=(0.5, 0.5, 0.014)):
        self.L, self.W, self.T, self.xf, self.seed, self.rips, self.slits, self.hollow = length, width, thick, xf, seed, rips, slits, hollow
        self.wrap = self.R * math.pi / 2 + thick - self.R - 0.003

    def over(self, u, v):
        cu, cv = np.clip(u, self.R, self.L - self.R), np.clip(v, self.R, self.W - self.R)
        return cu, cv, np.hypot(u - cu, v - cv)

    def outline(self, u, v):
        return self.wrap + 0.004 * field(u, v, 9.0, self.seed) - self.over(u, v)[2]

    def holes(self, u, v):
        """How deep inside a rip, in metres; negative outside."""
        out = np.full(np.shape(u), -1.0)
        rag = 0.007 * field(u, v, 22.0, self.seed + 3) + 0.0035 * field(u, v, 70.0, self.seed + 4, 2)
        for pts, width in self.rips:
            pts = np.array(pts, float)
            best = np.full(np.shape(u), -1.0)
            ln = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
            for k in range(len(pts) - 1):
                d = pts[k + 1] - pts[k]
                t = np.clip(((u - pts[k, 0]) * d[0] + (v - pts[k, 1]) * d[1]) / (d @ d), 0, 1)
                along = (ln[k] + t * (ln[k + 1] - ln[k])) / ln[-1]
                w = width * np.clip(np.sin(np.pi * np.clip(along * 0.94 + 0.03, 0, 1)), 0, 1) ** 0.7 * (0.75 + 0.35 * np.sin(along * 9.0 + self.seed))
                best = np.maximum(best, w - np.hypot(u - pts[k, 0] - t * d[0], v - pts[k, 1] - t * d[1]))
            out = np.maximum(out, np.where(best > -0.05, best + rag * np.clip(1 + best / 0.02, 0.15, 1), best))
        return out

    def place(self, u, v, lift):
        """A point of the unrolled skin in the room, `lift` out from it."""
        cu, cv, t = self.over(u, v)
        cu, cv, t = float(cu), float(cv), float(t)
        du, dv = ((u - cu) / t, (v - cv) / t) if t > 1e-9 else (0.0, 0.0)
        a = min(t / self.R, math.pi / 2)
        down = max(0.0, t - self.R * math.pi / 2)
        side, up = math.sin(a) * self.R, math.cos(a) * self.R
        p = Vector((cu + du * side, self.T - self.R + up - down, -(cv + dv * side)))
        n = Vector((du * math.sin(a), math.cos(a), -dv * math.sin(a)))
        return self.xf @ (p + n * lift)

    def relief(self, u, v, d=9.0):
        """How far the skin stands out: the hollow of fifty years of patients, the springs below, creases, curled rips."""
        t = float(self.over(u, v)[2])
        hx, hy, deep = self.hollow
        f = lambda sc, k, o=3: float(field(u, v, sc, self.seed + k, o))
        inn = smooth(0.0, 0.09, min(u, v, self.L - u, self.W - v))
        h = -deep * math.exp(-((u - hx * self.L) / (0.3 * self.L)) ** 2 - ((v - hy * self.W) / 0.17) ** 2)
        h += 0.0032 * inn * math.cos(TAU * u / 0.118) * math.cos(TAU * v / 0.118) + 0.004 * f(5.0, 10) * inn
        crease = abs(float(field(u * 0.55 + v * 0.35, v - u * 0.25, 13.0, self.seed + 11, 2)))
        h -= 0.0042 * max(0.0, 1.0 - crease / 0.16) * smooth(-0.1, 0.35, f(4.0, 12, 2))
        # The skin is gathered where it goes over the edge.
        along = u + v if min(u, self.L - u) > min(v, self.W - v) else v - u
        h += 0.0019 * math.sin(along * TAU / 0.031 + 2.2 * f(6.0, 13, 2)) * math.exp(-((t - 0.004) / 0.03) ** 2) * (1 if t > 0 else math.exp(-(min(u, v, self.L - u, self.W - v) / 0.04)))
        curl = max(0.0, 0.35 + 0.9 * f(12.0, 14, 2))
        h += (0.0025 + 0.02 * curl) * math.exp(-d / 0.0105) if d < 0.07 else 0.0
        return h

    def build(self, s):
        W = self.wrap
        s.use("soft")
        lim = (-W - 0.012, -W - 0.012, self.L + W + 0.012, self.W + W + 0.012)

        def paint(u, v, d):
            t = float(self.over(u, v)[2])
            w = 0.1 + 0.16 * float(field(u, v, 6.0, self.seed + 20)) + 0.5 * math.exp(-d / 0.02) + 0.3 * math.exp(-((t - 0.02) / 0.014) ** 2)
            hx, hy, _ = self.hollow
            w += 0.22 * math.exp(-((u - hx * self.L) / 0.3) ** 2 - ((v - hy * self.W) / 0.18) ** 2)
            return (w, 0.85, LEATHER)

        s.torn(self.outline, lambda u, v: np.maximum(self.holes(u, v), self.slit(u, v)), lambda u, v, d: self.place(u, v, self.relief(u, v, d)), 0.0022, lambda u, v: (u + self.seed, v),
               0.021, paint, tol=0.0014, step=0.0025, bounds=lim, rim=(1.0, 0.2, CANVAS), seed=self.seed, near=0.0075)
        # What it was stuffed with, crumbling, deepest in the middle of a rip.
        if self.rips:
            deep = lambda u, v: 0.0035 + 0.026 * smooth(0.0, 0.04, float(self.holes(np.array(u), np.array(v)))) + 0.0055 * float(field(u, v, 26.0, self.seed + 30, 4)) + 0.003 * float(field(u, v, 90.0, self.seed + 31, 2))
            s.torn(lambda u, v: np.minimum(self.holes(u, v) + 0.017, self.outline(u, v) - 0.004), lambda u, v: np.full(np.shape(u), -1.0), lambda u, v, d: self.place(u, v, -deep(u, v)), 0.001,
                   lambda u, v: (u + self.seed, v), 0.0088, lambda u, v, d: (smooth(0.0, 0.03, float(self.holes(np.array(u), np.array(v)))), 0.5, STUFFING), tol=0.004, step=0.004, bounds=lim, rim=(1, 0, STUFFING), seed=5)
            self.hairs(s)
        # The board it is nailed to, and a bead sewn round the top.
        part(s, lambda: s.rbox((0.004, -0.013, -self.W + 0.004), (self.L - 0.004, 0.004, -0.004), 0.002, 1, 0.3, 0.4, 0.3), BOARD, self.xf)
        ring, t0 = [], self.R * 0.86
        for (cu, cv, a0) in ((self.L - self.R, self.R, -0.25), (self.L - self.R, self.W - self.R, 0.0), (self.R, self.W - self.R, 0.25), (self.R, self.R, 0.5)):
            for k in range(5):
                a = (a0 + 0.25 * k / 4) * TAU
                ring.append((cu + math.cos(a) * t0, cv + math.sin(a) * t0))
        path = []
        for a, b in zip(ring, ring[1:] + ring[:1]):
            m = max(1, int(math.dist(a, b) / 0.03))
            path += [(lerp(a[0], b[0], k / m), lerp(a[1], b[1], k / m)) for k in range(m)]
        run = []
        for u, v in path + path[:1]:
            if float(np.maximum(self.holes(np.array(u), np.array(v)), self.slit(np.array(u), np.array(v)))) > -0.008:
                if len(run) > 2:
                    part(s, lambda: s.tube(run, 0.0034, n=6, wear=0.45), LEATHER)
                run = []
                continue
            run.append(self.place(u, v, self.relief(u, v) + 0.0012))
        if len(run) > 2:
            part(s, lambda: s.tube(run, 0.0034, n=6, wear=0.45), LEATHER)
        # Round-headed nails along the lower edge; a few have gone.
        r = random.Random(self.seed)
        s.use("solid")
        per = 2 * (self.L + self.W - 4 * self.R) + TAU * self.R
        for k in range(int(per / 0.027)):
            q = k * 0.027
            for ln, fn in ((self.L - 2 * self.R, lambda q: (self.R + q, 0.0, (0, 0, 1))), (self.W - 2 * self.R, lambda q: (self.L, self.R + q, (1, 0, 0))),
                           (self.L - 2 * self.R, lambda q: (self.L - self.R - q, self.W, (0, 0, -1))), (self.W - 2 * self.R, lambda q: (0.0, self.W - self.R - q, (-1, 0, 0)))):
                if q < ln:
                    if r.random() > (0.1 if kit.COARSE == 1 else 0.55):
                        u, v, out = fn(q)
                        out = Vector(out)
                        at = self.xf @ (Vector((u, 0.011 + r.gauss(0, 0.0007), -v)) + out * 0.0022)
                        m = Matrix.Translation(at) @ Vector((0, 1, 0)).rotation_difference(self.xf.to_3x3() @ out).to_matrix().to_4x4()
                        part(s, lambda: s.lathe([(0.0053, 0.0), (0.0036, 0.0022), (0.0, 0.0028)] if kit.COARSE == 1 else [(0.0062, 0.0), (0.0, 0.003)], n=6 if kit.COARSE == 1 else 4, wear=0.75), BRASS, m)
                    break
                q -= ln

    def slit(self, u, v):
        out = np.full(np.shape(u), -1.0)
        for (a, b, c, d), w in self.slits:
            p, q = np.array([a, b]), np.array([c, d])
            e = q - p
            t = np.clip(((u - a) * e[0] + (v - b) * e[1]) / (e @ e), 0, 1)
            wig = 0.006 * field(t * 3.0, t * 0 + w * 99, 3.0, self.seed + 40, 2)
            dist = np.abs((u - a) * e[1] - (v - b) * e[0]) / math.hypot(*e)
            on = ((u - a) * e[0] + (v - b) * e[1]) / (e @ e)
            sd = np.abs(((u - a) * e[1] - (v - b) * e[0]) / math.hypot(*e) - wig)
            out = np.maximum(out, np.where((on > 0) & (on < 1), w * np.sin(np.pi * np.clip(on, 0, 1)) - sd, -np.minimum(np.hypot(u - a - t * e[0], v - b - t * e[1]), 1.0) - 0.0 * dist))
        return out

    def hairs(self, s):
        """Horsehair and thread, sticking out of the rips."""
        if kit.COARSE > 1:
            return
        r = random.Random(self.seed + 7)
        made, tries = 0, 0
        while made < 170 and tries < 20000:
            tries += 1
            u, v = r.uniform(0, self.L), r.uniform(0, self.W)
            h = float(self.holes(np.array(u), np.array(v)))
            if not 0.0 < h < 0.03:
                continue
            made += 1
            p = self.place(u, v, -0.006)
            d = Vector((r.gauss(0, 1), r.uniform(0.5, 1.6), r.gauss(0, 1))).normalized()
            ln, wd = r.uniform(0.012, 0.045), r.uniform(0.00035, 0.0007)
            side = d.cross(Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1)))).normalized()
            bendy = Vector((r.gauss(0, 1), r.gauss(-0.6, 0.6), r.gauss(0, 1))) * 0.45
            rows = []
            for k in range(4):
                q = p + d * ln * k / 3 + bendy * ln * (k / 3) ** 2
                w = wd * (1 - 0.7 * k / 3)
                rows.append([s.p(q - side * w, (0.2 * k, made * 0.013), 0.3, 0.0, STUFFING), s.p(q + side * w, (0.2 * k, made * 0.013 + 0.003), 0.3, 0.0, STUFFING)])
            s.strip(rows)


def coil(s, at, r, turns, height, xf, kind=IRON, lean=(0.0, 0.0)):
    n = int(turns * (20 if kit.COARSE == 1 else 12))
    pts = [xf @ (Vector(at) + Vector((math.cos(TAU * turns * k / n) * r + lean[0] * k / n, height * k / n, math.sin(TAU * turns * k / n) * r + lean[1] * k / n))) for k in range(n + 1)]
    pipe(s, pts, 0.0017, kind, 6, 0.7)


def couch():
    s = Shape("couch")
    s.use("solid")
    foot = rust_down(0.75, 0.4)
    # Legs, bent out of one tube with the rail that joins them; rubber on three feet, the fourth has rusted through.
    for x in (-0.80, 0.88):
        pipe(s, bend([(x, 0.02, 0.27), (x, 0.545, 0.27), (x, 0.545, -0.27), (x, 0.02, -0.27)], 0.055, 6), 0.0135, ENAMEL, 12, 0.13, 0.34)
        pipe(s, [(x, 0.17, 0.27), (x + 0.001, 0.171, 0.0), (x, 0.17, -0.27)], 0.0095, ENAMEL, 8, 0.2, 0.3)
        for z in (0.27, -0.27):
            if (x, z) != (0.88, -0.27):
                lathe(s, [(0.0, 0.0), (0.019, 0.0), (0.0205, 0.004), (0.0185, 0.03), (0.0165, 0.036), (0.0137, 0.036)], (x, 0.0, z), RUBBER, 12, 0.3)
    for z in (0.27, -0.27):
        pipe(s, [(-0.80, 0.17, z), (0.04, 0.166, z * 0.996), (0.88, 0.17, z)], 0.0095, ENAMEL, 8, 0.2, 0.3)
        pipe(s, [(-0.805, 0.5, z * 0.97), (-0.35, 0.18, z * 0.97)], 0.0058, ENAMEL, 6, 0.25)
        pipe(s, [(0.885, 0.5, z * 0.97), (0.42, 0.18, z * 0.97)], 0.0058, ENAMEL, 6, 0.25)
        # Angle iron the pads lie on.
        box(s, (-0.9, 0.558, z * 0.93 - 0.016), (0.97, 0.5615, z * 0.93 + 0.016), 0.001, ENAMEL, cut=0.12, wear=0.2, edge=0.5)
        box(s, (-0.9, 0.532, z * 0.93 + (0.0125 if z > 0 else -0.016)), (0.97, 0.56, z * 0.93 + (0.016 if z > 0 else -0.0125)), 0.001, ENAMEL, cut=0.12, wear=0.25, edge=0.5)
        for x in (-0.80, -0.28, 0.4, 0.88):
            screw(s, (x, 0.546, z * 0.93 + math.copysign(0.016, z)), (0, 0, math.copysign(1, z)), 0.0055, IRON, None, x * 9)
    # The head is held up by a toothed strut on each side.
    up = math.radians(27)
    hinge = Vector((-0.315, 0.578, 0.0))
    for z in (0.262, -0.262):
        a = hinge + Vector((-0.43 * math.cos(up), 0.43 * math.sin(up) - 0.012, z))
        b = Vector((-0.80 + 0.12, 0.548, z))
        d = b - a
        pipe(s, [a, b + d * 0.04], 0.0062, CHROME, 8, 0.45)
        for k in range(6):
            q = a + d * (0.45 + 0.085 * k)
            box(s, (q.x - 0.004, q.y - 0.013, z - 0.003), (q.x + 0.004, q.y, z + 0.003), 0.001, CHROME, wear=0.4)
        lathe(s, [(0.0, -0.006), (0.012, -0.005), (0.012, 0.005), (0.0, 0.006)], a, CHROME, 10, 0.3, tilt=Matrix.Rotation(math.pi / 2, 4, 'X'))
        lathe(s, [(0.0, -0.01), (0.014, -0.008), (0.014, 0.008), (0.0, 0.01)], hinge + Vector((0, -0.012, math.copysign(0.29, z))), IRON, 10, 0.5, tilt=Matrix.Rotation(math.pi / 2, 4, 'X'))
    # A roll holder at the head, empty but for its core.
    head = Matrix.Translation(hinge) @ Matrix.Rotation(-up, 4, 'Z') @ Matrix.Translation((-0.62, 0.0, 0.31))
    main = Matrix.Translation((-0.295, 0.578, 0.31))
    a = Pad(1.255, 0.62, 0.078, main, 3, [([(0.30, 0.33), (0.45, 0.285), (0.62, 0.30), (0.80, 0.245), (0.90, 0.26)], 0.047), ([(1.06, 0.045), (1.18, 0.03), (1.30, 0.03)], 0.05), ([(0.545, 0.34), (0.53, 0.43), (0.56, 0.50)], 0.017)],
            [((0.20, 0.36, 0.31, 0.33), 0.004), ((0.88, 0.262, 1.03, 0.33), 0.0045), ((0.05, 0.10, 0.17, 0.085), 0.003), ((0.70, 0.52, 0.93, 0.555), 0.0035)], (0.52, 0.47, 0.017))
    b = Pad(0.62, 0.62, 0.074, head, 8, [([(-0.03, 0.40), (0.05, 0.44), (0.12, 0.40), (0.16, 0.42)], 0.022)], [((0.25, 0.18, 0.42, 0.22), 0.0035), ((0.45, 0.5, 0.56, 0.42), 0.003)], (0.45, 0.5, 0.012))
    a.build(s)
    b.build(s)
    s.use("solid")
    # Two springs have come up through the longest rip.
    for u, v, h, lean in ((0.47, 0.30, 0.05, (0.006, -0.004)), (0.715, 0.268, 0.062, (-0.012, 0.01))):
        coil(s, (u, 0.024, -v), 0.024, 3.4, h, main, IRON, lean)
    # The ceiling came down on it: plaster, paint, twigs of lath.
    r = random.Random(12)
    s.use("soft")
    for k in range(26):
        u, v = r.uniform(0.04, 1.2) ** 1.0 * r.uniform(0.3, 1.0), r.uniform(0.06, 0.56)
        if float(a.holes(np.array(u), np.array(v))) > -0.01:
            continue
        q = a.place(u, v, a.relief(u, v) + 0.0005)
        size = 0.007 + 0.03 * r.random() ** 3
        plate(s, q, size, 0.0015 + 0.12 * size, (0.95, 0.95), 300 + k, 0.06)
    done(s, shade=0.28)


# ---------------------------------------------------------------- the instrument cabinet

def bottle(s, x, y, z, r, h, seed, kind=AMBER, stopper=CHINA, label=True, fill=0.0):
    """An apothecary's bottle: shoulder, neck, lip, and the paper that says what it was."""
    m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(seed * 1.7, 4, 'Y')
    nk = max(0.009, r * 0.36)
    sh = h * 0.62
    prof = [(0.0, 0.002), (r * 0.9, 0.0), (r, 0.004), (r, sh), (r * 0.93, sh + 0.09 * h), (r * 0.62, sh + 0.17 * h), (nk, sh + 0.2 * h), (nk * 0.96, h * 0.93), (nk * 1.35, h * 0.935), (nk * 1.38, h * 0.975), (nk * 1.05, h)]
    s.use("solid")
    lathe(s, prof, kind=kind, n=18, wear=0.12, xf=m)
    if stopper is not None:
        lathe(s, [(nk, h - 0.002), (nk * 0.9, h + 0.004), (nk * 1.5, h + 0.008), (nk * 1.55, h + 0.02), (nk * 0.7, h + 0.026), (0.0, h + 0.027)], kind=stopper, n=12, wear=0.2, xf=m)
    if label:
        k, rows = seed % 6, []
        x0, x1 = 0.7832 + 0.1 * (k % 2), 0.7832 + 0.1 * (k % 2) + 0.092
        v0, v1 = 0.33 + 0.045 * (k // 2), 0.33 + 0.045 * (k // 2) + 0.0425
        s.use("paper")
        for j in range(3):
            t = j / 2
            rows.append([s.p(m @ Vector((math.sin(a) * (r + 0.0006), lerp(0.14, 0.56, t) * h, math.cos(a) * (r + 0.0006))), (lerp(x0, x1, i / 8), lerp(v1, v0, t)), 0.3, 0.5) for i, a in enumerate(np.linspace(-1.15, 1.15, 9))])
        s.strip(rows)
        s.use("solid")


def tray(s, xf, w, d, h=0.018, kind=ENAMEL, wear=0.12, kidney=False):
    """An enamelled dish: a rim rolled outwards, a dark edge where the enamel has knocked off."""
    def ring(grow, y):
        out = []
        for k in range(28):
            a = TAU * k / 28
            if kidney:
                x, z = math.cos(a) * (w / 2 + grow), math.sin(a) * (d / 2 + grow)
                z += 0.32 * d * (1 - (2 * x / w) ** 2) - 0.16 * d
            else:
                p = 5.0
                c, q = math.cos(a), math.sin(a)
                x = math.copysign(abs(c) ** (2 / p), c) * (w / 2 + grow)
                z = math.copysign(abs(q) ** (2 / p), q) * (d / 2 + grow)
            out.append((x, y, -z))
        return out

    def make():
        rows = []
        for g, y, wr in ((-0.6 * min(w, d) / 2, 0.0, 0.3), (-0.008, 0.0, 0.3), (-0.002, h * 0.3, 0.15), (0.004, h * 0.92, 0.5), (0.008, h, 0.95), (0.006, h * 1.03, 0.95), (0.0025, h * 0.98, 0.5), (-0.0035, h * 0.35, wear), (-0.0095, 0.0025, wear), (-0.6 * min(w, d) / 2, 0.0022, wear)):
            pts = ring(g, y)
            rows.append([s.p(p, (p[0], p[2]), wr) for p in pts + pts[:1]])
        s.strip(rows)
        c = s.p((0, 0.0022, 0), (0, 0), wear)
        for i in range(28):
            s.face(rows[-1][i], rows[-1][i + 1], c)
    part(s, make, kind, xf)


def tool(s, xf, ln, seed, kind=CHROME):
    """Scissors or forceps, lying a little open."""
    if kit.COARSE > 1:
        return
    r = random.Random(seed)
    gape = r.uniform(0.05, 0.16)
    for side in (-1, 1):
        a = side * gape
        tip = Vector((math.cos(a) * ln * 0.42, 0.003, math.sin(a) * ln * 0.42))
        end = Vector((-math.cos(a) * ln * 0.45, 0.003, -math.sin(a) * ln * 0.45))
        pipe(s, [xf @ q for q in (tip, Vector((0, 0.0035, 0)), end)], lambda t: 0.0011 + 0.0016 * min(1.0, t * 2.2), kind, 6, 0.4)
        c = end + (end.normalized() * 0.011)
        pipe(s, [xf @ (c + Vector((math.cos(TAU * k / 10) * 0.011, 0, math.sin(TAU * k / 10) * 0.009))) for k in range(11)], 0.0017, kind, 5, 0.4, caps=False)
    lathe(s, [(0.0042, 0.0), (0.0042, 0.0062), (0.0, 0.0072)], kind=kind, n=8, wear=0.3, xf=xf)


def pane(s, poly, z, thick=0.003, uv0=(0.0, 0.0), xf=None, tilt=(0.0, 0.0), dirt=0.4):
    """A piece of glass: `poly` counter-clockwise (x, y)."""
    xf = xf or Matrix.Identity(4)
    c = [sum(p[i] for p in poly) / len(poly) for i in (0, 1)]
    at = lambda p, d: xf @ Vector((p[0], p[1], z + d + (p[0] - c[0]) * tilt[0] + (p[1] - c[1]) * tilt[1]))
    uv = lambda p: (p[0] + uv0[0], p[1] + uv0[1])
    s.use("glass")
    s.face(*[s.p(at(p, 0.0), uv(p), dirt, 0.5, 0.0) for p in poly])
    s.face(*[s.p(at(p, -thick), uv(p), dirt, 0.5, 0.0) for p in reversed(poly)])
    for p, q in zip(poly, poly[1:] + poly[:1]):
        s.face(*[s.p(at(a, d), uv(a), 1.0, 0.0, 1.0) for a, d in ((q, 0.0), (p, 0.0), (p, -thick), (q, -thick))])


def shards(w, h, hit, seed, lost=()):
    """A pane struck at `hit`: pieces running from there to the frame, some split again on the way."""
    r = random.Random(seed)
    rim = []
    for a, b in (((0, 0), (w, 0)), ((w, 0), (w, h)), ((w, h), (0, h)), ((0, h), (0, 0))):
        n = 3
        rim += [(lerp(a[0], b[0], (k + (r.uniform(-0.25, 0.25) if k else 0)) / n), lerp(a[1], b[1], (k + (r.uniform(-0.25, 0.25) if k else 0)) / n)) for k in range(n)]
    out = []
    n = len(rim)
    mids = [tuple(lerp(hit[i], p[i], r.uniform(0.22, 0.6)) + r.gauss(0, 0.012) for i in (0, 1)) for p in rim]
    for i in range(n):
        j = (i + 1) % n
        out.append([hit, mids[i], mids[j]])
        out.append([mids[i], rim[i], rim[j], mids[j]])
    return [p for k, p in enumerate(out) if k not in lost]


def glass_door(s, w, h, xf, seed, broken=False, lost=()):
    """A steel frame round one pane; the hinge side is x = 0."""
    s.use("solid")
    f, t = 0.034, 0.018
    for lo, hi in (((0, 0, -t), (f, h, 0)), ((w - f, 0, -t), (w, h, 0)), ((f - 0.004, 0, -t), (w - f + 0.004, f, 0)), ((f - 0.004, h - f, -t), (w - f + 0.004, h, 0))):
        box(s, lo, hi, 0.0042, ENAMEL, 2, 0.16, 0.07, 0.42, xf, 0.0, seed)
    # A bead holds the glass in; it is what rusts first.
    for lo, hi in (((f, f, -0.004), (f + 0.006, h - f, 0.0015)), ((w - f - 0.006, f, -0.004), (w - f, h - f, 0.0015)), ((f, f, -0.004), (w - f, f + 0.006, 0.0015)), ((f, h - f - 0.006, -0.004), (w - f, h - f, 0.0015))):
        box(s, lo, hi, 0.0012, ENAMEL, 1, 0.16, 0.4, 0.4, xf, 0.0, seed)
    gw, gh = w - 2 * f, h - 2 * f
    g = xf @ Matrix.Translation((f, f, 0))
    if broken:
        r = random.Random(seed)
        for k, poly in enumerate(shards(gw, gh, (gw * 0.42, gh * 0.36), seed, lost)):
            pane(s, poly, -0.007, 0.003, (seed, 0), g, (r.gauss(0, 0.006), r.gauss(0, 0.004)), 0.45)
    else:
        pane(s, [(0, 0), (gw, 0), (gw, gh), (0, gh)], -0.007, 0.003, (seed, 0), g)
    s.use("solid")
    for y in (0.12, h - 0.12):
        lathe(s, [(0.0, -0.024), (0.0058, -0.023), (0.0058, -0.008), (0.0066, -0.0075), (0.0066, 0.0075), (0.0058, 0.008), (0.0058, 0.023), (0.0, 0.024)], (0.0, y, 0.004), CHROME, 9, 0.5, xf)
    # The catch: a turned knob on a plate.
    k = xf @ Matrix.Translation((w - f * 0.5, h * 0.44, 0.0))
    box(s, (-0.009, -0.03, 0), (0.009, 0.03, 0.0022), 0.0008, CHROME, wear=0.3, xf=k)
    lathe(s, [(0.004, 0.0), (0.0042, 0.012), (0.011, 0.016), (0.0125, 0.022), (0.009, 0.028), (0.0, 0.03)], kind=CHROME, n=12, wear=0.3, xf=k @ Matrix.Rotation(math.pi / 2, 4, 'X'))


def cabinet():
    """Fixed parts, x -0.6..0.6 against a wall at z = 0. The drawer is its own model: it slides."""
    s = Shape("cabinet")
    s.use("solid")
    down = rust_down(0.55, 0.4)
    # Below: a steel body on four stub legs, two doors, a gap above them where the drawer runs.
    for x in (-0.55, 0.55):
        for z in (0.06, 0.53):
            lathe(s, [(0.014, 0.0), (0.016, 0.006), (0.02, 0.085)], (x, 0.0, z), ENAMEL, 10, 0.7)
    box(s, (-0.6, 0.08, 0.0), (-0.58, 0.92, 0.585), 0.009, ENAMEL, 2, 0.16, 0.07, 0.4, None, 0.003, 1.0, ("-z",), down)
    box(s, (0.58, 0.08, 0.0), (0.6, 0.92, 0.585), 0.009, ENAMEL, 2, 0.16, 0.07, 0.4, None, 0.003, 2.0, ("-z",), down)
    box(s, (-0.585, 0.08, 0.0), (0.585, 0.1, 0.575), 0.004, ENAMEL, 1, 0.2, 0.3, 0.4, None, 0.0, 3.0, (), down)
    box(s, (-0.585, 0.585, 0.0), (0.585, 0.6, 0.575), 0.003, ENAMEL, 1, 0.25, 0.1, 0.5, None, 0.0, 4.0)
    box(s, (-0.585, 0.905, 0.0), (0.585, 0.92, 0.575), 0.003, ENAMEL, 1, 0.25, 0.1, 0.5, None, 0.0, 4.0)
    box(s, (-0.585, 0.1, 0.0), (0.585, 0.92, 0.012), 0.002, ENAMEL, 1, 0.3, 0.12, 0.2, None, 0.0, 5.0)
    for x in (-1, 1):
        box(s, (x * 0.575 - 0.045, 0.6, 0.545), (x * 0.575 + 0.02 * (x < 0) + 0.045 * 0, 0.905, 0.58) if x > 0 else (-0.53, 0.905, 0.58), 0.004, ENAMEL, 1, 0.2, 0.08, 0.5, None, 0.0, 6.0 + x) if x > 0 else \
            box(s, (-0.585, 0.6, 0.545), (-0.53, 0.905, 0.58), 0.004, ENAMEL, 1, 0.2, 0.08, 0.5, None, 0.0, 5.0)

    def low_door(x, side, open_, seed):
        """x: hinge edge; side +1: the door runs to the right of it."""
        w, h = 0.567, 0.468
        m = Matrix.Translation((x, 0.108, 0.584)) @ Matrix.Rotation(-side * open_, 4, 'Y') @ Matrix.Rotation(side * (0.004 + 0.03 * open_), 4, 'Z')
        a, b = (0.0, w) if side > 0 else (-w, 0.0)
        box(s, (a, 0.0, -0.018), (b, h, 0.0), 0.0062, ENAMEL, 2, 0.11, 0.07, 0.42, m, 0.0045, seed, (), lambda p, q: q + 0.5 * smooth(0.12, 0.0, p.y + 0.05 * wobble(p, 9.0, seed)))
        # A pressed panel stands out of it.
        box(s, (a + 0.05, 0.05, -0.004), (b - 0.05, h - 0.05, 0.0045), 0.0042, ENAMEL, 2, 0.11, 0.05, 0.28, m, 0.0045, seed, ("-z",), lambda p, q: q + 0.35 * smooth(0.2, 0.0, p.y + 0.05 * wobble(p, 9.0, seed)))
        hx = b - 0.026 if side > 0 else a + 0.026
        pipe(s, [m @ q for q in bend([(hx, h - 0.17, 0.0), (hx, h - 0.17, 0.028), (hx, h - 0.06, 0.028), (hx, h - 0.06, 0.0)], 0.013, 4)], 0.0048, CHROME, 8, 0.35)
        for y in (0.07, h - 0.07):
            lathe(s, [(0.0, -0.028), (0.0062, -0.027), (0.0062, 0.027), (0.0, 0.028)], (0.0, y, 0.003), IRON, 8, 0.7, m)

    low_door(-0.572, 1, 0.0, 11.0)
    low_door(0.572, -1, 0.42, 12.0)
    # What can be seen through the open one: a shelf, a bowl, dark.
    box(s, (0.0, 0.34, 0.02), (0.575, 0.352, 0.5), 0.002, ENAMEL, 1, 0.3, 0.35, 0.5)
    tray(s, Matrix.Translation((0.36, 0.352, 0.36)), 0.26, 0.26, 0.085, ENAMEL, 0.2)
    box(s, (0.12, 0.1, 0.2), (0.33, 0.24, 0.42), 0.004, CARD, 1, 0.08, 0.4, 0.4, None, 0.012, 14.0)
    # The worktop: enamel on sheet steel, its front edge knocked bare.
    box(s, (-0.612, 0.92, -0.002), (0.612, 0.966, 0.612), 0.011, ENAMEL, 3, 0.09, 0.06, 0.62, None, 0.002, 21.0, ("-z",))
    # Above: a glazed case, 0.34 deep.
    y0, y1, dp, hw = 0.966, 1.93, 0.335, 0.575
    box(s, (-hw, y0, 0.0), (-hw + 0.018, y1, dp), 0.007, ENAMEL, 2, 0.12, 0.06, 0.4, None, 0.002, 31.0, ("-z",))
    box(s, (hw - 0.018, y0, 0.0), (hw, y1, dp), 0.007, ENAMEL, 2, 0.12, 0.06, 0.4, None, 0.002, 32.0, ("-z",))
    box(s, (-hw - 0.012, y1 - 0.012, -0.001), (hw + 0.012, y1 + 0.026, dp + 0.034), 0.011, ENAMEL, 3, 0.12, 0.1, 0.45, None, 0.003, 33.0, ("-z",))
    box(s, (-hw + 0.01, y0, 0.0), (hw - 0.01, y0 + 0.02, dp - 0.004), 0.003, ENAMEL, 1, 0.2, 0.12, 0.4, None, 0.0, 34.0)
    box(s, (-hw + 0.01, y0, 0.0), (hw - 0.01, y1, 0.008), 0.001, ENAMEL, 1, 0.16, 0.1, 0.1, None, 0.0, 35.0, ("-z",), lambda p, q: q + 0.35 * smooth(0.25, 0.7, wobble((p.x * 6, p.y * 1.2, 0), 1.0, 4.0)))
    box(s, (-0.012, y0 + 0.02, dp - 0.022), (0.012, y1 - 0.012, dp - 0.004), 0.003, ENAMEL, 1, 0.2, 0.1, 0.4)
    levels = (y0 + 0.02, 1.245, 1.49, 1.715)
    for y in levels[1:]:
        for x in (-hw + 0.022, hw - 0.022):
            for z in (0.05, 0.28):
                lathe(s, [(0.0, -0.01), (0.004, -0.008), (0.004, 0.008), (0.0, 0.01)], (x, y - 0.007, z), CHROME, 6, 0.4, tilt=Matrix.Rotation(math.pi / 2, 4, 'Z'))
        if y == 1.49:       # this shelf has cracked, and one half has gone down on the one below
            pane(s, [(-hw + 0.02, -0.3), (-0.05, -0.3), (0.02, -0.16), (-0.03, -0.02), (-hw + 0.02, -0.02)], 0.0, 0.006, (3, 0), Matrix.Translation((0, y, 0)) @ Matrix.Rotation(-math.pi / 2, 4, 'X') @ Matrix.Rotation(math.pi, 4, 'X') @ Matrix.Scale(-1, 4, (0, 0, 1)) if False else Matrix(((1, 0, 0, 0), (0, 0, 1, y), (0, -1, 0, 0), (0, 0, 0, 1))))
            tip = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
            m = Matrix.Translation((0.3, 1.375, 0.16)) @ Matrix.Rotation(0.42, 4, 'Z') @ Matrix.Rotation(0.1, 4, 'X') @ tip
            pane(s, [(-0.29, -0.14), (0.24, -0.14), (0.24, 0.14), (-0.31, 0.13), (-0.25, 0.0)], 0.0, 0.006, (4, 0), m)
        else:
            pane(s, [(-hw + 0.02, -0.3), (hw - 0.02, -0.3), (hw - 0.02, -0.02), (-hw + 0.02, -0.02)], 0.0, 0.006, (y, 0), Matrix(((1, 0, 0, 0), (0, 0, 1, y), (0, -1, 0, 0), (0, 0, 0, 1))))
    # What the doctor kept. The left side stands as it was left; on the right it has slid down with its shelf.
    r = random.Random(4)
    top, mid, low, floor_ = levels[3], levels[2], levels[1], levels[0]
    for k, (x, y, z, rad, h) in enumerate([(-0.49, top, 0.13, 0.034, 0.15), (-0.40, top, 0.17, 0.03, 0.135), (-0.31, top, 0.12, 0.036, 0.16), (-0.215, top, 0.15, 0.028, 0.12), (0.16, top, 0.14, 0.032, 0.145), (0.34, top, 0.18, 0.025, 0.11), (0.46, top, 0.12, 0.034, 0.155),
                                           (-0.5, mid, 0.15, 0.028, 0.125), (-0.425, mid, 0.2, 0.024, 0.1), (-0.345, mid, 0.13, 0.031, 0.14), (-0.50, floor_, 0.12, 0.048, 0.21), (-0.37, floor_, 0.15, 0.044, 0.19)]):
        bottle(s, x, y, z, rad, h, 3 + k * 5, AMBER if k % 3 != 1 else CHINA, [CHINA, RUBBER, None][k % 3 if k != 4 else 2], k % 4 != 3)
    # One lies on its side against the slid shelf, one has gone over on the case's floor.
    for m, k in ((Matrix.Translation((0.42, floor_ + 0.031, 0.2)) @ Matrix.Rotation(math.pi / 2, 4, 'Z') @ Matrix.Rotation(0.3, 4, 'X'), 7), (Matrix.Translation((0.27, floor_ + 0.03, 0.26)) @ Matrix.Rotation(math.pi / 2 - 0.1, 4, 'X') @ Matrix.Rotation(0.4, 4, 'Y'), 9)):
        t = Shape("t")
        bottle(t, 0, 0, 0, 0.03, 0.14, k, AMBER, RUBBER)
        s.add(t, m)
    s.use("solid")
    tray(s, move(-0.17, mid + 0.0005, 0.16, 0.15), 0.23, 0.13, 0.034, ENAMEL, 0.1, True)
    tray(s, move(-0.17, mid + 0.02, 0.165, 0.5), 0.21, 0.12, 0.032, ENAMEL, 0.12, True)
    tray(s, move(-0.33, low + 0.0005, 0.165, 0.0), 0.36, 0.23, 0.022, ENAMEL, 0.1)
    for k, (x, z, a) in enumerate(((-0.42, 0.13, 0.2), (-0.37, 0.2, 0.05), (-0.29, 0.13, -0.15), (-0.24, 0.21, 0.5))):
        tool(s, move(x + 0.03, low + 0.004, z, a), 0.14 + 0.03 * r.random(), k)
    lathe(s, [(0.0, 0.0), (0.052, 0.0), (0.054, 0.004), (0.054, 0.11), (0.056, 0.112), (0.056, 0.122), (0.053, 0.123), (0.0, 0.125)], (-0.055, low + 0.0005, 0.16), CHROME, 20, 0.2)     # a drum for dressings
    lathe(s, [(0.0, 0.0), (0.014, 0.001), (0.012, 0.012), (0.0, 0.014)], (-0.055, low + 0.125, 0.16), CHROME, 12, 0.2)
    box(s, (-0.24, floor_ + 0.0005, 0.06), (-0.06, floor_ + 0.1, 0.21), 0.003, CARD, 1, 0.05, 0.4, 0.5, None, 0.01, 41.0)
    box(s, (-0.22, floor_ + 0.101, 0.07), (-0.08, floor_ + 0.16, 0.2), 0.003, CARD, 1, 0.05, 0.5, 0.5, None, 0.012, 42.0)
    lathe(s, [(0.0, 0.0), (0.036, 0.0), (0.036, 0.055), (0.01, 0.055), (0.01, 0.02), (0.0, 0.02)], (0.1, floor_ + 0.0005, 0.17), CLOTH, 16, 0.5)
    # Doors last, so the glass is drawn over what stands behind it. The left one was struck; the right was left open.
    dw, dh = hw - 0.012, y1 - y0 - 0.016
    glass_door(s, dw, dh, Matrix.Translation((-hw + 0.006, y0 + 0.002, dp + 0.018)), 5, True, (3, 6, 9))
    t = Shape("t")
    glass_door(t, dw, dh, Matrix.Identity(4), 9)
    # Mirrored, so its hinges are on the right.
    t.v = [Vector((-v.x, v.y, v.z)) for v in t.v]
    t.f = [tuple(reversed(f)) for f in t.f]
    s.add(t, Matrix.Translation((hw - 0.006, y0 - 0.001, dp + 0.018)) @ Matrix.Rotation(0.95, 4, 'Y') @ Matrix.Rotation(-0.006, 4, 'Z'))
    # On top, out of a child's reach: a box and an old case.
    box(s, (-0.42, y1 + 0.026, 0.05), (-0.08, y1 + 0.2, 0.3), 0.004, CARD, 1, 0.06, 0.5, 0.5, None, 0.02, 51.0)
    done(s, shade=0.3)
    # ---- the drawer
    d = Shape("drawer")
    d.use("solid")
    w, dep, h = 1.0, 0.5, 0.3
    box(d, (-w / 2 - 0.013, 0.004, -0.018), (w / 2 + 0.013, h - 0.004, 0.012), 0.0065, ENAMEL, 2, 0.08, 0.07, 0.45, None, 0.003, 61.0)
    box(d, (-w / 2 + 0.05, 0.05, 0.008), (w / 2 - 0.05, h - 0.05, 0.0165), 0.0042, ENAMEL, 2, 0.08, 0.05, 0.3, None, 0.003, 61.0, ("-z",))
    box(d, (-w / 2, 0.0, -dep), (w / 2, 0.012, -0.012), 0.002, ENAMEL, 1, 0.12, 0.3, 0.3, None, 0.0, 62.0)
    for x in (-w / 2, w / 2 - 0.008):
        box(d, (x, 0.0, -dep), (x + 0.008, h * 0.72, -0.012), 0.002, ENAMEL, 1, 0.16, 0.15, 0.5, None, 0.0, 63.0)
    box(d, (-w / 2, 0.0, -dep), (w / 2, h * 0.72, -dep + 0.008), 0.002, ENAMEL, 1, 0.16, 0.15, 0.5, None, 0.0, 64.0)
    for x in (-0.27, 0.27):
        pipe(d, bend([(x - 0.055, h * 0.56, 0.0165), (x - 0.055, h * 0.56, 0.046), (x + 0.055, h * 0.56, 0.046), (x + 0.055, h * 0.56, 0.0165)], 0.014, 5), 0.0052, CHROME, 9, 0.35)
        for q in (-0.055, 0.055):
            lathe(d, [(0.0105, 0.0), (0.0095, 0.0025), (0.0055, 0.0035)], (x + q, h * 0.56, 0.0165), CHROME, 10, 0.5, tilt=Matrix.Rotation(math.pi / 2, 4, 'X'))
    done(d, shade=0.2, ground=None)


# ---------------------------------------------------------------- scales with a measuring rod

def scale():
    """Stands with its back to the wall: platform towards +z, the beam at a grown-up's chin."""
    s = Shape("scale")
    s.use("solid")
    foot = rust_down(0.6, 0.12)
    box(s, (-0.185, 0.018, -0.02), (0.185, 0.066, 0.52), 0.016, ENAMEL, 3, 0.07, 0.08, 0.55, None, 0.002, 1.0, (), foot)
    for x in (-0.15, 0.15):
        for z in (0.03, 0.47):
            lathe(s, [(0.0, 0.0), (0.017, 0.0), (0.019, 0.006), (0.012, 0.02)], (x, 0.0, z), IRON, 10, 0.8)
    # The plate you stand on: a ribbed rubber mat, one corner curling up.
    n = 17
    for k in range(n):
        x = -0.158 + 0.316 * k / (n - 1)
        up = lambda p, k=k: 0.014 * smooth(0.36, 0.46, p.z) * smooth(0.05, 0.15, p.x)
        since = box(s, (x - 0.0066, 0.069, 0.105), (x + 0.0066, 0.0745, 0.462), 0.0022, RUBBER, 1, 0.05, 0.3, 0.4, None, 0.0, k * 0.37, ("-y",))
        for i in range(since, len(s.v)):
            s.v[i].y += up(s.v[i])
    since = box(s, (-0.168, 0.0665, 0.098), (0.168, 0.0705, 0.47), 0.0015, RUBBER, 1, 0.04, 0.3, 0.4, None, 0.0, 9.0)
    for i in range(since, len(s.v)):
        s.v[i].y += 0.014 * smooth(0.36, 0.46, s.v[i].z) * smooth(0.05, 0.15, s.v[i].x)
    # The column, narrowing upwards, on a cast foot.
    def column():
        rows = []
        for y, a, b, w in ((0.06, 0.062, 0.05, 0.5), (0.085, 0.058, 0.046, 0.4), (0.11, 0.04, 0.033, 0.3), (0.13, 0.036, 0.03, 0.2), (0.35, 0.0345, 0.029, 0.08), (0.6, 0.033, 0.028, 0.07), (0.85, 0.0315, 0.027, 0.07), (1.1, 0.03, 0.026, 0.07), (1.3, 0.029, 0.025, 0.1), (1.318, 0.034, 0.03, 0.4), (1.336, 0.034, 0.03, 0.5)):
            row = []
            for k in range(20):
                t = TAU * k / 20
                c, q = math.sin(t), math.cos(t)
                x, z = math.copysign(abs(c) ** 0.45, c) * a, math.copysign(abs(q) ** 0.45, q) * b
                row.append(s.p((x, y, z + 0.045), (t * 0.04, y), w + (0.2 if abs(c) > 0.5 and abs(q) > 0.5 else 0.0)))
            rows.append(row + [s.p(s.v[row[0]], (TAU * 0.04, y), w)])
        s.strip(rows)
    part(s, column, ENAMEL, None, lambda p, w: w + 0.35 * smooth(0.35, 0.08, p.y + 0.1 * wobble(p, 8.0, 3.0)))
    # The head: a cross-piece, the beam that swings in it, two weights on the beam.
    box(s, (-0.032, 1.33, 0.012), (0.032, 1.42, 0.078), 0.009, ENAMEL, 3, 0.1, 0.1, 0.5, None, 0.0, 2.0)
    sag = Matrix.Translation((0.0, 1.405, 0.09)) @ Matrix.Rotation(-0.035, 4, 'Z')
    box(s, (-0.245, -0.004, -0.004), (0.215, 0.014, 0.002), 0.0012, CHROME, 1, 0.1, 0.3, 0.4, sag)
    box(s, (-0.215, -0.028, -0.003), (0.195, -0.014, 0.003), 0.0012, CHROME, 1, 0.1, 0.3, 0.4, sag)
    for x in (-0.22, 0.2):
        box(s, (x - 0.006, -0.034, -0.007), (x + 0.006, 0.02, 0.006), 0.002, CHROME, 1, 0.1, 0.35, 0.4, sag)
    for k in range(43 if kit.COARSE == 1 else 0):       # notches to 10 kg above, 100 g marks below
        x = -0.2 + 0.4 * k / 42
        tall = 0.0075 if k % 5 == 0 else 0.0045
        part(s, lambda: s.box((x - 0.0006, 0.0, 0.0018), (x + 0.0006, tall, 0.0026), 0.2), RUBBER, sag)
    box(s, (0.068, -0.024, -0.017), (0.104, 0.032, 0.016), 0.006, IRON, 2, 0.1, 0.35, 0.4, sag)
    box(s, (-0.068, -0.036, -0.013), (-0.046, -0.006, 0.012), 0.004, CHROME, 2, 0.1, 0.25, 0.4, sag)
    lathe(s, [(0.0, 0.0), (0.012, 0.001), (0.014, 0.01), (0.009, 0.02), (0.0, 0.021)], (0.232, 0.004, -0.001), CHROME, 12, 0.3, sag, Matrix.Rotation(-math.pi / 2, 4, 'Z'))
    # The window the beam's tip should float in.
    for lo, hi in (((-0.262, 1.36, 0.082), (-0.25, 1.45, 0.098)), ((-0.262, 1.36, 0.082), (-0.225, 1.372, 0.098)), ((-0.262, 1.438, 0.082), (-0.225, 1.45, 0.098))):
        box(s, lo, hi, 0.003, CHROME, 1, wear=0.3)
    pipe(s, [(-0.03, 1.345, 0.05), (-0.2, 1.35, 0.07), (-0.256, 1.365, 0.09)], 0.005, ENAMEL, 7, 0.2)
    # The measuring rod up its back. Its arm was last set for a child: 1.20 m, and left folded out.
    box(s, (-0.011, 0.6, 0.002), (0.011, 1.38, 0.013), 0.0015, CHROME, 1, 0.16, 0.25, 0.4)
    box(s, (-0.0075, 1.1, -0.004), (0.0075, 1.985, 0.0045), 0.0012, CHROME, 1, 0.12, 0.2, 0.4)
    for k in range(76 if kit.COARSE == 1 else 0):
        y = 1.12 + k * 0.01
        if 1.17 < y < 1.225:
            continue
        part(s, lambda: s.box((-0.0074, y - 0.0005, 0.0044), (0.0074 if k % 10 == 0 else (0.0035 if k % 5 == 0 else -0.001), y + 0.0005, 0.0049), 0.2), RUBBER)
    lathe(s, [(0.0, 0.0), (0.011, 0.001), (0.012, 0.012), (0.0, 0.016)], (0, 1.985, 0.0), CHROME, 10, 0.3)
    box(s, (-0.017, 1.182, -0.009), (0.017, 1.222, 0.016), 0.004, CHROME, 2, 0.1, 0.2, 0.4)
    lathe(s, [(0.006, 0.0), (0.006, 0.008), (0.012, 0.01), (0.012, 0.02), (0.0, 0.022)], (0.017, 1.2, 0.004), CHROME, 10, 0.3, tilt=Matrix.Rotation(-math.pi / 2, 4, 'Z'))
    arm = Matrix.Translation((0, 1.2, 0.016)) @ Matrix.Rotation(0.05, 4, 'X')
    box(s, (-0.0125, -0.0022, 0.0), (0.0125, 0.0022, 0.235), 0.001, CHROME, 1, 0.08, 0.2, 0.5, arm)
    box(s, (-0.0125, -0.02, 0.231), (0.0125, 0.002, 0.2355), 0.001, CHROME, 1, 0.08, 0.2, 0.5, arm)
    done(s, shade=0.25)


# ---------------------------------------------------------------- the lamp

def lamp():
    """A standing lamp on a jointed arm; its head hangs over whoever lies on the couch (towards +x)."""
    s = Shape("lamp")
    s.use("solid")
    lathe(s, [(0.0, 0.0), (0.142, 0.0), (0.15, 0.006), (0.15, 0.014), (0.143, 0.024), (0.112, 0.034), (0.05, 0.046), (0.026, 0.054), (0.019, 0.075), (0.0165, 0.11), (0.0, 0.11)], kind=ENAMEL, n=36, wear=0.3)
    pipe(s, [(0, 0.05, 0), (0.002, 0.5, 0), (0.006, 1.02, 0.001)], 0.0118, CHROME, 12, 0.2, 0.3)
    lathe(s, [(0.0118, -0.02), (0.0175, -0.018), (0.019, 0.0), (0.0175, 0.018), (0.0095, 0.022)], (0.006, 1.02, 0.001), CHROME, 14, 0.25)
    pipe(s, [(0.006, 1.03, 0.001), (0.008, 1.24, 0.0)], 0.0088, CHROME, 10, 0.25)
    a, b, c = Vector((0.008, 1.24, 0.0)), Vector((-0.12, 1.77, 0.0)), Vector((0.44, 1.905, 0.02))
    x_way = Matrix.Rotation(math.pi / 2, 4, 'X')

    def joint(p, r=0.021, w=0.017):
        """Two cheeks, a bolt through them and a wing nut."""
        for z in (-w, w - 0.007):
            lathe(s, [(0.0, 0.0), (r, 0.0), (r, 0.007), (0.0, 0.007)], p + Vector((0, 0, z)), CHROME, 14, 0.3, tilt=x_way)
        lathe(s, [(0.006, 0.0), (0.006, 0.013), (0.0, 0.014)], p + Vector((0, 0, w)), IRON, 8, 0.5, tilt=x_way)
        for q in (-1, 1):
            box(s, (p.x + q * 0.012 - 0.008, p.y - 0.003 + q * 0.006, p.z + w + 0.004), (p.x + q * 0.012 + 0.008, p.y + 0.009 + q * 0.006, p.z + w + 0.0075), 0.0015, IRON, wear=0.5)

    joint(a)
    for z in (-0.0065, 0.0065):
        pipe(s, [a + Vector((0, 0, z)), b + Vector((0, 0, z))], 0.0052, CHROME, 8, 0.2)
        pipe(s, [b + Vector((0, 0, z)), c + Vector((0, 0, z))], 0.0052, CHROME, 8, 0.2)
    joint(b)
    # The spring that used to hold it up has let go at one end.
    d = (a - b).normalized()
    p0 = b + d * 0.05 + Vector((-0.016, 0, 0))
    n = 150
    side, up = Vector((0, 0, 1)), d.cross(Vector((0, 0, 1)))
    pts = []
    for k in range(n + 1):
        t = k / n
        ax = p0 + d * 0.22 * t + Vector((-0.02 * math.sin(t * 2.4), -0.02 * t * t, 0.01 * t))
        g = t * 26 * TAU
        pts.append(ax + (side * math.cos(g) + up * math.sin(g)) * 0.0062)
    pipe(s, pts, 0.0011, IRON, 4, 0.6)
    joint(c, 0.017, 0.014)
    # The head has sunk and turned a little aside.
    h = Matrix.Translation(c) @ Matrix.Rotation(-0.42, 4, 'Z') @ Matrix.Rotation(0.2, 4, 'X')
    pipe(s, [h @ Vector((0, 0, 0)), h @ Vector((0.004, -0.05, 0))], 0.008, CHROME, 8, 0.3)
    shade_ = [(0.0, -0.045), (0.024, -0.046), (0.03, -0.055), (0.031, -0.095), (0.037, -0.108), (0.062, -0.124), (0.09, -0.148), (0.111, -0.18), (0.123, -0.214), (0.1275, -0.232), (0.1295, -0.2345), (0.128, -0.237), (0.1245, -0.236),
              (0.12, -0.215), (0.107, -0.182), (0.086, -0.152), (0.058, -0.13), (0.03, -0.116), (0.0, -0.114)]
    ding = lambda p: Vector((p.x - 0.013 * math.exp(-((p.x - 0.1) ** 2 + (p.y + 0.19) ** 2 + (p.z - 0.055) ** 2) / 0.0014), p.y, p.z - 0.011 * math.exp(-((p.x - 0.1) ** 2 + (p.y + 0.19) ** 2 + (p.z - 0.055) ** 2) / 0.0014)))
    for i0, i1, kind, wear in ((0, 13, ENAMEL, 0.12), (12, len(shade_), CHINA, 0.3)):
        part(s, lambda: s.lathe(list(reversed(shade_[i0:i1])), n=40, wear=wear, squash=ding), kind, h, lambda p, w: w + 0.55 * smooth(-0.2, -0.236, p.y) + 0.1 * wobble(p, 12.0, 1.0))
    for k in range(8):      # slots that let the heat out
        t = h @ Matrix.Rotation(TAU * k / 8, 4, 'Y')
        box(s, (0.0302, -0.09, -0.0018), (0.0318, -0.062, 0.0018), 0.0004, RUBBER, wear=0.3, xf=t)
    lathe(s, [(0.0, -0.18), (0.012, -0.178), (0.023, -0.166), (0.027, -0.15), (0.021, -0.132), (0.0135, -0.118), (0.0135, -0.108)], kind=AMBER, n=16, wear=0.1, xf=h)
    pipe(s, [h @ Vector((0.0, -0.1, 0.0)), h @ Vector((0.0, -0.122, 0.0))], 0.0148, BRASS, 10, 0.4)
    # Its flex: cloth-covered, down the arm in loops, across the floor.
    s_pts = [c + Vector((0.0, -0.02, 0.02)), c + Vector((-0.12, -0.075, 0.03)), lerp(c, b, 0.55) + Vector((0, -0.05, 0.02)), b + Vector((0.05, -0.03, 0.022)), b + Vector((-0.02, -0.09, 0.02)), lerp(b, a, 0.55) + Vector((-0.035, 0, 0.018)), a + Vector((-0.016, 0.0, 0.02)),
             Vector((0.02, 0.8, 0.018)), Vector((-0.02, 0.45, 0.02)), Vector((0.02, 0.12, 0.03)), Vector((0.09, 0.045, 0.12)), Vector((0.12, 0.006, 0.2)), Vector((0.02, 0.0055, 0.3)), Vector((-0.2, 0.0055, 0.26)), Vector((-0.36, 0.0055, 0.1)), Vector((-0.42, 0.0055, -0.18))]
    fine = []
    for i in range(len(s_pts) - 1):
        p = [s_pts[max(i - 1, 0)], s_pts[i], s_pts[i + 1], s_pts[min(i + 2, len(s_pts) - 1)]]
        for k in range(5):
            t = k / 5
            fine.append(0.5 * (2 * p[1] + (p[2] - p[0]) * t + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * t * t + (3 * p[1] - p[0] - 3 * p[2] + p[3]) * t ** 3))
    pipe(s, fine + [s_pts[-1]], 0.0036, RUBBER, 6, 0.4)
    done(s, shade=0.2)


# ---------------------------------------------------------------- the sink, its tiles and its mirror

def sink():
    """On a wall at z = 0: basin at 0.82 m, tiles behind it, a mirror over it."""
    s = Shape("sink")
    s.use("solid")
    # The basin, thick china: outside from below, over the rim, down inside to the waste.
    def ring(x0, x1, z0, z1, y, r, front=0.0):
        out = []
        for cx, cz, a0 in ((x1 - r, z1 - r, 0.0), (x1 - r, z0 + min(r, 0.02), 0.25), (x0 + r, z0 + min(r, 0.02), 0.5), (x0 + r, z1 - r, 0.75)):
            rr = r if cz > (z0 + z1) / 2 else min(r, 0.02)
            for k in range(7):
                a = (a0 + 0.25 * k / 6) * TAU
                out.append((cx + math.sin(a) * rr if a0 not in (0.25,) or True else 0, y, cz + math.cos(a) * rr))
        return out

    def basin():
        rows = []
        run = 0.0
        last = None
        for x, z0, z1, y, r, w in ((0.07, 0.03, 0.2, 0.62, 0.05, 0.5), (0.13, 0.012, 0.3, 0.632, 0.08, 0.3), (0.2, 0.004, 0.38, 0.675, 0.1, 0.12), (0.243, 0.002, 0.418, 0.74, 0.1, 0.06), (0.262, 0.0015, 0.436, 0.79, 0.095, 0.05), (0.274, 0.001, 0.448, 0.8, 0.09, 0.1),
                                   (0.278, 0.001, 0.452, 0.81, 0.09, 0.14), (0.276, 0.001, 0.45, 0.82, 0.088, 0.14), (0.268, 0.006, 0.442, 0.8245, 0.082, 0.1), (0.238, 0.112, 0.418, 0.822, 0.08, 0.08), (0.228, 0.122, 0.408, 0.812, 0.078, 0.14), (0.214, 0.134, 0.392, 0.765, 0.078, 0.2),
                                   (0.186, 0.15, 0.366, 0.712, 0.075, 0.3), (0.12, 0.185, 0.32, 0.688, 0.06, 0.5), (0.03, 0.225, 0.285, 0.684, 0.028, 0.9), (0.022, 0.233, 0.277, 0.676, 0.021, 1.0)):
            pts = ring(-x, x, z0, z1, y, min(r, x * 0.98, (z1 - z0) * 0.49))
            if last:
                run += (Vector(pts[0]) - Vector(last)).length
            last = pts[0]
            u = [0.0]
            for a, b in zip(pts, pts[1:] + pts[:1]):
                u.append(u[-1] + math.dist(a, b))
            rows.append([s.p(p, (p[0] + 0.35 * p[2], p[2] - p[1]), min(1.0, w * 1.55 + 0.05)) for i, p in enumerate(pts + pts[:1])])
        s.strip(rows, flip=False)
        c = s.p((0, 0.672, 0.255), (0.09, -0.417), 1.0)
        for i in range(28):
            s.face(rows[-1][i], rows[-1][i + 1], c)
    streak = lambda p, w: w + 0.3 * smooth(0.80, 0.69, p.y) * (p.z > 0.13) + 0.45 * math.exp(-(math.hypot(abs(p.x) - 0.115, p.z - 0.062) / 0.035) ** 2) * (p.y > 0.8) + 0.2 * smooth(0.10, 0.03, p.z) * (p.y > 0.8) + 0.55 * math.exp(-((p.x + 0.075) / 0.018) ** 2) * (1 if 0.12 < p.z < 0.26 and p.y < 0.82 else 0) + 0.3 * math.exp(-((p.x - 0.075) / 0.014) ** 2) * (1 if 0.12 < p.z < 0.24 and p.y < 0.82 else 0)
    part(s, basin, CHINA, None, streak)
    lathe(s, [(0.022, 0.0), (0.0235, 0.002), (0.018, 0.0028), (0.012, 0.0), (0.0, -0.002)], (0, 0.6835, 0.255), CHROME, 14, 0.5)
    # Two pillar taps. The left one still has its china button; it dripped for years.
    for x, a in ((-0.115, 0.3), (0.115, 0.95)):
        t = Matrix.Translation((x, 0.8225, 0.062))
        lathe(s, [(0.021, 0.0), (0.0215, 0.004), (0.014, 0.012), (0.0125, 0.03), (0.0135, 0.062), (0.0165, 0.068), (0.0165, 0.074), (0.01, 0.08), (0.006, 0.084), (0.006, 0.1), (0.0, 0.1)], kind=CHROME, n=14, wear=0.35, xf=t)
        inward = -math.copysign(1, x) * 0.045
        pipe(s, [t @ q for q in bend([(0, 0.045, 0.008), (inward * 0.35, 0.062, 0.05), (inward, 0.062, 0.098), (inward * 1.05, 0.034, 0.108)], 0.024, 5)], lambda k: 0.0092 - 0.0014 * k, CHROME, 10, 0.35)
        w = t @ Matrix.Translation((0, 0.1, 0)) @ Matrix.Rotation(a, 4, 'Y')
        for k in range(4):
            d = Vector((math.cos(TAU * k / 4), 0, math.sin(TAU * k / 4)))
            pipe(s, [w @ (d * 0.005), w @ (d * 0.022), w @ (d * 0.032)], lambda t_: 0.0036 + 0.0026 * t_ * t_, CHROME, 7, 0.35)
        lathe(s, [(0.0085, -0.004), (0.0095, 0.004), (0.007, 0.0075), (0.0, 0.0085)], kind=CHINA if x < 0 else CHROME, n=12, wear=0.2, xf=w)
        # The supply comes up out of the floor.
        pipe(s, bend([(x * 0.6, 0.0, 0.03), (x * 0.6, 0.42, 0.032), (x, 0.52, 0.055), (x, 0.8, 0.062)], 0.04, 4), 0.0076, IRON, 8, 0.75, 0.4)
        for y in (0.16, 0.38):
            lathe(s, [(0.0076, -0.012), (0.0115, -0.01), (0.0115, 0.01), (0.0076, 0.012)], (x * 0.6, y, 0.0315), IRON, 6, 0.8)
    # The trap under it, and the pipe that has come out of the wall.
    pipe(s, bend([(0, 0.672, 0.255), (0, 0.44, 0.252), (0.0, 0.43, 0.175), (0.0, 0.545, 0.165), (0.0, 0.55, 0.02), (0.0, 0.552, -0.01)], 0.035, 6), 0.0195, IRON, 14, 0.55)
    for p in ((0, 0.6, 0.2545), (0, 0.5, 0.1665)):
        lathe(s, [(0.0195, -0.014), (0.0255, -0.012), (0.0265, 0.0), (0.0255, 0.012), (0.0195, 0.014)], p, IRON, 10, 0.6)
    lathe(s, [(0.0195, 0.0), (0.042, 0.002), (0.044, 0.005), (0.0, 0.006)], (0, 0.551, 0.012), CHROME, 16, 0.6, tilt=Matrix.Rotation(-math.pi / 2, 4, 'X'))
    for x in (-0.19, 0.19):       # cast brackets
        pipe(s, bend([(x, 0.5, 0.012), (x, 0.53, 0.012), (x, 0.735, 0.2), (x, 0.755, 0.33)], 0.05, 4), 0.0085, IRON, 7, 0.75)
        box(s, (x - 0.017, 0.47, 0.0), (x + 0.017, 0.78, 0.008), 0.002, IRON, 1, 0.1, 0.7, 0.3)
    # What has blown and fallen into it lies round the waste: black mud, flakes, three leaves' worth of crumbs.
    q = random.Random(41)
    for k in range(26 if kit.COARSE == 1 else 8):
        a, d = q.uniform(0, TAU), abs(q.gauss(0, 0.055))
        x, z = math.sin(a) * d * 1.3, 0.262 + math.cos(a) * d * 0.62
        plate(s, (x, 0.6875 + 0.10 * (d / 0.13) ** 3, z), q.uniform(0.004, 0.022), 0.0022, (CARD, CARD) if k % 4 else (RUBBER, RUBBER), 700 + k, 0.2, (5, 8))
    # Soap: a dish, and a sliver cracked like a river bed.
    tray(s, move(0.185, 0.8245, 0.056, 0.1), 0.1, 0.07, 0.014, CHINA, 0.1)
    box(s, (0.158, 0.829, 0.036), (0.21, 0.842, 0.074), 0.006, CLOTH, 2, 0.02, 0.6, 0.6, None, 0.004, 7.0)
    # Tiles, 15 cm, each set by hand; some have let go and show the ribs of the bed they lay in.
    # The bed they lie in: combed mortar with a ragged edge, lost in places down to the wall.
    ragged = lambda x, y: np.minimum(np.minimum(x + 0.622, 0.622 - x), np.minimum(y - 0.838, 1.779 - y)) + 0.012 * field(x, y, 9.0, 51) + 0.006 * field(x, y, 40.0, 52, 2)
    bitten = lambda x, y: np.maximum(np.maximum(0.10 - np.hypot(x + 0.62, (y - 1.62) * 0.8), 0.13 - np.hypot(x - 0.56, (y - 1.70) * 0.9)), 0.07 - np.hypot(x - 0.62, y - 1.02)) + 0.03 * field(x, y, 12.0, 53) + 0.008 * field(x, y, 45.0, 54, 2)
    s.torn(ragged, bitten, lambda x, y, d: Vector((x, y, 0.0024 + 0.0011 * math.sin(y * TAU / 0.0118) + 0.0008 * float(field(x, y, 18.0, 55)))), 0.006, lambda x, y: (x, y), 0.05, lambda x, y, d: (0.35 + 0.4 * math.exp(-d / 0.02), 0.6, CARD),
           tol=0.0016, step=0.003, bounds=(-0.66, 0.80, 0.66, 1.82), rim=(0.8, 0.0, CARD), seed=12)
    r = random.Random(23)
    pitch = 0.1512
    gone = {(0, 4), (1, 4), (0, 5), (6, 0), (6, 1), (5, 0), (7, 2), (3, 5), (7, 5), (7, 4)}
    half = {(2, 5): 0.6, (5, 1): 0.4, (1, 3): 0.7, (6, 2): 0.5}
    for i in range(8):
        for j in range(6):
            x, y = (i - 4) * pitch, 0.855 + j * pitch
            if 0.95 < y and j >= 2 and abs(x + pitch / 2) < 0.2 and j <= 4:
                continue                     # behind the mirror
            a = Matrix.Translation((x + pitch / 2, y + pitch / 2, r.uniform(0.0070, 0.0088))) @ Matrix.Rotation(r.gauss(0, 0.006), 4, 'Z') @ Matrix.Rotation(r.gauss(0, 0.005), 4, 'X') @ Matrix.Rotation(r.gauss(0, 0.005), 4, 'Y')
            if (i, j) in gone:
                for k in range(6):          # mortar, combed
                    yy = y + 0.018 + k * 0.0235
                    pipe(s, [(x + 0.012 + 0.01 * r.random(), yy + r.gauss(0, 0.002), 0.0015), (x + 0.075, yy + r.gauss(0, 0.003), 0.003), (x + 0.138 - 0.03 * r.random(), yy + r.gauss(0, 0.002), 0.0015)], 0.0036, CARD, 5, 0.45)
                continue
            if (i, j) in half:               # snapped across, the rest of it on the floor
                c = half[i, j]
                q = 0.0743
                pts = [(-q, -q), (q, -q), (q, lerp(-q, q, c) + r.gauss(0, 0.01)), (0.2 * q, lerp(-q, q, c * 0.9)), (-0.4 * q, lerp(-q, q, c * 1.1)), (-q, lerp(-q, q, c) + r.gauss(0, 0.012))]
                m = a
                f = [s.p(m @ Vector((u, v, 0.0035)), (u + i, v + j), 0.12, 0.8, CHINA) for u, v in pts]
                s.face(*f)
                for (u0, v0), (u1, v1) in zip(pts, pts[1:] + pts[:1]):
                    s.face(*[s.p(m @ Vector((u, v, z)), (u + i, v + j), 0.9, 0.2, CARD) for u, v, z in ((u1, v1, 0.0035), (u0, v0, 0.0035), (u0, v0, -0.004), (u1, v1, -0.004))])
                continue
            q = 0.0745
            face = [(-q, -q), (q, -q), (q, q), (-q, q)]
            if r.random() < 0.3:              # a corner knocked off
                k = r.randrange(4)
                c0, c1, c2 = face[k - 1], face[k], face[(k + 1) % 4]
                f0, f1 = r.uniform(0.6, 0.88), r.uniform(0.12, 0.4)
                p0, p1 = [lerp(c0[n], c1[n], f0) for n in (0, 1)], [lerp(c1[n], c2[n], f1) for n in (0, 1)]
                face = face[:k] + [tuple(p0), (lerp(p0[0], p1[0], 0.45) + r.gauss(0, 0.003), lerp(p0[1], p1[1], 0.45) + r.gauss(0, 0.003)), tuple(p1)] + face[k + 1:]
            parts = [face]
            for _ in range(r.choice([0, 0, 1, 1, 2])):          # cracked right through, and moved a hair since
                parts.sort(key=lambda poly: -kit.area(np.array(poly)))
                parts = list(split(parts[0], r)) + parts[1:]
            for n, poly in enumerate(parts):
                off = Matrix.Translation((0, 0, r.gauss(0, 0.0006))) if len(parts) > 1 else Matrix.Identity(4)
                chip(s, poly, 0.0035, 0.0075, 0.0012, a @ off, (i * 1.3 + n, j * 0.7), 0.10 + 0.32 * r.random() ** 2)
    # A mirror in a nickel frame, hung by two clips; it has slipped off one.
    m = Matrix.Translation((0.0, 1.43, 0.021)) @ Matrix.Rotation(-0.05, 4, 'Z') @ Matrix.Rotation(0.035, 4, 'X')
    mw, mh = 0.19, 0.265
    for lo, hi in (((-mw, -mh, -0.008), (-mw + 0.016, mh, 0.006)), ((mw - 0.016, -mh, -0.008), (mw, mh, 0.006)), ((-mw, -mh, -0.008), (mw, -mh + 0.016, 0.006)), ((-mw, mh - 0.016, -0.008), (mw, mh, 0.006))):
        box(s, lo, hi, 0.004, CHROME, 2, 0.12, 0.35, 0.4, m)
    box(s, (-mw + 0.006, -mh + 0.006, -0.0085), (mw - 0.006, mh - 0.006, -0.003), 0.0005, IRON, 1, wear=0.8, xf=m)
    s.use("mirror")
    w2, h2 = 2 * (mw - 0.015), 2 * (mh - 0.015)
    q = random.Random(8)
    for k, poly in enumerate(shards(w2, h2, (w2 * 0.7, h2 * 0.3), 31, (2, 5))):
        tx, ty = q.gauss(0, 0.004), q.gauss(0, 0.004)
        c = [sum(p[i] for p in poly) / len(poly) for i in (0, 1)]
        at = lambda p, d: m @ Vector((p[0] - w2 / 2, p[1] - h2 / 2, d + (p[0] - c[0]) * tx + (p[1] - c[1]) * ty))
        s.face(*[s.p(at(p, 0.001), (p[0] / w2, p[1] / h2), 0.2, 0.3) for p in poly])
        for a, b in zip(poly, poly[1:] + poly[:1]):
            s.face(*[s.p(at(p, d), (p[0] / w2, p[1] / h2), 1.0, 0.0) for p, d in ((b, 0.001), (a, 0.001), (a, -0.002), (b, -0.002))])
    done(s, shade=0.25)


# ---------------------------------------------------------------- the desk

def desk():
    """x -0.68..0.68, the sitter at +z, top at 0.78."""
    s = Shape("desk")
    hx, d0, d1, top = 0.68, 0.0, 0.62, 0.78
    s.use("wood")
    core = lambda p, w: w
    wet = lambda p, w: w + 0.5 * smooth(0.22, 0.0, p.y + 0.06 * wobble(p, 6.0, 2.0))
    # Two pedestals on plinths; between them the knees.
    for x0, x1, sd in ((-0.65, -0.24, 1.0), (0.3, 0.65, 2.0)):
        box(s, (x0 + 0.015, 0.0, d0 + 0.03), (x1 - 0.015, 0.06, d1 - 0.05), 0.003, 0.0, 1, 0.12, 0.6, 0.3, None, 0.0, sd, (), wet)
        box(s, (x0, 0.06, d0 + 0.01), (x0 + 0.018, top - 0.032, d1 - 0.03), 0.0025, 0.0, 1, 0.1, 0.12, 0.4, None, 0.0, sd + 0.3, (), wet)
        box(s, (x1 - 0.018, 0.06, d0 + 0.01), (x1, top - 0.032, d1 - 0.03), 0.0025, 0.0, 1, 0.1, 0.12, 0.4, None, 0.0, sd + 0.6, (), wet)
        box(s, (x0 + 0.01, 0.06, d0 + 0.012), (x1 - 0.01, top - 0.032, d0 + 0.022), 0.001, 0.0, 1, 0.2, 0.3, 0.2, None, 0.0, sd + 0.9, (), wet)
        box(s, (x0 + 0.01, 0.06, d0 + 0.02), (x1 - 0.01, 0.075, d1 - 0.035), 0.001, 0.0, 1, 0.2, 0.5, 0.2, None, 0.0, sd + 1.2, (), wet)
    box(s, (-0.25, 0.3, d0 + 0.02), (0.31, top - 0.032, d0 + 0.036), 0.002, 0.0, 1, 0.12, 0.2, 0.4, None, 0.0, 4.0)

    def drawer(x0, x1, y0, y1, out, seed, tilt=0.0):
        m = Matrix.Translation((0, 0, out)) @ turn((1, 0, 0), tilt, (0, y0, d1 - 0.3))
        box(s, (x0 + 0.021, y0 + 0.003, d1 - 0.048), (x1 - 0.021, y1 - 0.003, d1 - 0.026), 0.003, 0.0, 2, 0.08, 0.1, 0.5, m, 0.0, seed)
        if out > 0.02:
            box(s, (x0 + 0.026, y0 + 0.01, d1 - 0.44), (x1 - 0.026, y0 + 0.018, d1 - 0.045), 0.001, 0.0, 1, 0.15, 0.5, 0.2, m, 0.0, seed + 0.2)
            for x in (x0 + 0.026, x1 - 0.036):
                box(s, (x, y0 + 0.01, d1 - 0.44), (x + 0.01, y1 - 0.03, d1 - 0.045), 0.001, 0.0, 1, 0.15, 0.4, 0.4, m, 0.0, seed + 0.4)
        s.use("solid")
        c, y = (x0 + x1) / 2, (y0 + y1) / 2
        pipe(s, [m @ q for q in bend([(c - 0.045, y, d1 - 0.026), (c - 0.045, y - 0.004, d1 - 0.004), (c + 0.045, y - 0.004, d1 - 0.004), (c + 0.045, y, d1 - 0.026)], 0.011, 4)], 0.0042, BRASS, 8, 0.45)
        s.use("wood")

    ys = (0.078, 0.33, 0.545, 0.742)
    for k, (out, tilt) in enumerate(((0.004, 0.0), (0.0, 0.0), (0.16, 0.05))):
        drawer(-0.65, -0.24, ys[k], ys[k + 1], out, 11.0 + k, tilt)
    drawer(0.3, 0.65, ys[0], ys[1], 0.0, 15.0)
    drawer(0.3, 0.65, ys[2], ys[3], 0.012, 17.0, 0.02)
    # The middle one on the right is missing: a dark hole and two runners.
    for x in (0.318, 0.622):
        box(s, (x, ys[1] + 0.004, d0 + 0.03), (x + 0.01, ys[1] + 0.02, d1 - 0.04), 0.001, 0.0, 1, 0.3, 0.5, 0.3)
    for y in ys[1:3]:
        for x0, x1 in ((-0.635, -0.255), (0.315, 0.635)):
            box(s, (x0, y - 0.006, d1 - 0.06), (x1, y + 0.002, d1 - 0.032), 0.001, 0.0, 1, 0.2, 0.3, 0.3)
    # The top: a core of deal, veneer over it that has lifted along the front, and an oilcloth let in.
    box(s, (-hx, top - 0.032, d0), (hx, top - 0.0012, d1), 0.004, 0.0, 2, 0.1, 0.75, 0.2, None, 0.0, 21.0)
    lost = lambda x, y: np.maximum(np.maximum(0.03 + 0.075 * field(x, y, 4.0, 3) + 0.018 * field(x, y, 19.0, 4) - np.hypot((x - 1.36) / 1.7, y * 1.0), 0.018 + 0.03 * field(x, x * 0, 5.0, 5) - y + 0.008 * field(x * 3, y, 20.0, 6)),
                                   0.03 + 0.02 * field(x, y, 14.0, 8) - np.hypot((x - 0.18) / 2.2, y - 0.55))
    frame = lambda x, y: np.minimum(np.minimum(x, 2 * hx - x), np.minimum(y, d1 - d0 - y)) - 0.0008

    def lift(x, y, d):
        k = max(0.0, 0.25 + float(field(x, y, 7.0, 9, 2)))
        return top + 0.0004 + 0.02 * k * math.exp(-d / 0.018) + 0.0009 * float(field(x, y, 9.0, 10))
    s.torn(frame, lost, lambda x, y, d: Vector((x - hx, lift(x, y, d), d1 - y)), 0.0011, lambda x, y: (x, y), 0.055, lambda x, y, d: (0.12 + 0.5 * math.exp(-d / 0.03), 0.85, 0.0), tol=0.0012, step=0.0025, bounds=(-0.01, -0.01, 2 * hx + 0.01, 0.64), rim=(1.0, 0.1, 0.0), seed=4, near=0.007)
    s.use("soft")
    cloth = lambda x, y: np.minimum(np.minimum(x - 0.36, 1.02 - x), np.minimum(y - 0.075, 0.47 - y))
    s.torn(cloth, lambda x, y: np.maximum(0.018 + 0.02 * field(x, y, 9.0, 21) - np.hypot((x - 0.99) / 1.4, y - 0.09), 0.012 + 0.012 * field(x, y, 20.0, 22) - np.hypot((x - 0.52) / 2.5, (y - 0.42) / 0.8)),
           lambda x, y, d: Vector((x - hx, top + 0.0018 + 0.009 * max(0.0, 0.3 + float(field(x, y, 9.0, 23, 2))) * math.exp(-d / 0.012) + 0.0008 * float(field(x, y, 14.0, 24)), d1 - y)), 0.0011, lambda x, y: (x + 5.0, y), 0.05,
           lambda x, y, d: (0.15 + 0.5 * math.exp(-d / 0.02), 0.85, LEATHER), tol=0.0012, step=0.0025, bounds=(0.33, 0.05, 1.05, 0.5), rim=(1.0, 0.2, CANVAS), seed=6, near=0.007)
    done(s, shade=0.3)


# ---------------------------------------------------------------- what lies on the desk

def book_pages(s, xf, w, h, side, cells, thick, seed):
    """Half of an open book: the pages rise from the gutter and fall away, fore-edge wavy with damp."""
    u0, v0, u1, v1 = cells
    nx, ny = 12, 9
    s.use("paper")
    rows, under = [], []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            t, q = i / nx, j / ny
            y = thick * (1 - 0.35 * t) * smooth(-0.02, 0.18, t) + 0.0012 + 0.0022 * wobble((t * 5, q * 4, seed), 1.0, seed) * t
            y += 0.02 * smooth(0.72, 1.0, t) * smooth(0.55, 1.0, q) * (seed % 2)
            row.append(s.p(xf @ Vector((side * w * t, y, h * (q - 0.5))), (lerp(u0, u1, t if side > 0 else 1 - t), lerp(v0, v1, q)), 0.2, 0.7))
        rows.append(row)
    s.strip(rows, flip=side > 0)
    edge = [rows[ny][i] for i in range(nx + 1)] + [rows[j][nx] for j in range(ny - 1, -1, -1)] + [rows[0][i] for i in range(nx - 1, -1, -1)]
    a = [s.p(s.v[k], (0.98, 0.96), 0.8, 0.0) for k in edge]
    b = [s.p(xf @ Vector(((xf.inverted() @ s.v[k]).x, 0.0008, (xf.inverted() @ s.v[k]).z)), (0.98, 0.98), 0.8, 0.0) for k in edge]
    s.strip([a, b], flip=side < 0)


SHEETS = {"chart": (0.0, 0.0, 0.1875, 0.8), "left": (0.2031, 0.0, 0.4844, 0.1953), "right": (0.4844, 0.0, 0.7656, 0.1953), "form": (0.2031, 0.2051, 0.4844, 0.4004), "card": (0.4844, 0.2051, 0.7656, 0.3516), "eyes": (0.2031, 0.4102, 0.5156, 0.7227), "blank": (0.5313, 0.4102, 0.7656, 0.5566)}


def sheet(s, name, xf, w, h, curl, seed, nx=8, ny=10, bow=0.0):
    """Paper lying (x right, z towards you) with its corners up. `curl(t, q)`: height at a place on it."""
    u0, v0, u1, v1 = SHEETS[name]
    s.use("paper")
    rows = [[s.p(xf @ Vector((w * (i / nx - 0.5), 0.0006 + curl(i / nx, j / ny) + 0.0012 * abs(wobble((i * 0.7, j * 0.7, seed), 1.0, seed)), h * (j / ny - 0.5))), (lerp(u0, u1, i / nx), lerp(v0, v1, j / ny)), 0.2, 0.7) for i in range(nx + 1)] for j in range(ny + 1)]
    s.strip(rows, flip=True)


def desk_things():
    """The ledger open at that day, a pen where it was put down, a stethoscope, a mug, cards."""
    s = Shape("desk_things")
    y = 0.0
    m = move(-0.03, y, 0.33, 0.1)
    s.use("soft")
    part(s, lambda: s.rbox((-0.226, 0.0, -0.158), (0.226, 0.0035, 0.158), 0.0014, 1, 0.06, 0.3, 0.5), LEATHER, m)
    mm = m @ Matrix.Translation((0, 0.0032, 0))
    book_pages(s, mm, 0.21, 0.3, -1, SHEETS["left"], 0.017, 3)
    book_pages(s, mm, 0.21, 0.3, 1, SHEETS["right"], 0.012, 2)
    # A steel-nibbed pen lies in the gutter's slope.
    s.use("solid")
    p = m @ Matrix.Translation((0.1, 0.0195, 0.03)) @ Matrix.Rotation(0.6, 4, 'Y') @ Matrix.Rotation(math.pi / 2 + 0.03, 4, 'Z')
    lathe(s, [(0.0, -0.09), (0.0032, -0.088), (0.0045, -0.04), (0.0042, 0.03), (0.0036, 0.045), (0.0032, 0.047), (0.003, 0.06), (0.0008, 0.074), (0.0, 0.075)], kind=RUBBER, n=9, wear=0.3, xf=p)
    # Ink bottle, dried black.
    lathe(s, [(0.0, 0.0), (0.024, 0.0), (0.026, 0.004), (0.026, 0.03), (0.022, 0.036), (0.012, 0.04), (0.0125, 0.052), (0.009, 0.053), (0.0085, 0.03), (0.0, 0.03)], (0.25, y, 0.14), AMBER, 16, 0.2)
    # An enamel mug, chipped, something brown at the bottom.
    mg = move(0.42, y, 0.3, 0.7)
    lathe(s, [(0.0, 0.0), (0.036, 0.0), (0.0395, 0.003), (0.0405, 0.07), (0.0428, 0.0785), (0.0415, 0.0805), (0.0392, 0.0785), (0.0385, 0.012), (0.0, 0.011)], kind=ENAMEL, n=24, wear=0.25, xf=mg)
    pipe(s, [mg @ q for q in bend([(0.0395, 0.064, 0), (0.066, 0.064, 0), (0.066, 0.02, 0), (0.0395, 0.016, 0)], 0.014, 4)], 0.0042, ENAMEL, 8, 0.4)
    # The stethoscope, dropped in a loop: two ear pipes, a rubber Y, a chest piece.
    q = Vector((-0.43, 0.006, 0.36))
    pts = [q + Vector(v) for v in ((0.0, 0.0, 0.0), (0.05, 0, 0.05), (0.12, 0, 0.02), (0.13, 0, -0.07), (0.05, 0.004, -0.12), (-0.05, 0.0, -0.1), (-0.12, 0, -0.03), (-0.13, 0, 0.07), (-0.06, 0, 0.13), (0.05, 0.0, 0.14))]
    fine = []
    for i in range(len(pts) - 1):
        a = [pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]]
        fine += [0.5 * (2 * a[1] + (a[2] - a[0]) * t + (2 * a[0] - 5 * a[1] + 4 * a[2] - a[3]) * t * t + (3 * a[1] - a[0] - 3 * a[2] + a[3]) * t ** 3) for t in (0, 0.2, 0.4, 0.6, 0.8)]
    fine.append(pts[-1])
    pipe(s, fine, 0.0052, RUBBER, 9, 0.5)
    lathe(s, [(0.0, 0.0), (0.02, 0.0), (0.0225, 0.002), (0.0225, 0.007), (0.015, 0.0105), (0.008, 0.013), (0.0, 0.0135)], q + Vector((-0.012, -0.0055, -0.012)), CHROME, 20, 0.25)
    for sd in (-1, 1):
        e = fine[-1]
        path = bend([e, e + Vector((0.03, 0.002, sd * 0.012)), e + Vector((0.13, 0.001, sd * 0.05)), e + Vector((0.2, 0.001, sd * 0.012))], 0.05, 5)
        pipe(s, path, 0.0031, CHROME, 8, 0.3)
        lathe(s, [(0.0031, 0.0), (0.0065, 0.004), (0.0062, 0.01), (0.0, 0.0125)], path[-1], RUBBER, 9, 0.4, tilt=Matrix.Rotation(-math.pi / 2, 4, 'Z'))
    # Patients' cards, slid out of their pile.
    r = random.Random(5)
    for k in range(6):
        sheet(s, "card" if k % 2 else "form", move(0.36 + r.gauss(0, 0.02), 0.0008 + 0.0016 * k, 0.47 + r.gauss(0, 0.012), 0.15 + r.gauss(0, 0.1)), 0.15, 0.105 if k % 2 else 0.2, lambda t, w, k=k: 0.012 * smooth(0.6, 1.0, t) * smooth(0.5, 1.0, w) * (k > 3) + 0.004 * smooth(0.4, 0.0, t) * (k > 4), k, 7, 6)
    sheet(s, "blank", move(-0.33, 0.0006, 0.12, -0.35), 0.21, 0.29, lambda t, w: 0.02 * smooth(0.7, 1.0, t) * smooth(0.4, 0.0, w) + 0.012 * smooth(0.25, 0.0, t) * smooth(0.7, 1.0, w), 9)
    done(s, shade=0.12)


# ---------------------------------------------------------------- on the wall

def charts():
    """A child's height chart and an eye chart, on a wall at z = 0 (x = 0 at the height chart's middle)."""
    s = Shape("charts")
    s.use("paper")

    def hung(name, x, y0, y1, w, off, seed, ny, nx=6, rip=None):
        u0, v0, u1, v1 = SHEETS[name]
        rows = []
        for j in range(ny + 1):
            q = j / ny
            row = []
            for i in range(nx + 1):
                t = i / nx
                y = lerp(y1, y0, q)
                dx, dy, dz = off(t, q)
                edge = rip(t, q) if rip else 0.0
                row.append(s.p((x + (t - 0.5) * w + dx + 0.0, y + dy + edge, 0.0125 + dz + 0.0016 * abs(wobble((t * 3, q * 9, seed), 1.0, seed))), (lerp(u0, u1, t), lerp(v0, v1, q) - (edge / (y1 - y0)) * (v1 - v0)), 0.2, 0.3))
            rows.append(row)
        s.strip(rows, flip=True)

    # The bottom has come away and rolled up on itself; its top corner has torn off the nail.
    def roll(t, q):
        k = smooth(0.78, 1.0, q)
        a = k * 3.4
        r = 0.035
        out = r * (1 - math.cos(a)) + 0.006 * smooth(0.85, 1, t) * math.sin(q * 9)
        return 0.0, (0.3 * k * 1.12 - r * math.sin(a)) * 0.92, out
    hung("chart", 0.0, 0.52, 2.1, 0.1875, roll, 3, 44, rip=lambda t, q: -0.03 * smooth(0.55, 1.0, t) * smooth(0.03, 0.0, q))
    hung("eyes", -2.02, 1.2, 1.76, 0.28, lambda t, q: (0.0, 0.0, 0.05 * smooth(0.55, 1.0, q) * smooth(0.45, 1.0, t) + 0.012 * smooth(0.25, 0.0, q) * smooth(0.3, 0.0, t)), 5, 14, 8)
    s.use("solid")
    for x, y in ((-0.08, 2.085), (0.02, 2.088), (-0.08, 1.5), (0.082, 1.32), (-0.082, 0.98), (-2.145, 1.2125), (-2.145, 1.5), (-1.895, 1.748), (-2.03, 1.75)):
        lathe(s, [(0.0055, 0.0), (0.0045, 0.0018), (0.0, 0.0026)], (x, y, 0.0145), IRON, 8, 0.7, tilt=Matrix.Rotation(math.pi / 2, 4, 'X'))
    done(s, shade=0.1, ground=None)


def fallen():
    """What came down: ceiling plaster in plates with whitewash on one side, laths, bricks out of the hole, tiles off the
    splash, glass under the cabinet, papers. In the room's own coordinates; the bits are thickest under where they broke off."""
    s = Shape("fallen")
    r = random.Random(77)
    lie = lambda x, z: 0.004 + 0.075 * max(0.0, 1.0 - math.hypot((x - 0.48) / 0.8, (z + 0.42) / 0.62)) ** 1.1 + 0.02 * smooth(0.45, 0.05, min(x - 0.1, z + 0.8, 5.9 - x, 4.5 - z))
    s.use("soft")
    plaster = (0.95, 0.95)
    # (x, z, spread, how many, largest)
    for cx, cz, sp, n, big in ((0.75, -0.2, 0.42, 34, 0.17), (1.6, 0.25, 0.4, 16, 0.10), (4.85, 2.95, 0.34, 22, 0.085), (2.55, -0.6, 0.2, 16, 0.10), (5.7, 1.15, 0.13, 16, 0.10), (0.28, 1.5, 0.16, 14, 0.09), (2.7, 4.32, 0.2, 14, 0.09), (1.2, 4.3, 0.3, 10, 0.08), (3.2, 1.6, 1.2, 26, 0.045)):
        for k in range(n):
            x, z = min(max(cx + r.gauss(0, sp), 0.16), 5.84), min(max(cz + r.gauss(0, sp * 0.8), -0.74), 4.44)
            size = 0.012 + (big - 0.012) * r.random() ** 2.2
            if 0.95 < x < 2.8 and 0.7 < z < 1.3 and size > 0.05:
                continue
            walk = min(x - 0.1, z + 0.8, 5.9 - x, 4.5 - z) > 0.45
            plate(s, (x, lie(x, z) + 0.0015 * r.random(), z), size, min(0.017, 0.006 + 0.09 * size) if not walk else min(0.0125, 0.004 + 0.08 * size), plaster, 1000 + k * 7 + int(cx * 100), 0.05 if walk else 0.16, (6, 11))
    # Two slabs of the ceiling that came down whole: one against the wall, one across the heap.
    for at, size, rot in (((0.27, 0.16, 0.30), 0.30, (0.0, 0.3, 1.15)), ((0.72, 0.088, -0.42), 0.27, (0.12, 1.2, -0.14))):
        t = Shape("t")
        t.use("soft")
        plate(t, (0, 0, 0), size, 0.017, plaster, int(size * 1000), 0.0, (8, 12))
        s.add(t, Matrix.Translation(at) @ Matrix.Rotation(rot[1], 4, 'Y') @ Matrix.Rotation(rot[0], 4, 'X') @ Matrix.Rotation(rot[2], 4, 'Z'))
    # Laths: snapped lengths, lying over each other.
    for k in range(17):
        x, z, ln = 0.35 + abs(r.gauss(0, 0.75)), -0.45 + abs(r.gauss(0, 0.55)), r.uniform(0.18, 0.75)
        if k > 12:
            x, z = r.uniform(0.6, 2.6), r.uniform(1.5, 2.3)
        a = r.uniform(-0.5, 0.5) if k % 3 else r.uniform(0, math.pi)
        dx, dz = math.cos(a) * ln / 2, math.sin(a) * ln / 2
        x, z = min(max(x, 0.16 + abs(dx)), 5.8), min(max(z, -0.72 + abs(dz)), 4.4)
        y0, y1 = lie(x - dx, z - dz) + 0.004 + 0.016 * r.random() * (z < 0.3), lie(x + dx, z + dz) + 0.004
        m = Matrix.Translation((x, (y0 + y1) / 2, z)) @ Matrix.Rotation(-a, 4, 'Y') @ Matrix.Rotation(math.atan2(y1 - y0, ln), 4, 'Z') @ Matrix.Rotation(r.gauss(0, 0.15), 4, 'X')
        since = part(s, lambda: s.rbox((-ln / 2, -0.0032, -0.0145), (ln / 2, 0.0032, 0.0145), 0.0012, 1, 0.11, 0.5, 0.4, seed=k * 0.7), BOARD, None)
        for i in range(since, len(s.v)):          # broken across the grain, a little bowed
            p = s.v[i]
            if abs(p.x) > ln / 2 - 0.004:
                p.x += math.copysign(1, p.x) * 0.028 * wobble((p.z * 90, k, 0), 1.0, k)
            p.y += 0.006 * math.sin(p.x * 5 + k)
            s.v[i] = m @ p
    # Papers off the desk.
    for name, x, z, a, k in (("form", 1.05, 3.62, 0.5, 1), ("card", 1.32, 2.42, 2.2, 2), ("blank", 0.98, 2.55, 1.1, 3), ("form", 1.95, 3.25, 2.9, 4), ("card", 2.35, 1.72, 0.3, 5), ("blank", 3.0, 3.95, 1.9, 6)):
        t = Shape("t")
        w, h = (0.21, 0.29) if name != "card" else (0.15, 0.105)
        sheet(t, name, Matrix.Identity(4), w, h, lambda t_, q, k=k: 0.016 * smooth(0.65, 1.0, t_) * smooth(0.5, 1.0, q) * (k % 2) + 0.010 * smooth(0.3, 0.0, q) * smooth(0.6, 0.0, t_), k, 7, 8)
        s.add(t, move(x, lie(x, z) + 0.003, z, a))
    s.use("solid")
    # Seven bricks came out of the hole; three are whole. Old mortar still sits on them.
    for k, (x, y, z, a, b, half) in enumerate(((0.42, 0.10, -0.52, 0.4, 0.2, 1.0), (0.30, 0.095, -0.22, 1.7, -0.12, 1.0), (0.62, 0.085, -0.28, 2.4, 0.35, 0.55), (0.22, 0.155, -0.46, 0.9, 0.5, 0.6), (0.95, 0.05, -0.55, 0.1, 0.1, 1.0), (0.80, 0.045, 0.12, 2.0, 0.2, 0.4), (0.48, 0.15, -0.38, 2.9, 0.7, 0.45))):
        m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, 'Y') @ Matrix.Rotation(b, 4, 'X')
        ln = 0.24 * half
        since = part(s, lambda: s.rbox((-ln / 2, -0.0325, -0.0575), (ln / 2, 0.0325, 0.0575), 0.006, 1, 0.03, 0.5, 0.4, seed=k * 1.3), 7 / 8, None)
        for i in range(since, len(s.v)):
            p = s.v[i]
            n = 0.004 * wobble(p, 28.0, k, 3)
            if half < 1 and p.x > ln / 2 - 0.008:
                p.x += 0.03 * wobble((p.y * 22, p.z * 22, k), 1.0, k, 3)
            s.v[i] = m @ (p * (1 + n / 0.06))
            s.c[i] = (1.0, 0.5, 1.0 / 8 * 6)
    # Tiles off the splash, face up and face down.
    for k in range(15):
        x, z = 5.62 + r.gauss(0, 0.13), 3.45 + r.gauss(0, 0.34)
        x = min(x, 5.84)
        plate(s, (x, lie(x, z) + 0.002, z), r.uniform(0.02, 0.085), 0.0065, (CHINA, CARD) if k % 3 else (CARD, CHINA), 400 + k, 0.08, (4, 6))
    for k in range(5):
        plate(s, (r.gauss(0.0, 0.2) + 3.95, 0.006, -0.08 + abs(r.gauss(0, 0.12))), r.uniform(0.015, 0.05), 0.006, (CHINA, CARD), 450 + k, 0.05, (4, 6))
    # Glass from the cabinet's struck pane, fanned out where it burst.
    for k in range(34):
        a, d = r.gauss(0.0, 0.7), abs(r.gauss(0, 0.33))
        x, z = 3.72 + math.sin(a) * d, -0.14 + math.cos(a) * d
        n = r.randint(3, 4)
        size = 0.006 + 0.05 * r.random() ** 2.4
        ring = sorted(r.uniform(0, TAU) for _ in range(n))
        m = Matrix.Translation((x, 0.0065, z)) @ Matrix.Rotation(r.uniform(0, TAU), 4, 'Y') @ Matrix.Rotation(r.gauss(0, 0.05), 4, 'X') @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
        pane(s, [(math.cos(q) * size * r.uniform(0.6, 1), math.sin(q) * size * r.uniform(0.6, 1)) for q in ring], 0.0, 0.003, (k, 0), m, (0, 0), 0.5)
    done(s, shade=0.12, rays=24)


def radiator():
    """Cast iron, fourteen sections on two feet, its back to a wall at z = 0. The winter after the boiler died it froze
    and one section split; the pipe that fed it still climbs to the ceiling."""
    s = Shape("radiator")
    s.use("solid")
    r = random.Random(14)
    n, pitch, zc = 14, 0.052, 0.105
    age = lambda p, w: w + 0.5 * smooth(0.22, 0.05, p.y + 0.05 * wobble(p, 9.0, 4.0)) + 0.35 * math.exp(-((p.x - 0.12) / 0.07) ** 2) * smooth(0.75, 0.1, p.y)
    for i in range(n):
        x = (i - (n - 1) / 2) * pitch
        lean = r.gauss(0, 0.0012)
        for k, z in enumerate((-0.046, 0.0, 0.046)):
            pts = [Vector((x + lean, 0.125, zc + z)), Vector((x, 0.36 + 0.1 * r.random(), zc + z)), Vector((x - lean, 0.625, zc + z))]
            burst = i == 9 and k == 2
            part(s, lambda: s.tube(pts, (lambda t: 0.0145 + 0.006 * math.exp(-((t - 0.45) / 0.2) ** 2)) if burst else 0.0145, n=8, wear=0.95 if burst else 0.1, caps=False), ENAMEL, None, age)
        for y in (0.105, 0.645):
            box(s, (x - 0.0235, y - 0.027, zc - 0.066), (x + 0.0235, y + 0.027, zc + 0.066), 0.017, ENAMEL, 1, 0.2, 0.1, 0.25, None, 0.0, i * 0.61, (), age)
            if i:
                part(s, lambda: s.tube([Vector((x - pitch + 0.02, y, zc)), Vector((x - 0.02, y, zc))], 0.0205, n=8, wear=0.8, caps=False), IRON)
        if i in (1, n - 2):
            for z in (-0.045, 0.045):
                pipe(s, [(x, 0.09, zc + z), (x, 0.012, zc + z * 1.15), (x, 0.0, zc + z * 1.35)], lambda t: 0.012 + 0.007 * t * t, ENAMEL, 7, 0.7)
    # The split: a black lip of iron pushed open.
    x = (9 - (n - 1) / 2) * pitch
    for sd in (-1, 1):
        pipe(s, [(x + sd * 0.0035, 0.27, zc + 0.0605), (x + sd * 0.0085, 0.345, zc + 0.0685), (x + sd * 0.004, 0.43, zc + 0.0605)], 0.0032, IRON, 5, 0.9)
    box(s, (x - 0.0065, 0.29, zc + 0.05), (x + 0.0065, 0.41, zc + 0.0642), 0.003, RUBBER, 1, 0.1, 0.9, 0.2)
    end = (n / 2) * pitch
    for sx, y in ((1, 0.645), (-1, 0.105), (1, 0.105), (-1, 0.645)):
        lathe(s, [(0.02, 0.0), (0.021, 0.006), (0.014, 0.009), (0.013, 0.018), (0.0, 0.018)], (sx * (end - 0.003), y, zc), IRON, 6, 0.7, tilt=Matrix.Rotation(-sx * math.pi / 2, 4, 'Z'))
    # Valve and pipes: one up to the ceiling, one down through the floor.
    v = Vector((end + 0.05, 0.645, zc))
    pipe(s, [(end + 0.01, 0.645, zc), v], 0.0105, IRON, 9, 0.6)
    lathe(s, [(0.012, -0.02), (0.017, -0.016), (0.017, 0.016), (0.012, 0.022), (0.006, 0.026), (0.006, 0.04), (0.02, 0.042), (0.022, 0.05), (0.018, 0.058), (0.0, 0.06)], v, BRASS, 10, 0.5)
    pipe(s, bend([v, (end + 0.05, 0.71, 0.035), (end + 0.05, 0.85, 0.033), (end + 0.047, 1.9, 0.031), (end + 0.05, 3.0, 0.033)], 0.03, 4), 0.0105, ENAMEL, 9, 0.32)
    pipe(s, bend([(-end - 0.01, 0.105, zc), (-end - 0.06, 0.105, zc), (-end - 0.06, 0.0, zc)], 0.025, 4), 0.0105, IRON, 9, 0.7)
    for y in (1.15, 2.3):
        lathe(s, [(0.0108, -0.007), (0.0145, -0.006), (0.0145, 0.006), (0.0108, 0.007)], (end + 0.048, y, 0.032), IRON, 9, 0.8)
        pipe(s, [(end + 0.048, y, 0.032), (end + 0.048, y, 0.0)], 0.004, IRON, 5, 0.8)
    done(s, shade=0.12)


def coat():
    """The doctor's white coat on the end hook of a rail, its back to a wall at z = 0 (x = 0 at the hook)."""
    s = Shape("coat")
    s.use("wood")
    rail = Matrix.Translation((0.26, 1.73, 0.0)) @ Matrix.Rotation(-0.035, 4, 'Z')
    box(s, (-0.36, -0.045, 0.003), (0.36, 0.045, 0.021), 0.003, 0.0, 1, 0.12, 0.35, 0.5, rail, 0.0, 3.0)
    s.use("solid")
    for x in (-0.26, -0.085, 0.09, 0.265):
        if x == 0.09:              # this one has rusted off; its screws are left
            screw(s, rail @ Vector((x, 0.02, 0.021)), (0, 0, 1), 0.004, IRON, None, 4)
            continue
        pipe(s, [rail @ q for q in bend([(x, 0.03, 0.022), (x, 0.01, 0.034), (x, -0.035, 0.036), (x, -0.045, 0.066), (x, -0.012, 0.074)], 0.014, 4)], lambda t: 0.0048 - 0.0012 * t, IRON, 7, 0.75)
        lathe(s, [(0.0, -0.0065), (0.0062, -0.003), (0.0062, 0.003), (0.0, 0.0065)], rail @ Vector((x, -0.01, 0.0745)), IRON, 8, 0.7)
        pipe(s, [rail @ Vector((x, 0.03, 0.022)), rail @ Vector((x, 0.055, 0.056)), rail @ Vector((x, 0.066, 0.06))], 0.004, IRON, 7, 0.75)
        box(s, (x - 0.012, -0.012, 0.0205), (x + 0.012, 0.038, 0.0235), 0.001, IRON, 1, 0.1, 0.7, 0.3, rail)
    s.use("soft")
    top = 1.70
    half = lambda v: float(np.interp(v, [0, 0.05, 0.12, 0.24, 0.5, 1.05], [0.022, 0.05, 0.115, 0.165, 0.18, 0.205]))
    thick = lambda v: float(np.interp(v, [0, 0.05, 0.15, 0.4, 1.05], [0.028, 0.045, 0.055, 0.06, 0.075]))
    drop = lambda a, v: float(np.interp(v, [0, 0.05, 0.12, 0.24, 1.05], [0.0, 0.012, 0.055, 0.045, 0.0])) * abs(math.sin(a)) ** 1.5       # the shoulders slope away from the hook

    def body(u, v, d=0.0):
        """u 0..2 round it, starting at the front opening; v metres down from the collar."""
        a = math.pi * u
        w, t = half(v), thick(v)
        fold = smooth(0.06, 0.45, v)
        ripple = 0.017 * fold * math.sin(a * 5 + 1.3 + 0.8 * math.sin(v * 3.1)) + 0.010 * fold * math.sin(a * 9 - 0.6 + 1.1 * v) + 0.006 * float(field(u * 2.0, v * 1.3, 2.4, 61, 3))
        x = math.sin(a) * (w + ripple * 0.6) + 0.02 * math.sin(v * 2.2) * fold
        z = 0.052 + t * 0.55 + math.cos(a) * (t + ripple) * 0.9
        if u < 0.10 or u > 1.90:         # the two fronts hang open, one over the other
            k = min(u, 2 - u) / 0.10
            z += (1 - k) * (0.018 if u < 1 else -0.004)
            x += (1 - k) * (0.014 if u > 1 else -0.03) * smooth(0.1, 0.6, v)
        return Vector((x, top - v - drop(a, v), max(z, 0.008 + 0.004 * abs(math.sin(a * 7)))))

    P = 0.40                              # metres of cloth per unit of u, more or less
    hem = lambda x, y: np.minimum(np.minimum(x - 0.002, 2 * P - 0.002 - x), np.minimum(y - 0.002, 1.04 + 0.03 * field(x, y * 0, 5.0, 62) + 0.02 * field(x, y * 0, 26.0, 63, 2) - y))
    eaten = lambda x, y: np.maximum(0.048 * (field(x, y, 6.0, 64, 4) - 1.12 + 0.62 * np.clip((y - 0.55) / 0.5, 0, 1)), 0.02 * (field(x, y, 21.0, 65, 2) - 1.30 + 0.40 * np.clip((y - 0.4) / 0.6, 0, 1)))
    s.torn(hem, eaten, lambda x, y, d: body(2 - x / P, y), 0.0012, lambda x, y: (x, y), 0.026, lambda x, y, d: (0.25 + 0.5 * smooth(0.5, 1.05, y) + 0.4 * math.exp(-d / 0.02), 0.6, CANVAS), tol=0.003, step=0.004, bounds=(0, 0, 2 * P, 1.12), rim=(1.0, 0.0, CANVAS), back=False, seed=3)
    # Sleeves: empty, flat, one turned out at the cuff.
    for sd in (-1, 1):
        rows = []
        for j in range(17):
            v = j / 16
            c = Vector((sd * (0.150 + 0.045 * smooth(0, 0.3, v) + 0.012 * math.sin(v * 5 + sd)), top - 0.125 - 0.60 * v, 0.085 + 0.018 * math.sin(v * 4 + sd)))
            rr = 0.052 - 0.012 * v
            if j < 4:                 # it is sewn on at the shoulder, and closes over it
                k = (4 - j) / 4
                c += Vector((-sd * 0.062 * k * k, 0.050 * math.sqrt(1 - (1 - k) ** 2), -0.012 * k))
                rr *= math.sqrt(max(1 - k * k * 0.96, 0.03))
            row = []
            for i in range(15):
                a = TAU * i / 14
                f = 1 + 0.16 * math.sin(a * 3 + v * 9 + sd) + 0.10 * wobble((math.cos(a) * 2, v * 6, sd * 3 + math.sin(a) * 2), 1.0, 6)
                row.append(s.p(c + Vector((math.cos(a) * rr * f, 0.018 * math.cos(a) * sd * (1 - v), -math.sin(a) * rr * 0.55 * f)), (a * 0.05 + sd, v * 0.6), 0.25 + 0.5 * v ** 3, 0.6, CANVAS))
            rows.append(row)
        s.strip(rows, flip=True)
    # The collar, folded over.
    rows = []
    for j in range(4):
        row = []
        for i in range(17):
            u = 0.14 + 1.72 * i / 16
            p = body(u, 0.012 + 0.0 * j)
            out = Vector((math.sin(math.pi * u), 0, math.cos(math.pi * u)))
            q = p + out * (0.004 + 0.013 * j / 3) + Vector((0, 0.022 * (1 - (j / 3 * 1.6 - 0.35) ** 2) - 0.045 * (j / 3) ** 1.5, 0))
            row.append(s.p((q.x, q.y, max(q.z, 0.006)), (u * 0.1, 0.02 * j), 0.45, 0.6, CANVAS))
        rows.append(row)
    s.strip(rows, flip=True)
    done(s, shade=0.10, ground=None)


def pendant():
    """The ceiling lamp: a rose, a flex tube, an opal globe with its lower half gone. y = 0 at the ceiling."""
    s = Shape("pendant")
    s.use("solid")
    lathe(s, [(0.058, 0.0), (0.058, -0.004), (0.046, -0.016), (0.022, -0.026), (0.013, -0.036), (0.0075, -0.038)][::-1], (0, 0, 0), ENAMEL, 20, 0.4)
    tip = Matrix.Rotation(0.07, 4, 'Z') @ Matrix.Rotation(-0.04, 4, 'X')
    pipe(s, [(0, -0.03, 0), tip @ Vector((0, -0.42, 0))], 0.0068, BRASS, 8, 0.45)
    m = tip @ Matrix.Translation((0, -0.42, 0))
    lathe(s, [(0.0, -0.075), (0.017, -0.074), (0.018, -0.05), (0.056, -0.047), (0.058, -0.030), (0.052, -0.026), (0.022, -0.014), (0.012, 0.0), (0.0, 0.002)], (0, 0, 0), BRASS, 18, 0.5, m)
    for k in range(3):
        a = TAU * k / 3
        lathe(s, [(0.0, 0.0), (0.0045, 0.001), (0.0045, 0.009), (0.0, 0.01)], (math.sin(a) * 0.057, -0.038, math.cos(a) * 0.057), BRASS, 6, 0.3, m, Matrix.Rotation(a, 4, 'Y') @ Matrix.Rotation(math.pi / 2, 4, 'X'))
    R = 0.135
    globe = lambda x, y: m @ Vector((math.sin(x / R) * math.sin(0.40 + y / R) * R, -0.045 - R * (math.cos(0.40) - math.cos(0.40 + y / R)), math.cos(x / R) * math.sin(0.40 + y / R) * R))
    edge = lambda x, y: np.minimum(y - 0.0005, 0.185 + 0.055 * np.sin(x / R * 1.0 + 0.6) + 0.030 * field(np.cos(x / R), np.sin(x / R), 2.3, 71, 2) + 0.006 * field(np.cos(x / R) * 1.0, np.sin(x / R), 7.0, 72, 2) - y)
    s.torn(lambda x, y: np.minimum(edge(x, y), np.minimum(x + 0.0005, TAU * R + 0.0005 - x)), lambda x, y: np.full(np.shape(x), -1.0), lambda x, y, d: globe(x, y), 0.0028, lambda x, y: (x, y), 0.03, lambda x, y, d: (0.12, 0.8, CHINA), tol=0.0012, step=0.0025, bounds=(-0.004, -0.004, TAU * R + 0.004, 0.32), rim=(0.05, 0.0, CHINA), back=True, seed=8)
    done(s, shade=0.1, ground=None)


def switch():
    """A round Bakelite switch with its conduit up to the ceiling, on a wall at z = 0; the middle clip has let go. x = 0, y = 0 at the switch."""
    s = Shape("switch")
    s.use("solid")
    z_way = Matrix.Rotation(math.pi / 2, 4, 'X')
    box(s, (-0.045, -0.045, 0.0), (0.045, 0.045, 0.010), 0.004, 0.0, 1, 0.1, 0.4, 0.4)
    lathe(s, [(0.034, 0.0), (0.034, 0.012), (0.031, 0.020), (0.022, 0.026), (0.008, 0.028), (0.0, 0.028)], (0, 0, 0.010), RUBBER, 20, 0.35, tilt=z_way)
    pipe(s, [(0, 0.0, 0.034), (0.002, 0.010, 0.048), (0.003, 0.017, 0.053)], lambda t: 0.0042 + 0.0016 * t, RUBBER, 8, 0.3)
    for x in (-0.021, 0.021):
        screw(s, (x, 0, 0.034), (0, 0, 1), 0.003, BRASS, None, x * 60)
    pipe(s, [(0, 0.044, 0.012), (0.001, 0.35, 0.012), (0.004, 0.7, 0.020), (0.014, 0.95, 0.033), (0.006, 1.25, 0.020), (0.0, 1.66, 0.013)], 0.0088, IRON, 9, 0.55)
    for y, off in ((0.25, 0.0), (1.42, 0.003)):
        box(s, (-0.024, y - 0.009, 0.0), (0.024, y + 0.009, 0.0022), 0.0006, IRON, 1, wear=0.8)
        pipe(s, [(-0.0115, y, 0.0), (-0.0105, y, 0.015 + off), (0.0, y, 0.0225 + off), (0.0105, y, 0.015 + off), (0.0115, y, 0.0)], 0.0028, IRON, 5, 0.8)
        for x in (-0.018, 0.018):
            screw(s, (x, y, 0.0022), (0, 0, 1), 0.003, IRON, None, y + x)
    done(s, shade=0.06, ground=None)


def bin_():
    """A pedal bin, enamelled, its lid fallen half shut on what was thrown away that day."""
    s = Shape("bin")
    s.use("solid")
    ding = lambda p: Vector((p.x * (1 - 0.10 * math.exp(-((p.y - 0.2) / 0.07) ** 2 - ((math.atan2(p.x, p.z) - 0.5) / 0.35) ** 2)), p.y, p.z * (1 - 0.13 * math.exp(-((p.y - 0.2) / 0.07) ** 2 - ((math.atan2(p.x, p.z) - 0.5) / 0.35) ** 2))))
    foot = rust_down(0.75, 0.16)
    part(s, lambda: s.lathe([(0.0, 0.004), (0.118, 0.004), (0.126, 0.0), (0.128, 0.012), (0.122, 0.018), (0.122, 0.09), (0.123, 0.16), (0.124, 0.23), (0.125, 0.33), (0.131, 0.334), (0.132, 0.342), (0.128, 0.346), (0.119, 0.342), (0.117, 0.24), (0.116, 0.14)], n=30, wear=0.12, squash=ding), ENAMEL, None, foot)
    lid = Matrix.Translation((0, 0.349, -0.128)) @ Matrix.Rotation(-0.42, 4, 'X') @ Matrix.Translation((0, 0, 0.128))
    lathe(s, [(0.132, -0.012), (0.135, -0.008), (0.133, 0.0), (0.10, 0.017), (0.05, 0.028), (0.0, 0.031)], kind=ENAMEL, n=30, wear=0.2, xf=lid)
    lathe(s, [(0.0, 0.024), (0.10, 0.013), (0.130, -0.004)], kind=ENAMEL, n=30, wear=0.4, xf=lid @ Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Scale(-1, 4, (0, 1, 0)) if False else lid @ Matrix.Translation((0, -0.004, 0)))
    pipe(s, bend([(0.03, 0.012, 0.10), (0.03, 0.02, 0.15), (0.03, 0.012, 0.175)], 0.01, 3), 0.005, IRON, 6, 0.7)
    box(s, (0.008, 0.012, 0.165), (0.052, 0.018, 0.20), 0.002, IRON, 1, wear=0.8)
    for sd in (-1, 1):
        pipe(s, bend([(sd * 0.02, 0.33, -0.127), (sd * 0.02, 0.352, -0.14)], 0.004, 2), 0.004, IRON, 6, 0.7)
    r = random.Random(9)
    s.use("soft")
    for k in range(9):          # dressings, long rotted into each other
        a, d = r.uniform(0, TAU), r.uniform(0, 0.07)
        q = [Vector((math.sin(a) * d, 0.17 + 0.02 * r.random(), math.cos(a) * d)) + Vector((r.gauss(0, 0.032), r.gauss(0, 0.018), r.gauss(0, 0.032))) for _ in range(9)]
        hull(s, q, CANVAS, 0.8, 0.6, None, k)
    done(s, shade=0.12)


def shades():
    """Plain bodies that only throw shadows, for what is too finely made to be drawn twice."""
    def body(name, make):
        s = Shape(name)
        s.use("solid")
        make(s)
        done(s, shade=0.05, rays=1, ground=None)

    plain = lambda s, lo, hi, xf=None: box(s, lo, hi, 0.0005, 0.0, 1, 9.0, xf=xf)

    def couch_(s):
        for x in (-0.80, 0.88):
            for z in (0.27, -0.27):
                pipe(s, [(x, 0.0, z), (x, 0.55, z)], 0.0135, n=5)
            pipe(s, [(x, 0.17, 0.27), (x, 0.17, -0.27)], 0.0095, n=4)
        for z in (0.27, -0.27):
            pipe(s, [(-0.80, 0.17, z), (0.88, 0.17, z)], 0.0095, n=4)
            pipe(s, [(-0.805, 0.5, z * 0.97), (-0.35, 0.18, z * 0.97)], 0.0058, n=4)
            pipe(s, [(0.885, 0.5, z * 0.97), (0.42, 0.18, z * 0.97)], 0.0058, n=4)
            plain(s, (-0.9, 0.535, z * 0.93 - 0.015), (0.97, 0.56, z * 0.93 + 0.015))
        plain(s, (-0.287, 0.57, -0.302), (0.952, 0.636, 0.302))
        plain(s, (0.008, 0.0, 0.008), (0.612, 0.06, 0.612), Matrix.Translation((-0.315, 0.578, 0.0)) @ Matrix.Rotation(-math.radians(27), 4, 'Z') @ Matrix.Translation((-0.62, 0.0, -0.31)))

    def cabinet_(s):
        for lo, hi in (((-0.595, 0.085, 0.01), (0.595, 0.6, 0.57)), ((-0.605, 0.6, 0.01), (0.605, 0.96, 0.57)), ((-0.572, 0.966, 0.01), (-0.56, 1.93, 0.33)), ((0.56, 0.966, 0.01), (0.572, 1.93, 0.33)), ((-0.58, 1.925, 0.01), (0.58, 1.95, 0.35)),
                       ((-0.56, 0.975, 0.335), (-0.535, 1.92, 0.35)), ((-0.04, 0.975, 0.335), (-0.012, 1.92, 0.35)), ((-0.56, 0.97, 0.335), (-0.012, 1.0, 0.35)), ((-0.56, 1.89, 0.335), (-0.012, 1.92, 0.35)), ((-0.41, 1.95, 0.06), (-0.09, 2.12, 0.29))):
            plain(s, lo, hi)
        for x, z in ((-0.55, 0.06), (0.55, 0.06), (-0.55, 0.53), (0.55, 0.53)):
            plain(s, (x - 0.015, 0, z - 0.015), (x + 0.015, 0.09, z + 0.015))
        m = Matrix.Translation((0.569, 0.965, 0.353)) @ Matrix.Rotation(0.95, 4, 'Y')
        for lo, hi in (((-0.034, 0, -0.016), (0, 0.948, 0)), ((-0.563, 0, -0.016), (-0.529, 0.948, 0)), ((-0.563, 0, -0.016), (0, 0.034, 0)), ((-0.563, 0.914, -0.016), (0, 0.948, 0))):
            plain(s, lo, hi, m)
        for x, h in ((-0.49, 0.15), (-0.40, 0.135), (-0.31, 0.16), (0.34, 0.11), (0.46, 0.155)):
            plain(s, (x - 0.028, 1.715, 0.11), (x + 0.028, 1.715 + h, 0.17))

    def scale_(s):
        plain(s, (-0.18, 0.018, -0.015), (0.18, 0.07, 0.515))
        plain(s, (-0.028, 0.07, 0.022), (0.028, 1.4, 0.068))
        plain(s, (-0.24, 1.38, 0.085), (0.22, 1.42, 0.093))
        plain(s, (-0.007, 1.38, -0.003), (0.007, 1.985, 0.004))
        plain(s, (-0.0125, 1.197, 0.016), (0.0125, 1.203, 0.25))

    def desk_(s):
        plain(s, (-0.675, 0.75, 0.005), (0.675, 0.777, 0.615))
        plain(s, (-0.648, 0.005, 0.03), (-0.242, 0.75, 0.585))
        plain(s, (0.302, 0.005, 0.03), (0.648, 0.75, 0.585))
        plain(s, (-0.63, 0.56, 0.58), (-0.262, 0.73, 0.74))
        plain(s, (-0.25, 0.3, 0.02), (0.31, 0.75, 0.035))

    def sink_(s):
        plain(s, (-0.265, 0.72, 0.01), (0.265, 0.815, 0.44))
        plain(s, (-0.15, 0.63, 0.01), (0.15, 0.72, 0.33))
        pipe(s, [(0, 0.67, 0.255), (0, 0.44, 0.252), (0, 0.55, 0.02)], 0.0195, n=6)
        for x in (-0.115, 0.115):
            pipe(s, [(x, 0.82, 0.062), (x, 0.92, 0.062)], 0.014, n=5)
        plain(s, (-0.19, 1.165, 0.002), (0.19, 1.695, 0.02))

    def radiator_(s):
        for i in range(14):
            x = (i - 6.5) * 0.052
            plain(s, (x - 0.013, 0.1, 0.05), (x + 0.013, 0.65, 0.16))
        plain(s, (-0.36, 0.08, 0.04), (0.36, 0.13, 0.17))
        plain(s, (-0.36, 0.62, 0.04), (0.36, 0.67, 0.17))
        for x in (-0.286, 0.286):
            plain(s, (x - 0.01, 0.0, 0.05), (x + 0.01, 0.1, 0.16))

    def coat_(s):
        since = len(s.v)
        plain(s, (-0.19, 0.68, 0.01), (0.19, 1.69, 0.12))
        for i in range(since, len(s.v)):
            if s.v[i].y > 1.4:
                s.v[i].x *= 0.35
        plain(s, (-0.1, 1.69, 0.004), (0.62, 1.77, 0.02))

    for name, make in (("couch", couch_), ("cabinet", cabinet_), ("scale", scale_), ("desk", desk_), ("sink", sink_), ("radiator", radiator_), ("coat", coat_)):
        body(name, make)


MAKERS = {"shades": shades, "radiator": radiator, "coat": coat, "pendant": pendant, "switch": switch, "bin": bin_, "fallen": fallen, "couch": couch, "cabinet": cabinet, "scale": scale, "lamp": lamp, "sink": sink, "desk": desk, "desk_things": desk_things, "charts": charts}


FAR = ("couch", "cabinet", "scale", "desk", "sink", "radiator", "coat", "fallen")      # these come twice: <name>_far for across the room


def main():
    for name, make in MAKERS.items():
        if ONLY is None or name in ONLY:
            kit.fresh()
            make()
            kit.export(name)
            if name in FAR:
                kit.fresh()
                kit.COARSE = 2.6
                make()
                kit.COARSE = 1.0
                kit.export(name + "_far")


if __name__ == "__main__":
    main()
