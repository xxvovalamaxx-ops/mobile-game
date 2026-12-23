"""The family's sofa (owner_18_living_room_untouched.jpg): three seats in a coarse beige cloth, a knitted
throw over the back, one cushion. Somebody got up from the left end to put their shoes on.

  blender -b --factory-startup -P tools/models/living_sofa.py -- [--look DIR] [--draft]

Writes assets/models/own/living/sofa.glb and its maps. Origin: the middle of the floor under it, front to +z.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import home_kit as kit                                             # noqa: E402
from home_kit import Shape, V, wob                                 # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
LOOK = ARGS[ARGS.index("--look") + 1] if "--look" in ARGS else ""
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets", "models", "own", "living")
kit.reset()


def soiled(g, col, seed=0.0, amount=0.5):
    """Wide soft clouds of damp and use, darkest near the floor. Tide lines on cloth this rough do not stay sharp."""
    n = g.noise(1.7, 4, 0.55, offset=seed + 31, distort=0.4) * 0.75 + g.noise(9, 4, 0.6, offset=seed + 32) * 0.25
    k = g.step(n, 0.42, 0.70) * amount + g.step(g.y + g.noise(7, 3, offset=seed) * 0.10, 0.20, 0.02) * 0.45
    return g.mix(g.math('MINIMUM', k, 0.85), col, g.times(col, (0.56, 0.45, 0.32)))


def coarse(seed=0.0, tone=(0.225, 0.190, 0.136), dust=0.55):
    """Upholstery: a slubby weave, greasy where heads and hands were, tide marks, mice at the corners."""
    def recipe(g):
        n = g.wide(g.noise(6, 5, 0.6, offset=seed))
        slub = g.noise(330, 3, 0.6, (1, 0.35, 1), seed + 2) * 0.5 + g.noise(330, 3, 0.6, (0.35, 1, 0.35), seed + 5) * 0.5
        col = g.shade(g.mix(n * 0.7, tone, tuple(t * 0.62 for t in tone)), 0.50 + slub)
        crush = g.wide(g.noise(19, 5, 0.65, offset=seed + 4))
        col = g.shade(col, 0.82 + crush * 0.28)
        grease = g.step(g.noise(5, 4, 0.55, offset=seed + 11) + g.edge(0.05) * 0.10, 0.54, 0.70)
        col = g.mix(grease * 0.55, col, g.times(col, (0.60, 0.50, 0.38)))
        col = soiled(g, col, seed)
        bare = g.step(g.edge(0.012) + g.noise(42, 5, 0.7, offset=seed + 7) * 0.75, 0.80, 0.92)
        col = g.mix(bare * 0.8, col, g.shade((0.115, 0.085, 0.052), 0.6 + slub))
        mould = g.step(g.noise(64, 6, 0.72, offset=seed + 9) * 0.55 + g.noise(3.5, 3, offset=seed + 10) * 0.45, 0.56, 0.63)
        col = g.mix(mould * 0.55, col, (0.060, 0.062, 0.046))
        col = g.shade(col, 1.0 - g.crease(0.05) * 0.72)
        return kit.settle(g, col, 0.95, dust, slub * 0.0009 * (1.0 - bare) + crush * 0.0012, seed)
    return recipe


def knit(g):
    """Plain and purl, four stitches a hand's width and more, by somebody who had the time."""
    u, v = g.x, g.y - g.z          # across it; and down it, whether it hangs or lies
    rib = g.abs(g.sin(u * 300.0))
    vee = g.abs(g.sin(v * 420.0 + g.abs(g.sin(u * 300.0)) * 1.8))
    band = g.step(g.sin(v * 26.0), -0.15, 0.15)
    pat = g.lerp(band, rib * 0.65 + vee * 0.35, vee * 0.70 + rib * 0.30)
    n = g.wide(g.noise(7, 5, 0.6))
    col = g.shade(g.mix(n * 0.6, (0.315, 0.275, 0.195), (0.205, 0.168, 0.108)), 0.42 + pat * 0.62 + g.noise(500, 2) * 0.15)
    col = soiled(g, col, 8.0, 0.35)
    hole = g.step(g.noise(36, 5, 0.7, offset=6), 0.70, 0.73)
    col = g.mix(hole, col, (0.035, 0.028, 0.020))
    return kit.settle(g, g.shade(col, 1.0 - g.crease(0.03) * 0.6), 0.98, 0.45, pat * 0.0026 - hole * 0.003)


