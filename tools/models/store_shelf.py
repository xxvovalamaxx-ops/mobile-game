"""Slotted-angle steel shelving for the storeroom, four units that have aged differently, with what lies on them for good:
crumbs, plaster flakes, broken glass. What a hand could lift stands on `spot_*` empties and is put there by the game.

    blender -b --factory-startup -P tools/models/store_shelf.py -- [a b c d]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector

import store_kit as kit
from store_kit import Shape, lerp, smooth, wobble

W, D, H = 0.45, 0.225, 2.0          # half width, half depth, height
STEEL = 0.0022
LEVELS = (0.13, 0.56, 1.02, 1.49, 1.965)
FACE = 0.042                        # how far the folded front of a shelf hangs down


def fold(t, r, d=0.0):
    """A sheet bent through a right angle: (how far in along one leg, along the other) at distance t round the bend, d under the face."""
    half = math.pi * r * 0.25
    if t > half:
        a, b, na, nb = r + t - half, 0.0, 0.0, 1.0
    elif t < -half:
        a, b, na, nb = 0.0, r - t - half, 1.0, 0.0
    else:
        ang = (t + half) / (2 * half) * math.pi * 0.5
        a, b, na, nb = r - r * math.cos(ang), r - r * math.sin(ang), math.cos(ang), math.sin(ang)
    return a + na * d, b + nb * d


def crumb(s, at, size, r, dust=0.6):
    """A bit of plaster or grit: a chip with eight worn corners, no two edges alike."""
    k = [size * r.uniform(0.35, 0.75), size * r.uniform(0.22, 0.5), size * r.uniform(0.3, 0.7)]
    m = Matrix.Rotation(r.uniform(0, 6.28), 3, 'Y') @ Matrix.Rotation(r.uniform(-0.4, 0.4), 3, 'X') @ Matrix.Rotation(r.uniform(-0.4, 0.4), 3, 'Z')
    pts = [m @ Vector((x * k[0] * r.uniform(0.15, 1.0), y * k[1] * r.uniform(0.3, 1.0), z * k[2] * r.uniform(0.15, 1.0))) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    low = min(q.y for q in pts)
    tone = r.random()
    ids = [s.p(Vector(at) + q - Vector((0, low + size * 0.05, 0)), (q.x + at[0], q.z + q.y + at[2]), tone, dust) for q in pts]
    for f in ((1, 5, 7, 3), (4, 0, 2, 6), (5, 4, 6, 7), (0, 1, 3, 2), (2, 3, 7, 6)):
        s.face(*[s.p(s.v[ids[i]], s.uv[ids[i]], tone, dust) for i in f])
    for i in sorted(ids, reverse=True):
        del s.v[i], s.uv[i], s.c[i]
    n = len(ids)
    for q in range(len(s.f) - 5, len(s.f)):
        s.f[q] = tuple(i - n for i in s.f[q])


def plate_of(s, at, size, r, thick, curl=0.0, sides=(5, 9), wear=0.3, edge=1.0, tilt=0.05, kind=0.0, edge_kind=None, sharp=False, dust=0.0):
    """A flat broken piece with an outline of its own: a paint flake, a chip of plaster, a shard of glass."""
    n = r.randint(*sides)
    spin = r.uniform(0, 6.28)
    ring = []
    for k in range(n):
        a = spin + (k + r.uniform(-0.32, 0.32)) * 6.2832 / n
        rad = size * (r.uniform(0.35, 1.0) if sharp else r.uniform(0.62, 1.0))
        ring.append((math.cos(a) * rad * 1.15, math.sin(a) * rad * 0.8))
    lean = Matrix.Rotation(r.uniform(-tilt, tilt), 3, 'X') @ Matrix.Rotation(r.uniform(-tilt, tilt), 3, 'Z')
    if tilt > 0.28:                     # propped on something: it shows you its face
        lean = Matrix.Rotation(tilt * r.uniform(0.8, 1.0), 3, 'X') @ Matrix.Rotation(tilt * r.uniform(-0.5, 0.5), 3, 'Z')
    ax = r.uniform(0, 3.14)

    def co(x, z, d):
        k = x * math.cos(ax) + z * math.sin(ax)
        return lean @ Vector((x, curl * k * k / max(size, 1e-4) - d, z))
    low = min(co(x, z, thick).y for x, z in ring)
    at = Vector(at) - Vector((0, low, 0))
    top = [s.p(at + co(x, z, 0), (at.x + x, at.z + z), wear, dust, kind) for x, z in reversed(ring)]
    mid = s.p(at + co(0, 0, 0), (at.x, at.z), wear, dust, kind)
    for i in range(n):
        s.face(mid, top[i], top[(i + 1) % n])
    s.face(*[s.p(at + co(x, z, thick), (at.x + x, at.z + z), wear, 0, kind) for x, z in ring])
    k = kind if edge_kind is None else edge_kind
    for i in range(n):
        (xa, za), (xb, zb) = ring[i], ring[(i + 1) % n]
        s.face(*[s.p(at + co(x, z, d), (at.x + x + d, at.z + z), edge, 0, k) for x, z, d in ((xb, zb, thick), (xb, zb, 0), (xa, za, 0), (xa, za, thick))][::-1])


def unit(name, **how):
    """Twice over: once to put your face to, once as bare skins for the far side of the room."""
    build(name, False, **how)
    build(name, True, **how)
    kit.export("shelf_" + name)


def build(name, far, seed, lean=(0.0, 0.0), sag=(0.004,) * 5, tilt=(0.0,) * 5, dents=0.0, bent=(), missing=(), brace=False, segs=1, goods=(), litter=(0,) * 5, glass=(0,) * 5):
    r = random.Random(seed)
    steel, crumbs, shards = Shape("steel_far" if far else "steel").use("steel_far" if far else "steel"), Shape("crumbs").use("crumb"), Shape("glass").use("glass")

    def stand(p):
        """Where a point of the straight unit has ended up: racked over sideways and back, and no upright quite straight."""
        k = p.y / H
        x = p.x + lean[0] * p.y + math.sin(k * 3.1) * wobble((p.x * 2, 0, p.z * 3), 1.0, seed) * 0.008
        z = p.z + lean[1] * p.y + math.sin(k * 3.1) * wobble((p.x * 2, 4, p.z * 3), 1.0, seed) * 0.006
        for bx, by, bz, amount, reach in bent:
            f = math.exp(-((p.x - bx) ** 2 + (p.y - by) ** 2 + (p.z - bz) ** 2) / reach ** 2)
            x -= math.copysign(amount * f, bx)
            z -= math.copysign(amount * f * 0.4, bz)
        return Vector((x, p.y, z))

    def deck(i, x, z):
        """Height of shelf i at (x, z): it sags, has been stood on, and has dropped where a bolt went."""
        y = LEVELS[i] - sag[i] * (1 - (x / W) ** 2) * (1 - 0.6 * (z / D) ** 2) + tilt[i] * x
        y += dents * wobble((x, i * 3.0, z), 6.0, seed) * smooth(0.0, 0.08, min(W - abs(x), D - abs(z)))
        return y

    # Uprights.
    pitch = 0.036
    rows = [0.0] + [0.012 + pitch * k for k in range(int((H - 0.02) / pitch) + 1)] + [H]
    for sx in (-1, 1):
        for sz in (-1, 1):
            s = sx * sz
            us = [-0.04, -0.0355, -0.008, -0.002, 0.002, 0.008, 0.0355, 0.04]
            slots = {(i, j) for i in (1, 5) for j in range(1, len(rows) - 2)}

            def place(u, v, d, sx=sx, sz=sz, s=s):
                a, b = fold(-u * s, 0.0032, d)
                return stand(Vector((sx * (W - a), v, sz * (D - b))))

            def wear(u, v, sx=sx, sz=sz):
                edge = 0.28 * smooth(0.03, 0.04, abs(u)) + 0.2 * smooth(0.006, 0.0, abs(u))
                patch = 0.24 * wobble((sx * 3 + u * 9, v * 2.6, sz * 3), 1.0, seed)
                return 0.48 + edge + patch + 0.45 * smooth(0.28, 0.0, v)
            off = r.random()
            steel.punched(us, rows, slots, place, STEEL, wear, lambda u, v, off=off: (u + off, v + off * 3), (0.0047, 0.0092, 0.0047), segs=1 if far else segs, skin=far)

    xs = [-0.4475, -0.436, -0.398, -0.36, -0.31, -0.26, -0.205, -0.15, -0.1, -0.05, 0.0, 0.05, 0.1, 0.15, 0.205, 0.26, 0.31, 0.36, 0.398, 0.436, 0.4475]
    zs = [-0.2225, -0.2165, -0.18, -0.142, -0.1, -0.05, 0.0, 0.05, 0.1, 0.142, 0.18, 0.2165, 0.2225]
    prof = [-FACE, -FACE + 0.004, -0.0085, -0.002, 0.002, 0.006]
    hw, hd = 0.4475, 0.2225
    boxes = []
    for i in range(5):
        if i in missing:
            continue
        off = r.random() * 2

        def on(x, z, drop, i=i):
            return stand(Vector((x, deck(i, x, z) - drop, z)))

        def worn(x, z, i=i):
            return 0.66 + 0.3 * wobble((x, i * 5.0, z), 3.2, seed + 1) + 0.14 * smooth(0.03, 0.0, min(hw - abs(x), hd - abs(z)))
        ins = 0.0032 + 0.006 - math.pi * 0.0032 * 0.25
        dx = [max(-hw + ins, min(hw - ins, x)) for x in xs]
        dz = [max(-hd + ins, min(hd - ins, z)) for z in zs]
        steel.punched(dx, [-z for z in reversed(dz)], (), lambda u, v, d: on(u, -v, d), 0.0016, lambda u, v: worn(u, -v), lambda u, v, off=off: (u + off, v + off), dust=1.0, ends=False, skin=far)
        for sz in (1, -1):
            slots = {(k, 1) for k in (1, 2, len(xs) - 4, len(xs) - 3)}

            def face(u, v, d, sz=sz):
                a, b = fold(v, 0.0032, d)
                return on(max(-hw + 0.0, min(hw, u * sz)), sz * (hd - a), b)

            def fw(u, v, sz=sz, i=i):
                return 0.5 + 0.3 * wobble((u * sz, i * 5.0 + v, sz), 4.0, seed + 2) + 0.3 * smooth(-0.008, 0.0, v) + 0.25 * smooth(-FACE + 0.006, -FACE, v)
            steel.punched(xs, prof, slots, face, 0.0016, fw, lambda u, v, off=off, sz=sz: (u + off + sz, v + off), (0.0088, 0.0046, 0.0046), dust=0.4, skin=far)
        for sx in (1, -1):
            slots = {(k, 1) for k in (1, len(zs) - 3)}

            def face(u, v, d, sx=sx):
                a, b = fold(v, 0.0032, d)
                return on(sx * (hw - a), -u * sx, b)
            steel.punched(zs, prof, slots, face, 0.0016, lambda u, v, sx=sx, i=i: 0.45 + 0.3 * wobble((sx, i * 5.0 + v, u), 4.0, seed + 3) + 0.25 * smooth(-0.008, 0.0, v),
                          lambda u, v, off=off, sx=sx: (u + off + sx * 2, v + off), (0.0088, 0.0046, 0.0046), dust=0.4, skin=far)
        if far:
            continue
        # Bolts, two through each corner; now and then one has gone.
        for sx in (-1, 1):
            for sz in (-1, 1):
                for way in (0, 1):
                    if r.random() < 0.12:
                        continue
                    b = Shape("b").use("steel")
                    b.lathe([(0.0072, 0.0, 1), (0.0072, 0.0012, 1), (0.0062, 0.0034, 0.9), (0.0036, 0.0048, 0.8), (0.0004, 0.0052, 0.8)], 10, 0.9)
                    base = Vector((sx * (W - 0.0218), LEVELS[i] + tilt[i] * sx * W - 0.021, sz * D)) if way == 0 else Vector((sx * W, LEVELS[i] + tilt[i] * sx * W - 0.021, sz * (D - 0.0218)))
                    to = Vector((0, 0, sz)) if way == 0 else Vector((sx, 0, 0))
                    turn = Vector((0, 1, 0)).rotation_difference(to).to_matrix().to_4x4()
                    steel.add(b, Matrix.Translation(stand(base)) @ turn)
        # What has come down on it since.
        for _ in range(litter[i]):
            near = litter[i] > 200 and r.random() < 0.62        # a lump of plaster burst here, in front of the tins
            x, z = (r.gauss(-0.13, 0.075), r.gauss(0.16, 0.035)) if near else (r.uniform(-hw + 0.02, hw - 0.02), r.gauss(0.02, 0.12))
            x, z = max(-hw + 0.02, min(hw - 0.02, x)), max(-hd + 0.015, min(hd - 0.01, z))
            crumb(crumbs, on(x, z, 0), min(0.0011 + r.expovariate(1 / (0.0019 if near else 0.0014)), 0.013), r)
        for _ in range(litter[i] // 14):
            x, z = r.uniform(-hw + 0.03, hw - 0.03), r.uniform(-hd + 0.02, hd - 0.02)
            plate_of(crumbs, on(x, z, 0), r.uniform(0.005, 0.016), r, r.uniform(0.0006, 0.002), r.uniform(0.0, 0.25), (6, 10), wear=r.uniform(0.1, 0.7), edge=0.3, tilt=0.12, dust=0.8)
        for q in range(glass[i]):
            # A pane broke here: two or three big pieces near where it stood, splinters further off.
            x, z = [(-0.3, 0.183), (0.012, 0.02), (-0.145, 0.187)][q] if q < 3 else (r.uniform(-hw + 0.04, hw - 0.04), r.uniform(-hd + 0.03, hd - 0.025))
            size = [0.038, 0.052, 0.031][q] if q < 3 else r.uniform(0.01, 0.026)
            plate_of(shards, on(x, z, -0.0004), size, r, 0.0032, 0.0, (4, 7) if q < 3 else (3, 5), 0.0, 0.0, [0.12, 0.2, 0.08][q] if q < 3 else r.choice((0.05, 0.1, 0.2)), 0.0, 1.0, True)
    if brace:
        for a, b in (((-W, 0.1), (W, 1.9)), ((W, 0.1), (-W, 1.9))):
            q = Shape("q").use("steel")
            ln = math.hypot(b[0] - a[0], b[1] - a[1])
            q.punched([-0.011, -0.007, 0.007, 0.011], [ln * k / 14 for k in range(15)], (), lambda u, v, d: (u, v, -d), 0.002, lambda u, v: 0.6 + 0.3 * wobble((u, v, a[0]), 3, seed), ends=True)
            ang = math.atan2(b[0] - a[0], b[1] - a[1])
            steel.add(q, Matrix.Translation((a[0], a[1], -D - 0.003)) @ Matrix.Rotation(-ang, 4, 'Z') @ Matrix.Rotation(math.pi, 4, 'Y'))
            for k in range(len(steel.v) - len(q.v), len(steel.v)):
                steel.v[k] = stand(steel.v[k])
    # Where things stand, and the shade they throw on the steel under them.
    blocks = Shape("blocks")
    for n, (kind, i, x, z, yaw) in enumerate(goods):
        size = {"box": (0.13, 0.2, 0.11), "tin": (0.036, 0.11, 0.036), "torch": (0.12, 0.05, 0.03)}.get(kind.split("_")[0], (0.05, 0.12, 0.05))
        up = (on_normal(deck, i, x, z) if i not in missing else Vector((0, 1, 0)))
        here = stand(Vector((x, deck(i, x, z), z)))
        m = Matrix.Translation(here) @ Vector((0, 1, 0)).rotation_difference(up).to_matrix().to_4x4() @ Matrix.Rotation(yaw, 4, 'Y')
        if not far:
            kit.spot("spot_%s_%02d" % (kind, n), m)
        q = Shape("q").use("steel")
        q.box((-size[0], 0.002, -size[2]), (size[0], size[1], size[2]))
        blocks.add(q, m)
    for i in range(5):
        if i not in missing and not far:
            a, b = stand(Vector((-W, deck(i, -W, 0), 0))), stand(Vector((W, deck(i, W, 0), 0)))
            c = stand(Vector((0, deck(i, 0, 0), 0)))
            x = (b - a).normalized()
            y = Vector((0, 0, 1)).cross(x)
            kit.spot("plate_%d" % i, Matrix.Translation(c) @ Matrix((x, y, Vector((0, 0, 1)))).transposed().to_4x4())
    steel.finish(shade=0.22, ground=0.0, among=(blocks,))
    if crumbs.f:
        crumbs.finish(angle=20, shade=0.03, rays=14, among=(steel,))
    if shards.f:
        shards.finish(angle=10, shade=0.03, rays=8)


def on_normal(deck, i, x, z):
    e = 0.02
    return Vector((deck(i, x - e, z) - deck(i, x + e, z), 2 * e, deck(i, x, z - e) - deck(i, x, z + e))).normalized()


# kind, shelf, x, z, turn
UNITS = {
    # By the door: the loaded one.
    "c": dict(seed=3, segs=2, lean=(0.012, -0.006), sag=(0.006, 0.009, 0.006, 0.005, 0.004), dents=0.0022, litter=(40, 60, 520, 60, 20), glass=(0, 3, 13, 0, 0), brace=True,
              bent=((0.45, 0.7, 0.22, 0.012, 0.16),),
              goods=(("tin_round", 2, -0.325, 0.03, 2.2), ("tin_text", 2, -0.215, 0.105, 0.35), ("tin_oval", 2, -0.165, -0.055, 1.2), ("tin_band", 2, -0.075, 0.085, 0.5),
                     ("box_shut", 2, 0.17, -0.05, -1.02), ("torch", 2, 0.2, 0.155, 3.3),
                     ("box_open", 1, 0.12, -0.02, 0.1), ("tin_open", 1, -0.27, 0.06, 0.4), ("item_battery", 1, -0.12, 0.13, 0.9),
                     ("item_water_bottle", 3, -0.3, 0.02, 0.0), ("box_shut", 3, 0.13, -0.03, 0.12), ("item_rope", 0, -0.18, 0.05, 0.0), ("box_low", 0, 0.2, -0.02, 0.15))),
    # Two along the west wall, racked over by the same leak.
    "a": dict(seed=1, lean=(-0.115, 0.018), sag=(0.008, 0.02, 0.012, 0.016, 0.006), tilt=(0.0, 0.03, -0.015, 0.045, 0.0), dents=0.003, litter=(30, 50, 60, 60, 30), glass=(0, 2, 3, 0, 0),
              bent=((-0.45, 0.9, 0.22, 0.02, 0.2),),
              goods=(("box_open", 2, -0.18, -0.01, 0.2), ("box_shut", 2, 0.21, -0.03, -0.12), ("tin_text", 1, -0.3, 0.03, 0.0), ("tin_band", 1, -0.17, -0.03, 1.4), ("item_can_beans", 1, -0.06, 0.05, 0.0),
                     ("item_can_beans", 1, 0.05, 0.0, 1.0), ("box_low", 1, 0.25, 0.0, 0.05), ("box_open", 0, -0.12, 0.0, -0.2), ("item_lamp_oil", 3, -0.2, 0.03, 0.2), ("tin_oval", 3, 0.2, 0.0, 0.7))),
    "b": dict(seed=2, lean=(-0.06, 0.03), sag=(0.007, 0.012, 0.028, 0.01, 0.005), tilt=(0.0, -0.02, 0.02, -0.035, 0.0), dents=0.003, litter=(30, 50, 50, 50, 20), glass=(0, 0, 2, 2, 0), brace=True,
              goods=(("item_first_aid", 2, -0.16, 0.05, -0.3), ("tin_round", 2, 0.22, 0.0, 0.4), ("box_low", 1, 0.1, 0.0, 0.1), ("item_bottle", 3, 0.24, 0.02, 0.0), ("tin_open", 0, -0.2, 0.05, 1.0))),
    # At the back, one shelf down on its corner.
    "d": dict(seed=4, lean=(0.05, 0.0), sag=(0.006, 0.01, 0.01, 0.022, 0.006), tilt=(0.0, 0.0, 0.14, 0.02, 0.0), dents=0.003, litter=(30, 60, 30, 50, 20), glass=(0, 2, 0, 0, 0), brace=True,
              goods=(("item_battery", 1, 0.05, 0.08, 0.4), ("box_shut", 1, 0.25, -0.02, 0.2), ("tin_text", 1, -0.25, 0.0, 2.0), ("box_low", 3, -0.15, 0.0, -0.1), ("tin_band", 3, 0.22, 0.03, 0.0))),
}

if __name__ == "__main__":
    want = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for name in want or UNITS:
        kit.fresh()
        unit(name, **UNITS[name])