M = {k: kit.material(k, r, ao) for k, r, ao in (
    ('front', coarse(0.0), 0.2), ('seat', coarse(6.0, (0.235, 0.198, 0.142), 0.62), 0.15), ('back', coarse(12.0, (0.218, 0.186, 0.134), 0.4), 0.15), ('piping', coarse(3.0, (0.165, 0.138, 0.098)), 0.03),
    ('wood', kit.varnished((0.052, 0.026, 0.014), 'y', 2.0, 0.55, 1.2, 0.02), 0.08), ('knit', knit, 0.05), ('pillow', coarse(21.0, (0.170, 0.142, 0.104), 0.5), 0.05))}


def pillow(s, mat, at, w, h, d, square=5.0, puff=0.45, rows=15, seg=52, fn=None, pipe=None, seed=1.0):
    """A stuffed box: corners that pull, faces that swell, a seam round it."""
    def ring(phi, grow=0.0):
        c = abs(math.cos(phi)) ** 0.30
        y = math.copysign(abs(math.sin(phi)) ** 0.75, phi) * h / 2
        out = []
        for k in range(seg):
            a = math.tau * k / seg
            q = (abs(math.cos(a)) ** square + abs(math.sin(a)) ** square) ** (-1 / square)
            ear = 1 + 0.035 * (abs(math.sin(2 * a)) ** 6)
            x, z = math.cos(a) * q * c * ear * (w / 2 + grow), math.sin(a) * q * c * ear * (d / 2 + grow)
            yy = y * (0.60 + puff * (1 - min(1, (abs(x) / (w / 2)) ** 3 + (abs(z) / (d / 2)) ** 3)))
            p = (at[0] + x + 0.004 * wob(x * 8, y * 4, z * 8, 1.0, seed), at[1] + yy + 0.004 * wob(x * 9, 1, z * 9, 1.0, seed + 2), at[2] + z + 0.004 * wob(x * 8, y * 4, z * 8, 1.0, seed + 4))
            out.append(fn(*p) if fn else p)
        return out
    s.loft([[V(*p) for p in ring(-math.pi / 2 + math.pi * (i + 0.12) / (rows - 0.76))] for i in range(rows)], mat)
    for phi in (pipe or ()):
        r = ring(phi, 0.0035)
        s.tube(r + r[:1], 0.0042, 'piping', 6, caps=False)


SEATS = (-0.592, 0.0, 0.592)


def build_sofa():
    s = Shape("sofa", ['front', 'seat', 'back', 'piping', 'wood'])
    # The rail under the seats, bellied out between its feet, and the platform the seats lie on.
    s.sheet(lambda u, v: ((u - 0.5) * 1.80, 0.075 + 0.245 * v - 0.012 * math.sin(math.pi * u) * (1 - v), 0.418 + 0.012 * math.sin(math.pi * v) + 0.005 * wob(u * 9, v * 2, 0, 1.0)), 36, 6, 'front', 0.0)
    s.sheet(lambda u, v: ((u - 0.5) * 1.80, 0.318 + 0.004 * wob(u * 9, v * 4, 1, 1.0), 0.420 - 0.72 * v), 18, 5, 'seat', 0.0)
    def slump(deep, cx, cz, seed):
        def fn(x, y, z):
            k = math.exp(-(((x - cx) / 0.20) ** 2 + ((z - cz) / 0.20) ** 2))
            droop = math.exp(-((z - 0.44) / 0.07) ** 2) * 0.014
            up = max((y - 0.33) / 0.15, 0)
            return x, y - (deep * k + droop) * up + 0.0055 * abs(wob(x * 6, z * 12, seed, 1.0)) * k * up, z
        return fn
    for i, (x, deep) in enumerate(zip(SEATS, (0.046, 0.022, 0.030))):
        pillow(s, 'seat', (x, 0.395, 0.115), 0.590, 0.165, 0.68, 6.5, 0.55, 12, 48, slump(deep, x + (0.02, -0.03, 0.05)[i], 0.12, i * 3.0), (-0.62, 0.62), 1.0 + 3 * i)
    # The loose backs: each has sunk into the shape of whoever had that place.
    for i, (x, lean, roll, low) in enumerate(((-0.594, 0.24, 0.02, 0.020), (0.0, 0.19, -0.025, 0.0), (0.592, 0.27, 0.012, 0.010))):
        def stand(px, py, pz, x=x, lean=lean, roll=roll, low=low, i=i):
            dx = px - x
            sunk = 0.040 * math.exp(-((dx / 0.17) ** 2 + ((pz + 0.03) / 0.13) ** 2)) * (py > 0)
            belly = 0.018 * max(-pz / 0.25, 0) * (py > 0)
            t, h = py - sunk + belly, pz * (1 - 0.05 * abs(dx) / 0.3)
            dx, h = dx * math.cos(roll) - h * math.sin(roll), dx * math.sin(roll) + h * math.cos(roll)
            return x + dx, 0.690 - low + math.cos(lean) * h + math.sin(lean) * t, -0.205 - math.sin(lean) * h + math.cos(lean) * t
        pillow(s, 'back', (x, 0.0, 0.0), 0.600, 0.215, 0.50, 5.0, 0.62, 13, 48, stand, (-0.55, 0.55), 11.0 + 3 * i)
    # The frame behind them: up, over a padded rail, down to the floor.
    def frame(u, v):
        x = (u - 0.5) * 1.84
        if v < 0.35:
            t = v / 0.35
            y, z = 0.32 + 0.42 * t, -0.300 - 0.055 * t
        elif v < 0.60:
            a = math.pi * (v - 0.35) / 0.25
            y, z = 0.740 + 0.050 * math.sin(a), -0.405 + 0.050 * math.cos(a)
        else:
            t = (v - 0.60) / 0.40
            y, z = 0.740 - 0.665 * t, -0.455 - 0.006 * math.sin(math.pi * t)
        return x, y + 0.004 * wob(u * 8, v * 3, 5, 1.0), z + 0.004 * wob(u * 8, v * 6, 2, 1.0)
    s.sheet(lambda u, v: frame(1 - u, v), 30, 26, 'back', 0.0)
    # Rolled arms, the cloth pleated round the front of the roll and piped.
    for sx in (-1, 1):
        cx, cy, r = 1.005, 0.545, 0.108
        prof = [(0.896, 0.075), (0.897, 0.30), (0.895, 0.44)] + [(cx - r * math.cos(a), cy + r * math.sin(a)) for a in [math.radians(q) for q in range(-22, 214, 18)]] + [(1.098, 0.42), (1.102, 0.28), (1.100, 0.075)]
        rings, zs = [], [-0.452, -0.447, -0.40, -0.25, -0.10, 0.05, 0.18, 0.30, 0.40, 0.436, 0.447, 0.450]
        for z in zs:
            k = {-0.452: 0.93, -0.447: 0.985, 0.436: 0.992, 0.447: 0.965, 0.450: 0.90}.get(z, 1.0 + 0.012 * math.sin(z * 6))
            worn = 0.016 * math.exp(-((z - 0.26) / 0.13) ** 2)
            ring = []
            for i, (x, y) in enumerate(prof):
                mx, my = 1.0, 0.44
                xx, yy = mx + (x - mx) * k, my + (y - my) * k if y > 0.1 else y
                yy -= worn * max(0, (y - 0.58) / 0.07)
                pleat = 0.004 * math.sin(i * 2.9 + 1) * math.exp(-max(0.45 - z, 0) / 0.05) * (y > 0.45)
                ring.append(V(sx * (xx + 0.004 * wob(x * 9, y * 9, z * 6, 1.0, sx)), yy + pleat + 0.004 * wob(y * 9, z * 7, 3, 1.0, sx), z))
            rings.append(ring)
        s.loft(rings, 'front', True, True)
        edge = [(sx * (1.0 + (x - 1.0) * 0.985), 0.44 + (y - 0.44) * 0.985 if y > 0.1 else y, 0.4475) for x, y in prof]
        s.tube(edge, 0.0046, 'piping', 6)
        for z in (0.37, -0.38):
            s.lathe([(0.018, 0.0), (0.021, 0.004), (0.028, 0.055), (0.030, 0.085)], 'wood', 12, (sx * 0.99, 0, z))
    s.box((-0.89, 0.070, -0.44), (0.89, 0.085, 0.41), 'piping', 0.002)
    return s.finish(M, 55)


def build_throw():
    """Thrown over the back the evening before, one end down on the seat and over its edge."""
    s = Shape("throw", ['knit'])
    way = [(-0.482, 0.50), (-0.478, 0.66), (-0.445, 0.815), (-0.36, 0.905), (-0.235, 0.965), (-0.135, 0.930), (-0.062, 0.810), (-0.020, 0.660), (0.010, 0.530), (0.10, 0.492), (0.235, 0.488), (0.36, 0.490), (0.452, 0.462), (0.488, 0.385), (0.494, 0.300)]
    pts, _ = kit.eased([(0.0, y, z) for z, y in way], [1.0] * len(way), 4)
    run = [0.0]
    for a, b in zip(pts, pts[1:]):
        run.append(run[-1] + math.dist(a, b))
    def at(f):
        d = f * run[-1]
        i = next((k for k in range(1, len(run)) if run[k] >= d), len(run) - 1)
        t = (d - run[i - 1]) / max(run[i] - run[i - 1], 1e-6)
        p = [pts[i - 1][k] + (pts[i][k] - pts[i - 1][k]) * t for k in range(3)]
        q = [pts[i][k] - pts[i - 1][k] for k in range(3)]
        n = math.hypot(q[1], q[2])
        return p, (0.0, q[2] / n, -q[1] / n)
    def fn(u, v):
        p, n = at(v)
        wide = 0.40 + 0.20 * v ** 1.5 + 0.03 * math.sin(v * 7)
        x = -0.40 + 0.15 * v ** 1.4 + (u - 0.5) * wide
        fold = 0.5 + 0.5 * math.sin(u * 23.0 + 1.8 * math.sin(v * 3.3) + 0.8)
        out = 0.009 + 0.034 * fold ** 1.8 * (0.55 + 0.45 * math.sin(v * 5 + u * 3)) + 0.010 * max(wob(u * 3, v * 7, 2, 1.0), 0)
        end = 0.030 * (v > 0.9) * math.sin(u * 5.0) * (v - 0.9) / 0.1
        return x, p[1] - n[1] * -out + end, p[2] - n[2] * -out
    s.sheet(lambda u, v: fn(1 - u, v), 34, 62, 'knit', 0.0055)
    for i in range(30):
        for v, down in ((1.0, 1), (0.0, 1)):
            x, y, z = fn((i + 0.5) / 30, v)
            ln, a = 0.062 + 0.018 * wob(i, v, 3, 2.1), 0.012 * wob(i, 4, v, 1.7)
            s.tube([(x, y + 0.004, z), (x + a * 0.4, y - ln * 0.45, z + 0.004), (x + a, y - ln, z + 0.002)], [0.0030, 0.0034, 0.0016], 'knit', 5)
    return s.finish(M, 60)


def build_cushion():
    s = Shape("cushion", ['pillow', 'piping'])
    pillow(s, 'pillow', (0, 0.0, 0), 0.42, 0.17, 0.42, 6.5, 0.62, 14, 48, lambda x, y, z: (x, y - 0.020 * math.exp(-(x / 0.07) ** 2 - ((z - 0.12) / 0.10) ** 2) * (y > 0), z), (0.0,), 9.0)
    low = min(v.co.z for v in s.bm.verts)
    s.warp(lambda x, y, z: (x, y - low, z))
    return s.finish(M, 60)


pieces = [build_sofa(), build_throw(), build_cushion()]
kit.unwrap(pieces, {"cushion": 1.1, "throw": 1.1}, 0.0025, 60)
kit.bake(pieces, os.path.join(OUT, "sofa"), 512 if "--draft" in ARGS else 2048, 12, arm=1024)
kit.export(pieces, os.path.join(OUT, "sofa.glb"))
if LOOK:
    kit.baked_look(pieces, os.path.join(OUT, "sofa"))
    pieces[2].location = V(0.66, 0.490, 0.08)
    pieces[2].rotation_euler = (math.radians(58), 0, 0.35)
    kit.floor()
    kit.look(os.path.join(LOOK, "sofa_a.jpg"), (0.6, 1.45, 2.6), (0.0, 0.45, 0), 32, (1100, 660), 24)
    kit.look(os.path.join(LOOK, "sofa_b.jpg"), (-0.95, 1.05, 1.25), (-0.40, 0.62, -0.05), 32, (800, 660), 24)
